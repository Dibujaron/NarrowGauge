"""Global starting line for locate.py: least-cost path over open country, grade-priced.

locate.py only improves a line it is given, so it can't find a route that swings far out
of the way (around a canyon head, across open benches). This searches the whole area on a
60 m grid (16 move directions, knight moves included) with the same economics: a cost per
metre of line, extra per metre on ground grade above each threshold (--gpen), and a heavy
price on grade the ground forces above --gmax (cut, fill or trestle). Then the path is
handed to locate.py (--init) to be smoothed into a railroad.

usage: python seed.py X0 Z0 X1 Z1 --out NAME.json [--pad 6000] [--gpen 0.02:60,0.03:150]
"""
import argparse, json, math
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
import dem

ap = argparse.ArgumentParser()
for k in ('x0', 'z0', 'x1', 'z1'): ap.add_argument(k, type=float)
ap.add_argument('--out', required=True); ap.add_argument('--pad', type=float, default=6000)
ap.add_argument('--cell', type=int, default=2, help='DEM cells (30 m) per grid cell')
ap.add_argument('--len', type=float, default=20); ap.add_argument('--gpen', default='0.02:60,0.03:150')
ap.add_argument('--gmax', type=float, default=0.04); ap.add_argument('--xcost', type=float, default=3000, help='per m of rise above gmax')
a = ap.parse_args()
TH = [(float(t), float(p)) for t, p in (q.split(':') for q in a.gpen.split(','))]

X0, X1 = min(a.x0, a.x1) - a.pad, max(a.x0, a.x1) + a.pad; Z0, Z1 = min(a.z0, a.z1) - a.pad, max(a.z0, a.z1) + a.pad
la0, lo0 = dem.latlon(X0, Z0); la1, lo1 = dem.latlon(X1, Z1)
z, (top, left, px) = dem.load((float(la0), float(la1), float(lo0), float(lo1)))
b = a.cell; H, W = z.shape[0] // b, z.shape[1] // b
z = np.median(z[:H * b, :W * b].reshape(H, b, W, b).transpose(0, 2, 1, 3).reshape(H, W, b * b), axis=2)
z = gaussian_filter(z, 1.5)
pxb = px * b; dy = pxb * dem.M; dx = pxb * dem.M * math.cos(math.radians(top - pxb * H / 2))
def rc(x, zz):
    la, lo = dem.latlon(x, zz); return int(round((top - la) / pxb - 0.5)), int(round((lo - left) / pxb - 0.5))
def xz(r, c): return dem.xy(top - (r + 0.5) * pxb, left + (c + 0.5) * pxb)

MOVES = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1),
         (1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
idx = np.arange(H * W).reshape(H, W); rows, cols, wts = [], [], []
for mr, mc in MOVES:
    r0, r1 = max(0, -mr), H - max(0, mr); c0, c1 = max(0, -mc), W - max(0, mc)
    A = z[r0:r1, c0:c1]; B = z[r0 + mr:r1 + mr, c0 + mc:c1 + mc]
    L = math.hypot(mr * dy, mc * dx); dz = np.abs(B - A)
    if abs(mr) + abs(mc) == 3:                       # knight move: check the midpoint too
        M_ = z[r0 + round(mr / 2):r1 + round(mr / 2), c0 + round(mc / 2):c1 + round(mc / 2)]
        dz = np.maximum(dz, 2 * np.maximum(np.abs(M_ - A), np.abs(B - M_)))
    g = dz / L; w = np.full(A.shape, a.len * L)
    for t, p in TH: w += p * L * (g > t)
    w += a.xcost * np.maximum(dz - a.gmax * L, 0)
    w[g > 4 * a.gmax] = np.inf
    ok = np.isfinite(w)
    rows.append(idx[r0:r1, c0:c1][ok]); cols.append(idx[r0 + mr:r1 + mr, c0 + mc:c1 + mc][ok]); wts.append(w[ok])
G = coo_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))), shape=(H * W, H * W)).tocsr()
s = idx[rc(a.x0, a.z0)]; t = idx[rc(a.x1, a.z1)]
d, pred = dijkstra(G, indices=s, return_predecessors=True)
path = [t]
while path[-1] != s: path.append(pred[path[-1]])
path = path[::-1]; r = np.array(path) // W; c = np.array(path) % W
x, zz = xz(r, c); x[0], zz[0], x[-1], zz[-1] = a.x0, a.z0, a.x1, a.z1
e = z[r, c]; L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(zz)))]
print(f'{a.out}: {L[-1]/1000:.1f} km, ground {e[0]:.0f} -> max {e.max():.0f} at km {L[np.argmax(e)]/1000:.1f} -> {e[-1]:.0f} m, cost {d[t]:,.0f}')
json.dump({'x': x.tolist(), 'z': zz.tolist(), 'ground': e.tolist(), 'km': (L / 1000).tolist()}, open(a.out, 'w'))
