"""Farm and yard outbuildings and heaps (replacing the RTM Asset Pack's Carcross shed, maintenance shed, American barn,
coal bin, lumber stack and gravel pile, 2026-12-28; each keeps its footprint).

Run: blender -b --factory-startup --python outbuildings.py -- --kind shed --style 1 [--render out.png] [--fbx out.fbx]

- shed 1-3: 3.5 x 7.5 m. 1 board and batten, 2 a woodshed with an open bay, 3 grey clapboard under shingles
- toolhouse 1-2: 6 x 14 m. 1 closed, big doors to the front, 2 a red wagon shed with three open bays
- barn 1-2: 8 x 9.5 m, front gable toward -Z, hay door and hood. 1 red, 2 unpainted
- coalbin: 3.8 m square, open toward -Z; lumber, ties: 3 x 6 m stacks; gravel: a 6 x 7 m heap
These stand by the hundred, so they are kept to a few hundred triangles.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F  # noqa: E402
import kit  # noqa: E402
import parts as P  # noqa: E402


def shed(b, style):
    x0, x1, y0, y1, e = -1.55, 1.55, -1.75, 5.45, 2.35
    if style == 1:
        F.shell(b, x0, x1, y0, y1, e, "siding", "timber",
                {"x+": [("d", -0.6, 0.45, 0.05, 2.0), ("w", 2.6, 3.5, 1.0, 1.9)], "y-": [("d", -0.5, 0.5, 0.05, 2.0)]}, t=0.12)
        F.gable(b, x0, x1, y0, y1, e, 1.15, "y", "roof", "timber", "siding", oh=0.13)
        P.iron_stack(b, -0.7, 4.0, 2.7, 1.3, r=0.07)
    elif style == 2:
        F.shell(b, x0, x1, y0, 1.4, e, "siding", "timber", {"x+": [("d", -1.0, 0.0, 0.05, 2.0)]}, t=0.12)
        b.box("siding", x0, x0 + 0.1, 1.4, y1, F.SB, e)                     # the open bay: back, end, posts
        b.box("siding", x0 + 0.1, x1, y1 - 0.1, y1, F.SB, e)
        for y in (3.4, y1 - 0.18):
            b.box("timber", x1 - 0.14, x1, y - 0.07, y + 0.07, F.SB, e)
        b.box("timber", x1 - 0.12, x1 - 0.01, 1.4, y1, e - 0.18, e)
        F.gable(b, x0, x1, y0, y1, e, 1.05, "y", "roof", "timber", "siding", oh=0.13)
        rng = random.Random(4)
        for k in range(4):                                                  # cordwood
            b.box("bark", x0 + 0.15, x0 + 0.95 + rng.uniform(-0.05, 0.05), 1.7 + k * 0.85, 2.5 + k * 0.85, 0.0, rng.uniform(0.9, 1.6))
    else:
        F.shell(b, x0, x1, y0, y1, e, "lap_grey", "sash",
                {"x+": [("d", -0.9, 0.1, 0.05, 2.0), ("d", 3.2, 4.2, 0.05, 2.0)], "y-": [("w", -0.4, 0.4, 1.05, 1.85)]}, t=0.12)
        F.gable(b, x0, x1, y0, y1, e, 1.35, "y", "shingle", "sash", "lap_grey", oh=0.13)


def toolhouse(b, style):
    x0, x1, y0, y1 = -2.6, 2.7, -6.65, 6.85
    if style == 1:
        e = 3.3
        F.shell(b, x0, x1, y0, y1, e, "siding", "trim",
                {"x+": [("D", -4.6, -1.8, 0.05, 2.8), ("w", 0.2, 1.2, 1.2, 2.4), ("d", 2.6, 3.6, 0.05, 2.15), ("w", 4.6, 5.6, 1.2, 2.4)],
                 "x-": [("w", -3.5, -2.5, 1.2, 2.4), ("w", 2.5, 3.5, 1.2, 2.4)], "y-": [("D", -1.3, 1.4, 0.05, 2.8)]}, t=0.14)
        F.gable(b, x0, x1, y0, y1, e, 1.75, "y", "roof", "trim", "siding", oh=0.22)
        P.iron_stack(b, -1.0, 4.6, 4.2, 1.5, r=0.09)
    else:
        e, bay = 3.0, (y1 - y0) / 4
        F.shell(b, x0, x1, y0, y0 + bay, e, "barn_red", "sash", {"x+": [("D", y0 + 0.5, y0 + bay - 0.45, 0.05, 2.5)]}, t=0.14)
        b.box("barn_red", x0, x0 + 0.14, y0 + bay, y1, F.SB, e)
        b.box("barn_red", x0 + 0.14, x1, y1 - 0.14, y1, F.SB, e)
        for k in range(2, 5):
            y = min(y0 + bay * k, y1 - 0.25)
            b.box("timber", x1 - 0.2, x1, y - 0.1, y + 0.1, F.SB, e)
            if k < 4:
                P.strut(b, "timber", (x1 - 0.1, y, e - 0.9), (x1 - 0.1, y + 0.8, e - 0.12), 0.05)
            P.strut(b, "timber", (x1 - 0.1, y, e - 0.9), (x1 - 0.1, y - 0.8, e - 0.12), 0.05)
        b.box("timber", x1 - 0.18, x1 - 0.02, y0 + bay, y1, e - 0.24, e)
        F.gable(b, x0, x1, y0, y1, e, 1.6, "y", "roof", "sash", "barn_red", oh=0.22)
        P.crate(b, random.Random(2), -1.6, 5.6, 0.0, big=True)              # what collects at the back of a bay
        P.barrels(b, -1.9, 0.6, 0.0, n=3, along="y")
        b.box("hay", -2.3, -0.9, 2.4, 4.3, 0.0, 1.1)


def barn(b, style):
    x0, x1, y0, y1, e, r = -3.2, 4.1, -5.85, 3.0, 3.2, 2.55
    body, trim = ("barn_red", "sash") if style == 1 else ("siding", "timber")
    F.shell(b, x0, x1, y0, y1, e, body, trim,
            {"y-": [("D", -1.0, 1.9, 0.05, 2.75)], "y+": [("d", -0.1, 1.0, 0.05, 2.1)],
             "x+": [("w", -4.0, -3.3, 1.4, 2.0), ("w", -1.6, -0.9, 1.4, 2.0), ("w", 0.8, 1.5, 1.4, 2.0)],
             "x-": [("w", -4.0, -3.3, 1.4, 2.0), ("d", -1.4, -0.3, 0.05, 2.1), ("w", 0.8, 1.5, 1.4, 2.0)]}, t=0.14)
    F.gable(b, x0, x1, y0, y1, e, r, "y", "roof" if style == 1 else "shingle", trim, body, oh=0.28)
    cx = (x0 + x1) / 2                                                      # hay door in the gable, hood beam over it
    P.put(b, "door", "y", y0, -1, cx - 0.65, cx + 0.65, 0.0, 0.06, e + 0.15, e + 1.45)
    for a in (cx - 0.72, cx + 0.65):
        P.put(b, trim, "y", y0, -1, a, a + 0.08, 0.0, 0.08, e + 0.1, e + 1.5)
    P.put(b, trim, "y", y0, -1, cx - 0.72, cx + 0.73, 0.0, 0.08, e + 1.5, e + 1.6)
    b.box("timber", cx - 0.08, cx + 0.08, y0 - 0.33, y0 + 0.4, e + r - 0.34, e + r - 0.18)


def heap(b, mat, cx, cy, rx, ry, h, seed, seg=20, rings=5):
    """A tipped heap: the angle of repose at the foot, rounded at the top."""
    rng, bm = random.Random(seed), b.bm(mat)
    prev = None
    for i in range(rings):
        f = 1 - i / rings
        z = -0.25 if i == 0 else h * (1 - f ** 1.25)
        ring = [bm.verts.new((cx + rx * f * math.cos(a) * rng.uniform(0.92, 1.0), cy + ry * f * math.sin(a) * rng.uniform(0.92, 1.0),
                              z * rng.uniform(0.95, 1.0))) for a in (2 * math.pi * k / seg for k in range(seg))]
        if prev:
            for k in range(seg):
                j = (k + 1) % seg
                bm.faces.new([prev[k], prev[j], ring[j], ring[k]])
        else:
            bm.faces.new(list(reversed(ring)))
        prev = ring
    tip = bm.verts.new((cx, cy, h))
    for k in range(seg):
        bm.faces.new([prev[k], prev[(k + 1) % seg], tip])


def coalbin(b):
    x, y = 1.72, 1.75
    for sx in (-1, 1):                                                      # planked sides, posts outside
        b.box("siding", min(sx * (x - 0.07), sx * x), max(sx * (x - 0.07), sx * x), -y, y, F.SB, 1.9)
        for yy in (-1.6, 0.0, 1.6):
            b.box("timber", min(sx * x, sx * (x + 0.14)), max(sx * x, sx * (x + 0.14)), yy - 0.08, yy + 0.08, F.SB, 2.1)
    b.box("siding", -x + 0.07, x - 0.07, y - 0.07, y, F.SB, 1.9)
    for xx in (-0.9, 0.9):
        b.box("timber", xx - 0.08, xx + 0.08, y, y + 0.15, F.SB, 2.1)
    b.box("siding", -x + 0.07, x - 0.07, -y, -y + 0.07, F.SB, 0.55)          # the low front boards
    heap(b, "coal", 0.0, 0.45, 1.6, 1.25, 1.65, 5, seg=14, rings=4)
    b.box("coal", -x + 0.08, x - 0.08, -y + 0.08, y - 0.08, -0.2, 0.3)


def lumber(b):
    rng = random.Random(8)
    for y in (-2.3, 0.0, 2.3):
        b.box("timber", -1.4, 1.4, y - 0.12, y + 0.12, -0.3, 0.3)
    z = 0.3
    for k in range(15):                                                     # courses of planks, stickers between
        for c in range(4):
            xa = -1.38 + c * 0.69
            e0, e1 = rng.uniform(-0.12, 0.0), rng.uniform(0.0, 0.12)
            b.box("lumber", xa + 0.015, xa + 0.675, -2.9 + e0, 2.9 + e1, z, z + 0.13)
        z += 0.13
        if k < 14:
            for y in (-2.5, 0.0, 2.5):
                b.box("timber", -1.4, 1.4, y - 0.04, y + 0.04, z, z + 0.045)
        z += 0.045
    for k in range(2):                                                      # a slanted cover of old boards
        b.prism("siding", [(-0.75, 0.0), (0.75, 0.0), (0.75, 0.05), (-0.75, 0.05)], (-0.7 + 1.4 * k, -3.0, z + 0.05), (-0.7 + 1.4 * k, 3.0, z + 0.28))


def ties(b):
    """Hewn ties cribbed to season, a course lengthways and a course across (2.0 m ties, 3 ft gauge)."""
    for y in (-2.1, 0.0, 2.1):
        for s in (-1.1, 1.1):
            b.box("timber", s - 0.1, s + 0.1, y - 0.95, y + 0.95, -0.2, 0.1)
    for bay_, yc in enumerate((-2.1, 0.0, 2.1)):
        for k in range(12 - 2 * (bay_ == 2)):
            z = 0.1 + k * 0.17
            if k % 2:
                for i in range(2):
                    y = yc + (-0.75 if i == 0 else 0.75)
                    b.box("tie", -1.0, 1.0, y - 0.1, y + 0.1, z, z + 0.165)
            else:
                for i in range(7):
                    x = -0.9 + i * 0.3
                    b.box("tie", x - 0.1, x + 0.1, yc - 0.98, yc + 0.98, z, z + 0.165)


def gravel(b):
    heap(b, "gravel", 0.0, 0.3, 2.9, 3.1, 1.95, 3)
    heap(b, "waste", 0.7, -1.7, 2.1, 1.9, 1.15, 9, seg=16, rings=4)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kind", required=True, choices=["shed", "toolhouse", "barn", "coalbin", "lumber", "ties", "gravel"])
    p.add_argument("--style", type=int, default=1)
    o = F.arguments(p)
    kit.reset_scene()
    b = kit.Builder()
    if o.kind in ("shed", "toolhouse", "barn"):
        globals()[o.kind](b, o.style)
    else:
        globals()[o.kind](b)
    F.run(f"{o.kind}-{o.style}", b, o, target=(0, 0.5, 1.6), dist={"shed": 15, "toolhouse": 23, "barn": 22}.get(o.kind, 13),
          front="y-" if o.kind in ("barn", "coalbin") else "x+")


if __name__ == "__main__":
    main()
