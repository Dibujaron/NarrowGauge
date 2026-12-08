"""Plot a located branch on DEM hillshade with drainage. usage: python branchplot.py branches/KEY-located.json OUT.png"""
import json, sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from gameground import Ground
from drainage import Drainage
from branchline import DRAIN_BOX
d = json.load(open(sys.argv[1])); x, z = np.array(d['x']), np.array(d['z'])
m = 1500; G = Ground(x.min() - m, z.min() - m, x.max() + m, z.max() + m, res=30)
D = Drainage(*(float(v) for v in DRAIN_BOX.split(',')), fill=True, down=2)
ext = [G.x0, G.x0 + G.H.shape[1] * G.res, G.z0, G.z0 + G.H.shape[0] * G.res]
fig, ax = plt.subplots(figsize=(14, 14 * G.H.shape[0] / G.H.shape[1] + 1))
rgb = LightSource(315, 35).shade(G.H, cmap=plt.cm.terrain, vert_exag=2, blend_mode='soft', dx=30, dy=30)
ax.imshow(rgb[::-1], extent=ext)
GX, GZ = np.meshgrid(np.linspace(ext[0], ext[1], 700), np.linspace(ext[2], ext[3], 700))
ax.contour(GX, GZ, D.area(GX.ravel(), GZ.ravel()).reshape(GX.shape), levels=[10, 100, 1000], colors=['#4aa3ff', '#0050ff', 'navy'], linewidths=0.6)
if 'rail' in d:
    g = np.abs(np.diff(d['rail'])) / d.get('ds', 25); c = np.where(g <= .02, 'g', np.where(g <= .03, 'orange', 'r'))
    for i in range(0, len(x) - 1): ax.plot(x[i:i + 2], z[i:i + 2], color=c[i], lw=2)
    K = np.arange(len(x)) * d.get('ds', 25) / 1000
    for k in range(0, int(K[-1]) + 1, 5): i = np.argmin(abs(K - k)); ax.annotate('%d' % k, (x[i], z[i]), fontsize=8)
else: ax.plot(x, z, 'r')
ax.set_aspect('equal'); ax.set_title(sys.argv[1]); fig.savefig(sys.argv[2], dpi=60, bbox_inches='tight')
