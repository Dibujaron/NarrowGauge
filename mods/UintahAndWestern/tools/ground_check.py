"""Is every building on the ground? (punchlist 106; author, 2026-12-17: "a general 'is it on the ground' check for
buildings", after a shed at the Wellington coal transload stood with its walls in the air.)

usage: python tools/ground_check.py [--tol 0.25] [--prefix we-] [--buried 1.5] [--all]

For every Prop in Data/Map.json, compares the ground with the bottom of the model where the model is meant to meet
the ground, and lists the props that float (ground below their lowest wall, post or foundation by more than --tol).

- Western Structures props (dibujaron/ws-*): the model's real underside, tools/ws_bottoms.json, a 0.5 m grid of the
  lowest surface in each cell (WS tools/bottoms.py, re-run after re-exporting models). Cells whose lowest surface is
  more than 0.15 m above the model's base (galleries, bins on bents, roofs over tracks) don't meet the ground and are
  not checked; legs, walls and foundations are.
- Other props (the base game's): their footprint from tools/props.json, base at the origin, checked around its edge and
  across it (tolerance --tol + 0.15: their plinths are unknown). Props not in the catalog are counted, not checked.
- The ground is the terrain tiles (track beds are carved into them), then the masks that set it at run time: a
  prop's own foundation (RectangleMapMask with enableSetHeight in the pack's definitions, and props.json
  'foundation') and the map's RectangleMask objects with flattenHeightmap. Road builtins also blend the ground (20 m
  falloff) and are not modelled: a prop beside a street may show a small false gap.
- --buried D also lists props whose base is more than D m under the ground at a contact cell (doors in the bank;
  often meant, as at the smelter's bins, so off by default).

Exit status 1 when anything floats, so it can follow a map write.
"""
import argparse, json, math, os, sys
import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

ap = argparse.ArgumentParser()
ap.add_argument('--tol', type=float, default=0.25)
ap.add_argument('--prefix', default='', help='only objects whose id starts with this')
ap.add_argument('--buried', type=float, default=None)
ap.add_argument('--all', action='store_true', help='list every floating prop (default: the 60 worst)')
a = ap.parse_args()

M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
OBJ = M['objects']
CAT = json.load(open(os.path.join(ROOT, 'tools', 'props.json')))['props']
BOT = json.load(open(os.path.join(ROOT, 'tools', 'ws_bottoms.json')))
WSDEF = os.path.join(ROOT, '..', 'WesternStructures', 'pack', 'Definitions.json')
WS = {}   # identifier -> (model name, [foundation (cx, cz, sx, sz, dy)])
for o in json.load(open(WSDEF, encoding='utf-8'))['objects']:
    d = o['definition']
    fnd = []
    for c in d.get('components', {}).values():
        if c.get('kind') == 'RectangleMapMask' and c.get('enableSetHeight'):
            p = c.get('transform', {}).get('position', [0, 0, 0])
            fnd.append((p[0], p[2], c['size'][0], c['size'][1], p[1]))
    WS[o['identifier']] = (d.get('modelIdentifier', '').lstrip('./'), fnd)

T = rt.Terrain(os.path.join(ROOT, 'Terrain'))
SPANS = ('road-bridge', 'smelter-bridge', 'smelter-gallery')   # decks over ground that falls away under them


def heights(xs, zs):
    """Terrain heights at world points, NaN where no tile."""
    out = np.full(len(xs), np.nan)
    tx = np.floor(xs / T.size).astype(int); tz = np.floor(zs / T.size).astype(int)
    for key in set(zip(tx.tolist(), tz.tolist())):
        m = (tx == key[0]) & (tz == key[1])
        try: h = T.tile(*key)['height']
        except Exception: continue
        c = (xs[m] - key[0] * T.size) / T.size * (T.res - 1); r = (zs[m] - key[1] * T.size) / T.size * (T.res - 1)
        c0 = np.minimum(c.astype(int), T.res - 2); r0 = np.minimum(r.astype(int), T.res - 2)
        fc, fr = c - c0, r - r0
        out[m] = (h[r0, c0] * (1 - fc) * (1 - fr) + h[r0, c0 + 1] * fc * (1 - fr)
                  + h[r0 + 1, c0] * (1 - fc) * fr + h[r0 + 1, c0 + 1] * fc * fr)
    return out


def to_world(pos, yaw, sc, lx, lz):
    """Unity yaw turns local +Z to world bearing yaw: local (lx, lz) -> (lx cos + lz sin, -lx sin + lz cos)."""
    y = math.radians(yaw); c, s = math.cos(y), math.sin(y)
    lx = lx * sc[0]; lz = lz * sc[2]
    return pos[0] + lx * c + lz * s, pos[2] - lx * s + lz * c


def to_local(pos, yaw, xs, zs):
    y = math.radians(yaw); c, s = math.cos(y), math.sin(y)
    dx, dz = xs - pos[0], zs - pos[2]
    return dx * c - dz * s, dx * s + dz * c


# flatten masks: the map's RectangleMask objects (flattenHeightmap) and props' own foundations
masks = []   # (pos, yaw, half x, half z, height, order)
for k, v in OBJ.items():
    if v.get('kind') == 'RectangleMask' and v.get('flattenHeightmap'):
        sc = v.get('scale', [1, 1, 1])
        masks.append((v['position'], v['rotation'][1], v['sizeX'] * sc[0] / 2, v['sizeZ'] * sc[2] / 2, v['position'][1], v.get('order', 0)))
    elif v.get('kind') == 'Prop':
        ident = v.get('identifier', '')
        fl = WS[ident][1] if ident in WS else []
        if not fl and CAT.get(ident, {}).get('foundation'):
            p = CAT[ident]; fl = [((p['min'][0] + p['max'][0]) / 2, (p['min'][1] + p['max'][1]) / 2,
                                   p['max'][0] - p['min'][0], p['max'][1] - p['min'][1], 0.0)]
        for cx, cz, sx, sz, dy in fl:
            wx, wz = to_world(v['position'], v['rotation'][1], v.get('scale', [1, 1, 1]), cx, cz)
            masks.append(([wx, v['position'][1] + dy, wz], v['rotation'][1], sx / 2, sz / 2, v['position'][1] + dy, 1))
# road builtins: the ground is blended to the spline (+ yOffset) across the width (20 m falloff not modelled)
roads = []   # (ax, az, ay, bx, bz, by, half width)
for v in OBJ.values():
    if v.get('builtinId') != 'road': continue
    pts = [v['params']['points'][k] for k in sorted(v['params']['points'])]
    o = v['position']; dy = v['params'].get('yOffset', 0.0)
    for p, q in zip(pts, pts[1:]):
        roads.append((o[0] + p['position'][0], o[2] + p['position'][2], o[1] + p['position'][1] + dy,
                      o[0] + q['position'][0], o[2] + q['position'][2], o[1] + q['position'][1] + dy,
                      min(p.get('width', 6.0), q.get('width', 6.0)) / 2))
RD = np.array(roads) if roads else np.zeros((0, 7))
rtree = cKDTree((RD[:, [0, 1]] + RD[:, [3, 4]]) / 2) if len(RD) else None
rrad = float((np.hypot(RD[:, 3] - RD[:, 0], RD[:, 4] - RD[:, 1]) / 2 + RD[:, 6]).max()) if len(RD) else 0.0
mtree = cKDTree(np.array([[m[0][0], m[0][2]] for m in masks])) if masks else None
mrad = max((math.hypot(m[2], m[3]) for m in masks), default=0)


def ground(xs, zs):
    g = heights(xs, zs)
    cx, cz = xs.mean(), zs.mean(); r = float(np.hypot(xs - cx, zs - cz).max()) + mrad
    if rtree is not None:
        for i in rtree.query_ball_point([cx, cz], r - mrad + rrad):
            ax, az, ay, bx, bz, by, hw = RD[i]
            dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz or 1.0
            t = np.clip(((xs - ax) * dx + (zs - az) * dz) / L2, 0, 1)
            near = np.hypot(xs - ax - t * dx, zs - az - t * dz) <= hw
            g[near] = ay + t[near] * (by - ay)
    for i in ([] if mtree is None else sorted(mtree.query_ball_point([cx, cz], r), key=lambda i: masks[i][5])):
        pos, yaw, hx, hz, h, order = masks[i]
        lx, lz = to_local(pos, yaw, xs, zs)
        inside = (np.abs(lx) <= hx) & (np.abs(lz) <= hz)
        g[inside] = h
    return g


def samples(ident):
    """Contact points of a model, local (x, z, lowest y), and the tolerance to use."""
    if ident in WS and WS[ident][0] in BOT:
        b = BOT[WS[ident][0]]
        Y = np.array([[np.nan if y is None else y for y in row] for row in b['y']], dtype=float)
        name = WS[ident][0]
        foot = np.nanmin(Y) + 0.5 if name.startswith(SPANS) else 0.15   # bridges and galleries: only the piers' and bents' feet
        j, i = np.nonzero(Y <= foot)
        if len(i) > 4000:                                       # big models: a spread subset
            k = np.linspace(0, len(i) - 1, 4000).astype(int); i, j = i[k], j[k]
        return b['x0'] + (i + 0.5) * b['cell'], b['z0'] + (j + 0.5) * b['cell'], Y[j, i], a.tol
    if ident in CAT:
        if CAT[ident].get('part'): return 'part'       # stacked on another prop (false fronts, roofs)
        p = CAT[ident]; (x0, z0), (x1, z1) = p['min'], p['max']
        n = 6
        xs, zs = np.meshgrid(np.linspace(x0, x1, n), np.linspace(z0, z1, n))
        return xs.ravel(), zs.ravel(), np.zeros(n * n), a.tol + 0.15
    return None


rows, buried, skipped, checked = [], [], {}, 0
for k, v in OBJ.items():
    if v.get('kind') != 'Prop' or not k.startswith(a.prefix): continue
    ident = v.get('identifier', '')
    s = samples(ident)
    if s == 'part': continue
    if s is None:
        skipped[ident] = skipped.get(ident, 0) + 1; continue
    lx, lz, ly, tol = s
    if not len(lx): continue
    sc = v.get('scale', [1, 1, 1])
    y = math.radians(v['rotation'][1]); c, sn = math.cos(y), math.sin(y)
    X = v['position'][0] + lx * sc[0] * c + lz * sc[2] * sn
    Z = v['position'][2] - lx * sc[0] * sn + lz * sc[2] * c
    g = ground(X, Z)
    if np.isnan(g).all(): continue
    checked += 1
    bottom = v['position'][1] + ly * sc[1]
    gap = bottom - g                                            # > 0: air under the model
    w = int(np.nanargmax(gap))
    if gap[w] > tol:
        rows.append((float(gap[w]), k, ident, float(np.nanmean(gap > tol)), X[w], Z[w]))
    if a.buried is not None:
        over = g - (v['position'][1] + 0.0)
        u = int(np.nanargmax(over))
        if over[u] > a.buried: buried.append((float(over[u]), k, ident, X[u], Z[u]))

rows.sort(reverse=True)
print(f'ground check: {checked} props checked, {sum(skipped.values())} not in the catalogs ({len(skipped)} kinds), '
      f'{len(rows)} floating by more than {a.tol} m (catalog props {a.tol + 0.15} m)')
for gap, k, ident, share, x, z in (rows if a.all else rows[:60]):
    print(f'  {gap:5.2f} m  {k}  {ident}  ({share:.0%} of its contact floats; worst at {x:.1f}, {z:.1f})')
if len(rows) > 60 and not a.all: print(f'  ... {len(rows) - 60} more (--all)')
if buried:
    buried.sort(reverse=True)
    print(f'{len(buried)} props buried by more than {a.buried} m:')
    for d, k, ident, x, z in buried[:40]: print(f'  {d:5.2f} m  {k}  {ident}  (at {x:.1f}, {z:.1f})')
sys.exit(1 if rows else 0)
