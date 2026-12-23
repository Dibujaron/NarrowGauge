"""Mount Royal smelter yard pieces: the 2 ft slag line, its slag-pot cars, the slag dump and the copper house.

Run: blender -b --factory-startup --python smelter_yard.py -- --kind track|potcar|pottipped|dump|copperhouse
     [--length 6] [--render out.png] [--fbx out.fbx]

track:       2 ft gauge track on cinders, --length m (default 6). Origin at the rail head on the centreline at one
             end; runs along Y (Unity -Z). Laid end to end in the map and pitched to the line's grade (scenery only:
             not game track).
potcar:      a slag-pot car: a cast-iron bowl in a trunnion cradle on a small four-wheel frame, 2 ft gauge, a crust
             of slag in the bowl. Origin at the rail head, centred; long axis along Y.
pottipped:   the same car with its bowl tipped over on the trunnions to pour (Blender +X side), at the dump's edge.
dump:        the slag dump: a flat-topped heap of dark glassy slag, its top at the origin (where the line runs out on
             it), its sides at the angle of repose down to --sink. Long axis along Y, the tipping face at +Y.
bank:        the slag bank's skin (2026-12-13): a sheet over the bank that tools/pit_dig.py built into the ground (a
             "heap" part), --lift m over the live, carved ground (U&W tools/bank_heights.py writes --heights), tapering
             to 0.12 m at the toe, tucked just under the ground round its edge. Under the 2 ft track a ribbon
             (--rib-half m each side) follows the line just under the tie tops; the floor by it comes from the npz.
             Dull clinker all over (a crust on the flat top, chosen cell by cell, made a staircase once the slag
             was textured, 2026-12-14); trodden cinders on a ribbon under any track that keeps the game's roadbed. Built in world metres about --origin x,z,y: place
             it there at yaw 180 (Blender +X, +Y then fall on world +x, +z; the FBX export mirrors X).
copperhouse: the copper house: a corrugated-iron shed, 24 x 7.5 m, on a timber loading dock at car-floor height along
             a standard-gauge track (+X side, the track's centre at x = 6.0 + 1.75). Origin at the dock's floor level,
             mid-length on the shed's centreline; the walls and dock posts run --sink below.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from mathutils import Vector  # noqa: E402

G2 = 0.61       # 2 ft gauge, rail centres


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", default="track", choices=["track", "potcar", "pottipped", "dump", "bank", "copperhouse"])
    p.add_argument("--heights", help="bank: pit_dig.py --out npz")
    p.add_argument("--origin", help="bank: x,z,y world origin of the model")
    p.add_argument("--lift", type=float, default=0.25)
    p.add_argument("--rib-half", type=float, default=1.6, help="bank: half-width of the ribbon under the 2 ft track")
    p.add_argument("--length", type=float, default=6.0)
    p.add_argument("--sink", type=float, default=6.0)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def frustum(b, mat, c, r0, r1, h, seg=16, rot=None, cap0=True, cap1=True):
    """A truncated cone from radius r0 at c up its axis h to radius r1. rot: function mapping a local offset
    (x, y, z), z along the axis, to world, for tipped bowls."""
    rot = rot or (lambda v: v)
    bm = b.bm(mat)
    lo = [bm.verts.new(Vector(c) + Vector(rot((r0 * math.cos(t), r0 * math.sin(t), 0.0))))
          for t in (2 * math.pi * i / seg for i in range(seg))]
    hi = [bm.verts.new(Vector(c) + Vector(rot((r1 * math.cos(t), r1 * math.sin(t), h))))
          for t in (2 * math.pi * i / seg for i in range(seg))]
    if cap0:
        bm.faces.new(list(reversed(lo)))
    if cap1:
        bm.faces.new(hi)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])


def build_track(o):
    b = kit.Builder()
    L = o.length
    b.box("cinders", -0.9, 0.9, 0.0, L, -0.42, -0.2)                     # cinder bed
    n = int(round(L / 0.6))
    for i in range(n):
        y = (i + 0.5) * L / n
        b.box("timber", -0.6, 0.6, y - 0.09, y + 0.09, -0.24, -0.12)
    for x in (-G2 / 2, G2 / 2):
        b.box("iron", x - 0.03, x + 0.03, 0.0, L, -0.12, 0.0)
    return b.finish("smelter_track2ft")


def car_frame(b):
    b.box("iron", -0.6, 0.6, -1.5, 1.5, 0.35, 0.55)                      # frame
    for y in (-1.6, 1.6):
        b.box("timber", -0.55, 0.55, y - 0.1, y + 0.1, 0.32, 0.6)          # end beams
    for y in (-0.9, 0.9):
        for x in (-G2 / 2, G2 / 2):
            # wheels as short cylinders across the rail (axis X): build a disc as a frustum along X
            frustum(b, "iron", (x - 0.04 if x < 0 else x - 0.04, y, 0.2), 0.2, 0.2, 0.08, seg=12,
                    rot=lambda v: (v[2], v[0], v[1]))
    for s in (-1, 1):                                                     # trunnion cradles
        b.box("iron", s * 0.55 - 0.08, s * 0.55 + 0.08, -0.25, 0.25, 0.55, 1.35)


def build_pot(o, tipped):
    b = kit.Builder()
    car_frame(b)
    # the bowl: ~1 m deep, 1.6 m across the rim, on trunnions across X at z 1.25
    piv = Vector((0, 0, 1.25))
    if tipped:
        a = math.radians(115)            # tipped toward +X about the trunnion axis (Y)
        def rot(v):
            x, y, z = v[0], v[1], v[2] - 0.55            # axis through the trunnions
            return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a) + 0.55)
    else:
        rot = None
    base = piv + Vector((0, 0, -0.55)) if not tipped else piv + Vector((0, 0, -0.55))
    frustum(b, "pot_iron", base, 0.42, 0.78, 1.05, seg=18, rot=rot, cap1=False)
    frustum(b, "pot_iron", base, 0.38, 0.74, 1.01, seg=18, rot=(lambda v: rot((v[0], v[1], v[2] + 0.04))) if rot else
            (lambda v: (v[0], v[1], v[2] + 0.04)), cap0=False, cap1=False)       # the inside wall
    if tipped:
        # a frozen pour below the lip: a lumpy dark cone on the ground beside the car
        frustum(b, "slag", (1.6, 0, -0.4), 0.9, 0.2, 1.1, seg=10)
    else:
        frustum(b, "slag", base, 0.72, 0.72, 0.9, seg=18, cap0=False)            # the crust, 0.15 below the rim
    for s in (-1, 1):                                                             # the bowl's trunnion bosses
        b.box("iron", s * 0.62 - 0.08, s * 0.62 + 0.08, -0.12, 0.12, 1.13, 1.37) if not tipped else None
    return b.finish("smelter_potcar" + ("_tipped" if tipped else ""))


def build_dump(o):
    """A slag dump: a gently lumpy top of trodden cindery crust (the slag line's roadbed, at the origin) and sides of
    dull dark slag at about the angle of repose, rounded over at the rim, in pour lobes, longest on the tipping end
    (+Y). Two materials, so the FBX has two objects (see kit.export_fbx); smooth shaded, so it reads as a heap."""
    random.seed(7)
    b = kit.Builder()
    top_bm, side_bm = b.bm("slag_crust"), b.bm("slag")
    n = 96
    ry, rx = 9.0, 7.0
    drop = o.sink
    run = drop / math.tan(math.radians(33))
    def lobe(t):                                          # pour lobes: many small, bigger on the tipping end
        tip = max(0.0, math.sin(t)) ** 2
        return (0.12 * math.sin(11 * t + 0.4) + 0.08 * math.sin(17 * t + 1.9) + random.uniform(-0.05, 0.05)) * (0.4 + tip) \
            + 0.55 * tip * max(0.0, math.sin(6 * t + 0.3))
    rim, rings = [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        wob = 1.0 + 0.06 * math.sin(3 * t + 0.7) + 0.04 * math.sin(7 * t) + random.uniform(-0.015, 0.015)
        x, y = rx * math.cos(t) * wob, ry * math.sin(t) * wob
        if y > 0:                                         # the tipping end bulges out
            y *= 1.0 + 0.2 * (y / ry) ** 2
        nx, ny = math.cos(t) / rx, math.sin(t) / ry
        L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
        lb = lobe(t)
        # profile out from the rim: rounded shoulder, steep face, a flatter apron at the toe, then below ground
        prof = [(0.0, 0.0), (0.45, -0.18), (1.0, -0.55), (run * 0.55 * (1 + lb), -drop * 0.55),
                (run * 0.95 * (1 + lb), -drop * 0.92), (run * 1.25 * (1 + lb), -drop - 0.6)]
        ring = []
        for k, (d, z) in enumerate(prof):
            jit = random.uniform(-0.12, 0.12) * (1 if 0 < k < len(prof) - 1 else 0)
            ring.append((x + nx * (d + jit), y + ny * (d + jit), z + (random.uniform(-0.04, 0.04) if k == 0 else 0)))
        rings.append(ring)
        rim.append(ring[0])
    # the top: the rim and two inner rings toward the middle, lumpy by a few cm (the roadbed under the track stays level)
    tv = [[top_bm.verts.new(p) for p in rim]]
    for f in (0.66, 0.33):
        tv.append([top_bm.verts.new((p[0] * f, p[1] * f, random.uniform(-0.08, 0.05))) for p in rim])
    c = top_bm.verts.new((0.0, 0.0, 0.0))
    for a_, b_ in zip(tv[:-1], tv[1:]):
        for i in range(n):
            j = (i + 1) % n
            top_bm.faces.new([a_[i], a_[j], b_[j], b_[i]])
    for i in range(n):
        top_bm.faces.new([tv[-1][i], tv[-1][(i + 1) % n], c])
    sv = [[side_bm.verts.new(p) for p in ring] for ring in rings]
    m = len(rings[0])
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            side_bm.faces.new([sv[i][k], sv[j][k], sv[j][k + 1], sv[i][k + 1]])
    objs = b.finish("smelter_dump")
    for ob in objs:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    return objs


def build_bank(o):
    import numpy as np
    D = np.load(o.heights); H, H0, gx, gz, R = D["H"], D["H0"], D["gx"], D["gz"], D["raised"]
    ox, oz, oy = (float(v) for v in o.origin.split(","))
    def grow(m):                                          # one-cell dilation (Blender's Python has no scipy)
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]; return g
    # the outline: smoothed (bank_heights.py SM), the skin crossing the ground where it is 0.5, so the line where they
    # meet is smooth; a tuck cell by cell left a 1 m sawtooth of skin on the ground along the toe (2026-12-14)
    SM = D["SM"] if "SM" in D.files else R.astype(float)
    region = grow(grow(SM > 0.05) | R)
    rows, cols = np.nonzero(grow(region))
    r0, r1, c0, c1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    H, H0, R, region, SM = H[r0:r1, c0:c1], H0[r0:r1, c0:c1], R[r0:r1, c0:c1], region[r0:r1, c0:c1], SM[r0:r1, c0:c1]
    gx, gz = gx[c0:c1], gz[r0:r1]
    rng = np.random.default_rng(3)
    # over the bank: --lift, tapering to 0.12 m at the toe, then across the smoothed outline to 0.12 m under the ground
    lift = np.clip(0.12 + 0.25 * (H - H0), 0.12, o.lift) + rng.uniform(-0.02, 0.02, H.shape)
    t = np.clip((SM - 0.5) / 0.3, -1, 1)
    Z = H + np.where(t >= 0, t * lift, t * 0.12)
    if "T" in D.files:                                    # by the 2 ft track: the floor, taken outright close to it
        T = D["T"][r0:r1, c0:c1]; ok = np.isfinite(T) & R
        TF = D["TF"][r0:r1, c0:c1] if "TF" in D.files else np.zeros(T.shape, bool)
        Z = np.where(ok & TF, T, np.where(ok, np.fmax(Z, T), Z))
    b = kit.Builder()
    side_bm = b.bm("slag")
    vid = {}
    def v(i, j):
        if (i, j) not in vid: vid[i, j] = side_bm.verts.new((float(gx[j] - ox), float(gz[i] - oz), float(Z[i, j] - oy)))
        return vid[i, j]
    n_cell = 0
    for i in range(H.shape[0] - 1):
        for j in range(H.shape[1] - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]       # counter-clockwise seen from above (x east, y north)
            if not all(region[a_] for a_ in q) or not any(SM[a_] > 0.5 for a_ in q): continue
            side_bm.faces.new([v(*a_) for a_ in q]); n_cell += 1   # all slag: a crust chosen cell by cell made a staircase
    # under 2 ft track that keeps the game's roadbed: a ribbon that follows the line exactly, just under the tie tops (the
    # grid dives under it); on the bank's own track (no game roadbed, U&W noroadbed.json) the grid carries the track
    n_rib = 0
    if "RB" in D.files and len(D["RB"]):
        RB, RI, hw = D["RB"], D["RI"], o.rib_half
        top_bm = b.bm("slag_crust")
        for r in np.unique(RI):
            P = RB[RI == r]
            if len(P) < 2: continue
            d = np.gradient(P[:, [0, 2]], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
            nrm = np.c_[-d[:, 1], d[:, 0]]
            row = [[top_bm.verts.new((float(p_[0] + s_ * hw * q[0] - ox), float(p_[2] + s_ * hw * q[1] - oz), float(p_[1] - oy)))
                    for s_ in (-1, 0, 1)] for p_, q in zip(P, nrm)]
            for a_, b_ in zip(row[:-1], row[1:]):
                for k in range(2):
                    top_bm.faces.new([a_[k], a_[k + 1], b_[k + 1], b_[k]]); n_rib += 1
    if not n_rib:
        # no ribbon leaves one mesh, which export_fbx refuses (so the 2026-12-14 smooth bank never reached the pack, found
        # 2026-12-21): a small second piece, buried 0.5 m under the skin at the bank's highest cell
        i, j = np.unravel_index(np.argmax(np.where(R, H - H0, -1)), H.shape)
        x_, y_, z_ = float(gx[j] - ox), float(gz[i] - oz), float(Z[i, j] - oy) - 0.5
        b.bm("slag_crust").faces.new([b.bm("slag_crust").verts.new((x_ + dx, y_ + dy, z_)) for dx, dy in ((-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2))])
    print(f"BANK {n_cell} cells, {n_rib} ribbon quads, {gx[-1] - gx[0]:.0f} x {gz[-1] - gz[0]:.0f} m")
    objs = b.finish("smelter_bank")
    for ob in objs:
        for p_ in ob.data.polygons:                    # an open sheet (and separate ribbon islands): every face up
            if p_.normal.z < 0: p_.flip()
        ob.data.update()
        for poly in ob.data.polygons:
            poly.use_smooth = True
    return objs


def build_copperhouse(o):
    b = kit.Builder()
    L, hy, hx, E, sink = 24.0, 12.0, 3.75, 5.2, o.sink
    tan = math.tan(math.radians(20))
    # the shed: corrugated iron on a footing, gable roof
    b.box("flue_stone", -hx - 0.1, hx + 0.1, -hy - 0.1, hy + 0.1, -sink, 0.05)
    for s in (-1, 1):
        x0, x1 = sorted((s * hx, s * (hx - 0.12)))
        b.box("rust_iron", x0, x1, -hy, hy, 0.05, E)
    for ey, d in ((-hy, 1), (hy, -1)):
        ya, yb = sorted((ey, ey + d * 0.12))
        b.box("rust_iron", -hx + 0.12, hx - 0.12, ya, yb, 0.05, E)
        b.prism("rust_iron", [(-hx, E), (hx, E), (0, E + hx * tan - 0.03)], (0, ya, 0), (0, yb, 0))
    ridge = E + hx * tan
    for s in (-1, 1):
        x0 = s * (hx + 0.45)
        prof = [(x0, E - 0.45 * tan), (0, ridge + 0.02), (0, ridge + 0.12), (x0, E - 0.45 * tan + 0.1)]
        if s > 0:
            prof = prof[::-1]
        b.prism("roof", prof, (0, -hy - 0.4, 0), (0, hy + 0.4, 0))
    # sliding doors on the dock side (+X), a small door on the back
    for y in (-6.0, 0.0, 6.0):
        b.box("door", hx - 0.02, hx + 0.08, y - 1.5, y + 1.5, 0.05, 3.2)
        b.box("iron", hx + 0.02, hx + 0.12, y - 2.4, y + 2.4, 3.25, 3.35)   # door rail
    b.box("door", -hx - 0.08, -hx + 0.02, -1.0, 1.0, 0.05, 2.4)
    for y in (-9.0, -3.0, 3.0, 9.0):
        b.box("window_dark", hx - 0.01, hx + 0.03, y - 0.5, y + 0.5, 3.6, 4.4)
    # the dock: car-floor height is the origin; 2.5 m wide along +X; posts down to -sink
    dx0, dx1 = hx, hx + 2.5
    b.box("deck", dx0, dx1, -hy - 3.0, hy + 3.0, -0.22, 0.0)
    b.box("timber", dx1 - 0.02, dx1 + 0.12, -hy - 3.0, hy + 3.0, -0.6, 0.0)           # nosing / fascia
    for i in range(11):
        y = -hy - 3.0 + i * (L + 6.0) / 10
        for x in (dx0 + 0.3, dx1 - 0.15):
            b.box("timber", x - 0.13, x + 0.13, y - 0.13, y + 0.13, -sink, -0.22)
    # steps down from the dock's ends
    for ey, d in ((-hy - 3.0, -1), (hy + 3.0, 1)):
        for k in range(5):
            z = -0.2 * (k + 1)
            ya, yb = sorted((ey + d * 0.3 * k, ey + d * 0.3 * (k + 1)))
            b.box("deck", dx0 + 0.3, dx1 - 0.3, ya, yb, z - 0.05, z)
    # a few copper pigs stacked on the dock
    for j, y in enumerate((-hy - 1.8, hy + 1.6)):
        for k in range(4):
            b.box("copper", dx0 + 0.5, dx0 + 1.4, y - 0.6 + 0.0, y + 0.6, 0.12 * k, 0.12 * k + 0.11)
    return b.finish("smelter_copperhouse")


def main():
    o = args()
    kit.reset_scene()
    k = o.kind
    objs = (build_track(o) if k == "track" else build_pot(o, False) if k == "potcar" else build_pot(o, True)
            if k == "pottipped" else build_dump(o) if k == "dump" else build_bank(o) if k == "bank" else build_copperhouse(o))
    print(f"YARD kind={k}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        d = {"track": 8, "potcar": 7, "pottipped": 7, "dump": 70, "bank": 300, "copperhouse": 35}[k]
        kit.preview(o.render, target=(0, 0, 0.8 if d < 10 else 1), dist=d, azimuth=-50, elevation=25)


main()
