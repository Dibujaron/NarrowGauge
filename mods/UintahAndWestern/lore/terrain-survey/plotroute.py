"""Plot located routes on hillshade + profiles.  python plotroute.py OUT.png A.json [B.json ...]"""
import sys, json, re, math, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
import dem
R = [(f, json.load(open(f))) for f in sys.argv[2:]]
xs = np.concatenate([r['x'] for _, r in R]); zs = np.concatenate([r['z'] for _, r in R])
pad = 1500; X0, X1, Z0, Z1 = xs.min()-pad, xs.max()+pad, zs.min()-pad, zs.max()+pad
la0, lo0 = dem.latlon(X0, Z0); la1, lo1 = dem.latlon(X1, Z1)
z, (top, left, px) = dem.load((float(la0), float(la1), float(lo0), float(lo1)))
xL, zT = dem.xy(top, left); xR, zB = dem.xy(top - z.shape[0]*px, left + z.shape[1]*px); ext = [float(xL), float(xR), float(zB), float(zT)]
rgb = LightSource(315, 35).shade(z, cmap=plt.cm.terrain, vert_exag=4, blend_mode='soft', dx=px*dem.M*math.cos(math.radians(40.1)), dy=px*dem.M, vmin=1450, vmax=2300)
fig = plt.figure(figsize=(16, 16), dpi=100); ax = fig.add_axes([0.05, 0.3, 0.9, 0.68]); pr = fig.add_axes([0.05, 0.04, 0.9, 0.22])
ax.imshow(rgb, extent=ext)
X = np.linspace(ext[0], ext[1], z.shape[1]); Z = np.linspace(ext[3], ext[2], z.shape[0])
ax.contour(X, Z, z, levels=np.arange(1500, 2300, 10), colors='k', linewidths=0.25, alpha=0.5)
c2 = ax.contour(X, Z, z, levels=np.arange(1500, 2300, 50), colors='k', linewidths=0.7); ax.clabel(c2, fmt='%d', fontsize=7)
s = open('system.kml', encoding='utf-8').read()
for m in re.finditer(r'<Placemark>(.*?)</Placemark>', s, re.S):
    b = m.group(1); name = re.search(r'<name>(.*?)</name>', b, re.S).group(1).strip(); cc = re.search(r'<coordinates>(.*?)</coordinates>', b, re.S)
    if not cc or 'Wellington to Myton' not in name: continue
    p = np.array([list(map(float, t.split(',')[:2])) for t in cc.group(1).split()]); x, y = dem.xy(p[:, 1], p[:, 0])
    ax.plot(x, y, ':', lw=1.2, color='grey', label='old: ' + name[25:])
cols = ['#d00000', '#0050ff', '#ff8c00', '#8000c0']
for (f, r), col in zip(R, cols):
    x, zz = np.array(r['x']), np.array(r['z']); h = np.array(r['rail']) - np.array(r['ground'])
    ax.plot(x, zz, color=col, lw=2.2, label=f.replace('.json', ''))
    for sign, mk in ((1, '^'), (-1, 'v')):
        sel = sign * h > 6; ax.plot(x[sel], zz[sel], mk, color=col, ms=3, alpha=.7)
    k = np.arange(len(x)) * r['ds'] / 1000
    pr.plot(k, r['ground'], color=col, lw=0.8, alpha=0.6); pr.plot(k, r['rail'], color=col, lw=1.6, label=f.replace('.json', '') + ' grade line')
ax.plot([-2500, 3000, 3000, -2500, -2500], [-2500, -2500, 3000, 3000, -2500], 'k--', lw=1, label='in-game test map')
ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.legend(fontsize=8, loc='upper left'); ax.grid(alpha=.3); ax.set_aspect('equal')
pr.set_xlabel('km'); pr.set_ylabel('m'); pr.grid(alpha=.3); pr.legend(fontsize=8)
fig.savefig(sys.argv[1])
