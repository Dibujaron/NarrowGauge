"""Grade-contour location, the way a 1900 locating engineer worked: walk the ground, staying on
it, so the line hooks into draws and round spurs by itself. Replaces locate.py's pattern search
(that only nudged a given line, and either kept its deep cuts or snaked; 2026-12-07).

A beam search over polylines of --step m. Each step turns at most step/rmin, so every candidate
is a legal railroad (radius >= --rmin; Walker Upper's tightest is 58 m). Two kinds of leg:

* fixed grade ("x,z,elev@0.03"): rail climbs or falls at exactly the leg's grade, so its height
  is known at every step; only the heading is chosen. For climbs: the line develops distance
  along the hillside by itself. Look-ahead: least cost from each cell at each step to the end.
* follow ("x,z,elev@f"): the rail rides the ground smoothed over --follow-smooth m (over the
  bumps, not into them), never steeper than --gmax; where the ground is steeper the difference
  is paid as earthwork, and grade is priced with --gpen as in locate.py. For valleys, benches and desert. Look-ahead: a
  Dijkstra cost-to-go map priced by length, drainage, grade beyond --gmax and off-map ground.

Step cost (m3-equivalent): earthwork on rail - ground (with --cut-deep), --curv per degree
turned, --jerk per degree of change in turn (arcs and tangents, not wiggles), --lenc per metre,
drainage (--chan-cost per metre where the ground drains more than --chan-area km2, within
--chan-buffer m of it: floodplains and wash floors; the line keeps to one side of a canyon and
crosses deliberately, author 2026-12-07), and --off-cost per metre off the game's terrain tiles.

Then run fit.py (tangents and circular curves) and locate.py --fixed --ground game (grade line).

usage: python trace.py --start x,z,elev,heading --leg x,z,elev[,hdg][@g|@f] [--leg ...] --out NAME
"""
import argparse, json, math, time
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import maximum_filter
import dem
from gameground import Ground
from drainage import Drainage

ap = argparse.ArgumentParser()
ap.add_argument('--start', required=True); ap.add_argument('--leg', action='append', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--step', type=float, default=20); ap.add_argument('--rmin', type=float, default=60)
ap.add_argument('--gmax', type=float, default=0.035); ap.add_argument('--develop', type=float, default=1.0)
ap.add_argument('--gpen', default='0.03:60,0.035:150', help='follow legs: extra cost per metre above each grade (2%%:60 made 2%% plus loops cheaper than 3%%)')
ap.add_argument('--beam', type=int, default=3000); ap.add_argument('--turns', type=int, default=9)
ap.add_argument('--curv', type=float, default=40); ap.add_argument('--jerk', type=float, default=100)
ap.add_argument('--lenc', type=float, default=20, help='cost per metre of line')
ap.add_argument('--end-tol', type=float, default=30)
ap.add_argument('--hdg-pen', type=float, default=30000, help='cost per degree of heading miss at a leg end that gives a heading')
ap.add_argument('--cap', type=float, default=15); ap.add_argument('--cut-deep', type=float, default=10); ap.add_argument('--cut-k', type=float, default=10)
ap.add_argument('--fill-max', type=float, default=42)
ap.add_argument('--chan-area', type=float, default=1.0); ap.add_argument('--chan-cost', type=float, default=150)
ap.add_argument('--chan-buffer', type=float, default=45); ap.add_argument('--off-cost', type=float, default=5000)
ap.add_argument('--gres', type=float, default=5); ap.add_argument('--gsmooth', type=float, default=10)
ap.add_argument('--margin', type=float, default=1500, help='look-ahead grid margin (m) round the leg')
ap.add_argument('--follow-smooth', type=float, default=40, help='follow legs: the rail rides the ground smoothed by this sigma (m): over bumps, not into them')
ap.add_argument('--max-turn2', type=float, default=270, help='... nor more than this (deg) over the last 600-900 m (a loop at a wider radius)')
ap.add_argument('--adverse', type=float, default=0, help='follow legs: cost per metre of rise against the overall fall of the leg (author 2026-12-08, km 80: dropping into a hollow on a long trestle and climbing out; "would have curved uphill a bit instead then back down")')
ap.add_argument('--knot', type=float, default=40, help='no coming back within this many metres of the line 300 m-3 km back (no loops)')
ap.add_argument('--max-turn', type=float, default=200, help='most the heading may turn within one 300 m window (deg): horseshoes yes, loops no')
ap.add_argument('--grade-run', type=float, default=300, help='follow legs: grade penalties apply to the grade averaged over this length (m)')
ap.add_argument('--drain-box', default='-80000,-90000,30000,15000', help='drainage-area box x0,z0,x1,z1 (default: the main line; branches: the basin)')
ap.add_argument('--drain-fill', action='store_true', help='fill DEM pits first (branches: the big rivers)')
ap.add_argument('--max-factor', type=float, default=2.5, help='follow legs: give up after this times the straight distance')
a = ap.parse_args()

def parse(s):
    mode = None
    if '@' in s: s, mode = s.split('@')
    v = [float(t) for t in s.split(',')]
    return v[0], v[1], v[2], (v[3] if len(v) > 3 else None), mode
x0, z0, e0, h0, _ = parse(a.start); legs = [parse(s) for s in a.leg]
pts = np.array([[x0, z0]] + [[l[0], l[1]] for l in legs])
B = (pts[:, 0].min() - a.margin - 500, pts[:, 1].min() - a.margin - 500, pts[:, 0].max() + a.margin + 500, pts[:, 1].max() + a.margin + 500)
ground = Ground(*B, res=a.gres, smooth=a.gsmooth)
ground_f = Ground(*B, res=10, smooth=a.follow_smooth) if any(l[4] == 'f' for l in legs) else None   # follow legs: rail rides this
drain = Drainage(*(float(v) for v in a.drain_box.split(',')), fill=a.drain_fill, down=2 if a.drain_fill else 1)   # cached per box

TH = [(float(t), float(p)) for t, p in (q.split(':') for q in a.gpen.split(',') if q)]
def gpen(gr):
    out = np.zeros_like(gr)
    for t, p in TH: out = out + p * (gr > t)
    return out
def earth(h):
    ah = np.abs(h); c = np.minimum(ah, a.cap)                    # roadbed 5 m, 1.5:1 slopes
    fill = 5 * c + 1.5 * c * c + (5 + 3 * a.cap) * 3 * np.maximum(ah - a.cap, 0)        # trestle past cap
    cut = 5 * ah + 1.5 * ah * ah + 1.5 * (a.cut_k - 1) * np.maximum(ah - a.cut_deep, 0) ** 2
    out = np.where(h > 0, fill, cut)
    return out + np.where(h > 0, 1e4 * np.maximum(ah - a.fill_max, 0), 0)

s = a.step; tmax = s / a.rmin; T = np.linspace(-tmax, tmax, a.turns)
gs = s / 1.2
NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

def leg_grid(xa_, za_, xb_, zb_):
    xa, za = min(xa_, xb_) - a.margin, min(za_, zb_) - a.margin
    nx_, nz_ = int((max(xa_, xb_) + a.margin - xa) / gs) + 1, int((max(za_, zb_) + a.margin - za) / gs) + 1
    GX, GZ = np.meshgrid(xa + gs * np.arange(nx_), za + gs * np.arange(nz_))
    GG = ground(GX.ravel(), GZ.ravel()).reshape(GX.shape)
    A = drain.area(GX.ravel(), GZ.ravel()).reshape(GX.shape)
    k = max(1, int(round(a.chan_buffer / gs)))
    A = maximum_filter(A, 2 * k + 1)
    CH = np.where(A >= a.chan_area, a.chan_cost * np.minimum(3, 1 + np.log10(np.maximum(A, 1e-9) / a.chan_area)), 0)
    OFF = np.where(ground.covered(GX.ravel(), GZ.ravel()).reshape(GX.shape), 0, a.off_cost)
    return xa, za, nx_, nz_, GX, GZ, GG, (CH + OFF).astype(np.float32)

def sampler(xa, za, nx_, nz_):
    def f(Gr, xq, zq):
        ix = np.clip(np.round((xq - xa) / gs).astype(int), 0, nx_ - 1); iz = np.clip(np.round((zq - za) / gs).astype(int), 0, nz_ - 1)
        return Gr[iz, ix]
    return f

X, Z, H, K = np.array([x0]), np.array([z0]), np.array([math.radians(h0)]), np.array([0.0])
C = np.array([0.0]); Ev = np.array([e0])
NCP, CPE, CPD = 30, 15, 5                                 # checkpoints: the point 15 steps back, pushed every 5 steps, last 30
# (every 100 m, 300 m to 3.3 km back: a loop that crosses its own line passes within 50 m of one; at
# 300 m spacing, the km 31 loop of 2026-12-07 slipped between them)
CP = np.full((1, NCP, 2), 1e9); HB = np.array([math.radians(h0)])    # HB: heading 300 m back
HL = np.full((1, 3), math.radians(h0))                    # headings at the last 3 HB resets (600-900 m back)
GR = np.array([0.0])                                      # follow legs: running average grade
path = [(X.copy(), Z.copy(), Ev.copy(), np.array([-1]))]        # per step: state + parent
t0 = time.time()
for li, (xt, zt, et, ht, mode) in enumerate(legs):
    follow = mode == 'f'
    e = float(Ev[0])
    d0 = math.hypot(xt - X[0], zt - Z[0])
    xa, za, nx_, nz_, GX, GZ, GG, EXTRA = leg_grid(X[0], Z[0], xt, zt); at = sampler(xa, za, nx_, nz_)
    if not follow:
        g = float(mode) if mode else min(a.gmax, abs(et - e) / (d0 * a.develop))
        n = max(1, int(round(abs(et - e) / (g * s)))); g = (et - e) / (n * s)
        print(f'leg {li+1}: fixed grade {e:.1f} -> {et:.1f} m, straight {d0:.0f} m, grade {g*100:+.2f}%, {n} steps ({n*s:.0f} m)', flush=True)
        V = np.empty((n + 1, nz_, nx_), np.float32)
        V[n] = 1e4 * np.maximum(np.hypot(GX - xt, GZ - zt) - a.end_tol, 0)
        for k in range(n - 1, -1, -1):
            W = V[k + 1] + (earth(e + g * s * (k + 1) - GG) + EXTRA) * s
            P = np.pad(W, 1, constant_values=np.float32(1e12)); best = P[1:-1, 1:-1] + 1e12
            for dz_, dx_ in NB: np.minimum(best, P[1 + dz_:1 + dz_ + nz_, 1 + dx_:1 + dx_ + nx_], out=best)
            V[k] = best
        ahead = lambda k, xq, zq: at(V[min(k, n)], xq, zq)
        nmax = n
    else:
        print(f'leg {li+1}: follow {e:.1f} -> {et:.1f} m, straight {d0:.0f} m', flush=True)
        ldir = 1.0 if et >= e else -1.0
        # Dijkstra cost-to-go to the target cell over an 8-neighbour grid (undirected)
        from scipy.ndimage import gaussian_filter
        GGs = gaussian_filter(GG, a.follow_smooth / gs)     # grade over the long run, not every bump
        idx = np.arange(nx_ * nz_).reshape(nz_, nx_); rows, cols, w = [], [], []
        for dz_, dx_ in ((0, 1), (1, -1), (1, 0), (1, 1)):
            za0, za1 = max(0, -dz_), nz_ - max(0, dz_); xa0, xa1 = max(0, -dx_), nx_ - max(0, dx_)
            sa = (slice(za0, za1), slice(xa0, xa1)); sb = (slice(za0 + dz_, za1 + dz_), slice(xa0 + dx_, xa1 + dx_))
            dist = gs * math.hypot(dz_, dx_)
            gr = np.abs(GGs[sb] - GGs[sa]) / dist
            cost = dist * (a.lenc + (EXTRA[sa] + EXTRA[sb]) / 2 + gpen(np.minimum(gr, a.gmax)) + 20000 * np.maximum(gr - a.gmax, 0))
            rows.append(idx[sa].ravel()); cols.append(idx[sb].ravel()); w.append(cost.ravel() + 1e-3)
        Gm = sparse.csr_matrix((np.concatenate(w), (np.concatenate(rows), np.concatenate(cols))), shape=(nx_ * nz_,) * 2)
        it = int(np.clip(round((zt - za) / gs), 0, nz_ - 1)) * nx_ + int(np.clip(round((xt - xa) / gs), 0, nx_ - 1))
        Vf = dijkstra(Gm, directed=False, indices=it).reshape(nz_, nx_).astype(np.float32)
        Vf[~np.isfinite(Vf)] = 1e12
        ahead = lambda k, xq, zq: at(Vf, xq, zq)
        nmax = int(a.max_factor * d0 / s) + 10
    print(f'  look-ahead grid {nx_}x{nz_} ({time.time()-t0:.0f} s)', flush=True)
    done = None                                               # (cost, step index in path, state index)
    base = len(path) - 1
    for i in range(nmax):
        nX = (X[:, None] + s * np.cos(H[:, None] + T[None, :] / 2)).ravel()      # chord of an arc turning T
        nZ = (Z[:, None] + s * np.sin(H[:, None] + T[None, :] / 2)).ravel()
        nH = (H[:, None] + T[None, :]).ravel(); nK = np.broadcast_to(T[None, :], (len(X), len(T))).ravel()
        par = np.repeat(np.arange(len(X)), len(T))
        gn = ground(nX, nZ)
        if follow:
            # rail ~ the ground averaged over the last ~--follow-smooth m (rides over bumps); its
            # grade is priced, and grade beyond --gmax stands for the cut and fill it would need
            gf = ground_f(nX, nZ); ep = Ev[par]
            nE = np.clip(gf, ep - a.gmax * s, ep + a.gmax * s)          # rail: on the smoothed ground where the grade allows
            al = min(1.0, s / a.grade_run); nGR = GR[par] + al * ((nE - ep) / s - GR[par])   # grade averaged over ~--grade-run m
            vert = gpen(np.abs(nGR)) * s + earth(nE - gf) * s
            if a.adverse: vert = vert + a.adverse * np.maximum(0, -ldir * (nE - ep))   # climbing against the leg's fall (or falling on a climb)
        else:
            nGR = np.zeros(len(nX)); nE = np.full(len(nX), e + g * s * (i + 1)); vert = 0
        dk = np.abs(nK - K[par])
        nC = (C[par] + (0 if follow else earth(nE - gn) * s) + vert + a.lenc * s + at(EXTRA, nX, nZ) * s
              + a.curv * np.degrees(np.abs(nK)) + a.jerk * np.degrees(dk))
        cp = CP[par]                                            # (cand, NCP, 2)
        dmin = np.sqrt(np.min((cp[:, :, 0] - nX[:, None]) ** 2 + (cp[:, :, 1] - nZ[:, None]) ** 2, axis=1))
        nC = nC + 1e5 * (dmin < a.knot) + 1e5 * (np.abs(nH - HB[par]) > np.radians(a.max_turn)) + 1e5 * (np.abs(nH - HL[par, 0]) > np.radians(a.max_turn2))
        dist = np.hypot(xt - nX, zt - nZ)
        if not follow:
            rem = (n - i - 1) * s
            ok = dist <= rem + a.end_tol                     # hard cone: can still get there
            if ok.sum() >= 10: nX, nZ, nH, nK, nC, nE, par, dist, cp, nGR = nX[ok], nZ[ok], nH[ok], nK[ok], nC[ok], nE[ok], par[ok], dist[ok], cp[ok], nGR[ok]
            else: nC = nC + 1e4 * np.maximum(dist - rem - a.end_tol, 0)
        term = np.full(len(nX), np.inf)
        if follow or i == n - 1:
            fin = (dist <= a.end_tol) if follow else np.ones(len(nX), bool)
            tc = nC + 1e4 * np.maximum(dist - a.end_tol, 0) + (1000 * np.abs(nE - et) if follow else 0)
            if ht is not None:
                dh = np.degrees(np.abs((nH - math.radians(ht) + np.pi) % (2 * np.pi) - np.pi)); tc = tc + a.hdg_pen * dh
            term = np.where(fin, tc, np.inf)
        key = (np.round(nX / 10).astype(np.int64) * 1_000_003 + np.round(nZ / 10).astype(np.int64)) * 64 + (np.round(np.degrees(nH) / 6).astype(np.int64) % 64)
        o = np.lexsort((nC, key)); first = np.r_[True, key[o][1:] != key[o][:-1]]; o = o[first]
        rank = nC[o] + ahead(i + 1, nX[o], nZ[o])
        o = o[np.argsort(rank)][:a.beam]
        X, Z, H, K, C, Ev = nX[o], nZ[o], nH[o], nK[o], nC[o], nE[o]
        CP = cp[o]; HB = HB[par[o]]; HL = HL[par[o]]; GR = nGR[o]
        step_no = len(path)
        if step_no % CPD == 0 and len(path) >= CPE:             # push the point 300 m back (15 steps)
            # position of each new state's ancestor 15 steps back: walk parents
            j_ = par[o].copy(); k_ = len(path) - 1
            for _ in range(CPE - 1): j_ = path[k_][3][j_]; k_ -= 1
            anc = np.c_[path[k_][0][j_], path[k_][1][j_]]
            CP = np.concatenate([CP[:, 1:], anc[:, None, :]], axis=1)
        if step_no % CPE == 0:
            HL = np.concatenate([HL[:, 1:], HB[:, None]], axis=1)
            HB = H.copy()                                     # next window measures turning from here
        path.append((X.copy(), Z.copy(), Ev.copy(), par[o].copy()))
        tb = term[o]; j = int(np.argmin(tb))
        if np.isfinite(tb[j]) and (done is None or tb[j] < done[0]): done = (float(tb[j]), len(path) - 1, j)
        if follow and done is not None and np.min(C + ahead(i + 1, X, Z)) >= done[0]: break
        if not follow and i == n - 1: break
    if done is None: raise SystemExit(f'leg {li+1}: never reached the end (raise --max-factor or check the tiles)')
    cost, ps, j = done
    del path[ps + 1:]
    Xp, Zp, Ep, Pp = path[ps]
    print(f'  {ps - base} steps, end miss {math.hypot(xt - Xp[j], zt - Zp[j]):.0f} m, rail {Ep[j]:.1f} m (target {et:.1f}), cost {cost:,.0f}  ({time.time()-t0:.0f} s)', flush=True)
    # carry only the finishing state into the next leg (heading continuous)
    hd = math.atan2(Zp[j] - path[ps - 1][1][Pp[j]], Xp[j] - path[ps - 1][0][Pp[j]])
    path[ps] = (Xp[[j]], Zp[[j]], Ep[[j]], Pp[[j]])
    X, Z, H, K, C = Xp[[j]], Zp[[j]], np.array([hd]), np.array([0.0]), np.array([0.0])
    CP = np.full((1, NCP, 2), 1e9); HB = np.array([hd]); HL = np.full((1, 3), hd); GR = np.array([0.0])          # (loops across leg joins are not checked)
    Ev = np.array([et if not follow else Ep[j]])

# backtrack
j = 0; xs, zs, es = [], [], []
for X_, Z_, E_, P_ in reversed(path):
    xs.append(X_[j]); zs.append(Z_[j]); es.append(E_[j]); j = P_[j]
xs, zs, es = np.array(xs[::-1]), np.array(zs[::-1]), np.array(es[::-1])
gr = ground(xs, zs); h = es - gr
th = np.unwrap(np.arctan2(np.diff(zs), np.diff(xs)))
la, lo = dem.latlon(xs, zs)
json.dump({'x': xs.round(1).tolist(), 'z': zs.round(1).tolist(), 'ground': gr.round(2).tolist(), 'rail': es.round(2).tolist(),
           'lat': la.tolist(), 'lon': lo.tolist(), 'ds': s, 'params': vars(a)}, open(a.out + '.json', 'w'))
print(f'{a.out}: {len(xs)*s/1000:.2f} km, curvature {np.degrees(np.abs(np.diff(th))).sum():.0f} deg, '
      f'max cut {-h.min():.1f} m, max fill {h.max():.1f} m, cut>10m {(h<-10).sum()*s:.0f} m, fill>10m {(h>10).sum()*s:.0f} m, '
      f'off tiles {np.sum(~ground.covered(xs, zs))*s:.0f} m  ({time.time()-t0:.0f} s)')
