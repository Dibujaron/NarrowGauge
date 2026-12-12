"""MLW DL-535E (White Pass & Yukon 101-110), 3 ft gauge C-C hood unit.

Run inside Blender:
  blender -b --factory-startup --python blender/dl535e.py -- [--render out.png] [--side side.png] [--export pack]

Conventions as shovelnose.py: 1 unit = 1 m, Z up, +Y = front (the short hood),
origin on the car centre (midway between knuckles) at rail head.

Dimensions. No dimensioned diagram was found, and the data sheets contradict
themselves (DL535E.md), so the layout is a fit to the photos:
  - from the MLW sheet: 40" wheels, 12'-8" to the top of the hood, 13'-0" to
    the original cab roof, cab 9'-7" and hood 9'-6" wide;
  - lengths from the broadsides of 103 and 104 scaled by those heights, and a
    perspective fit of the six journal boxes in D&S 107 (L.R. Myers, 2022):
    truck centres are 4.39 axle spacings. Heights and the fit agree at
    44'-0" over end sills, 23'-0" truck centres and 5'-3" axles (the sheet
    says 5'-6"; a railfan history says 48'-4" overall, the sheet 53'-5").
    Every figure is within about 5% of every photo;
  - lengths along the body (short hood, cab, doors, roof boxes) mapped from
    the same photos; the rebuilt cab's height from 108 and D&S 107.
The rebuilt cab (106, 108, 110, the D&S units) is modelled; the original low
cab is not yet (DL535E.md).
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402,F401
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import shovelnose as S  # noqa: E402  (shared toolkit: Mesh, headlight, tube, grilles, export, bake)

IN = 0.0254
FT = 12 * IN

# --- principal dimensions -------------------------------------------------
L_KNUCKLES = 46 * FT + 8 * IN             # 14.224
FRAME = 44 * FT                           # 13.411 over end sills
Y_SILL = FRAME / 2                        # end sill faces at +-Y_SILL
TRUCK_C = 23 * FT / 2                     # truck centres at +-TRUCK_C
PITCH = 63 * IN                           # axle spacing in the truck
WHEEL_D = 40 * IN
GAUGE = 36 * IN
COUPLER_IN = 0.08                         # as the shovelnose: game coupler drawn this much inside the knuckle

Z_DECK = 1.45                             # walkway / top of the frame
Z_SILL_BOT = 1.12                         # underside of the side sill
HW_DECK = 1.56                            # half-width over the frame (10'-3")
HW_HOOD = 9.5 * FT / 2                    # cab, 9'-6" (the sheet's "hood width")
LONG_R = 0.30                             # the Alco long hood: big radius on its top edges and round the end (fromback.jpeg)
HW_LONG = 1.12                            # long hood, narrower than the cab: walkways along it (photo of 107, 2004)
HW_SHORT = 0.95                           # short hood, narrower: walkways to the cab front doors
Z_HOOD = 12 * FT + 8 * IN                 # 3.861, top of the long hood
Z_CAB = Z_HOOD                            # original cab: roof in line with the long hood (101, 104, 107)
Z_SHORT = 3.00                            # top of the short hood
Z_BELT = 2.55                             # upper / lower colour split (about halfway up the hood)

Y_SHORT_F = Y_SILL - 0.46                 # short hood front, a narrow front platform ahead of it
Y_CAB_F = TRUCK_C + 4 * FT                # cab front wall at its corners, 4 ft ahead of the front truck centre
CAB_POINT = 0.10                          # the cab front angles forward to a point at the centre line
Y_CAB_R = Y_CAB_F - 2.40                  # back of the cab, a short one (photo of 107 on a trailer, cab.jpeg)
CAB_SLIDER_Y = Y_CAB_F - 0.60             # cab side window, two panes
CAB_DOOR_Y = Y_CAB_R + 0.65               # cab side door, at the back of the cab
CAB_DOOR_W = 0.78
Y_HOOD_R = -Y_SILL + 0.50                 # long hood rear end, a rear platform behind it
Y_RAD = -4.14                             # radiator housing from here to the rear end
Z_RAD = Z_HOOD + 0.65
SHELL = 0.05
SINK = 0.02                               # hood solids start this far below the deck

AXLES_F = [TRUCK_C + PITCH, TRUCK_C, TRUCK_C - PITCH]
AXLES_R = [-TRUCK_C + PITCH, -TRUCK_C, -TRUCK_C - PITCH]

STACK_Y = -2.50
DOOR_LOUVRES = (0.67, -0.75)          # the two louvred hood doors behind the cab
# lens faces of the two headlights (the game's Headlight sits on each; one per end,
# or its glow shows between twin lamps)
HEADLIGHT_FRONT = (0.0, Y_CAB_F + CAB_POINT + 0.03, Z_HOOD + 0.09)
HEADLIGHT_REAR = (-0.33, Y_HOOD_R - 0.16, 3.32)   # below the end's big top rounding
STACK_TOP = Z_HOOD + 0.60


# --- rounded blocks ---------------------------------------------------------

NA = 8          # segments in a rounded edge


def section(hw, z0, top, r, ns=3):
    """Closed section (x, z): up the left side, round the top corners, down the
    right; the bottom closes back to the start."""
    r = max(min(r, hw - 0.005, top - z0 - 0.005), 0.0)
    zt = top - r
    pts = [(-hw, z0 + (zt - z0) * k / ns) for k in range(ns + 1)]
    for k in range(1, NA + 1):
        a = math.pi - math.pi / 2 * k / NA
        pts.append((-hw + r + r * math.cos(a), zt + r * math.sin(a)))
    for k in range(NA + 1):
        a = math.pi / 2 - math.pi / 2 * k / NA
        pts.append((hw - r + r * math.cos(a), zt + r * math.sin(a)))
    pts += [(hw, zt - (zt - z0) * k / ns) for k in range(1, ns + 1)]
    return pts


def block(m, mat, hw, z0, top, y0, y1, r, front=(0.0, 0.0), rear=(0.0, 0.0), step=0.8):
    """A closed rounded block along y: section(hw, z0, top, r); each end may be
    rounded, (top-edge radius, plan-corner radius)."""
    ft, fp = front
    rt, rp = rear
    ys = []
    if rt or rp:
        rr = max(rt, rp)
        ys += [y0 + rr * (1 - math.cos(math.pi / 2 * k / 6)) for k in range(7)]
    else:
        ys.append(y0)
    a, b = ys[-1], y1 - max(ft, fp)
    n = max(1, int((b - a) / step))
    ys += [a + (b - a) * k / n for k in range(1, n + 1)]
    if ft or fp:
        rr = max(ft, fp)
        ys += [b + rr * math.sin(math.pi / 2 * k / 6) for k in range(1, 7)]
    ys = sorted(set(round(y, 6) for y in ys))
    rings = []
    for y in ys:
        dt = S.round_off(y, y1, ft, 1) + S.round_off(y, y0, rt, -1)
        dp = S.round_off(y, y1, fp, 1) + S.round_off(y, y0, rp, -1)
        rings.append([(x, y, z) for x, z in section(hw - dp, z0, top - dt, r)])
    m.loft(mat, rings)
    m.faces(mat, [list(reversed(rings[0])), rings[-1]])


def cab_face_y(x):
    """y of the cab front wall at x: a shallow point on the centre line."""
    return Y_CAB_F + CAB_POINT * (1.0 - min(abs(x), HW_HOOD) / HW_HOOD)


def cab_face_frame(s):
    """(u, d) on the cab front half on side s: u along the face toward +x, d its outward normal."""
    u = Vector((HW_HOOD, -s * CAB_POINT, 0)).normalized()
    d = Vector((s * CAB_POINT, HW_HOOD, 0)).normalized()
    return u, d


def point_front(ob, run=0.14):
    """Push the cab front forward to its centre point (the last `run` of the block)."""
    for v in ob.data.vertices:
        t = (v.co.y - (Y_CAB_F - run)) / run
        if t > 0:
            v.co.y += CAB_POINT * (1.0 - min(abs(v.co.x), HW_HOOD) / HW_HOOD) * min(t, 1.0)


def hull_solids(m):
    """Cab, its roof in line with the long hood (101, 104, 107); the long hood,
    narrower, with the Alco end: big rounded top edge and corners (107, 2004);
    the narrow short hood. Unioned afterwards."""
    block(m, "body", HW_HOOD, Z_DECK - SINK, Z_HOOD, Y_CAB_R, Y_CAB_F, 0.15,
          front=(0.10, 0.04), rear=(0.06, 0.03), step=0.4)
    hood = m.finish("cab", MATS)[0]
    point_front(hood)
    block(m, "body", HW_LONG, Z_DECK - SINK - 0.01, Z_HOOD - 0.005, Y_HOOD_R, Y_CAB_R + 0.10, LONG_R,
          rear=(LONG_R, 0.24), step=0.5)
    long_hood = m.finish("long", MATS)[0]
    block(m, "body", HW_SHORT, Z_DECK - SINK - 0.02, Z_SHORT, Y_CAB_F - 0.08, Y_SHORT_F, 0.12,
          front=(0.12, 0.07), step=0.3)
    short = m.finish("short", MATS)[0]
    return hood, long_hood, short


def union(a, others):
    bpy.context.view_layer.objects.active = a
    for o in others:
        mod = a.modifiers.new("u", "BOOLEAN")
        mod.operation = "UNION"
        mod.solver = "EXACT"
        mod.object = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(o)
    return a


# --- openings ---------------------------------------------------------------

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def openings():
    """(centre, u, v, d, width, height, kind): windows and louvres, cut through
    the shell along d. Original cab from photos of 101, 103, 104 and 107."""
    out = []
    # cab front, on the two angled halves: a windshield each side of the centre
    # line over the short hood, a door window each side of that
    for s in (-1, 1):
        u, d = cab_face_frame(s)
        for x, w, h, kind in ((0.47, 0.74, 0.56, "front"), (1.20, 0.30, 0.62, "door")):
            out.append(((s * x, cab_face_y(x) - 0.004, 3.34 if kind == "front" else 3.31), u, Z, d, w, h, kind))
    for s in (-1, 1):
        n = Vector((s, 0, 0))
        # cab side: a two-pane sliding window at the front, a door at the back with a
        # tall window with round corners (cab.jpeg, 107)
        out.append(((s * HW_HOOD, CAB_SLIDER_Y, 3.30), Y, Z, n, 0.85, 0.62, "slider"))
        out.append(((s * HW_HOOD, CAB_DOOR_Y, 3.27), Y, Z, n, 0.40, 0.86, "side"))
        # hood: door louvres, upper and lower, on the two doors behind the cab (104, 108)
        for yc in DOOR_LOUVRES:
            out.append(((s * HW_LONG, yc, 3.12), Y, Z, n, 0.55, 0.42, "louvre"))
            out.append(((s * HW_LONG, yc, 2.06), Y, Z, n, 0.55, 0.42, "louvre"))
        # two narrow upper louvres ahead of the radiator (104)
        for yc in (-4.26, -4.68):
            out.append(((s * HW_LONG, yc, 3.15), Y, Z, n, 0.28, 0.46, "louvre"))
        # big radiator intake at the rear (104, 107 rear, D&S 107)
        out.append(((s * HW_LONG, -5.38, 2.50), Y, Z, n, 1.05, 1.85, "louvre"))     # nearly deck to roof (fromback.jpeg)
    return out


def cutters(m):
    for c, u, v, d, w, h, kind in openings():
        rr = {"louvre": 0.02, "side": 0.10}.get(kind, 0.04)
        m.prism("interior", S.rounded_rect(w, h, rr), c, u, v, d, 0.30, 0.30)


def glazing(m):
    polys = []
    for c, u, v, d, w, h, kind in openings():
        if kind == "louvre":
            continue
        c = Vector(c)
        q = [c + a * u + b * v - d * (SHELL / 2) for a, b in
             ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        nrm = (q[1] - q[0]).cross(q[3] - q[0])
        polys.append(q if nrm.dot(d) > 0 else q[::-1])
        if kind == "slider":                     # the sash bar between the two panes
            m.prism("steel", [(-0.012, -h / 2), (0.012, -h / 2), (0.012, h / 2), (-0.012, h / 2)],
                    c, u, v, d, SHELL / 2 + 0.005, -SHELL / 2 + 0.012)
    m.faces("glass", polys)


def louvres(m, pitch=0.055, depth=0.045):
    """Angled slats in each louvre opening, as on the shovelnose."""
    polys = []
    for c, u, v, d, w, h, kind in openings():
        if kind != "louvre":
            continue
        c = Vector(c)
        n = int((h - 0.03) / pitch)
        for j in range(n):
            b = -h / 2 + 0.03 + (j + 0.5) * (h - 0.03) / n
            top_out = c + b * v + (pitch * 0.45) * v - d * 0.008
            bot_in = c + b * v - (pitch * 0.45) * v - d * depth
            a0, a1 = -w / 2 + 0.01, w / 2 - 0.01
            q = [top_out + a0 * u, top_out + a1 * u, bot_in + a1 * u, bot_in + a0 * u]
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            q = q if nrm.dot(d) > 0 else q[::-1]
            polys += [q, q[::-1]]
    m.faces("grille", polys)


def frame_ring(m, mat, c, u, v, d, w, h, lip, rise, rr=0.04):
    """A raised rim round a w x h opening on a flat face, standing `rise` out."""
    c, u, v, d = Vector(c), Vector(u), Vector(v), Vector(d)

    def ring(ww, hh, r, out):
        return [c + a * u + b * v + d * out for a, b in S.rounded_rect(ww, hh, r, n=4)]
    rings = [ring(w, h, rr, -0.006), ring(w, h, rr, rise), ring(w + 2 * lip, h + 2 * lip, rr + lip, rise),
             ring(w + 2 * lip, h + 2 * lip, rr + lip, -0.006)]
    m.loft(mat, rings + [rings[0]])


def window_trim(m):
    for c, u, v, d, w, h, kind in openings():
        if kind == "louvre":
            continue
        lip, rise = (0.05, 0.012) if kind == "front" else (0.025, 0.008)
        frame_ring(m, "body", c, u, v, d, w, h, lip, rise, rr=0.10 if kind == "side" else 0.04)


# --- body -------------------------------------------------------------------

def build_body(m):
    hood, long_hood, short = hull_solids(m)
    hull = union(hood, [long_hood, short])
    cutters(m)
    cutter = m.finish("cutter", MATS)[0]
    parts = S.cut_openings(hull, cutter, MATS["interior"])
    # bulkhead behind the cab so the windows don't look down the whole hood
    yb = Y_CAB_R
    pts = [(x, yb, z) for x, z in section(HW_LONG - SHELL - 0.01, Z_DECK + 0.01, Z_HOOD - SHELL - 0.01, 0.10)]
    m.faces("interior", [pts])
    glazing(m)
    louvres(m)
    return parts + m.finish("glazing", MATS, recalc=False)


def frame(m):
    """Deck and side sills, end sills with striker castings, the rear apron."""
    m.box("body", -HW_DECK, HW_DECK, -Y_SILL, Y_SILL, Z_SILL_BOT, Z_DECK)
    # sill ledge along the top of each side sill (rivets in the normal map)
    for s in (-1, 1):
        x0, x1 = sorted((s * HW_DECK, s * (HW_DECK + 0.025)))
        m.box("body", x0, x1, -Y_SILL + 0.05, Y_SILL - 0.05, Z_DECK - 0.07, Z_DECK - 0.01)
    for e in (-1, 1):
        y0, y1 = sorted((e * (Y_SILL - 0.30), e * Y_SILL))
        m.box("body", -HW_DECK + 0.10, HW_DECK - 0.10, y0, y1, 0.80, Z_SILL_BOT + 0.01)   # end sill
        striker(m, e)
        # anti-climber / tread plate edge along the end of the deck
        y0, y1 = sorted((e * (Y_SILL - 0.01), e * (Y_SILL + 0.04)))
        m.box("body", -HW_DECK, HW_DECK, y0, y1, Z_DECK - 0.10, Z_DECK + 0.015)
    # rear apron under the end sill, in the pilot colour
    yr = -Y_SILL
    m.prism("step", [(-1.30, 0.42), (1.30, 0.42), (1.40, 0.82), (-1.40, 0.82)],
            (0, yr + 0.06, 0), X, Z, Y, 0.02, 0.02)


def striker(m, e):
    """Striker casting round the coupler opening at end e (+1 front)."""
    yf = e * Y_SILL
    hw, zb, zp, th = 0.26, 0.64, 1.02, 0.07
    ya, yb = sorted((yf, yf + e * 0.05))
    m.box("under", -hw - 0.04, hw + 0.04, ya, yb, zp - th, zp + 0.03)
    m.box("under", -hw - 0.04, hw + 0.04, ya, yb, zb - 0.03, zb + th)
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw - th), s * (hw + 0.04)))
        m.box("under", x0, x1, ya, yb, zb - 0.03, zp + 0.03)
    yi0, yi1 = sorted((yf - e * 0.20, yf - e * 0.19))
    m.box("interior", -hw + th, hw - th, yi0, yi1, zb + th, zp - th)


def steps(m):
    """Step wells at the four corners, hung from the side sill: stringers and
    three treads (108, 107 rear)."""
    for e in (-1, 1):
        ya, yb = sorted((e * (Y_SILL - 0.08), e * (Y_SILL - 0.68)))
        for s in (-1, 1):
            xi, xo = sorted((s * (HW_DECK - 0.30), s * (HW_DECK - 0.01)))
            for yy in (ya, yb - 0.025):
                m.box("step", xi, xo, yy, yy + 0.025, 0.36, Z_SILL_BOT)
            for zt in (0.36, 0.66, 0.96):
                m.box("step", xi, xo, ya, yb, zt, zt + 0.03)
            # kick plate behind the treads
            xk0, xk1 = sorted((s * (HW_DECK - 0.31), s * (HW_DECK - 0.29)))
            m.box("step", xk0, xk1, ya, yb, 0.36, Z_SILL_BOT)


RAIL_TOP = Z_DECK + 1.05
RAIL_MID = Z_DECK + 0.55
RAIL_R = 0.016


def post(m, x, y, z1=RAIL_TOP):
    m.cyl("handrail", (x, y, (Z_DECK + z1) / 2), "z", RAIL_R, z1 - Z_DECK, seg=8)


def rail_run(m, pts, z):
    S.tube(m, "handrail", [(x, y, z) for x, y in pts], RAIL_R, seg=8)


def railings(m):
    """Walkway railings: round the front and rear platforms, along the short
    hood's walkways to the cab front doors, and the stanchions and rail along
    the long hood (photos of 104, 108, D&S 107)."""
    xo = HW_DECK - 0.04
    for s in (-1, 1):
        x = s * xo
        # front platform: corner post, a rail across to a post at the plow lifting
        # point, back along the side to the cab front
        yf = Y_SILL - 0.05
        xin = s * 0.78
        for z in (RAIL_TOP, RAIL_MID):
            rail_run(m, [(xin, yf), (x, yf), (x, Y_CAB_F + 0.05)], z)
        post(m, xin, yf)
        for y in (yf, (yf + Y_CAB_F) / 2, Y_CAB_F + 0.05):
            post(m, x, y)
        # long hood: stanchions every ~1.3 m, one top rail
        ys = [Y_CAB_R - 0.10 - k * 1.30 for k in range(7)]
        ys = [y for y in ys if y > Y_HOOD_R + 0.2] + [Y_HOOD_R + 0.10]
        xl = s * xo              # along the deck edge (107)
        rail_run(m, [(xl, y) for y in ys], RAIL_TOP)
        for y in ys:
            post(m, xl, y)
        # rear platform
        yr = -Y_SILL + 0.05
        for z in (RAIL_TOP, RAIL_MID):
            rail_run(m, [(xl, Y_HOOD_R + 0.10), (x, Y_HOOD_R - 0.05), (x, yr), (s * 0.78, yr)], z)
        post(m, x, yr)
        post(m, s * 0.78, yr)
        # grab irons beside the cab front doors
        yg = cab_face_y(0.93)
        m.cyl("handrail", (s * 0.93, yg + 0.07, Z_DECK + 1.05), "z", 0.012, 1.40, seg=8)
        for z in (Z_DECK + 0.37, Z_DECK + 1.73):
            m.box("handrail", s * 0.93 - 0.01, s * 0.93 + 0.01, yg - 0.01, yg + 0.07, z - 0.01, z + 0.01)


def face_rect(m, mat, s, x0, x1, z0, z1, back, front):
    """A block on the cab front half on side s, from |x| = x0 to x1 and z0 to z1,
    from `back` behind the face to `front` ahead of it."""
    u, d = cab_face_frame(s)
    xc = (x0 + x1) / 2
    c = Vector((s * xc, cab_face_y(xc), (z0 + z1) / 2))
    w, h = (x1 - x0) / u.x, z1 - z0
    m.prism(mat, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], c, u, Z, d, back, front)


def cab_details(m):
    """Cab front (photos of 101, 104, 107): door frames, a number board centred
    over the windshields, the headlight and class lamps on the roof's front
    edge, wipers; horn and bell on the roof."""
    window_trim(m)
    for s in (-1, 1):
        # door: raised frame round it, a latch
        for x0, x1, z0, z1 in ((0.97, 1.00, Z_DECK, 3.70), (1.40, 1.43, Z_DECK, 3.70), (0.97, 1.43, 3.67, 3.70)):
            face_rect(m, "body", s, x0, x1, z0, z1, 0.01, 0.012)
        face_rect(m, "handrail", s, 1.005, 1.035, 2.55, 2.65, 0.0, 0.04)
        # number board, one half each side of the point
        face_rect(m, "body", s, 0.002, 0.30, 3.66, 3.80, 0.02, 0.05)
        face_rect(m, "interior", s, 0.004, 0.27, 3.68, 3.78, 0.0, 0.054)
        # wipers parked across the bottom of each windshield, pivot at the top
        xp, xt = 0.47 - 0.15 * s, 0.47 + 0.20 * s
        piv = Vector((s * xp, cab_face_y(xp) + 0.03, 3.66))
        tip = Vector((s * xt, cab_face_y(xt) + 0.03, 3.20))
        S.tube(m, "steel", [piv + Vector((0, -0.03, 0)), piv + Vector((0, 0.02, 0))], 0.014, seg=8)
        S.tube(m, "steel", [piv, (piv + tip) / 2, tip], 0.007, seg=6)
        S.tube(m, "steel", [tip + Vector((0.05, 0.004, 0.13)), tip, tip + Vector((-0.05, 0.004, -0.13))], 0.009, seg=6)
    # cab side doors at the back of the cab: raised frame, latch, a grab iron behind
    for s in (-1, 1):
        x0, x1 = sorted((s * (HW_HOOD - 0.005), s * (HW_HOOD + 0.012)))
        ya, yb = CAB_DOOR_Y - CAB_DOOR_W / 2, CAB_DOOR_Y + CAB_DOOR_W / 2
        for a0, a1, b0, b1 in ((ya, ya + 0.03, Z_DECK, 3.74), (yb - 0.03, yb, Z_DECK, 3.74), (ya, yb, 3.71, 3.74)):
            m.box("body", x0, x1, a0, a1, b0, b1)
        xa, xb = sorted((s * HW_HOOD, s * (HW_HOOD + 0.04)))
        m.box("handrail", xa, xb, yb - 0.10, yb - 0.06, 2.55, 2.65)
        m.cyl("handrail", (s * (HW_HOOD + 0.06), ya - 0.08, Z_DECK + 1.05), "z", 0.012, 1.30, seg=8)
        for z in (Z_DECK + 0.42, Z_DECK + 1.68):
            g0, g1 = sorted((s * HW_HOOD, s * (HW_HOOD + 0.07)))
            m.box("handrail", g0, g1, ya - 0.09, ya - 0.07, z - 0.01, z + 0.01)
    # headlight on a pedestal at the roof's front edge, a class lamp each side
    yl, zl = HEADLIGHT_FRONT[1], HEADLIGHT_FRONT[2]
    m.box("body", -0.09, 0.09, yl - 0.17, yl - 0.08, Z_HOOD - 0.04, zl - 0.06)
    S.headlight(m, (0.0, yl, zl), r=0.10, housing=0.16)
    for s in (-1, 1):
        x = s * 0.24
        m.box("body", x - 0.035, x + 0.035, yl - 0.14, yl - 0.08, Z_HOOD - 0.04, Z_HOOD + 0.03)
        m.cyl("body", (x, yl - 0.08, Z_HOOD + 0.08), "y", 0.050, 0.12, seg=16)
        m.cyl("lamp", (x, yl - 0.017, Z_HOOD + 0.08), "y", 0.038, 0.006, seg=16)
    yf = Y_CAB_F
    # roof: horn on a stand at the front left, bell at the front right
    zr = Z_CAB
    m.box("steel", -0.70, -0.40, yf - 0.55, yf - 0.45, zr - 0.05, zr + 0.10)
    for k, (dx, ln) in enumerate(((0.0, 0.34), (0.09, 0.26), (-0.09, 0.22))):
        x = -0.55 + dx
        m.cyl("steel", (x, yf - 0.50 + ln / 2, zr + 0.16), "y", 0.026, ln, seg=10)
        S.tube(m, "steel", [(x, yf - 0.50 + ln, zr + 0.16), (x, yf - 0.47 + ln, zr + 0.16)], 0.06, seg=12)
    m.cyl("steel", (0.55, yf - 0.45, zr + 0.04), "z", 0.04, 0.16, seg=10)
    rings = [S._ring_y(rr, 0, 0, 0, seg=20) for rr in (0.13, 0.11, 0.07)]
    bell = [[(0.55 + p[0], yf - 0.45 + p[2], zr + 0.13 + 0.17 * k / 2) for p in ring] for k, ring in enumerate(rings)]
    m.loft("steel", bell)
    m.faces("steel", [bell[0][::-1], bell[-1]])


def hood_details(m):
    """Hood: door frames on the louvred doors, the rear face (number board,
    twin headlights), lift rings on the roof."""
    for s in (-1, 1):
        x0, x1 = sorted((s * (HW_LONG - 0.005), s * (HW_LONG + 0.010)))
        for yc in DOOR_LOUVRES:
            ya, yb = yc - 0.40, yc + 0.40
            for a0, a1, b0, b1 in ((ya, ya + 0.025, Z_DECK + 0.05, Z_HOOD - 0.32),
                                   (yb - 0.025, yb, Z_DECK + 0.05, Z_HOOD - 0.32)):
                m.box("body", x0, x1, a0, a1, b0, b1)
            xa, xb = sorted((s * HW_LONG, s * (HW_LONG + 0.03)))
            m.box("handrail", xa, xb, yb - 0.10, yb - 0.06, 2.56, 2.66)          # door latch
    # rear face
    yr = Y_HOOD_R
    m.box("body", 0.20, 0.70, yr - 0.06, yr + 0.01, 3.20, 3.44)                    # number board (fromback.jpeg: right)
    m.box("interior", 0.23, 0.67, yr - 0.065, yr - 0.06, 3.23, 3.41)
    m.box("body", -0.48, -0.18, yr - 0.06, yr + 0.01, 3.17, 3.47)                   # headlight box (left)
    S.headlight(m, HEADLIGHT_REAR, r=0.10, aim=-1, housing=0.12)
    # rear door outline and handle
    for x0, x1, z0, z1 in ((-0.35, -0.32, Z_DECK + 0.05, 3.10), (0.32, 0.35, Z_DECK + 0.05, 3.10),
                           (-0.35, 0.35, 3.07, 3.10)):
        m.box("body", x0, x1, yr - 0.012, yr + 0.01, z0, z1)
    m.box("handrail", 0.20, 0.25, yr - 0.05, yr, 2.40, 2.55)
    # lift rings on the roof
    for y in (0.95, -3.45):
        for s in (-1, 1):
            m.box("steel", s * 0.7 - 0.04, s * 0.7 + 0.04, y - 0.01, y + 0.01, Z_HOOD - 0.02, Z_HOOD + 0.06)


def radiator_housing(m):
    """Raised radiator housing over the rear of the hood (107 rear, 104): a box
    nearly the hood's width, screened sides, two fan gratings on top."""
    hw = HW_LONG - 0.08
    yb = Y_HOOD_R + 0.30                 # set in from the hood's rounded end (107)
    block(m, "body", hw, Z_HOOD - 0.16, Z_RAD, yb, Y_RAD, 0.05, front=(0.05, 0.03), rear=(0.05, 0.03))
    for s in (-1, 1):
        S.framed_grille(m, "x", s, s * hw, yb + 0.18, Y_RAD - 0.20, Z_HOOD + 0.08, Z_RAD - 0.08, "grid", 0.05)
    for yc in (Y_RAD - 0.55, yb + 0.57):
        S.framed_grille(m, "z", 1, Z_RAD, -0.55, 0.55, yc - 0.52, yc + 0.52, "grid", 0.07)


def reservoir(m, x, y0, y1, z, r):
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    m.cyl("under", (x, yc, z), "y", r, 2 * half - 0.08, seg=24)
    for e in (-1, 1):
        prof = [(0.0, r), (0.02, r * 0.97), (0.04, r * 0.85), (0.055, r * 0.55), (0.06, 0.0001)]
        rings = [[(x + rr * math.cos(2 * math.pi * k / 24), yc + e * (half - 0.04 + dy),
                   z + rr * math.sin(2 * math.pi * k / 24)) for k in range(24)] for dy, rr in prof]
        m.loft("under", rings)
    for ys in (yc - half * 0.6, yc + half * 0.6):
        m.cyl("under", (x, ys, z), "y", r + 0.012, 0.05, seg=24)
        m.box("under", x - 0.03, x + 0.03, ys - 0.025, ys + 0.025, z + r * 0.7, Z_SILL_BOT)


def under_equipment(m):
    """Between the trucks (their ends swing to about |y| 1.43): the fuel tank,
    a main reservoir each side above its corners, pipes along the sills."""
    y0, y1 = -1.15, 1.15
    hx, zb, zt, c = 0.95, 0.30, 1.02, 0.12
    m.prism("under", [(-hx, zt), (hx, zt), (hx, zb + c), (hx - c, zb), (-hx + c, zb), (-hx, zb + c)],
            (0, 0, 0), X, Z, Y, -y0, y1)
    m.box("under", -0.75, 0.75, y0 + 0.05, y1 - 0.05, zt, Z_SILL_BOT)
    for ys in (-0.80, 0.0, 0.80):
        m.prism("under", [(-hx - 0.012, zt), (hx + 0.012, zt), (hx + 0.012, zb + c), (hx - c + 0.005, zb - 0.012),
                          (-hx + c - 0.005, zb - 0.012), (-hx - 0.012, zb + c)],
                (0, ys, 0), X, Z, Y, 0.025, 0.025)
    for s in (-1, 1):
        m.cyl("under", (s * (hx + 0.04), 0.45, zt - 0.08), "x", 0.055, 0.08, seg=16)     # filler
        m.cyl("steel", (s * (hx + 0.085), 0.45, zt - 0.08), "x", 0.065, 0.02, seg=16)
        m.box("under", s * hx - 0.01, s * (hx + 0.03), -0.55, -0.35, zb + 0.20, zb + 0.42)  # sight gauge
        m.box("glass", s * (hx + 0.03) - 0.004, s * (hx + 0.03) + 0.004, -0.50, -0.40, zb + 0.24, zb + 0.38)
        reservoir(m, s * 1.22, y0, y1, 0.97, 0.15)
        for k, (dx, r) in enumerate(((0.10, 0.022), (0.17, 0.018))):
            x = s * (HW_DECK - dx)
            z = Z_SILL_BOT - 0.05 - 0.02 * k
            m.cyl("steel", (x, 0.0, z), "y", r, 2 * Y_SILL - 1.6, seg=8)
        for y in (-5.8, -4.4, -1.7, 0.0, 1.7, 4.4, 5.8):
            xa, xb = sorted((s * (HW_DECK - 0.22), s * (HW_DECK - 0.06)))
            m.box("under", xa, xb, y - 0.015, y + 0.015, Z_SILL_BOT - 0.09, Z_SILL_BOT)
        m.cyl("under", (s * 0.55, 0.0, Z_SILL_BOT - 0.04), "y", 0.03, 2 * TRUCK_C - 4.4, seg=8)  # conduit
    # air hoses at the rear end sill, hanging clear
    end_hoses(m, -1)


def end_hoses(m, e, face=None, top=Z_DECK - 0.12):
    """Air and MU hoses at end e, hanging from the end sill, clear of what is
    below (face(x, z) gives the y of a surface they must stay ahead of)."""
    for s in (-1, 1):
        for k, x in enumerate((0.40, 0.50, 0.60)):
            x *= s
            y0 = e * (Y_SILL + 0.07)
            m.box("hose", x - 0.03, x + 0.03, min(y0, y0 - e * 0.08), max(y0, y0 - e * 0.08), top - 0.06, top + 0.02)
            bot = 0.42 + 0.05 * k
            pts = []
            for j in range(9):
                t = j / 8
                z = top - 0.04 - (top - 0.04 - bot) * t
                y = y0
                if face is not None:
                    y = e * max(e * y0, e * face(x, z) + 0.06)
                pts.append([x, y, z])
            for _ in range(2):
                for j in range(1, len(pts) - 1):
                    pts[j][1] = e * max(e * pts[j][1], e * (pts[j - 1][1] + pts[j + 1][1]) / 2)
            S.tube(m, "hose", pts, 0.019)
            yh = pts[-1][1]
            m.box("hose", x - 0.035, x + 0.035, yh - 0.03, yh + 0.03, bot - 0.07, bot)


# --- plow and pilot (separate models, Customize > Front End) -----------------

PLOW_TOP = 1.08
PLOW_TOE_Z = 0.10
PLOW_Y = Y_SILL + 0.04          # top edge at the centre
PLOW_TOE = 0.26                 # how far the foot stands ahead of the top edge
PLOW_SWEEP = 0.42               # how far the wings sweep back at the deck edge
NOTCH_HW, NOTCH_TOP = 0.34, 0.66   # coupler notch in the top edge (the coupler sits in it, 106)


def plow_face(x, z, toe=PLOW_TOE, sweep=PLOW_SWEEP, z0=PLOW_TOE_Z, z1=PLOW_TOP):
    """y of the plow's face at (x, z): a shallow V in plan sweeping back to the
    wings, the foot standing forward, the face hollowed (106, D&S 107)."""
    t = min(max((z - z0) / (z1 - z0), 0.0), 1.0)          # 0 foot, 1 top
    u = min(abs(x) / HW_DECK, 1.0)
    plan = PLOW_Y - sweep * u ** 1.7
    return plan + toe * (1 - t) ** 2 - 0.07 * math.sin(math.pi * t) * (1 - 0.5 * u)


def notch_top(x, z1):
    """Top edge height: the coupler notch at the centre."""
    a = abs(x)
    if a < NOTCH_HW:
        return NOTCH_TOP
    if a < NOTCH_HW + 0.08:
        t = (a - NOTCH_HW) / 0.08
        return NOTCH_TOP + (z1 - NOTCH_TOP) * (t * t * (3 - 2 * t))
    return z1


def blade(m, mat, z0, z1, toe, sweep, thick=0.035, notch=True, nu=40, nv=10):
    """The plow (or pilot apron) as a closed sheet: outer face, inner face,
    edges."""
    outer, inner = [], []
    for i in range(nu + 1):
        x = HW_DECK * (-1 + 2 * i / nu)
        x = math.copysign(HW_DECK * abs(x / HW_DECK) ** 0.9, x)
        ztop = notch_top(x, z1) if notch else z1
        zb = z0 + 0.20 * (abs(x) / HW_DECK) ** 3                 # wing ends lift off the rail
        co, ci = [], []
        for j in range(nv + 1):
            z = zb + (ztop - zb) * j / nv
            y = plow_face(x, z, toe, sweep, z0, z1)
            co.append((x, y, z))
            ci.append((x, y - thick, z))
        outer.append(co)
        inner.append(ci)
    m.grid(mat, outer)
    m.grid(mat, inner)
    n = len(outer)
    m.faces(mat, [[outer[i][nv], outer[i + 1][nv], inner[i + 1][nv], inner[i][nv]] for i in range(n - 1)])
    m.faces(mat, [[outer[i][0], outer[i + 1][0], inner[i + 1][0], inner[i][0]] for i in range(n - 1)])
    for i in (0, n - 1):
        m.faces(mat, [[outer[i][k], outer[i][k + 1], inner[i][k + 1], inner[i][k]] for k in range(nv)])
    return outer


def plow(m):
    """Snow plow: a wide blade from the rail to just under the deck, the coupler
    in a notch at the top, braced back to the end sill (photos of 106, 108, D&S
    107). Body colour on WP, black on the D&S."""
    outer = blade(m, "body_bottom", PLOW_TOE_Z, PLOW_TOP, PLOW_TOE, PLOW_SWEEP)
    # rolled top edge: a round bar along it
    S.tube(m, "body_bottom", [Vector(col[-1]) + Vector((0, 0.01, 0.0)) for col in outer], 0.022, seg=8)
    # rivets along a band near the top
    for col in outer[2:-2:2]:
        p = Vector(col[-2])
        S.rivet(m, "body_bottom", p + Vector((0, 0.004, 0)), (0, 1, 0))
    # braces back to the end sill
    for s in (-1, 1):
        x = s * 0.70
        yb = plow_face(x, 0.80) - 0.04
        m.box("under", x - 0.04, x + 0.04, Y_SILL - 0.25, yb, 0.76, 0.84)
    plow_hoses(m)


def plow_hoses(m):
    end_hoses(m, 1, face=lambda x, z: plow_face(x, z) if abs(x) > NOTCH_HW else Y_SILL)


def pilot(m):
    """Plain pilot: a short sloped apron under the end sill."""
    blade(m, "under", 0.38, Z_SILL_BOT - 0.02, 0.10, 0.05, notch=True)
    end_hoses(m, 1, face=lambda x, z: plow_face(x, z, 0.10, 0.05, 0.38, Z_SILL_BOT - 0.02)
              if (abs(x) > NOTCH_HW and z > 0.38) else Y_SILL)


# --- topside (separate models, Customize > Topside) --------------------------

def topside_box(m, y0, y1, hw, h, louvre_face=True, z0=Z_HOOD - 0.05):
    block(m, "topside", hw, z0, Z_HOOD + h, y0, y1, 0.04, front=(0.03, 0.02), rear=(0.03, 0.02), step=0.4)
    top = Z_HOOD + h
    for s in (-1, 1):
        S.framed_grille(m, "x", s, s * hw, y0 + 0.15, y1 - 0.15, Z_HOOD + 0.10, top - 0.10, "grid", 0.05)
    if louvre_face:
        # louvred front face toward the cab (108)
        m.box("grille", -hw + 0.18, hw - 0.18, y1 - 0.004, y1 + 0.004, Z_HOOD + 0.10, top - 0.10)
        n = int((h - 0.2) / 0.06)
        for k in range(n):
            z = Z_HOOD + 0.12 + k * 0.06
            m.box("topside", -hw + 0.18, hw - 0.18, y1, y1 + 0.03, z, z + 0.02)


def exhaust_stack(m, top, a=0.17, b=0.22):
    """Square-ish stack with a lip and a dark opening (shovelnose's stack_shape at our STACK_Y)."""
    saved = S.STACK_Y, S.H_ROOF
    S.STACK_Y, S.H_ROOF = STACK_Y, Z_HOOD
    try:
        S.stack_shape(m, top, a, b)
    finally:
        S.STACK_Y, S.H_ROOF = saved


def topside_wp(m):
    """White Pass (101, 104, 108): a short, tallish box the full width of the hood
    just behind the cab, with a louvred face; a small box round the stack. Its
    sides come down over the hood's rounded roof edges."""
    topside_box(m, Y_CAB_R - 1.05, Y_CAB_R - 0.05, HW_LONG + 0.01, 0.85, z0=Z_HOOD - 0.32)
    block(m, "topside", 0.42, Z_HOOD - 0.05, Z_HOOD + 0.42, STACK_Y - 0.45, STACK_Y + 0.40, 0.04, step=0.3)
    exhaust_stack(m, STACK_TOP, 0.15, 0.20)


# --- preview stand-ins --------------------------------------------------------

def trucks(m):
    r = WHEEL_D / 2
    xw = GAUGE / 2 + 0.035 + 0.05
    for axles in (AXLES_F, AXLES_R):
        for y in axles:
            for s in (-1, 1):
                m.cyl("steel", (s * xw, y, r), "x", r, 0.10)
            m.cyl("under", (0, y, r), "x", 0.07, 2 * xw)
        ya, yb = min(axles), max(axles)
        for s in (-1, 1):
            x = s * (xw + 0.14)
            m.box("under", x - 0.06, x + 0.06, ya - 0.50, yb + 0.50, r - 0.10, r + 0.40)
        m.box("under", -0.9, 0.9, (ya + yb) / 2 - 0.25, (ya + yb) / 2 + 0.25, r + 0.30, Z_SILL_BOT - 0.1)


def rails(m):
    for s in (-1, 1):
        x = s * (GAUGE / 2 + 0.03)
        m.box("steel", x - 0.03, x + 0.03, -12, 12, -0.12, 0.0)


# --- materials ----------------------------------------------------------------

MATS = {}


def preview_materials():
    mats = S.make_materials()

    def mat(name, rgb, rough=0.5, metal=0.0):
        mt = bpy.data.materials.new(name)
        mt.use_nodes = True
        b = mt.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return mt
    mats["topside"] = mat("topside", (0.03, 0.22, 0.08), 0.45)
    # preview paint: the WP scheme from paintmap.py rules, as vertex-free shader
    # math is awkward, so a height split like the shovelnose preview
    nt = mats["body"].node_tree
    ramp = [n for n in nt.nodes if n.type == "VALTORGB"][0].color_ramp
    span = 5.0
    green, yellow = (0.03, 0.22, 0.08, 1), (0.80, 0.55, 0.06, 1)
    while len(ramp.elements) > 2:
        ramp.elements.remove(ramp.elements[-1])
    ramp.elements[0].position, ramp.elements[0].color = 0.0, green
    ramp.elements[1].position, ramp.elements[1].color = (Z_BELT - 0.03) / span, (0.01, 0.01, 0.01, 1)
    ramp.elements.new((Z_BELT + 0.03) / span).color = yellow
    ramp.elements.new((Z_HOOD - 0.10) / span).color = green
    ramp.elements.new((Z_HOOD + 0.40) / span).color = yellow
    return mats


EXPORT_BODY = {"body": "DL535E Exterior Colorable", "interior": "Interior", "under": "Underframe",
               "glass": "Glass", "grille": "Grille", "steel": "Steel", "lamp": "Lamp",
               "exhaust": "Exhausts", "handrail": "Handrails", "step": "Pilot", "marker": "Marker",
               "chrome": "Chrome", "hose": "Underframe"}
EXPORT_PLOW = {"body_bottom": "Pilot", "under": "Underframe", "hose": "Underframe", "interior": "Interior",
               "handrail": "Handrails"}
EXPORT_PILOT = {"under": "Pilot", "hose": "Underframe", "interior": "Interior", "handrail": "Handrails"}
EXPORT_TOPSIDE = {"topside": "Topside", "grille": "Grille", "interior": "Interior", "body": "Topside",
                  "exhaust": "Exhausts", "steel": "Steel"}
PREFIX = "wpy-dl535e"


def paint_geom():
    return {"belt": Z_BELT, "hood": Z_HOOD, "deck": Z_DECK, "cab_front": Y_CAB_F, "short_front": Y_SHORT_F, "short_top": Z_SHORT, "short_hw": HW_SHORT}


def surface_geom():
    side = [o for o in openings() if o[6] == "louvre" and o[0][0] > 0]
    return {
        "hw": HW_LONG, "sill_top": Z_DECK, "roof": Z_HOOD, "roof_seam_z": Z_HOOD - 0.15,
        # hood door joints (photos of 104, D&S 107): either side of each door
        "seams_y": [Y_CAB_R, 1.05, 0.27, -0.36, -1.14, -2.02, -2.94, -3.80, -4.96],
        "panels": [(-1.93, -1.25, 1.65, 3.55), (-2.85, -2.12, 1.65, 3.55), (-3.72, -3.04, 1.65, 3.55),
                   ],
        "roof_seams_y": [0.0, -1.6, -3.2],
        "louvres": [(c[1] - w / 2, c[1] + w / 2, c[2] - h / 2) for c, u, v, d, w, h, k in side],
        "trucks_y": [TRUCK_C, -TRUCK_C],
        "stack": (STACK_Y, Z_HOOD),
    }


def build_all(mats, preview=False):
    """Body, plow, pilot, topside models: lists of objects."""
    MATS.clear()
    MATS.update(mats)
    m = S.Mesh()
    body = build_body(m)
    frame(m)
    steps(m)
    railings(m)
    cab_details(m)
    hood_details(m)
    radiator_housing(m)
    under_equipment(m)
    body += m.finish("body", mats)
    return body


def export_all(pack):
    import paintmap
    models, tex, paint_dir = (os.path.join(pack, d) for d in ("Models", "Textures", "PaintMaps"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = S.export_materials(EXPORT_BODY)
    body = S.join_by_material(build_all(mats))
    S.smooth(body)
    m = S.Mesh()
    out = {}
    for name, fn, mp in (("plow", plow, EXPORT_PLOW), ("pilot", pilot, EXPORT_PILOT),
                         ("topside", topside_wp, EXPORT_TOPSIDE)):
        fn(m)
        objs = S.join_by_material(m.finish(name, S.export_materials(mp), recalc=not name.startswith("topside")))
        S.smooth(objs)
        out[name] = objs
    others = [o for objs in out.values() for o in objs]
    for ob in body + others:
        if ob.name == EXPORT_BODY["body"]:
            S.unwrap(ob)
            S.write_paintmaps(ob, paint_dir, prefix=PREFIX, geom=paint_geom(), schemes=paintmap.DL535E_SCHEMES)
            S.bake_body(ob, tex, hide=others, prefix=PREFIX, geom=surface_geom())
        else:
            S.box_uv(ob)
    S.export_fbx(os.path.join(models, f"{PREFIX}.fbx"), body)
    for name, objs in out.items():
        S.export_fbx(os.path.join(models, f"{PREFIX}-{name}.fbx"), objs)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--side")
    p.add_argument("--export")
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--cam", default="-125,12,22,1.0,2.2")
    p.add_argument("--size", default="1600,800")
    o = p.parse_args(argv)
    if o.export:
        export_all(os.path.abspath(o.export))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = preview_materials()
    body = build_all(mats)
    m = S.Mesh()
    (pilot if o.pilot else plow)(m)
    front = m.finish("front", mats)
    topside_wp(m)
    top = m.finish("topside", mats, recalc=False)
    S.smooth(body + front + top)
    trucks(m)
    extra = m.finish("truck", mats)
    rails(m)
    extra += m.finish("rails", mats)
    if o.render:
        S.preview(o.render, size=tuple(int(v) for v in o.size.split(",")),
                  view=tuple(float(v) for v in o.cam.split(",")))
    if o.side:
        for ob in extra:
            if ob.name.startswith("rails"):
                ob.hide_render = True
        S.preview(o.side, side=True, size=(2400, 1000))
    print(f"axles F {[round(a, 3) for a in AXLES_F]} R {[round(a, 3) for a in AXLES_R]}; "
          f"cab front {Y_CAB_F:.3f}, short hood front {Y_SHORT_F:.3f}, sill {Y_SILL:.3f}")


if __name__ == "__main__":
    main()
