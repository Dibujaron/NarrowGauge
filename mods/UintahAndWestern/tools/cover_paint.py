"""Paint land cover into the terrain tiles along polylines, from lore/**/cover.json.

Why: in game only the tiles' own land cover draws some grounds. Wellington's Front Street (2026-12-14): the fetched
land cover's Built (80) draws as light town ground, but a map mask with biome 80 over the street showed nothing, so
the street read as bare desert. Painted into the tiles, it draws as the town's ground east of it.

cover.json: {"paints": [{"name": ..., "class": 80, "half": 7.0, "fuzz": 1.5, "line": [[x, z], ...]}, ...]}
  Cells within `half` m of the line take `class`; the last `fuzz` m are dithered (a cell there takes the class with a
  chance falling to 0 at `half`), so the edge isn't a hard rectangle. Water (10) is never painted over.

Only land cover changes (no heights), and the result depends only on the cover files and each tile's own cells, so a
rerun gives the same tiles: it can run any number of times. Paints both the pre-carve set (so a rebuild keeps it:
tools/build_world_terrain.py runs this after the pits, before the carve) and the live tiles (so no carve is needed
after a change). A paint that is removed from a cover file leaves its cells painted until the tiles are rebuilt.
**Rerun this after tools/pit_dig.py** on a plan whose pit shares a tile with a paint (the smelter's slag bank and
Front Street share tile -116_-145): pit_dig restores each tile it digs from its snapshot, land cover too.

usage: python tools/cover_paint.py [--write] [--sets precarve,live]
"""
import argparse, glob, json, math, os, struct, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smooth import chunks, name
import terrain_paths as tp

WATER = 10
ap = argparse.ArgumentParser()
ap.add_argument('--write', action='store_true')
ap.add_argument('--sets', default='precarve,live', help='tile sets to paint: precarve, live (comma separated)')
a = ap.parse_args()
dirs = {'precarve': tp.PRECARVE, 'live': os.environ.get('UW_TERRAIN') or tp.LIVE}
covers = sorted(glob.glob(os.path.join(tp.ROOT, 'lore', '**', 'cover.json'), recursive=True))
paints = [dict(p, src=os.path.relpath(f, tp.ROOT)) for f in covers for p in json.load(open(f, encoding='utf-8'))['paints']]
if not paints: sys.exit('no cover.json paints')

def dense(L):
    A = np.array(L, float); out = []
    for p0, p1 in zip(A[:-1], A[1:]):
        k = max(1, int(np.hypot(*(p1 - p0)) / 0.5))
        out += [p0 + (p1 - p0) * t for t in np.arange(k) / k]
    return np.array(out + [A[-1]])

for set_ in a.sets.split(','):
    D = dirs[set_]
    meta = json.load(open(os.path.join(D, 'Terrain.json'))); size = meta['tileDimension']
    have = {(t['x'], t['y']) for t in meta['tiles']}
    todo = {}
    for p in paints:
        pts = dense(p['line']); r = p['half']
        x0, z0 = pts.min(0) - r; x1, z1 = pts.max(0) + r
        for tx in range(int(math.floor(x0 / size)), int(math.floor(x1 / size)) + 1):
            for ty in range(int(math.floor(z0 / size)), int(math.floor(z1 / size)) + 1):
                if (tx, ty) in have: todo.setdefault((tx, ty), []).append((p, pts))
    for (tx, ty), ps in sorted(todo.items()):
        path = os.path.join(D, name(tx, ty))
        if not os.path.exists(path): print(f'  {set_}: {name(tx, ty)} missing'); continue
        b = bytearray(open(path, 'rb').read()); i, _ = chunks(bytes(b))[b'RBIO']
        bw, bh = struct.unpack('<II', b[i + 12:i + 20])
        bio = np.frombuffer(bytes(b[i + 20:i + 20 + bw * bh]), 'u1').reshape(bh, bw).copy()
        cx = tx * size + (np.arange(bw) + 0.5) * size / bw; cz = ty * size + (np.arange(bh) + 0.5) * size / bh
        X, Z = np.meshgrid(cx, cz)
        rng = np.random.default_rng(zlib.crc32(name(tx, ty).encode())); u = rng.random((bh, bw))   # same dither every run
        new = bio.copy(); n_ = 0
        for p, pts in ps:
            from scipy.spatial import cKDTree
            d, _ = cKDTree(pts).query(np.c_[X.ravel(), Z.ravel()], distance_upper_bound=p['half'] + 1)
            d = d.reshape(bh, bw); fz = max(p.get('fuzz', 0.0), 1e-6)
            chance = np.clip((p['half'] - d) / fz, 0, 1)
            m = (u < chance) & (new != WATER)
            n_ += int((m & (new != p['class'])).sum()); new[m] = p['class']
        print(f'  {set_}: {name(tx, ty)}: {n_} cells to {sorted({p["class"] for p, _ in ps})} ({", ".join(p["name"] for p, _ in ps)})')
        if a.write and (new != bio).any():
            b[i + 20:i + 20 + bw * bh] = new.tobytes()
            open(path + '.tmp', 'wb').write(b); os.replace(path + '.tmp', path)
print(f'{len(paints)} paints from {len(covers)} cover files' + ('' if a.write else ' (dry: --write to paint)'))
