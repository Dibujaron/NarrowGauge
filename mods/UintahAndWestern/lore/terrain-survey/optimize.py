"""Locate the main line by one cost (cost.py): moves the points of intersection (PIs) of a
tangent-and-curve line, and for every trial line finds the best grade line, structures included,
by dynamic programming. See OPTIMIZER.md ("The engineer's view") for the thinking.

Each round:
  1. Grade line for the whole line (overlapping windows of the DP), and the mass-haul shadow
     price lam of each ~1 km block nudged toward balancing its cut and fill.
  2. For every free PI, trial moves: slide it (8 directions, this round's step), open or close
     its curve, drop it, split its curve into two, add a PI on the tangent after it (bend the
     tangent toward a hillside), or merge it with the next same-hand curve. Each move is priced
     on the stretch it changes (plus a margin where only the grade line may change), grade line
     re-solved there with the rail pinned at both ends. Moves are priced in parallel.
  3. The best improving move of each PI is taken, best first, if its stretch doesn't overlap
     one already taken.
The step halves when a round finds little; stops when the smallest step finds nothing.

usage: python optimize.py --init reloc/all-f21.json --out reloc/opt1 [--km 98 108] [--workers 22]
Writes OUT.json: x, z, ground, rail, radius, state (0 ground, 1 trestle, 2 tunnel), ds, pi, km,
plus a summary; same shape as locate.py's output, so mainline/ can be split from it.
"""
import argparse, json, math, os, sys, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cost
from cost import Layout, PRICE, LIMIT

DS = 25.0            # station spacing (m)
MARGIN = 400.0       # grade line may change this far beyond a move's stretch
BLOCK = 1000.0       # mass-haul block (m)

# ---- the line ------------------------------------------------------------------------------
class Line:
    def __init__(self, P, R, frozen, s0, end_pt, e0, e1, joins=()):
        self.P = np.array(P, float); self.R = np.array(R, float); self.frozen = np.array(frozen, bool)
        self.joins = np.asarray(joins, float)         # where moves changed the line: stations keep their phase (cost.anchored)
        self.s0 = s0; self.end_pt = np.asarray(end_pt, float); self.e0, self.e1 = e0, e1
        self.lay = Layout(self.P, self.R)
    @property
    def s1(self): return self.lay.length - np.linalg.norm(self.end_pt - self.P[-1])
    def grid(self): return np.r_[np.arange(self.s0, self.s1, DS), self.s1]

def fit_radii(P, R, idx, lo=None):
    """Shrink the radii of curves idx until each fits between its PIs (down to rmin)."""
    lo = LIMIT['rmin'] if lo is None else lo
    R = R.copy()
    for _ in range(40):
        lay = Layout(P, R)
        if lay.ok: return R, lay
        bad = np.flatnonzero(lay.slack < -1e-6)
        if not len(bad): return R, lay
        changed = False
        for t in bad:
            for i in (t, t + 1):
                if 0 < i < len(P) - 1 and (idx is None or i in idx) and R[i] > lo + 1e-6:
                    R[i] = max(lo, R[i] * 0.85); changed = True
        if not changed: return R, lay
    return R, Layout(P, R)

# ---- worker state --------------------------------------------------------------------------
_G = _W = _WF = None
_OLD = {}            # worker's cache of the before-move window costs
def _init():
    global _G, _W, _WF
    _G = cost.Ground(); _W = cost.Water(); _WF = cost.Washes(_G)

def window_cost(lay, a, b, e_a, e_b, lam_fn, i0, i1, want=False, anchors=(None, None), modes=(-1, -1), grade_fn=None, cen_fn=None):
    st = cost.stations(_G, _W, lay, a, b, DS, _WF, anchors)
    lam = lam_fn(st['s'])
    r = cost.grade_line(st, e_a, e_b, lam, want, modes, cen=None if cen_fn is None else cen_fn(st['s']))
    tot, prof = (r if want else (r, None))
    c = tot + st['plan'] + cost.curve_cost(lay, max(i0, 1), min(i1, lay.n - 2), grade_fn)
    return (c, st, prof) if want else c

def clear_ok(lay, a, b, pts, pts_s, shift, b_old):
    """No part of the new stretch a..b comes within LIMIT['clear'] of the line more than
    LIMIT['clear_back'] away along it (no loops, no doubling back alongside itself)."""
    if not len(pts): return True
    s = np.arange(a, b, 10.0); x, z, _, _ = lay.at(s)
    from scipy.spatial import cKDTree
    far = (pts_s < a - LIMIT['clear_back']) | (pts_s > b_old + LIMIT['clear_back'])
    if not far.any(): return True
    d, _ = cKDTree(pts[far]).query(np.c_[x, z])
    return bool(d.min() >= LIMIT['clear'])

def apply_move(P, R, mv):
    i0, i1, newP, newR = mv
    P2 = np.vstack([P[:i0], np.reshape(newP, (-1, 2)), P[i1 + 1:]]); R2 = np.r_[R[:i0], newR, R[i1 + 1:]]
    return P2, R2

def ends_ok(P, R, s0, end_pt):
    """The line starts and ends on its frozen tangents: the first curve begins after the start point and
    the last ends before the end point (2026-12-10: Mountain Home's first curve grew to R 200 over 108 deg,
    began 128 m behind the start, and the branch left Myton 40 m off its lead, partway round the curve)."""
    D = cost.defl(P); T = np.abs(R) * np.tan(D / 2)
    st = np.linalg.norm(P[1] - P[0]) - s0                     # start point to the first PI
    en = np.linalg.norm(np.asarray(end_pt) - P[-2])           # last PI to the end point
    return st >= T[1] - 1e-6 and en >= T[-2] - 1e-6

def fit_ends(P, R, s0, end_pt):
    """Shrink the first and last curves until ends_ok (not below rmin)."""
    R = R.copy(); D = cost.defl(P)
    st = np.linalg.norm(P[1] - P[0]) - s0; en = np.linalg.norm(np.asarray(end_pt) - P[-2])
    if D[1] > 1e-6: R[1] = max(LIMIT['rmin'], min(R[1], st / math.tan(D[1] / 2)))
    if D[-2] > 1e-6: R[-2] = max(LIMIT['rmin'], min(R[-2], en / math.tan(D[-2] / 2)))
    return R

# towns the line must pass (UW_TOWNS="x,z;x,z", env so the workers see it): no move takes the line more than
# TOWN_REACH m from one, or further than it is (2026-12-11: with the stray town locks gone the line drifted 150-250 m
# off Roosevelt, Fort Duchesne and Altamont)
TOWNS = [tuple(float(v) for v in t.split(',')) for t in os.environ.get('UW_TOWNS', '').split(';') if t]
TOWN_REACH = 40.0
def town_dist(lay):
    if not TOWNS: return []
    s_ = np.arange(0.0, lay.length, 10.0); x_, z_, _, _ = lay.at(s_)
    return [float(np.min(np.hypot(x_ - tx, z_ - tz))) for tx, tz in TOWNS]

TOWN_STRAIGHT = 600.0   # m: a straight between two frozen curves (a town's) never drops below this, or below what it has

def frozen_after(fr, mv):
    """Frozen flags after move mv. A one-PI move on a frozen PI (its radius, or a slide along its town straight:
    candidates() makes no other) keeps it frozen (2026-12-11: the town curves came from the seed fit at R 60-66 and,
    frozen with their PIs, could never ease; author at S-mh-9415-028219 and S-rv-d80f-028173)."""
    i0, i1, newP, newR = mv; m = len(newR)
    keep = m == 1 and i0 == i1 and bool(fr[i0])
    return np.r_[fr[:i0], np.full(m, keep), fr[i1 + 1:]]

def radius_only(P, mv, fr=None):
    """A move of one frozen PI's radius, or of a frozen PI along its frozen straight (a town's: its partner frozen)."""
    i0, i1, newP, newR = mv
    if not (len(newR) == 1 and i0 == i1): return False
    q = np.reshape(newP, -1)
    if np.allclose(q, P[i0]): return True
    if fr is None or not fr[i0]: return False
    for j in (i0 - 1, i0 + 1):                                # on the line through it and its frozen partner
        if 0 < j < len(P) - 1 and fr[j]:
            u = P[i0] - P[j]; u = u / np.linalg.norm(u); w = q - P[i0]
            if abs(w[0] * u[1] - w[1] * u[0]) < 1e-6 and np.dot(w, u) > 0: return True
    return False

def price_move(args):
    """Cost change of one move: (delta, a, b_old, b_new) or (inf, ...)."""
    (P, R, fr, s0, s1, end_pt, rail_s, rail, lam_s, lam, pts, pts_s, h_s, h_m, joins), mv = args
    i0, i1, newP, newR = mv; m = len(newR)
    P2, R2 = apply_move(P, R, mv)
    fr2 = frozen_after(fr, mv)
    touched = {i for i in range(i0 - 1, i0 + m + 1) if not fr2[i]}   # frozen PIs keep their radius too ...
    if radius_only(P, mv, fr): touched.add(i0)                              # ... unless this move is just that radius
    _D2 = cost.defl(P2); _t = np.zeros(len(R2), bool); _t[list(touched)] = True     # only the curves this move touches:
    R2 = np.where(_t & (_D2 > 1e-6), np.clip(R2, cost.rmin_of(_D2), cost.rmax_of(_D2)), R2); R2[0] = R2[-1] = 0   # the rest stay as fitted
    R2, lay2 = fit_radii(P2, R2, touched)
    if not lay2.ok or ((R2[1:-1] < LIMIT['rmin'] - 1e-6) & (np.abs(lay2.D[1:-1]) > 1e-6)).any(): return (math.inf, mv, R2)
    if not ends_ok(P2, R2, s0, end_pt): return (math.inf, mv, R2)
    lay = Layout(P, R)
    if TOWNS:                                                 # towns stay on the line
        for d2, d1 in zip(town_dist(lay2), town_dist(lay)):
            if d2 > max(TOWN_REACH, d1 + 0.5): return (math.inf, mv, R2)
    for k in range(1, len(fr2) - 2):                          # town straights keep their length
        if fr2[k] and fr2[k + 1] and k < len(lay2.tl) and k < len(lay.tl) and len(P2) == len(P):
            if lay2.tl[k] < min(lay.tl[k], TOWN_STRAIGHT) - 1e-6: return (math.inf, mv, R2)
    ka, kb = i0 - 2, i1 + 2                                   # unchanged PIs bounding the move (old indices)
    kb2 = kb + m - (i1 - i0 + 1)
    if ka < 0 or kb > len(P) - 1: return (math.inf, mv, R2)
    a = lay.EC[ka]; b_old = lay.BC[kb]; b_new = lay2.BC[kb2]
    if abs(a - lay2.EC[ka]) > 0.01: return (math.inf, mv, R2)
    s1n = lay2.length - np.linalg.norm(end_pt - P2[-1])
    # the window on the whole line's own stations (2026-12-10): from a station of the line as it is,
    # to one; inside, the joins the move leaves (Line.joins, apply_one). Sampled at another phase,
    # the window priced a different line from the one the whole line has, and claims were noise.
    og = cost.anchored(s0, s1, joins if len(joins) else None, None, DS)
    wa = float(og[max(0, np.searchsorted(og, a - MARGIN, 'right') - 1)])
    wb_o = float(og[min(len(og) - 1, np.searchsorted(og, b_old + MARGIN))])
    if og[-1] <= b_old: return (math.inf, mv, R2)
    jb = float(og[np.searchsorted(og, b_old)]); shift_ = b_new - b_old
    wb_n = wb_o + shift_
    if wb_n > s1n + 1e-6: return (math.inf, mv, R2)
    j_old = joins[(joins > wa) & (joins < wb_o)]
    j_new = np.r_[joins[(joins > wa) & (joins < a - 1.0)], a, jb + shift_, joins[(joins > jb + 1.0) & (joins < wb_o)] + shift_]
    if wb_o <= wa + 50 or wb_n <= wa + 50: return (math.inf, mv, R2)
    if not clear_ok(lay2, a, b_new, pts, pts_s, b_new - b_old, b_old): return (math.inf, mv, R2)
    e_a = np.interp(wa, rail_s, rail); e_b = np.interp(wb_o, rail_s, rail)
    lam_o = lambda s: np.interp(s, lam_s, lam)
    lam_n = lambda s: np.interp(np.where(s > b_new, s - (b_new - b_old), s), lam_s, lam)
    # helper mode at the window's ends pinned to the whole line's there (2026-12-09: a window starting
    # inside a district paid its entry again, and a trial that dodged it inside the window claimed
    # a gain the whole line never saw)
    md = lambda s: int(h_m[min(len(h_m) - 1, int(np.searchsorted(h_s, s)))])
    modes = (md(wa), md(wb_o))
    gr_o = cost.grade_of(rail_s, rail)                                 # curves priced at the grade the line has there
    gr_n = lambda s: gr_o(np.where(s > b_new, s - (b_new - b_old), s))
    cen_o = lambda s: np.interp(s, rail_s, rail)                       # the current grade line: the DP searches near it first
    cen_n = lambda s: np.interp(np.where(s > b_new, s - (b_new - b_old), np.minimum(s, a) + np.maximum(s - a, 0) * (b_old - a) / max(b_new - a, 1.0)), rail_s, rail)
    # the line before the move is the same for every move with the same stretch: priced once per worker
    key = (len(P), float(P.sum()), float(R.sum()), float(rail.sum()), float(np.sum(lam)), ka, kb, wa, wb_o, modes)   # this round's line, this stretch
    c_old = _OLD.get(key)
    if c_old is None:
        c_old = window_cost(lay, wa, wb_o, e_a, e_b, lam_o, ka + 1, kb - 1, anchors=(j_old, None), modes=modes, grade_fn=gr_o, cen_fn=cen_o)
        if len(_OLD) > 5000: _OLD.clear()
        _OLD[key] = c_old
    c_new = window_cost(lay2, wa, wb_n, e_a, e_b, lam_n, ka + 1, kb2 - 1, anchors=(j_new, None), modes=modes, grade_fn=gr_n, cen_fn=cen_n)
    if not math.isfinite(c_new) or not math.isfinite(c_old): return (math.inf, mv, R2)
    return (c_new - c_old, mv, R2, wa, wb_o, wb_n, a, b_old)

def price_many(chunk): return [price_move(a) for a in chunk]

def pikey(L, k, step):
    """A PI and its neighbours as they stand (to tell whether anything near it has moved)."""
    lo, hi = max(0, k - 2), min(len(L.P), k + 3)
    return (step, L.P[lo:hi].round(2).tobytes(), L.R[lo:hi].round(2).tobytes())

# ---- moves ---------------------------------------------------------------------------------
def candidates(L, step):
    P, R, fr, lay = L.P, L.R, L.frozen, L.lay; n = len(P); out = []
    dirs = [(math.cos(t), math.sin(t)) for t in np.arange(8) * math.pi / 4]
    for k in range(1, n - 1):
        if fr[k]:                                             # frozen: its radius only (town and end curves ease) ...
            if abs(lay.D[k]) > 1e-6:
                for f in (1.25, 1.6, 0.8):
                    Rn = float(np.clip(R[k] * f, cost.rmin_of(lay.D[k]), cost.rmax_of(lay.D[k])))
                    if abs(Rn - R[k]) > 1: out.append((k, (k, k, P[k].copy(), [Rn])))
                # ... or slid out along its town straight (away from its frozen partner) with a wider curve: the
                # straight keeps its length, the curve gets room
                for j in (k - 1, k + 1):
                    if 1 < j < n - 2 and fr[j]:
                        u = P[k] - P[j]; u = u / np.linalg.norm(u)
                        t2 = math.tan(abs(lay.D[k]) / 2)
                        for Rt in (100.0, 150.0, 200.0, 300.0, R[k] * 1.6):   # slid exactly the curve's extra length
                            Rn = float(np.clip(Rt, cost.rmin_of(lay.D[k]), cost.rmax_of(lay.D[k])))
                            d_ = (Rn - R[k]) * t2
                            if d_ > 0.5: out.append((k, (k, k, P[k] + u * d_, [Rn])))
            continue
        if k < 2 or k > n - 3: continue
        for dx, dz in dirs:
            out.append((k, (k, k, P[k] + np.array([dx, dz]) * step, [R[k]])))
        for f in (0.75, 1.33):
            Rn = float(np.clip(R[k] * f, cost.rmin_of(lay.D[k]), cost.rmax_of(lay.D[k])))
            if abs(Rn - R[k]) > 1: out.append((k, (k, k, P[k], [Rn])))
        if not fr[k - 1:k + 2].any():
            out.append((k, (k, k, np.zeros((0, 2)), [])))                        # drop
            d = max(lay.T[k] * 0.6, 40.0)
            uin, uout = lay.u[k - 1], lay.u[k]
            if d < lay.tl[k - 1] + lay.T[k] - 10 and d < lay.tl[k] + lay.T[k] - 10:
                out.append((k, (k, k, np.vstack([P[k] - uin * d, P[k] + uout * d]), [R[k], R[k]])))   # split
            if k + 1 < n - 2 and not fr[k + 1:k + 4].any() and np.sign(lay.D[k]) == np.sign(lay.D[k + 1]) and lay.D[k] != 0:
                M = np.array([lay.u[k - 1], -lay.u[k + 1]]).T
                if abs(np.linalg.det(M)) > 1e-6:
                    t_ = np.linalg.solve(M, P[k + 1] - P[k])[0]
                    X = P[k] + lay.u[k - 1] * t_
                    if 0 < t_ < 3 * np.linalg.norm(P[k + 1] - P[k]) + 200:
                        out.append((k, (k, k + 1, X, [max(R[k], R[k + 1])])))        # merge
        # fold a run of 2-3 curves into one (or none): two turnbacks become one hairpin, a zigzag a
        # straight leg (2026-12-10, author at km 24.25: "the middle zig would just be out straight,
        # making one big hairpin rather than two turnbacks"). One-PI moves can't get there: each
        # step on the way is worse.
        for j in (1, 2):
            if k + j + 2 > n - 1 or fr[k - 1:k + j + 2].any(): continue
            out.append((k, (k, k + j, np.zeros((0, 2)), [])))                          # drop them all
            M = np.array([lay.u[k - 1], -lay.u[k + j]]).T
            if j == 2 and abs(np.linalg.det(M)) > 1e-6:                                 # (j == 1 same hand: merge above)
                t_, t2 = np.linalg.solve(M, P[k + j] - P[k])
                span = np.linalg.norm(P[k + j] - P[k])
                # the corner may also lie ahead of the run's last PI (before the next one): a run that loops, 280 deg
                # one way for a 75 deg turn the other (2026-12-11: River past Theodore; folded, 75 k cheaper)
                if 0 < t_ < 3 * span + 300 and -3 * span - 300 < t2 < np.linalg.norm(P[k + j + 1] - P[k + j]) - 1:
                    out.append((k, (k, k + j, P[k] + lay.u[k - 1] * t_, [float(R[k:k + j + 1].max())])))
        if k + 1 < n - 2 and lay.tl[k] > 120:
            mid = (P[k] + P[k + 1]) / 2; nrm = np.array([-lay.u[k, 1], lay.u[k, 0]])
            for sg in (1, -1):
                out.append((k, (k + 1, k, mid + sg * nrm * step, [150.0])))          # bend the tangent
    return out

# ---- whole-line grade line and mass haul ------------------------------------------------------
def regrade(L, rail_s, rail, lam_s, lam):
    """Grade line for the whole line in one DP, termini pinned; returns the grid, rail, per-station
    volumes, states and ground."""
    lam_fn = lambda s: np.interp(s, lam_s, lam)
    # the full range of heights (~1 s): banded around the current grade line, which runs straight
    # across a moved stretch, the whole line missed the moved stretch's best grade line without
    # touching the band's edge, and a move that saved 40k cost 0.87 M (2026-12-10)
    c, st, prof = window_cost(L.lay, L.s0, L.s1, L.e0, L.e1, lam_fn, 1, 0, want=True,
                              anchors=(L.joins, None) if len(L.joins) else (None, None))
    if prof is None: raise RuntimeError('no grade line for the whole line within the limits')
    vol = {k: prof[k] / st['wt'] * DS for k in ('cut_e', 'cut_r', 'fill', 'wall', 'deep')}
    vol['wside'] = prof['wside']
    regrade.obj = c + cost.curve_cost(L.lay, grade_fn=cost.grade_of(st['s'], prof['rail']))   # the whole line's cost as the moves are priced
    regrade.helper = prof['helper']; regrade.comp = st['comp']      # helper districts the DP placed (0 none, 1 up, 2 down)
    return st['s'], prof['rail'], vol, prof['state'], st['g0']

def update_lam(g, vol, lam_s, lam, eta=0.3):
    """Nudge each block's shadow price toward balance: short of fill material -> dearer fill and
    cheaper cut (up to the borrow price); surplus cut -> the reverse (down to -waste)."""
    blk = ((g - g[0]) // BLOCK).astype(int)
    cut = np.bincount(blk, vol['cut_e'] + vol['cut_r']); fil = np.bincount(blk, vol['fill'])
    imb = (fil - cut) / (fil + cut + 2000.0)
    lam_b = np.interp(g[0] + (np.arange(len(cut)) + 0.5) * BLOCK, lam_s, lam)
    lam_b = np.clip(lam_b + eta * imb, -PRICE['waste'], PRICE['borrow'])
    return g[0] + (np.arange(len(cut)) + 0.5) * BLOCK, lam_b, cut, fil

def total_cost(L, g, e, vol, state, g0, lam_s, lam):
    """Whole-line cost (for reporting): plan, curves, and the grade line priced as the DP does."""
    p = PRICE
    # real money: dig and place, plus each block's fill shortfall from borrow pits and its surplus cut wasted
    blk = ((g - g[0]) // BLOCK).astype(int)
    cb = np.bincount(blk, vol['cut_e'] + vol['cut_r']); fb = np.bincount(blk, vol['fill'])
    ew = np.r_[vol['cut_e'] * p['earth'] + vol['cut_r'] * p['rock'] + vol['fill'] * p['place'] + vol['wall'] * p['wall'] + vol['deep'] * p['rock'] * p['deep_x'],
               p['borrow'] * np.maximum(fb - cb, 0), p['waste'] * np.maximum(cb - fb, 0)]
    h = e - g0
    br = np.where(state == 1, (p['trestle'] + p['trestle_h'] * h + p['trestle_h2'] * h * h) * DS, 0); tu = np.where(state == 2, p['tunnel'] * DS, 0)
    nb = np.sum(np.diff(np.r_[0, state == 1].astype(int)) == 1); nt = np.sum(np.diff(np.r_[0, state == 2].astype(int)) == 1)
    ends = np.flatnonzero(np.diff(np.r_[0, state == 1, 0].astype(int)) != 0)   # trestle ends: abutments by bank height
    ends = np.clip(np.r_[ends[0::2] - 1, ends[1::2]], 0, len(h) - 1)
    ab = float(np.sum(p['abut'] * np.maximum(0, h[ends] - p['abut_h']) ** 2))
    de = np.abs(np.diff(e)); gr = de / np.diff(g)
    # helper districts and the ruling grade, priced as the DP does (compensated grade)
    hm = regrade.helper[1:]; hp = cost.helper_prices(); gc = gr + regrade.comp; dd = np.diff(e)
    exempt = ((hm == 1) & (dd > 0)) | ((hm == 2) & (dd < 0))
    starts = np.flatnonzero(np.diff(np.r_[0, regrade.helper > 0].astype(int)) == 1); n_help = len(starts)
    helper = float(sum(hp[regrade.helper[k] - 1] for k in starts)) + float(np.sum(np.diff(g) * np.where(hm == 1, hp[2], np.where(hm == 2, hp[3], 0))))
    (ru, rd), (pu, pd) = cost.rulings(), cost.rise_dir()          # by the direction climbed (dd > 0: up-chainage)
    rul = np.where(dd > 0, ru, np.where(dd < 0, rd, min(ru, rd)))
    run = (np.sum(np.where(dd > 0, pu, pd) * de) + sum(c * np.sum(np.diff(g) * (gc > t)) for t, c in p['steep'])
           + p['ruling_c'] * np.sum(np.diff(g) * ((gc > rul) & ~exempt))
           + LIMIT['over_c'] * np.sum(np.diff(g) * (gc > LIMIT['gmax'] + 1e-6)))     # past the book limit (soft in the DP)
    curves = cost.curve_cost(L.lay, grade_fn=cost.grade_of(g, e))
    return dict(earth=float(ew.sum()), trestle=float(br.sum() + nb * p['bridge'] + ab), tunnel=float(tu.sum() + nt * p['portals']),
                run=float(run), helpers=helper, curves=curves, track=float(p['track'] * (g[-1] - g[0])), n_bridges=int(nb), n_tunnels=int(nt), n_helper_districts=n_help)

def apply_one(L, rail_s, rail, lam_s, lam, r):
    """Apply one priced move r to the line; rail and mass-haul prices carried along."""
    d, mv, R2, wa, wb_o, wb_n = r[:6]
    i0, i1, newP, newR = mv
    m = len(newR)
    P2, R2c = apply_move(L.P, L.R, mv)
    R2c[i0 - 1:i0 + m + 1] = R2[i0 - 1:i0 + m + 1]; R2 = R2c       # this move's radii only (R2 was priced on the round's line)
    fr2 = frozen_after(L.frozen, mv)
    shift = wb_n - wb_o
    # rail: keep before wa; after the stretch, shift chainage; in between, interpolate (next regrade solves it)
    sel_a = rail_s <= wa; sel_b = rail_s >= wb_o
    mid_s = np.linspace(wa, wb_n, max(3, int((wb_n - wa) / DS)))
    mid_e = np.interp(mid_s, [wa, wb_n], [np.interp(wa, rail_s, rail), np.interp(wb_o, rail_s, rail)])
    rail_s, rail = np.r_[rail_s[sel_a], mid_s[1:-1], rail_s[sel_b] + shift], np.r_[rail[sel_a], mid_e[1:-1], rail[sel_b]]
    lam_s = np.where(lam_s > wb_o, lam_s + shift, lam_s)
    a = r[6]                                                         # stations before a stay, after the stretch they shift with it
    b_old = r[7]
    og = cost.anchored(L.s0, L.s1, L.joins if len(L.joins) else None, None, DS)   # the stations the whole line has now
    jb = float(og[np.searchsorted(og, b_old)]) if og[-1] > b_old else b_old      # the first one past the stretch: on from it, the same ground
    j = np.r_[L.joins[L.joins < a - 1.0], a, jb + shift, L.joins[L.joins > jb + 1.0] + shift]
    return Line(P2, R2, fr2, L.s0, L.end_pt, L.e0, L.e1, np.unique(j.round(3))), rail_s, rail, lam_s, lam, d

def feasible(L, rail_s, rail, lam_s, lam):
    try: regrade(L, rail_s, rail, lam_s, lam); return True
    except RuntimeError: return False

# ---- main ------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--init', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--rail', default='reloc/all-g21.json', help='starting grade line (only to start the DP windows near it)')
    ap.add_argument('--km', type=float, nargs=2, help='only move PIs whose curves lie in this stretch (km from Wellington)')
    ap.add_argument('--steps', default='100,50,25,12')
    ap.add_argument('--rounds', type=int, default=200)
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument('--start-z', type=float, default=1650.0); ap.add_argument('--end-z', type=float, default=1550.3)
    ap.add_argument('--keep', default='85.3-86.3', help='km ranges whose PIs stay put (the S-curve set piece), comma separated')
    ap.add_argument('--ruling', type=float, help='ruling grade (0.03 or 0.04); default cost.py (UW_RULING or 3%%). Steeper only in helper districts')
    # directional ruling grades (2026-12-21): up = trains going up the chainage (increasing km)
    ap.add_argument('--ruling-up', type=float, help='steepest compensated climb for trains going up-chainage (default --ruling)')
    ap.add_argument('--ruling-down', type=float, help='steepest compensated climb for trains going down-chainage (default --ruling)')
    ap.add_argument('--rise-by-tons', action='store_true', help='price each m of rise by the tons climbing it (--tons), not evenly both ways')
    ap.add_argument('--helper-play', type=float, help='player workload per helper district, on top of its working cost (default 0)')
    ap.add_argument('--gmax', type=float, help='steepest grade in a helper district (default 0.04)')
    ap.add_argument('--helpers', choices=('up', 'down', 'both', 'none'), help='directions that may have helper districts (default both)')
    ap.add_argument('--tons', help='traffic, tons a day "up,down" the chainage (default cost.WORK: the main line); prices the helper districts')
    a = ap.parse_args()
    if a.ruling is not None:                                  # env, so the spawned workers' cost.py sees it too
        os.environ['UW_RULING'] = str(a.ruling); PRICE['ruling'] = a.ruling
    if a.ruling_up is not None: os.environ['UW_RULING_UP'] = str(a.ruling_up); PRICE['ruling_up'] = a.ruling_up
    if a.ruling_down is not None: os.environ['UW_RULING_DOWN'] = str(a.ruling_down); PRICE['ruling_down'] = a.ruling_down
    if a.rise_by_tons: os.environ['UW_RISE_DIR'] = '1'; PRICE['rise_by_tons'] = True
    if a.helpers: os.environ['UW_HELPERS'] = a.helpers
    if a.helper_play is not None: os.environ['UW_HELPER_PLAY'] = str(a.helper_play); cost.WORK['helper_play'] = a.helper_play
    if a.gmax is not None: os.environ['UW_GMAX'] = str(a.gmax); LIMIT['gmax'] = a.gmax
    if a.tons:
        os.environ['UW_TONS'] = a.tons; cost.WORK['tons_up'], cost.WORK['tons_down'] = (float(v) for v in a.tons.split(','))
    rg = '%.1f%%' % (PRICE['ruling'] * 100) if len(set(cost.rulings())) == 1 else '%.2f%% up-chainage, %.2f%% down' % tuple(100 * r for r in cost.rulings())
    if PRICE['rise_by_tons']: rg += '; rise %.0f per m climbed up-chainage, %.0f down' % cost.rise_dir()
    if min(cost.helper_prices()[:2]) >= 1e11: print('helper districts: none (--helpers none); ruling grade %s' % rg, flush=True)
    else: print('helper district prices: enter %.0f climbing up, %.0f down; per m %.1f up, %.1f down; ruling grade %s' % (*cost.helper_prices(), rg), flush=True)

    f = json.load(open(a.init)); PI = np.array(f['pi'])
    E0 = np.array([f['x'][0], f['z'][0]]); E1 = np.array([f['x'][-1], f['z'][-1]])
    P, R = PI[:, :2], PI[:, 2].copy(); R[0] = R[-1] = 0
    R[1:-1] = np.clip(R[1:-1], LIMIT['rmin'], cost.rmax_of(cost.defl(P))[1:-1])   # the min-arc floor comes with each curve's next move, priced
    R, lay = fit_radii(P, R, None)
    while not lay.ok:                                         # still short of tangent: drop the flatter PI of the pair
        t = int(np.flatnonzero(lay.slack < -1e-6)[0]); k = t if abs(lay.D[t]) < abs(lay.D[t + 1]) and t > 1 else t + 1
        print(f'  dropping PI {k} (reverse pair without room for {LIMIT["reverse_tangent"]:.0f} m of tangent)')
        P = np.delete(P, k, 0); R = np.delete(R, k); R, lay = fit_radii(P, R, None)
    s0 = float(np.linalg.norm(E0 - P[0]))
    if not ends_ok(P, R, s0, E1):
        R = fit_ends(P, R, s0, E1); R, lay = fit_radii(P, R, None)
        print(f'  first/last curve shrunk to start and end on the frozen tangents: R {R[1]:.0f} / {R[-2]:.0f}', flush=True)
    fr = np.zeros(len(P), bool); fr[[0, 1, -2, -1]] = True          # termini and their tangents (Wellington yard; Myton yard plan)
    for rng in a.keep.split(','):
        if not rng: continue
        k0, k1 = (float(v) * 1000 + s0 for v in rng.split('-'))
        fr |= (lay.EC >= k0) & (lay.BC <= k1)
    # an optimizer line knows which of its PIs are frozen: --keep's km are the seed's, and a line of another length
    # froze the wrong curves (2026-12-11, refining the branches from their own lines)
    if 'frozen' in f and len(f['frozen']) == len(P): fr = np.array(f['frozen'], bool)
    if a.km:
        k0, k1 = (v * 1000 + s0 for v in a.km)
        fr |= ~((lay.EC >= k0) & (lay.BC <= k1))
    # an optimizer line (or broaden.py's copy of one) carries its station joins and its settled
    # mass-haul prices: start from them. From zero (three nudges) the regrade of n3n, same line, came
    # out 1.06 M dearer, more fill and 14 more trestles (2026-12-10).
    L = Line(P, R, fr, s0, E1, a.start_z, a.end_z, f.get('joins', ()))
    gq = json.load(open(a.rail)); rail_s = s0 + np.arange(len(gq['rail'])) * gq['ds']; rail = np.array(gq['rail'])
    lam_s = np.array([s0, L.s1]); lam = np.zeros(2); eta0 = 0.4
    if 'lam' in f and 'km' in f and len(f['lam']) == len(f['km']):
        lam_s = s0 + np.array(f['km']) * 1000.0; lam = np.array(f['lam']); eta0 = 0.05
        print(f'mass-haul prices and {len(L.joins)} station joins from {a.init}', flush=True)
    print(f'{len(P)} PIs, {fr.sum()} frozen, {(L.s1 - s0) / 1e3:.2f} km; {a.workers} workers', flush=True)
    global _G, _W, _WF; _init()
    t0 = time.time()
    steps = [float(v) for v in a.steps.split(',')]; si = 0
    ex = ProcessPoolExecutor(a.workers, initializer=_init)
    best_tot = math.inf; best_rnd = 0; best_line = None; quiet = set()
    if a.rounds == 0:                                 # regrade only (after broaden.py): no moves
        for _ in range(3):
            g, e, vol, state, g0 = regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
            lam_s, lam, cut_b, fil_b = update_lam(g, vol, lam_s, lam, eta0)
        best_line = (L, rail_s, rail, lam_s, lam)
    for rnd in range(a.rounds):
        if rnd == 0:
            for _ in range(3):
                g, e, vol, state, g0 = regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
                lam_s, lam, cut_b, fil_b = update_lam(g, vol, lam_s, lam, eta0)
        else:
            # same prices as the moves were priced with: did the claimed gain come true on the whole line?
            g, e, vol, state, g0 = regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
            print(f'   realized on the whole line: {obj0 - regrade.obj:,.0f} (claimed {-gain:,.0f})', flush=True)
            lam_s, lam, cut_b, fil_b = update_lam(g, vol, lam_s, lam, eta0 / (1 + rnd / 4))   # step shrinks: the prices settle instead of see-sawing
        g, e, vol, state, g0 = regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e; obj0 = regrade.obj
        tc = total_cost(L, g, e, vol, state, g0, lam_s, lam)
        tot_now = sum(v for k, v in tc.items() if not k.startswith("n_"))
        # The whole line's real cost (no shadow prices in it) is the score. Rounds claim gains the
        # whole line doesn't always realize (moves interact), so it wanders; keep the best line,
        # and go to the next step once 8 rounds haven't beaten it by 0.1% (2026-12-09: 150 rounds
        # at 100 m wandering +-3% under a claimed-gain test).
        if tot_now < best_tot * (1 - 1e-3): best_rnd = rnd
        if tot_now < best_tot: best_tot = tot_now; best_line = (L, rail_s, rail, lam_s, lam)
        if rnd - best_rnd >= 8:
            si += 1; best_rnd = rnd
            if si >= len(steps): break
            L, rail_s, rail, lam_s, lam = best_line
            quiet = set()
            print(f'   no gain in 8 rounds: back to the best line ({best_tot:,.0f}), step {steps[si]:.0f} m', flush=True)
            g, e, vol, state, g0 = regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e; obj0 = regrade.obj
            tc = total_cost(L, g, e, vol, state, g0, lam_s, lam)
        print(f'round {rnd}: step {steps[si]:.0f} m, {len(L.P)} PIs, {(L.s1 - L.s0) / 1e3:.2f} km, cost {sum(v for k, v in tc.items() if not k.startswith("n_")):,.0f} '
              + ' '.join(f'{k} {v:,.0f}' for k, v in tc.items()) + f'; cut {sum(cut_b) / 1e3:,.0f}k fill {sum(fil_b) / 1e3:,.0f}k m3 ({time.time() - t0:.0f} s)', flush=True)
        pts_s = np.arange(L.s0, L.s1, 10.0); px, pz, _, _ = L.lay.at(pts_s); pts = np.c_[px, pz]
        ctx = (L.P, L.R, L.frozen, L.s0, L.s1, L.end_pt, rail_s, rail, lam_s, lam, pts, pts_s, g, regrade.helper, L.joins)
        cands = candidates(L, steps[si])
        # don't-look bits: a PI that found nothing last round, with itself and its neighbours where
        # they were, is skipped (most PIs, after the first rounds); a full sweep every 4th round,
        # and before giving up on a step
        partial = bool(quiet) and rnd % 4 != 0
        if partial: cands = [c for c in cands if pikey(L, c[0], steps[si]) not in quiet]
        jobs = [(ctx, mv) for _, mv in cands]
        csz = max(1, len(jobs) // (a.workers * 6))
        res = [r for ch in ex.map(price_many, [jobs[i:i + csz] for i in range(0, len(jobs), csz)]) for r in ch]
        best = {}
        for (k, _), r in zip(cands, res):
            if r[0] < -1.0 and (k not in best or r[0] < best[k][0]): best[k] = r
        quiet = {pikey(L, k, steps[si]) for k in {k for k, _ in cands} if k not in best}
        order = sorted(best.values(), key=lambda r: r[0])
        taken = []
        for r in order:
            # moves whose own stretches are 200 m apart go in the same round (their grade-line
            # margins may overlap; the whole-line regrade settles that). Judged on the 400 m
            # margins, ~200 PIs could improve and ~33 moves were taken a round (2026-12-09).
            ca, cb = r[6], r[7]
            if any(ca < tb + 200 and cb > ta - 200 for ta, tb, _ in taken): continue
            taken.append((ca, cb, r))
        # apply from the far end back, so earlier indices and chainages stay valid. Each move was
        # priced feasible on its own stretch; together they can still leave no grade line for the
        # whole line (round 30 of the global-route run, 2026-12-09). Then apply them one at a time
        # and keep only those that leave it feasible.
        order_far = sorted(taken, key=lambda q: -q[0]); st0 = (L, rail_s, rail, lam_s, lam)
        gain = 0.0; stt = st0
        for _, _, r in order_far:
            *stt, d = apply_one(*stt, r); gain += d
        if not feasible(*stt):
            stt = st0; gain = 0.0; kept = []
            for q in order_far:
                *trial, d = apply_one(*stt, q[2])
                if feasible(*trial): stt = trial; gain += d; kept.append(q)
            print(f'   whole line infeasible with all {len(taken)} moves; kept {len(kept)} one by one', flush=True)
            taken = kept
        L, rail_s, rail, lam_s, lam = stt
        kinds = {}
        for _, _, r in taken:
            i0, i1, newP, newR = r[1]; kk = {0: 'drop', 2: 'split'}.get(len(newR), 'merge' if i1 > i0 else 'bend' if i1 < i0 else 'slide/radius')
            kinds[kk] = kinds.get(kk, 0) + 1
        print(f'   {len(cands)} trial moves, {len(best)} PIs could improve, {len(taken)} moves taken {kinds}, gain {-gain:,.0f}', flush=True)
        if rnd % 10 == 9:                             # checkpoint: a stopped run keeps its best line
            bL, brs, br, bls, bl = best_line
            write(a, bL, *regrade(bL, brs, br, bls, bl), bls, bl, total_cost(bL, *regrade(bL, brs, br, bls, bl), bls, bl), quiet=True)
        if not taken and partial:
            quiet = set(); continue                   # only the skipped PIs are left to try: a full sweep first
        if not taken:
            si += 1; best_rnd = rnd; quiet = set()
            if si >= len(steps): break
    L, rail_s, rail, lam_s, lam = best_line
    g, e, vol, state, g0 = regrade(L, rail_s, rail, lam_s, lam)
    tc = total_cost(L, g, e, vol, state, g0, lam_s, lam)
    write(a, L, g, e, vol, state, g0, lam_s, lam, tc)
    ex.shutdown()

def write(a, L, g, e, vol, state, g0, lam_s, lam, tc, quiet=False):
    x, z, hd, kap = L.lay.at(g)
    from dem import latlon
    la, lo = latlon(x, z)
    out = dict(x=x.round(2).tolist(), z=z.round(2).tolist(), ground=g0.round(2).tolist(), rail=e.round(2).tolist(),
               radius=np.where(kap > 0, 1 / np.maximum(kap, 1e-9), 1e5).round(0).tolist(), state=state.tolist(), helper=regrade.helper.tolist(),
               lat=la.tolist(), lon=lo.tolist(), ds=float(np.mean(np.diff(g))), km=((g - L.s0) / 1e3).round(4).tolist(),
               cut_e=vol['cut_e'].round(1).tolist(), cut_r=vol['cut_r'].round(1).tolist(), fill=vol['fill'].round(1).tolist(),
               wall=vol['wall'].round(1).tolist(), wside=np.asarray(vol['wside']).astype(int).tolist(),
               lam=np.interp(g, lam_s, lam).round(3).tolist(), joins=L.joins.round(3).tolist(),
               pi=np.c_[L.P, L.R].round(2).tolist(), frozen=L.frozen.tolist(), cost=tc, price=PRICE, limit=LIMIT, template=cost.TEMPLATE,
               params=vars(a))
    json.dump(out, open(a.out + '.json', 'w'))
    if quiet: return
    h = e - g0; gr = np.abs(np.diff(e)) / np.diff(g)
    Dg = np.degrees(np.abs(L.lay.D[1:-1])); Rc = L.R[1:-1][Dg > 0.5]
    tl = L.lay.tl[1:-1]
    print(f'{a.out}.json: {(g[-1] - g[0]) / 1e3:.2f} km, {len(Rc)} curves (radius median {np.median(Rc):.0f}, p10 {np.percentile(Rc, 10):.0f}, p90 {np.percentile(Rc, 90):.0f} m), '
          f'{Dg.sum():.0f} deg, tangent {np.sum(np.maximum(L.lay.tl, 0)) / (g[-1] - g[0]) * 100:.0f}% of length; max grade {gr.max() * 100:.2f}%, '
          f'cut {np.sum(vol["cut_e"] + vol["cut_r"]) / 1e3:,.0f}k m3 ({np.sum(vol["cut_r"]) / 1e3:,.0f}k rock), fill {np.sum(vol["fill"]) / 1e3:,.0f}k m3, walls {np.sum(vol["wall"]) / 1e3:,.1f}k m3 on {np.sum(np.asarray(vol["wside"]) > 0) * DS / 1e3:.1f} km, '
          f'max cut {-h[state == 0].min():.1f} m, max fill {h[state == 0].max():.1f} m; {tc["n_bridges"]} trestles / {np.sum(state == 1) * DS / 1e3:.1f} km, '
          f'{tc["n_tunnels"]} tunnels / {np.sum(state == 2) * DS / 1e3:.2f} km; on floodplain {floodplain_km(x, z):.1f} km; '
          f'over 3%: {np.sum(gr > 0.0301) * DS / 1e3:.1f} km')
    hm = regrade.helper; km = (g - L.s0) / 1e3; edge = np.flatnonzero(np.diff(np.r_[0, hm, 0]) != 0)
    for i0, i1 in zip(edge[::2], edge[1::2]):
        print(f'   helper district km {km[i0]:.1f}-{km[i1 - 1]:.1f}, climbing {"up" if hm[i0] == 1 else "down"}-chainage, '
              f'rise {abs(e[i1 - 1] - e[i0]):.0f} m, steepest {gr[i0:i1 - 1].max() * 100 if i1 - 1 > i0 else 0:.2f}%')

def floodplain_km(x, z):
    hand, A, dch = _WF.flood(x, z); p = PRICE
    return float(np.sum((hand <= cost.flood_height(A)) & (A >= p['stream_area']) & (dch <= 400)) * DS / 1e3)

if __name__ == '__main__':
    main()
