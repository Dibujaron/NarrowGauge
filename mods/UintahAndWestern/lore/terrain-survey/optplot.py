"""Plan and profile of a stretch: game ground (hillshade, 5 m contours), the old line, and the new
line coloured by its works (cut / fill / trestle / tunnel).
usage: python optplot.py NEW.json KM0 KM1 OUT.png [--old reloc/all-f21.json]"""
import argparse, json, sys
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
sys.path.insert(0, '.')
import cost

ap = argparse.ArgumentParser(); ap.add_argument('new'); ap.add_argument('k0', type=float); ap.add_argument('k1', type=float)
ap.add_argument('out'); ap.add_argument('--old', default='reloc/all-f21.json'); ap.add_argument('--old-rail', default='reloc/all-g21.json')
a = ap.parse_args()
d = json.load(open(a.new)); km = np.array(d['km']); sel = (km >= a.k0) & (km <= a.k1)
X, Z = np.array(d['x']), np.array(d['z']); E, G0, S = np.array(d['rail']), np.array(d['ground']), np.array(d['state'])
o = json.load(open(a.old)); OX, OZ = np.array(o['x']), np.array(o['z'])
pad = 250
x0, x1, z0, z1 = X[sel].min() - pad, X[sel].max() + pad, Z[sel].min() - pad, Z[sel].max() + pad
G = cost.Ground(); xs = np.arange(x0, x1, 2.5); zs = np.arange(z0, z1, 2.5); XX, ZZ = np.meshgrid(xs, zs)
H = G(XX, ZZ)
fig = plt.figure(figsize=(14, 14)); ax = fig.add_axes([0.05, 0.3, 0.9, 0.66])
rgb = LightSource(315, 40).shade(np.nan_to_num(H, nan=np.nanmin(H)), cmap=plt.cm.gist_earth, vert_exag=2, blend_mode='soft', dx=2.5, dy=2.5)
ax.imshow(rgb, extent=[x0, x1, z0, z1], origin='lower')
ax.contour(xs, zs, H, levels=np.arange(np.floor(np.nanmin(H) / 5) * 5, np.nanmax(H), 5), colors='k', linewidths=0.2, alpha=0.5)
import glob
for f in glob.glob('creeks/creek-*.npy'):            # the traced creeks: the water in the map
    q = np.load(f); m = (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 2] > z0) & (q[:, 2] < z1)
    if m.any(): ax.plot(np.where(m, q[:, 0], np.nan), np.where(m, q[:, 2], np.nan), color='#1f6fff', lw=2.5, alpha=0.8)
osel = (OX > x0) & (OX < x1) & (OZ > z0) & (OZ < z1)
ax.plot(np.where(osel, OX, np.nan), np.where(osel, OZ, np.nan), color='w', lw=1.5, ls='--', label='before (f21)')
h = E - G0
col = np.where(S == 1, 3, np.where(S == 2, 4, np.where(h > 1, 1, np.where(h < -1, 2, 0))))
C = np.array(['#ffd000', '#ff4040', '#4080ff', '#a000ff', '#000000'])
names = ['on grade', 'fill', 'cut', 'trestle', 'tunnel']
for c in range(5):
    m = sel & (col == c); m = m | np.r_[False, m[:-1]] & sel     # each station's piece runs on to the next: one-station runs show
    ax.plot(np.where(m, X, np.nan), np.where(m, Z, np.nan), color=C[c], lw=3.5, solid_capstyle='butt', label=names[c])
for k in np.arange(np.ceil(a.k0 * 10) / 10, a.k1, 0.1):
    i = int(np.argmin(np.abs(km - k))); ax.annotate(f'{k:.1f}', (X[i], Z[i]), fontsize=7, color='w', xytext=(3, 3), textcoords='offset points')
ax.set_xlim(x0, x1); ax.set_ylim(z0, z1); ax.set_aspect('equal'); ax.legend(loc='upper left', fontsize=8)
ax.set_title(f'{a.new}: km {a.k0}-{a.k1}')
bx = fig.add_axes([0.05, 0.04, 0.9, 0.22])
bx.fill_between(km[sel], G0[sel].min() - 20, G0[sel], color='#d8c8a0'); bx.plot(km[sel], G0[sel], color='0.4', lw=0.8)
for c in range(5):
    m = sel & (col == c); m = m | np.r_[False, m[:-1]] & sel; bx.plot(np.where(m, km, np.nan), np.where(m, E, np.nan), color=C[c], lw=2.5)
if a.old_rail:
    g = json.load(open(a.old_rail)); ok = np.arange(len(g['rail'])) * g['ds'] / 1e3; os_ = (ok >= a.k0) & (ok <= a.k1)
    bx.plot(ok[os_], np.array(g['rail'])[os_], 'k--', lw=0.8, label='before (g21) rail')
    bx.legend(fontsize=8)
bx.set_xlim(a.k0, a.k1); bx.grid(alpha=.3); bx.set_xlabel('km from Wellington'); bx.set_ylabel('m')
fig.savefig(a.out, dpi=90); print('wrote', a.out)
