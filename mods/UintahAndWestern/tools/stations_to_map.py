"""Passenger stations (lore/stations.json) into Data/Map.json: ops.stations, ops.lines, and a depot industry per station.

The base map's form (nc-bryson-terrain, checked 2026-12-12): ops.stations.<id> = {code, name, passengerStop:
{industry, trackSpans: {<span>: [loc, loc]}, basePopulation}}; the industry is any industry in an area (the depot,
often with a team track); ops.lines.<id> = {name, order, stations: {<sort key>: {station, traverseTimeToNext}}}, the
stations in key order, with the running time to the next (seconds). Stations without a passengerStop are timetable
points only.

Each station's depot is an industry uw-<id>-depot with no components, in the town's area (uw-tp-<area>; places_to_map
keeps area industries). Its platform span is either on a plan track ({"plan", "track", "from", "to"} in metres) or on a
line around the town's area position ({"line": "ml", "half": 80}, or around "km" on the line: the line's track from 80 m before to 80 m after the
point nearest the area). Running times: track distance between the stations at --speed.

Station agents (2026-12-14): the base map's way to see a stop's passengers is a `station-agent` builtin at each depot
(an invisible box; hover: "N passengers waiting", click: the station window). One per station, id <depot object id>-agent (so a branch town's agent is hidden and shown with its town, src/Progression.cs
BranchTowns' prefixes), or agent-<id> with no depot: on the
platform side of the station track, 3 m from the rail toward the station's depot building (the nearest object with
"depot" in its id within 300 m of the platform's middle, not a pad or road), facing it; with no depot found, 3.5 m off the platform's middle.

A station with a second track beside the platform lists it under "also" (2026-12-25): a plan span, or {"beside":
"S-sd-dutch-"} for a siding. A siding that is a milestone can be listed; the game only finds trains there once it is built.

usage: python tools/stations_to_map.py [--write]
"""
import argparse, json, math, os, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--spec', default=os.path.join(ROOT, 'lore', 'stations.json'))
ap.add_argument('--speed', type=float, default=10.0, help='for running times (m/s); the base map averages about this')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
spec = json.load(open(a.spec, encoding='utf-8'))
mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']
AREAS = M['ops']['areas']

def pos(n): return np.array(N[n]['position'], dtype=float)
def fwd(n):
    p, y = map(math.radians, N[n]['rotation'][:2]); return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
_cache = {}
def curve(k):
    if k in _cache: return _cache[k]
    v = S[k]; A, B = pos(v['a']), pos(v['b']); d = B - A; m = np.linalg.norm(d); u = d / m
    ta, tb = fwd(v['a']), fwd(v['b'])
    ta = ta if ta @ d >= 0 else -ta; tb = tb if tb @ -d >= 0 else -tb
    def ang(p, q): return math.degrees(math.acos(np.clip(p @ q / np.linalg.norm(p) / np.linalg.norm(q), -1, 1)))
    n1, n2 = ang(ta, u), ang(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, max(60, int(m)))[:, None]
    P = (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
    _cache[k] = (P, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return _cache[k]
def locate(x, z, pref):
    best = None
    for k in S:
        if not k.startswith(pref): continue
        P, d = curve(k); e = np.hypot(P[:, 0] - x, P[:, 2] - z); i = int(np.argmin(e))
        if best is None or e[i] < best[0]: best = (e[i], k, d[i])
    if best is None or best[0] > 2.0: sys.exit(f'no {pref}* track near ({x:.0f}, {z:.0f})')
    return f'{best[1]}|a|{best[2]:.3f}'

def line_nodes(tag):
    return [n for _, n in sorted((int(n.rsplit('-', 1)[1]), n) for n in N if n.startswith(f'N-{tag}-') and n.rsplit('-', 1)[1].isdigit())]
def along_line(tag, x, z, ds):
    """The point ds metres along line `tag` (by station) from the point nearest (x, z); and that point's station."""
    nodes = line_nodes(tag); st = np.array([int(n.rsplit('-', 1)[1]) for n in nodes]); P = np.array([pos(n)[[0, 2]] for n in nodes])
    i = int(np.argmin(np.hypot(P[:, 0] - x, P[:, 1] - z))); s = st[i] + ds
    j = int(np.clip(np.searchsorted(st, s), 1, len(st) - 1)); f = (s - st[j - 1]) / (st[j] - st[j - 1])
    q = P[j - 1] * (1 - f) + P[j] * f
    return float(q[0]), float(q[1]), int(st[i])
def plan_xz(planfile, track, m):
    plan = json.load(open(os.path.join(ROOT, planfile), encoding='utf-8'))
    t = [t for t in plan['tracks'] if t['name'] == track]
    if not t: sys.exit(f'{planfile}: no track "{track}"')
    P = np.array(t[0]['points']); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    return float(np.interp(m, d, P[:, 0])), float(np.interp(m, d, P[:, 1]))
def beside(pref, locs):
    """The part of a siding (its own segments, by id prefix) that runs 4 to 6 m from the platform track, between the platform's ends."""
    own = [k for k in S if k.startswith(pref) and k[len(pref):].count('-') == 1]     # S-sd-dutch-, not S-sd-dutch-x-
    ends = []
    for l in locs:
        k, _, m = l.split('|'); P, d = curve(k); ends.append(np.array([np.interp(float(m), d, P[:, i]) for i in (0, 2)]))
    u = ends[1] - ends[0]; L = np.linalg.norm(u); u /= L; pts = []
    for k in own:
        P, d = curve(k); v = P[:, [0, 2]] - ends[0]; along = v @ u; off = np.abs(v[:, 0] * u[1] - v[:, 1] * u[0])
        pts += [(along[i], k, d[i]) for i in np.flatnonzero((along >= 0) & (along <= L) & (off >= 4) & (off <= 6))]
    if not pts or max(pts)[0] - min(pts)[0] < 30: sys.exit(f'{pref}*: not beside the platform')
    return [f'{k}|a|{m:.3f}' for _, k, m in (min(pts), max(pts))]
SITE = {'lore/wellington/plan.json': 'we', 'lore/myton/plan.json': 'my', 'lore/dyer/plan.json': 'dy'}

stations, depots, where = {}, {}, {}
for sid, st in spec['stations'].items():
    area = AREAS.get(st['area'])
    if area is None: sys.exit(f'{sid}: area {st["area"]} not in Map.json')
    sp = st['span']
    if 'plan' in sp:
        pref = f"S-yd-{SITE[sp['plan']]}-"
        locs = [locate(*plan_xz(sp['plan'], sp['track'], m), pref) for m in (sp['from'], sp['to'])]
        mid = plan_xz(sp['plan'], sp['track'], (sp['from'] + sp['to']) / 2)
    else:
        ax, az = area['position'][0], area['position'][2]
        if 'km' in sp:                                        # a km on the line instead of the area's point
            nodes = line_nodes(sp['line']); st_ = np.array([int(n.rsplit('-', 1)[1]) for n in nodes])
            j = int(np.argmin(np.abs(st_ - sp['km'] * 1000))); ax, az = pos(nodes[j])[[0, 2]]
        else:                                                 # centred on the depot when the town has one (punchlist 112, Harper
            near = [(math.hypot(v['position'][0] - ax, v['position'][2] - az), v['position'])   # 2026-12-17: the train stopped
                    for k, v in M['objects'].items()                                          # 75 m past the depot)
                    if 'depot' in k and v.get('kind') == 'Prop' and not k.endswith('-pad') and 'saloon' not in k]
            near = [t for t in near if t[0] < 300]
            if near: q = min(near, key=lambda t: t[0])[1]; ax, az = q[0], q[2]
        pts = [along_line(sp['line'], ax, az, ds) for ds in (-sp['half'], sp['half'])]
        locs = [locate(x, z, f"S-{sp['line']}-") for x, z, _ in pts]
        mid = along_line(sp['line'], ax, az, 0)[:2]
    spans = {f'{sid}-platform': locs}
    for i, sp2 in enumerate(st.get('also', [])):              # the game sorts spans by key: the platform track stays first
        if 'plan' in sp2:
            l2 = [locate(*plan_xz(sp2['plan'], sp2['track'], m), f"S-yd-{SITE[sp2['plan']]}-") for m in (sp2['from'], sp2['to'])]
        else: l2 = beside(sp2['beside'], locs)
        spans[f'{sid}-platform-{i + 2}'] = l2
    where[sid] = mid
    dep = f'uw-{sid}-depot'
    y = min(N.values(), key=lambda n: math.hypot(n['position'][0] - mid[0], n['position'][2] - mid[1]))['position'][1]
    depots[(st['area'], dep)] = {'name': st.get('depot', f"{st['name']} Depot"), 'position': [round(mid[0], 2), round(y, 2), round(mid[1], 2)],
                                 'usesContract': False, 'trackSpans': {}, 'components': {}}
    stations[sid] = {'code': st['code'], 'name': st['name'],
                     'passengerStop': {'industry': dep, 'trackSpans': spans, 'basePopulation': st['population']}}
    print(f"  {sid:14s} {st['code']} pop {st['population']:3d}  {spans}")

lines = {}
for lid, ln in spec['lines'].items():
    keys = {}
    for k, sid in enumerate(ln['stations']):
        e = {'station': sid}
        if k + 1 < len(ln['stations']):
            nxt = ln['stations'][k + 1]
            dist = ln.get('km', {}).get(f'{sid}-{nxt}')
            dist = dist * 1000 if dist else 1.25 * math.dist(where[sid], where[nxt])   # crow-fly plus curves, if no km given
            e['traverseTimeToNext'] = int(round(dist / a.speed))
        keys['bcdefghijklmnopqrstuvwxyz'[k]] = e   # the game's entry keys: lowercase letters, not ending in 'a' (FractionalIndex)
    lines[lid] = {'name': ln['name'], 'order': ln.get('order', 100), 'stations': keys}
    print(f"  line {lid}: " + ' - '.join(ln['stations']))
OBJ = M.setdefault('objects', {})
DEPOTS = [(k, np.array(v['position'], dtype=float)) for k, v in OBJ.items()
          if 'depot' in k and v.get('kind') == 'Prop' and not k.endswith('-pad') and 'saloon' not in k]
# Depots with an operator's bay (author, 2026-12-17: "it should be in the big bay window in each station"): points just
# outside the bay window, in the prop's Unity local frame (x across, z along; the agent takes the one nearest the
# track). WS blender/depot*.py (the FBX mirrors X: Blender (x, y) is Unity (-x, -y)); the RTM WP&Y depots measured from
# the bundle's meshes, the wall's furthest reach at window height (2026-12-17).
# Playthrough 1 (author, 2026-12-20: agent windows "not usually in the bay window where I expect"): the box was centred
# 0.5 m above the rail, so it covered the wall under the bay and the ground, not the glass. The base map centres its
# agents 1.5-2.6 m above the depot's floor. Now each bay also gives its glass's middle height above the prop's origin
# (`y`) and the bay's width along the wall (`w`); the box is the glass's size, centred on it, its face along the wall.
# Glass: WS depots F + 1.25..3.35 with F 0.3 (both scripts); RTM sill ~0.8, head ~2.8 (Summit, Carcross) or 2.7
# (Whiteshore), from the meshes.
BAYS = {
    'dibujaron/ws-depot-union': dict(pts=[(5.2, -1.0), (-5.2, -1.0)], y=2.6, w=4.0),   # one bay on each platform
    'dibujaron/ws-depot-hq': dict(pts=[(-5.8, 0.0)], y=2.6, w=4.2),
    'rtm.mow.nick-building-pack/wp-y-summit-station': dict(pts=[(0.95, -3.2)], y=1.8, w=2.4),        # wall x -0.3, bay to 0.72, z -4.0..-2.5
    'rtm.mow.nick-building-pack/wp-y-whiteshore-station-1': dict(pts=[(5.55, -9.2)], y=1.75, w=4.0),  # wall 4.41, bay to 5.32, z -11.5..-7.0
    'rtm.mow.nick-building-pack/wp-y-carcross-station': dict(pts=[(3.95, -8.2)], y=1.85, w=3.2),     # wall 2.65, bay to 3.68-3.85, z -10..-6.5
}
BAY_H = 2.3   # the box's height: the glass (2.0-2.1 m) and its frame
agents = {}
for sid, st in stations.items():
    locs = st['passengerStop']['trackSpans'][f'{sid}-platform']
    pref = locs[0].split('|')[0].rsplit('-', 2)[0] + '-'          # S-yd-we- or S-ml-
    mx, mz = where[sid]
    near = [(np.hypot(q[0] - mx, q[2] - mz), k, q) for k, q in DEPOTS]
    near = [t for t in near if t[0] < 300]
    target = min(near, key=lambda t: t[0])[2] if near else None
    tx, tz = (target[0], target[2]) if target is not None else (mx, mz)
    best = None                                                   # the track point nearest the depot (or the platform's middle)
    for k in S:
        if not k.startswith(pref): continue
        P, _ = curve(k)
        if np.hypot(P[0, 0] - mx, P[0, 2] - mz) > 400: continue
        e = np.hypot(P[:, 0] - tx, P[:, 2] - tz); i = int(np.argmin(e))
        if best is None or e[i] < best[0]: best = (e[i], P[i], P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)])
    _, q, q0, q1 = best
    if target is not None and best[0] > 1.0:
        u = np.array([tx - q[0], tz - q[2]]); u /= np.linalg.norm(u)
    else:                                                         # no depot: off the track's left side
        t = np.array([q1[0] - q0[0], q1[2] - q0[2]]); t /= np.linalg.norm(t); u = np.array([-t[1], t[0]])
    off = 3.0 if target is not None else 3.5
    x, z = q[0] + u[0] * off, q[2] + u[1] * off
    y = float(q[1]) + 0.5
    yaw = math.degrees(math.atan2(u[0], u[1])) % 360
    scale = [3.0, 3.5, 1.0]
    aid = (min(near, key=lambda t: t[0])[1] + '-agent') if near else f'agent-{sid}'
    if near:                                                      # a depot with an operator's bay: the agent at the bay window
        dk = min(near, key=lambda t: t[0])[1]                     # (author, 2026-12-17: "I'd expect to find it by hovering over the bay window")
        dv = OBJ[dk]
        bay = BAYS.get(dv.get('identifier'))
        if bay is None:
            print(f"  WARNING {sid}: depot {dk} ({dv.get('identifier')}) has no BAYS entry; agent beside the track")
        else:
            yaw_d = math.radians(dv['rotation'][1]); px, pz = dv['position'][0], dv['position'][2]
            cands = []
            for lx, lz in bay['pts']:                             # local -> world by the prop's yaw
                cands.append((px + lx * math.cos(yaw_d) + lz * math.sin(yaw_d), pz - lx * math.sin(yaw_d) + lz * math.cos(yaw_d)))
            # the bay facing the station's own platform track (playthrough 1: Wellington's union depot has a bay on each
            # side and the agent took the D&RGW side's, the track nearest the depot), not the nearest track
            plat = np.vstack([curve(l.split('|')[0])[0] for l in locs] + [np.array([[mx, 0.0, mz]])])
            x, z = min(cands, key=lambda c: np.hypot(plat[:, 0] - c[0], plat[:, 2] - c[1]).min())
            y = dv['position'][1] + bay['y'] * dv.get('scale', [1, 1, 1])[1]   # the glass's middle, from the depot's floor
            yaw = (dv['rotation'][1] + 90.0) % 360                # the box's depth along the bay's normal (local x), its width along the wall
            scale = [bay['w'], BAY_H, 1.0]
    agents[aid] = {'kind': 'Builtin', 'builtinId': 'station-agent', 'params': {'station': sid},
                              'position': [round(float(x), 3), round(float(y), 3), round(float(z), 3)],
                              'rotation': [0.0, round(yaw, 2), 0.0], 'scale': scale}
    print(f"  {sid:14s} {aid}  (track {best[0]:.0f} m from {'the depot' if near else 'the platform middle'})")
if not a.write: sys.exit(0)
for k in [k for k, v in OBJ.items() if v.get('builtinId') == 'station-agent' and v.get('params', {}).get('station') in spec['stations']]: del OBJ[k]
OBJ.update(agents)
ops = M['ops']
# stations taken out of service (spec "dropped": id -> why): the stop, its agent and its depot industry go
for sid in spec.get('dropped', {}):
    ops.get('stations', {}).pop(sid, None)
    for k in [k for k, v in OBJ.items() if v.get('builtinId') == 'station-agent' and v.get('params', {}).get('station') == sid]: del OBJ[k]
    for ar in ops.get('areas', {}).values(): ar.get('industries', {}).pop(f'uw-{sid}-depot', None)
ops['stations'] = {k: v for k, v in ops.get('stations', {}).items() if k not in spec['stations']} | stations
ops['lines'] = lines   # the spec holds every line (one main, branches each on their own junction): old ids go
for (area, dep), ind in depots.items(): AREAS[area].setdefault('industries', {})[dep] = ind
import span_orient; span_orient.orient(M)   # spans point inward, as the game reads them
import mapio; mapio.dump(M, mp)
print(f'{mp}: wrote {len(stations)} stations, {len(agents)} station agents, {len(lines)} lines')
