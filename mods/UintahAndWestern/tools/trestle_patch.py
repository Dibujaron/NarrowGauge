"""Trestle high fills on a stretch of a line already in the map, without re-running mainline_to_map.py.

Why (2026-12-16, author above Dutch, km 69-88, with screenshots: "sometimes reality is unrealistic", "whatever you have
to do"): on rough canyon sidehill the line stands on 6-17 m fills over every side gully, and each fill's tongue runs
down its gully and ends sideways in a vertical wall (roadbed.py fills only ground it can reach from the track, so a
gully floor fills and the rib beside it does not). A railroad would carry the line over such ground on timber trestles.
Re-running the main line costs hours (and replaces every N-ml node the sidings hang on), so this patches it in place:

- Per main segment in --km (its game curve, as mainline_to_map.py draws it, against the pre-carve ground): the highest
  fill under it. Over --fill m: bridge (flags 2; the game's AutoTrestle builds the timber trestle).
- A stretch of ground --island m or shorter between two bridges, standing over --island-fill m anywhere, is bridged too
  (no short fill islands between trestles).
- Each bridge runs on until its end node is within --end m of the ground (no tall fill butting onto a trestle).
- Never: a segment with a switch on either node (sidings, spurs), a tunnel, or a segment or node named outside the
  graph (industry spans, spawns: their ids are kept).
- Each run of bridge segments is merged into the longest segments whose game curve stays within --tol of the old one
  (one node per merged span kept; the old ids of the first segment of each merged span are kept), as mainline_to_map.py
  does: bents bunch where two bridge segments meet.
- The rail curve file for roadbed.py (--rail) gets the bridge flag on the patched stretches, so the carve leaves the
  gullies open. Then carve the tiles it lists (roadbed.py --tiles).

--wall H (2026-12-29, author on Gate Canyon: "a bit more trestle than it currently is ... a lot of big walls") picks by the
wall instead of the fill: only where roadbed.py would hold a fill of over --wall-fill m with a dry wall more than H m high
(--wall-spill as there) does the fill become trestle, out to where it is --end m high (the end segments are split there).
Lower walls and unwalled fills stay. Use --end 2.5 with it.
--gully G with it (the same day, after the author saw --wall 6 alone: "definitely on the trestley side"): only a fill that
crosses a gully, i.e. where for 10 m or more the ground 6 m out on the uphill side too is over G m under the rail. A fill
along a plain hillside keeps its wall. A higher --end (5) keeps the trestles short, ending on low walled fills.

usage: python tools/trestle_patch.py --km 69 88 [--tag ml] [--fill 5] [--write] [--map Data/Map.json]
"""
import argparse, json, os, re, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rrterrain as rt, terrain_paths as tp

ap = argparse.ArgumentParser()
ap.add_argument('--km', type=float, nargs=2, required=True, help='stations (km from the line start, as the node ids) to patch')
ap.add_argument('--tag', default='ml')
ap.add_argument('--fill', type=float, default=5.0, help='bridge a segment whose fill stands over this anywhere (m)')
ap.add_argument('--toe', type=float, default=1.6, help='...and only where, at its highest point, the fill slope on either side runs out more than this many times as far as on level ground (a gully or a sidehill: the tongues); 0 = any high fill')
ap.add_argument('--fill-slope', type=float, default=0.8, help='as roadbed.py (rise per metre)')
ap.add_argument('--fill-half', type=float, default=2.5, help='as roadbed.py: half the formation (m)')
ap.add_argument('--wall', type=float, default=0.0, help='pick segments by the height of the wall roadbed.py would build (m) instead of --fill/--toe; 0 = off')
ap.add_argument('--wall-fill', type=float, default=4.0, help='...and only where the fill under the track is over this (m): not the rim of a bench cut')
ap.add_argument('--gully', type=float, default=0.0, help='with --wall: trestle only where the uphill side is over this far under the rail too (m); 0 = off')
ap.add_argument('--wall-spill', type=float, default=28.0, help='as roadbed.py')
ap.add_argument('--island', type=float, default=60.0, help='bridge ground between two bridges up to this long (m)...')
ap.add_argument('--island-fill', type=float, default=2.0, help='...where its fill stands over this anywhere (m)')
ap.add_argument('--end', type=float, default=4.0, help='run each bridge on until its end node is within this of the ground (m)')
ap.add_argument('--tol', type=float, nargs=2, default=(1.0, 0.25), help='max horizontal, vertical miss (m) of a merged bridge segment')
ap.add_argument('--map', default=os.path.join(tp.ROOT, 'Data', 'Map.json'))
ap.add_argument('--rail', default=None, help='the rail curve for roadbed.py (default lore/terrain-survey/mainline-rail.npy for ml, rail-<tag>.npy else)')
ap.add_argument('--keep-ids', action='store_true', help='merge nothing: every segment id stays, so cars standing there in a saved game keep their track (2026-12-31)')
ap.add_argument('--remerge', action='store_true', help='also merge the bridges already there (after --keep-ids, once no saved car stands on them)')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
rail_path = a.rail or os.path.join(tp.ROOT, 'lore', 'terrain-survey', 'mainline-rail.npy' if a.tag == 'ml' else f'rail-{a.tag}.npy')

txt = open(a.map, encoding='utf-8').read(); M = json.loads(txt); G = M['graph']; N, S = G['nodes'], G['segments']
outside = json.dumps({k: v for k, v in M.items() if k != 'graph'})
named = set(re.findall(r'[NS]-%s-[0-9a-f]{4}-\d{6}' % a.tag, outside))
deg = {}
for s in S.values():
    for e in (s['a'], s['b']): deg[e] = deg.get(e, 0) + 1
st = lambda i: int(re.search(r'(\d{6})(?:x\d+)?$', i)[1])      # 'x1': a segment split again later
pre = f'S-{a.tag}-'
# the line's segments in order (each line segment runs from a lower station to a higher one)
segs = sorted((k for k in S if k.startswith(pre) and S[k]['a'].startswith(f'N-{a.tag}-') and S[k]['b'].startswith(f'N-{a.tag}-')),
              key=lambda k: st(S[k]['a']))
segs = [k for k in segs if a.km[0] * 1000 <= st(S[k]['a']) and st(S[k]['b']) <= a.km[1] * 1000]
# a gap (a station or siding owns a piece of the main) splits the window into runs; each is handled on its own
print(f'{len(segs)} segments of {a.tag} in km {a.km[0]}-{a.km[1]}')

def fwd(nid):
    p, y = np.radians(N[nid]['rotation'][0]), np.radians(N[nid]['rotation'][1])
    return np.array([np.sin(y) * np.cos(p), -np.sin(p), np.cos(y) * np.cos(p)])
def angle(u, v): return np.degrees(np.arccos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def game_curve(na, nb, n=60):
    """Track.TrackSegment.ComputeBezierHandles, as mainline_to_map.py reproduces it."""
    A, B = np.array(N[na]['position'], float), np.array(N[nb]['position'], float); v = B - A; m = np.linalg.norm(v); u = v / m
    ta = fwd(na) if np.dot(fwd(na), v) >= 0 else -fwd(na)
    tb = fwd(nb) if np.dot(fwd(nb), -v) >= 0 else -fwd(nb)
    n1, n2 = angle(ta, u), angle(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = np.cos(np.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B

T = rt.Terrain(tp.PRECARVE)
def toe_runs(C, i, h):
    """does the fill at curve point i (h m above the ground) run out long on either side? Walking out square to the
    line from the formation's edge until the fill slope meets the ground: longer than --toe times the level-ground run
    (or not within 60 m) on a side = a tongue (a gully's fall or a sidehill)."""
    if h <= 0 or a.toe <= 0: return h > 0
    d = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]; hd = np.array([d[0], d[2]]); hd /= np.linalg.norm(hd)
    nrm = np.array([-hd[1], hd[0]]); top = C[i, 1] - 0.6
    flat = (top - T.height(C[i, 0], C[i, 2])) / a.fill_slope
    for sg in (1, -1):
        for w in np.arange(0.0, 60.0, 1.0):
            px, pz = C[i, 0] + sg * nrm[0] * (a.fill_half + w), C[i, 2] + sg * nrm[1] * (a.fill_half + w)
            if top - w * a.fill_slope <= T.height(px, pz): break
        else: return True
        if w > a.toe * max(flat, 1.0): return True
    return False
def tall_wall(C, f):
    """per curve point: is a fill of over --wall-fill m held by a wall of over --wall m? (roadbed.py's walls by the
    ground: the fill slope still above the ground --wall-spill m out from the formation's edge)"""
    D = np.gradient(C[:, [0, 2]], axis=0); D /= np.maximum(np.linalg.norm(D, axis=1), 1e-9)[:, None]; nr = np.c_[-D[:, 1], D[:, 0]]
    out = np.zeros(len(C), bool)
    for i in np.flatnonzero(f > a.wall_fill):
        top = C[i, 1] - 0.6
        for sg in (1, -1):
            at = lambda w: T.height(C[i, 0] + sg * nr[i, 0] * (a.fill_half + w), C[i, 2] + sg * nr[i, 1] * (a.fill_half + w))
            if top - a.wall_spill * a.fill_slope > at(a.wall_spill) + 0.3 and top - min(at(0.0), at(2.0)) > a.wall: out[i] = True
    return out
def uphill_drop(C):
    """rail to ground 6 m out, on the higher side (m): large only where the line crosses a gully, not along a hillside"""
    D = np.gradient(C[:, [0, 2]], axis=0); D /= np.maximum(np.linalg.norm(D, axis=1), 1e-9)[:, None]; nr = 6 * np.c_[-D[:, 1], D[:, 0]]
    return np.array([c[1] - max(T.height(c[0] + n[0], c[2] + n[1]), T.height(c[0] - n[0], c[2] - n[1])) for c, n in zip(C, nr)])
info = []
for k in segs:
    s = S[k]; C = game_curve(s['a'], s['b'], n=max(8, int(st(s['b']) - st(s['a'])) + 1))
    g = np.array([T.height(px, pz) for px, _, pz in C]); f = C[:, 1] - g
    info.append(dict(id=k, a=s['a'], b=s['b'], flags=s.get('flags', 0), fmax=f.max(), fa=f[0], fb=f[-1], len=st(s['b']) - st(s['a']), C=C,
                     runs=False if a.wall > 0 else toe_runs(C, int(np.argmax(f)), f.max())))
fixed = lambda i: (info[i]['flags'] & 8) or deg.get(info[i]['a'], 0) > 2 or deg.get(info[i]['b'], 0) > 2 \
    or info[i]['id'] in named or info[i]['a'] in named or info[i]['b'] in named
was = np.array([(d['flags'] & 2) > 0 for d in info]); br = was.copy()
for i, d in enumerate(info):
    if not fixed(i) and a.wall <= 0 and d['fmax'] > a.fill and d['runs']: br[i] = True
contig = lambda i: i + 1 < len(info) and info[i]['b'] == info[i + 1]['a']
changed = a.wall <= 0
while changed:
    changed = False
    # islands
    i = 0
    while i < len(info):
        if br[i]: i += 1; continue
        j = i
        while j < len(info) and not br[j] and (j == i or contig(j - 1)): j += 1
        if i > 0 and j < len(info) and br[i - 1] and br[j] and contig(i - 1) and contig(j - 1) \
                and sum(info[q]['len'] for q in range(i, j)) <= a.island and not any(fixed(q) for q in range(i, j)) \
                and max(info[q]['fmax'] for q in range(i, j)) > a.island_fill:
            br[i:j] = True; changed = True
        i = j
    # ends
    for i in range(len(info)):
        if not br[i]: continue
        if i > 0 and not br[i - 1] and contig(i - 1) and info[i]['fa'] > a.end and not fixed(i - 1): br[i - 1] = True; changed = True
        if i + 1 < len(info) and not br[i + 1] and contig(i) and info[i]['fb'] > a.end and not fixed(i + 1): br[i + 1] = True; changed = True
# A run's end segment that ends deep in a cut (a 50 m segment half over a gully, half in a cut) is split where the
# trestle meets the ground: a new node there (its station id as mainline_to_map.py makes them), bridge on one side.
import hashlib
nid_of = lambda v: f"N-{a.tag}-{hashlib.md5(('N' + str(int(round(v)))).encode()).hexdigest()[:4]}-{int(round(v)):06d}"
sid_of = lambda v: f"S-{a.tag}-{hashlib.md5(str(int(round(v))).encode()).hexdigest()[:4]}-{int(round(v)):06d}"
new_nodes = {}; splits = 0
def split_at(i, t, bridge_first):
    global splits
    d = info[i]; C = d['C']; s0, s1 = st(d['a']), st(d['b'])
    sta = s0 + (s1 - s0) * t / (len(C) - 1); nid = nid_of(sta)
    if nid in N or abs(sta - s0) < 8 or abs(s1 - sta) < 8: return False
    P = C[t]; D = C[min(t + 1, len(C) - 1)] - C[max(t - 1, 0)]
    yaw = np.degrees(np.arctan2(D[0], D[2])) % 360; pitch = -np.degrees(np.arctan2(D[1], np.hypot(D[0], D[2])))
    N[nid] = {'position': [round(float(P[0]), 3), round(float(P[1]), 3), round(float(P[2]), 3)], 'rotation': [round(float(pitch), 3), round(float(yaw), 3), 0.0]}
    new_nodes[nid] = True
    A, B = d['a'], d['b']
    C1 = game_curve(A, nid, n=max(8, int(sta - s0) + 1)); C2 = game_curve(nid, B, n=max(8, int(s1 - sta) + 1))
    g = lambda CC: CC[:, 1] - np.array([T.height(px, pz) for px, _, pz in CC])
    f1, f2 = g(C1), g(C2)
    d1 = dict(id=d['id'], a=A, b=nid, flags=d['flags'], fmax=f1.max(), fa=f1[0], fb=f1[-1], len=int(round(sta)) - s0, C=C1, newseg=d.get('newseg', False))
    d2 = dict(id=sid_of(sta), a=nid, b=B, flags=d['flags'], fmax=f2.max(), fa=f2[0], fb=f2[-1], len=s1 - int(round(sta)), C=C2, newseg=True)
    info[i:i + 1] = [d1, d2]
    splits += 1
    return True
def wall_runs():
    """--wall: the stretches to bridge, as (from, to) stations: every tall wall, out both ways to where the fill is --end m
    high; two of them less than 15 m apart are one"""
    out = []; i = 0
    while i < len(info):
        j = i
        while j + 1 < len(info) and contig(j): j += 1
        s_, f_, w_, u_ = [], [], [], []
        for q in range(i, j + 1):
            C = info[q]['C']; f = C[:, 1] - np.array([T.height(px, pz) for px, _, pz in C])
            s_.append(np.linspace(st(info[q]['a']), st(info[q]['b']), len(C))); f_.append(f); w_.append(tall_wall(C, f))
            u_.append(uphill_drop(C) if a.gully > 0 else np.full(len(C), np.inf))
        s_, f_, w_, u_ = map(np.concatenate, (s_, f_, w_, u_)); k = 0
        while k < len(s_):
            if not w_[k]: k += 1; continue
            p = q = k
            while p > 0 and f_[p - 1] > a.end: p -= 1
            while q + 1 < len(s_) and (f_[q + 1] > a.end or w_[q + 1]): q += 1
            k = q + 1
            if a.gully > 0 and np.gradient(s_)[p:q + 1][u_[p:q + 1] > a.gully].sum() < 10: continue
            if out and s_[p] - out[-1][1] < 15: out[-1] = (out[-1][0], s_[q])
            elif s_[q] - s_[p] >= 10: out.append((s_[p], s_[q]))
        i = j + 1
    return out
if a.wall > 0:
    want = wall_runs()
    for v in sorted({v for w_ in want for v in w_}):              # split the segments where a stretch starts and ends
        for i in range(len(info)):
            s0, s1 = st(info[i]['a']), st(info[i]['b'])
            if s0 < v < s1 and not fixed(i) and not info[i]['flags'] & 2:
                split_at(i, int(round((v - s0) / (s1 - s0) * (len(info[i]['C']) - 1))), True); break
    was = np.array([(d['flags'] & 2) > 0 for d in info]); br = was.copy()
    for i, d in enumerate(info):
        s0, s1 = st(d['a']), st(d['b'])
        if not fixed(i) and sum(max(0, min(s1, q) - max(s0, p)) for p, q in want) > 0.5 * (s1 - s0): br[i] = True
i = 0
while a.wall <= 0 and i < len(info):
    if br[i] and not was[i]:
        C = info[i]['C']; f = C[:, 1] - np.array([T.height(px, pz) for px, _, pz in C]); last = len(C) - 1
        out_b = not (i + 1 < len(info) and br[i + 1] and contig(i))      # the run ends at this segment's b end
        out_a = not (i > 0 and br[i - 1] and contig(i - 1))
        done = False
        if out_b and f[-1] < -2:                    # trestle from a, ground from where it meets the ground
            hi = np.flatnonzero(f > 1.0)
            if len(hi) and split_at(i, min(int(hi.max()) + 3, last), True):
                br = np.r_[br[:i + 1], False, br[i + 1:]]; was = np.r_[was[:i + 1], False, was[i + 1:]]; done = True
        if not done and out_a and f[0] < -2:       # ground to where it leaves the ground, trestle on to b
            hi = np.flatnonzero(f > 1.0)
            if len(hi) and split_at(i, max(int(hi.min()) - 3, 0), False):
                br = np.r_[br[:i], False, br[i:]]; was = np.r_[was[:i], False, was[i:]]; i += 1
                if out_b and info[i]['fb'] < -2: continue   # the other end too: look at the bridge part again
    i += 1
for d in info: d.setdefault('newseg', False)
print(f'{splits} run ends split where the trestle meets the ground')
new = br & ~was
print(f'{int(was.sum())} bridge segments already, {int(new.sum())} more ({sum(info[i]["len"] for i in np.flatnonzero(new)) / 1000:.2f} km)')
# report the bridges, merged into runs
runs = []; i = 0
while i < len(info):
    if not br[i]: i += 1; continue
    j = i
    while j + 1 < len(info) and br[j + 1] and contig(j): j += 1
    runs.append((i, j)); i = j + 1
for i, j in runs:
    if new[i:j + 1].any():
        print(f'  km {st(info[i]["a"]) / 1000:.3f}-{st(info[j]["b"]) / 1000:.3f}: {st(info[j]["b"]) - st(info[i]["a"])} m trestle'
              f' (was {sum(info[q]["len"] for q in range(i, j + 1) if was[q])} m), fill up to {max(info[q]["fmax"] for q in range(i, j + 1)):.1f} m,'
              f' ends {info[i]["fa"]:.1f} / {info[j]["fb"]:.1f} m')

# merge each run (only where something changed)
def miss(i, k):
    """the game curve from info[i].a to info[k].b against the old curves in between: horizontal, vertical miss"""
    C = game_curve(info[i]['a'], info[k]['b'], n=80); O = np.vstack([info[q]['C'] for q in range(i, k + 1)])
    d2 = (C[:, 0, None] - O[None, :, 0]) ** 2 + (C[:, 2, None] - O[None, :, 2]) ** 2; nn = d2.argmin(1)
    return np.sqrt(d2[np.arange(len(C)), nn]).max(), np.abs(C[:, 1] - O[nn, 1]).max()
drop_n, drop_s, merged = set(), set(), {}
for i, j in runs:
    if not (a.remerge or new[i:j + 1].any()): continue
    p = i
    while p <= j:
        k = p
        while not a.keep_ids and k + 1 <= j and not fixed(k + 1) and deg.get(info[k]['b'], 0) == 2 and info[k]['b'] not in named \
                and all(m <= t for m, t in zip(miss(p, k + 1), a.tol)): k += 1
        merged[info[p]['id']] = (info[p]['a'], info[k]['b'])
        for q in range(p + 1, k + 1): drop_s.add(info[q]['id']); drop_n.add(info[q]['a'])
        p = k + 1
print(f'merged: {len(drop_s)} segments and {len(drop_n)} nodes fewer')

# the tiles to carve: within 70 m of a changed run
tiles = set()
for i, j in runs:
    if not new[i:j + 1].any(): continue
    for q in range(i, j + 1):
        for px, _, pz in info[q]['C'][::5]:
            for dx in (-75, 0, 75):
                for dz in (-75, 0, 75): tiles.add((int((px + dx) // 500), int((pz + dz) // 500)))
print('carve: python tools/roadbed.py --no-wall 42.62-42.69 --tiles "' + ';'.join(f'{x},{y}' for x, y in sorted(tiles)) + '"')

if a.write:
    for d in info:                                   # split segments: the old id runs to the new node, a new one on
        if d['newseg']: S[d['id']] = {'a': d['a'], 'b': d['b']}
        elif d['b'] in new_nodes: S[d['id']]['b'] = d['b']
    for i in np.flatnonzero(br):
        sid = info[i]['id']
        if sid in drop_s: continue
        S[sid]['flags'] = (S[sid].get('flags', 0) & ~8) | 2
        if sid in merged: S[sid]['b'] = merged[sid][1]
    for sid in drop_s: del S[sid]
    for nid in drop_n: del N[nid]
    import mapio; mapio.dump(M, a.map)
    # rail curve: bridge flag on the points nearest a bridged segment's curve
    R = np.load(rail_path)
    pts = np.vstack([np.c_[info[i]['C'][:, [0, 2]], np.full(len(info[i]['C']), i)] for i in range(len(info))])
    d, ix = cKDTree(pts[:, :2]).query(R[:, :2].astype(float))
    seg_i = pts[ix, 2].astype(int); on = (d < 1.5) & br[seg_i] & (R[:, 3] == 0)
    R[on, 3] = 1.0
    np.save(rail_path, R)
    print(f'wrote {a.map}; {int(on.sum())} rail points flagged bridge in {rail_path}')
