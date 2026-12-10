"""Plan and profile of a lattice.py result against the line it replaces (both as scored by the
optimizer's window_cost). usage: python lattice_plot.py reloc/lat-a.json reloc/lat-a.png"""
import json, sys
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
sys.path.insert(0, '.')
import cost

r = json.load(open(sys.argv[1])); out = sys.argv[2]; W = r['window']
xs_all = np.r_[W['n3c']['x'], W['lattice']['x']]; zs_all = np.r_[W['n3c']['z'], W['lattice']['z']]
pad = 200; x0, x1, z0, z1 = xs_all.min() - pad, xs_all.max() + pad, zs_all.min() - pad, zs_all.max() + pad
G = cost.Ground(); xs = np.arange(x0, x1, 2.5); zs = np.arange(z0, z1, 2.5); XX, ZZ = np.meshgrid(xs, zs); H = G(XX, ZZ)
fig = plt.figure(figsize=(14, 15)); ax = fig.add_axes([0.05, 0.36, 0.9, 0.6])
rgb = LightSource(315, 40).shade(np.nan_to_num(H, nan=np.nanmin(H)), cmap=plt.cm.gist_earth, vert_exag=2, blend_mode='soft', dx=2.5, dy=2.5)
ax.imshow(rgb, extent=[x0, x1, z0, z1], origin='lower')
ax.contour(xs, zs, H, levels=np.arange(np.floor(np.nanmin(H) / 5) * 5, np.nanmax(H), 5), colors='k', linewidths=0.2, alpha=0.5)
C = {'n3c': 'w', 'lattice': '#ff3030'}
for nm in ('n3c', 'lattice'):
    w = W[nm]; x, z, st = np.array(w['x']), np.array(w['z']), np.array(w['state'])
    lab = f"{nm}: {w['cost']:,.0f}, {w['length'] / 1e3:.2f} km, {w['curves']} curves, {w['trestles']} trestles, {w['tunnels']} tunnels"
    ax.plot(x, z, color=C[nm], lw=2.2 if nm == 'lattice' else 1.6, ls='-' if nm == 'lattice' else '--', label=lab)
    for v, mk in ((1, '#a000ff'), (2, 'k')):
        m = st == v
        ax.plot(np.where(m, x, np.nan), np.where(m, z, np.nan), color=mk, lw=4.5, solid_capstyle='butt')
ax.set_xlim(x0, x1); ax.set_ylim(z0, z1); ax.set_aspect('equal'); ax.legend(loc='upper left', fontsize=9)
ax.set_title(f"{sys.argv[1]}: km {r['stretch'][0]}-{r['stretch'][1]} (purple trestle, black tunnel); window incl. 400 m either side")
bx = fig.add_axes([0.05, 0.04, 0.9, 0.27])
for nm in ('n3c', 'lattice'):
    w = W[nm]; s = (np.array(w['s']) - w['s'][0]) / 1e3
    bx.plot(s, w['ground'], color=C[nm] if nm == 'lattice' else '0.4', lw=0.6, alpha=0.7)
    bx.plot(s, w['rail'], color=C[nm] if nm == 'lattice' else 'k', lw=1.8, ls='-' if nm == 'lattice' else '--', label=f'{nm} rail (thin: ground)')
bx.grid(alpha=.3); bx.set_xlabel('km along the window'); bx.set_ylabel('m'); bx.legend(fontsize=8)
fig.savefig(out, dpi=85); print('wrote', out)
