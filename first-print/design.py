"""RotatingDrumTolerance - design data (single source of truth for the build, the checks and the guide).

RotatingDrum3's mechanism made printable and small enough for a 150 x 70 x 70 mm box:
  * every pivot position, link length and Geneva dimension is RotatingDrum3's times S = 0.45 (the
    height, 145.6 mm with the drum corners, sets it), so every angle and all the timing are unchanged;
  * fits, clearances and wall thicknesses are NOT scaled: they are set for FDM printing
    (0.4 mm nozzle, 0.2 mm layers, PLA) by the rules under "print fits";
  * the front-to-back stack is redesigned (not scaled) to fit 66 mm;
  * every part is printed: nothing is bought.

Changes from RotatingDrum3 (see README):
  * transfer bars and plate are one printed carriage (no plate screws);
  * snap-fit pivot pins (printed) at C, J and both A joints, instead of M3 screws and nyloc nuts;
  * no D-shafts: the crank arm's printed hub turns in the base and keys into the driver with a D key;
    the Geneva wheel's printed hub turns in the base and drives the drum with 4 lugs on its end that sit
    between 4 ribs in the drum plate (any of its 4 positions times the drum correctly), and a printed snap
    pin holds the wheel on;
  * no rod M: each rocker has its own printed hub turning in its post;
  * printed pins instead of steel: rod P (D head in the rear post, snap lip at the front), the drum's stub
    axle (D head in the rear post, snap lip inside the drum); printed lying on their flats, every one is held
    by a head and a lip or by its neighbours, never by a press fit.  The Geneva drive pin is printed with the
    driver.  A drum spacer and a real crank handle, 2 mm in front of the Geneva wheel.

Coordinates (mm)
  X  from the platform toward the drum        Z  up
  Y  front to rear; Y = 0 is where the knob used to start (the knob now starts at Y = -1.1)
  Angles are measured from +X, CCW as seen from the front (from +X toward +Z).

Every part is 2.5-D: 2-D shapes in its local (x, y) plane, boss/cut-extruded over local z ranges,
applied in order.  An Instance places a part: local (x, y) -> [flip y] -> rotate phi -> translate to
(X, Z); local z -> Y = y_off + z (or y_off - z when flipped about the local x axis).  So every part's
SolidWorks Front Plane (local z = 0) sits at Y = y_off: that is what the Y distance mates use.
"""
import math

S = 0.45             # planar scale from RotatingDrum3

# ============================================================== layout (X, Z)
P = (0.0, 94.0 * S)          # carriage slot rod (top of both left posts)
M = (51.0 * S, 43.0 * S)     # rocker pivot rod
O = (134.0 * S, 41.0 * S)    # crank axis
W = (134.0 * S, 94.0 * S)    # drum axis

# ============================================================== linkage
R_CRANK = 22.6 * S           # coupler crank pin radius            10.17
L_COUPLER = 79.7 * S         # coupler, pin to pin                 35.87
R_ROCK_A = 51.0 * S          # rocker M -> A (carriage pin)        22.95
R_ROCK_J = 32.0 * S          # rocker M -> J (coupler pin)         14.40
ROCK_J_DEG = 150.0           # J sits 150 deg CCW from A (bell crank; straight would be a dead point)

# ============================================================== print fits (not scaled)
RUN = 0.25           # radial running clearance: pins, rods, hubs, slots
GAP = 0.4            # front-to-back gap between neighbouring moving faces
PLAY = 0.3           # minimum front-to-back gap the check accepts
MIN_CLEAR = 0.5      # parts that shouldn't touch: closest approach over the whole cycle
MIN_WALL = 1.2       # 3 perimeters
SLIDE = 0.1          # keys in sockets, per side
SPIGOT = 0.15        # drum front plate spigot in the shell, per side (snug; the frame holds the drum together)
LOCATE = 0.1         # a printed pin located in a printed hole, on the diameter (holes print ~0.1 small: snug).
                     # Heads, snap lips or neighbouring parts hold every pin in, never the fit
POCKET = 0.15        # D-shaped head pockets that set which way a pin's flat faces, per side
END_PLAY = 0.3       # snap lips: end play past the face they click behind
FLAT_DEPTH = 0.3     # printed pins lie on a flat this deep (it also cuts their heads into a D)
HUB_D = 7.0                          # printed hubs at O and W, and the rear rocker's hub at M
HOLE_HUB = HUB_D + 2 * RUN           # 7.5 bearing holes in the posts
ROCK_HUB_D = 10.5                    # front rocker's hub: carries the rocker, cantilevered from the front post
HOLE_ROCK = ROCK_HUB_D + 2 * RUN     # 11.0
ROCK_SHOULDER_D = 11.5               # its shoulder against the front post's rear face

# snap-fit pivot pin (printed lying on its flat): head, shank, slot, barbed lip with a stepped lead-in
PIN_D = 4.0
HOLE_PIN = PIN_D + 2 * RUN           # 4.5
PIN_HEAD_D, PIN_HEAD_T = 6.4, 1.2
PIN_SEAT_D = PIN_HEAD_D + 0.4        # head recess
PIN_BOSS_R = PIN_SEAT_D / 2 + MIN_WALL   # link bosses around the pin holes (4.6)
PIN_STACK = 6.0                      # head seat -> far face of the second link (all four joints)
PIN_GRIP = PIN_STACK + 0.3           # head underside -> lip shoulder (0.3 mm end play)
PIN_LIP_D, PIN_LIP_L = 5.1, 0.8      # 0.3 mm catch on each side past the 4.5 hole
PIN_LEAD = ((4.6, 0.3), (4.1, 0.3))  # lead-in steps after the lip
PIN_SLOT_W, PIN_SLOT_FROM = 1.2, 2.0  # split from 0.8 mm under the head to the tip
PIN_FLAT = 1.75                      # print flat, this far below the axis
PIN_LEN = PIN_HEAD_T + PIN_GRIP + PIN_LIP_L + sum(l for _, l in PIN_LEAD)    # 8.9
PIN_OUT = PIN_LEN - PIN_HEAD_T - PIN_STACK   # how far the tip stands past the far face  1.7

# ============================================================== Geneva drive
GEN_N = 8
GEN_C = 53.0 * S                                  # centre distance O-W           23.85
GEN_A = GEN_C * math.sin(math.pi / GEN_N)         # pin circle radius              9.13
GEN_R = GEN_C * math.cos(math.pi / GEN_N)         # slot-mouth radius             22.03
GEN_PHASE = 76.0                                  # Geneva pin leads the coupler pin by 76 deg (CCW)
GEN_PIN_D = 4.0                                   # printed drive pin (3x the bending strength it needs)
GEN_SLOT_W = GEN_PIN_D + 2 * RUN                  # 4.5
GEN_SLOT_END = 12.1                               # innermost point of each slot from W (0.62 past the pin)
GEN_OUTER_R = 49.5 * S                            # 22.28
GEN_LOCK_ARC_R = GEN_A - GEN_SLOT_W / 2 - MIN_WALL    # 6.18: concave locking arcs, a MIN_WALL tooth from each slot
LOCK_DISC_R = GEN_LOCK_ARC_R - 0.3                # locking disc (crescent) on the driver
RELIEF_R = GEN_OUTER_R + MIN_CLEAR                # driver relief, centred GEN_C along the pin line
DRV_BASE_R = 13.5                                 # driver base plate (holds the pin and its head pocket)
KNOB_R_POS, KNOB_D = 13.0, 6.5                    # crank handle: knob centre radius and diameter

# ============================================================== carriage (s along the bar from A, n across)
BAR_W, BAR_T = 7.5, 3.0
BAR_TAIL = -62.0 * S - 0.2                        # rounded tail tip (MIN_WALL past the slot) -28.1
BAR_END = 22.5 * S                                # plate's outer face               10.13
PLATE_T = 2.0
PLATE_S = (BAR_END - PLATE_T, BAR_END)
PLATE_H = 37.0 * S                                # across the bar                   16.65
WALL_S0 = 10.5 * S                                # end walls joining plate and bars  4.73
WALL_T = 2.0
SLOT_MARGIN = 0.6                                 # rod P to slot ends, at the extremes

# ============================================================== drum
DRUM_AF = 95.5 * S                                # across flats                      42.98
DRUM_APO = DRUM_AF / 2
DRUM_CORNER_R = DRUM_APO / math.cos(math.pi / 8)  # 23.26
DRUM_WALL, DRUM_FLOOR, DRUM_PLATE_T = 1.6, 1.6, 2.0
SPIGOT_L, SPIGOT_RING = 3.0, 2.0
KEY_APO = 3.45                                    # the old octagon key (apothem, corners rounded to the hub);
                                                  # socket + SLIDE.  Only the coupons still use it: the wheel
                                                  # now drives the drum with lugs (DRIVE_*)
D_KEY_R, D_KEY_FLAT = 3.0, 2.2                    # crank hub's D key; socket + SLIDE

# ============================================================== Y stack (front -> rear)
T = dict(knob=5.5, handle_arm=2.5, wheel=3.0, drv_base=3.5, post_f=3.6, crank=4.0, coupler=3.0,
         rocker_f=3.0, bar=BAR_T, inner=19.0, rocker_r=4.0, post_r=4.2)


def _stack():
    y = {}
    y["knob"] = (0.0, T["knob"])
    y["handle_arm"] = (y["knob"][1], y["knob"][1] + T["handle_arm"])
    w0 = y["handle_arm"][1] + GAP
    y["wheel"] = (w0, w0 + T["wheel"])
    y["crescent"] = (y["handle_arm"][1], y["wheel"][1] + GAP)
    y["drv_base"] = (y["crescent"][1], y["crescent"][1] + T["drv_base"])
    seq = [("post_f", None), ("crank", GAP), ("coupler", GAP), ("rocker_f", GAP), ("bar_f", GAP),
           ("inner", 0.0), ("bar_r", 0.0), ("rocker_r", GAP), ("post_r", GAP)]
    at = y["drv_base"][1] + GAP
    for name, gap in seq:
        at += gap or 0.0
        t = T.get(name, BAR_T)
        y[name] = (at, at + t)
        at += t
    # drum: from just behind the C pin's tip (which stands out of the coupler) to the rear rocker's face
    y["drum"] = (y["coupler"][1] + PIN_OUT + MIN_CLEAR, y["rocker_r"][1])
    return y


Y = _stack()
# The crank handle stands HANDLE_GAP in front of the Geneva wheel.  At 0.4 the printed arm rubbed the wheel: the
# driver can float 0.4 back to the front post and the wheel 0.4 forward, and the driver tilts a little on its
# D key.  Only the driver changes: the handle arm moves forward, the crescent reaches forward to carry it, and
# the knob is 0.5 shorter so the depth stays 66.0.  Y = 0 stays where it was (every other part is unchanged),
# so the knob now starts at Y = -1.1.
HANDLE_GAP = 2.0
KNOB_L = 5.0
Y["handle_arm"] = (Y["wheel"][0] - HANDLE_GAP - T["handle_arm"], Y["wheel"][0] - HANDLE_GAP)
Y["knob"] = (Y["handle_arm"][0] - KNOB_L, Y["handle_arm"][0])
Y["crescent"] = (Y["handle_arm"][1], Y["crescent"][1])
DRUM_Y0 = Y["drum"][0]                            # front plate's front face
DRUM_SHELL_Y0 = DRUM_Y0 + DRUM_PLATE_T            # shell (with floor) runs to the rear rocker's face
ENVELOPE = (146.0, 66.0, 66.0)                    # X, Y, Z: a 150 x 70 x 70 box less 2 mm on each side

# ============================================================== printed pins (head, shank, lip; see pin_part)
# rod P: in from the back, D head in a pocket in the rear post, located by every base hole it passes, lip
# clicking out past the front post's front face.  Its flat faces down-right (-45 deg), between the
# directions the carriage's slot sides press it from (the carriage swings -90 .. 0 deg)
ROD_P_D, ROD_P_HEAD, ROD_P_POCKET = 4.0, (7.0, 1.5), 1.6
ROD_P_SLOT = ROD_P_D + 2 * RUN                    # 4.5: the carriage slides on it
ROD_P_HOLE = ROD_P_D + LOCATE                     # 4.1 through the base
ROD_P_FLAT_DEG = -45.0
ROD_P_Y0 = Y["post_r"][1] - ROD_P_POCKET + ROD_P_HEAD[1]      # head's outer face (inserted from the back)
ROD_P_GRIP = (Y["post_r"][1] - ROD_P_POCKET) - Y["post_f"][0] + END_PLAY
ROD_P_SPLIT = Y["post_f"][1] + 6.0                # slit from here to the tip: inside the front boss, clear of
                                                  # the carriage
# Geneva drive pin: printed with the driver (it was a separate pin, part 14, dropped in from the driver's back).
# It stands upright in the print, so its layers run across it; a stepped collar at its root fills most of the
# 0.4 mm gap behind the wheel and moves the most loaded section forward.  The collar stays inside the slot's
# width (0.15 mm per side), so it never passes over the wheel, and stops 0.1 mm short of the wheel's rear face
DRIVE_PIN_HOLE = GEN_PIN_D + LOCATE               # the tolerance coupon's 4.1 row (no longer used by the driver)
DRIVE_PIN_TIP = Y["wheel"][0] - 1.1               # 1.1 mm in front of the wheel, as the dowel was
PIN_COLLAR = ((4.2, 0.2), (4.1, 0.1))             # (diameter, length) from the driver's base plate forward
DRV_SOCKET_SLIDE = 0.05                           # the driver's D socket on the crank's key, per side: snugger
                                                  # than SLIDE so the handle can't tilt into the wheel
# drum stub axle: in from the back, D head in a pocket in the rear post (flat down: the drum hangs on its
# top), lip clicking past the drum floor's hub inside the drum.  The drum turns on it
STUB_D, STUB_HEAD, STUB_POCKET = 4.0, (6.0, 1.2), 1.3
STUB_HOLE = STUB_D + LOCATE                       # 4.1 in the rear post
STUB_RUN = STUB_D + 2 * RUN                       # 4.5 in the drum floor and its hub
STUB_HUB = 2.4                                    # hub on the inside of the drum floor
STUB_Y0 = Y["post_r"][1] - STUB_POCKET + STUB_HEAD[1]
STUB_GRIP = (Y["post_r"][1] - STUB_POCKET) - (Y["drum"][1] - DRUM_FLOOR - STUB_HUB) + END_PLAY
# wheel pin (instead of the M3 screw): head on the wheel's front face, lip clicking past a catch behind
# the drum plate's octagon socket
WHEEL_PIN_D, WHEEL_PIN_HEAD = 4.0, (6.4, 1.4)     # like the snap pins: their split prongs keep MIN_WALL
WHEEL_PIN_HOLE = WHEEL_PIN_D + 2 * RUN            # 4.5 through the wheel, its hub and key, and the catch
CATCH_T = 1.5
WHEEL_PIN_Y0 = Y["wheel"][0] - WHEEL_PIN_HEAD[1]
WHEEL_PIN_GRIP = DRUM_Y0 + DRUM_PLATE_T + CATCH_T - Y["wheel"][0] + END_PLAY
PIN_TRAP_R = DRV_BASE_R                           # disc on the front post behind the driver (it held the separate
                                                  # drive pin in; the base is unchanged)
# Geneva wheel -> drum drive: lugs on the end of the wheel's hub sit between ribs in the drum front plate's
# centre hole.  The octagon key it replaces never locked: rounded to r 3.5 so it passes the 7.5 W bearing, it
# sat inside the socket's flats (r 3.55), so only friction turned the drum.  The hub stays a 7.0 tube round
# the wheel pin's 4.5 hole, so the lugs are notches cut right through its 1.25 wall
DRIVE_N = 4                                       # lugs and ribs every 90 deg: the drum goes on 4 ways, all alike
                                                  # for an octagon.  4 thin ribs share the load better than 2 wide
DRIVE_RIB_W = 1.4                                 # rib width (MIN_WALL and a little)
DRIVE_SLIDE = 0.05                                # rib in its notch, per side (as the driver's D socket): the drum
                                                  # turns at most 0.84 deg on the wheel each way
DRIVE_NOTCH_W = DRIVE_RIB_W + 2 * DRIVE_SLIDE     # 1.5
DRIVE_LUG_L = 1.0                                 # how far the lugs reach into the plate: short lugs bend less
DRIVE_NOTCH_FRONT = 0.1                           # the notches start this far in front of the plate (no faces touch)
DRIVE_BORE = HUB_D + 2 * SLIDE                    # 7.2: the plate's centre hole round the lugs
DRIVE_RIB_TIP = WHEEL_PIN_HOLE / 2 + 0.2          # 2.45: the ribs stop short of the wheel pin's hole


def drive_strips(r0, r1, w):
    """the DRIVE_N radial strips (notches in the wheel's hub, ribs in the plate), from r0 to r1, w wide"""
    return [seg(polar(r0, 360.0 * k / DRIVE_N), polar(r1, 360.0 * k / DRIVE_N), w) for k in range(DRIVE_N)]


# ============================================================== 2-D shapes
def _ccw(pts):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else list(reversed(pts))


class Circle:
    kind = "circle"

    def __init__(self, cx, cy, r):
        self.cx, self.cy, self.r = cx, cy, r

    def contains(self, x, y):
        return (x - self.cx) ** 2 + (y - self.cy) ** 2 < self.r ** 2

    def boundary(self, step):
        n = max(12, int(2 * math.pi * self.r / step))
        for k in range(n):
            t = 2 * math.pi * k / n
            c, s = math.cos(t), math.sin(t)
            yield self.cx + self.r * c, self.cy + self.r * s, c, s

    def bbox(self):
        return self.cx - self.r, self.cy - self.r, self.cx + self.r, self.cy + self.r


class Poly:
    """convex polygon"""
    kind = "poly"

    def __init__(self, pts):
        self.pts = _ccw([tuple(p) for p in pts])

    def contains(self, x, y):
        for (ax, ay), (bx, by) in zip(self.pts, self.pts[1:] + self.pts[:1]):
            if (bx - ax) * (y - ay) - (by - ay) * (x - ax) <= 0:
                return False
        return True

    def boundary(self, step):
        for (ax, ay), (bx, by) in zip(self.pts, self.pts[1:] + self.pts[:1]):
            L = math.hypot(bx - ax, by - ay)
            nx, ny = (by - ay) / L, -(bx - ax) / L
            n = max(1, int(L / step))
            for k in range(n):
                t = (k + 0.5) / n
                yield ax + (bx - ax) * t, ay + (by - ay) * t, nx, ny

    def bbox(self):
        xs, ys = [p[0] for p in self.pts], [p[1] for p in self.pts]
        return min(xs), min(ys), max(xs), max(ys)


def rect(x0, y0, x1, y1):
    return Poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def seg(p, q, w):
    """rectangle of width w along segment p -> q"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ox, oy = -dy / L * w / 2, dx / L * w / 2
    return Poly([(p[0] + ox, p[1] + oy), (q[0] + ox, q[1] + oy), (q[0] - ox, q[1] - oy), (p[0] - ox, p[1] - oy)])


def ngon(n, apothem, flat_normal_deg=0.0, cx=0.0, cy=0.0):
    """regular polygon; one flat's outward normal at flat_normal_deg"""
    R = apothem / math.cos(math.pi / n)
    return Poly([(cx + R * math.cos(math.radians(flat_normal_deg + 180.0 / n + 360.0 * k / n)),
                  cy + R * math.sin(math.radians(flat_normal_deg + 180.0 / n + 360.0 * k / n))) for k in range(n)])


def polar(r, deg, cx=0.0, cy=0.0):
    return cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg))


def oct_key(apothem, r_max, cx=0.0, cy=0.0):
    """octagon (flats facing 0, 45 ... deg) with its corners rounded off at radius r_max"""
    pts = []
    for k in range(96):
        t = 360.0 * k / 96
        phi = (t + 22.5) % 45.0 - 22.5                    # angle from the nearest flat's normal
        pts.append(polar(min(apothem / math.cos(math.radians(phi)), r_max), t, cx, cy))
    return Poly(pts)


def teardrop(cx, cy, r, deg=90.0):
    """circle + a 45-degree point toward deg (straight up in the print): no support needed"""
    k = r * math.sqrt(2)
    pts = [polar(r, deg - 45.0, cx, cy), polar(k, deg, cx, cy), polar(r, deg + 45.0, cx, cy)]
    return [Circle(cx, cy, r), Poly(pts)]


def d_shape(r, flat, normal_deg=180.0, cx=0.0, cy=0.0):
    """D profile: circle r with a flat 'flat' from the centre, the flat's outward normal at normal_deg
    (a circle plus a polygon of the circle's chord side, which together are the D)"""
    a = math.acos(flat / r)
    n = 24
    pts = [polar(r, normal_deg + math.degrees(a) + (360.0 - 2 * math.degrees(a)) * k / n, cx, cy) for k in range(n + 1)]
    return [Poly(pts)]


def d_pocket(head, d, flat_deg, cx, cy, teardrop_top=True):
    """pocket for a printed pin's D head (the pin's print flat, FLAT_DEPTH into its shank of diameter d, cuts
    the head), POCKET bigger per side; flat_deg = the flat's outward normal.  teardrop_top: a 45-degree point
    on top, for pockets that print horizontal"""
    r = head[0] / 2 + POCKET
    shapes = d_shape(r, d / 2 - FLAT_DEPTH + POCKET, flat_deg, cx, cy)
    if teardrop_top:
        shapes.append(Poly([polar(r, 45.0, cx, cy), polar(r * math.sqrt(2), 90.0, cx, cy), polar(r, 135.0, cx, cy)]))
    return shapes


# ============================================================== parts
class Feature:
    def __init__(self, op, shapes, z0, z1, label=""):
        self.op, self.shapes, self.z0, self.z1, self.label = op, list(shapes), z0, z1, label


class Part:
    """num/file: catalog part number and file name.  bed = face that goes on the print bed: 'zmax' / 'zmin'
    (local z faces), 'upright' (local -y face: the base, the pins, the coupon tab), 'plate' (the carriage's
    plate face).  axes: named reference axes {name: (x, y)} parallel to local z, for the assembly mates.
    planes: named reference planes {name: z} parallel to the local xy plane; 'PL_slot' = local y = 0."""

    def __init__(self, name, num, title, color, qty=1, printed=True, bed="zmax", notes="", spares=0):
        self.name, self.num, self.title, self.color, self.qty = name, num, title, color, qty
        self.printed, self.bed, self.notes, self.spares = printed, bed, notes, spares
        self.hardware = False
        self.features = []
        self.axes, self.planes = {}, {}

    @property
    def file(self):
        return f"{self.num}_{self.name}"

    def boss(self, shapes, z0, z1, label=""):
        self.features.append(Feature("boss", shapes if isinstance(shapes, list) else [shapes], z0, z1, label))
        return self

    def cut(self, shapes, z0, z1, label=""):
        self.features.append(Feature("cut", shapes if isinstance(shapes, list) else [shapes], z0, z1, label))
        return self

    def inside(self, x, y, z):
        ins = False
        for f in self.features:
            if f.z0 < z < f.z1 and any(s.contains(x, y) for s in f.shapes):
                ins = f.op == "boss"
        return ins

    def z_range(self):
        return min(f.z0 for f in self.features), max(f.z1 for f in self.features)

    def ref(self, axes=None, slot=False):
        self.axes.update(axes or {})
        z0, z1 = self.z_range()
        self.planes.update(PL_front=z0, PL_back=z1)
        if slot:
            self.planes["PL_slot"] = None
        return self


# catalog colours: distinct hues, alternating light and dark so neighbours also differ in greyscale
COLORS = {
    "base": (0.85, 0.83, 0.78), "rocker_front": (0.12, 0.54, 0.54), "rocker_rear": (0.50, 0.82, 0.78),
    "rod_P": (0.95, 0.56, 0.17), "carriage": (0.35, 0.63, 0.31), "snap_pin": (0.95, 0.81, 0.39),
    "drum_shell": (0.31, 0.36, 0.42), "drum_front_plate": (0.55, 0.76, 0.95), "drum_spacer": (1.00, 0.62, 0.66),
    "geneva_wheel": (0.18, 0.44, 0.72), "crank_arm": (0.82, 0.29, 0.29), "coupler": (0.56, 0.42, 0.76),
    "geneva_driver": (0.61, 0.42, 0.19), "drive_pin": (0.80, 0.25, 0.55), "stub_axle": (0.66, 0.68, 0.70),
    "wheel_pin": (0.13, 0.13, 0.14), "coupon": (0.95, 0.81, 0.39),
}


def base_part():
    """side frames + cross rails + platform in one piece; local x, y = global X, Z; local z = Y.
    Prints upright (bottom rails on the bed): every hole along Y has a hidden teardrop top, so no supports."""
    p = Part("base", "01", "Base (frames, rails and platform in one piece)", COLORS["base"], bed="upright",
             notes="prints upright on its bottom rails; holes have teardrop tops, no supports")
    s = S
    (f0, f1), (r0, r1) = Y["post_f"], Y["post_r"]
    rail_top = 8 * s
    posts = [(-4 * s, 4 * s, P[1]), (46 * s, 56 * s, M[1]), (128 * s, 140 * s, W[1])]
    frame = [rect(-5 * s, 0, 141 * s, rail_top)] + [rect(x0, 0, x1, top) for x0, x1, top in posts]
    # plinths stiffen the posts where they meet the rail (instead of RotatingDrum3's triangular gussets)
    plinths = [rect(x0 - 2.5, rail_top - 0.01, x1 + 2.5, rail_top + 3.0) for x0, x1, _ in posts]
    for z0, z1, front in ((f0, f1, True), (r0, r1, False)):
        p.boss(frame, z0, z1, "rail and posts")
        p.boss(plinths, z0, z1, "plinths")
        # round bosses, big enough for MIN_WALL above the holes' (hidden) teardrop tops.  Front: a disc at O
        # behind the driver keeps the Geneva drive pin's head in its pocket (filled down to the rail: no
        # overhang).  Rear: room for the head pockets of rod P and the stub axle
        if front:
            p.boss([Circle(*P, 4.5), Circle(*M, 9.0), Circle(*O, PIN_TRAP_R),
                    rect(O[0] - PIN_TRAP_R, 0, O[0] + PIN_TRAP_R, O[1]), Circle(*W, 6.5)], z0, z1, "pivot bosses")
        else:
            p.boss([Circle(*P, 6.5), Circle(*M, 6.5), Circle(*W, 5.7)], z0, z1, "pivot bosses")
    # cross rails; the one under O is lower so the crank pin's links clear it at the bottom of the turn
    p.boss([rect(-4 * s, 0, 4 * s, 8 * s), rect(130 * s, 0, 138 * s, 2.8)], f1, r0, "cross rails")
    # platform (outfeed table) on front-to-back ribs that stand on the bed (bridges < 10 mm)
    py0, py1 = Y["inner"][0] + 0.5, Y["inner"][1] - 0.5
    top = 15.0 * s
    p.boss(rect(-58 * s, top - 2.0, 42 * s, top), py0, py1, "platform")
    ribs = [rect(-58 * s, 0, -52 * s, top - 2.0), rect(-4 * s, 8 * s, 4 * s, top - 2.0)]
    ribs += [rect(c * s - 0.8, 0, c * s + 0.8, top - 2.0) for c in (-40, -20, 20, 40)]
    p.boss(ribs, py0, py1, "platform ribs")
    # P bosses: thrust faces for the carriage; teardrop-shaped (point up) so the rod's teardrop hole keeps
    # MIN_WALL on top while the rockers that swing past underneath keep their clearance
    p.boss(teardrop(*P, 3.5), f1, Y["bar_f"][0] - GAP, "P boss, front")
    p.boss(teardrop(*P, 3.5), Y["bar_r"][1] + GAP, r0, "P boss, rear")
    # holes (teardrop): rod P located by every base hole it passes, its D head in a pocket in the rear post;
    # the rockers' hubs at M, the crank and wheel hubs at O and W; the stub axle located in the rear post
    p.cut(teardrop(*P, ROD_P_HOLE / 2), f0, Y["bar_f"][0] - GAP, "rod P, front post and boss")
    p.cut(teardrop(*P, ROD_P_HOLE / 2), Y["bar_r"][1] + GAP, r1 - ROD_P_POCKET, "rod P, rear boss and post")
    p.cut(d_pocket(ROD_P_HEAD, ROD_P_D, ROD_P_FLAT_DEG, *P), r1 - ROD_P_POCKET, r1, "rod P head pocket")
    p.cut(teardrop(*M, HOLE_ROCK / 2), f0, f1, "M bearing, front (front rocker's hub)")
    p.cut(teardrop(*M, HOLE_HUB / 2), r0, r1, "M bearing, rear (rear rocker's hub)")
    p.cut(teardrop(*O, HOLE_HUB / 2), f0, f1, "O bearing (crank hub)")
    p.cut(teardrop(*W, HOLE_HUB / 2), f0, f1, "W bearing (wheel hub)")
    p.cut(teardrop(*W, STUB_HOLE / 2), r0, r1 - STUB_POCKET, "stub axle")
    p.cut(d_pocket(STUB_HEAD, STUB_D, -90.0, *W), r1 - STUB_POCKET, r1, "stub axle head pocket (flat down)")
    return p.ref(dict(AX_P=P, AX_M=M, AX_O=O, AX_W=W))


def snap_pin_part():
    """local z = pin axis from the head's outer face; printed lying on its flat (local -y)"""
    p = Part("snap_pin", "06", "Snap-fit pivot pin", COLORS["snap_pin"], qty=4, spares=1, bed="upright",
             notes="print lying on its flat, split vertical; the split prongs flex along the layers")
    z = 0.0
    p.boss(Circle(0, 0, PIN_HEAD_D / 2), z, z + PIN_HEAD_T, "head")
    z += PIN_HEAD_T
    p.boss(Circle(0, 0, PIN_D / 2), z, z + PIN_GRIP, "shank")
    z += PIN_GRIP
    p.boss(Circle(0, 0, PIN_LIP_D / 2), z, z + PIN_LIP_L, "lip")
    z += PIN_LIP_L
    for d, l in PIN_LEAD:
        p.boss(Circle(0, 0, d / 2), z, z + l, "lead-in")
        z += l
    p.cut(rect(-PIN_SLOT_W / 2, -5, PIN_SLOT_W / 2, 5), PIN_SLOT_FROM, z, "split")
    p.cut(rect(-5, -5, 5, -PIN_FLAT), 0, z, "print flat")
    return p.ref(dict(AX_pivot=(0.0, 0.0)))


def pin_part(name, num, title, d, head, grip, lip=False, split_from=None, qty=1, spares=0, notes=""):
    """printed pin lying on its flat (local -y, FLAT_DEPTH into the shank, so the head becomes a D); local
    z = pin axis from the head's outer face: head (diameter, thickness), shank d for `grip` (head underside
    to the lip's shoulder), then with lip the snap pin's barbed lip and stepped lead-in scaled to d, and a
    slit from split_from to the tip for the prongs to flex on (the slit is vertical as printed, so the
    prongs bend along the layers)"""
    p = Part(name, num, title, COLORS[name], qty=qty, spares=spares, bed="upright", notes=notes)
    hd, ht = head
    p.boss(Circle(0, 0, hd / 2), 0.0, ht, "head")
    z = ht + grip
    p.boss(Circle(0, 0, d / 2), ht, z, "shank")
    if lip:
        for dd, length, label in ((d + 1.1, 0.8, "lip"), (d + 0.6, 0.3, "lead-in"), (d + 0.1, 0.3, "lead-in")):
            p.boss(Circle(0, 0, dd / 2), z, z + length, label)
            z += length
    if split_from is not None:
        w = 0.3 * d
        p.cut(rect(-w / 2, -hd, w / 2, hd), split_from, z, "split")
    p.cut(rect(-hd, -hd, hd, -(d / 2 - FLAT_DEPTH)), 0.0, z, "print flat")
    p.length = z
    return p.ref(dict(AX_pivot=(0.0, 0.0)))


def coupon_parts(add):
    """tolerance test: three small prints laid out together as one STL.  In every row the hole sizes run
    -0.1 / nominal / +0.1 from left to right; a notch marks the nominal column."""
    rows_flat = [("4.1 locating hole (spare row: the drive pin is now printed with the driver)", "circle", DRIVE_PIN_HOLE),
                 ("snap pins (06) and the stub axle turning in the drum (15)", "circle", HOLE_PIN),
                 ("wheel pin through the wheel and its catch (16)", "circle", WHEEL_PIN_HOLE),
                 ("D socket (crank key)", "d", D_KEY_R + SLIDE),
                 ("octagon socket (wheel key)", "oct", KEY_APO + SLIDE)]
    pitch, row_h = 9.0, 9.0
    w, h = 3 * pitch + 4.0, len(rows_flat) * row_h + 4.0
    a = add(Part("coupon_holes", "T1", "Tolerance coupon: vertical holes and sockets", COLORS["coupon"],
                 bed="zmin", notes="flat on the bed; the snap-pin row is 6.0 mm thick like two links"))
    a.boss(rect(0, 0, w, h), 0, 3.0, "plate")
    snap_row = 1
    a.boss(rect(0, 1 + snap_row * row_h, w, 1 + (snap_row + 1) * row_h), 3.0, PIN_STACK, "snap block")
    for i, (_, kind, nom) in enumerate(rows_flat):
        yc = 1 + (i + 0.5) * row_h
        top = PIN_STACK if i == snap_row else 3.0
        for j, dv in enumerate((-0.1, 0.0, 0.1)):
            xc = 2.0 + (j + 0.5) * pitch
            if kind == "circle":                  # diameter +-0.1
                shapes = [Circle(xc, yc, (nom + dv) / 2)]
            elif kind == "d":                     # +-0.05 per side (0.1 across)
                shapes = d_shape(nom + dv / 2, D_KEY_FLAT + SLIDE + dv / 2, 180.0, xc, yc)
            else:
                shapes = [ngon(8, nom + dv / 2, 0.0, xc, yc)]
            a.cut(shapes, 0, top, f"row {i + 1} {nom + dv:.2f}")
    a.cut(rect(2.0 + 1.5 * pitch - 0.6, h - 1.0, 2.0 + 1.5 * pitch + 0.6, h + 1), 0, 3.0, "nominal notch")
    a.rows = [r[0] for r in rows_flat]
    a.ref()

    rows_tab = [("rod P and the stub axle located in the base", ROD_P_HOLE),
                ("rod P sliding in the carriage slots", ROD_P_SLOT),
                ("hub bearings: crank and wheel (O, W), rear rocker (M)", HOLE_HUB),
                ("front rocker's hub bearing (M)", HOLE_ROCK)]
    pitch_t = 15.0
    wt = 3 * pitch_t + 4.0
    heights = [nom * 1.25 + 4.0 for _, nom in rows_tab]        # room for each row's teardrop and MIN_WALL
    ht = sum(heights) + 3.0
    b = add(Part("coupon_tab", "T2", "Tolerance coupon: horizontal teardrop holes (like the base)", COLORS["coupon"],
                 bed="upright", notes="stands upright like the base: its holes print horizontal"))
    b.boss(rect(0, 0, wt, ht), 0, T["post_f"], "tab")
    b.boss(rect(0, 0, wt, 3.0), -6.0, T["post_f"] + 6.0, "foot")
    top = ht
    for i, (_, nom) in enumerate(rows_tab):              # first row at the top
        yc = top - heights[i] + nom / 2 + 1.5
        top -= heights[i]
        for j, dv in enumerate((-0.1, 0.0, 0.1)):
            b.cut(teardrop(2.0 + (j + 0.5) * pitch_t, yc, (nom + dv) / 2), 0, T["post_f"], f"tab row {i + 1}")
    b.cut(rect(2.0 + 1.5 * pitch_t - 0.6, ht - 1.0, 2.0 + 1.5 * pitch_t + 0.6, ht + 1), 0, T["post_f"], "nominal notch")
    b.rows = [r[0] for r in rows_tab]
    b.ref()

    c = add(Part("coupon_pegs", "T3", "Tolerance coupon: hub pegs and keys (printed like the real ones)",
                 COLORS["coupon"], bed="zmax", notes="base on the bed, pegs up"))
    c.boss(rect(0, 0, 48.0, 14.0), 0, 2.0, "base")
    c.boss(Circle(6.0, 7.0, HUB_D / 2), -8.0, 0, "hub peg (test in T2's 7.5 holes)")
    c.boss(Circle(18.5, 7.0, ROCK_HUB_D / 2), -8.0, 0, "front rocker hub peg (test in T2's 11.0 holes)")
    c.boss(d_shape(D_KEY_R, D_KEY_FLAT, 180.0, 31.0, 7.0), -4.0, 0, "D key (test in T1)")
    c.boss(oct_key(KEY_APO, HUB_D / 2, 42.0, 7.0), -4.0, 0, "octagon key (test in T1)")
    c.ref()


def build_parts():
    parts = {}

    def add(p):
        parts[p.name] = p
        return p

    add(base_part())

    # ---- rockers (local origin M, A at +90 deg, J at +240 deg; z = Y - y0)
    a_pt, j_pt = polar(R_ROCK_A, 90), polar(R_ROCK_J, 90 + ROCK_J_DEG)
    for rear in (False, True):
        nm = "rocker_rear" if rear else "rocker_front"
        t = T["rocker_r"] if rear else T["rocker_f"]
        p = add(Part(nm, "03" if rear else "02", "Rocker, " + ("rear" if rear else "front"), COLORS[nm],
                     bed="zmin" if rear else "zmax",
                     notes=("front face on the bed, hub and A pin recess up" if rear else "rear face on the bed; M hub up")))
        p.boss(Circle(0, 0, HUB_D / 2 if rear else ROCK_SHOULDER_D / 2), 0, t)
        p.boss([seg((0, 0), a_pt, 6.0), seg((0, 0), j_pt, 6.0)], 0, t)
        p.boss([Circle(*a_pt, PIN_BOSS_R), Circle(*j_pt, PIN_BOSS_R)], 0, t)
        if rear:
            # its own hub turns in the rear post (no rod M)
            p.boss(Circle(0, 0, HUB_D / 2), t, Y["post_r"][1] - Y["rocker_r"][0], "M hub (turns in the rear post)")
            p.cut(Circle(*a_pt, HOLE_PIN / 2), 0, t, "A pin")
            p.cut(Circle(*a_pt, PIN_SEAT_D / 2), t - (t + GAP + BAR_T - PIN_STACK), t, "A pin head recess")
            p.ref(dict(AX_pivot=(0.0, 0.0), AX_A=a_pt))
        else:
            # its own hub carries it, turning in the front post (no rod M); the shoulder stands GAP off the post
            sh0 = Y["post_f"][1] + GAP - Y["rocker_f"][0]
            p.boss(Circle(0, 0, ROCK_SHOULDER_D / 2), sh0, 0, "M hub shoulder")
            p.boss(Circle(0, 0, ROCK_HUB_D / 2), Y["post_f"][0] - Y["rocker_f"][0], sh0, "M hub (turns in the front post)")
            p.cut([Circle(*a_pt, HOLE_PIN / 2), Circle(*j_pt, HOLE_PIN / 2)], 0, t, "A and J pins")
            p.cut(Circle(*a_pt, PIN_SEAT_D / 2), 0, t + GAP + BAR_T - PIN_STACK, "A pin head seat")
            p.ref(dict(AX_pivot=(0.0, 0.0), AX_A=a_pt, AX_J=j_pt))

    # ---- rod P (printed): D head in the rear post, lip clicks out past the front post
    add(pin_part("rod_P", "04", "Rod P (carriage slide rod)", ROD_P_D, ROD_P_HEAD, ROD_P_GRIP, lip=True,
                 split_from=ROD_P_Y0 - ROD_P_SPLIT,
                 notes="print lying on its flat; the slit is vertical, so the prongs flex along the layers"))

    # ---- carriage: both transfer bars and the plate in one piece (local origin A, x = s, y = n;
    #      z = Y - front bar's front face).  Prints standing on the plate face: teardrops point to -s.
    p = add(Part("carriage", "05", "Carriage (transfer bars and plate)", COLORS["carriage"], bed="plate",
                 notes="print standing on the plate's outer face; bars upright, teardrop holes"))
    zr0 = Y["bar_r"][0] - Y["bar_f"][0]
    zr1 = zr0 + BAR_T
    tail_c = BAR_TAIL + BAR_W / 2
    for z0, z1 in ((0.0, BAR_T), (zr0, zr1)):
        p.boss([rect(tail_c, -BAR_W / 2, BAR_END, BAR_W / 2), Circle(tail_c, 0, BAR_W / 2)], z0, z1, "bar")
    p.boss(rect(PLATE_S[0], -PLATE_H / 2, PLATE_S[1], PLATE_H / 2), BAR_T, zr0, "plate")
    wall = rect(WALL_S0, -BAR_W / 2, PLATE_S[0], BAR_W / 2)
    p.boss(wall, BAR_T, BAR_T + WALL_T, "front end wall")
    p.boss(wall, zr0 - WALL_T, zr0, "rear end wall")
    for z0, z1 in ((0.0, BAR_T), (zr0, zr1)):
        p.cut(teardrop(0, 0, HOLE_PIN / 2, 180.0), z0, z1, "A pin")
        p.cut([rect(BAR_SLOT[0], -ROD_P_SLOT / 2, BAR_SLOT[1], ROD_P_SLOT / 2), Circle(BAR_SLOT[1], 0, ROD_P_SLOT / 2)]
              + teardrop(BAR_SLOT[0], 0, ROD_P_SLOT / 2, 180.0), z0, z1, "slot")
    p.ref(dict(AX_A=(0.0, 0.0)), slot=True)

    add(snap_pin_part())

    # ---- drum shell with its floor (local origin W, z = Y - shell front)
    p = add(Part("drum_shell", "07", "Drum shell (octagonal, 8 windows)", COLORS["drum_shell"], bed="zmax",
                 notes="prints standing on its floor; window tops bridge 8 mm"))
    L = Y["drum"][1] - DRUM_SHELL_Y0
    p.boss(ngon(8, DRUM_APO), 0, L, "walls")
    p.cut(ngon(8, DRUM_APO - DRUM_WALL), 0, L - DRUM_FLOOR, "hollow")
    p.boss(Circle(0, 0, 4.0), L - DRUM_FLOOR - STUB_HUB, L - DRUM_FLOOR, "stub hub")
    p.cut(Circle(0, 0, STUB_RUN / 2), L - DRUM_FLOOR - STUB_HUB, L, "stub axle bearing (the drum turns on it)")
    face = 2 * DRUM_APO * math.tan(math.pi / 8)
    p.windows = dict(w=0.45 * face, l=0.70 * L, z_mid=(L - DRUM_FLOOR) / 2 + SPIGOT_L / 2)
    p.ref(dict(AX_pivot=(0.0, 0.0)))

    # ---- drum front plate (z = Y - DRUM_Y0): centre hole with ribs for the wheel's lugs, catch for the wheel pin
    p = add(Part("drum_front_plate", "08", "Drum front plate (4 ribs for the wheel's lugs)", COLORS["drum_front_plate"],
                 bed="zmin", notes="plate on the bed, spigot and catch up; a snug fit in the shell"))
    t = DRUM_PLATE_T
    p.boss(ngon(8, DRUM_APO), 0, t, "plate")
    spig = DRUM_APO - DRUM_WALL - SPIGOT
    p.boss(ngon(8, spig), t, t + SPIGOT_L, "spigot")
    p.cut(ngon(8, spig - SPIGOT_RING), t, t + SPIGOT_L, "spigot ring")
    p.boss(Circle(0, 0, 4.0), t, t + CATCH_T, "catch (the wheel pin's lip clicks past it)")
    p.cut(Circle(0, 0, DRIVE_BORE / 2), 0, t, "centre hole (the wheel's lugs)")
    p.boss(drive_strips(DRIVE_RIB_TIP, DRIVE_BORE / 2 + 0.4, DRIVE_RIB_W), 0, t, "ribs (between the wheel's lugs)")
    p.cut(Circle(0, 0, WHEEL_PIN_HOLE / 2), t, t + CATCH_T, "wheel pin")
    p.ref(dict(AX_pivot=(0.0, 0.0)))

    # ---- drum spacer: between the front post and the drum, on the wheel's hub
    p = add(Part("drum_spacer", "09", "Drum spacer", COLORS["drum_spacer"], bed="zmax"))
    p.boss(Circle(0, 0, 5.0), 0, DRUM_Y0 - Y["post_f"][1] - GAP)
    p.cut(Circle(0, 0, HOLE_HUB / 2), 0, DRUM_Y0 - Y["post_f"][1] - GAP)
    p.ref(dict(AX_pivot=(0.0, 0.0)))

    # ---- Geneva wheel with its hub (local origin W, z = Y - wheel front)
    p = add(Part("geneva_wheel", "10", "Geneva wheel (8 slots) with hub and drive lugs", COLORS["geneva_wheel"],
                 bed="zmin", notes="front face on the bed, hub up (the notches between the lugs open upward)"))
    y0 = Y["wheel"][0]
    tw = T["wheel"]
    p.boss(Circle(0, 0, GEN_OUTER_R), 0, tw)
    slots, ends, locks = [], [], []
    r_end = GEN_SLOT_END + GEN_SLOT_W / 2
    for k in range(GEN_N):
        g = 22.5 + 45 * k
        slots.append(seg(polar(r_end, g), polar(GEN_OUTER_R + 3, g), GEN_SLOT_W))
        ends.append(Circle(*polar(r_end, g), GEN_SLOT_W / 2))
        locks.append(Circle(*polar(GEN_C, g + 22.5), GEN_LOCK_ARC_R))
    p.cut(slots, 0, tw, "slots")
    p.cut(ends, 0, tw, "slot ends")
    p.cut(locks, 0, tw, "locking arcs")
    p.boss(Circle(0, 0, 5.0), tw, Y["post_f"][0] - GAP - y0, "shoulder")
    p.boss(Circle(0, 0, HUB_D / 2), Y["post_f"][0] - GAP - y0, DRUM_Y0 + DRIVE_LUG_L - y0, "hub")
    p.cut(drive_strips(1.5, HUB_D / 2 + 0.5, DRIVE_NOTCH_W), DRUM_Y0 - DRIVE_NOTCH_FRONT - y0,
          DRUM_Y0 + DRIVE_LUG_L - y0, "notches (the drum plate's ribs sit in them; the hub between them are the lugs)")
    p.cut(Circle(0, 0, WHEEL_PIN_HOLE / 2), 0, DRUM_Y0 + DRIVE_LUG_L - y0, "wheel pin")
    p.ref(dict(AX_pivot=(0.0, 0.0)))

    # ---- crank arm with its hub and D key (local origin O, C at +x; z = Y - crank front)
    p = add(Part("crank_arm", "11", "Crank arm with hub", COLORS["crank_arm"], bed="zmax",
                 notes="rear face on the bed, hub and D key up"))
    y0, tc = Y["crank"][0], T["crank"]
    p.boss([Circle(0, 0, 5.0), rect(0, -3.0, R_CRANK, 3.0), Circle(R_CRANK, 0, PIN_BOSS_R)], 0, tc)
    hub0 = Y["drv_base"][1] - y0
    p.boss(Circle(0, 0, HUB_D / 2), hub0, 0, "hub")
    p.boss(d_shape(D_KEY_R, D_KEY_FLAT), hub0 - (T["drv_base"] - 0.5), hub0, "D key")
    p.cut(Circle(R_CRANK, 0, HOLE_PIN / 2), 0, tc, "C pin")
    p.cut(Circle(R_CRANK, 0, PIN_SEAT_D / 2), 0, tc + GAP + T["coupler"] - PIN_STACK, "C pin head recess")
    p.ref(dict(AX_pivot=(0.0, 0.0), AX_C=(R_CRANK, 0.0)))

    # ---- coupler (local origin C, J at +x; z = Y - coupler front)
    p = add(Part("coupler", "12", "Coupler", COLORS["coupler"], bed="zmax", notes="rear face on the bed"))
    tc = T["coupler"]
    p.boss([rect(0, -3.0, L_COUPLER, 3.0), Circle(0, 0, PIN_BOSS_R), Circle(L_COUPLER, 0, PIN_BOSS_R)], 0, tc)
    p.cut([Circle(0, 0, HOLE_PIN / 2), Circle(L_COUPLER, 0, HOLE_PIN / 2)], 0, tc, "C and J pins")
    p.cut(Circle(L_COUPLER, 0, PIN_SEAT_D / 2), 0, tc + GAP + T["rocker_f"] - PIN_STACK, "J pin head seat")
    p.ref(dict(AX_C=(0.0, 0.0), AX_J=(L_COUPLER, 0.0)))

    # ---- Geneva driver with the crank handle (local origin O, z = Y)
    p = add(Part("geneva_driver", "13", "Geneva driver with crank handle and drive pin", COLORS["geneva_driver"],
                 bed="zmax", notes="base plate on the bed; pin, crescent, handle and knob stand up without overhang; "
                                   "100 % infill"))
    pin = polar(GEN_A, GEN_PHASE)
    q = polar(GEN_C, GEN_PHASE)
    knob = polar(KNOB_R_POS, GEN_PHASE + 180.0)
    p.boss(Circle(0, 0, DRV_BASE_R), *Y["drv_base"], "base plate")
    p.boss(Circle(0, 0, LOCK_DISC_R), *Y["crescent"], "locking disc (reaches forward to carry the handle)")
    p.cut(Circle(*q, RELIEF_R), *Y["crescent"], "relief")
    p.boss([Circle(0, 0, 5.0), seg((0, 0), knob, 5.0), Circle(*knob, KNOB_D / 2)], *Y["handle_arm"], "handle arm")
    p.cut(Circle(*q, RELIEF_R + MIN_CLEAR), *Y["handle_arm"], "handle relief (the wheel slides past it)")
    p.boss(Circle(*knob, KNOB_D / 2), *Y["knob"], "knob")
    z = Y["drv_base"][0]
    for d, length in PIN_COLLAR:
        p.boss(Circle(*pin, d / 2), z - length, z, "drive pin root collar")
        z -= length
    p.boss(Circle(*pin, GEN_PIN_D / 2), DRIVE_PIN_TIP, z, "drive pin (printed with the driver)")
    p.cut(d_shape(D_KEY_R + DRV_SOCKET_SLIDE, D_KEY_FLAT + DRV_SOCKET_SLIDE), Y["drv_base"][0] + 0.5, Y["drv_base"][1],
          "D socket")
    p.ref(dict(AX_pivot=(0.0, 0.0), AX_pin=pin, AX_knob=knob))

    # ---- printed pins in place of the steel dowels and the screw (all printed lying on their flats).  Part 14,
    #      the separate Geneva drive pin, is now part of the driver; its old files are left untouched, unused
    add(pin_part("stub_axle", "15", "Drum stub axle", STUB_D, STUB_HEAD, STUB_GRIP, lip=True,
                 split_from=STUB_HEAD[1] + 0.5, spares=1,
                 notes="print lying on its flat; the slit is vertical, so the prongs flex along the layers"))
    add(pin_part("wheel_pin", "16", "Wheel pin (holds the wheel to the drum)", WHEEL_PIN_D, WHEEL_PIN_HEAD,
                 WHEEL_PIN_GRIP, lip=True, split_from=WHEEL_PIN_HEAD[1] + WHEEL_PIN_GRIP - 6.0, spares=1,
                 notes="print lying on its flat; the slit is vertical, so the prongs flex along the layers"))

    coupon_parts(add)
    return parts


# ============================================================== kinematics (RotatingDrum3's, scaled)
def _circle_x(c0, r0, c1, r1):
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    d = math.hypot(dx, dy)
    if d > r0 + r1 or d < abs(r0 - r1):
        return None
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0.0))
    xm, ym = c0[0] + a * dx / d, c0[1] + a * dy / d
    return [(xm + h * dy / d, ym - h * dx / d), (xm - h * dy / d, ym + h * dx / d)]


def geneva_slot_deg(alpha_deg):
    """direction (from W) of the engaged slot when the drive pin is alpha deg past mid-index"""
    a = math.radians(alpha_deg)
    return math.degrees(math.atan2(GEN_A * math.cos(a) - GEN_C, -GEN_A * math.sin(a)))


INDEX_HALF = 90.0 - 180.0 / GEN_N   # 67.5


def wheel_angle(theta):
    """wheel/drum rotation (deg) for crank angle theta in [0, 360): 0 before the index that is
    centred at theta = 14 deg, -45 after it."""
    tg = theta % 360.0 + GEN_PHASE                  # Geneva pin angle, 76 ... 436
    if tg <= 90 + INDEX_HALF:                       # finishing the index centred at tg = 90
        return geneva_slot_deg(tg - 90) + INDEX_HALF
    if tg < 450 - INDEX_HALF:                       # dwell
        return -45.0
    return -45.0 + geneva_slot_deg(tg - 450) + INDEX_HALF


def in_index(theta):
    tg = (theta + GEN_PHASE) % 360.0
    return abs(tg - 90.0) <= INDEX_HALF


def solve(theta):
    """positions of every moving point for crank angle theta (deg, coupler pin from +X, CCW)"""
    t = math.radians(theta)
    C = (O[0] + R_CRANK * math.cos(t), O[1] + R_CRANK * math.sin(t))
    sols = _circle_x(C, L_COUPLER, M, R_ROCK_J)
    if sols is None:
        raise ValueError(f"linkage cannot close at theta={theta}")
    dx, dy = M[0] - C[0], M[1] - C[1]
    J = max(sols, key=lambda q: dx * (q[1] - C[1]) - dy * (q[0] - C[0]))
    phi_j = math.degrees(math.atan2(J[1] - M[1], J[0] - M[0]))
    phi_a = phi_j - ROCK_J_DEG
    A = polar(R_ROCK_A, phi_a, *M)
    ux, uy = A[0] - P[0], A[1] - P[1]
    pa = math.hypot(ux, uy)
    psi = math.degrees(math.atan2(uy, ux))
    vc = (C[0] - J[0], C[1] - J[1])
    vm = (M[0] - J[0], M[1] - J[1])
    cosmu = (vc[0] * vm[0] + vc[1] * vm[1]) / (L_COUPLER * R_ROCK_J)
    mu = math.degrees(math.acos(max(-1.0, min(1.0, cosmu))))
    return dict(theta=theta, C=C, J=J, A=A, pa=pa, psi=psi, phi_a=phi_a, mu=min(mu, 180 - mu),
                coupler_deg=math.degrees(math.atan2(J[1] - C[1], J[0] - C[0])), omega=wheel_angle(theta))


def _slot():
    """slot arc centres: pin P travels pa_min .. pa_max along the bar from A (s = -pa)"""
    pas = [solve(t / 4.0)["pa"] for t in range(1440)]
    return (-(max(pas) + SLOT_MARGIN), -(min(pas) - SLOT_MARGIN))


BAR_SLOT = _slot()


# ============================================================== instances (placement in the assembly)
class Instance:
    """rot: a fixed turn (deg) added to the pose, for pins whose D head sets which way their flat faces"""

    def __init__(self, name, part, y_off, flip=False, pose="static", at=(0.0, 0.0), rot=0.0):
        self.name, self.part, self.y_off, self.flip, self.pose, self.at = name, part, y_off, flip, pose, at
        self.rot = rot

    def place(self, k):
        """(phi deg, tx, tz) for solved kinematics k"""
        phi, tx, tz = self._pose(k)
        return phi + self.rot, tx, tz

    def _pose(self, k):
        if self.pose == "static":
            return 0.0, self.at[0], self.at[1]
        if self.pose == "crank":
            return k["theta"], O[0], O[1]
        if self.pose == "wheel":
            return k["omega"], W[0], W[1]
        if self.pose == "coupler":
            return k["coupler_deg"], k["C"][0], k["C"][1]
        if self.pose == "rocker":
            return k["phi_a"] - 90.0, M[0], M[1]
        if self.pose == "bar":
            return k["psi"], k["A"][0], k["A"][1]
        if self.pose == "pin":
            x, z = polar(GEN_A, k["theta"] + GEN_PHASE, *O)
            return k["theta"], x, z
        if self.pose == "crank@C":
            return k["theta"], k["C"][0], k["C"][1]
        if self.pose == "coupler@J":
            return k["coupler_deg"], k["J"][0], k["J"][1]
        if self.pose == "rocker@A":
            return k["phi_a"] - 90.0, k["A"][0], k["A"][1]
        raise KeyError(self.pose)

    def y_of(self, z):
        return self.y_off - z if self.flip else self.y_off + z

    def to_global(self, x, y, k, placed=None):
        phi, tx, tz = placed or self.place(k)
        if self.flip:
            y = -y
        c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        return tx + c * x - s * y, tz + s * x + c * y

    def to_local(self, X, Z, placed):
        phi, tx, tz = placed
        c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        dx, dz = X - tx, Z - tz
        x, y = c * dx + s * dz, -s * dx + c * dz
        return (x, -y) if self.flip else (x, y)


PIN_SEAT = dict(   # Y of each snap pin's head seat: PIN_STACK from the far face of the second link
    C=Y["coupler"][1] - PIN_STACK,     # head recessed in the crank arm's front face
    J=Y["rocker_f"][1] - PIN_STACK,    # head on the coupler's front face
    A_f=Y["bar_f"][1] - PIN_STACK,     # head on the front rocker's front face
    A_r=Y["bar_r"][0] + PIN_STACK,     # inserted from the rear, head recessed in the rear rocker
)


def flat_turn(flat_deg, flip):
    """the turn that points a pin's print flat (local -y; +y once flipped) at flat_deg"""
    return flat_deg - 90.0 if flip else flat_deg + 90.0


def build_instances(parts):
    I = []

    def add(name, part, y_off, **kw):
        I.append(Instance(name, parts[part], y_off, **kw))

    add("base", "base", 0.0)
    add("rod_P", "rod_P", ROD_P_Y0, flip=True, at=P, rot=flat_turn(ROD_P_FLAT_DEG, True))
    add("rocker_front", "rocker_front", Y["rocker_f"][0], pose="rocker")
    add("rocker_rear", "rocker_rear", Y["rocker_r"][0], pose="rocker")
    add("carriage", "carriage", Y["bar_f"][0], pose="bar")
    add("pin_A_front", "snap_pin", PIN_SEAT["A_f"] - PIN_HEAD_T, pose="rocker@A")
    add("pin_A_rear", "snap_pin", PIN_SEAT["A_r"] + PIN_HEAD_T, flip=True, pose="rocker@A")
    add("drum_shell", "drum_shell", DRUM_SHELL_Y0, pose="wheel")
    add("drum_front_plate", "drum_front_plate", DRUM_Y0, pose="wheel")
    add("stub_W", "stub_axle", STUB_Y0, flip=True, at=W, rot=flat_turn(-90.0, True))
    add("crank_arm", "crank_arm", Y["crank"][0], pose="crank")
    add("pin_C", "snap_pin", PIN_SEAT["C"] - PIN_HEAD_T, pose="crank@C")
    add("coupler", "coupler", Y["coupler"][0], pose="coupler")
    add("pin_J", "snap_pin", PIN_SEAT["J"] - PIN_HEAD_T, pose="coupler@J")
    add("geneva_driver", "geneva_driver", 0.0, pose="crank")        # its drive pin is printed with it
    add("drum_spacer", "drum_spacer", Y["post_f"][1] + GAP, pose="wheel")
    add("geneva_wheel", "geneva_wheel", Y["wheel"][0], pose="wheel")
    add("wheel_pin", "wheel_pin", WHEEL_PIN_Y0, pose="wheel")
    return I


# pairs that touch by design (located, keyed, a pin's head on its seat or in its pocket): not clearance-checked
JOINTS = {
    frozenset(p) for p in [
        ("base", "rod_P"), ("base", "stub_W"),
        ("drum_shell", "drum_front_plate"),
        ("geneva_wheel", "drum_front_plate"), ("geneva_wheel", "wheel_pin"), ("drum_front_plate", "wheel_pin"),
        ("drum_spacer", "drum_front_plate"),
        ("geneva_driver", "crank_arm"),
        ("pin_C", "crank_arm"), ("pin_C", "coupler"), ("pin_J", "coupler"), ("pin_J", "rocker_front"),
        ("pin_A_front", "rocker_front"), ("pin_A_front", "carriage"),
        ("pin_A_rear", "rocker_rear"), ("pin_A_rear", "carriage"),
    ]
}

# running fits: must never overlap; their clearance is reported against RUN
RUNNING = {
    frozenset(p) for p in [
        ("base", "rocker_front"), ("base", "rocker_rear"), ("rod_P", "carriage"),
        ("base", "crank_arm"), ("base", "geneva_wheel"), ("drum_shell", "stub_W"),
        ("drum_spacer", "geneva_wheel"), ("geneva_wheel", "geneva_driver"),       # the driver carries the pin
    ]
}
