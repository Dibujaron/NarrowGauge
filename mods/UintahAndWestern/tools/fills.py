"""Where the railroad stands on fill: fills.bin, read by src/Fills.cs for the "fill" field in desert.json (author,
2027-01-01: fills in dappled country "shouldn't be painted the same as surrounding" land).

The carved tiles (LIVE) less the ground before the carve (PRECARVE) is the fill's height. 0 to 1 over RAMP metres of it.

fills.bin: gzip of 'UWFL', i32 version 1, i32 tiles, i32 n, then per tile i32 x, i32 y and n x n u8, south row first, west
column first: the tile in n - 2 cells, with a rim of one cell of its neighbours all round. Tiles with no fill are left out.

usage: python tools/fills.py      after roadbed.py has changed the terrain
"""
import gzip, os, struct, sys, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain_paths
from rrterrain import Terrain, fmt, read_tile
CELLS = 125                                           # 4 m
RAMP = (0.4, 1.4)

def _tile(key):
    name = 'tile_%s_%s.riff' % (fmt(key[0]), fmt(key[1]))
    a, b = os.path.join(terrain_paths.LIVE, name), os.path.join(terrain_paths.PRECARVE, name)
    if not (os.path.exists(a) and os.path.exists(b)): return key, None
    up = read_tile(a)['height'] - read_tile(b)['height']
    if up.max() < RAMP[0]: return key, None
    at = ((np.arange(CELLS * 2) + .5) / (CELLS * 2) * (up.shape[0] - 1)).round().astype(int)
    v = np.clip((up[np.ix_(at, at)] - RAMP[0]) / (RAMP[1] - RAMP[0]), 0, 1).reshape(CELLS, 2, CELLS, 2).mean((1, 3))
    v = np.round(v * 255).astype('u1')
    return key, v if v.any() else None

def main():
    t0 = time.time(); keys = list(Terrain(terrain_paths.LIVE).tiles)
    with Pool(min(20, os.cpu_count() or 1)) as p: got = {k: v for k, v in p.imap_unordered(_tile, keys, chunksize=32) if v is not None}
    out = {}; C = CELLS
    for x, y in {(x + i, y + j) for x, y in got for i in (-1, 0, 1) for j in (-1, 0, 1)}:
        big = np.zeros((C + 2, C + 2), 'u1')
        for j, (to, fr) in {-1: (0, C - 1), 0: (slice(1, C + 1), slice(None)), 1: (C + 1, 0)}.items():
            for i, (tx, fx) in {-1: (0, C - 1), 0: (slice(1, C + 1), slice(None)), 1: (C + 1, 0)}.items():
                if (x + i, y + j) in got: big[to, tx] = got[x + i, y + j][fr, fx]
        if big.any(): out[x, y] = big
    raw = b'UWFL' + struct.pack('<iii', 1, len(out), C + 2) + b''.join(struct.pack('<ii', *k) + out[k].tobytes() for k in sorted(out))
    path = os.path.join(terrain_paths.ROOT, 'fills.bin'); tmp = path + '.tmp'
    with open(tmp, 'wb') as f: f.write(gzip.compress(raw, 6, mtime=0))
    os.replace(tmp, path)
    print(f'fills.bin: {len(out)} of {len(keys)} tiles, {sum(v.sum() / 255 for v in got.values()) * 16 / 1e4:.0f} ha of fill, '
          f'{os.path.getsize(path) / 1e6:.1f} MB, {time.time() - t0:.0f} s')

if __name__ == '__main__': main()
