"""Logging camp props for the U&W logging landings (lore/logging/ in the U&W mod).

Run: blender -b --factory-startup --python logcamp.py -- --kind deck|jammer [--seed 1] [--render out.png] [--fbx out.fbx]

- deck:   a cold deck of decked pine logs, 10 m long, piled in a pyramid beside the landing track, waiting for the
          loader. Origin on the ground at the middle of the pile's track-side foot; logs run along X (along the track),
          the pile goes back along +Y (away from the track), about 6.5 m deep and 2.6 m high.
- jammer: a gin-pole log loader: a guyed mast with a swinging boom over the track, and its steam donkey on a log
          sled under a plank roof. Origin on the ground at the mast's foot; the boom swings out along -Y (toward the
          track, which runs along X about 4 m off), the donkey sits behind the mast on +Y.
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
    p.add_argument("--kind", choices=["deck", "jammer"], required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def circle(r, seg=10, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * i / seg), r * math.sin(phase + 2 * math.pi * i / seg)) for i in range(seg)]


def log(b, x0, x1, y, z, r, rng):
    """A log along X, bark on the barrel, end grain on two thin caps just proud of the ends."""
    ph = rng.random()
    b.prism("bark", circle(r, 10, ph), (x0, y, z), (x1, y, z))
    for xe, d in ((x0, -1), (x1, 1)):
        b.prism("endgrain", circle(r * 0.97, 10, ph), (xe, y, z), (xe + d * 0.012, y, z))


def deck(b, rng):
    rows = [9, 8, 7, 5, 3]                           # logs per tier, bottom up
    z = 0.0; base_r = 0.36
    for t, n in enumerate(rows):
        r = base_r * (1.0 - 0.05 * t)
        w = n * 2 * r
        for i in range(n):
            rr = r * rng.uniform(0.82, 1.08)
            y = 0.3 + (6.4 - w) / 2 + r + i * 2 * r + rng.uniform(-0.05, 0.05)
            L = rng.uniform(9.2, 10.6); off = rng.uniform(-0.5, 0.5)
            log(b, -L / 2 + off, L / 2 + off, y, z + rr, rr, rng)
        z += r * 1.72                               # nested into the tier below
    # two skid logs under the pile, across it, half buried
    for x in (-3.0, 3.0):
        b.prism("bark", circle(0.22, 8), (x, 0.0, 0.08), (x, 6.8, 0.08))


def jammer(b, rng):
    H = 13.0
    # mast: a peeled pole, slight taper as two pieces; foot block
    b.prism("timber", circle(0.24, 10), (0, 0, -0.5), (0, 0, H * 0.55))
    b.prism("timber", circle(0.19, 10), (0, 0, H * 0.55), (0, 0, H))
    b.box("timber", -0.6, 0.6, -0.6, 0.6, -0.3, 0.25)
    # four guy lines to stumps (thin iron rods read as wire rope at a distance), all on the side away from the track:
    # two out along the track's line, two behind, against the boom's pull (2026-12-16, author: the guys to the -Y
    # stumps crossed the landing track and the one beyond it)
    for ang in (5, 65, 115, 175):
        a = math.radians(ang); d = 11.0
        gx, gy = d * math.cos(a), d * math.sin(a)
        b.prism("iron", circle(0.025, 4), (0, 0, H - 0.3), (gx, gy, 0.4))
        b.prism("bark", circle(0.3, 8), (gx, gy, -0.3), (gx, gy, 0.6))
    # boom: from 3 m up the mast, out over the track at a steep angle, with its topping line to the mast head
    bx, by, bz = 0.0, -7.5, 9.5
    b.prism("timber", circle(0.16, 8), (0, -0.2, 3.0), (bx, by, bz))
    b.prism("iron", circle(0.025, 4), (0, -0.2, H - 0.4), (bx, by, bz))
    # load line hanging from the boom point, with a pair of tongs
    b.prism("iron", circle(0.02, 4), (bx, by, bz), (bx, by, 3.2))
    for s in (-1, 1):
        b.prism("iron", [(0, 0), (0.05, 0), (0.05, 0.05), (0, 0.05)], (bx, by, 3.2), (bx + s * 0.35, by, 2.6))
    # the steam donkey on its sled, behind the mast
    dy = 5.0
    for s in (-1, 1):                               # sled runners: two logs, turned up at the front
        b.prism("bark", circle(0.22, 8), (s * 1.0, dy - 2.8, 0.2), (s * 1.0, dy + 2.8, 0.2))
    b.box("timber", -1.3, 1.3, dy - 2.6, dy + 2.6, 0.38, 0.55)          # deck planks
    b.prism("iron", circle(0.55, 14), (0, dy + 0.4, 0.55), (0, dy + 0.4, 2.4))   # upright boiler
    b.prism("iron", circle(0.14, 8), (0, dy + 0.4, 2.4), (0, dy + 0.4, 5.6))     # stack
    b.prism("iron", circle(0.42, 12), (-0.9, dy - 1.4, 1.2), (0.9, dy - 1.4, 1.2))  # winch drum, across the sled
    b.box("iron", -0.95, -0.75, dy - 1.9, dy - 0.9, 0.55, 1.6)                  # drum frames
    b.box("iron", 0.75, 0.95, dy - 1.9, dy - 0.9, 0.55, 1.6)
    # a plank roof on four posts over the donkey (the stack through it)
    for x in (-1.25, 1.25):
        for y in (dy - 2.4, dy + 2.4):
            b.box("timber", x - 0.08, x + 0.08, y - 0.08, y + 0.08, 0.55, 3.3)
    b.prism("deck", [(-1.6, 0.0), (1.6, 0.0), (1.6, 0.06), (-1.6, 0.06)], (0, dy - 2.7, 3.3), (0, dy + 2.7, 3.5))
    # a wood pile for the boiler
    for i in range(5):
        L = 1.2
        b.prism("bark", circle(0.12, 6), (2.0, dy - 1.5 + i * 0.26, 0.12), (2.0 + L, dy - 1.5 + i * 0.26, 0.12))


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    (deck if o.kind == "deck" else jammer)(b, rng)
    objs = b.finish(f"logging-{o.kind}")
    print(f"LOGGING kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        tgt = (0, 3.2, 1.2) if o.kind == "deck" else (0, 0, 5)
        kit.preview(o.render, target=tgt, dist=16 if o.kind == "deck" else 24, azimuth=-40, elevation=20)


if __name__ == "__main__":
    main()
