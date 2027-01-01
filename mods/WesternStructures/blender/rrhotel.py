"""A railroad hotel and eating house beside the depot (U&W Myton, where changing passengers stay the night and through
trains stop for a meal; a second one at Wellington for looks). Author, 2026-12-21: "Harvey House vibes".

Run: blender -b --factory-startup --python rrhotel.py -- [--render out.png] [--view a|b|c] [--fbx out.fbx]

A company-built brick hotel of the 1900s, the kind a western railroad put up beside its depot: two storeys, 24 x 11 m,
under a hipped shingle roof with three chimneys. The ground floor is the lunch room (a counter for the meal stop) at
one end and the dining room at the other, either side of the hotel lobby, all facing the platform under a long
one-storey veranda with a HOTEL sign on its roof; the rooms are upstairs. Tall ground-floor windows under segmental
brick arches, a stone belt course and sills, a corbelled cornice. A one-storey brick kitchen wing at one end, set back
from the front, with the range chimney and a back door; a door and stoop on the street side of the lobby.

Frame (Blender): the front wall's outer face at x = 0, the veranda out to x = -3.0 and its steps to -3.7, the back wall
at x = 11; the main block y -12..12, the kitchen wing y 12..19 (x 2..11). Origin on the ground under the middle of the
front wall; the floor 0.45 m up. The FBX export mirrors X, so in game the front faces local +X and the wing is toward
local -Z. Walls and the plinth reach 0.5 m below the origin to sit on uneven ground.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402
import signs as S  # noqa: E402

F0 = 0.45           # ground floor over the ground
G = 4.0             # ground storey (the dining room's high ceiling)
UP = 3.3            # upper storey
F1 = F0 + G         # upper floor
E = F1 + UP         # eaves
D = 11.0            # main block depth (x 0..D)
L2 = 12.0           # main block half length (y -L2..L2)
T = 0.3             # brick wall thickness
SB = -0.5           # walls' foot, buried
VD = 3.0            # veranda depth
PITCH = 0.6
WY0, WY1, WX0 = L2, 19.0, 2.0     # kitchen wing: y L2..WY1, x WX0..D
EW = F0 + 3.6                     # its eaves


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--view", default="a")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def win(b, plane, coord, out, lo, hi, zl, zh, arch=False, cols=2, rows=2):
    """A sash window in an opening already cut, a stone sill, and a segmental brick arch or a stone lintel."""
    P.sash_window(b, plane, coord, out, lo, hi, zl, zh, t=T, cols=cols, rows=rows, frame="sash", sill="stone")
    if arch:
        P.arch_ring(b, "brick", plane, coord, out, (lo + hi) / 2, zh, hi - lo + 0.1, 0.28, band=0.24, n1=0.05)
    else:
        P.put(b, "stone", plane, coord, out, lo - 0.12, hi + 0.12, 0.0, 0.05, zh, zh + 0.22)


def door(b, plane, coord, out, lo, hi, zl, zh, transom=0.5):
    """A panelled door (or pair) with a glazed transom over it and a stone lintel."""
    zt = zh - transom
    P.put(b, "door", plane, coord, out, lo, hi, -T * 0.6, -T * 0.45, zl, zt)
    for z in (zl + 0.25, zl + 0.95):                                                     # lower panels' rails
        P.put(b, "door", plane, coord, out, lo + 0.06, hi - 0.06, -T * 0.45, -T * 0.4, z, z + 0.06)
    if hi - lo > 1.3:                                                                   # a pair: the meeting stiles
        m = (lo + hi) / 2
        P.put(b, "door", plane, coord, out, m - 0.03, m + 0.03, -T * 0.45, -T * 0.38, zl, zt)
        lights = [(lo + 0.15, m - 0.12), (m + 0.12, hi - 0.15)]
    else:
        lights = [(lo + 0.15, hi - 0.15)]
    for a0, a1 in lights:
        P.put(b, "window_dark", plane, coord, out, a0, a1, -T * 0.46, -T * 0.43, zl + 1.2, zt - 0.2)
    P.put(b, "sash", plane, coord, out, lo, hi, -T * 0.6, -T * 0.3, zt - 0.03, zt + 0.06)  # transom bar
    P.put(b, "window_dark", plane, coord, out, lo, hi, -T * 0.55, -T * 0.5, zt + 0.06, zh)
    P.put(b, "stone", plane, coord, out, lo - 0.15, hi + 0.15, 0.0, 0.05, zh, zh + 0.25)
    P.put(b, "stone", plane, coord, out, lo - 0.1, hi + 0.1, -T * 0.6, 0.12, zl - 0.04, zl)  # threshold


def storey(b, plane, coord, out, a0, a1, z0, z1, wins=(), doors=(), arch=False, cols=2, rows=2):
    """One storey of a brick wall: openings cut, then glazed and doored. wins/doors: (lo, hi, zl, zh)."""
    P.wall(b, "brick", plane, coord, out, a0, a1, z0, z1, list(wins) + list(doors), t=T)
    for lo, hi, zl, zh in wins:
        win(b, plane, coord, out, lo, hi, zl, zh, arch=arch, cols=cols, rows=rows)
    for lo, hi, zl, zh in doors:
        door(b, plane, coord, out, lo, hi, zl, zh)


def corner(b, x, y, z0, z1, w=0.55, p=0.1):
    """A brick corner pilaster at the outer corner (x, y) of a block centred inward."""
    sx = 1 if x > 5.0 else -1
    sy = 1 if y > 0 else -1
    xa, xb = sorted((x + sx * p, x - sx * (w - p)))
    ya, yb = sorted((y + sy * p, y - sy * (w - p)))
    b.box("brick", xa, xb, ya, yb, z0, z1)


def main_block(b):
    gw = lambda c, w=1.3: (c - w / 2, c + w / 2, F0 + 0.75, F0 + 3.05)                  # noqa: E731  ground windows
    uw = lambda c, w=1.0: (c - w / 2, c + w / 2, F1 + 0.8, F1 + 2.55)                   # noqa: E731  upper windows
    # front (-X): lunch room (-y end) and dining room (+y) either side of the lobby's double doors
    front_g = [gw(c) for c in (-10.4, -4.9, -2.7, 2.7, 4.9, 10.4)]
    front_d = [(-0.8, 0.8, F0, F0 + 3.15), (-8.2, -7.0, F0, F0 + 3.0), (7.0, 8.2, F0, F0 + 3.0)]
    storey(b, "x", 0.0, -1, -L2, L2, SB, F1, front_g, front_d, arch=True, rows=3)
    storey(b, "x", 0.0, -1, -L2, L2, F1, E, [uw(-10.5 + 3 * k) for k in range(8)])
    # back (+X): the street door to the lobby, kitchen-side and lobby windows
    back_g = [gw(c, 1.1) for c in (-10.4, -7.6, -4.8, 4.8, 7.6, 10.4)]
    storey(b, "x", D, 1, -L2, L2, SB, F1, back_g, [(-0.75, 0.75, F0, F0 + 3.0)], arch=True, rows=3)
    storey(b, "x", D, 1, -L2, L2, F1, E, [uw(-10.5 + 3 * k) for k in range(8)])
    # ends: the -y end has windows on both floors; the +y end a door into the kitchen wing below
    storey(b, "y", -L2, -1, 0.0, D, SB, F1, [gw(c, 1.1) for c in (2.6, 5.5, 8.4)], arch=True, rows=3)
    storey(b, "y", -L2, -1, 0.0, D, F1, E, [uw(c) for c in (2.8, 5.5, 8.2)])
    storey(b, "y", L2, 1, 0.0, WX0 + 0.01, SB, F1)                                     # wall in front of the wing
    storey(b, "y", L2, 1, WX0, D, SB, F1)                                               # the wing covers the rest
    storey(b, "y", L2, 1, 0.0, D, F1, E, [uw(c) for c in (2.8, 5.5, 8.2)])
    # stone plinth, belt course at the upper floor, corbelled brick cornice
    b.box("stone", -0.08, D + 0.08, -L2 - 0.08, L2 + 0.08, SB, F0)
    for plane, coord, out, a0, a1 in (("x", 0.0, -1, -L2, L2), ("x", D, 1, -L2, L2), ("y", -L2, -1, 0.0, D), ("y", L2, 1, 0.0, D)):
        P.put(b, "stone", plane, coord, out, a0 - 0.06, a1 + 0.06, 0.0, 0.06, F1 - 0.05, F1 + 0.2)
        P.corbel(b, "brick", plane, coord, out, a0 + 0.02, a1 - 0.02, E - 0.42, courses=3, step=0.07, h=0.1)
    # brick pilasters at the corners (they also cover where two walls' end faces would lie in one plane)
    for x, y, z0 in ((0.0, -L2, SB), (D, -L2, SB), (0.0, L2, SB), (D, L2, F1)):
        corner(b, x, y, z0, E - 0.42)
    # signs over the lunch room and dining room doors, under the veranda
    # the company's own people lettered these, years apart (author, 2026-12-30)
    S.sign(b, "LUNCH ROOM", (0.0, -7.6, F0 + 3.55), (0, -1, 0), (0, 0, 1), 2.7, 0.52, 0.3, board="paint_white", ink="paint_black",
           hand=2, shape="planks", crowd=0.8, tilt=-0.8)
    S.sign(b, "DINING ROOM", (0.0, 7.6, F0 + 3.55), (0, -1, 0), (0, 0, 1), 3.2, 0.46, 0.27, board="ff_green", ink="sash", hand=3)


def hip_roof(b):
    """A hipped roof over the main block: a closed solid (soffit at the eave line), fascia outside its edge, a ridge
    cap and hip rolls."""
    oh = 0.5
    x0, x1, y0, y1 = -oh, D + oh, -L2 - oh, L2 + oh
    zb = E - oh * PITCH
    hx = (x1 - x0) / 2
    zr = zb + hx * PITCH
    xc = (x0 + x1) / 2
    yr0, yr1 = y0 + hx, y1 - hx
    bm = b.bm("shingle")
    c = [bm.verts.new(v) for v in ((x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb))]
    r0, r1 = bm.verts.new((xc, yr0, zr)), bm.verts.new((xc, yr1, zr))
    bm.faces.new([c[3], c[2], c[1], c[0]])          # soffit
    bm.faces.new([c[0], c[1], r0])                  # -y hip
    bm.faces.new([c[1], c[2], r1, r0])              # back slope
    bm.faces.new([c[2], c[3], r1])                  # +y hip
    bm.faces.new([c[3], c[0], r0, r1])              # front slope
    fz0, fz1 = zb - 0.22, zb + 0.03
    b.box("sash", x0 - 0.04, x0, y0 - 0.04, y1 + 0.04, fz0, fz1)
    b.box("sash", x1, x1 + 0.04, y0 - 0.04, y1 + 0.04, fz0, fz1)
    b.box("sash", x0, x1, y0 - 0.04, y0, fz0, fz1)
    b.box("sash", x0, x1, y1, y1 + 0.04, fz0, fz1)
    P.strut(b, "trim", (xc, yr0 - 0.1, zr + 0.03), (xc, yr1 + 0.1, zr + 0.03), 0.07)
    for (ax, ay), r in (((x0, y0), (xc, yr0)), ((x1, y0), (xc, yr0)), ((x1, y1), (xc, yr1)), ((x0, y1), (xc, yr1))):
        P.strut(b, "trim", (ax, ay, zb + 0.04), (r[0], r[1], zr + 0.04), 0.045)
    # chimneys: two on the ridge line, one at the back over the kitchen end of the lobby
    for x, y in ((xc, -4.0), (xc, 4.0), (D - 2.0, 9.0)):
        top = zr + 1.3
        b.box("brick", x - 0.5, x + 0.5, y - 0.35, y + 0.35, E - 1.0, top)
        b.box("stone", x - 0.6, x + 0.6, y - 0.45, y + 0.45, top - 0.15, top + 0.05)
        b.box("soot", x - 0.3, x + 0.3, y - 0.2, y + 0.2, top + 0.05, top + 0.07)


def veranda(b):
    x0, x1 = -VD, 0.0
    b.box("deck", x0, x1 - 0.02, -L2 - 0.2, L2 + 0.2, F0 - 0.15, F0)                    # floor
    b.box("deck", x0 - 0.35, x0, -L2, L2, SB, F0 - 0.15)                                  # step 1 (top 0.30)
    b.box("deck", x0 - 0.7, x0 - 0.35, -L2, L2, SB, F0 - 0.30)                            # step 2 (top 0.15)
    b.box("stone", x0 + 0.05, x1 - 0.05, -L2 - 0.15, L2 + 0.15, SB, F0 - 0.15)            # its stone base
    zl, zh = F1 - 0.05, F1 + 0.35                                                        # roof: low edge, at the wall
    n = 9
    posts = [-L2 + 0.05 + k * (2 * L2 - 0.1) / (n - 1) for k in range(n)]
    xp = x0 + 0.25
    for y in posts:
        b.box("sash", xp - 0.11, xp + 0.11, y - 0.11, y + 0.11, F0, zl - 0.25)           # turned posts, square here
        b.box("sash", xp - 0.15, xp + 0.15, y - 0.15, y + 0.15, F0, F0 + 0.18)           # base
        b.box("sash", xp - 0.14, xp + 0.14, y - 0.14, y + 0.14, zl - 0.45, zl - 0.37)    # cap
        for s in (-1, 1):                                                                # brackets
            if abs(y + s * 0.6) <= L2:
                P.strut(b, "sash", (xp, y + s * 0.1, zl - 0.9), (xp, y + s * 0.7, zl - 0.3), 0.04)
    b.box("sash", xp - 0.15, xp + 0.15, -L2 - 0.1, L2 + 0.1, zl - 0.37, zl - 0.12)       # plate beam
    P.roof_shed(b, x1, x0 + 0.0, -L2 - 0.1, L2 + 0.1, zh, zl, oh=0.3, mat="shingle")
    b.box("sash", x0 - 0.34, x0 - 0.3, -L2 - 0.4, L2 + 0.4, zl - 0.06 - 0.22, zl - 0.05 + 0.02)   # fascia
    # the HOTEL sign on the veranda roof's front edge, on two legs
    zs = zl + 0.75
    S.sign(b, "HOTEL", (x0 - 0.05, 0.0, zs), (0, -1, 0), (0, 0, 1), 6.4, 1.2, 0.8, board="paint_white", ink="paint_black", hand=1,
           border="box")
    for y in (-2.6, 2.6):
        b.box("timber", x0 + 0.02, x0 + 0.16, y - 0.07, y + 0.07, zl - 0.1, zs + 0.4)


def kitchen_wing(b):
    gw = lambda c: (c - 0.55, c + 0.55, F0 + 0.9, F0 + 2.6)                              # noqa: E731
    storey(b, "x", WX0, -1, WY0 - 0.01, WY1, SB, EW, [gw(c) for c in (14.6, 17.2)])
    storey(b, "x", D, 1, WY0 - 0.01, WY1, SB, EW, [gw(17.4)], [(14.2, 15.3, F0, F0 + 2.7)])
    storey(b, "y", WY1, 1, WX0, D, SB, EW, [gw(c) for c in (4.6, 8.4)])
    rise = (D - WX0) / 2 * PITCH
    P.gable_wall(b, "brick", "y", WY1, 1, WX0, D, EW, rise * (D - WX0 - 0.04) / (D - WX0), t=T)
    b.box("stone", WX0 - 0.08, D + 0.08, WY0, WY1 + 0.08, SB, F0)
    for plane, coord, out, a0, a1 in (("x", WX0, -1, WY0, WY1), ("x", D, 1, WY0, WY1), ("y", WY1, 1, WX0, D)):
        P.put(b, "stone", plane, coord, out, a0 + (0.0 if plane == "y" else 0.02), a1 + (0.06 if plane == "x" else 0.06), 0.0, 0.05,
              EW - 0.3, EW - 0.15)
    corner(b, WX0, WY1, SB, EW - 0.3)
    corner(b, D, WY1, SB, EW - 0.3)
    P.roof_gable(b, WX0, D, WY0, WY1, EW, rise, oh=0.4, mat="shingle", fascia="sash")
    xc = (WX0 + D) / 2                                                                 # the range chimney
    b.box("brick", xc + 1.4, xc + 2.4, WY1 - 2.2, WY1 - 1.4, EW - 0.5, EW + rise + 1.3)
    b.box("stone", xc + 1.3, xc + 2.5, WY1 - 2.3, WY1 - 1.3, EW + rise + 1.15, EW + rise + 1.35)
    b.box("soot", xc + 1.6, xc + 2.2, WY1 - 2.0, WY1 - 1.6, EW + rise + 1.35, EW + rise + 1.37)
    # back stoop and a hood at the kitchen door, barrels, a woodpile for the range
    b.box("deck", D, D + 1.4, 13.6, 15.9, SB, F0 - 0.02)
    P.roof_shed(b, D, D + 1.3, 13.7, 15.8, F0 + 3.05, F0 + 2.8, oh=0.15, mat="shingle")
    for y in (13.75, 15.75):
        P.strut(b, "sash", (D + 0.02, y, F0 + 2.3), (D + 1.2, y, F0 + 2.85), 0.04)
    P.barrels(b, D + 0.5, 16.6, 0.0, n=2, along="y")
    b.prism("timber", [(-0.7, -0.05), (0.7, -0.05), (0.55, 0.9), (-0.55, 0.9)], (D + 0.4, 17.9, 0.0), (D + 1.3, 17.9, 0.0))   # stove wood


def street_door(b):
    """The lobby's street door: a stone stoop and a bracketed hood."""
    b.box("stone", D, D + 1.2, -1.2, 1.2, SB, F0 - 0.02)
    b.box("stone", D + 1.2, D + 1.6, -1.2, 1.2, SB, F0 - 0.24)
    P.roof_shed(b, D, D + 1.3, -1.4, 1.4, F0 + 3.75, F0 + 3.5, oh=0.15, mat="shingle")
    for y in (-1.3, 1.3):
        P.strut(b, "sash", (D + 0.02, y, F0 + 3.0), (D + 1.2, y, F0 + 3.55), 0.05)


def main():
    o = args()
    kit.reset_scene()
    b = kit.Builder()
    main_block(b)
    hip_roof(b)
    veranda(b)
    kitchen_wing(b)
    street_door(b)
    lo = [min(v.co[i] for bm in b.parts.values() for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for bm in b.parts.values() for v in bm.verts) for i in range(3)]
    print(f"RRHOTEL blender min={[round(v, 2) for v in lo]} max={[round(v, 2) for v in hi]}")
    objs = b.finish("rrhotel")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        views = {"a": dict(target=(3, 3, 4), dist=48, azimuth=-125, elevation=14),     # front three-quarter
                 "b": dict(target=(6, 3, 4), dist=48, azimuth=60, elevation=20),       # back, the wing
                 "c": dict(target=(-1, -6, 3), dist=16, azimuth=-100, elevation=8),    # veranda close up
                 "d": dict(target=(0, -5, 3.4), dist=7.5, azimuth=-95, elevation=-12)}  # from the platform
        kit.preview(o.render, **views[o.view])


if __name__ == "__main__":
    main()
