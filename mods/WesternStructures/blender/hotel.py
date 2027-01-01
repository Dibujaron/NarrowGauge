"""A summer resort hotel for Moon Lake (U&W punchlist 69c; author 2026-12-17: the Carcross hotel "is very small").

Run: blender -b --factory-startup --python hotel.py -- [--render out.png] [--fbx out.fbx]

A three-storey frame hotel of the 1900s mountain-resort kind, long along Y: the main block 36 x 12 m (clapboard, a
stone foundation 0.9 m high, a gable roof with dormers), a four-storey tower over the entrance with a pyramid roof and
a flagpole, a two-storey veranda the whole length of the front (-X, the lake side) with a balcony over it and steps
down to the lawn, and a two-storey kitchen and service wing out the back (+X, the railroad side) with a loading dock.
Origin at ground level under the middle of the front wall; the main block runs y -18..18, x 0..12 (the veranda out
to x -3.2). In game (the FBX mirrors X) the front faces local +X and the back wing local -X.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402
import signs as S  # noqa: E402

F0 = 0.9            # ground floor over the lawn (stone foundation)
FH = 3.4            # storey height
X0, X1, Y0, Y1 = 0.0, 12.0, -18.0, 18.0
VD = 3.2            # veranda depth


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def windows_along(a0, a1, n, w=1.1):
    step = (a1 - a0) / n
    return [(a0 + step * (k + 0.5) - w / 2, a0 + step * (k + 0.5) + w / 2) for k in range(n)]


def storey_walls(b, x0, x1, y0, y1, z0, floors, front_door=None, back_door=None, n_long=12, n_short=4, skip_front=None):
    """Walls of a block, storey by storey, with sash windows; front is -X, back +X."""
    for f in range(floors):
        zl, zh = z0 + f * FH, z0 + (f + 1) * FH
        wz = (zl + 0.9, zl + 2.5)
        for x, out, door in ((x0, -1, front_door if f == 0 else None), (x1, 1, back_door if f == 0 else None)):
            wins = [(lo, hi) for lo, hi in windows_along(y0, y1, n_long) if not (skip_front and out < 0 and skip_front[0] < (lo + hi) / 2 < skip_front[1])]
            ops = [(lo, hi, *wz) for lo, hi in wins]
            if door:
                ops = [o for o in ops if o[1] < door[0] - 0.2 or o[0] > door[1] + 0.2] + [(door[0], door[1], zl, zl + 2.6)]
            P.wall(b, "clapboard", "x", x, out, y0, y1, zl, zh, ops, t=0.2)
            for lo, hi, a, c in ops:
                if c - a < 2.0:
                    P.sash_window(b, "x", x, out, lo, hi, a, c, t=0.2, cols=2, rows=2)
                else:
                    P.board_door(b, "x", x, out, lo, hi, a, c, t=0.2, braces=False)
        for y, out in ((y0, -1), (y1, 1)):
            ops = [(lo, hi, *wz) for lo, hi in windows_along(x0, x1, n_short)]
            P.wall(b, "clapboard", "y", y, out, x0, x1, zl, zh, ops, t=0.2)
            for lo, hi, a, c in ops:
                P.sash_window(b, "y", y, out, lo, hi, a, c, t=0.2, cols=2, rows=2)
        b.box("trim", x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, zh - 0.12, zh)            # belt course
    b.box("stone", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, -0.6, z0)                          # foundation
    for x in (x0, x1):                                                                        # corner boards
        for y in (y0, y1):
            b.box("trim", x - 0.12, x + 0.12, y - 0.12, y + 0.12, z0, z0 + floors * FH)


def railing(b, ax, a0, a1, c, z, along="y"):
    """A porch railing at height z+0.95 along `along` from a0 to a1 at the other coordinate c."""
    if along == "y":
        b.box("trim", c - 0.05, c + 0.05, a0, a1, z + 0.9, z + 1.0)
        b.box("trim", c - 0.04, c + 0.04, a0, a1, z + 0.12, z + 0.2)
        k = a0
        while k <= a1:
            b.box("trim", c - 0.025, c + 0.025, k - 0.025, k + 0.025, z + 0.2, z + 0.9); k += 0.3
    else:
        b.box("trim", a0, a1, c - 0.05, c + 0.05, z + 0.9, z + 1.0)
        b.box("trim", a0, a1, c - 0.04, c + 0.04, z + 0.12, z + 0.2)
        k = a0
        while k <= a1:
            b.box("trim", k - 0.025, k + 0.025, c - 0.025, c + 0.025, z + 0.2, z + 0.9); k += 0.3


def veranda(b):
    x0, x1 = X0 - VD, X0
    z1, z2 = F0, F0 + FH                                     # porch floor, balcony floor
    for z in (z1, z2):
        b.box("deck", x0, x1, Y0, Y1, z - 0.12, z)
    posts = [Y0 + 0.15 + k * (Y1 - Y0 - 0.3) / 12 for k in range(13)]
    for y in posts:
        b.box("stone", x0 + 0.05, x0 + 0.45, y - 0.2, y + 0.2, -0.4, z1 - 0.12)                # piers under the porch
        b.box("trim", x0 + 0.1, x0 + 0.35, y - 0.12, y + 0.12, z1, z2 + FH - 0.6)               # posts, both storeys
    for z in (z1, z2):
        if z == z1:                                          # the porch: open at the steps
            railing(b, None, Y0 + 0.2, -1.6, x0 + 0.22, z); railing(b, None, 1.6, Y1 - 0.2, x0 + 0.22, z)
        else:
            railing(b, None, Y0 + 0.2, Y1 - 0.2, x0 + 0.22, z)
        for y in (Y0 + 0.1, Y1 - 0.1):
            railing(b, None, x0 + 0.2, x1, y, z, along="x")
    zr = z2 + FH - 0.6
    P.roof_shed(b, x1, x0, Y0, Y1, zr + 0.5, zr, oh=0.3)                                        # veranda roof
    # steps down to the lawn at the entrance
    for k in range(4):
        b.box("deck", x0 - 0.35 * (k + 1), x0 - 0.35 * k, -1.6, 1.6, z1 - 0.225 * (k + 1) - 0.06, z1 - 0.225 * (k + 1) + 0.03)
    for s in (-1, 1):
        b.box("trim", x0 - 1.45, x0, s * 1.6 - 0.05, s * 1.6 + 0.05, z1 - 0.9, z1 + 0.95)


def main():
    o = args()
    kit.reset_scene()
    b = kit.Builder()
    floors = 3
    storey_walls(b, X0, X1, Y0, Y1, F0, floors, front_door=(-1.0, 1.0), skip_front=(-3.0, 3.0))
    E = F0 + floors * FH
    rise = 6.0 * 0.8
    for y, out in ((Y0, -1), (Y1, 1)):
        P.gable_wall(b, "clapboard", "y", y, out, X0, X1, E, rise, t=0.2)
    P.roof_gable(b, X0, X1, Y0, Y1, E, rise, oh=0.6)
    # dormers on the front slope
    for yc in (-13.0, -7.5, 7.5, 13.0):
        zb = E + 0.4; xf = X0 + 1.6
        b.box("clapboard", xf, xf + 2.4, yc - 0.9, yc + 0.9, zb, zb + 1.6)
        P.sash_window(b, "x", xf, -1, yc - 0.5, yc + 0.5, zb + 0.25, zb + 1.35, t=0.1, cols=2, rows=2)
        P.roof_slabs(b, "roof", 1.15, 0.0, 0.8, 0.06, (xf - 0.25, yc, zb + 1.6), (xf + 2.6, yc, zb + 1.6))
        P.gable_infill(b, "clapboard", 0.9, 1.15, 0.0, 0.8, 0.06, (xf, yc, zb + 1.6), (xf + 0.1, yc, zb + 1.6))
    # the tower over the entrance: 4.6 m square, one storey over the eaves, pyramid roof and a flagpole
    tx0, tx1, ty0, ty1 = X0 - 0.4, X0 + 4.2, -2.3, 2.3
    zt0, zt1 = F0 + floors * FH, F0 + (floors + 1) * FH + 0.6
    P.wall(b, "clapboard", "x", tx0, -1, ty0, ty1, F0 + FH, zt1, [(-0.7, 0.7, F0 + FH + 0.9, F0 + FH + 2.6), (-0.7, 0.7, F0 + 2 * FH + 0.9, F0 + 2 * FH + 2.5), (-1.3, 1.3, zt0 + 1.0, zt0 + 2.8)], t=0.2)
    for lo, hi, zl, zh in [(-0.7, 0.7, F0 + FH + 0.9, F0 + FH + 2.6), (-0.7, 0.7, F0 + 2 * FH + 0.9, F0 + 2 * FH + 2.5), (-1.3, 1.3, zt0 + 1.0, zt0 + 2.8)]:
        P.sash_window(b, "x", tx0, -1, lo, hi, zl, zh, t=0.2, cols=2, rows=3)
    for y, out in ((ty0, -1), (ty1, 1)):
        P.wall(b, "clapboard", "y", y, out, tx0, tx1, zt0, zt1, [(tx0 + 1.2, tx1 - 1.2, zt0 + 1.0, zt0 + 2.8)], t=0.2)
        P.sash_window(b, "y", y, out, tx0 + 1.2, tx1 - 1.2, zt0 + 1.0, zt0 + 2.8, t=0.2, cols=2, rows=3)
    P.wall(b, "clapboard", "x", tx1, 1, ty0, ty1, zt0, zt1, (), t=0.2)
    for x in (tx0, tx1):
        for y in (ty0, ty1):
            b.box("trim", x - 0.12, x + 0.12, y - 0.12, y + 0.12, F0 + FH if x == tx0 else zt0, zt1)
    cx, cy = (tx0 + tx1) / 2, 0.0; h = 3.6; hw = 2.6
    for (ax, ay), (bx, by) in (((-hw, -hw), (hw, -hw)), ((hw, -hw), (hw, hw)), ((hw, hw), (-hw, hw)), ((-hw, hw), (-hw, -hw))):
        b.poly("roof", [(cx + ax, cy + ay, zt1), (cx + bx, cy + by, zt1), (cx, cy, zt1 + h)])
    b.cylinder("iron", cx, cy, zt1 + h - 0.3, zt1 + h + 4.0, 0.05, seg=6)                        # flagpole
    b.box("canvas", cx + 0.05, cx + 0.07, cy, cy + 1.6, zt1 + h + 2.9, zt1 + h + 3.9)              # flag
    veranda(b)
    # service wing out the back: 10 x 12 m, two storeys, a shed-roofed loading dock along its end
    wx0, wx1, wy0, wy1 = X1, X1 + 12.0, -5.0, 5.0
    storey_walls(b, wx0 + 0.2, wx1, wy0, wy1, F0, 2, back_door=(-1.6, 1.6), n_long=4, n_short=4)
    Ew = F0 + 2 * FH
    P.roof_slabs(b, "roof", 5.5, 0.0, 3.2, 0.08, (wx0, 0.0, Ew), (wx1 + 0.5, 0.0, Ew))               # ridge along X
    P.gable_infill(b, "clapboard", 5.0, 5.5, 0.0, 3.2, 0.08, (wx1 - 0.2, 0.0, Ew), (wx1, 0.0, Ew))
    b.box("deck", wx1, wx1 + 2.5, wy0 - 1.0, wy1 + 1.0, F0 - 0.12, F0)                           # loading dock
    for y in (wy0 - 0.9, 0.0, wy1 + 0.9):
        b.box("timber", wx1 + 2.2, wx1 + 2.45, y - 0.12, y + 0.12, -0.3, F0 + 4.0)
    P.roof_shed(b, wx1, wx1 + 2.6, wy0 - 1.0, wy1 + 1.0, F0 + 4.4, F0 + 4.0, oh=0.2)   # over a car's roof (the track beside the dock)
    P.barrels(b, wx1 + 1.2, wy0 - 0.3, F0, n=3, along="y")
    # chimneys
    for y in (-10.0, 10.0):
        b.box("brick", X0 + 5.4, X0 + 6.6, y - 0.5, y + 0.5, E + rise * 0.3, E + rise + 1.4)
    b.box("brick", wx0 + 6.0, wx0 + 7.0, -0.5, 0.5, Ew + 1.0, Ew + 4.6)
    # a sign on the veranda's roof
    S.sign(b, "MOON LAKE HOTEL", (X0 - VD - 0.05, 0.0, F0 + 2 * FH - 0.1), (0, -1, 0), (0, 0, 1), 9.0, 0.95, 0.56, board="wainscot",
           ink="paint_gold", face="rye", shape="arched", spacing=1.08)
    objs = b.finish("hotel")
    print("HOTEL built")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(4, 0, 6), dist=55, azimuth=-145, elevation=18)


if __name__ == "__main__":
    main()
