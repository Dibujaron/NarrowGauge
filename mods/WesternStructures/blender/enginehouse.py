"""Parametric frame enginehouse, board-and-batten under a corrugated roof.

Run: blender -b --factory-startup --python enginehouse.py -- [--stalls 2]
         [--length 26] [--render out.png] [--fbx out.fbx]

Origin: floor (= rail head) on the building's centreline at the door face.
X across the stalls, +Y into the building, Z up. Stall track centrelines sit
at x = (i - (n-1)/2) * centres. Doors are single-ended (stub tracks).
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

BATTEN_SPACING = 0.6
BATTEN_W, BATTEN_T = 0.07, 0.025


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--stalls", type=int, default=2)
    p.add_argument("--centres", type=float, default=4.5)  # track centres, m
    p.add_argument("--side-clear", type=float, default=2.75)  # track CL to wall
    p.add_argument("--length", type=float, default=26.0)
    p.add_argument("--eave", type=float, default=6.2)
    p.add_argument("--pitch", type=float, default=0.5)  # rise / run (6:12)
    p.add_argument("--door-w", type=float, default=3.8)
    p.add_argument("--door-h", type=float, default=5.6)
    p.add_argument("--shift", type=float, default=0.0)  # move the tracks (doors) across the building, m; origin stays on the building centreline
    p.add_argument("--jacks", type=int, default=1)  # smoke jacks over each stall (0 for a car shop)
    p.add_argument("--jack-scale", type=float, default=1.0)  # their size (0.6 for a 2 ft dinky's shed)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def solid_intervals(lo, hi, holes):
    """[lo, hi] minus the hole intervals."""
    out, z = [], lo
    for a, b in sorted(holes):
        if a > z:
            out.append((z, min(a, hi)))
        z = max(z, b)
    if z < hi:
        out.append((z, hi))
    return out


def wall(b, plane, coord, outward, a0, a1, z0, z1, openings, t=0.15, glazed=True):
    """A wall in plane 'x' (runs along y at x=coord) or 'y' (runs along x at
    y=coord). outward = +1/-1: which side is outside. openings: (a_lo, a_hi,
    z_lo, z_hi). Builds the wall body, exterior battens and opening casings."""
    def put(mat, a_lo, a_hi, n_lo, n_hi, zl, zh):
        # n = offset along the wall normal, measured outward from the face
        c_lo = coord + outward * n_lo
        c_hi = coord + outward * n_hi
        c_lo, c_hi = min(c_lo, c_hi), max(c_lo, c_hi)
        if plane == "x":
            b.box(mat, c_lo, c_hi, a_lo, a_hi, zl, zh)
        else:
            b.box(mat, a_lo, a_hi, c_lo, c_hi, zl, zh)

    cuts = sorted({a0, a1} | {o[0] for o in openings} | {o[1] for o in openings})
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        holes = [(o[2], o[3]) for o in openings if o[0] < mid < o[1]]
        for zl, zh in solid_intervals(z0, z1, holes):
            put("siding", s0, s1, -t, 0, zl, zh)
    # battens over the solid parts
    n = int((a1 - a0) / BATTEN_SPACING)
    for k in range(1, n + 1):
        a = a0 + k * (a1 - a0) / (n + 1)
        holes = [(o[2], o[3]) for o in openings
                 if o[0] - 0.12 < a < o[1] + 0.12]  # noqa
        for zl, zh in solid_intervals(z0, z1, holes):
            put("siding", a - BATTEN_W / 2, a + BATTEN_W / 2, 0, BATTEN_T, zl, zh)
    # corner boards
    for a in (a0, a1 - 0.16):
        put("trim", a, a + 0.16, 0, 0.04, z0, z1)
    # casings and glass (an opening given a fifth element "door" is never glazed, wherever its sill is)
    for o in openings:
        lo, hi, zl, zh = o[:4]
        w = 0.12
        window = glazed and zl > 0.05 and not (len(o) > 4 and o[4] == "door")
        casing = "sash" if window else "trim"
        put(casing, lo - w, lo, 0, 0.05, zl, zh + w)
        put(casing, hi, hi + w, 0, 0.05, zl, zh + w)
        put(casing, lo - w, hi + w, 0, 0.06, zh, zh + w)
        if window:  # sill, glass, sash muntins
            put("sash", lo - w * 1.4, hi + w * 1.4, 0, 0.1, zl - 0.07, zl + 0.012)
            put("glass", lo, hi, -t * 0.55, -t * 0.5, zl, zh)
            put("sash", lo, hi, -t * 0.5, -t * 0.4, zl, zl + 0.05)
            put("sash", lo, hi, -t * 0.5, -t * 0.4, zh - 0.05, zh)
            for i in (1, 2):
                a = lo + (hi - lo) * i / 3
                put("sash", a - 0.025, a + 0.025, -t * 0.5, -t * 0.4, zl, zh)
            put("sash", lo, hi, -t * 0.5, -t * 0.4, (zl + zh) / 2 - 0.025, (zl + zh) / 2 + 0.025)


def obox(b, mat, ox, oy, ux, uy, length, thick, z0, z1):
    """Vertical slab in plan: from (ox, oy) along unit (ux, uy) for length,
    thickness to the left of that direction."""
    nx, ny = -uy, ux
    p = [(ox, oy), (ox + ux * length, oy + uy * length),
         (ox + ux * length + nx * thick, oy + uy * length + ny * thick),
         (ox + nx * thick, oy + ny * thick)]
    bm = b.bm(mat)
    lo = [bm.verts.new((x, y, z0)) for x, y in p]
    hi = [bm.verts.new((x, y, z1)) for x, y in p]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])


def build(o):
    b = kit.Builder()
    n, c = o.stalls, o.centres
    xs = [(i - (n - 1) / 2) * c + o.shift for i in range(n)]
    W = (n - 1) * c + 2 * o.side_clear
    L, E = o.length, o.eave
    hw = W / 2
    ridge = E + hw * o.pitch

    # front: one door per stall
    doors = [(x - o.door_w / 2, x + o.door_w / 2, 0.0, o.door_h) for x in xs]
    wall(b, "y", 0.0, -1, -hw, hw, 0, E, doors)
    # back: a window per stall, high
    wins_back = [(x - 0.6, x + 0.6, 2.4, 4.0) for x in xs]
    wall(b, "y", L, +1, -hw, hw, 0, E, wins_back)
    # sides: windows every ~4 m
    k = max(2, int((L - 4) / 4.0))
    ys = [2.5 + i * (L - 5) / (k - 1) for i in range(k)]
    wins = [(y - 0.65, y + 0.65, 2.0, 3.7) for y in ys]
    wall(b, "x", -hw, -1, 0, L, 0, E, wins)
    wall(b, "x", hw, +1, 0, L, 0, E, wins)

    # gables (siding triangles, inset to sit under the roof)
    for y, s in ((0.0, -1), (L, 1)):
        y_in, y_out = (y, y + 0.15) if s < 0 else (y - 0.15, y)   # in line with the wall: 0.15 out, it buried its battens and vent
        tri = [(-hw, E), (hw, E), (0, ridge)]
        b.prism("siding", [(u, v) for u, v in tri], (0, min(y_in, y_out), 0), (0, max(y_in, y_out), 0))
        # gable battens
        m = int(W / BATTEN_SPACING)
        for i in range(1, m):
            x = -hw + i * W / m
            top = ridge - abs(x) * o.pitch - 0.05
            yb = y - 0.15 if s > 0 else y
            yb0, yb1 = (y, y + BATTEN_T) if s > 0 else (y - BATTEN_T, y)
            if top > E:
                b.box("siding", x - BATTEN_W / 2, x + BATTEN_W / 2, yb0, yb1, E, top)
        # a louvred vent near the apex
        yv0, yv1 = (y, y + 0.06) if s > 0 else (y - 0.06, y)
        ops = doors if s < 0 else wins_back                  # clear of a door or window in the middle bay; none if no room
        low = max([ridge - 1.6] + [op[3] + 0.25 for op in ops if op[0] < 0.6 and op[1] > -0.6])
        if low < ridge - 1.1:
            b.box("trim", -0.5, 0.5, yv0, yv1, low, ridge - 0.7)

    # roof slabs with overhangs
    oh, go, tk = 0.45, 0.35, 0.08
    for side in (-1, 1):
        xe = side * (hw + oh)
        ze = ridge - (hw + oh) * o.pitch
        prof = [(0, ridge), (xe, ze), (xe, ze + tk), (0, ridge + tk)]
        if side > 0:
            prof = list(reversed(prof))
        b.prism("roof", prof, (0, -go, 0), (0, L + go, 0))
        # fascia along the eave
        # (outside the roof edge and a touch proud of it: no coplanar faces to z-fight)
        xf = xe + side * 0.045
        b.box("trim", min(xe + side * 0.005, xf), max(xe + side * 0.005, xf), -go - 0.07, L + go + 0.07,
              ze - 0.22, ze + tk + 0.02)
    # ridge cap
    b.prism("roof", [(-0.18, ridge + tk - 0.09), (0.18, ridge + tk - 0.09), (0, ridge + tk + 0.06)],
            (0, -go - 0.02, 0), (0, L + go + 0.02, 0))
    # barge boards on the gable ends
    run = hw + oh
    slope = math.hypot(run, run * o.pitch)
    for y in (-go - 0.036, L + go + 0.036):  # just outside the roof's gable-end faces
        for side in (-1, 1):
            a = (0, y, ridge + tk)
            e = (side * run, y, ridge + tk - run * o.pitch)
            b.prism("trim", [(-0.03, -0.28), (0.03, -0.28), (0.03, 0.025), (-0.03, 0.025)], a, e)

    # smoke jacks over each stall
    # (a short house, under 20 m, gets one, over where the engine's stack stands)
    k = o.jack_scale
    for x in (xs if o.jacks else []):
        for y in ((6.0, L - 9.0) if L >= 20 else (L * 0.6,)):
            z = ridge - abs(x) * o.pitch
            b.box("siding", x - 0.7 * k, x + 0.7 * k, y - 0.7 * k, y + 0.7 * k, z - 0.4, z + 0.9 * k)
            b.cylinder("iron", x, y, z + 0.9 * k, ridge + 2.2 * k, 0.32 * k)
            b.cylinder("iron", x, y, ridge + 2.3 * k, ridge + 2.42 * k, 0.55 * k)
            b.cylinder("iron", x, y, ridge + 2.2 * k, ridge + 2.3 * k, 0.08 * k, seg=6)

    # doors: two leaves per opening, swung open outward (~100 deg)
    ang = math.radians(100)
    leaf = o.door_w / 2
    for x in xs:
        for hinge, sgn in ((x - o.door_w / 2, -1), (x + o.door_w / 2, 1)):
            # closed leaf runs from hinge toward centre; rotate outward (-y)
            ux = -sgn * math.cos(ang)
            uy = -math.sin(ang)
            obox(b, "door", hinge, -0.02, ux, uy, leaf, 0.07 * sgn, 0.05, o.door_h - 0.05)
            for zr in (0.6, o.door_h / 2, o.door_h - 0.6):
                obox(b, "door", hinge + ux * 0.1, -0.02 + uy * 0.1, ux, uy, leaf - 0.2,
                     -0.04 * sgn, zr - 0.1, zr + 0.1)

    # stone sill, broken at the doors
    for a0, a1 in solid_intervals(-hw - 0.1, hw + 0.1, [(d[0], d[1]) for d in doors]):
        b.box("stone", a0, a1, -0.1, 0.25, -0.5, 0.2)
    b.box("stone", -hw - 0.1, hw + 0.1, L - 0.25, L + 0.1, -0.5, 0.2)
    b.box("stone", -hw - 0.1, -hw + 0.25, -0.1, L + 0.1, -0.5, 0.2)
    b.box("stone", hw - 0.25, hw + 0.1, -0.1, L + 0.1, -0.5, 0.2)

    objs = b.finish(f"enginehouse{n}")
    return objs, W, L, ridge


def main():
    o = args()
    kit.reset_scene()
    objs, W, L, ridge = build(o)
    print(f"ENGINEHOUSE stalls={o.stalls} width={W:.2f} length={L:.2f} ridge={ridge:.2f}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, L * 0.45, 3.5), dist=max(30, L * 1.5))


if __name__ == "__main__":
    main()
