"""A frame false-front store for the U&W towns' main streets (author, 2026-12-21: replaces the stores we stacked from
Terrah's parts, whose slope roof showed a diagonal stripe through the false front).

Run: blender -b --factory-startup --python falsefront.py -- --front 1|2|3 [--offset] [--render out.png] [--fbx out.fbx]

One storey and an attic, 6.8 m wide and 13.4 m deep, a gable roof running back from behind the false front. The
footprint matches Terrah's storefront floor (`mow21-terrah-first-floor`), so a town's rows keep their spacing.
- front 1: white clapboard, green trim, two attic windows, a square false front with a bracketed cornice
- front 2: buff clapboard, oxide-red trim, a stepped false front over a big moulded sign panel, a bracketed hood
- front 3: a brick front (piers, segmental-arched attic windows, a corbelled cornice, a stone-capped parapet) on a
           board-and-batten frame body
--offset puts the door at one side of the storefront (one big display window) instead of in the middle.

Frame: origin on the ground at the middle of the footprint; the front faces Unity +X (built here facing Blender +X and
mirrored at the end, since the FBX export mirrors X). Walls reach 0.5 m below the origin to sit on uneven ground.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402

X0, X1 = -6.70, 6.62      # back wall's outer face, front wall's outer face
W = 3.40                  # half width to the side walls' outer faces
Z0 = 0.35                 # floor
E = 4.60                  # side eaves
RISE = 1.55               # roof rise to the ridge
T = 0.20                  # wall thickness
SB = -0.5                 # walls' foot, buried

FRONTS = {
    1: dict(body="ff_white", trim="ff_green", top=7.0),
    2: dict(body="clapboard", trim="trim", top=7.45),
    3: dict(body="siding", trim="trim", top=7.25),
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--front", type=int, choices=[1, 2, 3], required=True)
    p.add_argument("--offset", action="store_true")
    p.add_argument("--render")
    p.add_argument("--view", default="a")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def storefront(b, f, offset):
    """The storefront's infill in its opening (y -3.0..3.0, z Z0..Z0+3.3): kick panels, display windows, a transom
    band, a recessed door. Returns nothing; the wall around it is built by the caller."""
    trim, glass = f["trim"], "window_dark"
    a0, a1, zt = -3.0, 3.0, Z0 + 3.3
    zk, zh = Z0 + 0.6, Z0 + 2.75                      # kick panel top, head rail
    if offset:
        d0, d1 = 1.75, 2.85
        wins = [(a0, d0)]
    else:
        d0, d1 = -0.6, 0.6
        wins = [(a0, d0), (d1, a1)]
    R = 0.9                                             # the door's recess
    for w0, w1 in wins:
        b.box(trim, X1 - 0.16, X1 - 0.04, w0, w1, Z0, zk)                       # kick panel
        b.box(trim, X1 - 0.03, X1 + 0.01, w0 + 0.12, w1 - 0.12, Z0 + 0.12, zk - 0.12)   # its raised panel
        b.box(glass, X1 - 0.13, X1 - 0.11, w0, w1, zk, zh)                      # plate glass
        n = max(1, round((w1 - w0) / 1.3))
        for i in range(1, n):                                                   # mullions
            y = w0 + (w1 - w0) * i / n
            b.box(trim, X1 - 0.14, X1 - 0.02, y - 0.04, y + 0.04, zk, zh)
        b.box(trim, X1 - 0.15, X1 - 0.02, w0, w1, zk - 0.02, zk + 0.06)          # sill rail
    # recess: floor, side jambs (glass returns), the door at its back with a transom over it
    b.box("deck", X1 - R, X1 + 0.02, d0, d1, Z0 - 0.06, Z0 + 0.01)
    for y in (d0, d1):
        b.box(trim, X1 - R, X1 - 0.04, y - 0.05, y + 0.05, Z0, zt)
    b.box(trim, X1 - R - 0.06, X1 - R, d0, d1, Z0, zt)                          # door frame behind
    b.box("door", X1 - R + 0.0, X1 - R + 0.05, d0 + 0.08, d1 - 0.08, Z0 + 0.02, zh)
    b.box(glass, X1 - R + 0.05, X1 - R + 0.07, d0 + 0.22, d1 - 0.22, Z0 + 1.1, zh - 0.25)   # door light
    b.box("brass", X1 - R + 0.05, X1 - R + 0.1, d1 - 0.2, d1 - 0.14, Z0 + 1.0, Z0 + 1.06)
    # head rail and the transom band across the whole front
    b.box(trim, X1 - 0.15, X1 - 0.02, a0, a1, zh, zh + 0.1)
    b.box(glass, X1 - 0.13, X1 - 0.11, a0, a1, zh + 0.1, zt - 0.08)
    n = 8
    for i in range(1, n):
        y = a0 + (a1 - a0) * i / n
        b.box(trim, X1 - 0.14, X1 - 0.04, y - 0.03, y + 0.03, zh + 0.1, zt - 0.08)
    b.box(trim, X1 - 0.15, X1 + 0.02, a0 - 0.1, a1 + 0.1, zt - 0.08, zt)
    for y in (a0 - 0.08, a1 + 0.08):                                             # end posts
        b.box(trim, X1 - 0.02, X1 + 0.04, y - 0.1, y + 0.1, Z0, zt)
    # a plank step across the front
    b.box("deck", X1, X1 + 0.32, -W, W, Z0 - 0.3, Z0 - 0.04)


def body(b, f):
    """Side and back walls, the roof, a stovepipe."""
    m = f["body"]
    xf = X1 - T                                         # the front wall's back face: side walls stop here
    side_w = [(xf - 3.0 - 1.3 * k, xf - 2.2 - 1.3 * k) for k in ()]  # none near the front: neighbours stand 0.4 m off
    back_w = [(X0 + 3.0, X0 + 7.0)]
    for s in (-1, 1):
        y = s * W
        wins = [(X0 + 1.6, X0 + 2.5, Z0 + 1.0, Z0 + 2.5)]
        P.wall(b, m, "y", y, s, X0 + T, xf, SB, E, wins, t=T)
        for lo, hi, zl, zh in wins:
            P.sash_window(b, "y", y, s, lo, hi, zl, zh, t=T, cols=2, rows=2, sill=f["trim"])
        b.box(f["trim"], xf - 0.18, xf + 0.02, min(y, y + s * 0.04), max(y, y + s * 0.04), SB + 0.4, E)   # corner board
        b.box(f["trim"], X0 - 0.02, X0 + 0.16, min(y, y + s * 0.04), max(y, y + s * 0.04), SB + 0.4, E)
    # back wall: a door and a window, and the gable over it
    P.wall(b, m, "x", X0, -1, -W - 0.0, W, SB, E, [(-2.4, -1.4, Z0, Z0 + 2.3), (0.6, 1.6, Z0 + 0.9, Z0 + 2.4)], t=T)
    P.board_door(b, "x", X0, -1, -2.4, -1.4, Z0, Z0 + 2.3, mat="door", trim=f["trim"], t=T)
    P.sash_window(b, "x", X0, -1, 0.6, 1.6, Z0 + 0.9, Z0 + 2.4, t=T, cols=2, rows=2, sill=f["trim"])
    P.gable_wall(b, m, "x", X0, -1, -W, W, E, RISE * (W - 0.02) / W, t=T)
    b.box("stone", X0 - 0.3, X0 - 0.02, -2.6, -1.2, SB, Z0 - 0.02)                # back step
    # the roof: ridge along X from the back overhang to just behind the false front
    hw, oh, t = W + 0.12, 0.12, 0.07
    drop = RISE * oh / W
    b.prism("roof", [(-hw, -drop), (hw, -drop), (hw, -drop + t), (0.0, RISE + t), (-hw, -drop + t)][::-1],
            (X0 - 0.4, 0.0, E), (xf - 0.03, 0.0, E))
    for s in (-1, 1):                                                           # fascia, outside the slab's edge
        b.box(f["trim"], X0 - 0.4, xf - 0.03, min(s * hw, s * (hw + 0.04)), max(s * hw, s * (hw + 0.04)),
              E - drop - 0.2, E - drop + t)
    for s in (-1, 1):                                                           # barge boards at the back gable
        b.prism(f["trim"], [(-0.03, -0.2), (0.03, -0.2), (0.03, t + 0.01), (-0.03, t + 0.01)],
                (X0 - 0.43, s * hw, E - drop), (X0 - 0.43, 0.0, E + RISE + 0.02))
    P.iron_stack(b, X0 + 4.0, 1.1, E + RISE * (1 - 1.1 / W) - 0.1, 1.5, r=0.09)


def front_wall(b, f, offset):
    """The front wall from the ground to the false front's top, with the storefront and the attic windows."""
    kind, top = None, f["top"]
    trim = f["trim"]
    brick = f is FRONTS[3]
    fm = "brick" if brick else f["body"]
    sf = (-3.0, 3.0, Z0, Z0 + 3.3)
    if kind is None and f is FRONTS[1]:
        ups = [(-2.3, -1.2, Z0 + 4.15, Z0 + 5.55), (1.2, 2.3, Z0 + 4.15, Z0 + 5.55)]
    elif brick:
        ups = [(-2.55, -1.45, Z0 + 4.05, Z0 + 5.35), (-0.55, 0.55, Z0 + 4.05, Z0 + 5.35), (1.45, 2.55, Z0 + 4.05, Z0 + 5.35)]
    else:
        ups = []
    hw = W + 0.05
    wall_top = top if f is not FRONTS[2] else top                   # the stepped front is cut below
    if f is FRONTS[2]:
        # stepped: full width to the shoulders, the middle up to the top
        sh = top - 0.85
        P.wall(b, fm, "x", X1, 1, -hw, hw, SB, sh, [sf], t=T)
        b.box(fm, X1 - T, X1, -1.9, 1.9, sh - 0.02, top)
        for y0, y1, z in ((-W - 0.2, -1.9, sh), (1.9, W + 0.2, sh), (-2.0, 2.0, top)):
            b.box(trim, X1 - T - 0.04, X1 + 0.12, y0, y1, z, z + 0.14)                   # caps
        for y in (-1.95, 1.95):
            b.box(trim, X1, X1 + 0.06, y - 0.08, y + 0.08, sh, top)                       # step posts
        # the sign panel with a moulded border, and a hood over the storefront on brackets
        p0, p1, q0, q1 = -2.9, 2.9, Z0 + 3.75, Z0 + 5.7
        b.box(trim, X1, X1 + 0.03, p0, p1, q0, q1)
        for z in (q0 + 0.05, q1 - 0.12):
            b.box("sash", X1 + 0.03, X1 + 0.07, p0 + 0.05, p1 - 0.05, z, z + 0.07)
        for y in (p0 + 0.05, p1 - 0.12):
            b.box("sash", X1 + 0.03, X1 + 0.07, y, y + 0.07, q0 + 0.05, q1 - 0.05)
        b.prism("roof", [(X1 + 0.02, Z0 + 3.62), (X1 + 1.05, Z0 + 3.38), (X1 + 1.05, Z0 + 3.45), (X1 + 0.02, Z0 + 3.69)],
                (0, -W + 0.1, 0), (0, W - 0.1, 0))
        for y in (-W + 0.35, 0.0, W - 0.35):
            P.strut(b, trim, (X1 + 0.03, y, Z0 + 3.0), (X1 + 0.85, y, Z0 + 3.42), 0.045)
    else:
        P.wall(b, fm, "x", X1, 1, -hw, hw, SB, wall_top, [sf] + ups, t=T)
    # wings: the false front wider than the body above the eaves, so the roof's overhang hides behind it
    zw = E - 0.35
    wtop = top - 0.85 if f is FRONTS[2] else top
    for s in (-1, 1):
        b.box(fm, X1 - T + 0.01, X1 - 0.01, min(s * (W - 0.05), s * (W + 0.18)), max(s * (W - 0.05), s * (W + 0.18)), zw, wtop)
    for lo, hi, zl, zh in ups:
        P.sash_window(b, "x", X1, 1, lo, hi, zl, zh, t=T, cols=2, rows=2, frame="sash", sill="stone" if brick else trim)
    if brick:
        # piers at the corners from the ground up, stone sills and lintel course, arched heads, corbelled cornice,
        # a stone cap on the parapet
        P.piers(b, "brick", "x", X1, 1, [-W + 0.0, W - 0.0], SB, top, w=0.36, n1=0.12, cap="stone")
        b.box("iron", X1 - 0.02, X1 + 0.1, -3.05, 3.05, Z0 + 3.3, Z0 + 3.55)                # iron lintel
        for lo, hi, zl, zh in ups:
            P.arch_ring(b, "brick", "x", X1, 1, (lo + hi) / 2, zh, hi - lo, 0.22, band=0.2, n1=0.05)
        P.corbel(b, "brick", "x", X1, 1, -W + 0.15, W - 0.15, top - 0.75, courses=3, step=0.06, h=0.1)
        b.box("brick", X1, X1 + 0.06, -W + 0.15, W - 0.15, top - 0.45, top - 0.2)     # frieze
        b.box("stone", X1 - T - 0.04, X1 + 0.22, -W - 0.2, W + 0.2, top - 0.2, top)
        for y in (-W + 0.1, W - 0.1):                                                       # cast-iron columns
            b.box("iron", X1 + 0.02, X1 + 0.14, y - 0.12, y + 0.12, Z0, Z0 + 3.3)
    elif f is FRONTS[1]:
        # corner boards, a belt over the storefront, and a bracketed cornice
        for y in (-W - 0.18, W + 0.18 - 0.16):
            b.box(trim, X1, X1 + 0.04, y, y + 0.16, zw, top)
        for y in (-hw, hw - 0.16):
            b.box(trim, X1, X1 + 0.04, y, y + 0.16, SB + 0.4, zw)
        b.box(trim, X1, X1 + 0.08, -hw, hw, Z0 + 3.5, Z0 + 3.68)                           # belt
        b.box(trim, X1, X1 + 0.32, -W - 0.2, W + 0.2, top - 0.28, top)                    # cornice
        b.box(trim, X1, X1 + 0.12, -W - 0.12, W + 0.12, top - 0.5, top - 0.28)                # frieze board
        for k in range(7):
            y = -W - 0.05 + k * (2 * W + 0.1) / 6
            b.box(trim, X1 + 0.12, X1 + 0.3, y - 0.07, y + 0.07, top - 0.62, top - 0.28)    # brackets
        for lo, hi, zl, zh in ups:                                                          # casings
            b.box(trim, X1, X1 + 0.04, lo - 0.1, hi + 0.1, zh, zh + 0.14)
            for y in (lo - 0.1, hi):
                b.box(trim, X1, X1 + 0.04, y, y + 0.1, zl, zh)
    else:
        for y in (-W - 0.18, W + 0.18 - 0.16):
            b.box(trim, X1, X1 + 0.04, y, y + 0.16, zw, top - 0.85)
        for y in (-hw, hw - 0.16):
            b.box(trim, X1, X1 + 0.04, y, y + 0.16, SB + 0.4, zw)


def build(o):
    f = FRONTS[o.front]
    b = kit.Builder()
    body(b, f)
    front_wall(b, f, o.offset)
    storefront(b, f, o.offset)
    # mirror X: the FBX export mirrors it back, so the front faces Unity +X
    for bm in b.parts.values():
        for v in bm.verts:
            v.co.x = -v.co.x
    return b


def main():
    o = args()
    kit.reset_scene()
    b = build(o)
    lo = [min(v.co[i] for bm in b.parts.values() for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for bm in b.parts.values() for v in bm.verts) for i in range(3)]
    print(f"FALSEFRONT front={o.front} offset={o.offset} blender min={[round(v, 2) for v in lo]} max={[round(v, 2) for v in hi]}")
    objs = b.finish(f"falsefront{o.front}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        views = {"a": dict(target=(0, 0, 3.5), dist=24, azimuth=-125, elevation=14),   # front three-quarter
                 "b": dict(target=(0, 0, 3.5), dist=24, azimuth=55, elevation=24),     # back
                 "c": dict(target=(-6, 0, 2.5), dist=9, azimuth=-90, elevation=6)}     # storefront close up
        kit.preview(o.render, **views[o.view])


if __name__ == "__main__":
    main()
