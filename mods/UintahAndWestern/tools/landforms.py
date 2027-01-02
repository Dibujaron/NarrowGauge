"""Patterns that follow the land: landforms.bin, read by src/Landforms.cs for the "draws" and "ledges" fields (author,
2027-01-01: patches should "vary in scale more", and "the way the pattern flows should be inspired by the landscape
underneath it, the altitude etc").

- draws:  noise drawn out downhill, as wash and seep run, and stronger in the hollows.
- ledges: other noise drawn out along the contours, as beds and terraces lie, and stronger on the crests.
Both mix patches of about 50 to 400 m, the mix itself wandering from place to place, and are round where the ground is flat.
Both are ranked over the whole map: a value of 0.7 is higher than 70% of the ground.

landforms.bin: gzip of 'UWLF', i32 version 1, i32 tiles, i32 n, then per tile i32 x, i32 y, n x n u8 draws, n x n u8 ledges,
south row first, west column first: the tile in n - 2 cells, with a rim of one cell all round.

usage: python tools/landforms.py [--plot PNG X Z]     after build_terrain.py has changed the land's shape
"""
import argparse, gzip, os, struct, sys, time
from multiprocessing import Pool
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain_paths
from rrterrain import Terrain, fmt, read_tile
N, CELL = 50, 10.0                                    # cells in a tile, metres
SIZES = (20, 45, 110)                                 # blur of the noise, metres: patches are about 3 times as wide
G = lambda a, metres: ndimage.gaussian_filter(a, metres / CELL, truncate=3)
_STD = 0.75                                           # of the drawn-out noise
_H = {}

def _ground(key):
    p = os.path.join(terrain_paths.PRECARVE, 'tile_%s_%s.riff' % (fmt(key[0]), fmt(key[1])))
    if not os.path.exists(p): return key, None
    h = read_tile(p)['height']; at = ((np.arange(N * 10) + .5) / (N * 10) * (len(h) - 1)).round().astype(int)     # first and last rows are the tile's edges
    return key, h[np.ix_(at, at)].reshape(N, 10, N, 10).mean((1, 3)).astype(np.float32)

def _share(ground): _H.update(ground)

def _around(key, of):
    return np.block([[of((key[0] + i, key[1] + j)) for i in (-1, 0, 1)] for j in (-1, 0, 1)])

def _white(key, seed):
    return np.random.default_rng([key[0] + 5000, key[1] + 5000, seed]).standard_normal((N, N), np.float32)

def _slow(key, seed):
    """Smooth 0..1 noise about 2.5 km across, the same wherever tiles meet."""
    t = (np.arange(3 * N) + .5) / N - 1
    X, Z = np.meshgrid((key[0] + t) / 5, (key[1] + t) / 5); i, j = np.floor(X).astype(int), np.floor(Z).astype(int)
    s = lambda f: f * f * (3 - 2 * f); u, v = s(X - i), s(Z - j)
    at = {(a, b): np.random.default_rng([a + 5000, b + 5000, seed]).random() for a in range(i.min(), i.max() + 2) for b in range(j.min(), j.max() + 2)}
    f = lambda di, dj: np.vectorize(lambda a, b: at[a + di, b + dj])(i[0][None, :], j[:, 0][:, None])
    return (f(0, 0) * (1 - u) + f(1, 0) * u) * (1 - v) + (f(0, 1) * (1 - u) + f(1, 1) * u) * v

def _tile(key):
    H = _around(key, lambda k: _H.get(k, np.full((N, N), np.nan, np.float32)))
    hole = np.isnan(H)
    if hole.all(): raise RuntimeError(f'no ground at or round tile {key}')
    if hole.any(): H = H[tuple(ndimage.distance_transform_edt(hole, return_distances=False, return_indices=True))]
    gz, gx = np.gradient(G(H, 25), CELL); steep = np.hypot(gx, gz) + 1e-6
    reach = np.clip(steep / 0.05, 0, 1) / steep; dz, dx = gz * reach, gx * reach     # unit vector uphill, short on flats
    hollow = np.tanh((G(H, 30) - H) / 0.5) * .5 + np.tanh((G(H, 120) - H) / 3.0) * .5
    zz, xx = np.mgrid[0:3 * N, 0:3 * N].astype(np.float32); out = []
    for seed, (vz, vx), land in ((1, (dz, dx), hollow), (2, (-dx, dz), -hollow)):
        w = _around(key, lambda k: _white(k, seed)); mix = _slow(key, seed + 10) * (1 - 0.75 * np.clip(G(steep, 60) / 0.12, 0, 1))   # finer on slopes, where it is drawn out
        n = 0
        for s, c in zip(SIZES, (0.0, 0.5, 1.0)):
            n = n + G(w, s) * (s / CELL * 3.545) * np.clip(1 - np.abs(mix * 1.4 - .2 - c) * 1.6, 0.08, 1)
        run = sum(ndimage.map_coordinates(n, [zz + vz * t, xx + vx * t], order=1, mode='nearest') for t in np.arange(-15, 15.1, 1.5)) / 21
        v = run / (1e-3 + _STD) + 1.5 * land
        out.append(v[N - 1:2 * N + 1, N - 1:2 * N + 1].astype(np.float32))
    return key, np.stack(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--plot', nargs=3); a = ap.parse_args(); t0 = time.time()
    keys = sorted(Terrain(terrain_paths.LIVE).tiles); cores = min(20, os.cpu_count() or 1)
    os.environ['OMP_NUM_THREADS'] = '1'
    with Pool(cores) as p: _H.update((k, h) for k, h in p.imap_unordered(_ground, keys, chunksize=32) if h is not None)
    with Pool(cores, initializer=_share, initargs=(dict(_H),)) as p: V = dict(p.imap_unordered(_tile, keys, chunksize=32))
    A = np.stack([V[k] for k in keys]); assert np.isfinite(A).all(); B = np.empty(A.shape, 'u1')
    for c in (0, 1):                                  # ranks, so that a share of the ground is a share of the values
        q = np.quantile(A[::7, c, 1:-1, 1:-1], np.linspace(0, 1, 257)); B[:, c] = np.clip(np.searchsorted(q, A[:, c]) - 1, 0, 255) & 0xF8
    raw = b'UWLF' + struct.pack('<iii', 1, len(keys), N + 2) + b''.join(struct.pack('<ii', *k) + B[i].tobytes() for i, k in enumerate(keys))
    path = os.path.join(terrain_paths.ROOT, 'landforms.bin')
    with open(path + '.tmp', 'wb') as f: f.write(gzip.compress(raw, 6, mtime=0))
    os.replace(path + '.tmp', path)
    print(f'landforms.bin: {len(keys)} tiles, {os.path.getsize(path) / 1e6:.1f} MB, {time.time() - t0:.0f} s')
    if a.plot:
        from PIL import Image
        x0, z0 = int(float(a.plot[1]) // 500) - 3, int(float(a.plot[2]) // 500) - 3; ix = {k: i for i, k in enumerate(keys)}
        pic = np.zeros((7 * N, 14 * N), 'u1'); hs = np.zeros((7 * N, 7 * N))
        for i in range(7):
            for j in range(7):
                k = (x0 + i, z0 + j)
                if k in ix:
                    for c in (0, 1): pic[j * N:(j + 1) * N, (i + 7 * c) * N:(i + 7 * c + 1) * N] = B[ix[k], c, 1:-1, 1:-1]
                    hs[j * N:(j + 1) * N, i * N:(i + 1) * N] = _H[k]
        gz, gx = np.gradient(hs, CELL); shade = np.clip(140 + 500 * (gx - gz), 0, 255).astype('u1')
        Image.fromarray(np.hstack([shade, pic])[::-1]).resize((21 * N * 2, 7 * N * 2)).save(a.plot[0])

if __name__ == '__main__': main()
