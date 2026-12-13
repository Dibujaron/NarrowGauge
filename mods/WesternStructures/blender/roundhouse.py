"""Frame roundhouse: radial stalls on a turntable, board-and-batten under a corrugated shed roof.

Run: blender -b --factory-startup --python roundhouse.py -- [--stalls 3] [--spacing 20]
         [--r-in 18.5] [--r-out 41.5] [--render out.png] [--fbx out.fbx]

Origin: the turntable's centre at rail head. +Y along the middle stall (or between the two middle
stalls for an even count), X across, Z up. Stall i runs out at angle (i - (n-1)/2) * spacing from +Y.
Each stall is a wedge between radial lines spacing/2 either side of its track: a door in the front
chord (on the turntable side), windows in the back chord, and the two radial end walls. The shed
roof falls from the high front (doors) to the low back wall; the stall roofs meet on the radial
lines, where they share heights, so the roof is one folded surface.
"""
import argparse
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from enginehouse import wall, obox, BATTEN_SPACING, BATTEN_W, BATTEN_T  # noqa: E402,F401


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--stalls", type=int, default=3)
    p.add_argument("--spacing", type=float, default=20.0)   # degrees between stall tracks
    p.add_argument("--r-in", type=float, default=18.5)      # front wall vertices, m from the turntable centre
    p.add_argument("--r-out", type=float, default=41.5)     # back wall vertices
    p.add_argument("--front", type=float, default=7.2)      # eave over the doors
    p.add_argument("--back", type=float, default=5.0)       # eave on the back wall
    p.add_argument("--door-w", type=float, default=3.8)
    p.add_argument("--door-h", type=float, default=5.6)
    p.add_argument("--render")
    p.add_argument("--cam", help="custom view: tx,ty,tz,dist,azimuth,elevation")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def merge(dst, src, M):
    """Move every part of builder src by matrix M into builder dst."""
    for mat, bm in src.parts.items():
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        me = kit.bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        bm.free()
        dst.bm(mat).from_mesh(me)
        kit.bpy.data.meshes.remove(me)
    src.parts = {}


def frame(P, Q, inside):
    """Matrix taking a local wall (x along 0..|PQ|, +y toward `inside`, z up) onto the chord P->Q."""
    P, Q = Vector((*P, 0)), Vector((*Q, 0))
    u = (Q - P).normalized()
    n = Vector((-u.y, u.x, 0))
    if n.dot(Vector((*inside, 0))) < 0:
        n = -n
    M = Matrix.Identity(4)
    for r in range(3):
        M[r][0], M[r][1], M[r][3] = u[r], n[r], P[r]
    return M, (Q - P).length


def slab4(b, mat, top, tk):
    """A thin slab under four top corners (a quad roof panel)."""
    bm = b.bm(mat)
    t = [bm.verts.new(Vector(p)) for p in top]
    d = [bm.verts.new(Vector(p) - Vector((0, 0, tk))) for p in top]
    bm.faces.new(t)
    bm.faces.new(list(reversed(d)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([t[i], d[i], d[j], t[j]])


def build(o):
    b = kit.Builder()
    n, sp = o.stalls, math.radians(o.spacing)
    th = [(i - (n - 1) / 2) * sp for i in range(n)]               # stall track angles from +Y
    edges = [t - sp / 2 for t in th] + [th[-1] + sp / 2]          # radial wall lines
    pol = lambda r, a: (r * math.sin(a), r * math.cos(a))          # noqa: E731
    Ri, Ro, Ef, Eb = o.r_in, o.r_out, o.front, o.back
    half = sp / 2
    di, do = Ri * math.cos(half), Ro * math.cos(half)              # chord distances along a stall's axis

    def zroof(d):
        """Roof underside height at distance d along a stall axis."""
        return Ef + (d - di) * (Eb - Ef) / (do - di)

    # -- front chords: a door on each stall track, swung open toward the turntable
    for t, e0, e1 in zip(th, edges, edges[1:]):
        P, Q = pol(Ri, e0), pol(Ri, e1)
        M, L = frame(P, Q, (math.sin(t), math.cos(t)))
        w = kit.Builder()
        c = L / 2
        wall(w, "y", 0.0, -1, 0.0, L, -0.8, Ef, [(c - o.door_w / 2, c + o.door_w / 2, 0.0, o.door_h)])
        ang = math.radians(100)
        for hinge, sgn in ((c - o.door_w / 2, -1), (c + o.door_w / 2, 1)):
            ux, uy = -sgn * math.cos(ang), -math.sin(ang)
            obox(w, "door", hinge, -0.02, ux, uy, o.door_w / 2, 0.07 * sgn, 0.05, o.door_h - 0.05)
            for zr in (0.6, o.door_h / 2, o.door_h - 0.6):
                obox(w, "door", hinge + ux * 0.1, -0.02 + uy * 0.1, ux, uy, o.door_w / 2 - 0.2, -0.04 * sgn, zr - 0.1, zr + 0.1)
        # stone sill either side of the door, header board over it
        w.box("stone", 0.0, c - o.door_w / 2, -0.25, 0.1, -0.8, 0.2)
        w.box("stone", c + o.door_w / 2, L, -0.25, 0.1, -0.8, 0.2)
        # fascia along the high eave
        w.box("trim", -0.3, L + 0.3, -0.75, -0.7, Ef - 0.05, Ef + 0.25)
        merge(b, w, M)

    # -- back chords: two windows per stall, high
    for t, e0, e1 in zip(th, edges, edges[1:]):
        P, Q = pol(Ro, e0), pol(Ro, e1)
        M, L = frame(P, Q, (-math.sin(t), -math.cos(t)))   # outside is away from the centre
        w = kit.Builder()
        wins = [(L * f - 0.75, L * f + 0.75, 2.0, 3.9) for f in (0.28, 0.72)]
        # local +y must point inside (toward the centre): frame() puts +y along `inside`
        wall(w, "y", 0.0, -1, 0.0, L, -0.8, Eb, wins)
        w.box("stone", 0.0, L, -0.25, 0.1, -0.8, 0.2)
        w.box("trim", -0.3, L + 0.3, -0.5, -0.45, Eb - 0.25, Eb + 0.05)
        merge(b, w, M)

    # -- radial end walls, with the sloped top filled in up to the roof
    Lr = Ro - Ri
    for e, s in ((edges[0], -1), (edges[-1], 1)):
        P, Q = pol(Ri, e), pol(Ro, e)
        inward = (math.sin(e - s * math.pi / 2), math.cos(e - s * math.pi / 2))
        M, L = frame(P, Q, inward)
        w = kit.Builder()
        k = 4
        wins = [(2.5 + i * (L - 5.0) / (k - 1) - 0.7, 2.5 + i * (L - 5.0) / (k - 1) + 0.7, 2.0, 3.8) for i in range(k)]
        wall(w, "y", 0.0, -1, 0.0, L, -0.8, Eb, wins)
        # the sloped part above Eb: wall heights follow the roof (axis distance = r cos(half))
        zf, zb = zroof(Ri * math.cos(half)), zroof(Ro * math.cos(half))
        if zf > Eb + 0.01:
            w.prism("siding", [(0.0, Eb), (0.0, zf), (L, zb + 0.001)], (0, 0, 0), (0, 0.15, 0))
        m = int(L / BATTEN_SPACING)
        for i in range(1, m):
            x = i * L / m
            top = zf + (zb - zf) * x / L - 0.05
            if top > Eb + 0.05:
                w.box("siding", x - BATTEN_W / 2, x + BATTEN_W / 2, -BATTEN_T, 0.0, Eb, top)
        w.box("stone", 0.0, L, -0.25, 0.1, -0.8, 0.2)
        # barge board along the slope
        w.prism("trim", [(-0.03, -0.28), (0.03, -0.28), (0.03, 0.02), (-0.03, 0.02)],
                (-0.7, -0.42, zf + 0.06 + 0.7 * (zf - zb) / L), (L + 0.45, -0.42, zb + 0.06 - 0.45 * (zf - zb) / L))
        merge(b, w, M)
        _ = Lr

    # -- roof: one quad per stall, from the front chord (with overhang) to the back chord
    oh_f, oh_b, oh_s, tk = 0.7, 0.45, 0.4, 0.08
    for i, (t, e0, e1) in enumerate(zip(th, edges, edges[1:])):
        ax_ = Vector((math.sin(t), math.cos(t), 0))
        sd = Vector((math.cos(t), -math.sin(t), 0))   # across the stall, toward e1
        corners = []
        for d in (di - oh_f, do + oh_b):
            hw = d * math.tan(half)
            hw0 = hw + (oh_s if i == 0 else 0.0)
            hw1 = hw + (oh_s if i == n - 1 else 0.0)
            z = zroof(d) + tk + 0.02
            corners.append((ax_ * d - sd * hw0 + Vector((0, 0, z)), ax_ * d + sd * hw1 + Vector((0, 0, z))))
        (fa, fb), (ba, bb) = corners
        slab4(b, "roof", [tuple(fa), tuple(fb), tuple(bb), tuple(ba)], tk)
        # ridge-ish flashing on the fold lines between stalls
        if i > 0:
            a0, a1 = pol(di - oh_f, e0), pol(do + oh_b, e0)
            z0, z1 = zroof(di - oh_f) + tk + 0.04, zroof(do + oh_b) + tk + 0.04
            b.prism("roof", [(-0.15, -0.03), (0.15, -0.03), (0.15, 0.03), (-0.15, 0.03)],
                    (a0[0] / math.cos(half), a0[1] / math.cos(half), z0), (a1[0] / math.cos(half), a1[1] / math.cos(half), z1))
        # smoke jacks: over the engine's stack, about a third of the way back, and one further back
        for d in (di + 7.0, di + 15.0):
            p = ax_ * d
            z = zroof(d) + tk + 0.02
            b.box("siding", p.x - 0.7, p.x + 0.7, p.y - 0.7, p.y + 0.7, z - 0.5, z + 0.9)
            b.cylinder("iron", p.x, p.y, z + 0.9, z + 3.4, 0.32)
            b.cylinder("iron", p.x, p.y, z + 3.5, z + 3.62, 0.55)
            b.cylinder("iron", p.x, p.y, z + 3.4, z + 3.5, 0.08, seg=6)

    # -- a dark cinder floor inside, so the open doors don't show the terrain's grass
    bm = b.bm("stone")
    ring = [pol(Ri - 0.05, e) for e in edges] + [pol(Ro - 0.05, e) for e in reversed(edges)]
    vs = [bm.verts.new((x, y, -0.62)) for x, y in ring]
    bm.faces.new(vs)

    objs = b.finish(f"roundhouse{n}")
    extent = Ro + 1.0
    return objs, dict(stalls=n, spacing=o.spacing, r_in=Ri, r_out=Ro, front=Ef, back=Eb, extent=extent,
                      jack_top=Ef + 3.7)


def main():
    o = args()
    kit.reset_scene()
    objs, d = build(o)
    print("ROUNDHOUSE " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        if o.cam:
            v = [float(c) for c in o.cam.split(",")]
            view = dict(target=tuple(v[:3]), dist=v[3], azimuth=v[4], elevation=v[5])
        else:
            view = dict(target=(0, 28, 3), dist=48, azimuth=200, elevation=22)
        kit.preview(o.render, **view)


if __name__ == "__main__":
    main()
