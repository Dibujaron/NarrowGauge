"""Write the located main line (lore/terrain-survey/mainline.json) into Data/Map.json as track.

The survey works in the game's own frame (x east, z north, metres about the Terrain.json
origin), so positions copy straight across. The game draws each segment as a cubic Bezier
from its two nodes' positions and headings (Track.TrackSegment.ComputeBezierHandles), so a
node every --step metres with the alignment's heading and grade reproduces the curves.

- Node rotation: [pitch, yaw, 0] degrees; yaw is the bearing clockwise from north, pitch is
  negative going uphill (Unity's x rotation tips the forward vector down).
- Segments whose fill is over --trestle metres get the Bridge flag (2): the game's
  AutoTrestle builds a timber trestle under them. Bridges are all timber (author, 2026-12-06).
- On bridges, consecutive 50 m segments are merged into the longest segments whose game curve
  (TrackSegment.ComputeBezierHandles, reproduced here) stays within --bridge-tol of the
  alignment: where two bridge segments meet, each trestle ends in a bent plus two close extra
  bents, so a node every 50 m bunched bents every 50 m (2026-12-06).
- Saves the game's track curve every metre (lore/terrain-survey/mainline-rail.npy: x, z, rail,
  1 bridge / 2 tunnel / 0) for tools/roadbed.py.
- Fits the grade line to the game's own terrain where its tiles are fetched (the survey used
  30 m data), and lifts it --lift m onto a roadbed.
- Sets "narrowGauge": {"default": "3ft"} (the NarrowGauge base mod).
- Only writes track where the terrain tiles are fetched (--anywhere to override): the
  game crashed loading 117 km of track with no ground under most of it.
- Node and segment ids carry a hash and the distance from Wellington in metres:
  N-ml-<4 hex>-<metres>. The game collects segments by
  walking the nodes in id order (TrackDescriptorBuilder.Build), and
  puts each one's masks into an AABB tree (Core.AABBTree) that never rebalances and inserts
  recursively; loaded in order along the line, the tree went ~2,300 deep and the game died of
  a native stack overflow at segment 930 (2026-12-06; hashing only the segment ids did not
  help). Hashed node ids load in effectively random order: depth 22 in simulation.
- Replaces any earlier main-line nodes and segments (ids starting N-ml / S-ml); keeps the rest
  of Map.json (the river, anything placed in the editor).

usage: python tools/mainline_to_map.py [--step 50] [--trestle 10] [--km 0 117] [--root .]
"""
import argparse, hashlib, json, math, os, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.join(os.path.dirname(__file__), '..'))
ap.add_argument('--step', type=float, default=50, help='node spacing (m)')
ap.add_argument('--trestle', type=float, default=16, help='fill height (m) above which a segment is a bridge')
ap.add_argument('--toe-max', type=float, default=40, help='trestle where the fill toe would land more than this far from the centre line (steep sidehill)')
ap.add_argument('--fill-slope', type=float, default=1 / 1.25, help='as roadbed.py: fill side slope (rise per metre)')
ap.add_argument('--trestle-end', type=float, default=8, help='then extend each bridge until its end node is within this of the ground (m)')
ap.add_argument('--km', type=float, nargs=2, default=(0, 1e9), help='only this stretch (km from Wellington)')
ap.add_argument('--lift', type=float, default=0.6, help='roadbed: raise the rail this far above the surveyed grade line (m)')
ap.add_argument('--bridge-tol', type=float, nargs=2, default=(1.0, 0.25), help='max horizontal, vertical miss (m) of a merged bridge segment')
ap.add_argument('--wash', type=float, default=8.0, help='trestle over washes: a dip in the ground at least this far below the rail (0 = off)')
ap.add_argument('--wash-bank', type=float, default=40, help='the ground must rise 1.5 m within this many metres on both sides')
ap.add_argument('--tunnel', type=float, default=18, help='tunnel (segment flag 8) where the ground is at least this far above the rail; portals where it is --portal of that (0 = off)')
ap.add_argument('--portal', type=float, default=1 / 3, help='portals where the cover is this fraction of --tunnel (was 1/2: bores too short, author 2026-12-08)')
ap.add_argument('--tunnel-min', type=float, default=45, help='shorter bores become cuts (m)')
ap.add_argument('--tunnel-gap', type=float, default=60, help='tunnels closer than this (m) become one')
# branches (2026-12-10): any optimize.py line under its own id tag, replacing only its own track
ap.add_argument('--line', help='an optimize.py line JSON (x, z, rail, ground, km, state, pi) instead of the main line; geometry from its own PIs')
ap.add_argument('--tag', default='ml', help='id tag: nodes N-<tag>-..., segments S-<tag>-...; only track with this tag is replaced. Rail curve to mainline-rail.npy (ml) or rail-<tag>.npy for roadbed.py')
ap.add_argument('--join-start', action='store_true', help='start on the existing node of another line within 2 m of the first node (an upper segment on its lower one)')
ap.add_argument('--water-bank', type=float, default=4.0, help='a trestle reaches this far past the edge of the water it crosses (m)')
ap.add_argument('--vsmooth', type=float, default=50.0, help='vertical curves: smooth the rail along the line with a Gaussian of this sigma (m; 0 = off). The optimizer prices only the grade limit, not grade changes, and humped the rail 1-2 m every 100 m to save earthwork (author, 2026-12-11: "rollercoaster bumps" at N-mh-ece8-028400). A weighted mean of grades: never steeper than the ruling grade. Ends stay put.')
ap.add_argument('--station', choices=['auto', 'chainage', 'km'], default='auto', help="node and segment ids from: chainage = metres measured along this file's line from its start; km = the file's km field (the map station, when the file was spliced into the map keeping the ids outside the change: branches/vernal-hi.json, grades 2026-12-20). auto: km when the file's params.hybrid gives map_window_stations, else chainage")
ap.add_argument('--anywhere', action='store_true', help='also write track where no terrain tile is fetched (the game crashed on that, 2026-12-06)')
a = ap.parse_args()

m = json.load(open(a.line or os.path.join(a.root, 'lore', 'terrain-survey', 'mainline.json')))
x, z, e, g, K = (np.array(m[k], float) for k in ('x', 'z', 'rail', 'ground', 'km'))
# optimize.py chose the structures inside its cost (0 ground, 1 trestle, 2 tunnel per survey point);
# then they are built where it put them, and the threshold rules below (--trestle, --toe-max,
# --trestle-end, --tunnel) stand down.
ST = np.array(m['state'], int) if 'state' in m else None
_by_km = a.station == 'km' or (a.station == 'auto' and bool(m.get('params', {}).get('hybrid', {}).get('map_window_stations')))
if _by_km: print('ids from the km field (map stations), not the chainage')
L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
# Resample the survey line every 1 m along a cubic spline through its points. Interpolating
# its 25-50 m chords linearly gave each node the heading of the chord it fell on, not the
# curve's: 10-14 deg out on a 116 m curve at km 112, a visible chicane, once the splice moved
# the nodes off the survey points (author, 2026-12-07).
from scipy.interpolate import CubicSpline
keep_ = np.r_[True, np.diff(L) > 1e-6]; x, z, e, g, K, L = x[keep_], z[keep_], e[keep_], g[keep_], K[keep_], L[keep_]
def runs_of(v, L_, half):
    out = []; i = 0
    while i < len(v):
        if v[i]:
            j = i
            while j + 1 < len(v) and v[j + 1]: j += 1
            out.append([L_[i] - half, L_[j] + half]); i = j + 1
        else: i += 1
    return out
if ST is not None: ST = ST[keep_]; L_survey = L.copy()
Ld = np.r_[np.arange(0, L[-1], 1.0), L[-1]]
xs_, zs_ = CubicSpline(L, x)(Ld), CubicSpline(L, z)(Ld)
e, g, K = (np.interp(Ld, L, v) for v in (e, g, K)); x, z = xs_, zs_
# Better: the line's own geometry. When the sections came from optimize.py, its PIs give the
# tangents and circular arcs exactly; then nodes go at every curve's ends with the exact heading,
# so each segment is all tangent or all one arc. A spline through the 25 m points rings where a
# tangent meets a curve, and a +-10 m heading is off at the ends of a short sharp curve: the game
# drew a flick the other way at each end (author, 2026-12-09, km 120.5: "reverse-curve disease").
geo = None
_sec = os.path.join(a.root, 'lore', 'terrain-survey', 'mainline', 'A.json')
_src = json.load(open(_sec)).get('params', {}).get('from') if os.path.exists(_sec) else None
if a.line: _src = os.path.abspath(a.line)
if _src and os.path.exists(os.path.join(a.root, 'lore', 'terrain-survey', _src)):
    _f = json.load(open(os.path.join(a.root, 'lore', 'terrain-survey', _src)))
    if 'pi' in _f:
        sys.path.insert(0, os.path.join(a.root, 'lore', 'terrain-survey')); from cost import Layout
        _PI = np.array(_f['pi']); _lay = Layout(_PI[:, :2], _PI[:, 2])
        _s0 = float(np.hypot(_f['x'][0] - _PI[0, 0], _f['z'][0] - _PI[0, 1]))
        # the optimizer's chainage of each 1 m point. Not mainline.json's km: mainline.py re-measures it
        # and it drifts from the optimizer's (~1 m per 12.5 km, 10 m by km 116), which slid the track
        # along under its structures: trestles 10 m off their creeks (author, 2026-12-10, km 116.87).
        from scipy.spatial import cKDTree
        _Km = np.array(m['km'], float)
        _Ko = np.array(_f['km'], float)[cKDTree(np.c_[_f['x'], _f['z']]).query(np.c_[m['x'], m['z']])[1]]
        if _by_km:   # km is the map station, not the chainage along the PIs: measure that on the layout itself
            _sd = np.arange(0.0, _lay.length, 0.25); _xd, _zd, _, _ = _lay.at(_sd)
            _pc = _sd[cKDTree(np.c_[_xd, _zd]).query(np.c_[m['x'], m['z']])[1]]
            for _ in range(3):                # onto the curve: step along the heading to the foot of the perpendicular
                _xp, _zp, _hp, _ = _lay.at(_pc); _pc = _pc + (np.array(m['x']) - _xp) * _hp[:, 0] + (np.array(m['z']) - _zp) * _hp[:, 1]
            # chainage minus station, smoothed: the km field is rounded to 0.1 m; where the two run parallel (before and
            # past a re-located window) this gives the exact constant offset, so the nodes land where the old run put them
            from scipy.ndimage import median_filter
            _off = median_filter(_pc - _s0 - _Km * 1000.0, size=801, mode='nearest')
            _Ko = (_Km * 1000.0 + _off) / 1000.0
        _sl = _s0 + np.interp(K, _Km, _Ko) * 1000.0
        x, z, _, _ = _lay.at(_sl)
        geo = dict(lay=_lay, s0=_s0, sl=_sl)
        print(f'geometry from {_src}: {_lay.n - 2} PIs, nodes at every curve end')
L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
def node_yaw(q_, L_=None):
    if geo is None: return None
    hd = geo['lay'].at(np.interp(q_, L, geo['sl']))[2]
    return np.degrees(np.arctan2(hd[:, 0], hd[:, 1])) % 360
if ST is not None:   # states onto the 1 m line (nearest survey point), spans in its own chainage
    STd = ST[np.clip(np.searchsorted(L_survey, Ld - np.median(np.diff(L_survey)) / 2), 0, len(ST) - 1)]
    opt_b = runs_of(STd == 1, L, 0.5); opt_t = runs_of(STd == 2, L, 0.5)
sel = (K >= a.km[0]) & (K <= a.km[1]); i0, i1 = np.argmax(sel), len(sel) - np.argmax(sel[::-1]) - 1
q = np.r_[np.arange(L[i0], L[i1], a.step), L[i1]]
if _by_km:                                # nodes every --step m of station (the map's ids), not of chainage
    _Kc = np.maximum.accumulate(K * 1000.0)
    q = np.r_[np.interp(np.arange(_Kc[i0], _Kc[i1], a.step), _Kc, L), L[i1]]
if len(q) > 2 and q[-1] - q[-2] < a.step / 2: q = np.delete(q, -2)
if geo is not None:                       # a node at each end of every curve; none within 12 m of one
    ends = np.interp(np.r_[geo['lay'].BC[1:-1], geo['lay'].EC[1:-1]], geo['sl'], L)
    ends = ends[(ends > q[0] + 12) & (ends < q[-1] - 12) & (np.abs(np.r_[geo['lay'].D[1:-1], geo['lay'].D[1:-1]]) > 1e-6)]
    near = np.array([np.abs(ends - v).min() < 12 if len(ends) else False for v in q]); near[[0, -1]] = False
    q = np.unique(np.r_[q[~near], ends])
if a.vsmooth > 0:                         # vertical curves (see --vsmooth), on a 1 m grid
    from scipy.ndimage import gaussian_filter1d as _gf
    _u = np.arange(0, L[-1] + 1e-9, 1.0); _e = np.interp(_u, L, e)
    _es = _gf(_e, a.vsmooth, mode='nearest')
    _r = 3 * a.vsmooth                   # pin the ends (joins, yard leads): fade the difference in over 3 sigma
    _es += (_e[0] - _es[0]) * np.clip(1 - _u / _r, 0, 1) + (_e[-1] - _es[-1]) * np.clip(1 - (_u[-1] - _u) / _r, 0, 1)
    _d = np.interp(L, _u, _es) - e
    print(f'vertical curves (sigma {a.vsmooth:.0f} m): rail moved {np.abs(_d).max():.2f} m at most, median {np.median(np.abs(_d)):.2f} m')
    e = e + _d
X, Z, E, G = (np.interp(q, L, v) for v in (x, z, e, g))
# heading and grade from the dense line around each node (central difference over +-10 m)
d = 10.0
xa, za, ea = (np.interp(np.clip(q - d, L[0], L[-1]), L, v) for v in (x, z, e))
xb, zb, eb = (np.interp(np.clip(q + d, L[0], L[-1]), L, v) for v in (x, z, e))
yaw = np.degrees(np.arctan2(xb - xa, zb - za)) % 360
if geo is not None: yaw = node_yaw(q)
pitch = -np.degrees(np.arctan2(eb - ea, np.hypot(xb - xa, zb - za)))

mp = os.path.join(a.root, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8'))
gr = M.setdefault('graph', {})
for k in ('groups', 'nodes', 'segments', 'turntables'): gr.setdefault(k, {})
TAG = a.tag
gr['nodes'] = {k: v for k, v in gr['nodes'].items() if not k.startswith(f'N-{TAG}-')}
gr['segments'] = {k: v for k, v in gr['segments'].items() if not k.startswith(f'S-{TAG}-')}
tiles = {(t['x'], t['y']) for t in json.load(open(os.path.join(a.root, 'Terrain', 'Terrain.json')))['tiles']}
def on_terrain(px, pz, pad=100):   # the node and the ground around it are fetched
    return all((int((px + dx) // 500), int((pz + dz) // 500)) in tiles for dx in (-pad, pad) for dz in (-pad, pad))
ok = np.array([a.anywhere or on_terrain(X[j], Z[j]) for j in range(len(q))])
# The survey's ground is 30 m Copernicus; the game's is finer lidar, a few metres different.
# Shift the grade line by the smoothed difference (over about 300 m, so the grade stays even)
# where the game's tiles exist, then lift it onto a roadbed.
import sys; sys.path.insert(0, os.path.dirname(__file__)); import rrterrain as rt
from scipy.ndimage import gaussian_filter1d
# Ground for the fit: the pre-carve copy if roadbed.py has made one, so the line doesn't chase its own cuts.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
PRECARVE = tp.PRECARVE
T = rt.Terrain(PRECARVE if os.path.isdir(PRECARVE) else os.path.join(a.root, 'Terrain'))
dg = np.array([T.height(X[j], Z[j]) - G[j] if on_terrain(X[j], Z[j], 0) else np.nan for j in range(len(q))])
have = ~np.isnan(dg)
if have.any():
    dg = np.interp(np.arange(len(q)), np.flatnonzero(have), dg[have])
    E = E + gaussian_filter1d(dg, 300 / a.step / 2, mode='nearest'); G = G + dg
E = E + a.lift
pitch = -np.degrees(np.arctan(np.gradient(E, q)))
# Washes: the game has no culverts, so a short pile trestle crosses each dry wash instead of
# an embankment damming it (author, 2026-12-06). A wash is a low point of the ground along the
# line (lowest within +-25 m) at least --wash below the rail, with the ground rising at least
# 1.5 m within 40 m on both sides. Its trestle spans the channel: ground within 1.5 m of the
# bottom, at most 25 m either side, plus 2 m; at least 12 m. Nodes are placed at its ends.
spans = []
# Also with the optimizer's structures (2026-12-10, author at km 99.95: "surprised there's no culvert"):
# it opens only draws over its wash area, so a smaller channel under 9.5 m of fill had nothing. A
# short timber opening stands in for the culvert (the game has none); spans under its trestles drop.
if a.wash > 0:
    q5 = np.arange(q[0], q[-1], 5.0)
    X5, Z5 = np.interp(q5, L, x), np.interp(q5, L, z)
    G5 = np.array([T.height(X5[i], Z5[i]) if on_terrain(X5[i], Z5[i], 0) else np.nan for i in range(len(q5))])
    F5 = np.interp(q5, q, E) - G5
    for i in range(8, len(q5) - 8):
        w = G5[i - 5:i + 6]
        if np.isnan(w).any() or G5[i] > w.min() or F5[i] < a.wash: continue
        kb = max(1, int(round(a.wash_bank / 5)))       # a channel, not a swale: banks rise within --wash-bank m
        if G5[i - kb:i].max() - G5[i] < 1.5 or G5[i + 1:i + 1 + kb].max() - G5[i] < 1.5: continue
        lo = i
        while lo > 0 and i - lo < 5 and G5[lo - 1] <= G5[i] + 1.5: lo -= 1
        hi = i
        while hi < len(q5) - 1 and hi - i < 5 and G5[hi + 1] <= G5[i] + 1.5: hi += 1
        qa, qb = q5[lo] - 2.0, q5[hi] + 2.0
        if qb - qa < 12: qa, qb = (qa + qb) / 2 - 6, (qa + qb) / 2 + 6
        if spans and qa <= spans[-1][1]: spans[-1][1] = max(spans[-1][1], qb)
        else: spans.append([qa, qb])
# Tunnels (author: "Tunnel'd be hype"): where the line cuts through a sharp rock fin or spur,
# at least --tunnel m of cover, bore it instead. The tunnel runs between the points where the
# cover is --tunnel/2 (the portals; nodes go there), at least 20 m. The game builds the
# portals; roadbed.py leaves the hill uncut over it (mainline-rail.npy flag 2).
tspans = [] if ST is None else [list(t) for t in opt_t]
if a.tunnel > 0 and ST is None:
    q5 = np.arange(q[0], q[-1], 5.0)
    X5, Z5 = np.interp(q5, L, x), np.interp(q5, L, z)
    C5 = np.array([T.height(X5[i], Z5[i]) if on_terrain(X5[i], Z5[i], 0) else -1e9 for i in range(len(q5))]) - np.interp(q5, q, E)
    i = 0
    while i < len(q5):
        if C5[i] <= a.tunnel * a.portal: i += 1; continue
        j = i
        while j < len(q5) and C5[j] > a.tunnel * a.portal: j += 1
        if C5[i:j].max() >= a.tunnel:
            qa, qb = q5[i] - 2.5, q5[j - 1] + 2.5
            if qb - qa < a.tunnel_min: i = j; continue      # a thin fin: notch it with a cut (a 20 m bore read as broken, author 2026-12-08)
            if any(qa < sb + 15 and qb > sa - 15 for sa, sb in spans): i = j; continue    # not over a wash
            if tspans and qa - tspans[-1][1] < a.tunnel_gap: tspans[-1][1] = qb   # one bore, not two with a slot between
            else: tspans.append([qa, qb])
        i = j
# Re-space the nodes: every --step m, plus a node at each end of a wash trestle or tunnel
# (none inside it, none within 15 m of its ends).
bspans = [] if ST is None else [list(b) for b in opt_b]
# A trestle spans all the water it crosses (2026-12-10, author at km 117.0: "on a fill in the river").
# The optimizer opens whole 25 m stations, so an 18 m river 12 m from a station got a trestle starting
# mid-channel and fill in the water. Each trestle within 30 m of water is stretched over it (the map's
# river objects, by their widths) plus --water-bank either side.
if bspans:
    from scipy.spatial import cKDTree as _KDw
    _rp, _rw = [], []
    for _o in M.get('objects', {}).values():
        if _o.get('builtinId') != 'river': continue
        _pts = [v_ for k_, v_ in sorted(_o.get('params', {}).get('points', {}).items())]
        for _p0, _p1 in zip(_pts[:-1], _pts[1:]):
            _a, _b = np.array(_p0['position'])[[0, 2]], np.array(_p1['position'])[[0, 2]]
            _n = max(2, int(np.hypot(*(_b - _a)) / 2) + 1); _t = np.linspace(0, 1, _n)[:, None]
            _rp.append(_a + (_b - _a) * _t); _rw.append(np.full(_n, (_p0.get('width', 5) + _p1.get('width', 5)) / 2))
    if _rp:
        _rp = np.vstack(_rp); _rw = np.concatenate(_rw)
        _dw, _iw = _KDw(_rp).query(np.c_[x, z])
        wet = _dw <= _rw[_iw] / 2 + a.water_bank
        n_ext = 0
        for qa, qb in runs_of(wet, L, 0.5):
            for sp in bspans:
                if sp[0] < qb + 30 and sp[1] > qa - 30 and (qa < sp[0] or qb > sp[1]):
                    sp[0], sp[1] = min(sp[0], qa), max(sp[1], qb); n_ext += 1
        print(f'{n_ext} trestles stretched over the water they cross')
spans = [sp for sp in spans if not any(sp[0] < b1 and sp[1] > b0 for b0, b1 in bspans + tspans)]   # washes under a trestle or over a tunnel: no extra span
if spans or tspans or bspans:
    edges = np.array([v for sp in spans + tspans + bspans for v in sp])
    inside = np.zeros(len(q), bool)
    for qa, qb in spans + tspans + bspans: inside |= (q > qa - 15) & (q < qb + 15)
    inside[[0, -1]] = False
    q2 = np.sort(np.r_[q[~inside], edges])
    E = np.interp(q2, q, E); G = np.interp(q2, q, G); q = q2
    X, Z = np.interp(q, L, x), np.interp(q, L, z)
    xa, za = (np.interp(np.clip(q - d, L[0], L[-1]), L, v) for v in (x, z))
    xb, zb = (np.interp(np.clip(q + d, L[0], L[-1]), L, v) for v in (x, z))
    yaw = np.degrees(np.arctan2(xb - xa, zb - za)) % 360
    if geo is not None: yaw = node_yaw(q)
    pitch = -np.degrees(np.arctan(np.gradient(E, q)))
    ok = np.array([a.anywhere or on_terrain(X[j], Z[j]) for j in range(len(q))])
# No two nodes within 3 m: a curve end beside a trestle or wash end made pairs 1-2 m apart, and the
# grade between them (cm of height noise over a metre) tipped the nodes 5-11 deg (flown 2026-12-09,
# "rollercoaster" at N-ml-79d9-070551). Keep span ends; else keep the first.
_edges = set() if not (spans or tspans or bspans) else {float(v) for v in edges}
_keep = np.ones(len(q), bool); _last = 0
for j in range(1, len(q)):
    if q[j] - q[_last] < 3.0 and j != len(q) - 1:
        if q[j] in _edges and q[_last] not in _edges and _last != 0: _keep[_last] = False; _last = j
        else: _keep[j] = False
    elif q[j] - q[_last] < 3.0:
        _keep[_last] = _last == 0; _last = j
    else: _last = j
q, E, G = q[_keep], E[_keep], G[_keep]
X, Z = np.interp(q, L, x), np.interp(q, L, z)
yaw = np.degrees(np.arctan2(np.interp(np.clip(q + d, L[0], L[-1]), L, x) - np.interp(np.clip(q - d, L[0], L[-1]), L, x),
                            np.interp(np.clip(q + d, L[0], L[-1]), L, z) - np.interp(np.clip(q - d, L[0], L[-1]), L, z))) % 360
if geo is not None: yaw = node_yaw(q)
ok = ok[_keep] if len(ok) == len(_keep) else np.array([a.anywhere or on_terrain(X[j], Z[j]) for j in range(len(q))])
# pitch: the grade over +-10 m of the grade line, not between neighbouring nodes
_qa, _qb = np.clip(q - d, q[0], q[-1]), np.clip(q + d, q[0], q[-1])
pitch = -np.degrees(np.arctan((np.interp(_qb, q, E) - np.interp(_qa, q, E)) / np.maximum(_qb - _qa, 1e-6)))
# Ids carry the distance from Wellington in metres (S-ml-<hash>-078950 is km 78.95): the chainage q, or with
# --station km the file's own km at q, so a line re-located in a window keeps the map's ids past it.
def station(v): return int(round(float(np.interp(v, L, K)) * 1000.0)) if _by_km else int(round(v))
ids = [f"N-{TAG}-{hashlib.md5(('N' + str(station(v))).encode()).hexdigest()[:4]}-{station(v):06d}" for v in q]
bridge = np.zeros(len(q) - 1, bool); wash = np.zeros(len(q) - 1, bool)
for j in range(len(q) - 1):
    mid = (q[j] + q[j + 1]) / 2
    if ST is not None: bridge[j] = any(qa - 0.5 <= q[j] and q[j + 1] <= qb + 0.5 for qa, qb in bspans)
    else: bridge[j] = max(np.interp(mid, L, e) - np.interp(mid, L, g), E[j] - G[j], E[j + 1] - G[j + 1]) > a.trestle
    wash[j] = any(qa - 0.5 <= q[j] and q[j + 1] <= qb + 0.5 for qa, qb in spans)
washes = np.flatnonzero(wash & ~bridge)
bridge |= wash
# Steep sidehill: where the ground falls away faster than the fill slope, the fill's toe never
# meets it and roadbed.py built walls and floating plateaus 70 m out (author, 2026-12-07:
# "fantastically butchered fills"). A railroad trestles there: any segment whose fill toe would
# land more than --toe-max m out on either side becomes a bridge.
def toe_ok(xm, zm, ym, hd):
    nx_, nz_ = np.cos(hd), -np.sin(hd)                  # unit normal to the heading (yaw from +z)
    for sgn in (-1, 1):
        for sd in np.arange(2.5, a.toe_max + 0.1, 2.0):
            f = ym - 0.5 - max(0, sd - 2.5) * a.fill_slope
            px_, pz_ = xm + sgn * sd * nx_, zm + sgn * sd * nz_
            if not on_terrain(px_, pz_, 0): return True
            if f <= T.height(px_, pz_): break
        else: return False
    return True
steep = 0
for j in range(len(q) - 1):
    if bridge[j] or ST is not None: continue
    mid = (q[j] + q[j + 1]) / 2; xm, zm = np.interp(mid, L, x), np.interp(mid, L, z); ym = np.interp(mid, q, E)
    if not on_terrain(xm, zm, 0) or ym - T.height(xm, zm) < 1.0: continue
    hd = np.arctan2(np.interp(mid + 5, L, x) - np.interp(mid - 5, L, x), np.interp(mid + 5, L, z) - np.interp(mid - 5, L, z))
    if not toe_ok(xm, zm, ym, hd): bridge[j] = True; steep += 1
print(f'{steep} segments made trestle for steep sidehill fill')
# Run each trestle on until the deck is within --trestle-end m of the ground: stopping where the
# fill dropped under --trestle left a tall embankment butting onto a short trestle (author,
# 2026-12-07: "awkward fills combined with trestles", "very short trestle").
fillN = E - G
while ST is None:
    grow = np.zeros_like(bridge)
    grow[:-1] |= bridge[1:] & (fillN[:-1][:len(bridge) - 1] > a.trestle_end)     # extend back: far node j
    grow[1:] |= bridge[:-1] & (fillN[2:] > a.trestle_end)                         # extend on: far node j+1
    grow &= ~bridge
    if not grow.any(): break
    bridge |= grow
tunnel = np.array([any(qa - 0.5 <= q[j] and q[j + 1] <= qb + 0.5 for qa, qb in tspans) for j in range(len(q) - 1)], bool)
tunnel &= ~bridge

# The game's curve between two nodes (Track.TrackSegment.ComputeBezierHandles).
def fwd(j):
    p, y = np.radians(pitch[j]), np.radians(yaw[j])
    return np.array([np.sin(y) * np.cos(p), -np.sin(p), np.cos(y) * np.cos(p)])
P3 = np.c_[X, E, Z]
def angle(u, v): return np.degrees(np.arccos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def game_curve(i, k, n=60):
    A, B = P3[i], P3[k]; v = B - A; m = np.linalg.norm(v); u = v / m
    ta = fwd(i) if np.dot(fwd(i), v) >= 0 else -fwd(i)
    tb = fwd(k) if np.dot(fwd(k), -v) >= 0 else -fwd(k)
    n1, n2 = angle(ta, u), angle(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = np.cos(np.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
qd = np.arange(q[0], q[-1], 1.0); Xd, Zd = np.interp(qd, L, x), np.interp(qd, L, z); Ed = np.interp(qd, q, E)
def miss(i, k):
    C = game_curve(i, k); lo_, hi_ = np.searchsorted(qd, q[i]), np.searchsorted(qd, q[k]) + 1
    dx = C[:, 0, None] - Xd[None, lo_:hi_]; dz = C[:, 2, None] - Zd[None, lo_:hi_]
    d2 = dx * dx + dz * dz; nn = d2.argmin(1)
    return np.sqrt(d2[np.arange(len(C)), nn]).max(), np.abs(C[:, 1] - Ed[lo_:hi_][nn]).max()
keep = np.ones(len(q), bool)
j = 0
while j < len(q) - 1:
    if not bridge[j]: j += 1; continue
    e_ = j
    while e_ < len(q) - 1 and bridge[e_]: e_ += 1          # run of bridge steps j..e_-1, nodes j..e_
    i = j
    while i < e_:
        k = i + 1
        while k + 1 <= e_ and all(m <= t for m, t in zip(miss(i, k + 1), a.bridge_tol)): k += 1
        keep[i + 1:k] = False; i = k
    j = e_
if a.join_start:                          # the first node is the lower segment's last
    _nd = [(k_, v_['position']) for k_, v_ in gr['nodes'].items() if k_.startswith('N-') and not k_.startswith(f'N-{TAG}-')]   # track nodes only: the map also has named points (spawns) on line ends, e.g. 'hanna'
    _dd = [math.hypot(pp[0] - X[0], pp[2] - Z[0]) for _, pp in _nd]
    if _nd and min(_dd) < 2.0:
        ids[0] = _nd[int(np.argmin(_dd))][0]; print(f'start joined to {ids[0]} ({min(_dd):.2f} m)')
    else: print('no node within 2 m of the start to join')
for j in range(len(q)):
    if not (ok[j] and keep[j]): continue
    if j == 0 and a.join_start and not ids[0].startswith(f'N-{TAG}-'): continue
    gr['nodes'][ids[j]] = {'position': [round(X[j], 3), round(E[j], 3), round(Z[j], 3)],
                           'rotation': [round(pitch[j], 3), round(yaw[j], 3), 0.0]}
nb = nt = nseg = 0; kept = np.flatnonzero(keep)
for i, k in zip(kept[:-1], kept[1:]):
    if not (ok[i] and ok[k]): continue
    seg = {'a': ids[i], 'b': ids[k]}
    if bridge[i]: seg['flags'] = 2; nb += 1
    elif tunnel[i]: seg['flags'] = 8; nt += 1
    gr['segments'][f"S-{TAG}-{hashlib.md5(str(station(q[i])).encode()).hexdigest()[:4]}-{station(q[i]):06d}"] = seg
    nseg += 1
# The game's track curve every ~1 m, for roadbed.py: x, z, rail height, bridge flag.
rail = []
for i, k in zip(kept[:-1], kept[1:]):
    if not (ok[i] and ok[k]): continue
    C = game_curve(i, k, n=max(4, int(q[k] - q[i]) + 1))
    rail.append(np.c_[C[:-1, 0], C[:-1, 2], C[:-1, 1], np.full(len(C) - 1, 1.0 if bridge[i] else 2.0 if tunnel[i] else 0.0)])
if rail:
    _rp = os.path.join(a.root, 'lore', 'terrain-survey', 'mainline-rail.npy' if TAG == 'ml' else f'rail-{TAG}.npy')
    np.save(_rp, np.vstack(rail).astype(np.float32))
    if TAG != 'ml': json.dump({'line': os.path.abspath(a.line) if a.line else None}, open(_rp[:-4] + '.json', 'w'))
M.setdefault('narrowGauge', {})['default'] = '3ft'
import mapio; mapio.dump(M, mp)
if ok.any(): d = (E - G)[ok]; print(f'rail above game ground at the nodes: min {d.min():.1f}, median {np.median(d):.1f}, max {d.max():.1f} m')
wl = [q[j + 1] - q[j] for j in washes]
if len(wl): print(f'{len(wl)} wash trestles, {np.median(wl):.0f} m median ({min(wl):.0f}-{max(wl):.0f} m), {sum(wl) / 1000:.1f} km in all')
print(f'{mp}: {(ok & keep).sum()} nodes, {nseg} segments, {nb} bridge segments, {nt} tunnel segments' + ''.join(f'\n  tunnel at km {q[j]/1000:.2f}-{q[j+1]/1000:.2f}' for j in np.flatnonzero(tunnel)))
