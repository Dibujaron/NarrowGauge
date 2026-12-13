"""Timber wagon-road bridge, as a county built them over creeks in the 1890s: a plank deck on stringers, pile bents
at each bank and every ~7 m between, plank bulkheads behind the end bents holding the road fill, wheel guards and a
post-and-rail along both sides.

Run: blender -b --factory-startup --python road_bridge.py -- [--length 14] [--width 6] [--sink 6]
     [--render out.png] [--fbx out.fbx]

Origin at the deck's top surface, on the centreline, mid-span: the road meets the deck at origin height at both
ends. The bridge runs --length along Y (Unity Z), symmetric about the origin; --width is the deck's full width.
Piles run --sink below the deck, so the creek bed can sit anywhere above that.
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
    p.add_argument("--length", type=float, default=14.0)
    p.add_argument("--width", type=float, default=6.0)
    p.add_argument("--sink", type=float, default=6.0)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def strut(b, mat, a, c, s=0.08):
    b.prism(mat, [(-s, -s), (s, -s), (s, s), (-s, s)], a, c)


def build(o):
    b = kit.Builder()
    L, hw, foot = o.length, o.width / 2, -o.sink
    y0, y1 = -L / 2, L / 2
    PLANK, STR_D, CAP = 0.09, 0.42, 0.3
    z_str = -PLANK                          # stringer tops
    z_cap = z_str - STR_D                   # cap tops
    # deck: cross planks, the slab split every 0.3 m with a 12 mm gap so it reads as planks from below and the side
    n = int(L / 0.3)
    for i in range(n):
        a = y0 + i * L / n
        b.box("deck", -hw, hw, a + 0.006, a + L / n - 0.006, -PLANK, 0.0)
    # two running planks laid lengthwise for the wheels, a little proud of the deck
    for x in (-1.1, 1.1):
        b.box("timber", x - 0.45, x + 0.45, y0, y1, 0.0, 0.035)
    # stringers
    ns = 7
    for i in range(ns):
        x = -hw + 0.35 + i * (2 * hw - 0.7) / (ns - 1)
        b.box("timber", x - 0.1, x + 0.1, y0, y1, z_cap, z_str - 0.002)
    # bents: one at each bank, and between them every <= 7.5 m
    nb = max(1, int(math.ceil(L / 7.5)))
    for k in range(nb + 1):
        y = y0 + 0.3 + k * (L - 0.6) / nb
        end = k in (0, nb)
        b.box("timber", -hw - 0.3, hw + 0.3, y - 0.17, y + 0.17, z_cap - CAP, z_cap)        # cap
        npile = 5
        xs = [-hw + 0.25 + j * (2 * hw - 0.5) / (npile - 1) for j in range(npile)]
        for x in xs:
            b.cylinder("timber", x, y, foot, z_cap - CAP, 0.16, seg=10)
        if end:
            # bulkhead: planks on the land side of the piles, cap down to the foot, a little wider than the deck
            s = -1 if k == 0 else 1
            yb = y + s * 0.2
            b.box("timber", -hw - 0.6, hw + 0.6, min(yb, yb + s * 0.08), max(yb, yb + s * 0.08), foot, z_cap)
            # wing planks back into the bank
            for sx in (-1, 1):
                x = sx * (hw + 0.6)
                b.box("timber", min(x, x + sx * 0.08), max(x, x + sx * 0.08), min(yb, yb + s * 2.0), max(yb, yb + s * 2.0),
                      foot, z_cap - 0.4)
        else:
            # sway bracing, repeated down the piles
            zz = z_cap - CAP
            while zz - 2.2 > foot + 0.5:
                strut(b, "timber", (xs[0], y + 0.22, zz), (xs[-1], y + 0.22, zz - 2.2))
                strut(b, "timber", (xs[-1], y - 0.22, zz), (xs[0], y - 0.22, zz - 2.2))
                zz -= 2.2
    # wheel guards along the edges, on scupper blocks
    for s in (-1, 1):
        xg = s * (hw - 0.2)
        b.box("timber", xg - 0.13, xg + 0.13, y0, y1, 0.06, 0.32)
        for i in range(int(L / 1.5) + 1):
            y = y0 + 0.2 + i * (L - 0.4) / int(L / 1.5)
            b.box("timber", xg - 0.12, xg + 0.12, y - 0.12, y + 0.12, 0.0, 0.06)
    # post-and-rail outside the guards
    for s in (-1, 1):
        xp = s * (hw - 0.02)
        npst = int(L / 2.0)
        for i in range(npst + 1):
            y = y0 + 0.1 + i * (L - 0.2) / npst
            b.box("timber", xp - 0.08, xp + 0.08, y - 0.08, y + 0.08, z_str - 0.25, 1.1)     # bolted to the outer stringer
        b.box("timber", xp - 0.07, xp + 0.07, y0, y1, 1.0, 1.14)                            # top rail
        b.box("timber", xp - 0.04 * s - 0.03, xp - 0.04 * s + 0.03, y0, y1, 0.55, 0.69)     # mid rail
    return b.finish("road_bridge")


def main():
    o = args()
    kit.reset_scene()
    objs = build(o)
    print(f"ROAD BRIDGE length={o.length:.2f} width={o.width:.2f} sink={o.sink:.2f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        for ob in objs:                      # the preview's ground plane is at z = 0: lift the piles' feet onto it
            ob.location.z += o.sink - 1.5
        kit.preview(o.render, target=(0, 0, o.sink - 2.5), dist=max(18, o.length * 1.3), azimuth=-55, elevation=12)


main()
