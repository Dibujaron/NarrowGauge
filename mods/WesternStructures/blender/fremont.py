"""Fremont rock art and a granary for Nine Mile Canyon (U&W punchlist 52, author 2026-12-16). Nine Mile is known for
thousands of Fremont petroglyphs pecked through the dark desert varnish of its sandstone walls (broad-shouldered
horned figures, bighorn sheep, spirals, snakes, rows of dots) and for small stone granaries on its ledges.

Run: blender -b --factory-startup --python fremont.py -- --kind panel|granary [--seed 1] [--render out.png] [--fbx out.fbx]

- panel:   a varnished sandstone face, about 5 x 3.2 m, its figures pecked through to the paler rock; the face is the
           XZ plane facing -Y, with 1.5 m of rock behind it (+Y) to bury in the cliff. Origin at the face's foot,
           mid-width. The map tilts it to the cliff's slope. `--seed` picks the figures.
- granary: a dry-laid stone granary, 1.7 x 1.2 m, 1.1 m high, a small square door facing -Y, a mud-and-slab roof;
           the walls run 0.4 m below the origin to sit on a ledge. Origin on the ground at its middle.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402

FACE_Y = 0.0


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["panel", "granary"], required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def quad2(b, mat, pts, y):
    """A flat polygon in the XZ plane at depth y, visible from both sides (separate verts per side)."""
    bm = b.bm(mat)
    bm.faces.new([bm.verts.new((x, y, z)) for x, z in pts])
    bm.faces.new([bm.verts.new((x, y + 0.002, z)) for x, z in reversed(pts)])


def stroke(b, a, c, w=0.07):
    """A pecked line from a to c (x, z) on the face."""
    dx, dz = c[0] - a[0], c[1] - a[1]; L = math.hypot(dx, dz) or 1e-6
    nx, nz = -dz / L * w / 2, dx / L * w / 2
    quad2(b, "pecked", [(a[0] + nx, a[1] + nz), (c[0] + nx, c[1] + nz), (c[0] - nx, c[1] - nz), (a[0] - nx, a[1] - nz)], FACE_Y - 0.012)


def blob(b, pts):
    quad2(b, "pecked", pts, FACE_Y - 0.012)


def polyline(b, pts, w=0.07):
    for a, c in zip(pts, pts[1:]):
        stroke(b, a, c, w)


def anthropomorph(b, x, z, s, rng):
    """A broad-shouldered Fremont figure: trapezoid body, bucket head, horns or a headdress, stick limbs."""
    sh, hip, h = 0.42 * s, 0.22 * s, 0.75 * s
    blob(b, [(x - hip, z), (x + hip, z), (x + sh, z + h), (x - sh, z + h)])
    hw = 0.13 * s
    blob(b, [(x - hw, z + h + 0.04 * s), (x + hw, z + h + 0.04 * s), (x + hw * 0.9, z + h + 0.3 * s), (x - hw * 0.9, z + h + 0.3 * s)])
    for sd in (-1, 1):
        if rng.random() < 0.6:
            polyline(b, [(x + sd * hw * 0.7, z + h + 0.3 * s), (x + sd * 0.25 * s, z + h + 0.5 * s), (x + sd * 0.35 * s, z + h + 0.48 * s)], 0.05 * s)
        else:
            stroke(b, (x + sd * hw * 0.6, z + h + 0.3 * s), (x + sd * 0.12 * s, z + h + 0.55 * s), 0.05 * s)
        stroke(b, (x + sd * sh, z + h - 0.05 * s), (x + sd * (sh + 0.12 * s), z + 0.25 * s), 0.05 * s)       # arms
        stroke(b, (x + sd * hip * 0.6, z), (x + sd * hip * 0.8, z - 0.38 * s), 0.05 * s)                  # legs
    if rng.random() < 0.5:                                                                            # a necklace
        for k in range(5):
            xx = x - sh * 0.6 + k * sh * 0.3
            blob(b, [(xx - 0.02 * s, z + h - 0.15 * s), (xx + 0.02 * s, z + h - 0.15 * s), (xx + 0.02 * s, z + h - 0.11 * s), (xx - 0.02 * s, z + h - 0.11 * s)])


def sheep(b, x, z, s, d=1):
    """A bighorn: a boxy body, stick legs, a short neck, the horns curled back."""
    blob(b, [(x - 0.3 * s, z), (x + 0.3 * s, z), (x + 0.32 * s, z + 0.2 * s), (x - 0.3 * s, z + 0.22 * s)])
    for lx in (-0.25, -0.15, 0.15, 0.25):
        stroke(b, (x + lx * s, z), (x + lx * s, z - 0.25 * s), 0.035 * s)
    hx = x + d * 0.32 * s
    stroke(b, (hx, z + 0.18 * s), (hx + d * 0.1 * s, z + 0.35 * s), 0.05 * s)
    pts = [(hx + d * 0.1 * s - d * 0.12 * s * math.cos(t) + d * 0.05 * s, z + 0.4 * s + 0.12 * s * math.sin(t)) for t in [i * 0.5 for i in range(9)]]
    polyline(b, pts, 0.035 * s)


def spiral(b, x, z, r, turns=3):
    pts = [(x + r * (t / (turns * 2 * math.pi)) * math.cos(t), z + r * (t / (turns * 2 * math.pi)) * math.sin(t))
           for t in [i * 0.35 for i in range(int(turns * 2 * math.pi / 0.35) + 1)]]
    polyline(b, pts, 0.05)


def snake(b, x, z, L):
    polyline(b, [(x + L * i / 12, z + 0.12 * math.sin(i * 1.1)) for i in range(13)], 0.06)


def panel(b, rng):
    W, H, D = 5.0, 3.2, 1.5
    # the rock: an irregular outline, varnish on the face, the slab behind it in plain sandstone
    out = []
    for i in range(16):
        t = i / 16
        if t < 0.25: x, z = -W / 2 + W * t * 4, 0.0
        elif t < 0.5: x, z = W / 2, H * (t - 0.25) * 4
        elif t < 0.75: x, z = W / 2 - W * (t - 0.5) * 4, H
        else: x, z = -W / 2, H - H * (t - 0.75) * 4
        out.append((x + rng.uniform(-0.15, 0.15), max(-0.3, z + rng.uniform(-0.25, 0.2))))
    bm = b.bm("varnish")
    front = [bm.verts.new((x, FACE_Y, z)) for x, z in out]
    bm.faces.new(front)
    bm2 = b.bm("sandstone")
    back = [bm2.verts.new((x * 1.1, FACE_Y + D, z * 1.05 - 0.2)) for x, z in out]
    f2 = [bm2.verts.new((x, FACE_Y + 0.001, z)) for x, z in out]
    bm2.faces.new(list(reversed(back)))
    for i in range(len(out)):
        j = (i + 1) % len(out)
        bm2.faces.new([f2[j], f2[i], back[i], back[j]])
    # the figures: a procession of two or three, sheep, a spiral, a snake, dots
    n_fig = rng.randint(2, 3)
    for k in range(n_fig):
        anthropomorph(b, -1.75 + k * 1.05 + rng.uniform(-0.05, 0.05), 1.0 + rng.uniform(-0.1, 0.15), rng.uniform(0.8, 1.0), rng)
    for k in range(rng.randint(3, 5)):
        sheep(b, 1.0 + k * 0.42 + rng.uniform(-0.05, 0.05), 0.6 + 0.35 * (k % 2) + rng.uniform(0, 0.4), rng.uniform(0.55, 0.8), rng.choice((-1, 1)))
    if rng.random() < 0.7:
        spiral(b, rng.uniform(0.8, 1.8), 2.45, 0.35)
    if rng.random() < 0.6:
        snake(b, rng.uniform(-2.0, -0.5), 2.55, 1.2)
    for k in range(rng.randint(5, 10)):
        x = -2.0 + k * 0.12; z = 0.35
        blob(b, [(x - 0.03, z - 0.03), (x + 0.03, z - 0.03), (x + 0.03, z + 0.03), (x - 0.03, z + 0.03)])


def granary(b, rng):
    X, Y, H = 0.85, 0.6, 1.1
    door = (-0.18, 0.18, 0.25, 0.6)
    z = -0.4
    while z < H:
        h = rng.uniform(0.1, 0.16)
        for side in range(4):
            if side in (0, 2):
                y = -Y if side == 0 else Y; a0, a1 = -X, X
            else:
                xw = X if side == 1 else -X; a0, a1 = -Y, Y
            a = a0
            while a < a1 - 0.05:
                L = min(rng.uniform(0.18, 0.32), a1 - a)
                if side == 0 and door[0] < a + L / 2 < door[1] and door[2] < z + h / 2 < door[3]:
                    a += L; continue
                m = rng.choice(("sandstone", "sandstone", "waste", "slag_crust"))
                j = rng.uniform(-0.035, 0.035); hh = h * rng.uniform(0.75, 1.0)
                if side in (0, 2):
                    b.box(m, a + 0.01, a + L - 0.01, y - 0.14 + j, y + 0.14 + j, z, z + hh)
                else:
                    b.box(m, xw - 0.14 + j, xw + 0.14 + j, a + 0.01, a + L - 0.01, z, z + hh)
                a += L
        b.box("adobe", -X + 0.1, X - 0.1, -Y + 0.1, Y - 0.1, z, z + h)                       # mud mortar core
        z += h
    b.box("sandstone", door[0] - 0.08, door[1] + 0.08, -Y - 0.15, -Y + 0.15, door[3], door[3] + 0.08)   # lintel slab
    b.box("window_dark", door[0], door[1], -Y - 0.02, -Y + 0.1, door[2], door[3])
    b.box("adobe", -X - 0.15, X + 0.15, -Y - 0.15, Y + 0.15, H, H + 0.1)                   # the roof: mud over
    for i in range(5):                                                                     # poles and slabs
        b.box("timber", -X - 0.2, X + 0.2, -Y + 0.12 + i * 0.24, -Y + 0.17 + i * 0.24, H - 0.03, H + 0.02)
    for i in range(6):
        x = rng.uniform(-X + 0.2, X - 0.2); y = rng.uniform(-Y + 0.2, Y - 0.2)
        b.box("sandstone", x - 0.2, x + 0.2, y - 0.15, y + 0.15, H + 0.08, H + 0.15)


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    {"panel": panel, "granary": granary}[o.kind](b, rng)
    objs = b.finish(f"fremont-{o.kind}")
    print(f"FREMONT kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        if o.kind == "panel":
            kit.preview(o.render, target=(0, 0, 1.5), dist=8, azimuth=-10, elevation=5)
        else:
            kit.preview(o.render, target=(0, 0, 0.5), dist=4.5, azimuth=-30, elevation=15)


if __name__ == "__main__":
    main()
