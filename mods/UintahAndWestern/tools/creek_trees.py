"""Cottonwood groves along the creeks (author, 2026-12-10: "add some trees by the water in places").

Land cover Trees (50) grows only poplars under the code mod: riparian cottonwoods. Along every
creek trace (lore/terrain-survey/creeks/creek-*.npy, from tools/creeks_all.py) the banks get Trees
in groves: a band from the water's edge out to --reach m (varying), switched on and off along the
creek by smooth noise so about --cover of the length is wooded. Water, Crops and Built are never
touched; roadbed.py later puts Dirt back on the cuts and fills.

Run on the pre-carve set (it reads and writes the same tiles), after green.py; then roadbed.py.
Seeded by creek name, so reruns give the same groves.

usage: python tools/creek_trees.py [--tiles C:/Users/dibuj/dev/uw-terrain-precarve] [--cover 0.4] [--reach 14]
"""
import argparse, glob, os, sys, zlib
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from desertify import find_rbio, TREES, WATER

ap = argparse.ArgumentParser()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ap.add_argument('--tiles', default=tp.PRECARVE)
ap.add_argument('--cover', type=float, default=0.4, help='share of creek length with a grove')
ap.add_argument('--reach', type=float, default=14.0, help='widest grove, metres beyond the water edge')
ap.add_argument('--grove', type=float, default=250.0, help='typical grove length, m')
a = ap.parse_args()
CD = os.path.join(HERE, '..', 'lore', 'terrain-survey', 'creeks')
CDB = os.path.join(HERE, '..', 'lore', 'terrain-survey', 'creeks-branches')     # the branches' creeks (bcreek-*)

pts = []                                   # dense bank points: x, z, half-width, grove reach (0 = none)
for f in sorted(glob.glob(os.path.join(CD, 'creek-*.npy')) + glob.glob(os.path.join(CDB, 'bcreek-*.npy'))):
    q = np.load(f); L = np.r_[0, np.cumsum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])))]
    s = np.r_[np.arange(0, L[-1], 3.0), L[-1]]
    rng = np.random.default_rng(zlib.crc32(os.path.basename(f).encode()))
    k = max(int(L[-1] / (a.grove / 2)) + 3, 4)
    n = ndimage.zoom(rng.random(k), len(s) / k, order=3, mode='nearest')[:len(s)]
    n = np.r_[n, np.full(len(s) - len(n), n[-1])]
    thr = np.quantile(n, 1 - a.cover)
    reach = np.where(n > thr, a.reach * np.clip(0.4 + (n - thr) / max(1 - thr, 1e-6), 0, 1), 0.0)
    pts.append(np.c_[np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 2]), np.interp(s, L, q[:, 3]) / 2, reach])
P = np.concatenate(pts); P = P[P[:, 3] > 0]
tree = cKDTree(P[:, :2]); maxr = float((P[:, 2] + P[:, 3]).max())
changed = total = 0; ntiles = 0
for p in sorted(glob.glob(os.path.join(a.tiles, 'tile_*.riff'))):
    tx, ty = (int(v) for v in os.path.basename(p)[5:-5].split('_'))
    x0, z0 = tx * 500.0, ty * 500.0
    if not tree.query_ball_point([x0 + 250, z0 + 250], 250 * 1.415 + maxr): continue
    b = bytearray(open(p, 'rb').read())
    try: off, w, h = find_rbio(b)
    except ValueError: continue
    bio = np.frombuffer(bytes(b[off:off + w * h]), 'u1').reshape(h, w).copy()
    c = 500.0 / w; X, Z = np.meshgrid(x0 + (np.arange(w) + .5) * c, z0 + (np.arange(h) + .5) * c)   # rows north, cols east
    d, j = tree.query(np.c_[X.ravel(), Z.ravel()], distance_upper_bound=maxr)
    ok = np.isfinite(d); jj = np.where(ok, j, 0)
    band = ok & (d > P[jj, 2] + 1.0) & (d <= P[jj, 2] + P[jj, 3])
    band = band.reshape(h, w) & ~np.isin(bio, (WATER, 70, 80))
    if not band.any(): continue
    changed += int((band & (bio != TREES)).sum()); total += bio.size; ntiles += 1
    bio[band] = TREES; b[off:off + w * h] = bio.tobytes()
    open(p + '.tmp', 'wb').write(b); os.replace(p + '.tmp', p)
print(f'creek groves: {changed} cells made Trees in {ntiles} tiles ({len(P)} bank points)')
