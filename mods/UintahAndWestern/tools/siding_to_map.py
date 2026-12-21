"""Lay a passing siding, or a siding extension, beside a line already in Data/Map.json (lore/progression.md).

A siding runs parallel to the line at --offset (track centres), joined to it by two turnouts. Each switch is one of the
line's own nodes (mainline_to_map makes one every 25-50 m, ids from the station, kept across re-runs), so the line
itself is not rewritten: the node just gets a third segment. Between the switches the siding follows the line's game
curve (the Bezier the game draws between its nodes), level across, at the line's height.

- Where: --km A B (switch to switch, snapped to the line's nodes), or --near K: the best --length stretch within
  --window km of K. Generic score (lore memory: no place-specific rules): ground miss beside the line (cut and fill),
  grade, curvature, distance from K. Never over a bridge or through a tunnel.
- Turnouts: a reverse curve of radius --radius out to the offset (R 120 and 4.5 m centres, as the yard ladders:
  ~11 deg, ~47 m long). The first siding node sits mid-curve, so the game's curve from the switch follows the arc and
  the frog falls inside both diverging segments (checked here, on the game's curves, at standard gauge as the game
  measures it).
- Extension (--extend-of NAME --end a|b --length M): no stubs or placeholders at the start (author, 2026-12-12). The
  extension leaves the existing siding at its last node before the end turnout, runs on parallel for about M more
  metres and joins the line through a new turnout. The old turnout stays, as a crossover in the middle of the longer
  siding. The new switch on the siding only exists once the extension's track group is built.
- Single-ended (--stub a|b): only the switch at that end (a: lower km); the track runs on at the offset to the other
  --km and stops there. For house tracks, coal tracks and industry tracks: a rear switch costs money and is never used.
- --side auto picks the side where the pre-carve ground lies nearest the rail (less cut and fill).
- Track groups: none here. src/Progression.cs makes a group of every segment with a siding's id prefix, for the
  sidings it lists as milestones; the starting sidings are simply not listed.
- Ids: N-sd-<name>-<hash>-<n>, S-sd-<name>-<hash>-<n>. mainline_to_map replaces only its own tags, so these survive a
  re-run of the line, as long as the switch nodes keep their stations (if the line moves there, re-lay the siding).
- Rail for tools/roadbed.py: lore/terrain-survey/rail-sd-<name>-00.npy (x, z, node height, flag), with --write. Carve
  with roadbed.py --only 'rail-sd-*'.

usage: python tools/siding_to_map.py --name sc-foot --km 14.9 15.15 [--write]
       python tools/siding_to_map.py --name harper --near 61.2 [--write]
       python tools/siding_to_map.py --name sc-foot-x --extend-of sc-foot --end b --length 200 [--write]
       python tools/siding_to_map.py --name vernal-coal --remove [--write]
"""
import argparse, hashlib, json, math, os, re, sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True, help='short id, e.g. sc-foot')
ap.add_argument('--line', default='ml', help='the line tag the siding sits beside')
ap.add_argument('--km', type=float, nargs=2, help='switch to switch, km along the line (snapped to its nodes)')
ap.add_argument('--near', type=float, help='find the best stretch near this km')
ap.add_argument('--window', type=float, default=1.5, help='with --near: search this far either way (km)')
ap.add_argument('--length', type=float, default=250.0, help='with --near: switch to switch (m); with --extend-of: added length (m)')
ap.add_argument('--extend-of', default='', help='extend this siding (its --name) instead of laying a new one')
ap.add_argument('--end', choices=['a', 'b'], help='with --extend-of: a = toward lower km, b = higher')
ap.add_argument('--side', default='auto', choices=['auto', 'left', 'right'], help='left/right facing increasing km')
ap.add_argument('--offset', type=float, default=4.5, help='track centres (m)')
ap.add_argument('--radius', type=float, default=120.0, help='turnout curve radius (m)')
ap.add_argument('--step', type=float, default=25.0, help='node spacing along the siding (m)')
ap.add_argument('--max-grade', type=float, default=2.6, help='with --near: steepest overall grade allowed, percent')
ap.add_argument('--min-radius', type=float, default=150.0, help='with --near: sharpest line curve allowed (m)')
ap.add_argument('--parent', help='lay off this track instead of a line: an exact segment id prefix such as S-sd-dutch- (its own segments only, not S-sd-dutch-x-); --km is then metres/1000 along it from the end nearer the line\'s lower km (author, 2026-12-13: a coal spur off the Dutch passing siding)')
ap.add_argument('--stub', choices=['a', 'b'], help='single-ended: keep only the switch at end a (lower km) or b; the other end stops at the offset (author, 2026-12-13: switches are expensive and a house track or coal track never uses its rear one)')
ap.add_argument('--stub-length', type=float, help='with --stub: clear track past the turnout (m); the stub then ends there, not at the other --km node (author, 2026-12-13: a coal track needs room for one car)')
ap.add_argument('--remove', action='store_true', help='take the siding --name out of the map (its own nodes and segments, its rail file); the line\'s switch nodes stay as through nodes (2026-12-20: the Vernal coal track, its tower gone)')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
if not re.fullmatch(r'[a-z0-9-]+', a.name): sys.exit('--name: lower case, digits and dashes')
# This siding's own ids only: N-sd-<name>-<hash>-<n>. A plain prefix test would also take other sidings whose names
# start with this one (--name vernal took vernal-coal and vernal-house).
OWN = re.compile(r'[NS]-sd-' + re.escape(a.name) + r'-[0-9a-f]{4}-\d{3}$')
if a.remove:
    mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); gr = M['graph']
    gone_n = [k for k in gr['nodes'] if OWN.match(k)]; gone_s = [k for k in gr['segments'] if OWN.match(k)]
    if not gone_s: sys.exit(f'no siding {a.name} in the map')
    used = []
    for ar in M['ops']['areas'].values():                    # industry spans still on it: refuse (move or drop them first)
        for ik, ind in ar.get('industries', {}).items():
            for sp in (ind.get('trackSpans') or {}).values():
                if any(loc.split('|')[0] in gone_s for loc in sp): used.append(ik)
    print(f'siding {a.name}: {len(gone_n)} nodes, {len(gone_s)} segments' + (f'; spans on it: {sorted(set(used))}' if used else ''))
    if not a.write: sys.exit(0)
    if used: sys.exit('not removed: industries still have spans on it')
    gr['nodes'] = {k: v for k, v in gr['nodes'].items() if k not in set(gone_n)}
    gr['segments'] = {k: v for k, v in gr['segments'].items() if k not in set(gone_s)}
    for key in ('segments', 'ballastSegments', 'tieSpacingSegments'):
        d = M.get('narrowGauge', {}).get(key)
        if isinstance(d, dict):
            for k in [k for k in d if k in set(gone_s)]: del d[k]
    tmp = mp + '.tmp'; json.dump(M, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, mp)
    rd = os.path.join(ROOT, 'lore', 'terrain-survey')
    for f in os.listdir(rd):
        if re.fullmatch(f'rail-sd-{re.escape(a.name)}-\\d+\\.npy', f): os.remove(os.path.join(rd, f)); print(f'  removed {f}')
    print(f'{mp}: removed siding {a.name}')
    sys.exit(0)
if sum(bool(v) for v in (a.km, a.near is not None, a.extend_of)) != 1: sys.exit('give one of --km, --near, --extend-of')
if a.extend_of and not a.end: sys.exit('--extend-of needs --end')

mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); gr = M['graph']; NODES = gr['nodes']; SEGS = gr['segments']
tag = a.line
R, off = a.radius, a.offset
th = math.acos(1 - off / (2 * R)); T = 2 * R * math.sin(th); th_d = math.degrees(th)   # reverse curve to the offset

# ---- the line: its nodes in station order, and its game curve ----------------------------------------------------------
def station(nid):
    t = nid.rsplit('-', 1)[1]                                # split_curves.py's '<station>x<i>' nodes sit just past <station>
    if 'x' in t: s_, i_ = t.split('x'); return int(s_) + 0.01 * int(i_)
    return int(t)
if a.parent:                                                 # a siding as the parent: its chain, stationed in metres
    _own = re.compile(re.escape(a.parent) + r'[0-9a-f]{4}-\d{3}$')
    line_segs = {k: v for k, v in SEGS.items() if _own.match(k)}
    if not line_segs: sys.exit(f'no segments {a.parent}<hash>-<n>')
    _adj = {}
    for v in line_segs.values(): _adj.setdefault(v['a'], []).append(v['b']); _adj.setdefault(v['b'], []).append(v['a'])
    _ends = [n for n, l in _adj.items() if len(l) == 1]
    if len(_ends) != 2: sys.exit(f'{a.parent}: not a simple chain ({len(_ends)} ends)')
    _ln = sorted((int(n.rsplit('-', 1)[1]), n) for n in NODES if n.startswith(f'N-{tag}-') and n.rsplit('-', 1)[1].isdigit())
    def _km_of(nid):
        q = np.array(NODES[nid]['position']); return min(_ln, key=lambda sn: np.hypot(*(np.array(NODES[sn[1]]['position'])[[0, 2]] - q[[0, 2]])))[0]
    _chain = [min(_ends, key=_km_of)]
    while len(_chain) < len(_adj):
        _chain.append(next(o for o in _adj[_chain[-1]] if o not in _chain))
    _st = {_chain[0]: 0}
    for x_, y_ in zip(_chain, _chain[1:]):
        _st[y_] = _st[x_] + int(round(np.hypot(*(np.array(NODES[y_]['position']) - np.array(NODES[x_]['position']))[[0, 2]])))
    def station(nid): return _st[nid]
    lnodes = list(_chain)
    print(f'parent {a.parent}: {len(lnodes)} nodes, {_st[_chain[-1]]} m, from {_chain[0]} (nearer {tag} km {_km_of(_chain[0]) / 1000:.2f})')
else:
    line_segs = {k: v for k, v in SEGS.items() if k.startswith(f'S-{tag}-')}
    lnodes = sorted({n for v in line_segs.values() for n in (v['a'], v['b']) if n.startswith(f'N-{tag}-')}, key=station)
lidx = {n: i for i, n in enumerate(lnodes)}
st = np.array([station(n) for n in lnodes])
pair = {}
for k, v in line_segs.items(): pair[(v['a'], v['b'])] = (k, v); pair[(v['b'], v['a'])] = (k, v)

def pos(nid): return np.array(NODES[nid]['position'], dtype=float)
def fwd_rot(rot):
    p, y = math.radians(rot[0]), math.radians(rot[1])
    return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
def ang(u, v): return math.degrees(math.acos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def bezier(A, B, fa, fb, n):                                 # Track.TrackSegment.ComputeBezierHandles, as mainline_to_map
    v = B - A; m = np.linalg.norm(v); u = v / m
    ta = fa if np.dot(fa, v) >= 0 else -fa; tb = fb if np.dot(fb, -v) >= 0 else -fb
    n1, n2 = ang(ta, u), ang(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B

class Curve:
    """The line's dense game curve over node indices j0..j1, with distance s along it."""
    def __init__(self, j0, j1):
        j0, j1 = max(0, j0), min(len(lnodes) - 1, j1)
        pts, self.flagged = [], []
        for j in range(j0, j1):
            na, nb = lnodes[j], lnodes[j + 1]
            if (na, nb) not in pair: sys.exit(f'no line segment between {na} and {nb}')
            k, v = pair[(na, nb)]
            if v.get('flags', 0): self.flagged.append(j)
            C = bezier(pos(na), pos(nb), fwd_rot(NODES[na]['rotation']), fwd_rot(NODES[nb]['rotation']), 51)
            pts.append(C if not pts else C[1:])
        self.P = np.vstack(pts); self.j0 = j0
        self.ds = np.r_[0, np.cumsum(np.hypot(np.diff(self.P[:, 0]), np.diff(self.P[:, 2])))]
        self.ns = {lnodes[j]: self.ds[(j - j0) * 50] for j in range(j0, j1 + 1)}
        h = np.degrees(np.arctan2(np.diff(self.P[:, 0]), np.diff(self.P[:, 2])))
        self.hd = np.r_[h, h[-1]]
    def at(self, s):
        """Point, horizontal unit tangent (increasing km) and grade at s."""
        P, ds = self.P, self.ds
        s = float(np.clip(s, ds[0], ds[-1])); j = int(np.clip(np.searchsorted(ds, s) - 1, 0, len(ds) - 2))
        f = (s - ds[j]) / max(ds[j + 1] - ds[j], 1e-9); p = P[j] + f * (P[j + 1] - P[j])
        d = P[min(j + 3, len(P) - 1)] - P[max(j - 2, 0)]; h = math.hypot(d[0], d[2])
        return p, np.array([d[0] / h, d[2] / h]), d[1] / h
    def s_near(self, p):
        return self.ds[int(np.argmin(np.hypot(self.P[:, 0] - p[0], self.P[:, 2] - p[2])))]
    def min_radius(self, sa, sb, w=20.0):
        m = (self.ds >= sa) & (self.ds <= sb); idx = np.flatnonzero(m)
        best = 1e9
        for i in idx:
            j = np.searchsorted(self.ds, self.ds[i] + w)
            if j >= len(self.ds) or self.ds[j] > sb: break
            dh = abs((self.hd[j] - self.hd[i] + 180) % 360 - 180)
            if dh > 1e-6: best = min(best, w / math.radians(dh))
        return best

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ter = rt.Terrain(tp.PRECARVE if os.path.isdir(tp.PRECARVE) else tp.LIVE)
def side_cost(cv, sa, sb, sign, n=12):
    c = []
    for s in np.linspace(sa, sb, n):
        p, t, _ = cv.at(s); nrm = np.array([-t[1], t[0]]) * sign       # left of travel = (-tz, tx)
        c.append(abs(ter.height(p[0] + off * nrm[0], p[2] + off * nrm[1]) - (p[1] - 0.6)))
    return float(np.mean(c)), float(np.max(c))
def in_flagged(cv, ja, jb): return any(ja <= j < jb for j in cv.flagged)

# ---- where -------------------------------------------------------------------------------------------------------------
EXT = None
if a.extend_of:
    pre = f'N-sd-{a.extend_of}-'
    own = {k for k in NODES if k.startswith(pre)}
    if not own: sys.exit(f'no siding {a.extend_of} in the map')
    adj = {}
    for v in SEGS.values():
        adj.setdefault(v['a'], []).append(v['b']); adj.setdefault(v['b'], []).append(v['a'])
    sw = sorted({o for n in own for o in adj[n] if o.startswith(f'N-{tag}-')}, key=station)
    if len(sw) != 2: sys.exit(f'{a.extend_of}: expected two switches on the line, found {sw}')
    B0 = sw[1] if a.end == 'b' else sw[0]
    mid = [o for o in adj[B0] if o in own][0]
    J = [o for o in adj[mid] if o in own and o != B0][0]
    i_sw = lidx[B0]
    span = int(a.length / 20) + 20
    cv = Curve(i_sw - span, i_sw + span)
    sB = cv.ns[B0]; sJ = cv.s_near(pos(J)); d = 1 if a.end == 'b' else -1
    target = sB + d * a.length
    cands = [n for n in cv.ns if d * (cv.ns[n] - sJ) >= T + 20]
    if not cands: sys.exit('no line node far enough on')
    B2 = min(cands, key=lambda n: abs(cv.ns[n] - target))
    pJ = pos(J); p, t, _ = cv.at(sJ)
    SIGN = 1 if np.dot(pJ[[0, 2]] - p[[0, 2]], [-t[1], t[0]]) > 0 else -1
    side = 'left' if SIGN == 1 else 'right'
    ja, jb = sorted((lidx[B0], lidx[B2]))
    if in_flagged(cv, ja, jb): sys.exit('the extension would run beside a bridge or tunnel')
    s2 = cv.ns[B2]
    EXT = dict(J=J, B2=B2, sJ=sJ, s2=s2, d=d, far=sw[0] if a.end == 'b' else sw[1])
    costs = {side: side_cost(cv, min(sJ, s2), max(sJ, s2), SIGN)}
    A_ID, B_ID = (B0, B2) if d == 1 else (B2, B0)
    s0, s1 = cv.ns[A_ID], cv.ns[B_ID]
else:
    if a.km:
        i0 = int(np.argmin(np.abs(st - a.km[0] * 1000))); i1 = int(np.argmin(np.abs(st - a.km[1] * 1000)))
        if i1 <= i0 + 1: sys.exit('the switches snap to the same or adjacent nodes: widen --km')
        cv = Curve(i0 - 2, i1 + 2)
        if in_flagged(cv, i0, i1): sys.exit('a bridge or tunnel between the switches: move the siding')
        A_ID, B_ID = lnodes[i0], lnodes[i1]
    else:
        lo = int(np.searchsorted(st, (a.near - a.window) * 1000)); hi = int(np.searchsorted(st, (a.near + a.window) * 1000))
        cv = Curve(lo - 2, hi + int(a.length / 20) + 4)
        best = None
        for i0 in range(lo, hi):
            n0 = lnodes[i0]; sA = cv.ns[n0]
            cand = [lnodes[j] for j in range(i0 + 2, min(len(lnodes), i0 + int(a.length / 15) + 3))
                    if lnodes[j] in cv.ns and abs(cv.ns[lnodes[j]] - sA - a.length) <= 20]
            if not cand: continue
            n1 = min(cand, key=lambda n: abs(cv.ns[n] - sA - a.length)); i1 = lidx[n1]; sB = cv.ns[n1]
            if in_flagged(cv, i0 - 1, i1 + 1): continue
            g = (pos(n1)[1] - pos(n0)[1]) / (sB - sA) * 100
            if abs(g) > a.max_grade: continue
            rmin = cv.min_radius(sA, sB)
            if rmin < a.min_radius: continue
            cl, cr = side_cost(cv, sA + T, sB - T, 1, 8), side_cost(cv, sA + T, sB - T, -1, 8)
            c = min(cl, cr, key=lambda x: x[0])
            score = c[0] + 0.5 * c[1] + 0.8 * abs(g) + 300.0 / rmin + 0.5 * abs(st[i0] / 1000 + a.length / 2000 - a.near)
            if best is None or score < best[0]: best = (score, n0, n1, g, rmin)
        if best is None: sys.exit(f'no stretch near km {a.near} fits (grade <= {a.max_grade}%, R >= {a.min_radius} m, no bridges)')
        A_ID, B_ID = best[1], best[2]
        print(f'best near km {a.near}: score {best[0]:.1f}, grade {best[3]:+.1f}%, line R >= {best[4]:.0f} m')
    s0, s1 = cv.ns[A_ID], cv.ns[B_ID]
    if a.stub and a.stub_length:                             # the stub's end where asked, inside the --km stretch
        if a.stub == 'a': s1 = min(s1, s0 + T + a.stub_length)
        else: s0 = max(s0, s1 - T - a.stub_length)
    if a.stub and s1 - s0 < T + 10: sys.exit(f'{s1 - s0:.0f} m: too short for a {T:.0f} m turnout and a stub')
    if not a.stub and s1 - s0 < 2 * T + 30: sys.exit(f'switches {s1 - s0:.0f} m apart: too short for two {T:.0f} m turnouts and a siding')
    costs = {'left': side_cost(cv, s0 + T, s1 - T, 1), 'right': side_cost(cv, s0 + T, s1 - T, -1)}
    side = a.side if a.side != 'auto' else min(costs, key=lambda k: costs[k][0])
    SIGN = 1 if side == 'left' else -1
L = s1 - s0

# ---- the track in line coordinates: (s, n, heading relative to the line, + toward the siding side, existing node id) ----
def body(sa, sb):
    n = max(1, int(math.ceil((sb - sa) / a.step)))
    return [(sa + (sb - sa) * i / n, off, 0.0, None) for i in range(n + 1)]
if EXT is None and a.stub == 'a':                            # one switch, at the lower km; a stub at the other end
    pts = [(s0, 0.0, 0.0, A_ID), (s0 + T / 2, off / 2, th_d, None)] + body(s0 + T, s1)
elif EXT is None and a.stub == 'b':
    pts = body(s0, s1 - T) + [(s1 - T / 2, off / 2, -th_d, None), (s1, 0.0, 0.0, B_ID)]
elif EXT is None:
    pts = [(s0, 0.0, 0.0, A_ID), (s0 + T / 2, off / 2, th_d, None)] + body(s0 + T, s1 - T) \
          + [(s1 - T / 2, off / 2, -th_d, None), (s1, 0.0, 0.0, B_ID)]
elif EXT['d'] == 1:                                          # from J on toward higher km
    pts = [(EXT['sJ'], off, 0.0, EXT['J'])] + body(EXT['sJ'], s1 - T)[1:] + [(s1 - T / 2, off / 2, -th_d, None), (s1, 0.0, 0.0, B_ID)]
else:
    pts = [(s0, 0.0, 0.0, A_ID), (s0 + T / 2, off / 2, th_d, None)] + body(s0 + T, EXT['sJ'])[:-1] + [(EXT['sJ'], off, 0.0, EXT['J'])]

# ---- to the world -------------------------------------------------------------------------------------------------------
nodes = {}                                                   # key -> dict(id, existing, p, rot)
def world(s, n, rel):
    p, t, g = cv.at(s); nrm = np.array([-t[1], t[0]]) * SIGN
    yaw = (math.degrees(math.atan2(t[0], t[1])) - SIGN * rel) % 360   # bearings run clockwise: a left turn lowers them
    return np.array([p[0] + n * nrm[0], p[1], p[2] + n * nrm[1]]), [round(-math.degrees(math.atan(g)), 3), round(yaw, 3), 0.0]
def existing(nid):
    k = ('E', nid)
    if k not in nodes: nodes[k] = dict(id=nid, existing=True, p=pos(nid), rot=NODES[nid]['rotation'])
    return k
K = []
for i, (s, n, rel, nid) in enumerate(pts):
    if nid: K.append(existing(nid)); continue
    k = ('N', i); p, rot = world(s, n, rel); nodes[k] = dict(id=None, existing=False, p=p, rot=rot); K.append(k)
segs = list(zip(K, K[1:]))

# ---- checks -------------------------------------------------------------------------------------------------------------
def fwdk(k): return fwd_rot(nodes[k]['rot'])
def curve(ka, kb, n=200): return bezier(nodes[ka]['p'], nodes[kb]['p'], fwdk(ka), fwdk(kb), n)
problems, report = [], []
nbr = {}
for ka, kb in segs: nbr.setdefault(ka, []).append(kb); nbr.setdefault(kb, []).append(ka)
for k in [k for k in list(nodes) if nodes[k]['existing']]:                   # the map's own segments at existing nodes
    for sk, v in SEGS.items():
        if sk.startswith(f'S-sd-{a.name}-'): continue                     # our own, from an earlier write
        for x_, y_ in ((v['a'], v['b']), (v['b'], v['a'])):
            if x_ == nodes[k]['id']: nbr[k].append(existing(y_))
for k, lst in nbr.items():
    if len(lst) > 3: problems.append(f'{nodes[k]["id"]} would have {len(lst)} segments')
    if len(lst) != 3: continue
    A_, F_ = nodes[k]['p'], fwdk(k)
    for sgn in (1, -1):
        legs = [o for o in lst if np.sign(np.dot(nodes[o]['p'] - A_, F_)) == sgn]
        if len(legs) != 2: continue
        C0, C1 = curve(k, legs[0]), curve(k, legs[1])
        sep = np.array([np.min(np.hypot(C1[:, 0] - q[0], C1[:, 2] - q[2])) for q in C0])
        hit = np.flatnonzero(sep >= 1.435)
        where = nodes[k]['id'] or 'a new siding node'
        if not len(hit) or hit[0] >= len(sep) - 2: problems.append(f'no frog at {where}: legs reach {sep.max():.2f} m apart')
        else: report.append(f'frog at {where}: {hit[0] / (len(sep) - 1) * np.linalg.norm(nodes[legs[0]]["p"] - A_):.1f} m out')
C = np.vstack([curve(ka, kb, 60)[:-1] for ka, kb in segs] + [nodes[K[-1]]['p'][None]])
h = np.hypot(np.diff(C[:, 0]), np.diff(C[:, 2])); hd = np.degrees(np.arctan2(np.diff(C[:, 0]), np.diff(C[:, 2])))
dh = (np.diff(hd) + 180) % 360 - 180; w = 10
rsm = [np.sum(h[i:i + w]) / max(np.radians(abs(np.sum(dh[i:i + w]))), 1e-9) for i in range(0, len(dh) - w)]
what = f'extension of {a.extend_of} at its {a.end} end' if EXT else 'siding'
km_a, km_b = station(A_ID) / 1000, station(B_ID) / 1000
print(f'{what} {a.name} beside {tag}: km {km_a:.2f}-{km_b:.2f}, switches {A_ID} .. {B_ID} ({L:.0f} m apart), side {side} '
      f'(ground miss mean/max ' + ', '.join(f'{k} {v[0]:.1f}/{v[1]:.1f} m' for k, v in costs.items()) + ')')
print(f'  {np.sum(h):.0f} m of track, sharpest R {min(rsm) if rsm else 0:.0f} m, grade {(C[-1, 1] - C[0, 1]) / np.sum(h) * 100:+.1f}%; '
      + (f'single-ended (switch at {a.stub}), clear track about {L - T:.0f} m' if a.stub and not EXT else f'clear siding about {L - 2 * T:.0f} m' if not EXT else f'siding now {abs(station(EXT["B2"]) - station(EXT["far"])):.0f} m switch to switch (stations)'))
for r_ in report: print('  ' + r_)
print(f'{len(problems)} problems' + ''.join('\n  ' + p for p in problems))
if not a.write: sys.exit(0)
if problems: sys.exit('not written: fix the problems first')

# ---- write ----------------------------------------------------------------------------------------------------------------
pre_n, pre_s = f'N-sd-{a.name}-', f'S-sd-{a.name}-'
gr['nodes'] = {k: v for k, v in gr['nodes'].items() if not OWN.match(k)}
gr['segments'] = {k: v for k, v in gr['segments'].items() if not OWN.match(k)}
newk = [k for k in K if not nodes[k]['existing']]
for i, k in enumerate(newk):
    n = nodes[k]; n['id'] = f"N-sd-{a.name}-{hashlib.md5(f'{a.name}N{i}'.encode()).hexdigest()[:4]}-{i:03d}"
    gr['nodes'][n['id']] = {'position': [round(float(v), 3) for v in n['p']], 'rotation': n['rot']}
rail = []
for j, (ka, kb) in enumerate(segs):
    sidn = f"S-sd-{a.name}-{hashlib.md5(f'{a.name}S{j}'.encode()).hexdigest()[:4]}-{j:03d}"
    gr['segments'][sidn] = {'a': nodes[ka]['id'], 'b': nodes[kb]['id']}
    Cs = curve(ka, kb, max(4, int(np.linalg.norm(nodes[kb]['p'] - nodes[ka]['p'])) + 1))
    rail.append(np.c_[Cs[:-1, 0], Cs[:-1, 2], Cs[:-1, 1], np.zeros(len(Cs) - 1)])
json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2)
rd = os.path.join(ROOT, 'lore', 'terrain-survey')
for f in os.listdir(rd):
    if re.fullmatch(f'rail-sd-{re.escape(a.name)}-\\d+\\.npy', f): os.remove(os.path.join(rd, f))
np.save(os.path.join(rd, f'rail-sd-{a.name}-00.npy'), np.vstack(rail).astype(np.float32))
print(f'{mp}: wrote {len(newk)} nodes, {len(segs)} segments (prefix {pre_s}); rail-sd-{a.name}-00.npy')
