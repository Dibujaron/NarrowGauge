"""Parametric timber station platform segment: plank deck on a timber edge.

Run: blender -b --factory-startup --python station_platform.py -- [--length 20] [--width 15.8]
         [--render out.png] [--fbx out.fbx]

Segments butt end to end along the track. Origin: ground level at the middle
of the segment, X across (the track edges are at x = +-width/2), +Y along.
The deck top is at --height (0.3 m, the depot's floor). The edge boards run
down to -0.6 m so uneven ground doesn't show a gap.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--length", type=float, default=20.0)
    p.add_argument("--width", type=float, default=15.8)
    p.add_argument("--height", type=float, default=0.3)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def build(o):
    b = kit.Builder()
    hw, hl, H = o.width / 2, o.length / 2, o.height
    # deck: one slab of planks (the texture's boards run along Y, i.e. along the track)
    b.box("deck", -hw + 0.06, hw - 0.06, -hl, hl, H - 0.08, H)
    # edge: a heavy timber nosing along each track side, and a fascia board down to the ground
    for s in (-1, 1):
        x0, x1 = sorted((s * hw, s * (hw - 0.25)))
        b.box("timber", x0, x1, -hl, hl, H - 0.02, H + 0.035)      # nosing, proud of the deck
        f0, f1 = sorted((s * hw, s * (hw - 0.06)))
        b.box("timber", f0, f1, -hl, hl, -0.6, H - 0.02)           # fascia
    # posts under the nosing every 2.5 m, just behind the fascia (seen through gaps in rough ground)
    n = int(o.length / 2.5)
    for i in range(n + 1):
        y = -hl + 0.1 + i * (o.length - 0.2) / n
        for s in (-1, 1):
            x0, x1 = sorted((s * (hw - 0.06), s * (hw - 0.26)))
            b.box("timber", x0, x1, y - 0.1, y + 0.1, -0.6, H - 0.08)
    objs = b.finish("platform")
    return objs


def main():
    o = args()
    kit.reset_scene()
    objs = build(o)
    print(f"PLATFORM length={o.length:.2f} width={o.width:.2f} height={o.height:.2f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, 0, 0), dist=max(14, o.length * 1.1), azimuth=-50, elevation=22)


if __name__ == "__main__":
    main()
