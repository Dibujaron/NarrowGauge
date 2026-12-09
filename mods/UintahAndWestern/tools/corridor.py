"""List the terrain tiles along the located main line, for the map editor's corridor fetch.

Writes corridor.json in the mod folder: {"tiles": [[x, y], ...]}, every 500 m tile within
--width metres of the line, ordered outward from Myton (the end of the line) so a cancelled
fetch still leaves one connected stretch. The U&W code mod adds a "Fetch main-line corridor"
button to the editor's Fetch Terrain window that fetches these tiles (src/CorridorFetch.cs).

With --branches, the located branch lines (lore/terrain-survey/branches/*-located.json) follow
the main line's tiles, each from Myton outward, within --branch-width (wider: re-tracing them on
game terrain moves them tens of metres).

usage: python tools/corridor.py [--width 750] [--km 0 117] [--branches river vernal mtnhome] [--branch-width 1000]
"""
import argparse, json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ap = argparse.ArgumentParser(); ap.add_argument('--width', type=float, default=750)
ap.add_argument('--km', type=float, nargs=2, default=(0, 1e9))
ap.add_argument('--branches', nargs='*', default=[])
ap.add_argument('--branch-width', type=float, default=1000); a = ap.parse_args()
m = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'mainline.json')))
x, z, K = (np.array(m[k]) for k in ('x', 'z', 'km'))
s = (K >= a.km[0]) & (K <= a.km[1]); x, z, K = x[s], z[s], K[s]
L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; q = np.arange(0, L[-1], 100)
X, Z, Q = np.interp(q, L, x), np.interp(q, L, z), np.interp(q, L, K)
first = {}
def add(X, Z, w):                                     # points in order, Myton first
    for i in range(len(X)):
        for dx in np.arange(-w, w + 1, 125):
            for dz in np.arange(-w, w + 1, 125):
                if dx * dx + dz * dz > w ** 2: continue
                t = (int((X[i] + dx) // 500), int((Z[i] + dz) // 500))
                first.setdefault(t, len(first))
o = np.argsort(-Q); add(X[o], Z[o], a.width)
nmain = len(first)
for b in a.branches:                                  # branch files start at Myton
    d = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'branches', f'{b}-located.json')))
    bx, bz = np.array(d['x']), np.array(d['z']); bl = np.r_[0, np.cumsum(np.hypot(np.diff(bx), np.diff(bz)))]
    bq = np.arange(0, bl[-1], 100); add(np.interp(bq, bl, bx), np.interp(bq, bl, bz), a.branch_width)
    print(f'{b}: {bl[-1] / 1000:.1f} km, {len(first) - nmain} tiles'); nmain = len(first)
tiles = sorted(first, key=first.get)
have = {(t['x'], t['y']) for t in json.load(open(os.path.join(ROOT, 'Terrain', 'Terrain.json')))['tiles']}
json.dump({'width': a.width, 'tiles': [list(t) for t in tiles]}, open(os.path.join(ROOT, 'corridor.json'), 'w'))
print(f'corridor.json: {len(tiles)} tiles within {a.width:.0f} m of the line ({len(set(tiles) - have)} not fetched, ~{len(set(tiles) - have) * 0.6:.0f} MB)')
