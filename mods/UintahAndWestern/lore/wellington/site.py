"""Wellington site map: the in-game terrain (the live map tiles, DEM where a tile is missing), the real Rio Grande
(today's UP Green River Subdivision), the Price River and US-6 from OpenStreetMap (osm-site.json), and the
main line's current Wellington end.
usage (from the mod folder): python lore/wellington/site.py [x0 x1 z0 z1 res]"""
import sys, os, json, math
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
# The live map tiles (mods/UintahAndWestern/Terrain) first: the site is drawn on the ground the game has now.
os.environ.setdefault('UW_PRISTINE', os.path.join(ROOT, 'Terrain'))
sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey')); from gameground import Ground

X0, X1, Z0, Z1, RES = [float(v) for v in sys.argv[1:6]] if len(sys.argv) > 5 else (-59000, -54000, -74500, -70000, 2.0)
G = Ground(X0, Z0, X1, Z1, res=RES)
XX = np.arange(X0, X1, RES); ZZ = np.arange(Z1, Z0, -RES)
gx, gz = np.meshgrid(XX, ZZ); h = G(gx.ravel(), gz.ravel()).reshape(gx.shape)

fig, ax = plt.subplots(figsize=(16, 16 * (Z1 - Z0) / (X1 - X0)), dpi=100)
ax.imshow(LightSource(315, 25).hillshade(h, vert_exag=8, dx=RES, dy=RES), cmap='gray', extent=[X0, X1, Z0, Z1])
lo, hi = math.floor(np.nanmin(h)), np.nanmax(h)
ax.contour(XX, ZZ, h, levels=np.arange(lo, hi, 1), colors='#a05000', linewidths=0.25, alpha=0.45)
c = ax.contour(XX, ZZ, h, levels=np.arange(lo // 5 * 5, hi, 5), colors='#a05000', linewidths=0.7); ax.clabel(c, fmt='%d', fontsize=7)

osm = json.load(open(os.path.join(HERE, 'osm-site.json')))
STY = {'rail': dict(color='k', lw=2.2), 'river': dict(color='#2a6fdb', lw=2.5), 'road': dict(color='#e0a000', lw=1.2)}
seen = set()
for w in osm['ways']:
    p = np.array(w['points']); s = dict(STY[w['kind']])
    if w['kind'] == 'rail' and w['service']: s.update(lw=1.0, color='0.25')
    lab = {'rail': 'Rio Grande (today UP Green River Sub)', 'river': 'Price River', 'road': 'US-6 (Main Street)'}[w['kind']]
    if w['kind'] == 'rail' and w['service']: lab = 'sidings and spurs (today)'
    ax.plot(p[:, 0], p[:, 1], label=None if lab in seen else lab, zorder=3, **s); seen.add(lab)
d = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'reloc', 'opth5.json')))
ax.plot(d['x'], d['z'], 'r-', lw=2, label='U&W main line (opth5), placeholder end', zorder=4)
ax.set_xlim(X0, X1); ax.set_ylim(Z0, Z1); ax.set_aspect('equal'); ax.grid(alpha=0.3); ax.legend(loc='lower left', fontsize=9)
ax.set_title(f'Wellington site: in-game terrain, 1 m / 5 m contours; OSM features (c) OpenStreetMap contributors', fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'site.jpg'), pil_kwargs={'quality': 85})
print('site.jpg; ground', lo, '-', round(float(hi)), 'm')
