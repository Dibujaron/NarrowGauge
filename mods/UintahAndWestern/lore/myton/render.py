"""Draw plan.json over the in-game terrain (hillshade, 1 m contours, land cover, river).
usage (from the mod folder): python lore/myton/render.py"""
import sys, os, json, math
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Polygon, Circle
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools')); import basemap
plan = json.load(open(os.path.join(HERE, 'plan.json')))
H, B, x0, z0, ch, cb = basemap.mosaic(ROOT, (-2500, 3000, -2500, 3000))
river = np.array([p['position'] for p in json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['objects']['duchesne-river']['params']['points'].values()])
STYLE = {'main': ('#c00000', 3.0), 'pass': ('#c00000', 1.6), 'yard': ('#202020', 1.2), 'spur': ('#7a3db8', 1.4),
         'engine': ('#d07000', 1.4), 'branch': ('#0060c0', 2.4)}

def render(out, X0, X1, Z0, Z1, f, minor, major, label_tracks, size):
    i0, i1 = max(0, int((Z0 - z0) / ch)), int((Z1 - z0) / ch); j0, j1 = max(0, int((X0 - x0) / ch)), int((X1 - x0) / ch)
    h = H[i0:i1:f, j0:j1:f][::-1]
    rgb = LightSource(315, 40).shade(h, cmap=plt.cm.gist_earth, vert_exag=10, blend_mode='soft', dx=ch*f, dy=ch*f, vmin=1480, vmax=1660)
    fig, ax = plt.subplots(figsize=size, dpi=110); ext = [X0, X1, Z0, Z1]
    ax.imshow(rgb, extent=ext, alpha=0.85)
    XX = np.linspace(X0, X1, h.shape[1]); ZZ = np.linspace(Z1, Z0, h.shape[0])
    ax.contour(XX, ZZ, h, levels=np.arange(1520, 1620, minor), colors='k', linewidths=0.25, alpha=0.35)
    c2 = ax.contour(XX, ZZ, h, levels=np.arange(1520, 1620, major), colors='k', linewidths=0.6, alpha=0.7); ax.clabel(c2, fmt='%d m', fontsize=7)
    bb = B[int((Z0-z0)/cb):int((Z1-z0)/cb), int((X0-x0)/cb):int((X1-x0)/cb)][::-1]
    ov = np.zeros(bb.shape + (4,)); ov[bb == 80] = (.45, .45, .45, .25); ax.imshow(ov, extent=ext)
    ax.plot(river[:, 0], river[:, 2], color='#2a6fdb', lw=max(2, 7 * 1000 / (X1 - X0)), solid_capstyle='round', alpha=0.9)
    for t in plan['tracks']:
        p = np.array(t['points']); col, lw = STYLE[t['kind']]
        ax.plot(p[:, 0], p[:, 1], color=col, lw=lw, solid_capstyle='butt', zorder=3)
        if label_tracks and t['kind'] in ('main', 'branch') and len(p) > 10:
            k = len(p) * 2 // 3
            if X0 < p[k, 0] < X1 and Z0 < p[k, 1] < Z1:
                ang = math.degrees(math.atan2(p[k+1, 1] - p[k, 1], p[k+1, 0] - p[k, 0]))
                if ang > 90: ang -= 180
                if ang < -90: ang += 180
                ax.text(p[k, 0], p[k, 1], '  ' + t['name'], rotation=ang, fontsize=8, color=col, ha='left', va='bottom', rotation_mode='anchor', zorder=5,
                        bbox=dict(fc='white', ec='none', alpha=0.6, pad=0.5))
    for f_ in plan['features']:
        x, z, b, w, l = f_['x'], f_['z'], math.radians(f_['bearing']), f_['w'], f_['l']
        if not (X0 < x < X1 and Z0 < z < Z1): continue
        if f_['name'].startswith('Town'):
            u = np.array([math.sin(b), math.cos(b)]); v = np.array([math.cos(b), -math.sin(b)])
            c = np.array([x, z]); P = [c + u*w/2 + v*l/2, c - u*w/2 + v*l/2, c - u*w/2 - v*l/2, c + u*w/2 - v*l/2]
            ax.add_patch(Polygon(P, fc=(1, 1, 1, 0.25), ec='0.3', lw=0.8, ls='--', hatch='..', zorder=2))
        elif f_['name'].startswith('Turntable'):
            ax.add_patch(Circle((x, z), w / 2, fc='#d07000', ec='k', lw=0.6, zorder=4))
        elif w > 0:
            u = np.array([math.sin(b), math.cos(b)]); v = np.array([math.cos(b), -math.sin(b)])
            c = np.array([x, z]); P = [c + u*w/2 + v*l/2, c - u*w/2 + v*l/2, c - u*w/2 - v*l/2, c + u*w/2 - v*l/2]
            ax.add_patch(Polygon(P, fc='#f2e2b0', ec='k', lw=0.6, zorder=4))
        else:
            ax.plot(x, z, 'k.', ms=4, zorder=5)
        ax.annotate(f_['name'], (x, z), xytext=(6, 6), textcoords='offset points', fontsize=7.5, zorder=6,
                    bbox=dict(fc='white', ec='0.5', lw=0.4, alpha=0.85, pad=1.2))
    ax.set_xlim(X0, X1); ax.set_ylim(Z0, Z1); ax.set_aspect('equal'); ax.grid(alpha=0.25)
    ax.set_xlabel('x, m east of the map origin'); ax.set_ylabel('z, m north')
    ax.set_title("Myton: proposed track plan on the in-game terrain", fontsize=12)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color=c, lw=w, label=k) for k, (c, w) in
                       {'Main line, Vernal Subdivision': STYLE['main'], 'Passing / A-D track': STYLE['pass'], 'Yard': STYLE['yard'],
                        'Branches': STYLE['branch'], 'Engine terminal': STYLE['engine'], 'Industry spurs': STYLE['spur']}.items()]
              + [Line2D([], [], color='#2a6fdb', lw=4, label='Duchesne River')], loc='lower right', fontsize=8)
    fig.tight_layout(); fig.savefig(out, pil_kwargs={'quality': 88})

render(os.path.join(HERE, 'plan-overview.jpg'), -2500, 3000, -2500, 3000, 4, 1, 5, True, (15, 15))
render(os.path.join(HERE, 'plan-yard.jpg'), -1000, 450, -1900, 250, 1, 0.5, 2, False, (11, 16.5))
