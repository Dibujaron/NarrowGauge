"""Whole-line map of route.py / optimize.py results against the flown line, on the game ground.
usage: python routeplot.py OUT.png LINE.json [LINE2.json ...]   (window: --box x0,z0,x1,z1)"""
import argparse, json, sys
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
sys.path.insert(0, '.')
import cost
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('lines', nargs='+'); ap.add_argument('--box'); ap.add_argument('--res', type=float, default=50)
ap.add_argument('--ref', default='reloc/all-g21.json')
a = ap.parse_args()
Ls = [(p, json.load(open(p))) for p in [a.ref] + a.lines]
allx = np.concatenate([np.array(d['x']) for _, d in Ls]); allz = np.concatenate([np.array(d['z']) for _, d in Ls])
x0, z0, x1, z1 = (float(v) for v in a.box.split(',')) if a.box else (allx.min() - 1500, allz.min() - 1500, allx.max() + 1500, allz.max() + 1500)
G = cost.Ground(); xs = np.arange(x0, x1, a.res); zs = np.arange(z0, z1, a.res); XX, ZZ = np.meshgrid(xs, zs); H = G(XX, ZZ)
fig, ax = plt.subplots(figsize=(14, 14 * (z1 - z0) / (x1 - x0) + 0.5))
Hf = np.nan_to_num(H, nan=np.nanmin(H))
rgb = LightSource(315, 40).shade(Hf, cmap=plt.cm.gist_earth, vert_exag=3, blend_mode='soft', dx=a.res, dy=a.res)
rgb[np.isnan(H)] = 0.15
ax.imshow(rgb, extent=[x0, x1, z0, z1], origin='lower')
for (p, d), c in zip(Ls, ['w', '#ff3030', '#30a0ff', '#ffd000', '#ff00ff']):
    x, z = np.array(d['x']), np.array(d['z']); L = np.sum(np.hypot(np.diff(x), np.diff(z))) / 1e3
    ax.plot(x, z, color=c, lw=1.6 if c != 'w' else 2.2, ls='--' if c == 'w' else '-', label=f'{p} ({L:.1f} km)')
    ds = d.get('ds', 25); k = np.arange(len(x)) * ds / 1e3
    for km in range(0, int(k[-1]) + 1, 10):
        i = int(np.argmin(np.abs(k - km))); ax.annotate(str(km), (x[i], z[i]), color=c, fontsize=7, xytext=(3, 3), textcoords='offset points')
ax.set_xlim(x0, x1); ax.set_ylim(z0, z1); ax.set_aspect('equal'); ax.legend(loc='lower right', fontsize=9)
fig.savefig(a.out, dpi=70); print('wrote', a.out)
