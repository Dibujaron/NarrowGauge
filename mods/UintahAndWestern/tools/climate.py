"""The map's climate, worked out from the real terrain: climate.bin, read by src/Regions.cs (author, 2026-12-31:
"I'd love to get crazy with like, rain shadows and stuff. Valleys should be fertile, windswept places not so much").

Two fields, 0 to 1, on a grid of CELL metres over the whole map:
- moisture: rain and snow from storms out of the southwest to northwest over the Wasatch, the Tavaputs and the Uintas (air
  parcels marched over the ground: climbing wrings them out, and the ground behind lies in the rain shadow), plus height; then where the water goes and stays: valley floors, draws and riversides gain, north slopes
  keep theirs, crests and steep south faces lose it.
- wind: how exposed the ground is to that wind (Winstral's Sx: the steepest angle to the ground upwind), and how far it
  stands above the country round it. Crests and open benches near 1, lee slopes and canyon floors near 0.

Ground: the Copernicus 30 m elevation in lore/terrain-survey/dem30 (git-ignored, fetched on first use), which reaches far
enough west for the storms. Of Terrain/ only the list of tiles and the land
cover's water and trees are read; away from them the fields are 0
so the file stays small.

climate.bin: gzip of 'UWCL', i32 version 1, i32 columns, i32 rows, f32 x0, f32 z0, f32 cell, then rows of (moisture u8,
wind u8), south row first, west column first; (x0, z0) is the south-west corner of the first cell.

usage: python tools/climate.py [--plot PNG]
"""
import argparse, gzip, json, math, os, struct, sys, time
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey')); import dem
CELL = 30.0
WIND_FROM = 245.0                                     # degrees: the strong winds, west-southwest
TRACKS = [(215, .35), (250, .40), (290, .25)]         # (degrees the storms come from, share): southwest, west-southwest, northwest
MARGIN = 2                                            # tiles of ground kept round the map's own

def sample(big, corner, X, Z):
    lat_top, lon_left, px = corner
    lat, lon = dem.latlon(X, Z)
    return ndimage.map_coordinates(big, [(lat_top - lat) / px, (lon - lon_left) / px], order=1, mode='nearest').astype(np.float32)

def grid(x0, z0, nx, nz, c):
    return np.meshgrid(x0 + (np.arange(nx) + .5) * c, z0 + (np.arange(nz) + .5) * c)

def storms(H, c):
    """Rain and snow from air parcels carried over the ground along each storm track, water lost as they climb and the air
    drying as it sinks: 0 and up. Rotated so that the wind runs along the rows, then marched downwind a column at a time."""
    total = 0
    for came_from, share in TRACKS:
        ang = 270.0 - came_from                        # degrees from due east to the way the wind blows
        R = ndimage.rotate(H, ang, order=1, mode='nearest', reshape=True)     # row index runs north, so this turns it onto +x
        q = np.full(R.shape[0], 1.0); damp = np.full(R.shape[0], 0.5); P = np.zeros_like(R)
        for i in range(1, R.shape[1]):
            dh = R[:, i] - R[:, i - 1]
            damp = np.clip(damp + dh / 900.0 + (0.42 - damp) * c / 40000.0, 0, 1)          # lifted air saturates, sinking air dries
            fall = q * damp ** 2 * (0.10 * c / 10000.0 + np.clip(dh, 0, None) / 2600.0)
            q = np.clip(q - fall * 0.8 + (1 - q) * c / 250000.0, 0.05, 1)
            P[:, i] = fall / (c / 10000.0)
        P = ndimage.gaussian_filter(P, 2500 / c)       # drops drift as they fall
        B = ndimage.rotate(P, -ang, order=1, reshape=False)
        r0, c0 = (B.shape[0] - H.shape[0]) // 2, (B.shape[1] - H.shape[1]) // 2
        total = total + share * B[r0:r0 + H.shape[0], c0:c0 + H.shape[1]]
    return total

def shelter(H, c, reach=900.0):
    """Sx: the steepest angle (radians) up to the ground upwind, averaged over 40 degrees of wind."""
    out = np.zeros_like(H)
    for off in (-20, 0, 20):
        th = math.radians(WIND_FROM + off); ux, uz = math.sin(th), math.cos(th)
        best = np.full_like(H, -1.0)
        for d in np.geomspace(c * 1.5, reach, 9):
            up = np.full_like(H, np.nan); dx, dz = int(round(ux * d / c)), int(round(uz * d / c))
            a0, a1 = max(0, -dz), H.shape[0] - max(0, dz); b0, b1 = max(0, -dx), H.shape[1] - max(0, dx)
            up[a0:a1, b0:b1] = H[a0 + dz:a1 + dz, b0 + dx:b1 + dx]
            best = np.fmax(best, (up - H) / d)
        out += np.arctan(best) / 3
    return out

def _wet_cells(job):
    """Share of water and of riverside trees in each CELL-ish block of a tile's land cover."""
    path, tx, ty = job
    from rrterrain import read_tile
    b = read_tile(path)['bio']; k = b.shape[0] // 16
    return tx, ty, np.isin(b, (10, 50, 60)).reshape(16, k, 16, k).mean((1, 3)).astype(np.float32)

def waterside(tiles, X, Z, X0, Z0, H):
    """0 to 1: near the rivers, creeks and their cottonwoods (Water, Trees, Wetland land cover in the live tiles). The
    broad river valleys of the basin are too flat to read as valleys from their shape."""
    from multiprocessing import Pool
    from rrterrain import fmt
    jobs = [(os.path.join(ROOT, 'Terrain', f'tile_{fmt(x)}_{fmt(y)}.riff'), x, y) for x, y in tiles]
    jobs = [j for j in jobs if os.path.exists(j[0])]
    c = 500 / 16; W = np.zeros((int(H.shape[0] * CELL / c) + 2, int(H.shape[1] * CELL / c) + 2), np.float32)
    with Pool(min(12, os.cpu_count() or 1)) as p:
        for tx, ty, w in p.imap_unordered(_wet_cells, jobs, chunksize=64):
            i, j = int((ty * 500 - Z0) / c), int((tx * 500 - X0) / c); W[i:i + 16, j:j + 16] = w
    W = ndimage.gaussian_filter(W, 130 / c)
    W = ndimage.map_coordinates(W, [(Z - Z0) / c - .5, (X - X0) / c - .5], order=1, mode='nearest')
    return smooth(ramp(W, 0.02, 0.22)) * ramp(H, 2250, 2050)      # the mountain forest is not a riverbank

ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
smooth = lambda t: t * t * (3 - 2 * t)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--plot'); a = ap.parse_args(); t0 = time.time()
    tiles = [(t['x'], t['y']) for t in json.load(open(os.path.join(ROOT, 'Terrain', 'Terrain.json')))['tiles']]
    xs, ys = np.array(tiles).T
    X0, Z0 = (xs.min() - MARGIN) * 500.0, (ys.min() - MARGIN) * 500.0
    nx = int(math.ceil(((xs.max() + 1 + MARGIN) * 500.0 - X0) / CELL)); nz = int(math.ceil(((ys.max() + 1 + MARGIN) * 500.0 - Z0) / CELL))
    big, corner = dem.load((39.0, 41.0 - 1e-6, -112.0, -109.0 - 1e-6))
    # the storms, at 300 m over everything the elevation covers
    c = 300.0; gx0, gz0, gnx, gnz = -160000.0, -128000.0, 815, 715
    coarse = ndimage.uniform_filter(big, 11)
    G = sample(coarse, corner, *grid(gx0, gz0, gnx, gnz, c))
    rain = storms(G, c)
    gX, gZ = grid(gx0, gz0, gnx, gnz, c); here = (gX > X0) & (gX < X0 + nx * CELL) & (gZ > Z0) & (gZ < Z0 + nz * CELL)
    wet = smooth(ramp(rain, *np.percentile(rain[here], [8, 92])))      # 0 deep in a rain shadow, 1 on the wettest heights
    X, Z = grid(X0, Z0, nx, nz, CELL)
    H = sample(big, corner, X, Z)
    wet = ndimage.map_coordinates(wet, [(Z - gz0) / c - .5, (X - gx0) / c - .5], order=1, mode='nearest')
    high = ramp(H, 1550, 2700)
    n = lambda m: max(3, int(m / CELL) | 1)
    Hs = ndimage.gaussian_filter(H, 1.0)
    def above(win):                                   # height over the lowest ground about, eased so no boxes show
        return Hs - ndimage.gaussian_filter(ndimage.minimum_filter(Hs, n(win)), win / CELL / 4)
    floor = 1 - smooth(ramp(above(1500), 4, 55))      # the floors of valleys and canyons
    draw = smooth(ramp(ndimage.gaussian_filter(H, 120 / CELL) - Hs, 0.3, 5))
    crest = smooth(ramp(Hs - ndimage.gaussian_filter(H, 420 / CELL), 2, 28))
    gz, gx = np.gradient(Hs, CELL); steep = np.hypot(gx, gz)
    relief = smooth(ramp(ndimage.gaussian_filter(steep, 700 / CELL), 0.02, 0.10))   # a flat bench has no "valley floor"
    north = np.clip(-gz, -0.6, 0.6) / 0.6
    Sx = shelter(H, CELL)
    wind = smooth(1 - ramp(Sx, -0.02, 0.16)) * 0.6 + crest * 0.4
    wind = np.clip(ndimage.gaussian_filter(wind, 1.0), 0, 1)
    moist = 0.10 + 0.34 * wet + 0.22 * high + 0.34 * floor * relief + 0.16 * draw + 0.42 * waterside(tiles, X, Z, X0, Z0, H) + 0.10 * north - 0.20 * wind - 0.10 * crest
    near = np.zeros((int(ys.max() - ys.min()) + 1 + 2 * MARGIN, int(xs.max() - xs.min()) + 1 + 2 * MARGIN), bool)
    near[ys - ys.min() + MARGIN, xs - xs.min() + MARGIN] = True
    own = near.copy(); near = ndimage.binary_dilation(near, np.ones((3, 3)))
    at = lambda m: m[np.clip(((Z - Z0) // 500).astype(int), 0, m.shape[0] - 1), np.clip(((X - X0) // 500).astype(int), 0, m.shape[1] - 1)]
    own, near = at(own), at(near)
    lo, hi = np.percentile(moist[own], [2, 98]); moist = np.clip((moist - lo) / (hi - lo), 0, 1)
    out = np.stack([moist, wind], -1); out[~near] = 0
    b = np.round(out * 255).astype('u1')
    raw = b'UWCL' + struct.pack('<iiifff', 1, nx, nz, X0, Z0, CELL) + b.tobytes()
    p = os.path.join(ROOT, 'climate.bin'); tmp = p + '.tmp'
    with open(tmp, 'wb') as f: f.write(gzip.compress(raw, 6, mtime=0))
    os.replace(tmp, p)
    print(f'climate.bin: {nx} x {nz} cells of {CELL:.0f} m, {os.path.getsize(p) / 1e6:.1f} MB, {time.time() - t0:.0f} s')
    for l in json.load(open(os.path.join(ROOT, 'labels.json'), encoding='utf-8'))['labels']:
        i, j, r = int((l['x'] - X0) / CELL), int((l['z'] - Z0) / CELL), int(1500 / CELL)
        w = np.s_[max(0, j - r):j + r, max(0, i - r):i + r]; o = own[w]
        if o.any():
            q = lambda A: ' '.join(f'{v:.2f}' for v in np.percentile(A[w][o], [10, 50, 90]))
            print(f"  {l['text']:20s} storms {wet[w][o].mean():.2f}  moisture {q(moist)}  wind {q(wind)}")
    if a.plot:
        from PIL import Image
        sh = np.clip(1 - 1.5 * gx, .5, 1.4)[..., None]
        ca, cb = np.array([205, 150, 95.]), np.array([30, 110, 70.])
        A = (ca + (cb - ca) * moist[..., None]) * sh; B = (np.array([40, 60, 110.]) + np.array([210, 180, 130.]) * wind[..., None]) * sh
        W = ((np.array([190, 120, 70.]) + np.array([-160, 0, 110.]) * wet[..., None])) * sh
        for q in (A, B): q[~own] = q[~own] * .35 + 150
        im = np.concatenate([W, A, B], 1)[::-4, ::4]
        Image.fromarray(np.clip(im, 0, 255).astype('u1')).save(a.plot)

if __name__ == '__main__': main()
