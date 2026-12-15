"""Heights for the Moon Lake dam's structure model (punchlist 40), from the live (carved) terrain.

The dam and its spillway notch are in the fetched ground (the real Moon Lake dam's DEM shape), with no structure on
them. Western Structures' blender/dam.py builds the structure to fit them: riprap on the upstream face above the
water, the crest road and its guard rails, a concrete spillway in the west notch, the gate tower and footbridge, the
outlet house at the downstream toe. This samples the live ground on a 1 m grid round the dam (bilinear, from the tiles'
~0.98 m samples) and writes it with the spec (lore/moonlake/dam.json) into the npz dam.py reads.

usage: python tools/dam_heights.py [--spec lore/moonlake/dam.json] --out dam.npz [--plot dam.jpg] [--write]
Then in Western Structures: blender -b --factory-startup --python blender/dam.py -- --heights dam.npz --fbx pack/Models/moonlake-dam.fbx,
and its build. Shown from the start (not a milestone object): the dam was there before the railroad (punchlist 40).
"""
import argparse, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rrterrain as rt, terrain_paths as tp
from rrterrain import fmt
ap = argparse.ArgumentParser()
ap.add_argument('--spec', default=os.path.join(HERE, '..', 'lore', 'moonlake', 'dam.json'))
ap.add_argument('--out', required=True)
ap.add_argument('--plot')
ap.add_argument('--src', default=tp.LIVE)
ap.add_argument('--write', action='store_true', help='also place the dam prop (object uw-moonlake-dam) at the spec origin in Data/Map.json')
a = ap.parse_args()
S = json.load(open(a.spec))
(x0, z0), (x1, z1) = S['box']
cache = {}
def tile(tx, ty):
    if (tx, ty) not in cache: cache[(tx, ty)] = rt.read_tile(os.path.join(a.src, f'tile_{fmt(tx)}_{fmt(ty)}.riff'))['height']
    return cache[(tx, ty)]
def h(x, z):
    tx, ty = int(np.floor(x / 500)), int(np.floor(z / 500)); t = tile(tx, ty); n = t.shape[0]
    u, v = (x - tx * 500) / 500 * (n - 1), (z - ty * 500) / 500 * (n - 1)
    i, j = min(int(v), n - 2), min(int(u), n - 2); fv, fu = v - i, u - j
    return (t[i, j] * (1 - fu) * (1 - fv) + t[i, j + 1] * fu * (1 - fv) + t[i + 1, j] * (1 - fu) * fv + t[i + 1, j + 1] * fu * fv)
xs, zs = np.arange(x0, x1 + 0.01, 1.0), np.arange(z0, z1 + 0.01, 1.0)
H = np.array([[h(x, z) for x in xs] for z in zs], np.float32)
np.savez(a.out, H=H, x0=x0, z0=z0, step=1.0, spec=json.dumps(S))
print(f'{a.out}: {H.shape[1]} x {H.shape[0]} m, ground {H.min():.1f}-{H.max():.1f} m')
if a.plot:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f, ax = plt.subplots(figsize=(14, 7))
    cs = ax.contour(xs, zs, H, levels=np.arange(np.floor(H.min()), H.max(), 1.0), linewidths=0.4, cmap='terrain')
    ax.clabel(cs, cs.levels[::5], fontsize=6)
    c = np.array(S['crest']); ax.plot(c[:, 0], c[:, 1], 'k-', lw=2)
    for k in ('spillway', 'tower', 'outlet'):
        if k in S: q = np.array(S[k]['at'] if 'at' in S[k] else S[k]['line']).reshape(-1, 2); ax.plot(q[:, 0], q[:, 1], 'ro-')
    ax.contour(xs, zs, H, levels=[S['lake']], colors='b', linewidths=1.5)
    ax.set_aspect('equal'); ax.grid(alpha=.3); f.savefig(a.plot, dpi=110, bbox_inches='tight')
if a.write:
    mp = os.path.join(HERE, '..', 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8'))
    M['objects']['uw-moonlake-dam'] = {'kind': 'Prop', 'identifier': 'dibujaron/ws-moonlake-dam', 'position': S['origin'], 'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0]}
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: uw-moonlake-dam at {S["origin"]}')
