"""The whole route from its two termini, by one global search with cost.py's prices: the
corridor stage (which canyon, which side, which summit, whether to develop up a side canyon),
before optimize.py refines it into tangents and curves.

The author (2026-12-08): "I'd expect us to seed the endpoints, and then just let it rip." A
hill-climber on PIs can't take a side-canyon detour: the line must get worse for kilometres before
the detour pays. A shortest path over every way through the country can.

State: a 100 m cell of the fetched tiles x 8 headings x rail height (1 m, from 40 m below the
ground to 45 m above it): ~64 M states. Steps go to the next cell straight on, or turned 45 or 90
deg (radius ~130 or ~65 m), the rail rising or falling up to the ruling grade (--ruling; curve-compensated;
--ruling-up / --ruling-down for a different limit climbing toward the end and toward the start). Each step pays, per m, the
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
# rail height lattice (m). At 1 m a 100 m step could only climb 0, 1, 2 or 3 m: 3.5% was 3%.
HS = float(os.environ.get('UW_ROUTE_HS', '0.5'))     # --hs
# The path zigzags through 100 m cells in 8 directions and runs ~10% longer than the line fitted to it
# (r3, 2026-12-09: 150.5 km of path, 136 km fitted), so it climbs at this share of the grade asked for.
ZIGZAG = 0.9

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
    HLh = np.arange(HMIN, HMAX + 1e-9, HS); kk = int(round(1 / HS)); assert abs(kk * HS - 1) < 1e-9
    C = np.empty((n, 4, len(HLh)), np.float32)
    # floodplain and washes per cell
    hand, A, dch = WF.flood(X, Z)
    # floodplain per m by the RAIL's height over the water (as cost.py's grade line, 2026-12-10): rail h
    # over the ground stands hand + h over the creek; a bank above the flood line pays its fill, not this
    ffh = cost.flood_height(A)          # the flood stands higher the bigger the creek (cost.flood_height)
    frate = np.where((hand <= ffh) & (A >= p['stream_area']) & (dch <= 400),
                     p['stream'] * (1 + np.log10(np.maximum(A, 1e-9) / p['stream_area'])), 0.0)
    fhand = np.clip(hand, 0, None)
    # the most drainage crossing the cell (a channel through it): sample a 10 m lattice over the cell
    qq = (np.arange(int(cell / 10)) + 0.5) * 10 - cell / 2
    Awash = np.zeros(n, np.float32)
    for dx in qq:
        for dz in qq: Awash = np.maximum(Awash, WF(X + dx, Z + dz))
    width = np.where(Awash >= p['wash_area'], 25.0 + 6.0 * np.sqrt(Awash), 0.0)
    fopen = np.minimum(width / cell, 1.0)
    # creeks (2026-12-09, as optimize.py prices them): a cell with a creek through it is crossed or
    # followed above the creek's bed by its clearance, on a trestle whose bents in the channel cost
    # channel_trestle times; short of that (on the ground, in a cut below the bed) creek_short per m.
    # Without this the seed crossed a side canyon's creek six times on 20-45 m trestles and ran in a
    # trench below its bed, and the optimizer could not unwind it.
    gmin = np.full(n, np.inf); gmean = np.zeros(n)
    for dx in qq:
        for dz in qq: v = G(X + dx, Z + dz); gmin = np.fmin(gmin, v); gmean += np.nan_to_num(v)
    gmean /= len(qq) ** 2
    creek = Awash >= p['stream_area']
    cclr = np.where(creek, p['creek_clear'][0] + p['creek_clear'][1] * np.log10(np.maximum(Awash, p['wash_area']) / p['wash_area']), 0.0)
    for ax in range(4):
        d = DIRS[ax] / np.linalg.norm(DIRS[ax]); hd = np.tile(d, (n, 1)).astype(float)
        for s in range(0, n, 20000):
            sl = slice(s, s + 20000)
            g0, ce, cr, fl, wl, dq, _ = cost.sections(G, X[sl], Z[sl], hd[sl], along=cell / 2)
            # cost.HL is -50..45 step 1; take HMIN..HMAX
            j0 = int(HMIN - cost.HL[0]); ce, cr, fl, wl, dq = (v[:, j0:j0 + len(HL)] for v in (ce, cr, fl, wl, dq))
            earth = ce * (p['earth'] - lam) + cr * (p['rock'] - lam) + fl * (p['place'] + lam) + wl * p['wall'] + dq * p['rock'] * p['deep_x']
            earth = np.where(np.isnan(earth), np.inf, earth)
            h = HL[None, :]
            tres = np.where((h >= 1) & (h <= p['trestle_max']), p['trestle'] + p['trestle_h'] * h + p['trestle_h2'] * h * h + p['bridge'] / 150.0, np.inf)
            ck = creek[sl, None]; above = h - (gmin[sl] - g0)[:, None]          # rail over the creek's bed
            short = np.where(ck & (above < cclr[sl, None]), p['creek_short'], 0.0)
            tres = np.where(ck, tres * (1 + (p['channel_trestle'] - 1) * fopen[sl, None]), tres) + short
            earth = earth + short
            tun = np.where(-h >= p['cover'], p['tunnel'] + p['portals'] / 400.0, np.inf)
            fo = fopen[sl, None]
            earth_w = np.where((fo > 0) & (h > 1), np.minimum(earth, 1e9) * (1 - fo) + np.minimum(tres, 1e9) * fo, earth)   # (min: inf x 0 is NaN, and NaN steps broke the search)   # wash: open the channel
            earth_w = earth_w + frate[sl, None] * np.clip(1 - (fhand[sl, None] + h) / (ffh[sl, None] * 4 / 3), 0, 1)
            c = np.minimum(np.minimum(earth_w, tres), tun) + p['track']
            c = np.where(np.isfinite(c), np.minimum(c, 1e9), 1e9)   # NaN (no ground, no drainage): impassable
            # onto the HS lattice: between the 1 m sections, the dearer neighbour where either is impassable
            ch = np.empty((c.shape[0], len(HLh)), np.float32); ch[:, 0::kk] = c
            for q in range(1, kk):
                f = q / kk
                ch[:, q::kk] = np.where((c[:, :-1] >= 1e8) | (c[:, 1:] >= 1e8), 1e9, (1 - f) * c[:, :-1] + f * c[:, 1:])
            C[sl, ax] = ch
        print(f'  axis {ax}: sections done', flush=True)
    g = G(X, Z)
    for dx in (-cell / 4, cell / 4):
        for dz in (-cell / 4, cell / 4): g = g + G(X + dx, Z + dz)
    g = g / 5
    return dict(idx=idx, X=X, Z=Z, g=g, C=C, x0=x0, z0=z0, rr=rr, cc=cc)

@nb.njit(cache=True)
def _dijkstra(idx, rr, cc, g, C, cell, start, starts_e, goal, goal_e, pr, steep_t, steep_c, hmin, start_ok, goal_ok, tmax):
    """States (cell, dir, h) flattened; h index over HMIN..HMAX. Returns parent array and goal state.
    pr: grade limit climbing toward the goal, rise per m climbed toward it, per degree, per curve,
    compensation per degree, HS, grade limit climbing toward the start, rise per m climbed toward it."""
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
        if not start_ok[d]: continue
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
        e = round(g[c_]) + hj + hmin            # all heights in units of HS
        if c_ == goal and abs(e - goal_e) <= 1.0 and goal_ok[d]: best_goal = u; break
        for t in range(-tmax, tmax + 1):
            d2 = (d + t) % ND
            r2 = rr[c_] + drs[d2]; c2 = cc[c_] + dcs[d2]
            if r2 < 0 or c2 < 0 or r2 >= H_ or c2 >= W_: continue
            v = idx[r2, c2]
            if v < 0: continue
            L = cell * (1.4142135 if (d2 % 2) == 1 else 1.0)
            turn = abs(t) * 45.0
            tc = cdeg * turn + (cfix * 0.5 if t != 0 else 0.0)
            ax1 = d % 4; ax2 = d2 % 4
            # curve-compensated: a 45 deg turn in a cell is a curve of R ~ L / (pi/4), which counts as
            # LIMIT['comp'] % of grade per degree of curve (so a turning step climbs less)
            comp = pr[4] * 1746.4 * (abs(t) * 0.7853982 / L) if t != 0 else 0.0
            dmax = int((gmax - comp) * L / pr[5] + 1e-6)          # climbing toward the goal (up-chainage)
            dmin = int((pr[6] - comp) * L / pr[5] + 1e-6)         # climbing toward the start (down-chainage trains)
            if dmax < 0 and dmin < 0: continue
            gv = round(g[v])
            for de in range(-max(dmin, 0), max(dmax, 0) + 1):
                e2 = e + de; h2 = e2 - gv - hmin
                if h2 < 0 or h2 >= NH: continue
                c1 = C[c_, ax1, hj]; c2_ = C[v, ax2, int(h2)]
                if c2_ >= 1e8 or c1 >= 1e8: continue
                gr = abs(de) * pr[5] / L
                pen = (rise if de > 0 else pr[7]) * abs(de) * pr[5]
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
    ap.add_argument('--hs', type=float, help='rail height lattice (m; default 0.5, use 0.25 with --cell 50); sets UW_ROUTE_HS')
    ap.add_argument('--ruling', type=float, help='hard grade limit for the search (default cost.py ruling grade, UW_RULING or 3%%; the line has no helper districts)')
    ap.add_argument('--ruling-up', type=float, help='grade limit climbing from the start toward the end (up-chainage; default --ruling)')
    ap.add_argument('--ruling-down', type=float, help='grade limit climbing from the end toward the start (down-chainage; default --ruling)')
    ap.add_argument('--rise-by-tons', action='store_true', help='price each m of rise by the tons climbing it (--tons), not evenly both ways')
    ap.add_argument('--tons', help='traffic, tons a day "up,down" the chainage (default cost.WORK: the main line); with --rise-by-tons')
    ap.add_argument('--start', default='-57184,-72464,1650', help='x,z,rail of the start (Wellington)')
    ap.add_argument('--end', default='11.0,4.4,1550.3', help='x,z,rail of the end (Myton)')
    # (2026-12-10) legs through towns: a leg arriving at a town any way it liked and the next leaving
    # any way it liked made spurs into the towns and hooks (Altamont, Upalco, Roosevelt). Headings in
    # degrees, atan2(dz, dx); the search moves in 8 directions of 45 deg.
    ap.add_argument('--start-heading', type=float, help='leave the start on this heading (nearest of the 8)')
    ap.add_argument('--end-heading', type=float, help='arrive at the end on this heading, within --end-tol')
    ap.add_argument('--end-tol', type=float, default=45.0)
    # A heading alone was one step: the search came in past the town and hooked round in its last two
    # cells. A town tangent A->B (the station straight) closes the ground within --tangent-r of it but
    # for a 45 deg cone behind A (the way in) and one ahead of B (the way on).
    ap.add_argument('--tangent', action='append', default=[], help='ax,az,bx,bz: a town tangent to keep clear (repeatable)')
    ap.add_argument('--tangent-r', type=float, default=250.0)
    a = ap.parse_args()
    if a.hs: global HS; HS = a.hs
    t0 = time.time()
    G = cost.Ground(); WF = cost.Washes(G)
    T = cell_tables(G, WF, a.cell); print(f'tables: {time.time() - t0:.0f} s', flush=True)
    sx, sz, se = (float(v) for v in a.start.split(',')); ex, ez, ee = (float(v) for v in a.end.split(','))
    near = lambda x, z: int(np.argmin((T['X'] - x) ** 2 + (T['Z'] - z) ** 2))
    s, gl = near(sx, sz), near(ex, ez)
    p = PRICE
    gm = a.ruling if a.ruling is not None else PRICE['ruling']
    gu, gd = cost.rulings(dict(ruling=gm, ruling_up=a.ruling_up if a.ruling_up is not None else PRICE['ruling_up'],
                               ruling_down=a.ruling_down if a.ruling_down is not None else PRICE['ruling_down']))
    if a.tons: cost.WORK['tons_up'], cost.WORK['tons_down'] = (float(v) for v in a.tons.split(','))
    if a.rise_by_tons: PRICE['rise_by_tons'] = True
    ru, rd = cost.rise_dir()
    if gu != gd or ru != rd: print(f'directional: climbing toward the end <= {gu * 100:.2f}%, toward the start <= {gd * 100:.2f}% (compensated); rise {ru:.0f} / {rd:.0f} per m', flush=True)
    pr = np.array([gu * ZIGZAG, ru, p['curve_deg'], p['curve'], LIMIT['comp'] / 100, HS, gd * ZIGZAG, rd])
    stt = np.array([t for t, c in p['steep']]); stc = np.array([c for t, c in p['steep']])
    # start and end rails relative to the cells' (mean) ground
    gU = T['g'] / HS; hU = int(round(HMIN / HS))               # heights in units of HS
    se_ = float(round(gU[s]) + np.clip(round(se / HS - gU[s]), hU, int(HMAX / HS))); ee_ = float(round(ee / HS))
    ang = np.arange(8) * 45.0
    dang = lambda h: np.abs((ang - h + 180) % 360 - 180)
    start_ok = np.ones(8, np.bool_) if a.start_heading is None else dang(a.start_heading) == dang(a.start_heading).min()
    goal_ok = np.ones(8, np.bool_) if a.end_heading is None else dang(a.end_heading) <= a.end_tol + 1e-6
    for tg in a.tangent:
        ax_, az_, bx_, bz_ = (float(v) for v in tg.split(','))
        u = np.array([bx_ - ax_, bz_ - az_]); Lt = np.linalg.norm(u); u = u / Lt
        t_ = (T['X'] - ax_) * u[0] + (T['Z'] - az_) * u[1]; lat = np.abs(-(T['X'] - ax_) * u[1] + (T['Z'] - az_) * u[0])
        near = np.hypot(np.clip(t_, 0, Lt) - t_, lat) <= a.tangent_r
        cone = ((t_ <= 0) & (lat <= -t_ + a.cell)) | ((t_ >= Lt) & (lat <= t_ - Lt + a.cell))
        shut = near & ~cone; shut[[s, gl]] = False
        T['C'][shut] = 1e9
        print(f'town tangent {tg}: {int(shut.sum())} cells closed', flush=True)
    # a step turns 45 or 90 deg; 90 deg in one cell is a radius of cell / (pi / 2): under rmin on 50 m
    # cells (32 m), and the hooks were made of such turns
    tmax = 2 if a.cell / (math.pi / 2) >= LIMIT['rmin'] - 1e-6 else 1
    par, goal, dist = _dijkstra(T['idx'], T['rr'], T['cc'], gU, T['C'], a.cell, s, se_, gl, ee_, pr, stt, stc, hU, start_ok, goal_ok, tmax)
    print(f'search: {time.time() - t0:.0f} s', flush=True)
    if goal < 0: sys.exit('no route found (heap full or goal unreachable)')
    ND, NH = 8, T['C'].shape[2]
    path = []; u = goal
    while u >= 0: path.append(u); u = par[u]
    path = np.array(path[::-1])
    c_ = path // (ND * NH); hj = path % NH
    rail = (np.round(gU[c_]) + hj + hU) * HS
    X, Z = T['X'][c_], T['Z'][c_]
    X[0], Z[0] = sx, sz; X[-1], Z[-1] = ex, ez
    L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
    q = np.arange(0, L[-1], 25.0)
    out = dict(x=np.interp(q, L, X).round(1).tolist(), z=np.interp(q, L, Z).round(1).tolist(), rail=np.interp(q, L, rail).round(2).tolist(),
               ground=G(np.interp(q, L, X), np.interp(q, L, Z)).round(2).tolist(), ds=25.0, cost=float(dist[goal]),
               heading_end=float((goal // NH) % ND * 45.0),
               params={**vars(a), 'price': PRICE, 'limit': LIMIT})
    json.dump(out, open(a.out + '.json', 'w'))
    gr = np.abs(np.diff(rail)) / np.diff(L)
    print(f'{a.out}.json: {L[-1] / 1e3:.1f} km, cost {dist[goal]:,.0f}, {len(path)} steps, max step grade {gr.max() * 100:.1f}%, over 3%: {np.sum(np.diff(L)[gr > 0.0301]) / 1e3:.1f} km')

if __name__ == '__main__':
    main()
