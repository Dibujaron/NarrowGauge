"""Railroad location by optimisation, the way a locating engineer works: a smooth
alignment, a grade line fitted to it, and cut and fill paid for.

The old router (align.py) only let track go where the smoothed ground itself was under
the ruling grade, so it zig-zagged at every bench. Here:

* Horizontal alignment: a clamped cubic B-spline through control points every --ctrl m,
  sampled every --ds m. Pattern search moves control points to cut total cost.
* Vertical: for a given alignment, the best grade line is found exactly by dynamic
  programming over elevation (0.1 m bins): grade between samples is limited to the
  ruling grade minus curve compensation (--comp % per degree of curve, D = 1746.4 / R m).
* Cost (m3-equivalent per metre of line): earthwork b|h| + 1.5 h^2 (5 m roadbed, 1.5:1
  slopes), growing only linearly past --cap m (trestle or tunnel instead; --cut-cap for cuts); + --len per
  metre of line; + --curv per degree of curvature; radius under --rmin is heavily
  penalised.
* Grade is not free (--gpen): extra cost per metre of line on grade steeper than each
  threshold, e.g. "0.02:15,0.03:40" = +15 above 2%, +15+40 above 3%. It stands for the
  operating cost of steep grade (helpers, tonnage), so 4% is used only where it saves
  real construction. Applied both ways, since loads move in both directions.

usage: python locate.py ROUTE_NAME_IN_KML --from-z -16000 [--to-z 0] --gmax 0.03 --out NAME
Writes NAME.json (x, z, ground, grade line, lat/lon) and prints a summary.
"""
import argparse, json, math, re, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, minimum_filter1d
import dem

ap = argparse.ArgumentParser()
ap.add_argument('route'); ap.add_argument('--out', required=True)
ap.add_argument('--from-z', type=float, default=-16000); ap.add_argument('--to-z', type=float, default=1e9)
ap.add_argument('--gmax', type=float, default=0.03); ap.add_argument('--comp', type=float, default=0.035)
ap.add_argument('--rmin', type=float, default=100); ap.add_argument('--ds', type=float, default=50)
ap.add_argument('--ctrl', type=float, default=400); ap.add_argument('--len', type=float, default=20)
ap.add_argument('--curv', type=float, default=15); ap.add_argument('--cap', type=float, default=15)
ap.add_argument('--end-z', type=float, help='fixed grade-line elevation at the end (default: ground)')
ap.add_argument('--init', help='start from this NAME.json instead of the KML route')
ap.add_argument('--straight', action='store_true', help='start from a straight line between the KML section ends')
ap.add_argument('--from-km', type=float); ap.add_argument('--to-km', type=float)
ap.add_argument('--gpen', default='', help='grade penalties, e.g. 0.02:15,0.03:40')
ap.add_argument('--steps', default='640,320,160,80,40,20', help='pattern-search step sizes (m); empty = no plan optimisation')
ap.add_argument('--pis', action='store_true', help='--init is a hand.py alignment: slide its PIs (true circular curves) instead of B-spline control points')
ap.add_argument('--clear', type=float, default=20, help='--pis: min distance (m) between parts of the line more than 300 m apart along it (no knots)')
ap.add_argument('--fixed', action='store_true', help='take the --init alignment exactly as given (hand.py); fit the grade line only')
ap.add_argument('--start-z', type=float, help='rail elevation at the start (default: ground)')
ap.add_argument('--cut-cap', type=float, help='as --cap but for cuts (default: --cap). Nothing replaces a deep cut but a tunnel, so 1e9 keeps cuts quadratic at any depth (2026-12-06: 40 m cuts read as "tryhard")')
ap.add_argument('--cut-deep', type=float, help='cuts deeper than this (m) get --cut-k times the quadratic growth: a narrow-gauge locator curves round a spur rather than dig (2026-12-07: --cut-cap 1e9 alone made deep cuts cheaper, not dearer)')
ap.add_argument('--cut-k', type=float, default=10, help='see --cut-deep')
ap.add_argument('--fill-max', type=float, help='fills (trestles) taller than this (m) are heavily penalised (AutoTrestle finds ground only within 50 m)')
ap.add_argument('--ground', choices=('dem', 'game'), default='dem', help='game: pristine ~1 m game tiles (gameground.py), 5 m grid')
ap.add_argument('--rpen', type=float, default=1e5, help='penalty weight on radius under --rmin (1e8 = practically hard)')
a = ap.parse_args()

# ---- initial line -----------------------------------------------------------------------
if a.init:
    r = json.load(open(a.init)); P = np.c_[r['x'], r['z']]
else:
    s = open('system.kml', encoding='utf-8').read()
    for m in re.finditer(r'<Placemark>(.*?)</Placemark>', s, re.S):
        b = m.group(1)
        if a.route in re.search(r'<name>(.*?)</name>', b, re.S).group(1):
            c = np.array([list(map(float, t.split(',')[:2])) for t in re.search(r'<coordinates>(.*?)</coordinates>', b, re.S).group(1).split()])
            break
    else: sys.exit('route not found')
    x, z = dem.xy(c[:, 1], c[:, 0]); P = np.c_[x, z]
    i0 = np.argmax(P[:, 1] >= a.from_z); i1 = len(P) if a.to_z > 1e8 else np.argmax(P[:, 1] >= a.to_z) + 1
    P = P[i0:i1]
    if a.from_km is not None or a.to_km is not None:
        Lk = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] / 1000
        k0, k1 = (a.from_km or 0), (a.to_km if a.to_km is not None else Lk[-1])
        keep_ = (Lk >= k0) & (Lk <= k1)
        P = np.r_[[[np.interp(k0, Lk, P[:, 0]), np.interp(k0, Lk, P[:, 1])]], P[keep_],
                  [[np.interp(k1, Lk, P[:, 0]), np.interp(k1, Lk, P[:, 1])]]]
if a.straight: P = np.linspace(P[0], P[-1], 50)
L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
nc = max(4, int(L[-1] / a.ctrl) + 1)
C = np.c_[np.interp(np.linspace(0, L[-1], nc), L, P[:, 0]), np.interp(np.linspace(0, L[-1], nc), L, P[:, 1])]

# ---- terrain ----------------------------------------------------------------------------
if a.fixed: a.steps = ''; C = P[np.linspace(0, len(P) - 1, max(4, len(P) // 20)).astype(int)]
if a.pis:
    import hand
    PR = np.array(r['pi'])[:, 2]; C = np.array(r['pi'])[:, :2]
lat_a, lon_a = dem.latlon(C[:, 0].min() - 4000, C[:, 1].min() - 4000)
lat_b, lon_b = dem.latlon(C[:, 0].max() + 4000, C[:, 1].max() + 4000)
Zd, (top, left, px) = dem.load((float(lat_a), float(lat_b), float(lon_a), float(lon_b)))
Zd = gaussian_filter(Zd, 0.7)
def ground(X, Z):
    la, lo = dem.latlon(X, Z)
    return map_coordinates(Zd, [(top - la) / px, (lo - left) / px], order=1, mode='nearest')
if a.ground == 'game':
    from gameground import Ground
    ground = Ground(C[:, 0].min() - 2000, C[:, 1].min() - 2000, C[:, 0].max() + 2000, C[:, 1].max() + 2000, res=5)

# ---- B-spline ---------------------------------------------------------------------------
def bspline(C, n):
    """Clamped uniform cubic B-spline through/near control points C, n samples."""
    k = 3; m = len(C)
    t = np.r_[[0]*k, np.linspace(0, 1, m - k + 1), [1]*k]
    from scipy.interpolate import BSpline
    return BSpline(t, C, k)(np.linspace(0, 1, n))

def alignment(C):
    if a.pis:
        S, ov = hand.build(C, PR, a.ds / 4); l = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
        n = max(20, int(l[-1] / a.ds) + 1); q = np.linspace(0, l[-1], n); alignment.overlap = ov
        return np.c_[np.interp(q, l, S[:, 0]), np.interp(q, l, S[:, 1])], l[-1] / (n - 1)
    if a.fixed:
        l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(20, int(l[-1] / a.ds) + 1); q = np.linspace(0, l[-1], n)
        return np.c_[np.interp(q, l, P[:, 0]), np.interp(q, l, P[:, 1])], l[-1] / (n - 1)
    approx = bspline(C, 400)
    Lc = np.sum(np.hypot(*np.diff(approx, axis=0).T))
    n = max(20, int(Lc / a.ds) + 1)
    S = bspline(C, 4 * n)                                      # resample to even spacing
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
    q = np.linspace(0, l[-1], n)
    return np.c_[np.interp(q, l, S[:, 0]), np.interp(q, l, S[:, 1])], l[-1] / (n - 1)

BIN = 0.1
TH = [(float(t), float(p)) for t, p in (q.split(':') for q in a.gpen.split(',') if q)]   # (threshold grade, extra cost/m)
def bands(gm, ds):
    """[(window in bins, cumulative penalty per metre)] for one step with max grade gm."""
    w = int(gm * ds / BIN); out = []; pen = 0.0; lo = 0
    for t, p in TH:
        wt = min(w, int(t * ds / BIN))
        if wt > lo: out.append((wt, pen)); lo = wt
        pen += p
    out.append((w, pen))
    return out
def earth(h):
    cap = np.where(h < 0, a.cut_cap if a.cut_cap is not None else a.cap, a.cap)
    ah = np.abs(h); c = np.minimum(ah, cap)
    out = 5 * c + 1.5 * c * c + (5 + 3 * cap) * 3 * np.maximum(ah - cap, 0)
    if a.cut_deep is not None: out = out + np.where(h < 0, 1.5 * (a.cut_k - 1) * np.maximum(ah - a.cut_deep, 0) ** 2, 0)
    if a.fill_max is not None: out = out + np.where(h > 0, 1e4 * np.maximum(ah - a.fill_max, 0), 0)
    return out

def evaluate(C, want_profile=False):
    A, ds = alignment(C)
    th = np.unwrap(np.arctan2(np.diff(A[:, 1]), np.diff(A[:, 0])))
    dth = np.r_[0, np.abs(np.diff(th)), 0]                       # per sample
    R = np.where(dth > 1e-9, ds / np.maximum(dth, 1e-9), 1e9)
    D = 1746.4 / R                                               # degree of curve
    if a.pis: dth[:] = 0; dth[1:-1] = np.abs(np.diff(th)); dth = np.minimum(dth, ds / a.rmin * 1.0001)  # true arcs: radius is set by the PIs
    cost_curve = a.curv * np.degrees(dth).sum() + a.rpen * np.sum(np.maximum(a.rmin / R - 1, 0) ** 2)
    g = ground(A[:, 0], A[:, 1])
    gmax = np.maximum(a.gmax - a.comp / 100 * np.maximum(D[:-1], D[1:]), 0.002)   # per step
    lo, hi = g.min() - 40, g.max() + 40
    E = np.arange(lo, hi, BIN); K = len(E)
    start = int(round(((a.start_z if a.start_z is not None else g[0]) - lo) / BIN))
    endz = a.end_z if a.end_z is not None else g[-1]; end = int(round((endz - lo) / BIN))
    INF = 1e18
    cost = np.full(K, INF); cost[start] = 0
    keep = [] if want_profile else None
    for i in range(1, len(A)):
        nxt = None
        for w, pen in bands(gmax[i-1], ds):
            c = minimum_filter1d(cost, 2 * w + 1, mode='constant', cval=INF) + pen * ds
            nxt = c if nxt is None else np.minimum(nxt, c)
        cost = nxt + earth(E - g[i]) * ds
        if keep is not None: keep.append(cost.copy())
    knot = 0.0
    if a.pis:
        k = int(300 / ds); D2 = np.hypot(A[:, None, 0] - A[None, :, 0], A[:, None, 1] - A[None, :, 1])
        far = np.triu(np.ones_like(D2, bool), k); knot = np.sum(np.maximum(a.clear - D2[far], 0))
    total = cost[end] + a.len * ds * (len(A) - 1) + cost_curve + (1e6 * (alignment.overlap + knot) if a.pis else 0)
    if not want_profile: return total
    # backtrack
    idx = [end]
    for i in range(len(A) - 2, 0, -1):
        bd = bands(gmax[i], ds); w = bd[-1][0]; j = idx[-1]
        lo_j, hi_j = max(0, j - w), min(K, j + w + 1)
        dj = np.abs(np.arange(lo_j, hi_j) - j); pen = np.full(len(dj), np.inf)
        for wb, pb in reversed(bd): pen[dj <= wb] = pb * ds
        idx.append(lo_j + int(np.argmin(keep[i-1][lo_j:hi_j] + pen)))
    idx.append(start); e = E[np.array(idx[::-1])]
    return total, A, ds, g, e, R, gmax

# ---- pattern search ---------------------------------------------------------------------
t0 = time.time(); best = evaluate(C); print(f'initial cost {best:,.0f}  ({len(C)} control points)', flush=True)
dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)]
for step in [float(q) for q in a.steps.split(',') if q]:
    improved = True; rounds = 0
    while improved and rounds < 6:
        improved = False; rounds += 1
        for i in range(2, len(C) - 2):                          # first/last two fixed: keep end headings (PIs: place the 2nd and 2nd-last on the neighbours' headings)
            for dx, dz in dirs:
                T = C.copy(); T[i] += (dx * step, dz * step)
                c = evaluate(T)
                if c < best - 1: best, C, improved = c, T, True; break
    print(f'step {step:4.0f} m: cost {best:,.0f}  ({time.time()-t0:.0f} s)', flush=True)

total, A, ds, g, e, R, gmax = evaluate(C, True)
h = e - g; grade = np.diff(e) / ds
la, lo = dem.latlon(A[:, 0], A[:, 1])
json.dump({'x': A[:, 0].round(1).tolist(), 'z': A[:, 1].round(1).tolist(), 'ground': g.round(2).tolist(),
           'rail': e.round(2).tolist(), 'radius': np.minimum(R, 1e5).round(0).tolist(), 'lat': la.tolist(), 'lon': lo.tolist(),
           'ds': ds, 'ctrl': C.round(1).tolist(), **({'pi': np.c_[C, PR].round(1).tolist()} if a.pis else {}), 'params': vars(a)}, open(a.out + '.json', 'w'))
cut = np.sum(np.where(h < 0, earth(h), 0)) * ds; fill = np.sum(np.where(h > 0, earth(h), 0)) * ds
print(f'{a.out}: {len(A)*ds/1000:.2f} km, {g[0]:.0f} -> {g[-1]:.0f} m, max grade {np.abs(grade).max()*100:.2f}%, '
      f'min radius {R.min():.0f} m, curvature {np.degrees(np.abs(np.diff(np.unwrap(np.arctan2(np.diff(A[:,1]), np.diff(A[:,0])))))).sum():.0f} deg, '
      f'max cut {-h.min():.1f} m, max fill {h.max():.1f} m, earthwork ~{(cut+fill)/1000:,.0f}k m3 (cut {cut/1000:,.0f}k, fill {fill/1000:,.0f}k)')
ag = np.abs(grade) * 100
print('  grade bands (km): ' + ', '.join(f'{lo}-{hi}%: {np.sum((ag > lo) & (ag <= hi + 1e-6)) * ds / 1000:.1f}' for lo, hi in ((-1, 1), (1, 2), (2, 3), (3, 4.5))))
