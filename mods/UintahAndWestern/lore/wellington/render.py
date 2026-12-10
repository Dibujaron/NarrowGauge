"""Draw plan.json over the in-game terrain (hillshade, contours) with the Price River and US-6 from OSM.
usage (from the mod folder): python lore/wellington/render.py"""
import sys, os, json, math
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
os.environ.setdefault('UW_PRISTINE', os.path.join(ROOT, 'Terrain'))          # the live map tiles
sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey')); from gameground import Ground
plan = json.load(open(os.path.join(HERE, 'plan.json')))
osm = json.load(open(os.path.join(HERE, 'osm-site.json')))
old = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'reloc', 'opth5.json')))
STYLE = {'main': ('#c00000', 3.0), 'pass': ('#c00000', 1.6), 'yard': ('#202020', 1.2), 'spur': ('#7a3db8', 1.4),
         'engine': ('#d07000', 1.4), 'branch': ('#0060c0', 2.2), 'ore': ('#008a5a', 2.4), 'sg': ('#5a5a5a', 1.6)}
LEGEND = {'3 ft main line': 'main', 'A-D track': 'pass', 'Yard, dock lead': 'yard', 'Transfer tracks (3 ft), wye base and tail': 'spur',
          'Wye west leg': 'branch', 'Smelter spur, run-around, ore trestle': 'ore', 'Engine servicing, Ewing works': 'engine',
          'Rio Grande (standard gauge)': 'sg'}

def render(out, X0, X1, Z0, Z1, res, minor, major, labels, size, title):
    G = Ground(X0, Z0, X1, Z1, res=res)
    XX = np.arange(X0, X1, res); ZZ = np.arange(Z1, Z0, -res)
    gx, gz = np.meshgrid(XX, ZZ); h = G(gx.ravel(), gz.ravel()).reshape(gx.shape)
    fig, ax = plt.subplots(figsize=size, dpi=110); ext = [X0, X1, Z0, Z1]
    rgb = LightSource(315, 35).shade(h, cmap=plt.cm.gist_earth, vert_exag=8, blend_mode='soft', dx=res, dy=res,
                                     vmin=np.nanmin(h) - 40, vmax=np.nanmax(h) + 10)
    ax.imshow(rgb, extent=ext, alpha=0.85)
    lo, hi = math.floor(np.nanmin(h)), np.nanmax(h)
    ax.contour(XX, ZZ, h, levels=np.arange(lo, hi, minor), colors='k', linewidths=0.25, alpha=0.35)
    c2 = ax.contour(XX, ZZ, h, levels=np.arange(lo // major * major, hi, major), colors='k', linewidths=0.6, alpha=0.7)
    ax.clabel(c2, fmt='%d m', fontsize=7)
    for w in osm['ways']:
        p = np.array(w['points'])
        if w['kind'] == 'river': ax.plot(p[:, 0], p[:, 1], color='#2a6fdb', lw=3, alpha=0.9, zorder=2)
        if w['kind'] == 'road': ax.plot(p[:, 0], p[:, 1], color='#c8a040', lw=1, ls=':', alpha=0.8, zorder=2)
    ax.plot(old['x'], old['z'], color='#c00000', lw=1, ls='--', alpha=0.6, zorder=2)
    for t in plan['tracks']:
        p = np.array(t['points']); col, lw = STYLE[t['kind']]
        ax.plot(p[:, 0], p[:, 1], color=col, lw=lw, solid_capstyle='butt', zorder=3)
    for f_ in plan['features']:
        x, z, b, w, l = f_['x'], f_['z'], math.radians(f_['bearing']), f_['w'], f_['l']
        if not (X0 < x < X1 and Z0 < z < Z1): continue
        if f_['name'].startswith('Town') and labels != 'all': continue
        if w > 0:
            u = np.array([math.sin(b), math.cos(b)]); v = np.array([math.cos(b), -math.sin(b)]); c = np.array([x, z])
            Pp = [c + u*w/2 + v*l/2, c - u*w/2 + v*l/2, c - u*w/2 - v*l/2, c + u*w/2 - v*l/2]
            town = f_['name'].startswith('Town')
            ax.add_patch(Polygon(Pp, fc=(1, 1, 1, 0.25) if town else '#f2e2b0', ec='0.3' if town else 'k', lw=0.6,
                                 ls='--' if town else '-', hatch='..' if town else None, zorder=2 if town else 4))
        else:
            ax.plot(x, z, 'k.', ms=4, zorder=5)
        ax.annotate(f_['name'], (x, z), xytext=(6, 6), textcoords='offset points', fontsize=7, zorder=6,
                    bbox=dict(fc='white', ec='0.5', lw=0.4, alpha=0.85, pad=1.2))
    ax.set_xlim(X0, X1); ax.set_ylim(Z0, Z1); ax.set_aspect('equal'); ax.grid(alpha=0.25)
    ax.set_xlabel('x, m east of the map origin'); ax.set_ylabel('z, m north'); ax.set_title(title, fontsize=11)
    ax.legend(handles=[Line2D([], [], color=STYLE[k][0], lw=STYLE[k][1], label=n) for n, k in LEGEND.items()]
              + [Line2D([], [], color='#c00000', lw=1, ls='--', label='Old main line end (opth5)'),
                 Line2D([], [], color='#2a6fdb', lw=3, label='Price River')], loc='lower left', fontsize=8)
    fig.tight_layout(); fig.savefig(out, pil_kwargs={'quality': 88}); plt.close(fig)

render(os.path.join(HERE, 'plan-overview.jpg'), -57900, -55500, -73100, -69900, 2.0, 1, 5, 'all', (15, 19.5),
       'Wellington: proposed track plan on the in-game terrain (OSM river and roads (c) OpenStreetMap contributors)')
render(os.path.join(HERE, 'plan-strip.jpg'), -57800, -55900, -72950, -72250, 1.0, 0.5, 2, 'some', (19, 7.8),
       'Wellington: the strip along the Rio Grande (wye, Ewing works, depot, yard, transfer docks)')
render(os.path.join(HERE, 'plan-depot.jpg'), -57600, -57150, -72560, -72250, 0.5, 0.5, 1, 'all', (14, 10),
       'Wellington: the union depot, its platforms and the street from Main Street')
