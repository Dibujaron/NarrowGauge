"""Write a site's industries (lore/<site>/industries.json) into Data/Map.json's ops.areas.

Track spans are given by plan track name and metres along that track (lore/<site>/plan.json, the plan yard_to_map.py
laid), not by segment ids: yard_to_map hashes its ids and may renumber them on a re-run. This resolves each span to the
game's form, [start, end] locations "segment|a|metres from the segment's a end", on the site's own segments
(S-yd-<site>-*), each point on the segment nearest to it.

industries.json:
  {"site": "dy", "area": "uw-tp-dyer", ["prefix": "S-sd-vernal-house-"], ["areaDef": {"name", "at", "radius", "tagColor"}],
   "industries": {"<id>": {"name": ..., "at": "<plan feature name>" or [x, z], "usesContract": true,
                           "spans": {"<span>": ["<plan track name>", from_m, to_m]},
                           "components": {<the game's own component JSON, as in the base map's Map.json>}}}}

Optional "homeFleet": ["<industry>.<component>", ...]: Interchange components of this site's industries to run as Narrow
Gauge home-fleet interchanges (Map.json narrowGauge.homeFleet; that list's other entries are kept). Optional
"deliveryOnly" likewise: Interchange components that only receive bought equipment (narrowGauge.deliveryOnly).

A span's track may also be "rail:<name>", a rail file in lore/terrain-survey (e.g. rail:rail-sd-vernal-house-00, from
siding_to_map.py), metres from its first point; give "prefix" then for its segments ("prefix" may be a list: the site's
own and another's, e.g. Dyer's ore track tail, rail:rail-yd-dt-00 on S-yd-dt-*). "at" may be [x, z].

The area must exist (tools/places_to_map.py makes the uw-tp-* town areas and keeps their industries). Only the industries
listed are replaced; others in the area are kept.

usage: python tools/industry_to_map.py --site dy [--write]
"""
import argparse, json, math, os, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE_DIRS = {'dy': 'lore/dyer', 'ml': 'lore/moonlake', 'we': 'lore/wellington', 'my': 'lore/myton', 've': 'lore/vernal', 'du': 'lore/dutch', 'sm': 'lore/wellington/smelter', 'nm': 'lore/ninemile', 'cm': 'lore/coalmine', 'gl': 'lore/gilsonite', 'ro': 'lore/roosevelt', 'fd': 'lore/fortduchesne', 'mm': 'lore/minniemaud', 'gf': 'lore/grasshopper', 'wd': 'lore/wellsdraw', 'th': 'lore/theodore', 'mr': 'lore/mountainhome', 'ha': 'lore/sawmills/hanna', 'mh': 'lore/sawmills/mountainhome', 'lgm': 'lore/logging/mountainhome', 'lgh': 'lore/logging/hanna'}
ap = argparse.ArgumentParser()
ap.add_argument('--site', required=True, choices=list(SITE_DIRS))
ap.add_argument('--write', action='store_true')
ap.add_argument('--tol', type=float, default=1.0, help='a span point further than this from any site segment is an error (m)')
a = ap.parse_args()
here = os.path.join(ROOT, SITE_DIRS[a.site])
spec = json.load(open(os.path.join(here, 'industries.json'), encoding='utf-8'))
plan = json.load(open(os.path.join(here, 'plan.json'), encoding='utf-8')) if os.path.exists(os.path.join(here, 'plan.json')) else {'tracks': [], 'features': []}
mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']
pref = spec.get('prefix', f'S-yd-{a.site}-')   # a site of siding_to_map tracks gives its own, e.g. S-sd-vernal-house-
if isinstance(pref, list): pref = tuple(pref)     # several: a site's milestone track of its own (Dyer: S-yd-dy- and the tail, S-yd-dt-)
segs = {k: v for k, v in S.items() if k.startswith(pref)}
if not segs: sys.exit(f'no {pref}* segments in Map.json: run yard_to_map.py --site {a.site} --write first')

def pos(n): p = N[n]['position']; return np.array([p[0], p[1], p[2]])
def fwd(n):
    p, y = map(math.radians, N[n]['rotation'][:2]); return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
def curve(k, n=80):
    """The game's curve of a segment (Track.TrackSegment.ComputeBezierHandles, as yard_to_map), sampled from end a."""
    v = segs[k]; A, B = pos(v['a']), pos(v['b']); d = B - A; m = np.linalg.norm(d); u = d / m
    ta, tb = fwd(v['a']), fwd(v['b'])
    ta = ta if ta @ d >= 0 else -ta; tb = tb if tb @ -d >= 0 else -tb
    def ang(p, q): return math.degrees(math.acos(np.clip(p @ q / np.linalg.norm(p) / np.linalg.norm(q), -1, 1)))
    n1, n2 = ang(ta, u), ang(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    P = (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
    return P, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
CURVES = {k: curve(k) for k in segs}

def locate(x, z, along=None):
    """'segment|a|metres' of the site track nearest (x, z). `along` (unit x, z) prefers segments running that way."""
    best = None
    for k, (P, d) in CURVES.items():
        e = np.hypot(P[:, 0] - x, P[:, 2] - z); i = int(np.argmin(e))
        if along is not None:
            j = min(i + 1, len(P) - 1); h = max(i - 1, 0); t = P[j, [0, 2]] - P[h, [0, 2]]
            if abs(t @ along) / max(np.linalg.norm(t), 1e-9) < 0.9: continue   # a crossing track, not this one
        if best is None or e[i] < best[0]: best = (e[i], k, d[i], P[i])
    if best is None or best[0] > a.tol: return None, best
    return f'{best[1]}|a|{best[2]:.3f}', best

tracks = {t['name']: np.array(t['points']) for t in plan['tracks']}
for tname in {sp[0] for ind in spec['industries'].values() for sp in ind['spans'].values()}:
    if tname.startswith('rail:'):                       # a rail file (siding_to_map, yard_to_map): x, z per ~1 m, switch to switch
        tracks[tname] = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', tname[5:] + '.npy'))[:, :2]
feats = {f['name']: (f['x'], f['z']) for f in plan['features']}
def on_plan(name, s):
    P = tracks[name]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if not 0 <= s <= d[-1] + 1e-6: sys.exit(f'{name}: {s} m is off the track (0 .. {d[-1]:.0f} m)')
    x, z = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
    i = int(np.clip(np.searchsorted(d, s), 1, len(P) - 1)); t = P[i] - P[i - 1]
    return x, z, t / np.linalg.norm(t)

out, problems = {}, []
for iid, ind in spec['industries'].items():
    spans = {}
    for sp, (tname, s0, s1) in ind['spans'].items():
        if tname not in tracks: problems.append(f'{iid}.{sp}: no plan track "{tname}"'); continue
        locs = []
        for s in (s0, s1):
            x, z, u = on_plan(tname, s); loc, best = locate(x, z, u)
            if loc is None: problems.append(f'{iid}.{sp}: {tname} at {s} m is {best[0] if best else float("nan"):.1f} m from any site track')
            locs.append(loc)
        spans[sp] = locs
        print(f'  {iid}.{sp}: {tname} {s0}-{s1} m ({s1 - s0} m) -> {locs}')
    at = ind['at']
    x, z = feats[at] if isinstance(at, str) else at
    near = min(N.values(), key=lambda n: math.hypot(n['position'][0] - x, n['position'][2] - z))
    out[iid] = {'name': ind['name'], 'position': [round(x, 2), round(near['position'][1], 2), round(z, 2)],
                'usesContract': ind.get('usesContract', False), 'trackSpans': spans, 'components': ind['components']}
    for cid, c in ind['components'].items():
        for sp in c.get('trackSpans', []) + c.get('inputSpans', []) + c.get('outputSpans', []):
            if sp not in spans: problems.append(f'{iid}.{cid}: span "{sp}" not defined')
def short_name(text, name):
    """IndustryTrackDisplayableExtensions.ShortName: a component's label in the Company window's Locations > Tracks list,
    its name less the whole words it shares with the industry's name (when that leaves something)."""
    if text == name or text[:1] != name[:1]: return text
    n = 0
    for x, y in zip(name.split(' '), text.split(' ')):
        if x != y: break
        n += 1 + len(x)
    return text[n:] if 3 < n < len(text) else text
# The Tracks list (LocationsPanelBuilder.AddTracksSection) has one entry per distinct set of track spans, labelled by its
# component's short name; span-less components (formulas) don't show. So: components on the same track share one span
# (else one track shows twice), and each name reads alone after the industry's words are taken off (not "& Team Track").
for iid, ind in spec['industries'].items():
    groups = {}
    for c in ind['components'].values():
        if c.get('trackSpans'): groups.setdefault(tuple(c['trackSpans']), []).append(c)
    labels = [short_name(cs[0].get('name', ''), ind['name']) for cs in groups.values()]
    print(f'  {iid} Tracks list: {" | ".join(labels)}')
    if len(set(labels)) < len(labels): problems.append(f'{iid}: the Tracks list repeats a name ({labels}): give the components the same spans, or names of their own')
    for l, cs in zip(labels, groups.values()):
        if not l[:1].isalnum(): problems.append(f'{iid}: Tracks list entry "{l}": a component name reads as the industry name plus "{l}"')
        # the base game's convention (nc-bryson-terrain Map.json): "<industry name> <track code>", e.g. "Bryson Freight
        # House FR1", "Rock Products T1/T2/T3": the list shows the code, the waybill the whole name. Interchanges keep
        # their own and their suppliers' names, as the base game's do.
        if l == ind['name'] and not any(c.get('kind') in ('Interchange', 'InterchangedIndustryLoader') for c in cs):
            problems.append(f'{iid}: Tracks list entry is the whole industry name: name the component "{ind["name"]} <track code>" (R1, L1, FR1, ...)')
    # Two span sets on one track show as two entries: fine when they are named apart (the mills' C1 and R1 at the two ends
    # of one through track, punchlist 77b: "can be separate ends of same track"), not when one track reads twice.
    on = {}; lab = dict(zip(groups, labels))
    for key in groups:
        for t in {ind['spans'][sp][0] for sp in key if sp in ind['spans']}: on.setdefault(t, set()).add(key)
    for t, keys in on.items():
        ls = [lab[k] for k in keys]
        if len(set(ls)) < len(ls): problems.append(f'{iid}: "{t}" shows as {len(keys)} Tracks entries named alike ({ls}): give its components one span')
# The game loads an industry's components in ordinal key order (Model.Ops.Data.IndustryDTO.components is an
# OrdinalSortedDictionary; IndustryDataLoader adds them in that order) and its Repair and Sell Destination lists keep
# only the first component of each display name (Industry.UniqueVisibleComponents: group by DisplayName, First(); then
# BuilderExtensions.AddRepairDestination / AddSellDestination take OfType<RepairTrack> / OfType<Interchange>). A
# RepairTrack or Interchange that shares its name with a component whose key sorts first is dropped from the list
# (author, 2026-12-20, playthrough 1: no repair destination; Myton's and Wellington's parts unloaders, key "parts",
# sorted before their repair tracks, key "repair"; the base map's keys, "repair"/"rip" and "rip-parts", sort the
# repair track first).
for iid, ind in spec['industries'].items():
    first = {}
    for cid in sorted(ind['components'], key=lambda k: [ord(ch) for ch in k]):
        c = ind['components'][cid]; first.setdefault(c.get('name', cid), (cid, c.get('kind')))
    for cid, c in ind['components'].items():
        if c.get('kind') in ('RepairTrack', 'Interchange') and first[c.get('name', cid)][0] != cid:
            problems.append(f'{iid}.{cid}: a {c["kind"]} named like {first[c.get("name", cid)][0]}, whose key sorts first: the game lists that one instead and drops this from the Repair/Sell Destination list; give it a key that sorts first')
    for cid, c in ind['components'].items():   # the game's Interchange and RepairTrack with no filter match no car (CarTypeFilter(""))
        if c.get('kind') in ('Interchange', 'RepairTrack') and not c.get('carTypeFilter'):
            problems.append(f'{iid}.{cid}: a {c["kind"]} with no carTypeFilter takes no car at all (no Sell or Repair Destination): give it "*"')
if problems:
    print(f'{len(problems)} problems'); [print('  ' + p) for p in problems]; sys.exit(1)
areas = M.setdefault('ops', {}).setdefault('areas', {})
if spec['area'] not in areas and spec.get('areaDef'):    # a lineside industry's own area (places_to_map keeps non-town areas)
    ad = spec['areaDef']; x, z = feats[ad['at']] if isinstance(ad['at'], str) else ad['at']
    near = min(N.values(), key=lambda n: math.hypot(n['position'][0] - x, n['position'][2] - z))
    areas[spec['area']] = {'name': ad['name'], 'radius': ad.get('radius', 150.0), 'tagColor': ad['tagColor'],
                           'position': [round(x, 3), round(near['position'][1], 3), round(z, 3)], 'industries': {}, 'order': ad.get('order', 199)}
    print(f'new area {spec["area"]} ({ad["name"]})')
if spec['area'] not in areas: sys.exit(f'area {spec["area"]} not in Map.json (tools/places_to_map.py makes the town areas; or give "areaDef")')
print(f'{len(out)} industries for {spec["area"]}: {", ".join(out)}')
if not a.write: sys.exit(0)
areas[spec['area']].setdefault('industries', {}).update(out)
import span_orient; span_orient.orient(M)   # spans point inward, as the game reads them
if 'homeFleet' in spec:                     # Narrow Gauge home-fleet interchanges ("industry.component"): this site's listed ones
    ng = M.setdefault('narrowGauge', {})
    hf = [h for h in ng.get('homeFleet', []) if h.split('.')[0] not in spec['industries']] + spec['homeFleet']
    ng['homeFleet'] = hf; print(f'narrowGauge.homeFleet: {hf}')
if 'deliveryOnly' in spec:                  # Narrow Gauge delivery points: equipment only, no freight
    ng = M.setdefault('narrowGauge', {})
    do = [h for h in ng.get('deliveryOnly', []) if h.split('.')[0] not in spec['industries']] + spec['deliveryOnly']
    ng['deliveryOnly'] = do; print(f'narrowGauge.deliveryOnly: {do}')
import mapio; mapio.dump(M, mp)
print(f'{mp}: wrote')
