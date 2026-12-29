"""Place engine-service builtins (water towers, coaling towers, water columns) beside the track (lore/engine-service.json).

The base map's own (nc-bryson-terrain, checked 2026-12-12): a builtin object is anchored to a track location
"segment|a|metres", angle +-90; its position is the track point, its yaw the track's heading leaving the anchor's end
plus the angle. The structure's body stands on its local -z side: every base water tower has its neighbouring tracks on
+z and none on -z. So the body goes on whichever side we pick by choosing the angle.
The diesel fueling stand is the exception: it lies along the track (angle 0 or 180, all five of the base map's), its pump
1.3-4.5 m off on local +x, and the base's tank cars unload on a track 8-12 m off on that side. Turned +-90 as the towers
are, ours stood between the rails until 2026-12-29.

Where: a line and km ("line": "ml", "km": 15.25; km counted from the line's start, as the node ids' stations), or a plan
track and metres along it ("plan": "lore/myton/plan.json", "track": "...", "m": 55) for yard tracks. The point snaps to
the nearest segment of that line (S-<line>-*) or of the plan's site (S-yd-<site>-*).
Side: the body goes on the side with no other track within --clear m (hidden milestone track counts too), and if both
are clear, the side whose carved ground lies nearest the rail (node y - 0.6); "side":
"left"/"right" (of the anchor segment's a -> b) overrides. A spot within --switch m of a switch is refused.
Supply: no params = infinite (the game's default). "source": "<industry id>" draws from an industry (coal hauled in).
Industries (the spec's "industries": {"<id>": {"name", "area"}}): an object with "source" and "unload": {"loadId",
"half": m, other IndustryUnloader fields} gets a span of +-half m along its track around its own point (the car stands
under the structure) and an IndustryUnloader there in its source industry, as the base map's engine service industries
(Bryson, Dillsboro: carUnloadRate 10,000,000, no consumption, no orders; the player buys coal or diesel fuel at the
Wellington interchange and waybills the car to the unloader). "snap": "<segment prefix>" stands the structure on
another track found from the line's km (a tower on a passing siding, 8 m tolerance), and "away_from": "<prefix>" puts
its body on the side away from that track; "away_from_track": "<track name>" the same for a track of the item's own plan (a
coal conveyor's arm, +z, out over its coal spur, as the base game's). "on_track": "<track name>" in "unload" puts the span
on that track of the item's own plan, beside the item's +-half m. "on": "<segment prefix>" in "unload" puts the span on another
track beside the structure (a coal track or passing siding, so the hopper doesn't stand on the main), at the points
nearest the structure's own +-half m. "site": "<industry id>" adds a milestone's delivery site,
a ProgressionIndustryComponent over +-12 m (src/Progression.cs names it as <industry id>.site). Industries named in the
spec, or earlier uw-svc- ones, are replaced in their areas.

Ids: the spec's own; only objects listed in the spec, or earlier ones with the uw-svc- prefix, are replaced.

usage: python tools/service_to_map.py [--write]
"""
import argparse, json, math, os, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__)); import rrterrain as rt, span_orient
TER = rt.Terrain(os.path.join(ROOT, 'Terrain'))   # the carved tiles: where the structure will stand
ap = argparse.ArgumentParser()
ap.add_argument('--spec', default=os.path.join(ROOT, 'lore', 'engine-service.json'))
ap.add_argument('--clear', type=float, default=7.5, help='no other track this close on the body side (m): base coaling towers have tracks 9-10 m off on their body side')
ap.add_argument('--switch', type=float, default=30.0, help='no structure this close to a switch (m)')
ap.add_argument('--map', default=os.path.join(ROOT, 'Data', 'Map.json'), help='the map to read and write (a copy, for a trial)')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
spec = json.load(open(a.spec, encoding='utf-8'))
mp = a.map
BODY_X = {'diesel-fueling-stand'}                            # builtins whose body is on local +x, not -z
M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']

def pos(n): return np.array(N[n]['position'], dtype=float)
def fwd(n):
    p, y = map(math.radians, N[n]['rotation'][:2]); return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
_cache = {}
def curve(k, n=60):
    """The game's curve (Track.TrackSegment.ComputeBezierHandles, as yard_to_map), sampled from end a."""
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
    t = np.linspace(0, 1, max(n, int(m)))[:, None]
    P = (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
    _cache[k] = (P, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return _cache[k]

# every segment's curve, coarsely, for the clearance test; node degree for switches
ALL = []
for k, v in S.items():
    A, B = pos(v['a']), pos(v['b']); L = np.linalg.norm(B - A)
    for t in np.linspace(0, 1, max(2, int(L / 2))): ALL.append((*(A + (B - A) * t)[[0, 2]], k))
ALLP = np.array([(x, z) for x, z, _ in ALL]); ALLK = np.array([k for _, _, k in ALL])
deg = {}
for v in S.values():
    for n in (v['a'], v['b']): deg[n] = deg.get(n, 0) + 1
SW = np.array([pos(n)[[0, 2]] for n, d in deg.items() if d >= 3])

def km_point(line, km):
    nodes = sorted(((int(n.rsplit('-', 1)[1]), n) for n in N if n.startswith(f'N-{line}-') and n.rsplit('-', 1)[1].isdigit()))   # station nodes only (split_curves.py adds '<station>x<i>' nodes between them)
    st = np.array([s for s, _ in nodes]); target = km * 1000
    if not st[0] <= target <= st[-1]: sys.exit(f'{line} km {km}: off the line ({st[0] / 1000:.2f} .. {st[-1] / 1000:.2f})')
    i = int(np.clip(np.searchsorted(st, target), 1, len(st) - 1)); f = (target - st[i - 1]) / (st[i] - st[i - 1])
    p = pos(nodes[i - 1][1]) * (1 - f) + pos(nodes[i][1]) * f
    return p[0], p[2], f'S-{line}-'
def plan_point(planfile, track, m):
    plan = json.load(open(os.path.join(ROOT, planfile), encoding='utf-8'))
    t = [t for t in plan['tracks'] if t['name'] == track]
    if not t: sys.exit(f'{planfile}: no track "{track}"')
    P = np.array(t[0]['points']); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    site = {'lore/wellington/plan.json': 'we', 'lore/myton/plan.json': 'my', 'lore/dyer/plan.json': 'dy', 'lore/sawmills/hanna/engine.json': 'he', 'lore/sawmills/mountainhome/engine.json': 'me'}.get(planfile) \
        or os.path.splitext(os.path.basename(planfile))[0]          # lore/wyes/<site>.json: the yard_to_map site
    return float(np.interp(m, d, P[:, 0])), float(np.interp(m, d, P[:, 1])), f'S-yd-{site}-'

def plan_track(planfile, track):
    t = [t for t in json.load(open(os.path.join(ROOT, planfile), encoding='utf-8'))['tracks'] if t['name'] == track]
    if not t: sys.exit(f'{planfile}: no track "{track}"')
    return np.array(t[0]['points'], dtype=float)
def densify(P, step=0.5):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; ss = np.arange(0, d[-1], step)
    return np.c_[np.interp(ss, d, P[:, 0]), np.interp(ss, d, P[:, 1])]

def item_point(item, dm=0.0):
    return km_point(item['line'], item['km'] + dm / 1000) if 'line' in item else plan_point(item['plan'], item['track'], item['m'] + dm)
def snap(x, z, pref):
    best = None
    for k in S:
        if not k.startswith(pref): continue
        P, d = curve(k); e = np.hypot(P[:, 0] - x, P[:, 2] - z); i = int(np.argmin(e))
        if best is None or e[i] < best[0]: best = (e[i], k, i)
    return best
SPEC_IND = spec.get('industries', {})
inds = {iid: {'name': v['name'], 'area': v['area'], 'spans': {}, 'components': {}, 'at': None} for iid, v in SPEC_IND.items()}
out, problems = {}, []
for item in spec['objects']:
    oid = item['id']
    x, z, pref = item_point(item)
    pref = item.get('snap', pref)                            # "snap": stand on another track by the line's km (a siding)
    e, seg, i = snap(x, z, pref)
    if e > (8.0 if 'snap' in item else 2.0): problems.append(f'{oid}: nearest {pref}* track is {e:.1f} m away'); continue
    P, d = curve(seg); p = P[i]; j0, j1 = max(i - 1, 0), min(i + 1, len(P) - 1)
    tan = P[j1] - P[j0]; yaw_ab = math.degrees(math.atan2(tan[0], tan[2])) % 360
    if len(SW) and np.min(np.hypot(SW[:, 0] - p[0], SW[:, 1] - p[2])) < a.switch and not item.get('near_switch'):   # "near_switch": true, placed and seen before the check
        problems.append(f'{oid}: {np.min(np.hypot(SW[:, 0] - p[0], SW[:, 1] - p[2])):.0f} m from a switch'); continue
    # side: right of a -> b is +90 from yaw_ab. Body on the right <=> forward (+z) points left <=> yaw = yaw_ab - 90.
    def blocked(side):                                       # side +1 right, -1 left of a -> b
        r = math.radians(yaw_ab + 90 * side); u = np.array([math.sin(r), math.cos(r)])
        q = np.array([p[0], p[2]]) + np.outer(np.arange(2.5, a.clear + 0.01, 0.5), u)
        hit = 0
        for qq in q:
            dd = np.hypot(ALLP[:, 0] - qq[0], ALLP[:, 1] - qq[1]); m_ = (dd < 1.5) & (ALLK != seg)
            hit += int(m_.any())
        return hit
    if item.get('side') in ('left', 'right'): side = 1 if item['side'] == 'right' else -1
    elif item.get('away_from_track'):                        # body away from a track of the item's own plan (a coal
        # conveyor: the base game's has its body over the engine track and its arm, +z, out to the hopper track)
        TP = plan_track(item['plan'], item['away_from_track']); q_ = np.array([p[0], p[2]])
        v_ = TP[int(np.argmin(np.hypot(*(TP - q_).T)))] - q_; r_ = math.radians(yaw_ab + 90)
        side = -1 if v_ @ np.array([math.sin(r_), math.cos(r_)]) > 0 else 1
    elif item.get('away_from'):                              # body on the side away from that track (the main, for a tower on a siding)
        r_ = math.radians(yaw_ab + 90); u_ = np.array([math.sin(r_), math.cos(r_)]); q_ = np.array([p[0], p[2]])
        near = [k for k in S if k.startswith(item['away_from']) and min(np.hypot(*(pos(S[k][e_])[[0, 2]] - q_)) for e_ in ('a', 'b')) < 80]
        def dmin(sd): return min(float(np.min(np.hypot(curve(k)[0][:, 0] - (q_ + sd * 5 * u_)[0], curve(k)[0][:, 2] - (q_ + sd * 5 * u_)[1]))) for k in near)
        side = -1 if dmin(1) < dmin(-1) else 1
    else:
        br, bl = blocked(1), blocked(-1)
        if br and bl: problems.append(f'{oid}: other track within {a.clear} m on both sides'); continue
        if br == 0 and bl == 0:                               # both clear: the side whose (carved) ground is nearest the rail
            def miss(sd):
                r = math.radians(yaw_ab + 90 * sd)
                return sum(abs(TER.height(p[0] + o * math.sin(r), p[2] + o * math.cos(r)) - (p[1] - 0.6)) for o in (4.0, 6.0, 8.0))
            side = 1 if miss(1) <= miss(-1) else -1
        else: side = 1 if br == 0 else -1
    if item['builtin'] in BODY_X: angle = 0.0 if side == 1 else 180.0
    else: angle = -90.0 if side == 1 else 90.0
    yaw = (yaw_ab + angle) % 360
    obj = {'kind': 'Builtin', 'builtinId': item['builtin'],
           'anchor': {'location': f'{seg}|a|{min(d[i], span_orient.seg_length(M["graph"]["nodes"], M["graph"]["segments"][seg]) - 0.01):.3f}', 'offset': [0.0, 0.0, 0.0], 'angle': angle, 'snapToTerrain': False},
           'position': [round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3)],
           'rotation': [0.0, round(yaw, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fuw-service'}
    if item.get('source'): obj['params'] = {'supply': 'industry', 'sourceIndustryId': item['source']}
    if item.get('unload'):
        src = item.get('source')
        if src not in inds: problems.append(f'{oid}: "unload" needs a "source" listed in the spec\'s industries'); continue
        u = dict(item['unload']); half = u.pop('half', 10.0); on = u.pop('on', None); on_track = u.pop('on_track', None); locs = []
        for dm in (-half, half):
            ex, ez, _ = item_point(item, dm)
            if on_track:                                     # the point of that plan track beside it, then its segment
                TP = plan_track(item['plan'], on_track); ex, ez = TP[int(np.argmin(np.hypot(TP[:, 0] - ex, TP[:, 1] - ez)))]
                TP2 = densify(TP); ex, ez = TP2[int(np.argmin(np.hypot(TP2[:, 0] - ex, TP2[:, 1] - ez)))]
            b = snap(ex, ez, on or pref)
            if b is None: problems.append(f'{oid}: no {on or pref}* track in the map'); break
            if b[0] > (18.0 if on else 2.0): problems.append(f'{oid}: span end {dm:+.0f} m is {b[0]:.1f} m off the track'); break
            P2, d2 = curve(b[1]); locs.append(f'{b[1]}|a|{d2[b[2]]:.3f}')
        else:
            ind = inds[src]; sp = oid.replace('uw-svc-', '')
            ind['spans'][sp] = locs
            ind['components'][sp] = {'kind': 'IndustryUnloader', 'name': item.get('name', sp), 'carUnloadRate': 10000000.0,
                                     'storageConsumptionRate': 0.0, 'orderAwayEmpties': False, 'orderLoads': False, **u, 'trackSpans': [sp]}
            if ind['at'] is None: ind['at'] = [round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2)]
    if item.get('site'):                     # a milestone's delivery site beside it (ProgressionIndustryComponent, always on)
        st = item['site']
        if st not in inds: problems.append(f'{oid}: site {st} not in the spec\'s industries'); continue
        locs = []
        for dm in (-12.0, 12.0):
            ex, ez, _ = item_point(item, dm); b = snap(ex, ez, pref)
            P2, d2 = curve(b[1]); locs.append(f'{b[1]}|a|{d2[b[2]]:.3f}')
        inds[st]['spans']['site'] = locs
        inds[st]['components']['site'] = {'kind': 'ProgressionIndustryComponent', 'name': inds[st]['name'], 'trackSpans': ['site'], 'carTypeFilter': '*'}
        inds[st]['at'] = [round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2)]
    out[oid] = obj
    print(f"  {oid:28s} {item['builtin']:22s} {seg}|a|{d[i]:.1f} body {'right' if side == 1 else 'left'} of a->b (snap {e:.2f} m)")
if problems:
    print(f'{len(problems)} problems'); [print('  ' + q) for q in problems]; sys.exit(1)
print(f'{len(out)} objects')
for iid, ind in inds.items():
    if not ind['components']: problems.append(f'industry {iid}: no object unloads into it'); continue
    if ind['area'] not in M['ops']['areas']: problems.append(f'industry {iid}: no area {ind["area"]}'); continue
    print(f"  {iid} ({ind['area']}): {', '.join(c.get('loadId', c['kind']) + ' max ' + str(int(c.get('maxStorage', 0))) for c in ind['components'].values())}")
if problems:
    print(f'{len(problems)} problems'); [print('  ' + q) for q in problems]; sys.exit(1)
if not a.write: sys.exit(0)
objs = M['objects']
# not the sawmills' enginehouses (lore/sawmills/scenery.py places uw-svc-<town>-enginehouse; the engine milestones show
# them): deleting them here lost both houses on the 2026-12-17 water-tower re-run ("unlocks map object ... not in this map")
KEEP = ('-enginehouse',)
for k in [k for k in objs if k.startswith('uw-svc-') and not k.endswith(KEEP)]: del objs[k]
objs.update(out)
for ar in M['ops']['areas'].values():
    for k in [k for k in ar.get('industries', {}) if k.startswith('uw-svc-') or k in inds]: del ar['industries'][k]
for iid, ind in inds.items():
    M['ops']['areas'][ind['area']].setdefault('industries', {})[iid] = {
        'name': ind['name'], 'position': ind['at'], 'usesContract': False, 'trackSpans': ind['spans'], 'components': ind['components']}
span_orient.orient(M)   # spans point inward, as the game reads them
M.setdefault('folders', {})['Fuw-service'] = {'name': 'Engine service (water, coal)'}
import mapio; mapio.dump(M, mp)
print(f'{mp}: wrote')
