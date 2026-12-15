"""Carry creek ends that stop short of the creek they drain into on to it (beta punchlist, author 2026-12-13: "never
going to see them in playtesting, just fix them all").

creeks_all.py joins a tributary only when its end is within 40 m (and the main's half width + 25 m). Ends further off
stay square in the open: a trace that stopped at a flat (--valley-depth), the branch traces that stopped 150 m from a
main-line creek (--avoid), and gaps inside one river (an end facing the next trace's head, as the Uinta at Fort
Duchesne, 2026-12-13). This works on the saved traces (lore/terrain-survey/creeks/creek-*.npy and creeks-branches/
bcreek-*.npy) and the map's duchesne-river object, so a retrace (creeks_all.py without --map-only) undoes it: rerun
this after one.

For each trace's downstream end with another creek's centreline 5-MAX m away (nearest point):
- into the side of the other creek (a tributary): carried there, its water stepping down;
- onto the other trace's head (one river in two pieces): carried to that head;
- skipped, with the reason, when the other creek's water there is more than --up m above the end's (not downhill),
  when the lowest ground (within 8 m) between rises more than --ridge m above the end's water (a real divide, or a sink), when both ends
  face each other (two ends into a flat: look by hand), or when the end is off the kept tiles (never seen).
A head joined this way is widened over its taper (its first 400 m) to the end's width.
New points every 10 m along the straight line, each dropped to the lowest pre-carve ground within 8 m (as the traces),
water never rising downstream; the last three no wider than 70% of the other creek and the end on its centreline a
little below its water (creeks_all.py's join rule, so the square end lies under the other water).

Then: creeks_all.py --map-only, and --map-only --prefix bcreek with UW_CREEKS=lore/terrain-survey/creeks-branches,
and lake_to_map.py --name moon --seed -36600 41600 (the map-only rewrite puts back the creeks the lake clipped).

usage: python tools/creek_joins.py [--max 150] [--write]
"""
import argparse, glob, json, os, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey'))
import rrterrain as rt
import cost

ap = argparse.ArgumentParser()
ap.add_argument('--max', type=float, default=150.0, help='m: ends this far or nearer from another creek centreline')
ap.add_argument('--min', type=float, default=5.0, help='m: nearer than this past the other water is already joined')
ap.add_argument('--up', type=float, default=0.5, help='m: the other water may sit at most this far above the end')
ap.add_argument('--ridge', type=float, default=2.0, help='m: ground between may rise at most this far above the end water')
ap.add_argument('--precarve', default='C:/Users/dibuj/dev/uw-terrain-precarve')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

SV = os.path.join(ROOT, 'lore', 'terrain-survey')
files = sorted(glob.glob(os.path.join(SV, 'creeks', 'creek-*.npy'))) + sorted(glob.glob(os.path.join(SV, 'creeks-branches', 'bcreek-*.npy')))
T = {os.path.basename(f)[:-4]: np.load(f) for f in files}; path = {os.path.basename(f)[:-4]: f for f in files}
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
d = M['objects']['duchesne-river']; o = np.array(d['position'])
T['duchesne-river'] = np.array([[*(np.array(v['position']) + o), v['width'], 0.0] for _, v in sorted(d['params']['points'].items())])
TILES = {(t['x'], t['y']) for t in json.load(open(os.path.join(ROOT, 'Terrain', 'Terrain.json')))['tiles']}
G = rt.Terrain(os.path.join(ROOT, 'Terrain')); G.dir = a.precarve

def dense(q, step=4.0):
    L = np.r_[0, np.cumsum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])))]; s = np.r_[np.arange(0, L[-1], step), L[-1]]
    return np.c_[[np.interp(s, L, q[:, k]) for k in range(4)]].T, s
names = list(T); DS = [dense(T[n]) for n in names]
own = np.concatenate([np.full(len(v[0]), i) for i, v in enumerate(DS)]); A = np.concatenate([v[0] for v in DS])
along = np.concatenate([v[1] for v in DS]); tree = cKDTree(A[:, [0, 2]])

def low(x, z): return min(G.height(x + dx, z + dz) for dx in (-8, 0, 8) for dz in (-8, 0, 8))

ends = {}
for i, n in enumerate(names):
    if n == 'duchesne-river': continue
    e = T[n][-1]
    js = [j for j in tree.query_ball_point([e[0], e[2]], a.max + 60) if own[j] != i]
    if not js: continue
    j = min(js, key=lambda j: np.hypot(A[j, 0] - e[0], A[j, 2] - e[2]))
    gap = np.hypot(A[j, 0] - e[0], A[j, 2] - e[2]) - A[j, 3] / 2
    if a.min < gap <= a.max: ends[n] = (j, gap)

done, skipped, out = [], [], {}
for n, (j, gap) in sorted(ends.items(), key=lambda t: t[1][1]):
    q = out.get(n, T[n]); e = q[-1]; tn = names[own[j]]; mx, my, mz, mw = A[j]
    head = along[j] < 30.0 and tn != 'duchesne-river'
    tail = along[j] > DS[own[j]][1][-1] - 30.0
    why = None
    if (int(e[0] // cost.TILE), int(e[2] // cost.TILE)) not in TILES: why = 'end off the kept tiles'
    elif tail and tn in ends and names[own[ends[tn][0]]] == n: why = f'faces {tn}\'s end (two ends into a flat)'
    elif my > e[1] + a.up: why = f'{tn} water {my - e[1]:+.1f} m above the end'
    if why is None:
        L = np.hypot(mx - e[0], mz - e[2]); k = max(int(L // 10), 1)
        P = [(e[0] + (mx - e[0]) * t, e[2] + (mz - e[2]) * t) for t in np.arange(1, k) / k]
        try: g = [low(x, z) for x, z in P]
        except (FileNotFoundError, KeyError, TypeError): g = None
        if g is None: why = 'ground missing between'
        elif P and max(g) > e[1] + a.ridge: why = f'ground rises {max(g) - e[1]:.1f} m above the end water between'
    if why: skipped.append((n, tn, gap, why)); continue
    y = e[1]; new = []
    for (x, z), gy in zip(P, g):
        y = min(y, gy); new.append([x, y, z, e[3], e[4]])
    # one river: run on into the next trace's head at its height; a tributary: onto the centreline, under the other water
    new.append([mx, min(y, my) if head else min(y, my - 0.15), mz, e[3], e[4]])
    q2 = np.r_[q, new]; q2[:, 1] = np.minimum.accumulate(q2[:, 1])
    if not head: q2[-3:, 3] = np.minimum(q2[-3:, 3], 0.7 * mw)
    else:                                                # the head's taper (creeks_all: narrow over its first 400 m) widened to
        t = out.get(tn, T[tn]).copy()                    # the water running into it, as the Uinta by hand (creek-051)
        Lt = np.r_[0, np.cumsum(np.hypot(np.diff(t[:, 0]), np.diff(t[:, 2])))]
        t[Lt < 400, 3] = np.maximum(t[Lt < 400, 3], e[3]); out[tn] = t
    out[n] = q2; done.append((n, tn, gap, 'head' if head else 'side', len(new)))

print(f'{len(ends)} ends {a.min:g}-{a.max:g} m short of another creek: {len(done)} carried on, {len(skipped)} skipped')
for n, tn, gap, kind, k in done: print(f'  {n:12s} -> {tn:14s} {gap:6.1f} m, into its {kind}, {k} points')
for n, tn, gap, why in skipped: print(f'  SKIP {n:12s} -> {tn:14s} {gap:6.1f} m: {why}')
if a.write:
    for n, q in out.items(): np.save(path[n], q)
    print(f'wrote {len(out)} traces; now creeks_all.py --map-only for both prefixes, then lake_to_map.py')
