"""The whole route from its two termini, by one global search with cost.py's prices: the
corridor stage (which canyon, which side, which summit, whether to develop up a side canyon),
before optimize.py refines it into tangents and curves.

The author (2026-12-08): "I'd expect us to seed the endpoints, and then just let it rip." A
hill-climber on PIs can't take a side-canyon detour: the line must get worse for kilometres before
the detour pays. A shortest path over every way through the country can.

State: a 100 m cell of the fetched tiles x 8 headings x rail height (1 m, from 40 m below the
ground to 45 m above it): ~64 M states. Steps go to the next cell straight on, or turned 45 or 90
deg (radius ~130 or ~65 m), the rail rising or falling up to 4%. Each step pays, per m, the
cheapest works for its rail height there: earthwork on the cell's average cross-section (across
the heading), trestle, or tunnel; plus track, floodplain, wash openings, rise and fall, steep
grade, and turning. Mass haul: material at the middle of its shadow-price range. Fixed costs that
need more state (abutments, portals, a curve's fixed cost) are spread per step. Dijkstra with an
indexed heap, compiled.

usage: python route.py --out reloc/route1 [--cell 100]
Writes OUT.json: x, z, rail, ground (the cell path), ds, cost; then
  python fit.py OUT.json --out OUT-fit --tol 25 --rmin 60 --rmax 300 --min-tangent 0 --wiggle 0 --vdev 0 --widen 0 --drop 0
  python optimize.py --init OUT-fit.json --out ...
"""
import argparse, json, math, os, sys, time
import numpy as np
import numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cost
from cost import PRICE, LIMIT

DIRS = np.array([(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)])   # (dc, dr): east, NE, north, ...
HMIN, HMAX = -40, 45

def cell_tables(G, WF, cell):
    """Cells over the fetched tiles: centres, ground, and cost per m for each axis and rail height."""
    t = np.load(os.path.join(cost.CACHE, 'tiles.npy')); k = int(round(cost.TILE / cell))
    tx0, ty0 = t[:, 0].min(), t[:, 1].min()
    W_ = (t[:, 0].max() - tx0 + 1) * k; H_ = (t[:, 1].max() - ty0 + 1) * k
    idx = np.full((H_, W_), -1, np.int32)
    rr, cc = [], []
    for tx, ty in t:
        r0, c0 = (ty - ty0) * k, (tx - tx0) * k
        for i in range(k):
            for j in range(k): rr.append(r0 + i); cc.append(c0 + j)
    rr, cc = np.array(rr), np.array(cc)
    x0, z0 = tx0 * cost.TILE, ty0 * cost.TILE
    X = x0 + (cc + 0.5) * cell; Z = z0 + (rr + 0.5) * cell
    # a cell is usable if its ground is all there (no tile edge with nothing beyond)
    ok = np.ones(len(X), bool)
    for dx in (-0.45, 0.45):
        for dz in (-0.45, 0.45): ok &= np.isfinite(G(X + dx * cell, Z + dz * cell))
    rr, cc, X, Z = rr[ok], cc[ok], X[ok], Z[ok]
    idx[rr, cc] = np.arange(len(X))
    n = len(X); print(f'{n} cells of {cell:.0f} m', flush=True)
    HL = np.arange(HMIN, HMAX + 1, 1.0); p = PRICE; lam = (p['borrow'] - p['waste']) / 2
    C = np.empty((n, 4, len(HL)), np.float32)
    # floodplain and washes per cell
    hand, A, dch = WF.flood(X, Z)
    flood = np.where((hand <= p['flood_h']) & (A >= p['stream_area']) & (dch <= 400),
                     p['stream'] * (1 + np.log10(np.maximum(A, 1e-9) / p['stream_area'])) * (1 - np.clip(hand, 0, None) / (p['flood_h'] + 1)), 0.0)
    # the most drainage crossing the cell (a channel through it): sample a 10 m lattice over the cell
    qq = (np.arange(int(cell / 10)) + 0.5) * 10 - cell / 2
    Awash = np.zeros(n, np.float32)
    for dx in qq:
        for dz in qq: Awash = np.maximum(Awash, WF(X + dx, Z + dz))
    width = np.where(Awash >= p['wash_area'], 25.0 + 6.0 * np.sqrt(Awash), 0.0)
    fopen = np.minimum(width / cell, 1.0)
    for ax in range(4):
        d = DIRS[ax] / np.linalg.norm(DIRS[ax]); hd = np.tile(d, (n, 1)).astype(float)
        for s in range(0, n, 20000):
            sl = slice(s, s + 20000)
            g0, ce, cr, fl = cost.sections(G, X[sl], Z[sl], hd[sl], along=cell / 2)
            # cost.HL is -50..45 step 1; take HMIN..HMAX
            j0 = int(HMIN - cost.HL[0]); ce, cr, fl = ce[:, j0:j0 + len(HL)], cr[:, j0:j0 + len(HL)], fl[:, j0:j0 + len(HL)]
            earth = ce * (p['earth'] - lam) + cr * (p['rock'] - lam) + fl * (p['place'] + lam)
            earth = np.where(np.isnan(earth), np.inf, earth)
            h = HL[None, :]
            tres = np.where((h >= 1) & (h <= p['trestle_max']), p['trestle'] + p['trestle_h'] * h + p['bridge'] / 150.0, np.inf)
            tun = np.where(-h >= p['cover'], p['tunnel'] + p['portals'] / 400.0, np.inf)
            fo = fopen[sl, None]
            earth_w = np.where((fo > 0) & (h > 1), earth * (1 - fo) + np.minimum(tres, 1e9) * fo, earth)   # wash: open the channel
            c = np.minimum(np.minimum(earth_w, tres), tun) + flood[sl, None] + p['track']
            C[sl, ax] = np.minimum(c, 1e9)
        print(f'  axis {ax}: sections done', flush=True)
    g = G(X, Z)
    for dx in (-cell / 4, cell / 4):
        for dz in (-cell / 4, cell / 4): g = g + G(X + dx, Z + dz)
    g = g / 5
    return dict(idx=idx, X=X, Z=Z, g=g, C=C, x0=x0, z0=z0, rr=rr, cc=cc)

@nb.njit(cache=True)
def _dijkstra(idx, rr, cc, g, C, cell, start, starts_e, goal, goal_e, pr, steep_t, steep_c, hmin):
    """States (cell, dir, h) flattened; h index over HMIN..HMAX. Returns parent array and goal state."""
    n = len(g); ND = 8; NH = C.shape[2]
    S = n * ND * NH
    dist = np.full(S, np.inf, np.float32); par = np.full(S, -1, np.int32)
    pos = np.full(S, -1, np.int32)                       # index in heap, -1 not in heap, -2 done
    hv = np.empty(S // 4 + 1000, np.float32); hi = np.empty(S // 4 + 1000, np.int32); hn = 0
    dcs = np.array([1, 1, 0, -1, -1, -1, 0, 1]); drs = np.array([0, 1, 1, 1, 0, -1, -1, -1])
    gmax = pr[0]; rise = pr[1]; cdeg = pr[2]; cfix = pr[3]
    H_, W_ = idx.shape
    # push starts
    for d in range(ND):
        e = starts_e
        h = int(round(e - g[start]))
        if h < hmin or h >= hmin + NH: continue
        st = (start * ND + d) * NH + (h - hmin)
        dist[st] = 0.0
        if hn >= len(hv): return par, -1, dist
        hv[hn] = 0.0; hi[hn] = st; pos[st] = hn; hn += 1
    best_goal = -1
    while hn > 0:
        # pop
        u = hi[0]; du = hv[0]; pos[u] = -2
        hn -= 1
        if hn > 0:
            hv[0] = hv[hn]; hi[0] = hi[hn]; pos[hi[0]] = 0; i = 0
            while True:
                l = 2 * i + 1; r_ = l + 1; m = i
                if l < hn and hv[l] < hv[m]: m = l
                if r_ < hn and hv[r_] < hv[m]: m = r_
                if m == i: break
                hv[m], hv[i] = hv[i], hv[m]; hi[m], hi[i] = hi[i], hi[m]; pos[hi[m]] = m; pos[hi[i]] = i; i = m
        c_ = u // (ND * NH); d = (u // NH) % ND; hj = u % NH
        e = round(g[c_]) + hj + hmin
        if c_ == goal and abs(e - goal_e) <= 1.0: best_goal = u; break
        for t in range(-2, 3):
            d2 = (d + t) % ND
            r2 = rr[c_] + drs[d2]; c2 = cc[c_] + dcs[d2]
            if r2 < 0 or c2 < 0 or r2 >= H_ or c2 >= W_: continue
            v = idx[r2, c2]
            if v < 0: continue
            L = cell * (1.4142135 if (d2 % 2) == 1 else 1.0)
            turn = abs(t) * 45.0
            tc = cdeg * turn + (cfix * 0.5 if t != 0 else 0.0)
            ax1 = d % 4; ax2 = d2 % 4
            dmax = int(gmax * L + 1e-6)
            gv = round(g[v])
            for de in range(-dmax, dmax + 1):
                e2 = e + de; h2 = e2 - gv - hmin
                if h2 < 0 or h2 >= NH: continue
                c1 = C[c_, ax1, hj]; c2_ = C[v, ax2, int(h2)]
                if c2_ >= 1e8 or c1 >= 1e8: continue
                gr = abs(de) / L
                pen = rise * abs(de)
                for q in range(len(steep_t)):
                    if gr > steep_t[q] + 1e-9: pen += steep_c[q] * L
                w = du + L * 0.5 * (c1 + c2_) + pen + tc
                s2 = (v * ND + d2) * NH + int(h2)
                if pos[s2] == -2 or w >= dist[s2]: continue
                dist[s2] = w; par[s2] = u
                if pos[s2] == -1:
                    if hn >= len(hv): return par, -1, dist
                    i = hn; hn += 1; hv[i] = w; hi[i] = s2; pos[s2] = i
                else:
                    i = pos[s2]; hv[i] = w
                while i > 0:
                    pp = (i - 1) // 2
                    if hv[pp] <= hv[i]: break
                    hv[pp], hv[i] = hv[i], hv[pp]; hi[pp], hi[i] = hi[i], hi[pp]; pos[hi[pp]] = pp; pos[hi[i]] = i; i = pp
    return par, best_goal, dist

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True)
    ap.add_argument('--cell', type=float, default=100.0)
    ap.add_argument('--start', default='-57184,-72464,1650', help='x,z,rail of the start (Wellington)')
    ap.add_argument('--end', default='11.0,4.4,1550.3', help='x,z,rail of the end (Myton)')
    a = ap.parse_args()
    t0 = time.time()
    G = cost.Ground(); WF = cost.Washes(G)
    T = cell_tables(G, WF, a.cell); print(f'tables: {time.time() - t0:.0f} s', flush=True)
    sx, sz, se = (float(v) for v in a.start.split(',')); ex, ez, ee = (float(v) for v in a.end.split(','))
    near = lambda x, z: int(np.argmin((T['X'] - x) ** 2 + (T['Z'] - z) ** 2))
    s, gl = near(sx, sz), near(ex, ez)
    p = PRICE
    pr = np.array([LIMIT['gmax'], p['rise'], p['curve_deg'], p['curve']])
    stt = np.array([t for t, c in p['steep']]); stc = np.array([c for t, c in p['steep']])
    # start and end rails relative to the cells' (mean) ground
    se_ = float(round(T['g'][s]) + np.clip(round(se - T['g'][s]), HMIN, HMAX)); ee_ = float(round(ee))
    par, goal, dist = _dijkstra(T['idx'], T['rr'], T['cc'], T['g'], T['C'], a.cell, s, se_, gl, ee_, pr, stt, stc, HMIN)
    print(f'search: {time.time() - t0:.0f} s', flush=True)
    if goal < 0: sys.exit('no route found (heap full or goal unreachable)')
    ND, NH = 8, T['C'].shape[2]
    path = []; u = goal
    while u >= 0: path.append(u); u = par[u]
    path = np.array(path[::-1])
    c_ = path // (ND * NH); hj = path % NH
    rail = np.round(T['g'][c_]) + hj + HMIN
    X, Z = T['X'][c_], T['Z'][c_]
    X[0], Z[0] = sx, sz; X[-1], Z[-1] = ex, ez
    L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
    q = np.arange(0, L[-1], 25.0)
    out = dict(x=np.interp(q, L, X).round(1).tolist(), z=np.interp(q, L, Z).round(1).tolist(), rail=np.interp(q, L, rail).round(2).tolist(),
               ground=G(np.interp(q, L, X), np.interp(q, L, Z)).round(2).tolist(), ds=25.0, cost=float(dist[goal]),
               params={**vars(a), 'price': PRICE, 'limit': LIMIT})
    json.dump(out, open(a.out + '.json', 'w'))
    gr = np.abs(np.diff(rail)) / np.diff(L)
    print(f'{a.out}.json: {L[-1] / 1e3:.1f} km, cost {dist[goal]:,.0f}, {len(path)} steps, max step grade {gr.max() * 100:.1f}%, over 3%: {np.sum(np.diff(L)[gr > 0.0301]) / 1e3:.1f} km')

if __name__ == '__main__':
    main()
