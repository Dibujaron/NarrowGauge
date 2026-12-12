"""Green the draws, hollows and shady slopes (author, 2026-12-06: "make the climate a little less
dusty, or at least shrubs and more water in the lowlands and shadows").

Water collects in the low ground and north faces hold the snow, so in the Uinta Basin the
sage, greasewood and rabbitbrush crowd into the draws and onto north slopes while the benches
and south faces stay bare. From the heights of each tile (with its neighbours, so there are no
seams):

- hollowness = ground smoothed over --scale m minus the ground (positive in draws and hollows)
- north-facing = how much the slope faces north, times its steepness

and from those a moisture score. Bare and Dirt cells (and Grass, Shrub) are then re-drawn:
Shrub with a probability rising with moisture, Grass on the wetter floors, and optionally
Trees (the beech-cottonwoods) in the deepest, widest draws (--trees; off by default). Open dry ground is left as it was. Water,
Crops and Built are never touched.

Reads land cover from a snapshot made on the first run (--base, a copy of the tiles' land cover
before greening), so reruns with new settings don't compound. Run it on the pre-carve tiles
and then rerun roadbed.py, which writes the live tiles (and puts Dirt back on cuts and fills).

usage: python tools/green.py [--tiles C:/Users/dibuj/dev/uw-terrain-precarve] [--scale 60]
"""
import argparse, glob, os, shutil, struct, sys, zlib
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
from smooth import read_heights, chunks

WATER, BARE, DIRT, GRASS, SHRUB, TREES, CROPS, BUILT = 10, 20, 22, 30, 40, 50, 70, 80
ap = argparse.ArgumentParser()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ap.add_argument('--tiles', default=tp.PRECARVE)
ap.add_argument('--base', default=os.path.join(tp.DEV, 'uw-terrain-landcover-base'))
ap.add_argument('--scale', type=float, default=60, help='hollow size (m): ground smoothed over this')
ap.add_argument('--hollow', type=float, default=1.5, help='hollowness (m) for full moisture')
ap.add_argument('--north', type=float, default=0.5, help='weight of north-facing slopes')
ap.add_argument('--shrub', type=float, default=0.85, help='shrub chance at full moisture')
ap.add_argument('--grass', type=float, default=0.25, help='grass chance at full moisture')
ap.add_argument('--trees', type=float, default=1e9, help='hollowness (m) at 3x --scale where trees grow (default: none; the stock trees read as forest, author 2026-12-06; 7 = biggest draws)')
a = ap.parse_args()

if not os.path.isdir(a.base):
    os.makedirs(a.base)
    for f in glob.glob(os.path.join(a.tiles, 'tile_*.riff')):
        b = open(f, 'rb').read(); i, n = chunks(b)[b'RBIO']
        open(os.path.join(a.base, os.path.basename(f)[:-5] + '.rbio'), 'wb').write(b[i:i + 8 + n])
    open(os.path.join(a.base, 'README.txt'), 'w').write('U&W land cover (RBIO chunks) before tools/green.py; green.py reads from here.\n')
    print('land cover snapshot made:', a.base)

fmt = lambda v: ('-%03d' % -v) if v < 0 else '%03d' % v
name = lambda tx, ty: f'tile_{fmt(tx)}_{fmt(ty)}'
cache = {}
def heights(tx, ty):
    if (tx, ty) not in cache:
        f = os.path.join(a.tiles, name(tx, ty) + '.riff')
        cache[(tx, ty)] = read_heights(f)[::2, ::2] if os.path.exists(f) else None   # 257 x 257, ~1.95 m
        if len(cache) > 400: cache.pop(next(iter(cache)))
    return cache[(tx, ty)]

total = np.zeros(256, int); changed = 0
files = sorted(glob.glob(os.path.join(a.tiles, 'tile_*.riff')))
for f in files:
    stem = os.path.basename(f)[:-5]; _, sx, sy = stem.split('_'); tx, ty = int(sx), int(sy)
    me = heights(tx, ty); n = me.shape[0] - 1; c = 500.0 / n           # 256 cells
    # 3 x 3 mosaic so smoothing and slopes see across the tile edges
    M = np.full((3 * n + 1, 3 * n + 1), np.nan)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            h = heights(tx + dx, ty + dy)
            if h is not None: M[(dy + 1) * n:(dy + 2) * n + 1, (dx + 1) * n:(dx + 2) * n + 1] = h
    nan = np.isnan(M)
    if nan.any():                                                       # fill gaps with the nearest ground
        idx = ndimage.distance_transform_edt(nan, return_distances=False, return_indices=True)
        M = M[tuple(idx)]
    sig = a.scale / c / 2
    hol = ndimage.gaussian_filter(M, sig) - M
    big = ndimage.gaussian_filter(M, 3 * sig) - M
    gz, gx = np.gradient(M, c)                                          # rows = north, cols = east
    north = np.clip(-gz, 0, None) / (1 + np.hypot(gx, gz)) * 2          # facing north, ~0..1 on steep slopes
    s = slice(n, 2 * n)
    moist = np.clip(hol[s, s] / a.hollow, 0, 1) + a.north * np.clip(north[s, s], 0, 1)
    moist = np.clip(moist, 0, 1)
    treezone = (big[s, s] > a.trees) & (hol[s, s] > 0.5 * a.hollow)
    bp = os.path.join(a.base, stem + '.rbio')
    if not os.path.exists(bp): continue          # no snapshot: not greened here (the Myton block, already greened; build_terrain.py)
    rb = open(bp, 'rb').read(); w, hh = struct.unpack('<II', rb[12:20])
    bio = np.frombuffer(rb[20:20 + w * hh], 'u1').reshape(hh, w).copy()
    if (w, hh) != (n, n):
        moist = ndimage.zoom(moist, (hh / n, w / n), order=1); treezone = ndimage.zoom(treezone.astype(float), (hh / n, w / n), order=0) > 0.5
    rng = np.random.default_rng(zlib.crc32(stem.encode()))
    r = ndimage.gaussian_filter(rng.random(bio.shape), 1.2); r = (r - r.min()) / max(np.ptp(r), 1e-9)   # clumpy
    open_ = np.isin(bio, (BARE, DIRT, GRASS, SHRUB))
    out = bio.copy()
    shrub = open_ & (r < a.shrub * moist)
    out[shrub] = SHRUB
    grass = open_ & (r < a.grass * moist ** 2)
    out[grass] = GRASS
    out[open_ & treezone & (moist > 0.8) & (r < 0.25)] = TREES
    db = bytearray(open(f, 'rb').read()); j, _ = chunks(db)[b'RBIO']
    db[j + 20:j + 20 + w * hh] = out.tobytes()
    open(f + '.tmp', 'wb').write(db); os.replace(f + '.tmp', f)
    total += np.bincount(out.ravel(), minlength=256); changed += int((out != bio).sum())
t = total.sum()
print(f'{len(files)} tiles; {100 * changed / t:.1f}% of cells changed; now ' + ', '.join(f'{k} {100 * total[k] / t:.1f}%' for k in np.nonzero(total)[0]))
