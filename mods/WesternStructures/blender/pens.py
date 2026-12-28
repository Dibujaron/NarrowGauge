"""Plank stock pens (2026-12-28; the RTM Asset Pack's stockyards on the same footprints).

Run: blender -b --factory-startup --python pens.py -- --kind loading|shearing [--render out.png] [--fbx out.fbx]

- loading: 40 x 27 m, pens off a centre alley that runs along X, a loading chute at each end: its deck's lip is at
  x = +-20.19 on the centreline, a 3 ft car's floor high, so a stub of alley ends at the car door (U&W sets the lip
  1.7 m off the track's centre)
- shearing: 46 x 50 m of holding pens about a cross alley, with the long shearing shed along one side
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F  # noqa: E402
import kit  # noqa: E402
import parts as P  # noqa: E402


POSTS = set()


def fence(b, a, c, gates=(), h=1.65, rails=5):
    """A plank fence between two points along x or y, gates (position along it, width) standing shut in it."""
    ax = 0 if abs(c[0] - a[0]) > abs(c[1] - a[1]) else 1
    lo, hi = min(a[ax], c[ax]), max(a[ax], c[ax])
    k = a[1 - ax]

    def box(mat, p, q, n0, n1, z0, z1):
        b.box(mat, *((p, q, k + n0, k + n1) if ax == 0 else (k + n0, k + n1, p, q)), z0, z1)
    holes = sorted((g - w / 2, g + w / 2) for g, w in gates)
    for p, q in P.solid_intervals(lo, hi, holes):
        n = max(1, round((q - p) / 2.6))
        for i in range(n + 1):
            m = p + (q - p) * i / n
            at = (round(m, 1), round(k, 1)) if ax == 0 else (round(k, 1), round(m, 1))
            if at in POSTS:                                     # two fences meet here: one post
                continue
            POSTS.add(at)
            box("timber", m - 0.08, m + 0.08, -0.08, 0.08, F.SB, h + 0.12)
        for i in range(rails):
            z = 0.22 + i * (h - 0.2) / rails
            box("siding", p, q, 0.08, 0.12, z, z + 0.18)
    for p, q in holes:
        for i in range(4):
            z = 0.3 + i * (h - 0.35) / 4
            box("deck", p + 0.1, q - 0.1, -0.02, 0.03, z, z + 0.14)
        for m in (p + 0.14, (p + q) / 2, q - 0.14):
            box("deck", m - 0.05, m + 0.05, -0.06, -0.02, 0.25, h - 0.05)


def chute(b, s, x0=14.2, x1=20.19, w=1.25, top=1.12):
    """A loading chute from the alley's end up to a car's floor: cleated ramp, level lip, plank sides, bents."""
    xr = x1 - 1.3
    X = lambda u: s * u                                                              # noqa: E731
    b.prism("deck", [(-w, -0.08), (w, -0.08), (w, 0.0), (-w, 0.0)], (X(x0), 0, 0.03), (X(xr), 0, top))
    b.box("deck", min(X(xr), X(x1)), max(X(xr), X(x1)), -w, w, top - 0.08, top)
    n = 12
    for i in range(1, n):
        u = x0 + (xr - x0) * i / n
        z = 0.03 + (top - 0.03) * i / n
        b.box("timber", X(u) - 0.03, X(u) + 0.03, -w, w, z, z + 0.05)
    for sy in (-1, 1):
        for i in range(5):
            z = 0.25 + i * 0.3
            for (ua, za), (ub, zb) in (((x0, 0.0), (xr, top)), ((xr, top), (x1, top))):
                P.strut(b, "siding", (X(ua), sy * (w + 0.03), za + z), (X(ub), sy * (w + 0.03), zb + z), 0.022 if i % 2 else 0.03)
        for u, g in ((x0, 0.0), ((x0 + xr) / 2, top / 2), (xr, top), (x1 - 0.1, top)):
            b.box("timber", X(u) - 0.08, X(u) + 0.08, sy * (w + 0.12) - 0.08, sy * (w + 0.12) + 0.08, F.SB, g + 1.75)


def trough(b, x, y, length, along="x"):
    dx, dy = (length / 2, 0.3) if along == "x" else (0.3, length / 2)
    b.box("timber", x - dx, x + dx, y - dy, y + dy, 0.0, 0.5)
    b.box("window_dark", x - dx + 0.06, x + dx - 0.06, y - dy + 0.06, y + dy - 0.06, 0.5, 0.512)


def loading(b):
    X, Y, A = 14.2, 13.6, 1.35
    for s in (-1, 1):
        fence(b, (-X, s * Y), (X, s * Y), [(-9.5, 3.0), (9.5, 3.0)])
        fence(b, (-X, s * A), (X, s * A), [(-9.5, 2.6), (0.0, 2.6), (9.5, 2.6)])
        for x in (-X, -4.75, 4.75, X):
            fence(b, (x, s * A), (x, s * Y), [(s * 7.5, 2.6)] if abs(x) < X else [])
        for x in (-9.5, 0.0, 9.5):
            trough(b, x + 1.4, s * (Y - 0.6), 2.4)
        chute(b, s)
        b.box("hay", 1.0 if s > 0 else -3.4, 3.4 if s > 0 else -1.0, s * 9.0 - 0.7, s * 9.0 + 0.7, 0.0, 0.7)


def shearing(b):
    X, Y, A = 22.8, 24.6, 1.6
    xs = 13.4                                                                           # pens to here, the shed beyond
    for y in (-Y, Y):
        fence(b, (-X, y), (X, y), [(-12.0, 3.2), (4.0, 3.2)])
    fence(b, (-X, -Y), (-X, Y), [(0.0, 3.2)])
    fence(b, (X, -Y), (X, Y), [(-20.0, 3.2), (20.0, 3.2)])
    for s in (-1, 1):
        fence(b, (-X, s * A), (xs, s * A), [(-17.0, 2.6), (-5.0, 2.6), (7.0, 2.6)])
        fence(b, (-X, s * 13.0), (xs, s * 13.0), [(-11.0, 2.6), (1.0, 2.6)])
        for x in (-11.0, 1.0):
            fence(b, (x, s * A), (x, s * Y), [(s * 7.0, 2.6), (s * 19.0, 2.6)])
        fence(b, (xs, s * A), (xs, s * Y), [(s * 6.0, 2.6), (s * 18.0, 2.6)])
        for x in (-17.0, -5.0, 7.0):
            trough(b, x, s * 12.2, 3.0)
    x0, x1, y0, y1, e = 15.6, 20.8, -14.0, 14.0, 2.7
    doors = [("D", y0 + 1.2 + k * 5.4, y0 + 3.4 + k * 5.4, 0.05, 2.2) for k in range(5)]
    F.shell(b, x0, x1, y0, y1, e, "siding", "timber",
            {"x-": doors, "x+": [("w", y0 + 2.0 + k * 5.4, y0 + 3.2 + k * 5.4, 1.1, 2.0) for k in range(5)], "y-": [("D", 17.0, 19.4, 0.05, 2.3)],
             "y+": [("D", 17.0, 19.4, 0.05, 2.3)]}, t=0.14)
    F.gable(b, x0, x1, y0, y1, e, 1.5, "y", "roof", "timber", "siding", oh=0.35)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kind", required=True, choices=["loading", "shearing"])
    o = F.arguments(p)
    kit.reset_scene()
    b = kit.Builder()
    globals()[o.kind](b)
    F.run(f"pens-{o.kind}", b, o, target=(0, 0, 0.5), dist=52 if o.kind == "loading" else 74)


if __name__ == "__main__":
    main()
