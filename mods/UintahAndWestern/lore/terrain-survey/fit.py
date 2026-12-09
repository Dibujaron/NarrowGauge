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
ap.add_argument('--min-tangent', type=float, default=150, help='same-hand curves closer than this (m of tangent) merge')
ap.add_argument('--wiggle', type=float, default=30, help='drop PIs deflecting less than this (deg) beside a short tangent')
ap.add_argument('--wiggle-dev', type=float, default=40, help='... and a wiggle may go while the line stays within this (m)')
ap.add_argument('--vdev', type=float, default=3, help='... and the ground under it stays within this of the trace rail, beyond the trace own cut or fill (m; 0 = off)')
ap.add_argument('--compound-max', type=float, default=2.0, help='open radii at most this factor to compound two curves')
ap.add_argument('--compound-vdev', type=float, default=6, help='--vdev for compounding and dropping wiggles (m)')
ap.add_argument('--splice-trace', type=float, default=0, help='put the trace back where the curves leave it by more than this (m; 0 = off)')
ap.add_argument('--widen', type=float, default=0, help='district standard radius: never above this (m; 0 = off)')
ap.add_argument('--std-min', type=float, default=90, help='district standard radius: never below this (m)')
ap.add_argument('--district', type=float, default=2500, help='district standard: median radius of the curves within this (m)')
ap.add_argument('--uniform', type=float, default=1.4, help='curves are moved to within this factor of the district standard, where the ground allows')
ap.add_argument('--drop', type=float, default=0, help='also try dropping any PI deflecting less than this (deg), long tangents or not: the line straightens through small zigzags (0 = off)')
ap.add_argument('--drop-dev', type=float, default=100, help='... and the line may move this far from the trace (m)')
ap.add_argument('--drop-vdev', type=float, default=4, help='--vdev for --drop (m)')
ap.add_argument('--min-arc', type=float, default=80, help='widening aims for at least this arc length (m), so small deflections are not sharp kinks')
ap.add_argument('--widen-vdev', type=float, default=3, help='--vdev for widening (m)')
ap.add_argument('--dev', type=float, default=40, help='simplify only while the line stays within this of the trace (m)')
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
def radius(P, i, D):
    E = seg_dist(P[i], Tr); c = 1 / math.cos(abs(D) / 2) - 1
    return float(np.clip(E / c if c > 1e-9 else a.rmax, a.rmin, a.rmax))

def buildable(P):
    """Radii from the trace, shrunk to fit; merge or drop PIs until every curve fits."""
    merged = dropped = 0
    for it in range(10000):
        n = len(P); D = np.array([0.0] + [defl(P, i) for i in range(1, n - 1)] + [0.0])
        R = np.zeros(n)
        for i in range(1, n - 1): R[i] = radius(P, i, D[i])
        Lt = np.linalg.norm(np.diff(P, axis=0), axis=1)          # tangent i: PI i -> PI i+1
        Tn = R * np.tan(np.abs(D) / 2)
        for _ in range(20):                                       # shrink to fit, a few passes
            bad = Tn[:-1] + Tn[1:] > Lt
            if not bad.any(): break
            for k in np.flatnonzero(bad):
                f = Lt[k] / (Tn[k] + Tn[k + 1])
                for i in (k, k + 1):
                    if 0 < i < n - 1: R[i] = max(a.rmin, R[i] * f); Tn[i] = R[i] * math.tan(abs(D[i]) / 2)
        bad = np.flatnonzero(Tn[:-1] + Tn[1:] > Lt + 1e-6)
        if not len(bad): return P, R, D, Tn, Lt, merged, dropped
        k = int(bad[0])
        if k == 0 or k + 1 == n - 1:                              # against an end: drop the inner PI
            P = np.delete(P, k + 1 if k == 0 else k, axis=0); dropped += 1; continue
        if np.sign(D[k]) == np.sign(D[k + 1]):                    # same hand: merge into one PI
            X_ = isect(P[k], P[k] - P[k - 1], P[k + 1], P[k + 1] - P[k + 2])
            if X_ is not None and np.linalg.norm(X_ - (P[k] + P[k + 1]) / 2) < 3 * Lt[k] + 50:
                P = np.vstack([P[:k], X_[None], P[k + 2:]]); merged += 1; continue
        P = np.delete(P, k if abs(D[k]) < abs(D[k + 1]) else k + 1, axis=0); dropped += 1

P, R, D, Tn, Lt, merged, dropped = buildable(P)

# Simplify, as a locating engineer would (author, 2026-12-08, km 117: "curve, straight, curve,
# straight, curve for what looks like it'd be one smooth curve"; km 115.9: "a slight turn to the
# right before the turn to the left"):
#  - same-hand curves with less than --min-tangent between them become one curve (PI at the
#    meeting of the outer tangents);
#  - a PI deflecting less than --wiggle deg next to a short tangent is dropped;
# each only if the line stays within --dev m of the trace there.
from scipy.spatial import cKDTree
TrT = cKDTree(Tr)
GR = None
if 'rail' in t and a.vdev > 0:
    from gameground import Ground
    Er = np.r_[np.full(15, t['rail'][0]), t['rail'], np.full(15, t['rail'][-1])]
    GR = Ground(Tr[:, 0].min() - 200, Tr[:, 1].min() - 200, Tr[:, 0].max() + 200, Tr[:, 1].max() + 200,
                res=5, smooth=t.get('params', {}).get('gsmooth', 10))
    Gt = GR(Tr[:, 0], Tr[:, 1])
def local_dev(Pn, k0, k1, Rn=None, vdev=None):
    """Max distance from the trace between PIs k0 and k1 of Pn to the line built on Pn[k0-1..k1+1]
    (radii Rn if given, else fitted to the trace)."""
    a0, b0 = max(k0 - 1, 0), min(k1 + 1, len(Pn) - 1)
    Q = Pn[a0:b0 + 1]
    Rq = np.zeros(len(Q))
    for i in range(1, len(Q) - 1): Rq[i] = radius(Q, i, defl(Q, i)) if Rn is None else Rn[a0 + i]
    ln, ov = hand.build(Q, Rq, 2.0)
    if ov > 1: return 1e9
    t0 = TrT.query(Pn[k0])[1]; t1 = TrT.query(Pn[k1])[1]
    if t1 <= t0: return 1e9
    d = cKDTree(ln).query(Tr[t0:t1 + 1])[0]
    if GR is not None:
        # vertical: ground under the new line against the trace's rail (nearest trace point),
        # beyond what the trace itself cut or filled there
        sel = ln
        j = TrT.query(sel)[1]; gn = GR(sel[:, 0], sel[:, 1])
        ex = np.abs(gn - Er[j]) - np.abs(Gt[j] - Er[j])
        if ex.max() > (a.vdev if vdev is None else vdev): return 1e9
    return float(d.max())
simp_m = simp_w = 0
for rnd in range(50):
    changed = False; k = 1
    while k < len(P) - 2:
        n = len(P); D = np.array([0.0] + [defl(P, i) for i in range(1, n - 1)] + [0.0])
        R = np.array([0.0] + [radius(P, i, D[i]) for i in range(1, n - 1)] + [0.0]); Tn = R * np.tan(np.abs(D) / 2)
        Lt = np.linalg.norm(np.diff(P, axis=0), axis=1); tan_k = Lt[k] - Tn[k] - Tn[k + 1]
        done = False
        if np.sign(D[k]) == np.sign(D[k + 1]) and tan_k < a.min_tangent and 1 <= k - 1 and k + 2 <= n - 1:
            X_ = isect(P[k], P[k] - P[k - 1], P[k + 1], P[k + 1] - P[k + 2])
            if X_ is not None and np.linalg.norm(X_ - (P[k] + P[k + 1]) / 2) < 2 * Lt[k] + 100:
                Pn = np.vstack([P[:k], X_[None], P[k + 2:]])
                if local_dev(Pn, max(k - 1, 0), min(k + 1, len(Pn) - 1)) <= a.dev:
                    P = Pn; simp_m += 1; done = changed = True
        if not done and abs(math.degrees(D[k])) < a.wiggle and min(Lt[k - 1] - Tn[k - 1] - Tn[k], tan_k) < a.min_tangent:
            Pn = np.delete(P, k, axis=0)
            if local_dev(Pn, max(k - 1, 0), min(k, len(Pn) - 1), None, a.compound_vdev) <= a.wiggle_dev:
                P = Pn; simp_w += 1; done = changed = True
        if not done and 2 <= k <= n - 3 and abs(math.degrees(D[k])) < a.drop:     # (not the end PIs: they hold the end headings)
            # author 2026-12-08 (N-ml-be41-109950, N-ml-ac26-107000): "little reverse-curve kinks",
            # "the curve-kink problem is widespread": small bends between long tangents, where the
            # trace followed every swell of open ground. Straighten through them where the ground allows.
            Pn = np.delete(P, k, axis=0)
            if local_dev(Pn, max(k - 1, 0), min(k, len(Pn) - 1), None, a.drop_vdev) <= a.drop_dev:
                P = Pn; simp_w += 1; done = changed = True
        if not done: k += 1
    if not changed: break
P, R, D, Tn, Lt, m2, d2 = buildable(P); merged += m2; dropped += d2
# Same-hand curves still separated by a short tangent: compound them (no tangent between) by
# opening both radii until the curves meet, up to --compound-max times (the curves move in a
# little), as long as neither passes 1.5 x --rmax.
comp = 0
for k in range(1, len(P) - 2):
    if np.sign(D[k]) != np.sign(D[k + 1]): continue
    Tn = R * np.tan(np.abs(D) / 2); gap = Lt[k] - Tn[k] - Tn[k + 1]
    if not 0 < gap < a.min_tangent: continue
    room_l = Lt[k - 1] - Tn[k - 1] - Tn[k]; room_r = Lt[k + 1] - Tn[k + 1] - Tn[k + 2]
    f = Lt[k] / (Tn[k] + Tn[k + 1])
    ok_ = lambda R2: local_dev(P, max(k - 1, 1), min(k + 2, len(P) - 2), R2, a.compound_vdev) <= a.dev
    if f <= a.compound_max and max(R[k], R[k + 1]) * f <= a.rmax and Tn[k] * (f - 1) <= room_l and Tn[k + 1] * (f - 1) <= room_r:
        R2 = R.copy(); R2[k] *= f; R2[k + 1] *= f
        if ok_(R2): R = R2; comp += 1; continue
    # else open just one of them (the one with room, the smaller radius first)
    for i, room in sorted([(k, room_l), (k + 1, room_r)], key=lambda q: R[q[0]]):
        Rn = (Tn[i] + gap) / math.tan(abs(D[i]) / 2)
        if gap <= room and Rn <= min(a.rmax, a.compound_max * 1.5 * R[i]):
            R2 = R.copy(); R2[i] = Rn
            if ok_(R2): R = R2; comp += 1; break
# One standard radius per stretch of line (author, 2026-12-08: "the curves really alternate between
# very grand and generous, and comically short. Two algos fighting?"; N-ml-be41-109950: "maybe twice
# as wide ... small for no reason"; "there's basically a max radius beyond which it's silly"). A
# locating engineer works to a standard curve for the district, set by the ground, and goes
# tighter only where the ground forces it. The standard is the median radius of the curves within
# --district m (after merging), clipped to [--std-min, --widen]; each curve is moved toward the
# band [standard / --uniform, standard * --uniform] (and to at least --min-arc of arc, within the
# band), as far as the tangents leave room and the ground under the line stays within
# --widen-vdev of the trace's rail.
widened = shrunk = 0
if a.widen > 0:
    for rnd in range(3):
        ch = np.r_[0, np.cumsum(Lt)]
        for k in range(1, len(P) - 1):
            near_ = (np.abs(ch - ch[k]) <= a.district) & (np.arange(len(P)) > 0) & (np.arange(len(P)) < len(P) - 1)
            Rs = float(np.clip(np.median(R[near_]), a.std_min, a.widen))
            lo, hi = Rs / a.uniform, min(a.widen, Rs * a.uniform)
            Rt = float(np.clip(max(R[k], min(hi, a.min_arc / max(abs(D[k]), 1e-3))), lo, hi))
            if abs(Rt - R[k]) < 0.1 * R[k]: continue
            Tn = R * np.tan(np.abs(D) / 2)
            room = min(Lt[k - 1] - Tn[k - 1], Lt[k] - Tn[k + 1])       # tangent length this curve may use
            for f in (1.0, 0.8, 0.6, 0.4):
                Rn = R[k] + (Rt - R[k]) * f
                if abs(Rn - R[k]) < 0.1 * R[k] or Rn * math.tan(abs(D[k]) / 2) > room: continue
                R2 = R.copy(); R2[k] = Rn
                if local_dev(P, max(k - 1, 1), min(k + 1, len(P) - 2), R2, a.widen_vdev) <= a.dev:
                    if Rn > R[k]: widened += 1
                    else: shrunk += 1
                    R = R2; break
print(f'simplified: {simp_m} same-hand curves merged, {simp_w} wiggles dropped, {comp} compounded, {widened} widened, {shrunk} tightened to the district standard')

line, ov = hand.build(P, R, 5.0)
i0 = int(np.argmin(np.linalg.norm(line - Tr0[0], axis=1))); i1 = int(np.argmin(np.linalg.norm(line - Tr0[-1], axis=1)))
line = np.vstack([Tr0[0], line[i0 + 1:i1], Tr0[-1]])        # trim back to the true ends
Tr = Tr0
spliced = 0
if a.splice_trace > 0:
    # Where the curves still can't follow the trace (tight development loops whose curves don't
    # fit between their PIs, so PIs were dropped and the corner cut), put the trace itself back:
    # its curves are already no tighter than --rmin. Joins where line and trace agree within 3 m.
    from scipy.spatial import cKDTree
    LT = cKDTree(line); dT = LT.query(Tr)[0]
    bad = dT > a.splice_trace; runs = []; i = 0
    while i < len(Tr):
        if bad[i]:
            j = i
            while j + 1 < len(Tr) and (bad[j + 1] or (j + 15 < len(Tr) and bad[j + 1:j + 15].any())): j += 1
            s0, e0 = i, j
            while s0 > 0 and dT[s0] > 3: s0 -= 1
            while e0 < len(Tr) - 1 and dT[e0] > 3: e0 += 1
            if runs and s0 <= runs[-1][1]: runs[-1] = (runs[-1][0], e0)
            else: runs.append((s0, e0))
            i = e0 + 1
        else: i += 1
    # trace point -> line index, matched monotonically (walk both forward together)
    Mi = np.zeros(len(Tr), int); idx = 0
    for k in range(len(Tr)):
        hi = min(len(line), idx + 120)                        # 600 m ahead at 5 m
        idx = idx + int(np.argmin(np.linalg.norm(line[idx:hi] - Tr[k], axis=1))); Mi[k] = idx
    for s0, e0 in reversed(runs):
        ia, ib = Mi[s0], Mi[e0]
        if ib <= ia: continue
        line = np.vstack([line[:ia], Tr[s0:e0 + 1], line[ib + 1:]]); spliced += 1
dev = np.array([seg_dist(p, line) for p in Tr[::2]])
Rc = R[1:-1]
json.dump({'x': line[:, 0].round(2).tolist(), 'z': line[:, 1].round(2).tolist(), 'pi': np.c_[P, R].round(1).tolist(),
           'params': {**vars(a), 'trace_params': t.get('params')}}, open(a.out + '.json', 'w'))
L = np.sum(np.linalg.norm(np.diff(line, axis=0), axis=1))
print(f'{a.out}: {L/1000:.2f} km, {len(P)} PIs ({merged} merged, {dropped} dropped), radius {Rc.min():.0f}-{Rc.max():.0f} m '
      f'(median {np.median(Rc):.0f}; {np.mean(Rc >= a.rmax - 1)*100:.0f}% at rmax), tangent {np.sum(np.linalg.norm(np.diff(P,axis=0),axis=1) - (R[:-1]*np.tan(np.abs(np.r_[0,[defl(P,i) for i in range(1,len(P)-1)],0])[:-1]/2) + R[1:]*np.tan(np.abs(np.r_[0,[defl(P,i) for i in range(1,len(P)-1)],0])[1:]/2)))/L*100:.0f}% of length, '
      f'off the trace: median {np.median(dev):.1f} m, max {dev.max():.1f} m' + (f', trace spliced back in {spliced} places' if spliced else '') + (f'  WARNING overlap {ov:.0f} m' if ov > 1 else ''))
