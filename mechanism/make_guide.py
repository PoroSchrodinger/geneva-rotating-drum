"""DrumToleranceFix - catalog-style assembly guide (ASSEMBLY_GUIDE.pdf and ASSEMBLY_GUIDE.md).

Every figure is rendered by SolidWorks from a figure-only assembly (guide_studio.py: the same parts placed by
design.py, no mates): parts already assembled are ghosted grey, the parts of the step are in their catalog
colours and pulled back along the way they go in.  SolidWorks's view transform says where each part lands
in the picture, so the numbered balloons and arrows are drawn exactly over the render (SVG over the PNG).
The pages are HTML; Microsoft Edge (headless) prints them to the PDF and screenshots each page for the
Markdown version.

Usage:  python make_guide.py            (renders, pages, PDF, Markdown)
        python make_guide.py --pages    (pages, PDF and Markdown from the renders already made)
"""
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
GUIDE = os.path.join(HERE, "guide")
FIG = os.path.join(GUIDE, "figures")
PAGES = os.path.join(GUIDE, "pages")
META = os.path.join(FIG, "figures.json")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
MM = 0.001

PARTS = D.build_parts()
INSTS = D.build_instances(PARTS)
BY = {i.name: i for i in INSTS}
ALL = [i.name for i in INSTS]
FRONT, REAR, UP, DOWN, RIGHT = (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1), (1, 0, 0)


def off(v, d):
    return tuple(c * d for c in v)


def hexcol(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb)


def ink(rgb):
    """black or white text on a swatch of this colour"""
    return "#111" if 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 0.55 else "#fff"


def pnum(inst):
    return BY[inst].part.num.lstrip("0")


# ============================================================== the steps
FRAME = {"base"}
STEPS = [
    dict(key="drum", title="Drum",
         text="Push the front plate into the shell, octagon to octagon, until it sits flat. It is a snug fit; once the drum is in the frame, the frame holds it together. The 4 ribs in its centre hole take the wheel's lugs in step 10.",
         theta=195, view="iso", only={"drum_shell", "drum_front_plate"},
         new={"drum_front_plate": off(FRONT, 24), "drum_shell": (0, 0, 0)}, ghost=set(), zoom=True,
         insets=[dict(key="ribs_ok", ok=True, label="4 ribs in the centre hole")]),
    dict(key="rockers", title="Rockers into the posts at M",
         text="Push the front rocker's big hub forward into the big hole at M in the front post, and the rear rocker's hub backward into the rear post (its pin recess faces back). They hang loose until the carriage goes in.",
         theta=120, view="iso_left", only=FRAME | {"rocker_front", "rocker_rear"},
         new={"rocker_front": (0, 14, 14), "rocker_rear": (0, -10, 14)},
         ghost=FRAME,
         insets=[dict(key="rocker_ok", ok=True, label="hub toward the front post"),
                 dict(key="rocker_bad", ok=False, label="hub toward the rear")]),
    dict(key="carriage", title="Carriage on rod P",
         text="Lower the carriage between the posts with its slots at P. Push rod P (04) in from the back of the rear post, through both slots and the front post, until its lip clicks out at the front; turn it so its D head drops into the recess.",
         theta=120, view="iso_left", only=FRAME | {"rocker_front", "rocker_rear", "carriage", "rod_P"},
         new={"carriage": off(UP, 30), "rod_P": off(REAR, 54)},
         ghost=FRAME | {"rocker_front", "rocker_rear"},
         insets=[dict(key="carriage_ok", ok=True, label="rod through the slots"),
                 dict(key="carriage_bad", ok=False, label="rod through the round holes")]),
    dict(key="pins_A", title="Pin the carriage to the rockers",
         text="Line up the round holes at A. Push one snap pin in from the front and one from the back until each clicks.",
         theta=120, view="iso_left",
         only=FRAME | {"rocker_front", "rocker_rear", "carriage", "rod_P", "pin_A_front", "pin_A_rear"},
         new={"pin_A_front": off(FRONT, 18), "pin_A_rear": off(REAR, 18)},
         ghost=FRAME | {"rocker_front", "rocker_rear", "carriage", "rod_P"},
         insets=[dict(key="snap_ok", ok=True, label="clicked: lip past the far face"),
                 dict(key="snap_bad", ok=False, label="not home yet")]),
    dict(key="crank_sub", title="Crank arm and coupler",
         text="Lay the coupler (shallow recess up) under the crank arm (deep recess up) and snap the crank pin (17, the snap pin with the short tail) down through the deep recess.",
         theta=195, view="iso", only={"crank_arm", "coupler", "pin_C"},
         new={"pin_C": off(FRONT, 14), "coupler": off(REAR, 10), "crank_arm": (0, 0, 0)}, ghost=set(), zoom=True),
    dict(key="crank_in", title="Crank into the frame",
         text="From inside the frame, push the crank arm's hub forward through the lower right hole of the front post (O).",
         theta=195, view="iso_left",
         hide={"pin_J", "drum_shell", "drum_front_plate", "stub_W", "geneva_driver", "drum_spacer", "geneva_wheel", "wheel_pin",
               "handle_pin"},
         new={"crank_arm": off(REAR, 14), "coupler": off(REAR, 14), "pin_C": off(REAR, 14)}),
    dict(key="pin_J", title="Coupler to the front rocker",
         text="Swing the coupler onto the front rocker's short arm (J) and snap a pin through from the front.",
         theta=195, view="iso_left",
         hide={"drum_shell", "drum_front_plate", "stub_W", "geneva_driver", "drum_spacer", "geneva_wheel", "wheel_pin",
               "handle_pin"},
         new={"pin_J": off(FRONT, 16)}),
    dict(key="drum_in", title="Drum into the frame",
         text="Turn the crank until the plate is down on the platform. Lower the drum (blue plate to the front) between the right-hand posts and push the stub axle (15) in from the back of the rear post into its floor until it clicks; the flat of its D head goes down.",
         theta=14, view="rear_iso",
         hide={"geneva_driver", "drum_spacer", "geneva_wheel", "wheel_pin", "handle_pin"},
         new={"drum_shell": off(UP, 34), "drum_front_plate": off(UP, 34), "stub_W": off(REAR, 16)}),
    dict(key="driver_on", title="Crank handle onto the D key",
         text="Slide the crank handle (its drive pin is printed on it) onto the D key sticking out of the front post, flat against flat, all the way. Then push the handle pin (18) into the small hole beside the middle of the handle until it clicks behind the crank arm: it ties the handle to the crank, so neither can work loose.",
         theta=195, view="iso", hide={"drum_spacer", "geneva_wheel", "wheel_pin"},
         new={"geneva_driver": off(FRONT, 18), "handle_pin": off(FRONT, 40)},
         insets=[dict(key="dkey_ok", ok=True, label="flat on flat"),
                 dict(key="dkey_bad", ok=False, label="turned: it won't go on")]),
    dict(key="wheel", title="Geneva wheel and spacer (timing)",
         text=f"Turn the handle until the pin points at the upper hole (W). Hold the spacer behind the post and slide the wheel on, a slot over the pin, through the spacer. Turn the drum until the 4 lugs on the end of the wheel's hub drop between the 4 ribs in the drum plate: the wheel moves {D.DRIVE_LUG_L:.0f} mm further in. It goes in 4 ways, all correct.",
         theta=14, view="iso", hide={"wheel_pin"},
         new={"geneva_wheel": off(FRONT, 22), "drum_spacer": off(UP, 16)},
         insets=[dict(key="wheel_ok", ok=True, label="pin in a slot, pointing at W"),
                 dict(key="wheel_bad", ok=False, label="pin not lined up"),
                 dict(key="lugs_ok", ok=True, label="4 lugs on the hub's end (seen from behind), between the plate's ribs")]),
    dict(key="wheel_pin", title="Pin the wheel to the drum",
         text="Push the wheel pin (16) through the middle of the wheel until it clicks behind the drum plate; you feel it rather than see it. Its head sits flat on the wheel.",
         theta=14, view="iso", hide=set(),
         new={"wheel_pin": off(FRONT, 22)},
         insets=[dict(key="wpin_ok", ok=True, label="clicked: head flat on the wheel"),
                 dict(key="wpin_bad", ok=False, label="not home: head stands off")]),
]

OVERVIEW = {"rocker_front": off(UP, 26), "rocker_rear": off(UP, 26),
            "carriage": off(UP, 44), "rod_P": off(FRONT, 62),
            "pin_A_front": off(FRONT, 22), "pin_A_rear": off(REAR, 22),
            "crank_arm": off(FRONT, 6) , "coupler": off(DOWN, 12), "pin_C": off(FRONT, 18), "pin_J": off(FRONT, 24),
            "drum_shell": off(UP, 52), "drum_front_plate": (0, -14, 52), "stub_W": off(REAR, 26),
            "geneva_driver": off(FRONT, 44), "handle_pin": off(FRONT, 80), "drum_spacer": (0, -4, 30),
            "geneva_wheel": off(FRONT, 66), "wheel_pin": off(FRONT, 90)}


def step_state(st):
    """visible, new and ghost instance sets for a step"""
    new = set(st["new"])
    if st.get("only") is not None:
        shown = set(st["only"])
        ghost = set(st.get("ghost", ())) - new
    else:
        shown = set(ALL) - set(st.get("hide", ()))
        ghost = shown - new
    return shown, new, ghost


def step_parts(st):
    """[(part, quantity)] used in a step, by catalog number"""
    count = {}
    for n in st["new"]:
        p = BY[n].part
        count[p.name] = count.get(p.name, 0) + 1
    return sorted(((PARTS[k], v) for k, v in count.items()), key=lambda kv: kv[0].num)


# ============================================================== balloons
def place_balloons(anchors, w, h, r):
    """anchors: [(label, (x, y))] -> [(label, anchor, balloon centre)] pushed out from the picture's centre
    and away from each other, kept inside the picture"""
    cx, cy = w / 2, h / 2
    pos = []
    for lab, (x, y) in anchors:
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy) or 1.0
        if L < 0.15 * min(w, h):
            dx, dy, L = -0.7, -0.7, 1.0
        k = 0.13 * min(w, h) + 2.4 * r
        pos.append([x + dx / L * k, y + dy / L * k])
    for _ in range(80):
        for i in range(len(pos)):
            for j in range(len(pos)):
                if i == j:
                    continue
                dx, dy = pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]
                d = math.hypot(dx, dy) or 0.01
                if d < 2.6 * r:
                    pos[i][0] += dx / d * (2.6 * r - d) / 2
                    pos[i][1] += dy / d * (2.6 * r - d) / 2
            pos[i][0] = min(max(pos[i][0], r + 4), w - r - 4)
            pos[i][1] = min(max(pos[i][1], r + 4), h - r - 4)
    return [(lab, a, tuple(p)) for (lab, a), p in zip(anchors, pos)]


# ============================================================== SolidWorks renders
def render_all():
    import guide_studio as G
    os.makedirs(FIG, exist_ok=True)
    st = G.Studio()
    st.calibrate_window(FIG)
    meta = {}
    t0 = time.time()

    def shoot(name, theta, view, shown, new, ghost, offsets=None, overrides=None, zoom=None, arrows=True,
              balloon_insts=None, margin=24, fill=0.88):
        # the explode distances below were set for RotatingDrumTolerance: scale them with the model
        offsets = {n: tuple(c * D.K for c in o) for n, o in (offsets or {}).items()}
        st.place(theta, offsets, overrides)
        st.style(shown, new, ghost)
        st.set_view(view)
        path = os.path.join(FIG, name + ".png")
        w, h, to_px = st.render(path, zoom=zoom, margin=margin, fill=fill)
        rec = dict(img=name + ".png", w=w, h=h, balloons=[], arrows=[])
        r = max(15.0, 0.022 * max(w, h))
        if balloon_insts:
            seen, anchors = set(), []
            for n in balloon_insts:
                if pnum(n) in seen:
                    continue
                seen.add(pnum(n))
                anchors.append((n, to_px([st.centre(n)])[0]))
            for n, a, b in place_balloons(anchors, w, h, r):
                part = BY[n].part
                rec["balloons"].append(dict(num=pnum(n), color=hexcol(part.color), ink=ink(part.color), anchor=a, at=b, r=r))
        if arrows and offsets:
            for n, o in offsets.items():
                if n not in new or not any(o):
                    continue
                c = st.centre(n)
                v = G.to_model(o)
                final = (c[0] - v[0], c[1] - v[1], c[2] - v[2])
                a, b = to_px([c, final])
                rec["arrows"].append(dict(frm=a, to=b))
        meta[name] = rec
        print(f"  {name}: {w} x {h}  ({time.time() - t0:.0f} s)", flush=True)
        return rec

    try:
        # cover and the assembled views for the final check
        shoot("cover", 195, "iso", set(ALL), set(ALL), set(), zoom=True)
        shoot("final_front", 195, "front", set(ALL), set(ALL), set(), zoom=True)
        # exploded overview, every part numbered
        shoot("overview", 195, "iso", set(ALL), set(ALL), set(), offsets=OVERVIEW, zoom=True, arrows=False,
              balloon_insts=ALL)
        # one thumbnail per part number
        done = set()
        for inst in INSTS:
            p = inst.part
            if p.name in done:
                continue
            done.add(p.name)
            shoot(f"part_{p.num}", 195, "iso", {inst.name}, {inst.name}, set(), zoom=True, margin=10)
        # steps
        for s in STEPS:
            shown, new, ghost = step_state(s)
            shoot(f"step_{s['key']}", s["theta"], s["view"], shown, new, ghost, offsets=s["new"],
                  zoom=True, balloon_insts=[n for n in s["new"]])
            for ins in s.get("insets", []):
                inset(st, shoot, s, ins)
        # timing sequence (front view): pin enters, mid-index, pin leaves, drum at rest with the plate at it
        lo, hi = (22.5 - D.GEN_PHASE) % 360, (157.5 - D.GEN_PHASE) % 360
        for key, th in (("t1", lo), ("t2", 14.0), ("t3", hi), ("t4", 195.0)):
            shoot(f"timing_{key}", th, "front", set(ALL), set(ALL), set(), zoom=True, margin=12)
        meta["timing"] = dict(angles=[lo, 14.0, hi, 195.0])
    finally:
        st.close()
    coupon_renders(meta)
    with open(META, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    print(f"renders done ({time.time() - t0:.0f} s)")


def turn_about(d, keep_row, pivot):
    """turn a component 180 degrees about its own axis 'keep_row' (0 x, 1 y, 2 z of the part file) through
    the part-file point pivot (m), keeping that point where it was"""
    R = [d[0:3], d[3:6], d[6:9]]
    R2 = [list(r) if k == keep_row else [-v for v in r] for k, r in enumerate(R)]
    c0 = [sum(pivot[k] * R[k][j] for k in range(3)) + d[9 + j] for j in range(3)]
    t2 = [c0[j] - sum(pivot[k] * R2[k][j] for k in range(3)) for j in range(3)]
    return R2[0] + R2[1] + R2[2] + t2 + list(d[12:])


def spin(d, deg):
    """rotate a component about its own z axis (through its origin)"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, y = d[0:3], d[3:6]
    nx = [c * a + s * b for a, b in zip(x, y)]
    ny = [-s * a + c * b for a, b in zip(x, y)]
    return nx + ny + list(d[6:])


def inset(st, shoot, s, ins):
    """close-up pictures for the steps where orientation matters"""
    k = ins["key"]
    if k.startswith("rocker"):
        ov = None
        if not ins["ok"]:
            z_mid = -(D.T["rocker_f"] / 2) * MM          # part-file z of the rocker plate's middle
            ov = {"rocker_front": lambda d: turn_about(d, 1, (0.0, 0.0, z_mid))}
        shoot(f"inset_{k}", 120, "iso_left", {"base", "rocker_front"}, {"rocker_front"}, {"base"},
              overrides=ov, zoom={"rocker_front"}, arrows=False, margin=8)
    elif k.startswith("carriage"):
        ov = None
        if not ins["ok"]:
            def at_p(d):
                d = list(d)
                d[9], d[10] = D.P[0] * MM, D.P[1] * MM
                return d
            ov = {"carriage": at_p}
        shoot(f"inset_{k}", 120, "iso_left", {"base", "carriage", "rod_P"}, {"carriage", "rod_P"}, {"base"},
              overrides=ov, zoom={"carriage", "rod_P"}, arrows=False, margin=8)
    elif k.startswith("snap"):
        shoot(f"inset_{k}", 120, "iso_left", {"rocker_front", "carriage", "pin_A_front"},
              {"pin_A_front"}, {"rocker_front", "carriage"},
              offsets={"pin_A_front": off(FRONT, 2.2)} if not ins["ok"] else None,
              zoom={"pin_A_front"}, arrows=False, margin=8)
    elif k.startswith("dkey"):
        ov = None if ins["ok"] else {"geneva_driver": lambda d: spin(d, 90.0)}
        shoot(f"inset_{k}", 195, "iso", {"crank_arm", "geneva_driver"}, {"crank_arm", "geneva_driver"}, set(),
              offsets={"geneva_driver": off(FRONT, 6)}, overrides=ov, zoom=True, arrows=False, margin=8)
    elif k.startswith("wheel"):
        th = 14.0 if ins["ok"] else 100.0
        shoot(f"inset_{k}", th, "front", {"base", "geneva_driver", "geneva_wheel"},
              {"geneva_driver", "geneva_wheel"}, {"base"}, zoom={"geneva_driver", "geneva_wheel"},
              arrows=False, margin=8)
    elif k.startswith("ribs") or k.startswith("lugs"):
        import guide_studio as G
        lugs = k.startswith("lugs")
        r, ys = (5.3 * D.K, (-1.0 * D.K, D.DRIVE_LUG_L)) if lugs else (4.6 * D.K, (0.0, D.DRUM_PLATE_T))
        ring = [G.to_model((D.W[0] + r * math.cos(math.radians(a)), D.DRUM_Y0 + y, D.W[1] + r * math.sin(math.radians(a))))
                for a in range(0, 360, 30) for y in ys]
        shown = {"geneva_wheel", "drum_spacer"} if lugs else {"drum_front_plate"}
        shoot(f"inset_{k}", s["theta"], "rear_iso" if lugs else "iso", shown, shown, set(),
              zoom={"pts": ring}, fill=0.92, arrows=False, margin=8)
    elif k.startswith("wpin"):
        shoot(f"inset_{k}", 14.0, "iso", {"geneva_wheel", "wheel_pin", "drum_front_plate", "drum_spacer"},
              {"wheel_pin"}, {"geneva_wheel", "drum_front_plate", "drum_spacer"},
              offsets={"wheel_pin": off(FRONT, 2.5)} if not ins["ok"] else None,
              zoom={"wheel_pin"}, fill=0.45, arrows=False, margin=8)


def coupon_renders(meta):
    """the three tolerance-test prints, each rendered on its own"""
    import pythoncom
    import win32com.client
    import build_solidworks as B
    import guide_studio as G
    sw = B.connect()
    e = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    w = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    for name, view in (("coupon_holes", "*Front"), ("coupon_tab", "*Front"), ("coupon_pegs", "*Isometric")):
        p = PARTS[name]
        path = os.path.join(B.DIR_PARTS, f"{p.file}.SLDPRT")
        m = sw.OpenDoc6(path, 1, 1 | 2, "", e, w)
        try:
            B.view_setup(m)
            m.ShowNamedView2(view, -1)
            G.P(m, "ViewZoomtofit2")
            out = os.path.join(FIG, f"coupon_{p.num}.png")
            raw = out[:-4] + "_raw.png"
            m.SaveAs3(raw, 0, 1)
            import pngio
            wd, ht, ch, pix = pngio.read_png(raw)
            box, _ = G.whiten(wd, ht, ch, pix)
            nw, nh, outpix, _ = G.crop(wd, ht, ch, pix, box, 10)
            pngio.write_png(out, nw, nh, 3, outpix)
            os.remove(raw)
            meta[f"coupon_{p.num}"] = dict(img=os.path.basename(out), w=nw, h=nh)
        finally:
            sw.CloseDoc(G.P(m, "GetTitle"))


# ============================================================== pages
CSS = """
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "Segoe UI", system-ui, sans-serif; color: #1d232a; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { width: 297mm; height: 210mm; position: relative; overflow: hidden; padding: 11mm 13mm 12mm; page-break-after: always; break-after: page; }
.page:last-child { page-break-after: auto; break-after: auto; }
footer { position: absolute; left: 13mm; right: 13mm; bottom: 5mm; display: flex; justify-content: space-between; font-size: 7.5pt; color: #8a939c; border-top: 0.3mm solid #e3e6e9; padding-top: 1.5mm; }
h1 { font-size: 30pt; margin: 0 0 2mm; letter-spacing: -0.5pt; }
h2 { font-size: 17pt; margin: 0; }
h3 { font-size: 11pt; margin: 0 0 2mm; text-transform: uppercase; letter-spacing: 0.6pt; color: #5b6570; }
p { margin: 0; font-size: 10.5pt; line-height: 1.38; }
.head { display: flex; gap: 5mm; align-items: center; margin-bottom: 4mm; }
.no { flex: none; width: 15mm; height: 15mm; border-radius: 50%; background: #1d232a; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 20pt; font-weight: 700; }
.head p { color: #3c4651; max-width: 205mm; }
.fig { position: relative; display: inline-block; line-height: 0; }
.fig img { display: block; }
.fig svg { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: visible; }
.step .main { position: absolute; left: 13mm; right: 13mm; top: 33mm; bottom: 14mm; }
.step .bigfig { position: absolute; left: 0; top: 0; right: 62mm; bottom: 0; display: flex; align-items: center; justify-content: center; }
.step .bigfig img { max-width: 208mm; max-height: 158mm; }
.need { position: absolute; right: 0; top: 0; width: 58mm; border: 0.35mm solid #d6dbe0; border-radius: 3mm; padding: 3mm; background: #fafbfc; }
.need .item { display: flex; align-items: center; gap: 2.5mm; margin: 1.6mm 0; }
.need .item img { width: 15mm; height: 12mm; object-fit: contain; }
.need .qty { font-weight: 700; font-size: 11pt; margin-left: auto; }
.need .nm { font-size: 8pt; color: #4b5560; line-height: 1.2; }
.badge { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 6.4mm; height: 6.4mm; border-radius: 50%; font-weight: 700; font-size: 8.5pt; border: 0.35mm solid #1d232a; }
.insets { position: absolute; right: 0; bottom: 0; width: 58mm; display: flex; flex-direction: column; gap: 2.5mm; }
.inset { position: relative; border: 0.45mm solid #2e9d4f; border-radius: 2.5mm; padding: 1.5mm; background: #fff; }
.inset.bad { border-color: #d2423b; }
.inset img { width: 100%; height: 30mm; object-fit: contain; display: block; }
.inset .mark { position: absolute; left: 1.5mm; top: 1mm; font-size: 15pt; font-weight: 800; color: #2e9d4f; }
.inset.bad .mark { color: #d2423b; }
.inset .cap { font-size: 8pt; text-align: center; color: #3c4651; margin-top: 0.8mm; line-height: 1.15; }
table { border-collapse: collapse; width: 100%; font-size: 8.6pt; }
th, td { text-align: left; padding: 1.1mm 1.6mm; border-bottom: 0.25mm solid #e3e6e9; vertical-align: middle; }
th { font-size: 7.5pt; text-transform: uppercase; letter-spacing: 0.4pt; color: #6b7580; }
.cols { display: flex; gap: 8mm; }
.muted { color: #6b7580; }
.hwrow { display: flex; align-items: center; gap: 4mm; margin: 4mm 0; }
.hwlabel { width: 52mm; font-size: 9pt; }
.pin { position: relative; flex: none; }
.pin i { position: absolute; border: 0.15mm solid #2b3036; box-sizing: border-box; }
.pin b { position: absolute; background: #fff; }
.ruler { position: relative; height: 7mm; width: 50mm; border-bottom: 0.3mm solid #1d232a; }
.ruler i { position: absolute; bottom: 0; width: 0.25mm; background: #1d232a; }
.tiny { font-size: 8pt; }
.timing { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm 10mm; margin-top: 1mm; }
.timing figure { margin: 0; text-align: center; }
.timing img { width: 100%; height: 60mm; object-fit: contain; }
.timing figcaption { font-size: 9pt; color: #3c4651; line-height: 1.3; margin-top: 1mm; }
.ov-fig img { max-width: 148mm; max-height: 166mm; }
.final-fig img { max-width: 112mm; max-height: 150mm; }
.parts td { padding: 0.8mm 1.4mm; font-size: 8.4pt; }
.tnum { display: inline-flex; width: 5.5mm; height: 5.5mm; border-radius: 50%; background: #1d232a; color: #fff; align-items: center; justify-content: center; font-weight: 700; font-size: 8pt; margin-right: 1mm; }
.cover-fig img { max-width: 175mm; max-height: 120mm; }
.kv { font-size: 9.5pt; line-height: 1.6; }
.kv div { display: flex; }
.kv b { flex: none; width: 38mm; color: #5b6570; font-weight: 600; }
ul { margin: 1mm 0 0 4mm; padding: 0; font-size: 9.6pt; line-height: 1.45; }
ul.check { list-style: none; margin-left: 0; }
ul.check li::before { content: "\\2610"; font-size: 12pt; margin-right: 2mm; color: #1d232a; }
"""


def svg_overlay(rec):
    w, h = rec["w"], rec["h"]
    out = [f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">',
           '<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
           '<path d="M0,0 L10,5 L0,10 z" fill="#1d232a"/></marker></defs>']
    sw_ = max(2.0, 0.0028 * max(w, h))
    for a in rec.get("arrows", []):
        (x0, y0), (x1, y1) = a["frm"], a["to"]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 12:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        x0, y0 = x0 + ux * L * 0.18, y0 + uy * L * 0.18
        x1, y1 = x1 - ux * L * 0.12, y1 - uy * L * 0.12
        out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#ffffff" stroke-width="{sw_ * 3:.1f}" stroke-linecap="round"/>')
        out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#1d232a" stroke-width="{sw_:.1f}" '
                   f'stroke-dasharray="{sw_ * 4:.1f} {sw_ * 2.5:.1f}" marker-end="url(#ah)"/>')
    for b in rec.get("balloons", []):
        (ax, ay), (bx, by), r = b["anchor"], b["at"], b["r"]
        out.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#1d232a" stroke-width="{sw_ * 0.8:.1f}"/>')
        out.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{sw_ * 1.4:.1f}" fill="#1d232a"/>')
        out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r:.1f}" fill="{b["color"]}" stroke="#1d232a" stroke-width="{sw_ * 0.9:.1f}"/>')
        out.append(f'<text x="{bx:.1f}" y="{by:.1f}" text-anchor="middle" dominant-baseline="central" font-family="Segoe UI, sans-serif" '
                   f'font-weight="700" font-size="{r * 1.05:.1f}" fill="{b["ink"]}">{b["num"]}</text>')
    out.append("</svg>")
    return "".join(out)


def fig_html(meta, name, rel, overlay=True, style=""):
    rec = meta[name]
    return (f'<div class="fig" style="{style}"><img src="{rel}figures/{rec["img"]}">'
            + (svg_overlay(rec) if overlay else "") + "</div>")


def badge(part):
    return (f'<span class="badge" style="background:{hexcol(part.color)};color:{ink(part.color)}">'
            f'{part.num.lstrip("0") if part.num[0] != "T" else part.num}</span>')


def footer(n, total):
    return (f'<footer><span>DrumToleranceFix &middot; assembly guide</span>'
            f'<span>page {n} of {total}</span></footer>')


def stl_of(part):
    return f"{part.file}_x{part.qty + part.spares}.STL"


def page_cover(meta, rel):
    env = json.load(open(os.path.join(HERE, "check_report.json"), encoding="utf-8"))["envelope"]["size"]
    kit = [p for p in PARTS.values() if not p.num.startswith("T")]
    spares = sum(p.spares for p in kit)
    return f"""
<section class="page">
  <div class="cols" style="height:100%;align-items:center">
    <div style="width:95mm">
      <h3>Assembly guide</h3>
      <h1>Rotating drum</h1>
      <p style="font-size:12pt;color:#3c4651;margin-bottom:6mm">A hand-cranked Geneva drum with a transfer plate, made to 3D print and fit in a
      400 &times; 250 &times; 250 mm box: {D.K:g} times the first print, with the plate now meeting the drum face and the
      handle {D.FINGER_CLEAR:.0f} mm clear of the table.</p>
      <div class="kv">
        <div><b>Size (moving)</b>{env[0]:.0f} &times; {env[1]:.0f} &times; {env[2]:.0f} mm</div>
        <div><b>Printed parts</b>{len(kit)} kinds, {sum(p.qty for p in kit)} pieces (+{spares} spare pins)</div>
        <div><b>Bought parts</b>none: every part is printed</div>
        <div><b>Time</b>about 30 minutes to assemble</div>
        <div><b>Steps</b>{len(STEPS)}</div>
      </div>
      <p class="tiny muted" style="margin-top:8mm">Every picture is drawn from the SolidWorks model. Balloon numbers
      and colours match the parts list on the next page and the STL file names.</p>
    </div>
    <div class="cover-fig" style="flex:1;text-align:center">{fig_html(meta, "cover", rel, overlay=False)}</div>
  </div>
</section>"""


def page_overview(meta, rel):
    rows = []
    for name, p in sorted(PARTS.items(), key=lambda kv: kv[1].num):
        if p.num.startswith("T"):
            continue
        q = f"{p.qty}" + (f" +{p.spares}" if p.spares else "")
        short = re.sub(r"\s*\([^)]*\)", "", p.title)          # the parenthetical details are in the README
        rows.append(f"<tr><td>{badge(p)}</td><td>{html.escape(short)}</td><td>{q}</td>"
                    f"<td class='tiny muted'>{stl_of(p) if p.printed else 'bought'}</td></tr>")
    rows.append("<tr><td><span class='badge' style='background:#f2cf63'>T0</span></td><td>Tolerance test, pieces T1&ndash;T3 "
                "(page 4)</td><td>1</td><td class='tiny muted'>T0_tolerance_test_x1.STL</td></tr>")
    return f"""
<section class="page">
  <div class="head"><div><h3>Parts</h3><h2>Everything, exploded</h2></div></div>
  <div class="cols">
    <div class="ov-fig" style="flex:1;display:flex;justify-content:center;align-items:flex-start">{fig_html(meta, "overview", rel, style="")}</div>
    <div style="width:112mm">
      <table class="parts"><tr><th>No.</th><th>Part</th><th>Qty</th><th>STL file</th></tr>{''.join(rows)}</table>
      <p class="tiny muted" style="margin-top:2mm">+1: a spare of each snap pin, already in the STL. Every part is printed,
      and each STL already lies on its print face. There is no 14: the drive pin is printed with the driver (13).</p>
    </div>
  </div>
</section>"""


def ruler():
    ticks = "".join(f'<i style="left:{k}mm;height:{3.5 if k % 10 == 0 else (2.5 if k % 5 == 0 else 1.5)}mm"></i>' for k in range(0, 51))
    return f'<div class="ruler">{ticks}</div>'


def pin_drawing(part):
    """side view of a printed pin at 1:1 (CSS mm), from its features: head, shank, lip and lead-in, with the
    split it flexes on shown as a slit"""
    segs = [(f.z0, f.z1, f.shapes[0].r) for f in part.features if f.op == "boss" and f.shapes[0].kind == "circle"]
    length, rmax = max(z1 for _, z1, _ in segs), max(r for _, _, r in segs)
    out = [f'<div class="pin" style="width:{length:.2f}mm;height:{2 * rmax:.2f}mm">']
    for z0, z1, r in segs:
        out.append(f'<i style="left:{z0:.2f}mm;width:{z1 - z0:.2f}mm;top:{rmax - r:.2f}mm;height:{2 * r:.2f}mm;'
                   f'background:{hexcol(part.color)}"></i>')
    for f in part.features:
        if f.op == "cut" and f.label == "split":
            x0, _, x1, _ = f.shapes[0].bbox()
            out.append(f'<b style="left:{f.z0:.2f}mm;width:{min(f.z1, length) - f.z0:.2f}mm;top:{rmax - (x1 - x0) / 2:.2f}mm;'
                       f'height:{x1 - x0:.2f}mm"></b>')
    return "".join(out) + "</div>"


def page_pins(meta, rel):
    rows = []
    for name in ("rod_P", "snap_pin", "crank_pin", "stub_axle", "wheel_pin", "handle_pin"):
        p = PARTS[name]
        length = max(f.z1 for f in p.features)
        rows.append(f'<div class="hwrow"><div class="hwlabel">{badge(p)} {html.escape(re.sub(r"[(].*[)]", "", p.title).strip())} '
                    f'&times;{p.qty}{f" +{p.spares}" if p.spares else ""}<br><span class="tiny muted">{length:.1f} mm long</span></div>'
                    f'{pin_drawing(p)}</div>')
    return f"""
<section class="page">
  <div class="head"><div><h3>Before you start</h3><h2>Printed pins at 1 : 1 and tools</h2></div></div>
  <div class="cols">
    <div style="flex:1">
      <p class="muted" style="margin-bottom:3mm">Print this page at 100 % (no "fit to page"): the ruler must measure exactly 50 mm.
      Lay each printed pin on its drawing to check it. Nothing is bought: these pins replace the steel rods, dowels and
      screw of the earlier version.</p>
      <div class="hwrow"><div class="hwlabel">Ruler, 50 mm</div>{ruler()}</div>
      {''.join(rows)}
      <p class="tiny muted" style="margin-top:4mm">Each pin prints lying on its flat, which also cuts its head into a D. The D heads of
      rod P (04) and the stub axle (15) fit D-shaped recesses, so they only go in one way: that keeps the flat
      away from where the pin carries its load. The slit lets the split end squeeze through and spring out behind its hole.</p>
    </div>
    <div style="width:92mm">
      <h3>Tools</h3>
      <ul>
        <li>Flush cutters and a hobby knife (brims, stringing)</li>
        <li>{D.ROD_P_HOLE:.1f} and {D.HOLE_PIN:.1f} mm drills turned by hand; a round file or sandpaper on a dowel for the {D.HOLE_HUB:.1f} and {D.HOLE_ROCK:.1f} mm hub holes (to clean holes)</li>
        <li>Small flat needle file</li>
        <li>Tweezers or small pliers, to squeeze a snap lip if a pin has to come out</li>
        <li>Optional: dry PTFE lube</li>
      </ul>
      <h3 style="margin-top:6mm">Print settings</h3>
      <ul>
        <li>PLA (PETG is better for the snap pins), 0.4 mm nozzle</li>
        <li>0.2 mm layers; 0.12&ndash;0.16 mm for the pins, wheel and driver</li>
        <li>3 walls (1.2 mm), 25 % infill; 100 % for every pin, rod P, the links, the hubs, the drum plate and the driver</li>
        <li>Every STL is already on its print face, with no supports, except the driver (13): its handle arm hangs
        about 21 mm over air, so give it supports under the arm only</li>
        <li>Brim on the carriage and the base (tall, thin)</li>
      </ul>
    </div>
  </div>
</section>"""


COUPON_ROWS = [
    ("T1", f"{D.DRIVE_PIN_HOLE:.1f} hole (first row)", "spare row: the locating fit printed vertical (T2's first row is the one used)", "-"),
    ("T1", f"snap pin hole ({D.HOLE_PIN:.1f}, {D.PIN_STACK:.0f} mm thick)", "every pivot pin (06); the drum on its stub axle (15)",
     "the spare snap pin clicks in and turns freely; the stub axle turns freely"),
    ("T1", f"wheel pin hole ({D.WHEEL_PIN_HOLE:.1f})", "wheel pin (16) through the wheel and the drum plate's catch",
     "the spare wheel pin slides in and its lip clicks out the far side"),
    ("T1", "D socket", "crank handle on the crank arm's D key", "T3's D key slides in without play"),
    ("T1", f"rib notch ({D.DRIVE_NOTCH_W:.1f} wide, last row)", "the drum plate's ribs between the wheel's lugs",
     "T3's rib slides in without play"),
    ("T2", f"locating hole ({D.ROD_P_HOLE:.1f}, horizontal)", "rod P (04) and the stub axle (15) in the base",
     "the pin goes in with a light push and sits snug"),
    ("T2", f"slot width ({D.ROD_P_SLOT:.1f}, horizontal)", "rod P in the carriage slots", "rod P slides freely"),
    ("T2", f"hub bearing ({D.HOLE_HUB:.1f}, horizontal)", "crank and wheel hubs, rear rocker's hub", f"T3's {D.HUB_D:.0f} mm peg turns freely"),
    ("T2", f"big hub bearing ({D.HOLE_ROCK:.1f}, horizontal)", "front rocker's hub in the front post", f"T3's {D.ROCK_HUB_D:.0f} mm peg turns freely"),
]


def page_prep(meta, rel):
    rows = "".join(f"<tr><td><b>{c}</b></td><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td class='muted'>{html.escape(d)}</td></tr>"
                   for c, a, b, d in COUPON_ROWS)
    figs = "".join(f'<div style="text-align:center"><img src="{rel}figures/{meta[k]["img"]}" style="height:30mm;max-width:60mm;object-fit:contain"><div class="tiny muted">{k.split("_")[1]}</div></div>'
                   for k in ("coupon_T1", "coupon_T2", "coupon_T3") if k in meta)
    return f"""
<section class="page">
  <div class="head"><div class="no">0</div><div><h2>Print the test first, then clean the parts</h2>
  <p>Print <b>T0_tolerance_test_x1.STL</b> (the three test pieces below in one job). In every row the left hole is 0.1 mm
  smaller than the design, the middle one (notch) is the design size, the right one 0.1 mm bigger.</p></div></div>
  <div style="display:flex;gap:6mm;justify-content:center;margin:1mm 0 3mm">{figs}</div>
  <table><tr><th>Piece</th><th>Row</th><th>Used for</th><th>Good fit</th></tr>{rows}</table>
  <p class="tiny" style="margin-top:3mm"><b>Print the small pins with it</b> (06, 15, 16 and rod P) and try them in their rows.
  The crank handle's D socket is the size of the <b>left</b> D socket on T1 (snug, so the handle can't tilt). The wheel's lugs sit
  between the drum plate's ribs just as snugly (0.05 mm a side, T1's last row): if the wheel won't drop in, take a file lightly along the ribs' sides.
  <b>If the middle hole is too tight</b>, drill or ream the real parts to the middle size ({D.ROD_P_HOLE:.1f}, {D.HOLE_PIN:.1f}, {D.HOLE_HUB:.1f}, {D.HOLE_ROCK:.1f} mm) or set your slicer's
  hole/XY compensation by the difference. <b>If a {D.ROD_P_HOLE:.1f} locating hole is a little loose</b>, that is fine: heads, D recesses and snap lips
  hold every pin, never the fit. Remove brims, cut stringing, and run the drill through every round hole by hand before you start.</p>
</section>"""


def page_step(meta, rel, i, s):
    parts = "".join(
        f'<div class="item">{badge(p)}<img src="{rel}figures/{meta["part_" + p.num]["img"]}"><span class="nm">{html.escape(p.title)}</span>'
        f'<span class="qty">&times;{q}</span></div>' for p, q in step_parts(s))
    insets = "".join(
        f'<div class="inset {"ok" if ins["ok"] else "bad"}"><span class="mark">{"&#10003;" if ins["ok"] else "&#10007;"}</span>'
        f'<img src="{rel}figures/{meta["inset_" + ins["key"]]["img"]}"><div class="cap">{html.escape(ins["label"])}</div></div>'
        for ins in s.get("insets", []))
    return f"""
<section class="page step">
  <div class="head"><div class="no">{i}</div><div><h2>{html.escape(s["title"])}</h2><p>{html.escape(s["text"])}</p></div></div>
  <div class="main">
    <div class="bigfig">{fig_html(meta, "step_" + s["key"], rel)}</div>
    <aside class="need"><h3>Parts</h3>{parts}</aside>
    <div class="insets">{insets}</div>
  </div>
</section>"""


def page_timing(meta, rel):
    a = meta["timing"]["angles"]
    caps = [f"<b>Pin enters a slot</b> (crank {a[0]:.0f}&deg;): the drum starts to turn while the plate swings down.",
            f"<b>Mid-turn</b> (crank {a[1]:.0f}&deg;): pin points at the drum axle, plate flat on the platform.",
            f"<b>Pin leaves</b> (crank {a[2]:.0f}&deg;): the drum has turned 45&deg; and the crescent locks it.",
            f"<b>Drum at rest</b> (crank {a[3]:.0f}&deg;): the plate stands up against a flat of the drum."]
    figs = "".join(f'<figure><img src="{rel}figures/{meta["timing_t" + str(k + 1)]["img"]}"><figcaption><span class="tnum">{k + 1}</span>{c}</figcaption></figure>'
                   for k, c in enumerate(caps))
    return f"""
<section class="page">
  <div class="head"><div class="no">&#8635;</div><div><h2>How the timing works</h2>
  <p>You can't assemble it out of time: the D key fixes the pin to the crank, and the wheel's 4 lugs let the drum go on 4 ways, all
  alike for an octagon. Every turn of the handle the drum turns one face (45&deg;), and it is always still when the plate reaches it.</p></div></div>
  <div class="timing">{figs}</div>
  <p class="tiny muted" style="margin-top:4mm">Seen from the front. Crank angle is measured at the crank arm's pin, counter-clockwise from
  pointing right. The drum turns during 135&deg; of each crank turn and rests for 225&deg;.</p>
</section>"""


def page_final(meta, rel):
    rows = [("Stiff all the way round", "hub holes in the posts or the snap-pin holes print small",
             f"clean the {D.HOLE_HUB:.1f} and {D.HOLE_ROCK:.1f} mm hub holes and run the {D.HOLE_PIN:.1f} mm drill through by hand; "
             "check every pin's head is in its recess"),
            ("Stiff at one point each turn", "two parts rub at that crank angle",
             "turn slowly to the spot and look for the shiny mark; trim or sand it (often a brim edge)"),
            ("Drum jams as the pin enters", "Geneva slot or pin tight, or a burr at the slot mouth",
             f"file the slot mouth; slot should pass the {D.GEN_SLOT_W:.1f} mm drill"),
            ("Carriage sticks on rod P", f"slot narrower than {D.ROD_P_SLOT:.1f} mm", f"run the {D.ROD_P_SLOT:.1f} mm drill along the slot"),
            ("Drum wobbles front to back", "wheel pin not clicked home", "push the wheel pin until it clicks; its head sits flat on the wheel"),
            ("Wheel pin won't click", "the wheel's lugs sit on the drum plate's ribs", f"turn the drum until the wheel drops {D.DRIVE_LUG_L:.0f} mm further in"),
            ("Plate stops short of the drum face", "a snap pin at A or J not clicked home",
             f"push the pins home: the plate stops {D.PLATE_DRUM_GAP} mm from the face in the model and the joints' play closes it"),
            ("Handle pin won't click", "the handle isn't fully on the D key",
             "push the handle home, flat on flat, then the pin; it clicks into a pocket in the back of the crank arm"),
            ("A pin pops out", "lip broke or pin printed in the wrong orientation",
             "print the spare lying on its flat; PETG holds better")]
    trs = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f"""
<section class="page">
  <div class="head"><div class="no">&#10003;</div><div><h2>Final check</h2>
  <p>Turn the handle slowly through three full turns. It should run evenly, the drum should click round one face per turn, and the
  plate should come up flat to the drum and go down flat onto the platform.</p></div></div>
  <div class="cols">
    <div class="final-fig" style="width:112mm;text-align:center">{fig_html(meta, "final_front", rel, overlay=False, style="")}</div>
    <div style="flex:1"><h3>If something binds</h3>
      <table><tr><th>What you feel</th><th>Usual cause</th><th>Fix</th></tr>{trs}</table>
      <h3 style="margin-top:7mm">Done when</h3>
      <ul class="check">
        <li>All four snap pins have clicked and their heads sit in their recesses</li>
        <li>Rod P, the stub axle, the wheel pin and the handle pin have clicked; their heads sit flat</li>
        <li>The handle can't be pulled off the crank, and the crank arm doesn't rock on its hub</li>
        <li>The handle goes round three times with no tight spot</li>
        <li>Between index moves the drum is locked: it won't turn by hand (only a degree or two of play)</li>
        <li>The drum turns every time the wheel does, without slipping</li>
        <li>The plate stands flat against a drum face, then lies flat on the platform</li>
      </ul></div>
  </div>
</section>"""


SWAP = [
    "Turn the handle until its drive pin points up at the wheel's centre (the knob points down), as in step 10.",
    "Pull the wheel pin (16) out by its head. Its lip has to squeeze back through the drum plate's catch; if it won't come, "
    "reach in through a drum window with tweezers and pinch its split end. If the lip breaks, use the spare.",
    "Slide the Geneva wheel straight forward off the drive pin and out of the front post. The spacer (9) drops free: keep it.",
    "Turn the handle until the knob points left, toward the carriage: the crank arm's pin is then at the bottom, out of the way.",
    "Reach in through a drum window and push the old drum plate about 3 mm forward, off the shell, then lift it straight up "
    "between the front post and the drum. The drum stays on its stub axle.",
    "Lower the new plate (8) into the same place, spigot and catch toward the drum, and push it onto the shell, octagon to "
    "octagon, until it sits flat.",
    "Do step 10 with the new wheel (10) and the same spacer (its lugs drop between the new plate's ribs), then step 11 with "
    "the same wheel pin.",
]


def page_swap(meta, rel):
    items = "".join(f"<li>{html.escape(t)}</li>" for t in SWAP)
    figs = "".join(f'<figure style="margin:0;text-align:center"><img src="{rel}figures/{meta["inset_" + k]["img"]}" '
                   f'style="height:52mm;max-width:80mm;object-fit:contain"><figcaption class="tiny muted">{c}</figcaption></figure>'
                   for k, c in (("ribs_ok", "new drum plate (8): 4 ribs in the centre hole"),
                                ("lugs_ok", "new Geneva wheel (10): 4 lugs on the hub's end, seen from behind")))
    return f"""
<section class="page">
  <div class="head"><div class="no">&#8644;</div><div><h2>Built the earlier version? Swap in the new 8 and 10</h2>
  <p>On the earlier version the drum could slip on the Geneva wheel: its octagon key was rounded to pass through the front post and
  turned freely in the drum plate's socket. Reprint only <b>08_drum_front_plate_x1.STL</b> and <b>10_geneva_wheel_x1.STL</b>; every other
  part, the wheel pin and the spacer included, stays.</p></div></div>
  <div class="cols">
    <div style="flex:1"><h3>Swap them in</h3><ol style="margin:1mm 0 0 5mm;padding:0;font-size:9.8pt;line-height:1.5">{items}</ol></div>
    <div style="width:90mm;display:flex;flex-direction:column;gap:5mm">{figs}</div>
  </div>
</section>"""


def build_pages(meta):
    """all pages as one HTML (for the PDF) and one HTML per page (for the screenshots)"""
    pages = [("cover", page_cover), ("parts", page_overview), ("pins", page_pins), ("prep", page_prep)]
    pages += [(f"step{i}", (lambda m, r, i=i, s=s: page_step(m, r, i, s))) for i, s in enumerate(STEPS, 1)]
    pages += [("timing", page_timing), ("final", page_final)]
    total = len(pages)
    os.makedirs(PAGES, exist_ok=True)
    head = f'<!doctype html><html><head><meta charset="utf-8"><title>Rotating drum assembly guide</title><style>{CSS}</style></head><body>'
    full = [head]
    singles = []
    for n, (key, fn) in enumerate(pages, 1):
        body = fn(meta, "").replace("</section>", footer(n, total) + "</section>", 1)
        full.append(body)
        single = os.path.join(PAGES, f"page_{n:02d}_{key}.html")
        with open(single, "w", encoding="utf-8") as fh:
            fh.write(head.replace("<title>", "<base href='../'><title>") + body + "</body></html>")
        singles.append(single)
    full.append("</body></html>")
    out = os.path.join(GUIDE, "ASSEMBLY_GUIDE.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("".join(full))
    return out, singles, pages


def edge(*args):
    prof = os.path.join(os.environ.get("TEMP", HERE), "rdt_edge_profile")
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions",
           f"--user-data-dir={prof}", "--virtual-time-budget=8000", *args]
    subprocess.run(cmd, capture_output=True, timeout=180)


def publish(meta):
    out, singles, pages = build_pages(meta)
    pdf = os.path.join(HERE, "ASSEMBLY_GUIDE.pdf")
    if os.path.exists(pdf):
        os.remove(pdf)
    edge("--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={pdf}", "file:///" + out.replace("\\", "/"))
    print("PDF:", pdf, os.path.exists(pdf) and os.path.getsize(pdf))
    shots = []
    for s in singles:
        png = s[:-5] + ".png"
        edge("--hide-scrollbars", "--force-device-scale-factor=1.5", "--window-size=1123,794", f"--screenshot={png}",
             "file:///" + s.replace("\\", "/"))
        shots.append(png)
    write_markdown(shots, pages)


def write_markdown(shots, pages):
    titles = {"cover": "Rotating drum", "parts": "Parts", "pins": "Printed pins at 1:1 and tools",
              "prep": "Print the test first, then clean the parts", "timing": "How the timing works", "final": "Final check",
              "swap": "Built the earlier version? Swap in the new 8 and 10"}
    lines = ["# Rotating drum: assembly guide", "",
             "The same pages as `ASSEMBLY_GUIDE.pdf`. Print the PDF at 100 % so the pin drawings are 1:1. Every part is printed.", ""]
    for (key, _), png in zip(pages, shots):
        rel = os.path.relpath(png, HERE).replace("\\", "/")
        if key.startswith("step"):
            s = STEPS[int(key[4:]) - 1]
            lines += [f"## Step {key[4:]}: {s['title']}", "", s["text"], ""]
        else:
            lines += [f"## {titles[key]}", ""]
            if key == "swap":
                lines += ["Reprint only `08_drum_front_plate_x1.STL` and `10_geneva_wheel_x1.STL`; the wheel pin, the spacer "
                          "and every other part stay.", ""] + [f"{n}. {t}" for n, t in enumerate(SWAP, 1)] + [""]
        lines += [f"![{key}]({rel})", ""]
    with open(os.path.join(HERE, "ASSEMBLY_GUIDE.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


if __name__ == "__main__":
    if "--pages" not in sys.argv:
        render_all()
    with open(META, encoding="utf-8") as fh:
        publish(json.load(fh))
