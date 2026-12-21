"""Vernal, the town: the Ashley Valley's county seat on its Mormon grid, the second hub of the road.
usage (from the mod folder): python lore/vernal/town/town.py [--write]
Checks the layout against the track, draws town.jpg, and with --write puts it into Data/Map.json as objects 've-town-*'
(folder Vernal). Tools: tools/scenery.py, lore/linetowns/common.py; prop footprints and fronts: tools/props.json.

The grid (re-laid 2026-12-13 after the reroute, lore/vernal/reroute.py; author: Vernal "wouldn't be bigger than
Myton", and the first layout was too big, with half-empty blocks): 660 ft (201.2 m) Mormon blocks squared on the railroad,
which comes up from the depot and runs north in the middle of Vernal Avenue (street running) to the edge of town.
Main Street crosses it just north of the depot. The town is three blocks by three: Main Street's business blocks, the
courthouse square, the stake tabernacle and the academy, and full rows of houses on the residential streets. The
blocks' insides are gardens, orchards and stables. The real Main and Vernal corner is about 280 m east (45265, 29022):
the town is pulled onto the railroad, as railroad towns were.

The railroad: the passenger depot on the west side of the line just south of Main Street, the freight house and Ashley
Valley Farm Supply on the house track to the south-west, with Depot Street behind them. Era about 1905-1925: a county
seat and farm town grown fat on the copper traffic, with a brick and false-front Main Street and poplars on every ditch.
"""
import sys, os, json, math, argparse, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lore', 'linetowns'))
from common import *
HERE = os.path.dirname(os.path.abspath(__file__))           # (common's HERE came in with the import)


ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
M = load_map()
XV, ZM, B = 44981.5, 29095.0, 201.2                            # Vernal Avenue on the track (reroute.py's north straight)
def XS(i): return XV + i * B                                   # i East (negative: West)
def ZS(j): return ZM + j * B                                   # j North (negative: South)
S = Scene('ve-town', box=(XS(-1.8), ZS(-1.6), XS(2.8), ZS(2.8)), M=M); S.prefix_name = 'Vernal'
rng = random.Random(1878)
F = Frame(S, np.array([44551.4, 28528.6]), 'vs', toward=53, half=1300)     # from the passing siding, up the house track
FN = Frame(S, np.array([XV, 29033.0]), 'vs', toward=0, half=500)            # the north straight; s 0 = the depot
def outer(F_, s, side):
    best = 0.0
    for o in np.arange(1.0, 16.0, 0.5):
        if S.track.dist([F_.P(s, side * o)])[0][0] < 0.6: best = o
    return best

# ---- streets ------------------------------------------------------------------------------------------------------
X_W, X_E = XS(-1), XS(2)
S.street('main', 'Main Street', [(X_W - 4, ZM), (X_E + 60, ZM)], 14.0, ends=(4.0, 4.0))
S.street('vave', 'Vernal Avenue', [(XV, ZM), (XV, ZS(2))], 13.0, ends=(0.0, 4.0), running=True)     # the rails in the street
for j, k, nm in ((1, 'n1', '100 North'), (2, 'n2', '200 North')):
    S.street(k, nm, [(X_W, ZS(j)), (X_E, ZS(j))], 10.0, ends=(4.0, 4.0))
S.street('s1', '100 South', [(XV + 14, ZS(-1)), (X_E, ZS(-1))], 10.0, ends=(0.0, 4.0))
S.street('e1', '100 East', [(XS(1), ZS(-1)), (XS(1), ZS(2))], 10.0, ends=(4.0, 4.0))
S.street('e2', '200 East', [(XS(2), ZS(-1)), (XS(2), ZS(2))], 10.0, ends=(4.0, 4.0))
S.street('w1', '100 West', [(X_W, ZM), (X_W, ZS(2))], 10.0, ends=(0.0, 4.0))
# Depot Street: behind the freight house and the farm supply, up the west side of the line to Main
S.street('depot', 'Depot Street', [tuple(F.P(270, -34)), tuple(F.P(470, -34)), (XV - 42, 28960), (XV - 40, ZM)], 10.0, ends=(4.0, 0.0))

# ---- the railroad's buildings -------------------------------------------------------------------------------------
off_d = outer(FN, 0, -1) + 1.9
S.facing(N_ + 'wp-y-carcross-station', FN.P(0, -off_d), FN.toward_track(-1, 0), label='Vernal depot', folder='Depot', clear=1.2,
         y=FN.rail(0) + 0.05)['street_ok'] = False
off_h = outer(F, 430, -1) + 2.2                                # the freight house's dock on the house track
S.facing('rr/freight-house-general', F.P(450, -off_h), F.toward_track(-1, 450), label='Vernal freight house', folder='Depot', clear=1.4)
# Ashley Valley Farm Supply, the Ashley Co-op's buildings, on the co-op's span of the house track (40-100 m of
# rail-sd-vernal-house-00, lore/vernal/industries.json): Western Structures' farm supply (blender/farmsupply.py), its
# origin on the house track at 70 m, yaw toward the town end, the store at the town end and the implement shed at the
# other. Until 2026-12-20 an RTM shed and a store front stood at 130-150 m, beside the freight house's team track, and
# the co-op's own span was empty (author, 2026-12-20, playthrough 1: "Ashley co-op has no structures").
HR = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-sd-vernal-house-00.npy'))
HD = np.r_[0, np.cumsum(np.hypot(*np.diff(HR[:, :2], axis=0).T))]
def house_at(m):
    x, z, y = (float(np.interp(m, HD, HR[:, k])) for k in range(3))
    dx, dz = (float(np.interp(m + 2, HD, HR[:, k]) - np.interp(m - 2, HD, HR[:, k])) for k in range(2))
    return x, z, y, brg(dx, dz)
hx, hz, hy, hb = house_at(70.0)
S.prop('dibujaron/ws-farmsupply', hx, hz, hb, label='Ashley Valley Farm Supply', folder='Depot', clear=1.3, y=hy, pad=False)
place_free(S, N_ + 'wp-y-section-house', F.P(560, 22), F.toward_track(1, 560), label='Section house', folder='Depot', rng=rng)
place_free(S, 'rr/utility-shed', F.P(585, 14), F.toward_track(1, 585), label='Tool house', folder='Depot', rng=rng)

# ---- Main Street --------------------------------------------------------------------------------------------------
SB = 10.0; FF = store_ff
def sx(key, x): return S.s_of(key, x=x)
def sz(key, z): return S.s_of(key, z=z)
row_g(S, 'main', 'L', sx('main', XV + 12), [{'id': T_ + 'terrah-2-story-urban-shop-corner-red', 'label': 'Bank of Vernal'},
      T_ + 'terrah-2-story-urban-shop-offset-door-green', T_ + 'terrah-2-story-urban-shop-white', 1.0,
      {'id': N_ + 'wp-y-carcross-general-store', 'label': 'Ashley Co-op Mercantile'}, 1.0, FF('Drug store', v=2), 0.4, FF('Hardware'), 2.0,
      T_ + 'terrah-1-story-urban-shop-blue', 1.0, FF('Saloon', v=3, floor='mow21-terrah-first-floor-offset-door'), 0.4, FF('Barber', v=1)], SB)
row_g(S, 'main', 'R', sx('main', XV + 12), [{'id': N_ + 'wp-y-carcross-hotel', 'label': 'Vernal Hotel'}, 2.0,
      T_ + 'terrah-2-story-urban-shop-offset-door-white', 1.0, FF('Meat market', v=1), 0.4, FF('Bakery', v=3, floor='mow21-terrah-first-floor-offset-door'), 2.0,
      T_ + 'terrah-1-story-urban-shop-green', 2.0, FF('Furniture', v=2), 0.4, FF('Pool hall', v=1)], SB)
row_g(S, 'main', 'L', sx('main', XV - 12), [{'id': T_ + 'terrah-2-story-urban-shop-corner-green', 'label': 'Uintah State Bank'},
      T_ + 'terrah-2-story-urban-shop-blue', 1.0, FF('Land office', v=1), 0.4, FF('Abstract and title', v=2), 2.0,
      {'id': N_ + 'wp-y-carcross-post-office', 'label': 'Post office'}, 2.0, FF('Saddlery', v=3), 2.0, {'id': N_ + 'wp-y-carcross-general-store-red', 'label': 'Dry goods'}],
      SB, direction=-1)
row_g(S, 'main', 'L', sx('main', XS(1) + 7), [{'id': T_ + 'terrah-1-story-urban-shop-corner-green', 'label': 'Cafe'}, FF('Millinery', v=2), 0.4,
      FF('Jeweler', v=3), 2.0, {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}, 3.0, {'id': N_ + 'blacksmith-shop-1', 'label': 'Wagon and blacksmith'}, 4.0,
      {'id': 'rr/barn', 'label': 'Livery stable', 'setback': 12.0}], SB)
row_g(S, 'main', 'R', sx('main', XV - 50), [{'id': 'rr/frontier-store-front-01', 'label': 'Lumber and coal office'}, 3.0,
      FF('Harness shop', v=2), 3.0, {'id': 'rr/barn', 'label': 'Feed barn', 'setback': 12.0}], SB, direction=-1)
# the courthouse square: south of Main from 100 East to 200 East, a lawn ringed with poplars
CQ = np.array([XS(1.5), ZM - B / 2])
S.facing('rr/school-01', (CQ[0], ZM - 26), np.array([0.0, 1.0]), label='Uintah County courthouse', folder='Civic')
q0, q1 = (XS(1) + 14, ZS(-1) + 14), (XS(2) - 14, ZM - 14)
S.trees([(q0[0] + 40, q1[1]), (q0[0], q1[1]), (q0[0], q0[1]), (q1[0], q0[1]), (q1[0], q1[1]), (q1[0] - 40, q1[1])], 4.0,
        'Courthouse square poplars', folder='Civic', clear=6.0)
S.fill((q0[0] + 4, q0[1] + 4, q1[0] - 4, q1[1] - 4), lambda x, z: not (abs(x - CQ[0]) < 22 and z > ZM - 52), cell=6.0, biome=30,
       label='Courthouse lawn', folder='Civic')
# civic
row_g(S, 'n1', 'L', sx('n1', XV + 40), [{'id': T_ + 'mow21-terrah-church', 'label': 'Uintah Stake Tabernacle', 'setback': 20.0}], 0.0, folder='Civic')
row_g(S, 'n2', 'R', sx('n2', XS(1) + 50), [{'id': 'rr/school-01', 'label': 'Uintah Stake Academy', 'setback': 20.0}], 0.0, folder='Civic')
row_g(S, 'n1', 'R', sx('n1', XV - 60), [{'id': N_ + 'wp-y-carcross-church-2', 'label': 'Vernal Ward meetinghouse', 'setback': 14.0}], 0.0, direction=-1, folder='Civic')
row_g(S, 's1', 'R', sx('s1', XV + 70), [{'id': 'rr/school-01', 'label': 'Central School', 'setback': 20.0}], 0.0, folder='Civic')

# ---- houses: full rows on the residential streets (a lot or two left for a garden here and there) ----------------
LOT = 30.0
def house_face(key, x0, x1, along='x', occ=0.88):
    s0 = sx(key, x0) if along == 'x' else sz(key, x0); s1 = sx(key, x1) if along == 'x' else sz(key, x1)
    n = int(abs(s1 - s0) // LOT); d = 1 if s1 > s0 else -1
    for side in ('L', 'R'):
        for k in range(n):
            if rng.random() < occ: lots(S, rng, key, side, s0 + d * (k * LOT + LOT / 2), 1, lot=LOT, direction=d, max_relief=2.0)
for key in ('n1', 'n2'):
    for i in (-1, 0, 1):
        house_face(key, XS(i) + 10, XS(i + 1) - 10)
for i in (1,):
    house_face('s1', XS(i - 1) + 22, XS(i) - 10)
for key, i in (('e1', 1), ('e2', 2), ('w1', -1)):
    for j in ((0, 1, 2) if key == 'w1' else (0, 1)):          # (100 and 200 East south of Main: the courthouse square)
        if j == 0 and key == 'w1': continue
        house_face(key, ZS(j - 1 if key == 'w1' else j) + 12, ZS(j if key == 'w1' else j + 1) - 12, along='z', occ=0.75)

# ---- the blocks' insides: barns, stables and sheds behind the houses -------------------------------------------------
for i in (-1, 0, 1):
    for j in (0, 1):
        if (i, j) == (0, 0): continue                           # Main Street's business block
        for k in range(3):
            C = (XS(i) + B * rng.uniform(0.3, 0.7), ZS(j) + B * rng.uniform(0.3, 0.7))
            place_free(S, rng.choice(['rr/barn', RX + 'rex-am-barn', 'rr/utility-shed', N_ + 'wp-y-carcross-maintenance-shed']), C,
                       np.array([0.0, 1.0]) if rng.random() < 0.5 else np.array([1.0, 0.0]), folder='Houses', rng=rng, clear=8.0)

# ---- yards behind the houses, street trees --------------------------------------------------------------------------
HP = np.array([[p['x'], p['z']] for p in S.props if p['folder'] == 'Houses']) if S.props else np.zeros((0, 2))
from scipy.spatial import cKDTree as _KD
HT = _KD(HP)
SP = np.array([(*S.at(k_, v)[0], st['width'] / 2) for k_, st in S.streets.items() for v in np.arange(0, st['s'][-1], 2.0)]); ST = _KD(SP[:, :2])
def yard(x, z):
    if HT.query((x, z))[0] > 34: return False
    d, i = ST.query((x, z))
    if d - SP[i, 2] < 2.5: return False
    return S.track.dist([(x, z)])[0][0] > 10 and S.creek_gap([(x, z)])[0] > 1.5
n_yards = S.fill((X_W - 60, ZS(-1) - 60, X_E + 60, ZS(2) + 60), yard, cell=6.0, label='Yards')
for key in [k for k in S.streets if k not in ('depot', 'vave')]:
    for side in ('L', 'R'): S.street_trees(key, side, 0.0, S.streets[key]['s'][-1])

# ---- check, draw, write -------------------------------------------------------------------------------------------
S.props = [p for p in S.props if p is not None]
probs = S.check()
print(f"{len(S.streets)} streets, {len(S.props)} props ({sum(len(p['parts']) for p in S.props)} extra parts, "
      f"{sum(1 for p in S.props if p['pad'])} pads), {len(S.trees_)} land-cover bands ({n_yards} yard rectangles)")
for k, st in S.streets.items():
    if st['crossings']: print(f"  {st['name']}: level crossings at " + ', '.join(f'{(x + y) / 2:.0f} m' for x, y, _ in st['crossings']))
for n_ in S.notes: print('  note:', n_)
print(f'{len(probs)} problems' + ''.join('\n  ' + p for p in probs))
draw(S, os.path.join(HERE, 'town.jpg'), 'Vernal: red Western Structures, blue RTM, green base game; tan dirt streets (Vernal Avenue street running; '
     'the depot by Main Street); poplars dark green, lawns light green', box=(XS(-1.6), ZS(-1.5), XS(2.6), ZS(2.5)))
draw(S, os.path.join(HERE, 'town-centre.jpg'), 'Vernal, the centre', box=(XS(-0.8), ZS(-0.7), XS(1.4), ZS(0.8)))
json.dump({'props': [dict(id=p['id'], label=p['label'], x=round(p['x'], 2), z=round(p['z'], 2), yaw=round(p['yaw'], 2)) for p in S.props]},
          open(os.path.join(HERE, 'town.json'), 'w'), indent=1)
if a.write:
    if probs: sys.exit('not written: fix the problems first')
    mp, n = S.write('Vernal'); print(f'{mp}: wrote {n} objects')
