"""Render the map area: hillshade, 2/10 m contours, land cover, river, system.kml routes.
usage: python tools/render_basemap.py OUT.png  (run from the mod folder)"""
import sys, json, re, math
sys.path.insert(0, 'tools'); import basemap
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
H, B, x0, z0, ch, cb = basemap.mosaic('.')
f = 4; h = H[::f, ::f][::-1]           # north-up image
ext = [x0, x0 + H.shape[1]*ch, z0, z0 + H.shape[0]*ch]
ls = LightSource(azdeg=315, altdeg=35)
rgb = ls.shade(h, cmap=plt.cm.terrain, vert_exag=5, blend_mode='soft', dx=ch*f, dy=ch*f, vmin=1490, vmax=1700)
fig, ax = plt.subplots(figsize=(15, 15), dpi=100)
ax.imshow(rgb, extent=ext, origin='upper')
X = np.linspace(ext[0], ext[1], h.shape[1]); Z = np.linspace(ext[3], ext[2], h.shape[0])
cs = ax.contour(X, Z, h, levels=np.arange(1530, 1615, 2), colors='k', linewidths=0.25, alpha=0.5)
cs2 = ax.contour(X, Z, h, levels=np.arange(1530, 1615, 10), colors='k', linewidths=0.7, alpha=0.8)
ax.clabel(cs2, fmt='%d', fontsize=7)
b = B[::-1]
over = np.zeros(b.shape + (4,)); over[b == 80] = (0.35, 0.35, 0.35, 0.45); over[b == 10] = (0.1, 0.3, 0.9, 0.8); over[b == 50] = (0.1, 0.5, 0.1, 0.35)
ax.imshow(over, extent=ext, origin='upper')
riv = json.load(open('Data/Map.json', encoding='utf-8'))['objects']['duchesne-river']['params']['points']
rp = np.array([p['position'] for p in riv.values()]); ax.plot(rp[:, 0], rp[:, 2], color='#1f5fd0', lw=2.5)
s = open('lore/terrain-survey/system.kml', encoding='utf-8').read(); lat0, lon0 = 40.1944, -110.0618
for m in re.finditer(r'<Placemark>(.*?)</Placemark>', s, re.S):
    blk = m.group(1); name = re.search(r'<name>(.*?)</name>', blk, re.S).group(1).strip()
    c = re.search(r'<coordinates>(.*?)</coordinates>', blk, re.S)
    if not c: continue
    p = np.array([[(float(t.split(',')[0]) - lon0)*111111*math.cos(math.radians(lat0)), (float(t.split(',')[1]) - lat0)*111111] for t in c.group(1).split()])
    if len(p) < 3: continue
    ax.plot(p[:, 0], p[:, 1], '--', lw=1.5, label=name[:40])
ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks(range(-2500, 3001, 500)); ax.set_yticks(range(-2500, 3001, 500)); ax.grid(alpha=0.3)
ax.legend(loc='lower right', fontsize=8); fig.tight_layout(); fig.savefig(sys.argv[1])
