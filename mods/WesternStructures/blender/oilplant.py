"""An oil company's bulk plant beside a house track (U&W Myton and Vernal oil dealers, 2026-12-15): kerosene and
lubricating oil came in by tank car to a bulk plant in every Utah town by the 1900s, gasoline by the 1910s.

Two horizontal storage tanks on concrete saddles with a catwalk and ladder, a frame oil house for barrels and cans, and
the unloading riser at the track with its drop pipe toward the car's dome. Origin on the ground at the riser, which
stands about 3.5 m from the track centre; the track runs along X; the plant goes back along +Y (Unity -Z, so the
prop's front, +z, faces the track).

Run: blender -b --factory-startup --python oilplant.py -- [--render out.png] [--fbx out.fbx]
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def circle(r, seg=16):
    return [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]


def pipe(b, a, c, r=0.07):
    b.prism("rust_iron", circle(r, 8), a, c)


def tank(b, x0, x1, y, zc, r):
    b.prism("tank", circle(r, 20), (x0, y, zc), (x1, y, zc))
    for x, d in ((x0, -1), (x1, 1)):                       # dished heads
        b.prism("tank", circle(r * 0.8, 20), (x, y, zc), (x + d * 0.25, y, zc))
    for x in (x0 + 1.2, x1 - 1.2):                          # concrete saddles
        b.box("concrete", x - 0.4, x + 0.4, y - r * 0.85, y + r * 0.85, -0.6, zc - r * 0.55)
    b.cylinder("tank", (x0 + x1) / 2, y, zc + r - 0.1, zc + r + 0.35, 0.35, seg=10)   # manway dome


def build(b):
    R, zc = 1.4, 2.4
    ys = (6.0, 9.8)
    for y in ys:
        tank(b, -4.5, 4.5, y, zc, R)
    # catwalk across the tank tops and a ladder down at the track end
    zw = zc + R + 0.4
    b.box("deck", -0.6, 0.6, ys[0] - 0.3, ys[1] + 0.3, zw - 0.06, zw)
    for y in (ys[0] - 0.3, ys[1] + 0.3):
        for x in (-0.6, 0.6):
            b.box("iron", x - 0.03, x + 0.03, y - 0.03, y + 0.03, zw, zw + 1.0)
    for x in (-0.6, 0.6):
        b.prism("iron", [(-0.02, -0.02), (0.02, -0.02), (0.02, 0.02), (-0.02, 0.02)], (x, ys[0] - 0.3, zw + 1.0), (x, ys[1] + 0.3, zw + 1.0))
    for x in (-0.25, 0.25):                                 # ladder rails
        b.box("iron", x - 0.025, x + 0.025, ys[0] - 1.7, ys[0] - 1.65, -0.3, zw)
    for k in range(int(zw // 0.35)):
        b.box("iron", -0.25, 0.25, ys[0] - 1.7, ys[0] - 1.66, k * 0.35 + 0.2, k * 0.35 + 0.23)
    b.box("iron", -0.3, 0.3, ys[0] - 1.7, ys[0] - 0.3, zw - 0.06, zw)
    # the unloading riser at the track and its pipe back to the tanks
    b.box("concrete", -0.5, 0.5, -0.5, 0.5, -0.4, 0.15)
    pipe(b, (0, 0, 0.15), (0, 0, 1.3), 0.09)
    pipe(b, (0, 0, 1.3), (0, -1.6, 1.0), 0.06)              # drop pipe toward the car (swung back)
    b.cylinder("iron", 0.0, 0.0, 0.9, 0.95, 0.22, seg=10)  # valve wheel
    pipe(b, (0, 0, 0.3), (0, ys[0] - R - 0.2, 0.3), 0.08)
    for y in ys:
        pipe(b, (0, ys[0] - R - 0.2, 0.3), (5.2, ys[0] - R - 0.2, 0.3), 0.08) if y == ys[0] else None
        pipe(b, (5.2, y, 0.3), (5.2, y, zc - R + 0.2), 0.07)
        pipe(b, (5.2, y, zc - R + 0.2), (4.6, y, zc - R + 0.2), 0.07)
    pipe(b, (5.2, ys[0] - R - 0.2, 0.3), (5.2, ys[1], 0.3), 0.08)
    # the oil house: frame warehouse with a loading door and a platform for barrels
    x0, x1, y0, y1 = -11.0, -5.5, 3.5, 9.0
    b.box("concrete", x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, -0.8, 0.9)
    b.box("siding", x0, x1, y0, y1, 0.9, 4.0)
    xc = (x0 + x1) / 2
    P.roof_slabs(b, "roof", 3.3, 0.06, 1.5, 0.06, (xc, y0 - 0.4, 4.0), (xc, y1 + 0.4, 4.0))
    for ya, yb in ((y0, y0 + 0.12), (y1 - 0.12, y1)):
        P.gable_infill(b, "siding", (x1 - x0) / 2, 3.3, 0.06, 1.5, 0.06, (xc, ya, 4.0), (xc, yb, 4.0))
    b.box("door", x1 - 0.02, x1 + 0.05, 5.0, 6.8, 0.9, 3.1)
    b.box("deck", x1, x1 + 2.0, y0, y1, 0.75, 0.9)
    for i in range(6):                                       # barrels on the platform
        b.cylinder("barrel", x1 + 0.5 + (i % 2) * 0.8, y0 + 0.6 + (i // 2) * 1.6, 0.9, 1.75, 0.3, seg=10)


def main():
    o = args()
    kit.reset_scene()
    b = kit.Builder()
    build(b)
    objs = b.finish("oilplant")
    print("OILPLANT built")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(-2, 6, 2), dist=26, azimuth=-130, elevation=25)


if __name__ == "__main__":
    main()
