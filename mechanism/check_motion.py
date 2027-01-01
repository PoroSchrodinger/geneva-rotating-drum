"""DrumToleranceFix - motion and clearance check.

Turns the crank through a full revolution and checks, from the same geometry the SolidWorks build
uses (design.py):
  * linkage: Grashof, transmission angle, slot travel, swing angles, timing vs the Geneva drive
  * every pair of parts that share a Y layer: minimum clearance in the XZ plane (negative = overlap).
    Parts that shouldn't touch must stay MIN_CLEAR apart; running fits (RUNNING) must never overlap;
    designed contacts (JOINTS) are skipped
  * neighbouring layers that overlap in the front view: front-to-back gap at least PLAY
  * overall envelope against the 400 x 250 x 250 mm box less 2 mm on each side
  * the review points, each proved on RotatingDrumTolerance (must fail) and this design (must pass): the
    transfer plate reaches the drum face (and still lands on the platform), the crank handle leaves FINGER_CLEAR
    above the table; plus a scale audit of every constant, the timing against the old design and the print bed
  * the drive from the Geneva wheel to the drum: each joint turned inside its mate until it locks, and the
    strength of the wheel's lugs, the drum plate's ribs and the hub tube with the drum jammed
Writes check_report.txt and check_report.json next to this script.
Usage:  python check_motion.py
"""
import json
import math
import os
import time

import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 0.25          # boundary sample spacing, mm
NEAR = 3.0           # distances above this are reported as ">= NEAR"


# ============================================================== part boundaries (local)
class Slab:
    def __init__(self, z0, z1, pts):
        self.z0, self.z1, self.zm, self.pts = z0, z1, 0.5 * (z0 + z1), pts
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.cx, self.cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
        self.rad = max(math.hypot(x - self.cx, y - self.cy) for x, y in pts)


def part_slabs(part):
    zs = sorted({f.z0 for f in part.features} | {f.z1 for f in part.features})
    out = []
    eps = 0.03
    for z0, z1 in zip(zs, zs[1:]):
        zm = 0.5 * (z0 + z1)
        active = [f for f in part.features if f.z0 < zm < f.z1]
        if not any(f.op == "boss" for f in active):
            continue
        pts = []
        for f in active:
            for s in f.shapes:
                for x, y, nx, ny in s.boundary(STEP):
                    if part.inside(x - eps * nx, y - eps * ny, zm) != part.inside(x + eps * nx, y + eps * ny, zm):
                        pts.append((x, y))
        if pts:
            out.append(Slab(z0, z1, pts))
    return out


# ============================================================== clearance between two placed slabs
def to_global(inst, pts, placed):
    phi, tx, tz = placed
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    f = -1.0 if inst.flip else 1.0
    return [(tx + c * x - s * f * y, tz + s * x + c * f * y) for x, y in pts]


def grid_of(pts, cell):
    g = {}
    for p in pts:
        g.setdefault((int(math.floor(p[0] / cell)), int(math.floor(p[1] / cell))), []).append(p)
    return g


def nearest(g, cell, p, rmax):
    cx, cy = int(math.floor(p[0] / cell)), int(math.floor(p[1] / cell))
    best = rmax
    for i in range(cx - 1, cx + 2):
        for j in range(cy - 1, cy + 2):
            for q in g.get((i, j), ()):
                d = math.hypot(p[0] - q[0], p[1] - q[1])
                if d < best:
                    best = d
    return best


def inside_inst(inst, slab, placed, X, Z):
    x, y = inst.to_local(X, Z, placed)
    return inst.part.inside(x, y, slab.zm)


def clearance(ia, sa, pa, ga, grid_a, ib, sb, pb, gb, grid_b):
    """signed min distance between two placed slabs: >0 gap, <0 penetration depth (approx.),
    None if the gap is >= NEAR everywhere"""
    pos, neg = NEAR, 0.0
    for pts, grid_o, io, so, po in ((ga, grid_b, ib, sb, pb), (gb, grid_a, ia, sa, pa)):
        for k, p in enumerate(pts):
            d = nearest(grid_o, NEAR, p, NEAR)
            if (d < 1.0 or k % 15 == 0) and inside_inst(io, so, po, *p):
                neg = min(neg, -max(d, 1e-4))
            elif d < pos:
                pos = d
    if neg < 0:
        return neg
    return None if pos >= NEAR else pos


# ============================================================== kinematics report
def kinematics():
    O, M = D.O, D.M
    g = math.dist(O, M)
    links = dict(ground_OM=g, crank=D.R_CRANK, coupler=D.L_COUPLER, rocker_MJ=D.R_ROCK_J)
    v = sorted(links.values())
    grashof = (v[1] + v[2]) - (v[0] + v[3])
    rows = [D.solve(t / 4.0) for t in range(0, 1440)]
    mu = min(rows, key=lambda r: r["mu"])
    pa_min, pa_max = min(r["pa"] for r in rows), max(r["pa"] for r in rows)
    vert = min(rows, key=lambda r: r["psi"])
    horz = max(rows, key=lambda r: r["psi"])
    slot_lo, slot_hi = D.BAR_SLOT
    # plate corners and end walls (bar frame) vs drum while the drum turns
    corners = [(s, n) for s in (D.WALL_S0, D.PLATE_S[1]) for n in (-D.PLATE_H / 2, D.PLATE_H / 2)]
    clear_index = math.inf
    for r in rows:
        if not D.in_index(r["theta"]):
            continue
        c, s_ = math.cos(math.radians(r["psi"])), math.sin(math.radians(r["psi"]))
        for s, n in corners:
            X, Z = r["A"][0] + c * s - s_ * n, r["A"][1] + s_ * s + c * n
            clear_index = min(clear_index, math.dist((X, Z), D.W) - D.DRUM_CORNER_R)
    # the plate's outer face (both corners), closest over the drum's rest and lowest over the whole turn
    rest = [t / 20.0 for t in range(7200) if not D.in_index(t / 20.0)]
    gap_drum = (D.W[0] - D.DRUM_APO) - D.plate_face_extreme(D.BAR_END, 0, rest)
    gap_platform = D.plate_face_extreme(D.BAR_END, 1, [t / 20.0 for t in range(7200)]) - D.PLATFORM_TOP
    gen_depth = (D.GEN_C - D.GEN_A - D.GEN_PIN_D / 2) - D.GEN_SLOT_END
    # the wheel's locking arcs must not cut into the slot sides (the pin needs full slot walls at entry)
    arc_to_slot = D.GEN_C * math.sin(math.pi / D.GEN_N) - D.GEN_SLOT_W / 2 - D.GEN_LOCK_ARC_R
    return dict(
        links=links, grashof_margin=grashof, crank_is_shortest=v[0] == D.R_CRANK,
        transmission_angle_min=mu["mu"], transmission_angle_at=mu["theta"],
        slot_travel=(pa_min, pa_max), slot_arc_centres=(-slot_hi, -slot_lo),
        slot_margin=min(pa_min - (-slot_hi), (-slot_lo) - pa_max),
        bar_vertical=dict(theta=vert["theta"], psi=vert["psi"], during_index=D.in_index(vert["theta"])),
        bar_horizontal=dict(theta=horz["theta"], psi=horz["psi"], during_index=D.in_index(horz["theta"])),
        swing_deg=horz["psi"] - vert["psi"],
        plate_corner_to_drum_sweep_while_indexing=clear_index,
        plate_face_to_drum_flat_at_rest=gap_drum,
        plate_to_platform_gap=gap_platform,
        geneva_pin_to_slot_bottom=gen_depth,
        geneva_arc_to_slot_side=arc_to_slot,
        index_window_theta=((22.5 - D.GEN_PHASE) % 360, (157.5 - D.GEN_PHASE) % 360),
    )


# ============================================================== wall thickness
def wall_thickness(part, step=0.3, limit=3.0):
    """thinnest wall in a printed part: at every boundary sample, grow the biggest circle that touches it from
    inside the material (binary search on its radius) and note where the circle is blocked.  It is a wall
    when the blocking side faces the starting side (within 30 deg of parallel): then its thickness is the
    circle's diameter.  At a convex corner the circle is blocked by the neighbouring edge instead (an angle,
    not a wall) and the reading is skipped; tapering tips (the crescent's horns) count as corners.
    Returns (thinnest, z, (x, y)) over walls thinner than `limit`"""
    best = (math.inf, None, None)
    zs = sorted({f.z0 for f in part.features} | {f.z1 for f in part.features})
    ring = [(math.cos(2 * math.pi * k / 36), math.sin(2 * math.pi * k / 36)) for k in range(36)]
    eps = 0.02
    for z0, z1 in zip(zs, zs[1:]):
        zm = 0.5 * (z0 + z1)
        active = [f for f in part.features if f.z0 < zm < f.z1]
        if not any(f.op == "boss" for f in active):
            continue
        for f in active:
            for s in f.shapes:
                for x, y, nx, ny in s.boundary(step):
                    a, b = part.inside(x - eps * nx, y - eps * ny, zm), part.inside(x + eps * nx, y + eps * ny, zm)
                    if a == b:
                        continue                     # not on the part's outline here
                    ix, iy = (-nx, -ny) if a else (nx, ny)    # pointing into the material
                    lo, hi, block = 0.0, limit / 2, None
                    for _ in range(10):
                        r = 0.5 * (lo + hi)
                        cx, cy = x + ix * (r + eps), y + iy * (r + eps)
                        out = [(c, s_) for c, s_ in ring if not part.inside(cx + r * c * 0.97, cy + r * s_ * 0.97, zm)]
                        if out:
                            hi, block = r, out
                        else:
                            lo = r
                    if block is None or 2 * lo >= best[0] or 2 * lo < 0.1:
                        continue                     # under 0.1 mm: a sample on a corner's apex, not a wall
                    # seen from the circle's centre the start point is in direction -i; a wall blocks it from
                    # (nearly) straight across, a corner's neighbouring edge from the side
                    across = min(-(c * ix + s_ * iy) for c, s_ in block)    # cos of the angle start-centre-block
                    if across <= math.cos(math.radians(150)):
                        best = (2 * lo, round(zm, 2), (round(x, 2), round(y, 2)))
    return best


# ============================================================== strength (10 N at the handle knob)
KNOB_N = 10.0            # N at the knob's centre
MU = 0.3                 # PLA on PLA: friction bounds the force where a toggle or the Geneva pin's entry would lock solid
ALLOW_ALONG, ALLOW_ACROSS = 55.0, 30.0   # MPa: printed PLA in tension along the filaments / across the layers
NEED = 3.0               # margin wanted on every printed pin and shaft that replaced a bought part


def section_modulus(d, slot=0.0, flat=None, n=120):
    """smallest bending section modulus (mm3) over every bending direction: a circle of diameter d, cut flat
    `flat` below the axis, split by a slit `slot` wide.  Split halves are taken to bend on their own
    (conservative: a load across the slit pushes one half towards the other)"""
    r, h = d / 2, d / n
    cells = [((i + 0.5) * h - r, (j + 0.5) * h - r) for i in range(n) for j in range(n)]
    cells = [(x, y) for x, y in cells if x * x + y * y <= r * r and (flat is None or y >= -flat) and abs(x) >= slot / 2]
    groups = [[c for c in cells if c[0] < 0], [c for c in cells if c[0] > 0]] if slot else [cells]
    best = math.inf
    for k in range(36):
        c, s = math.cos(math.pi * k / 36), math.sin(math.pi * k / 36)
        inertia = cmax = 0.0
        for g in groups:
            ux, uy = sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)
            for x, y in g:
                v = (x - ux) * s - (y - uy) * c
                inertia += v * v * h * h
                cmax = max(cmax, abs(v))
        best = min(best, inertia / cmax)
    return best


PLA_N_PER_MM3 = 1.24e-3 * 9.81e-3     # PLA at 1.24 g/cm3, solid (the worst case), in N per mm3


def part_volume(part, step=0.4):
    """volume of a 2.5-D part (mm3): each slab's area on a grid"""
    zs = sorted({f.z0 for f in part.features} | {f.z1 for f in part.features})
    xs, ys = [], []
    for f in part.features:
        if f.op == "boss":
            for s in f.shapes:
                x0, y0, x1, y1 = s.bbox()
                xs += [x0, x1]
                ys += [y0, y1]
    nx, ny = int((max(xs) - min(xs)) / step) + 1, int((max(ys) - min(ys)) / step) + 1
    vol = 0.0
    for z0, z1 in zip(zs, zs[1:]):
        zm = 0.5 * (z0 + z1)
        if not any(f.op == "boss" and f.z0 < zm < f.z1 for f in part.features):
            continue
        n = sum(part.inside(min(xs) + (i + 0.5) * step, min(ys) + (j + 0.5) * step, zm)
                for i in range(nx) for j in range(ny))
        vol += n * step * step * (z1 - z0)
    return vol


def own_weights():
    """weights (N) of the parts that load the stub axle, the wheel's hub and rod P (they are K^3 heavier)"""
    parts = D.build_parts()
    return {n: part_volume(parts[n]) * PLA_N_PER_MM3 for n in ("drum_shell", "drum_front_plate", "geneva_wheel", "carriage")}


def strength():
    """bending in every printed pin and shaft with KNOB_N at the knob and whatever it drives jammed at its worst
    position (the force is limited by friction MU where the geometry alone would make it endless), plus the
    weight of what each one carries"""
    wt = own_weights()
    T = KNOB_N * D.KNOB_R_POS                     # N mm at the crank
    # Geneva drive pin, drum jammed: N (cos psi + mu sin psi) GEN_A = T, psi between the slot's normal and the
    # pin's path (0 at mid-index, 90 at the entry, where only friction along the slot holds the crank)
    n_gen, at_gen = 0.0, 0.0
    for k in range(1351):
        a = math.radians(-D.INDEX_HALF + k * 2 * D.INDEX_HALF / 1350)
        sx, sy = D.GEN_A * math.cos(a) - D.GEN_C, D.GEN_A * math.sin(a)     # O at the origin, W at (GEN_C, 0)
        L = math.hypot(sx, sy)
        cpsi = abs(sx * math.cos(a) + sy * math.sin(a)) / L
        f = T / (D.GEN_A * (cpsi + MU * math.sqrt(max(0.0, 1 - cpsi * cpsi))))
        if f > n_gen:
            n_gen, at_gen = f, math.degrees(a)
    # linkage, carriage jammed: coupler force from the crank, the carriage holding the rocker at A
    r_fric = MU * (D.HUB_D / 2 + D.PIN_D / 2)
    fc = fa = fm = fc_away = 0.0
    for k in range(720):
        s = D.solve(k * 0.5)
        C, J, A, M = s["C"], s["J"], s["A"], D.M
        cj = (J[0] - C[0], J[1] - C[1])
        Lc = math.hypot(*cj)
        u = (cj[0] / Lc, cj[1] / Lc)
        arm = abs((C[0] - D.O[0]) * u[1] - (C[1] - D.O[1]) * u[0])
        f_c = T / (arm + r_fric)
        tau = ((J[0] - M[0]) * u[1] - (J[1] - M[1]) * u[0]) * f_c
        t_hat = (-(A[1] - M[1]) / D.R_ROCK_A, (A[0] - M[0]) / D.R_ROCK_A)
        f_a = (-tau / D.R_ROCK_A * t_hat[0], -tau / D.R_ROCK_A * t_hat[1])
        fc, fa = max(fc, f_c), max(fa, math.hypot(*f_a))
        fm = max(fm, math.hypot(f_c * u[0] + f_a[0], f_c * u[1] + f_a[1]))
        if arm >= 2.0 * D.K:
            fc_away = max(fc_away, f_c)
    # drum stub axle: its share of the Geneva force, the wheel and drum turning in the front post and on the stub,
    # plus its share of the drum's weight (the drum hangs between the wheel's hub and the stub)
    y_wheel = sum(D.Y["wheel"]) / 2
    y_front = sum(D.Y["post_f"]) / 2
    y_stub = D.Y["drum"][1] - (D.DRUM_FLOOR + D.STUB_HUB) / 2
    w_drum = wt["drum_shell"] + wt["drum_front_plate"]
    w_stub = w_drum * (sum(D.Y["drum"]) / 2 - D.DRUM_Y0) / (y_stub - D.DRUM_Y0)
    r_stub = n_gen * (y_front - y_wheel) / (y_stub - y_front) + w_stub
    # the wheel's hub where it leaves the front post: the Geneva force on the wheel in front of it, plus the
    # wheel's weight and the drum's front share
    f_hub = n_gen + wt["geneva_wheel"] + (w_drum - w_stub)
    z_hub = math.pi * (D.HUB_D ** 4 - D.WHEEL_PIN_HOLE ** 4) / (32 * D.HUB_D)

    def flat_of(d):
        return d / 2 - D.FLAT_DEPTH
    # the drive pin printed with the driver stands upright in the print: it bends across its layers.  The load
    # acts at the middle of the wheel; check the root of each collar step and of the pin itself
    secs, y = [], D.Y["drv_base"][0]
    for d, length in D.PIN_COLLAR:
        secs.append((d, y))
        y -= length
    secs.append((D.GEN_PIN_D, y))
    d_pin, y_pin = max(secs, key=lambda s: (s[1] - y_wheel) / s[0] ** 3)
    rows = [
        ("04 rod P", f"carriage jammed: at most the carriage's force at A, plus its weight ({wt['carriage']:.2f} N)",
         fa + wt["carriage"], D.GAP + D.BAR_T / 2,
         section_modulus(D.ROD_P_D, flat=flat_of(D.ROD_P_D)), ALLOW_ALONG, True),
        ("10 wheel hub at the front post (tube)", f"drum jammed, pin at its entry, plus the wheel's weight and the "
         f"drum's front share ({wt['geneva_wheel'] + w_drum - w_stub:.2f} N)", f_hub, y_front - y_wheel, z_hub,
         ALLOW_ACROSS, True),
        ("13 drive pin, printed with the driver", f"drum jammed, pin at its entry ({at_gen:.0f} deg from mid-index); "
         f"worst section: dia {d_pin:.1f} at the root of the {'collar' if d_pin > D.GEN_PIN_D else 'pin'}, printed "
         f"upright", n_gen, y_pin - y_wheel, math.pi * d_pin ** 3 / 32, ALLOW_ACROSS, False,
         "  (below 3x: printed upright with the driver, as asked)"),
        ("15 drum stub axle (split section)", f"drum jammed: the stub's share, plus its share of the drum's weight "
         f"({w_stub:.2f} N)", r_stub, D.Y["post_r"][0] - y_stub,
         section_modulus(D.STUB_D, slot=0.3 * D.STUB_D, flat=flat_of(D.STUB_D)), ALLOW_ALONG, True),
        ("02 front rocker hub (printed upright)", "carriage jammed: the rocker's load", fm,
         sum(D.Y["rocker_f"]) / 2 - D.Y["post_f"][1], math.pi * D.ROCK_HUB_D ** 3 / 32, ALLOW_ACROSS, True),
        ("03 rear rocker hub (printed upright)", "carriage jammed: all of the force at A", fa,
         D.Y["post_r"][0] - sum(D.Y["rocker_r"]) / 2, math.pi * D.HUB_D ** 3 / 32, ALLOW_ACROSS, True),
        ("13 knob, at its root on the handle arm", f"{KNOB_N:.0f} N across the knob at its outer end (printed upright: "
         f"bends across its layers)", KNOB_N, D.KNOB_L, math.pi * D.KNOB_D ** 3 / 32, ALLOW_ACROSS, True),
        ("11 crank hub at the front post, bent by the knob", f"{KNOB_N:.0f} N across the knob at its outer end, "
         f"{D.Y['post_f'][0] - D.Y['knob'][0]:.1f} mm in front of the post", KNOB_N, D.Y["post_f"][0] - D.Y["knob"][0],
         math.pi * D.HUB_D ** 3 / 32, ALLOW_ACROSS, True),
        ("17 crank pin at C (split, as the snap pin)", "carriage jammed: coupler force", fc,
         (D.T["crank"] + 2 * D.GAP + D.T["coupler"]) / 4,
         section_modulus(D.PIN_D, slot=D.PIN_SLOT_W, flat=D.PIN_FLAT), ALLOW_ALONG, False),
        ("17 crank pin at C, jam away from the toggles", f"carriage jammed, crank arm >= {2.0 * D.K:.0f} mm", fc_away,
         (D.T["crank"] + 2 * D.GAP + D.T["coupler"]) / 4,
         section_modulus(D.PIN_D, slot=D.PIN_SLOT_W, flat=D.PIN_FLAT), ALLOW_ALONG, False),
    ]
    out = []
    for name, case, force, arm, z, allow, needed, *note in rows:
        sigma = force * arm / z
        out.append(dict(part=name, case=case, force_N=force, arm_mm=arm, moment_Nmm=force * arm, z_mm3=z,
                        stress_MPa=sigma, allow_MPa=allow, margin=allow / sigma, needed=needed,
                        note=note[0] if note else "  (below 3x; not part of this change)"))
    return dict(torque_Nmm=T, rows=out)


# ============================================================== crank handle vs the Geneva wheel
HANDLE_MIN = 1.5         # wanted between the handle (arm and knob) and the wheel, its pin head included


def handle_clearance(insts, slabs, yr):
    """closest approach of the handle (the driver's arm and knob layers) to the Geneva wheel and the wheel pin
    over a full turn: front to back where they pass over each other in the front view, otherwise the 3-D
    distance from the sideways gap and the front-to-back gap"""
    by = {i.name: i for i in insts}
    drv = by["geneva_driver"]
    handle = [s for s in slabs[drv.name] if yr(drv, s)[1] <= D.Y["handle_arm"][1] + 1e-6]
    best = dict(mm=math.inf)
    over = set()
    for th in range(0, 360):
        k = D.solve(float(th))
        pd = drv.place(k)
        for hs in handle:
            gh = to_global(drv, hs.pts, pd)
            for t in ("geneva_wheel", "wheel_pin"):
                ti = by[t]
                pt = ti.place(k)
                for ts in slabs[t]:
                    (h0, h1), (t0, t1) = yr(drv, hs), yr(ti, ts)
                    axial = max(t0 - h1, h0 - t1, 0.0)
                    gt = to_global(ti, ts.pts, pt)
                    c = clearance(drv, hs, pd, gh, grid_of(gh, NEAR), ti, ts, pt, gt, grid_of(gt, NEAR))
                    side = NEAR if c is None else c
                    d3 = axial if side < 0 else math.hypot(axial, side)
                    if side < 0 and t == "geneva_wheel":
                        over.add(th)
                    if d3 < best["mm"]:
                        best = dict(mm=d3, crank=th, target=t, handle_y=(round(h0, 2), round(h1, 2)),
                                    over_front_view=side < 0)
    best["passes_over_wheel"] = (min(over), max(over), len(over)) if over else None
    return best


# ============================================================== what turns the drum with the wheel
TURN_MAX = 2.0           # deg: how far the drum may turn on the wheel, each way
ENGAGE_MIN = 1.0         # mm: radial depth of the shapes that lock a joint in the drum's drive


def z_at(inst, y):
    return inst.y_off - y if inst.flip else y - inst.y_off


def outline(part, z, step=0.02):
    """points on the outline of a part's section at local z"""
    eps = 0.004
    pts = []
    for f in part.features:
        if f.z0 < z < f.z1:
            for s in f.shapes:
                for x, y, nx, ny in s.boundary(step):
                    if part.inside(x - eps * nx, y - eps * ny, z) != part.inside(x + eps * nx, y + eps * ny, z):
                        pts.append((x, y))
    return pts


def joint_turn(pa, za, pb, zb, limit=45.0):
    """two parts on one axis (local origins and axes coinciding): how far b turns each way about it before its
    section at zb runs into a's section at za (first contact in 0.1 deg steps, then bisected), and the radial
    band in which both have material: its depth is how deep the shapes that lock them reach into each other.
    Returns dict(ccw, cw (deg, None = turns freely to `limit`), band (r0, r1), touching at 0 deg)"""
    oa, ob = outline(pa, za), outline(pb, zb)

    def r_band(part, z, pts):
        rs = [math.hypot(x, y) for x, y in pts]
        return (0.0 if part.inside(0.0, 0.0, z) else min(rs)), max(rs)
    (a0, a1), (b0, b1) = r_band(pa, za, oa), r_band(pb, zb, ob)
    band = (max(a0, b0), min(a1, b1))
    lo, hi = min(band) - 0.3, max(band) + 0.3              # only outline near the band can make contact
    oa = [p for p in oa if lo <= math.hypot(*p) <= hi]
    ob = [p for p in ob if lo <= math.hypot(*p) <= hi]

    def hit(deg):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        if any(pa.inside(c * x - s * y, s * x + c * y, za) for x, y in ob):
            return True
        return any(pb.inside(c * x + s * y, -s * x + c * y, zb) for x, y in oa)

    turns = []
    for sign in (1.0, -1.0):
        free, a = 0.0, 0.1
        while a <= limit and not hit(sign * a):
            free, a = a, a + 0.1
        if a > limit:
            turns.append(None)
            continue
        for _ in range(12):
            mid = 0.5 * (free + a)
            if hit(sign * mid):
                a = mid
            else:
                free = mid
        turns.append(a)
    return dict(ccw=turns[0], cw=turns[1], band=band, depth=band[1] - band[0], touching=hit(0.0))


def torque_path(insts):
    """every joint from the Geneva wheel to the drum shell must lock: turn at most TURN_MAX each way with at
    least ENGAGE_MIN of radial depth, and the whole path (the drum on the wheel) at most TURN_MAX each way.
    The same test on the crank's D key in the driver (it drives the printed handle) and on the old octagon key
    in its socket (the drum slipped on it) shows the test tells a key that locks from one that doesn't"""
    by = {i.name: i for i in insts}
    wheel, plate, shell = by["geneva_wheel"], by["drum_front_plate"], by["drum_shell"]
    crank, drv = by["crank_arm"], by["geneva_driver"]
    for a, b in ((wheel, plate), (plate, shell), (crank, drv)):
        assert a.pose == b.pose and not a.flip and not b.flip and a.rot == b.rot, (a.name, b.name)
    y_lug = D.DRUM_Y0 + D.DRIVE_LUG_L / 2
    y_spig = D.DRUM_Y0 + D.DRUM_PLATE_T + 0.75 * D.SPIGOT_L              # behind the catch
    y_d = D.Y["drv_base"][1] - 1.5
    path = []
    for label, a, b, y in (("10 wheel's lugs between 08 the drum plate's ribs", wheel, plate, y_lug),
                           ("08 drum plate's spigot in 07 the shell (unchanged)", plate, shell, y_spig)):
        r = joint_turn(a.part, z_at(a, y), b.part, z_at(b, y))
        r.update(label=label, y=round(y, 2))
        r["ok"] = (not r["touching"] and r["ccw"] is not None and r["cw"] is not None and r["ccw"] <= TURN_MAX
                   and r["cw"] <= TURN_MAX and r["depth"] >= ENGAGE_MIN)
        path.append(r)
    total = [sum(r[k] for r in path) if all(r[k] is not None for r in path) else None for k in ("ccw", "cw")]
    # the proof: the D key, and the octagon key as it was (a 1.8 mm key in a 2.0 mm plate)
    old_key = D.Part("old_octagon_key", "", "", (0, 0, 0))
    old_key.boss(D.oct_key(D.KEY_APO, D.HUB_D / 2), 0, 1.8).cut(D.Circle(0, 0, D.WHEEL_PIN_HOLE / 2), 0, 1.8)
    old_socket = D.Part("old_octagon_socket", "", "", (0, 0, 0))
    old_socket.boss(D.ngon(8, D.DRUM_APO), 0, 2.0).cut(D.ngon(8, D.KEY_APO + D.SLIDE), 0, 2.0)
    proof = []
    for label, pa, za, pb, zb, want in (("11 crank arm's D key in 13 the driver (drives the printed handle)",
                                         crank.part, z_at(crank, y_d), drv.part, z_at(drv, y_d), True),
                                        ("the old octagon key in its socket (the drum slipped on it)",
                                         old_key, 0.9, old_socket, 0.9, False)):
        r = joint_turn(pa, za, pb, zb)
        locks = (r["ccw"] is not None and r["cw"] is not None and r["ccw"] <= TURN_MAX and r["cw"] <= TURN_MAX
                 and r["depth"] > 0)
        r.update(label=label, locks=locks, as_expected=locks == want)
        proof.append(r)
    ok = (all(r["ok"] for r in path) and all(t is not None and t <= TURN_MAX for t in total)
          and all(r["as_expected"] for r in proof))
    return dict(path=path, total=total, proof=proof, ok=ok)


def drive_strength():
    """the wheel's lugs, the drum plate's ribs and the hub tube between them, with KNOB_N at the knob and the
    drum jammed.  The torque on the wheel is the Geneva pin's force (as in strength()) times its radius from W:
    largest where the pin enters a slot (only friction holds the crank there), least mid-index.
      * hub tube (printed upright, layers across it): torsion, sqrt(3) x the shear against ALLOW_ACROSS
      * lugs (the hub's end, printed upright): the torque as shear spread over the lugs' roots like a torsion
        (J of the lug sections), and each lug bent sideways about its root by its rib's push at the middle of
        the contact; the larger of the bending stress and sqrt(3) x the shear, against ALLOW_ACROSS
      * ribs (the plate prints flat: along the layers): each a cantilever from the hole's wall (the catch
        behind it, which also holds it, is left out), bending and 1.5 x the mean shear, against ALLOW_ALONG
      * the faces where lug and rib press on each other: bearing, against ALLOW_ALONG"""
    T = KNOB_N * D.KNOB_R_POS
    t_entry, at = 0.0, 0.0
    for k in range(1351):
        a = math.radians(-D.INDEX_HALF + k * 2 * D.INDEX_HALF / 1350)
        sx, sy = D.GEN_A * math.cos(a) - D.GEN_C, D.GEN_A * math.sin(a)
        L = math.hypot(sx, sy)
        cpsi = abs(sx * math.cos(a) + sy * math.sin(a)) / L
        f = T / (D.GEN_A * (cpsi + MU * math.sqrt(max(0.0, 1 - cpsi * cpsi))))
        if f * L > t_entry:
            t_entry, at = f * L, math.degrees(a)
    t_mid = T / D.GEN_A * (D.GEN_C - D.GEN_A)
    r_in, r_out = D.WHEEL_PIN_HOLE / 2, D.HUB_D / 2
    n, w_n, w_r = D.DRIVE_N, D.DRIVE_NOTCH_W, D.DRIVE_RIB_W
    j_tube = math.pi * (r_out ** 4 - r_in ** 4) / 2
    # the lugs' root section on a 0.01 mm grid; one lug (between rib 0 and rib 1) for the bending
    h = 0.01
    span = 2 * math.pi / n
    j_lugs, one = 0.0, []
    m = int(r_out / h) + 1
    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            x, y = (i + 0.5) * h, (j + 0.5) * h
            if not r_in <= math.hypot(x, y) <= r_out:
                continue
            ang = math.atan2(y, x) % (2 * math.pi)
            k = int(round(ang / span)) % n
            d = span * k
            if x * math.cos(d) + y * math.sin(d) > 0 and abs(-x * math.sin(d) + y * math.cos(d)) < w_n / 2:
                continue                                    # in a notch
            j_lugs += (x * x + y * y) * h * h
            if 0 < ang < span:
                one.append(y)                               # across rib 0, which pushes this lug along +y
    vbar = sum(one) / len(one)
    i_lug = sum((v - vbar) ** 2 for v in one) * h * h
    c_lug = max(abs(v - vbar) for v in one)
    # the faces in contact: along a notch's side, from the rib's tip (or the hub's hole) to the hub's outside
    u_in = max(math.sqrt(r_in ** 2 - (w_n / 2) ** 2), math.sqrt(D.DRIVE_RIB_TIP ** 2 - (w_r / 2) ** 2))
    u_out = math.sqrt(r_out ** 2 - (w_n / 2) ** 2)
    arm = 0.5 * (u_in + u_out)
    u_root = math.sqrt((D.DRIVE_BORE / 2) ** 2 - (w_r / 2) ** 2)
    t_rib = D.DRUM_PLATE_T

    def case(tq, back=0.0):
        """back: the drum this far back on the wheel pin's end play (the lugs reach that much less into it)"""
        f = tq / (n * arm)
        engage = D.DRIVE_LUG_L - back
        lever = D.DRIVE_NOTCH_FRONT + back + engage / 2
        hub = ALLOW_ACROSS / (math.sqrt(3) * tq * r_out / j_tube)
        lug = ALLOW_ACROSS / max(f * lever * c_lug / i_lug, math.sqrt(3) * tq * r_out / j_lugs)
        rib = ALLOW_ALONG / max(f * (u_root - arm) / (t_rib * w_r ** 2 / 6), math.sqrt(3) * 1.5 * f / (t_rib * w_r))
        bearing = ALLOW_ALONG / (f / (engage * (u_out - u_in)))
        return dict(torque_Nmm=tq, force_N=f, engage_mm=engage, hub=hub, lugs=lug, ribs=rib, bearing=bearing)
    entry, mid = case(t_entry), case(t_mid)
    mid_back, entry_back = case(t_mid, D.END_PLAY), case(t_entry, D.END_PLAY)
    weakest_entry = min(entry["lugs"], entry["ribs"], entry["bearing"])
    ok = min(mid["lugs"], mid["ribs"], mid["bearing"]) >= NEED and weakest_entry >= 0.5 * entry["hub"]
    return dict(entry=entry, mid=mid, mid_back=mid_back, entry_back=entry_back, entry_at_deg=at, arm_mm=arm,
                ok=ok)


# ============================================================== DrumToleranceFix: the three review points
OLD_DIR = os.path.join(os.path.dirname(HERE), "first-print")


def load_old_design():
    """RotatingDrumTolerance's design.py, read only (no __pycache__ is written there)"""
    import importlib.util
    import sys
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("design_old", os.path.join(OLD_DIR, "design.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


def plate_reach(Dm):
    """fix 1, for any design module: with the carriage horizontal (the drum at rest) the plate's face must stop
    PLATE_DRUM_GAP from the drum flat, and with it vertical PLATE_PLATFORM_GAP above the platform (+-0.1)"""
    face_x, low_z = (-math.inf, None), (math.inf, None)
    for t in range(7200):                       # every 0.05 deg; the plate's outer face, both corners
        r = Dm.solve(t / 20.0)
        c, s = math.cos(math.radians(r["psi"])), math.sin(math.radians(r["psi"]))
        for n in (-Dm.PLATE_H / 2, Dm.PLATE_H / 2):
            x = r["A"][0] + c * Dm.PLATE_S[1] - s * n
            z = r["A"][1] + s * Dm.PLATE_S[1] + c * n
            if not Dm.in_index(r["theta"]) and x > face_x[0]:
                face_x = (x, r["theta"])
            if z < low_z[0]:
                low_z = (z, r["theta"])
    gap_drum = (Dm.W[0] - Dm.DRUM_APO) - face_x[0]
    gap_plat = low_z[0] - getattr(Dm, "PLATFORM_TOP", 15.0 * Dm.S)
    # while the drum turns the plate must be well clear of it (the clearance check and the swept-circle check)
    ok = abs(gap_drum - D.PLATE_DRUM_GAP) <= 0.1 and abs(gap_plat - D.PLATE_PLATFORM_GAP) <= 0.1
    return dict(drum_gap=gap_drum, platform_gap=gap_plat, at_drum=face_x[1], at_platform=low_z[1],
                drum_rests=not Dm.in_index(face_x[1]), ok=ok)


def finger_clearance(Dm):
    """fix 2, for any design module: the lowest point of the crank handle (the driver's layers in front of the
    wheel: the arm and the knob) over a full turn, above the table (the base's lowest point)"""
    parts = Dm.build_parts()
    insts = {i.name: i for i in Dm.build_instances(parts)}
    drv = insts["geneva_driver"]
    table = min(min(s.bbox()[1] for s in f.shapes) for f in parts["base"].features if f.op == "boss")
    slabs = [s for s in part_slabs(drv.part) if max(drv.y_of(s.z0), drv.y_of(s.z1)) <= Dm.Y["handle_arm"][1] + 1e-6]
    low, at = math.inf, None
    for th in range(360):
        placed = drv.place(Dm.solve(float(th)))
        for s in slabs:
            z = min(p[1] for p in to_global(drv, s.pts, placed))
            if z < low:
                low, at = z, th
    gap = low - table
    return dict(handle_low_z=low, table_z=table, gap=gap, at_crank=at, ok=gap >= D.FINGER_CLEAR - 1e-6)


def play_estimate():
    """worst-case play of the plate along the bar at both ends: every running clearance in the chain from the
    crank to the carriage taken up the same way (printed holes come out ~0.1 small, so the real play is less).
    A moves along the bar by the A pins' clearances (rocker and carriage) and the rocker's hub; the rocker turns
    by the clearances at O, C and J taken along the coupler, as much as the transmission angle passes on, and
    A swings with it.  Rod P in its slot only tilts the carriage (second order along the bar)"""
    out = {}
    for name, k in (("drum", D.HORZ), ("platform", D.VERT)):
        u = (math.cos(math.radians(k["psi"])), math.sin(math.radians(k["psi"])))   # along the bar, A -> plate
        c, j, a, m = k["C"], k["J"], k["A"], D.M
        coupler = ((j[0] - c[0]) / D.L_COUPLER, (j[1] - c[1]) / D.L_COUPLER)
        t_j = (-(j[1] - m[1]) / D.R_ROCK_J, (j[0] - m[0]) / D.R_ROCK_J)          # rocker's tangent at J
        t_a = (-(a[1] - m[1]) / D.R_ROCK_A, (a[0] - m[0]) / D.R_ROCK_A)
        along_coupler = D.RUN + 2 * D.RUN + 2 * D.RUN                              # O hub, C pin, J pin
        turn = along_coupler * abs(coupler[0] * t_j[0] + coupler[1] * t_j[1]) / D.R_ROCK_J
        swing = D.R_ROCK_A * turn * abs(t_a[0] * u[0] + t_a[1] * u[1])
        direct = 2 * D.RUN + D.RUN                                                  # A pins, rocker hub at M
        out[name] = dict(direct=direct, rocker=swing, total=direct + swing)
    out["drum"]["touches"] = out["drum"]["total"] > D.PLATE_DRUM_GAP
    out["platform"]["touches"] = out["platform"]["total"] >= D.PLATE_PLATFORM_GAP
    return out


def crank_float(Dm):
    """how far the crank arm can slide and tilt, and whether its C pin's tail can then reach the drum (the check
    that was missing: every other check has each part where design.py puts it).  The crank arm hangs on one bearing
    in the front post.
      * without a handle pin, nothing in front holds it: the handle only pushes it.  It slides back until the gaps
        behind it close (crank -> coupler -> front rocker -> carriage -> rod P's stop), and tilts as far as its
        bearing lets it (2 x RUN across the post's thickness);
      * with the handle pin, the handle's base plate (in front of the post) and the crank arm (behind it) clamp the
        post: it slides back at most the handle's gap to the post plus the pin's end play, forward until its thrust
        ring meets the post, and tilts until the handle's plate and the crank's ring meet the post on opposite sides.
    Also the wobble of the C end, front to back, between its extremes (what the hand feels at the C joint)"""
    Y = Dm.Y
    tied = hasattr(Dm, "TIE_PIN_D")
    g_front = Y["post_f"][0] - Y["drv_base"][1] - getattr(Dm, "DRV_THRUST", 0.0)
    g_rear = Y["crank"][0] - Y["post_f"][1] - getattr(Dm, "CRANK_THRUST", 0.0)
    post_len = Y["post_f"][1] - Y["post_f"][0]
    if tied:
        back = g_front + Dm.TIE_END_PLAY
        tilt = math.atan((g_front + g_rear) / (Dm.DRV_BASE_R + Dm.CRANK_THRUST_R))
        how = (f"handle pin: back {g_front:.2f} (handle to post) + {Dm.TIE_END_PLAY:.2f} (pin end play), forward "
               f"{g_rear:.2f} (thrust ring to post); tilt until the handle's plate (r {Dm.DRV_BASE_R:.0f}) and the ring "
               f"(r {Dm.CRANK_THRUST_R:.0f}) meet the post")
    else:
        chain = [Y["coupler"][0] - Y["crank"][1], Y["rocker_f"][0] - Y["coupler"][1], Y["bar_f"][0] - Y["rocker_f"][1],
                 Dm.GAP]
        back = sum(chain)
        tilt = math.atan(2 * Dm.RUN / post_len)
        how = (f"nothing holds it in front: back {' + '.join(f'{c:.2f}' for c in chain)} (the gaps behind it), forward "
               f"{g_rear:.2f}; tilt {2 * Dm.RUN:.2f} across the {post_len:.1f} mm bearing")
    parts = Dm.build_parts()
    insts = {i.name: i for i in Dm.build_instances(parts)}
    pc = insts["pin_C"]
    tip = max(pc.y_of(f.z1) for f in pc.part.features)
    gap = Dm.DRUM_Y0 - tip
    swing = Dm.R_CRANK * math.sin(tilt)
    move = back + swing
    wobble = back + g_rear + 2 * swing
    ok = gap - move >= Dm.MIN_CLEAR - 1e-6
    return dict(tied=tied, back=back, forward=g_rear, tilt_deg=math.degrees(tilt), swing_at_C=swing, move_back=move,
                pin_tip_y=tip, pin_gap=gap, left=gap - move, wobble_at_C=wobble, how=how, ok=ok)


def tie_pin_tension():
    """the handle pin holds the crank when the knob is pulled: KNOB_N in tension across its split shank (a
    circle cut flat and split), against ALLOW_ALONG (printed lying down, along its layers)"""
    if not hasattr(D, "TIE_PIN_D"):
        return None
    r, h = D.TIE_PIN_D / 2, 0.01
    flat, w = r - D.TIE_FLAT, 0.3 * D.TIE_PIN_D
    n = int(r / h) + 1
    area = sum(h * h for i in range(-n, n) for j in range(-n, n)
               if ((i + 0.5) * h) ** 2 + ((j + 0.5) * h) ** 2 <= r * r and (j + 0.5) * h >= -flat and abs((i + 0.5) * h) >= w / 2)
    stress = KNOB_N / area
    return dict(area_mm2=area, stress_MPa=stress, margin=ALLOW_ALONG / stress)


# constants that stay as they are (fits, clearances, angles, counts) and why the rest are not exactly K x
UNSCALED = {"RUN", "GAP", "PLAY", "MIN_CLEAR", "MIN_WALL", "SLIDE", "SPIGOT", "LOCATE", "POCKET", "END_PLAY",
            "DRV_SOCKET_SLIDE", "DRIVE_SLIDE", "HANDLE_GAP", "DRIVE_NOTCH_FRONT", "SLOT_MARGIN", "ROCK_J_DEG", "GEN_N",
            "GEN_PHASE", "ROD_P_FLAT_DEG", "INDEX_HALF", "DRIVE_N"}
NOT_K = {
    "S": "the planar scale itself: 0.45 x K",
    "HOLE_HUB": "scaled hub + 2 x RUN", "HOLE_ROCK": "scaled hub + 2 x RUN", "HOLE_PIN": "scaled pin + 2 x RUN",
    "GEN_SLOT_W": "scaled pin + 2 x RUN", "ROD_P_SLOT": "scaled rod + 2 x RUN", "STUB_RUN": "scaled pin + 2 x RUN",
    "WHEEL_PIN_HOLE": "scaled pin + 2 x RUN", "ROD_P_HOLE": "scaled rod + LOCATE", "STUB_HOLE": "scaled pin + LOCATE",
    "DRIVE_PIN_HOLE": "scaled pin + LOCATE", "PIN_SEAT_D": "scaled head + 0.4 clearance",
    "PIN_BOSS_R": "scaled seat (+ 0.4 clearance) + wall", "PIN_GRIP": "scaled stack + END_PLAY",
    "PIN_LIP_D": "hole + 0.6 K (the catch scales from the hole)", "PIN_LEN": "scaled pin + END_PLAY",
    "PIN_OUT": "scaled pin + END_PLAY", "GEN_SLOT_END": "scaled pin path - 0.62 clearance",
    "GEN_LOCK_ARC_R": "scaled, less the slot's RUN", "LOCK_DISC_R": "locking arc - 0.3 clearance",
    "RELIEF_R": "scaled wheel + MIN_CLEAR", "DRIVE_NOTCH_W": "scaled rib + 2 x DRIVE_SLIDE",
    "DRIVE_BORE": "scaled hub + 2 x SLIDE", "DRIVE_RIB_TIP": "scaled hole + 0.2 clearance",
    "PIN_COLLAR": "pin + 0.2 / 0.1, lengths fill the 0.4 GAP",
    "PIN_LEAD": "hole + 0.1 K / - 0.4 K (scales from the hole)",
    "KNOB_L": "the knob made longer to grab (sized for a hand, not scaled)",
    "BAR_END": "fix 1: the plate reaches the drum face", "PLATE_S": "fix 1: the plate reaches the drum face",
    "BAR_SLOT": "rod P travel (scaled) + SLOT_MARGIN", "DRUM_Y0": "Y stack: scaled thicknesses + GAPs",
    "DRUM_SHELL_Y0": "Y stack", "ROD_P_Y0": "Y stack", "ROD_P_GRIP": "Y stack + END_PLAY", "ROD_P_SPLIT": "Y stack",
    "DRIVE_PIN_TIP": "Y stack", "STUB_Y0": "Y stack", "STUB_GRIP": "Y stack + END_PLAY", "WHEEL_PIN_Y0": "Y stack",
    "WHEEL_PIN_GRIP": "Y stack + END_PLAY", "PIN_SEAT": "Y stack", "Y": "Y stack: scaled thicknesses + GAPs",
}


def scale_audit(old):
    """every module-level number in both design.py files: fits and angles must be unchanged, geometry K x, and
    anything else explained; then each part's size (bounding box of its bosses) against K x the old one"""
    def numbers(mod):
        out = {}
        for name, v in vars(mod).items():
            if not name.isupper() or name.startswith("_"):
                continue
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[name] = [float(v)]
            elif isinstance(v, (tuple, list)) and v and all(isinstance(x, (int, float)) or
                                                            (isinstance(x, tuple) and all(isinstance(y, (int, float)) for y in x)) for x in v):
                out[name] = [float(y) for x in v for y in (x if isinstance(x, tuple) else (x,))]
            elif isinstance(v, dict) and name in ("T", "Y", "PIN_SEAT"):
                for kk, vv in v.items():
                    out[f"{name}[{kk}]"] = [float(y) for y in (vv if isinstance(vv, tuple) else (vv,))]
        return out
    a, b = numbers(old), numbers(D)
    rows, bad = [], []
    for name in sorted(set(a) & set(b)):
        if name in ("K", "ENVELOPE", "S"):
            continue
        va, vb = a[name], b[name]
        base = name.split("[")[0]
        if len(va) != len(vb):
            kind, ok = "changed shape", base in NOT_K
        elif all(abs(x - y) < 1e-9 for x, y in zip(va, vb)):
            kind, ok = "unchanged", base in UNSCALED or all(abs(x) < 1e-12 for x in va)
        elif all(abs(y - D.K * x) < 1e-6 for x, y in zip(va, vb)):
            kind, ok = "K x", base not in UNSCALED
        else:
            kind, ok = NOT_K.get(base, "UNEXPLAINED"), base in NOT_K
        rows.append(dict(name=name, old=va, new=vb, kind=kind, ok=ok))
        if not ok:
            bad.append(name)

    def size(part):
        xs, ys, zs = [], [], []
        for f in part.features:
            if f.op != "boss":
                continue
            for s in f.shapes:
                x0, y0, x1, y1 = s.bbox()
                xs += [x0, x1]
                ys += [y0, y1]
            zs += [f.z0, f.z1]
        return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    pa, pb = old.build_parts(), D.build_parts()
    sizes = []
    for name in sorted(pb, key=lambda n: pb[n].num):
        if name not in pa:
            continue
        so, sn = size(pa[name]), size(pb[name])
        dev = max(abs(n_ - D.K * o_) for o_, n_ in zip(so, sn))
        # across the part (its own x, y): only fits; along local z (front to back) also the unscaled gaps of the
        # Y stack (HANDLE_GAP, the GAPs and the end play) that a pin or hub spans
        flat_dev = max(abs(n_ - D.K * o_) for o_, n_ in zip(so[:2], sn[:2]))
        z_dev = abs(sn[2] - D.K * so[2])
        z_allow = (D.K - 1) * (D.HANDLE_GAP + 8 * D.GAP + D.END_PLAY) + 0.5
        allowed = name in ("base", "carriage") or name.startswith("coupon")
        if name == "crank_arm":                     # the thrust ring (r 6K) is wider than the hub's boss (r 5K)
            allowed = z_dev <= z_allow and abs(sn[1] - 2 * D.CRANK_THRUST_R) < 1e-6
        if name == "geneva_driver":                 # the knob is longer (front to back); across, only the fits
            allowed = flat_dev <= 1.0 and abs(z_dev - (D.KNOB_L - D.K * old.KNOB_L)) <= z_allow
        sizes.append(dict(part=pb[name].file, old=so, new=sn, worst_mm=dev,
                          ok=(flat_dev <= 1.0 and z_dev <= z_allow) or allowed,
                          why=("fix 1 and 2" if name in ("base", "carriage") else
                               "the longer knob, and fits" if name == "geneva_driver" else
                               "the thrust ring, and fits" if name == "crank_arm" else
                               "test print, re-laid out" if name.startswith("coupon") else "fits and end play")))
    return dict(rows=rows, bad=bad, sizes=sizes, ok=not bad and all(s["ok"] for s in sizes))


def timing_compare(old, kin):
    """the timing and kinematics must match RotatingDrumTolerance's: crank angles and angles equal, lengths K x"""
    rows = [old.solve(t / 4.0) for t in range(1440)]
    o = dict(vert=min(rows, key=lambda r: r["psi"])["theta"], horz=max(rows, key=lambda r: r["psi"])["theta"],
             mu=min(r["mu"] for r in rows), pa=(min(r["pa"] for r in rows), max(r["pa"] for r in rows)))
    links = sorted([math.dist(old.O, old.M), old.R_CRANK, old.L_COUPLER, old.R_ROCK_J])
    o["grashof"] = (links[1] + links[2]) - (links[0] + links[3])
    o["window"] = ((22.5 - old.GEN_PHASE) % 360, (157.5 - old.GEN_PHASE) % 360)
    n = dict(vert=kin["bar_vertical"]["theta"], horz=kin["bar_horizontal"]["theta"], mu=kin["transmission_angle_min"],
             pa=kin["slot_travel"], grashof=kin["grashof_margin"], window=kin["index_window_theta"])
    ok = (abs(o["vert"] - n["vert"]) < 0.3 and abs(o["horz"] - n["horz"]) < 0.3 and abs(o["mu"] - n["mu"]) < 0.05
          and abs(n["grashof"] - D.K * o["grashof"]) < 1e-6 and all(abs(b - D.K * a) < 0.01 for a, b in zip(o["pa"], n["pa"]))
          and all(abs(a - b) < 1e-9 for a, b in zip(o["window"], n["window"])))
    return dict(old=o, new=n, ok=ok)


def print_sizes(parts):
    """each printed part's size standing on its print face (bounding box of its bosses), against PRINT_BED; the
    three coupons are also printed together as T0"""
    out = []
    for p in sorted(parts.values(), key=lambda q: q.num):
        if not p.printed:
            continue
        xs, ys, zs = [], [], []
        for f in p.features:
            if f.op == "boss":
                for s in f.shapes:
                    x0, y0, x1, y1 = s.bbox()
                    xs += [x0, x1]
                    ys += [y0, y1]
                zs += [f.z0, f.z1]
        dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
        foot, h = {"zmax": ((dx, dy), dz), "zmin": ((dx, dy), dz), "upright": ((dx, dz), dy),
                   "plate": ((dz, dy), dx)}[p.bed]
        fits = (max(foot) <= max(D.PRINT_BED[:2]) and min(foot) <= min(D.PRINT_BED[:2]) and h <= D.PRINT_BED[2])
        out.append(dict(part=p.file, bed=p.bed, footprint=foot, height=h, fits=fits))
    return out


# ============================================================== main
def main():
    t0 = time.time()
    parts = D.build_parts()
    insts = D.build_instances(parts)
    slabs = {i.name: part_slabs(i.part) for i in insts}
    kin = kinematics()

    moving = {i.name for i in insts if i.pose != "static"}
    wheel_plane = {"geneva_wheel", "geneva_driver"}
    fine = list(range(0, 360))
    coarse = list(range(0, 360, 2))

    def yr(inst, s):
        a, b = inst.y_of(s.z0), inst.y_of(s.z1)
        return min(a, b), max(a, b)

    pairs, axial = [], []          # same-layer pairs; neighbouring-layer pairs (Y gap < 1 mm)
    for a in range(len(insts)):
        for b in range(a + 1, len(insts)):
            ia, ib = insts[a], insts[b]
            if frozenset((ia.name, ib.name)) in D.JOINTS:
                continue
            sp, ap = [], []
            for sa in slabs[ia.name]:
                for sb in slabs[ib.name]:
                    (a0, a1), (b0, b1) = yr(ia, sa), yr(ib, sb)
                    gap = max(a0, b0) - min(a1, b1)
                    if gap < -1e-6:
                        sp.append((sa, sb))
                    elif gap < 1.0:
                        ap.append((sa, sb, max(gap, 0.0)))
            if sp:
                pairs.append((ia, ib, sp))
            if ap:
                axial.append((ia, ib, ap))
    axial_hit = {}

    worst = {}
    env = [math.inf, -math.inf, math.inf, -math.inf]
    ymin = min(min(yr(i, s)[0] for s in slabs[i.name]) for i in insts)
    ymax = max(max(yr(i, s)[1] for s in slabs[i.name]) for i in insts)
    for theta in fine:
        k = D.solve(theta)
        placed = {i.name: i.place(k) for i in insts}
        cache = {}

        def glob(inst, idx):
            key = (inst.name, idx)
            if key not in cache:
                pts = to_global(inst, slabs[inst.name][idx].pts, placed[inst.name])
                cache[key] = (pts, grid_of(pts, NEAR))
            return cache[key]

        for i in insts:
            for idx in range(len(slabs[i.name])):
                pts, _ = glob(i, idx)
                xs, zs = [p[0] for p in pts], [p[1] for p in pts]
                env = [min(env[0], min(xs)), max(env[1], max(xs)), min(env[2], min(zs)), max(env[3], max(zs))]
        for ia, ib, sp in pairs:
            dyn = ia.name in moving or ib.name in moving
            if not dyn and theta != 0:
                continue
            step_ok = theta in coarse or ({ia.name, ib.name} & wheel_plane)
            if not step_ok:
                continue
            for sa, sb in sp:
                xa, za = ia.to_global(sa.cx, sa.cy, k, placed[ia.name])
                xb, zb = ib.to_global(sb.cx, sb.cy, k, placed[ib.name])
                if math.hypot(xa - xb, za - zb) > sa.rad + sb.rad + NEAR:
                    continue
                ga, grid_a = glob(ia, slabs[ia.name].index(sa))
                gb, grid_b = glob(ib, slabs[ib.name].index(sb))
                c = clearance(ia, sa, placed[ia.name], ga, grid_a, ib, sb, placed[ib.name], gb, grid_b)
                if c is None:
                    continue
                key = (ia.name, ib.name)
                if key not in worst or c < worst[key][0]:
                    worst[key] = (c, theta, (round(max(yr(ia, sa)[0], yr(ib, sb)[0]), 1),
                                             round(min(yr(ia, sa)[1], yr(ib, sb)[1]), 1)))
        # axial play: neighbouring layers whose outlines overlap in the front view
        for ia, ib, ap in axial:
            if theta not in coarse or (ia.name not in moving and ib.name not in moving and theta != 0):
                continue
            key = (ia.name, ib.name)
            for sa, sb, gap in ap:
                if key in axial_hit and axial_hit[key][0] <= gap:
                    continue
                xa, za = ia.to_global(sa.cx, sa.cy, k, placed[ia.name])
                xb, zb = ib.to_global(sb.cx, sb.cy, k, placed[ib.name])
                if math.hypot(xa - xb, za - zb) > sa.rad + sb.rad:
                    continue
                ga, grid_a = glob(ia, slabs[ia.name].index(sa))
                gb, grid_b = glob(ib, slabs[ib.name].index(sb))
                c = clearance(ia, sa, placed[ia.name], ga, grid_a, ib, sb, placed[ib.name], gb, grid_b)
                if c is not None and c < 0:
                    axial_hit[key] = (gap, theta)

    def running(key):
        return frozenset(key) in D.RUNNING

    ranked = sorted(worst.items(), key=lambda kv: kv[1][0])
    overlaps = [(k, v) for k, v in ranked if v[0] < 0]
    too_close = [(k, v) for k, v in ranked if v[0] >= 0 and not running(k) and v[0] < D.MIN_CLEAR - 0.02]
    run_rows = [(k, v) for k, v in ranked if running(k)]
    run_tight = [(k, v) for k, v in run_rows if v[0] < D.RUN - 0.06]
    axial_ranked = sorted(axial_hit.items(), key=lambda kv: kv[1][0])
    def axial_min(key):                    # designed thrust faces may be closer than PLAY
        return D.THRUST.get(frozenset(key), D.PLAY) if hasattr(D, "THRUST") else D.PLAY
    axial_tight = [kv for kv in axial_ranked if kv[1][0] < axial_min(kv[0]) - 1e-6]
    size = (env[1] - env[0], ymax - ymin, env[3] - env[2])
    fits = all(s <= e + 1e-6 for s, e in zip(size, D.ENVELOPE))
    kin_ok = (kin["grashof_margin"] > 0 and kin["crank_is_shortest"] and kin["slot_margin"] >= D.SLOT_MARGIN - 0.01
              and kin["geneva_pin_to_slot_bottom"] >= D.MIN_CLEAR and kin["geneva_arc_to_slot_side"] >= 0
              and kin["plate_to_platform_gap"] >= D.MIN_CLEAR and not kin["bar_horizontal"]["during_index"]
              and kin["bar_vertical"]["during_index"])
    walls = {p.file: wall_thickness(p) for p in sorted(parts.values(), key=lambda q: q.num) if p.printed}
    thin = {k: v for k, v in walls.items() if v[0] < D.MIN_WALL - 0.05}
    st = strength()
    weak = [r for r in st["rows"] if r["needed"] and r["margin"] < NEED]
    hc = handle_clearance(insts, slabs, yr)
    tp = torque_path(insts)
    ds = drive_strength()
    old = load_old_design()
    reach_new, reach_old = plate_reach(D), plate_reach(old)
    finger_new, finger_old = finger_clearance(D), finger_clearance(old)
    play = play_estimate()
    audit = scale_audit(old)
    timing = timing_compare(old, kin)
    beds = print_sizes(parts)
    float_new, float_old = crank_float(D), crank_float(old)
    tie_t = tie_pin_tension()
    proofs_ok = (reach_new["ok"] and not reach_old["ok"] and finger_new["ok"] and not finger_old["ok"]
                 and float_new["ok"] and not float_old["ok"])
    ok = (not overlaps and not too_close and not axial_tight and fits and kin_ok and not thin and not weak
          and hc["mm"] >= HANDLE_MIN - 1e-6 and tp["ok"] and ds["ok"] and proofs_ok and audit["ok"] and timing["ok"]
          and all(b["fits"] for b in beds))

    lines = ["DrumToleranceFix - motion and clearance check", "=" * 50, ""]
    lines.append(f"RotatingDrumTolerance x {D.K} (planar scale {D.S} of RotatingDrum3); fits not scaled.")
    lines.append(f"Rules: parts that shouldn't touch >= {D.MIN_CLEAR} mm apart; running fits {D.RUN} mm radial and never "
                 f"overlapping; front-to-back gaps >= {D.PLAY} mm (designed {D.GAP}).")
    lines.append("")
    lines.append("Envelope (all positions; handle, pin heads and lips included)")
    lines.append(f"  X {env[0]:.1f} .. {env[1]:.1f}  -> {size[0]:.1f} mm")
    lines.append(f"  Y {ymin:.1f} .. {ymax:.1f}  -> {size[1]:.1f} mm")
    lines.append(f"  Z {env[2]:.1f} .. {env[3]:.1f}  -> {size[2]:.1f} mm")
    lines.append(f"  limit {D.ENVELOPE[0]:.0f} x {D.ENVELOPE[1]:.0f} x {D.ENVELOPE[2]:.0f} (400 x 250 x 250 box, 2 mm margin): "
                 f"{'OK' if fits else 'EXCEEDED'}")
    lines.append("")
    lines.append("The review points, each check proved both ways (RotatingDrumTolerance must fail, this design pass)")
    for lab, r in (("RotatingDrumTolerance", reach_old), ("DrumToleranceFix", reach_new)):
        lines.append(f"  1 plate reach, {lab}: plate face to the drum flat {r['drum_gap']:.2f} mm (crank {r['at_drum']:.1f}, "
                     f"drum {'resting' if r['drum_rests'] else 'TURNING'}), to the platform {r['platform_gap']:.2f} mm "
                     f"(crank {r['at_platform']:.1f}); wanted {D.PLATE_DRUM_GAP} and {D.PLATE_PLATFORM_GAP} (+-0.1): "
                     f"{'PASS' if r['ok'] else 'FAIL'}")
    lines.append(f"    how: the carriage reaches {D.PLATE_REACH:.2f} mm further than K x the old one (BAR_END "
                 f"{D.BAR_END_SCALED:.2f} -> {D.BAR_END:.2f}); the platform top is {D.PLATFORM_DROP:.2f} mm lower "
                 f"({15.0 * D.S:.2f} -> {D.PLATFORM_TOP:.2f})")
    for lab, p in (("at the drum", play["drum"]), ("at the platform", play["platform"])):
        lines.append(f"    play of the plate along the bar {lab} (worst case, all running clearances one way): "
                     f"{p['total']:.2f} mm ({p['direct']:.2f} at A and M, {p['rocker']:.2f} from the rocker turning)")
    lines.append(f"    so in the print the plate can reach the drum face (gap {D.PLATE_DRUM_GAP} < play "
                 f"{play['drum']['total']:.2f}): {'yes' if play['drum']['touches'] else 'NO'}.  At the platform the "
                 f"estimate ({play['platform']['total']:.2f}) is a little under the {D.PLATE_PLATFORM_GAP} gap the "
                 f"printed RotatingDrumTolerance closes by sagging: the printed links and pins also flex")
    for lab, r in (("RotatingDrumTolerance", finger_old), ("DrumToleranceFix", finger_new)):
        lines.append(f"  2 finger room under the crank handle, {lab}: lowest point Z {r['handle_low_z']:.2f} (crank "
                     f"{r['at_crank']}), table Z {r['table_z']:.2f}: {r['gap']:.2f} mm; wanted >= {D.FINGER_CLEAR:.0f}: "
                     f"{'PASS' if r['ok'] else 'FAIL'}")
    lines.append(f"    how: the base stands {D.LIFT:.2f} mm taller (frames, rails and platform ribs down to Z {D.TABLE_Z:.2f})")
    for lab, r in (("RotatingDrumTolerance (no handle pin)", float_old), ("DrumToleranceFix", float_new)):
        lines.append(f"  4 the crank arm's float and the C pin's tail, {lab}: slides back {r['back']:.2f}, tilts "
                     f"{r['tilt_deg']:.1f} deg (C swings {r['swing_at_C']:.2f}): the pin's tail moves back {r['move_back']:.2f} "
                     f"of its {r['pin_gap']:.2f} mm to the drum, {r['left']:.2f} left (>= {D.MIN_CLEAR} wanted): "
                     f"{'PASS' if r['ok'] else 'FAIL'}; the C end wobbles {r['wobble_at_C']:.2f} mm front to back")
        lines.append(f"    {r['how']}")
    if tie_t:
        lines.append(f"    handle pin: {KNOB_N:.0f} N pull on the knob is {tie_t['stress_MPa']:.1f} MPa across its split "
                     f"shank ({tie_t['area_mm2']:.1f} mm2), margin {tie_t['margin']:.0f}x")
    lines.append(f"  3 scale audit, {len(audit['rows'])} constants compared with RotatingDrumTolerance: "
                 f"{sum(r['kind'] == 'K x' for r in audit['rows'])} K x, "
                 f"{sum(r['kind'] == 'unchanged' for r in audit['rows'])} unchanged (fits, clearances, angles), "
                 f"{sum(r['kind'] not in ('K x', 'unchanged') for r in audit['rows'])} derived (size + fit, Y stack, fix 1); "
                 f"unexplained or wrong: {', '.join(audit['bad']) or 'none'}  {'OK' if not audit['bad'] else 'FAIL'}")
    for r in audit["rows"]:
        if r["kind"] not in ("K x",):
            lines.append(f"      {r['name']:24s} {'/'.join(f'{v:g}' for v in r['old'][:4]):>24s} -> "
                         f"{'/'.join(f'{v:.4g}' for v in r['new'][:4]):24s} {r['kind']}{'' if r['ok'] else '  WRONG'}")
    lines.append("    part sizes (bounding box of the bosses, mm) against K x the old ones:")
    for s in audit["sizes"]:
        lines.append(f"      {s['part']:22s} {' x '.join(f'{v:6.1f}' for v in s['new'])}  off K x by {s['worst_mm']:5.2f} "
                     f"({s['why']})  {'OK' if s['ok'] else 'TOO DIFFERENT'}")
    to, tn = timing["old"], timing["new"]
    lines.append(f"  timing and kinematics against RotatingDrumTolerance: vertical at crank {to['vert']:.1f} / {tn['vert']:.1f}, "
                 f"horizontal {to['horz']:.1f} / {tn['horz']:.1f}, transmission angle {to['mu']:.2f} / {tn['mu']:.2f} deg, "
                 f"index {to['window'][0]:.1f}..{to['window'][1]:.1f} / {tn['window'][0]:.1f}..{tn['window'][1]:.1f}; "
                 f"Grashof margin {to['grashof']:.2f} -> {tn['grashof']:.2f}, rod P travel {to['pa'][0]:.2f}..{to['pa'][1]:.2f} -> "
                 f"{tn['pa'][0]:.2f}..{tn['pa'][1]:.2f} (K x): {'OK' if timing['ok'] else 'DIFFERENT'}")
    lines.append(f"  print bed {D.PRINT_BED[0]:.0f} x {D.PRINT_BED[1]:.0f} x {D.PRINT_BED[2]:.0f}: every part standing on its print face")
    for b in beds:
        lines.append(f"      {b['part']:22s} {b['bed']:8s} {b['footprint'][0]:6.1f} x {b['footprint'][1]:6.1f}, "
                     f"{b['height']:6.1f} high  {'fits' if b['fits'] else 'DOES NOT FIT'}")
    lines.append("")
    lines.append("Linkage (crank -> coupler -> rocker -> slotted carriage)")
    L = kin["links"]
    lines.append("  links: ground O-M {ground_OM:.2f}, crank {crank:.2f}, coupler {coupler:.2f}, rocker M-J {rocker_MJ:.2f}".format(**L))
    lines.append(f"  Grashof margin (p+q)-(s+l): {kin['grashof_margin']:.2f} mm, crank shortest: {kin['crank_is_shortest']}"
                 f"  -> {'crank-rocker OK' if kin['grashof_margin'] > 0 and kin['crank_is_shortest'] else 'NOT a crank-rocker'}")
    lines.append(f"  min transmission angle: {kin['transmission_angle_min']:.1f} deg (at crank {kin['transmission_angle_at']:.1f})")
    lines.append(f"  carriage swing: {kin['swing_deg']:.1f} deg  (vertical {kin['bar_vertical']['psi']:.1f}, horizontal {kin['bar_horizontal']['psi']:.1f})")
    lines.append(f"  rod P travel along the bar: {kin['slot_travel'][0]:.2f} .. {kin['slot_travel'][1]:.2f} mm; slot arc centres "
                 f"{kin['slot_arc_centres'][0]:.2f} .. {kin['slot_arc_centres'][1]:.2f}; margin {kin['slot_margin']:.2f} mm")
    lines.append("")
    lines.append("Timing (crank angle = coupler pin, CCW from +X)")
    lines.append(f"  drum indexes for crank {kin['index_window_theta'][0]:.1f} .. {kin['index_window_theta'][1]:.1f} deg (135 deg), rests for 225 deg")
    bv, bh = kin["bar_vertical"], kin["bar_horizontal"]
    lines.append(f"  carriage vertical (plate on platform) at crank {bv['theta']:.1f}: {'during index - OK' if bv['during_index'] else 'NOT during index'}")
    lines.append(f"  carriage horizontal (plate at drum) at crank {bh['theta']:.1f}: {'during rest - OK' if not bh['during_index'] else 'DURING INDEX'}")
    lines.append(f"  plate clearance to the drum's swept circle while the drum turns: {kin['plate_corner_to_drum_sweep_while_indexing']:.1f} mm")
    lines.append(f"  plate face to drum flat at rest: {kin['plate_face_to_drum_flat_at_rest']:.2f} mm")
    lines.append(f"  plate above platform (carriage vertical): {kin['plate_to_platform_gap']:.2f} mm")
    lines.append(f"  Geneva pin to slot bottom at mid-index: {kin['geneva_pin_to_slot_bottom']:.2f} mm")
    lines.append(f"  Geneva locking arcs clear of the slot sides by: {kin['geneva_arc_to_slot_side']:.2f} mm")
    lines.append("")
    lines.append(f"Part clearances over a full crank turn ({len(pairs)} pairs share a Y layer; "
                 f"1 deg steps for the Geneva parts, 2 deg for the rest)")
    lines.append(f"  overlaps: {len(overlaps)};  parts closer than {D.MIN_CLEAR} mm that shouldn't touch: {len(too_close)}")
    for (a, b), (c, th, ys) in ranked:
        if running((a, b)):
            continue
        if c >= NEAR:
            continue
        flag = "OVERLAP" if c < 0 else ("TOO CLOSE" if c < D.MIN_CLEAR - 0.02 else "")
        lines.append(f"  {c:7.2f} mm  {a} / {b}  (crank {th}, Y {ys[0]}..{ys[1]})  {flag}")
    lines.append(f"  all other pairs: >= {NEAR:.1f} mm at every angle")
    lines.append("")
    lines.append(f"Running fits (designed {D.RUN} mm radial; must never overlap)")
    for (a, b), (c, th, ys) in run_rows:
        flag = "OVERLAP" if c < 0 else ("TIGHT" if c < D.RUN - 0.06 else "")
        lines.append(f"  {c:7.2f} mm  {a} / {b}  (closest at crank {th})  {flag}")
    lines.append("")
    lines.append(f"Front-to-back gaps between neighbouring layers that overlap in the front view (minimum {D.PLAY} mm)")
    lines.append(f"  below minimum: {len(axial_tight)}")
    for (a, b), (gap, th) in axial_ranked:
        flag = "TOUCHING" if gap < 1e-6 else ("TIGHT" if gap < axial_min((a, b)) - 1e-6 else "")
        if not flag and axial_min((a, b)) < D.PLAY:
            flag = f"(designed thrust face, {axial_min((a, b))} wanted)"
        lines.append(f"  {gap:5.2f} mm  {a} / {b}  {flag}")
    lines.append("")
    pw = hc["passes_over_wheel"]
    lines.append(f"Crank handle (arm and knob) vs the Geneva wheel and its pin head (wanted >= {HANDLE_MIN} mm)")
    lines.append(f"  closest {hc['mm']:.2f} mm: handle layer Y {hc['handle_y'][0]}..{hc['handle_y'][1]} to the "
                 f"{hc['target'].replace('_', ' ')} at crank {hc['crank']} deg"
                 f"{' (front to back, passing over it)' if hc['over_front_view'] else ''}"
                 f"  {'OK' if hc['mm'] >= HANDLE_MIN - 1e-6 else 'TOO CLOSE'}")
    if pw:
        lines.append(f"  the handle passes over the wheel's face for crank {pw[0]}..{pw[1]} deg ({pw[2]} of 360 deg)")
    lines.append("")

    def turned(r):
        if r["ccw"] is None or r["cw"] is None:
            return "turns freely (no contact in 45 deg)"
        return f"turns {r['ccw']:.2f} / {r['cw']:.2f} deg (CCW / CW) before it locks"
    lines.append(f"Wheel to drum drive: every joint must lock within {TURN_MAX} deg each way with >= {ENGAGE_MIN} mm of "
                 f"radial depth (each section turned inside the other)")
    for r in tp["path"]:
        lines.append(f"  {r['label']} (Y {r['y']}): {turned(r)}, depth {r['depth']:.2f} mm "
                     f"(r {r['band'][0]:.2f}..{r['band'][1]:.2f})  {'OK' if r['ok'] else 'FAIL'}")
    tot = tp["total"]
    lines.append(f"  the drum on the wheel: {tot[0]:.2f} / {tot[1]:.2f} deg each way  "
                 f"{'OK' if all(t is not None and t <= TURN_MAX for t in tot) else 'TOO LOOSE'}"
                 if all(t is not None for t in tot) else "  the drum on the wheel: FREE")
    lines.append("  proof that the test tells a key that locks from one that doesn't:")
    for r in tp["proof"]:
        lines.append(f"    {r['label']}: {turned(r)}, depth {r['depth']:.2f} mm -> "
                     f"{'locks' if r['locks'] else 'does NOT lock'} ({'as expected' if r['as_expected'] else 'UNEXPECTED'})")
    e, mi, mb, eb = ds["entry"], ds["mid"], ds["mid_back"], ds["entry_back"]
    lines.append(f"  strength, {KNOB_N:.0f} N at the knob and the drum jammed (torque on the wheel = Geneva pin force x its "
                 f"radius from W); margins:")
    lines.append(f"    {'':34s} {'torque':>9s}  {'hub tube':>8s} {'lugs':>6s} {'ribs':>6s} {'bearing':>7s}")
    for lab, c in ((f"pin entering a slot ({ds['entry_at_deg']:.1f} deg)", e), ("mid-index", mi)):
        lines.append(f"    {lab:34s} {c['torque_Nmm']:6.0f} N mm  {c['hub']:7.2f}x {c['lugs']:5.2f}x {c['ribs']:5.2f}x "
                     f"{c['bearing']:6.2f}x")
    weakest = min(e["lugs"], e["ribs"], e["bearing"])
    lines.append(f"    mid-index, wanted {NEED:.0f}x: {'OK' if min(mi['lugs'], mi['ribs'], mi['bearing']) >= NEED else 'TOO WEAK'};"
                 f" at the slot entry the {D.HUB_D:.0f} mm hub itself is {e['hub']:.2f}x (the base's {D.HOLE_HUB:.1f} "
                 f"bearing sets it), the lugs "
                 f"and ribs {weakest:.2f}x = {weakest / e['hub']:.2f} of it (at least 0.5 wanted): "
                 f"{'OK' if weakest >= 0.5 * e['hub'] else 'TOO WEAK'}")
    lines.append(f"    with the drum {D.END_PLAY} back on the wheel pin's end play (lugs {mb['engage_mm']:.1f} mm in): "
                 f"mid-index lugs {mb['lugs']:.2f}x, bearing {mb['bearing']:.2f}x; slot entry {eb['lugs']:.2f}x, "
                 f"{eb['bearing']:.2f}x")
    lines.append("")
    lines.append(f"Thinnest wall in each printed part (minimum {D.MIN_WALL} mm; corners and the crescent's tapering horns "
                 f"are angles, not walls)")
    for k, (w, z, xy) in walls.items():
        lines.append(f"  {w:5.2f} mm  {k}" + (f"  at z {z}, xy {xy}  TOO THIN" if k in thin else ""))
    lines.append("")
    lines.append(f"Strength: {KNOB_N:.0f} N at the knob ({st['torque_Nmm']:.0f} N mm at the crank), what it drives jammed at "
                 f"its worst position (friction {MU} limits the force where a toggle or the Geneva pin's entry")
    lines.append(f"would lock solid). Allowable: {ALLOW_ALONG:.0f} MPa along the filaments (pins printed lying down), "
                 f"{ALLOW_ACROSS:.0f} MPa across the layers (hubs printed upright); wanted {NEED:.0f}x on the replacements")
    for r in st["rows"]:
        flag = ("" if r["margin"] >= NEED else ("  TOO WEAK" if r["needed"] else r["note"]))
        lines.append(f"  {r['part']:40s} {r['force_N']:6.1f} N x {r['arm_mm']:4.2f} mm = {r['moment_Nmm']:6.1f} N mm; "
                     f"Z {r['z_mm3']:6.2f} mm3 -> {r['stress_MPa']:5.1f} MPa, margin {r['margin']:4.1f}x{flag}")
        lines.append(f"  {'':40s} {r['case']}")
    lines.append("")
    lines.append(f"RESULT: {'PASS' if ok else 'FAIL'}   ({time.time() - t0:.0f} s)")
    text = "\n".join(lines)
    print(text)
    with open(os.path.join(HERE, "check_report.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    with open(os.path.join(HERE, "check_report.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(envelope=dict(x=env[:2], y=(ymin, ymax), z=env[2:], size=size, fits=fits), kinematics=kin,
                       clearances=[dict(a=a, b=b, min_mm=round(c, 3), crank=th, y=ys, running=running((a, b)))
                                   for (a, b), (c, th, ys) in ranked],
                       overlaps=len(overlaps), too_close=len(too_close),
                       thinnest_walls={k: round(v[0], 2) for k, v in walls.items()},
                       strength=st, handle_clearance=hc, torque_path=tp, drive_strength=ds,
                       plate_reach=dict(new=reach_new, old=reach_old), finger_clearance=dict(new=finger_new, old=finger_old),
                       plate_play=play, scale_audit=audit, timing_compare=timing, print_sizes=beds,
                       crank_float=dict(new=float_new, old=float_old), handle_pin_tension=tie_t,
                       axial_play=[dict(a=a, b=b, gap_mm=round(g, 3)) for (a, b), (g, th) in axial_ranked],
                       result=ok), fh, indent=1)
    return ok


if __name__ == "__main__":
    main()
