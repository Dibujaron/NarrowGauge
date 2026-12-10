"""Experiment (2026-12-09): locate a stretch of line by growing real track, piece by piece.

The author: "tendrils from the endpoints, which try to find routes to grow together ... I'm not even
sure you'd need an optimization pass after that, if the tendrils grew within criteria." route.py
grows a path cell to cell in 8 directions and knows nothing of curves or grade between cells, so
fit.py and optimize.py have to turn its staircase into track. Here every step of the search *is*
track: a tangent, then (optionally) a circular curve, between two poses of a state lattice, so
whatever the search grows meets the book by construction.

State: a node of a grid (CELL m, in a frame turned so the stretch starts heading along +x) x one
of 16 lattice headings ((1,0), (2,1), (1,1), ...: every tangent along one lands on a node) x rail
height (HS m bins relative to the node's ground) x the hand of the last curve (none, left, right:
a reverse curve needs LIMIT['reverse_tangent'] of tangent first). Pieces ("primitives"): tangents
30-160 m, and tangent-then-arc pieces turning 1-2 lattice headings at radius LIMIT['rmin'] to
LIMIT['rmax'], each solved exactly to end on a node at a lattice heading. Each piece climbs
or falls at one of 13 grades up to the ruling grade, the arc's share compensated for curvature.
The last piece is a connector: an arc and a tangent onto the stretch's end tangent, exactly.

Price of a piece: cost.py's, as route.py tabulates it per m (earthwork on the node's cross-section
across the piece's heading, trestle or tunnel, creek openings and clearance, floodplain, track;
mass haul at the middle of its price range; bridge and portal fixed costs spread per m), plus rise
and fall, steep grade, curvature per degree, a fixed cost per curve, and curve_slowing() at the
piece's grade. A* (heuristic: track price x distance to the end + rise price x height still to
climb; admissible), compiled.

Then the line is scored exactly as optimize.py scores a move (price_move / window_cost: full
cross-sections, grade-line DP with structures, curves), spliced into the whole line in place of
the PIs it replaces, against the line it replaces.

usage: python lattice.py --line reloc/n3c.json --km 23.40 27.00 --out reloc/lat-a
"""
import argparse, json, math, os, sys, time
import numpy as np
import numba as nb
nb.set_num_threads(min(10, nb.config.NUMBA_NUM_THREADS))
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cost
from cost import PRICE, LIMIT, Layout

CELL = float(os.environ.get("UW_LAT_CELL", "12.5"))
HS = float(os.environ.get("UW_LAT_HS", "0.5"))
HMIN, HMAX = -40.0, 45.0
NH = int(round((HMAX - HMIN) / HS)) + 1
NAX = 8                                  # cross-section axes, every 22.5 deg (mod 180)
VEC = [(1, 0), (2, 1), (1, 1), (1, 2), (0, 1), (-1, 2), (-1, 1), (-2, 1),
       (-1, 0), (-2, -1), (-1, -1), (-1, -2), (0, -1), (1, -2), (1, -1), (2, -1)]
NK = len(VEC)
TH = np.array([math.atan2(b, a) for a, b in VEC])
NG = 13                                   # grade choices per piece
SAMP = 10.0                               # m between price samples along a piece

def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi

# ---- the stretch ---------------------------------------------------------------------------
def load_line(path):
    d = json.load(open(path)); PI = np.array(d['pi']); P, R = PI[:, :2], PI[:, 2].copy()
    lay = Layout(P, R); E0 = np.array([d['x'][0], d['z'][0]]); s0 = float(np.linalg.norm(E0 - P[0]))
    return d, P, R, lay, s0

def pose(lay, s0, km, d):
    s = s0 + km * 1000.0; x, z, hd, kap = lay.at(np.array([s]))
    e = float(np.interp(km, d['km'], d['rail']))
    return np.array([x[0], z[0]]), math.atan2(hd[0, 1], hd[0, 0]), e, float(kap[0])

# ---- per-node price table (route.py's cell_tables, over a box, 8 axes, HS bins) ---------------
def tables(G, WF, nodes_xz):
    n = len(nodes_xz); X, Z = nodes_xz[:, 0], nodes_xz[:, 1]; p = PRICE
    lam = (p['borrow'] - p['waste']) / 2
    HLs = np.arange(HMIN, HMAX + 1e-9, HS)
    C = np.full((n, NAX, NH), 1e9, np.float32)
    hand, A, dch = WF.flood(X, Z)
    flood = np.where((hand <= p['flood_h']) & (A >= p['stream_area']) & (dch <= 400),
                     p['stream'] * (1 + np.log10(np.maximum(A, 1e-9) / p['stream_area'])) * (1 - np.clip(hand, 0, None) / (p['flood_h'] + 1)), 0.0)
    qq = np.array([-4.0, 0.0, 4.0])
    Awash = np.zeros(n, np.float32); gmin = np.full(n, np.inf)
    for dx in qq:
        for dz in qq:
            Awash = np.maximum(Awash, WF(X + dx, Z + dz)); gmin = np.fmin(gmin, G(X + dx, Z + dz))
    width = np.where(Awash >= p['wash_area'], 25.0 + 6.0 * np.sqrt(Awash), 0.0)
    fopen = np.minimum(width / CELL, 1.0)
    creek = Awash >= p['stream_area']
    cclr = np.where(creek, p['creek_clear'][0] + p['creek_clear'][1] * np.log10(np.maximum(Awash, p['wash_area']) / p['wash_area']), 0.0)
    bedrel = np.where((A >= p['stream_area']) & (dch <= p['bed_reach']), -hand, np.nan)   # creek bed beside the line, rel. ground
    g = G(X, Z)
    good = np.isfinite(g)
    for ax in range(NAX):
        t = ax * math.pi / NAX; hd = np.tile([math.cos(t), math.sin(t)], (n, 1))
        for s in range(0, n, 20000):
            sl = slice(s, s + 20000)
            g0, ce, cr, fl, wl, dq, _ = cost.sections(G, X[sl], Z[sl], hd[sl], along=CELL / 2)
            HLc = cost.HL
            earth = ce * (p['earth'] - lam) + cr * (p['rock'] - lam) + fl * (p['place'] + lam) + wl * p['wall'] + dq * p['rock'] * p['deep_x']
            earth = np.where(np.isnan(earth), 1e9, earth)
            # onto HS bins
            j = (HLs - HLc[0]); j0 = np.floor(j).astype(int); f = j - j0; j1 = np.minimum(j0 + 1, len(HLc) - 1)
            e2 = np.where((earth[:, j0] >= 1e8) | (earth[:, j1] >= 1e8), 1e9, earth[:, j0] * (1 - f) + earth[:, j1] * f)
            h = HLs[None, :]
            tres = np.where((h >= 1) & (h <= p['trestle_max']), p['trestle'] + p['trestle_h'] * h + p['trestle_h2'] * h * h + p['bridge'] / 150.0, 1e9)
            ck = creek[sl, None]; above = h - (gmin[sl] - g0)[:, None]
            short = np.where(ck & (above < cclr[sl, None]), p['creek_short'], 0.0)
            tres = np.where(ck, tres * (1 + (p['channel_trestle'] - 1) * fopen[sl, None]), tres) + short
            br = bedrel[sl, None]
            below_bed = np.where(np.isfinite(br) & (h < np.nan_to_num(br) + 0.5), p['creek_short'], 0.0)
            e2 = e2 + short + below_bed
            tun = np.where(-h >= p['cover'], p['tunnel'] + p['portals'] / 400.0, 1e9)
            fo = fopen[sl, None]
            ew = np.where((fo > 0) & (h > 1), np.minimum(e2, 1e9) * (1 - fo) + np.minimum(tres, 1e9) * fo, e2)
            c = np.minimum(np.minimum(ew, tres), tun) + flood[sl, None] + p['track']
            c = np.where(np.isfinite(c) & good[sl, None], np.minimum(c, 1e9), 1e9)
            C[sl, ax] = c
    return C, np.where(good, g, np.nan)

# ---- pieces ---------------------------------------------------------------------------------
def primitives(rmin, rmax, rul):
    """Per start heading k: tangents, and tangent-then-arc pieces ending on a node at heading k+-1, k+-2."""
    out = [[] for _ in range(NK)]
    Rs = [r for r in (60, 75, 95, 120, 150, 190, 240, 300, 380, 480, 600) if rmin - 1e-6 <= r <= rmax + 1e-6]
    Ls = (0.0, 15.0, 35.0, 70.0, 120.0)
    for k in range(NK):
        u = np.array([math.cos(TH[k]), math.sin(TH[k])]); n_ = np.array([-u[1], u[0]])
        seen = set(); a, b = VEC[k]; step = math.hypot(a, b) * CELL
        for m in range(1, 40):
            Lm = m * step
            if Lm < LIMIT['reverse_tangent'] - 1e-6: continue
            if Lm > 165: break
            out[k].append(dict(di=a * m, dj=b * m, k1=k, sg=0, L=Lm, R=0.0, D=0.0))
        for dk in (-2, -1, 1, 2):
            k1 = (k + dk) % NK; D = wrap(TH[k1] - TH[k]); sg = 1 if D > 0 else -1
            Av = math.sin(abs(D)) * u + sg * (1 - math.cos(abs(D))) * n_
            for R0 in Rs:
                for L0 in Ls:
                    e = L0 * u + R0 * Av; i, j = int(round(e[0] / CELL)), int(round(e[1] / CELL))
                    if (i, j, k1) in seen: continue
                    M = np.c_[u, Av]
                    try: L, R = np.linalg.solve(M, np.array([i, j], float) * CELL)
                    except np.linalg.LinAlgError: continue
                    if L < -1e-6 or R < rmin - 1e-6 or R > rmax + 1e-6: continue
                    if L + R * abs(D) > 260: continue
                    seen.add((i, j, k1))
                    out[k].append(dict(di=i, dj=j, k1=k1, sg=sg, L=max(L, 0.0), R=R, D=D))
    return out

def piece_points(x0, z0, th, L, R, D, ds=SAMP):
    """Sample points (x, z, heading, s) along a tangent L then an arc (R, D) from (x0, z0, th)."""
    S = L + R * abs(D); n = max(2, int(math.ceil(S / ds)))
    s = (np.arange(n) + 0.5) * S / n
    u = np.array([math.cos(th), math.sin(th)]); sg = 1 if D > 0 else -1
    x = np.empty(n); z = np.empty(n); h = np.empty(n)
    for q, sq in enumerate(s):
        if sq <= L or R == 0:
            x[q], z[q], h[q] = x0 + u[0] * sq, z0 + u[1] * sq, th
        else:
            a = (sq - L) / R; c = np.array([x0, z0]) + u * L + sg * R * np.array([-u[1], u[0]])
            t2 = th + sg * a; x[q] = c[0] + sg * R * math.sin(t2); z[q] = c[1] - sg * R * math.cos(t2); h[q] = t2
    return x, z, h, s, S

def curve_parts(R, D, grade):
    """Curve slowing as fixed + per-radian: curve_slowing is linear in D above 0.5 deg."""
    if R <= 0: return 0.0, 0.0
    d1 = 0.2
    c1 = cost.curve_slowing(np.array([d1]), np.array([R]), np.array([grade]))[0]
    c2 = cost.curve_slowing(np.array([2 * d1]), np.array([R]), np.array([grade]))[0]
    return 2 * c1 - c2, (c2 - c1) / d1

def pack(prims, rul):
    """Flatten pieces for the search: per piece its end, samples (node offsets, axis, fraction of
    length) and per grade choice its target rise, extra cost and new-curve cost."""
    p = PRICE; comp_k = LIMIT['comp'] / 100 * 1746.4
    rows = []; samp = []; off = np.zeros(NK + 1, np.int64)
    for k in range(NK):
        off[k] = len(rows)
        for q in prims[k]:
            x, z, h, s, S = piece_points(0.0, 0.0, TH[k], q['L'], q['R'], q['D'])
            Larc = q['R'] * abs(q['D']); comp = comp_k / q['R'] if q['R'] > 0 else 0.0
            dhmax = q['L'] * rul + Larc * max(rul - comp, 0.0)
            ch = []
            for f in np.linspace(-1, 1, NG):
                dh = f * dhmax; gr = dh / S
                steep = sum(c * S for t, c in p['steep'] if abs(gr) + (comp * Larc / S) > t)
                extra = p['rise'] * abs(dh) + steep
                fixed = 0.0
                if q['sg'] != 0:
                    fx, per = curve_parts(q['R'], abs(q['D']), gr)
                    extra += p['curve_deg'] * math.degrees(abs(q['D'])) + per * abs(q['D'])
                    fixed = p['curve'] + fx
                ch.append((dh, extra, fixed))
            ax = np.round(((h % math.pi) / (math.pi / NAX))).astype(int) % NAX
            si = np.round(x / CELL).astype(int); sj = np.round(z / CELL).astype(int)
            w = np.full(len(s), S / len(s))
            rows.append((q['di'], q['dj'], q['k1'], q['sg'], q['L'], q['R'], q['D'], S, dhmax, len(samp), len(s), ch))
            for t in range(len(s)): samp.append((si[t], sj[t], ax[t], s[t] / S, w[t]))
    off[NK] = len(rows)
    P_i = np.array([[r[0], r[1], r[2], r[3], r[9], r[10]] for r in rows], np.int64)
    P_f = np.array([[r[4], r[5], r[6], r[7], r[8]] for r in rows], np.float64)
    CH = np.array([r[11] for r in rows], np.float64)            # (np, NG, 3)
    SM = np.array(samp, np.float64)
    return off, P_i, P_f, CH, SM

# ---- the search -----------------------------------------------------------------------------
@nb.njit
def _cost_samples(C, gn, NI, NJ, i0, j0, e0, dh, SM, s0, ns):
    acc = 0.0
    for t in range(s0, s0 + ns):
        ii = i0 + int(SM[t, 0]); jj = j0 + int(SM[t, 1])
        if ii < 0 or jj < 0 or ii >= NI or jj >= NJ: return 1e18
        nd = jj * NI + ii; gg = gn[nd]
        if not (gg == gg): return 1e18
        e = e0 + SM[t, 3] * dh
        hb = int(round((e - gg - HMIN) / HS))
        if hb < 0 or hb >= NH: return 1e18
        c = C[nd, int(SM[t, 2]), hb]
        if c >= 1e8: return 1e18
        acc += c * SM[t, 4]
    return acc

@nb.njit(parallel=True)
def _succ(C, gn, NI, NJ, q0, nq, P_i, P_f, CH, SM, i0, j0, e0, sg, rev_t, BC, BV, BH):
    """Price every piece and grade from one state, in parallel: BC cost (1e18 none), BV next state."""
    for qq in nb.prange(nq):
        q = q0 + qq
        for c_ in range(CH.shape[1]): BC[qq, c_] = 1e18
        di = P_i[q, 0]; dj = P_i[q, 1]; k1 = P_i[q, 2]; psg = P_i[q, 3]; s0 = P_i[q, 4]; ns = P_i[q, 5]
        L = P_f[q, 0]
        if psg != 0 and sg != 0 and ((sg == 1 and psg < 0) or (sg == 2 and psg > 0)) and L < rev_t: continue
        i1 = i0 + di; j1 = j0 + dj
        if i1 < 0 or j1 < 0 or i1 >= NI or j1 >= NJ: continue
        nd1 = j1 * NI + i1; g1 = gn[nd1]
        if not (g1 == g1): continue
        newc = psg != 0 and (L > 1.0 or sg == 0 or (sg == 1) != (psg > 0))
        sg1 = 0 if psg == 0 else (1 if psg > 0 else 2)
        dhmax = P_f[q, 4]
        last_hb = -1
        for c_ in range(CH.shape[1]):
            et = e0 + CH[q, c_, 0]
            hb1 = int(round((et - g1 - HMIN) / HS))
            if hb1 < 0 or hb1 >= NH or hb1 == last_hb: continue
            last_hb = hb1
            dh = g1 + HMIN + hb1 * HS - e0
            if abs(dh) > dhmax + 0.01: continue
            cs = _cost_samples(C, gn, NI, NJ, i0, j0, e0, dh, SM, s0, ns)
            if cs >= 1e17: continue
            BC[qq, c_] = cs + CH[q, c_, 1] + (CH[q, c_, 2] if newc else 0.0)
            BV[qq, c_] = ((nd1 * NK + k1) * NH + hb1) * 3 + sg1

@nb.njit(parallel=True)
def _succb(C, gn, NI, NJ, off, nb_, BI, BJ, BE, BK, BS, P_i, P_f, CH, SM, rev_t, BCb, BVb):
    """_succ for a batch of states, (state, piece) pairs spread over the threads."""
    mq = BCb.shape[1]
    for w in nb.prange(nb_ * mq):
        t = w // mq; qq = w % mq; k = BK[t]
        if qq >= off[k + 1] - off[k]:
            continue
        _succ1(C, gn, NI, NJ, off[k] + qq, P_i, P_f, CH, SM, BI[t], BJ[t], BE[t], BS[t], rev_t, BCb[t, qq], BVb[t, qq])

@nb.njit
def _succ1(C, gn, NI, NJ, q, P_i, P_f, CH, SM, i0, j0, e0, sg, rev_t, oc, ov):
    for c_ in range(CH.shape[1]): oc[c_] = 1e18
    di = P_i[q, 0]; dj = P_i[q, 1]; k1 = P_i[q, 2]; psg = P_i[q, 3]; s0 = P_i[q, 4]; ns = P_i[q, 5]
    L = P_f[q, 0]
    if psg != 0 and sg != 0 and ((sg == 1 and psg < 0) or (sg == 2 and psg > 0)) and L < rev_t: return
    i1 = i0 + di; j1 = j0 + dj
    if i1 < 0 or j1 < 0 or i1 >= NI or j1 >= NJ: return
    nd1 = j1 * NI + i1; g1 = gn[nd1]
    if not (g1 == g1): return
    newc = psg != 0 and (L > 1.0 or sg == 0 or (sg == 1) != (psg > 0))
    sg1 = 0 if psg == 0 else (1 if psg > 0 else 2)
    dhmax = P_f[q, 4]; last_hb = -1
    for c_ in range(CH.shape[1]):
        et = e0 + CH[q, c_, 0]
        hb1 = int(round((et - g1 - HMIN) / HS))
        if hb1 < 0 or hb1 >= NH or hb1 == last_hb: continue
        last_hb = hb1
        dh = g1 + HMIN + hb1 * HS - e0
        if abs(dh) > dhmax + 0.01: continue
        cs = _cost_samples(C, gn, NI, NJ, i0, j0, e0, dh, SM, s0, ns)
        if cs >= 1e17: continue
        oc[c_] = cs + CH[q, c_, 1] + (CH[q, c_, 2] if newc else 0.0)
        ov[c_] = ((nd1 * NK + k1) * NH + hb1) * 3 + sg1

@nb.njit
def _connector(C, gn, NI, NJ, px, pz, th, e0, sgp, gx, gz, gth, ge, rmin, rmax, rul, comp_k, rev_t, pr, hs_tab_R, cell):
    """Arc then tangent from pose (px, pz, th) onto the end tangent through (gx, gz) at gth, rail
    from e0 to ge. Returns (cost, R, D, Ls) or cost 1e18."""
    D = gth - th
    while D > math.pi: D -= 2 * math.pi
    while D <= -math.pi: D += 2 * math.pi
    ux, uz = math.cos(th), math.sin(th); nx, nz = -uz, ux
    gux, guz = math.cos(gth), math.sin(gth); gnx, gnz = -guz, gux
    if abs(D) < 1e-6:
        lat = gnx * (px - gx) + gnz * (pz - gz)
        if abs(lat) > 0.5: return 1e18, 0.0, 0.0, 0.0
        R = 0.0; Ls = gux * (gx - px) + guz * (gz - pz); qx, qz = px, pz
        if Ls < 1.0: return 1e18, 0.0, 0.0, 0.0
    else:
        sg = 1.0 if D > 0 else -1.0
        if sgp != 0 and ((sgp == 1 and sg < 0) or (sgp == 2 and sg > 0)): return 1e18, 0.0, 0.0, 0.0
        Ax = math.sin(abs(D)) * ux + sg * (1 - math.cos(abs(D))) * nx
        Az = math.sin(abs(D)) * uz + sg * (1 - math.cos(abs(D))) * nz
        den = gnx * Ax + gnz * Az
        if abs(den) < 1e-9: return 1e18, 0.0, 0.0, 0.0
        R = (gnx * (gx - px) + gnz * (gz - pz)) / den
        if R < rmin or R > rmax: return 1e18, 0.0, 0.0, 0.0
        qx = px + R * Ax; qz = pz + R * Az
        Ls = gux * (gx - qx) + guz * (gz - qz)
        if Ls < 0.0: return 1e18, 0.0, 0.0, 0.0
    Larc = R * abs(D); S = Larc + Ls
    comp = comp_k / R if R > 0 else 0.0
    dh = ge - e0
    if abs(dh) > Ls * rul + Larc * max(rul - comp, 0.0) + 0.05: return 1e18, 0.0, 0.0, 0.0
    # sample
    n = max(2, int(math.ceil(S / 10.0))); acc = 0.0
    sgn = 1.0 if D > 0 else -1.0
    for q in range(n):
        s = (q + 0.5) * S / n
        if s <= Larc and R > 0:
            a = s / R; cx = px + sgn * R * nx; cz = pz + sgn * R * nz; t2 = th + sgn * a
            x = cx + sgn * R * math.sin(t2); z = cz - sgn * R * math.cos(t2); hh = t2
        else:
            x = qx + gux * (s - Larc); z = qz + guz * (s - Larc); hh = gth
        ii = int(round(x / cell)); jj = int(round(z / cell))
        if ii < 0 or jj < 0 or ii >= NI or jj >= NJ: return 1e18, 0.0, 0.0, 0.0
        nd = jj * NI + ii; gg = gn[nd]
        if not (gg == gg): return 1e18, 0.0, 0.0, 0.0
        e = e0 + dh * s / S; hb = int(round((e - gg - HMIN) / HS))
        if hb < 0 or hb >= NH: return 1e18, 0.0, 0.0, 0.0
        hm = hh % math.pi; ax = int(round(hm / (math.pi / 8))) % 8
        c = C[nd, ax, hb]
        if c >= 1e8: return 1e18, 0.0, 0.0, 0.0
        acc += c * S / n
    acc += pr[0] * abs(dh)
    gr = abs(dh) / S + comp * Larc / S
    if gr > pr[1]: acc += pr[2] * S
    if R > 0:
        # curve: per degree, per curve, slowing at R from the table (fixed, per rad at level)
        k = 0
        for q in range(len(hs_tab_R) - 1):
            if hs_tab_R[q + 1, 0] <= R: k = q + 1
        acc += pr[3] * abs(D) * 180 / math.pi + pr[4] + hs_tab_R[k, 1] + hs_tab_R[k, 2] * abs(D)
    return acc, R, D, Ls

@nb.njit
def _astar(C, gn, NI, NJ, off, P_i, P_f, CH, SM, si, sj, sk, se, gx, gz, gth, ge, rmin, rmax, rul, comp_k, rev_t,
           pr, hs_tab_R, cell, wA, conn_r, max_exp, HG, H3):
    NS = NI * NJ * NK * NH * 3
    dist = np.full(NS, np.float32(3e38)); par = np.full(NS, -1, np.int32); pid = np.full(NS, -1, np.int32)
    cap = 1 << 24; hv = np.empty(cap, np.float64); hi = np.empty(cap, np.int64); hn = 0
    nd0 = sj * NI + si; hb0 = int(round((se - gn[nd0] - HMIN) / HS))
    st0 = ((nd0 * NK + sk) * NH + hb0) * 3
    dist[st0] = 0.0; hv[0] = 0.0; hi[0] = st0; hn = 1
    best = 1e18; best_st = -1; best_R = 0.0; best_D = 0.0; best_L = 0.0
    nexp = 0
    mq = 0
    for k in range(NK): mq = max(mq, off[k + 1] - off[k])
    BC = np.empty((mq, CH.shape[1])); BV = np.empty((mq, CH.shape[1]), np.int64); BH = np.empty((mq, CH.shape[1]), np.int64)
    NB_ = 32
    BU = np.empty(NB_, np.int64); BD0 = np.empty(NB_); BE = np.empty(NB_); BI = np.empty(NB_, np.int64); BJ = np.empty(NB_, np.int64)
    BK = np.empty(NB_, np.int64); BS = np.empty(NB_, np.int64)
    BCb = np.empty((NB_, mq, CH.shape[1])); BVb = np.empty((NB_, mq, CH.shape[1]), np.int64)
    stop = False
    while hn > 0 and not stop:
        nb_ = 0
        while hn > 0 and nb_ < NB_:
            f = hv[0]; u = hi[0]
            hn -= 1
            if hn > 0:
                hv[0] = hv[hn]; hi[0] = hi[hn]; i = 0
                while True:
                    l = 2 * i + 1; r_ = l + 1; m = i
                    if l < hn and hv[l] < hv[m]: m = l
                    if r_ < hn and hv[r_] < hv[m]: m = r_
                    if m == i: break
                    hv[m], hv[i] = hv[i], hv[m]; hi[m], hi[i] = hi[i], hi[m]; i = m
            if f >= best: stop = True; break
            sg = u % 3; hb = (u // 3) % NH; k = (u // (3 * NH)) % NK; nd = u // (3 * NH * NK)
            d0 = dist[u]; i0 = nd % NI; j0 = nd // NI; e0 = gn[nd] + HMIN + hb * HS
            if f > (d0 + wA * max(H3[nd, hb], HG[nd] + pr[0] * abs(ge - e0))) * (1 + 1e-6) + 1e-3: continue
            dup = False
            for t in range(nb_):
                if BU[t] == u: dup = True
            if dup: continue
            nexp += 1
            if nexp % 1000000 == 0: print(nexp, f, d0, hn)
            if nexp > max_exp: stop = True; break
            px = i0 * cell; pz = j0 * cell
            if math.hypot(gx - px, gz - pz) < conn_r:
                c, R, D, Ls = _connector(C, gn, NI, NJ, px, pz, TH_[k], e0, sg, gx, gz, gth, ge, rmin, rmax, rul, comp_k, rev_t, pr, hs_tab_R, cell)
                if c < 1e17 and d0 + c < best:
                    best = d0 + c; best_st = u; best_R = R; best_D = D; best_L = Ls
            BU[nb_] = u; BD0[nb_] = d0; BE[nb_] = e0; BI[nb_] = i0; BJ[nb_] = j0; BK[nb_] = k; BS[nb_] = sg; nb_ += 1
        if nb_ == 0: continue
        _succb(C, gn, NI, NJ, off, nb_, BI, BJ, BE, BK, BS, P_i, P_f, CH, SM, rev_t, BCb, BVb)
        for t in range(nb_):
            u = BU[t]; d0 = BD0[t]; k = BK[t]
            if dist[u] < d0: continue
            nq = off[k + 1] - off[k]
            for qq in range(nq):
                q = off[k] + qq
                for c_ in range(CH.shape[1]):
                    cs = BCb[t, qq, c_]
                    if cs >= 1e17: continue
                    nc = d0 + cs; v = BVb[t, qq, c_]
                    if nc < dist[v]:
                        dist[v] = nc; par[v] = u; pid[v] = q * 16 + c_
                        nd1 = v // (3 * NH * NK); hb1 = (v // 3) % NH
                        fv = nc + wA * max(H3[nd1, hb1], HG[nd1] + pr[0] * abs(ge - (gn[nd1] + HMIN + hb1 * HS)))
                        if hn >= cap:
                            cap2 = cap * 2; hv2 = np.empty(cap2, np.float64); hi2 = np.empty(cap2, np.int64)
                            hv2[:hn] = hv[:hn]; hi2[:hn] = hi[:hn]; hv = hv2; hi = hi2; cap = cap2
                        i = hn; hn += 1; hv[i] = fv; hi[i] = v
                        while i > 0:
                            pp = (i - 1) // 2
                            if hv[pp] <= hv[i]: break
                            hv[pp], hv[i] = hv[i], hv[pp]; hi[pp], hi[i] = hi[i], hi[pp]; i = pp
    # path back
    path = np.empty(100000, np.int64); npth = 0; u = best_st
    while u >= 0 and npth < 100000:
        path[npth] = u; npth += 1; u = par[u]
    pids = np.empty(npth, np.int64)
    for t in range(npth): pids[t] = pid[path[t]]
    return best, path[:npth][::-1].copy(), pids[::-1].copy(), best_R, best_D, best_L, nexp

TH_ = TH.copy()

@nb.njit
def _h3(Cc, NCI, NCJ, NE, ccell, gci, gcj, geb, maxb, maxd, rise, ebin):
    """Lower bound on the cost from (cell, rail height bin) to the end: backward Dijkstra over
    ccell-m cells x ebin-m rail heights, 8 neighbours, climbing up to maxb bins a step (the ruling
    grade, rounded up), each step at the cheaper of its two cells' least price at that height."""
    n = NCI * NCJ * NE; D = np.full(n, 1e18); done = np.zeros(n, np.uint8)
    cap = 1 << 22; hv = np.empty(cap); hi = np.empty(cap, np.int64); hn = 0
    s0 = (gcj * NCI + gci) * NE + geb; D[s0] = 0.0; hv[0] = 0.0; hi[0] = s0; hn = 1
    di = np.array([1, 1, 0, -1, -1, -1, 0, 1]); dj = np.array([0, 1, 1, 1, 0, -1, -1, -1])
    while hn > 0:
        u = hi[0]; hn -= 1
        if hn > 0:
            hv[0] = hv[hn]; hi[0] = hi[hn]; i = 0
            while True:
                l = 2 * i + 1; r_ = l + 1; m = i
                if l < hn and hv[l] < hv[m]: m = l
                if r_ < hn and hv[r_] < hv[m]: m = r_
                if m == i: break
                hv[m], hv[i] = hv[i], hv[m]; hi[m], hi[i] = hi[i], hi[m]; i = m
        if done[u]: continue
        done[u] = 1; c = u // NE; eb = u % NE; ui = c % NCI; uj = c // NCI
        for q in range(8):
            vi = ui + di[q]; vj = uj + dj[q]
            if vi < 0 or vj < 0 or vi >= NCI or vj >= NCJ: continue
            vc = vj * NCI + vi; diag = di[q] != 0 and dj[q] != 0
            L = ccell * (1.4142135 if diag else 1.0); mb = maxd if diag else maxb
            for de in range(-mb, mb + 1):
                e2 = eb + de
                if e2 < 0 or e2 >= NE: continue
                v = vc * NE + e2
                if done[v]: continue
                cc = min(Cc[c, eb], Cc[vc, e2])
                if cc >= 1e8: continue
                nc = D[u] + L * cc + rise * abs(de) * ebin
                if nc < D[v]:
                    D[v] = nc
                    if hn >= cap:
                        cap2 = cap * 2; hv2 = np.empty(cap2); hi2 = np.empty(cap2, np.int64)
                        hv2[:hn] = hv[:hn]; hi2[:hn] = hi[:hn]; hv = hv2; hi = hi2; cap = cap2
                    i = hn; hn += 1; hv[i] = nc; hi[i] = v
                    while i > 0:
                        pp = (i - 1) // 2
                        if hv[pp] <= hv[i]: break
                        hv[pp], hv[i] = hv[i], hv[pp]; hi[pp], hi[i] = hi[i], hi[pp]; i = pp
    return D

def heur3(C, gn, NI, NJ, gF, e_g, rul):
    """Per (node, rail height bin HS rel. node ground): lower bound to the end (see _h3), as a
    float32 table over nodes x NH."""
    f = 2; ccell = CELL * f; EB = 0.25
    NCI, NCJ = (NI + f - 1) // f, (NJ + f - 1) // f
    emin = np.nanmin(gn) + HMIN; emax = np.nanmax(gn) + HMAX; NE = int((emax - emin) / EB) + 2
    Cn = C.min(axis=1)                                            # node x NH: any heading
    Cc = np.full((NCI * NCJ, NE), 1e9)
    ii, jj = np.meshgrid(np.arange(NI), np.arange(NJ)); cid = ((jj // f) * NCI + ii // f).ravel()
    HLs = np.arange(NH) * HS + HMIN
    for nd in np.flatnonzero(np.isfinite(gn)):
        eb = np.floor((gn[nd] + HLs - emin) / EB).astype(int)
        for b in (eb, eb + 1):                                    # the bins this height touches
            np.minimum.at(Cc[cid[nd]], b, Cn[nd])
    # the ruling grade itself (a grid path is up to 8% longer than the line it stands for, so this
    # is a little short of a strict bound on climbs; the search is weighted anyway)
    maxb = int(math.floor(rul * ccell / EB + 1e-6)); maxd = int(math.floor(rul * ccell * 1.4142135 / EB + 1e-6))
    gci, gcj = int(round(gF[0] / CELL)) // f, int(round(gF[1] / CELL)) // f
    D = _h3(Cc, NCI, NCJ, NE, ccell, gci, gcj, int((e_g - emin) / EB), maxb, maxd, PRICE['rise'], EB)
    D = D.reshape(NCI * NCJ, NE)
    H = np.full((NI * NJ, NH), np.float32(1e18), np.float32)
    slack = 1.5 * ccell * PRICE['track']                          # a node is up to a cell from its cell's lattice
    for nd in np.flatnonzero(np.isfinite(gn)):
        eb = np.clip(np.round((gn[nd] + HLs - emin) / EB).astype(int), 0, NE - 1)
        v = np.minimum(D[cid[nd], eb], np.minimum(D[cid[nd], np.clip(eb - 1, 0, NE - 1)], D[cid[nd], np.clip(eb + 1, 0, NE - 1)]))
        H[nd] = np.maximum(0.92 * v - slack, 0.0)
    return H

@nb.njit
def _hgrid(Cmin, NI, NJ, gi, gj, cell):
    """Least cost from every node to the end node over the 8-neighbour grid at each node's cheapest
    price per m (any heading, any rail height): a lower bound on any line's cost to the end once
    scaled by 0.92 (a grid path runs up to 8% longer than the straight one)."""
    n = NI * NJ; D = np.full(n, 1e18); done = np.zeros(n, np.uint8)
    hv = np.empty(8 * n + 8); hi = np.empty(8 * n + 8, np.int64); hn = 0
    g0 = gj * NI + gi; D[g0] = 0.0; hv[0] = 0.0; hi[0] = g0; hn = 1
    di = np.array([1, 1, 0, -1, -1, -1, 0, 1]); dj = np.array([0, 1, 1, 1, 0, -1, -1, -1])
    while hn > 0:
        u = hi[0]; hn -= 1
        if hn > 0:
            hv[0] = hv[hn]; hi[0] = hi[hn]; i = 0
            while True:
                l = 2 * i + 1; r_ = l + 1; m = i
                if l < hn and hv[l] < hv[m]: m = l
                if r_ < hn and hv[r_] < hv[m]: m = r_
                if m == i: break
                hv[m], hv[i] = hv[i], hv[m]; hi[m], hi[i] = hi[i], hi[m]; i = m
        if done[u]: continue
        done[u] = 1; ui = u % NI; uj = u // NI
        for q in range(8):
            vi = ui + di[q]; vj = uj + dj[q]
            if vi < 0 or vj < 0 or vi >= NI or vj >= NJ: continue
            v = vj * NI + vi
            if done[v]: continue
            L = cell * (1.4142135 if di[q] != 0 and dj[q] != 0 else 1.0)
            c = D[u] + L * 0.5 * (Cmin[u] + Cmin[v])
            if c < D[v]:
                D[v] = c; i = hn; hn += 1; hv[i] = c; hi[i] = v
                while i > 0:
                    pp = (i - 1) // 2
                    if hv[pp] <= hv[i]: break
                    hv[pp], hv[i] = hv[i], hv[pp]; hi[pp], hi[i] = hi[i], hi[pp]; i = pp
    return D

# ---- line from the search ----------------------------------------------------------------------
def to_pis(path, pids, NI, P_i, P_f, org, rot, conn, cell, e_hb):
    """Replay the pieces in world coordinates: PIs (x, z, R) of every arc."""
    u0 = np.array([math.cos(rot), math.sin(rot)]); n0 = np.array([-u0[1], u0[0]])
    W = lambda x, y: org + x * u0 + y * n0
    pis = []; pts = []
    for t, st in enumerate(path):
        nd = st // (3 * NH * NK); k = (st // (3 * NH)) % NK
        x, y = (nd % NI) * cell, (nd // NI) * cell
        pts.append(W(x, y))
        if t + 1 < len(path):
            q = pids[t + 1] // 16; L, R, D = P_f[q, 0], P_f[q, 1], P_f[q, 2]
        else:
            R, D, L = conn; L = 0.0
        if R > 0 and abs(D) > 1e-9:
            th = TH[k]; T = R * math.tan(abs(D) / 2)
            pi = np.array([x, y]) + (L + T) * np.array([math.cos(th), math.sin(th)])
            pis.append((*W(*pi), R, D))
    # merge runs of same-hand arcs at one radius with no tangent between (one curve, one PI)
    out = []
    for p in pis:
        if out and abs(out[-1][2] - p[2]) < 0.5 and np.sign(out[-1][3]) == np.sign(p[3]) and abs(out[-1][3] + p[3]) < math.radians(150):
            a = out[-1]; Ta = a[2] * math.tan(abs(a[3]) / 2); Tb = p[2] * math.tan(abs(p[3]) / 2)
            # arcs touch if |PIa - PIb| == Ta + Tb
            if abs(math.hypot(p[0] - a[0], p[1] - a[1]) - (Ta + Tb)) < 0.05:
                # merged PI: on a's incoming tangent at the merged curve's T from a's start
                tha = math.atan2(p[1] - a[1], p[0] - a[0]) - a[3]        # incoming heading of a
                uin = np.array([math.cos(tha), math.sin(tha)])
                bc = np.array(a[:2]) - uin * Ta; D = a[3] + p[3]; T = a[2] * math.tan(abs(D) / 2)
                out[-1] = (*(bc + uin * T), a[2], D); continue
        out.append(p)
    return np.array([(p[0], p[1], p[2]) for p in out]), np.array(pts)

# ---- main --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--line', default='reloc/n3c.json'); ap.add_argument('--km', type=float, nargs=2, required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--margin', type=float, default=600.0)
    ap.add_argument('--ruling', type=float, default=0.03); ap.add_argument('--weight', type=float, default=1.0, help='weighted A* (1 = optimal)')
    ap.add_argument('--max-exp', type=int, default=60_000_000)
    ap.add_argument('--helpers', default='none')
    a = ap.parse_args()
    os.environ['UW_RULING'] = str(a.ruling); PRICE['ruling'] = a.ruling; os.environ['UW_HELPERS'] = a.helpers
    import optimize
    t0 = time.time()
    d, P, R, lay, s0 = load_line(a.line)
    (ps, th0, e_s, k_s), (pg, thg, e_g, k_g) = pose(lay, s0, a.km[0], d), pose(lay, s0, a.km[1], d)
    assert k_s == 0 and k_g == 0, 'stretch ends must lie on tangents'
    # frame: origin at the start, +x along its heading
    u0 = np.array([math.cos(th0), math.sin(th0)]); n0 = np.array([-u0[1], u0[0]])
    toF = lambda q: np.array([(q - ps) @ u0, (q - ps) @ n0])
    km = np.array(d['km']); sel = (km >= a.km[0]) & (km <= a.km[1])
    Fp = np.array([toF(np.array(q)) for q in zip(np.array(d['x'])[sel], np.array(d['z'])[sel])])
    lo = Fp.min(0) - a.margin; hi = Fp.max(0) + a.margin
    i_lo, j_lo = int(math.floor(lo[0] / CELL)), int(math.floor(lo[1] / CELL))
    NI, NJ = int(math.ceil(hi[0] / CELL)) - i_lo + 1, int(math.ceil(hi[1] / CELL)) - j_lo + 1
    org = ps + i_lo * CELL * u0 + j_lo * CELL * n0          # node (0, 0)
    ii, jj = np.meshgrid(np.arange(NI), np.arange(NJ))
    F = np.c_[ii.ravel(), jj.ravel()] * CELL
    XZ = org + F[:, :1] * u0 + F[:, 1:] * n0
    NS = NI * NJ * NK * NH * 3
    print(f'box {NI * CELL / 1e3:.1f} x {NJ * CELL / 1e3:.1f} km, {NI * NJ} nodes, {NS / 1e6:.0f} M states (~{NS * 10 / 1e9:.1f} GB)', flush=True)
    G = cost.Ground(); WF = cost.Washes(G)
    C, gn = tables(G, WF, XZ)
    print(f'price tables {time.time() - t0:.0f} s', flush=True)
    rul = PRICE['ruling']; rmin, rmax = LIMIT['rmin'], LIMIT['rmax']
    prims = primitives(rmin, rmax, rul)
    off, P_i, P_f, CH, SM = pack(prims, rul)
    print(f'{len(P_i)} pieces ({len(P_i) / NK:.0f} per heading), {len(SM)} samples', flush=True)
    comp_k = LIMIT['comp'] / 100 * 1746.4
    tabR = np.array([[r, *curve_parts(r, 1.0, 0.0)] for r in np.arange(rmin, rmax + 1, 5.0)])
    pr = np.array([PRICE['rise'], PRICE['steep'][0][0], PRICE['steep'][0][1], PRICE['curve_deg'], PRICE['curve'], PRICE['track']])
    sF = toF(ps) - np.array([i_lo, j_lo]) * CELL; gF = toF(pg) - np.array([i_lo, j_lo]) * CELL
    si, sj = int(round(sF[0] / CELL)), int(round(sF[1] / CELL)); assert abs(sF[0] - si * CELL) < 1e-6 and abs(sF[1] - sj * CELL) < 1e-6
    gth = wrap(thg - th0)
    Cmin = np.where(np.isfinite(gn), C.min(axis=(1, 2)), 1e9).astype(np.float64)
    gi, gj = int(round(gF[0] / CELL)), int(round(gF[1] / CELL))
    HG = 0.92 * _hgrid(Cmin, NI, NJ, gi, gj, CELL)
    HG = HG - 0.92 * 15.0 * min(Cmin[gj * NI + gi], 1e4)          # the end is up to ~9 m off its node
    HG = np.maximum(HG, 0.0)
    t2 = time.time(); H3 = heur3(C, gn, NI, NJ, gF, e_g, rul)
    hb_s = int(round((e_s - gn[sj * NI + si] - HMIN) / HS))
    print(f'2.5D heuristic {time.time() - t2:.0f} s: start {H3[sj * NI + si, hb_s]:,.0f}', flush=True)
    print(f'heuristic: start {HG[sj * NI + si]:,.0f} (+ rise {PRICE["rise"] * abs(e_g - e_s):,.0f})', flush=True)
    t1 = time.time()
    best, path, pids, cR, cD, cL, nexp = _astar(C, gn.astype(np.float64), NI, NJ, off, P_i, P_f, CH, SM, si, sj, 0, e_s,
                                                 gF[0], gF[1], gth, e_g, rmin, rmax, rul, comp_k, LIMIT['reverse_tangent'],
                                                 pr, tabR, CELL, a.weight, 700.0, a.max_exp, HG, H3)
    print(f'search {time.time() - t1:.0f} s, {nexp / 1e6:.2f} M expansions, cost {best:,.0f}', flush=True)
    if best >= 1e17: print('no line found'); return
    pis, nodes = to_pis(path, pids, NI, P_i, P_f, org, th0, (cR, cD, cL), CELL, None)
    rail_nodes = [gn[st // (3 * NH * NK)] + HMIN + ((st // 3) % NH) * HS for st in path]
    # splice: PIs strictly inside the stretch replaced
    i0 = int(np.searchsorted(lay.BC, s0 + a.km[0] * 1000)); i1 = int(np.searchsorted(lay.BC, s0 + a.km[1] * 1000)) - 1
    print(f'replaces n3c PIs {i0}..{i1} ({i1 - i0 + 1} curves) with {len(pis)}', flush=True)
    newP, newR = pis[:, :2], pis[:, 2]
    # score as optimize.py prices a move
    optimize._init()
    rail_s = s0 + np.array(d['km']) * 1000; rail = np.array(d['rail']); lam = np.array(d['lam'])
    pts_s = np.arange(s0, lay.length, 10.0); px, pz, _, _ = lay.at(pts_s)
    fr = np.array(d['frozen'], bool); E1 = np.array([d['x'][-1], d['z'][-1]]); s1 = lay.length - np.linalg.norm(E1 - P[-1])
    ctx = (P, R, fr, s0, s1, E1, rail_s, rail, rail_s, lam, np.c_[px, pz], pts_s, rail_s, np.array(d['helper']))
    r = optimize.price_move((ctx, (i0, i1, newP, list(newR))))
    print(f'optimizer scoring: change {r[0]:+,.0f}', flush=True)
    res = dict(stretch=a.km, search_cost=best, expansions=int(nexp), seconds=time.time() - t0, delta=float(r[0]),
               pi_new=pis.tolist(), replaced=[i0, i1], nodes=nodes.tolist(), rail_nodes=list(map(float, rail_nodes)), ruling=rul, rmax=rmax)
    if math.isfinite(r[0]):
        _, mv, R2, wa, wb_o, wb_n, aa, b_old = r
        P2, R2c = optimize.apply_move(P, R, mv); R2c = R2
        lay2 = Layout(P2, R2c)
        e_a = np.interp(wa, rail_s, rail); e_b = np.interp(wb_o, rail_s, rail)
        lam_fn = lambda s: np.interp(s, rail_s, lam)
        out = {}
        b_new = b_old + (wb_n - wb_o); sh = lambda s: np.where(s > b_new, s - (b_new - b_old), s)
        gr_o = cost.grade_of(rail_s, rail)
        for nm, L_, wb, i_a, i_b, lf, gf, bb in (('n3c', lay, wb_o, i0 - 1, i1 + 1, lam_fn, gr_o, b_old),
                                                  ('lattice', lay2, wb_n, i0 - 1, i0 + len(newR), lambda s: lam_fn(sh(s)), lambda s: gr_o(sh(s)), b_new)):
            c, st, prof = optimize.window_cost(L_, wa, wb, e_a, e_b, lf, i_a, i_b, want=True, anchors=(aa, bb), modes=(0, 0), grade_fn=gf)
            s_ = prof['state']; ends = lambda v: int(np.sum(np.diff(np.r_[0, s_ == v].astype(int)) == 1))
            Dg = np.degrees(np.abs(L_.D[i_a:i_b + 1])); Rr = L_.R[i_a:i_b + 1]
            out[nm] = dict(cost=c, length=float(wb - wa), curves=int(np.sum(Dg > 0.5)), deg=float(Dg.sum()), rmin=float(Rr[Dg > 0.5].min()) if (Dg > 0.5).any() else 0,
                           trestles=ends(1), trestle_m=float(np.sum(st['wt'][s_ == 1])), tunnels=ends(2), tunnel_m=float(np.sum(st['wt'][s_ == 2])),
                           cut_m3=float(np.sum(prof['cut_e'] + prof['cut_r'])), fill_m3=float(np.sum(prof['fill'])),
                           max_grade=float(np.max(np.abs(np.diff(prof['rail'])) / st['ds']) * 100),
                           x=st['x'].tolist(), z=st['z'].tolist(), s=st['s'].tolist(), rail=prof['rail'].tolist(), ground=st['g0'].tolist(), state=s_.tolist())
            print(f"  {nm}: window {out[nm]['length'] / 1e3:.2f} km cost {c:,.0f}; {out[nm]['curves']} curves {out[nm]['deg']:.0f} deg (min R {out[nm]['rmin']:.0f}); "
                  f"{out[nm]['trestles']} trestles {out[nm]['trestle_m']:.0f} m, {out[nm]['tunnels']} tunnels {out[nm]['tunnel_m']:.0f} m; cut {out[nm]['cut_m3'] / 1e3:.0f}k fill {out[nm]['fill_m3'] / 1e3:.0f}k m3; max grade {out[nm]['max_grade']:.2f}%", flush=True)
        res['window'] = out
        # whole line with the stretch replaced (an optimizer seed: only pi and the ends are read)
        seed = dict(d); seed['pi'] = np.c_[P2, R2c].tolist(); seed['frozen'] = [False] * len(P2)
        for k in ('x', 'z'): seed[k] = [d[k][0], d[k][-1]]
        json.dump(seed, open(a.out + '-seed.json', 'w'))
    json.dump(res, open(a.out + '.json', 'w'))
    print(f'wrote {a.out}.json ({time.time() - t0:.0f} s)')

if __name__ == '__main__':
    main()
