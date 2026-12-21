"""Broaden tight curves where it's cheap, after the optimizer (author, 2026-12-10: "for any curve,
can we make this bigger easily? cool do it").

The first version widened every curve under --below toward --target blindly and let the regrade pay:
on a line that hugs a canyon wall, a curve pushed inward went out over a re-entrant, and 6 m of push
cost +11% (n3q, mostly trestles in Gate Canyon). Now every widening is priced like an optimizer
move (optimize.price_move: the window, its grade line, structures and curve cost) and a curve takes
the largest radius whose price is at most --budget. Each curve tries a few radii toward its goal, and
three ways of placing the wider curve: same PI (the middle moves inward by the growth of the external
distance), PI moved outward along the bisector so the middle stays, and halfway between. The
optimizer itself already tries radius x1.33 and keeps it only when it pays, so on a converged line
nearly every widening costs something; --budget is what a wider curve is worth (default 3k each).

Goals as before: curves under --below aim for --target; every curve gets at least --min-arc of arc
(radius up to LIMIT rmax); no tangent between curves is shortened below --min-tangent (or below its
length if already shorter); the inward push of the middle is at most --shift. Sweeps until no curve
takes a wider radius (moves in a sweep are 200 m apart, as in the optimizer); writes a finished
optimizer line (regraded, structures chosen):
  python broaden.py reloc/n3p.json reloc/n3r [--budget 3000] [--workers 10]
"""
import argparse, json, math, os, sys
import numpy as np
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor

ap = argparse.ArgumentParser()
ap.add_argument('inp'); ap.add_argument('out', help='output stem (writes OUT.json)')
ap.add_argument('--below', type=float, default=100.0, help='widen curves tighter than this (m)')
ap.add_argument('--target', type=float, default=150.0, help='widen toward this radius (m)')
ap.add_argument('--shift', type=float, default=6.0, help='most the middle of a curve may move inward (m)')
ap.add_argument('--min-arc', type=float, default=60.0, help='every curve gets at least this much arc, radius up to LIMIT rmax (a 3 deg bend on 9 m of arc read as a kink)')
ap.add_argument('--min-tangent', type=float, default=20.0, help='never shorten a tangent between curves below this (or below its length if already shorter)')
ap.add_argument('--budget', type=float, default=3000.0, help='most a curve\'s widening may cost (cost units)')
ap.add_argument('--sweeps', type=int, default=6)
ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 2))
a = ap.parse_args()

f = json.load(open(a.inp))
prm = f.get('params', {})                         # the optimizer run's settings, for the spawned workers too
if prm.get('ruling') is not None: os.environ['UW_RULING'] = str(prm['ruling'])
if prm.get('helpers'): os.environ['UW_HELPERS'] = prm['helpers']
for k_, e_ in (('ruling_up', 'UW_RULING_UP'), ('ruling_down', 'UW_RULING_DOWN')):     # directional ruling grades
    if prm.get(k_) is not None: os.environ[e_] = str(prm[k_])
if prm.get('rise_by_tons'): os.environ['UW_RISE_DIR'] = '1'
if prm.get('helper_play') is not None: os.environ['UW_HELPER_PLAY'] = str(prm['helper_play'])
if prm.get('gmax') is not None: os.environ['UW_GMAX'] = str(prm['gmax'])
if prm.get('tons'): os.environ['UW_TONS'] = prm['tons']
import cost, optimize as O
from cost import Layout, LIMIT, PRICE
if prm.get('ruling') is not None: PRICE['ruling'] = prm['ruling']
if prm.get('gmax') is not None: LIMIT['gmax'] = prm['gmax']

def ext(r, d): return r * (1 / math.cos(min(d, math.radians(179)) / 2) - 1)

def main():
    PI = np.array(f['pi'], float); P, R = PI[:, :2], PI[:, 2].copy()
    lay = Layout(P, R); assert lay.ok, 'input layout not valid'
    E0 = np.array([f['x'][0], f['z'][0]]); E1 = np.array([f['x'][-1], f['z'][-1]])
    s0 = float(np.linalg.norm(E0 - P[0]))
    fr = np.array(f['frozen'], bool) if 'frozen' in f else np.zeros(len(P), bool)
    fr[[0, 1, -2, -1]] = True
    L = O.Line(P, R, fr, s0, E1, f['rail'][0], f['rail'][-1], f.get('joins', ()))
    rail_s = s0 + np.array(f['km']) * 1000.0; rail = np.array(f['rail'])
    lam_s, lam = rail_s.copy(), np.array(f['lam'])
    O._init()
    g, e, vol, state, g0 = O.regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
    tc = O.total_cost(L, g, e, vol, state, g0, lam_s, lam); tot0 = sum(v for k, v in tc.items() if not k.startswith('n_'))
    print(f'{a.inp}: {len(P)} PIs, cost {tot0:,.0f}', flush=True)

    R0 = R.copy(); D = np.abs(lay.D); TL0 = lay.BC[1:] - lay.EC[:-1]
    goal = np.array([max(a.target if R[k] < a.below else R[k], min(float(cost.rmax_of(D[k])), a.min_arc / max(D[k], 1e-6))) for k in range(len(P))])
    todo = {k for k in range(2, len(P) - 2) if not fr[k] and D[k] > math.radians(0.5) and goal[k] > R[k] + 0.5}
    print(f'{len(todo)} curves tight or short of arc', flush=True)
    ex = ProcessPoolExecutor(a.workers, initializer=O._init)
    spent = 0.0; widened = {}
    for sweep in range(a.sweeps):
        lay = L.lay; P, R = L.P, L.R
        pts_s = np.arange(L.s0, L.s1, 10.0); px, pz, _, _ = lay.at(pts_s)
        ctx = (P, R, L.frozen, L.s0, L.s1, L.end_pt, rail_s, rail, lam_s, lam, np.c_[px, pz], pts_s, g, O.regrade.helper, L.joins)
        cands = []
        for k in sorted(todo):
            cap = goal[k]
            # radii toward the goal, the inward push of the middle (same PI) held to --shift
            rs = sorted({round(R[k] + (cap - R[k]) * t, 1) for t in (0.25, 0.5, 0.75, 1.0)})
            w = lay.u[k - 1] - lay.u[k]; w = w / max(np.linalg.norm(w), 1e-9)   # outward along the bisector
            for r in rs:
                if r <= R[k] + 0.5: continue
                grow = ext(r, D[k]) - ext(R[k], D[k])
                for frac in (0.0, 0.5, 1.0):
                    if frac == 0.0 and ext(r, D[k]) - ext(R0[k], D[k]) > a.shift: continue
                    cands.append((k, r, (k, k, P[k] + w * grow * frac, [r])))
        jobs = [(ctx, mv) for _, _, mv in cands]
        csz = max(1, len(jobs) // (a.workers * 6))
        res = [x for ch in ex.map(O.price_many, [jobs[i:i + csz] for i in range(0, len(jobs), csz)]) for x in ch] if jobs else []
        best = {}
        for (k, r, mv), x in zip(cands, res):
            if not math.isfinite(x[0]) or x[0] > a.budget: continue
            R2 = x[2]
            if abs(R2[k] - r) > 0.5 or np.any(np.abs(R2[[k - 1, k + 1]] - R[[k - 1, k + 1]]) > 0.5): continue   # fit_radii shrank a neighbour
            L2 = Layout(O.apply_move(P, R, mv)[0], R2)
            tl = L2.BC[1:] - L2.EC[:-1]
            if np.any(tl[k - 1:k + 1] < np.minimum(TL0[k - 1:k + 1], a.min_tangent) - 0.5): continue
            if k not in best or r > best[k][1] + 0.5 or (abs(r - best[k][1]) <= 0.5 and x[0] < best[k][0][0]): best[k] = (x, r)
        if not best: print(f'sweep {sweep}: {len(cands)} trials, nothing within budget', flush=True); break
        taken = []
        for k, (x, r) in sorted(best.items(), key=lambda q: q[1][0][0]):
            if any(x[6] < tb + 200 and x[7] > ta - 200 for ta, tb, _, _ in taken): continue
            taken.append((x[6], x[7], k, x))
        st0 = (L, rail_s, rail, lam_s, lam); stt = st0; claim = 0.0
        for _, _, k, x in sorted(taken, key=lambda q: -q[0]):
            *trial, d = O.apply_one(*stt, x)
            if O.feasible(*trial): stt = trial; claim += d; widened[k] = (R0[k], x[2][k])
        L, rail_s, rail, lam_s, lam = stt
        g, e, vol, state, g0 = O.regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
        lam_s, lam, _, _ = O.update_lam(g, vol, lam_s, lam, 0.05)
        tc = O.total_cost(L, g, e, vol, state, g0, lam_s, lam); tot = sum(v for k, v in tc.items() if not k.startswith('n_'))
        # curves at their goal (or that found nothing in budget at any radius) are done
        todo = {k for k in todo if k in best and L.R[k] < goal[k] - 0.5}
        print(f'sweep {sweep}: {len(cands)} trials, {len(best)} curves could widen within budget, {len(taken)} taken, '
              f'claimed {claim:,.0f}; whole line {tot:,.0f} ({tot - tot0:+,.0f})', flush=True)
        if not todo: break
    ex.shutdown()
    g, e, vol, state, g0 = O.regrade(L, rail_s, rail, lam_s, lam)
    tc = O.total_cost(L, g, e, vol, state, g0, lam_s, lam); tot = sum(v for k, v in tc.items() if not k.startswith('n_'))
    Dn = np.abs(L.lay.D)
    ch = sorted(widened)
    print(f'{len(ch)} curves widened, median {np.median(R0[ch]):.0f} -> {np.median(L.R[ch]):.0f} m; cost {tot0:,.0f} -> {tot:,.0f} ({(tot / tot0 - 1) * 100:+.1f}%)' if ch else 'none widened')
    for lim in (61, 73, 80, 100):
        c = lambda RR: int(np.sum((RR[1:-1] <= lim) & (Dn[1:-1] > math.radians(0.5))))
        print(f'  curves <= {lim} m: {c(R0)} -> {c(L.R)}')
    O.write(SimpleNamespace(**{**prm, 'out': a.out, 'broaden': vars(a)}), L, g, e, vol, state, g0, lam_s, lam, tc)

if __name__ == '__main__':
    main()
