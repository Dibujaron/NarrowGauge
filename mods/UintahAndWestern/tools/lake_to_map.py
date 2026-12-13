"""Water on a reservoir or lake whose bed the DEM holds as a flat (the survey's water surface): wide
'river' builtins fitted to the flat, so the game draws water over it.

The game has no lake builtin (BuiltinCatalog ids: river, road, water-tower, water-column, coaling
towers, fuel stands, conveyor, station agent), so the water is the river builtin: a RAM spline
ribbon `width` wide at the points' height, plus a Min cut to (height + yOffset) over
(width - 10)/2 m with 6 m falloff (decompile, Map.Runtime RiverPath.ApplyModifiers).

The flat is the connected ground within --tol of the level (default: the commonest height near the
seed, which on a DEM lake is its surface). Ribbons follow the flat's medial ridge: the main one between
the flat's two geodesic ends, then branches into the largest bays it leaves dry, each from the
nearest point already covered. Width at each point is twice the distance to the flat's edge plus
10 m, so the cut stops at the edge and the water's edge sits 5 m out, under the rising shore.

The water stands --below m under the flat (default 0.05 m), so at a ribbon's edge or in a bay it
doesn't reach, the flat ground covers the water's edge and reads as a level beach, and never shows
a sheet hanging over dry ground. The bed is cut --depth m below the water.

Creek pieces already in the map (creek-*, bcreek-*) lose their points on the flat (all but the one
where each reaches it): the creeks were
traced across the dry bed, and on the lake they'd float as a raised strip. Rerun this tool after
creeks_all.py (which writes them whole again).

Map ids: lake-NAME-* (replaced on each run).
usage: python tools/lake_to_map.py --name moon --seed -36600 41600 [--write]
"""
import argparse, hashlib, json, math, os, sys
import numpy as np
from scipy import ndimage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import basemap

ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True)
ap.add_argument('--seed', type=float, nargs=2, required=True, metavar=('X', 'Z'), help='a point on the flat')
ap.add_argument('--radius', type=float, default=4000.0, help='m around the seed to load')
ap.add_argument('--level', type=float, help='the flat\'s height (default: the commonest height near the seed)')
ap.add_argument('--tol', type=float, default=0.3)
ap.add_argument('--below', type=float, default=0.05, help='m: water this far under the flat')
ap.add_argument('--depth', type=float, default=2.5, help='m: bed cut this far under the water')
ap.add_argument('--cell', type=float, default=4.0, help='m: working grid')
ap.add_argument('--step', type=float, default=40.0, help='m between ribbon points')
ap.add_argument('--branches', type=int, default=4, help='most bays to send a branch into')
ap.add_argument('--min-bay', type=float, default=40.0, help='m: a bay narrower than this (inscribed radius) gets no branch')
ap.add_argument('--max-points', type=int, default=12)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

sx, sz = a.seed; R = a.radius
H, _, x0, z0, c, _ = basemap.mosaic(ROOT, (sx - R, sx + R, sz - R, sz + R))
k = max(1, int(round(a.cell / c))); H = H[::k, ::k]; c *= k
si, sj = int((sz - z0) / c), int((sx - x0) / c)
if a.level is None:
    w = H[max(0, si - 100):si + 100, max(0, sj - 100):sj + 100]; w = w[w > 0]
    h, e = np.histogram(w, bins=np.arange(w.min(), w.max() + 0.25, 0.25)); lvl = float(e[h.argmax()] + 0.125)
else:
    lvl = a.level
for _ in range(2):                                           # the histogram bin, then the flat's own median
    lab, _ = ndimage.label((np.abs(H - lvl) < a.tol) & (H > 0))
    if lab[si, sj] == 0: sys.exit(f'seed is not on the flat (ground {H[si, sj]:.2f}, level {lvl:.2f})')
    L = lab == lab[si, sj]
    if a.level is None: lvl = float(np.median(H[L]))
D = ndimage.distance_transform_edt(L) * c                    # the tiles' edge counts as shore: water stays on the map
print(f'flat at {lvl:.2f} m: {L.sum() * c * c / 1e4:.1f} ha, widest {2 * D.max():.0f} m')

# graph over the flat, 8-neighbour, cost favouring the medial ridge
idx = -np.ones(L.shape, int); ii, jj = np.nonzero(L); idx[ii, jj] = np.arange(len(ii))
rows, cols, wts = [], [], []
for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
    i2, j2 = ii + di, jj + dj; ok = (i2 >= 0) & (i2 < L.shape[0]) & (j2 >= 0) & (j2 < L.shape[1])
    ok[ok] &= L[i2[ok], j2[ok]]
    a_, b_ = idx[ii[ok], jj[ok]], idx[i2[ok], j2[ok]]
    w_ = math.hypot(di, dj) * c / (1 + 0.5 * (D[ii[ok], jj[ok]] + D[i2[ok], j2[ok]])) ** 2
    rows += [a_, b_]; cols += [b_, a_]; wts += [w_, w_]
G = csr_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))), shape=(len(ii),) * 2)

def far(src, within):
    d = dijkstra(G, indices=src, unweighted=True, limit=np.inf); d[~within | ~np.isfinite(d)] = -1
    return int(d.argmax())

def path(s, t):
    _, pred = dijkstra(G, indices=s, return_predecessors=True); p = [t]
    while p[-1] != s: p.append(pred[p[-1]])
    return p[::-1]

def resample(p):
    q = np.c_[x0 + jj[p] * c, z0 + ii[p] * c, D[ii[p], jj[p]]]
    q[:, :2] = ndimage.uniform_filter1d(q[:, :2], 9, axis=0, mode='nearest')   # pixel stair-steps out
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
    n = max(2, int(round(s[-1] / a.step)) + 1); t = np.linspace(0, s[-1], n)
    q = np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1]), np.interp(t, s, q[:, 2])]
    # a wide ribbon on a wiggly ridge folds over itself on the inside of each bend: smooth the line over
    # its own half-width (ends held), take the width afresh there, and where a bend is still tighter
    # than the half-width, narrow the ribbon to it (the bay beside it gets a branch)
    for _ in range(3):
        sm = q.copy()
        for i in range(1, n - 1):
            h = max(1, min(i, n - 1 - i, int(q[i, 2] / a.step)))
            sm[i, :2] = q[i - h:i + h + 1, :2].mean(0)
        q = sm; q[:, 2] = [Dat(x, z) for x, z in q[:, :2]]
    d = np.diff(q[:, :2], axis=0); hd = np.unwrap(np.arctan2(d[:, 0], d[:, 1]))
    turn = np.r_[0, np.abs(np.diff(hd)), 0]; seg = np.r_[a.step, np.hypot(*d.T)]
    rad = np.where(turn > 1e-6, seg / np.maximum(turn, 1e-6), np.inf)
    q[:, 2] = np.minimum(q[:, 2], np.maximum(rad - 5, 4))
    return q

def Dat(x, z):
    i, j = int(round((z - z0) / c)), int(round((x - x0) / c))
    return float(D[i, j]) if 0 <= i < L.shape[0] and 0 <= j < L.shape[1] else 0.0

everywhere = np.ones(len(ii), bool)
e1 = far(idx[si, sj], everywhere); e2 = far(e1, everywhere)
ribbons = [resample(path(e1, e2))]

def covered():
    C = np.zeros(L.shape, bool); yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]
    for q in ribbons:
        for (x, z, r) in q:
            ci, cj, rc = (z - z0) / c, (x - x0) / c, r / c + 1
            i0, i1, j0, j1 = int(max(0, ci - rc)), int(ci + rc) + 1, int(max(0, cj - rc)), int(cj + rc) + 1
            C[i0:i1, j0:j1] |= (yy[i0:i1, j0:j1] - ci) ** 2 + (xx[i0:i1, j0:j1] - cj) ** 2 <= rc * rc
    return C & L

for b in range(a.branches):
    C = covered(); U = L & ~C
    Du = ndimage.distance_transform_edt(U) * c
    if Du.max() < a.min_bay: break
    bi, bj = np.unravel_index(Du.argmax(), Du.shape)
    ul, _ = ndimage.label(U); bay = (ul == ul[bi, bj])[ii, jj]
    # start on the main ribbon nearest the bay, end at the bay's far end
    d = dijkstra(G, indices=idx[bi, bj], unweighted=True); d[~C[ii, jj]] = np.inf
    s = int(d.argmin()); t = far(s, bay)
    ribbons.append(resample(path(s, t)))
    print(f'branch {b + 1}: bay {Du.max():.0f} m wide at ({x0 + bj * c:.0f}, {z0 + bi * c:.0f})')
C = covered()
print(f'{len(ribbons)} ribbons, {C.sum() / L.sum():.0%} of the flat under water')

wy = lvl - a.below
objs_new = {}
P_ = f'lake-{a.name}-'
for r, q in enumerate(ribbons):
    y = wy - 0.02 * r                                        # branches a hair lower: no z-fight where they overlap
    for pc, j0 in enumerate(range(0, len(q) - 1, a.max_points - 1)):
        qq = q[j0:j0 + a.max_points]; pts = {}
        for j, (x, z, rr) in enumerate(qq):
            g = j0 + j; nx = q[min(g + 1, len(q) - 1)]; pv = q[max(g - 1, 0)]
            yaw = math.degrees(math.atan2(nx[0] - pv[0], nx[1] - pv[1])) % 360
            pts['p%03d' % j] = {'position': [round(x, 2), round(y, 2), round(z, 2)], 'rotation': [0.0, round(yaw, 3), 0.0], 'width': round(2 * rr + 10, 1)}
        key = P_ + hashlib.sha1(f'{a.name}-{r}-{pc}'.encode()).hexdigest()[:10]
        objs_new[key] = {'kind': 'Builtin', 'builtinId': 'river', 'position': [0.0, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0],
                         'params': {'points': pts, 'yOffset': -a.depth, 'extendStart': False, 'extendEnd': False}}
    print(f'ribbon {r}: {len(q)} points, {np.hypot(*np.diff(q[:, :2], axis=0).T).sum():.0f} m, width {2 * q[:, 2].min() + 10:.0f}-{2 * q[:, 2].max() + 10:.0f} m')

mp = os.path.join(ROOT, 'Data', 'Map.json'); m = json.load(open(mp, encoding='utf-8')); objs = m['objects']
def on_flat(x, y, z):
    i, j = int(round((z - z0) / c)), int(round((x - x0) / c))
    return 0 <= i < L.shape[0] and 0 <= j < L.shape[1] and L[i, j] and y < lvl + 1.0
clipped = 0
for key in [kk for kk in objs if kk.startswith(('creek-', 'bcreek-')) and objs[kk].get('builtinId') == 'river']:
    o = objs[key]; pts = [o['params']['points'][p] for p in sorted(o['params']['points'])]
    wet = [on_flat(p['position'][0], p['position'][1], p['position'][2]) for p in pts]
    if not any(wet): continue
    del objs[key]; clipped += 1
    # dry runs, each with the wet point at either end, so the creek reaches the water
    keep = [not w or (i > 0 and not wet[i - 1]) or (i + 1 < len(wet) and not wet[i + 1]) for i, w in enumerate(wet)]
    runs, cur = [], []
    for i, p in enumerate(pts):
        if keep[i] and not (cur and wet[i] and wet[i - 1]): cur.append(p)
        else:
            if len(cur) >= 2: runs.append(cur)
            cur = [p] if keep[i] else []
    if len(cur) >= 2: runs.append(cur)
    for n, run in enumerate(runs):
        o2 = json.loads(json.dumps(o)); o2['params']['points'] = {'p%03d' % j: p for j, p in enumerate(run)}
        objs[f'{key}-{n}'] = o2
print(f'{clipped} creek pieces reach onto the flat: their points there dropped')
for kk in [kk for kk in objs if kk.startswith(P_)]: del objs[kk]
objs.update(dict(sorted(objs_new.items())))
if a.write:
    json.dump(m, open(mp, 'w', encoding='utf-8', newline='\n'), indent=2)
    print(f'wrote {len(objs_new)} river objects ({P_}*) to {mp}')
else:
    print('dry run (--write to save)')
