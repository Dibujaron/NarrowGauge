"""Smelter stack: a tapered round brick stack on a square brick pedestal, corbelled cap, soot-black top.

Run: blender -b --factory-startup --python smelter_stack.py -- [--height 80] [--render out.png] [--fbx out.fbx]

The landmark of a turn-of-the-century copper smelter (Garfield, Murray, Anaconda): the furnace gases came up a
brick dust flue to a stack on the hill above the works. Origin: ground level at the stack's centre, Z up. The flue
comes in on the pedestal's +Y face (Unity -Z). The pedestal runs down to --sink below the origin for sloping ground.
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
    p.add_argument("--height", type=float, default=80.0)   # ground to the top of the cap
    p.add_argument("--base", type=float, default=7.2)      # shaft diameter above the pedestal
    p.add_argument("--top", type=float, default=4.6)       # shaft diameter under the cap
    p.add_argument("--pedestal", type=float, default=9.0)  # pedestal side
    p.add_argument("--ped-h", type=float, default=10.0)    # pedestal height
    p.add_argument("--sink", type=float, default=4.0)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def frustum(b, mat, z0, z1, r0, r1, seg=32, caps=True):
    """A closed truncated cone (ring of quads, top and bottom caps)."""
    bm = b.bm(mat)
    ang = [2 * math.pi * i / seg for i in range(seg)]
    lo = [bm.verts.new((r0 * math.cos(t), r0 * math.sin(t), z0)) for t in ang]
    hi = [bm.verts.new((r1 * math.cos(t), r1 * math.sin(t), z1)) for t in ang]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    if caps:
        bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)


def build(o):
    b = kit.Builder()
    H, P, PH = o.height, o.pedestal / 2, o.ped_h
    r0, r1 = o.base / 2, o.top / 2
    # -- pedestal: stone footing course, brick die, stone cap course; slightly battered panels as pilasters at the corners
    b.box("flue_stone", -P - 0.3, P + 0.3, -P - 0.3, P + 0.3, -o.sink, 1.2)
    b.box("stack_brick", -P, P, -P, P, 1.2, PH)
    for sx in (-1, 1):
        for sy in (-1, 1):                                       # corner pilasters, 0.15 m proud
            x0, x1 = sorted((sx * (P + 0.15), sx * (P - 1.1)))
            y0, y1 = sorted((sy * (P + 0.15), sy * (P - 1.1)))
            b.box("stack_brick", x0, x1, y0, y1, 1.2, PH)
    b.box("flue_stone", -P - 0.35, P + 0.35, -P - 0.35, P + 0.35, PH, PH + 0.6)          # cap course
    b.box("stack_brick", -P + 0.4, P - 0.4, -P + 0.4, P - 0.4, PH + 0.6, PH + 1.2)       # plinth for the shaft
    # flue inlet on +Y: a stone arch frame (the flue butts against it)
    b.box("flue_stone", -2.6, 2.6, P, P + 0.2, 1.2, 1.5)
    b.box("flue_stone", -2.6, -2.1, P, P + 0.2, 1.2, 5.6)
    b.box("flue_stone", 2.1, 2.6, P, P + 0.2, 1.2, 5.6)
    b.box("flue_stone", -2.6, 2.6, P, P + 0.2, 5.1, 5.8)
    # -- shaft: brick, tapering; the top fifth sooted
    z0, zc = PH + 1.2, H - 3.4
    zs = z0 + (zc - z0) * 0.8
    rs = r0 + (r1 - r0) * 0.8
    frustum(b, "stack_brick", z0, zs, r0, rs)
    frustum(b, "soot", zs - 0.02, zc, rs - 0.005, r1)
    # band courses every ~12 m: thin projecting rings
    n_band = int((zc - z0) / 12)
    for k in range(1, n_band + 1):
        z = z0 + k * (zc - z0) / (n_band + 1)
        r = r0 + (r1 - r0) * (z - z0) / (zc - z0)
        frustum(b, "soot" if z > zs else "stack_brick", z, z + 0.45, r + 0.12, r + 0.11)
    # -- cap: corbelled out over 1.6 m, a plain band, an iron band at the lip, and the dark throat
    frustum(b, "soot", zc - 0.01, zc + 1.6, r1 - 0.01, r1 + 0.5)
    frustum(b, "soot", zc + 1.6, H - 0.25, r1 + 0.5, r1 + 0.5)
    frustum(b, "iron", H - 0.3, H, r1 + 0.53, r1 + 0.53)
    frustum(b, "iron", H, H + 0.02, r1 - 0.25, r1 - 0.25)                               # throat: black disc at the lip
    return b.finish("smelter_stack")


def main():
    o = args()
    kit.reset_scene()
    objs = build(o)
    print(f"STACK height={o.height:.1f} base={o.base:.1f} top={o.top:.1f} pedestal={o.pedestal:.1f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, 0, o.height * 0.42), dist=o.height * 1.5, azimuth=-30, elevation=8, size=(900, 1300))


main()
