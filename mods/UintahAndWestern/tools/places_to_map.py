"""Named places for the game's teleport list (author, 2026-12-10: "can we add named places so I can
teleport"): towns at their surveyed points and a milepost every --every km on the main line and each
branch. /tp reads the map's spawns (Map.json "spawns": key -> position, rotation; Railroader.dll
TeleportCommand), so every place is a spawn, and a lone track node with its key as id (what /tp actually finds), keyed for typing (/tp vernal, /tp main-70). The towns are
also areas (ops.areas, ids uw-tp-*), which name them on the map. Only this tool's spawns (towns and
<line>-NNN) and uw-tp-* areas are replaced; any other spawn or area (the yards') is kept.

Positions are on the line's rail (+0.6 m, the map's lift), from the line JSONs: the main line from
lore/terrain-survey/mainline.json, the branches from lore/terrain-survey/branches/<key>.json.

Hand edits made in the map are written into the tables below (AT, KEY, SPAWN_AT, SPAWN_ROT), so a re-run reproduces
the map: --dry prints how many areas, spawns and /tp nodes would change, and with nothing to change the write leaves
Data/Map.json byte for byte as it was (tools/mapio.py keeps the key order).

usage: python tools/places_to_map.py [--every 10] [--dry]
"""
import argparse, json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TS = os.path.join(ROOT, 'lore', 'terrain-survey')
ap = argparse.ArgumentParser()
ap.add_argument('--every', type=float, default=10.0, help='a milepost every this many km on each line (0: none)')
ap.add_argument('--radius', type=float, default=2000.0, help='area radius (m): a station agent lists the cars within it, so it takes in the yards and sidings')
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()

# line key -> (file, name on mileposts, km range drawn in the map)
LINES = {'main': ('mainline.json', 'Main', (0.325, 133.55)),
         'river': ('branches/river.json', 'Tabiona Branch', None),
         'vernal-lo': ('branches/vernal-lo.json', 'Vernal Sub', None),
         'vernal-hi': ('branches/vernal-hi.json', 'Vernal Sub (Uinta front)', None),
         'mtnhome-lo': ('branches/mtnhome-lo.json', 'Mountain Home Branch', None),
         'mtnhome-hi': ('branches/mtnhome-hi.json', 'Mountain Home Branch (upper)', None)}
SHORT = {'main': 'main', 'river': 'tabiona', 'vernal-lo': 'vernal', 'vernal-hi': 'uinta', 'mtnhome-lo': 'mtnhome', 'mtnhome-hi': 'moonlake'}
# towns: (name, line, x, z) at the surveyed town points (branches/run-branches.sh vias and ends; lore/branches.md);
# Wellington and Myton at the main line's yard limits
# Main-line stations (lore/nine-mile-route.md; author, 2026-12-11: "no locations for Minnie Maud or anything along
# the main line"), by km on mainline.json: Minnie Maud and Harper at the GNIS mouths of Minnie Maud and Argyle Creeks
# (94 and 114 m off the line), Gilsonite nearest the GNIS Gilsonite Draw point (658 m), Dutch at the line's low point
# where the Gate Canyon climb starts, the summits at the line's high points.
TOWNS = [('Wellington', 'main', None, 0.325), ('Myton', 'main', None, 133.55),
         ('Soldier Summit', 'main', None, 38.23), ('Minnie Maud', 'main', None, 44.50), ('Harper', 'main', None, 61.15),
         ('Dutch', 'main', None, 69.17), ('Gate Summit', 'main', None, 87.65), ('Gilsonite', 'main', None, 109.34),
         ('Theodore', 'river', -28954, -3456), ('Tabiona', 'river', -55022, 17782), ('Hanna', 'river', -59697, 23302),
         ('Roosevelt', 'vernal-lo', 6198, 11668), ('Fort Duchesne', 'vernal-lo', 17586, 10402), ('Vernal', 'vernal-lo', 44967, 29033),
         ('Dyer', 'vernal-hi', 41953, 60129),
         ('Upalco', 'mtnhome-lo', -13276, 9291), ('Altamont', 'mtnhome-lo', -19052, 18333), ('Mountain Home', 'mtnhome-lo', -27728, 22747),
         ('Moon Lake', 'mtnhome-hi', -36546, 40771)]

# towns placed off their line: Myton on its station grounds in front of the headquarters depot (lore/myton/town),
# not at the main line's yard limit 2 km south; its area covers the town, yard, shops and mill
AT = {'Myton': [-20.3, 1549.6, -55.22],
      'Vernal': [44967.47, 1628.65, 29033.42]}                # hand-placed in the map on the town, off the line
RADIUS = {'Myton': 2500.0}
# A station agent lists only its own area's freight, and that of areas with this station as "reportStation" (author,
# 2026-12-30: many miles of scattered sidings). Towns without a station, by name:
REPORT = {'Soldier Summit': 'minnie-maud', 'Gate Summit': 'dutch', 'Dyer': 'vernal'}
# and the lineside industries' own areas (industry_to_map.py's areaDef makes them): radius and station. The woods stay
# small enough that a car in Hanna or at the mill is still named for that place (nearest by distance less radius).
OTHER = {'uw-soldier-mine': (1500.0, 'minnie-maud'), 'uw-ninemile-pit': (1500.0, 'harper'),
         'uw-wells-draw': (2000.0, 'gilsonite'), 'uw-grasshopper-tiecamp': (2000.0, 'vernal'),
         'uw-hanna-woods': (3500.0, 'hanna'), 'uw-lake-fork-woods': (3300.0, 'mountain-home'),
         'uw-lake-fork-mill': (2200.0, 'mountain-home')}
# a town whose key (spawn, /tp node, uw-tp-<key> area) is not its name lowered (renamed by hand in the map)
KEY = {'Gate Summit': 'gate-canyon-summit'}
# spawns placed by hand in the map: position and heading (spawn and /tp node both), or the spawn's heading only
# (Myton's new-game spawn faces the depot; its /tp node keeps the line's heading)
SPAWN_AT = {'Vernal': ([44975.47, 1630.65, 29033.42], 0.0)}
SPAWN_ROT = {'Myton': 110.6}
# Car tag colours (punchlist 30, 2026-12-14): one per town, hue families by line, lighter along it: main line reds to
# gold (Wellington to Myton), Tabiona Branch blues, Mountain Home Branch teals, Vernal Sub purples. A new town needs one.
TAG = {'Wellington': 'c0392bff', 'Soldier Summit': 'd35400ff', 'Minnie Maud': 'e67e22ff', 'Harper': 'eb984eff',
       'Dutch': 'dc7633ff', 'Gate Summit': 'b9770eff', 'Gilsonite': '7e5109ff', 'Myton': 'f1c40fff',
       'Theodore': '2471a3ff', 'Tabiona': '3498dbff', 'Hanna': '85c1e9ff', 'Upalco': '117a65ff',
       'Altamont': '16a085ff', 'Mountain Home': '48c9b0ff', 'Moon Lake': 'a3e4d7ff', 'Roosevelt': '7d3c98ff',
       'Fort Duchesne': 'a569bdff', 'Vernal': 'c2185bff', 'Dyer': 'f06292ff'}

def load(key):
    d = json.load(open(os.path.join(TS, LINES[key][0])))
    km, x, z, r = (np.array(d[k], float) for k in ('km', 'x', 'z', 'rail'))
    return km, x, z, r + 0.6

def at_km(key, k):
    km, x, z, r = load(key); return [float(np.interp(k, km, x)), float(np.interp(k, km, r)), float(np.interp(k, km, z))]

def near(key, px, pz):
    km, x, z, r = load(key); i = int(np.argmin(np.hypot(x - px, z - pz))); return [float(x[i]), float(r[i]), float(z[i])], float(km[i])

areas = {}; spawns = {}
def heading(key, pos):
    km, x, z, r = load(key); i = int(np.argmin(np.hypot(x - pos[0], z - pos[2]))); j = min(i + 1, len(x) - 1); i = j - 1
    return round(float(np.degrees(np.arctan2(x[j] - x[i], z[j] - z[i])) % 360), 1)
nodes = {}
def add(aid, name, pos, order, color, key, line, area=True):
    if area: areas['uw-tp-' + aid] = dict(name=name, radius=RADIUS.get(name, a.radius), tagColor=color, position=[round(v, 3) for v in pos], industries={}, order=order)
    if area and name in REPORT: areas['uw-tp-' + aid]['reportStation'] = REPORT[name]
    sp = dict(position=[round(pos[0], 3), round(pos[1] + 1.0, 3), round(pos[2], 3)], rotation=[0.0, heading(line, pos), 0.0])
    if name in SPAWN_AT: sp = dict(position=list(SPAWN_AT[name][0]), rotation=[0.0, SPAWN_AT[name][1], 0.0])
    nodes[aid] = dict(sp)
    if name in SPAWN_ROT: sp['rotation'] = [0.0, SPAWN_ROT[name], 0.0]
    spawns[aid] = sp

def town_key(name): return KEY.get(name, name.lower().replace(' ', '-'))
for k, (name, line, px, pz) in enumerate(TOWNS):
    pos = AT[name] if name in AT else at_km(line, pz) if px is None else near(line, px, pz)[0]
    add(town_key(name), name, pos, 100 + k, TAG[name], None, line)
if a.every > 0:
    for j, (key, (_, label, rng)) in enumerate(LINES.items()):
        km = load(key)[0]; k0, k1 = rng or (km[0], km[-1])
        for k in np.arange(np.ceil(k0 / a.every) * a.every, k1 + 1e-6, a.every):
            if k <= 0: continue
            add(f'{SHORT[key]}-{int(k)}', f'{label} km {int(k)}', at_km(key, k), 0, '', None, key, area=False)

mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8'))
ops = M.setdefault('ops', {}); old = ops.setdefault('areas', {})
kept = {k: v for k, v in old.items() if not k.startswith('uw-tp-')}
for k, v in areas.items():                                   # industries placed in a town's area (Wellington interchange, Dyer mine) stay
    if k in old and old[k].get('industries'): v['industries'] = old[k]['industries']
import re
mine = re.compile(r'^(%s)$|^(%s)-\d+$' % ('|'.join(re.escape(town_key(t[0])) for t in TOWNS), '|'.join(SHORT.values())))
sp_old = M.get('spawns') or {}; sp_kept = {k: v for k, v in sp_old.items() if not mine.match(k)}
for k, v in spawns.items():                                  # keep a spawn's priority (Myton's is the new-game spawn)
    if 'priority' in sp_old.get(k, {}): spawns[k] = {'priority': sp_old[k]['priority'], **v}
print(f'{len(spawns)} spawns ({len(areas)} towns also as areas); kept {len(sp_kept)} other spawns, {len(kept)} other areas')
print('  /tp keys:', ' '.join(spawns))

def merge(old, new, is_mine):
    """old with its own entries replaced by new, in old's order (new ones at the end): a re-run leaves the file as it was."""
    out = {k: (new[k] if k in new else None) if is_mine(k) else v for k, v in old.items()}
    out = {k: v for k, v in out.items() if v is not None}
    for k, v in new.items(): out.setdefault(k, v)
    return out
# /tp lists only the scene's SpawnPoint objects, never the map's spawns (Railroader.dll TeleportCommand: SpawnPoint.All;
# map spawns only pick the default and nearest respawn). But /tp also jumps to any track node by id, so each place is
# also a lone node (no segments) with its key as id: /tp minnie-maud, /tp main-70 (author, 2026-12-11: "still not there").
GN = M['graph']['nodes']
new_areas = merge(old, areas, lambda k: k.startswith('uw-tp-'))
for k, (radius, station) in OTHER.items():
    if k in new_areas: new_areas[k] = {**new_areas[k], 'radius': radius, 'reportStation': station}
for k, v in new_areas.items():
    if 'reportStation' in v and v['reportStation'] not in ops.get('stations', {}): raise SystemExit(f'{k}: no station {v["reportStation"]}')
new_sp = merge(sp_old, spawns, lambda k: bool(mine.match(k)))
new_gn = merge(GN, {k: {'position': v['position'], 'rotation': v['rotation']} for k, v in nodes.items()}, lambda k: bool(mine.match(k)))
changed = [k for d0, d1 in ((old, new_areas), (sp_old, new_sp), (GN, new_gn)) for k in set(d0) | set(d1) if d0.get(k) != d1.get(k)]
print(f'{len(changed)} areas/spawns/nodes would change' + (': ' + ' '.join(sorted(changed)[:40]) if changed else ' (the map matches)'))
if a.dry: raise SystemExit
ops['areas'] = new_areas; M['spawns'] = new_sp; M['graph']['nodes'] = new_gn
import mapio; mapio.dump(M, mp)
print('wrote', mp)
