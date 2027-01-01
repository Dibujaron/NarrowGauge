"""Erase narrow modern earthworks (canals, ditches, road fills, field edges) from fetched terrain.

The fetched elevation is survey-grade US lidar, so it carries every 20th-century earthwork,
which reads as scars in game and is anachronistic for ~1900. This removes features narrower
than about --width metres whose relief is under --keep metres, and leaves larger landforms
(river channel, bluffs, terraces) alone.

Method, on a seamless mosaic of all tiles: grey closing (fills narrow ditches) then grey
opening (removes narrow fills), both with a --width square; delta = result - original,
softened with a Gaussian; applied with weight 1 where |delta| < --keep, fading to 0 at
--keep-max. Reads heights from PRISTINE_DIR (as fetched), writes into the live tiles,
keeping the live tiles' land cover (RBIO). Recomputes each tile's min/max header and the
matching Terrain.json entries.

usage: python tools/smooth.py PRISTINE_DIR Terrain [--width 60] [--keep 6] [--keep-max 9] [--protect-water 20]
"""
import argparse, json, os, struct
import numpy as np
from scipy import ndimage

def chunks(b):
    i, out = 12, {}
    while i < len(b):
        cid, n = bytes(b[i:i+4]), struct.unpack('<I', b[i+4:i+8])[0]
        out[cid] = (i, n)
        i += 8 + n + (n & 1)
    return out

def read_heights(path):
    b = open(path, 'rb').read(); c = chunks(b)
    i, _ = c[b'RHGI']; ver, lo, hi = struct.unpack('<Iii', b[i+8:i+20])
    i, _ = c[b'RHGT']; w, h = struct.unpack('<II', b[i+12:i+20])
    v = np.frombuffer(b[i+20:i+20+w*h*2], '<u2').reshape(h, w)
    return lo + v.astype(np.float64) / 65535.0 * (hi - lo)

def write_heights(path, H):
    b = bytearray(open(path, 'rb').read()); c = chunks(b)
    lo, hi = int(np.floor(H.min())), int(np.ceil(H.max()))
    if hi <= lo: hi = lo + 1
    i, _ = c[b'RHGI']; ver = struct.unpack('<I', b[i+8:i+12])[0]
    if b'RBIO' in c: ver = 1      # 0 makes the game ignore the land cover; five fetched tiles at Wellington say 0 (2027-01-01)
    b[i+8:i+20] = struct.pack('<Iii', ver, lo, hi)
    i, _ = c[b'RHGT']; w, h = struct.unpack('<II', b[i+12:i+20])
    q = np.clip(np.round((H - lo) / (hi - lo) * 65535.0), 0, 65535).astype('<u2')
    b[i+20:i+20+w*h*2] = q.tobytes()
    tmp = path + '.tmp'; open(tmp, 'wb').write(b); os.replace(tmp, path)
    return lo, hi

def read_bio(path):
    b = open(path, 'rb').read(); c = chunks(b)
    i, _ = c[b'RBIO']; w, h = struct.unpack('<II', b[i+12:i+20])
    return np.frombuffer(b[i+20:i+20+w*h], 'u1').reshape(h, w)

def name(tx, ty):
    f = lambda v: ('-%03d' % -v) if v < 0 else ('%03d' % v)
    return 'tile_%s_%s.riff' % (f(tx), f(ty))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pristine_dir'); ap.add_argument('terrain_dir')
    ap.add_argument('--width', type=float, default=60.0)
    ap.add_argument('--keep', type=float, default=6.0)
    ap.add_argument('--keep-max', type=float, default=9.0)
    ap.add_argument('--protect-water', type=float, default=20.0, help='metres around Water cells left untouched (0 = off)')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(a.terrain_dir, 'Terrain.json')))
    size, res = meta['tileDimension'], meta['heightmapResolution']; n = res - 1
    keys = [(t['x'], t['y']) for t in meta['tiles']]
    xs = sorted({k[0] for k in keys}); ys = sorted({k[1] for k in keys})
    M = np.full((len(ys) * n + 1, len(xs) * n + 1), np.nan, np.float32)
    for tx, ty in keys:
        r, c = (ty - ys[0]) * n, (tx - xs[0]) * n
        M[r:r+res, c:c+res] = read_heights(os.path.join(a.pristine_dir, name(tx, ty)))
    hole = np.isnan(M)
    if hole.any():
        M[hole] = np.nanmedian(M)
    k = max(3, int(round(a.width / (size / n))) | 1)
    closed = ndimage.grey_closing(M, size=(k, k))
    oc = ndimage.grey_opening(closed, size=(k, k))
    delta = ndimage.gaussian_filter(oc - M, sigma=k / 6)
    w = np.clip((a.keep_max - np.abs(delta)) / (a.keep_max - a.keep), 0, 1)
    if a.protect_water:
        # keep river channels: no change on land-cover Water cells or within --protect-water m
        Wm = np.zeros(M.shape, bool)
        for tx, ty in keys:
            r, c = (ty - ys[0]) * n, (tx - xs[0]) * n
            bio = read_bio(os.path.join(a.terrain_dir, name(tx, ty)))
            up = np.kron(bio == 10, np.ones((n // bio.shape[0], n // bio.shape[1]), bool))
            Wm[r:r+n, c:c+n] |= up
        Wm = ndimage.binary_dilation(Wm, iterations=int(a.protect_water / (size / n)))
        w[Wm] = 0
    w = ndimage.gaussian_filter(w, sigma=k / 6)
    out = M + w * delta
    print('changed: mean |dh| %.2f m, %.1f%% of samples moved > 0.5 m, max %.1f m'
          % (np.abs(out - M).mean(), 100 * (np.abs(out - M) > 0.5).mean(), np.abs(out - M).max()))
    tiles = {(t['x'], t['y']): t for t in meta['tiles']}
    for tx, ty in keys:
        r, c = (ty - ys[0]) * n, (tx - xs[0]) * n
        lo, hi = write_heights(os.path.join(a.terrain_dir, name(tx, ty)), out[r:r+res, c:c+res].astype(np.float64))
        tiles[(tx, ty)]['min'], tiles[(tx, ty)]['max'] = lo, hi
    tmp = os.path.join(a.terrain_dir, 'Terrain.json.tmp')
    json.dump(meta, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, os.path.join(a.terrain_dir, 'Terrain.json'))
