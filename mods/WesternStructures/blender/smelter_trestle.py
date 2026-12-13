"""Mount Royal smelter: the charge-car bridges from the ore bins to the furnace feed floor, and the covered conveyor
gallery from the track hopper up to the bins.

Run: blender -b --factory-startup --python smelter_trestle.py -- --kind bridge|gallery --length L [--rise R]
     [--render out.png] [--fbx out.fbx]

Both are timber decks on vertical bents every ~6 m whose legs run --sink below the deck's low end, so the
ground can take any shape under them. Origin on the centreline at the deck's level at the low (start) end;
the deck runs --length along Y (Unity -Z), rising --rise to the far end.
bridge:  4 m deck with a 2 ft charge-car track and rails, level by default.
gallery: a 3.2 m wide, 3 m high covered conveyor house of corrugated iron on the deck, small windows; closed at
         the low end, which is set into the ground (the belt comes up from a tunnel).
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
    p.add_argument("--kind", default="bridge", choices=["bridge", "gallery"])
    p.add_argument("--length", type=float, default=15.0)
    p.add_argument("--rise", type=float, default=0.0)
    p.add_argument("--sink", type=float, default=12.0)
    p.add_argument("--end-shear", type=float, default=0.0,
                   help="cut the far end on a slant: its face moves dy = shear * x along the run (to meet a wall at an angle)")
    p.add_argument("--start-shear", type=float, default=0.0,
                   help="cut the low end on a slant too (dy = shear * x), to butt it against a wall")
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def strut(b, mat, a, c, s=0.09):
    b.prism(mat, [(-s, -s), (s, -s), (s, s), (-s, s)], a, c)


def build(o):
    b = kit.Builder()
    L, R = o.length, o.rise
    z = lambda y: R * y / L                      # deck height along the run
    gallery = o.kind == "gallery"
    hw = 1.9 if gallery else 2.0
    foot = -o.sink
    # deck: a sloped plank slab
    prof = [(-hw, -0.3), (hw, -0.3), (hw, 0.0), (-hw, 0.0)]
    b.prism("deck", prof, (0, 0, 0), (0, L, R))
    for s in (-1, 1):                             # stringers
        b.prism("timber", [(s * hw - 0.15, -0.9), (s * hw + 0.05, -0.9), (s * hw + 0.05, -0.3), (s * hw - 0.15, -0.3)],
                (0, 0, 0), (0, L, R))
    nb = max(1, int(math.ceil(L / 6.0)))
    y_first = abs(o.start_shear) * (hw + 0.4) + 0.3 if o.start_shear else 0.0   # no bent where a slanted end leaves the deck short
    for i in range(nb + 1):
        y = min(L - 0.25, max(0.25, i * L / nb))
        if y < y_first:
            continue
        zt = z(y) - 0.9
        b.box("timber", -hw - 0.4, hw + 0.4, y - 0.18, y + 0.18, zt - 0.3, zt)     # cap
        for s in (-1, 1):
            x = s * (hw + 0.1)
            b.box("timber", x - 0.17, x + 0.17, y - 0.17, y + 0.17, foot, zt - 0.3)
        # X-bracing in the bent, repeated down the legs
        zz = zt - 0.3
        while zz - 3.0 > foot:
            strut(b, "timber", (-hw - 0.1, y + 0.2, zz), (hw + 0.1, y + 0.2, zz - 3.0))
            strut(b, "timber", (hw + 0.1, y - 0.2, zz), (-hw - 0.1, y - 0.2, zz - 3.0))
            zz -= 3.0
    if gallery:
        H, gw = 3.0, 1.6
        for s in (-1, 1):
            b.prism("rust_iron", [(s * gw - 0.04, 0.0), (s * gw + 0.04, 0.0), (s * gw + 0.04, H), (s * gw - 0.04, H)],
                    (0, 0, 0), (0, L, R))
        tan = math.tan(math.radians(22))
        for s in (-1, 1):
            x0 = s * (gw + 0.35)
            prof = [(x0, H - 0.35 * tan), (0, H + gw * tan + 0.02), (0, H + gw * tan + 0.12), (x0, H - 0.35 * tan + 0.1)]
            if s > 0:
                prof = prof[::-1]
            b.prism("roof", prof, (0, -0.3, -0.3 * R / L), (0, L + 0.3, R + 0.3 * R / L))
        # the low end is closed: it rises out of the ground there (the belt comes up from the track hopper's pits)
        b.box("rust_iron", -gw - 0.04, gw + 0.04, -0.04, 0.04, -0.3, H)
        b.prism("rust_iron", [(-gw - 0.04, H), (gw + 0.04, H), (0, H + gw * tan)], (0, -0.04, 0), (0, 0.04, 0))
        nw = max(1, int(L / 6))
        for i in range(nw):
            y = (i + 0.5) * L / nw
            for s in (-1, 1):
                x0, x1 = sorted((s * (gw + 0.04), s * (gw + 0.07)))
                b.box("window_dark", x0, x1, y - 0.45, y + 0.45, z(y) + 1.5, z(y) + 2.3)
    else:
        for x in (-0.305, 0.305):                 # 2 ft gauge charge-car track
            b.prism("iron", [(x - 0.035, 0.0), (x + 0.035, 0.0), (x + 0.035, 0.12), (x - 0.035, 0.12)], (0, 0, 0), (0, L, R))
        for s in (-1, 1):
            x = s * (hw - 0.08)
            b.prism("timber", [(x - 0.06, 1.0), (x + 0.06, 1.0), (x + 0.06, 1.12), (x - 0.06, 1.12)], (0, 0, 0), (0, L, R))
            for i in range(int(L / 2) + 1):
                y = min(L - 0.06, i * 2.0)
                b.box("timber", x - 0.05, x + 0.05, y - 0.05, y + 0.05, z(y), z(y) + 1.05)
    if o.start_shear:
        for bm in b.parts.values():
            for v in bm.verts:
                if v.co.y <= 0.001:
                    dy = v.co.x * o.start_shear
                    v.co.y += dy
                    v.co.z += dy * R / L
    if o.end_shear:
        for bm in b.parts.values():
            for v in bm.verts:
                if v.co.y >= L - 0.001:
                    dy = v.co.x * o.end_shear
                    v.co.y += dy
                    v.co.z += dy * R / L
    return b.finish(f"smelter_{o.kind}")


def main():
    o = args()
    kit.reset_scene()
    objs = build(o)
    print(f"TRESTLE kind={o.kind} length={o.length:.2f} rise={o.rise:.2f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, o.length / 2, o.rise / 2), dist=max(20, o.length * 0.9), azimuth=-60, elevation=15)


main()
