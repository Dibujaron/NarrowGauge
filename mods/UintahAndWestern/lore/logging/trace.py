"""Grade trace for a logging spur (punchlist 66): the locator's fixed-grade trace, done by a beam search on the
pristine game ground, so the PIs handed to locate_lines.py already follow the hillside.

usage (from the mod folder): python lore/logging/trace.py NAME --to X Z [--gmax 0.04] [--width 600] [--write]
NAME is a line in lore/logging/lines.json; its first two PIs (the junction node and the point along its heading)
fix where and how the spur leaves. The search walks 20 m steps, turning at most what an R 80 curve turns in 20 m, the
rail following the ground but never steeper than --gmax; each step costs its length plus the square of its cut or
fill (so the trace swings round spurs and into draws instead of cutting through), and it must stay 25 m off all
other track. It stops within 60 m of the target. --write replaces the line's PIs after the first two with the
trace's bends (Douglas-Peucker, 12 m), ready for locate_lines.py.
"""
import argparse, json, math, os, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); TS = os.path.join(ROOT, 'lore', 'terrain-survey')
sys.path.insert(0, TS)
from gameground import Ground

ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('--to', type=float, nargs=2, required=True)
ap.add_argument('--via', type=float, nargs=2, action='append', default=[], help='a point to pass (within 60 m) on the way, in order; repeatable')
ap.add_argument('--gmax', type=float, default=0.04); ap.add_argument('--width', type=int, default=600)
ap.add_argument('--cutw', type=float, default=1.0, help='weight of cut/fill squared (m^2) against length (m)')
ap.add_argument('--pull', type=float, default=1.15, help='weight of the distance still to go in ranking the beam')
ap.add_argument('--rmin', type=float, default=80.0, help='the sharpest curve a 20 m step may turn')
ap.add_argument('--eps', type=float, default=12.0, help='Douglas-Peucker tolerance for the PIs (m)')
ap.add_argument('--tail', type=float, default=110.0, help='straight kept at the end for the landing stub (m), see smooth.py')
ap.add_argument('--ignore', nargs='*', default=[], help='segment id prefixes not to keep clear of (the line itself is always ignored)')
ap.add_argument('--write', action='store_true'); ap.add_argument('--plot')
a = ap.parse_args()
spec = json.load(open(os.path.join(HERE, 'lines.json'))); L = spec['lines'][a.name]
P0, P1 = np.array(L['pis'][0][:2], float), np.array(L['pis'][1][:2], float); T = np.array(a.to); TGT = [np.array(v) for v in a.via] + [T]
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
trk = np.array([[n['position'][0], n['position'][2]] for n in M['graph']['nodes'].values()])
box = np.r_[np.min([P0] + TGT, axis=0) - 900, np.max([P0] + TGT, axis=0) + 900]
trk = trk[(trk[:, 0] > box[0]) & (trk[:, 0] < box[2]) & (trk[:, 1] > box[1]) & (trk[:, 1] < box[3])]
# the map's nodes are 25-50 m apart: densify along each segment for the clearance test
segs = []
IGN = tuple([f'S-{a.name}-'] + a.ignore)
for sk, s in M['graph']['segments'].items():
    if sk.startswith(IGN): continue
    a_, b_ = M['graph']['nodes'].get(s['a']), M['graph']['nodes'].get(s['b'])
    if not a_ or not b_: continue
    A, B = np.array(a_['position'])[[0, 2]], np.array(b_['position'])[[0, 2]]
    if not ((box[0] < A[0] < box[2] and box[1] < A[1] < box[3]) or (box[0] < B[0] < box[2] and box[1] < B[1] < box[3])): continue
    n = max(2, int(np.hypot(*(B - A)) / 5)); segs.append(A + np.outer(np.linspace(0, 1, n), B - A))
TT = cKDTree(np.vstack(segs)) if segs else None
G = Ground(*box, res=5)
STEP = 20.0; DTH = math.degrees(STEP / a.rmin)
TURNS = np.array([-DTH, -DTH / 2, 0.0, DTH / 2, DTH])
h0 = math.degrees(math.atan2(*(P1 - P0))); y0 = float(L['start_z'])
# state: x, z, heading, rail, cost, parent index, length
best = (P0[0], P0[1], h0, y0, 0.0, -1, 0.0); ap_reach = True
for T in TGT:                                               # each --via in turn, then --to, from the last leg's best state
    beam = [best]; best = None
    dmax = 3.0 * float(np.hypot(T[0] - beam[0][0], T[1] - beam[0][1])) + 200
    for it in range(int(dmax / STEP)):
        nxt = []
        for st in beam:
            x, z, h, y, c, par, ln = st
            hs = h + TURNS                                      # a turnout may curve at once
            r = np.radians(hs); X = x + STEP * np.sin(r); Z = z + STEP * np.cos(r)
            g = np.array(G(X, Z), float)
            Y = np.clip(g, y - a.gmax * STEP, y + a.gmax * STEP)
            cf = g - Y
            cost = c + STEP + a.cutw * cf ** 2 + 0.5 * np.abs(hs - h)
            if TT is not None and ln > 100:
                d_, _i = TT.query(np.c_[X, Z]); cost = np.where(d_ < 25.0, np.inf, cost)
            for k in range(len(hs)):
                if np.isfinite(cost[k]) and np.isfinite(g[k]):
                    nxt.append((X[k], Z[k], hs[k], Y[k], cost[k], st, ln + STEP))
        if not nxt: print(f'  beam died at step {it}'); break
        # rank by cost so far + distance to go; one state per 10 m cell and 15-degree heading
        nxt.sort(key=lambda s: s[4] + a.pull * math.hypot(T[0] - s[0], T[1] - s[1]))
        seen, beam = set(), []
        for s in nxt:
            key = (round(s[0] / 10), round(s[1] / 10), round(s[2] / 15))
            if key in seen: continue
            seen.add(key); beam.append(s)
            if len(beam) >= a.width: break
        if it % 25 == 0: print(f'  step {it}: {len(beam)} states, nearest {min(math.hypot(T[0] - s[0], T[1] - s[1]) for s in beam):.0f} m, best cost {beam[0][4]:.0f}')
        done = [s for s in beam if math.hypot(T[0] - s[0], T[1] - s[1]) < 60]
        if done:
            best = min(done, key=lambda s: s[4]); break
    if best is None:
        ap_reach = False
        best = min(beam, key=lambda s: math.hypot(T[0] - s[0], T[1] - s[1])); print(f'{a.name}: no trace reached ({T[0]:.0f}, {T[1]:.0f}); the nearest shown')
path = []; s = best
while s != -1 and s is not None:
    path.append(s); s = s[5] if not isinstance(s[5], int) else None
path = path[::-1]
Q = np.array([[p[0], p[1]] for p in path]); Y = np.array([p[3] for p in path]); g = np.array(G(Q[:, 0], Q[:, 1]))
ln = path[-1][6]
print(f'{a.name}: trace {ln:.0f} m to within 60 m of the target, rail {Y[0]:.1f} -> {Y[-1]:.1f}, '
      f'cut {np.max(g - Y):.1f} m, fill {np.max(Y - g):.1f} m, mean |cut/fill| {np.mean(np.abs(g - Y)):.2f} m')
def rdp(P, eps):
    if len(P) < 3: return P
    e_ = P[-1] - P[0]; v_ = P[1:-1] - P[0]; d = np.abs(e_[0] * v_[:, 1] - e_[1] * v_[:, 0]) / max(np.hypot(*e_), 1e-9)
    i = int(np.argmax(d)) + 1
    return np.vstack([rdp(P[:i + 1], eps)[:-1], rdp(P[i:], eps)]) if d[i - 1] > eps else np.vstack([P[0], P[-1]])
K = rdp(Q, a.eps)
pis = [L['pis'][0], L['pis'][1]] + [[round(float(x), 1), round(float(z), 1)] for x, z in K[1:]]
# the trace's first bend may sit before the second PI: drop bends within 30 m of the junction
pis = pis[:2] + [p for p in pis[2:] if math.hypot(p[0] - P0[0], p[1] - P0[1]) > 30 + math.hypot(*(P1 - P0))]
# radii (punchlist 78a): each bend the widest curve its neighbours leave room for, the last straight kept for the landing
sys.path.insert(0, HERE); from smooth import fit_radii
pis = [[float(pis[0][0]), float(pis[0][1]), 0.0]] + fit_radii(pis, tail=a.tail)[1:]
print(f'  {len(pis)} PIs: ' + ' '.join(f'({p[0]:.0f},{p[1]:.0f})' for p in pis))
if a.plot:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(14, 6))
    xs = np.arange(box[0], box[2], 10); zs = np.arange(box[1], box[3], 10)
    H = np.array([G(xs, np.full_like(xs, z)) for z in zs])
    ax[0].contour(xs, zs, H, levels=np.arange(np.nanmin(H) // 10 * 10, np.nanmax(H), 10), colors='k', linewidths=.3)
    ax[0].plot(Q[:, 0], Q[:, 1], 'r-'); ax[0].plot(*np.array(pis).T[:2], 'bo-', ms=3, lw=.6); ax[0].plot(*T, 'g*', ms=12)
    if segs: V = np.vstack(segs); ax[0].plot(V[:, 0], V[:, 1], 'k.', ms=.5)
    ax[0].set_aspect('equal')
    s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; ax[1].plot(s_, g, 'k-', s_, Y, 'r-'); ax[1].set_title(a.name)
    fig.savefig(a.plot, dpi=90)
if a.write and ap_reach:
    L['pis'] = pis; L.pop('steps', None)
    json.dump(spec, open(os.path.join(HERE, 'lines.json'), 'w'), indent=1)
    print('  lines.json: written')
