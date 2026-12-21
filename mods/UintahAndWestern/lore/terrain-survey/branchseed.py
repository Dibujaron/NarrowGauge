"""Seed a branch line for optimize.py with the main line's tools: route.py town to town, fit.py,
then the start tangent fixed (2026-12-10).

A segment starts on a given tangent (the Myton track plan's end, or the segment before it) and runs
through its towns to its end; each leg is one route.py search at the segment's ruling grade, and the
legs are joined at the towns. Segments split where the ruling grade changes (the Vernal Subdivision:
3% to Vernal, 4% above; the Mountain Home Branch: 3% to Mountain Home, 4% to Moon Lake).

Run with the branch caches (see branches/RUN.md): UW_GROUND_CACHE, UW_TILES, UW_DRAIN_BOX, UW_CREEKS.

usage: python branchseed.py KEY --start x,z,heading_deg,rail --via "x,z;x,z;..." --ruling 0.03 [--then x,z] [--cell 50 --hs 0.25]
Writes branches/KEY-route.json (x, z, rail, ground, ds: the joined legs) and branches/KEY-seed.json (pi, x, z).
Then: python optimize.py --init branches/KEY-seed.json --rail branches/KEY-route.json --out branches/KEY
      --ruling R --helpers none --keep '' --start-z <start rail> --end-z <end rail>
"""
import argparse, json, math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

ap = argparse.ArgumentParser()
ap.add_argument('key'); ap.add_argument('--start', required=True); ap.add_argument('--via', required=True)
ap.add_argument('--ruling', type=float, default=0.03); ap.add_argument('--cell', type=float, default=50.0)
ap.add_argument('--ruling-up', type=float, help='route.py: grade limit climbing up-chainage (default --ruling)')
ap.add_argument('--ruling-down', type=float, help='route.py: grade limit climbing down-chainage (default --ruling)')
ap.add_argument('--rise-by-tons', action='store_true', help='route.py: price each m of rise by the tons climbing it')
ap.add_argument('--tons', help='route.py: traffic, tons a day "up,down" the chainage')
ap.add_argument('--hs', type=float, default=0.25); ap.add_argument('--lead', type=float, default=150.0, help='m of fixed tangent from the start')
ap.add_argument('--skip-route', action='store_true', help='legs already routed')
ap.add_argument('--dry', action='store_true', help='print the town tangents and stop')
ap.add_argument('--town', type=float, default=600.0, help='length of the level tangent through each town the line goes on from (m)')
ap.add_argument('--headings-from', help='a line of this segment located without town tangents (pass 1): each town tangent takes its heading from where it passes the town (default: the bisector of the way in and the way on)')
ap.add_argument('--then', help='x,z the line goes on to after the last town (the next segment): the last town is passed through, not turned at')
a = ap.parse_args()
import cost
G = cost.Ground()
B = os.path.join(HERE, 'branches'); os.makedirs(B, exist_ok=True)
sx, sz, sh, se = (float(v) for v in a.start.split(','))
pts = [(sx, sz, se)]
for v in a.via.split(';'):
    x, z = (float(u) for u in v.split(',')[:2])
    e = float(v.split(',')[2]) if len(v.split(',')) > 2 else float(G(np.array([x]), np.array([z]))[0])
    pts.append((x, z, e))
d = np.array([math.cos(math.radians(sh)), math.sin(math.radians(sh))])
lead = np.array([sx, sz]) + a.lead * d                    # the route starts at the end of the fixed lead
# towns (2026-12-10): legs routed one by one each arrived at its town however it liked and the next
# left however it liked, so the line ran into a town and back out (spurs and hooks at Altamont,
# Upalco, Roosevelt, Vernal, Mountain Home; the optimizer cut the spurs and missed the towns by ~1 km).
# A heading at the town alone didn't help: the search turns 90 deg in one 50 m step. Now each town the
# line goes on from is a level tangent of --town m through its point (the station's straight), on the
# through-heading (the bisector of the way in and the way on, or with --headings-from the heading of a
# line located without towns where it passes nearest: the bisector made the route loop round Altamont
# and Mountain Home to come in from the side it named; turned up to 30 deg to where the ground is
# flattest along it). A leg ends at the near end, arriving within 45 deg of the heading; the next
# leg leaves from the far end on it. The first leg leaves on the lead's heading. The tangents go to
# optimize.py as --keep ranges (seed 'keep').
nxt = [p_[:2] for p_ in pts[2:]] + ([tuple(float(v) for v in a.then.split(','))] if a.then else [None])
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)
def town_heading(T, e, b, turn=30):
    best = None
    for dh in [v for v in (0, -15, 15, -30, 30) if abs(v) <= turn]:
        h = math.radians(b + dh); u = np.array([math.cos(h), math.sin(h)])
        q = np.linspace(-a.town / 2, a.town / 2, 25); gq = G(T[0] + q * u[0], T[1] + q * u[1])
        sc = float(np.nanmax(np.abs(gq - e))) + 0.05 * abs(dh)
        if best is None or sc < best[0]: best = (sc, b + dh, u)
    return best[1], best[2]
X, Z, Rl = [], [], []; towns = []; prev_tan = None
h_in = sh; x0, z0, e0 = lead[0], lead[1], se
for k in range(1, len(pts)):
    x1, z1, e1 = pts[k]; T = np.array([x1, z1])
    tan = None
    if nxt[k - 1] is not None:
        b = unit(T - [pts[k - 1][0], pts[k - 1][1]] if k > 1 else T - lead) + unit(np.array(nxt[k - 1]) - T)
        if a.headings_from:                             # how the ground lets a line by: the unconstrained line's way in and on where it passes nearest
            hf = json.load(open(a.headings_from)); hx, hz = np.array(hf['x']), np.array(hf['z'])
            j = int(np.argmin(np.hypot(hx - T[0], hz - T[1]))); n_ = len(hx)
            w_in = np.array([hx[max(0, j - 12)] - hx[max(0, j - 24)], hz[max(0, j - 12)] - hz[max(0, j - 24)]])
            w_on = (np.array([hx[min(n_ - 1, j + 24)] - hx[min(n_ - 1, j + 12)], hz[min(n_ - 1, j + 24)] - hz[min(n_ - 1, j + 12)]])
                    if j + 24 < n_ else np.array(nxt[k - 1]) - T)   # past its end (it ended here): towards the next segment
            # a segment's last town: the way in (the next segment does the turning; the bisector of "in
            # from the east" and "on to Moon Lake" faced the tangent so the line hooked into it)
            b = unit(w_in) + (unit(w_on) if k < len(pts) - 1 else 0)
        hd, u = town_heading(T, e1, math.degrees(math.atan2(b[1], b[0])), 0 if a.headings_from else 30)
        last = k == len(pts) - 1                        # the segment's end town (--then): the tangent ends at the town
        p_in = T - u * a.town / 2
        p_out = T + u * a.town / 2 if not last else T      # the segment ends mid-tangent; the next one starts on it
        tan = (p_in, p_out, hd); towns.append((p_in, p_out))
        print(f'town {k} at {x1:.0f},{z1:.0f}: tangent heading {hd:.0f} deg', flush=True)
    gx, gz = (tan[0] if tan else T)
    out = os.path.join(B, f'{a.key}-leg{k}')
    if a.dry: x0, z0, e0 = (tan[1][0], tan[1][1], e1) if tan else (x1, z1, e1); continue
    if not a.skip_route:
        cmd = [sys.executable, '-u', os.path.join(HERE, 'route.py'), '--out', out, '--cell', str(a.cell), '--hs', str(a.hs), '--ruling', str(a.ruling),
               f'--start={x0:.1f},{z0:.1f},{e0:.1f}', f'--end={gx:.1f},{gz:.1f},{e1:.1f}', f'--start-heading={h_in:.1f}']
        for k_, v_ in (('ruling-up', a.ruling_up), ('ruling-down', a.ruling_down), ('tons', a.tons)):
            if v_ is not None: cmd.append(f'--{k_}={v_}')
        if a.rise_by_tons: cmd.append('--rise-by-tons')
        if tan: cmd += [f'--end-heading={tan[2]:.1f}', f'--tangent={tan[0][0]:.1f},{tan[0][1]:.1f},{tan[1][0]:.1f},{tan[1][1]:.1f}']
        if prev_tan: cmd.append(f'--tangent={prev_tan[0][0]:.1f},{prev_tan[0][1]:.1f},{prev_tan[1][0]:.1f},{prev_tan[1][1]:.1f}')
        print(' '.join(cmd[2:]), flush=True)
        subprocess.run(cmd, check=True, cwd=HERE)
    r = json.load(open(out + '.json'))
    s_ = 0 if k == 1 else 1
    X += r['x'][s_:]; Z += r['z'][s_:]; Rl += r['rail'][s_:]
    if tan:                                             # the town tangent, level
        n_ = max(2, int(np.linalg.norm(tan[1] - tan[0]) / 25) + 1); q = np.linspace(0, 1, n_)[1:]
        X += (tan[0][0] + q * (tan[1][0] - tan[0][0])).tolist(); Z += (tan[0][1] + q * (tan[1][1] - tan[0][1])).tolist(); Rl += [e1] * len(q)
        x0, z0, e0 = tan[1][0], tan[1][1], e1; h_in = tan[2]; prev_tan = tan
    else:
        x0, z0, e0 = x1, z1, e1; h_in = r.get('heading_end', h_in); prev_tan = None
if a.dry: sys.exit()
X = np.r_[sx, X]; Z = np.r_[sz, Z]; Rl = np.r_[se, Rl]
L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]; q = np.r_[np.arange(0, L[-1], 25.0), L[-1]]
xq, zq = np.interp(q, L, X), np.interp(q, L, Z)
route = dict(x=xq.round(1).tolist(), z=zq.round(1).tolist(), rail=np.interp(q, L, Rl).round(2).tolist(),
             ground=G(xq, zq).round(2).tolist(), ds=25.0, params=vars(a))
rp = os.path.join(B, f'{a.key}-route.json'); json.dump(route, open(rp, 'w'))
print(f'{rp}: {L[-1] / 1e3:.1f} km through {len(pts) - 2} towns', flush=True)
FIT = '--tol 25 --rmin 60 --rmax 300 --min-tangent 0 --wiggle 0 --vdev 0 --widen 0 --drop 0'.split()
fp = os.path.join(B, f'{a.key}-rfit')
subprocess.run([sys.executable, '-u', os.path.join(HERE, 'fit.py'), rp, '--out', fp] + FIT, check=True, cwd=HERE)
F = json.load(open(fp + '.json')); P = np.array(F['pi'], float)
# head: a PI behind the start on its heading, and one at the end of the lead (fixed, radius 200); the
# fitted route's PIs within 300 m of the lead dropped so the first free curve has room
head = np.array([[sx - 200 * d[0], sz - 200 * d[1], 0.0], [lead[0], lead[1], 200.0]])
keep = np.linalg.norm(P[:, :2] - lead, axis=1) > 300
mid = P[1:-1][keep[1:-1]]
pi = np.vstack([head, mid, P[-1:]])
from cost import Layout
_lay = Layout(pi[:, :2], pi[:, 2]); _s = np.arange(0, _lay.length, 5.0); _x, _z, _, _ = _lay.at(_s)
_s0 = float(np.linalg.norm(np.array([sx, sz]) - pi[0, :2]))
def _km(p_): return (_s[int(np.argmin(np.hypot(_x - p_[0], _z - p_[1])))] - _s0) / 1000
keep = ','.join(f'{_km(p_in) - 0.05:.3f}-{_km(p_out) + 0.05:.3f}' for p_in, p_out in towns)
seed = dict(keep=keep, pi=pi.round(2).tolist(), x=[sx, float(X[-1])], z=[sz, float(Z[-1])], start_z=se, end_z=float(Rl[-1]), params=vars(a))
sp = os.path.join(B, f'{a.key}-seed.json'); json.dump(seed, open(sp, 'w'))
print(f'{sp}: {len(pi)} PIs; optimize with --start-z {se:.1f} --end-z {Rl[-1]:.1f}')
