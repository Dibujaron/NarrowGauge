"""Mount Royal smelter ore handling: the ore bins and the track-hopper house.

Run: blender -b --factory-startup --python smelter_bins.py -- --kind bins|hopper [--render out.png] [--fbx out.fbx]

bins:   a row of timber ore-bedding bins, 70 x 10 m and 9 m tall, with a conveyor house along the top. Origin at the
        charge deck's level on the bins' centreline, mid-length; the row runs along Y (Unity -Z). The gates and the
        charge-car deck are on +X (downhill): the deck is 5 m wide on bents whose legs run --sink below it, and its
        edge is where the feed-floor bridges to the furnace building start (x = 10). The bin body also runs --sink
        down, so the uphill side can sit in the bank. The conveyor house is entered from the gallery at the +Y end
        (Unity -Z), floor at z = 9; --gallery-at Y brings it in square through the uphill (-X) wall instead (Wellington).
hopper: the drive-through track-hopper house on the ore track, 20 x 9 m, open at both ends. Hoppers are shoved
        through one at a time over the pits, the empties going on out the far end onto the track's tail, then
        pulled back out together. The gallery leaves its side wall. Origin at the rail head on the track's
        centreline, mid-length.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

SQ = 0.15


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", default="bins", choices=["bins", "hopper"])
    p.add_argument("--length", type=float, default=70.0)
    p.add_argument("--sink", type=float, default=10.0)
    p.add_argument("--bridges", default="-22,0,22", help="Y of the charge-car bridges off the deck (bins)")
    p.add_argument("--gallery-at", type=float, default=None,
                   help="bins: the gallery comes in square through the conveyor house's -X (uphill) wall at this Y, "
                        "instead of at the +Y end (Wellington: from the drive-through hopper house)")
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def strut(b, mat, a, c, s=SQ):
    """A square timber from point a to point c."""
    b.prism(mat, [(-s, -s), (s, -s), (s, s), (-s, s)], a, c)


def gable_roof(b, mat, hx, eave, pitch, y0, y1, oh=0.4, tk=0.1):
    tan = math.tan(math.radians(pitch))
    ridge = eave + hx * tan
    for s in (-1, 1):
        x0, x1 = s * (hx + oh), 0.0
        prof = [(x0, eave - oh * tan), (x1, ridge + 0.02), (x1, ridge + 0.02 + tk), (x0, eave - oh * tan + tk)]
        if s > 0:
            prof = prof[::-1]
        b.prism(mat, prof, (0, y0 - oh, 0), (0, y1 + oh, 0))
    return ridge


def gables(b, mat, hx, eave, ridge, y0, y1, t=0.1):
    for ey, d in ((y0, t), (y1, -t)):
        ya, yb = sorted((ey, ey + d))
        b.prism(mat, [(-hx, eave), (hx, eave), (0, ridge)], (0, ya, 0), (0, yb, 0))


def build_bins(o):
    b = kit.Builder()
    L, hy, hx, H, sink = o.length, o.length / 2, 5.0, 9.0, o.sink
    # bin body: planked box on heavy posts, wales, sloped gates on +X
    b.box("siding", -hx, hx, -hy, hy, -sink, H)
    n = int(round(L / 3.5))
    step = L / n
    for i in range(n + 1):
        y = -hy + i * step
        y0, y1 = max(-hy - 0.2, y - 0.18), min(hy + 0.2, y + 0.18)
        for s in (-1, 1):
            x0, x1 = sorted((s * hx, s * (hx + 0.3)))
            b.box("timber", x0, x1, y0, y1, -sink, H + 0.2)
    for z in (2.8, 5.6, 8.4):
        for s in (-1, 1):
            x0, x1 = sorted((s * (hx + 0.3), s * (hx + 0.5)))
            b.box("timber", x0, x1, -hy - 0.5, hy + 0.5, z, z + 0.3)
        for ey, d in ((-hy, -1), (hy, 1)):
            y0, y1 = sorted((ey + d * 0.0, ey + d * 0.25))
            b.box("timber", -hx - 0.5, hx + 0.5, y0, y1, z, z + 0.3)
    # gates: one chute per compartment, sloping out over the charge deck
    for i in range(n):
        y = -hy + (i + 0.5) * step
        prof = [(hx, 3.0), (hx, 1.7), (hx + 1.3, 1.5), (hx + 1.3, 2.0)]
        b.prism("timber", prof, (0, y - 0.7, 0), (0, y + 0.7, 0))
        b.box("iron", hx + 1.25, hx + 1.33, y - 0.6, y + 0.6, 1.35, 2.05)
        b.box("iron", hx + 0.2, hx + 1.4, y - 0.04, y + 0.04, 2.0, 2.15)           # gate lever
    # deck over the bins, catwalk and the conveyor house along the top
    b.box("deck", -hx - 0.2, hx + 0.2, -hy - 0.2, hy + 0.2, H, H + 0.2)
    gx, gH = 2.0, 4.0                            # tall enough to take the gallery's roof under its eave
    z0 = H + 0.2
    b.box("rust_iron", -gx, gx, -hy, hy, z0, z0 + gH)
    for i in range(int(L / 7)):
        y = -hy + (i + 0.5) * L / int(L / 7)
        for s in (-1, 1):
            x0, x1 = sorted((s * gx, s * (gx + 0.03)))
            b.box("window_dark", x0, x1, y - 0.6, y + 0.6, z0 + 1.6, z0 + 2.6)
    r = gable_roof(b, "roof", gx, z0 + gH, 25, -hy, hy, oh=0.35)
    gables(b, "rust_iron", gx, z0 + gH, r - 0.02, -hy, hy)
    if o.gallery_at is None:
        b.box("window_dark", -1.4, 1.4, hy - 0.02, hy + 0.04, z0, z0 + 2.8)    # the gallery's way in (+Y end)
    else:
        ga = o.gallery_at
        b.box("window_dark", -gx - 0.04, -gx + 0.02, ga - 1.4, ga + 1.4, z0, z0 + 2.8)   # way in, -X wall
    for s in (-1, 1):                                                      # catwalk rail along the bin tops
        x = s * (hx + 0.05)
        if o.gallery_at is not None and s < 0:                             # broken where the gallery comes over
            for y0, y1 in ((-hy, o.gallery_at - 2.4), (o.gallery_at + 2.4, hy)):
                b.box("timber", x - 0.06, x + 0.06, y0, y1, H + 1.05, H + 1.15)
        else:
            b.box("timber", x - 0.06, x + 0.06, -hy, hy, H + 1.05, H + 1.15)
        gap = (o.gallery_at - 2.4, o.gallery_at + 2.4) if (o.gallery_at is not None and s < 0) else None
        for i in range(n + 1):
            y = -hy + i * step
            if gap and gap[0] < y < gap[1]:
                continue
            b.box("timber", x - 0.06, x + 0.06, y - 0.06, y + 0.06, H + 0.2, H + 1.1)
    # charge deck on +X: planks on bents, a 2 ft charge-car track, a rail along the edge
    dx0, dx1 = hx + 0.3, hx + 5.3
    bridges = [float(v) for v in o.bridges.split(",")] if o.bridges else []
    b.box("deck", dx0, dx1, -hy - 1, hy + 1, -0.25, 0.0)
    TT_R = 1.3                                                             # deck turntables (below): the rails break at each
    for x in (dx0 + 2.2, dx0 + 2.81):
        ya_ = -hy - 1
        for d in sorted(bridges) + [None]:
            yb_ = (d - TT_R - 0.02) if d is not None else hy + 1
            b.box("iron", x - 0.035, x + 0.035, ya_, yb_, 0.0, 0.12)
            if d is not None:
                b.box("iron", x - 0.035, x + 0.035, d - TT_R + 0.02, d + TT_R - 0.02, 0.0, 0.12)   # the table's rails
                ya_ = d + TT_R + 0.02
    nb = int(round(L / 4.0))
    for i in range(nb + 1):
        y = -hy - 1 + i * (L + 2) / nb
        b.box("timber", dx0, dx1 + 0.2, y - 0.2, y + 0.2, -0.6, -0.25)       # cap
        for x in (dx0 + 0.3, dx1 - 0.1):
            b.box("timber", x - 0.18, x + 0.18, y - 0.18, y + 0.18, -sink, -0.6)
        strut(b, "timber", (dx0 + 0.3, y, -0.8), (dx1 - 0.1, y, -sink * 0.6), 0.09)
        if all(abs(y - d) > 2.3 for d in bridges):
            b.box("timber", dx1 - 0.05, dx1 + 0.05, y - 0.05, y + 0.05, 0.0, 1.1)  # rail post
    # the edge rail, broken where the bridges leave
    cuts = sorted(bridges)
    ya = -hy - 1
    for d in cuts + [None]:
        yb = (d - 2.1) if d is not None else hy + 1
        if yb - ya > 0.3:
            b.box("timber", dx1 - 0.06, dx1 + 0.06, ya, yb, 1.0, 1.12)
            for yy in (ya, yb):
                b.box("timber", dx1 - 0.05, dx1 + 0.05, yy - 0.05, yy + 0.05, 0.0, 1.1)
        if d is not None:
            ya = d + 2.1
    # a small turntable on the deck track at each bridge, and a stub of track from it to the deck edge
    tx = dx0 + 2.505
    for d in bridges:
        # flush with the deck (author: the first ones stood proud, with a rim like a ring of rail): a thin iron joint
        # round a planked table, its rails the deck track's own (above), full diameter; a stub out to the bridge
        b.cylinder("iron", tx, d, -0.05, 0.004, TT_R, seg=28)
        b.cylinder("deck", tx, d, -0.05, 0.008, TT_R - 0.04, seg=28)
        for yy in (d - 0.305, d + 0.305):
            b.box("iron", tx + TT_R + 0.02, dx1 + 0.02, yy - 0.035, yy + 0.035, 0.0, 0.12)
    # a ladder-stair from the deck to the bin tops at the -Y end
    for i in range(14):
        z = i * H / 14
        b.box("timber", hx + 0.4, hx + 1.4, -hy - 1.0, -hy - 0.2, z, z + 0.06)
    strut(b, "timber", (hx + 0.4, -hy - 0.6, 0), (hx + 0.4, -hy - 0.6, H), 0.06)
    return b.finish("smelter_bins")


def build_hopper(o):
    """A drive-through track-hopper house: open at both ends, the pits between the rails inside. Hoppers are shoved
    through one at a time over the pits, the empties going on out the far end; then pulled back out together."""
    b = kit.Builder()
    L, hy, hx, E = 20.0, 10.0, 4.5, 7.0
    ft = -0.25                                   # top of the footing and foot of the walls: under the ties
    # stone footing under the walls only (not across the track), deep enough for the track's fill
    for s in (-1, 1):
        x0, x1 = sorted((s * (hx + 0.15), s * (hx - 0.35)))
        b.box("flue_stone", x0, x1, -hy - 0.15, hy + 0.15, -2.5, ft)
    for xa, xb in ((-hx + 0.35, -2.2), (2.2, hx - 0.35)):
        for y0, y1 in ((hy - 0.35, hy + 0.15), (-hy - 0.15, -hy + 0.35)):
            b.box("flue_stone", xa, xb, y0, y1, -2.5, ft)
    for s in (-1, 1):
        x0, x1 = sorted((s * hx, s * (hx - 0.2)))
        b.box("siding", x0, x1, -hy, hy, ft, E)
    # open at both ends (author, 2026-12-13): hoppers are shoved through, one over the pits at a time, the empties
    # going on out of the far end onto the tail of the track, then all pulled back out together
    li = 0.25
    for ya, yb, la, lb in ((hy - 0.2, hy, hy - li - 0.02, hy - li), (-hy, -hy + 0.2, -hy + li, -hy + li + 0.02)):
        for xa, xb in ((-hx + 0.2, -2.0), (2.0, hx - 0.2)):
            b.box("siding", xa, xb, ya, yb, ft, E)
        b.box("siding", -2.0, 2.0, ya, yb, 5.6, E)
        b.box("trim", -2.15, 2.15, ya - 0.02, yb + 0.02, 5.45, 5.6)
        for x in (-2.12, 2.12):
            b.box("trim", x - 0.1, x + 0.1, ya - 0.02, yb + 0.02, ft, 5.45)
        for xa, xb in ((-hx + li, -2.0), (2.0, hx - li)):                 # the dark lining inside the end wall
            b.box("window_dark", xa, xb, la, lb, ft, E)
        b.box("window_dark", -2.0, 2.0, la, lb, 5.6, E)
    # dark inside: lining just inside the walls and under the roof, so the open doors show a dark interior
    for s_ in (-1, 1):
        x0, x1 = sorted((s_ * (hx - li), s_ * (hx - li - 0.02)))
        b.box("window_dark", x0, x1, -hy + li, hy - li, ft, E)
    b.box("window_dark", -hx + li, hx - li, -hy + li, hy - li, E - 0.05, E - 0.03)
    # the pits' steel edge between and beside the rails, inside
    for x in (-1.3, 1.3):
        b.box("iron", x - 0.15, x + 0.15, -hy + 1.0, hy - 1.0, -0.2, -0.12)
    # windows
    for i in range(5):
        y = -hy + (i + 0.5) * L / 5
        for s in (-1, 1):
            x0, x1 = sorted((s * hx, s * (hx + 0.03)))
            b.box("window_dark", x0, x1, y - 0.6, y + 0.6, 3.6, 4.8)
            b.box("trim", x0, x1, y - 0.7, y + 0.7, 3.5, 3.6)
            b.box("trim", x0, x1, y - 0.7, y + 0.7, 4.8, 4.92)
    ridge = gable_roof(b, "roof", hx, E, 28, -hy, hy, oh=0.5)
    gables(b, "siding", hx, E, ridge - 0.03, -hy, hy, t=0.2)
    return b.finish("smelter_hopper")


def main():
    o = args()
    kit.reset_scene()
    objs = build_bins(o) if o.kind == "bins" else build_hopper(o)
    print(f"BINS kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        if o.kind == "bins":
            kit.preview(o.render, target=(3, 0, 4), dist=70, azimuth=60, elevation=18)
        else:
            kit.preview(o.render, target=(0, 0, 3), dist=30, azimuth=-55, elevation=20)


main()
