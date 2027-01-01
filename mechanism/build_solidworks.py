"""DrumToleranceFix - SolidWorks build.

Builds every part in design.py as an SLDPRT named by its catalog number (01_base.SLDPRT ...) with named
reference axes/planes, a print-oriented STL for each printed part (quantity in the file name) and the
tolerance-test coupons as one STL, then the assembly DrumToleranceFix.SLDASM with real mates: the
crank is free to turn and the coupler, rockers, carriage and pins follow it; the drum turns freely on
its axis (the Geneva drives it by contact, see README).  The build then checks the assembly:
  * every component's full transform against design.solve() right after mating, while driving the crank
    a full turn with a temporary angle mate, and after save / close / reopen;
  * SolidWorks interference detection at INTERF_ANGLES crank angles (drum set to its Geneva angle) plus
    1-degree steps through the Geneva pin's entry and exit, and through the transfer plate at the drum face
    (crank 185-200) and on the platform (crank 8-20);
  * the swept envelope of the real SolidWorks bodies over a full turn;
  * the drum plate turned on the wheel in a throwaway two-part assembly: its lugs and ribs interfere just past
    the backlash check_motion finds, and not before;
and saves the assembly at crank 195 deg with the crank free.

SolidWorks may already be open with other documents: only documents this build opens are closed, and
every part is closed once saved to keep memory down.

Usage:  python build_solidworks.py               (everything)
        python build_solidworks.py --asm-only    (reuse parts/*.SLDPRT, rebuild the assembly and checks)
        python build_solidworks.py --only geneva_driver   (rebuild just that part and its STL, then the assembly)
        python build_solidworks.py --asm-only --interf-chunk 0/3   (interference only, every 3rd angle from the
                                    first; quit SolidWorks, then 1/3 and 2/3, each in a fresh session)
        python build_solidworks.py --asm-only --interf-chunks 3    (the full check, taking interference from the chunks)
"""
import json
import math
import os
import struct
import subprocess
import sys
import time
import types

import pythoncom
import win32com.client

import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
DIR_PARTS = os.path.join(HERE, "parts")
DIR_STL = os.path.join(HERE, "stl")
DIR_RENDER = os.path.join(HERE, "renders")
ASM_PATH = os.path.join(HERE, "DrumToleranceFix.SLDASM")
HOME_THETA = 195.0
INTERF_ANGLES = 36
TOL_FULL_MM, TOL_FULL_DEG = 0.05, 0.1          # full-transform check of every component
MEM_LIMIT_MB = 6000                            # stop (documents saved) if SolidWorks grows past this

MM = 0.001
TEMPLATE_PART, TEMPLATE_ASM = 8, 9
END_MIDPLANE = 6
REF_COINCIDENT = 4
STL_BINARY, STL_SHOW_INFO, STL_PREVIEW, STL_QUALITY, STL_DEVIATION, STL_ANGLE = 69, 70, 191, 78, 2, 3
SKETCH_INFERENCE = 249
VIEW_HIDE_ALL_TYPES = 198
MATE_COINCIDENT, MATE_PARALLEL, MATE_DISTANCE, MATE_ANGLE, MATE_LOCK = 0, 3, 5, 6, 16
ALIGN_CLOSEST = 2
ADDMATE_OK = 1
NOTHING = win32com.client.VARIANT(pythoncom.VT_DISPATCH, None)
LOG = []


def prop(obj, name):
    v = getattr(obj, name)
    return v() if isinstance(v, types.MethodType) else v


def note(ok, label):
    LOG.append((label, ok))
    print(f"  {'ok ' if ok else 'FAIL'}  {label}", flush=True)


def r8(values):
    return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in values])


def wrap(deg):
    return (deg + 180.0) % 360.0 - 180.0


def sw_memory_mb():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-Process SLDWORKS -ErrorAction SilentlyContinue | Measure-Object PrivateMemorySize64 -Sum).Sum"],
                         capture_output=True, text=True).stdout.strip()
    return int(float(out or 0) / 2 ** 20)


class MemoryLimit(Exception):
    pass


def memory_guard(where):
    mb = sw_memory_mb()
    if mb > MEM_LIMIT_MB:
        raise MemoryLimit(f"SolidWorks private memory {mb} MB at {where}")
    return mb


# ============================================================== shape grouping
def _poly_axes(p):
    for (ax, ay), (bx, by) in zip(p.pts, p.pts[1:] + p.pts[:1]):
        L = math.hypot(bx - ax, by - ay)
        yield (by - ay) / L, -(bx - ax) / L


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def conflict(a, b, tol=0.02):
    """True if two shapes overlap or touch (they must not share a sketch)"""
    if a.kind == "circle" and b.kind == "circle":
        return math.hypot(a.cx - b.cx, a.cy - b.cy) < a.r + b.r + tol
    if a.kind == "circle" or b.kind == "circle":
        c, p = (a, b) if a.kind == "circle" else (b, a)
        if p.contains(c.cx, c.cy):
            return True
        d = min(_seg_dist(c.cx, c.cy, *u, *v) for u, v in zip(p.pts, p.pts[1:] + p.pts[:1]))
        return d < c.r + tol
    for poly in (a, b):
        for nx, ny in _poly_axes(poly):
            pa = [x * nx + y * ny for x, y in a.pts]
            pb = [x * nx + y * ny for x, y in b.pts]
            if min(pa) > max(pb) + tol or min(pb) > max(pa) + tol:
                return False
    return True


def groups(shapes):
    out = []
    for s in shapes:
        for g in out:
            if not any(conflict(s, t) for t in g):
                g.append(s)
                break
        else:
            out.append([s])
    return out


# ============================================================== part builder
class PartBuilder:
    def __init__(self, sw, part):
        self.sw, self.part = sw, part
        self.m = sw.NewDocument(sw.GetUserPreferenceStringValue(TEMPLATE_PART), 0, 0, 0)
        self.fm, self.sm = self.m.FeatureManager, self.m.SketchManager
        self.planes = {}
        self.failed = 0

    def _points_sketch(self, pts):
        m, sm = self.m, self.sm
        m.ClearSelection2(True)
        sm.Insert3DSketch(True)
        sm.AddToDB = True
        for p in pts:
            sm.CreatePoint(*p)
        sm.AddToDB = False
        sm.Insert3DSketch(True)
        sk = m.FeatureByPositionReverse(0)
        m.ClearSelection2(True)
        for k in range(len(pts)):
            m.Extension.SelectByID2(f"Point{k + 1}@{sk.Name}", "EXTSKETCHPOINT", 0, 0, 0, True, k, NOTHING, 0)
        return sk

    def _hide(self, sk, ref=None):
        m = self.m
        m.ClearSelection2(True)
        sk.Select2(False, 0)
        m.BlankSketch()
        if ref is not None:
            m.ClearSelection2(True)
            ref.Select2(False, 0)
            m.BlankRefGeom()
        m.ClearSelection2(True)

    def plane(self, pts, name=None):
        """reference plane through three model points (m)"""
        sk = self._points_sketch(pts)
        pl = self.fm.InsertRefPlane(REF_COINCIDENT, 0, REF_COINCIDENT, 0, REF_COINCIDENT, 0)
        if pl is not None and name:
            pl.Name = name
        self._hide(sk, pl)
        return pl

    def axis(self, x, y, name):
        sk = self._points_sketch([(x * MM, y * MM, 0.01), (x * MM, y * MM, -0.01)])
        ok = self.m.InsertAxis2(True)
        ax = self.m.FeatureByPositionReverse(0) if ok else None
        if ax is not None:
            ax.Name = name
        self._hide(sk, ax)
        return ax is not None

    def plane_z(self, zsw):
        key = round(zsw, 7)
        if abs(key) < 1e-9:
            return "Front Plane"
        if key not in self.planes:
            self.planes[key] = self.plane([(0, 0, zsw), (0.01, 0, zsw), (0, 0.01, zsw)])
        return self.planes[key]

    def sketch(self, plane, draw):
        m, sm = self.m, self.sm
        m.ClearSelection2(True)
        if isinstance(plane, str):
            m.Extension.SelectByID2(plane, "PLANE", 0, 0, 0, False, 0, NOTHING, 0)
        else:
            plane.Select2(False, 0)
        sm.InsertSketch(True)
        sm.AddToDB = True
        a = prop(prop(prop(sm, "ActiveSketch"), "ModelToSketchTransform"), "ArrayData")

        def ts(x, y, z):
            return [(x * a[k] + y * a[3 + k] + z * a[6 + k]) * a[12] + a[9 + k] for k in range(3)]
        draw(ts)
        sm.AddToDB = False
        sm.InsertSketch(True)
        m.ClearSelection2(True)
        sk = m.FeatureByPositionReverse(0)
        sk.Select2(False, 0)
        return sk

    def draw_shapes(self, shapes, zsw):
        sm = self.sm

        def draw(ts):
            for s in shapes:
                if s.kind == "circle":
                    c = ts(s.cx * MM, s.cy * MM, zsw)
                    sm.CreateCircleByRadius(c[0], c[1], 0, s.r * MM)
                else:
                    pts = [ts(x * MM, y * MM, zsw) for x, y in s.pts]
                    for p, q in zip(pts, pts[1:] + pts[:1]):
                        sm.CreateLine(p[0], p[1], 0, q[0], q[1], 0)
        return draw

    def extrude(self, op, depth):
        if op == "boss":
            return self.fm.FeatureExtrusion3(True, False, False, END_MIDPLANE, 0, depth, 0, False, False, False, False,
                                             0, 0, False, False, False, False, True, True, True, 0, 0, False)
        return self.fm.FeatureCut4(True, False, False, END_MIDPLANE, 0, depth, 0, False, False, False, False, 0, 0,
                                   False, False, False, False, False, True, True, False, False, False, 0, 0, False, False)

    def feature(self, f):
        zsw = -0.5 * (f.z0 + f.z1) * MM            # part file: z_sw = -local z
        depth = (f.z1 - f.z0) * MM
        ok = True
        for g in groups(f.shapes):
            self.sketch(self.plane_z(zsw), self.draw_shapes(g, zsw))
            if self.extrude(f.op, depth) is None:
                ok = False
        if not ok:
            self.failed += 1
        return ok

    def drum_windows(self, w):
        """one long window in each of the 8 faces: 4 cuts from planes through the axis"""
        zc = -w["z_mid"] * MM
        ok = 0
        for k in range(4):
            a = math.radians(45.0 * k)
            t = (-math.sin(a), math.cos(a))
            pl = self.plane([(0, 0, zc), (0, 0, zc + 0.01), (t[0] * 0.01, t[1] * 0.01, zc)])
            corners = [(t[0] * u * MM, t[1] * u * MM, zc + v * MM)
                       for u, v in ((-w["w"] / 2, -w["l"] / 2), (w["w"] / 2, -w["l"] / 2),
                                    (w["w"] / 2, w["l"] / 2), (-w["w"] / 2, w["l"] / 2))]

            def draw(ts, corners=corners):
                pts = [ts(*c) for c in corners]
                for p, q in zip(pts, pts[1:] + pts[:1]):
                    self.sm.CreateLine(p[0], p[1], 0, q[0], q[1], 0)
            self.sketch(pl, draw)
            if self.extrude("cut", 2 * (D.DRUM_APO + 8) * MM) is not None:
                ok += 1
        return ok == 4

    def ref_geometry(self):
        """named reference axes and planes used by the assembly mates"""
        want = len(self.part.axes) + len(self.part.planes)
        made = sum(self.axis(x, y, nm) for nm, (x, y) in self.part.axes.items())
        for nm, z in self.part.planes.items():
            pts = ([(0, 0, 0), (0.01, 0, 0), (0, 0, 0.01)] if z is None else
                   [(0, 0, -z * MM), (0.01, 0, -z * MM), (0, 0.01, -z * MM)])
            made += self.plane(pts, nm) is not None
        return made == want

    def build(self):
        for f in self.part.features:
            self.feature(f)
        if hasattr(self.part, "windows"):
            if not self.drum_windows(self.part.windows):
                self.failed += 1
        if not self.ref_geometry():
            self.failed += 1
        r, g, b = self.part.color
        self.m.MaterialPropertyValues = r8([r, g, b, 0.6, 0.8, 0.35, 0.35, 0.0, 0.0])
        self.m.ClearSelection2(True)
        prop(self.m, "EditRebuild3")
        bodies = self.m.GetBodies2(0, False) or []
        vol = prop(self.m.Extension, "CreateMassProperty").Volume / MM ** 3 if bodies else 0.0
        return len(bodies), vol


# ============================================================== STL orientation
ROT = {"zmax": lambda x, y, z: (x, y, z),
       "zmin": lambda x, y, z: (x, -y, -z),
       "upright": lambda x, y, z: (x, -z, y),
       "plate": lambda x, y, z: (z, y, -x)}


def read_stl(path):
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack_from("<I", data, 80)[0]
    return [struct.unpack_from("<12f", data, 84 + 50 * i) for i in range(n)]


def write_stl(path, tris, header=b"DrumToleranceFix"):
    out = bytearray(header.ljust(80, b" ")[:80]) + struct.pack("<I", len(tris))
    for t in tris:
        out += struct.pack("<12fH", *t, 0)
    with open(path, "wb") as fh:
        fh.write(out)


def orient_stl(path, bed):
    """rotate the exported STL so the chosen face is on the bed, then centre it on the origin"""
    rot = ROT[bed]
    tris = [[rot(*v[0:3]), rot(*v[3:6]), rot(*v[6:9]), rot(*v[9:12])] for v in read_stl(path)]
    lo = [min(t[j][k] for t in tris for j in (1, 2, 3)) for k in range(3)]
    hi = [max(t[j][k] for t in tris for j in (1, 2, 3)) for k in range(3)]
    off = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    flat = []
    for t in tris:
        vals = list(t[0])
        for p in t[1:]:
            vals += [p[0] + off[0], p[1] + off[1], p[2] + off[2]]
        flat.append(vals)
    write_stl(path, flat)
    return len(flat), [hi[k] - lo[k] for k in range(3)]


def merge_stl(paths, out_path, gap=6.0):
    """lay already-oriented STLs side by side along X (one print job), starting a new row along Y when the next
    one would run past the print bed; returns (triangles, (width, depth))"""
    tris, x, y, row_d, width = [], 0.0, 0.0, 0.0, 0.0
    for p in paths:
        t = read_stl(p)
        xs = [v[k] for v in t for k in (3, 6, 9)]
        ys = [v[k] for v in t for k in (4, 7, 10)]
        w, d = max(xs) - min(xs), max(ys) - min(ys)
        if x > 0 and x + w > D.PRINT_BED[0]:
            x, y, row_d = 0.0, y + row_d + gap, 0.0
        dx, dy = x - min(xs), y - min(ys)
        tris += [list(v[:3]) + [v[3] + dx, v[4] + dy, v[5], v[6] + dx, v[7] + dy, v[8], v[9] + dx, v[10] + dy, v[11]]
                 for v in t]
        x += w + gap
        width, row_d = max(width, x - gap), max(row_d, d)
    # centre the layout on the origin, as the single parts are
    cx, cy = width / 2, (y + row_d) / 2
    tris = [v[:3] + [v[3] - cx, v[4] - cy, v[5], v[6] - cx, v[7] - cy, v[8], v[9] - cx, v[10] - cy, v[11]] for v in tris]
    write_stl(out_path, tris)
    return len(tris), (width, y + row_d)


def stl_name(part):
    return f"{part.file}_x{part.qty + part.spares}.STL"


# ============================================================== assembly
def xform_data(inst, k):
    phi, tx, tz = inst.place(k)
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    rot = [c, s, 0, s, -c, 0, 0, 0, -1] if inst.flip else [c, s, 0, -s, c, 0, 0, 0, 1]
    return rot + [tx * MM, tz * MM, -inst.y_off * MM, 1, 0, 0, 0]


class Assembly:
    def __init__(self, sw, insts, part_paths=None, model=None):
        self.sw = sw
        mu = prop(sw, "GetMathUtility")
        self._mu, self._ct = mu, mu._oleobj_.GetIDsOfNames("CreateTransform")
        self.items, self.comp, self.cname, self.mates = [], {}, {}, []
        self.temp, self.inst = {}, {}
        self.home_k = D.solve(HOME_THETA)
        if model is not None:                      # reopened assembly: match components by name
            self.m = model
            comps = {prop(c, "Name2"): c for c in (model.GetComponents(True) or [])}
            seen = {}
            for inst in insts:
                seen[inst.part.file] = seen.get(inst.part.file, 0) + 1
                nm = f"{inst.part.file}-{seen[inst.part.file]}"
                if nm in comps:
                    self._register(inst, comps[nm])
            note(len(self.items) == len(comps), f"reopened assembly, {len(self.items)}/{len(comps)} components matched")
            return
        self.m = sw.NewDocument(sw.GetUserPreferenceStringValue(TEMPLATE_ASM), 0, 0, 0)
        k = D.solve(HOME_THETA)
        for inst in insts:
            comp = self.m.AddComponent5(part_paths[inst.part.name], 0, "", False, "", 0, 0, 0)
            if comp is None:
                note(False, f"add component {inst.name}")
                continue
            self._register(inst, comp)
            if prop(comp, "IsFixed"):              # AddComponent5 centres the first part's bounding box on
                self.m.ClearSelection2(True)       # the origin: unfix it so its exact transform can be set
                comp.Select4(False, NOTHING, False)
                self.m.UnfixComponent()
            comp.Transform2 = self.transform(xform_data(inst, k))
        prop(self.m, "EditRebuild3")
        self.m.ClearSelection2(True)               # the base is the ground: fix it at the origin
        self.comp["base"].Select4(False, NOTHING, False)
        self.m.FixComponent()
        self.m.ClearSelection2(True)
        a = prop(self.comp["base"], "Transform2").ArrayData
        at_origin = max(abs(v - w) for v, w in zip(a[:12], [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0])) < 1e-9
        note(len(self.items) == len(insts) and at_origin,
             f"{len(self.items)} components placed at crank {HOME_THETA:.0f} deg; base fixed at the origin: {at_origin}")

    def _register(self, inst, comp):
        self.inst[inst.name] = inst
        self.items.append((inst, comp))
        self.comp[inst.name] = comp
        self.cname[inst.name] = prop(comp, "Name2")

    def transform(self, data):
        raw = self._mu._oleobj_.InvokeTypes(self._ct, 0, 1, (9, 0), ((12, 1),), r8(data))
        return win32com.client.Dispatch(raw)

    def title(self):
        t = prop(self.m, "GetTitle")
        return t[:-7] if t.upper().endswith(".SLDASM") else t

    # ---------------------------------------------------------- mates
    def mate(self, label, mtype, sels, dist=0.0, angle=0.0, flip=False):
        """sels: [(instance name, entity or None for the whole component, selection type)]"""
        m, title = self.m, self.title()
        m.ClearSelection2(True)
        for i, (inst, ent, typ) in enumerate(sels):
            name = f"{self.cname[inst]}@{title}" if ent is None else f"{ent}@{self.cname[inst]}@{title}"
            if not m.Extension.SelectByID2(name, typ, 0, 0, 0, i > 0, 1, NOTHING, 0):
                self.mates.append((label, False, f"cannot select {name}"))
                m.ClearSelection2(True)
                return None
        err = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        a, d = math.radians(angle), dist * MM
        mt = m.AddMate5(mtype, ALIGN_CLOSEST, flip, d, d, d, 1, 1, a, a, a, False, False, 0, err)
        m.ClearSelection2(True)
        ok = mt is not None and err.value == ADDMATE_OK
        self.mates.append((label, ok, "ok" if ok else f"AddMate5 error {err.value}"))
        return self.last_mate_name() if ok else None

    def last_mate_name(self):
        grp = self.m.FeatureByName("Mates")
        last, s = None, grp.GetFirstSubFeature if grp is not None else None
        while s is not None:
            last = s.Name
            s = s.GetNextSubFeature
        return last

    def mate_errors(self):
        bad = []
        grp = self.m.FeatureByName("Mates")
        s = grp.GetFirstSubFeature if grp is not None else None
        n = 0
        while s is not None:
            n += 1
            w = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
            code = s.GetErrorCode2(w)
            if code != 0:
                bad.append(f"{s.Name} (error {code})")
            s = s.GetNextSubFeature
        return n, bad

    def add_mates(self):
        Y = {i.name: i.y_off for i, _ in self.items}
        C, Dm, L, Par = MATE_COINCIDENT, MATE_DISTANCE, MATE_LOCK, MATE_PARALLEL
        mate = self.mate

        def lock(a, b):
            mate(f"{a} locked to {b}", L, [(a, None, "COMPONENT"), (b, None, "COMPONENT")])

        def on_axis(a, ax_a, b, ax_b, label):
            mate(label, C, [(a, ax_a, "AXIS"), (b, ax_b, "AXIS")])

        def keyed(a, b, label):
            mate(label, Par, [(a, "Top Plane", "PLANE"), (b, "Top Plane", "PLANE")])

        def y_now(a):
            return -prop(self.comp[a], "Transform2").ArrayData[11] / MM

        def y_at(a, label):
            """Front Plane at Y = y_off.  A distance mate can solve on either side of the base front
            plane: read Y back, and if it is wrong, delete the mate, put the part back and add it flipped."""
            sels = [(a, "Front Plane", "PLANE"), ("base", "Front Plane", "PLANE")]
            if abs(Y[a]) < 1e-9:
                mate(label, C, sels)
                return
            for flip in (False, True):
                name = mate(label + (" (flipped)" if flip else ""), Dm, sels, dist=Y[a], flip=flip)
                prop(self.m, "EditRebuild3")
                if name is not None and abs(y_now(a) - Y[a]) < 0.01:
                    return
                if name is not None:                   # wrong side: undo it and try the other way
                    f = self.m.FeatureByName(name)
                    self.m.ClearSelection2(True)
                    f.Select2(False, 0)
                    self.m.EditDelete()
                    self.mates.pop()
                self.comp[a].Transform2 = self.transform(xform_data(self.inst[a], self.home_k))
                prop(self.m, "EditRebuild3")
            self.mates.append((label, False, f"Y distance lands at {y_now(a):.2f} instead of {Y[a]:.2f} both ways"))

        # printed pins fixed in the base (their D heads set their turn)
        for nm in ("rod_P", "stub_W"):
            lock(nm, "base")
        # rockers turn on their own hubs in the posts at M
        for nm in ("rocker_front", "rocker_rear"):
            on_axis(nm, "AX_pivot", "base", "AX_M", f"{nm} on M")
            y_at(nm, f"{nm} Y")
        # carriage: pinned to the front rocker at A, slot riding on rod P; the rear rocker follows through A
        on_axis("carriage", "AX_A", "rocker_front", "AX_A", "carriage at A (front)")
        y_at("carriage", "carriage Y")
        mate("carriage slot on P", C, [("base", "AX_P", "AXIS"), ("carriage", "PL_slot", "PLANE")])
        on_axis("rocker_rear", "AX_A", "carriage", "AX_A", "rear rocker at A")
        for nm, link in (("pin_A_front", "rocker_front"), ("pin_A_rear", "rocker_rear")):
            on_axis(nm, "AX_pivot", link, "AX_A", f"{nm} in A")
            y_at(nm, f"{nm} Y")
            keyed(nm, link, f"{nm} turns with {link}")
        # drum: wheel with its hub on W; front plate, shell, spacer and wheel pin turn with it (on the stub axle)
        on_axis("geneva_wheel", "AX_pivot", "base", "AX_W", "geneva_wheel on W")
        y_at("geneva_wheel", "geneva_wheel Y")
        for nm in ("drum_front_plate", "drum_shell", "drum_spacer", "wheel_pin"):
            lock(nm, "geneva_wheel")
        # crank: crank arm with its hub on O; the driver is keyed to it by the D key
        on_axis("crank_arm", "AX_pivot", "base", "AX_O", "crank_arm on O")
        y_at("crank_arm", "crank_arm Y")
        on_axis("geneva_driver", "AX_pivot", "base", "AX_O", "geneva_driver on O")
        y_at("geneva_driver", "geneva_driver Y")
        keyed("geneva_driver", "crank_arm", "driver keyed to the crank arm (D key)")     # the drive pin is part of it
        on_axis("handle_pin", "AX_pivot", "crank_arm", "AX_tie", "handle_pin in the crank's tie hole")
        y_at("handle_pin", "handle_pin Y")
        keyed("handle_pin", "crank_arm", "handle_pin turns with the crank arm")
        on_axis("pin_C", "AX_pivot", "crank_arm", "AX_C", "pin_C in C")
        y_at("pin_C", "pin_C Y")
        keyed("pin_C", "crank_arm", "pin_C turns with the crank arm")
        # coupler: pinned at C (crank arm) and J (front rocker)
        on_axis("coupler", "AX_C", "crank_arm", "AX_C", "coupler at C")
        on_axis("coupler", "AX_J", "rocker_front", "AX_J", "coupler at J")
        y_at("coupler", "coupler Y")
        on_axis("pin_J", "AX_pivot", "coupler", "AX_J", "pin_J in J")
        y_at("pin_J", "pin_J Y")
        keyed("pin_J", "coupler", "pin_J turns with the coupler")
        prop(self.m, "EditRebuild3")
        failed = [f"{lbl}: {msg}" for lbl, ok, msg in self.mates if not ok]
        note(not failed, f"{len(self.mates)} mates added" + (f"; failed: {failed}" if failed else ""))
        n, bad = self.mate_errors()
        note(not bad, f"mate health: {n} mates, {len(bad)} with errors" + (f" {bad}" if bad else ""))

    # ---------------------------------------------------------- driving with temporary angle mates
    def _angle_mate(self, inst, label, deg):
        name = self.mate(label, MATE_ANGLE, [(inst, "Top Plane", "PLANE"), ("base", "Top Plane", "PLANE")],
                         angle=deg % 360.0 or 0.01)
        if name is None:
            return None
        sign = None
        for probe in (deg, deg + 37.0):
            self._set_angle(name, probe, +1)
            got = self.angle_of(inst)
            if abs(wrap(got - probe)) < 0.5:
                sign = +1
            elif abs(wrap(got + probe)) < 0.5:
                sign = -1
        self.temp[inst] = (name, sign or +1)
        return name

    def _set_angle(self, name, deg, sign):
        v = (sign * deg) % 360.0 or 0.01
        self.m.Parameter(f"D1@{name}").SetSystemValue3(math.radians(v), 1, NOTHING)
        prop(self.m, "EditRebuild3")

    def angle_of(self, inst):
        a = prop(self.comp[inst], "Transform2").ArrayData
        return math.degrees(math.atan2(a[1], a[0]))

    def start_driving(self, theta, drum=False, quiet=False):
        """temporary angle mate on the crank (and, for checks and renders, on the drum: the drum has no
        mate to the crank, see README)"""
        if "geneva_driver" not in self.temp:
            self._angle_mate("geneva_driver", "TEMP crank angle", theta)
        if drum and "geneva_wheel" not in self.temp:
            self._angle_mate("geneva_wheel", "TEMP drum angle", D.wheel_angle(theta))
        want = ("geneva_driver", "geneva_wheel") if drum else ("geneva_driver",)
        ok = all(i in self.temp for i in want)
        if not quiet:
            note(ok, f"temporary angle mate{'s (crank, drum)' if drum else ' (crank)'} added without over-defining the assembly")
        return ok

    def drive(self, theta):
        for inst, deg in (("geneva_driver", theta), ("geneva_wheel", D.wheel_angle(theta))):
            if inst in self.temp:
                name, sign = self.temp[inst]
                self._set_angle(name, deg, sign)
        prop(self.m, "GraphicsRedraw2")
        prop(self.m, "ClearUndoList")              # moved components otherwise pile up undo history

    def stop_driving(self, quiet=False):
        for inst, (name, _) in list(self.temp.items()):
            f = self.m.FeatureByName(name)
            if f is not None:
                self.m.ClearSelection2(True)
                f.Select2(False, 0)
                self.m.EditDelete()
        self.temp.clear()
        prop(self.m, "EditRebuild3")
        n, bad = self.mate_errors()
        if not quiet:
            note(not bad, f"temporary mates removed; {n} mates remain, {len(bad)} with errors")

    def reopen(self, insts):
        """save is done by the caller; close and reopen the assembly, re-matching the components"""
        path = prop(self.m, "GetPathName")
        self.sw.CloseDoc(prop(self.m, "GetTitle"))
        e = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        w = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        model = self.sw.OpenDoc6(path, 2, 1, "", e, w)
        fresh = Assembly(self.sw, insts, model=model)
        self.m, self.items, self.comp, self.cname, self.temp = fresh.m, fresh.items, fresh.comp, fresh.cname, {}
        return model is not None


# round parts: turning about their own axis is invisible, so only their axis and position are checked
# (the pins with D heads are checked in full: which way their flat faces matters)
ROUND = {"drum_spacer"}


def full_check(asm, drum_ref):
    """every component's full transform (9 rotation terms + position) against design.py at the crank
    angle SolidWorks shows now; the drum has no mate to the crank, so it must still be at drum_ref"""
    theta = asm.angle_of("geneva_driver") % 360.0
    k = dict(D.solve(theta))
    k["omega"] = drum_ref
    worst_mm = worst_deg = 0.0
    bad = []
    for inst, comp in asm.items:
        a = list(prop(comp, "Transform2").ArrayData)
        want = xform_data(inst, k)
        terms = (6, 7, 8) if inst.name in ROUND else range(9)
        ddeg = math.degrees(math.asin(min(1.0, max(abs(a[i] - want[i]) for i in terms))))
        dmm = max(abs(a[9 + i] - want[9 + i]) for i in range(3)) / MM
        worst_mm, worst_deg = max(worst_mm, dmm), max(worst_deg, ddeg)
        if dmm > TOL_FULL_MM or ddeg > TOL_FULL_DEG:
            bad.append(f"{inst.name} {dmm:.2f} mm / {ddeg:.2f} deg")
    return theta, worst_mm, worst_deg, bad


def drive_test(asm, drum_ref, step=3.0):
    """drive the crank (drum not driven) one full turn from HOME_THETA, full check at every step"""
    worst_mm = worst_deg = 0.0
    first_bad, n_bad, n = None, 0, int(round(360.0 / step))
    for i in range(1, n + 1):
        th = HOME_THETA + i * step
        asm.drive(th)
        got, wmm, wdeg, bad = full_check(asm, drum_ref)
        if abs(wrap(got - th)) > 0.01:
            bad.append(f"crank at {got:.2f} instead of {th % 360:.2f}")
        worst_mm, worst_deg = max(worst_mm, wmm), max(worst_deg, wdeg)
        if bad:
            n_bad += 1
            first_bad = first_bad or (th, bad)
        if i % 30 == 0:
            memory_guard(f"drive test step {i}")
    return dict(steps=n, worst_mm=worst_mm, worst_deg=worst_deg, n_bad=n_bad, first_bad=first_bad)


def move_crank(asm, target):
    """turn the crank from where it is to target in 2 deg steps with a temporary angle mate, then remove it"""
    start = asm.angle_of("geneva_driver") % 360.0
    asm.start_driving(start, quiet=True)
    n = max(1, int(abs(wrap(target - start)) / 2.0))
    for i in range(1, n + 1):
        asm.drive(start + wrap(target - start) * i / n)
    asm.stop_driving(quiet=True)


# designed interference: none (the M3 screw that self-tapped into the drum plate is gone)
DESIGNED_INTERFERENCE = set()


def interference_angles():
    """INTERF_ANGLES evenly, plus 1-degree steps through the Geneva pin's entry and exit and through the plate at
    the drum face and on the platform"""
    lo, hi = (22.5 - D.GEN_PHASE) % 360, (157.5 - D.GEN_PHASE) % 360
    extra = [lo + d for d in range(-6, 7)] + [hi + d for d in range(-6, 7)]
    extra += list(range(185, 201)) + list(range(8, 21))       # the plate at the drum face and on the platform
    return sorted({round(360.0 * i / INTERF_ANGLES, 3) for i in range(INTERF_ANGLES)} | {round(a % 360, 3) for a in extra})


def interference_check(asm, angles):
    """SolidWorks interference detection over the whole assembly at the given crank angles, the drum set
    to its Geneva angle"""
    who = {prop(c, "Name2"): inst.name for inst, c in asm.items}
    found, designed = {}, {}
    for n, th in enumerate(angles):
        asm.drive(th)
        idm = prop(asm.m, "InterferenceDetectionManager")
        idm.TreatCoincidenceAsInterference = False
        idm.TreatSubAssembliesAsComponents = True
        idm.IncludeMultibodyPartInterferences = False
        for itf in (prop(idm, "GetInterferences") or []):
            names = [who.get(prop(c, "Name2"), prop(c, "Name2")) for c in (prop(itf, "Components") or [])]
            pair = frozenset(names)
            vol = prop(itf, "Volume") / MM ** 3
            target = designed if pair in DESIGNED_INTERFERENCE else found
            prev = target.get(pair, (0.0, th))
            if vol > prev[0]:
                target[pair] = (vol, th)
        prop(idm, "Done")
        if n % 10 == 9:
            memory_guard(f"interference angle {th}")
    return found, designed


DIR_INTERF = os.path.join(HERE, "interference")


def interference_chunk(sw, asm):
    """--interf-chunk i/n: only interference detection, at every n-th of interference_angles() from the i-th,
    saved to interference/chunk_i_of_n.json.  SolidWorks's interference detection keeps memory: run the chunks
    in fresh sessions (quit SolidWorks between them), then the full check with --asm-only --interf-chunks n"""
    i, n = (int(v) for v in sys.argv[sys.argv.index("--interf-chunk") + 1].split("/"))
    asm.start_driving(HOME_THETA, drum=True)
    angles = interference_angles()[i::n]
    found, designed = interference_check(asm, angles)
    os.makedirs(DIR_INTERF, exist_ok=True)
    rows = lambda d: [[sorted(p), v, th] for p, (v, th) in d.items()]        # noqa: E731
    with open(os.path.join(DIR_INTERF, f"chunk_{i}_of_{n}.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(angles=angles, found=rows(found), designed=rows(designed), memory_mb=sw_memory_mb(),
                       when=time.strftime("%Y-%m-%d %H:%M")), fh, indent=1)
    note(not found, f"interference chunk {i + 1} of {n}: {len(angles)} crank angles, "
                    f"{'none' if not found else str(len(found)) + ' pairs interfere'}; memory {sw_memory_mb()} MB")


def interference_from_chunks(n, angles):
    """the chunks' results, combined; every angle of interference_angles() must have been checked"""
    found, designed, seen = {}, {}, set()
    # every chunk must be newer than design.py, the geometry's single source (the parts folder can't be used: while
    # the parts are open, SolidWorks keeps ~$ lock files in it with the current time)
    design_time = os.path.getmtime(os.path.join(HERE, "design.py"))
    for i in range(n):
        path = os.path.join(DIR_INTERF, f"chunk_{i}_of_{n}.json")
        if os.path.getmtime(path) < design_time:       # made before the design changed: it checked other geometry
            raise RuntimeError(f"{os.path.basename(path)} is older than design.py: run that chunk again")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        seen |= {round(a, 3) for a in data["angles"]}
        for key, target in (("found", found), ("designed", designed)):
            for names, v, th in data[key]:
                pair = frozenset(names)
                if v > target.get(pair, (0.0, th))[0]:
                    target[pair] = (v, th)
    missing = {round(a, 3) for a in angles} - seen
    if missing:
        raise RuntimeError(f"{len(missing)} crank angles not in the chunks, e.g. {sorted(missing)[:5]}")
    return found, designed


def lug_backlash_test(sw, insts):
    """the drum plate turned on the Geneva wheel, in a throwaway assembly of just those two parts (placed, no
    mates): no interference at its place or 0.3 deg short of the backlash check_motion finds each way, and the
    lugs and ribs interfere 0.5 deg past it.  Returns a (label, ok, detail) step"""
    import check_motion as C
    by = {i.name: i for i in insts}
    wheel, plate = by["geneva_wheel"], by["drum_front_plate"]
    y = D.DRUM_Y0 + D.DRIVE_LUG_L / 2
    r = C.joint_turn(wheel.part, C.z_at(wheel, y), plate.part, C.z_at(plate, y))
    k = D.solve(HOME_THETA)
    m = sw.NewDocument(sw.GetUserPreferenceStringValue(TEMPLATE_ASM), 0, 0, 0)
    try:
        comps = {}
        for inst in (wheel, plate):
            comp = m.AddComponent5(os.path.join(DIR_PARTS, f"{inst.part.file}.SLDPRT"), 0, "", False, "", 0, 0, 0)
            if prop(comp, "IsFixed"):
                m.ClearSelection2(True)
                comp.Select4(False, NOTHING, False)
                m.UnfixComponent()
            comps[inst.name] = comp
        mu = prop(sw, "GetMathUtility")._oleobj_
        ct = mu.GetIDsOfNames("CreateTransform")

        def place(inst, turn):
            kk = dict(k)
            kk["omega"] = k["omega"] + turn
            raw = mu.InvokeTypes(ct, 0, 1, (9, 0), ((12, 1),), r8(xform_data(inst, kk)))
            comps[inst.name].Transform2 = win32com.client.Dispatch(raw)

        place(wheel, 0.0)
        results = []
        for turn, want in ((0.0, False), (r["ccw"] - 0.3, False), (-(r["cw"] - 0.3), False),
                           (r["ccw"] + 0.5, True), (-(r["cw"] + 0.5), True)):
            place(plate, turn)
            prop(m, "EditRebuild3")
            idm = prop(m, "InterferenceDetectionManager")
            idm.TreatCoincidenceAsInterference = False
            idm.TreatSubAssembliesAsComponents = True
            vol = sum(prop(itf, "Volume") / MM ** 3 for itf in (prop(idm, "GetInterferences") or []))
            prop(idm, "Done")
            results.append((turn, vol, (vol > 0) == want))
    finally:
        sw.CloseDoc(prop(m, "GetTitle"))
    ok = all(good for _, _, good in results)
    detail = (f"check_motion: the plate turns {r['ccw']:.2f} deg CCW / {r['cw']:.2f} deg CW on the wheel; SolidWorks: "
              + ", ".join(f"{t:+.2f} deg {'interference ' + format(v, '.3f') + ' mm3' if v > 0 else 'none'}"
                          for t, v, _ in results))
    return ("drum plate turned on the wheel (lugs in the ribs): none at its place and 0.3 deg short of the backlash, "
            "interference 0.5 deg past it", ok, detail)


# ============================================================== swept envelope of the real bodies
def body_points(comp):
    md = prop(comp, "GetModelDoc2")
    cloud = set()
    for body in (md.GetBodies2(0, True) or []):
        for face in (body.GetFaces() or []):
            tri = face.GetTessTriangles(True) or []
            for i in range(0, len(tri), 3):
                cloud.add((round(tri[i], 7), round(tri[i + 1], 7), round(tri[i + 2], 7)))
    return list(cloud)


def swept_envelope(asm, step=2):
    pts = {inst.name: body_points(comp) for inst, comp in asm.items}
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for th in range(0, 360, step):
        k = D.solve(float(th))
        for inst, _ in asm.items:
            d = xform_data(inst, k)
            R, t = d[:9], d[9:12]
            for x, y, z in pts[inst.name]:
                p = (x * R[0] + y * R[3] + z * R[6] + t[0], x * R[1] + y * R[4] + z * R[7] + t[1],
                     x * R[2] + y * R[5] + z * R[8] + t[2])
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
    # SolidWorks X = design X, SolidWorks Y = design Z (up), SolidWorks -Z = design Y (front to rear)
    return dict(X=(lo[0] / MM, hi[0] / MM), Y=(-hi[2] / MM, -lo[2] / MM), Z=(lo[1] / MM, hi[1] / MM))


# ============================================================== views and images
def view_setup(model):
    model.Extension.SetUserPreferenceToggle(VIEW_HIDE_ALL_TYPES, 0, True)
    view = model.ActiveView
    try:
        view.DisplayMode = 5
    except Exception as e:
        print("  display mode not set:", e)
    return view


def save_png(model, path):
    ok = model.SaveAs3(path, 0, 1) == 0 and os.path.exists(path)
    if not ok:
        print("  image FAILED:", path)
    return ok


def render_stills(asm, view):
    os.makedirs(DIR_RENDER, exist_ok=True)
    shots = [("iso", "*Isometric", None), ("front", "*Front", None), ("top", "*Top", None),
             ("rear_iso", "*Isometric", (0.0, math.pi)), ("trimetric", "*Trimetric", None)]
    done = 0
    for name, named, rot in shots:
        asm.ShowNamedView2(named, -1)
        if rot:
            view.RotateAboutCenter(*rot)
        prop(asm, "ViewZoomtofit2")
        done += save_png(asm, os.path.join(DIR_RENDER, f"{name}.png"))
    note(done == len(shots), f"still renders ({done}/{len(shots)})")


# ============================================================== session helpers
def close_if_open(sw, path):
    doc = sw.GetOpenDocumentByName(path)
    if doc is not None:
        sw.CloseDoc(prop(doc, "GetTitle"))


def load_parts(sw, part_paths):
    """AddComponent5 needs the parts in memory.  Load them without document windows: in this SolidWorks
    every open part window costs about 250 MB, which took the assembly build past 6 GB."""
    e = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    w = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    sw.DocumentVisible(False, 1)
    try:
        for path in sorted(part_paths):
            if sw.GetOpenDocumentByName(path) is None:
                sw.OpenDoc6(path, 1, 1, "", e, w)
    finally:
        sw.DocumentVisible(True, 1)


def write_log(header):
    failed = [lbl for lbl, ok in LOG if not ok]
    lines = [header, ""] + [f"  {'ok ' if ok else 'FAIL'}  {lbl}" for lbl, ok in LOG]
    lines += ["", f"{len(LOG)} steps, {len(failed)} failed"]
    with open(os.path.join(HERE, "build_log.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n" + lines[-1])
    return not failed


def sw_running():
    return b"SLDWORKS.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq SLDWORKS.exe"],
                                             capture_output=True).stdout


def connect():
    running = sw_running()
    print("SolidWorks was already running: only documents this build opens will be closed" if running
          else "Starting SolidWorks")
    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True
    return sw


# ============================================================== main
def build_part_files(sw, parts):
    """build each part's SLDPRT and STL.  --asm-only reuses the parts on disk; --only a,b rebuilds just those
    parts (by name) and leaves every other part file and STL untouched"""
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    if only and any(n not in parts for n in only):
        raise SystemExit(f"--only: no part named {[n for n in only if n not in parts]}")
    reuse = "--asm-only" in sys.argv or only is not None
    paths, rebuilt = {}, []
    for name, part in parts.items():
        path = os.path.join(DIR_PARTS, f"{part.file}.SLDPRT")
        paths[name] = path
        if reuse and os.path.exists(path) and not (only and name in only):
            continue
        rebuilt.append(name)
        close_if_open(sw, path)
        b = PartBuilder(sw, part)
        nb, vol = b.build()
        saved = b.m.SaveAs3(path, 0, 1) == 0
        msg = f"{part.file}: {len(part.features)} features, {b.failed} failed, {nb} body, {vol:.1f} mm3"
        if part.printed and saved:
            stl = os.path.join(DIR_STL, stl_name(part))
            if b.m.SaveAs3(stl, 0, 1) == 0:
                n, size = orient_stl(stl, part.bed)
                msg += f", STL {n} tris {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f}"
            else:
                msg += ", STL FAILED"
        note(saved and b.failed == 0 and nb == 1, msg)
        sw.CloseDoc(prop(b.m, "GetTitle"))         # keep memory down: the assembly loads parts from disk
    coupons = [os.path.join(DIR_STL, stl_name(parts[n])) for n in ("coupon_holes", "coupon_tab", "coupon_pegs")]
    if all(os.path.exists(p) for p in coupons) and any(n.startswith("coupon") for n in rebuilt):
        n, (width, depth) = merge_stl(coupons, os.path.join(DIR_STL, "T0_tolerance_test_x1.STL"))
        fits = width <= D.PRINT_BED[0] and depth <= D.PRINT_BED[1]
        note(fits, f"tolerance test laid out as one print: T0_tolerance_test_x1.STL ({n} tris, {width:.0f} x {depth:.0f} mm"
                   f"{'' if fits else ': BIGGER THAN THE PRINT BED'})")
    return paths


def main():
    t0 = time.time()
    for d in (DIR_PARTS, DIR_STL, DIR_RENDER):
        os.makedirs(d, exist_ok=True)
    parts = D.build_parts()
    insts = D.build_instances(parts)
    sw = connect()
    close_if_open(sw, ASM_PATH)
    sw.SetUserPreferenceToggle(SKETCH_INFERENCE, False)
    sw.SetUserPreferenceToggle(STL_BINARY, True)
    sw.SetUserPreferenceToggle(STL_SHOW_INFO, False)
    sw.SetUserPreferenceToggle(STL_PREVIEW, False)
    sw.SetUserPreferenceIntegerValue(STL_QUALITY, 3)
    sw.SetUserPreferenceDoubleValue(STL_DEVIATION, 0.005 * MM)
    sw.SetUserPreferenceDoubleValue(STL_ANGLE, math.radians(5))
    print("Parts")
    paths = build_part_files(sw, parts)
    note(True, f"SolidWorks private memory after the parts: {sw_memory_mb()} MB")

    print("\nAssembly")
    asm = None
    try:
        load_parts(sw, {paths[i.part.name] for i in insts})
        asm = Assembly(sw, insts, paths)
        view = view_setup(asm.m)
        asm.add_mates()
        if "--interf-chunk" in sys.argv:
            interference_chunk(sw, asm)
        else:
            steps = verify_sequence(asm, insts)
            try:
                step = lug_backlash_test(sw, insts)
            except Exception as e:                 # report an API problem instead of losing the run
                step = ("drum plate turned on the wheel (lugs in the ribs)", False, f"test failed: {e}")
            steps.append(step)
            note(step[1], "lug backlash: " + step[2])
            write_steps("mate_check.txt", "DrumToleranceFix - mate check", steps)
            render_stills(asm.m, view_setup(asm.m))
    except MemoryLimit as e:
        note(False, f"stopped: {e}")
        if asm is not None:
            asm.m.SaveAs3(ASM_PATH, 0, 1)
    finally:
        mine = {os.path.normcase(p) for p in list(paths.values()) + [ASM_PATH]}
        if asm is not None:
            sw.CloseDoc(prop(asm.m, "GetTitle"))
        for d in list(prop(sw, "GetDocuments") or []):          # parts the assembly loaded
            if os.path.normcase(prop(d, "GetPathName")) in mine:
                sw.CloseDoc(prop(d, "GetTitle"))
    return write_log(f"DrumToleranceFix SolidWorks build  ({time.strftime('%Y-%m-%d %H:%M')}, {time.time() - t0:.0f} s)")


def verify_sequence(asm, insts):
    """every check compares every component's full transform with design.py"""
    steps = []

    def record(label, res, extra=""):
        theta, wmm, wdeg, bad = res
        detail = (f"crank {theta:.1f} deg, worst {wmm:.4f} mm / {wdeg:.4f} deg{extra}"
                  + (f"; OUT OF PLACE: {', '.join(bad)}" if bad else ""))
        steps.append((label, not bad, detail))
        note(not bad, f"{label}: {detail}")

    drum_ref = asm.angle_of("geneva_wheel")
    record("straight after adding the mates", full_check(asm, drum_ref))
    if not steps[-1][1]:
        return steps
    asm.start_driving(HOME_THETA)
    dt = drive_test(asm, drum_ref)
    detail = (f"{dt['steps']} crank steps of 3 deg, worst {dt['worst_mm']:.4f} mm / {dt['worst_deg']:.4f} deg; "
              f"{dt['n_bad']} steps with a part out of place"
              + (f"; first at crank {dt['first_bad'][0] % 360:.0f} deg: {', '.join(dt['first_bad'][1])}" if dt["first_bad"] else ""))
    steps.append(("drive test: crank driven one full turn from 195 deg, full check at every step", dt["n_bad"] == 0, detail))
    note(dt["n_bad"] == 0, "drive test: " + detail)

    asm.start_driving(HOME_THETA, drum=True)
    angles = interference_angles()
    try:
        if "--interf-chunks" in sys.argv:
            n = int(sys.argv[sys.argv.index("--interf-chunks") + 1])
            found, designed = interference_from_chunks(n, angles)
        else:
            found, designed = interference_check(asm, angles)
        detail = ("none" if not found else ", ".join(f"{'/'.join(sorted(p))} {v:.3f} mm3 (crank {th:.0f})"
                                                     for p, (v, th) in found.items()))
        detail += "; designed overlaps: " + (", ".join(f"{v:.2f} mm3" for v, _ in designed.values()) or "none")
        if "--interf-chunks" in sys.argv:
            detail += f" (run in {n} fresh SolidWorks sessions: one session's interference checks pass 6 GB)"
        ok = not found
    except MemoryLimit:
        raise
    except Exception as e:                     # report an API problem instead of losing the run
        detail, ok = f"interference detection failed: {e}", False
    steps.append((f"interference at {len(angles)} crank angles (drum at its Geneva angle; 1 deg steps through "
                  f"the pin's entry and exit, the plate at the drum face (185-200) and on the platform (8-20))", ok, detail))
    note(ok, "interference: " + detail)
    asm.drive(HOME_THETA)
    asm.stop_driving()
    record("after removing the temporary mates", full_check(asm, drum_ref))

    env = swept_envelope(asm)
    size = {k: v[1] - v[0] for k, v in env.items()}
    ok = size["X"] <= D.ENVELOPE[0] + 1e-6 and size["Y"] <= D.ENVELOPE[1] + 1e-6 and size["Z"] <= D.ENVELOPE[2] + 1e-6
    detail = (f"X {env['X'][0]:.2f}..{env['X'][1]:.2f} ({size['X']:.2f}), Y {env['Y'][0]:.2f}..{env['Y'][1]:.2f} "
              f"({size['Y']:.2f}), Z {env['Z'][0]:.2f}..{env['Z'][1]:.2f} ({size['Z']:.2f}) mm; limit "
              f"{D.ENVELOPE[0]:.0f} x {D.ENVELOPE[1]:.0f} x {D.ENVELOPE[2]:.0f}")
    steps.append(("swept envelope of the SolidWorks bodies over a full crank turn", ok, detail))
    note(ok, "swept envelope: " + detail)

    note(asm.m.SaveAs3(ASM_PATH, 0, 1) == 0, f"save {os.path.basename(ASM_PATH)}")
    note(asm.reopen(insts), "close and reopen the assembly")
    record("after save, close and reopen", full_check(asm, drum_ref))
    move_crank(asm, HOME_THETA + 60.0)
    record("after moving the crank to 255 deg with an angle mate (mate removed)", full_check(asm, drum_ref))
    move_crank(asm, HOME_THETA)
    record("back at crank 195 deg, crank free, saved", full_check(asm, drum_ref))
    asm.m.SaveAs3(ASM_PATH, 0, 1)
    note(True, f"SolidWorks private memory at the end: {sw_memory_mb()} MB")
    return steps


def write_steps(filename, title, steps):
    lines = [title, "=" * len(title), "",
             "Every check compares each component's full transform (9 rotation terms and position; for round",
             f"parts, axis direction and position) with where design.py puts it. Tolerance {TOL_FULL_MM} mm / {TOL_FULL_DEG} deg.", ""]
    for label, ok, detail in steps:
        lines += [f"{'PASS' if ok else 'FAIL'}  {label}", f"      {detail}", ""]
    with open(os.path.join(HERE, filename), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


if __name__ == "__main__":
    main()
