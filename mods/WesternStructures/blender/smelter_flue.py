"""Smelter dust flue: a brick tunnel with an arched brick roof and buttresses, laid in segments up the hill to the
stack (the furnace gases dropped their dust in it on the way).

Run: blender -b --factory-startup --python smelter_flue.py -- [--length 12] [--render out.png] [--fbx out.fbx]

Origin: ground level on the centreline at one end; the segment runs along +Y (Unity -Z), Z up. Segments butt end
to end and are pitched to the ground in the map; the walls run down to --sink so a pitched segment keeps its foot
in the ground. The ends are open faces of the section, hidden where segments meet.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--length", type=float, default=12.0)
    p.add_argument("--width", type=float, default=4.2)
    p.add_argument("--wall", type=float, default=3.0)   # ground to the arch's springing
    p.add_argument("--rise", type=float, default=1.0)
    p.add_argument("--sink", type=float, default=2.0)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def build(o):
    b = kit.Builder()
    L, hw, W, R = o.length, o.width / 2, o.wall, o.rise
    # section: walls and a segmental arch (circle through the springings and the crown)
    rad = (hw * hw + R * R) / (2 * R)
    a0 = math.asin(hw / rad)
    arch = [(rad * math.sin(t), W + R - rad + rad * math.cos(t)) for t in
            (a0 - 2 * a0 * i / 10 for i in range(11))]          # +hw ... -hw over the crown
    prof = [(-hw, -o.sink), (hw, -o.sink)] + arch[:1] + arch[1:-1] + arch[-1:]
    b.prism("stack_brick", prof, (0, 0.0, 0), (0, L, 0))
    # stone coping along the springing line, both sides
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw + 0.12), s * (hw - 0.3)))
        b.box("flue_stone", x0, x1, 0.0, L, W - 0.25, W + 0.05)
    # buttresses every 3 m, stepped
    n = max(1, int(round(L / 3.0)))
    for i in range(n):
        y = (i + 0.5) * L / n
        for s in (-1, 1):
            x0, x1 = sorted((s * (hw - 0.02), s * (hw + 0.45)))
            b.box("stack_brick", x0, x1, y - 0.35, y + 0.35, -o.sink, 1.6)
            x0, x1 = sorted((s * (hw - 0.02), s * (hw + 0.25)))
            b.box("stack_brick", x0, x1, y - 0.35, y + 0.35, 1.6, W - 0.3)
    # a soot-stained cleanout door low on one side, mid-segment
    b.box("iron", hw - 0.02, hw + 0.06, L / 2 + 1.0, L / 2 + 2.0, 0.3, 1.3)
    return b.finish("smelter_flue")


def main():
    o = args()
    kit.reset_scene()
    objs = build(o)
    print(f"FLUE length={o.length:.1f} width={o.width:.1f} wall={o.wall:.1f} rise={o.rise:.1f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, o.length / 2, 2), dist=18, azimuth=-40, elevation=18)


main()
