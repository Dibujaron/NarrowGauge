"""Lay a passing siding beside a line already in Data/Map.json (lore/progression.md, "Short sidings first").

The siding runs parallel to the line at --offset (track centres), joined to it by two turnouts. Each switch is one of
the line's own nodes (mainline_to_map makes one every 25-50 m, ids from the station, kept across re-runs), so the line
itself is not rewritten: the node just gets a third segment. Between the switches the siding follows the line's game
curve (the Bezier the game draws between its nodes), level across, at the line's height.

- Turnouts: a reverse curve of radius --radius out to the offset (R 120 and 4.5 m centres, as the yard ladders:
  ~11 deg, ~47 m long). The first siding node sits mid-curve, so the game's curve from the switch follows the arc and
  the frog falls inside both diverging segments (checked here, on the game's curves, at standard gauge as the game
  measures it).
- --extend a|b: that end joins the line through a crossover instead: the siding runs on past the crossover's switch
  as a stub (--stub m past the line's switch), so a later milestone can extend it from the stub without taking any
  track out (lore/progression.md, "Mid-length crossover").
- --side auto picks the side where the pre-carve ground lies nearest the rail (less cut and fill).
- --group: the siding is a milestone's track group (src/Progression.cs picks it up by its id prefix); omit for track
  open at the start.
- Ids: N-sd-<name>-<hash>-<n>, S-sd-<name>-<hash>-<n>. mainline_to_map replaces only its own tags, so these survive a
  re-run of the line, as long as the switch nodes keep their stations.
- Rail for tools/roadbed.py: lore/terrain-survey/rail-sd-<name>-NN.npy (x, z, node height, flag), with --write. Carve
  with roadbed.py --only 'rail-sd-*'.

usage: python tools/siding_to_map.py --name sc-foot --km 15.0 15.25 [--side auto] [--extend b] [--write]
"""
import argparse, hashlib, json, math, os, re, sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True, help='short id, e.g. sc-foot')
ap.add_argument('--line', default='ml', help='the line tag the siding sits beside')
ap.add_argument('--km', type=float, nargs=2, required=True, help='switch to switch, km along the line (snapped to its nodes)')
ap.add_argument('--side', default='auto', choices=['auto', 'left', 'right'], help='left/right facing increasing km')
ap.add_argument('--offset', type=float, default=4.5, help='track centres (m)')
ap.add_argument('--radius', type=float, default=120.0, help='turnout curve radius (m)')
ap.add_argument('--step', type=float, default=25.0, help='node spacing along the siding (m)')
ap.add_argument('--extend', default='none', choices=['none', 'a', 'b'], help='crossover at this end, siding runs on as a stub')
ap.add_argument('--stub', type=float, default=15.0, help='with --extend: the stub reaches this far past the line switch (m)')
ap.add_argument('--group', default='', help='track group id (milestone siding); not written into Map.json, listed for Progression.cs')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
if not re.fullmatch(r'[a-z0-9-]+', a.name): sys.exit('--name: lower case, digits and dashes')

mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); gr = M['graph']; NODES = gr['nodes']
tag = a.line

# ---- the line: its nodes in station order, and its game curve ----------------------------------------------------------
def station(nid): return int(nid.rsplit('-', 1)[1])
line_segs = {k: v for k, v in gr['segments'].items() if k.startswith(f'S-{tag}-')}
lnodes = sorted({n for v in line_segs.values() for n in (v['a'], v['b']) if n.startswith(f'N-{tag}-')}, key=station)
st = np.array([station(n) for n in lnodes])
i0 = int(np.argmin(np.abs(st - a.km[0] * 1000))); i1 = int(np.argmin(np.abs(st - a.km[1] * 1000)))
if i1 <= i0 + 1: sys.exit('the switches snap to the same or adjacent nodes: widen --km')
A_ID, B_ID = lnodes[i0], lnodes[i1]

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

# segment lookup between consecutive line nodes, and a check that the stretch is plain ground track
pair = {}
for k, v in line_segs.items(): pair[(v['a'], v['b'])] = (k, v); pair[(v['b'], v['a'])] = (k, v)
lo_i, hi_i = max(0, i0 - 1), min(len(lnodes) - 1, i1 + 1)
pts = []
for j in range(lo_i, hi_i):
    na, nb = lnodes[j], lnodes[j + 1]
    if (na, nb) not in pair: sys.exit(f'no line segment between {na} and {nb}')
    k, v = pair[(na, nb)]
    if j >= i0 and j < i1 and v.get('flags', 0): sys.exit(f'{k} is a bridge or tunnel (flags {v["flags"]}): move the siding')
    C = bezier(pos(na), pos(nb), fwd_rot(NODES[na]['rotation']), fwd_rot(NODES[nb]['rotation']), 101)
    pts.append(C if not pts else C[1:])
P = np.vstack(pts)                                           # dense game curve, lo_i .. hi_i
ds = np.r_[0, np.cumsum(np.hypot(np.diff(P[:, 0]), np.diff(P[:, 2])))]
def s_of(nid):
    p = pos(nid); return ds[int(np.argmin(np.hypot(P[:, 0] - p[0], P[:, 2] - p[2])))]
s0, s1 = s_of(A_ID), s_of(B_ID)
L = s1 - s0
def at(s):
    """Line point, horizontal unit tangent (increasing km) and grade at distance s along the dense curve."""
    s = float(np.clip(s, ds[0], ds[-1])); j = int(np.clip(np.searchsorted(ds, s) - 1, 0, len(ds) - 2))
    f = (s - ds[j]) / max(ds[j + 1] - ds[j], 1e-9); p = P[j] + f * (P[j + 1] - P[j])
    d = P[min(j + 3, len(P) - 1)] - P[max(j - 2, 0)]; h = math.hypot(d[0], d[2])
    return p, np.array([d[0] / h, d[2] / h]), d[1] / h

# ---- the siding in line coordinates: (s, n, heading relative to the line) ----------------------------------------------
R, off = a.radius, a.offset
th = math.acos(1 - off / (2 * R)); T = 2 * R * math.sin(th)    # reverse curve out to the offset
if L < 2 * T + 30: sys.exit(f'switches {L:.0f} m apart: too short for two {T:.0f} m turnouts and a siding')

ter = rt.Terrain('C:/Users/dibuj/dev/uw-terrain-precarve' if os.path.isdir('C:/Users/dibuj/dev/uw-terrain-precarve') else os.path.join(ROOT, 'Terrain'))
def side_cost(sign):
    c = []
    for s in np.linspace(s0 + T, s1 - T, 12):
        p, t, _ = at(s); nrm = np.array([-t[1], t[0]]) * sign   # left of travel = (-tz, tx)
        x, z = p[0] + off * nrm[0], p[2] + off * nrm[1]
        c.append(abs(ter.height(x, z) - (p[1] - 0.6)))
    return float(np.mean(c)), float(np.max(c))
costs = {'left': side_cost(1), 'right': side_cost(-1)}
side = a.side if a.side != 'auto' else min(costs, key=lambda k: costs[k][0])
SIGN = 1 if side == 'left' else -1

# siding points: (s, n, heading relative to the line, + toward the siding side, line node id or None)
th_d = math.degrees(th)
ext_a, ext_b = a.extend == 'a', a.extend == 'b'
def body(sa, sb):
    n = max(1, int(math.ceil((sb - sa) / a.step)))
    return [(sa + (sb - sa) * i / n, off, 0.0, None) for i in range(n + 1)]
# the siding itself, a end to b end; with a crossover, the siding runs on as a stub and the crossover's siding switch
# is a node of it (a break in the body, so no short segment next to it)
breaks = [(s0 - a.stub) if ext_a else (s0 + T)] + ([s0 + T] if ext_a else []) + ([s1 - T] if ext_b else []) \
         + [(s1 + a.stub) if ext_b else (s1 - T)]
sid = [] if ext_a else [(s0, 0.0, 0.0, A_ID), (s0 + T / 2, off / 2, th_d, None)]
for sa, sb in zip(breaks, breaks[1:]):
    for p_ in body(sa, sb):
        if not sid or abs(p_[0] - sid[-1][0]) > 0.5: sid.append(p_)
if not ext_b: sid += [(s1 - T / 2, off / 2, -th_d, None), (s1, 0.0, 0.0, B_ID)]
tracks = [('siding', sid)]
if ext_a: tracks.append(('crossover a', [(s0 + T, off, 0.0, None), (s0 + T / 2, off / 2, th_d, None), (s0, 0.0, 0.0, A_ID)]))
if ext_b: tracks.append(('crossover b', [(s1 - T, off, 0.0, None), (s1 - T / 2, off / 2, -th_d, None), (s1, 0.0, 0.0, B_ID)]))

# ---- to the world -------------------------------------------------------------------------------------------------------
nodes = {}                                                   # key (rounded s, n) -> dict
def world(s, n, rel):
    p, t, g = at(s); nrm = np.array([-t[1], t[0]]) * SIGN
    x, z = p[0] + n * nrm[0], p[2] + n * nrm[1]
    yaw = (math.degrees(math.atan2(t[0], t[1])) + (-SIGN) * rel) % 360   # toward the siding side: left turn = -yaw
    return x, p[1], z, yaw, -math.degrees(math.atan(g))
def key(s, n): return (round(s * 2), round(n * 2))
built = []
for name, pts_ in tracks:
    K = []
    for s, n, rel, nid in pts_:
        k = ('L', nid) if nid else key(s, n)
        if k not in nodes:
            if nid: nodes[k] = dict(id=nid, line=True, p=pos(nid), rot=NODES[nid]['rotation'])
            else:
                x, y, z, yaw, pitch = world(s, n, rel)
                nodes[k] = dict(id=None, line=False, p=np.array([x, y, z]), rot=[round(pitch, 3), round(yaw, 3), 0.0])
        K.append(k)
    built.append((name, pts_, K))
tracks = built
segs = [(ka, kb, ti) for ti, (_, _, K) in enumerate(tracks) for ka, kb in zip(K, K[1:])]

# ---- checks -------------------------------------------------------------------------------------------------------------
def fwdk(k): return fwd_rot(nodes[k]['rot'])
def curve(ka, kb, n=200): return bezier(nodes[ka]['p'], nodes[kb]['p'], fwdk(ka), fwdk(kb), n)
problems, report = [], []
nbr = {}
for ka, kb, _ in segs: nbr.setdefault(ka, []).append(kb); nbr.setdefault(kb, []).append(ka)
# line neighbours of the line switches
for k in [k for k in nodes if nodes[k]['line']]:
    j = lnodes.index(nodes[k]['id'])
    for jj in (j - 1, j + 1):
        kk = ('L', lnodes[jj])
        if kk not in nodes: nodes[kk] = dict(id=lnodes[jj], line=True, p=pos(lnodes[jj]), rot=NODES[lnodes[jj]]['rotation'])
        nbr.setdefault(k, []).append(kk)
for k, lst in nbr.items():
    if len(lst) != 3: continue
    A_, F_ = nodes[k]['p'], fwdk(k)
    for sgn in (1, -1):
        legs = [o for o in lst if np.sign(np.dot(nodes[o]['p'] - A_, F_)) == sgn]
        if len(legs) != 2: continue
        C0, C1 = curve(k, legs[0]), curve(k, legs[1])
        sep = np.array([np.min(np.hypot(C1[:, 0] - q[0], C1[:, 2] - q[2])) for q in C0])
        hit = np.flatnonzero(sep >= 1.435)
        where = nodes[k]['id'] or f'siding node at {k}'
        if not len(hit) or hit[0] >= len(sep) - 2: problems.append(f'no frog at {where}: legs reach {sep.max():.2f} m apart')
        else: report.append(f'frog at {where}: {hit[0] / (len(sep) - 1) * np.linalg.norm(nodes[legs[0]]["p"] - A_):.1f} m out')
# sharpest curve and grade on the siding
for ti, (name, pts_, K) in enumerate(tracks):
    C = np.vstack([curve(ka, kb, 60)[:-1] for ka, kb in zip(K, K[1:])] + [nodes[K[-1]]['p'][None]])
    h = np.hypot(np.diff(C[:, 0]), np.diff(C[:, 2])); hd = np.degrees(np.arctan2(np.diff(C[:, 0]), np.diff(C[:, 2])))
    dh = (np.diff(hd) + 180) % 360 - 180; rr = h[1:] / np.maximum(np.radians(np.abs(dh)), 1e-9)
    w = 10; rsm = [np.sum(h[i:i + w]) / max(np.radians(abs(np.sum(dh[i:i + w]))), 1e-9) for i in range(0, len(dh) - w)]
    report.append(f'{name}: {np.sum(h):.0f} m, sharpest R {min(rsm) if rsm else 0:.0f} m, grade {(C[-1, 1] - C[0, 1]) / np.sum(h) * 100:+.1f}% overall')

print(f'siding {a.name} beside {tag}: switches {A_ID} .. {B_ID} ({L:.0f} m apart), side {side} '
      f'(mean/max ground miss left {costs["left"][0]:.1f}/{costs["left"][1]:.1f} m, right {costs["right"][0]:.1f}/{costs["right"][1]:.1f} m)')
print(f'  turnouts R {R:.0f}, {th_d:.1f} deg, {T:.0f} m; clear siding about {L - 2 * T + (a.stub + T if a.extend != "none" else 0):.0f} m'
      + (f'; crossover at the {a.extend} end' if a.extend != 'none' else ''))
for r_ in report: print('  ' + r_)
print(f'{len(problems)} problems' + ''.join('\n  ' + p for p in problems))
if not a.write: sys.exit(0)
if problems: sys.exit('not written: fix the problems first')

# ---- write ----------------------------------------------------------------------------------------------------------------
pre_n, pre_s = f'N-sd-{a.name}-', f'S-sd-{a.name}-'
gr['nodes'] = {k: v for k, v in gr['nodes'].items() if not k.startswith(pre_n)}
gr['segments'] = {k: v for k, v in gr['segments'].items() if not k.startswith(pre_s)}
own = [k for k in nodes if not nodes[k]['line'] and any(k in K for _, _, K in tracks)]
for i, k in enumerate(own):
    n = nodes[k]; n['id'] = f"N-sd-{a.name}-{hashlib.md5(f'{a.name}N{i}'.encode()).hexdigest()[:4]}-{i:03d}"
    gr['nodes'][n['id']] = {'position': [round(float(v), 3) for v in n['p']], 'rotation': n['rot']}
rails = {}
for j, (ka, kb, ti) in enumerate(segs):
    sidn = f"S-sd-{a.name}-{hashlib.md5(f'{a.name}S{j}'.encode()).hexdigest()[:4]}-{j:03d}"
    gr['segments'][sidn] = {'a': nodes[ka]['id'], 'b': nodes[kb]['id']}
    C = curve(ka, kb, max(4, int(np.linalg.norm(nodes[kb]['p'] - nodes[ka]['p'])) + 1))
    rails.setdefault(ti, []).append(np.c_[C[:-1, 0], C[:-1, 2], C[:-1, 1], np.zeros(len(C) - 1)])
json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2)
rd = os.path.join(ROOT, 'lore', 'terrain-survey')
for f in os.listdir(rd):
    if f.startswith(f'rail-sd-{a.name}-') and f.endswith('.npy'): os.remove(os.path.join(rd, f))
for ti, parts in rails.items():
    np.save(os.path.join(rd, f'rail-sd-{a.name}-{ti:02d}.npy'), np.vstack(parts).astype(np.float32))
print(f'{mp}: wrote {len(own)} nodes, {len(segs)} segments (prefix {pre_s}); {len(rails)} rail-sd files'
      + (f'; track group {a.group}: add the prefix to src/Progression.cs' if a.group else ''))
