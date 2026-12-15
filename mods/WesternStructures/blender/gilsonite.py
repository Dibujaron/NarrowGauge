"""Gilsonite mine props for the U&W's Gilsonite Draw Mine (punchlist 39, author 2026-12-14: "doesn't look like a mine").

Gilsonite (uintaite) lies in near-vertical veins a few feet wide and miles long. It was dug by hand down the vein:
small shafts with timber headframes and a hoist, the waste rock trammed out onto dumps, the black ore sacked by the
track and hauled in freight wagons. (lore/premise.md in the U&W mod, Gilsonite.)

Run: blender -b --factory-startup --python gilsonite.py -- --kind headframe|dump|wagon [--seed 1] [--render out.png] [--fbx out.fbx]

- headframe: a four-post timber headframe over a cribbed shaft collar, sheave wheel and bucket, back-braced toward
             a small plank hoist shed (+Y). Origin on the ground at the shaft's centre; about 8.5 m high.
- dump:      a waste dump trammed out from a shaft: a flat-topped mound of pale country rock, 4 m high, along -Y
             from the origin, with a plank runway on top. Its skirt runs 1.5 m below the origin so it sits into a
             slope; the back (origin) end faces the shaft. About 16 x 25 m.
- wagon:     a freight wagon loaded with sacked gilsonite, tongue along +X. Origin on the ground at its middle.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["headframe", "dump", "wagon"], required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def circle(r, seg=10, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * i / seg), r * math.sin(phase + 2 * math.pi * i / seg)) for i in range(seg)]


def sq(s):
    return [(-s, -s), (s, -s), (s, s), (-s, s)]


def strut(b, mat, a, c, s=0.1):
    b.prism(mat, sq(s), a, c)


def wheel(b, x, y, z, r, axis_y=True):
    """A spoked wagon wheel standing in the XZ plane (axle along Y)."""
    t = 0.05
    for i in range(16):                               # felloe: 16 short segments
        a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
        p0 = (x + r * math.cos(a0), y, z + r * math.sin(a0)); p1 = (x + r * math.cos(a1), y, z + r * math.sin(a1))
        b.prism("timber", sq(0.045), p0, p1)
        q0 = (x + (r + 0.03) * math.cos(a0), y, z + (r + 0.03) * math.sin(a0)); q1 = (x + (r + 0.03) * math.cos(a1), y, z + (r + 0.03) * math.sin(a1))
        b.prism("iron", [(-0.03, -0.012), (0.03, -0.012), (0.03, 0.012), (-0.03, 0.012)], q0, q1)   # tyre
    for i in range(12):                               # spokes
        a = 2 * math.pi * i / 12
        b.prism("timber", sq(0.022), (x, y, z), (x + 0.93 * r * math.cos(a), y, z + 0.93 * r * math.sin(a)))
    b.prism("timber", circle(0.12, 8), (x, y - t * 2, z), (x, y + t * 2, z))   # hub


def headframe(b, rng):
    H = 8.0
    # shaft collar: four courses of squared timber cribbing round a 1.8 m square shaft, the hole dark
    for k in range(4):
        z0 = -0.6 + k * 0.25
        for s in (-1, 1):
            b.box("timber", -1.6, 1.6, s * 1.15 - 0.15, s * 1.15 + 0.15, z0, z0 + 0.24)
            b.box("timber", s * 1.15 - 0.15, s * 1.15 + 0.15, -1.6, 1.6, z0 + 0.12, z0 + 0.36)
    b.box("window_dark", -1.0, 1.0, -1.0, 1.0, 0.0, 0.02)
    # four legs from the collar corners to a 1.4 m square cap
    feet = [(sx * 1.4, sy * 1.4) for sx in (-1, 1) for sy in (-1, 1)]
    tops = [(sx * 0.7, sy * 0.7) for sx in (-1, 1) for sy in (-1, 1)]
    for (fx, fy), (tx, ty) in zip(feet, tops):
        strut(b, "timber", (fx, fy, 0.3), (tx, ty, H), 0.13)
    # girts and X-braces on each face, two panels
    lv = [0.3, H * 0.5, H]
    def at(i, z):
        (fx, fy), (tx, ty) = feet[i], tops[i]; f = (z - 0.3) / (H - 0.3)
        return (fx + (tx - fx) * f, fy + (ty - fy) * f, z)
    faces = [(0, 1), (2, 3), (0, 2), (1, 3)]
    for i, j in faces:
        for k in range(2):
            z0, z1 = lv[k], lv[k + 1]
            strut(b, "timber", at(i, z1), at(j, z1), 0.09)
            strut(b, "timber", at(i, z0), at(j, z1), 0.06)
            strut(b, "timber", at(j, z0), at(i, z1), 0.06)
    # cap timbers and the sheave on its bearings (axle along X), over the shaft
    b.box("timber", -0.95, 0.95, -0.85, 0.85, H, H + 0.25)
    for x in (-0.35, 0.35):
        b.box("timber", x - 0.1, x + 0.1, -0.3, 0.3, H + 0.25, H + 0.7)
    sz = H + 1.25; R = 0.85
    for i in range(20):
        a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
        b.prism("iron", sq(0.05), (0, R * math.cos(a0), sz + R * math.sin(a0)), (0, R * math.cos(a1), sz + R * math.sin(a1)))
    for i in range(6):
        a = 2 * math.pi * i / 6
        b.prism("iron", sq(0.025), (0, 0, sz), (0, R * math.cos(a), sz + R * math.sin(a)))
    b.prism("iron", circle(0.06, 6), (-0.4, 0, sz), (0.4, 0, sz))
    # back braces down to the hoist side (+Y), where the rope leads
    for x in (-0.7, 0.7):
        strut(b, "timber", (x, 0.7, H - 0.2), (x * 1.6, 6.0, 0.0), 0.12)
        strut(b, "timber", (x, 0.9, H * 0.5), (x * 1.6, 4.2, 2.3), 0.07)
        b.box("timber", x * 1.6 - 0.3, x * 1.6 + 0.3, 5.7, 6.3, -0.4, 0.1)
    # rope: from the sheave's back down to the hoist drum, and down the shaft to the bucket
    b.prism("iron", circle(0.02, 4), (0, R, sz), (0, 8.0, 1.4))
    b.prism("iron", circle(0.02, 4), (0, -R, sz), (0, -R, 3.0))
    b.prism("rust_iron", circle(0.42, 10), (0, -R, 2.2), (0, -R, 3.0))        # the bucket, at the top of a wind
    b.prism("iron", sq(0.02), (-0.42, -R, 3.0), (0, -R, 3.5)); b.prism("iron", sq(0.02), (0.42, -R, 3.0), (0, -R, 3.5))
    # the hoist shed: a plank shed with a shed roof, open to the headframe, a horse-whim's-worth of winch inside
    y0, y1, x0, x1 = 7.0, 11.0, -1.8, 1.8
    b.box("siding", x0, x0 + 0.12, y0, y1, -0.5, 2.6)
    b.box("siding", x1 - 0.12, x1, y0, y1, -0.5, 2.6)
    b.box("siding", x0, x1, y1 - 0.12, y1, -0.5, 2.9)
    b.box("siding", x0, -0.8, y0, y0 + 0.12, -0.5, 2.4); b.box("siding", 0.8, x1, y0, y0 + 0.12, -0.5, 2.4)
    b.box("siding", -0.8, 0.8, y0, y0 + 0.12, 1.9, 2.4)
    b.prism("roof", [(x0 - 0.3, 0.0), (x1 + 0.3, 0.0), (x1 + 0.3, 0.05), (x0 - 0.3, 0.05)], (0, y0 - 0.4, 2.45), (0, y1 + 0.4, 2.95))
    b.prism("iron", circle(0.4, 12), (-0.9, 8.4, 1.0), (0.9, 8.4, 1.0))       # drum
    b.box("timber", -1.1, -0.9, 7.9, 8.9, -0.3, 1.2); b.box("timber", 0.9, 1.1, 7.9, 8.9, -0.3, 1.2)
    b.prism("iron", circle(0.12, 8), (1.2, 10.2, -0.2), (1.2, 10.2, 4.2))     # a small boiler's stack through the roof


def dump(b, rng):
    """Flat-topped waste dump along -Y: top 5 x 15 m at 4 m, sides at about 37 degrees, skirt to -1.5 m."""
    top, slope, xt, y0, y1 = 4.0, 0.75, 2.5, -15.0, -1.0
    step = 0.75
    def h(x, y):
        dx = max(0.0, abs(x) - xt); dy = max(0.0, y0 - y, y - y1)
        d = math.hypot(dx, dy)
        r = 0.18 * math.sin(x * 1.7 + y * 0.9) + 0.12 * math.sin(x * 0.6 - y * 2.3)
        return max(-1.5, top - d * slope + (r if d > 0.3 else 0.03 * r))
    xs = [-xt - 7.6 + i * step for i in range(int((2 * xt + 15.2) / step) + 1)]
    ys = [y0 - 7.6 + i * step for i in range(int((y1 - y0 + 15.2) / step) + 1)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            q = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            hs = [h(x, y) for x, y in q]
            if max(hs) <= -1.5 + 1e-6:
                continue
            b.poly("waste", [(x, y, z) for (x, y), z in zip(q, hs)])
    # gilsonite fines along the trammed edge (the black stuff spilled from the buckets)
    for k in range(10):
        x = rng.uniform(-1.8, 1.8); y = rng.uniform(-3.0, -0.8)
        b.box("gilsonite", x - 0.25, x + 0.25, y - 0.2, y + 0.2, top - 0.05, top + 0.04)
    # the plank runway down the middle of the top, with its car rails, and a wheelbarrow at the end
    b.box("deck", -0.5, 0.5, y0 + 0.8, 2.0, top + 0.02, top + 0.1)
    for x in (-0.28, 0.28):
        b.box("iron", x - 0.02, x + 0.02, y0 + 0.8, 2.0, top + 0.1, top + 0.16)
    yb = y0 + 1.6
    b.box("rust_iron", -0.45, 0.45, yb - 0.5, yb + 0.4, top + 0.45, top + 0.95)
    b.prism("rust_iron", circle(0.24, 10), (-0.06, yb + 0.7, top + 0.38), (0.06, yb + 0.7, top + 0.38))
    for x in (-0.35, 0.35):
        strut(b, "timber", (x, yb + 0.6, top + 0.45), (x, yb - 1.3, top + 0.8), 0.03)
        strut(b, "timber", (x, yb - 0.4, top + 0.45), (x, yb - 0.5, top + 0.1), 0.03)


def wagon(b, rng):
    """Freight wagon, 4 m bed, sacked gilsonite; tongue along +X."""
    L, W, zb = 4.0, 1.5, 1.05
    b.box("timber", -L / 2, L / 2, -W / 2, W / 2, zb, zb + 0.08)                 # bed floor
    for s in (-1, 1):
        b.box("siding", -L / 2, L / 2, s * W / 2 - 0.04, s * W / 2 + 0.04, zb, zb + 0.6)
    b.box("siding", -L / 2 - 0.04, -L / 2 + 0.04, -W / 2, W / 2, zb, zb + 0.6)
    b.box("siding", L / 2 - 0.04, L / 2 + 0.04, -W / 2, W / 2, zb, zb + 0.6)
    for x, r in ((-1.3, 0.72), (1.25, 0.55)):
        b.prism("iron", circle(0.05, 6), (x, -0.95, r), (x, 0.95, r))
        b.box("timber", x - 0.12, x + 0.12, -0.6, 0.6, r, zb)
        for s in (-1, 1):
            wheel(b, x, s * 0.92, r, r)
    b.prism("timber", sq(0.05), (1.4, 0, 0.6), (4.6, 0, 0.45))                  # tongue
    b.prism("timber", sq(0.04), (4.3, -0.5, 0.47), (4.3, 0.5, 0.47))           # neck yoke
    # sacks: two layers, rounded lumps of burlap, a few spilt black lumps
    for layer in range(2):
        for i in range(6):
            for j in range(2):
                x = -L / 2 + 0.38 + i * 0.62 + rng.uniform(-0.04, 0.04) + layer * 0.3
                if x > L / 2 - 0.3:
                    continue
                y = (j - 0.5) * 0.66 + rng.uniform(-0.03, 0.03); z = zb + 0.08 + layer * 0.3
                b.prism("burlap", [(-0.3, 0.0), (0.3, 0.0), (0.33, 0.14), (0.27, 0.3), (-0.27, 0.3), (-0.33, 0.14)],
                        (x - 0.27, y, z), (x + 0.27, y, z))


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    {"headframe": headframe, "dump": dump, "wagon": wagon}[o.kind](b, rng)
    objs = b.finish(f"gilsonite-{o.kind}")
    print(f"GILSONITE kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        cam = {"headframe": dict(target=(0, 4, 4), dist=24), "dump": dict(target=(0, -8, 2), dist=34),
               "wagon": dict(target=(0.8, 0, 1), dist=9)}[o.kind]
        kit.preview(o.render, azimuth=-40, elevation=20, **cam)


if __name__ == "__main__":
    main()
