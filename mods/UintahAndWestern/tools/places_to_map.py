"""Named places for the game's teleport list (author, 2026-12-10: "can we add named places so I can
teleport"): towns at their surveyed points and a milepost every --every km on the main line and each
branch. /tp reads the map's spawns (Map.json "spawns": key -> position, rotation; Railroader.dll
TeleportCommand), so every place is a spawn, and a lone track node with its key as id (what /tp actually finds), keyed for typing (/tp vernal, /tp main-70). The towns are
also areas (ops.areas, ids uw-tp-*), which name them on the map. Only this tool's spawns (towns and
<line>-NNN) and uw-tp-* areas are replaced; any other spawn or area (the yards') is kept.

Positions are on the line's rail (+0.6 m, the map's lift), from the line JSONs: the main line from
lore/terrain-survey/mainline.json, the branches from lore/terrain-survey/branches/<key>.json.

usage: python tools/places_to_map.py [--every 10] [--dry]
"""
import argparse, json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TS = os.path.join(ROOT, 'lore', 'terrain-survey')
ap = argparse.ArgumentParser()
ap.add_argument('--every', type=float, default=10.0, help='a milepost every this many km on each line (0: none)')
ap.add_argument('--radius', type=float, default=150.0, help='area radius (m); small, so cars are not filed under a milepost far off')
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
AT = {'Myton': [-20.3, 1549.6, -55.22]}
RADIUS = {'Myton': 550.0}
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
def add(aid, name, pos, order, color, key, line, area=True):
    if area: areas['uw-tp-' + aid] = dict(name=name, radius=RADIUS.get(name, a.radius), tagColor=color, position=[round(v, 3) for v in pos], industries={}, order=order)
    spawns[aid] = dict(position=[round(pos[0], 3), round(pos[1] + 1.0, 3), round(pos[2], 3)], rotation=[0.0, heading(line, pos), 0.0])

for k, (name, line, px, pz) in enumerate(TOWNS):
    pos = AT[name] if name in AT else at_km(line, pz) if px is None else near(line, px, pz)[0]
    add(name.lower().replace(' ', '-'), name, pos, 100 + k, TAG[name], None, line)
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
mine = re.compile(r'^(%s)$|^(%s)-\d+$' % ('|'.join(re.escape(t[0].lower().replace(' ', '-')) for t in TOWNS), '|'.join(SHORT.values())))
sp_old = M.get('spawns') or {}; sp_kept = {k: v for k, v in sp_old.items() if not mine.match(k)}
for k, v in spawns.items():                                  # keep a spawn's priority (Myton's is the new-game spawn)
    if 'priority' in sp_old.get(k, {}): spawns[k] = {'priority': sp_old[k]['priority'], **v}
print(f'{len(spawns)} spawns ({len(areas)} towns also as areas); kept {len(sp_kept)} other spawns, {len(kept)} other areas')
print('  /tp keys:', ' '.join(spawns))
if a.dry: raise SystemExit
ops['areas'] = {**kept, **areas}; M['spawns'] = {**sp_kept, **spawns}
# /tp lists only the scene's SpawnPoint objects, never the map's spawns (Railroader.dll TeleportCommand: SpawnPoint.All;
# map spawns only pick the default and nearest respawn). But /tp also jumps to any track node by id, so each place is
# also a lone node (no segments) with its key as id: /tp minnie-maud, /tp main-70 (author, 2026-12-11: "still not there").
GN = M['graph']['nodes']
for k in [k for k in GN if mine.match(k)]: del GN[k]
for k, v in spawns.items(): GN[k] = {'position': v['position'], 'rotation': v['rotation']}
json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2)
print('wrote', mp)
