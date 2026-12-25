"""Draw lore/dyer/plan.json over the pre-carve ground (height relative to the line's end rail).
usage (from the mod folder): python lore/dyer/render.py   -> lore/dyer/plan-overview.jpg"""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools')); import rrterrain as rt
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRE = _tp.PRECARVE
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
plan = json.load(open(os.path.join(HERE, 'plan.json')))
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); N = M['graph']['nodes']
end = N['N-vu-a5a3-076738']['position']; y0 = end[1] - 0.6
P = np.vstack([np.array(t['points']) for t in plan['tracks']]); cx, cz = P.mean(axis=0)
R = 380; xs = np.arange(cx - R, cx + R, 4.0); zs = np.arange(cz - R, cz + R, 4.0)
H = np.array([[TER.height(x, z) - y0 for x in xs] for z in zs])
fig, ax = plt.subplots(figsize=(11, 11))
im = ax.imshow(H, origin='lower', extent=[xs[0], xs[-1], zs[0], zs[-1]], cmap='BrBG_r', vmin=-30, vmax=30)
ax.contour(xs, zs, H, levels=np.arange(-80, 81, 2), colors='k', linewidths=.25)
c = ax.contour(xs, zs, H, levels=np.arange(-80, 81, 10), colors='k', linewidths=.8); ax.clabel(c, fontsize=7)
vu = sorted([n for n in N if n.startswith('N-vu-')], key=lambda n: int(n.rsplit('-', 1)[1]))
V = np.array([N[n]['position'] for n in vu]); m = (abs(V[:, 0] - cx) < R) & (abs(V[:, 2] - cz) < R)
ax.plot(V[m, 0], V[m, 2], '-', color='0.3', lw=2.5, label='Vernal Subdivision (vu)')
col = {'main': 'k', 'pass': 'tab:blue', 'spur': 'tab:red'}
for t in plan['tracks']:
    A = np.array(t['points']); ax.plot(A[:, 0], A[:, 1], '-', color=col.get(t['kind'], 'm'), lw=1.6)
    k = len(A) * 2 // 3; ax.text(A[k, 0], A[k, 1], ' ' + t['name'], fontsize=7, color=col.get(t['kind'], 'm'))
for f in plan['features']:
    ax.plot(f['x'], f['z'], 'k^', ms=5); ax.text(f['x'], f['z'], ' ' + f['name'], fontsize=7, style='italic')
plt.colorbar(im, label='ground (pre-carve) minus the line-end rail, m', shrink=.7)
ax.set_title('Dyer terminal: plan over the ground (north up)'); ax.set_aspect('equal'); ax.legend(loc='lower left', fontsize=8)
plt.savefig(os.path.join(HERE, 'plan-overview.jpg'), dpi=90, bbox_inches='tight')
