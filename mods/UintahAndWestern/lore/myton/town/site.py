"""Myton town site: the live terrain, real Myton's streets (OSM, osm-streets.json) and our track.
usage (from the mod folder): python lore/myton/town/site.py  ->  lore/myton/town/site.jpg"""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Track, Ground
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
X0, Z0, X1, Z1 = -1100, -800, 900, 1000
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
tr = Track(M, (X0, Z0, X1, Z1)); G = Ground()
xs = np.arange(X0, X1, 8.0); zs = np.arange(Z0, Z1, 8.0)
H = np.array([[G.h(x, z) for x in xs] for z in zs])
gz, gx = np.gradient(H, 8.0); shade = np.clip(0.75 + 0.6 * (-gx * 0.7 + gz * 0.7), 0, 1)
fig, ax = plt.subplots(figsize=(15, 14))
ax.imshow(shade, extent=(X0, X1, Z0, Z1), origin='lower', cmap='gray', vmin=0, vmax=1.3)
cs = ax.contour(xs, zs, H, levels=np.arange(1530, 1620, 2.0), colors='#a0865a', linewidths=0.4)
ax.clabel(cs, cs.levels[::5], fontsize=6, fmt='%d')
osm = json.load(open(os.path.join(HERE, 'osm-streets.json')))
for s in osm['streets']:
    p = np.array(s['points'])
    if s['kind'] in ('footway', 'service', 'track'): ax.plot(p[:, 0], p[:, 1], ':', color='#c07030', lw=0.6)
    else:
        ax.plot(p[:, 0], p[:, 1], '-', color='#d2691e', lw=2.0 if s['kind'] in ('trunk', 'tertiary') else 1.2, alpha=0.8)
        if s['name'] and len(p) > 1:
            m = p[len(p) // 2]; ax.text(*m, s['name'], fontsize=5.5, color='#7a3a00', clip_on=True)
for w in osm['water']:
    p = np.array(w['points']); ax.plot(p[:, 0], p[:, 1], '-', color='#3060c0', lw=0.8)
rv = M['objects'].get('duchesne-river')
if rv:
    q = np.array([v['position'] for v in rv['params']['points'].values()]); o = np.array(rv.get('position', [0, 0, 0]))
    ax.plot(q[:, 0] + o[0] * 0, q[:, 2], '-', color='#1a4fd0', lw=2.5, alpha=0.6, label='Duchesne (map river)')
for k in np.unique(tr.sid):
    q = tr.P[tr.sid == k]; ax.plot(q[:, 0], q[:, 2], '-', color='k', lw=1.0)
plan = json.load(open(os.path.join(HERE, '..', 'plan.json')))
for f in plan['features']:
    if X0 < f['x'] < X1 and Z0 < f['z'] < Z1 and f['name'] not in ('Town of Myton',):
        ax.plot(f['x'], f['z'], 'r.', ms=4); ax.text(f['x'] + 6, f['z'], f['name'], fontsize=6, color='r', clip_on=True)
ax.set_xlim(X0, X1); ax.set_ylim(Z0, Z1); ax.set_aspect('equal')
ax.set_title('Myton site: live terrain (2 m contours), real Myton streets (orange, OSM), U&W track (black)')
ax.set_xlabel('x, m east'); ax.set_ylabel('z, m north')
fig.savefig(os.path.join(HERE, 'site.jpg'), dpi=100, bbox_inches='tight')
