"""Tavaputs No. 2 (the Soldier Creek coal mine) scenery: the base game's Robinson Gap tipple and mine head, a supply house, a mine office and a
powder house.
usage (from the mod folder): python lore/coalmine/scenery.py [--write]
Writes Map.json objects cm-* (folder Fcm) and replaces only those. src/Progression.cs keeps them hidden until the mine
milestone is complete (its "works" feature lists them in mapObjectsEnableOnUnlock): the key list is MAP_OBJECTS there.

No camp (author, 2026-12-12): modellers assume it's nearby, off the scene.

Placement, from the base game's own (nc-bryson-terrain, checked 2026-12-12/13):
- rr/robinson-mine (the Alarka Jct coal loader `aj-coal-loader-mine`): origin on its track's centreline at the node's
  height, yaw along the track. Mesh x -4.2..12.4, z -12.8..10.0, 15.4 m high: the chutes reach 4 m over the track, the
  building stands on +x (7 x 20 m foundation at x +7.5). The base map has a second track at x -5.1, under the overhang.
  Here: on track 1's curve at the bend (layout v2), building on the inside (north), against the draw's north side.
- rr/engine-supply-house (`al-engine-supply-house`): mesh x +-3.07, z -11.89..12.85, origin at floor level; the base map
  puts its track 7.6 m off, parallel. Here: in line past the supplies stub's bumper, on a pad (2026-12-13).
- rr/robinson-mine-head (x -6.6..14.0, z -9.6..10.7, 12 m; no base placement): on its own pad (plan.json "pit",
  tools/pit_dig.py) at the ground line under track 1's end, its near face 6 m past the rails' end.
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt

PREFIX, FOLDER = 'cm-', 'Fcm'
mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']
plan = json.load(open(os.path.join(HERE, 'plan.json')))
T1 = next(t for t in plan['tracks'] if t['name'] == 'Mine spur (tipple track 1)')
TS = next(t for t in plan['tracks'] if t['name'] == 'Supplies track')
PF = np.array(T1['profile'])                                   # track 1's node heights by distance (yard_to_map "profile")
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRE = _tp.PRECARVE
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
if not any(k.startswith('N-yd-cm-') for k in N): sys.exit('no N-yd-cm-* nodes: run tools/yard_to_map.py --site cm --write first')

def along(track):
    P = np.array(track['points']); return P, np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
def at(track, s, off):
    """World x, z and bearing at s metres along a plan track and off metres to its right (negative: left); past the end
    it runs on along the last bearing."""
    P, d = along(track); i = int(np.clip(np.searchsorted(d, s) - 1, 0, len(P) - 2)); t = (s - d[i]) / max(d[i + 1] - d[i], 1e-9)
    x, z = P[i] + t * (P[i + 1] - P[i]); b = math.degrees(math.atan2(*(P[i + 1] - P[i]))) % 360; r = math.radians(b)
    return float(x + off * math.cos(r)), float(z - off * math.sin(r)), b
def y1(s): return float(np.interp(s, PF[:, 0], PF[:, 1]))      # track 1's node height at s
def ground(x, z): return float(TER.height(x, z))

F = {f['name'].split(' (')[0]: f for f in plan['features']}
L1 = along(T1)[1][-1]
S_TIPPLE = 230.0 + 100.0 * math.radians(32.0) / 2              # plan.py: mid-curve (S_CURVE + R * |TURN| / 2)
S_HEAD = L1 + 15.6                                             # plan.py S_HEAD
H_PAD = plan['pit']['parts'][0]['h']
objs = []
def prop(key, ident, x, z, y, yaw):
    objs.append((PREFIX + key, {'kind': 'Prop', 'identifier': ident, 'position': [round(x, 3), round(y, 3), round(z, 3)],
                                'rotation': [0.0, round(yaw % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': FOLDER}))

x, z, b = at(T1, S_TIPPLE, 0.0); prop('tipple', 'rr/robinson-mine', x, z, y1(S_TIPPLE), b + 180.0)   # building +x: left (north)
x, z, b = at(T1, S_HEAD, 0.0); prop('mine-head', 'rr/robinson-mine-head', x, z, H_PAD, b)
# supply house and mine office on their pad past the one-car supplies stub's bumper, on the old stub's line (plan.py
# features: author, 2026-12-13, the house where the track was), the house's long axis (z) along the track, the office's
# front (-z) facing track 1
H_SUP = plan['pit']['parts'][1]['h']
for key, ident, yaw_off in (('supply-house', 'rr/engine-supply-house', 0.0), ('office', 'rr/coal-dealer-shed', -90.0)):
    f = F['Supply house' if key == 'supply-house' else 'Mine office']
    prop(key, ident, f['x'], f['z'], H_SUP, f['bearing'] + yaw_off)
# powder house (the base game's utility shed, front -z), well away up the draw's south side, facing the track
x, z, b = at(T1, 300.0, 24.0); prop('powder-house', 'rr/utility-shed', x, z, ground(x, z), b + 90.0)

for k, o in objs:
    x, y, z = o['position']; g = ground(x, z)
    print(f"{k:18s} {o['identifier']:24s} ({x:.1f}, {z:.1f}) y {y:.2f} (pre-carve ground {g:.1f}, {g - y:+.1f}) yaw {o['rotation'][1]:.1f}")
print('MAP_OBJECTS = { ' + ', '.join(f'"{k}"' for k, _ in objs) + ' }')

if '--write' in sys.argv:
    M = json.load(open(mp, encoding='utf-8'))             # fresh, just before writing (other sessions write it too)
    M['objects'] = {k: v for k, v in M['objects'].items() if not k.startswith(PREFIX)}
    M['objects'].update(dict(objs))
    M.setdefault('folders', {})[FOLDER] = {'name': 'Tavaputs No. 2'}
    import mapio; mapio.dump(M, mp)
    print(f'{mp}: wrote {len(objs)} objects')
