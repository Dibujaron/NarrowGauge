"""Moon Lake's wooded shore (punchlist 69f; author 2026-12-17: "Needs some real foliage and trees around the lake, it's
wetter there").

usage (from the mod folder): python lore/moonlake/shore_trees.py [--write]

Land cover Trees (50) in groves round the lake: from the water's edge out to --reach m, dense at the water (--near of the
ground wooded) thinning to --far at the reach, switched on and off by smooth noise so it reads as groves and glades,
not a ring. Never on Water or Built, nor near the track (--clear-track), the resort's and camp's buildings, pads and
roads, the dam and its spillway (lore/moonlake/dam.json's box), or the hotel's lawn toward the lake. Grass (30) in a
narrow strip at the water where it isn't wooded: the wet margin.

The water's edge: the lake's ribbons (lake-moon-*, tools/lake_to_map.py) less 5 m, as resort.py. Written into both the
pre-carve copy (roadbed.py rebuilds land cover from it) and the live tiles. Seeded, so a re-run gives the same groves.
"""
import argparse, json, math, os, struct, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import terrain_paths as tp
from smooth import chunks, name, read_heights
ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true')
ap.add_argument('--sets', default='precarve,live', help='tile sets to write: precarve, live (tools/build_world_terrain.py: precarve)')
ap.add_argument('--reach', type=float, default=150.0); ap.add_argument('--near', type=float, default=0.85); ap.add_argument('--far', type=float, default=0.2)
ap.add_argument('--clear-track', type=float, default=14.0)
a = ap.parse_args()
WATER, GRASS, TREES, BUILT = 10, 30, 50, 80
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); O = M['objects']; N = M['graph']['nodes']
RIB = []
for k in [k for k in O if k.startswith('lake-moon-')]:
    pts = list(O[k]['params']['points'].values()); b = np.array(O[k]['position'])
    RIB.append((np.array([[b[0] + p['position'][0], b[2] + p['position'][2]] for p in pts]), np.array([p['width'] for p in pts])))
lo_x = min(r[0][:, 0].min() - r[1].max() / 2 for r in RIB) - a.reach; hi_x = max(r[0][:, 0].max() + r[1].max() / 2 for r in RIB) + a.reach
lo_z = min(r[0][:, 1].min() - r[1].max() / 2 for r in RIB) - a.reach; hi_z = max(r[0][:, 1].max() + r[1].max() / 2 for r in RIB) + a.reach
meta = json.load(open(os.path.join(tp.LIVE, 'Terrain.json'))); size = meta['tileDimension']
DB = np.array(json.load(open(os.path.join(HERE, 'dam.json')))['box']) + np.array([[-25, -25], [25, 25]])
# keep-outs: track nodes, the camp's and resort's objects (buildings, pads), roads' points
trk = np.array([[n['position'][0], n['position'][2]] for n in N.values() if lo_x < n['position'][0] < hi_x and lo_z < n['position'][2] < hi_z])
bld = [(np.array(o['position'])[[0, 2]], max(o.get('sizeX', 20), o.get('sizeZ', 20)) / 2 + 6 if o.get('kind') == 'RectangleMask' else 14.0)
       for k, o in O.items() if k.startswith(('lt-ml', 'lt-mlr-')) and 'position' in o and o.get('builtinId') != 'road']
road = []
for k, o in O.items():
    if o.get('builtinId') == 'road' and k.startswith(('lt-ml', 'lt-mlr-', 'lr-', 'lt-mth-')):
        b = np.array(o['position']); road += [[b[0] + p['position'][0], b[2] + p['position'][2]] for p in o['params']['points'].values()]
road = np.array(road) if road else np.zeros((0, 2))
hot = O.get('lt-mlr-001-moon-lake-hotel')
lawn = None
if hot:                                              # the lawn before the veranda: 40 m out, the hotel's width
    y = math.radians(hot['rotation'][1]); fx = np.array([math.cos(y), -math.sin(y)]); fz = np.array([math.sin(y), math.cos(y)])
    lawn = (np.array(hot['position'])[[0, 2]], fx, fz)

def dist_ribbon(q):
    """Distance outside the lake (negative inside), from the ribbons less 5 m."""
    d = np.full(len(q), 1e9)
    for P, W in RIB:
        for (p0, w0), (p1, w1) in zip(zip(P, W), zip(P[1:], W[1:])):
            v = p1 - p0; t = np.clip(((q - p0) @ v) / max(v @ v, 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(*(q - (p0 + t[:, None] * v)).T) - ((w0 + (w1 - w0) * t) / 2 - 5.0))
    return d

def near(q, pts, r):
    if len(pts) == 0: return np.zeros(len(q), bool)
    from scipy.spatial import cKDTree
    return cKDTree(pts).query(q, distance_upper_bound=r)[0] < r

def world_noise(X, Z, cell=45.0, seed=1902):
    """Smooth value noise keyed to world position (two octaves): the same at a tile's edge from either side."""
    out = np.zeros_like(X)
    for c_, w_ in ((cell, 1.0), (cell / 2.5, 0.45)):
        gx, gz = X / c_, Z / c_; ix, iz = np.floor(gx).astype(np.int64), np.floor(gz).astype(np.int64); fx, fz = gx - ix, gz - iz
        def h(i, k):
            v = (i * 73856093) ^ (k * 19349663) ^ (seed * 83492791 + int(c_ * 1000))
            v = (v ^ (v >> 13)) * 1274126177; v = v ^ (v >> 16)
            return (v & 0xFFFF) / 65535.0 * 2 - 1
        sx, sz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
        out += w_ * ((h(ix, iz) * (1 - sx) + h(ix + 1, iz) * sx) * (1 - sz) + (h(ix, iz + 1) * (1 - sx) + h(ix + 1, iz + 1) * sx) * sz)
    return out / 0.475                                       # unit spread (std 1), as the threshold assumes
done = []
for d_ in ([{'precarve': tp.PRECARVE, 'live': tp.LIVE}[s] for s in a.sets.split(',')] if a.write else [tp.LIVE]):
    for tx in range(int(np.floor(lo_x / size)), int(np.floor(hi_x / size)) + 1):
        for ty in range(int(np.floor(lo_z / size)), int(np.floor(hi_z / size)) + 1):
            p = os.path.join(d_, name(tx, ty))
            if not os.path.exists(p): continue
            b = bytearray(open(p, 'rb').read()); c = chunks(b); j, _ = c[b'RBIO']; bw, bh = struct.unpack('<II', b[j+12:j+20])
            bio = np.frombuffer(bytes(b[j+20:j+20+bw*bh]), 'u1').reshape(bh, bw).copy()
            g = (np.arange(bw) + 0.5) / bw * size
            X, Z = np.meshgrid(tx * size + g, ty * size + g); q = np.c_[X.ravel(), Z.ravel()]
            dw = dist_ribbon(q).reshape(X.shape)
            band = (dw > 0) & (dw < a.reach)
            if not band.any(): continue
            noise = world_noise(X, Z)
            want = a.near + (a.far - a.near) * np.clip(dw / a.reach, 0, 1)            # share wooded at this distance
            from scipy.stats import norm
            wooded = band & (noise > norm.ppf(1 - np.clip(want, 0.01, 0.99)))
            keep = (bio == WATER) | (bio == BUILT)
            keep |= ((X > DB[0, 0]) & (X < DB[1, 0]) & (Z > DB[0, 1]) & (Z < DB[1, 1]))
            keep |= near(q, trk, a.clear_track).reshape(X.shape)
            keep |= near(q, road, 7.0).reshape(X.shape)
            for c_, r_ in bld: keep |= np.hypot(X - c_[0], Z - c_[1]) < r_
            if lawn:
                o_, fx, fz = lawn; v = np.dstack([X - o_[0], Z - o_[1]])
                lx, lz = v @ fx, v @ fz; keep |= (lx > -30) & (lx < 45) & (np.abs(lz) < 24)
            margin = (dw > 0) & (dw < 10) & ~wooded & ~keep
            n_t = int((wooded & ~keep & (bio != TREES)).sum())
            bio[wooded & ~keep] = TREES; bio[margin] = GRASS
            done.append((d_ == tp.LIVE, tx, ty, n_t, int(margin.sum())))
            if a.write:
                b[j+20:j+20+bw*bh] = bio.tobytes(); open(p + '.tmp', 'wb').write(b); os.replace(p + '.tmp', p)
cell = (size / 256) ** 2
for live, tx, ty, n_t, n_m in done:
    if live: print(f'tile {tx},{ty}: +{n_t * cell / 1e4:.1f} ha wooded, {n_m * cell / 1e4:.1f} ha wet margin')
print(f"{sum(d[3] for d in done if d[0]) * cell / 1e4:.0f} ha of new trees round the lake" + ('' if a.write else ' (dry run)'))
