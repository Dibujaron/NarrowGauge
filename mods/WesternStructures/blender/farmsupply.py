"""A farm supply house beside a town's house track (U&W Vernal: Ashley Valley Farm Supply, the Ashley Co-op's buildings;
author, 2026-12-20, playthrough 1: "Ashley co-op has no structures").

Farm machinery and supplies (seed, twine, fence wire, implements) came in by boxcar to a co-op or implement dealer in
every irrigated Utah valley by the 1900s. Three buildings along the track:
- the warehouse: board-and-batten, 28 x 11 m, its floor at car-floor height with a covered dock along the track and
  three sliding doors, a stone basement under it (the house track runs on a fill) with a cellar door to the yard,
  and a plank ramp down along its back wall from the back door to the wagon yard;
- the store: a two-storey false-front store at the town end, the co-op's name on the front, facing the yard and
  the street behind (Blender +X);
- the implement shed: an open pole shed at the far end, open toward the yard, with new machinery under it and out in
  front: a farm wagon, a mower, a hay rake, a grain drill and walking plows.

Frame: origin at rail head on the track's centreline, mid-length; the track runs along Y (Unity -Z); the buildings
stand on +X (Unity -X: to the left of a prop placed with yaw = the bearing toward the town end). The town end (the
store) is Blender -Y, i.e. Unity +Z, the direction of that bearing. The dock edge is 1.65 m off the track centre, 0.9 m
over the rail; nothing comes nearer the track. --ground is the yard's height under the rail (Vernal: -2.2, the house
track's fill); the foundations reach 0.5 m below it.

Run: blender -b --factory-startup --python farmsupply.py -- [--ground -2.2] [--render out.png] [--view a|b|c] [--fbx out.fbx]
"""
import argparse
import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402
import signs as S  # noqa: E402
import enginehouse as EH  # noqa: E402
import vehicles as V  # noqa: E402

F = 0.9           # warehouse floor and dock: car floor over the rail head
DOCK = 1.65       # dock edge off the track centre


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--ground", type=float, default=-2.2, help="the yard's height under the rail head (m)")
    p.add_argument("--seed", type=int, default=3)
    p.add_argument("--render")
    p.add_argument("--view", default="a", choices=["a", "b", "c", "top"])
    p.add_argument("--fbx")
    return p.parse_args(argv)


def placed(b, build, x, y, z, ang):
    """Build something at its own origin (build(tb)) and copy it into b turned ang degrees about Z, moved to x, y, z."""
    tb = kit.Builder()
    build(tb)
    m = Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(math.radians(ang), 4, "Z")
    for mat, src in tb.parts.items():
        dst = b.bm(mat)
        vs = [dst.verts.new(m @ v.co) for v in src.verts]
        src.verts.index_update()
        for f in src.faces:
            dst.faces.new([vs[v.index] for v in f.verts])
        src.free()
    tb.parts = {}


# ------------------------------------------------------------------------------------------------- machinery ------
# All face +X, origin on the ground under the middle (as vehicles.py).
def plow(tb):
    """A walking plow: beam, two handles, the share and moldboard, a gauge wheel."""
    V.rod(tb, "wagon_gear", (-0.7, 0.0, 0.55), (1.3, 0.0, 0.45), 0.05)                   # beam
    for s in (-1, 1):
        V.rod(tb, "wagon_gear", (-0.3, s * 0.05, 0.3), (-1.4, s * 0.3, 0.95), 0.025)      # handles
    V.rod(tb, "wagon_gear", (-1.3, -0.28, 0.85), (-1.3, 0.28, 0.85), 0.02)
    tb.prism("iron", [(0.0, 0.0), (0.45, 0.0), (0.0, 0.42)], (-0.6, -0.02, 0.0), (0.1, 0.18, 0.05))   # moldboard
    tb.box("iron", -0.1, 0.25, -0.05, 0.05, 0.0, 0.5)                                    # standard
    V.wheel(tb, 1.2, 0.0, 0.2, spokes=6)


def mower(tb):
    """A horse mower: two drive wheels, the frame and seat, the cutter bar folded up, the tongue down."""
    for s in (-1, 1):
        V.wheel(tb, 0.0, s * 0.55, 0.42, spokes=8)
    tb.box("wagon_gear", -0.08, 0.08, -0.55, 0.55, 0.36, 0.48)                           # axle housing
    tb.box("wagon_gear", -0.5, 0.35, -0.3, 0.3, 0.42, 0.55)                              # gear frame
    V.rod(tb, "iron", (-0.2, 0.0, 0.55), (-0.85, 0.0, 1.05), 0.025)                       # seat spring
    tb.box("iron", -1.05, -0.7, -0.2, 0.2, 1.02, 1.07)                                   # pan seat
    tb.box("iron", -1.07, -1.02, -0.2, 0.2, 1.07, 1.3)
    V.rod(tb, "wagon_gear", (0.3, 0.0, 0.5), (2.8, 0.15, 0.06), 0.04)                    # tongue down
    tb.box("iron", 0.05, 0.2, -0.7, -0.6, 0.35, 1.9)                                     # cutter bar, raised
    for k in range(9):
        z = 0.5 + k * 0.15
        tb.prism("iron", [(0.0, -0.05), (0.09, 0.0), (0.0, 0.05)], (0.2, -0.65, z), (0.2, -0.65, z + 0.01))


def rake(tb):
    """A sulky dump rake: two tall wheels on a long axle, a row of curved tines, the seat on a spring."""
    W = 1.4
    for s in (-1, 1):
        V.wheel(tb, 0.0, s * W, 0.7, spokes=10)
    tb.box("wagon_gear", -0.05, 0.05, -W, W, 0.65, 0.75)
    tb.box("wagon_gear", -0.35, -0.25, -W + 0.15, W - 0.15, 0.6, 0.68)                    # tine bar
    for k in range(18):
        y = -W + 0.2 + k * (2 * W - 0.4) / 17
        V.rod(tb, "iron", (-0.3, y, 0.62), (-0.75, y, 0.35), 0.008)
        V.rod(tb, "iron", (-0.75, y, 0.35), (-0.55, y, 0.03), 0.008)
    V.rod(tb, "iron", (0.0, 0.0, 0.75), (-0.2, 0.0, 1.15), 0.02)
    tb.box("iron", -0.4, 0.0, -0.18, 0.18, 1.12, 1.17)
    V.rod(tb, "wagon_gear", (0.05, -0.5, 0.7), (2.4, 0.0, 0.06), 0.035)                  # shafts down
    V.rod(tb, "wagon_gear", (0.05, 0.5, 0.7), (2.4, 0.6, 0.06), 0.035)


def drill(tb):
    """A grain drill: a long seed box on two wheels, the feed tubes down to the shoes, the tongue down."""
    W = 1.3
    for s in (-1, 1):
        V.wheel(tb, 0.0, s * (W + 0.12), 0.6, spokes=8)
    tb.box("wagon_gear", -0.05, 0.05, -W - 0.1, W + 0.1, 0.55, 0.65)
    tb.prism("wagon_box", [(-0.3, 0.0), (0.3, 0.0), (0.42, 0.45), (-0.42, 0.45)], (0.0, -W, 0.75), (0.0, W, 0.75))   # seed box
    tb.box("wagon_gear", -0.44, 0.44, -W - 0.02, W + 0.02, 1.2, 1.24)                   # lid
    for k in range(11):
        y = -W + 0.15 + k * (2 * W - 0.3) / 10
        V.rod(tb, "iron", (-0.1, y, 0.75), (-0.45, y, 0.12), 0.02)
        tb.box("iron", -0.6, -0.35, y - 0.03, y + 0.03, 0.0, 0.14)
    V.rod(tb, "wagon_gear", (0.3, 0.0, 0.62), (3.0, 0.1, 0.06), 0.04)


def wagon(tb):
    V.farmwagon(tb, random.Random(5))


# -------------------------------------------------------------------------------------------------- buildings -----
def warehouse(b, G, y0, y1, rng):
    """Board-and-batten warehouse x 4.5..15.5, y y0..y1, floor F; dock and canopy along the track side."""
    x0, x1 = 4.5, 15.5
    E = F + 5.2
    doors = [(yc - 1.4, yc + 1.4, F + 0.04, F + 3.0, "door") for yc in (y0 + 5.0, (y0 + y1) / 2, y1 - 5.0)]
    EH.wall(b, "x", x0, -1, y0, y1, F, E, doors, glazed=False)
    back = [((y0 + y1) / 2 - 1.5, (y0 + y1) / 2 + 1.5, F + 0.04, F + 3.0, "door")] + \
           [(yc - 0.6, yc + 0.6, F + 1.3, F + 2.6) for yc in (y0 + 4.0, y0 + 8.5, y1 - 8.5, y1 - 4.0)]
    EH.wall(b, "x", x1, 1, y0, y1, F, E, back, glazed=True)
    EH.wall(b, "y", y0, -1, x0, x1, F, E, [((x0 + x1) / 2 - 0.6, (x0 + x1) / 2 + 0.6, F + 1.3, F + 2.6)], glazed=True)
    EH.wall(b, "y", y1, 1, x0, x1, F, E, [((x0 + x1) / 2 - 0.6, (x0 + x1) / 2 + 0.6, F + 1.3, F + 2.6)], glazed=True)
    hw = (x1 - x0) / 2
    rise = hw * 0.5
    cx = (x0 + x1) / 2
    for y, s in ((y0, -1), (y1, 1)):                                                   # gable infill, inside the roof
        b.prism("siding", [(-hw, 0.0), (hw, 0.0), (0.0, rise)], (cx, y, E), (cx, y - s * 0.15, E))
    P.roof_gable(b, x0, x1, y0, y1, E, rise, oh=0.5, t=0.15)
    # stone basement down to the yard, a cellar door and two cellar windows on the yard side
    b.box("stone", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, G - 0.5, F)
    b.box("door", x1 + 0.1, x1 + 0.16, (y0 + y1) / 2 - 5.6, (y0 + y1) / 2 - 4.0, G, min(F - 0.2, G + 2.0))
    for yc in (y0 + 4.0, y1 - 4.0):
        b.box("window_dark", x1 + 0.1, x1 + 0.13, yc - 0.5, yc + 0.5, F - 0.9, F - 0.35)
    for lo, hi, zl, zh, _ in doors:                                                     # sliding doors, half open
        b.box("door", x0 - 0.18, x0 - 0.07, hi - 0.6, hi + 1.6, zl, zh + 0.1)
        b.box("iron", x0 - 0.24, x0, lo - 0.2, hi + 1.8, zh + 0.14, zh + 0.24)
    lo, hi = back[0][:2]
    b.box("door", x1 + 0.07, x1 + 0.18, hi - 0.6, hi + 1.8, F + 0.04, F + 3.1)
    b.box("iron", x1, x1 + 0.24, lo - 0.2, hi + 2.0, F + 3.14, F + 3.24)
    # the co-op's name on the yard side, under the eave
    S.sign(b, "CO-OP WAREHOUSE", (x1 + 0.06, (y0 + y1) / 2, E - 0.95), (0, 1, 0), (0, 0, 1), 8.6, 0.8, 0.5, board="lumber",
           ink="trim", hand=2, shape="planks", tilt=-0.4)
    # the dock along the track side at car-floor height, on posts down to the fill
    dy0, dy1 = y0 - 1.0, y1 + 1.0
    b.box("deck", DOCK + 0.05, x0 - 0.12, dy0, dy1, F - 0.15, F)
    b.box("timber", DOCK, DOCK + 0.22, dy0 - 0.02, dy1 + 0.02, F - 0.35, F + 0.03)        # nosing, proud of the deck
    for y in [dy0 + 0.2 + i * 2.0 for i in range(int((dy1 - dy0) / 2.0) + 1)]:
        b.box("timber", DOCK + 0.02, DOCK + 0.22, y - 0.12, y + 0.12, G - 0.4, F - 0.35)
    # canopy over the dock on brackets from the wall (its edge 1.75 m off the track, over 4.2 m: above a boxcar's eaves)
    zc0, zc1 = F + 3.6, F + 4.2
    b.prism("roof", [(DOCK + 0.1, zc0), (x0, zc1), (x0, zc1 + 0.07), (DOCK + 0.1, zc0 + 0.07)], (0, dy0, 0), (0, dy1, 0))
    # the co-op's name stands on the canopy's edge; on the wall it was lost between the canopy and the eave
    S.sign(b, "ASHLEY CO-OP", (DOCK + 0.2, (y0 + y1) / 2, zc0 + 0.42), (0, -1, 0), (0, 0, 1), 7.0, 0.75, 0.48, board="paint_white",
           ink="paint_black", face="stencil", shape="planks", spacing=1.1)
    for y in [dy0 + 0.6 + i * 3.0 for i in range(int((dy1 - dy0) / 3.0) + 1)]:
        P.strut(b, "timber", (x0 - 0.05, y, zc1 - 1.3), (DOCK + 0.9, y, zc0 + 0.25), 0.06)
    # freight on the dock: sacked seed, twine, crated machinery, barrels
    for _ in range(9):
        y = rng.uniform(dy0 + 0.8, dy1 - 0.8)
        if any(abs(y - (lo + hi) / 2) < 1.8 for lo, hi, *_ in doors):
            continue
        k = rng.random()
        if k < 0.4:
            P.sacks(b, rng.uniform(2.1, 2.4), y, F, n=rng.randint(2, 4), along="y")
        elif k < 0.7:
            P.crate(b, rng, rng.uniform(2.7, 3.6), y, F, big=True)
        else:
            P.barrels(b, 2.5, y, F, n=rng.randint(1, 3), along="y")
    P.hand_truck(b, 3.2, (doors[1][0] + doors[1][1]) / 2 + 2.2, F, ang=0.6)
    # a landing at the back door and a plank ramp down along the wall to the yard (along it, not out across the yard:
    # the street runs ~24 m off the track)
    ym = (lo + hi) / 2
    rx0, rx1 = x1 + 0.1, x1 + 3.3
    b.box("deck", rx0, rx1, ym - 1.7, ym + 1.7, F - 0.15, F)
    for yy in (ym - 1.6, ym + 1.6):
        b.box("timber", rx1 - 0.25, rx1 - 0.05, yy - 0.1, yy + 0.1, G - 0.4, F - 0.15)
    ry0 = ym + 1.7
    ry1 = ry0 + (F - G) * 3.2
    bm = b.bm("deck")
    vs = [bm.verts.new(p) for p in ((rx0, ry0, F), (rx1, ry0, F), (rx1, ry1, G), (rx0, ry1, G),
                                    (rx0, ry0, G - 0.3), (rx1, ry0, G - 0.3))]
    bm.faces.new([vs[0], vs[1], vs[2], vs[3]])
    bm.faces.new([vs[0], vs[3], vs[4]])
    bm.faces.new([vs[1], vs[5], vs[2]])
    bm.faces.new([vs[0], vs[4], vs[5], vs[1]])
    bm.faces.new([vs[4], vs[3], vs[2], vs[5]])
    P.strut(b, "timber", (rx1, ym - 1.7, F + 0.9), (rx1, ry0, F + 0.9), 0.04)
    P.strut(b, "timber", (rx1, ry0, F + 0.9), (rx1, ry1 - 0.2, G + 0.9), 0.04)
    rx1 = x1 + 3.3
    return dict(x1=x1, ramp_end=rx1)


def store(b, G, y0, y1):
    """A two-storey false-front store x 5.5..15.5, y y0..y1 (y0 the town end), its front on the yard side (+X)."""
    x0, x1 = 5.5, 15.5
    Z0 = F                                      # the store's floor level with the warehouse's
    E = Z0 + 6.4
    b.box("stone", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, G - 0.5, Z0)
    win = [(yc - 0.55, yc + 0.55, Z0 + 4.0, Z0 + 5.6) for yc in (y0 + 2.0, (y0 + y1) / 2, y1 - 2.0)]
    front = [((y0 + y1) / 2 - 0.8, (y0 + y1) / 2 + 0.8, Z0 + 0.04, Z0 + 2.7, "door"),
             (y0 + 0.9, (y0 + y1) / 2 - 1.2, Z0 + 0.8, Z0 + 2.8), ((y0 + y1) / 2 + 1.2, y1 - 0.9, Z0 + 0.8, Z0 + 2.8)] + win
    EH.wall(b, "x", x1, 1, y0, y1, Z0, E, front, glazed=True)
    EH.wall(b, "x", x0, -1, y0, y1, Z0, E, [(yc - 0.55, yc + 0.55, Z0 + 4.0, Z0 + 5.6) for yc in (y0 + 2.5, y1 - 2.5)], glazed=True)
    side = [(x0 + 2.0 + 2.2 * k - 0.55, x0 + 2.0 + 2.2 * k + 0.55, z, z + 1.5) for k in range(4) for z in (Z0 + 1.1, Z0 + 4.0)]
    EH.wall(b, "y", y0, -1, x0, x1, Z0, E, side, glazed=True)
    EH.wall(b, "y", y1, 1, x0, x1, Z0, E, [], glazed=True)
    b.box("door", x1, x1 + 0.06, (y0 + y1) / 2 - 0.8, (y0 + y1) / 2 + 0.8, Z0 + 0.04, Z0 + 2.7)
    # a low gable roof behind the false front, ridge across (along X), the front a parapet over it
    hw, ym = (y1 - y0) / 2, (y0 + y1) / 2
    P.roof_slabs(b, "roof", hw + 0.3, -0.03, 1.15, 0.12, (x0 - 0.4, ym, E), (x1 - 0.05, ym, E))
    P.gable_infill(b, "siding", hw, hw + 0.3, -0.03, 1.15, 0.12, (x0, ym, E), (x0 + 0.15, ym, E))   # the back gable
    # the false front: a parapet up past the roof, a cornice, the co-op's name
    FT = E + 2.2
    b.box("clapboard", x1 - 0.05, x1 + 0.1, y0 - 0.15, y1 + 0.15, E, FT)
    b.box("trim", x1 + 0.1, x1 + 0.45, y0 - 0.35, y1 + 0.35, FT - 0.3, FT)                # cornice
    for k in range(9):
        yb = y0 - 0.2 + k * (y1 - y0 + 0.4) / 8
        b.box("trim", x1 + 0.1, x1 + 0.4, yb - 0.08, yb + 0.08, FT - 0.75, FT - 0.3)       # brackets
    S.sign(b, "ASHLEY VALLEY FARM SUPPLY", (x1 + 0.12, (y0 + y1) / 2, E + 0.75), (0, 1, 0), (0, 0, 1), (y1 - y0) - 1.0, 1.0, 0.5,
           board="ff_green", ink="paint_gold", face="holtwood", border="frame")
    # standing on the porch roof's edge: under the roof, on the wall, nobody could see it
    S.sign(b, "IMPLEMENTS   SEED   WIRE   TWINE", (x1 + 2.74, (y0 + y1) / 2, Z0 + 3.5), (0, 1, 0), (0, 0, 1), (y1 - y0) - 1.6, 0.5,
           0.32, board="paint_white", ink="paint_black", face="gothic", spacing=1.15)
    # the store's porch: plank floor at its floor, steps down to the yard
    b.box("deck", x1 + 0.1, x1 + 2.6, y0 + 0.2, y1 - 0.2, Z0 - 0.12, Z0)
    b.prism("roof", [(x1, Z0 + 3.55), (x1 + 2.8, Z0 + 3.15), (x1 + 2.8, Z0 + 3.22), (x1, Z0 + 3.62)], (0, y0, 0), (0, y1, 0))
    for yb in (y0 + 0.4, (y0 + y1) / 2 - 1.3, (y0 + y1) / 2 + 1.3, y1 - 0.4):
        b.box("timber", x1 + 2.4, x1 + 2.55, yb - 0.075, yb + 0.075, G - 0.3, Z0 + 3.2)
    n = max(1, int(round((Z0 - G) / 0.25)))
    for i in range(n):                                                               # steps down to the yard
        xa = x1 + 2.6 + i * 0.3
        b.box("deck", xa, xa + 0.3, (y0 + y1) / 2 - 1.2, (y0 + y1) / 2 + 1.2, G - 0.3, Z0 - (i + 1) * (Z0 - G) / (n + 0.0001) + 0.0)
    P.iron_stack(b, (x0 + x1) / 2 - 2.0, y1 - 1.5, E + 0.6, 1.4, r=0.1)


def implement_shed(b, G, y0, y1, rng):
    """An open pole shed x 5..15, y y0..y1, open toward the yard (+X), machinery under it and in front."""
    x0, x1 = 5.0, 15.0
    zh, zl = G + 4.6, G + 3.6
    for y in [y0 + i * (y1 - y0) / 4 for i in range(5)]:
        b.box("pole", x0 - 0.1, x0 + 0.14, y - 0.12, y + 0.12, G - 0.4, zh)
        b.box("pole", x1 - 0.12, x1 + 0.12, y - 0.12, y + 0.12, G - 0.4, zl)
        b.box("timber", x0, x1, y - 0.08, y + 0.08, zl - 0.25, zl - 0.05)                # tie beams
    EH.wall(b, "x", x0 - 0.12, -1, y0, y1, G, zh, [], glazed=False)                     # closed back (track side)
    EH.wall(b, "y", y1, 1, x0, x1, G, zl, [], glazed=False)                             # closed far end
    P.roof_shed(b, x0 - 0.12, x1, y0, y1, zh + 0.05, zl + 0.05, oh=0.4)
    b.box("gravel", x0, x1 + 3.0, y0 - 1.0, y1 + 1.0, G - 0.4, G + 0.02)                # trodden yard
    # machinery: under the shed and out in front of it
    placed(b, wagon, 9.5, y0 + 3.2, G + 0.02, 90.0 + 180.0)
    placed(b, mower, 7.6, y0 + 7.6, G + 0.02, 180.0)
    placed(b, rake, 11.5, y0 + 9.0, G + 0.02, 180.0)
    placed(b, drill, 8.0, y1 - 2.2, G + 0.02, 180.0)
    placed(b, plow, 16.8, y0 + 4.0, G + 0.02, 160.0)
    placed(b, plow, 16.6, y0 + 6.0, G + 0.02, 200.0)
    placed(b, mower, 17.5, y1 - 2.5, G + 0.02, 90.0 + rng.uniform(-10, 10))
    for k in range(3):                                                                 # coils of fence wire
        b.cylinder("iron", 13.5, y1 - 0.8 - k * 0.75, G + 0.02, G + 0.6, 0.32, seg=10)


def build(o):
    rng = random.Random(o.seed)
    b = kit.Builder()
    G = o.ground
    store(b, G, -28.0, -18.0)                  # the town end (Unity +Z)
    w = warehouse(b, G, -16.5, 11.5, rng)
    implement_shed(b, G, 14.0, 28.0, rng)
    # a fence along the yard's back, posts and three rails, from the store to the shed, with a wagon gate (open)
    # opposite the ramp's foot
    for ya, yb in ((-18.0, 8.0), (13.0, 28.0)):
        for y in [ya + (yb - ya) * i / round((yb - ya) / 2.5) for i in range(round((yb - ya) / 2.5) + 1)]:
            b.box("pole", 21.9, 22.1, y - 0.1, y + 0.1, G - 0.4, G + 1.3)
        for z in (G + 0.4, G + 0.8, G + 1.2):
            b.box("timber", 21.95, 22.05, ya, yb, z, z + 0.12)
    for z in (G + 0.4, G + 0.8, G + 1.2):                                              # the gate, swung open
        b.box("timber", 22.1, 22.2, 3.4, 8.0, z, z + 0.12)
    P.lamp(b, 4.0, -17.2, F, h=4.2, arm=0.6, toward=(-1, 0))
    P.lamp(b, 4.0, 12.6, F, h=4.2, arm=0.6, toward=(-1, 0))
    return b, w


def main():
    o = args()
    kit.reset_scene()
    b, w = build(o)
    # clearance: nothing nearer the track than the dock edge, below 4.2 m over the rail
    near = []
    for mat, bm in b.parts.items():
        for v in bm.verts:
            if v.co.x < DOCK - 0.01 and v.co.z < 4.6 and v.co.z > -0.3:
                near.append((mat, round(v.co.x, 2), round(v.co.y, 1), round(v.co.z, 2)))
    print(f"CLEARANCE farmsupply: {len(near)} vertices inside {DOCK} m of the track centre" + (f", e.g. {near[:4]}" if near else ""))
    objs = b.finish("farmsupply")
    print(f"FARMSUPPLY ground={o.ground} ramp_end={w['ramp_end']:.2f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        views = {"a": dict(target=(10, 0, 0), dist=62, azimuth=120, elevation=24),
                 "b": dict(target=(6, 0, 0), dist=58, azimuth=-60, elevation=22),
                 "c": dict(target=(12, 18, -1), dist=24, azimuth=110, elevation=20),
                 "top": dict(target=(10, 0, 0), dist=70, azimuth=90, elevation=85)}
        kit.preview(o.render, ground_z=o.ground, **views[o.view])


if __name__ == "__main__":
    main()
