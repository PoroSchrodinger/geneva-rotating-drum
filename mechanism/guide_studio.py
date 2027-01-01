"""SolidWorks side of the assembly guide: a figure-only assembly (design.py placements, no mates) that can
show any subset of parts, ghost some, pull others back along their insertion direction, and render PNGs.
Also tells where model points land in each picture, so balloons and arrows can be drawn over it."""
import math
import os
import time

import pythoncom
import win32com.client

import build_solidworks as B
import design as D
import pngio

P = B.prop
MM = 0.001
GHOST_RGB = (0.80, 0.80, 0.80)
GHOST_TRANSPARENCY = 0.45
VIEWS = {   # named view, then rotations about the screen axes (radians)
    "iso": ("*Isometric", None),
    "iso_left": ("*Isometric", (0.0, -math.pi / 2)),
    "rear_iso": ("*Isometric", (0.0, math.pi)),
    "rear_left": ("*Isometric", (0.0, math.pi / 2)),
    "front": ("*Front", None),
    "rear": ("*Back", None),
    "top": ("*Top", None),
}


def to_model(p):
    """design (X, Y, Z) mm -> SolidWorks model (x, y, z) m"""
    return (p[0] * MM, p[2] * MM, -p[1] * MM)


def apply(d, pt):
    R, t = d[:9], d[9:12]
    x, y, z = pt
    return (x * R[0] + y * R[3] + z * R[6] + t[0], x * R[1] + y * R[4] + z * R[7] + t[1],
            x * R[2] + y * R[5] + z * R[8] + t[2])


# ============================================================== image clean-up
def whiten(w, h, ch, pix, ref=None, tol=7, light=150, same=2):
    """turn the background white: everything connected to the image border through small colour steps
    between light pixels (the gradient), plus, with ref (the same window rendered with nothing in it), every
    pixel that still shows the background, such as the gaps inside the frame; edges and parts stop the fill"""
    n = w * h
    bg = bytearray(n)
    stack = [i for i in range(w)] + [(h - 1) * w + i for i in range(w)] + [j * w for j in range(h)] + [j * w + w - 1 for j in range(h)]
    for i in stack:
        bg[i] = 1
    get = pix
    while stack:
        i = stack.pop()
        o = i * ch
        r, g, b = get[o], get[o + 1], get[o + 2]
        y, x = divmod(i, w)
        for j in ((i - 1) if x > 0 else -1, (i + 1) if x < w - 1 else -1, (i - w) if y > 0 else -1, (i + w) if y < h - 1 else -1):
            if j < 0 or bg[j]:
                continue
            q = j * ch
            r2, g2, b2 = get[q], get[q + 1], get[q + 2]
            if r2 > light and g2 > light and b2 > light and abs(r2 - r) <= tol and abs(g2 - g) <= tol and abs(b2 - b) <= tol:
                bg[j] = 1
                stack.append(j)
    if ref is not None and ref[0] == w and ref[1] == h:
        rch, rpix = ref[2], ref[3]
        for i in range(n):
            if not bg[i]:
                o, q = i * ch, i * rch
                if abs(get[o] - rpix[q]) <= same and abs(get[o + 1] - rpix[q + 1]) <= same and abs(get[o + 2] - rpix[q + 2]) <= same:
                    bg[i] = 1
    x0, y0, x1, y1 = w, h, -1, -1
    for i in range(n):
        if bg[i]:
            o = i * ch
            pix[o] = pix[o + 1] = pix[o + 2] = 255
        else:
            y, x = divmod(i, w)
            if x < x0:
                x0 = x
            if x > x1:
                x1 = x
            if y < y0:
                y0 = y
            if y > y1:
                y1 = y
    return (x0, y0, x1, y1), bg


def crop(w, h, ch, pix, box, margin):
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - margin), max(0, y0 - margin)
    x1, y1 = min(w - 1, x1 + margin), min(h - 1, y1 + margin)
    nw, nh = x1 - x0 + 1, y1 - y0 + 1
    out = bytearray(nw * nh * 3)
    for y in range(nh):
        src = pix[((y0 + y) * w + x0) * ch:((y0 + y) * w + x1 + 1) * ch]
        if ch == 4:
            src = bytes(b for k, b in enumerate(src) if k % 4 != 3)
        out[y * nw * 3:(y + 1) * nw * 3] = src
    return nw, nh, out, (x0, y0)


# ============================================================== the studio
class Studio:
    def __init__(self):
        self.sw = B.connect()
        parts = D.build_parts()
        self.insts = D.build_instances(parts)
        paths = {n: os.path.join(B.DIR_PARTS, f"{p.file}.SLDPRT") for n, p in parts.items()}
        self.paths = paths
        B.load_parts(self.sw, {paths[i.part.name] for i in self.insts})
        self.asm = B.Assembly(self.sw, self.insts, paths)
        self.m = self.asm.m
        try:                                       # a wider graphics area for the pictures
            self.m.Extension.HideFeatureManager(True)
        except Exception as e:
            print("  FeatureManager not hidden:", e)
        self.view = B.view_setup(self.m)
        self.no_floor_shadow()
        self.mu = self.asm._mu
        self.by = {i.name: i for i in self.insts}
        self.pts, self.box = {}, {}
        for inst, comp in self.asm.items:
            pts = B.body_points(comp)
            self.pts[inst.name] = pts[::max(1, len(pts) // 600)]
            lo = [min(p[k] for p in pts) for k in range(3)]
            hi = [max(p[k] for p in pts) for k in range(3)]
            self.box[inst.name] = (lo, hi)
        self.cur = {}
        self.shown = set()

    def no_floor_shadow(self):
        """switch off the scene's floor shadow and reflection (this unsaved assembly only); late binding
        needs InvokeTypes for IConfiguration.GetScene and property puts for the scene"""
        try:
            cfg = P(self.m.ConfigurationManager, "ActiveConfiguration")._oleobj_
            sc = cfg.InvokeTypes(cfg.GetIDsOfNames("GetScene"), 0, pythoncom.DISPATCH_METHOD, (9, 0), ())
            for attr in ("FloorShadows", "FloorReflections"):
                sc.Invoke(sc.GetIDsOfNames(attr), 0, pythoncom.DISPATCH_PROPERTYPUT, 0, False)
        except Exception as e:
            print("  floor shadow left on:", e)

    def close(self):
        title = P(self.m, "GetTitle")
        self.sw.CloseDoc(title)
        mine = {os.path.normcase(p) for p in self.paths.values()}
        for d in list(P(self.sw, "GetDocuments") or []):
            if os.path.normcase(P(d, "GetPathName")) in mine:
                self.sw.CloseDoc(P(d, "GetTitle"))

    # ---------------------------------------------------------- placing and styling
    def place(self, theta, offsets=None, overrides=None):
        """every component where design.py puts it at crank theta (drum at its Geneva angle), new parts
        moved by offsets (design mm); overrides: {inst: function(data) -> data} for wrong-way insets"""
        k = D.solve(theta)
        for inst, comp in self.asm.items:
            d = list(B.xform_data(inst, k))
            if overrides and inst.name in overrides:
                d = overrides[inst.name](d)
            o = (offsets or {}).get(inst.name)
            if o:
                v = to_model(o)
                d[9], d[10], d[11] = d[9] + v[0], d[10] + v[1], d[11] + v[2]
            if inst.name != "base":
                comp.Transform2 = self.asm.transform(d)
            self.cur[inst.name] = d
        P(self.m, "GraphicsRedraw2")

    def style(self, shown, new, ghost):
        self.shown = set(shown)
        for inst, comp in self.asm.items:
            vis = inst.name in shown
            comp.Visible = 1 if vis else 0
            if not vis:
                continue
            if inst.name in ghost and inst.name not in new:
                rgb, tr = GHOST_RGB, GHOST_TRANSPARENCY
            else:
                rgb, tr = inst.part.color, 0.0
            vals = B.r8(list(rgb) + [0.55, 0.85, 0.25, 0.3, tr, 0.0])
            comp.SetMaterialPropertyValues2(vals, 2, None)
        P(self.m, "GraphicsRedraw2")

    def set_view(self, name):
        named, rot = VIEWS[name]
        self.m.ShowNamedView2(named, -1)
        if rot:
            self.view.RotateAboutCenter(*rot)

    # ---------------------------------------------------------- geometry of what is shown
    def world(self, inst, pt):
        return apply(self.cur[inst], pt)

    def centre(self, inst):
        lo, hi = self.box[inst]
        return self.world(inst, [(a + b) / 2 for a, b in zip(lo, hi)])

    def visible_points(self):
        out = []
        for n in self.shown:
            out += [self.world(n, p) for p in self.pts[n]]
        return out

    def zoom_to(self, names=None, fill=0.88, pts=None):
        """centre the given (default: shown) parts, or the model points pts (m), and zoom until they fill `fill`
        of the window: zoom to fit, pan with TranslateBy (its pixels per unit measured on the spot) and zoom
        about the window centre with ZoomByFactor, each step checked through the view transform (ViewZoomTo2
        does not centre its box)"""
        P(self.m, "ViewZoomtofit2")
        pts = pts or [self.world(n, p) for n in (names or self.shown) for p in self.pts[n]]
        W, H = self.size

        def measure():
            tp = self.to_px(pts)
            x0, x1 = min(x for x, _ in tp), max(x for x, _ in tp)
            y0, y1 = min(y for _, y in tp), max(y for _, y in tp)
            return (x0 + x1) / 2, (y0 + y1) / 2, max((x1 - x0) / W, (y1 - y0) / H)
        cx, cy, frac = measure()
        for _ in range(3):
            self.view.TranslateBy(1e-3, 1e-3)
            cx2, cy2, _ = measure()
            kx, ky = (cx2 - cx) / 1e-3, (cy2 - cy) / 1e-3
            self.view.TranslateBy((W / 2 - cx2) / kx, (H / 2 - cy2) / ky)
            self.view.ZoomByFactor(fill / frac)
            cx, cy, frac = measure()
            if abs(frac / fill - 1) < 0.02 and abs(cx - W / 2) < 0.01 * W and abs(cy - H / 2) < 0.01 * H:
                break

    def _view_xf(self):
        """the view transform, read after a redraw: straight after a zoom or a named view it is still the old one"""
        P(self.m, "GraphicsRedraw2")
        return P(self.view, "Transform")

    def _com_project(self, p, xf):
        """one point through SolidWorks's own MathPoint.MultiplyTransform (late binding needs InvokeTypes)"""
        mu = self.mu._oleobj_
        raw = mu.InvokeTypes(mu.GetIDsOfNames("CreatePoint"), 0, 1, (9, 0), ((12, 1),), B.r8(p))
        pt = win32com.client.Dispatch(raw)
        q = win32com.client.Dispatch(pt._oleobj_.InvokeTypes(pt._oleobj_.GetIDsOfNames("MultiplyTransform"), 0, 1,
                                                             (9, 0), ((9, 1),), xf._oleobj_))
        return P(q, "ArrayData")

    def project(self, model_pts):
        """model points (m) -> view coordinates, with the view transform's matrix applied here; which way the
        matrix is applied is checked against SolidWorks on the first call"""
        xf = self._view_xf()
        a = list(P(xf, "ArrayData"))
        R, T, s = a[:9], a[9:12], a[12]

        def rowwise(p):
            return [s * (p[0] * R[0 + j] + p[1] * R[3 + j] + p[2] * R[6 + j]) + T[j] for j in range(3)]

        def colwise(p):
            return [s * (p[0] * R[3 * j] + p[1] * R[3 * j + 1] + p[2] * R[3 * j + 2]) + T[j] for j in range(3)]
        if not hasattr(self, "_proj"):              # keep the choice, not the function: it holds this view's R, T, s
            probe = (0.0123, -0.0456, 0.0789)
            ref = self._com_project(probe, xf)
            errs = {f.__name__: max(abs(u - v) for u, v in zip(f(probe), ref)) for f in (rowwise, colwise)}
            self._proj = min(errs, key=errs.get)
            print(f"  view transform applied {self._proj} (error {errs[self._proj]:.2e})")
        f = rowwise if self._proj == "rowwise" else colwise
        return [tuple(f(p)[:2]) for p in model_pts]

    # ---------------------------------------------------------- rendering
    def _shot(self, raw):
        self.no_floor_shadow()                    # again: a freshly started SolidWorks loads the scene on first render
        P(self.m, "GraphicsRedraw2")
        for attempt in range(4):
            if self.m.SaveAs3(raw, 0, 1) == 0 and os.path.exists(raw):
                break
            time.sleep(1.0)
            P(self.m, "GraphicsRedraw2")
        else:
            raise RuntimeError(f"SolidWorks could not save {raw}")
        w, h, ch, pix = pngio.read_png(raw)
        box, bg = whiten(w, h, ch, pix, getattr(self, "bgref", None))
        return w, h, ch, pix, box, bg

    def calibrate_window(self, folder):
        """SolidWorks's view coordinates are pixels (scale 1) offset by the window's panels, so one picture
        with everything inside the frame (zoom to fit) gives the offsets and the picture size for the session"""
        self.place(195.0)
        self.style({i.name for i in self.insts}, set(), set())
        self.set_view("iso")
        P(self.m, "ViewZoomtofit2")
        raw = os.path.join(folder, "_calibration_raw.png")
        w, h, ch, pix, box, bg = self._shot(raw)
        os.remove(raw)
        uv = self.project(self.visible_points())
        x0, y0 = box[0], box[1]                     # left and top edges: the floor shadow is below the parts
        best = None
        for sy in (1.0, -1.0):
            b = x0 - min(u for u, _ in uv)
            d = y0 - (min(v for _, v in uv) if sy > 0 else -max(v for _, v in uv))
            hits = sum(1 for u, v in uv if 0 <= int(u + b) < w and 0 <= int(sy * v + d) < h
                       and not bg[int(sy * v + d) * w + int(u + b)])
            if best is None or hits > best[0]:
                best = (hits, (b, sy, d))
        hits, self.offsets = best
        self.size = (w, h)
        print(f"  window {w} x {h} px, view offset {self.offsets[0]:.0f}, {self.offsets[2]:.0f}; "
              f"{100.0 * hits / len(uv):.1f} % of the projected part points land on the parts")
        if hits < 0.95 * len(uv):
            raise RuntimeError("the view transform does not line up with the picture")
        self.style(set(), set(), set())                # the empty window: what the background looks like
        self.no_floor_shadow()
        if self.m.SaveAs3(raw, 0, 1) == 0 and os.path.exists(raw):
            self.bgref = pngio.read_png(raw)
            os.remove(raw)
        else:
            print("  no background picture: gaps inside the frame keep the gradient")

    def to_px(self, model_pts):
        ox, sy, oy = self.offsets
        return [(u + ox, sy * v + oy) for u, v in self.project(model_pts)]

    def render(self, path, zoom=None, margin=24, fill=0.88):
        """save the view, whiten the background, crop; returns (width, height, to_px) where to_px maps
        model points (m) to pixel coordinates in the cropped image.  With zoom (True: everything shown, a
        set of part names, or {"pts": model points} for a close-up of one region), zoom on those and correct
        the zoom until they fill `fill` of the window, measured from the view transform (no test pictures)"""
        raw = path[:-4] + "_raw.png"
        if isinstance(zoom, dict):
            self.zoom_to(fill=fill, pts=zoom["pts"])
        elif zoom:
            self.zoom_to(None if zoom is True else list(zoom), fill)
        else:
            P(self.m, "ViewZoomtofit2")
        w, h, ch, pix, box, bg = self._shot(raw)
        if box[2] < box[0]:
            raise RuntimeError(f"nothing visible in {raw} (kept for a look)")
        if isinstance(zoom, dict):                 # a close-up: keep only the region (a part may fill the window)
            tp = self.to_px(zoom["pts"])
            box = (max(box[0], int(min(x for x, _ in tp))), max(box[1], int(min(y for _, y in tp))),
                   min(box[2], int(max(x for x, _ in tp))), min(box[3], int(max(y for _, y in tp))))
        nw, nh, out, (ox, oy) = crop(w, h, ch, pix, box, margin)
        pngio.write_png(path, nw, nh, 3, out)
        os.remove(raw)

        def to_px(model_pts):
            return [(x - ox, y - oy) for x, y in self.to_px(model_pts)]
        return nw, nh, to_px


def calibrate(uv, w, h, bg, box):
    """pixel = (a u + b, c v + d): fit the projected points' extent to the picture's content box, and pick
    the sign of c (screen y up or down) by how many points land on the part rather than the background"""
    us, vs = [p[0] for p in uv], [p[1] for p in uv]
    x0, y0, x1, y1 = box
    a = (x1 - x0) / ((max(us) - min(us)) or 1e-9)
    b = x0 - a * min(us)
    best = None
    for sign in (1, -1):
        c = sign * (y1 - y0) / ((max(vs) - min(vs)) or 1e-9)
        d = (y0 - c * min(vs)) if sign > 0 else (y0 - c * max(vs))
        hits = 0
        for u, v in uv:
            x, y = int(round(a * u + b)), int(round(c * v + d))
            if 0 <= x < w and 0 <= y < h and not bg[y * w + x]:
                hits += 1
        if best is None or hits > best[0]:
            best = (hits, (a, b, c, d))
    return best[1]
