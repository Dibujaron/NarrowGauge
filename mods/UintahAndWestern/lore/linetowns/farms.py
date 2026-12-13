"""Farmland of the Uinta Basin, about 1900-1930: irrigated fields on the section grid, section-line roads, poplar
windbreaks and farmsteads, around Roosevelt, the Uinta bottoms at Fort Duchesne, Myton's bench and the Ashley Valley.
usage (from the mod folder): python lore/linetowns/farms.py [--only ro,fd,my,av,du,tb,lf] [--write]
Draws lore/linetowns/farms-<code>.jpg; with --write puts objects 'lt-farm-<code>-*' into Data/Map.json in one write.

Author, 2026-12-13: "I'd like to model the farmland, too; too much boring flat desert in this map".

Where: the fetched land cover (ESA WorldCover, in the tiles' RBIO) already marks the real irrigated land as Crops,
and the modern towns as Built, around the basin towns; in game both draw as plain dirt, so the farm country reads as
desert. Today's pattern is modern too (centre pivots, sprawl). So the tiles only say WHERE the farms are: a 40 m cell
is farm country if most of it is Crops, Built or Grass, it is level, on the live tiles, and in a district. On that
land this script lays its own 1900s pattern, as land-cover masks over the tiles (no terrain rebuild):

- the General Land Office grid, true north (the game's z): quarter-quarter sections (40 acres, 402 m) where at
  least 55% of the block is farm country, each split into one, two or four fields;
- a crop per field: alfalfa and hay (Grass), small grain (Crops), pasture (Grass with sage at the edges is left as
  the ground's own), fresh plowing (Dirt). Fields stop 3 m short of their lines, so the fence rows show as the
  ground's own cover between them;
- section-line roads (dirt, the road builtin) on the mile and half-mile lines through farm country, cut where they
  would run along a track or into a creek's bed; level crossings where they cross;
- poplar windbreaks (land cover Trees: poplars only on our map) along some roads and field lines;
- farmsteads (house, barn, sheds) at road frontage, about one to every two blocks.

How the ground paints (decompiled 2026-12-13, sharedassets5 SplatMap graph and BiomePalette.Default): Crops is
half-strength Grass (weights 0, 0, 0.5, 0) and has no texture of its own; desert.json repaints the game's grass
slots as sage-tinted dirt. So fields read by contrast (sage Grass and Crops against buff Dirt and Bare) and by their
lines, poplars and buildings, not by a crop-green. A greener field needs the grass slots retinted in desert.json,
which also tints the sage country: the author's call (lore/buildings.md, scenery to-do).

Towns are left out (their own scripts lay yards): each district lists the boxes to keep clear.
"""
import sys, os, json, math, argparse, random, zlib
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); ap.add_argument('--only', default='')
a = ap.parse_args()
M = load_map()
GRASS, CROPS, DIRT, BUILT, TREES = 30, 70, 22, 80, 50
ALFALFA, GRAIN = 71, 72                              # Crops variants: own ground layers in desert.json cropGround
QQ = 402.336                                                    # a quarter-quarter section (1/4 mile), m
CELL = 10.0

# districts: name, box (x0, z0, x1, z1), keep-clear boxes (towns), grid origin (a section corner near the town)
DISTRICTS = {
    'ro': ('Roosevelt farms', (2500, 8000, 10500, 14000), [(5700, 11380, 6480, 11980)], (6200.0, 11650.0)),
    'fd': ('Uinta bottoms', (13500, 7500, 22000, 12500), [(17000, 9850, 17720, 10520)], (17580.0, 10440.0)),
    'my': ('Myton bench', (-4500, -4500, 4500, 4500), [(-900, -700, 700, 700), (-480, -1000, -40, -690)], (-125.0, 18.5)),   # town; engine terminal and south ladder (Myton session, 2026-12-13)
    'av': ('Ashley Valley', (37500, 21000, 48500, 34500), [(44700, 28780, 45480, 29580)], (44981.5, 29095.0)),   # Vernal (lore/vernal/town, re-laid on the reroute)
    # branch farmland (2026-12-13): shown from the start (the land was farmed before the railroad came); the branch towns'
    # sites are kept clear (450 m round each station point) for when they are built with their stages
    'du': ('Duchesne bottoms', (-31500, -6500, -6000, 1500), [(-17978.8, -3169.4, -17078.8, -2269.4), (-29404, -3906, -28504, -3006)], (-17528.8, -2719.4)),   # Bridgeland, Theodore
    'tb': ('Tabiona valley', (-61000, 12000, -49000, 26000), [(-55472, 17332, -54572, 18232), (-60147, 22852, -59247, 23752)], (-55022.0, 17782.0)),   # Tabiona, Hanna
    'lf': ('Lake Fork', (-30500, 4000, -9500, 26000), [(-13726, 8841, -12826, 9741), (-19502, 17883, -18602, 18783), (-28178, 22297, -27278, 23197)], (-19052.0, 18333.0)),   # Upalco, Altamont, Mountain Home
}

T = Scene('lt-farm-probe', (0, 0, 1, 1), M=M).ground.T     # the live tiles (rrterrain.Terrain)

# the map's rivers (river builtins that aren't in the creek traces, e.g. the Duchesne at Myton): centreline points
# every ~2 m with their half-widths, so fields and roads keep off the bed and its banks
_RV = []
for k_, o_ in M['objects'].items():
    if o_.get('kind') == 'Builtin' and o_.get('builtinId') == 'river' and not k_.startswith(('creek-', 'bcreek-')):
        org_ = np.array(o_.get('position', [0, 0, 0]))
        q_ = np.array([[*(np.array(v['position']) + org_)[[0, 2]], v.get('width', 10.0) / 2] for v in o_['params']['points'].values()])
        L_ = np.r_[0, np.cumsum(np.hypot(*np.diff(q_[:, :2], axis=0).T))]; ss_ = np.arange(0, L_[-1], 2.0)
        _RV.append(np.c_[np.interp(ss_, L_, q_[:, 0]), np.interp(ss_, L_, q_[:, 1]), np.interp(ss_, L_, q_[:, 2])])
RIVER = np.vstack(_RV) if _RV else np.zeros((0, 3)); RTREE = cKDTree(RIVER[:, :2]) if len(RIVER) else None
def river_gap(xz):
    """Distance from points to the nearest river's edge (negative: in the water)."""
    xz = np.atleast_2d(xz)
    if RTREE is None: return np.full(len(xz), np.inf)
    d, i = RTREE.query(xz); return d - RIVER[i, 2]

def sample_grid(x0, z0, x1, z1):
    """Height, land cover and on-tile mask on a CELL grid over the box (cell centres)."""
    xs = np.arange(x0 + CELL / 2, x1, CELL); zs = np.arange(z0 + CELL / 2, z1, CELL)
    H = np.full((len(zs), len(xs)), np.nan); B = np.zeros((len(zs), len(xs)), np.uint8)
    for tx in range(int(x0 // T.size), int(x1 // T.size) + 1):
        for ty in range(int(z0 // T.size), int(z1 // T.size) + 1):
            if (tx, ty) not in T.tiles: continue
            mx = (xs >= tx * T.size) & (xs < (tx + 1) * T.size); mz = (zs >= ty * T.size) & (zs < (ty + 1) * T.size)
            if not mx.any() or not mz.any(): continue
            t = T.tile(tx, ty); n = t['height'].shape[0]; nb = t['bio'].shape[0]
            ci = np.round((xs[mx] - tx * T.size) / T.size * (n - 1)).astype(int); ri = np.round((zs[mz] - ty * T.size) / T.size * (n - 1)).astype(int)
            H[np.ix_(mz, mx)] = t['height'][np.ix_(ri, ci)]
            cb = np.clip(((xs[mx] - tx * T.size) / T.size * nb).astype(int), 0, nb - 1); rb = np.clip(((zs[mz] - ty * T.size) / T.size * nb).astype(int), 0, nb - 1)
            B[np.ix_(mz, mx)] = t['bio'][np.ix_(rb, cb)]
    return xs, zs, H, B

def rects(G):
    """Cover the True cells of a boolean grid with rectangles (runs along x, grown down while the same run repeats)."""
    out = []; open_ = {}
    for i, row in enumerate(G):
        runs = []
        if row.any():
            idx = np.flatnonzero(row); sp = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
            runs = [(r[0], r[-1]) for r in sp if len(r) >= 2]
        nxt = {}
        for r in runs: nxt[r] = open_.pop(r) if r in open_ else i
        for r, i0 in open_.items(): out.append((r, i0, i - 1))
        open_ = nxt
    for r, i0 in open_.items(): out.append((r, i0, len(G) - 1))
    return [(a, b, i0, i1) for (a, b), i0, i1 in out if i1 - i0 >= 1]

def merge_legs(S, n0):
    """Join the tree bands S.trees_[n0:] (one street_trees call, in order) where a leg continues the last one straight on."""
    legs = S.trees_[n0:]; out = []
    for t in legs:
        if out:
            p = out[-1]
            if np.hypot(*(t['a'] - p['b'])) < 0.5 and abs((t['yaw'] - p['yaw'] + 180) % 360 - 180) < 1.0:
                b = t['b']; a_ = p['a']; L = float(np.hypot(*(b - a_))); u = (b - a_) / L; nn = np.array([u[1], -u[0]]) * p['width'] / 2
                out[-1] = dict(p, b=b, L=L, poly=np.array([a_ - nn, b - nn, b + nn, a_ + nn])); continue
        out.append(t)
    S.trees_[n0:] = out

def run(code):
    name, box, keep, org = DISTRICTS[code]
    S = Scene(f'lt-farm-{code}', box, M=M); S.prefix_name = name
    rng = random.Random(zlib.crc32(code.encode()))
    x0, z0, x1, z1 = box
    xs, zs, H, B = sample_grid(x0, z0, x1, z1)
    X, Z = np.meshgrid(xs, zs)
    on = np.isfinite(H)
    # level: the ground within 2% over 40 m (smoothed), and not in a gully
    Hf = np.where(on, H, np.nanmean(H))
    gz, gx = np.gradient(ndimage.uniform_filter(Hf, 5), CELL); slope = np.hypot(gx, gz)
    level = slope < 0.025
    farmish = np.isin(B, (CROPS, BUILT, GRASS))
    farm = ndimage.uniform_filter(farmish.astype(float), 12) > 0.35        # a good share of a 120 m neighbourhood
    dtrack = S.track.dist(np.c_[X.ravel(), Z.ravel()])[0].reshape(X.shape)
    dcreek = np.minimum(S.creek_gap(np.c_[X.ravel(), Z.ravel()]), river_gap(np.c_[X.ravel(), Z.ravel()]) - 12.0).reshape(X.shape)
    clear = np.ones_like(on)
    for (kx0, kz0, kx1, kz1) in keep: clear &= ~((X > kx0) & (X < kx1) & (Z > kz0) & (Z < kz1))
    land = on & level & farm & clear & (dcreek > 3.0)
    usable = on & level & clear & (dcreek > 3.0) & (dtrack > 12.0)        # a farmed block is fielded wall to wall
    # the section grid through the origin corner, blocks of a quarter-quarter
    gx0 = org[0] + math.floor((x0 - org[0]) / QQ) * QQ; gz0 = org[1] + math.floor((z0 - org[1]) / QQ) * QQ
    bx = np.arange(gx0, x1, QQ); bz = np.arange(gz0, z1, QQ)
    blocks = []
    for X0 in bx:
        for Z0 in bz:
            m = (X >= X0) & (X < X0 + QQ) & (Z >= Z0) & (Z < Z0 + QQ)
            if m.sum() == 0: continue
            if land[m].mean() >= 0.45: blocks.append((X0, Z0))
    CROP = [(ALFALFA, 'Alfalfa', 0.38), (GRAIN, 'Small grain', 0.32), (GRASS, 'Pasture', 0.12), (DIRT, 'Plowed', 0.18)]
    def pick():
        r = rng.random(); acc = 0
        for b_, nm, p in CROP:
            acc += p
            if r < acc: return b_, nm
        return CROP[0][:2]
    nf = 0; field_lines = []
    for (X0, Z0) in blocks:
        k = rng.random()
        if k < 0.3: parts = [(0, 0, 1, 1)]
        elif k < 0.55: parts = [(0, 0, 0.5, 1), (0.5, 0, 1, 1)]
        elif k < 0.8: parts = [(0, 0, 1, 0.5), (0, 0.5, 1, 1)]
        else: parts = [(0, 0, 0.5, 0.5), (0.5, 0, 1, 0.5), (0, 0.5, 0.5, 1), (0.5, 0.5, 1, 1)]
        for (u0, v0, u1, v1) in parts:
            fx0, fz0, fx1, fz1 = X0 + u0 * QQ + 3, Z0 + v0 * QQ + 3, X0 + u1 * QQ - 3, Z0 + v1 * QQ - 3
            if u1 - u0 < 1 or v1 - v0 < 1: field_lines.append((fx0, fz0, fx1, fz1))
            m = (X >= fx0) & (X < fx1) & (Z >= fz0) & (Z < fz1)
            ii = np.flatnonzero(m.any(axis=1)); jj = np.flatnonzero(m.any(axis=0))
            if not len(ii) or not len(jj): continue
            sub = usable[ii[0]:ii[-1] + 1, jj[0]:jj[-1] + 1]
            if sub.mean() < 0.3: continue
            biome, label = pick()
            if sub.mean() > 0.92 and dtrack[m].min() > 12.0 and dcreek[m].min() > 3.0:
                sub = np.ones_like(sub)                         # a clean field: one rectangle
            else:                                              # ragged: smooth it to whole 30 m bites first
                sub = ndimage.binary_opening(ndimage.binary_closing(sub, np.ones((3, 3))), np.ones((3, 3))) & usable[ii[0]:ii[-1] + 1, jj[0]:jj[-1] + 1]
                sub = ndimage.binary_opening(sub, np.ones((3, 3)))
            for (ja, jb, ia, ib) in rects(sub):
                xa, xb = xs[jj[0] + ja] - CELL / 2, xs[jj[0] + jb] + CELL / 2; za, zb = zs[ii[0] + ia] - CELL / 2, zs[ii[0] + ib] + CELL / 2
                S.trees([((xa + xb) / 2, za), ((xa + xb) / 2, zb)], xb - xa, label, folder='Fields', clear=0.0, biome=biome)
                S.trees_[-1]['fill'] = True
            nf += 1
    # section-line roads: mile and half-mile lines with farm blocks on at least one side, cut along tracks and creeks
    bset = set((round(bx_, 1), round(bz_, 1)) for bx_, bz_ in blocks)
    def farmed(X0, Z0): return (round(X0, 1), round(Z0, 1)) in bset
    roads = 0
    def road_line(P0, P1, key, nm):
        nonlocal roads
        L = np.hypot(*(np.subtract(P1, P0))); n = int(L // 5) + 1
        Q = np.array(P0) + (np.subtract(P1, P0))[None, :] * np.linspace(0, 1, n)[:, None]
        try: ok_tile = np.array([np.isfinite(S.ground.h(*q)) for q in Q])
        except Exception: ok_tile = np.array([((int(q[0] // T.size), int(q[1] // T.size)) in T.tiles) for q in Q])
        dt = S.track.dist(Q)[0]; cg = np.minimum(S.creek_gap(Q), river_gap(Q) - 10.0)
        good = ok_tile & (cg > 7.0)
        for (kx0, kz0, kx1, kz1) in keep: good &= ~((Q[:, 0] > kx0 - 20) & (Q[:, 0] < kx1 + 20) & (Q[:, 1] > kz0 - 20) & (Q[:, 1] < kz1 + 20))
        near = dt < 10.0                                          # short runs near track are crossings; long ones run along it
        if near.any():
            idx = np.flatnonzero(near)
            for r in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
                if len(r) * 5 > 20: good[max(r[0] - 4, 0):r[-1] + 5] = False
        idx = np.flatnonzero(good)
        if not len(idx): return
        for r in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
            if len(r) * 5 < 120: continue
            pts = [tuple(Q[r[0]]), tuple(Q[r[-1]])]
            S.street(f'{key}-{roads}', nm, pts, 6.0, folder='Roads', ends=(4.0, 4.0)); roads += 1
    SEC = 2 * QQ                                               # half-mile lines
    for gxL in np.arange(gx0, x1, SEC):                        # north-south roads
        zs_ = [Z0 for Z0 in bz if farmed(gxL, Z0) or farmed(gxL - QQ, Z0)]
        if not zs_: continue
        zs_.sort(); runs = np.split(np.array(zs_), np.flatnonzero(np.diff(zs_) > QQ * 1.5) + 1)
        for r in runs:
            if len(r) >= 2: road_line((gxL, r[0]), (gxL, r[-1] + QQ), 'ns', 'Section road')
    for gzL in np.arange(gz0, z1, SEC):                        # east-west roads
        xs_ = [X0 for X0 in bx if farmed(X0, gzL) or farmed(X0, gzL - QQ)]
        if not xs_: continue
        xs_.sort(); runs = np.split(np.array(xs_), np.flatnonzero(np.diff(xs_) > QQ * 1.5) + 1)
        for r in runs:
            if len(r) >= 2: road_line((r[0], gzL), (r[-1] + QQ, gzL), 'ew', 'Section road')
    # trim fields off the roads: drop field rectangles' cells under a road (rebuild the touched ones)
    if S.streets:
        SP = np.array([(*S.at(k_, v)[0], st['width'] / 2) for k_, st in S.streets.items() for v in np.arange(0, st['s'][-1], 3.0)])
        stree = cKDTree(SP[:, :2])
        keep_t = []
        for t_ in S.trees_:
            poly = t_['poly']; c_ = poly.mean(0); rad = np.hypot(*(poly[0] - c_))
            if not stree.query_ball_point(c_, rad + 8.0): keep_t.append(t_); continue
            # split this rectangle on a 5 m grid without the road band
            xa, za = poly.min(0); xb, zb = poly.max(0)
            gx_ = np.arange(xa + 2.5, xb, 5.0); gz_ = np.arange(za + 2.5, zb, 5.0)
            GX, GZ = np.meshgrid(gx_, gz_); d_, j_ = stree.query(np.c_[GX.ravel(), GZ.ravel()])
            okc = (d_ - SP[j_, 2] > 0.5).reshape(GX.shape)
            if okc.all(): keep_t.append(t_); continue           # the road runs in the gap between fields: leave it whole
            for (ja, jb, ia, ib) in rects(okc):
                xa2, xb2 = gx_[ja] - 2.5, gx_[jb] + 2.5; za2, zb2 = gz_[ia] - 2.5, gz_[ib] + 2.5
                keep_t.append(dict(t_, a=np.array([(xa2 + xb2) / 2, za2]), b=np.array([(xa2 + xb2) / 2, zb2]), L=zb2 - za2, width=xb2 - xa2,
                                   poly=np.array([[xa2, za2], [xb2, za2], [xb2, zb2], [xa2, zb2]])))
        S.trees_ = keep_t
    # farmsteads: at road frontage, about one per two blocks
    nfs = 0
    for k_, st in S.streets.items():
        L = st['s'][-1]
        for v in np.arange(rng.uniform(40, 200), L - 40, QQ * rng.uniform(0.8, 1.4)):
            if rng.random() > 0.7: continue
            p_, d_ = S.at(k_, v); left = np.array([-d_[1], d_[0]]); sd = rng.choice([-1, 1])
            C = p_ + left * sd * (st['width'] / 2 + 16); n = -left * sd
            got = ranch(S, C, n, rng, label='Farm', folder='Farmsteads', barns=rng.choice([1, 2]))
            nfs += bool(got[0])
    # windbreaks: poplars along about a third of the road sides, and along some field lines
    for k_, st in list(S.streets.items()):
        for side in ('L', 'R'):
            if rng.random() < 0.33:
                n0 = len(S.trees_); S.street_trees(k_, side, 0.0, st['s'][-1], width=4.0, label='Windbreak poplars')
                merge_legs(S, n0)
    S.props = [p for p in S.props if p is not None]
    return S, dict(blocks=len(blocks), fields=nf, roads=roads, farmsteads=nfs, farm_km2=float(land.sum() * CELL * CELL / 1e6))


SCENES = {}
for code in DISTRICTS:
    if a.only and code not in a.only.split(','): continue
    S, st = run(code)
    probs = S.check()
    print(f"== {S.prefix_name} (lt-farm-{code}): farm country {st['farm_km2']:.1f} km2, {st['blocks']} blocks, {st['fields']} fields, "
          f"{st['roads']} road pieces, {st['farmsteads']} farmsteads; {len(S.props)} props, {len(S.trees_)} masks")
    for p in probs[:30]: print('   PROBLEM:', p)
    if len(probs) > 30: print(f'   ... {len(probs) - 30} more')
    SCENES[code] = (S, probs)
    draw(S, os.path.join(HERE, f'farms-{code}.jpg'), f'{S.prefix_name}: fields (light green alfalfa and pasture, gold grain, brown plowed), '
         'poplars dark green, section roads tan, farmsteads')

if a.write:
    bad = sum(len(p) for _, p in SCENES.values())
    if bad: sys.exit(f'not written: {bad} problems')
    mp = os.path.join(ROOT, 'Data', 'Map.json'); Mw = json.load(open(mp, encoding='utf-8'))
    O = Mw['objects']; Fo = Mw.setdefault('folders', {}); n = 0
    for code, (S, _) in SCENES.items():
        def _on(t):
            try: S.ground.h(*((t['a'] + t['b']) / 2)); return True
            except FileNotFoundError: return False
        n0 = len(S.trees_); S.trees_ = [t for t in S.trees_ if _on(t)]      # a long windbreak whose middle falls off the tiles
        if len(S.trees_) < n0: print(f'   {n0 - len(S.trees_)} masks dropped: their middle is off the terrain tiles')
        objs, folders = S.objects(); pre = S.prefix + '-'
        O = dict([(k, v) for k, v in O.items() if not k.startswith(pre)] + list(objs.items())); n += len(objs)
        for k in [k for k in Fo if k == f'F{S.prefix}' or k.startswith(f'F{S.prefix}-')]: del Fo[k]
        Fo.update(folders)
    Mw['objects'] = O
    tmp = mp + '.tmp'; json.dump(Mw, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, mp)
    print(f'{mp}: wrote {n} objects')
