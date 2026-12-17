"""Telegraph line props for the U&W (punchlist 53, author 2026-12-16): the 1886 Army line and the railroad's own
wires beside the main, a pole every ~40 m.

Run: blender -b --factory-startup --python telegraph.py -- --kind pole|wire [--render out.png] [--fbx out.fbx]

- pole: a cedar pole, 8.2 m above the ground (0.6 m below for slopes), one crossarm across the line (along X) with
        two braces, four pins and glass insulators. Wires sit on the insulators at x -0.75, -0.3, +0.75, z 7.8.
- wire: one span of the three wires, one metre long along -Y, origin at the first pole's wire height (z 7.8 above
        that pole's ground), wires at x -0.75, -0.3, +0.75. The map scales it along the span (Unity scale z = the
        span's 3D length) and pitches it to the next pole; the sag (0.35 m at mid-span, a catenary's parabola) is in
        height, so it doesn't scale with the span.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402

WIRE_X = (-0.75, -0.3, 0.75)
WIRE_Z = 7.8
SAG = 0.35


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["pole", "wire"], required=True)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def pole(b):
    P.frustum(b, "pole", 0.0, 0.0, -0.6, 8.2, 0.14, 0.10, seg=10)
    P.cone(b, "pole", 0.0, 0.0, 8.2, 8.32, 0.10, seg=10)                       # the roofed top
    za = 7.45
    b.box("crossarm", -1.0, 1.0, -0.055 - 0.1, 0.055 - 0.1, za, za + 0.1)     # the arm, bolted on the pole's face
    for s in (-1, 1):
        P.strut(b, "iron", (s * 0.55, -0.1, za), (0.0, -0.08, za - 0.6), 0.012)
    for x in (-0.75, -0.3, 0.3, 0.75):
        b.cylinder("timber", x, -0.1, za + 0.1, za + 0.22, 0.017, seg=6)
        b.cylinder("insulator", x, -0.1, za + 0.2, za + 0.31, 0.035, seg=8)
        b.cylinder("insulator", x, -0.1, za + 0.31, za + 0.35, 0.025, seg=8)
    b.box("iron", -0.06, 0.06, -0.15, -0.13, 2.2, 2.4)                         # a number plate


def wire(b):
    n = 16
    for x in WIRE_X:
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append((x, -t, -4 * SAG * t * (1 - t)))
        for a, c in zip(pts, pts[1:]):
            b.prism("wire", [(-0.008, -0.008), (0.008, -0.008), (0.008, 0.008), (-0.008, 0.008)], a, c)
        b.box("iron", x - 0.012, x + 0.012, -0.012, 0.0, -0.012, 0.012)        # the tie wire at the insulator


def main():
    o = args()
    kit.reset_scene()
    b = kit.Builder()
    {"pole": pole, "wire": wire}[o.kind](b)
    objs = b.finish(f"telegraph-{o.kind}")
    print(f"TELEGRAPH kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        if o.kind == "pole":
            kit.preview(o.render, target=(0, 0, 6.5), dist=5, azimuth=-35, elevation=12)
        else:
            kit.preview(o.render, target=(0, -0.5, 0), dist=2.5, azimuth=-60, elevation=10, ground_z=-8)


if __name__ == "__main__":
    main()
