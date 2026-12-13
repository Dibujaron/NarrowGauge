"""Nine Mile gravel pit scenery: the loading bin over the lead's end, trucks and conveyors working the tiers, a scale and
the pit office at the ramp head, gravel piles, and the section house at the camp.
usage (from the mod folder): python lore/ninemile/scenery.py [--write]
Writes Map.json objects nm-* (folder Fnm) and replaces only those. The pit is open from the start: nothing hidden.
Run after tools/pit_dig.py and tools/yard_to_map.py --site nm (props sit on the dug ground and the laid track).

Props (author, 2026-12-13: "put some equipment here; loaders, trucks"): the base game's own where it has them, sizes
from the scenery-structures02 bundle (x across, z along, metres): rr/stone-hopper 10.8 x 19.0, 17.6 m high, a bin
over two tracks (legs at its sides and centre, track centres 2.6 m either side: here the lead and track 2, laid
parallel 5.2 m apart for it); rr/small-dump-truck
2.4 x 5.8; rr/portable-conveyor 1.9 x 6.4; rr/small-truck-scale 3.0 x 7.6; rr/linemen-tool-shed 4.6 x 8.0 (the pit
office). RTM's gravel yard pile (rtm.mow.platform-blocks), the Rex tractor, and the WP&Y section house for the camp.
No steam shovel exists in either set.
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt, terrain_paths as tp

PREFIX, FOLDER = 'nm-', 'Fnm'
mp = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); N, S = M['graph']['nodes'], M['graph']['segments']
plan = json.load(open(os.path.join(HERE, 'plan.json')))
TR = {t['name']: np.array(t['points']) for t in plan['tracks']}
TER = rt.Terrain(tp.PRECARVE)
nm_nodes = np.array([n['position'] for k, n in N.items() if k.startswith('N-yd-nm-')])
if not len(nm_nodes): sys.exit('no N-yd-nm-* nodes: run tools/yard_to_map.py --site nm --write first')
lead = TR['Pit lead (loading track 1)']
dl = np.r_[0, np.cumsum(np.hypot(*np.diff(lead, axis=0).T))]

def at(s, off, P=lead):
    """World x, z and bearing at s m along a track (default the lead; beyond its end, straight on) and off m to its
    right (negative: left)."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    i = min(max(np.searchsorted(d, s) - 1, 0), len(P) - 2)
    b = math.atan2(*(P[i + 1] - P[i])); x, z = P[i] + (s - d[i]) * np.array([math.sin(b), math.cos(b)])
    return float(x + off * math.cos(b)), float(z - off * math.sin(b)), math.degrees(b) % 360
def ground(x, z): return float(TER.height(x, z))
def node_y(x, z): return float(nm_nodes[np.argmin(np.hypot(nm_nodes[:, 0] - x, nm_nodes[:, 2] - z)), 1])

# every rail near the pit (the pit's tracks and the main), for the clearance check
rails = [np.array(t['points']) for t in plan['tracks']]
ml = np.array([N[k]['position'] for k in N if k.startswith('N-ml-')]); ml = ml[np.hypot(ml[:, 0] - lead[0, 0], ml[:, 2] - lead[0, 1]) < 900]
rails.append(ml[:, [0, 2]])
def track_dist(x, z):
    out = 1e9
    for A in rails:
        for p0, p1 in zip(A[:-1], A[1:]):
            v = p1 - p0; t = np.clip(np.dot((x, z) - p0, v) / max(np.dot(v, v), 1e-9), 0, 1)
            out = min(out, float(np.hypot(*((x, z) - (p0 + t * v)))))
    return out

def spot(x, z, h, clear, r=30.0):
    """The nearest point to (x, z) on level ground at h (within 0.3 m over a 3 m disc) at least `clear` m from every
    track: props go on the floors and the bench, not on a step or the face."""
    for rad in np.arange(0.0, r, 1.0):
        for a_ in np.arange(0, 360, 15 if rad else 360):
            px, pz = x + rad * math.sin(math.radians(a_)), z + rad * math.cos(math.radians(a_))
            if all(abs(ground(px + dx, pz + dz) - h) < 0.3 for dx, dz in ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3))) \
                    and track_dist(px, pz) >= clear:
                return px, pz
    sys.exit(f'no level spot at {h:.1f} near ({x:.0f}, {z:.0f})')

objs, checks = [], []
def prop(key, ident, x, z, y, yaw, clear=None, pitch=0.0):
    """clear: the least distance this prop's centre may come to a track centreline (None: astride a track)."""
    objs.append((PREFIX + key, {'kind': 'Prop', 'identifier': ident, 'position': [round(x, 3), round(y, 3), round(z, 3)],
                                'rotation': [round(pitch % 360, 3), round(yaw % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': FOLDER}))
    if clear is not None: checks.append((PREFIX + key, x, z, clear))

pit = {q['name']: q for q in plan['pit']['parts']}
HOLE, MID, UP, BENCH = (pit[k]['h'] for k in ('old hole', 'middle tier', 'upper tier', 'track bench'))

# the loading bin over the lead and track 2 (the plan's feature); the trucks come up the ramp road onto the bench beside it
BIN = next(f for f in plan['features'] if f['name'].startswith('Loading bin'))
x, z, b = BIN['x'], BIN['z'], BIN['bearing']; prop('loading-bin', 'rr/stone-hopper', x, z, node_y(x, z), b)   # at the node's height, as the base map seats its tipples
x, z, b = at(335.0, -30.0); x, z = spot(x, z, BENCH, 8); prop('pile-bench', 'rtm.mow.platform-blocks/gravel-yard-pile', x, z, ground(x, z), b + 20, clear=8)
# the ramp head: scale and pit office on the bench beside it
rr_ = plan['pit']['parts']; ramp = next(q for q in rr_ if q['name'] == 'ramp road')['line']
(x0, z0, _), (xa, za, _), (xb, zb, _) = ramp[0], ramp[1], ramp[-1]; rb = math.degrees(math.atan2(xb - xa, zb - za)) % 360
ux, uz = (xb - xa) / math.hypot(xb - xa, zb - za), (zb - za) / math.hypot(xb - xa, zb - za)
# the scale on the ramp road's level run onto the bench, the pit office beside it (on the side away from the tracks)
x, z = (x0 + xa) / 2, (z0 + za) / 2; b = math.degrees(math.atan2(xa - x0, za - z0)) % 360; prop('truck-scale', 'rr/small-truck-scale', x, z, BENCH, b, clear=6)
x, z = spot(x - 9 * math.cos(math.radians(b)), z + 9 * math.sin(math.radians(b)), BENCH, 7); prop('pit-office', 'rr/linemen-tool-shed', x, z, BENCH, b + 90, clear=7)
x, z = xa + ux * 30, za + uz * 30; prop('truck-ramp', 'rr/small-dump-truck', x, z, BENCH + (HOLE - BENCH) * 30 / math.hypot(xb - xa, zb - za), rb, clear=6,
     pitch=math.degrees(math.atan((BENCH - HOLE) / math.hypot(xb - xa, zb - za))))   # nose down the ramp
# the old hole: trucks loading at a portable conveyor at the face, a pile
x, z, b = at(300.0, -118.0); x, z = spot(x, z, HOLE, 10); prop('conveyor-hole', 'rr/portable-conveyor', x, z, HOLE, b - 60, clear=10)
x, z, b = at(306.0, -108.0); x, z = spot(x, z, HOLE, 10); prop('truck-hole-1', 'rr/small-dump-truck', x, z, HOLE, b - 60, clear=10)
x, z, b = at(322.0, -96.0); x, z = spot(x, z, HOLE, 10); prop('truck-hole-2', 'rr/small-dump-truck', x, z, HOLE, b + 145, clear=10)
x, z, b = at(336.0, -122.0); x, z = spot(x, z, HOLE, 10); prop('pile-hole', 'rtm.mow.platform-blocks/gravel-yard-pile', x, z, HOLE, b + 75, clear=10)
# the middle tier: a conveyor and a truck at its face
x, z, b = at(420.0, -200.0); x, z = spot(x, z, MID, 10); prop('conveyor-mid', 'rr/portable-conveyor', x, z, MID, b - 40, clear=10)
x, z, b = at(410.0, -190.0); x, z = spot(x, z, MID, 10); prop('truck-mid', 'rr/small-dump-truck', x, z, MID, b + 140, clear=10)
# the upper tier, newest: the tractor stripping overburden at its head
x, z, b = at(500.0, -244.0); x, z = spot(x, z, UP, 10); prop('tractor-upper', 'rtm.mow.rex-buildings/rex-tractor', x, z, UP, b - 20, clear=10)
# the camp: the section house between the runaround and the main
x, z, b = at(160.0, 25.0); prop('section-house', 'rtm.mow.nick-building-pack/wp-y-section-house', x, z, ground(x, z), b - 90, clear=9)

bad = 0
for k, x, z, c in checks:
    d = track_dist(x, z)
    if d < c: print(f'TOO CLOSE: {k} {d:.1f} m from a track (wants {c})'); bad += 1
for k, o in objs:
    x, y, z = o['position']; g = ground(x, z)
    print(f"{k:18s} {o['identifier']:46s} ({x:.1f}, {z:.1f}) y {y:.2f} (ground {g - y:+.1f}) yaw {o['rotation'][1]:.0f}")
# the bin is over the lead and track 2: each 2.6 m from its centre the whole length of it, every other track clear of
# its 5.4 m half-width plus a car's 1.4 m
def seg_d(A, x, z): return min(float(np.hypot(*((x, z) - (p0 + np.clip(np.dot((x, z) - p0, p1 - p0) / np.dot(p1 - p0, p1 - p0), 0, 1) * (p1 - p0)))))
                                for p0, p1 in zip(A[:-1], A[1:]))
bx, bz, bb = BIN['x'], BIN['z'], math.radians(BIN['bearing'])
for t in plan['tracks']:
    A = np.array(t['points']); ds = [seg_d(A, bx + e * math.sin(bb), bz + e * math.cos(bb)) for e in (-9.5, 0, 9.5)]
    if t['name'].startswith(('Pit lead', 'Loading track 2')):
        print(f"bin over {t['name']}: {' '.join(f'{d:.2f}' for d in ds)} m from its centreline"); bad += max(abs(d - 2.6) for d in ds) > 0.15
    elif min(ds) < 6.8: print(f"TOO CLOSE: bin {min(ds):.1f} m from {t['name']}"); bad += 1
if bad: sys.exit(f'{bad} problems')

if '--write' in sys.argv:
    M = json.load(open(mp, encoding='utf-8'))             # fresh, just before writing (other sessions write it too)
    M['objects'] = {k: v for k, v in M['objects'].items() if not k.startswith(PREFIX)}
    M['objects'].update(dict(objs))
    M.setdefault('folders', {})[FOLDER] = {'name': 'Nine Mile Gravel Pit'}
    tmp = mp + '.tmp'; json.dump(M, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, mp)
    print(f'{mp}: wrote {len(objs)} objects')
