"""Dyer scenery: Mount Royal Copper's concentrator over the ore track, the supply house on the supplies track, and the
mine portal up the hill (punchlist item 11). Western Structures models (mods/WesternStructures/blender/dyer.py).
usage (from the mod folder): python lore/dyer/scenery.py [--write]
Writes Map.json objects dy-* (folder Fdy) and replaces only those. The camp is lore/linetowns (lt-dy-*).

The models stand on the ~30% side hill uphill (left) of the terminal tracks, their walls and footings running 7 m
below their floors so the slope buries them: no terrain edits. Placement:
- ws-dyer-mill: origin at the ore track's rail head on its centreline, yaw = the track's bearing: the mill climbs
  toward the prop's -X, which is the left of the track (uphill). Its tier floors were fitted to the ground here (the
  cut's toe 2-3 m off, 1:1 to 10 m, then ~28%). At s 160 of the ore track, past the supplies track's end, inside the
  ore bins' span (35-218 m).
- ws-dyer-supply: origin at rail head on the supplies track, mid-span (30-92 m), same yaw: the house on the left in
  the cut, its dock on the track.
- ws-dyer-portal: the adit's collar at the end of the 2 ft mine line (mineline.py, real game track from the adit into
  the mill's head house; until 2026-12-14 the model carried its own overgrown trestle and ore house), origin at the
  line's rail head, yaw = the line's bearing into the hill (the adit runs toward the prop's +Z).
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt

PREFIX, FOLDER = 'dy-', 'Fdy'
mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']
plan = json.load(open(os.path.join(HERE, 'plan.json')))
TER = rt.Terrain(os.path.join(ROOT, 'Terrain'))           # the carved tiles: where they will stand
NODES = {k: np.array(v['position']) for k, v in N.items() if k.startswith('N-yd-dy-')}
if not NODES: sys.exit('no N-yd-dy-* nodes: run tools/yard_to_map.py --site dy --write first')
NP = np.array(list(NODES.values()))

def track(name): return next(t for t in plan['tracks'] if t['name'].startswith(name))
def at(t, s):
    P = np.array(t['points']); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    i = int(np.clip(np.searchsorted(d, s), 1, len(P) - 1)); u = P[i] - P[i - 1]
    x, z = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
    return float(x), float(z), math.degrees(math.atan2(u[0], u[1])) % 360
def rail(x, z):
    """Rail-head height at (x, z): inverse-distance blend of the two nearest site nodes."""
    e = np.hypot(NP[:, 0] - x, NP[:, 2] - z); j = np.argsort(e)[:2]; w = 1 / np.maximum(e[j], 0.1)
    return float((NP[j, 1] * w).sum() / w.sum())
def ground(x, z): return float(TER.height(x, z))

objs = []
def prop(key, ident, x, z, y, yaw):
    objs.append((PREFIX + key, {'kind': 'Prop', 'identifier': ident, 'position': [round(x, 3), round(y, 3), round(z, 3)],
                                'rotation': [0.0, round(yaw % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': FOLDER}))

x, z, b = at(track('Ore track'), 160.0); prop('mill', 'dibujaron/ws-dyer-mill', x, z, rail(x, z), b)
x, z, b = at(track('Supplies track'), 61.0); prop('supply-house', 'dibujaron/ws-dyer-supply', x, z, rail(x, z), b)
# the portal house at the 2 ft mine line's end (mineline.json, lore/dyer/mineline.py): its origin at the adit's
# bulkhead, 2.2 m short of the track's end; the house runs back down the line over the end of the portal cut
pt = json.load(open(os.path.join(HERE, 'mineline.json')))['portal']
px, pz = pt['x'], pt['z']
prop('portal', 'dibujaron/ws-dyer-portal', px, pz, pt['y'], pt['bearing'])

# report: the ground under each model's key points, against its floors (positive: ground above)
def local(o, lx, lz):
    """World (x, z) of a point at the prop's local (x, z) (Unity: +x right of yaw, +z along it)."""
    x0, _, z0 = o['position']; r = math.radians(o['rotation'][1])
    return x0 + lx * math.cos(r) + lz * math.sin(r), z0 - lx * math.sin(r) + lz * math.cos(r)
for k, o in objs:
    y0 = o['position'][1]
    print(f"{k:14s} {o['identifier']:26s} ({o['position'][0]:.1f}, {o['position'][2]:.1f}) y {y0:.2f} yaw {o['rotation'][1]:.1f}")
    checks = {'dy-mill': [('bin front', -2.6, 0, 0.6), ('tier 1 front', -9, 0, 7.6), ('tier 2 front', -19, 0, 10.3), ('tier 3 front', -29, 0, 13.0),
                          ('tier 4 front', -39, 0, 15.8), ('head house', -49, 0, 18.6), ('mine line door', -54, 10.6, 18.6),
                          ('tier 1 front, -Z end', -9, -15, 7.6), ('tier 1 front, +Z end', -9, 15, 7.6), ('head house +Z', -49, 10, 18.6)],
              'dy-supply-house': [('dock face', -2.4, 0, 1.1), ('back wall', -9.4, 0, 7.0), ('back, ends', -9.4, 9, 7.0)],
              'dy-portal': [('bulkhead', 0, 0, 0), ('back wall', 0, 3.4, 0), ('back corner', -3, 3.4, 0), ('back corner', 3, 3.4, 0),
                            ('front door', 0, -10.8, 0), ('front corner', -3, -10.8, 0), ('front corner', 3, -10.8, 0), ('mid side', -3, -5, 0), ('mid side', 3, -5, 0)]}[k]
    for name, lx, lz, fl in checks:
        gx, gz = local(o, lx, lz); g = ground(gx, gz) - y0
        print(f"    {name:22s} ground {g:+6.1f} m vs floor {fl:+5.1f} ({'buried' if g > fl + 0.3 else 'floating' if g < fl - 7 else 'ok'})")

if '--write' in sys.argv:
    # the portal house's pad for tools/roadbed.py (a flat floor under it, the hill back at its back and sides; its
    # floor 0.30 m under the rail, as the mine line's carve: roadbed.py BELOW). Rerun roadbed.py --only 'rail-yd-dm-*'.
    pp = os.path.join(HERE, '..', 'terrain-survey', 'pads.json')
    pads = json.load(open(pp)) if os.path.exists(pp) else {}
    pads[PREFIX + 'portal'] = {'x': px, 'z': pz, 'bearing': pt['bearing'], 'floor': round(pt['y'] - 0.30, 3),
                               'back': 3.8, 'front': 10.8, 'half': 3.7, 'face': 4.0}   # the house's footprint and a grid cell (~2 m) more at its sides (the back's corners are in the closed space behind the bulkhead); a rock face, so its floor is flat to the walls
    json.dump(pads, open(pp, 'w'), indent=1)
    M = json.load(open(mp, encoding='utf-8'))             # fresh, just before writing (other sessions write it too)
    M['objects'] = {k: v for k, v in M['objects'].items() if not k.startswith(PREFIX)}
    M['objects'].update(dict(objs))
    M.setdefault('folders', {})[FOLDER] = {'name': 'Dyer (Mount Royal Copper)'}
    tmp = mp + '.tmp'; json.dump(M, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, mp)
    print(f'{mp}: wrote {len(objs)} objects')
