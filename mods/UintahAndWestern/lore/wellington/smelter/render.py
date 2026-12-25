"""Draw the smelter plan (plan.json) on the live, carved terrain, with the spur's profile.
usage (from the mod folder): python lore/wellington/smelter/render.py   -> lore/wellington/smelter/plan-overview.jpg"""
import sys, os, json, math
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
os.environ.setdefault('UW_PRISTINE', os.path.join(ROOT, 'Terrain'))        # the live (carved) tiles
sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey')); from gameground import Ground
plan = json.load(open(os.path.join(HERE, 'plan.json')))
we = json.load(open(os.path.join(HERE, '..', 'plan.json')))
osm = json.load(open(os.path.join(HERE, '..', 'osm-site.json')))
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools')); import terrain_paths as _tp
pre = _tp.PRECARVE
import importlib; sys.path.insert(0, os.path.join(ROOT, 'tools')); import rrterrain as rt
PRE = rt.Terrain(pre if os.path.isdir(pre) else os.path.join(ROOT, 'Terrain')); LIVE = rt.Terrain(os.path.join(ROOT, 'Terrain'))

X0, X1, Z0, Z1, res = -58250, -57150, -72450, -70400, 1.0
G = Ground(X0, Z0, X1, Z1, res=res); XX = np.arange(X0, X1, res); ZZ = np.arange(Z1, Z0, -res)
gx, gz = np.meshgrid(XX, ZZ); h = G(gx.ravel(), gz.ravel()).reshape(gx.shape)
fig = plt.figure(figsize=(12, 25)); gs = fig.add_gridspec(2, 1, height_ratios=[20.5, 3.2])
ax = fig.add_subplot(gs[0])
ax.imshow(LightSource(315, 35).shade(h, cmap=plt.cm.gist_earth, vert_exag=7, blend_mode='soft', dx=res, dy=res,
          vmin=np.nanmin(h) - 40, vmax=np.nanmax(h) + 10), extent=[X0, X1, Z0, Z1], alpha=.9)
lo = math.floor(np.nanmin(h))
ax.contour(XX, ZZ, h, levels=np.arange(lo, np.nanmax(h), 1), colors='k', linewidths=0.25, alpha=.4)
c2 = ax.contour(XX, ZZ, h, levels=np.arange(lo // 5 * 5, np.nanmax(h), 5), colors='k', linewidths=0.6, alpha=.7); ax.clabel(c2, fmt='%d m', fontsize=7)
for w in osm['ways']:
    p = np.array(w['points'])
    if w['kind'] == 'river': ax.plot(p[:, 0], p[:, 1], color='#2a6fdb', lw=3)
for k, v in S.items():                                        # every track in the map, as laid
    a, b = N.get(v['a']), N.get(v['b'])
    if not (a and b): continue
    sg = M.get('narrowGauge', {}).get('segments', {}).get(k) == 'standard'
    col = '#d07000' if k.startswith('S-yd-sm-') else ('#505050' if sg else '#b00000')
    ax.plot([a['position'][0], b['position'][0]], [a['position'][2], b['position'][2]], color=col, lw=2.6 if k.startswith('S-yd-sm-') else 1.6)
L = [t for t in plan['tracks'] if t['name'].startswith('Smelter lead')][0]
P = np.array(L['points']); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
s0, s1 = plan['spans']['trestle']; m = (d >= s0) & (d <= s1)
ax.plot(P[m, 0], P[m, 1], color='k', lw=7, zorder=4); ax.plot(P[m, 0], P[m, 1], color='#f4d27a', lw=4, zorder=5)
for f in plan['features']:
    x, z, b, w, l = f['x'], f['z'], math.radians(f['bearing']), f['w'], f['l']
    if w > 0:
        u = np.array([math.sin(b), math.cos(b)]); v = np.array([u[1], -u[0]]); c = np.array([x, z])
        ax.add_patch(Polygon([c + u * l / 2 + v * w / 2, c - u * l / 2 + v * w / 2, c - u * l / 2 - v * w / 2, c + u * l / 2 - v * w / 2],
                             fc='#c9a46a', ec='k', lw=.7, alpha=.8, hatch='///', zorder=3))
    else: ax.plot(x, z, 'k.', ms=5, zorder=6)
    ax.annotate(f['name'], (x, z), xytext=(6, 6), textcoords='offset points', fontsize=8, zorder=7, bbox=dict(fc='w', ec='.5', lw=.4, alpha=.85, pad=1.2))
for k in N:
    if k.startswith('N-ml-'):
        st = int(k.rsplit('-', 1)[1]); p_ = N[k]['position']
        if st % 250 < 50 and X0 < p_[0] < X1 and Z0 < p_[2] < Z1: ax.annotate(f'km {st/1000:.2f}', (p_[0], p_[2]), xytext=(5, -3), textcoords='offset points', fontsize=7, color='#800000')
ax.legend(handles=[Line2D([], [], color='#b00000', lw=1.6, label='3 ft main and Wellington yard'), Line2D([], [], color='#505050', lw=1.6, label='Rio Grande (standard gauge)'),
                   Line2D([], [], color='#d07000', lw=2.6, label='Smelter spur and run-around (Data/Map.json)'), Line2D([], [], color='#f4d27a', lw=5, label='Ore bins span (trestle)'),
                   Line2D([], [], color='#2a6fdb', lw=3, label='Price River')], loc='lower right', fontsize=8)
ax.set_xlim(X0, X1); ax.set_ylim(Z0, Z1); ax.set_aspect('equal')
ax.set_title('Mount Royal smelter: spur, run-around and ore trestle as laid, on the carved terrain', fontsize=11)
a2 = fig.add_subplot(gs[1]); pr = np.array(L['profile'])
q = np.arange(0, d[-1], 2.0); x = np.interp(q, d, P[:, 0]); z = np.interp(q, d, P[:, 1])
g0 = np.array([PRE.height(a, c) for a, c in zip(x, z)]); g1 = np.array([LIVE.height(a, c) for a, c in zip(x, z)]); y = np.interp(q, pr[:, 0], pr[:, 1]) - 0.6
a2.fill_between(q, min(g0.min(), y.min()) - 3, g0, color='#c8b48a', alpha=.6, label='ground before carving')
a2.plot(q, g1, color='#7a5a2a', lw=1, label='ground after carving')
a2.plot(q, y, color='#d07000', lw=2.2, label='rail'); a2.axvspan(s0, s1, color='#f4d27a', alpha=.6, label='ore bins')
a2.set_xlim(0, d[-1]); a2.set_xlabel('m from the junction (main km 1.976)'); a2.set_ylabel('m'); a2.grid(alpha=.3); a2.legend(fontsize=8, ncol=4, loc='upper right')
a2.set_title(f'lead {d[-1]:.0f} m; rail {y[0]:.1f} m at the junction, {y[-1]:.1f} m at the bumper', fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'plan-overview.jpg'), dpi=100, pil_kwargs={'quality': 88})
