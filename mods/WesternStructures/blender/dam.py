"""Moon Lake dam's structure, fitted to the dam's shape in the U&W terrain (punchlist 40, author 2026-12-14: below the
lake "only the bare canyon"; the dam has to be there from the start).

The embankment itself is ground (the real dam's DEM shape). This builds what stands on it, from the npz written by the
U&W mod's tools/dam_heights.py (live ground on a 1 m grid, and the spec lore/moonlake/dam.json):

- riprap: a skin of placed stone over the upstream face, from just under the water up to the crest road;
- the crest road (gravel) with timber guard rails on both edges, and a timber bridge where it crosses the spillway;
- the spillway: a concrete weir across the west notch and a concrete-lined chute (floor and walls) down the cut;
- outlet works: a concrete gate tower standing in the lake with its gatehouse, a timber footbridge to the crest, and
  the outlet house at the downstream toe with the outlet pipe spilling into the pool.

One prop, placed at the spec's origin with no rotation. World (x, y, z) is Blender (-(x - ox), -(z - oz), y - oy)
(the FBX export mirrors X; Blender +Y is Unity -Z).

Run: blender -b --factory-startup --python dam.py -- --heights dam.npz [--render out.png] [--fbx out.fbx]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--heights", required=True)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def sq(s):
    return [(-s, -s), (s, -s), (s, s), (-s, s)]


class Site:
    def __init__(self, path):
        d = np.load(path)
        self.H = d["H"]; self.x0 = float(d["x0"]); self.z0 = float(d["z0"])
        self.S = json.loads(str(d["spec"]))
        self.ox, self.oy, self.oz = self.S["origin"]
        c = np.array(self.S["crest"], float); self.cx, self.cz = c[:, 0], c[:, 1]

    def h(self, x, z):
        u, v = x - self.x0, z - self.z0
        i, j = int(np.clip(math.floor(v), 0, self.H.shape[0] - 2)), int(np.clip(math.floor(u), 0, self.H.shape[1] - 2))
        fv, fu = v - i, u - j; H = self.H
        return float(H[i, j] * (1 - fu) * (1 - fv) + H[i, j + 1] * fu * (1 - fv) + H[i + 1, j] * (1 - fu) * fv + H[i + 1, j + 1] * fu * fv)

    def W(self, x, z, y):
        return (-(x - self.ox), -(z - self.oz), y - self.oy)

    def crest_z(self, x):
        return float(np.interp(x, self.cx, self.cz))


def riprap(b, s):
    S = s.S; top, lake = S["crest_y"] - 0.05, S["lake"]
    xw, xe = s.cx[0] + 2.0, s.cx[-1]
    H = s.H
    # (2026-12-17, punchlist 76a: still checkered on the dam's rough west half. The game's ground has its own vertices
    # ~0.98 m apart, between this 1 m grid's, and on that bumpy face (curvature to 0.5 m per metre) its peaks rose
    # through a skin 0.3 m over the bilinear samples, cell by cell. The skin now drapes over the highest ground within a
    # metre above the face's local plane (the 3 x 3 neighbours' rise over the slope's own run), so no game vertex between
    # the samples stands above it while on a smooth face it stays 0.3 m up.)
    P = np.pad(H, 1, mode="edge")
    gz, gx = np.gradient(H)
    def nb(di, dj): return P[1 + di:P.shape[0] - 1 + di, 1 + dj:P.shape[1] - 1 + dj]
    Hs = H + np.maximum(0.0, np.max([nb(di, dj) - H - gx * dj - gz * di for di in (-1, 0, 1) for dj in (-1, 0, 1)], axis=0))
    def ok(x, z, y):
        return z - s.crest_z(x) >= 3.6 and lake - 0.9 <= y <= top + 0.3 and xw <= x <= xe
    # (2026-12-16, punchlist 63: "a checkered riprap patch along the crest": a cell was dropped when any of its corners
    # failed the test, and near the crest the ground's noise flipped corners cell by cell. The cell's centre decides now,
    # and the skin is clamped to the crest's height there, so the top edge is one clean line.)
    for i in range(H.shape[0] - 1):
        for j in range(H.shape[1] - 1):
            q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
            pts = [(s.x0 + a, s.z0 + c_, float(H[c_, a])) for a, c_ in q]
            cx_, cz_, cy_ = (sum(p[k] for p in pts) / 4 for k in range(3))
            if not ok(cx_, cz_, cy_):
                continue
            b.poly("riprap", [s.W(x, z, min(float(Hs[c_, a]), top) + 0.3) for (a, c_), (x, z, _y) in zip(q, pts)])


def ribbon(b, s, mat, pts, half, y_of, lift=0.0, t=None):
    """A flat strip along a polyline (world x, z), `half` each side, at y_of(x, z) + lift; with t, a slab t thick."""
    P = np.array(pts, float)
    for k in range(len(P) - 1):
        (xa, za), (xb, zb) = P[k], P[k + 1]
        dx, dz = xb - xa, zb - za; L = math.hypot(dx, dz); nx, nz = -dz / L, dx / L
        n = max(1, int(L // 4))
        for m in range(n):
            f0, f1 = m / n, (m + 1) / n
            a = (xa + dx * f0, za + dz * f0); c = (xa + dx * f1, za + dz * f1)
            quad = [(a[0] + nx * half, a[1] + nz * half), (c[0] + nx * half, c[1] + nz * half),
                    (c[0] - nx * half, c[1] - nz * half), (a[0] - nx * half, a[1] - nz * half)]
            ys = [y_of(x, z) + lift for x, z in quad]
            b.poly(mat, [s.W(x, z, y) for (x, z), y in zip(quad, ys)])
            if t:
                b.poly(mat, [s.W(x, z, y - t) for (x, z), y in reversed(list(zip(quad, ys)))])


def crest(b, s):
    S = s.S; y = S["crest_y"] + 0.12
    ribbon(b, s, "gravel", S["crest"], 3.4, lambda x, z: y, t=0.6)
    # guard rails: posts every 4 m on both edges, a top rail between
    P = np.array(S["crest"], float)
    for side in (-1, 1):
        prev = None
        for k in range(len(P) - 1):
            (xa, za), (xb, zb) = P[k], P[k + 1]
            dx, dz = xb - xa, zb - za; L = math.hypot(dx, dz); nx, nz = -dz / L, dx / L
            for m in range(int(L // 4) + (1 if k == len(P) - 2 else 0)):
                f = m * 4 / L
                x, z = xa + dx * f + nx * side * 3.2, za + dz * f + nz * side * 3.2
                bx, by, bz = s.W(x, z, y)
                b.box("timber", bx - 0.08, bx + 0.08, by - 0.08, by + 0.08, bz - 0.4, bz + 1.0)
                if prev:
                    b.prism("timber", [(-0.05, -0.07), (0.05, -0.07), (0.05, 0.07), (-0.05, 0.07)], (prev[0], prev[1], prev[2] + 0.95), (bx, by, bz + 0.95))
                prev = (bx, by, bz)


# The spillway as an earth channel (U&W punchlist 69d, author 2026-12-17: "the spillway would look better as dirt than
# with these attempted concrete panels"): the ground is carved to a plain channel (lore/moonlake/spillway_carve.py) and
# only the weir sill, its piers and the crest road's bridge are built here. False: the concrete chute over the notch.
EARTH = True


def spillway(b, s):
    S = s.S; sp = S["spillway"]; P = np.array(sp["line"], float); half = sp["width"] / 2; wall = sp["wall"]
    if EARTH:
        half = 4.0                                   # U&W lore/moonlake/spillway_carve.py's 8 m bottom
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    # resample the line at 4 m for a smooth floor
    dense = []
    for k in range(len(P) - 1):
        n = max(1, int((L[k + 1] - L[k]) // 4))
        for m in range(n):
            dense.append(P[k] + (P[k + 1] - P[k]) * m / n)
    dense.append(P[-1]); dense = np.array(dense)
    Ld = np.r_[0, np.cumsum(np.hypot(*np.diff(dense, axis=0).T))]
    # floor: over the highest ground across the cut at each station (the cut's floor is uneven by ~2 m, and a floor on
    # the straight grade was buried in places), never rising downstream; walls down to the lowest ground under them
    hi, lo = [], []
    for k in range(len(dense)):
        a_, c_ = dense[max(k - 1, 0)], dense[min(k + 1, len(dense) - 1)]
        dx, dz = c_[0] - a_[0], c_[1] - a_[1]; Ls = math.hypot(dx, dz); nx, nz = -dz / Ls, dx / Ls
        g = [s.h(dense[k][0] + nx * o_, dense[k][1] + nz * o_) for o_ in np.linspace(-half - 0.5, half + 0.5, 9)]
        hi.append(max(g) + 0.12); lo.append(min(g) - 0.6)
    # (2026-12-16, punchlist 63: the running minimum made flat plateaus and sudden drops, "a row of separate stepped
    # blocks". Now the upper concave hull of the highest-ground profile: never under the ground across the cut, and a
    # few straight grades that steepen downstream, as a chute below its weir; where it stands over a dip the walls
    # reach down to the ground.)
    hi = np.array(hi); hull = [0]
    for k in range(1, len(Ld)):
        while len(hull) >= 2:
            i0, i1 = hull[-2], hull[-1]
            if (hi[i1] - hi[i0]) * (Ld[k] - Ld[i0]) <= (hi[k] - hi[i0]) * (Ld[i1] - Ld[i0]): hull.pop()
            else: break
        hull.append(k)
    fl = np.interp(Ld, Ld[hull], hi[hull])
    fl = np.minimum.accumulate(fl)
    if EARTH:                                        # the ground is the channel: the spec's straight grade, as carved
        fl = sp["floor"][0] + (sp["floor"][1] - sp["floor"][0]) * Ld / Ld[-1]
    fy = lambda d: float(np.interp(d, Ld, fl))
    lo = np.array(lo)
    for k in ([] if EARTH else range(len(dense) - 1)):   # the concrete chute (not with an earth channel)
        (xa, za), (xb, zb) = dense[k], dense[k + 1]
        dx, dz = xb - xa, zb - za; Ls = math.hypot(dx, dz); nx, nz = -dz / Ls, dx / Ls
        ya, yb = fy(Ld[k]), fy(Ld[k + 1])
        q = [(xa + nx * half, za + nz * half, ya), (xb + nx * half, zb + nz * half, yb),
             (xb - nx * half, zb - nz * half, yb), (xa - nx * half, za - nz * half, ya)]
        b.poly("concrete", [s.W(x, z, y + 0.05) for x, z, y in q])
        b.poly("concrete", [s.W(x, z, y - 0.8) for x, z, y in reversed(q)])
        for side in (-1, 1):                       # walls: 0.5 m thick, wall m over the floor, footing under it
            o0, o1 = side * half, side * (half + 0.5)
            a0 = s.W(xa + nx * o0, za + nz * o0, 0); a1 = s.W(xa + nx * o1, za + nz * o1, 0)
            b0 = s.W(xb + nx * o0, zb + nz * o0, 0); b1 = s.W(xb + nx * o1, zb + nz * o1, 0)
            ta, tb = ya + wall - s.oy, yb + wall - s.oy; ba, bb = min(ya - 0.8, lo[k]) - s.oy, min(yb - 0.8, lo[k + 1]) - s.oy
            for f in ([(a0, ba), (b0, bb), (b0, tb), (a0, ta)], [(a1, ta), (b1, tb), (b1, bb), (a1, ba)],
                      [(a0, ta), (b0, tb), (b1, tb), (a1, ta)]):
                b.poly("concrete", [(p[0], p[1], zz) for p, zz in f])
    # the weir: an ogee-ish sill across the head of the chute, and its end piers
    (xa, za), (xb, zb) = dense[0], dense[1]
    dx, dz = xb - xa, zb - za; Ls = math.hypot(dx, dz); ux, uz = dx / Ls, dz / Ls; nx, nz = -uz, ux
    y0 = float(fl[0])
    prof = [(0.0, 0.0), (0.0, sp["sill"]), (0.6, sp["sill"] + 0.1), (1.4, sp["sill"] - 0.2), (3.0, 0.0)]
    for (d0, h0), (d1, h1) in zip(prof, prof[1:]):
        q = [(xa + ux * d0 + nx * half, za + uz * d0 + nz * half, y0 + h0), (xa + ux * d1 + nx * half, za + uz * d1 + nz * half, y0 + h1),
             (xa + ux * d1 - nx * half, za + uz * d1 - nz * half, y0 + h1), (xa + ux * d0 - nx * half, za + uz * d0 - nz * half, y0 + h0)]
        b.poly("concrete", [s.W(x, z, y + 0.06) for x, z, y in reversed(q)])   # reversed: counter-clockwise from above
    for side in (-1, 1):
        cx, cz = xa + ux * 1.2 + nx * side * (half + 0.8), za + uz * 1.2 + nz * side * (half + 0.8)
        bx, by, bz = s.W(cx, cz, y0)
        b.box("concrete", bx - 1.2, bx + 1.2, by - 1.6, by + 1.6, bz - 1.0, S["crest_y"] - s.oy + 0.3)
    # the crest road's bridge over the chute: timber deck on two concrete piers' tops and stringers
    br = sp["bridge"]; (x1, z1), (x2, z2) = br; yd = S["crest_y"] + 0.4
    ribbon(b, s, "deck", [(x1, z1), (x2, z2)], 2.6, lambda x, z: yd, t=0.15)
    dx, dz = x2 - x1, z2 - z1; Lb = math.hypot(dx, dz); nx, nz = -dz / Lb, dx / Lb
    for side in (-1, 1):
        for f in (0.0, 1.0):
            px, pz = x1 + dx * f + nx * side * 2.4, z1 + dz * f + nz * side * 2.4
            bx, by, bz = s.W(px, pz, yd)
            b.box("timber", bx - 0.1, bx + 0.1, by - 0.1, by + 0.1, bz, bz + 1.0)
        a = s.W(x1 + nx * side * 2.4, z1 + nz * side * 2.4, yd + 0.95); c = s.W(x2 + nx * side * 2.4, z2 + nz * side * 2.4, yd + 0.95)
        b.prism("timber", sq(0.06), a, c)
        a = s.W(x1 + nx * side * 2.0, z1 + nz * side * 2.0, yd - 0.47); c = s.W(x2 + nx * side * 2.0, z2 + nz * side * 2.0, yd - 0.47)
        b.prism("timber", [(-0.15, -0.3), (0.15, -0.3), (0.15, 0.3), (-0.15, 0.3)], a, c)


def tower(b, s):
    S = s.S; t = S["tower"]; x, z = t["at"]; g = s.h(x, z)
    bx, by, bz = s.W(x, z, g - 2.0); top = S["crest_y"] + 1.0 - s.oy
    b.box("concrete", bx - 2.2, bx + 2.2, by - 2.2, by + 2.2, bz, top)                      # the tower
    b.box("concrete", bx - 2.5, bx + 2.5, by - 2.5, by + 2.5, top, top + 0.3)               # cap
    # gatehouse: a small frame house on top with a hip-ish roof
    b.box("siding", bx - 1.9, bx + 1.9, by - 1.9, by + 1.9, top + 0.3, top + 3.0)
    P.roof_slabs(b, "roof", 2.3, 0.0, 1.4, 0.06, (bx, by - 2.3, top + 3.0), (bx, by + 2.3, top + 3.0))
    for ya, yb in ((by - 1.9, by - 1.8), (by + 1.8, by + 1.9)):
        P.gable_infill(b, "siding", 1.9, 2.3, 0.0, 1.4, 0.06, (bx, ya, top + 3.0), (bx, yb, top + 3.0))
    for k in range(3):                                                                         # gate stems
        b.box("iron", bx - 0.05 + (k - 1) * 0.8, bx + 0.05 + (k - 1) * 0.8, by + 1.9, by + 2.0, top + 0.3, top + 1.5)
    # footbridge to the crest: timber deck on bents
    cx, cz = t["bridge_to"]; yd0 = S["crest_y"] + 0.4
    ribbon(b, s, "deck", [(x, z), (cx, cz)], 0.9, lambda xx, zz: yd0, t=0.12)
    dx, dz = cx - x, cz - z; Lb = math.hypot(dx, dz); nx, nz = -dz / Lb, dx / Lb
    n = int(Lb // 7)
    for k in range(1, n + 1):
        f = k * 7 / Lb
        if f > 0.97:
            break
        px, pz = x + dx * f, z + dz * f; gy = s.h(px, pz)
        for side in (-1, 1):
            a = s.W(px + nx * side * 0.8, pz + nz * side * 0.8, gy - 1.0); c = s.W(px + nx * side * 0.8, pz + nz * side * 0.8, yd0 - 0.12)
            b.prism("timber", sq(0.12), a, c)
        a = s.W(px + nx * 0.95, pz + nz * 0.95, yd0 - 0.3); c = s.W(px - nx * 0.95, pz - nz * 0.95, yd0 - 0.3)
        b.prism("timber", sq(0.1), a, c)
    for side in (-1, 1):                                                                      # hand rails
        a = s.W(x + nx * side * 0.85, z + nz * side * 0.85, yd0 + 1.0); c = s.W(cx + nx * side * 0.85, cz + nz * side * 0.85, yd0 + 1.0)
        b.prism("timber", sq(0.04), a, c)
        for k in range(int(Lb // 2.5) + 1):
            f = min(1.0, k * 2.5 / Lb); px, pz = x + dx * f + nx * side * 0.85, z + dz * f + nz * side * 0.85
            bx2, by2, bz2 = s.W(px, pz, yd0)
            b.box("timber", bx2 - 0.04, bx2 + 0.04, by2 - 0.04, by2 + 0.04, bz2, bz2 + 1.0)


def outlet(b, s):
    S = s.S; o = S["outlet"]; x, z = o["at"]; g = s.h(x, z)
    bx, by, bz = s.W(x, z, g)
    # a stone-and-concrete outlet house, 6 x 5 m, set into the toe (its back buried in the face)
    b.box("concrete", bx - 3.0, bx + 3.0, by - 2.5, by + 2.5, bz - 2.5, bz + 3.6)
    P.roof_slabs(b, "roof", 3.4, 0.0, 1.5, 0.06, (bx, by - 2.9, bz + 3.6), (bx, by + 2.9, bz + 3.6))
    for ya, yb in ((by - 2.5, by - 2.3), (by + 2.3, by + 2.5)):
        P.gable_infill(b, "concrete", 3.0, 3.4, 0.0, 1.5, 0.06, (bx, ya, bz + 3.6), (bx, yb, bz + 3.6))
    # its door, on the downstream side (toward the pool)
    px, pz = o["pipe_to"]; ux, uz = px - x, pz - z; L = math.hypot(ux, uz); ux, uz = ux / L, uz / L
    dx_, dy_, _ = s.W(x + ux * 2.55, z + uz * 2.55, g)
    b.box("door", dx_ - 0.6, dx_ + 0.6, dy_ - 0.6, dy_ + 0.6, bz, bz + 2.2)
    # the outlet pipe from the house to the pool, laid down the slope on concrete saddles every 3 m (2026-12-16, punchlist
    # 63: one straight pipe "hanging on the slope" over the concave ground), into a stilling basin at its foot: a concrete
    # box with water standing in it, its lip on the downstream side lower so the flow goes on down the canyon
    ring = [(0.55 * math.cos(2 * math.pi * k / 12), 0.55 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    sx, sz = x + ux * 2.5 + uz * 1.8, z + uz * 2.5 - ux * 1.8
    Lp = math.hypot(px - sx, pz - sz); n = max(2, int(Lp // 3))
    pts = [(sx + (px - sx) * k / n, sz + (pz - sz) * k / n) for k in range(n + 1)]
    ys = [s.h(xx, zz) + 0.75 for xx, zz in pts]
    for k in range(n):
        b.prism("rust_iron", ring, s.W(*pts[k], ys[k]), s.W(*pts[k + 1], ys[k + 1]))
        if 0 < k:
            cx_, cy_, cz_ = s.W(*pts[k], ys[k] - 0.75)
            b.box("concrete", cx_ - 0.5, cx_ + 0.5, cy_ - 0.5, cy_ + 0.5, cz_ - 0.4, cz_ + 0.35)
    gb = s.h(px, pz); cx_, cy_, cz_ = s.W(px + ux * 3.0, pz + uz * 3.0, gb)
    bw, bl = 3.0, 4.0                                   # the basin's half width and half length (along the flow)
    b.box("concrete", cx_ - bw - 0.4, cx_ + bw + 0.4, cy_ - bl - 0.4, cy_ + bl + 0.4, cz_ - 1.6, cz_ - 1.2)   # floor
    for sx_ in (-1, 1):
        b.box("concrete", cx_ + sx_ * bw, cx_ + sx_ * (bw + 0.4), cy_ - bl - 0.4, cy_ + bl + 0.4, cz_ - 1.6, cz_ + 0.4)
    for sy_, top_ in ((-1, 0.4), (1, 0.0)):
        b.box("concrete", cx_ - bw, cx_ + bw, cy_ + sy_ * bl, cy_ + sy_ * (bl + 0.4), cz_ - 1.6, cz_ + top_)
    b.box("window_dark", cx_ - bw, cx_ + bw, cy_ - bl, cy_ + bl, cz_ - 1.25, cz_ - 0.1)   # still dark water


def main():
    o = args()
    kit.reset_scene()
    s = Site(o.heights)
    b = kit.Builder()
    riprap(b, s); crest(b, s); spillway(b, s); tower(b, s); outlet(b, s)
    objs = b.finish("moonlake-dam")
    print("DAM built")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        # the npz's own ground as the preview's floor (a plain plane at the crest would hide everything below it)
        import bmesh, bpy
        H = s.H; bm = bmesh.new(); st = 3
        vs = {(i, j): bm.verts.new(s.W(s.x0 + j, s.z0 + i, float(H[i, j]))) for i in range(0, H.shape[0], st) for j in range(0, H.shape[1], st)}
        for i in range(0, H.shape[0] - st, st):
            for j in range(0, H.shape[1] - st, st):
                bm.faces.new([vs[(i, j)], vs[(i, j + st)], vs[(i + st, j + st)], vs[(i + st, j)]])
        me = bpy.data.meshes.new("site"); bm.to_mesh(me); ob = bpy.data.objects.new("site", me); bpy.context.scene.collection.objects.link(ob)
        wat = bpy.data.materials.new("water"); wat.diffuse_color = (0.1, 0.2, 0.3, 1); wat.use_nodes = True
        wat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.12, 0.2, 1)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(80, -60, s.S["lake"] - s.oy)); w = bpy.context.object; w.scale = (330, 70, 1); w.data.materials.append(wat)
        kit.preview(o.render, ground_z=-40, **(dict(target=(131, 38, -9), dist=90, azimuth=120, elevation=35) if os.environ.get("DAM_VIEW") == "spillway" else dict(target=(-20, 10, -8), dist=230, azimuth=200, elevation=28)))


if __name__ == "__main__":
    main()
