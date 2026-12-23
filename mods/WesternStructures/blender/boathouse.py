"""A lake boathouse for the Moon Lake resort (U&W punchlist 64; author 2026-12-16: "a proper summer resort").

Run: blender -b --factory-startup --python boathouse.py -- [--render out.png] [--fbx out.fbx]

A frame boathouse on piles, 7 x 12 m, long along Y: the shore end (-Y) on the bank with a door and a few steps, the
lake end (+Y) open over the water with a wide door hung up under the gable, a slip inside between two walkways, a
rowboat in the slip and one tied at the dock. A dock runs on from the lake end, 2 m wide and 8 m long, on the -X side.
Board-and-batten walls, a shingled gable roof with a little cupola. Floor 0.9 m over the water.
Origin at the shoreline under the middle of the shore wall, at the water's level: the house runs out over the water
along +Y (y 0..12) and the shore end stands on the bank (y -1.5..0); the piles reach 2 m below the water.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def rowboat(b, x, y, z, along=1.0):
    """A small flat-bottomed rowboat, 4.2 m long, along Y."""
    L, W = 4.2, 1.2
    b.box("deck", x - W / 2, x + W / 2, y - L / 2 + 0.4, y + L / 2 - 0.6, z, z + 0.08)               # bottom
    for sx in (-1, 1):                                                                            # sides
        b.box("trim", x + sx * W / 2 - 0.04, x + sx * W / 2 + 0.04, y - L / 2 + 0.2, y + L / 2 - 0.3, z, z + 0.45)
    b.box("trim", x - W / 2, x + W / 2, y - L / 2 + 0.15, y - L / 2 + 0.25, z, z + 0.45)          # transom
    P.strut(b, "trim", (x - W / 2, y + L / 2 - 0.3, z + 0.45), (x, y + L / 2, z + 0.5), 0.05)     # bow
    P.strut(b, "trim", (x + W / 2, y + L / 2 - 0.3, z + 0.45), (x, y + L / 2, z + 0.5), 0.05)
    for yy in (y - 0.6, y + 0.5):                                                                 # thwarts
        b.box("timber", x - W / 2, x + W / 2, yy - 0.12, yy + 0.12, z + 0.3, z + 0.36)


def main():
    o = args()
    kit.reset_scene()
    b = kit.Builder()
    x0, x1, y0, y1 = -3.5, 3.5, -1.5, 12.0
    F = 0.9                                     # floor over the water
    E = F + 3.2
    # piles: a grid under the house and the dock, from 2 m under the water to the floor
    for x in (x0 + 0.2, -0.95, 0.95, x1 - 0.2):
        for k in range(6):
            y = y0 + 0.3 + k * (y1 - y0 - 0.6) / 5
            b.cylinder("timber", x, y, -2.0, F - 0.1, 0.14, seg=8)
        b.box("timber", x - 0.15, x + 0.15, y0, y1, F - 0.3, F - 0.05)                             # stringers
    # walkways each side of the slip (the slip between x -0.95..0.95, open to the water)
    for xa, xb in ((x0, -0.95), (0.95, x1)):
        b.box("deck", xa, xb, y0, y1, F - 0.05, F + 0.05)
    b.box("deck", -0.95, 0.95, y0, 1.0, F - 0.05, F + 0.05)                                        # the shore end, floored
    # walls: shore end closed with a door, sides with small windows, lake end a big door hung up under the gable
    side_win = [(3.0, 4.2, F + 1.3, F + 2.3), (7.5, 8.7, F + 1.3, F + 2.3)]
    for x, out in ((x0, -1), (x1, 1)):
        P.wall(b, "siding", "x", x, out, y0, y1, F + 0.05, E, side_win, t=0.12)
        for lo, hi, zl, zh in side_win:
            P.sash_window(b, "x", x, out, lo, hi, zl, zh, t=0.12, cols=2, rows=2)
    P.wall(b, "siding", "y", y0, -1, x0, x1, F + 0.05, E, [(-0.6, 0.6, F + 0.05, F + 2.2)], t=0.12)
    P.board_door(b, "y", y0, -1, -0.6, 0.6, F + 0.05, F + 2.2, t=0.12)
    P.wall(b, "siding", "y", y1, 1, x0, x1, F + 0.05, E, [(-2.4, 2.4, F + 0.05, E - 0.3)], t=0.12)
    rise = 3.5 * 0.75
    for y, out in ((y0, -1), (y1, 1)):
        P.gable_wall(b, "siding", "y", y, out, x0, x1, E, rise, t=0.12)
    b.box("trim", -2.5, 2.5, y1 + 0.12, y1 + 0.2, E - 0.35, E - 0.25)                              # the door's track
    P.board_door(b, "y", y1 + 0.25, 1, -2.4, 2.4, E - 0.3 - 0.9, E - 0.3, t=0.06)                  # the door, slid up
    P.roof_gable(b, x0, x1, y0, y1, E, rise, oh=0.45)
    # cupola on the ridge
    cz = E + rise
    b.box("siding", -0.55, 0.55, 5.0, 6.1, cz - 0.4, cz + 0.6)
    P.roof_gable(b, -0.55, 0.55, 5.0, 6.1, cz + 0.6, 0.45, oh=0.15, gable="siding")
    # steps up from the bank to the shore door
    for k in range(3):
        b.box("timber", -0.8, 0.8, y0 - 0.6 - k * 0.3, y0 - 0.3 - k * 0.3, F - 0.3 * (k + 1) - 0.05, F - 0.3 * (k + 1) + 0.05)
    # the dock: on from the lake end on the -X side
    dx0, dx1, dy0, dy1 = x0 - 0.2, x0 + 1.8, y1, y1 + 8.0
    for x in (dx0 + 0.15, dx1 - 0.15):
        for k in range(4):
            b.cylinder("timber", x, dy0 + 1.0 + k * 2.2, -2.0, F - 0.1, 0.12, seg=8)
    b.box("deck", dx0, dx1, dy0, dy1, F - 0.05, F + 0.05)
    for k in range(2):                                                                             # cleats
        b.box("iron", dx1 - 0.25, dx1 - 0.1, dy0 + 2.5 + k * 3.5, dy0 + 2.9 + k * 3.5, F + 0.05, F + 0.15)
    # boats: one in the slip, one at the dock (on the water, z 0)
    rowboat(b, 0.0, 6.0, 0.02)
    rowboat(b, dx1 + 0.9, dy0 + 4.5, 0.02)
    objs = b.finish("boathouse")
    print("BOATHOUSE")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, 6, 2), dist=24, azimuth=-130, elevation=22)


if __name__ == "__main__":
    main()
