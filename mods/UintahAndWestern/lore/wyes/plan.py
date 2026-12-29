"""Wyes on a line the site doesn't own: the branches' turning facilities (punchlist 48; author, 2026-12-16: "a turning
facility on each branch at the point where the passenger trains are gonna turn. I prefer wyes but turntables are ok").

usage (from the mod folder): python lore/wyes/plan.py SITE [--show]
Writes lore/wyes/<site>.json (tracks for tools/yard_to_map.py --site <site>) and prints the fit.

A wye here: two switches on existing straight-line nodes of the line, P1 and P2 (P2 further along), both legs on one side.
Leg 1 leaves P1 forward and curves 90 deg off the line, then runs straight on through the apex into the tail. Leg 2 leaves
P2 backward and curves (90 - frog) deg toward leg 1, then runs straight into leg 1 at the frog angle (the apex switch). The
tail runs on past the apex long enough for an engine and its passenger cars. The legs' radius is solved so the apex
stands a set distance out; everything else is searched (node pair, side, apex distance) and priced generically: the
ground's departure from a plane through the two switches (cut and fill), creek crossings, and the line's other switches
nearby. No place-specific rules (the optimizer's rule): each site is just its line, its stretch, and its train.
"""
import sys, os, json, math, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on
import rrterrain as rt, terrain_paths as tp

SITES = {
    # Hanna, end of the Tabiona Branch (rv; stage uw-tabiona-2). The town straight, bearing 315, between the mill's
    # switch (74.80 km) and the depot's platform (75.19-75.31).
    'hw': dict(name='Hanna wye', line='rv', km=(74.84, 75.16), tail=80.0),
    # Mountain Home, the Mountain Home Branch's hub (lore/branches.md: sawmill, engine house, yard), where the daily mixed
    # turns (2026-12-16: Moon Lake is a camp and summer resort at the end). The straight east of town: switches at mh
    # 39.90 / 40.05, legs south, on the ground within 0.03 m (the straight past town on the mu, 0.23-0.47, fits with ~1 m).
    # Vernal, where the main line's passengers end (2026-12-16: Dyer is the mine camp). Anywhere on the Vernal Sub's
    # straights from the approach to past the town grid; the objects check keeps it out of the town blocks.
    'vw': dict(name='Vernal wye', line='vs', km=(69.2, 72.3), tail=80.0),
    'mw': dict(name='Mountain Home wye', line='mh', km=(39.74, 40.31), tail=80.0),
    # Moon Lake, the branch's end again (punchlist 64/67, 2026-12-17): the climb's two straights below the end of track,
    # tried for the author against a turntable at the end (both shown, the author picks).
    # Minnie Maud helper base (punchlist 34, 2026-12-29): the straight below the depot, for a helper engine alone, so a short tail.
    # Its tracks go into the base's own plan (lore/helpers/plan.py), not a yard_to_map site of their own.
    'bw': dict(name='Minnie Maud wye', line='ml', km=(45.55, 45.86), tail=40.0),
    'lw': dict(name='Moon Lake wye', line='mu', km=(21.86, 23.53), tail=80.0),
    # Moon Lake (mu 23.25-23.54) was tried: the line climbs 3.9% there across ground rising 8%, a 7-10 m cut under the
    # apex and tail. The author: a turntable there, if anything (2026-12-16).
}
ap = argparse.ArgumentParser()
ap.add_argument('site', choices=list(SITES))
ap.add_argument('--frog', type=float, default=10.0, help='apex switch angle (deg)')
ap.add_argument('--rmin', type=float, default=55.0, help='smallest leg radius (m); the branches run 3 ft engines')
ap.add_argument('--grade', type=float, default=0.03, help='steepest grade on the legs and the tail')
ap.add_argument('--show', action='store_true', help='draw the fit (lore/wyes/<site>.png)')
ap.add_argument('--tangent-apex', action='store_true', help="leg 2 curves into the apex switch tangent (2026-12-21, Vernal); without it, the old straight run in at the frog angle")
ap.add_argument('--keep', action='store_true', help="keep the switch pair, side, radius and tail angle of the site's current lore/wyes/<site>.json (re-shape only)")
a = ap.parse_args()
S = SITES[a.site]
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
N, SG = M['graph']['nodes'], M['graph']['segments']
deg = {}
for s in SG.values():
    for e in (s['a'], s['b']): deg[e] = deg.get(e, 0) + 1
line = sorted((k for k in N if k.startswith(f"N-{S['line']}-") and k[-6:].isdigit() and S['km'][0] * 1000 <= int(k[-6:]) <= S['km'][1] * 1000), key=lambda k: k[-6:])
T = rt.Terrain(tp.PRECARVE)
# creeks: the map's river objects, as points with half-widths
_cp, _cw = [], []
for o in M.get('objects', {}).values():
    if o.get('builtinId') != 'river': continue
    pts = [v for k, v in sorted(o.get('params', {}).get('points', {}).items())]
    for p0, p1 in zip(pts[:-1], pts[1:]):
        A_, B_ = np.array(p0['position'])[[0, 2]], np.array(p1['position'])[[0, 2]]
        n = max(2, int(np.hypot(*(B_ - A_)) / 2) + 1); t = np.linspace(0, 1, n)[:, None]
        _cp.append(A_ + (B_ - A_) * t); _cw.append(np.full(n, (p0.get('width', 5) + p1.get('width', 5)) / 2))
from scipy.spatial import cKDTree
CK = (cKDTree(np.vstack(_cp)), np.concatenate(_cw)) if _cp else None
# placed objects (buildings, props): a wye doesn't run through town
_op = np.array([[o['position'][0], o['position'][2]] for o in M.get('objects', {}).values()
                if 'position' in o and o.get('builtinId') != 'river'] or [[1e9, 1e9]])   # trees too
OK_ = cKDTree(_op)
def blocked(P): return int((OK_.query(P)[0] < 6.0).sum())
def wet(x, z):
    if CK is None: return False
    d, i = CK[0].query([x, z]); return d < CK[1][i] / 2 + 6.0          # a creek within 6 m of its bank

def build(k1, k2, side, R, tail, th=90.0):
    """the two legs (and the apex distance) for switches at nodes k1 < k2, legs on side (+1 right, -1 left); the tail
    leaves the line th deg off it (90: square; less: leaning on along the line, more: back toward P1)"""
    p1, p2 = N[k1], N[k2]; b = p1['rotation'][1]
    L1 = Path(p1['position'][0], p1['position'][2], b, f"{S['name']}: leg 1 and tail", 'main').curve(R, side * th)
    L2 = Path(p2['position'][0], p2['position'][2], (b + 180) % 360, f"{S['name']}: leg 2", 'spur').curve(R, -side * (180.0 - th - a.frog))
    # leg 2's straight onto leg 1's straight: solve along leg 2's bearing for the crossing with leg 1's line
    (x1, z1), u1 = L1.end, np.array([math.sin(math.radians(L1.b)), math.cos(math.radians(L1.b))])
    (x2, z2), u2 = L2.end, np.array([math.sin(math.radians(L2.b)), math.cos(math.radians(L2.b))])
    Mx = np.array([u1, -u2]).T
    if abs(np.linalg.det(Mx)) < 1e-6: return None
    t1, t2 = np.linalg.solve(Mx, np.array([x2 - x1, z2 - z1]))
    if t1 < 0 or t2 < 12.0: return None                                      # the apex past leg 1's curve, 12 m of straight on leg 2
    # Leg 2 meets leg 1 tangent, on a curve of the frog angle ending at the apex switch, as a turnout's diverging route
    # does. It used to run straight into it at the frog angle, and the game, which gives a switch's three segments the
    # node's one heading, bent that last straight into a reverse kink (author, playthrough 2, 2026-12-21: "top of vernal
    # wye is joined awkwardly"). The curve's tangent length moves the apex that far on along leg 1.
    tt = R * math.tan(math.radians(a.frog) / 2)
    if a.tangent_apex:
        L1.straight(t1 + tt).mark('apex'); L1.straight(tail).mark('tail end')
        L2.straight(t2 - tt).curve(R, -side * a.frog)
    else:
        L1.straight(t1).mark('apex'); L1.straight(tail).mark('tail end')
        L2.straight(t2)
    return L1, L2, t1

def price(L1, L2, z1, z2):
    """cut and fill against a plane through the switches rising with the ground (m^3 proxy), creek points, switch count"""
    P = np.vstack([L1.array(), L2.array()])
    g = np.array([T.height(x, z) for x, z in P])
    # the plane: rail heights at the two switches and the ground's own fall away from the line, fitted
    A_ = np.c_[P, np.ones(len(P))]; coef = np.linalg.lstsq(A_, g, rcond=None)[0]
    grade = math.hypot(coef[0], coef[1])
    if grade > 0.03:                                    # the track can't follow steeper ground: a 3% plane, the rest is earth
        coef[:2] *= 0.03 / grade; coef[2] = float(np.median(g - P @ coef[:2]))
    plane = A_ @ coef
    dev = g - plane
    return float(np.abs(dev).sum() * 5.0 * 4.0), grade, sum(wet(x, z) for x, z in P), float(np.abs(dev).max())

best = []
if a.keep:                          # the current fit's own choices, from its json: only the shape changes
    _cur = json.load(open(os.path.join(HERE, f'{a.site}.json')))
    k1, k2 = _cur['switches']; _V = _cur['tracks'][0]['verts']
    _turn = (_V[-1][2] - _V[0][2] + 180) % 360 - 180; side, th = (1 if _turn > 0 else -1), round(abs(_turn), 6)
    _d = abs((_V[1][2] - _V[0][2] + 180) % 360 - 180); R = math.dist(_V[0][:2], _V[1][:2]) / (2 * math.sin(math.radians(_d) / 2))
    r = build(k1, k2, side, R, S['tail'], th)
    if r is None: sys.exit('--keep: the current fit no longer builds')
    vol, grade, nw, dmax = price(r[0], r[1], 0, 0)
    best = [(0.0, vol, grade, nw, dmax, k1, k2, side, R, r[2], th)]
for i, k1 in ([] if a.keep else enumerate(line)):
    for k2 in line[i + 1:]:
        if deg.get(k1, 0) != 2 or deg.get(k2, 0) != 2: continue
        if abs((N[k1]['rotation'][1] - N[k2]['rotation'][1] + 180) % 360 - 180) > 0.5: continue   # one straight
        for side in (1, -1):
            for th in np.arange(50.0, 131.0, 10.0):
                for R in np.arange(a.rmin, 140.0, 2.5):
                    r = build(k1, k2, side, R, S['tail'], th)
                    if r is None: continue
                    L1, L2, t1 = r
                    if not (8.0 <= t1 <= 60.0): continue
                    vol, grade, nw, dmax = price(L1, L2, N[k1]['position'][1], N[k2]['position'][1])
                    nb_ = blocked(np.vstack([L1.array(), L2.array()]))
                    cost = vol + 2000.0 * nw + 5000.0 * nb_
                    best.append((cost, vol, grade, nw, dmax, k1, k2, side, R, t1, th))
best.sort()
if not best: sys.exit('no wye fits')
print(f"{S['name']}: {len(best)} fits; the best five:")
for c, vol, grade, nw, dmax, k1, k2, side, R, t1, th in best[:5]:
    print(f"  {k1} - {k2} ({int(k2[-6:]) - int(k1[-6:])} m), {'right' if side > 0 else 'left'}, tail {th:.0f} deg off, R {R:.1f}, apex {t1:.0f} m past the curve:"
          f" earth ~{vol:,.0f} m3, plane grade {grade * 100:.1f}%, worst {dmax:.1f} m, creek points {nw}")
c, vol, grade, nw, dmax, k1, k2, side, R, t1, th = best[0]
L1, L2, _ = build(k1, k2, side, R, S['tail'], th)
# Profiles (yard_to_map's "profile": [metres along, node height]): straight grades of at most --grade, from each switch's
# node height to the apex; the apex as near its ground as that allows; the tail on at the same limit toward its ground.
# Without them the legs followed the smoothed ground (8% at Moon Lake).
def length_to(path, x, z):
    A_ = path.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A_, axis=0).T))]
    return float(d[np.argmin(np.hypot(A_[:, 0] - x, A_[:, 1] - z))]), float(d[-1])
G_ = a.grade; LIFT = 0.6
ax_, az_ = L1.marks[0][1]
s_ap1, s_end1 = length_to(L1, ax_, az_); s_ap2, _ = length_to(L2, ax_, az_)
h1, h2 = N[k1]['position'][1], N[k2]['position'][1]
ex_, ez_ = L1.end
def run_for(path, s_ap):            # the run reaches back past each leg's node before the apex (the plane takes in the apex's neighbours)
    prev = [length_to(path, vx, vz)[0] for vx, vz, _ in path.verts]
    return max(25.0, s_ap - max([v for v in prev if v < s_ap - 1.0], default=0.0) + 2.0)
R1, R2 = run_for(L1, s_ap1), run_for(L2, s_ap2)
g_ap, g_end = T.height(ax_, az_) + LIFT, T.height(ex_, ez_) + LIFT
best_p = None                       # apex height and tail grade: every piece within G_, nearest the ground at the apex and tail end
for h_ap in np.arange(min(h1, h2) - 10, max(h1, h2) + 10, 0.05):
    for g_t in np.arange(-G_, G_ + 1e-9, 0.001):
        def mk(h0, s_ap, Rr): return [[0.0, h0], [s_ap - Rr, h_ap - g_t * Rr], [s_ap, h_ap]]
        p1_, p2_ = mk(h1, s_ap1, R1) + [[s_end1, h_ap + g_t * (s_end1 - s_ap1)]], mk(h2, s_ap2, R2)
        if any(abs(b_[1] - a_[1]) > G_ * (b_[0] - a_[0]) + 1e-6 for pr in (p1_, p2_) for a_, b_ in zip(pr[:-1], pr[1:])): continue
        c_ = abs(h_ap - g_ap) + abs(p1_[-1][1] - g_end)
        if best_p is None or c_ < best_p[0]: best_p = (c_, p1_, p2_)
if best_p is None: sys.exit(f'no profile within {G_ * 100:.0f}%: the switches are {abs(h1 - h2):.1f} m apart in height')
_, p1_, p2_ = best_p
prof = {L1.name: [[round(a_, 2), round(b_, 3)] for a_, b_ in p1_], L2.name: [[round(a_, 2), round(b_, 3)] for a_, b_ in p2_]}
h_ap, h_end = p1_[2][1], p1_[3][1]
print(f"profile: switches {h1:.2f} / {h2:.2f}, apex {h_ap:.2f} (ground {g_ap:.2f}), tail end {h_end:.2f} (ground {g_end:.2f})")
for nm, pr in prof.items():
    gm = max(abs(b_[1] - a_[1]) / (b_[0] - a_[0]) for a_, b_ in zip(pr[:-1], pr[1:]))
    print(f"  {nm}: steepest {gm * 100:.1f}%")
print(f"profile: switches {h1:.2f} / {h2:.2f}, apex {h_ap:.2f} (ground {T.height(ax_, az_) + LIFT:.2f}), tail end {h_end:.2f} (ground {T.height(ex_, ez_) + LIFT:.2f})")
out = {'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(x, 2), round(z, 2)] for x, z in p.pts],
                   'verts': [[round(x, 3), round(z, 3), round(b_ % 360, 4)] for x, z, b_ in p.verts], 'profile': prof[p.name]} for p in (L1, L2)],
       'features': [{'name': f"{S['name']}: {lab}", 'x': round(x, 1), 'z': round(z, 1), 'bearing': round(b_ % 360, 1), 'w': 0, 'l': 0}
                    for lab, (x, z), b_ in L1.marks],
       'switches': [k1, k2]}
json.dump(out, open(os.path.join(HERE, f'{a.site}.json'), 'w'), indent=1)
print(f"wrote lore/wyes/{a.site}.json: switches at {k1} and {k2}")
if a.show:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    P = np.vstack([L1.array(), L2.array()]); cx, cz = P.mean(0); h = 200
    xs, zs = np.arange(cx - h, cx + h, 2.0), np.arange(cz - h, cz + h, 2.0)
    H = np.array([[T.height(x, z) for x in xs] for z in zs])
    fig, ax = plt.subplots(figsize=(9, 9))
    cs = ax.contour(xs, zs, H, levels=np.arange(np.floor(H.min()), H.max(), 1), colors='orange', linewidths=0.4); ax.clabel(cs, cs.levels[::5], fontsize=7, fmt='%d')
    ln = np.array([[N[k]['position'][0], N[k]['position'][2]] for k in sorted((k for k in N if k.startswith(f"N-{S['line']}-")), key=lambda k: k[-6:])])
    ax.plot(ln[:, 0], ln[:, 1], 'k-'); ax.plot(*L1.array().T, 'r-'); ax.plot(*L2.array().T, 'b-')
    if CK is not None:
        cp = CK[0].data; m_ = (abs(cp[:, 0] - cx) < h) & (abs(cp[:, 1] - cz) < h); ax.plot(cp[m_, 0], cp[m_, 1], 'c.', ms=2)
    ax.set_xlim(cx - h, cx + h); ax.set_ylim(cz - h, cz + h); ax.set_aspect('equal'); ax.set_title(S['name'])
    plt.savefig(os.path.join(HERE, f'{a.site}.png'), dpi=80, bbox_inches='tight')
