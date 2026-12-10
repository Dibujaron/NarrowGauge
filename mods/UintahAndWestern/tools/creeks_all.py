"""Trace every watercourse in the fetched corridor that drains more than --area km2, on the game's
natural ground (the pre-carve tiles), and put its water in the game.

Not a hand list (author, 2026-12-09: Nine Mile Creek "and any other reasonable watercourses"). The
channels come from the same 10 m drainage the optimizer prices (cost.Washes: priority-flood, D8 on
the pre-carve ground), so the water in the map and the creeks the line is priced against are the
same channels. A channel's area is the larger of the corridor's own and the 30 m DEM's whole basin
(the corridor's tiles don't hold the big creeks' basins).

Each channel is followed downstream from its head until it meets one already traced (a confluence)
or leaves the tiles. Points every --step m drop to the lowest ground within 8 m, heights never rise
downstream, width grows with drainage area (--width-at: width at 10 km2, +3 m per tenfold).

Writes:
  Data/Map.json            one 'river' builtin per trace, ids creek-NNN (old creek-* replaced)
  lore/terrain-survey/creeks/creek-NNN.npy   x, water y, z, width, area km2 per point (cost.py
                           prices the line's crossings from these)
usage: python tools/creeks_all.py [--area 5] [--dry]
"""
import argparse, glob, hashlib, json, math, os, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey'))
import cost
import numba as nb

ap = argparse.ArgumentParser()
ap.add_argument('--area', type=float, default=5.0, help='km2: channels draining more than this get water (author, 2026-12-10: "more water than less ... assume it just rained a lot")')
ap.add_argument('--min-len', type=float, default=400.0, help='m: shorter traces (stubs at the tiles edge) dropped')
ap.add_argument('--step', type=float, default=40.0)
ap.add_argument('--valley-depth', type=float, default=1.0, help='m: the ground this far above the bed on both sides ...')
ap.add_argument('--valley-reach', type=float, default=240.0, help='... somewhere within this many m, or the reach is dropped (no channel: a flat)')
ap.add_argument('--max-points', type=int, default=12, help='points per river object in the map (longer creeks are split)')
ap.add_argument('--width-at', type=float, default=14.0, help='river width (m) at 10 km2; +3 m per tenfold of area. The game carves a bed width-10 m wide plus 6 m falloff')
ap.add_argument('--dry', action='store_true', help="don't write the map")
ap.add_argument('--map-only', action='store_true', help='rewrite the map from the saved traces (PREFIX-*.npy), clipped to Terrain.json; no tracing')
ap.add_argument('--prefix', default='creek', help='object ids PREFIX-..., traces in cost.CREEKS (UW_CREEKS); only PREFIX- objects are replaced (branches: bcreek)')
ap.add_argument('--avoid', nargs='*', default=[], help='trace folders whose creeks are already in the map: channels within 150 m of them are left out')
a = ap.parse_args()
TILES = {(t['x'], t['y']) for t in json.load(open(os.path.join(ROOT, 'Terrain', 'Terrain.json')))['tiles']}
def on_ground(q):
    """Runs of a creek on tiles the map has (Terrain.json): after tools/trim_tiles.py, water past the
    kept ground hung over the void (2026-12-10: 83 creeks partly, 19 wholly off it). The traces
    (.npy, which the optimizer prices) stay whole; only the map's river objects stop at the edge.
    Yields (run, first piece number) so piece ids stay distinct."""
    global n_off
    ok = np.array([(int(x // cost.TILE), int(z // cost.TILE)) in TILES for x, z in zip(q[:, 0], q[:, 2])])
    n_off += int((~ok).sum())
    k = 0
    for r0, r1 in zip(*[np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]) == v) for v in (1, -1)]):
        if r1 - r0 >= 2: yield q[r0:r1], k; k += 1000

def write_map(out, save=True):
    global n_off
    n_off = 0
    mp = os.path.join(ROOT, 'Data', 'Map.json'); d = json.load(open(mp, encoding='utf-8')); objs = d.setdefault('objects', {})
    for kk in [kk for kk in objs if kk.startswith(P_)]: del objs[kk]
    n_obj = 0; pieces = []
    for i, q in enumerate(out):
        cid = P_ + '%03d' % i
        if save: np.save(os.path.join(cd, cid + '.npy'), q)
        # in the map, short pieces (--max-points, overlapping by a point) with hashed ids, written in id
        # order. The game puts every river segment's two terrain modifiers into an AABB tree
        # (Core.AABBTree) that never rebalances and inserts recursively; pieces loaded in order along a
        # creek built it ~2,040 deep and the game died of a native stack overflow on load (2026-12-10,
        # twice: 109 whole creeks, then 151 pieces of 150 points), as the track did before 6001d8c.
        # 12-point pieces in hashed order: ~83 deep in simulation (the Duchesne alone is ~175 and loads).
        for q, pc0 in on_ground(q):
         for pc, j0 in enumerate(range(0, len(q) - 1, a.max_points - 1), pc0):
            qq = q[j0:j0 + a.max_points]; points = {}
            for j, (x, y, z, w, _) in enumerate(qq):
                nx = q[min(j0 + j + 1, len(q) - 1)]; pv = q[max(j0 + j - 1, 0)]
                yaw = math.degrees(math.atan2(nx[0] - pv[0], nx[2] - pv[2])) % 360
                points['p%03d' % j] = {'position': [round(x, 2), round(y, 2), round(z, 2)], 'rotation': [0.0, round(yaw, 3), 0.0], 'width': round(float(w), 2)}
            key = P_ + hashlib.sha1(('%s-%d' % (cid, pc)).encode()).hexdigest()[:10]
            pieces.append((key, {'kind': 'Builtin', 'builtinId': 'river', 'position': [0.0, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0],
                                 'params': {'points': points, 'yOffset': -0.5, 'extendStart': False, 'extendEnd': False}}))
            n_obj += 1
    for k_, v_ in sorted(pieces): objs[k_] = v_
    json.dump(d, open(mp, 'w', encoding='utf-8', newline='\n'), indent=2)
    print(f'wrote {len(out)} creeks (clipped to the terrain in Terrain.json: {n_off} points off it) as {n_obj} river objects to {mp} and {cd}')

if a.map_only:                                        # the map's river objects from the saved traces (after a trim)
    cd = cost.CREEKS; P_ = a.prefix + '-'
    write_map([np.load(f) for f in sorted(glob.glob(os.path.join(cd, P_ + '*.npy')))], save=False); sys.exit()

@nb.njit(cache=True)
def flood(Z):
    """Priority-flood pit filling (as cost._flood_d8), returning the filled surface."""
    h, w = Z.shape; n = h * w
    F = Z.copy(); closed = np.zeros(n, np.uint8)
    hv = np.empty(n, np.float64); hi = np.empty(n, np.int64); hn = 0
    di = np.array([-1, -1, -1, 0, 0, 1, 1, 1]); dj = np.array([-1, 0, 1, -1, 1, -1, 0, 1])
    for r in range(h):
        for c in range(w):
            if not (F[r, c] == F[r, c]): closed[r * w + c] = 1; continue
            edge = r == 0 or c == 0 or r == h - 1 or c == w - 1
            if not edge:
                for k in range(8):
                    v = F[r + di[k], c + dj[k]]
                    if not (v == v): edge = True; break
            if edge:
                closed[r * w + c] = 1
                i = hn; hn += 1; hv[i] = F[r, c]; hi[i] = r * w + c
                while i > 0:
                    p = (i - 1) // 2
                    if hv[p] <= hv[i]: break
                    hv[p], hv[i] = hv[i], hv[p]; hi[p], hi[i] = hi[i], hi[p]; i = p
    while hn > 0:
        zc = hv[0]; ic = hi[0]
        hn -= 1; hv[0] = hv[hn]; hi[0] = hi[hn]; i = 0
        while True:
            l = 2 * i + 1; rr = l + 1; m = i
            if l < hn and hv[l] < hv[m]: m = l
            if rr < hn and hv[rr] < hv[m]: m = rr
            if m == i: break
            hv[m], hv[i] = hv[i], hv[m]; hi[m], hi[i] = hi[i], hi[m]; i = m
        r = ic // w; c = ic % w
        for k in range(8):
            r2 = r + di[k]; c2 = c + dj[k]
            if r2 < 0 or c2 < 0 or r2 >= h or c2 >= w: continue
            j = r2 * w + c2
            if closed[j]: continue
            closed[j] = 1
            if F[r2, c2] <= zc + 1e-3: F[r2, c2] = zc + 1e-3
            i = hn; hn += 1; hv[i] = F[r2, c2]; hi[i] = j
            while i > 0:
                p = (i - 1) // 2
                if hv[p] <= hv[i]: break
                hv[p], hv[i] = hv[i], hv[p]; hi[p], hi[i] = hi[i], hi[p]; i = p
    return F

@nb.njit(cache=True)
def receivers(F):
    h, w = F.shape; rec = np.full(h * w, -1, np.int64)
    di = np.array([-1, -1, -1, 0, 0, 1, 1, 1]); dj = np.array([-1, 0, 1, -1, 1, -1, 0, 1])
    for r in range(h):
        for c in range(w):
            if not (F[r, c] == F[r, c]): continue
            best = 0.0; bj = -1
            for k in range(8):
                r2 = r + di[k]; c2 = c + dj[k]
                if r2 < 0 or c2 < 0 or r2 >= h or c2 >= w: continue
                v = F[r2, c2]
                if not (v == v): continue
                s = (F[r, c] - v) / (1.4142 if (di[k] != 0 and dj[k] != 0) else 1.0)
                if s > best: best = s; bj = r2 * w + c2
            rec[r * w + c] = bj
    return rec

@nb.njit(cache=True)
def carry(order, rec, M):
    for i in order:
        r = rec[i]
        if r >= 0 and M[i] > M[r]: M[r] = M[i]

G = cost.Ground(); WF = cost.Washes(G); CELL = WF.CELL
t = np.load(os.path.join(cost.CACHE, 'tiles.npy')); k = int(cost.TILE / CELL); tx0, ty0 = t[:, 0].min(), t[:, 1].min()
Z = np.full(WF.A.shape, np.nan); step = int(CELL / cost.RES)
for i, (tx, ty) in enumerate(t):
    Z[(ty - ty0) * k:(ty - ty0 + 1) * k, (tx - tx0) * k:(tx - tx0 + 1) * k] = np.asarray(G.S[i])[:cost.K:step, :cost.K:step]
print('filling and routing ...', flush=True)
F = flood(Z); rec = receivers(F); H, W = Z.shape
A = np.asarray(WF.A, np.float32)
# area: the corridor's own, or the whole basin's (30 m DEM) on a creek's channel
eff = np.where((A >= 1.0) & (np.asarray(WF.dch) == 0), np.maximum(A, np.asarray(WF.ach)), A).ravel()
# carried downstream as a running maximum: area never falls along the flow (the 30 m basin areas, sampled
# cell by cell, jump about; Soldier Creek "shrank" from 87 to 44 km2 downstream)
fin = np.flatnonzero(np.isfinite(F.ravel())); order = fin[np.argsort(-F.ravel()[fin], kind='stable')]; del fin
carry(order, rec, eff); del order
eff = eff.reshape(H, W)
# the Duchesne already has its water (tools/river.py): channels within 150 m of it are its own
mp0 = os.path.join(ROOT, 'Data', 'Map.json'); riv = json.load(open(mp0, encoding='utf-8'))['objects'].get('duchesne-river')
near_river = np.zeros((H, W), bool)
if riv:
    Pr = np.array([v['position'] for v in riv['params']['points'].values()])
    Lr = np.r_[0, np.cumsum(np.hypot(np.diff(Pr[:, 0]), np.diff(Pr[:, 2])))]; ss = np.arange(0, Lr[-1], 10.0)
    rx = ((np.interp(ss, Lr, Pr[:, 0]) - WF.x0) / CELL).astype(int); rz = ((np.interp(ss, Lr, Pr[:, 2]) - WF.z0) / CELL).astype(int)
    ok_ = (rx >= 0) & (rz >= 0) & (rx < W) & (rz < H); near_river[rz[ok_], rx[ok_]] = True
    near_river = ndimage.binary_dilation(near_river, iterations=15)
for dd in a.avoid:                                   # creeks another run already put in the map (the main line's, at Myton)
    for f in glob.glob(os.path.join(dd, '*.npy')):
        q = np.load(f); rx = ((q[:, 0] - WF.x0) / CELL).astype(int); rz = ((q[:, 2] - WF.z0) / CELL).astype(int)
        ok_ = (rx >= 0) & (rz >= 0) & (rx < W) & (rz < H); m_ = np.zeros((H, W), bool); m_[rz[ok_], rx[ok_]] = True
        if ok_.any(): near_river |= ndimage.binary_dilation(m_, iterations=15)
ch = (eff >= a.area) & np.isfinite(Z) & ~near_river
idx = np.flatnonzero(ch.ravel())
# heads: channel cells no channel cell drains into
fed = np.zeros(H * W, bool); r_ = rec[idx]; fed[r_[r_ >= 0]] = True
heads = idx[~fed[idx]]
# biggest (longest-reaching) first is cosmetic only; take heads by height, highest first
heads = heads[np.argsort(-Z.ravel()[heads])]
seen = np.zeros(H * W, bool); traces = []
chf = ch.ravel()
for h0 in heads:
    path = [h0]; c = h0; seen[c] = True
    while True:
        n = rec[c]
        if n < 0: break
        path.append(n)
        if seen[n] or not chf[n]: break          # a confluence (joins the trace there), or the channel ends
        seen[n] = True; c = n
    if near_river.ravel()[path[-1]]: path = path[:-1]       # stop short of the Duchesne
    traces.append(np.array(path))

out = []
for p in traces:
    r, c = np.divmod(p, W); X = WF.x0 + (c + 0.5) * CELL; Zc = WF.z0 + (r + 0.5) * CELL
    L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Zc)))]
    if L[-1] < a.min_len: continue
    for _ in range(6):                          # take the D8 staircase off
        X[1:-1] = (X[:-2] + X[1:-1] + X[2:]) / 3; Zc[1:-1] = (Zc[:-2] + Zc[1:-1] + Zc[2:]) / 3
    L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Zc)))]
    s = np.r_[np.arange(0, L[-1], a.step), L[-1]]
    x = np.interp(s, L, X); z = np.interp(s, L, Zc); ar = np.maximum.accumulate(np.interp(s, L, eff.ravel()[p]))
    # drop to the lowest ground within 8 m
    o = np.arange(-8, 8.1, 2.5); ox, oz = np.meshgrid(o, o); ox, oz = ox.ravel(), oz.ravel(); keep = ox ** 2 + oz ** 2 <= 64
    ox, oz = ox[keep], oz[keep]
    g = G(x[:, None] + ox, z[:, None] + oz); g = np.where(np.isnan(g), np.inf, g); j = np.argmin(g, 1)
    x, z, y = x + ox[j], z + oz[j], g[np.arange(len(x)), j]
    ok = np.isfinite(y)
    if ok.sum() < 3: continue
    x, z, y, ar = x[ok], z[ok], y[ok], ar[ok]
    y = np.minimum.accumulate(y)                # water runs downhill
    x = ndimage.gaussian_filter1d(x, 1, mode='nearest'); z = ndimage.gaussian_filter1d(z, 1, mode='nearest')
    wd = a.width_at + 3.0 * np.log10(np.maximum(ar, 1e-3) / 10.0)
    # only where the water lies in a valley: the ground at least --valley-depth m above the bed on both
    # sides somewhere within --valley-reach m (smoothed along the creek). Drainage routed across a
    # flat finds channels that aren't there (2026-12-10: a 6.5 km "creek" across the bench at Myton,
    # the ground level with its bed for 240 m either side; real creeks, Nine Mile's wide floor
    # included, pass on 94-100% of their length)
    t = np.gradient(np.c_[x, z], axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]; nx_, nz_ = -t[:, 1], t[:, 0]
    gb = G(x, z); dep = np.full(len(x), -np.inf)
    for rr in np.arange(30.0, a.valley_reach + 1, 30.0):
        dep = np.fmax(dep, np.fmin(G(x + rr * nx_, z + rr * nz_), G(x - rr * nx_, z - rr * nz_)) - gb)
    inval = ndimage.median_filter((np.nan_to_num(dep, nan=-1.0) >= a.valley_depth).astype(np.uint8), 7, mode='nearest') > 0
    # ...but the water doesn't stop where its banks get low: gaps under 400 m between valley runs are
    # bridged, and the last run carries on to the trace's end (its confluence) if that is under 500 m
    # away (2026-12-10, author: creek-099 "randomly the end of a creek", 200 m short of a 142 km2 one
    # across a flat)
    Lr = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
    lab, nl = ndimage.label(inval); rr_ = []
    for k_ in range(1, nl + 1):
        idx_ = np.flatnonzero(lab == k_)
        if len(idx_) < 2: continue
        if rr_: rr_[-1][1] = idx_[-1] + 1             # water in a valley above and below: it flows between
        else: rr_.append([idx_[0], idx_[-1] + 1])     # (any gap; 2026-12-10, creek-111 ended 727 m above creek-093, one creek)
    if not rr_: continue
    j0_, j1_ = rr_[0]
    if Lr[-1] - Lr[j1_ - 1] < 500: j1_ = len(x)
    if np.hypot(np.diff(x[j0_:j1_]), np.diff(z[j0_:j1_])).sum() < a.min_len: continue
    q_ = np.c_[x, y, z, wd, ar]
    # where it truly ends on open ground, it sinks into its fan: the water goes on up to 300 m down the
    # drainage, narrowing to 1.5 m, instead of stopping at full width; and where it starts below a flat
    # it widens in over 200 m (desert creeks lose themselves in their alluvium)
    k1 = j1_
    if j1_ < len(x):
        k1 = min(len(x), int(np.searchsorted(Lr, Lr[j1_ - 1] + 300.0)) + 1)
        tl = np.clip((Lr[j1_ - 1:k1] - Lr[j1_ - 1]) / max(Lr[k1 - 1] - Lr[j1_ - 1], 1e-6), 0, 1)
        q_[j1_ - 1:k1, 3] = q_[j1_ - 1, 3] * (1 - tl) + 1.5 * tl
    k0 = j0_
    if j0_ > 0:
        k0 = max(0, int(np.searchsorted(Lr, Lr[j0_] - 200.0)) - 1)
        tl = np.clip((Lr[k0:j0_ + 1] - Lr[k0]) / max(Lr[j0_] - Lr[k0], 1e-6), 0, 1)
        q_[k0:j0_ + 1, 3] = 1.5 * (1 - tl) + q_[j0_, 3] * tl
    out.append(q_[k0:k1])

out.sort(key=lambda q: -q[:, 4].max())
# heads start as a trickle: every creek begins where its drainage reaches --area, and the width rule
# gives ~13 m there, so each one appeared at nearly full flow (2026-12-10, author: creek-68ce5a33a6
# "starts quite abruptly at full flow"); its width ramps up from 15% over the first 400 m
for q in out:
    Lh = np.r_[0, np.cumsum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])))]
    q[:, 3] = np.minimum(q[:, 3], q[:, 3] * np.clip(0.15 + 0.85 * Lh / 400.0, 0, 1))
# Confluences: a tributary's trace stops at the cell where it meets the main one, but smoothing and the
# drop to low ground leave its end beside the main creek's bank, and the game draws a river's end
# square: a notch where they met (author, 2026-12-10, creek-046 into creek-039). Carry the end onto
# the main creek's centreline and half its width past, its water a little below the main's, so the
# square end lies under the main water.
from scipy.spatial import cKDTree as _KD
def _dense(q, step=4.0):
    L_ = np.r_[0, np.cumsum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])))]; s_ = np.r_[np.arange(0, L_[-1], step), L_[-1]]
    return np.c_[[np.interp(s_, L_, q[:, k]) for k in range(4)]].T
_D = [_dense(q) for q in out]; _own = np.concatenate([np.full(len(v), i) for i, v in enumerate(_D)]); _all = np.concatenate(_D)
_tree = _KD(_all[:, [0, 2]]); n_join = 0
for i, q in enumerate(out):
    e = q[-1]; cand = [j for j in _tree.query_ball_point([e[0], e[2]], 40.0) if _own[j] != i]
    if not cand: continue
    j = min(cand, key=lambda j: np.hypot(_all[j, 0] - e[0], _all[j, 2] - e[2])); mx, my, mz, mw = _all[j]
    if np.hypot(mx - e[0], mz - e[2]) > mw / 2 + 25: continue
    # end exactly on the main creek's centreline (carried half its width past, a slanted join poked
    # through the far bank: 2026-12-10, creek-a6c72e16ee), with the last stretch no wider than 70% of
    # the main creek, so the square end's corners stay inside its water at any angle; trace points
    # already inside the main water are dropped (no zigzag)
    yw = min(e[1], my - 0.15)
    inside = np.array([np.min(np.hypot(_all[_own != i, 0] - qq[0], _all[_own != i, 2] - qq[2])) < mw / 2 for qq in q[-4:]])
    keep = len(q) - 4 + (int(np.argmax(inside)) if inside.any() else 4)
    q = np.r_[q[:max(keep, 2)], [[mx, yw, mz, e[3], e[4]]]]
    nn = min(3, len(q)); q[-nn:, 3] = np.minimum(q[-nn:, 3], 0.7 * mw); q[-1, 1] = yw
    q[:, 1] = np.minimum.accumulate(q[:, 1]); out[i] = q; n_join += 1
print(f'{n_join} tributaries carried into the creek they join')
tot = sum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])).sum() for q in out)
print(f'{len(out)} watercourses over {a.area:g} km2, {tot / 1e3:.1f} km of water')
for i, q in enumerate(out[:40]):
    print(f'  creek-{i:03d}: {np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])).sum() / 1e3:5.1f} km, {q[0, 4]:6.1f} -> {q[-1, 4]:6.1f} km2, '
          f'y {q[0, 1]:.0f} -> {q[-1, 1]:.0f}, from ({q[0, 0]:.0f}, {q[0, 2]:.0f}) to ({q[-1, 0]:.0f}, {q[-1, 2]:.0f})')
if a.dry:
    import pickle; pickle.dump(out, open(os.environ.get("CREEKS_DUMP", os.devnull), "wb")); sys.exit()

cd = cost.CREEKS; os.makedirs(cd, exist_ok=True); P_ = a.prefix + '-'
for f in glob.glob(os.path.join(cd, P_ + '*.npy')): os.remove(f)
write_map(out)
