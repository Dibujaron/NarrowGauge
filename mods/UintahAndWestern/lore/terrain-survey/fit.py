"""Tangents and circular curves through a traced line, as a locating party would stake it: the
author (2026-12-07) on the old lines' long, barely-curving splines: "Surveying wasn't that
perfect. It'd just be tangents and circles", and "the largest curves would not be all that
large ... when you're optimized for sharp curves".

1. Douglas-Peucker on the trace (--tol m) gives the points of intersection (PIs).
2. Each PI gets one circular curve whose middle passes where the trace did (its external
   distance), radius clipped to [--rmin, --rmax].
3. Curves that don't fit between their PIs are shrunk; two same-hand curves that still
   don't fit merge into one PI at the meeting of their outer tangents; a reverse pair that
   still doesn't fit loses its flatter PI. Repeat until buildable.

usage: python fit.py TRACE.json --out NAME [--tol 12 --rmin 60 --rmax 300]
Writes NAME.json (x, z every 5 m, pi = [x, z, radius]) for locate.py --init NAME.json --fixed.
"""
import argparse, json, math
import numpy as np
import hand

ap = argparse.ArgumentParser(); ap.add_argument('trace'); ap.add_argument('--out', required=True)
ap.add_argument('--tol', type=float, default=12); ap.add_argument('--rmin', type=float, default=60)
ap.add_argument('--rmax', type=float, default=300); ap.add_argument('--min-defl', type=float, default=1.0, help='drop PIs deflecting less than this (deg)')
a = ap.parse_args()
t = json.load(open(a.trace)); Tr0 = np.c_[t['x'], t['z']]
# Run the trace on 300 m straight past each end (along its end headings) so the ends fall on
# tangents; the fitted line is trimmed back to the true ends afterwards.
def ext(P, k):
    d_ = P[-1] - P[-k]; d_ /= np.linalg.norm(d_); return P[-1] + d_ * np.arange(20, 301, 20)[:, None]
Tr = np.vstack([ext(Tr0[::-1], 4)[::-1], Tr0, ext(Tr0, 4)])

def dp(P, tol):
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1: continue
        A, B = P[i], P[j]; v = B - A; L = np.linalg.norm(v)
        w_ = P[i + 1:j] - A; d = np.abs(v[0] * w_[:, 1] - v[1] * w_[:, 0]) / L if L > 0 else np.linalg.norm(P[i + 1:j] - A, axis=1)
        k = int(np.argmax(d))
        if d[k] > tol: keep[i + 1 + k] = True; st += [(i, i + 1 + k), (i + 1 + k, j)]
    return np.flatnonzero(keep)

def defl(P, i):
    u, v = P[i] - P[i - 1], P[i + 1] - P[i]
    return math.atan2(u[0] * v[1] - u[1] * v[0], float(u @ v))

def seg_dist(p, Q):                       # distance from p to polyline Q
    A, B = Q[:-1], Q[1:]; v = B - A; w = p - A
    t_ = np.clip(np.einsum('ij,ij->i', w, v) / np.maximum(np.einsum('ij,ij->i', v, v), 1e-9), 0, 1)
    return np.min(np.linalg.norm(A + v * t_[:, None] - p, axis=1))

def isect(p1, d1, p2, d2):
    M = np.array([d1, -d2]).T
    if abs(np.linalg.det(M)) < 1e-9: return None
    s_ = np.linalg.solve(M, p2 - p1); return p1 + d1 * s_[0]

# PIs: fit a tangent (total least squares) to each run of the trace between Douglas-Peucker
# breakpoints, and intersect neighbouring tangents. The ends stay exactly where the trace ends,
# on its end headings.
ki = dp(Tr, a.tol)
lines = []
for r in range(len(ki) - 1):
    Q = Tr[ki[r]:ki[r + 1] + 1]
    if r == 0: d_ = Tr[min(3, len(Tr) - 1)] - Tr[0]; lines.append((Tr[0], d_ / np.linalg.norm(d_))); continue
    if r == len(ki) - 2: d_ = Tr[-1] - Tr[max(-4, -len(Tr))]; lines.append((Tr[-1], d_ / np.linalg.norm(d_))); continue
    c_ = Q.mean(0); _, _, Vt = np.linalg.svd(Q - c_); d_ = Vt[0]
    if d_ @ (Q[-1] - Q[0]) < 0: d_ = -d_
    lines.append((c_, d_))
P = [Tr[0]]
for r in range(len(lines) - 1):
    (p1, d1), (p2, d2) = lines[r], lines[r + 1]
    X_ = isect(p1, d1, p2, d2) if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 1e-3 else None
    bp = Tr[ki[r + 1]]
    P.append(X_ if X_ is not None and np.linalg.norm(X_ - bp) < 400 else bp)
P.append(Tr[-1]); P = np.array(P)
P = np.array([P[0]] + [P[i] for i in range(1, len(P) - 1) if abs(math.degrees(defl(P, i))) >= a.min_defl] + [P[-1]])
merged = dropped = 0
for it in range(10000):
    n = len(P); D = np.array([0.0] + [defl(P, i) for i in range(1, n - 1)] + [0.0])
    R = np.zeros(n)
    for i in range(1, n - 1):
        E = seg_dist(P[i], Tr); c = 1 / math.cos(abs(D[i]) / 2) - 1
        R[i] = np.clip(E / c if c > 1e-9 else a.rmax, a.rmin, a.rmax)
    Lt = np.linalg.norm(np.diff(P, axis=0), axis=1)          # tangent i: PI i -> PI i+1
    Tn = R * np.tan(np.abs(D) / 2)
    # shrink to fit, a few passes
    for _ in range(20):
        bad = Tn[:-1] + Tn[1:] > Lt
        if not bad.any(): break
        for k in np.flatnonzero(bad):
            f = Lt[k] / (Tn[k] + Tn[k + 1])
            for i in (k, k + 1):
                if 0 < i < n - 1: R[i] = max(a.rmin, R[i] * f); Tn[i] = R[i] * math.tan(abs(D[i]) / 2)
    bad = np.flatnonzero(Tn[:-1] + Tn[1:] > Lt + 1e-6)
    if not len(bad): break
    k = int(bad[0])
    if k == 0 or k + 1 == n - 1:                              # against an end: drop the inner PI
        P = np.delete(P, k + 1 if k == 0 else k, axis=0); dropped += 1; continue
    if np.sign(D[k]) == np.sign(D[k + 1]):                    # same hand: merge into one PI
        X_ = isect(P[k], P[k] - P[k - 1], P[k + 1], P[k + 1] - P[k + 2])
        if X_ is not None and np.linalg.norm(X_ - (P[k] + P[k + 1]) / 2) < 3 * Lt[k] + 50:
            P = np.vstack([P[:k], X_[None], P[k + 2:]]); merged += 1; continue
    P = np.delete(P, k if abs(D[k]) < abs(D[k + 1]) else k + 1, axis=0); dropped += 1

line, ov = hand.build(P, R, 5.0)
i0 = int(np.argmin(np.linalg.norm(line - Tr0[0], axis=1))); i1 = int(np.argmin(np.linalg.norm(line - Tr0[-1], axis=1)))
line = np.vstack([Tr0[0], line[i0 + 1:i1], Tr0[-1]])        # trim back to the true ends
Tr = Tr0
dev = np.array([seg_dist(p, line) for p in Tr[::2]])
Rc = R[1:-1]
json.dump({'x': line[:, 0].round(2).tolist(), 'z': line[:, 1].round(2).tolist(), 'pi': np.c_[P, R].round(1).tolist(),
           'params': {**vars(a), 'trace_params': t.get('params')}}, open(a.out + '.json', 'w'))
L = np.sum(np.linalg.norm(np.diff(line, axis=0), axis=1))
print(f'{a.out}: {L/1000:.2f} km, {len(P)} PIs ({merged} merged, {dropped} dropped), radius {Rc.min():.0f}-{Rc.max():.0f} m '
      f'(median {np.median(Rc):.0f}; {np.mean(Rc >= a.rmax - 1)*100:.0f}% at rmax), tangent {np.sum(np.linalg.norm(np.diff(P,axis=0),axis=1) - (R[:-1]*np.tan(np.abs(np.r_[0,[defl(P,i) for i in range(1,len(P)-1)],0])[:-1]/2) + R[1:]*np.tan(np.abs(np.r_[0,[defl(P,i) for i in range(1,len(P)-1)],0])[1:]/2)))/L*100:.0f}% of length, '
      f'off the trace: median {np.median(dev):.1f} m, max {dev.max():.1f} m' + (f'  WARNING overlap {ov:.0f} m' if ov > 1 else ''))
