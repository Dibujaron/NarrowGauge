"""Lay a terminal track plan (lore/<site>/plan.json, from plan.py) into Data/Map.json as yard track.

The plan's tracks carry `verts`: (x, z, bearing) at every straight/curve end (curves split every 20 deg). A node goes
at each, so each game segment (a cubic Bezier between two nodes' positions and headings) is one straight or one short
arc. Tracks without verts (OSM polylines) get a node every 25 m.

- Switches: in the game a switch is any node with three segments (Track.SwitchGeometry). Where a track's end lies on
  another track, a node is put into that track there. Its two diverging segments' rails must cross (the frog) within
  the segments: checked here on the game's own curves, with standard gauge as the game measures it.
- Anchors: track ends at another line's node (the main line's end nodes, the branches' first nodes; the terrain
  session owns those) use that node's id, position and height. Its tool recreates them with the same ids.
- Heights (node y = top of rail + roadbed, the frame mainline_to_map uses): along the yard's main, the game ground
  (pre-carve copy) smoothed over --smooth m, plus --lift, eased from the anchor's height and grade at the main's
  start. Tracks within --near m of the main take the main's height across, so a yard is level crosswise. Other tracks
  follow their own smoothed ground, shifted linearly to meet the heights at both their ends.
- Profile (2026-12-12): a plan track may carry "profile": [[metres along it, node height], ...]; on the main it
  replaces the smoothed ground (and the anchor ease), for a spur that must climb evenly and run level (the smelter).
  On any other track it sets that track's heights (anchors keep their own).
- Ids: N-yd-<site>-<hash>-<n>, S-yd-<site>-<hash>-<n>, kept across re-runs where a node stays put (within 0.5 m) and a
  segment joins the same two nodes; new track numbers on past the highest (--renumber: all fresh, the old way). Hashed, so they load in random order: mainline_to_map explains
  why). Replaces only this site's yard track; keeps everything else in Map.json.
- Gauge: tracks of kind 'sg' go into narrowGauge.segments as "standard", kind '2ft' as "2ft" with ties 0.85 m apart (tieSpacingSegments). Ballast: yard, passing, engine and spur tracks
  get "full" in narrowGauge.ballastSegments (light ballast blotches between close tracks; Narrow Gauge README). A plan
  track's own "ballast" (e.g. "none": the smelter's slag line, laid on slag) overrides that.
- Rail for tools/roadbed.py: one lore/terrain-survey/rail-yd-<site>-<n>.npy per track (x, z, node-frame height, flag;
  1 m), with --write. roadbed.py carves every rail-*.npy. A site's rail_trim stops a track's file short of its far
  end (the Dyer mine line: its adit, so the cut isn't carried on past the portal).

usage: python tools/yard_to_map.py --site my [--write]     (without --write: checks and a report only)
"""
import argparse, hashlib, json, math, os, re, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITES = {
    'my': dict(plan='lore/myton/plan.json', main='Main line',
               skip=['Main line (from Wellington)'],
               anchors={'N-ml-1b3e-133550': ([-721.105, 1564.565, -1943.293], [1.138, 20.602, 0.0]),
                        'N-rv-6b59-000000': ([-2668.2, 1562.6, -323.0], None),
                        'N-vs-6b59-000000': ([1280.2, 1567.6, 2985.4], None),
                        'N-mh-6b59-000000': ([-2933.4, 1578.6, 2332.8], None)},
               bridges=[('Bridge S', 'Bridge N')]),
    'we': dict(plan='lore/wellington/plan.json', main='Main line (new end: onto the strip)',
               skip=['Main line, as located (n3t; to Soldier Creek and Myton)'], skip_kinds=['ore'],
               skip_re=r'smelter', free=['Rio Grande main line (to Price and Salt Lake; to Green River and Grand Junction)'], anchors={'N-ml-a537-000326': ([-57196.028, 1654.206, -72141.091], [-0.81, 352.728, 0.0])},
               bridges=[]),
    # Dyer (lore/dyer/plan.py): the terminal runs on from the Vernal Subdivision's end node (the terrain session's vu line)
    # smooth 400: on the default 120 the tail followed the side hill's bumps to 3.6%; 400 keeps the yard under 1%
    'dy': dict(plan='lore/dyer/plan.json', main='Dyer main (tail)', smooth=400.0,
               anchors={'N-vu-a5a3-076738': ([41971.217, 2981.33, 60115.366], [-1.596, 307.24, 0.0])},
               bridges=[]),
    # Dyer ore track tail (lore/dyer/plan.py -> tail.json; 2026-12-21, playthrough 2): runs on from the ore track's end
    # node (the plan's "switches" names it), a milestone (src/Progression.cs uw-sd-dyer-tail, S-yd-dt-*). Heights from
    # its profile (0.5% down to the bumper). Run --site dy --write and plan.py first. trestle: the whole site is one,
    # so no fill (up to 5 m) stands in the draw before the milestone is built (author, 2026-12-22, playthrough 4).
    'dt': dict(plan='lore/dyer/tail.json', main='Ore track tail (milestone)', anchors={}, bridges=[],
               trestle=True),
    # Dyer mine line (lore/dyer/mineline.py): 2 ft, standing alone from the adit into the mill's head house; its own
    # site so neither re-run renumbers the other. Heights from its profile.
    # rail_trim: the rail file stops this many metres short of the track's free end, so roadbed.py's flat bench (which
    # runs --cut-half past a track's end) stops at the adit and the cut's back slope stands over the portal's collar.
    'dm': dict(plan='lore/dyer/mineline.json', main='Dyer mine line, 2 ft', anchors={}, bridges=[],
               rail_trim={'Dyer mine line, 2 ft': 2.1}),   # the bench's flat ends at the portal house's back wall, 1.2 m past the track's end (mineline.py BULKHEAD; 2026-12-15)
    # The Mount Royal smelter (lore/wellington/smelter/plan.py): its own site, so a re-run of 'we' (which renumbers
    # every Wellington id) and of this one stay apart. The spur leaves the main line's node at km 1.976 (a switch there).
    # Heights from the plan's own profile (level spur and trestle), not the smoothed ground.
    'sm': dict(plan='lore/wellington/smelter/plan.json', main='Smelter lead and ore trestle',
               anchors={'N-ml-1f42-001976': ([-57497.911, 1670.888, -70521.26], [-0.536, 346.614, 0.0]),
                        # the Rio Grande siding's switches: through nodes of --site we's Rio Grande main
                        'N-yd-we-0131-0040': ([-58119.772, 1654.65, -72120.573], [-0.033, 133.214, 0.0]),
                        'N-yd-we-5575-0051': ([-57907.033, 1654.164, -72293.818], [0.249, 120.379, 0.0])},
               bridges=[]),
    # Nine Mile gravel pit (lore/ninemile/plan.py): the pit lead leaves the main at a through node (km 56.176), so that
    # node gets a third segment, as siding_to_map's switches do. Heights from the lead's profile (level on the pit bench).
    'nm': dict(plan='lore/ninemile/plan.json', main='Pit lead (loading track 1)',
               anchors={'N-ml-f589-056176': ([-28133.373, 1913.269, -44921.933], [0.105, 19.275, 0.0])},
               bridges=[]),
    # Nine Mile Yard (lore/ninemile-yard/plan.py, punchlist 25): two double-ended storage tracks off the main at km 65.93-66.23,
    # a milestone (src/Progression.cs uw-sd-ninemile-yard, S-yd-ny-*). The plan names its two switches on the main.
    'ny': dict(plan='lore/ninemile-yard/plan.json', main='Yard track 1', anchors={}, bridges=[]),
    # Soldier Creek coal mine (lore/coalmine/plan.py): the spur runs straight on from the main's through node at km
    # 29.079, where the main turns into the horseshoe. A milestone: src/Progression.cs makes S-yd-cm-* its track group.
    # Branch wyes (lore/wyes/plan.py, punchlist 48): each leg leaves a through node of the branch (a switch there), as the
    # pit lead does. Milestones with their branch's last stage (src/Progression.cs).
    'hw': dict(plan='lore/wyes/hw.json', main='Hanna wye: leg 1 and tail', anchors={}, bridges=[]),
    'vw': dict(plan='lore/wyes/vw.json', main='Vernal wye: leg 1 and tail', anchors={}, bridges=[]),   # main line, open from the start
    'mw': dict(plan='lore/wyes/mw.json', main='Mountain Home wye: leg 1 and tail', anchors={}, bridges=[]),
    # Moon Lake terminal (lore/moonlake/terminal.py, punchlist 67): the branch's turntable off the end of track, and a
    # runaround below the depot. With the Mountain Home - Moon Lake stage (src/Progression.cs BranchWyes).
    'ml': dict(plan='lore/moonlake/plan.json', main='Moon Lake turntable lead',
               anchors={'N-mu-dcc4-023927': ([-36533.506, 2476.353, 40762.9], [-1.577, 302.96, 0.0])}, bridges=[]),
    # The sawmill terminals (lore/sawmills/plan.py, punchlist 61/62): the mill's yard and tracks, and its engine track as
    # a site of its own (the engine-service milestone builds it, the first logging stage the mill).
    # dry_water: river objects this site's track is not bridged over. Hanna's mill pond (lake_to_map.py) came after the
    # yard; the yard track skirts its edge on the ground, as laid and played in 0.1.0 (a re-run made it a one-segment trestle)
    'ha': dict(plan='lore/sawmills/hanna/plan.json', main='Hanna mill: ladder (down)', anchors={}, bridges=[],
               dry_water=['lake-hanna-pond-925cc8d295']),
    # Minnie Maud helper base (lore/helpers/plan.py, punchlist 34): engine tracks and a wye off the main at km 45.38-45.78,
    # a milestone (src/Progression.cs uw-sd-minnie-maud-helper, S-yd-hm-*).
    'hm': dict(plan='lore/helpers/hm.json', main='Minnie Maud engine track: ladder', anchors={}, bridges=[]),
    'he': dict(plan='lore/sawmills/hanna/engine.json', main='Hanna engine track (coal conveyor, enginehouse)', anchors={}, bridges=[]),
    'mt': dict(plan='lore/sawmills/mountainhome/plan.json', main='Mountain Home mill: ladder (down)', anchors={}, bridges=[]),
    'me': dict(plan='lore/sawmills/mountainhome/engine.json', main='Mountain Home engine track (coal conveyor, enginehouse)', anchors={}, bridges=[]),
    'cm': dict(plan='lore/coalmine/plan.json', main='Mine spur (tipple track 1)',
               anchors={'N-ml-fd31-029079': ([-46771.808, 2056.727, -55969.883], [-1.296, 302.192, 0.0])},
               bridges=[]),
}
ap = argparse.ArgumentParser()
ap.add_argument('--site', required=True, choices=list(SITES))
ap.add_argument('--write', action='store_true', help='write Data/Map.json and the rail-yd npy files')
ap.add_argument('--renumber', action='store_true', help="fresh ids for the whole site (the old way); without it, ids already in the map are kept (stable ids: a save's cars stand on segment ids)")
ap.add_argument('--no-plane', action='store_true', help='leave switches on their own ground lines (to compare)')
ap.add_argument('--smooth', type=float, default=None, help="ground smoothing along a track (m, gaussian sigma; the site's own, else 120)")
ap.add_argument('--lift', type=float, default=0.6, help='node height above the ground line (m), as mainline_to_map')
ap.add_argument('--near', type=float, default=60.0, help='tracks this close to the main take its height across (m)')
ap.add_argument('--bridge-grade', type=float, default=0.02, help='ramp grade up to a bridge raised for clearance')
ap.add_argument('--ease', type=float, default=250.0, help='ease from the anchor height and grade over this (m)')
ap.add_argument('--wander', type=float, default=0.25, help="a segment's game curve further than this from the plan is a problem (m)")
ap.add_argument('--clear', type=float, default=3.0, help='track centres closer than this without a shared node foul (m)')
ap.add_argument('--switch-clear', type=float, default=25.0, help='no ordinary node this close to a switch along a track (m)')
ap.add_argument('--max-straight', type=float, default=50.0, help='longest straight segment (m): heights follow nodes')
a = ap.parse_args()
S = SITES[a.site]
if a.smooth is None: a.smooth = S.get('smooth', 120.0)
# anchors as they are in Map.json now (the other session's tool writes them); the table above is the fallback
_liveG = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')).get('graph', {})
_live = _liveG.get('nodes', {}); _liveS = _liveG.get('segments', {})
for _id in list(S['anchors']):
    if _id in _live:
        _p, _r = S['anchors'][_id]
        S['anchors'][_id] = (_live[_id]['position'], _live[_id]['rotation'] if _r is not None else None)
    else: print(f'warning: anchor {_id} is not in Map.json; using the planned position')
plan = json.load(open(os.path.join(ROOT, S['plan'])))
for _id in plan.get('switches', []):                       # a plan may name its anchors (lore/wyes): through nodes of a line
    if _id in _live and _id not in S['anchors']: S['anchors'][_id] = (_live[_id]['position'], _live[_id]['rotation'])
sys.path.insert(0, os.path.dirname(__file__)); import rrterrain as rt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
PRECARVE = tp.PRECARVE
TER = rt.Terrain(PRECARVE if os.path.isdir(PRECARVE) else os.path.join(ROOT, 'Terrain'))
from scipy.ndimage import gaussian_filter1d

# ---- tracks -> vertex lists ------------------------------------------------------------------------------------------
def brg(dx, dz): return math.degrees(math.atan2(dx, dz)) % 360
tracks = []
for t in plan['tracks']:
    if t['name'] in S.get('skip', []) or t['kind'] in S.get('skip_kinds', []): continue
    if S.get('skip_re') and re.search(S['skip_re'], t['name'], re.I): continue
    if t.get('verts'): V = [tuple(v) for v in t['verts']]
    else:                                                    # polyline: a node every 25 m, heading from neighbours
        P = np.array(t['points']); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        q = np.r_[np.arange(0, d[-1], 25.0), d[-1]]; q = q[np.r_[np.diff(q) > 5, True]]
        x, z = np.interp(q, d, P[:, 0]), np.interp(q, d, P[:, 1])
        xa, za = np.interp(np.clip(q - 5, 0, d[-1]), d, P[:, 0]), np.interp(np.clip(q - 5, 0, d[-1]), d, P[:, 1])
        xb, zb = np.interp(np.clip(q + 5, 0, d[-1]), d, P[:, 0]), np.interp(np.clip(q + 5, 0, d[-1]), d, P[:, 1])
        V = [(x[i], z[i], brg(xb[i] - xa[i], zb[i] - za[i])) for i in range(len(q))]
    W = [V[0]]                                               # drop zero-length steps; split long straights
    for v in V[1:]:
        L = math.dist(W[-1][:2], v[:2])
        if L < 0.05: continue
        n = max(1, math.ceil(L / a.max_straight - 1e-9)) if abs(((v[2] - W[-1][2] + 180) % 360) - 180) < 0.01 else 1
        for j in range(1, n):
            f = j / n; W.append((W[-1][0] + (v[0] - W[-1][0]) * (1 / (n - j + 1)), W[-1][1] + (v[1] - W[-1][1]) * (1 / (n - j + 1)), v[2]))
        W.append(v)
    tracks.append(dict(name=t['name'], kind=t['kind'], V=W, profile=t.get('profile'), ballast=t.get('ballast')))
names = [t['name'] for t in tracks]
assert S['main'] in names, S['main']

def project(V, x, z):
    """Nearest point on a vertex chain (straight chords): (distance, chord index, fraction)."""
    best = (1e9, 0, 0.0)
    for i in range(len(V) - 1):
        ax, az = V[i][:2]; bx, bz = V[i + 1][:2]; dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz
        f = min(1.0, max(0.0, ((x - ax) * dx + (z - az) * dz) / L2)) if L2 > 0 else 0.0
        d = math.hypot(ax + f * dx - x, az + f * dz - z)
        if d < best[0]: best = (d, i, f)
    return best

# ---- attachments: a track end on another track becomes a node of that track (a switch) --------------------------------
# Chords of an arc split every 20 deg miss the arc by up to R(1 - cos 10deg): 1.8 m at R 120. An end must lie on the
# track's true curve, so test against a fine polyline of it, then insert the node with the curve's own heading.
fine = {}
for t in plan['tracks']: fine[t['name']] = np.array(t['points'])
def on_track(t, x, z, tol=0.5):
    """The nearest point of t's true curve to (x, z), if within tol; else None."""
    P = fine[t['name']]; best = None
    for i in range(len(P) - 1):
        a_, b_ = P[i], P[i + 1]; d = b_ - a_; L2 = d @ d
        f = 0.0 if L2 == 0 else min(1.0, max(0.0, ((np.array([x, z]) - a_) @ d) / L2))
        q = a_ + f * d; e = np.hypot(*(q - [x, z]))
        if e < tol and (best is None or e < best[0]): best = (e, float(q[0]), float(q[1]))
    return None if best is None else best[1:]
inserted = 0
for t in tracks:
    for je in (0, -1):
        end = t['V'][je]
        if any(math.dist(end[:2], (p[0], p[2])) < 1.0 for p, _ in S['anchors'].values()): continue
        for u in tracks:
            if u is t: continue
            q = on_track(u, *end[:2])
            if q is None: continue
            t['V'][je] = end = (q[0], q[1], end[2])                                # snap the end onto u's curve
            if any(math.dist(end[:2], v[:2]) < 0.2 for v in u['V']): break          # already a node there
            d, i, f = project(u['V'], *end[:2])
            # heading of u at the point: interpolate between its chord's end headings (both on the curve)
            b0, b1 = u['V'][i][2], u['V'][i + 1][2]; db = ((b1 - b0 + 180) % 360) - 180
            u['V'].insert(i + 1, (end[0], end[1], (b0 + f * db) % 360)); inserted += 1
            break

# ---- nodes -------------------------------------------------------------------------------------------------------------
nodes = {}                                                   # key -> dict(x, z, yaw, id, anchor)
def key(x, z): return (round(x * 5), round(z * 5))           # 0.2 m grid
def node_at(x, z, yaw):
    for nid, (p, r) in S['anchors'].items():
        if math.hypot(p[0] - x, p[2] - z) < 1.0:
            k = ('A', nid)
            if k not in nodes: nodes[k] = dict(x=p[0], z=p[2], yaw=(r[1] if r else yaw), id=nid, anchor=(p, r))
            return k
    k = key(x, z)
    for dk in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        kk = (k[0] + dk[0], k[1] + dk[1])
        if kk in nodes: return kk
    nodes[k] = dict(x=x, z=z, yaw=yaw, id=None, anchor=None); return k
# Turntables: the game places one node per stop on the rim, stop i at bearing yaw + i * 360 / subdivisions, radius out
# from the centre (Track.Turntable.PoseForIndex), and re-poses them itself. All are listed, used by a track or not.
TT = plan.get('turntables', [])
for j, tt in enumerate(TT):
    tt['keys'] = []
    for i in range(tt['subdivisions']):
        b_ = (tt['yaw'] + i * 360.0 / tt['subdivisions']) % 360; r_ = math.radians(b_)
        x_, z_ = tt['x'] + tt['radius'] * math.sin(r_), tt['z'] + tt['radius'] * math.cos(r_)
        k_ = key(x_, z_); nodes[k_] = dict(x=x_, z=z_, yaw=b_, id=f'N-yd-{a.site}-tt{j}-{i:02d}', anchor=None, tt=j)
        tt['keys'].append(k_)
for t in tracks: t['K'] = [node_at(*v) for v in t['V']]
# Frogs: a switch's two diverging segments must reach 1.435 m apart (the game measures with standard gauge) within
# themselves, or the game finds no frog. Where one doesn't, drop the ordinary node (not a switch, end, anchor or
# turntable stop) that ends the shorter leg, and look again. Only where needed: every node dropped lets the game's
# curve wander from the plan (2026-12-10: dropping all nodes within 25 m of a switch bowed the yard ladders).
def degrees_():
    dg = {}
    for t in tracks:
        for ka, kb in zip(t['K'], t['K'][1:]):
            if ka != kb: dg[ka] = dg.get(ka, 0) + 1; dg[kb] = dg.get(kb, 0) + 1
    return dg
def bezier(A, B, ta, tb, n):                                 # Track.TrackSegment.ComputeBezierHandles, as mainline_to_map
    v = B - A; m = np.linalg.norm(v); u = v / m
    ta = ta if np.dot(ta, v) >= 0 else -ta; tb = tb if np.dot(tb, -v) >= 0 else -tb
    def ang_(p_, q_): return math.degrees(math.acos(np.clip(np.dot(p_, q_) / np.linalg.norm(p_) / np.linalg.norm(q_), -1, 1)))
    n1, n2 = ang_(ta, u), ang_(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
def flat(k):
    n = nodes[k]; y = math.radians(n['anchor'][1][1] if n['anchor'] and n['anchor'][1] else n['yaw'])
    return np.array([n['x'], 0.0, n['z']]), np.array([math.sin(y), 0.0, math.cos(y)])
def frog_fails(k, legs):
    """True if the two legs from switch k never get GAUGE_STD apart within their segments (flat game curves)."""
    A, F = flat(k); C = []
    for o in legs:
        B, Fo = flat(o); C.append(bezier(A, B, F, Fo, 200))
    # from the shorter leg's points to the longer leg: the frog must fall within the shorter one (2026-12-13: measured
    # from the first leg, a long one's far points passed a short leg that never got apart; the smelter plant track
    # switch failed in game, 0.95 m at its 18 m leg's end)
    C.sort(key=lambda c_: math.dist(c_[0][[0, 2]], c_[-1][[0, 2]]))
    sep = np.array([np.min(np.hypot(C[1][:, 0] - p_[0], C[1][:, 2] - p_[2])) for p_ in C[0]])
    hit = np.flatnonzero(sep >= 1.435)
    return not len(hit) or hit[0] >= len(sep) - 2
removed = 0
for _ in range(50):
    dg = degrees_(); nbr = {}
    for ti, t in enumerate(tracks):
        for ka, kb in zip(t['K'], t['K'][1:]):
            if ka != kb: nbr.setdefault(ka, []).append((kb, ti)); nbr.setdefault(kb, []).append((ka, ti))
    drop = []
    for k, lst in nbr.items():
        if len(lst) != 3: continue
        A, F = flat(k)
        for s_ in (1, -1):
            legs = [(o, ti) for o, ti in lst if np.sign(np.dot(flat(o)[0] - A, F)) == s_]
            if len(legs) != 2 or not frog_fails(k, [o for o, _ in legs]): continue
            legs.sort(key=lambda lt: math.dist(A[[0, 2]], flat(lt[0])[0][[0, 2]]))
            for o, ti in legs:                               # the shorter leg's far node, else the longer's
                t = tracks[ti]; j = t['K'].index(o)
                if dg.get(o, 0) == 2 and not nodes[o]['anchor'] and 'tt' not in nodes[o] and 0 < j < len(t['K']) - 1:
                    drop.append((ti, o)); break
    if not drop: break
    for ti, o in set(drop):
        t = tracks[ti]; j = t['K'].index(o); del t['K'][j]; del t['V'][j]; removed += 1
segs = []                                                    # (key a, key b, track index)
for ti, t in enumerate(tracks):
    for ka, kb in zip(t['K'], t['K'][1:]):
        if ka != kb: segs.append((ka, kb, ti))
deg = {}
for ka, kb, _ in segs: deg[ka] = deg.get(ka, 0) + 1; deg[kb] = deg.get(kb, 0) + 1
bad = [k for k, n in deg.items() if n > 3]

# ---- heights -----------------------------------------------------------------------------------------------------------
def ground(x, z):
    try: h = TER.height(x, z)
    except Exception: return np.nan
    return np.nan if h is None else h
# Water: the map's river objects (creeks_all's and any drawn by hand), densified to 2 m with their widths and levels.
# A track over one is a bridge (author, 2026-12-11: the Rio Grande at Wellington filled a creek) and clears the bed as
# a branch's creek crossing does (lore/terrain-survey/cost.py creek_clear: 1.5 m plus 0.75 m per tenfold drainage
# over 0.05 km2), ramped at --bridge-grade (author, 2026-12-11: Myton's Duchesne bridge sat 1.2 m over the river).
# Drainage: the largest surveyed creek within 25 widths (at least 150 m) of the crossing: the map's river objects carry
# none, and a hand-drawn river can lie a few hundred metres off the surveyed channel (Myton: 370 m).
BANK = 3.0
def _water():
    W = []
    for k_, o in json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')).get('objects', {}).items():
        if o.get('builtinId') != 'river' or k_ in S.get('dry_water', ()): continue
        pts = list(o['params']['points'].values())
        P_ = np.array([q_['position'] for q_ in pts]); w_ = np.array([q_.get('width', 4.0) for q_ in pts])
        if len(P_) < 2: continue
        d_ = np.r_[0, np.cumsum(np.hypot(*np.diff(P_[:, [0, 2]], axis=0).T))]; t_ = np.arange(0, d_[-1] + 1e-6, 2.0)
        W.append(np.c_[np.interp(t_, d_, P_[:, 0]), np.interp(t_, d_, P_[:, 2]), np.interp(t_, d_, P_[:, 1]), np.interp(t_, d_, w_)])
    return np.vstack(W) if W else np.zeros((0, 4))
WATER = _water()
from scipy.spatial import cKDTree
WTREE = cKDTree(WATER[:, :2]) if len(WATER) else None
import glob as _glob
_CK = [np.load(f) for f in _glob.glob(os.path.join(ROOT, 'lore', 'terrain-survey', 'creeks*', '*.npy'))]
_CKP = np.vstack([c_[:, [0, 2, 4]] for c_ in _CK]) if _CK else np.zeros((0, 3)); _CKT = cKDTree(_CKP[:, :2]) if len(_CKP) else None
def in_water(xs, zs, want_w=False):
    """For points: (over the water or its banks?, water level there[, its width])."""
    xs, zs = np.atleast_1d(xs), np.atleast_1d(zs); wid = np.zeros(len(xs))
    if WTREE is None: return (np.zeros(len(xs), bool), np.full(len(xs), np.nan)) + ((wid,) if want_w else ())
    hit = np.zeros(len(xs), bool); lev = np.full(len(xs), np.nan)
    for j, nb in enumerate(WTREE.query_ball_point(np.c_[xs, zs], r=40.0)):
        if not nb: continue
        nb = np.array(nb); dd = np.hypot(WATER[nb, 0] - xs[j], WATER[nb, 1] - zs[j]); m_ = dd < WATER[nb, 3] / 2 + BANK
        if m_.any(): hit[j] = True; lev[j] = WATER[nb[m_], 2].min(); wid[j] = WATER[nb[m_], 3].max()
    return (hit, lev, wid) if want_w else (hit, lev)
def drainage(x, z, r=150.0):
    if _CKT is None: return 0.05
    nb = _CKT.query_ball_point([x, z], r=r)
    return max(0.05, float(_CKP[nb, 2].max())) if nb else 0.05
def ground_line(V, step=5.0, spans=()):
    P = np.array([v[:2] for v in V]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    q = np.r_[np.arange(0, d[-1], step), d[-1]]
    xs, zs = np.interp(q, d, P[:, 0]), np.interp(q, d, P[:, 1])
    g = np.array([ground(x, z) for x, z in zip(xs, zs)])
    if np.isnan(g).all(): return d, q, None
    ok = ~np.isnan(g); g = np.interp(q, q[ok], g[ok])
    E = gaussian_filter1d(g, a.smooth / step, mode='nearest') + a.lift
    wet, lev, wid = in_water(xs, zs, True)
    for x0, z0, x1, z1 in spans:                             # bridges named in the plan (Bridge S - Bridge N)
        u = np.array([x1 - x0, z1 - z0]); L2 = u @ u; f = ((xs - x0) * u[0] + (zs - z0) * u[1]) / L2
        wet |= (f >= 0) & (f <= 1) & (np.abs((xs - x0) * u[1] - (zs - z0) * u[0]) / math.sqrt(L2) < 1.0)
    idx = np.flatnonzero(wet)
    for run in (np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1) if len(idx) else []):
        bed = float(np.nanmin(np.r_[g[run], lev[run]])); xm, zm = xs[run].mean(), zs[run].mean()
        A = drainage(xm, zm, max(150.0, 25 * float(wid[run].max()))); cl = 1.5 + 0.75 * math.log10(A / 0.05); need = bed + cl + a.lift
        dist = np.where(q < q[run[0]], q[run[0]] - q, np.where(q > q[run[-1]], q - q[run[-1]], 0.0))
        lift = np.maximum(0.0, need - a.bridge_grade * dist - E)
        lift = np.maximum(gaussian_filter1d(lift, 20.0 / step, mode='nearest'), np.where(dist == 0, lift, 0.0))
        if lift.max() > 0.05: print(f"  bridge at ({xm:.0f}, {zm:.0f}): bed {bed:.1f} m, drainage {A:,.0f} km2, clearance {cl:.1f} m; raised {lift.max():.1f} m")
        E = E + lift
    return d, q, E
main = tracks[names.index(S['main'])]
_pf = {f['name']: (f['x'], f['z']) for f in plan['features']}
PLAN_SPANS = [(*_pf[s0], *_pf[s1]) for s0, s1 in S['bridges']]
dM, qM, EM = ground_line(main['V'], spans=PLAN_SPANS)
k0 = main['K'][0]; an = nodes[k0]['anchor']
if main.get('profile'):                                      # the plan's own heights: [[metres along the main, node y], ...]
    _ps, _py = np.array(main['profile'], dtype=float).T
    EM = np.interp(qM, _ps, _py); an = None
    if nodes[k0]['anchor'] and abs(EM[0] - nodes[k0]['anchor'][0][1]) > 0.01:
        sys.exit(f"profile starts at {EM[0]:.3f} m, the anchor is at {nodes[k0]['anchor'][0][1]:.3f} m")
if an:                                                       # ease from the anchor's height and grade
    y0 = an[0][1]; gr0 = -math.tan(math.radians(an[1][0])) if an[1] else 0.0
    yaw_anchor = an[1][1] if an[1] else None
    if yaw_anchor is not None and abs(((main['V'][0][2] - yaw_anchor + 180) % 360) - 180) > 90: gr0 = -gr0
    w = np.clip(1 - qM / a.ease, 0, 1) ** 2
    EM = w * (y0 + gr0 * qM) + (1 - w) * EM
H = {}
for k, s in zip(main['K'], dM): H[k] = float(np.interp(s, qM, EM))
def main_height(x, z):
    d, i, f = project(main['V'], x, z)
    if d > a.near: return None
    if (i == 0 and f == 0.0) or (i == len(main['V']) - 2 and f == 1.0): return None
    return float(np.interp(dM[i] + f * (dM[i + 1] - dM[i]), qM, EM))
for k, n in nodes.items():
    if n['anchor']: H[k] = n['anchor'][0][1]
for t in tracks:                                             # yard tracks beside the main: level across
    if t is main: continue
    hs = [main_height(*v[:2]) for v in t['V']]
    if all(h is not None for h in hs):
        for k, h in zip(t['K'], hs): H.setdefault(k, h)
        t['done'] = True
for t in tracks:                                             # other tracks with a profile of their own (the smelter's
    if t is main or not t.get('profile'): continue           # Rio Grande siding: on the main's grade at both frogs)
    d, q, E = ground_line(t['V']); _ps, _py = np.array(t['profile'], dtype=float).T
    for k, s_ in zip(t['K'], d): H.setdefault(k, float(np.interp(s_, _ps, _py)))
    t['done'] = True
for t in tracks:                                             # lines of their own (the Rio Grande): their own ground
    if t['name'] in S.get('free', []):
        d, q, E = ground_line(t['V'])
        for k, s_ in zip(t['K'], d): H.setdefault(k, float(np.interp(s_, q, E)))
        t['done'] = True
def rim_level():                                             # a turntable's rim is level: one known stop sets them all
    for tt in TT:
        known = [H[k] for k in tt['keys'] if k in H]
        if known:
            for k in tt['keys']: H[k] = known[0]
for _ in range(10):                                          # the rest: own ground, fitted to known ends
    rim_level()
    for t in tracks:
        if t.get('done') or t is main: continue
        ka, kb = t['K'][0], t['K'][-1]
        if ka not in H and kb not in H: continue
        d, q, E = ground_line(t['V'])
        if E is None: E = np.full(len(q), H.get(ka, H.get(kb)))
        ca = H[ka] - E[0] if ka in H else None; cb = H[kb] - E[-1] if kb in H else None
        if ca is None: ca = cb
        if cb is None: cb = ca
        E = E + ca + (cb - ca) * q / max(q[-1], 1e-6)
        for k, s in zip(t['K'], d): H.setdefault(k, float(np.interp(s, q, E)))
        t['done'] = True
missing = [t['name'] for t in tracks if not all(k in H for k in t['K'])]
rim_level()
used = {k for t in tracks for k in t['K']} | {k for tt in TT for k in tt['keys']}
nodes = {k: n for k, n in nodes.items() if k in used}      # drop nodes cleared from switches
for t in tracks:                                             # no reference at all (turntable stalls): nearest known height
    for k in t['K']:
        if k not in H:
            kn = min(H, key=lambda h: math.hypot(nodes[h]['x'] - nodes[k]['x'], nodes[h]['z'] - nodes[k]['z']) if h in nodes else 1e18)
            H[k] = H[kn]
# Switches on a plane (2026-12-11): the game finds the frog in 3D, rails within 2 cm (Track.SwitchGeometry.Intersects,
# LineSegment.Intersects tolerance 0.02). Legs on their own ground lines left a switch on different grades (one -2.5%,
# the other -0.1% at Wellington) and passed over each other: 14 switches failed in game. The rails stand at their
# track centre's height (level across), so at the frog two centres 1.435 m apart must be level with each other: no
# cross-slope. Each cluster of switches (joined through shared neighbours: a ladder is one) and all their neighbours
# go on one plane graded along the switches' heading and level across it, fitted to their heights; through an anchor
# (a main-line end) if the cluster has one, on its grade. Node pitches
# there come from the plane along each node's own yaw (see pitch below).
PLANE = {}                                                   # node key -> (a, b, c): y = a + b x + c z
_nb = {}
for ka, kb, _ in segs: _nb.setdefault(ka, set()).add(kb); _nb.setdefault(kb, set()).add(ka)
_sw = [k for k, n in deg.items() if n == 3]
_par = {k: k for k in _sw}
def _find(k):
    while _par[k] != k: _par[k] = _par[_par[k]]; k = _par[k]
    return k
_owner = {}
for k in _sw:
    for o in _nb[k] | {k}:
        if o in _owner: _par[_find(k)] = _find(_owner[o])
        else: _owner[o] = k
_cl = {}; _moved = []
for k in _sw: _cl.setdefault(_find(k), set()).update(_nb[k] | {k})
def _pos(k): return (nodes[k]['x'], nodes[k]['z'])
for zone in ([] if a.no_plane else _cl.values()):
    # and nodes a short segment (under 10 m) away: left on their own line, a 0.6 m piece to a dock track
    # climbed 17% (2026-12-11)
    for _ in range(5):
        zone |= {o for k in list(zone) for o in _nb.get(k, ()) if math.dist(_pos(k), _pos(o)) < 10.0}
    zone = [k for k in zone if 'tt' not in nodes[k]]
    anc = [k for k in zone if nodes[k]['anchor']]
    X_ = np.array([[1.0, nodes[k]['x'], nodes[k]['z']] for k in zone]); Y_ = np.array([H[k] for k in zone])
    if anc:                                                  # through the anchor, on its grade along its yaw, level across
        n_ = nodes[anc[0]]; p_, y_ = map(math.radians, n_['anchor'][1][:2]) if n_['anchor'][1] else (0.0, 0.0)
        g_ = -math.tan(p_); b_, c_ = g_ * math.sin(y_), g_ * math.cos(y_)
        coef = np.array([H[anc[0]] - b_ * n_['x'] - c_ * n_['z'], b_, c_])
    else:                                                    # its grade along the switches' heading, level across
        _y2 = np.radians([2 * nodes[k]['yaw'] for k in zone if k in _par])
        _h = 0.5 * math.atan2(np.sin(_y2).sum(), np.cos(_y2).sum()); ux, uz = math.sin(_h), math.cos(_h)
        _a, _g = np.linalg.lstsq(np.c_[np.ones(len(zone)), X_[:, 1] * ux + X_[:, 2] * uz], Y_, rcond=None)[0]
        coef = np.array([_a, _g * ux, _g * uz])
    for k in zone:
        if not nodes[k]['anchor']:
            y_new = float(coef[0] + coef[1] * nodes[k]['x'] + coef[2] * nodes[k]['z']); _moved.append(abs(y_new - H[k])); H[k] = y_new
        PLANE[k] = coef
# Switches on a line's through node (lore/wyes, the sawmills, Moon Lake: an anchor with line segments on both sides).
# The plane above runs through the anchor on its pitch, but the main's leg is the line's own 50 m segment, a Bezier
# between the anchor and the next line node on their pitches: where the line is on a vertical curve it leaves the
# plane, and at the frog (~14 m out) the two legs' rails stood 3-18 cm apart in height: 7 switches failed in game
# (2026-12-17: the Hanna, Vernal and Mountain Home wyes, the Mountain Home mill's ladders). So the branch's nodes within
# MAIN_FOLLOW m of such a switch take the main curve's height at their plan position (level across, as rails stand)
# and its grade along their own yaw.
MAIN_FOLLOW = 30.0
def _bz(A, B, fa, fb, n=120):
    v = B - A; mm = np.linalg.norm(v); u = v / mm
    ta = fa if np.dot(fa, v) >= 0 else -fa; tb = fb if np.dot(fb, -v) >= 0 else -fb
    def _ang(p_, q_): return math.degrees(math.acos(np.clip(np.dot(p_, q_) / np.linalg.norm(p_) / np.linalg.norm(q_), -1, 1)))
    n1, n2 = _ang(ta, u), _ang(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1); c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * mm * (f + skew); p2 = B + tb * mm * (f - skew); t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
def _fw(r): p, y = math.radians(r[0]), math.radians(r[1]); return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
FOLLOW = {}                                                  # node key -> grade along its yaw from the main curve
for k, n in nodes.items():
    if not n['anchor'] or n['id'] not in _live or n['id'].startswith('N-yd-'): continue
    mains = [v for sid, v in _liveS.items() if n['id'] in (v['a'], v['b']) and not sid.startswith(f'S-yd-{a.site}-')]
    if len(mains) < 2: continue                              # an end of line (a lead runs on from it), not a through node
    C = []
    for v in mains:
        o_ = v['b'] if v['a'] == n['id'] else v['a']
        if o_ not in _live: continue
        C.append(_bz(np.array(_live[n['id']]['position'], float), np.array(_live[o_]['position'], float), _fw(_live[n['id']]['rotation']), _fw(_live[o_]['rotation'])))
    C = np.vstack(C)
    seen, front = {k: 0.0}, [k]                              # the branch's nodes out to MAIN_FOLLOW along its track
    while front:
        q = front.pop()
        for o_ in _nb.get(q, ()):
            dq = seen[q] + math.dist(_pos(q), _pos(o_))
            if dq <= MAIN_FOLLOW and (o_ not in seen or dq < seen[o_]) and not nodes[o_]['anchor'] and 'tt' not in nodes[o_] and deg.get(o_, 0) < 3:
                seen[o_] = dq; front.append(o_)        # not past the site's own switches: they keep their planes
    for o_ in seen:
        if o_ == k: continue
        d2 = (C[:, 0] - nodes[o_]['x']) ** 2 + (C[:, 2] - nodes[o_]['z']) ** 2; i_ = int(np.argmin(d2))
        _moved.append(abs(float(C[i_, 1]) - H[o_])); H[o_] = float(C[i_, 1])
        j0, j1 = max(i_ - 1, 0), min(i_ + 1, len(C) - 1); dd = C[j1] - C[j0]
        if j1 // 120 != j0 // 120: dd = C[min(i_ + 1, len(C) - 1)] - C[i_] if (i_ + 1) // 120 == i_ // 120 else C[i_] - C[i_ - 1]
        gr = dd[1] / max(np.hypot(dd[0], dd[2]), 1e-6); yr = math.radians(nodes[o_]['yaw'])
        FOLLOW[o_] = gr * (math.sin(yr) * dd[0] + math.cos(yr) * dd[2]) / max(np.hypot(dd[0], dd[2]), 1e-6)
        PLANE.pop(o_, None)
if FOLLOW: print(f'{len(FOLLOW)} nodes near switches on line nodes follow the main curve')
print(f'{len(_cl)} switch clusters on planes ({len(PLANE)} nodes): heights moved {max(_moved + [0.0]):.2f} m at most, median {np.median(_moved + [0.0]):.2f} m')

# ---- ids, rotations ----------------------------------------------------------------------------------------------------
# Stable ids (punchlist item 19, lore/stable-ids.md, 2026-12-14): a save keeps its cars by segment id, so a re-run keeps
# the ids already in the map. A node within KEEP_ID m of one of this site's nodes there takes its id (nearest pairs
# first, each old id once); a segment between the same two node ids takes that segment's id. Anything new or moved gets
# a fresh id numbered past the highest in the map, so it can't collide with a kept one. --renumber: the old way.
KEEP_ID = 0.5
_M0 = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['graph']
_old_n = {} if a.renumber else {k: v['position'] for k, v in _M0['nodes'].items() if k.startswith(f'N-yd-{a.site}-') and '-tt' not in k}
_old_s = {} if a.renumber else {frozenset((v['a'], v['b'])): k for k, v in _M0['segments'].items() if k.startswith(f'S-yd-{a.site}-')}
_suffix = lambda k: int(k.rsplit('-', 1)[1]) if k.rsplit('-', 1)[1].isdigit() else -1
_next_n = max([_suffix(k) for k in _old_n] + [-1]) + 1
_next_s = max([_suffix(k) for k in _old_s.values()] + [-1]) + 1
if _old_n:
    from scipy.spatial import cKDTree as _KDT
    _ok = list(_old_n); _ot = _KDT(np.array([[_old_n[k][0], _old_n[k][2]] for k in _ok]))
    _pairs = []
    for k, n in nodes.items():
        if n['id'] or n['anchor']: continue
        for d_, j_ in zip(*_ot.query([n['x'], n['z']], k=3, distance_upper_bound=KEEP_ID)):
            if np.isfinite(d_): _pairs.append((d_, k, _ok[j_]))
    _used = set()
    for d_, k, oid in sorted(_pairs):
        if nodes[k]['id'] or oid in _used: continue
        nodes[k]['id'] = oid; _used.add(oid)
_kept_n = sum(1 for n in nodes.values() if n['id'] in _old_n)
for i, (k, n) in enumerate(sorted(nodes.items(), key=lambda kv: (kv[1]['x'], kv[1]['z']))):
    if not n['id']:
        i_ = i if a.renumber else _next_n; _next_n += 0 if a.renumber else 1
        n['id'] = f"N-yd-{a.site}-{hashlib.md5(f'{a.site}N{i_}'.encode()).hexdigest()[:4]}-{i_:04d}"
print(f'ids: {_kept_n} of {sum(1 for n in nodes.values() if not n["anchor"] and "tt" not in n)} nodes keep their id in the map' + (' (--renumber)' if a.renumber else ''))
pitch = {}
for t in tracks:                                             # pitch from the track's own height line, in its yaw direction
    K = t['K']; d = np.r_[0, np.cumsum([math.dist(t['V'][j][:2], t['V'][j + 1][:2]) for j in range(len(K) - 1)])]
    for j, k in enumerate(K):
        if k in pitch or nodes[k]['anchor'] or 'tt' in nodes[k]: continue
        if k in FOLLOW: pitch[k] = -math.degrees(math.atan(FOLLOW[k])); continue
        if k in PLANE:                                       # on a switch plane: its slope along the node's yaw
            yr = math.radians(nodes[k]['yaw'])
            pitch[k] = -math.degrees(math.atan(PLANE[k][1] * math.sin(yr) + PLANE[k][2] * math.cos(yr))); continue
        ja, jb = max(0, j - 1), min(len(K) - 1, j + 1)
        g = (H[K[jb]] - H[K[ja]]) / max(d[jb] - d[ja], 1e-6)
        if abs(((t['V'][j][2] - nodes[k]['yaw'] + 180) % 360) - 180) > 90: g = -g
        pitch[k] = -math.degrees(math.atan(g))

def fwd(k):
    n = nodes[k]
    if n['anchor'] and n['anchor'][1]: p, y = map(math.radians, n['anchor'][1][:2])
    else: p, y = math.radians(pitch.get(k, 0.0)), math.radians(n['yaw'])
    return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
def P3(k): return np.array([nodes[k]['x'], H[k], nodes[k]['z']])
def ang(u, v): return math.degrees(math.acos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def game_curve(ka, kb, n=60):                                # Track.TrackSegment.ComputeBezierHandles, as mainline_to_map
    A, B = P3(ka), P3(kb); v = B - A; m = np.linalg.norm(v); u = v / m
    ta = fwd(ka) if np.dot(fwd(ka), v) >= 0 else -fwd(ka)
    tb = fwd(kb) if np.dot(fwd(kb), -v) >= 0 else -fwd(kb)
    n1, n2 = ang(ta, u), ang(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B

# ---- checks ------------------------------------------------------------------------------------------------------------
GAUGE_STD = 1.435
problems = []
def who(k): return ', '.join(sorted({tracks[ti]['name'][:28] for ka, kb, ti in segs if k in (ka, kb)}))
for k, nseg in deg.items():
    if nseg != 3: continue
    S3 = [(kb if ka == k else ka) for ka, kb, _ in segs if k in (ka, kb)]
    F = fwd(k); side = [np.sign(np.dot(P3(o) - P3(k), F)) for o in S3]
    for s_ in (1, -1):
        legs = [o for o, sd in zip(S3, side) if sd == s_]
        if len(legs) != 2: continue
        C = [game_curve(k, o, 200) for o in legs]
        if np.linalg.norm(C[0][0] - P3(k)) > 1e-3: C[0] = C[0][::-1]
        if np.linalg.norm(C[1][0] - P3(k)) > 1e-3: C[1] = C[1][::-1]
        sep = np.array([np.min(np.hypot(C[1][:, 0] - p[0], C[1][:, 2] - p[2])) for p in C[0]])
        hit = np.flatnonzero(sep >= GAUGE_STD)
        if not len(hit) or hit[0] >= len(sep) - 2:
            problems.append(f"switch {nodes[k]['id']}: legs never {GAUGE_STD} m apart within their segments "
                            f"(max {sep.max():.2f} m; legs {math.dist(P3(k)[[0,2]], P3(legs[0])[[0,2]]):.0f} / "
                            f"{math.dist(P3(k)[[0,2]], P3(legs[1])[[0,2]]):.0f} m) [{who(k)}]")
        else:                                                # the game's frog test is 3D: rails within 2 cm there
            p = C[0][hit[0]]; j = int(np.argmin(np.hypot(C[1][:, 0] - p[0], C[1][:, 2] - p[2])))
            dy = abs(p[1] - C[1][j, 1])
            if dy > 0.035:                                   # in game: 3 cm passed, 4 cm failed (2026-12-11)
                problems.append(f"switch {nodes[k]['id']}: legs {dy * 100:.0f} cm apart in height at the frog (the game allows ~3) [{who(k)}]")
    if sorted(side).count(1) not in (1, 2): problems.append(f"switch {nodes[k]['id']}: all three segments on one side")
for k in bad: problems.append(f"node {nodes[k]['id']} at ({nodes[k]['x']:.1f}, {nodes[k]['z']:.1f}) has {deg[k]} segments [{who(k)}]")
# fouling: track centres closer than --clear m where the two segments share no node (a crossing or a tight squeeze)
from scipy.spatial import cKDTree
pts, owner = [], []
for j, (ka, kb, ti) in enumerate(segs):
    C = game_curve(ka, kb, max(4, int(math.dist(P3(ka)[[0, 2]], P3(kb)[[0, 2]]))))
    pts.append(C[:, [0, 2]]); owner += [j] * len(C)
pts = np.vstack(pts); owner = np.array(owner); near_pairs = set()
nb = {}                                                      # segments within two steps of each other through nodes
for j, (ka, kb, _) in enumerate(segs):
    for k in (ka, kb): nb.setdefault(k, set()).add(j)
adj1 = {j: set().union(*(nb[k] for k in (segs[j][0], segs[j][1]))) for j in range(len(segs))}
adj = {}
for j in range(len(segs)):                                   # within 4 segments: a turnout's legs stay close for ~40 m
    seen = {j}; front = {j}
    for _ in range(4): front = set().union(*(adj1[x] for x in front)) - seen; seen |= front
    adj[j] = seen
def by_table(p_): return any(math.hypot(p_[0] - tt['x'], p_[1] - tt['z']) < tt['radius'] + 10 for tt in TT)
for i, j in cKDTree(pts).query_pairs(a.clear):
    si, sj = owner[i], owner[j]
    if by_table(pts[i]): continue                            # roundhouse stalls converge on the table
    if sj in adj[si]: continue
    near_pairs.add((min(si, sj), max(si, sj)))
# crossings: two tracks whose game curves actually cross (polylines intersect) anywhere but at a node they share,
# however close they are in the graph (2026-12-10: the ready track crossed the shop lead 30 m from their switch;
# a nearness test can't tell that from a turnout's two legs, which run within a metre of each other for ~15 m)
curves = {}
def curve2d(j):
    if j not in curves:
        ka, kb, _ = segs[j]; curves[j] = game_curve(ka, kb, max(4, int(math.dist(P3(ka)[[0, 2]], P3(kb)[[0, 2]]))))[:, [0, 2]]
    return curves[j]
def crosses(si, sj):
    A_, B_ = curve2d(si), curve2d(sj); shared = [np.array([nodes[k]['x'], nodes[k]['z']]) for k in set(segs[si][:2]) & set(segs[sj][:2])]
    p, r = A_[:-1][:, None], (A_[1:] - A_[:-1])[:, None]; q, u = B_[:-1][None], (B_[1:] - B_[:-1])[None]
    den = r[..., 0] * u[..., 1] - r[..., 1] * u[..., 0]
    with np.errstate(divide='ignore', invalid='ignore'):
        t_ = ((q - p)[..., 0] * u[..., 1] - (q - p)[..., 1] * u[..., 0]) / den
        w_ = ((q - p)[..., 0] * r[..., 1] - (q - p)[..., 1] * r[..., 0]) / den
    hit = (np.abs(den) > 1e-12) & (t_ >= 0) & (t_ <= 1) & (w_ >= 0) & (w_ <= 1)
    for i_, j_ in zip(*np.nonzero(hit)):
        x_ = p[i_, 0] + t_[i_, j_] * r[i_, 0]
        if all(np.hypot(*(x_ - s_)) > 0.5 for s_ in shared): return x_
    return None
cand = set()
for i, j in cKDTree(pts).query_pairs(1.5):
    si, sj = owner[i], owner[j]
    if si != sj and not by_table(pts[i]): cand.add((min(si, sj), max(si, sj)))
for si, sj in sorted(cand):
    x_ = crosses(si, sj)
    if x_ is not None:
        problems.append(f"crossing without a switch: {tracks[segs[si][2]]['name'][:30]} and {tracks[segs[sj][2]]['name'][:30]} at ({x_[0]:.0f}, {x_[1]:.0f})")
for si, sj in sorted(near_pairs)[:20]:
    problems.append(f"fouls: {tracks[segs[si][2]]['name'][:30]} and {tracks[segs[sj][2]]['name'][:30]} closer than {a.clear} m "
                    f"near ({nodes[segs[si][0]]['x']:.0f}, {nodes[segs[si][0]]['z']:.0f})")
# wander: how far each segment's game curve strays from the planned centreline (the plan's fine polyline, 0.5 m)
wander, warnings_ = [], []   # wander is a warning: where a track joins another at an angle (a wye leg landing at its
                             # frog angle) the game rounds the junction off, which is the better shape
for ka, kb, ti in segs:
    P = fine[tracks[ti]['name']]; A, F = flat(ka); B, Fb = flat(kb); C = bezier(A, B, F, Fb, 80)[:, [0, 2]]
    lo_, hi_ = C.min(0) - 20, C.max(0) + 20                  # the plan's chords near this segment, true distance to them
    m_ = np.all((P[:-1] >= lo_) & (P[:-1] <= hi_), 1) | np.all((P[1:] >= lo_) & (P[1:] <= hi_), 1)
    if not m_.any(): m_[:] = True                             # long chords (OSM): test them all
    P0, P1 = P[:-1][m_], P[1:][m_]; dv = P1 - P0; L2 = np.maximum((dv * dv).sum(1), 1e-12)
    f_ = np.clip(((C[:, None, :] - P0[None]) * dv[None]).sum(2) / L2[None], 0, 1)
    dd = np.hypot(*(P0[None] + f_[..., None] * dv[None] - C[:, None, :]).transpose(2, 0, 1)).min(1)
    wander.append((float(dd.max()), tracks[ti]['name'], nodes[ka]['id'], nodes[kb]['id']))
for w_, nm, ia, ib in sorted(wander, reverse=True):
    if w_ < a.wander: break
    warnings_.append(f'wanders {w_:.2f} m off the plan: {nm[:30]}, {ia} - {ib}')
grades, radii, short = [], [], []
for ka, kb, ti in segs:
    C = game_curve(ka, kb, 80); L = np.sum(np.linalg.norm(np.diff(C, axis=0), axis=1))
    grades.append((abs(H[kb] - H[ka]) / max(L, 1e-6), tracks[ti]['name'], nodes[ka]['id']))
    if L < 5: short.append((L, tracks[ti]['name'], nodes[ka]['id']))
    xz = C[:, [0, 2]]; d1 = np.gradient(xz, axis=0); d2 = np.gradient(d1, axis=0)
    k_ = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.hypot(*d1.T) ** 3, 1e-12)
    radii.append((1 / max(k_[2:-2].max(), 1e-9), tracks[ti]['name'], nodes[ka]['id']))

for tt in TT:
    deg_tt = [deg.get(k, 0) for k in tt['keys']]
    print(f"turntable {tt.get('name', '')}: {tt['subdivisions']} stops, tracks at " + ', '.join(str(i) for i, d_ in enumerate(deg_tt) if d_)
          + f"; rim at {H[tt['keys'][0]]:.2f} m")
print(f"{a.site}: {len(tracks)} tracks, {len(nodes)} nodes ({sum(1 for n in nodes.values() if n['anchor'])} anchors), "
      f"{len(segs)} segments, {sum(1 for n in deg.values() if n == 3)} switches, {inserted} switch nodes put into tracks, {removed} nodes cleared from switches")
gs = sorted(grades, reverse=True)[:5]; rs = sorted(radii)[:5]
print('steepest segments: ' + '; '.join(f'{g*100:.2f}% {n[:30]}' for g, n, _ in gs))
print('sharpest game curves: ' + '; '.join(f'R {r:.0f} {n[:30]}' for r, n, _ in rs))
if short: print(f'{len(short)} segments under 5 m: ' + '; '.join(f'{L:.1f} m {n[:30]}' for L, n, _ in sorted(short)[:6]))
if missing: print('no height reference (nearest node height used): ' + ', '.join(missing))
if warnings_: print(f'{len(warnings_)} warnings' + ''.join('\n  ' + w_ for w_ in warnings_[:20]))
print(f'{len(problems)} problems' + ''.join('\n  ' + p for p in problems[:40]))
ends = [(t['name'], t['V'][0][:2], t['V'][-1][:2]) for t in tracks if deg.get(t['K'][0], 0) == 1 or deg.get(t['K'][-1], 0) == 1]
print(f'{len(ends)} tracks with a free end (stubs, bumpers, unjoined)')

_nb = 0
for ka, kb, ti in segs:                                      # segments over water (bridges), for the report
    _t = np.linspace(0, 1, max(3, int(math.dist(P3(ka)[[0, 2]], P3(kb)[[0, 2]]) / 2) + 1))
    _nb += bool(in_water(nodes[ka]['x'] + _t * (nodes[kb]['x'] - nodes[ka]['x']), nodes[ka]['z'] + _t * (nodes[kb]['z'] - nodes[ka]['z']))[0].any())
print(f'  {_nb} segments over water (bridges)')
if not a.write: sys.exit(0)
if problems: sys.exit('not written: fix the problems first')
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); gr = M['graph']
pre_n, pre_s = f'N-yd-{a.site}-', f'S-yd-{a.site}-'
gr['nodes'] = {k: v for k, v in gr['nodes'].items() if not k.startswith(pre_n)}
gr['segments'] = {k: v for k, v in gr['segments'].items() if not k.startswith(pre_s)}
for k, n in nodes.items():
    if n['anchor']: continue
    gr['nodes'][n['id']] = {'position': [round(n['x'], 3), round(H[k], 3), round(n['z'], 3)],
                            'rotation': [round(pitch.get(k, 0.0), 3), round(n['yaw'] % 360, 3), 0.0]}
gr.setdefault('turntables', {})
gr['turntables'] = {k: v for k, v in gr['turntables'].items() if not k.startswith(f'TT-yd-{a.site}-')}
for j, tt in enumerate(TT):
    y_ = H[tt['keys'][0]]
    gr['turntables'][f'TT-yd-{a.site}-{j}'] = {'position': [round(tt['x'], 3), round(y_, 3), round(tt['z'], 3)],
        'rotation': [0.0, round(tt['yaw'] % 360, 3), 0.0], 'radius': tt['radius'], 'subdivisions': tt['subdivisions'],
        'nodeIds': [nodes[k]['id'] for k in tt['keys']], 'defaultStopIndex': tt.get('default', 0), 'bridgeGroupId': ''}
TIE_2FT = 0.85                                           # 2 ft plant lines: ties a scrappy line's distance apart (author, 2026-12-13: "less dense ties on the 2ft")
NG = M.setdefault('narrowGauge', {}); NGs = NG.setdefault('segments', {}); NGb = NG.setdefault('ballastSegments', {})
NGt = NG.setdefault('tieSpacingSegments', {})
for d_ in (NGs, NGb, NGt):
    for k in [k for k in d_ if k.startswith(pre_s)]: del d_[k]
bridge_spans = []
for s0, s1 in S['bridges']:
    mk = {f['name']: (f['x'], f['z']) for f in plan['features']}
    bridge_spans.append((mk[s0], mk[s1]))
def on_bridge(ka, kb):
    for (x0, z0), (x1, z1) in bridge_spans:
        for k in (ka, kb):
            px, pz = nodes[k]['x'], nodes[k]['z']; dx, dz = x1 - x0, z1 - z0; L2 = dx * dx + dz * dz
            f = ((px - x0) * dx + (pz - z0) * dz) / L2
            if not (-0.01 <= f <= 1.01 and abs((px - x0) * dz - (pz - z0) * dx) / math.sqrt(L2) < 1.0): break
        else: return True
    return False
rails = {}; _kept_s = 0
for j, (ka, kb, ti) in enumerate(segs):
    sid = _old_s.get(frozenset((nodes[ka]['id'], nodes[kb]['id'])))
    if sid in gr['segments']: sid = None                      # (two segments between one pair of nodes: the second is new)
    if sid: _kept_s += 1
    else:
        j_ = j if a.renumber else _next_s; _next_s += 0 if a.renumber else 1
        sid = f"S-yd-{a.site}-{hashlib.md5(f'{a.site}S{j_}'.encode()).hexdigest()[:4]}-{j_:04d}"
    seg = {'a': nodes[ka]['id'], 'b': nodes[kb]['id']}
    br = S.get('trestle', False) or on_bridge(ka, kb)
    if not br:                                               # over water: sample the segment
        _t = np.linspace(0, 1, max(3, int(math.dist(P3(ka)[[0, 2]], P3(kb)[[0, 2]]) / 2) + 1))
        br = bool(in_water(nodes[ka]['x'] + _t * (nodes[kb]['x'] - nodes[ka]['x']), nodes[ka]['z'] + _t * (nodes[kb]['z'] - nodes[ka]['z']))[0].any())
    if br: seg['flags'] = 2
    gr['segments'][sid] = seg
    kind = tracks[ti]['kind']
    if kind == 'sg': NGs[sid] = 'standard'
    if kind == '2ft': NGs[sid] = '2ft'; NGt[sid] = TIE_2FT
    if kind in ('yard', 'pass', 'engine', 'spur') or kind == 'sg': NGb[sid] = 'full'
    if tracks[ti].get('ballast'): NGb[sid] = tracks[ti]['ballast']
    C = game_curve(ka, kb, max(4, int(math.dist(P3(ka)[[0, 2]], P3(kb)[[0, 2]])) + 1))
    rails.setdefault(ti, []).append(np.c_[C[:-1, 0], C[:-1, 2], C[:-1, 1], np.full(len(C) - 1, 1.0 if br else 0.0)])
print(f'ids: {_kept_s} of {len(segs)} segments keep their id in the map')
import mapio; mapio.dump(M, mp)
rd = os.path.join(ROOT, 'lore', 'terrain-survey')
for f in os.listdir(rd):
    if f.startswith(f'rail-yd-{a.site}-') and f.endswith('.npy'): os.remove(os.path.join(rd, f))
for ti, parts in rails.items():
    trim = S.get('rail_trim', {}).get(tracks[ti]['name'])
    if trim:                                                 # drop the rail within `trim` m of the track's far end
        R_ = np.vstack(parts); ex, ez = tracks[ti]['V'][-1][:2]
        parts = [R_[np.hypot(R_[:, 0] - ex, R_[:, 1] - ez) > trim]]
    np.save(os.path.join(rd, f'rail-yd-{a.site}-{ti:02d}.npy'), np.vstack(parts).astype(np.float32))
print(f"  {sum(1 for v in gr['segments'].values() if v.get('flags') == 2 and v['a'].startswith(f'N-yd-{a.site}'))} bridge segments")
print(f'{mp}: wrote {sum(1 for n in nodes.values() if not n["anchor"])} nodes, {len(segs)} segments; {len(rails)} rail-yd files')
