"""Trace a river from the tiles' Water land cover (code 10) and write it to Data/Map.json
as a 'river' builtin (the same object the map editor's river path tool makes).

usage: python tools/river.py --id duchesne-river [--zmin 300 --zmax 1300] [--step 60]
       python tools/river.py --rewidth 1.8 22 34   (re-width the existing river only)

Takes the largest connected Water region inside the z band, bins it along x every
--step metres, and places one spline point per bin at the water's mean z, with width from
the water cells' extent and height from the lowest terrain nearby. Point rotation is the
heading (Unity yaw: 0 = north/+z, 90 = east/+x). Re-running replaces the object with
the same id.
"""
import argparse, glob, json, math, os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

ap = argparse.ArgumentParser()
ap.add_argument('--id', default='duchesne-river')
ap.add_argument('--zmin', type=float, default=300); ap.add_argument('--zmax', type=float, default=1300)
ap.add_argument('--step', type=float, default=60)
ap.add_argument('--min-width', type=float, default=8); ap.add_argument('--max-width', type=float, default=25)
ap.add_argument('--root', default=os.path.join(os.path.dirname(__file__), '..'))
ap.add_argument('--rewidth', type=float, nargs=3, metavar=('SCALE', 'MIN', 'MAX'),
                help='only re-width the existing object: smooth its widths along the river, scale, clamp; keep the points')
a = ap.parse_args()

if a.rewidth:
    # The game's river (Map.Runtime.MaskComponents.RiverPath) carves a flat bed (width - 10) m
    # wide at the water level plus a 6 m bank falloff, so a width of 8 m carves next to nothing.
    # WorldCover water widths are patchy (8, 25, 8, 25...) and modern (after irrigation
    # diversions); the 1900 Duchesne was bigger (author, 2026-12-06: "more of a creek").
    sc, lo, hi = a.rewidth
    mp = os.path.join(a.root, 'Data', 'Map.json'); d = json.load(open(mp, encoding='utf-8'))
    pts = d['objects'][a.id]['params']['points']; keys = sorted(pts)
    w = np.array([pts[k]['width'] for k in keys], float)
    ws = ndimage.gaussian_filter1d(w, 4, mode='nearest')
    new = np.clip(ws * sc, lo, hi)
    for k, v in zip(keys, new): pts[k]['width'] = round(float(v), 2)
    json.dump(d, open(mp, 'w', encoding='utf-8', newline='\n'), indent=2)
    print(f'{a.id}: widths {w.min():.0f}..{w.max():.0f} (mean {w.mean():.1f}) -> {new.min():.0f}..{new.max():.0f} (mean {new.mean():.1f}) m; '
          f'carved bed {new.min() - 10:.0f}..{new.max() - 10:.0f} m')
    sys.exit()

tiles = {}
for f in glob.glob(os.path.join(a.root, 'Terrain', 'tile_*.riff')):
    tx, ty = map(int, os.path.basename(f)[5:-5].split('_'))
    tiles[tx, ty] = rt.read_tile(f)
txs = sorted({k[0] for k in tiles}); tys = sorted({k[1] for k in tiles})
nb = next(iter(tiles.values()))['bio'].shape[0]
nh = next(iter(tiles.values()))['height'].shape[0]
bio = np.zeros((len(tys) * nb, len(txs) * nb), np.uint8)
hgt = np.full((len(tys) * nh, len(txs) * nh), np.nan)
for (tx, ty), t in tiles.items():
    i, j = ty - tys[0], tx - txs[0]
    bio[i*nb:(i+1)*nb, j*nb:(j+1)*nb] = t['bio']
    hgt[i*nh:(i+1)*nh, j*nh:(j+1)*nh] = t['height']
x0, z0 = 500 * txs[0], 500 * tys[0]
cb, ch = 500 / nb, 500 / nh                       # metres per biome / height cell

# Cost grid at ~8 m: water is cheap, riverside trees cheap-ish, open ground dear; the river
# is the cheapest path from the west edge to the east edge inside the z band.
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
k = 4                                              # biome cells per grid cell
H, W = bio.shape[0] // k, bio.shape[1] // k
blk = bio[:H*k, :W*k].reshape(H, k, W, k)
wf = (blk == 10).mean(axis=(1, 3)); tf = (blk == 50).mean(axis=(1, 3))
wf = ndimage.maximum_filter(wf, 3)                 # bridge small gaps in the water
cost = 1 + 40 * (1 - np.clip(wf * 2, 0, 1)) * (1 - 0.7 * np.clip(tf * 2, 0, 1))
gz = np.arange(H) * cb * k + z0 + cb * k / 2; gx = np.arange(W) * cb * k + x0 + cb * k / 2
cost[(gz < a.zmin) | (gz > a.zmax), :] = 1e6
idx = np.arange(H * W).reshape(H, W); rr, cc, ww = [], [], []
for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
    i0 = slice(max(0, -di), H - max(0, di)); j0 = slice(max(0, -dj), W - max(0, dj))
    i1 = slice(max(0, di), H - max(0, -di) if -di < 0 else H); j1 = slice(max(0, dj), W + min(0, dj) if dj < 0 else W)
    i1 = slice(i0.start + di, i0.stop + di); j1 = slice(j0.start + dj, j0.stop + dj)
    w = (cost[i0, j0] + cost[i1, j1]) / 2 * math.hypot(di, dj)
    rr += [idx[i0, j0].ravel(), idx[i1, j1].ravel()]; cc += [idx[i1, j1].ravel(), idx[i0, j0].ravel()]; ww += [w.ravel(), w.ravel()]
G = csr_matrix((np.concatenate(ww), (np.concatenate(rr), np.concatenate(cc))), shape=(H*W, H*W))
src = idx[:, 0][np.argmin(cost[:, 0])]
dist, pred = dijkstra(G, indices=src, return_predecessors=True)
end = idx[:, -1][np.argmin(dist[idx[:, -1]])]
path = [end]
while path[-1] != src: path.append(pred[path[-1]])
path = path[::-1]
PI, PJ = np.unravel_index(path, (H, W))
X, Z = gx[PJ], gz[PI]
for _ in range(4):                                  # smooth the staircase
    X[1:-1] = (X[:-2] + X[1:-1] + X[2:]) / 3; Z[1:-1] = (Z[:-2] + Z[1:-1] + Z[2:]) / 3
L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Z)))])
pts = []
for s_ in np.arange(0, L[-1] + 1e-6, a.step):
    x, z = np.interp(s_, L, X), np.interp(s_, L, Z)
    bi, bj = int((z - z0) / cb), int((x - x0) / cb)
    r = int(30 / cb)
    win = bio[max(0, bi-r):bi+r+1, max(0, bj-r):bj+r+1] == 10
    width = float(np.clip(win.sum() * cb * cb / (2 * r * cb) if win.any() else 0, a.min_width, a.max_width))
    hi, hj = int((z - z0) / ch), int((x - x0) / ch); rh = max(2, int(width / ch))
    y = float(np.nanmin(hgt[max(0, hi-rh):hi+rh+1, max(0, hj-rh):hj+rh+1]))
    pts.append([x, y, z, width])
P = np.array(pts)
# water runs downhill: clamp heights to be non-increasing in the flow direction
if P[0, 1] < P[-1, 1]: P = P[::-1]
P[:, 1] = np.minimum.accumulate(P[:, 1])

points = {}
for k, (x, y, z, w) in enumerate(P):
    nx = P[min(k+1, len(P)-1)]; pv = P[max(k-1, 0)]
    yaw = math.degrees(math.atan2(nx[0] - pv[0], nx[2] - pv[2])) % 360
    points['p%03d' % k] = {'position': [round(x, 2), round(y, 2), round(z, 2)],
                           'rotation': [0.0, round(yaw, 3), 0.0], 'width': round(w, 2)}

mp = os.path.join(a.root, 'Data', 'Map.json')
d = json.load(open(mp, encoding='utf-8'))
d.setdefault('objects', {})[a.id] = {
    'kind': 'Builtin', 'builtinId': 'river', 'position': [0.0, 0.0, 0.0],
    'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0],
    'params': {'points': points, 'yOffset': -0.5, 'extendStart': True, 'extendEnd': True}}
json.dump(d, open(mp, 'w', encoding='utf-8', newline='\n'), indent=2)
print(f'{a.id}: {len(points)} points, x {P[0,0]:.0f}..{P[-1,0]:.0f}, z {P[:,2].min():.0f}..{P[:,2].max():.0f}, '
      f'y {P[:,1].max():.1f}..{P[:,1].min():.1f}, width {P[:,3].min():.0f}..{P[:,3].max():.0f} m')
