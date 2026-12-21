"""Manual tweaks to an optimizer line, priced as optimizer moves (author, 2026-12-10: "Solving it by
manual tweak is acceptable at this point"). Each tweak is priced on its own (optimize.price_move,
the same window pricing the optimizer uses), then all are applied, the whole line regraded (grade
line, structures, mass haul) and written as a finished optimizer line. Tweaks are kept: the
optimizer's own run is not repeated, so the line stays as hand-tuned.

Tweaks (JSON list, by PI index in IN.json; list them with --list KM0 KM1):
  {"pi": k, "R": r}                      set curve k's radius
  {"merge": [k, k2], "R": r}             curves k..k2 become one, PI where their outer tangents meet
  {"bend": k, "off": d, "R": r}          bend the tangent after curve k: a new PI at its middle, d m to the
                                          left (+) or right (-) of the direction of travel
  {"move": k, "dx": dx, "dz": dz}        move PI k
  {"shift": [k, k2], "d": d}             move PIs k..k2 sideways d m (+ left of the tangent after k)
  {"drop": [k, k2]}                      remove curves k..k2

usage: python tweak.py IN.json OUT --tweaks '[{"pi": 270, "R": 200}]' [--price-only]
       python tweak.py IN.json --list 121 123
"""
import argparse, json, math, os, sys
import numpy as np
from types import SimpleNamespace

ap = argparse.ArgumentParser()
ap.add_argument('inp'); ap.add_argument('out', nargs='?')
ap.add_argument('--tweaks', default='[]'); ap.add_argument('--price-only', action='store_true')
ap.add_argument('--list', type=float, nargs=2)
a = ap.parse_args()
f = json.load(open(a.inp)); prm = f.get('params', {})
if prm.get('ruling') is not None: os.environ['UW_RULING'] = str(prm['ruling'])
if prm.get('helpers'): os.environ['UW_HELPERS'] = prm['helpers']
if prm.get('tons'): os.environ['UW_TONS'] = prm['tons']
for k_, e_ in (('ruling_up', 'UW_RULING_UP'), ('ruling_down', 'UW_RULING_DOWN')):     # directional ruling grades
    if prm.get(k_) is not None: os.environ[e_] = str(prm[k_])
if prm.get('rise_by_tons'): os.environ['UW_RISE_DIR'] = '1'
import cost, optimize as O
from cost import Layout, PRICE
if prm.get('ruling') is not None: PRICE['ruling'] = prm['ruling']

PI = np.array(f['pi'], float); P, R = PI[:, :2], PI[:, 2].copy(); lay = Layout(P, R)
E0 = np.array([f['x'][0], f['z'][0]]); s0 = float(np.linalg.norm(E0 - P[0]))
if a.list:
    bc, ec = (lay.BC - s0) / 1000, (lay.EC - s0) / 1000
    for k in np.flatnonzero((ec > a.list[0]) & (bc < a.list[1])):
        print(f'PI {k}: km {bc[k]:.3f}-{ec[k]:.3f} R {R[k]:.0f} turn {math.degrees(lay.D[k]):+.1f} deg, arc {R[k] * abs(lay.D[k]):.0f} m'
              + (f', tangent after {lay.BC[k + 1] - lay.EC[k]:.0f} m' if k + 1 < len(P) else ''))
    sys.exit()

def move_of(t, P, R, lay):
    if 'pi' in t: return (t['pi'], t['pi'], P[t['pi']], [t['R']])
    if 'move' in t: k = t['move']; return (k, k, P[k] + [t.get('dx', 0), t.get('dz', 0)], [R[k]])
    if 'merge' in t:
        k, k2 = t['merge']; M = np.array([lay.u[k - 1], -lay.u[k2]]).T
        t_ = np.linalg.solve(M, P[k2] - P[k])[0]; return (k, k2, P[k] + lay.u[k - 1] * t_, [t['R']])
    if 'bend' in t:
        k = t['bend']; mid = (P[k] + P[k + 1]) / 2; nrm = np.array([-lay.u[k, 1], lay.u[k, 0]])
        return (k + 1, k, mid + nrm * t['off'], [t.get('R', 150.0)])
    if 'shift' in t:                                  # PIs k..k2 sideways by d (+ left of the tangent k -> k + 1)
        k, k2 = t['shift']; nrm = np.array([-lay.u[k, 1], lay.u[k, 0]])
        return (k, k2, P[k:k2 + 1] + nrm * t['d'], list(R[k:k2 + 1]))
    if 'drop' in t: k, k2 = t['drop']; return (k, k2, np.zeros((0, 2)), [])
    raise ValueError(t)

def main():
    tw = json.loads(a.tweaks)
    E1 = np.array([f['x'][-1], f['z'][-1]])
    fr = np.array(f['frozen'], bool) if 'frozen' in f else np.zeros(len(P), bool); fr[[0, 1, -2, -1]] = True
    L = O.Line(P, R, fr, s0, E1, f['rail'][0], f['rail'][-1], f.get('joins', ()))
    rail_s = s0 + np.array(f['km']) * 1000.0; rail = np.array(f['rail']); lam_s, lam = rail_s.copy(), np.array(f['lam'])
    O._init()
    g, e, vol, state, g0 = O.regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
    tot0 = sum(v for k, v in O.total_cost(L, g, e, vol, state, g0, lam_s, lam).items() if not k.startswith('n_'))
    print(f'{a.inp}: cost {tot0:,.0f}')
    pts_s = np.arange(L.s0, L.s1, 10.0); px, pz, _, _ = L.lay.at(pts_s)
    ctx = (L.P, L.R, L.frozen, L.s0, L.s1, L.end_pt, rail_s, rail, lam_s, lam, np.c_[px, pz], pts_s, g, O.regrade.helper, L.joins)
    res = []
    for t in tw:
        mv = move_of(t, L.P, L.R, L.lay); r = O.price_move((ctx, mv)); res.append(r)
        print(f'  {json.dumps(t)}: {"not buildable (radii, tangents or clearance)" if not math.isfinite(r[0]) else f"{r[0]:+,.0f}"}'
              + (f' (radii there now {np.round(r[2][mv[0] - 1:mv[0] + len(mv[3]) + 1]).tolist()})' if math.isfinite(r[0]) else ''))
    if a.price_only or not a.out: return
    stt = (L, rail_s, rail, lam_s, lam)
    for r in sorted([r for r in res if math.isfinite(r[0])], key=lambda r: -r[6]):       # from the far end back: indices stay valid
        *trial, _ = O.apply_one(*stt, r)
        if O.feasible(*trial): stt = trial
        else: print('  infeasible with the others, skipped:', r[1][:2])
    L, rail_s, rail, lam_s, lam = stt
    for _ in range(3):
        g, e, vol, state, g0 = O.regrade(L, rail_s, rail, lam_s, lam); rail_s, rail = g, e
        lam_s, lam, _, _ = O.update_lam(g, vol, lam_s, lam, 0.05)
    g, e, vol, state, g0 = O.regrade(L, rail_s, rail, lam_s, lam)
    tc = O.total_cost(L, g, e, vol, state, g0, lam_s, lam); tot = sum(v for k, v in tc.items() if not k.startswith('n_'))
    print(f'whole line {tot0:,.0f} -> {tot:,.0f} ({tot - tot0:+,.0f})')
    O.write(SimpleNamespace(**{**prm, 'out': a.out, 'tweaks': tw, 'from': a.inp}), L, g, e, vol, state, g0, lam_s, lam, tc)

if __name__ == '__main__':
    main()
