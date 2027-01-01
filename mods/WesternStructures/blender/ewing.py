"""Ewing Locomotive Works, Wellington (U&W): where standard-gauge engines and cars are rebuilt to 3 ft, and where the
road's new equipment is delivered.

Two tracks run in through the west end: the standard gauge off the Rio Grande siding, the 3 ft off the U&W main, 16.5 m
apart, with the shop floor and the overhead crane between them (no dual-gauge track, author 2026-12-09). Laid out for
U&W lore/wellington/plan.py (Ewing, s 2318-2440):

- erecting shop (west, 72 m): brick, piers every 6 m with tall arched windows, a clerestory monitor, corbelled eaves,
  two tall arched doors in the west gable (doors folded back), the works' name on a board across the gable; inside, a
  travelling crane on runways along both walls, a boiler on cribbing and wheelsets on the floor between the tracks.
- car shop (east, 50 m): lower board-and-batten frame under a gable roof, windows all along.
- on the north side: a brick blacksmith shop (lean-to, forge stacks), the boiler house with a tall round stack, a water
  tank, and a two-storey frame office at the west corner; wheelsets, a boiler shell and scrap in the yard.

Frame: origin at rail head on the building's centreline at the west door face. +Y runs into the building (east),
+X is the south side (the standard gauge, at x = +8.125), -X the north (the 3 ft, at x = -8.375): Unity's -Z, -X, +X
(the FBX conversion), so the prop's rotation is the strip's bearing + 180. --grade tilts it along the tracks (rise per
metre toward -Y, the door end) and --cross across them (rise per metre toward +X).

Run: blender -b --factory-startup --python ewing.py -- [--grade 0.0057] [--cross 0.015] [--render out.png] [--fbx out.fbx]
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402
import signs as S  # noqa: E402

X_NG, X_SG = -8.375, 8.125          # track centres
XN, XS = -13.125, 13.125            # outer wall faces (north, south)
Y_ER, Y_END = 72.0, 122.0           # erecting shop | car shop | east wall
E_ER, E_CS = 10.6, 7.2              # eaves
PITCH = 0.42
T = 0.45                            # brick wall thickness
FOOT = -3.6                         # footings, buried by the ground (-1.8 until 2026-12-17: the south wall stands over the
                                    # standard gauge's ditch, ground 2.2-3.4 m down, and its footings showed)
# Ground under the yard's loose things, below rail head at the door (sampled from the live tiles 2026-12-17, in this
# frame with --grade/--cross taken out): they stood at rail head and floated (U&W punchlist 86).
APRON_Z = -1.15                     # between the tracks in front of the doors (the two roadbeds' low ground)


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--grade", type=float, default=0.0)
    p.add_argument("--cross", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=3)
    p.add_argument("--render")
    p.add_argument("--view", default="door", choices=["door", "north", "air", "inside", "south"])
    p.add_argument("--fbx")
    return p.parse_args(argv)


def erecting_shop(b):
    hw = (XS - XN) / 2
    rise = hw * PITCH
    bays = [6.0 * i for i in range(13)]            # piers at y = 0, 6, ... 72
    # --- side walls: north (x = XN, outward -1) and south (x = XS, outward +1)
    for plane_x, out in ((XN, -1), (XS, 1)):
        ops = []
        for i in range(12):
            yc = 3.0 + 6.0 * i
            if out < 0 and 1 <= i <= 6:
                ops.append((yc - 1.2, yc + 1.2, 6.9, 9.4))          # above the blacksmith shop's roof
            elif out < 0 and i in (7, 9):
                ops.append((yc - 1.2, yc + 1.2, 6.9, 9.4))          # above the boiler house
            elif out < 0 and i == 8:
                ops.append((yc - 1.0, yc + 1.0, 0.0, 3.4))          # a door through to the boiler house
            else:
                ops.append((yc - 1.25, yc + 1.25, 1.6, 8.2))
        P.wall(b, "brick", "x", plane_x, out, 0.0, Y_ER, FOOT, E_ER, ops, t=T)
        for lo, hi, zl, zh in ops:
            if zl < 0.1:
                P.board_door(b, "x", plane_x, out, lo, hi, 0.0, zh, t=T)
                P.arch_ring(b, "brick", "x", plane_x, out, (lo + hi) / 2, zh, hi - lo, 0.3)
            else:
                P.sash_window(b, "x", plane_x, out, lo, hi, zl, zh, t=T, cols=4, rows=7 if zh - zl > 4 else 3)
                P.arch_ring(b, "brick", "x", plane_x, out, (lo + hi) / 2, zh, hi - lo, 0.34)
        P.piers(b, "brick", "x", plane_x, out, bays, FOOT, E_ER - 0.2, w=0.7, n1=0.16, cap=None)
        P.put(b, "stone", "x", plane_x, out, -0.2, Y_ER, 0.0, 0.22, FOOT, 0.55)          # water table
        P.corbel(b, "brick", "x", plane_x, out, 0.0, Y_ER, E_ER - 0.45, courses=4, step=0.06, h=0.11)
    # --- west gable: two tall arched doors, a sign board, a round window in the peak
    doors = [(X_NG - 2.2, X_NG + 2.2, 0.0, 6.0), (X_SG - 2.55, X_SG + 2.55, 0.0, 6.9)]
    # the doorways open down through the foundation, where the tracks run in (2026-12-17: the wall under the doors and
    # the water table across them stood up to 0.55 m above rail head, and the tracks ran through them)
    P.wall(b, "brick", "y", 0.0, -1, XN, XS, FOOT, E_ER, [(lo, hi, -1.0, zh) for lo, hi, zl, zh in doors], t=T)
    P.gable_wall(b, "brick", "y", 0.0, -1, XN, XS, E_ER, rise, t=T)
    for lo, hi, zl, zh in doors:
        P.arch_ring(b, "brick", "y", 0.0, -1, (lo + hi) / 2, zh, hi - lo, 0.55, band=0.45)
        w = (hi - lo) / 2
        P.open_leaf(b, "y", 0.0, -1, lo - 0.05, -1, w, 0.0, zh)
        P.open_leaf(b, "y", 0.0, -1, hi + 0.05, 1, w, 0.0, zh)
        P.put(b, "stone", "y", 0.0, -1, lo - 0.35, lo, 0.0, 0.2, 0.0, 0.6)
        P.put(b, "stone", "y", 0.0, -1, hi, hi + 0.35, 0.0, 0.2, 0.0, 0.6)
    P.piers(b, "brick", "y", 0.0, -1, [XN + 0.35, -2.4, 2.4, XS - 0.35], FOOT, E_ER - 0.2, w=0.7, n1=0.18, cap=None)
    edges = [XN] + [v for lo, hi, zl, zh in doors for v in (lo - 0.35, hi + 0.35)] + [XS]
    for a0, a1 in zip(edges[::2], edges[1::2]):                              # water table, broken at the doorways
        P.put(b, "stone", "y", 0.0, -1, a0, a1, 0.0, 0.22, FOOT, 0.55)
    P.corbel(b, "brick", "y", 0.0, -1, XN, XS, E_ER - 0.45, courses=4, step=0.06, h=0.11)
    # the sign across the gable, below the eave line
    S.sign(b, "EWING LOCOMOTIVE WORKS", (0.0, -0.2, 8.7), (1, 0, 0), (0, 0, 1), 19.0, 1.45, 0.82, board="paint_black",
           ink="paint_white", face="alfa", border="box", spacing=1.06)
    # a round louvred vent in the peak
    for i in range(10):
        t0, t1 = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
        P.segment_quad(b, "stone", "y", 0.0, -1, [(1.15 * math.cos(t0), E_ER + 2.6 + 1.15 * math.sin(t0)),
                                                 (1.15 * math.cos(t1), E_ER + 2.6 + 1.15 * math.sin(t1)),
                                                 (1.45 * math.cos(t1), E_ER + 2.6 + 1.45 * math.sin(t1)),
                                                 (1.45 * math.cos(t0), E_ER + 2.6 + 1.45 * math.sin(t0))], 0.0, 0.1)
    b.prism("window_dark", [(1.15 * math.cos(t), 1.15 * math.sin(t)) for t in (2 * math.pi * i / 16 for i in range(16))],
            (0.0, -0.05, E_ER + 2.6), (0.0, 0.1, E_ER + 2.6))
    for k in range(-2, 3):
        b.box("sash", -1.15, 1.15, -0.09, -0.05, E_ER + 2.6 + k * 0.42 - 0.04, E_ER + 2.6 + k * 0.42 + 0.04)
    # --- the east gable above the car shop's roof (the lower roof meets it)
    P.gable_wall(b, "brick", "y", Y_ER, 1, XN, XS, E_ER, rise, t=T)
    P.wall(b, "brick", "y", Y_ER, 1, XN, XS, E_CS, E_ER, (), t=T)
    # --- roof with a clerestory monitor along the ridge
    P.roof_gable(b, XN - 0.1, XS + 0.1, 0.0, Y_ER, E_ER, rise, oh=0.6)
    mz = E_ER + rise - 1.2
    mx = 3.2
    for x, out in ((-mx, -1), (mx, 1)):
        ops = [(1.5 + 4.0 * i, 3.9 + 4.0 * i, mz + 0.35, mz + 1.75) for i in range(17)]
        P.wall(b, "siding", "x", x, out, 0.4, Y_ER - 0.4, mz - 0.2, mz + 2.1, ops, t=0.12)
        for lo, hi, zl, zh in ops:
            P.sash_window(b, "x", x, out, lo, hi, zl, zh, t=0.12, cols=3, rows=2, sill="trim", sill_out=0.05)
    for y in (0.4, Y_ER - 0.52):
        b.box("siding", -mx, mx, y, y + 0.12, mz - 0.2, mz + 2.1)
    P.roof_gable(b, -mx - 0.05, mx + 0.05, 0.4, Y_ER - 0.4, mz + 2.1, mx * 0.38, oh=0.55, gable="siding")
    # --- inside: floor, crane runways and the crane, work on the floor between the tracks
    b.box("concrete", XN, XS, 0.0, Y_ER, -0.6, -0.13)
    zr = 8.6
    for x, side in ((XN + 0.9, -1), (XS - 0.9, 1)):
        P.runway(b, x, 0.6, Y_ER - 0.6, zr, bays[1:-1], side)
    P.bridge_crane(b, XN + 0.7, XS - 0.7, 27.0, zr, hook_z=3.4)
    P.bridge_crane(b, XN + 0.7, XS - 0.7, 55.0, zr, hook_z=5.5)
    P.boiler(b, -0.4, 22.0, -0.13, length=6.8, r=0.78)
    for k, y in enumerate((36.0, 38.4, 40.8)):
        P.wheelset(b, 0.0, y, -0.13, 1.435, r=0.78 if k < 2 else 0.55, axis="x")
    for k, y in enumerate((45.0, 46.8, 48.6, 50.4)):
        P.wheelset(b, -0.8, y, -0.13, 0.914, r=0.48, axis="x")
    b.box("timber", -2.6, 2.6, 58.0, 62.0, -0.13, 0.75)                  # a work bench and a vice
    b.box("iron", 1.6, 2.0, 58.6, 59.0, 0.75, 1.0)
    for i in range(4):                                                       # stock of driving-wheel tyres
        P.frustum(b, "iron", 0.0, 66.0, -0.13 + i * 0.16, -0.13 + (i + 1) * 0.16, 0.9, 0.9, seg=16)


def car_shop(b):
    hw = (XS - XN) / 2
    rise = hw * PITCH * 0.9
    import enginehouse as EH
    for plane_x, out in ((XN, -1), (XS, 1)):
        ops = [(Y_ER + 2.0 + 4.0 * i, Y_ER + 3.5 + 4.0 * i, 1.4, 3.6) for i in range(12)]
        if out > 0:
            ops[5] = (Y_ER + 21.0, Y_ER + 24.5, 0.0, 4.0)                    # a side door for wheels and stores
        EH.wall(b, "x", plane_x, out, Y_ER, Y_END, -0.9, E_CS, ops)
    EH.wall(b, "y", Y_END, 1, XN, XS, -0.9, E_CS, [(-6.0, -4.6, 1.4, 3.6), (-1.0, 1.0, 1.4, 3.6), (4.6, 6.0, 1.4, 3.6)])
    b.prism("siding", [(-hw, 0.0), (hw, 0.0), (0.0, rise)], (0.0, Y_END - 0.15, E_CS), (0.0, Y_END, E_CS))
    P.roof_gable(b, XN, XS, Y_ER, Y_END, E_CS, rise, oh=0.5)
    for y in (Y_ER + 10, Y_ER + 25, Y_ER + 40):                             # roof ventilators
        b.box("siding", -0.7, 0.7, y - 0.7, y + 0.7, E_CS + rise - 0.3, E_CS + rise + 0.9)
        P.roof_gable(b, -0.7, 0.7, y - 0.7, y + 0.7, E_CS + rise + 0.9, 0.45, oh=0.25, fascia=None, gable="siding")
    b.box("deck", XN, XS, Y_ER, Y_END, -0.6, -0.13)
    S.sign(b, "CAR SHOP", (0.0, Y_END + 0.04, E_CS - 1.1), (-1, 0, 0), (0, 0, 1), 5.2, 0.85, 0.55, board="timber",
           ink="paint_white", hand=4, shape="planks", tilt=0.6)


def north_side(b, rng):
    # blacksmith shop: brick lean-to against the erecting shop, y 6..42
    x0, x1 = XN - 8.0, XN
    y0, y1 = 6.0, 42.0
    zh, zl = 6.3, 4.6
    ops = [(9.0 + 6.0 * i, 11.0 + 6.0 * i, 1.4, 3.7) for i in range(6)]
    P.wall(b, "brick", "x", x0, -1, y0, y1, FOOT, zl, ops, t=0.4)
    for lo, hi, a, c in ops:
        P.sash_window(b, "x", x0, -1, lo, hi, a, c, t=0.4, cols=3, rows=3)
        P.arch_ring(b, "brick", "x", x0, -1, (lo + hi) / 2, c, hi - lo, 0.25, band=0.24)
    for y, out in ((y0, -1), (y1, 1)):
        P.wall(b, "brick", "y", y, out, x0, x1, FOOT, zl, [(x0 + 3.0, x0 + 5.4, 0.0, 3.0)], t=0.4)
        P.board_door(b, "y", y, out, x0 + 3.0, x0 + 5.4, 0.0, 3.0, t=0.4)
        # the wall's sloping top under the roof
        P.segment_quad(b, "brick", "y", y, out, [(x0, zl), (x1, zl), (x1, zh), (x0, zl + 0.01)], -0.4, 0.0)
    P.roof_shed(b, x1 + 0.2, x0, y0, y1, zh + 0.05, zl, oh=0.45)
    for y in (12.0, 22.0, 32.0):                                             # forge stacks
        P.iron_stack(b, x0 + 3.0, y, zl + 0.5, 4.2, r=0.28)
    # boiler house: y 44..60, gable across, brick
    bx0, by0, by1 = XN - 10.0, 44.0, 60.0
    E = 6.4
    ops_n = [(by0 + 3.0, by0 + 5.0, 1.8, 4.6), (by1 - 5.0, by1 - 3.0, 1.8, 4.6)]
    P.wall(b, "brick", "x", bx0, -1, by0, by1, FOOT, E, ops_n, t=0.45)
    for lo, hi, a, c in ops_n:
        P.sash_window(b, "x", bx0, -1, lo, hi, a, c, t=0.45, cols=3, rows=4)
        P.arch_ring(b, "brick", "x", bx0, -1, (lo + hi) / 2, c, hi - lo, 0.28, band=0.26)
    for y, out in ((by0, -1), (by1, 1)):
        P.wall(b, "brick", "y", y, out, bx0, XN, FOOT, E, [(bx0 + 3.5, bx0 + 6.5, 0.0, 3.8)] if out < 0 else [], t=0.45)
        if out < 0:
            P.board_door(b, "y", y, out, bx0 + 3.5, bx0 + 6.5, 0.0, 3.8, t=0.45)
            P.arch_ring(b, "brick", "y", y, out, bx0 + 5.0, 3.8, 3.0, 0.4)
    # roof across: ridge along X (x from bx0 to XN) -> build as a gable with ridge along X
    hw = (by1 - by0) / 2
    cy = (by0 + by1) / 2
    r2 = hw * 0.45
    P.roof_slabs(b, "roof", hw + 0.5, -0.15, r2 + 0.07, 0.07, (bx0 - 0.5, cy, E), (XN, cy, E))
    P.gable_infill(b, "brick", hw, hw + 0.5, -0.15, r2 + 0.07, 0.07, (bx0, cy, E), (bx0 + 0.45, cy, E))
    P.corbel(b, "brick", "x", bx0, -1, by0, by1, E - 0.35, courses=3, step=0.05, h=0.1)
    P.brick_stack(b, bx0 - 4.5, cy, -1.1, 33.1, r0=1.25, r1=0.78, plinth=3.4, plinth_h=4.5)
    strut(b, (bx0 - 0.1, cy, 4.2), (bx0 - 3.0, cy, 4.2), 0.5)                # breeching to the stack
    # water tank beyond the boiler house
    P.water_tank(b, XN - 6.5, 69.0, -0.65, legs_h=8.15, r=2.9, h=4.0)
    # office: a two-storey frame block at the west corner, its front on the gable line
    import enginehouse as EH
    ox0, ox1, oy0, oy1 = XN - 8.5, XN - 0.6, -2.5, 4.5
    E2 = 6.4
    EH.wall(b, "y", oy0, -1, ox0, ox1, -0.9, E2, [(ox0 + 1.0, ox0 + 2.4, 0.0, 2.4), (ox0 + 3.6, ox0 + 4.8, 1.0, 2.5),
                                                  (ox0 + 6.0, ox0 + 7.2, 1.0, 2.5), (ox0 + 1.1, ox0 + 2.3, 4.2, 5.7),
                                                  (ox0 + 3.6, ox0 + 4.8, 4.2, 5.7), (ox0 + 6.0, ox0 + 7.2, 4.2, 5.7)])
    EH.wall(b, "x", ox0, -1, oy0, oy1, -0.9, E2, [(oy0 + 1.2, oy0 + 2.4, 1.0, 2.5), (oy0 + 4.4, oy0 + 5.6, 1.0, 2.5),
                                                 (oy0 + 1.2, oy0 + 2.4, 4.2, 5.7), (oy0 + 4.4, oy0 + 5.6, 4.2, 5.7)])
    EH.wall(b, "y", oy1, 1, ox0, ox1, -0.9, E2, [(ox0 + 2.0, ox0 + 3.2, 1.0, 2.5), (ox0 + 2.0, ox0 + 3.2, 4.2, 5.7)])
    EH.wall(b, "x", ox1, 1, oy0, oy1, -0.9, E2, [])
    b.box("door", ox0 + 1.0, ox0 + 2.4, oy0 - 0.05, oy0, 0.0, 2.4)
    b.box("trim", ox0 - 0.1, ox1 + 0.1, oy0 - 0.25, oy1 + 0.25, 3.05, 3.2)                 # belt course
    P.roof_gable(b, ox0, ox1, oy0, oy1, E2, (ox1 - ox0) / 2 * 0.55, oh=0.45, gable="siding")
    b.box("deck", ox0 - 0.2, ox0 + 3.5, oy0 - 2.0, oy0, -0.4, 0.25)                         # stoop
    b.box("deck", ox0 + 0.2, ox0 + 3.2, oy0 - 2.6, oy0 - 2.0, -0.4, 0.05)
    S.sign(b, "OFFICE", (ox0 + 1.7, oy0 - 0.04, 2.72), (1, 0, 0), (0, 0, 1), 1.9, 0.42, 0.24, board="paint_white",
           ink="paint_black", hand=1)
    iron_chimney = (ox0 + 5.5, oy0 + 3.5)
    P.iron_stack(b, iron_chimney[0], iron_chimney[1], E2 + 1.0, 1.6, r=0.14)
    # the yard north of the shops: wheelsets, a boiler shell, a scrap heap, a lamp
    for k, zg in enumerate((-0.31, -0.37, -0.5, -0.7, -0.9)):                 # the ground falls away north-east
        P.wheelset(b, XN - 12.0, 12.0 + k * 2.0, zg, 1.435 if k < 3 else 0.914, r=0.72 if k < 3 else 0.46, axis="x")
    P.boiler(b, XN - 14.5, 30.0, -1.27, length=6.0, r=0.72)
    for _ in range(18):                                                      # scrap: plates, bars, a tender truck frame
        x, y = XN - 16.5 + rng.uniform(-1.6, 1.6), 46.0 + rng.uniform(-2.5, 2.5)
        z = -1.2 + rng.uniform(0, 0.5)
        b.box("rust_iron", x - rng.uniform(0.2, 0.9), x + rng.uniform(0.2, 0.9), y - rng.uniform(0.1, 0.5), y + rng.uniform(0.1, 0.5), z, z + rng.uniform(0.05, 0.35))
    P.lamp(b, XN - 4.0, -3.0, -0.46, h=5.0, arm=0.9, toward=(1, 0))


def west_apron(b, rng):
    """Between the tracks in front of the doors: a tyre heater's fire pit, wheelsets waiting, a lamp."""
    for k in range(3):
        P.wheelset(b, 0.0, -6.0 - k * 1.9, APRON_Z, 1.435, r=0.78, axis="x")
    P.lamp(b, 0.0, -1.5, APRON_Z, h=5.2, arm=0.01)
    z0 = APRON_Z + 0.2                                                       # the fire pit's stone curb top
    b.box("stone", -1.2, 1.2, -14.5, -12.1, z0 - 0.55, z0)
    for i in range(3):
        P.frustum(b, "pot_iron", 0.0, -13.3, z0 + i * 0.15, 0.4 + i * 0.15, 0.95, 0.95, seg=16, cap=False)
    P.barrels(b, -3.6, -2.5, -1.0, n=2, along="y")


def strut(b, a, c, s):
    P.strut(b, "pot_iron", a, c, s)


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    erecting_shop(b)
    car_shop(b)
    north_side(b, rng)
    west_apron(b, rng)
    if o.grade or o.cross:
        for bm in b.parts.values():
            for v in bm.verts:
                v.co.z += -o.grade * v.co.y + o.cross * v.co.x
    objs = b.finish("ewing")
    print(f"EWING grade={o.grade} cross={o.cross}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        views = {"door": dict(target=(0, 20, 5), dist=62, azimuth=-35, elevation=14),
                 "north": dict(target=(-14, 35, 4), dist=70, azimuth=-70, elevation=18),
                 "air": dict(target=(-4, 55, 4), dist=120, azimuth=-40, elevation=38),
                 "inside": dict(target=(0, 25, 4), dist=14, azimuth=180, elevation=6),
                 "south": dict(target=(6, 60, 4), dist=80, azimuth=110, elevation=18)}
        kit.preview(o.render, **views[o.view])


if __name__ == "__main__":
    main()
