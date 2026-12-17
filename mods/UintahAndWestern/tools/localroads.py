"""Local roads (punchlist 51, author 2026-12-16): the railroad is the main road; what's left of the old wagon roads is
what's locally useful, so join what the map already has instead of drawing a road down the canyon.

usage (from the mod folder): python tools/localroads.py [--max 2500] [--plot out.png] [--write]

1. The map's roads (every road builtin but this tool's) are grouped into networks: pieces within 20 m of each other
   (a bridge or a creek bank between them).
2. Outlying ranches join them: a cluster of buildings of a line town or ranch (lt-<code>-*, not farm districts, camps
   or rail-served industry) more than 40 m from any road is a network of its own, one point.
3. Links, nearest pair first (straight-line gap up to --max m), each only if its two networks aren't joined yet:
   the cheapest way across the ground between them on a 5 m grid round the gap. Costs as for a wagon road: grade over
   6% (none over 14%), side hills, level crossings only and short (never under a trestle), creek beds (fords, short),
   props barred, the railroad's flank (within 25 m of a rail without crossing it) 3x, so a link doesn't run beside
   the track. A link much longer than its gap (over 1.8x + 200 m) is left out.
4. Each link is cut where it fords a creek (the road stops 1 m short of each bed) and where it runs on an existing
   road, and written through tools/scenery.py's Scene (ground smoothing, level crossings at rail height, checks).
Keys 'lr-st-NNN-k'; a link touching a network that a milestone hides (a branch town's streets) takes that town's
prefix instead ('lt-th-lr-NNN-k') so it appears with the town (rerun this after that town's towns.py --write).
"""
import argparse, collections, json, math, os, re, sys, time
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenery import Scene, Track, Ground, ROOT

ap = argparse.ArgumentParser(); ap.add_argument('--max', type=float, default=2500.0); ap.add_argument('--width', type=float, default=4.5)
ap.add_argument('--plot'); ap.add_argument('--write', action='store_true'); ap.add_argument('--limit', type=int, default=0)
a = ap.parse_args()
W = a.width; CELL = 5.0
MP = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(MP, encoding='utf-8')); O = M['objects']
MINE = re.compile(r'^(lr-.*|lt-[a-z]+-lr-.*)$')
HIDDEN = sorted(set(re.findall(r'"(lt-[a-z]+-)"', open(os.path.join(ROOT, 'src', 'Progression.cs'), encoding='utf-8').read())), key=len, reverse=True)
def hidden_of(k): return next((p for p in HIDDEN if k.startswith(p)), None)
t0 = time.time()

# ---- networks ---------------------------------------------------------------------------------------------------------
pieces = []                                                       # (key, samples (n, 2), half-width)
for k, v in O.items():
    if v.get('builtinId') != 'road' or MINE.match(k): continue
    b = np.array(v['position']); P = [(b + np.array(q['position']), q['width']) for _, q in sorted(v['params']['points'].items())]
    S = []
    for (p, w), (q, _) in zip(P, P[1:]):
        n = int(math.hypot(q[0] - p[0], q[2] - p[2]) / 2) + 1
        for t in np.linspace(0, 1, n): S.append((p[0] + t * (q[0] - p[0]), p[2] + t * (q[2] - p[2])))
    pieces.append((k, np.array(S), np.mean([w for _, w in P]) / 2))
# outlying ranches and houses of the line towns
skip = re.compile(r'^(lt-farm-|lt-c-|lt-gfi-|lt-dy-|lt-lg|lt-hnm-|lt-mthm-|lt-gli-|lt-wd-|lt-nu-)')
RS = np.vstack([p[1] for p in pieces]); RST = cKDTree(RS)
B = [(k, np.array((v['position'][0], v['position'][2]))) for k, v in O.items()
     if v.get('kind') == 'Prop' and re.match(r'lt-[a-z]+-\d', k) and not skip.match(k)]
if B:
    X = np.array([p for _, p in B]); par = list(range(len(X)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, j in cKDTree(X).query_pairs(50.0): par[f(i)] = f(j)
    cl = collections.defaultdict(list)
    for i in range(len(X)): cl[f(i)].append(i)
    for c in cl.values():
        if len(c) < 2: continue
        d = RST.query(X[c])[0]
        if all('section-house' in B[i][0] or 'tool-house' in B[i][0] or 'coal-bin' in B[i][0] for i in c): continue   # the railroad's own
        if d.min() > 40:
            k0 = B[c[0]][0]; cen = X[c].mean(0)
            pieces.append((k0 + '#ranch', cen[None, :], 0.0))
n = len(pieces); par = list(range(n))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
T = [cKDTree(p[1]) for p in pieces]
for i in range(n):
    for j in range(i + 1, n):
        if T[i].query(pieces[j][1], distance_upper_bound=20.0)[0].min() < 20.0: par[find(i)] = find(j)
nets = len({find(i) for i in range(n)})
print(f'{len(pieces)} road pieces and ranches in {nets} networks ({time.time() - t0:.0f} s)')

# candidate links: nearest points between pieces of different networks, within --max
cands = []
for i in range(n):
    for j in range(i + 1, n):
        if find(i) == find(j): continue
        d, k = T[j].query(pieces[i][1], distance_upper_bound=a.max)
        if not np.isfinite(d).any(): continue
        ii = int(np.argmin(d)); cands.append((float(d[ii]), i, j, pieces[i][1][ii], pieces[j][1][k[ii]]))
cands.sort(key=lambda c: c[0])
print(f'{len(cands)} candidate links ({time.time() - t0:.0f} s)')

allx = np.vstack([p[1] for p in pieces])
track = Track(M, (allx[:, 0].min() - 3000, allx[:, 1].min() - 3000, allx[:, 0].max() + 3000, allx[:, 1].max() + 3000))
ground = Ground()
import glob
C = [np.load(f) for f in glob.glob(os.path.join(ROOT, 'lore', 'terrain-survey', 'creeks*', '*.npy'))]
C = np.vstack([np.c_[q[:, 0], q[:, 2], (q[:, 3] - 10) / 2 + 6] for q in C if q.ndim == 2 and q.shape[1] >= 4]); CT = cKDTree(C[:, :2])
PP = np.array([(v['position'][0], v['position'][2]) for k, v in O.items() if v.get('kind') == 'Prop'
               and not re.match(r'^(tg-|veh-|ra-|lr-)', k) and '-veh-' not in k]); PT = cKDTree(PP)
RW = np.vstack([np.c_[p[1], np.full(len(p[1]), p[2])] for p in pieces if p[2] > 0]); RWT = cKDTree(RW[:, :2])


def route(A, Bp, pa, pb):
    """Least-cost path from network samples A to Bp on a grid round the gap pa-pb. None if there's no way."""
    lo = np.minimum(pa, pb) - 300; hi = np.maximum(pa, pb) + 300
    xs = np.arange(lo[0], hi[0], CELL); zs = np.arange(lo[1], hi[1], CELL)
    NX, NZ = len(xs), len(zs)
    XX, ZZ = np.meshgrid(xs, zs, indexing='ij'); pts = np.c_[XX.ravel(), ZZ.ravel()]
    G = np.full(len(pts), np.nan)
    for i, (x, z) in enumerate(pts):
        try: G[i] = ground.h(x, z)
        except FileNotFoundError: pass
    G = G.reshape(NX, NZ)
    td, tp = track.dist(pts); td = td.reshape(NX, NZ); ry = tp[:, 1].reshape(NX, NZ)
    d, i = CT.query(pts); cg = (d - C[i, 2]).reshape(NX, NZ)
    pd = PT.query(pts)[0].reshape(NX, NZ)
    d, i = RWT.query(pts); onr = (d < RW[i, 2]).reshape(NX, NZ)
    mult = np.ones((NX, NZ))
    mult[(td < 25) & (td >= W / 2 + 4.5)] = 3.0
    near = td < W / 2 + 4.5; level = np.abs(ry - G) < 1.5
    mult[near & level] = 25.0; mult[near & ~level] = np.inf
    cr = cg < W / 2 + 1.0; mult[cr] = np.maximum(mult[cr], 12.0)
    mult[pd < 8.0] = np.inf
    mult[onr & np.isfinite(mult) & (pd >= 8.0)] = 0.6
    mult[onr] = np.minimum(mult[onr], 1.0)                        # its own network's road is always usable
    mult[np.isnan(G)] = np.inf
    idx = np.arange(NX * NZ).reshape(NX, NZ)
    rows, cols, wts = [], [], []
    for di, dj in [(1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (2, -1), (1, 2), (1, -2)]:
        I, J = np.meshgrid(np.arange(NX), np.arange(NZ), indexing='ij'); I, J = I.ravel(), J.ravel()
        I2, J2 = I + di, J + dj; ok = (I2 < NX) & (J2 >= 0) & (J2 < NZ); I, J, I2, J2 = I[ok], J[ok], I2[ok], J2[ok]
        Ld = CELL * math.hypot(di, dj); dh = G[I2, J2] - G[I, J]; g = np.abs(dh) / Ld
        mi, mj = (I + I2) // 2, (J + J2) // 2
        sx = np.abs(G[np.clip(mi + 1, 0, NX - 1), mj] - G[np.clip(mi - 1, 0, NX - 1), mj]) / (2 * CELL)
        sz = np.abs(G[mi, np.clip(mj + 1, 0, NZ - 1)] - G[mi, np.clip(mj - 1, 0, NZ - 1)]) / (2 * CELL)
        side = np.maximum(sx, sz)
        c = Ld * (1 + np.maximum(0, g - 0.06) ** 2 / 0.0025) * np.where(side > 0.35, 4.0, 1.0) * (mult[I, J] + mult[I2, J2]) / 2
        c[(g > 0.14) | ~np.isfinite(c)] = np.inf
        k = np.isfinite(c); rows.append(idx[I, J][k]); cols.append(idx[I2, J2][k]); wts.append(c[k])
    rows, cols, wts = np.concatenate(rows), np.concatenate(cols), np.concatenate(wts)
    Gr = coo_matrix((np.r_[wts, wts], (np.r_[rows, cols], np.r_[cols, rows])), shape=(NX * NZ, NX * NZ)).tocsr()
    def cells(S):
        S = S[(S[:, 0] >= lo[0]) & (S[:, 0] < hi[0] - CELL) & (S[:, 1] >= lo[1]) & (S[:, 1] < hi[1] - CELL)]
        if not len(S): return []
        ij = np.unique(np.c_[((S[:, 0] - lo[0]) / CELL).astype(int), ((S[:, 1] - lo[1]) / CELL).astype(int)], axis=0)
        return [idx[i, j] for i, j in ij if np.isfinite(mult[i, j])]
    sa, sb = cells(A), cells(Bp)
    if not sa or not sb: return None
    D, pred, _ = dijkstra(Gr, directed=False, indices=sa, min_only=True, return_predecessors=True)
    e = min(sb, key=lambda q: D[q])
    if not np.isfinite(D[e]): return None
    path = [e]
    while pred[path[-1]] >= 0: path.append(pred[path[-1]])
    I, J = np.unravel_index(path[::-1], (NX, NZ))
    return np.c_[xs[I], zs[J]], float(D[e])


links = []
for gap, i, j, pa, pb in cands:
    if find(i) == find(j): continue
    if a.limit and len(links) >= a.limit: break
    r = route(pieces[i][1], pieces[j][1], pa, pb)
    if r is None: print(f'  no way: {pieces[i][0]} - {pieces[j][0]} ({gap:.0f} m)'); continue
    P, cost = r
    Ln = float(np.sum(np.hypot(*np.diff(P, axis=0).T)))
    if Ln > 1.8 * gap + 200: print(f'  too roundabout: {pieces[i][0]} - {pieces[j][0]} ({gap:.0f} m gap, {Ln:.0f} m road)'); continue
    par[find(i)] = find(j)
    hid = hidden_of(pieces[i][0]) or hidden_of(pieces[j][0])
    links.append((P, pieces[i][0], pieces[j][0], gap, Ln, hid))
    print(f'link {len(links) - 1:03d}: {pieces[i][0]} - {pieces[j][0]}: gap {gap:.0f} m, road {Ln:.0f} m ({time.time() - t0:.0f} s)')
print(f'{len(links)} links, {sum(l[4] for l in links) / 1000:.1f} km; networks now {len({find(i) for i in range(n)})}')


def rdp(P, eps):
    if len(P) < 3: return P
    a_, b_ = P[0], P[-1]; d = b_ - a_; Ld = np.hypot(*d)
    dist = np.abs(d[0] * (P[:, 1] - a_[1]) - d[1] * (P[:, 0] - a_[0])) / Ld if Ld > 0 else np.hypot(*(P - a_).T)
    i = int(np.argmax(dist))
    if dist[i] > eps: return np.vstack([rdp(P[:i + 1], eps)[:-1], rdp(P[i:], eps)])
    return np.vstack([a_, b_])


SIMPLIFY = 6.0                             # m
# WS timber road bridges (blender/road_bridge.py): span between the end bents; each reaches ~2 m more into the banks
BRIDGES = [(14, 'dibujaron/ws-road-bridge-14'), (28, 'dibujaron/ws-road-bridge-28'), (42, 'dibujaron/ws-road-bridge-42'), (56, 'dibujaron/ws-road-bridge-56'), (70, 'dibujaron/ws-road-bridge-70')]
BRIDGE_SPAN = BRIDGES[-1][0] + 2.0
def smooth_path(P, passes=4):
    """Chaikin corner cutting, the end points kept."""
    for _ in range(passes):
        if len(P) < 3: return P
        q = [P[0]]
        for a_, b_ in zip(P[:-1], P[1:]): q += [0.75 * a_ + 0.25 * b_, 0.25 * a_ + 0.75 * b_]
        q.append(P[-1]); P = np.array(q)
    return P
bridges_n, fords_n = [0], [0]
lo = allx.min(0) - 3000; hi = allx.max(0) + 3000
S = Scene('lr', (lo[0], lo[1], hi[0], hi[1]), M=M); S.prefix_name = 'Local roads'
# the map's own rivers too (punchlist 74, author 2026-12-17: a road at Myton forded the Duchesne): the surveyed creeks
# (terrain-survey/creeks*) leave out the big rivers drawn as 'river' builtins. Each builtin's centreline, every metre,
# its half-width plus a 2 m bank, added to the creek set the road gaps and bridges are found from. Lakes (lake-*) not.
_rv = []
for _k, _o in M['objects'].items():
    if _o.get('builtinId') != 'river' or _k.startswith('lake-'): continue
    _b = np.array(_o['position'], float); _q = [(_b[0] + w['position'][0], _b[2] + w['position'][2], w.get('width', 6.0)) for w in _o['params']['points'].values()]
    for (x0_, z0_, w0_), (x1_, z1_, w1_) in zip(_q[:-1], _q[1:]):
        n_ = max(2, int(math.hypot(x1_ - x0_, z1_ - z0_)))
        for t_ in np.linspace(0, 1, n_):
            _rv.append((x0_ + (x1_ - x0_) * t_, z0_ + (z1_ - z0_) * t_, (w0_ + (w1_ - w0_) * t_) / 2 + 2.0))
if _rv:
    S.creek = np.vstack([S.creek, np.array(_rv)]) if len(S.creek) else np.array(_rv)
    S.creek_tree = cKDTree(S.creek[:, :2])
    print(f'{len(_rv)} points of map rivers added to the creeks')
hidden_keys = {}
for n_, (P, ka, kb, gap, Ln, hid) in enumerate(links):
    # (punchlist 68, author 2026-12-17: "very sharp turns and the turns don't line up properly") the grid path's
    # 45-degree steps simplified to its real bends (RDP, SIMPLIFY m), then rounded by corner cutting (Chaikin, 4
    # passes): bends of a wagon road's radius instead of a 9 m running mean over grid steps
    Pc = smooth_path(rdp(np.asarray(P, float), SIMPLIFY))
    Ld = np.r_[0, np.cumsum(np.hypot(*np.diff(Pc, axis=0).T))]
    s1 = np.arange(0, Ld[-1], 1.0)
    Q = np.c_[np.interp(s1, Ld, Pc[:, 0]), np.interp(s1, Ld, Pc[:, 1])]
    gapc = S.creek_gap(Q) - W / 2
    d, i = RWT.query(Q); onr = d < RW[i, 2] - 0.5
    cut = (gapc < 1.0) | onr
    # keep a short overlap onto the road it joins: the ends start on the existing road's edge
    parts, cur = [], []
    for jq in range(len(Q)):
        if cut[jq]:
            if len(cur) > 8: parts.append(np.array(cur))
            cur = []
        else: cur.append(Q[jq])
    if len(cur) > 8: parts.append(np.array(cur))
    # the gaps between the parts: a creek's (bridged when the gap is a bridge's span or less: punchlist 68, "the new
    # roads cross creeks without bridges") or an existing road's (the link joins it there)
    keys_ = []
    for m_, pc in enumerate(parts):
        key = f'{n_:03d}-{m_}'
        S.street(key, 'Road', [tuple(p) for p in rdp(pc, 0.3)], W, folder='Local roads', ends=(1.0, 1.0))
        if hid: hidden_keys[key] = hid
        keys_.append(key)
    for m_ in range(len(keys_) - 1):
        A_, B_ = S.streets[keys_[m_]]['P'][-1], S.streets[keys_[m_ + 1]]['P'][0]
        g_ = float(np.hypot(*(B_ - A_)))
        creek_gap = not any(onr[max(0, int(np.argmin(np.hypot(*(Q - A_).T)))):int(np.argmin(np.hypot(*(Q - B_).T)))])
        if creek_gap and g_ <= BRIDGE_SPAN:
            span_, ident_ = next((L_, i_) for L_, i_ in BRIDGES if L_ + 2.0 >= g_)
            S.bridge(keys_[m_], keys_[m_ + 1], label=f'Road bridge, {span_} m', ident=ident_, folder='Local roads')
            bridges_n[0] += 1
        elif creek_gap: fords_n[0] += 1; print(f"  ford {keys_[m_]}: gap {g_:.0f} m at ({A_[0]:.0f}, {A_[1]:.0f})")
# a piece on a tile the map lacks (trimmed: punchlist trim-unused-tiles) can't be graded: leave it out, and say so
_have = {(t['x'], t['y']) for t in json.load(open(os.path.join(ROOT, 'Terrain', 'Terrain.json')))['tiles']}
for k_ in list(S.streets):
    st_ = S.streets[k_]; L_ = st_['s'][-1]
    q_ = np.array([S.at(k_, v)[0] for v in np.r_[np.arange(0, L_, 2.0), L_]])
    miss_ = {(int(np.floor(x / 500)), int(np.floor(z / 500))) for x, z in q_} - _have
    if miss_: print(f'piece {k_} runs off the map\'s tiles {sorted(miss_)}: left out'); del S.streets[k_]; hidden_keys.pop(k_, None)
probs = S.check()
print(f'{bridges_n[0]} creek crossings bridged, {fords_n[0]} left as fords (wider than {BRIDGE_SPAN:.0f} m)')
print(f'{len(S.streets)} road pieces written as builtins; {sum(len(st["crossings"]) for st in S.streets.values())} level crossings')
for p in probs: print('PROBLEM:', p)

if a.plot:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(18, 18))
    ax.plot(track.P[::4, 0], track.P[::4, 2], ',', color='k')
    for k_, P_, w_ in pieces:
        ax.plot(P_[:, 0], P_[:, 1], '.' if len(P_) == 1 else ',', color='tan', ms=4)
    for st in S.streets.values(): ax.plot(st['P'][:, 0], st['P'][:, 1], '-', color='r', lw=1.5)
    ax.set_aspect('equal'); fig.savefig(a.plot, dpi=90, bbox_inches='tight')

if a.write:
    if probs: sys.exit('not written: fix the problems first')
    objs, folders = S.objects()
    out = {}
    for k_, o in objs.items():
        m_ = re.match(r'lr-st-(\d{3}-\d+)$', k_)
        if m_ and m_.group(1) in hidden_keys: out[f'{hidden_keys[m_.group(1)]}lr-{m_.group(1)}'] = o
        else: out[k_] = o
    Mw = json.load(open(MP, encoding='utf-8')); Ow = Mw['objects']
    gone = [k_ for k_ in Ow if MINE.match(k_)]
    for k_ in gone: del Ow[k_]
    Ow.update(out); Fo = Mw.setdefault('folders', {})
    for k_ in [k_ for k_ in Fo if k_ == 'Flr' or k_.startswith('Flr-')]: del Fo[k_]
    Fo.update(folders)
    tmp = MP + '.tmp'; json.dump(Mw, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, MP)
    print(f'{MP}: removed {len(gone)}, wrote {len(out)}')
