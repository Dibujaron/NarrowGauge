"""Put a creek's water in the game: trace its valley bottom on the game terrain between two
points and write it to Data/Map.json as a 'river' builtin (as tools/river.py does for the
Duchesne, which WorldCover maps as water; the desert creeks it doesn't).

usage: python tools/creek.py --id nine-mile-creek --from X,Z --to X,Z [--width 12 16]

--from is upstream, --to downstream (world metres). The path is the cheapest one across a
10 m grid of the tiles' heights, where ground above the valley's local low costs more; each
point then drops to the lowest ground within 8 m. Width grows from the first to the second
--width value downstream. The game's river carves a flat bed (width - 10) m wide at the water
level and a 6 m falloff, so 12-16 m carves a 2-6 m bed: a small perennial creek.
Heights never rise downstream. Re-running replaces the object with the same id.
"""
import argparse, glob, json, math, os, sys
import numpy as np
from scipy import ndimage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

ap = argparse.ArgumentParser()
ap.add_argument('--id', required=True)
ap.add_argument('--from', dest='a', required=True); ap.add_argument('--to', dest='b', required=True)
ap.add_argument('--width', type=float, nargs=2, default=(12.0, 16.0))
ap.add_argument('--step', type=float, default=30.0)
ap.add_argument('--margin', type=float, default=1500.0)
ap.add_argument('--root', default=os.path.join(os.path.dirname(__file__), '..'))
ap.add_argument('--terrain', default=None, help='tiles to trace on (default: the roadbed pre-carve set, the natural ground; the live tiles carry the embankments)')
a = ap.parse_args()
A = np.array([float(v) for v in a.a.split(',')]); B = np.array([float(v) for v in a.b.split(',')])
x0, x1 = min(A[0], B[0]) - a.margin, max(A[0], B[0]) + a.margin
z0, z1 = min(A[1], B[1]) - a.margin, max(A[1], B[1]) + a.margin

# heights of the tiles in the box, as one grid
TD = a.terrain or os.path.join(a.root, '..', '..', '..', 'uw-terrain-precarve')
if not os.path.exists(os.path.join(TD, 'Terrain.json')) and os.path.isdir(os.path.join(TD, 'Terrain')): TD = os.path.join(TD, 'Terrain')
tx = range(int(math.floor(x0 / 500)), int(math.floor(x1 / 500)) + 1)
ty = range(int(math.floor(z0 / 500)), int(math.floor(z1 / 500)) + 1)
nh = None; tiles = {}
for i in tx:
    for j in ty:
        nm = lambda v: ('-%03d' % -v) if v < 0 else '%03d' % v
        f = os.path.join(TD, 'tile_%s_%s.riff' % (nm(i), nm(j)))
        if os.path.exists(f): tiles[i, j] = rt.read_tile(f)['height'][:-1, :-1]; nh = tiles[i, j].shape[0]   # 513: the last row/column is the next tile's first
ch = 500.0 / nh
H = np.full((len(ty) * nh, len(tx) * nh), np.nan)
for (i, j), t in tiles.items():
    r, c = (j - ty[0]) * nh, (i - tx[0]) * nh; H[r:r + nh, c:c + nh] = t
gx0, gz0 = tx[0] * 500.0, ty[0] * 500.0
miss = np.isnan(H); H = np.where(miss, np.nanmax(H) + 1000, H)   # no tile: high ground, never the creek's way

# 10 m grid: valley bottom cheap, ground above the local low (within ~150 m) dear
k = max(1, int(round(10.0 / ch))); h10 = H[:H.shape[0] // k * k, :H.shape[1] // k * k]
h10 = h10.reshape(h10.shape[0] // k, k, h10.shape[1] // k, k).min(axis=(1, 3)); c10 = ch * k
rel = h10 - ndimage.minimum_filter(h10, 31)
cost = 1.0 + 60.0 * np.clip(rel / 3.0, 0, 1)
m10 = miss[:h10.shape[0] * k, :h10.shape[1] * k].reshape(h10.shape[0], k, h10.shape[1], k).any(axis=(1, 3)); cost[m10] = 1e6
R, C = cost.shape; idx = np.arange(R * C).reshape(R, C); rr, cc, ww = [], [], []
for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
    i0 = slice(max(0, -di), R - max(0, di)); j0 = slice(max(0, -dj), C - max(0, dj))
    i1 = slice(i0.start + di, i0.stop + di); j1 = slice(j0.start + dj, j0.stop + dj)
    w = (cost[i0, j0] + cost[i1, j1]) / 2 * math.hypot(di, dj)
    rr += [idx[i0, j0].ravel(), idx[i1, j1].ravel()]; cc += [idx[i1, j1].ravel(), idx[i0, j0].ravel()]; ww += [w.ravel(), w.ravel()]
Gm = csr_matrix((np.concatenate(ww), (np.concatenate(rr), np.concatenate(cc))), shape=(R * C, R * C))
cell = lambda p: idx[int((p[1] - gz0) / c10), int((p[0] - gx0) / c10)]
src, dst = cell(A), cell(B)
_, pred = dijkstra(Gm, indices=src, return_predecessors=True)
path = [dst]
while path[-1] != src:
    path.append(pred[path[-1]])
    assert path[-1] >= 0, 'no path'
PI, PJ = np.unravel_index(path[::-1], (R, C))
X = gx0 + (PJ + 0.5) * c10; Z = gz0 + (PI + 0.5) * c10
for _ in range(6):
    X[1:-1] = (X[:-2] + X[1:-1] + X[2:]) / 3; Z[1:-1] = (Z[:-2] + Z[1:-1] + Z[2:]) / 3
L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
pts = []
for s_ in np.r_[np.arange(0, L[-1], a.step), L[-1]]:
    x, z = np.interp(s_, L, X), np.interp(s_, L, Z)
    r, c = int((z - gz0) / ch), int((x - gx0) / ch); q = max(1, int(8 / ch))
    win = H[max(0, r - q):r + q + 1, max(0, c - q):c + q + 1]
    rm, cm = np.unravel_index(np.argmin(win), win.shape)
    xm = gx0 + (max(0, c - q) + cm + 0.5) * ch; zm = gz0 + (max(0, r - q) + rm + 0.5) * ch
    pts.append([xm, float(win.min()), zm])
P = np.array(pts)
P[:, 1] = np.minimum.accumulate(P[:, 1])                 # water runs downhill
P[:, 0] = ndimage.gaussian_filter1d(P[:, 0], 1, mode='nearest'); P[:, 2] = ndimage.gaussian_filter1d(P[:, 2], 1, mode='nearest')
wd = np.linspace(a.width[0], a.width[1], len(P))

points = {}
for i, (x, y, z) in enumerate(P):
    nx = P[min(i + 1, len(P) - 1)]; pv = P[max(i - 1, 0)]
    yaw = math.degrees(math.atan2(nx[0] - pv[0], nx[2] - pv[2])) % 360
    points['p%03d' % i] = {'position': [round(x, 2), round(y, 2), round(z, 2)],
                           'rotation': [0.0, round(yaw, 3), 0.0], 'width': round(float(wd[i]), 2)}
mp = os.path.join(a.root, 'Data', 'Map.json')
d = json.load(open(mp, encoding='utf-8'))
d.setdefault('objects', {})[a.id] = {
    'kind': 'Builtin', 'builtinId': 'river', 'position': [0.0, 0.0, 0.0],
    'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0],
    'params': {'points': points, 'yOffset': -0.5, 'extendStart': False, 'extendEnd': False}}
json.dump(d, open(mp, 'w', encoding='utf-8', newline='\n'), indent=2)
# the trace is also where the line crosses the creek (cost.stations): x, water y, z, width
np.save(os.path.join(a.root, 'lore', 'terrain-survey', 'creeks', a.id + '.npy'), np.c_[P, wd])
print(f'{a.id}: {len(points)} points over {L[-1] / 1000:.1f} km, y {P[0, 1]:.1f} -> {P[-1, 1]:.1f} m, width {wd[0]:.0f}-{wd[-1]:.0f} m')
