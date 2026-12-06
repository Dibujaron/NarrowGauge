"""Thin the land cover of editor terrain tiles toward high-desert scrub (experiment).

Rewrites the RBIO (biome code) chunk of each Terrain/tile_*.riff in place. Codes from
Map.Runtime.Biome.BiomeCode: 10 Water, 20 Bare, 30 Grass, 40 Shrub, 50 Trees, 70 Crops.
Grass and Shrub cells become Bare except a deterministic random fraction, so vegetation
is sparse and scattered. Water, Trees (riparian) and Crops (irrigated) are left alone.
Idempotent only if run on freshly fetched tiles: running twice thins twice.

usage: python tools/desertify.py Terrain [--keep-grass 0.15] [--keep-shrub 0.35]
"""
import argparse, glob, os, struct
import numpy as np

BARE, GRASS, SHRUB = 20, 30, 40

def rewrite(path, keep_grass, keep_shrub, seed):
    b = bytearray(open(path, 'rb').read())
    i = 12
    while i < len(b):
        cid, n = bytes(b[i:i+4]), struct.unpack('<I', b[i+4:i+8])[0]
        if cid == b'RBIO':
            w, h = struct.unpack('<II', b[i+12:i+20])
            off = i + 20
            bio = np.frombuffer(bytes(b[off:off+w*h]), 'u1').reshape(h, w).copy()
            rng = np.random.default_rng(seed)
            r = rng.random(bio.shape)
            bio[(bio == GRASS) & (r >= keep_grass)] = BARE
            bio[(bio == SHRUB) & (r >= keep_shrub)] = BARE
            b[off:off+w*h] = bio.tobytes()
            tmp = path + '.tmp'
            open(tmp, 'wb').write(b)
            os.replace(tmp, path)
            return np.bincount(bio.ravel(), minlength=256)
        i += 8 + n + (n & 1)
    raise ValueError('no RBIO chunk in ' + path)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('terrain_dir')
    ap.add_argument('--keep-grass', type=float, default=0.15)
    ap.add_argument('--keep-shrub', type=float, default=0.35)
    a = ap.parse_args()
    total = np.zeros(256, int)
    for k, p in enumerate(sorted(glob.glob(os.path.join(a.terrain_dir, 'tile_*.riff')))):
        total += rewrite(p, a.keep_grass, a.keep_shrub, seed=k)
    s = total.sum()
    print({c: '%.1f%%' % (100 * total[c] / s) for c in np.nonzero(total)[0]})
