"""Grade-contour location, the way a 1900 locating engineer worked: walk the ground at a
fixed grade, staying on it, so the line hooks into draws and round spurs by itself.
(Replaces locate.py's pattern search for hill country: that only nudged a given line and
either kept its deep cuts or, with curves cheap, snaked everywhere. 2026-12-07.)

A beam search over polylines of --step m segments. Each step turns at most step/rmin, so
every candidate is already a legal railroad (radius >= --rmin). Rail climbs (or falls) at
exactly the leg's grade, so its elevation is known at every step and the only choice is
the heading. Step cost (m3-equivalent): earthwork on rail - ground (locate.py's prices,
with --cut-deep), + --curv per degree turned, + --jerk per degree of change in turn (so
the line runs in arcs and tangents, not wiggles). A reachability cone keeps it honest:
at each step the remaining line length (remaining rise / grade) must still cover the
straight distance to the leg's end; going outside costs --cone per metre.

Legs: a list of TARGET points "x,z,elev[,heading_deg]" after the start. Each leg's grade is
(elev change) / (length); length is the straight distance times --develop (default 1.0
= take the grade the straight line would need, capped at --gmax: development appears
only where the ground forces it) or the grade is given with "@g" e.g. "x,z,elev@0.03".

usage: python trace.py --start x,z,elev,heading --leg x,z,elev[,hdg][@g] [--leg ...] --out NAME
Writes NAME.json in locate.py's format (rail = traced grade line). Refit the grade line
with: python locate.py x --init NAME.json --fixed ... (seconds).
"""
import argparse, json, math, time
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
import dem

ap = argparse.ArgumentParser()
ap.add_argument('--start', required=True); ap.add_argument('--leg', action='append', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--step', type=float, default=20); ap.add_argument('--rmin', type=float, default=60)
ap.add_argument('--gmax', type=float, default=0.035); ap.add_argument('--develop', type=float, default=1.0)
ap.add_argument('--beam', type=int, default=4000); ap.add_argument('--turns', type=int, default=9)
ap.add_argument('--curv', type=float, default=5); ap.add_argument('--jerk', type=float, default=20)
ap.add_argument('--cone', type=float, default=500); ap.add_argument('--end-tol', type=float, default=30)
ap.add_argument('--hdg-pen', type=float, default=2000, help='cost per degree of heading miss at a leg end that gives a heading')
ap.add_argument('--cap', type=float, default=15); ap.add_argument('--cut-deep', type=float, default=10); ap.add_argument('--cut-k', type=float, default=10)
ap.add_argument('--fill-max', type=float, default=42)
ap.add_argument('--ground', choices=('dem', 'game'), default='game', help='game: the pristine ~1 m game tiles (gameground.py); dem: 30 m Copernicus')
ap.add_argument('--gres', type=float, default=5, help='--ground game: grid (m)')
ap.add_argument('--gsmooth', type=float, default=10, help='--ground game: gaussian sigma (m) on the ground the trace steers by (the refit uses unsmoothed ground)')
ap.add_argument('--margin', type=float, default=1500, help='look-ahead grid margin (m) round the leg')
ap.add_argument('--ahead-w', type=float, default=1.0, help='weight of the look-ahead cost in ranking the beam')
a = ap.parse_args()

def parse(s):
    g = None
    if '@' in s: s, g = s.split('@'); g = float(g)
    v = [float(t) for t in s.split(',')]
    return v[0], v[1], v[2], (v[3] if len(v) > 3 else None), g
x0, z0, e0, h0, _ = parse(a.start); legs = [parse(s) for s in a.leg]

pts = np.array([[x0, z0]] + [[l[0], l[1]] for l in legs])
la_a, lo_a = dem.latlon(pts[:, 0].min() - 5000, pts[:, 1].min() - 5000)
la_b, lo_b = dem.latlon(pts[:, 0].max() + 5000, pts[:, 1].max() + 5000)
Zd, (top, left, px) = dem.load((float(la_a), float(la_b), float(lo_a), float(lo_b)))
Zd = gaussian_filter(Zd, 0.7)
def ground(X, Z):
    la, lo = dem.latlon(X, Z)
    return map_coordinates(Zd, [(top - la) / px, (lo - left) / px], order=1, mode='nearest')
if a.ground == 'game':
    from gameground import Ground
    ground = Ground(pts[:, 0].min() - a.margin - 500, pts[:, 1].min() - a.margin - 500,
                    pts[:, 0].max() + a.margin + 500, pts[:, 1].max() + a.margin + 500, res=a.gres, smooth=a.gsmooth)

def earth(h):
    ah = np.abs(h); c = np.minimum(ah, a.cap)                    # roadbed 5 m, 1.5:1 slopes
    fill = 5 * c + 1.5 * c * c + (5 + 3 * a.cap) * 3 * np.maximum(ah - a.cap, 0)        # trestle past cap
    cut = 5 * ah + 1.5 * ah * ah + 1.5 * (a.cut_k - 1) * np.maximum(ah - a.cut_deep, 0) ** 2
    out = np.where(h > 0, fill, cut)
    out = out + np.where(h > 0, 1e4 * np.maximum(ah - a.fill_max, 0), 0)
    return out

s = a.step; tmax = s / a.rmin
T = np.linspace(-tmax, tmax, a.turns)
X, Z, H, K = np.array([x0]), np.array([z0]), np.array([math.radians(h0)]), np.array([0.0])
C = np.array([0.0]); e = e0
path = [(X.copy(), Z.copy(), H.copy(), np.array([-1]), e)]      # per step: state + parent
t0 = time.time()
for li, (xt, zt, et, ht, gl) in enumerate(legs):
    d0 = math.hypot(xt - X[np.argmin(C)], zt - Z[np.argmin(C)])
    g = gl if gl is not None else min(a.gmax, abs(et - e) / (d0 * a.develop))
    n = max(1, int(round(abs(et - e) / (g * s)))); g = (et - e) / (n * s)      # exact arrival
    print(f'leg {li+1}: {e:.1f} -> {et:.1f} m, straight {d0:.0f} m, grade {g*100:+.2f}%, {n} steps ({n*s:.0f} m)', flush=True)
    # Look-ahead: V[k][cell] = least earthwork from that cell at step k to the leg end, on a
    # grid of ~step/1.2 m with 8-neighbour moves (no curve limit). Without it the beam
    # follows a cheap contour into a dead end and must then cut through a ridge.
    gs = s / 1.2; xa, za = min(X.min(), xt) - a.margin, min(Z.min(), zt) - a.margin
    nx_, nz_ = int((max(X.max(), xt) + a.margin - xa) / gs) + 1, int((max(Z.max(), zt) + a.margin - za) / gs) + 1
    GX, GZ = np.meshgrid(xa + gs * np.arange(nx_), za + gs * np.arange(nz_)); GG = ground(GX.ravel(), GZ.ravel()).reshape(GX.shape)
    V = np.empty((n + 1, nz_, nx_), np.float32)
    V[n] = 1e4 * np.maximum(np.hypot(GX - xt, GZ - zt) - a.end_tol, 0)
    for k in range(n - 1, -1, -1):
        W = V[k + 1] + earth(e + g * s * (k + 1) - GG) * s          # cost of standing at nbr at step k+1
        P = np.pad(W, 1, constant_values=np.float32(1e12)); best = P[1:-1, 1:-1].copy() + 1e12
        for dz_, dx_ in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            np.minimum(best, P[1 + dz_:1 + dz_ + nz_, 1 + dx_:1 + dx_ + nx_], out=best)
        V[k] = best
    def ahead(k, xq, zq):
        ix = np.clip(np.round((xq - xa) / gs).astype(int), 0, nx_ - 1); iz = np.clip(np.round((zq - za) / gs).astype(int), 0, nz_ - 1)
        return V[k][iz, ix]
    print(f'  look-ahead grid {nx_}x{nz_} ({time.time()-t0:.0f} s)', flush=True)
    for i in range(n):
        e1 = e + g * s
        nX = (X[:, None] + s * np.cos(H[:, None] + T[None, :] / 2)).ravel()      # chord of an arc turning T
        nZ = (Z[:, None] + s * np.sin(H[:, None] + T[None, :] / 2)).ravel()
        nH = (H[:, None] + T[None, :]).ravel(); nK = np.broadcast_to(T[None, :], (len(X), len(T))).ravel()
        par = np.repeat(np.arange(len(X)), len(T))
        h = e1 - ground(nX, nZ)
        dk = np.abs(nK - K[par])
        nC = C[par] + earth(h) * s + a.curv * np.degrees(np.abs(nK)) + a.jerk * np.degrees(dk)
        rem = (n - i - 1) * s; dist = np.hypot(xt - nX, zt - nZ)
        ok = dist <= rem + a.end_tol                                 # hard cone: can still get there
        if ok.sum() >= 10: nX, nZ, nH, nK, nC, par, dist = nX[ok], nZ[ok], nH[ok], nK[ok], nC[ok], par[ok], dist[ok]
        else: nC = nC + 1e4 * np.maximum(dist - rem - a.end_tol, 0)
        if i == n - 1:
            nC = nC + 1e4 * np.maximum(dist - a.end_tol, 0)
            if ht is not None:
                dh = np.degrees(np.abs((nH - math.radians(ht) + np.pi) % (2 * np.pi) - np.pi)); nC = nC + a.hdg_pen * dh
        # dedupe: one best per (10 m cell, 6 deg heading)
        key = (np.round(nX / 10).astype(np.int64) * 1_000_003 + np.round(nZ / 10).astype(np.int64)) * 64 + (np.round(np.degrees(nH) / 6).astype(np.int64) % 64)
        o = np.lexsort((nC, key)); first = np.r_[True, key[o][1:] != key[o][:-1]]; o = o[first]
        o = o[np.argsort(nC[o] + a.ahead_w * ahead(i + 1, nX[o], nZ[o]))][:a.beam]
        X, Z, H, K, C = nX[o], nZ[o], nH[o], nK[o], nC[o]; e = e1
        path.append((X.copy(), Z.copy(), H.copy(), par[o].copy(), e))
    b = np.argmin(C); print(f'  end miss {math.hypot(xt - X[b], zt - Z[b]):.0f} m, heading {math.degrees(H[b]) % 360:.0f} deg, cost {C[b]:,.0f}  ({time.time()-t0:.0f} s)', flush=True)
    # carry only the best into the next leg (keeps legs independent, heading continuous)
    X, Z, H, K, C = X[[b]], Z[[b]], H[[b]], K[[b]], C[[b]]
    path.append((X.copy(), Z.copy(), H.copy(), np.array([b]), e))

# backtrack
j = 0; xs, zs, es = [], [], []
for X_, Z_, H_, P_, e_ in reversed(path):
    xs.append(X_[j]); zs.append(Z_[j]); es.append(e_); j = P_[j]
xs, zs, es = np.array(xs[::-1]), np.array(zs[::-1]), np.array(es[::-1])
keep = np.r_[True, np.hypot(np.diff(xs), np.diff(zs)) > 1e-6]                  # leg joins repeat a point
xs, zs, es = xs[keep], zs[keep], es[keep]
gr = ground(xs, zs); h = es - gr
th = np.unwrap(np.arctan2(np.diff(zs), np.diff(xs))); dth = np.r_[0, np.abs(np.diff(th)), 0]
R = np.where(dth > 1e-9, s / np.maximum(dth, 1e-9), 1e5)
la, lo = dem.latlon(xs, zs)
json.dump({'x': xs.round(1).tolist(), 'z': zs.round(1).tolist(), 'ground': gr.round(2).tolist(), 'rail': es.round(2).tolist(),
           'radius': np.minimum(R, 1e5).round(0).tolist(), 'lat': la.tolist(), 'lon': lo.tolist(), 'ds': s, 'params': vars(a)},
          open(a.out + '.json', 'w'))
print(f'{a.out}: {len(xs)*s/1000:.2f} km, curvature {np.degrees(np.abs(np.diff(th))).sum():.0f} deg, min radius {R.min():.0f} m, '
      f'max cut {-h.min():.1f} m, max fill {h.max():.1f} m, cut>10m {(h<-10).sum()*s:.0f} m, fill>10m {(h>10).sum()*s:.0f} m  ({time.time()-t0:.0f} s)')
