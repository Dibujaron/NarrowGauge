"""Put a fitted route (route.py -> fit.py) between the fixed termini of a reference line, for
optimize.py: the first two and last two PIs (Wellington yard tangent; the Myton terminal plan's
tangent) and the end points come from the reference; the route's PIs within reach of those ends
are dropped so the join has room.

usage: python seedsplice.py ROUTE-FIT.json REFERENCE.json OUT.json [--gap 400]
"""
import argparse, json
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('fit'); ap.add_argument('ref'); ap.add_argument('out')
ap.add_argument('--gap', type=float, default=400.0, help='drop route PIs within this of the termini PIs (m)')
a = ap.parse_args()
F = json.load(open(a.fit)); Rf = json.load(open(a.ref))
P = np.array(F['pi'], float); Q = np.array(Rf['pi'], float)
head, tail = Q[:2], Q[-2:]
# route PIs past the head's last PI and before the tail's first, along the route
d0 = np.linalg.norm(P[:, :2] - head[1, :2], axis=1); d1 = np.linalg.norm(P[:, :2] - tail[0, :2], axis=1)
i0 = int(np.argmin(d0)); i1 = int(np.argmin(d1))
mid = P[i0 + 1:i1]
mid = mid[(np.linalg.norm(mid[:, :2] - head[1, :2], axis=1) > a.gap) & (np.linalg.norm(mid[:, :2] - tail[0, :2], axis=1) > a.gap)]
pi = np.vstack([head, mid, tail])
out = dict(pi=pi.round(2).tolist(), x=[Rf['x'][0], Rf['x'][-1]], z=[Rf['z'][0], Rf['z'][-1]],
           params={'fit': a.fit, 'ref': a.ref, 'gap': a.gap})
json.dump(out, open(a.out, 'w'))
print(f'{a.out}: {len(pi)} PIs ({len(mid)} from the route, dropped {i0 + 1} at the head and {len(P) - i1} at the tail)')
