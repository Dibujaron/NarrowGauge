"""Gauge-transfer structures for the U&W's Wellington docks (punchlist 32, author 2026-12-14: "track and industries only").

At each dock the 3 ft track and the standard-gauge track run parallel 14 m apart (U&W lore/wellington/plan.py, DOCKS).
Frame: origin at rail head midway between the two tracks at the dock's middle; the tracks run along Y (Unity -Z), the
3 ft track at x = +7 and the standard gauge at x = -7 (Unity -7 and +7: the FBX mirrors X). --grade tilts the whole
thing along the tracks (the dock tracks fall ~0.7-1%): rise per metre toward Unity +Z.

- dock:   the general transfer: a plank platform at car-floor height filling the space between the tracks, an open
          transfer shed (corrugated roof on posts) over it, freight on the floor.
- liquid: the liquid transfer: a pump house between the tracks, pipe headers along each track, and standpipes with
          swinging spouts over the cars' domes.
- coal:   the bulk transload: a track-hopper house over the standard-gauge track, an inclined conveyor gallery up
          across to a timber bin on bents over the 3 ft track, with chutes down to the cars.
- stock:  the livestock transfer: plank pens and an alley between the tracks, and loading chutes up to the car doors
          on both tracks (3 ft and standard-gauge floors differ).

Run: blender -b --factory-startup --python transload.py -- --kind dock|liquid|coal|stock --length 90 [--grade -0.009]
         [--seed 1] [--render out.png] [--fbx out.fbx]
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

NG, SG = 7.0, -7.0          # track centres (x)
NG_HALF, SG_HALF = 1.55, 1.75   # clear half-widths for cars beside a platform (3 ft, standard gauge)
NG_FLOOR, SG_FLOOR = 1.0, 1.2   # car floors over rail head


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["dock", "liquid", "coal", "stock"], required=True)
    p.add_argument("--length", type=float, default=90.0)
    p.add_argument("--grade", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def sq(s):
    return [(-s, -s), (s, -s), (s, s), (-s, s)]


def post(b, mat, x, y, z0, z1, s=0.1):
    b.box(mat, x - s, x + s, y - s, y + s, z0, z1)


def gable(b, x0, x1, y0, y1, z, rise, oh=0.4):
    cx = (x0 + x1) / 2; hw = (x1 - x0) / 2 + oh
    b.prism("roof", [(-hw, 0.0), (hw, 0.0), (hw, 0.06), (0.0, rise + 0.06), (-hw, 0.06)], (cx, y0 - oh, z), (cx, y1 + oh, z))
    b.prism("roof", [(-hw, -0.12), (hw, -0.12), (0.0, rise - 0.12)], (cx, y0 - oh + 0.05, z), (cx, y1 + oh - 0.05, z))


def platform(b, x0, x1, y0, y1, z):
    """Plank deck at z between x0..x1, fascia down to the ground (-0.9) on all sides."""
    b.box("deck", x0, x1, y0, y1, z - 0.12, z)
    for x in (x0, x1 - 0.1):
        b.box("timber", x, x + 0.1, y0, y1, -0.9, z - 0.12)
    for y in (y0, y1 - 0.1):
        b.box("timber", x0, x1, y, y + 0.1, -0.9, z - 0.12)


def dock(b, L, rng):
    x0, x1 = SG + SG_HALF, NG - NG_HALF; z = 1.1
    platform(b, x0, x1, -L / 2, L / 2, z)
    # open transfer shed over the middle: posts every 6 m on both edges, gable roof
    Ls = L - 10; y0, y1 = -Ls / 2, Ls / 2
    n = int(Ls // 6)
    for k in range(n + 1):
        y = y0 + k * Ls / n
        for x in (x0 + 0.4, x1 - 0.4):
            post(b, "timber", x, y, z, z + 4.2, 0.12)
            b.prism("timber", sq(0.06), (x, y, z + 3.4), (x, y + (0.9 if k < n else -0.9), z + 4.15))
        b.box("timber", x0 + 0.3, x1 - 0.3, y - 0.09, y + 0.09, z + 4.0, z + 4.25)
    for x in (x0 + 0.4, x1 - 0.4):
        b.box("timber", x - 0.1, x + 0.1, y0, y1, z + 4.0, z + 4.25)
    gable(b, x0 - 0.2, x1 + 0.2, y0, y1, z + 4.25, 2.0, oh=0.5)
    # freight on the floor: crates, barrels, sacks, a hand truck
    for _ in range(26):
        y = rng.uniform(y0 + 2, y1 - 2); x = rng.uniform(x0 + 1.5, x1 - 1.5)
        k = rng.random()
        if k < 0.45:
            w, d, h = rng.uniform(0.7, 1.3), rng.uniform(0.6, 1.1), rng.uniform(0.5, 1.0)
            b.box("crate", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h)
            if rng.random() < 0.4:
                b.box("crate", x - w / 3, x + w / 3, y - d / 3, y + d / 3, z + h, z + h + 0.5)
        elif k < 0.75:
            for i in range(rng.randint(1, 4)):
                b.cylinder("barrel", x + i * 0.62, y, z, z + 0.85, 0.29, seg=10)
        else:
            for i in range(rng.randint(2, 5)):
                b.prism("burlap", [(-0.3, 0.0), (0.3, 0.0), (0.33, 0.14), (0.27, 0.3), (-0.27, 0.3), (-0.33, 0.14)],
                        (x + i * 0.5, y - 0.28, z), (x + i * 0.5, y + 0.28, z))
    b.box("iron", -0.25, 0.25, 3.0, 3.1, z, z + 1.3); b.cylinder("iron", 0.0, 3.0, z + 0.15, z + 0.2, 0.2, seg=8)


def liquid(b, L, rng):
    # pump house between the tracks, at the middle
    hx0, hx1, hy0, hy1 = -2.6, 2.6, -3.5, 3.5
    b.box("concrete", hx0 - 0.3, hx1 + 0.3, hy0 - 0.3, hy1 + 0.3, -0.9, 0.3)
    b.box("siding", hx0, hx1, hy0, hy1, 0.3, 3.4)
    gable(b, hx0, hx1, hy0, hy1, 3.4, 1.4)
    b.box("door", hx1 - 0.02, hx1 + 0.05, -0.6, 0.6, 0.3, 2.4)
    b.cylinder("iron", 0.0, 2.6, 3.4, 6.8, 0.14, seg=8)          # the pump engine's stack
    # headers: a pipe along each track on low posts, 2.6 m off its centre
    for tx, s in ((NG, -1), (SG, 1)):
        px = tx + s * 2.6
        b.prism("rust_iron", [(0.12 * math.cos(2 * math.pi * k / 10), 0.12 * math.sin(2 * math.pi * k / 10)) for k in range(10)],
                (px, -L / 2 + 2, 0.7), (px, L / 2 - 2, 0.7))
        for k in range(int((L - 4) // 6) + 1):
            y = -L / 2 + 2 + k * 6
            b.box("timber", px - 0.15, px + 0.15, y - 0.15, y + 0.15, -0.6, 0.6)
        # risers with spouts over the track every 12 m
        for k in range(int((L - 8) // 12) + 1):
            y = -L / 2 + 4 + k * 12
            b.cylinder("rust_iron", px, y, 0.7, 4.6, 0.11, seg=8)
            b.prism("rust_iron", sq(0.08), (px, y, 4.5), (tx, y, 4.3))
            b.prism("rust_iron", sq(0.07), (tx, y, 4.3), (tx, y, 3.6))
            b.cylinder("iron", px, y, 1.1, 1.25, 0.3, seg=10)       # valve wheel
        # header to the pump house
        b.prism("rust_iron", sq(0.1), (px, 0.0, 0.7), (hx1 if s < 0 else hx0, 0.0, 0.7))
    # a little walkway (plank) to each riser row from the pump house
    b.box("deck", hx0 - 3.0, hx1 + 3.0, -0.6, 0.6, 0.15, 0.25)


def coal(b, L, rng):
    # track-hopper house over the standard-gauge track, toward one end
    hy = -L / 2 + 22
    x0, x1 = SG - 3.2, SG + 3.4
    b.box("concrete", x0 - 0.3, x1 + 0.3, hy - 7.3, hy + 7.3, -1.2, -0.25)       # the pit's rim
    for x in (x0, x1 - 0.15):
        b.box("siding", x, x + 0.15, hy - 7, hy + 7, -0.25, 6.0)
    for y in (hy - 7, hy + 6.85):                                                   # end walls with car-sized doors
        b.box("siding", x0, SG - 2.0, y, y + 0.15, -0.25, 6.0)
        b.box("siding", SG + 2.0, x1, y, y + 0.15, -0.25, 6.0)
        b.box("siding", SG - 2.0, SG + 2.0, y, y + 0.15, 5.0, 6.0)
    gable(b, x0, x1, hy - 7, hy + 7, 6.0, 1.8)
    # the bin over the 3 ft track, on bents
    by0, by1 = 4.0, 16.0
    bz0, bz1 = 4.9, 10.2                        # bin floor clear of 3 ft cars and engine stacks (~3.8 m)
    bx0, bx1 = NG - 3.0, NG + 3.0
    for y in (by0, (by0 + by1) / 2, by1):
        for x in (NG - 2.6, NG + 2.6):
            post(b, "timber", x, y, -0.6, bz0, 0.16)
        b.prism("timber", sq(0.07), (NG - 2.6, y, 0.4), (NG + 2.6, y, bz0 - 0.3))
        b.box("timber", bx0 - 0.2, bx1 + 0.2, y - 0.15, y + 0.15, bz0 - 0.35, bz0)
    b.box("siding", bx0, bx1, by0, by1, bz0, bz1)
    b.prism("roof", [(-3.3, 0.0), (3.3, 0.0), (3.3, 0.05), (-3.3, 0.05)], (NG, by0 - 0.3, bz1), (NG, by1 + 0.3, bz1 + 0.5))
    for y in (by0 + 3, by0 + 6, by0 + 9):                                           # chutes, raised (stowed) clear of the cars
        b.prism("rust_iron", [(-0.45, 0.0), (0.45, 0.0), (0.45, 0.06), (-0.45, 0.06)], (NG, y, bz0), (NG - 1.2, y + 0.3, bz0 - 0.6))
        b.box("iron", NG - 0.06, NG + 0.06, y - 0.06, y + 0.06, bz0 - 0.5, bz0)
    # conveyor gallery from the hopper house (low end) up across the tracks to the bin's top
    a = (SG + 1.5, hy + 6.0, 4.2); c = (NG - 2.0, by0 + 6.0, bz1 + 0.2)
    import mathutils
    A, C = mathutils.Vector(a), mathutils.Vector(c); d = (C - A); Lg = d.length; dn = d.normalized()
    side = dn.cross(mathutils.Vector((0, 0, 1))).normalized()
    up = side.cross(dn).normalized()
    for sgn in (-1, 1):
        for zz in (0.0, 2.2):
            p0 = A + side * sgn * 1.1 + up * zz; p1 = C + side * sgn * 1.1 + up * zz
            b.prism("timber", sq(0.08), tuple(p0), tuple(p1))
    b.prism("siding", [(-1.15, 0.0), (1.15, 0.0), (1.15, 2.2), (-1.15, 2.2)], a, c)
    b.prism("roof", [(-1.4, 2.2), (1.4, 2.2), (0.0, 2.8)], a, c)
    n = int(Lg // 9)
    for k in range(1, n):                                                           # bents under the gallery, clear of both tracks
        p = A + dn * (Lg * k / n)
        if min(abs(p.x - NG), abs(p.x - SG)) < 2.6:
            continue
        for sgn in (-1, 1):
            q = p + side * sgn * 1.0
            b.prism("timber", sq(0.12), (q.x, q.y, -0.6), (q.x, q.y, q.z))


def pen_fence(b, x0, y0, x1, y1, h=1.6):
    L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L // 2.4))
    for k in range(n + 1):
        f = k / n; x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        b.box("timber", x - 0.07, x + 0.07, y - 0.07, y + 0.07, -0.6, h)
    for zz in (0.4, 0.9, 1.4):
        b.prism("siding", [(-0.02, -0.1), (0.02, -0.1), (0.02, 0.1), (-0.02, 0.1)], (x0, y0, zz), (x1, y1, zz))


def chute(b, tx, s, y, floor):
    """A loading chute alongside track tx: a fenced ramp 6 m long rising along the track to the car door at y,
    floor height `floor`; its foot opens into the pens (s: the side toward the pens, -1 or +1 in x)."""
    w = 0.9
    xe = tx + s * (1.65 if abs(tx - NG) < 0.1 else 1.85)      # the chute's car-side edge
    xc = xe + s * w                                               # its centre line
    ys, ye = y - 6.0, y
    b.prism("deck", [(-w, -0.08), (w, -0.08), (w, 0.0), (-w, 0.0)], (xc, ys, 0.05), (xc, ye, floor))
    b.box("deck", min(xe, xc + s * w), max(xe, xc + s * w), ye, ye + 1.6, floor - 0.08, floor)   # landing at the door
    for xf in (xc - w, xc + w):
        for k in range(4):
            f = k / 3; yy = ys + (ye - ys) * f; z = 0.05 + (floor - 0.05) * f
            b.box("timber", xf - 0.07, xf + 0.07, yy - 0.07, yy + 0.07, -0.6, z + 1.6)
        for dz in (0.5, 1.0, 1.5):
            b.prism("siding", [(-0.1, -0.02), (0.1, -0.02), (0.1, 0.02), (-0.1, 0.02)], (xf, ys, 0.05 + dz), (xf, ye, floor + dz))
    for yy in (ye, ye + 1.5):                                     # posts under the landing
        for xf in (xc - w + 0.1, xc + w - 0.1):
            b.box("timber", xf - 0.08, xf + 0.08, yy - 0.08, yy + 0.08, -0.6, floor)


def stock(b, L, rng):
    # a row of pens between the tracks, the chutes along both tracks' sides
    xa, xb = -3.2, 3.2                                   # inside the chutes, which run along each track's side
    Lp = L - 12
    y0, y1 = -Lp / 2, Lp / 2
    pen_fence(b, xa, y0, xa, y1); pen_fence(b, xb, y0, xb, y1)
    pen_fence(b, xa, y0, xb, y0); pen_fence(b, xa, y1, xb, y1)
    n = int(Lp // 12)
    for k in range(1, n):
        y = y0 + k * Lp / n
        pen_fence(b, xa, y, xb, y)
    # water troughs in a few pens
    for k in range(n):
        y = y0 + (k + 0.5) * Lp / n
        if k % 2 == 0:
            b.box("timber", xa + 0.3, xa + 0.9, y - 1.5, y + 1.5, -0.2, 0.55)
    # chutes: two to each track, from the pens' sides
    for y in (-Lp / 4, Lp / 4):
        chute(b, NG, -1, y, NG_FLOOR)
        chute(b, SG, 1, y, SG_FLOOR)
    # the bedding of the pens: trampled straw-dirt
    b.box("straw", xa, xb, y0, y1, -0.55, 0.02)


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    {"dock": dock, "liquid": liquid, "coal": coal, "stock": stock}[o.kind](b, o.length, rng)
    # the dock tracks' grade: rise o.grade per metre toward Unity +Z, i.e. Blender -Y
    if o.grade:
        for bm in b.parts.values():
            for v in bm.verts:
                v.co.z += -o.grade * v.co.y
    objs = b.finish(f"transload-{o.kind}")
    print(f"TRANSLOAD kind={o.kind} length={o.length}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, 0, 2), dist=max(30, o.length * 0.7), azimuth=-50, elevation=28)


if __name__ == "__main__":
    main()
