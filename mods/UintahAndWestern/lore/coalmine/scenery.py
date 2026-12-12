"""Soldier Creek coal mine scenery: the base game's Robinson Gap tipple and mine head, a mine office and a powder house.
usage (from the mod folder): python lore/coalmine/scenery.py [--write]
Writes Map.json objects cm-* (folder Fcm) and replaces only those. src/Progression.cs keeps them hidden until the mine
milestone is complete (its "works" feature lists them in mapObjectsEnableOnUnlock): the key list is MAP_OBJECTS there.

No camp (author, 2026-12-12): modellers assume it's nearby, off the scene.

Placement, from the base game's own (nc-bryson-terrain, the Alarka Jct coal loader `aj-coal-loader-mine`, checked
2026-12-12): rr/robinson-mine's origin sits on its track's centreline at the node's height, yaw along the track. Its
mesh spans local x -4.2..12.4, z -12.8..10.0, 15.4 m high: the chutes reach 4 m over the track and the building stands on
+x, on a 7 x 20 m foundation at x +7.5 (scenery-structures02 Definitions.json, mesh bounds from the bundle). Here it is
turned to face back down the spur (yaw = spur bearing + 180), so its building stands on the uphill north side against the
draw wall and tipple track 2, on the south, stays clear. rr/robinson-mine-head (x -6.6..14.0, z -9.6..10.7, 12 m; a
12 x 18 m foundation and an 8 x 15 m lean-to at x +10) stands at the head of the draw past track 1's end, its pad cut into
the face a few metres above the tipple track.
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
t1 = np.array(next(t for t in plan['tracks'] if t['name'] == 'Mine spur (tipple track 1)')['points'])
d1 = np.r_[0, np.cumsum(np.hypot(*np.diff(t1, axis=0).T))]
B = math.degrees(math.atan2(*(t1[-1] - t1[0]))) % 360          # the spur's bearing (straight)
PRE = 'C:/Users/dibuj/dev/uw-terrain-precarve'
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
cm_nodes = [n['position'] for k, n in N.items() if k.startswith('N-yd-cm-')]
if not cm_nodes: sys.exit('no N-yd-cm-* nodes: run tools/yard_to_map.py --site cm --write first')

def at(s, off):
    """World x, z at s metres along track 1 and off metres to its right (negative: left)."""
    x, z = np.interp(s, d1, t1[:, 0]), np.interp(s, d1, t1[:, 1]); r = math.radians(B)
    return float(x + off * math.cos(r)), float(z - off * math.sin(r))
def node_y(x, z):
    """The laid track's node height nearest (x, z) (yard_to_map's frame; the base map seats the tipple at it)."""
    return min(cm_nodes, key=lambda p: math.hypot(p[0] - x, p[2] - z))[1]
def ground(x, z): return float(TER.height(x, z))

S_TIPPLE = 230.0                 # tipple origin, m along track 1 (spans 190-260 load under it)
S_HEAD, HEAD_LIFT = 292.0, 3.0   # mine head past track 1's end (275 m), on a bench this far above the tipple track
objs = []
def prop(key, ident, x, z, y, yaw):
    objs.append((PREFIX + key, {'kind': 'Prop', 'identifier': ident, 'position': [round(x, 3), round(y, 3), round(z, 3)],
                                'rotation': [0.0, round(yaw % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': FOLDER}))

x, z = at(S_TIPPLE, 0.0); y_trk = node_y(x, z)
prop('tipple', 'rr/robinson-mine', x, z, y_trk, B + 180.0)
x, z = at(S_HEAD, 0.0); prop('mine-head', 'rr/robinson-mine-head', x, z, y_trk + HEAD_LIFT, B)
# mine office (the base game's coal dealer's office, front -z) on the north bank beside the spur, facing it: a 2.4 m cut
# (the south side falls away 4-10 m to the draw floor, and track 2 runs there from 167 m)
x, z = at(110.0, -8.0); prop('office', 'rr/coal-dealer-shed', x, z, y_trk, B - 90.0)          # front (-z) toward the track
# powder house (the base game's utility shed, front -z), well away up the draw's south side, facing the track
x, z = at(262.0, 26.0); prop('powder-house', 'rr/utility-shed', x, z, ground(x, z), B + 90.0)

for k, o in objs:
    x, y, z = o['position']; g = ground(x, z)
    print(f"{k:18s} {o['identifier']:24s} ({x:.1f}, {z:.1f}) y {y:.2f} (pre-carve ground {g:.1f}, {g - y:+.1f}) yaw {o['rotation'][1]:.1f}")
print('MAP_OBJECTS = { ' + ', '.join(f'"{k}"' for k, _ in objs) + ' }')

if '--write' in sys.argv:
    M = json.load(open(mp, encoding='utf-8'))             # fresh, just before writing (other sessions write it too)
    M['objects'] = {k: v for k, v in M['objects'].items() if not k.startswith(PREFIX)}
    M['objects'].update(dict(objs))
    M.setdefault('folders', {})[FOLDER] = {'name': 'Soldier Creek Mine'}
    tmp = mp + '.tmp'; json.dump(M, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, mp)
    print(f'{mp}: wrote {len(objs)} objects')
