"""Wellington, the town: streets, the union depot and its platforms, and the civilian town around Main Street.
usage (from the mod folder): python lore/wellington/town/town.py [--write]
Checks the layout against the track, draws town.jpg, and with --write puts it into Data/Map.json as objects 'we-town-*'
(folders Wellington / Streets, Depot, Town). Tools: tools/scenery.py; prop footprints and fronts: tools/props.json.

The streets follow the real town's grid (OSM, osm-streets.json): Mormon blocks about 132 m, Main Street east-west,
numbered streets 100 East ... 400 East, 100 and 200 North. The 3 ft main comes down the line of Center Street, so the
town grows east of it. Main Street's west end bends north of the wye's west leg and the tail to the depot square
(plan.py), and a plank crossing leads from the square over the tail and the station track to the island platform.
Streets are dirt (the road builtin without its mesh). Era about 1900-1925: a Mormon farm town grown into an interchange
town, with a brick commercial block and frame false fronts on Main Street, houses on big lots with barns behind.
"""
import sys, os, json, math, argparse, random
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Scene, unit, rot, brg, CATALOG

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()

plan = json.load(open(os.path.join(HERE, '..', 'plan.json')))
A = np.array(plan['frame']['A']); BRG = plan['frame']['bearing']
U = unit(BRG); RT = np.array([U[1], -U[0]])                   # along the Rio Grande; to its right (south)
def P(s, off=0.0): return A + s * U + off * RT                # plan.py's frame: off < 0 is north, the town side

S = Scene('we-town', box=(-58000, -72700, -56500, -71900))   # north edge past 300 North's back lots: creek points load only 100 m beyond it (2026-12-13, a barn in the creek)
N_ = 'rtm.mow.nick-building-pack/'; T_ = 'rtm.mow.terrahs-city-structures/'

# ---- streets ------------------------------------------------------------------------------------------------------
def zM(x): return -72442.4 + (x + 57190) * 0.0052              # Main Street's line (OSM)
X100W, X200W, X100E, X200E, X300E, X400E = -57321.0, -57436.0, -57059.0, -56926.5, -56795.0, -56667.0
Z100N, Z200N, Z300N = -72307.0, -72175.0, -72045.0
S.street('square', 'Depot square', [P(651, -67.5), P(701, -67.5)], 25.0, folder='Depot', plaza=True)
S.street('crossing', 'Depot crossing', [P(672, -58.0), P(672, -36.3)], 6.0, folder='Depot', ends=(0.0, 1.0))
S.street('main', 'Main Street', [P(698, -67.5), P(735, -67.5), (-57320, zM(-57320)), (-56450, zM(-56450))], 12.0)
# 200 West from the square's north side, at the real street's line
s_ = np.arange(640, 720, 0.1); x_ = np.array([P(v, -79.0)[0] for v in s_]); s200w = s_[np.argmin(abs(x_ - X200W))]
S.street('200w', '200 West', [(X200W, P(s200w, -79.0)[1]), (X200W, Z200N)], 8.0)
S.street('100w', '100 West', [(X100W, zM(X100W)), (X100W, Z200N)], 8.0)
# ---- the creek at the east end (creek-006, from the bench down to the Price River) ------------------------------------
# It comes down the line of 300 East and turns east just north of Main Street. 300 East follows its west bank instead
# of the grid; 200 and 300 North end at 300 East; 100 North and 400 East cross it on timber bridges.
_ck = S.creek_line(z0=-72345, z1=-72020); _ck = _ck[np.argsort(_ck[:, 1])]          # south to north
_cd = np.gradient(_ck[:, :2], axis=0); _cd /= np.hypot(*_cd.T)[:, None]
_cn = np.c_[-_cd[:, 1], _cd[:, 0]]                                                  # left of northward = west
OFF300 = 14.0                                                                       # bed band 8.6 m + half the street + 1.4 m
_bank = _ck[:, :2] + _cn * OFF300
_bank = _bank[::12]
def x300(z): return float(np.interp(z, _bank[:, 1], _bank[:, 0]))
def creek_x(z): return float(np.interp(z, _ck[:, 1], _ck[:, 0]))
def creek_z(x):
    c = S.creek_line(x0=x - 30, x1=x + 30); c = c[np.argsort(c[:, 0])]; return float(np.interp(x, c[:, 0], c[:, 1]))
X300E = x300(-72330.0)                                                              # its straight south of the bend
S.street('200n', '200 North', [(X200W, Z200N), (x300(Z200N), Z200N)], 8.0, ends=(2.0, 0.0))
# Center Street: the 3 ft main comes straight down it from 200 North to Main Street, and the street runs with it, the
# junction switch included (street running: the surface follows the rails). South of Main the main curves off to the strip.
def xC(z): return -57189.8 + (z + 72190.0) * (-31.2 / 244.7)   # the main's straight (nodes -0131 and -0139)
S.street('center', 'Center Street', [(xC(Z200N), Z200N), (xC(-72442.4), -72442.4)], 12.0, running=True)
# 100 North meets Center Street from both sides on the grid line, at the wye switch (points at z -72287, frog about
# -72305): the switch lies in the street, as on any street-running line
BR = 7.0                                                                            # half a bridge (Western Structures road-bridge-14, 14 m)
S.street('100n', '100 North', [(xC(Z100N) + 6.0, Z100N), (creek_x(Z100N) - BR, Z100N)], 8.0)
S.street('100n-e', '100 North', [(creek_x(Z100N) + BR, Z100N), (X400E, Z100N)], 8.0, ends=(0.0, 2.0))
Z100NW = Z100N
S.street('100nw', 'West 100 North', [(-57585.0, Z100NW), (xC(Z100NW) - 6.0, Z100NW)], 8.0)
# Smelter Road (2026-12-12): on west from West 100 North to the Mount Royal smelter (../smelter/), along the flat between
# the bench toe and the Rio Grande (ground 1654-1656 m), north of the 3 ft tail and the Rio Grande, crossing no track.
S.street('smelter', 'Smelter Road', [(-57925.0, -72232.0), (-57860.0, -72252.0), (-57760.0, -72280.0), (-57660.0, -72302.0),
                                      (-57585.0, Z100NW)], 8.0, ends=(2.0, 0.0))
# 300 North: the houses' town north of 200 North, east of the main (west of it the bench rises)
S.street('300n', '300 North', [(xC(Z300N) + 22.0, Z300N), (x300(Z300N), Z300N)], 8.0, ends=(2.0, 0.0))
# Wye Street: the wye's west leg, street running from the switch to Main Street. It is the short way from the depot
# square to 100 North and the town north of Main, so the street follows the track that already goes that way.
def leg_polyline(chain):
    Nd = S.M['graph']['nodes']; Sg = S.M['graph']['segments']; out = []
    for a_, b_ in zip(chain[:-1], chain[1:]):
        k = next(k for k, v in Sg.items() if {v['a'], v['b']} == {a_, b_})
        q = S.track.P[S.track.sid == k][:, [0, 2]]
        if np.hypot(*(q[0] - np.array(Nd[a_]['position'])[[0, 2]])) > 1: q = q[::-1]
        out.append(q if not out else q[1:])
    q = np.vstack(out); keep = [0]
    for i in range(1, len(q)):
        if np.hypot(*(q[i] - q[keep[-1]])) >= 5.0: keep.append(i)
    if keep[-1] != len(q) - 1: keep.append(len(q) - 1)
    return q[keep]
# the leg's nodes, found from plan.json's vertices (yard_to_map renumbers node ids on every write)
_leg = next(t for t in plan['tracks'] if t['name'].startswith('Wye west leg'))['verts'][:5]
_NN = {k: np.array(v['position'])[[0, 2]] for k, v in S.M['graph']['nodes'].items() if k.startswith('N-yd-we-')}
def _node_at(x, z):
    k = min(_NN, key=lambda k: np.hypot(*(_NN[k] - (x, z))))
    assert np.hypot(*(_NN[k] - (x, z))) < 0.5, f'no yard node at ({x:.1f}, {z:.1f}): rerun yard_to_map?'
    return k
wye_pts = leg_polyline([_node_at(v[0], v[1]) for v in _leg])
k_ = np.flatnonzero(wye_pts[:, 1] < zM(wye_pts[:, 0]))[0]          # end it on Main Street's centreline, not past it
a_, b_ = wye_pts[k_ - 1], wye_pts[k_]; fa, fb = a_[1] - zM(a_[0]), b_[1] - zM(b_[0])
wye_pts = np.vstack([wye_pts[:k_], a_ + (b_ - a_) * fa / (fa - fb)])
S.street('wye', 'Wye Street', wye_pts, 10.0, running=True)
# Front Street: west from the depot square along the north side of the tracks
# Dirt, not the game's road mesh: tried 2026-12-11, it is asphalt and clips the ground. Land cover can't set streets
# apart either (Dirt, Bare and Built all draw the same base ground slot; a desert.json tint on one slot moved nothing).
# Brought 8 m toward the tracks (2026-12-14, author: "a wide bare strip between it and the tracks"; was off -67.5, its edge
# 16 m from the nearest track): now its edge is 8 m from it, and the row's fronts stand 1 m off the street (setback 6).
S.street('front', 'Front Street', [P(651, -59.5), P(505, -59.5)], 10.0, ends=(0.0, 2.0))
for key, nm, x, z1 in (('100e', '100 East', X100E, Z300N), ('200e', '200 East', X200E, Z300N),
                       ):
    S.street(key, nm, [(x, zM(x)), (x, z1)], 8.0)
_b = _bank[(_bank[:, 1] > -72330) & (_bank[:, 1] < Z300N)]
S.street('300e', '300 East', [(X300E, zM(X300E)), (X300E, -72330.0)] + [tuple(q) for q in _b] + [(x300(Z300N), Z300N)], 8.0)
_z4 = creek_z(X400E)
S.street('400e', '400 East', [(X400E, zM(X400E)), (X400E, _z4 - BR)], 8.0)
S.street('400e-n', '400 East', [(X400E, _z4 + BR), (X400E, Z100N)], 8.0, ends=(0.0, 2.0))
# 200 East runs on south of Main to the engine terminal, and stops short of the tracks
z_ = zM(X200E)
while S.track.dist([(X200E, z_ - 1)])[0][0] > 16: z_ -= 1
S.street('200e-s', 'South 200 East', [(X200E, zM(X200E)), (X200E, z_)], 8.0, ends=(0.0, 2.0))

S.bridge('100n', '100n-e', label='100 North bridge'); S.bridge('400e', '400e-n', label='400 East bridge')

# ---- the depot: Western Structures' union depot on its island platform (plan.py) --------------------------------------
S_DEP = 636.1                                                 # middle of the depot body; tower and porch toward town
def rail_y(s, off): return float(S.track.dist([P(s, off)])[1][0][1])
def island_y(s): return (rail_y(s, -37.0) + rail_y(s, -18.0)) / 2 - 0.1     # deck (0.3 up) about 0.2 m over the rails
for j, s in enumerate(np.arange(578.5, 668.6, 20.0)):
    # tilted to the grade (Unity +x rotation tips local +z, here toward higher s, down), so the segments join without
    # the 16 cm steps they had when each was level (author, 2026-12-11); the depot itself stays level
    pitch = -math.degrees(math.atan((island_y(s + 10) - island_y(s - 10)) / 20.0))
    p = S.prop('dibujaron/ws-platform-island-20', *P(s, -27.5), BRG, label=f'Island platform {j + 1}', folder='Depot',
               clear=1.2, y=island_y(s), street_ok=True, pitch=pitch)
    p['group'] = 'depot'
p = S.prop('dibujaron/ws-depot-union', *P(S_DEP, -27.5), BRG + 180, label='Union depot', folder='Depot', clear=2.5,
           y=island_y(S_DEP)); p['group'] = 'depot'

# the depot square: the hotel and the express office face it from the north
toward_sq = RT                                                # from the north side, the square is to the south
# The Union Hotel is Western Structures' railroad hotel (2026-12-21, author: one at Wellington too, for looks; the Railroad
# Hotel mod's overnight stop is Myton's): the RTM Carcross hotel it replaced was 21 m wide, this one 32 m with its kitchen
# wing toward the express office, which moved 5 m west for it; its east end stays clear of 200 West.
S.facing('dibujaron/ws-railroad-hotel', P(658.0, -82.0), toward_sq, label='Union Hotel', folder='Depot')
S.facing(N_ + 'wp-y-northern-airways-office-dark-green-trim', P(639, -82.0), toward_sq, label='Wells Fargo express office', folder='Depot')
S.facing('rr/frontier-store-front-02', P(709.0, -82.5), toward_sq, label='Depot saloon', folder='Depot')

# ---- Main Street: the business blocks ---------------------------------------------------------------------------
def FF(label, floor='mow21-terrah-first-floor', v=1):
    """A frame false-front store: Western Structures' falsefront.py, front v (1-3), the door in the middle or, for
    the Terrah offset-door floor names the towns were written with, at one side. Replaced the stores stacked from
    Terrah's parts (floor, slope roof, false front, cap), whose roof showed a diagonal stripe through the false
    front (author, 2026-12-21)."""
    return {'id': 'dibujaron/ws-falsefront-%d%s' % (v, '-offset' if 'offset' in floor else ''), 'label': label}
SB = 9.0                                                      # store fronts 3 m back from Main's edge (a boardwalk)
def s_at(x): return S.s_of('main', x=x)
# north side (left of Main going east), each block walked out from its corners
S.row('main', 'L', s_at(X100E - 5.5), [{'id': T_ + 'terrah-2-story-urban-shop-corner-red', 'label': 'Bank of Wellington'},
      T_ + 'terrah-2-story-urban-shop-offset-door-green', T_ + 'terrah-2-story-urban-shop-white', T_ + 'terrah-1-story-urban-shop-red', 1.5,
      {'id': N_ + 'wp-y-carcross-general-store', 'label': 'Co-op Mercantile'}, 2.0, FF('Barber', v=2), 0.4,
      {'id': 'rr/frontier-store-front-02', 'label': 'Feed store'}, 2.0, FF('Saloon', 'mow21-terrah-first-floor-offset-door', v=3)],
      SB, direction=-1)
S.row('main', 'L', s_at(X100E + 5.5), [T_ + 'terrah-2-story-urban-shop-blue', T_ + 'terrah-2-story-urban-shop-offset-door-white',
      T_ + 'terrah-1-story-urban-shop-offset-blue', 3.0, {'id': N_ + 'wp-y-carcross-post-office', 'label': 'Post office'}, 3.0,
      FF('Hardware'), 0.4, FF('Drug store', 'mow21-terrah-first-floor-offset-door', v=2)], SB)
S.row('main', 'L', s_at(X200E - 5.5), [{'id': T_ + 'terrah-1-story-urban-shop-corner-green', 'label': 'Cafe'}, 2.0,
      {'id': N_ + 'wp-y-carcross-general-store-red', 'label': 'Dry goods'}, 4.0,
      {'id': 'rr/frontier-store-front-01', 'label': 'Harness and saddlery', 'setback': SB + 1}], SB, direction=-1)
S.row('main', 'L', s_at(X200E + 5.5), [FF('Millinery', v=3), 0.4, T_ + 'terrah-1-story-urban-shop-green', 14.0,
      {'id': T_ + 'mow21-terrah-church', 'label': 'Wellington Ward meetinghouse', 'setback': 22.0}], SB)
# south side (right of Main going east)
S.row('main', 'R', s_at(X100E - 5.5), [{'id': 'rr/barn', 'label': 'Livery stable', 'setback': SB + 2}, 4.0,
      {'id': N_ + 'blacksmith-shop-1', 'label': 'Blacksmith'}, 3.0, FF('Feed and grain', v=2)], SB, direction=-1)
S.row('main', 'R', s_at(X100E + 5.5), [T_ + 'terrah-2-story-urban-shop-red', T_ + 'terrah-1-story-urban-shop-offset-red', 2.0,
      FF('Meat market'), 0.4, FF('Bakery', 'mow21-terrah-first-floor-offset-door', v=3), 3.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}], SB)
S.row('main', 'R', s_at(X200E - 5.5), [{'id': T_ + 'terrah-1-story-urban-shop-corner-blue', 'label': 'Pool hall'},
      T_ + 'terrah-2-story-urban-shop-green', 3.0, {'id': 'rr/frontier-store-front-01', 'label': 'Lumber and coal office', 'setback': SB + 1}],
      SB, direction=-1)
S.row('main', 'R', s_at(X200E + 5.5), [{'id': N_ + 'wp-y-section-house', 'label': 'Section foreman', 'setback': 12.0}, 6.0,
      {'id': N_ + 'wp-y-cowley-section-house', 'label': 'Section bunkhouse', 'setback': 12.0}], SB)

# ---- more business: in this world the railroad made Wellington an interchange town --------------------------------
# Main Street's north side between the depot square and 100 West
S.row('main', 'L', s_at(-57386), [{'id': T_ + 'terrah-2-story-urban-shop-corner-blue', 'label': 'Interchange Bank'},
      T_ + 'terrah-2-story-urban-shop-offset-door-blue', T_ + 'terrah-2-story-urban-shop-white', 1.0,
      FF('Saloon', v=1), 0.4, FF('Cigars and billiards', 'mow21-terrah-first-floor-offset-door', v=3), 2.0,
      T_ + 'terrah-1-story-urban-shop-blue', 1.0, {'id': T_ + 'terrah-1-story-urban-shop-corner-green', 'label': 'Lunch room'}], SB)
# Front Street, north side, facing the tracks: the railroad men's street
S.row('front', 'R', 13.0, [FF('Silver Dollar saloon', v=1), 0.4, {'id': T_ + 'terrah-2-story-urban-shop-red', 'label': 'Rooms'},
      T_ + 'terrah-1-story-urban-shop-offset-green', 3.0, {'id': 'rr/frontier-store-front-02', 'label': 'Railroad boarding house'}, 3.0,
      FF('Chop house', v=2), 0.4, FF('Saloon', 'mow21-terrah-first-floor-offset-door', v=3), 3.0,
      {'id': N_ + 'wp-y-northern-airways-office-red-trim', 'label': 'Laundry'}, 3.0,
      {'id': 'rr/frontier-store-front-01', 'label': 'Freight forwarder'}, 3.0,
      {'id': N_ + 'wp-y-cowley-section-house', 'label': 'Trainmen\'s bunkhouse'}], 6.0)
S.row('front', 'R', S.s_of('front', x=-57578), [{'id': N_ + 'wp-y-carcross-general-store', 'label': 'Wellington Commercial Co.'}], 6.0)
# 200 West and 100 West, the blocks north of the square and Main: business giving way to houses
S.row('200w', 'L', 30.0, [FF('Assay office', v=2), 2.0, {'id': N_ + 'wp-y-carcross-post-office', 'label': 'Telegraph office'}, 3.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}], 9.0)
S.row('200w', 'R', 30.0, [{'id': T_ + 'terrah-2-story-urban-shop-corner-red', 'label': 'Uintah Hotel'},
      T_ + 'terrah-2-story-urban-shop-offset-door-white', 2.0, FF('Saddlery', v=1)], 9.0)
S.row('100w', 'L', 34.0, [{'id': T_ + 'terrah-1-story-urban-shop-corner-blue', 'label': 'Doctor and dentist'}, 2.0,
      FF('Land office', v=3), 3.0, {'id': N_ + 'blacksmith-shop-2', 'label': 'Wagon shop'}], 9.0)
S.row('100w', 'R', 34.0, [FF('Undertaker', v=2), 2.0, {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}], 9.0)

# ---- the wye square ---------------------------------------------------------------------------------------------
# The ground inside the wye (west leg, main, and the strip along the Rio Grande) is the town's second square. North of
# Main Street, between the west leg and Center Street, a hotel and a short row face it; south of Main it is a park:
# a lawn ringed with poplars, open toward Main Street.
S.row('main', 'L', s_at(xC(-72436.4) - 6.0 - 3.0), [{'id': N_ + 'wp-y-carcross-hotel', 'label': 'Junction House'}, 1.0,
      {'id': T_ + 'terrah-2-story-urban-shop-green', 'label': 'Wye cafe'}, T_ + 'terrah-1-story-urban-shop-offset-red'], SB, direction=-1)
def wye_park():
    xs = np.arange(-57350, -57080, 2.0); zs = np.arange(-72570, -72320, 2.0)
    X, Z = np.meshgrid(xs, zs); d = S.track.dist(np.c_[X.ravel(), Z.ravel()])[0].reshape(X.shape)
    lab, _ = ndimage.label(d > 3.0)
    reg = lab == lab[np.argmin(abs(zs + 72470)), np.argmin(abs(xs + 57220))]
    zmain = -72448.0                                          # Main Street's south edge
    ring = reg & (d > 8.0) & (Z < zmain - 7.0)
    edge = ring & ~ndimage.binary_erosion(ring)
    q = np.c_[X[edge], Z[edge]]; c = q.mean(axis=0)
    q = q[np.argsort(np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]))]
    q = np.vstack([q, q[:1]])
    # thin to ~8 m legs and break the ring at the entrance, the middle of its Main Street side
    top = q[q[:, 1] > zmain - 10.0]; gate = np.array([top[:, 0].mean(), top[:, 1].mean()])
    out, runs = [], []
    for v in q:
        if np.hypot(*(v - gate)) < 7.0:
            if len(out) > 1: runs.append(np.array(out))
            out = []; continue
        if not out or np.hypot(*(v - out[-1])) >= 8.0: out.append(v)
    if len(out) > 1: runs.append(np.array(out))
    if len(runs) > 1 and np.hypot(*(runs[-1][-1] - runs[0][0])) < 9.0:    # the ring's seam is not the gate: join it
        runs = [np.vstack([runs[-1], runs[0]])] + runs[1:-1]
    for r in runs: S.trees(r, 3.0, 'Wye park poplars', folder='Wye park', clear=6.0)
    # the lawn: 6 m strips inside the ring
    lawn = reg & (d > 10.0) & (Z < zmain - 9.0)
    n = 0
    for i in range(0, len(zs) - 3, 3):
        rows = lawn[i:i + 3]
        if not rows.any(axis=1).all(): continue
        x0 = max(xs[r_].min() for r_ in rows); x1 = min(xs[r_].max() for r_ in rows)
        if x1 - x0 < 6: continue
        zc = zs[i] + 2.0; S.trees([(x0, zc), (x1, zc)], 6.0, 'Wye park lawn', folder='Wye park', clear=4.0, biome=30); n += 1
    return reg.sum() * 4.0, n
park_area, park_strips = wye_park()

# ---- houses ---------------------------------------------------------------------------------------------------------
rng = random.Random(1888)
HOUSES = ['rr/1860s-farm-house', 'rr/farm-house-02', 'rr/suburban-cottage-01', 'rr/town-house-01', 'rr/rural-house-01',
          'rr/house-sunbeam', 'rr/bungalow-01', N_ + 'cass-company-house', N_ + 'cass-company-house-green-trim',
          N_ + 'cass-company-house-red-trim', 'rr/farm-house-02', 'rr/1860s-farm-house', 'rr/suburban-cottage-01']
def house(lot=31.0):
    h = rng.choice(HOUSES); w = Scene.frontage(h)
    back = []
    r = rng.random()
    # off square (author, 2026-12-11: "feels like SimCity 2000"): houses a few degrees, outbuildings more
    def tb(): return rng.uniform(-14, 14)
    if r < 0.16: back = [('rr/barn', rng.uniform(-6, 6), rng.uniform(8, 14), tb())]              # the red barn, one of several
    elif r < 0.36: back = [(N_.replace('nick-building-pack', 'rex-house-pack4') + 'rex-am-barn', rng.uniform(-6, 6), rng.uniform(7, 12), tb())]
    elif r < 0.46: back = [(N_ + 'wp-y-carcross-maintenance-shed', rng.uniform(-6, 6), rng.uniform(6, 10), tb())]
    elif r < 0.64: back = [('rr/utility-shed', rng.uniform(-8, 8), rng.uniform(4, 8), tb())]
    elif r < 0.8: back = [(N_ + 'wp-y-carcross-shed', rng.uniform(-8, 8), rng.uniform(4, 8), tb())]
    pad = (lot - w) / 2
    return [pad, {'id': h, 'setback': rng.uniform(12.5, 16.0), 'back': back, 'turn': rng.uniform(-4.5, 4.5)}, pad]
def lots(key, side, x0, x1, n, along='x', direction=1):
    """n house lots between x0 and x1 (or z0, z1) on one side of a street."""
    lot = abs(x1 - x0) / n
    s0 = S.s_of(key, x=x0) if along == 'x' else S.s_of(key, z=x0)
    items = []
    for _ in range(n): items += house(lot)
    S.row(key, side, s0, items, 0.0, direction=direction)
# 100 North, both sides, 100 East to 400 East; and the short block west of 100 East
for (xa, xb) in ((X100E + 5, X200E - 5), (X200E + 5, x300(Z100N) - 6)):
    lots('100n', 'L', xa, xb, 4); lots('100n', 'R', xa, xb, 4)
lots('100n-e', 'L', creek_x(Z100N) + 22, X400E - 5, 3); lots('100n-e', 'R', creek_x(Z100N) + 26, X400E - 5, 3)
lots('100n', 'L', -57150, X100E - 5, 3); lots('100n', 'R', -57150, X100E - 5, 3)
# 200 North, south side, and the blocks west of the main line
for (xa, xb) in ((X100E + 5, X200E - 5), (x300(Z200N) - 60, x300(Z200N) - 6)):
    lots('200n', 'R', xa, xb, 4 if xb - xa > 100 else 2)
lots('200n', 'R', -57150, X100E - 5, 3); lots('200n', 'L', X100E + 5, X200E - 5, 3)
lots('200n', 'R', X200W + 45, X100W - 5, 2)
lots('200n', 'R', X100W + 5, X100W + 70, 2)
# West 100 North, carried across to 100 West
lots('100nw', 'L', X100W + 5, xC(Z100NW) - 12, 4); lots('100nw', 'R', X100W + 5, X100W + 75, 2)
lots('100nw', 'L', X200W + 5, X200W + 62, 2)                   # east of here the bench toe
lots('100nw', 'L', -57578, X200W - 5, 4, direction=1)
# north of 200 North, east of the main: 300 North both sides, 200 North's north side
for (xa, xb, xbL, n) in ((xC(Z300N) + 26, X100E - 5, X100E - 5, 4), (X100E + 5, X200E - 5, X200E - 5, 4),
                         (X200E + 5, X300E - 40, X300E - 62, 3)):    # short of 300 East: a dip there; north of 300 North the creek bends west (a barn stood in it)
    lots('300n', 'L', xa, xbL, n); lots('300n', 'R', xa, xb, n)
lots('200n', 'L', xC(Z200N) + 10, X100E - 5, 4)
# 100 West and 200 West north of the business blocks
lots('100w', 'L', -72372, Z100NW + 4, 2, along='z')
# 400 East's east side: the edge of town
lots('400e-n', 'R', _z4 + 18, Z100N - 5, 2, along='z')
# 200 East's south end: railroad men's cottages facing it
lots('200e-s', 'L', zM(X200E) - 20, zM(X200E) - 75, 2, along='z'); lots('200e-s', 'R', zM(X200E) - 20, zM(X200E) - 75, 2, along='z')

# ---- civic: the school and the mission church on 200 North -----------------------------------------------------------
s200 = S.s_of('200n', x=X200E + 50)
S.row('200n', 'L', s200 - 15, [{'id': 'rr/school-01', 'label': 'Wellington school', 'setback': 18.0}], 0.0)
S.row('200n', 'R', S.s_of('200n', x=X200E + 8), [{'id': N_ + 'wp-y-carcross-church-1', 'label': "St. Anthony's mission", 'setback': 12.0}], 0.0)

# ---- green yards: irrigated lots and pasture between the streets, so the tan dirt streets show against them --------
# (author, 2026-12-11). Dirt streets and bare desert draw the same ground slot; land cover Grass on the house blocks sets
# them apart. Not on the business frontage, the railroad district by the depot, south of Main, or inside the wye.
_SP = []
for k_, st_ in S.streets.items():
    for v_ in np.arange(0, st_['s'][-1], 2.0): _SP.append((*S.at(k_, v_)[0], st_['width'] / 2))
_SP = np.array(_SP); from scipy.spatial import cKDTree as _KD; _ST = _KD(_SP[:, :2])
_CK = creek_x(Z100N)
def yard(x, z):
    xc = xC(z)
    if z < zM(x) + 6: return False                                    # south of Main: railroad
    if X200W - 150 > x or x > X400E + 45: return False
    if x < xc:                                                         # west of the main: up to 200 North (the bench)
        if z > Z200N - 4: return False
        if x < X100W - 5 and z < Z100N - 5: return False               # depot square and Front Street
        if X100W < x and z < Z100N - 5: return False                   # the wye and its west leg
    elif x < _CK:
        if z > Z300N + 45: return False
    else:
        if z > Z100N + 45: return False
    if X200W - 10 < x < X300E + 10 and abs(z - zM(x)) < 32: return False   # Main Street's business frontage
    d, i = _ST.query((x, z))
    if d - _SP[i, 2] < 2.5: return False
    if S.track.dist([(x, z)])[0][0] < 8: return False
    if S.creek_gap([(x, z)])[0] < 1.5: return False
    return True
n_yards = S.fill((X200W - 150, -72460, X400E + 45, Z300N + 45), yard, cell=4.0, label='Yards')

# ---- street trees: poplars along the ditches, as in a Mormon town ------------------------------------------------
for key in ('100n', '100n-e', '200n', '300n', '100e', '200e', '300e', '400e', '400e-n', '100w', '200w', '100nw', 'main', 'wye'):
    L_ = S.streets[key]['s'][-1]
    for side in ('L', 'R'): S.street_trees(key, side, 0.0, L_)
# Smelter Road: out on the bare flat a dirt street is the same colour as the ground (Dirt and Bare draw one slot), so
# brush along both ditches (land cover Shrub: sage ground and bushes) shows where it runs (2026-12-13)
for side in ('L', 'R'):
    S.street_trees('smelter', side, 0.0, S.streets['smelter']['s'][-1], width=3.0, label='Smelter Road brush', biome=40)
# Front Street's ground: the fetched land cover's Built (the real town's footprint, which the game draws as light town
# ground) stops at x -57500, and west of it the street's Dirt drew the same as the bare desert, so Front Street looked
# missing (author, 2026-12-13, screenshots). A Built mask band (biome 80, 2026-12-13) didn't show in game: only the
# tiles' own land cover draws that light ground. So the street and its frontage are painted Built into the tiles
# themselves: lore/wellington/town/cover.json, tools/cover_paint.py (2026-12-14), written from here.
# The band: from 1 m past the street's track-side edge (off -59.5 + 6) to 1 m behind the row's fronts (setback 6):
# half 6.5 on a line 0.5 m north of the street's centreline, the last 1.5 m dithered.
json.dump({'paints': [{'name': 'Front Street (street and frontage)', 'class': 80, 'half': 6.5, 'fuzz': 1.5,
                       'line': [[round(float(v), 2) for v in P(s_, -60.0)] for s_ in (651.0, 505.0)]}]},
          open(os.path.join(HERE, 'cover.json'), 'w'), indent=1)

# ---- check, draw, write -------------------------------------------------------------------------------------------
probs = S.check()
for p in list(probs):
    pass
print(f"{len(S.streets)} streets, {len(S.props)} props ({sum(len(p['parts']) for p in S.props)} extra parts, "
      f"{sum(1 for p in S.props if p['pad'])} pads)")
for k, st in S.streets.items():
    S._road_object(st)
    if st['crossings']: print(f"  {st['name']}: level crossings at " + ', '.join(f'{(a + b) / 2:.0f} m (rail {y:.2f})' for a, b, y in st['crossings']))
for n in S.notes: print('  note:', n)
print(f'yards: {n_yards} grass rectangles')
print(f'wye park: {park_area:.0f} m2 inside the wye, {park_strips} lawn strips; {len(S.trees_)} tree and lawn bands')
print(f'{len(probs)} problems' + ''.join('\n  ' + p for p in probs))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
fig, ax = plt.subplots(figsize=(17, 12.5))
xs = np.arange(-57760, -56480, 4.0); zs = np.arange(-72720, -71980, 4.0)
G = np.array([[S.ground.h(x, z) for x in xs] for z in zs])
ax.contour(xs, zs, G, levels=np.arange(1640, 1662, 1.0), colors='#b9a98a', linewidths=0.5)
for k, st in S.streets.items():
    for v in np.arange(0, st['s'][-1], 0.5):
        q, d = S.at(k, v); l = np.array([-d[1], d[0]]) * st['width'] / 2
        ax.plot(*np.array([q - l, q + l]).T, '-', color='#d8c39a', lw=1.2, zorder=1)
    for v in st['P'][1:-1]:                                  # round the bends, as the game's spline does
        ax.add_patch(plt.Circle(v, st['width'] / 2, fc='#d8c39a', ec='none', zorder=1))
    m = st['P'][len(st['P']) // 2 - 1:len(st['P']) // 2 + 1].mean(axis=0)
    ax.text(*m, st['name'], fontsize=6, color='#6b5530', ha='center', va='center', zorder=5)
for t in S.trees_:
    ax.add_patch(Polygon(t['poly'], closed=True, fc='#3a7d2c' if t['biome'] == 50 else '#cfe3b4' if t.get('fill') else '#b5d99c',
                         ec='none', alpha=0.85 if t['biome'] == 50 else 0.6, zorder=0.5 if t.get('fill') else 1.5))
tp = S.track.P; seg = S.track.sid
for sid in np.unique(seg):
    q = tp[seg == sid]; ax.plot(q[:, 0], q[:, 2], '-', color='#333', lw=0.8, zorder=2)
for p in S.props:
    col = '#c0392b' if p['id'].startswith('dibujaron') else '#2e86c1' if p['id'].startswith('rtm') else '#27ae60'
    ax.add_patch(Polygon(p['poly'], closed=True, fc=col, ec='k', lw=0.3, alpha=0.8, zorder=3))
    if p['label'] and 'platform' not in p['label']:
        ax.text(p['x'], p['z'], p['label'], fontsize=5, zorder=6)
ax.set_xlim(-57760, -56480); ax.set_ylim(-72720, -71980); ax.set_aspect('equal')
ax.set_title('Wellington, the town (red: Western Structures, blue: RTM Asset Pack, green: base game; tan: dirt streets;\n'
             'dark green: poplars, light green: lawn; Center Street is street running)')
ax.set_xlabel('x, m east'); ax.set_ylabel('z, m north')
fig.savefig(os.path.join(HERE, 'town.jpg'), dpi=110, bbox_inches='tight')
ax.set_xlim(-57660, -57100); ax.set_ylim(-72560, -72160)                  # close-up: depot square, Front Street, the wye
for t in ax.texts: t.set_fontsize(7); t.set_clip_on(True)
fig.savefig(os.path.join(HERE, 'town-west.jpg'), dpi=110, bbox_inches='tight')
if len(S.creek):                                                          # the creek, for the east close-up
    ax.scatter(S.creek[:, 0], S.creek[:, 1], s=1, c='#4a90c2', zorder=1.2)
ax.set_xlim(-56960, -56560); ax.set_ylim(-72480, -72000)                  # close-up: the creek at the east end
fig.savefig(os.path.join(HERE, 'town-east.jpg'), dpi=110, bbox_inches='tight')

json.dump({'streets': {k: dict(name=v['name'], width=v['width'], points=v['P'].round(2).tolist()) for k, v in S.streets.items()},
           'props': [dict(id=p['id'], label=p['label'], x=round(p['x'], 2), z=round(p['z'], 2), y=round(p['y'], 2), yaw=round(p['yaw'], 2),
                          parts=p['parts']) for p in S.props]},
          open(os.path.join(HERE, 'town.json'), 'w'), indent=1)
if a.write:
    if probs: sys.exit('not written: fix the problems first')
    mp, n = S.write('Wellington'); print(f'{mp}: wrote {n} objects')
