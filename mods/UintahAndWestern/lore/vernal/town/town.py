"""Vernal, the town: the Ashley Valley's county seat on its Mormon grid, the second hub of the road.
usage (from the mod folder): python lore/vernal/town/town.py [--write]
Checks the layout against the track, draws town.jpg, and with --write puts it into Data/Map.json as objects 've-town-*'
(folder Vernal). Tools: tools/scenery.py, lore/linetowns/common.py; prop footprints and fronts: tools/props.json.

The grid: Main Street east-west and Vernal Avenue north-south cross at the real intersection (40.4556 N, 109.5287 W
-> map (45265, 29022), lore/terrain-survey/dem.py), on 660 ft (201.2 m) Mormon blocks: 100-400 North, 100-300 South,
100-300 East and West. OSM was down when this was laid out (2026-12-13; osm-streets.json is fetched the way Myton's
was, when it answers): the lines are the plat's, not yet checked against OSM.

The railroad: the Vernal Subdivision comes up from the depot on the town's southwest edge, past the house track
(Ashley Valley Farm Supply, the freight house), and into West Main Street, where the rails run in the street to
Vernal Avenue (street running, author 2026-12-13: "where tracks conflict with real town streets, street running is
always a cool solution"); round the corner the line to Dyer loops north and leaves town north-northwest up its own
diagonal street, Uinta Street, also street running. Era about 1905-1925: a county seat and farm town grown fat on
the copper traffic: a brick and false-front Main Street, the county courthouse on its square, the stake tabernacle,
houses on big lots with barns, poplars on every ditch.
"""
import sys, os, json, math, argparse, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lore', 'linetowns'))
from common import *
HERE = os.path.dirname(os.path.abspath(__file__))           # (common's HERE came in with the import)

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
M = load_map()
XV, ZM, B = 45265.0, 29022.0, 201.2
def XS(i): return XV + i * B                                   # i East (negative: West)
def ZS(j): return ZM + j * B                                   # j North (negative: South)
S = Scene('ve-town', box=(XS(-6), ZS(-4), XS(4), ZS(5)), M=M); S.prefix_name = 'Vernal'
rng = random.Random(1878)
c, _, _ = station(M, 'vernal'); F = Frame(S, c, 'vs', toward=53, half=1300)
VU = np.array([p for p, sid in zip(S.track.P[:, [0, 2]], S.track.sid) if sid.startswith('S-vu-')])

# ---- streets ------------------------------------------------------------------------------------------------------
# Main Street: the rails come into it from the southwest about 100 m west of Vernal Avenue and run in it to the
# corner; the whole street is a running street (its surface takes the rails' height where they are in it)
S.street('main', 'Main Street', [(XS(-3), ZM), (XS(3.4), ZM)], 14.0, ends=(4.0, 4.0), running=True)
S.street('vave-s', 'South Vernal Avenue', [(XV, ZS(-3)), (XV, ZM)], 12.0, ends=(4.0, 0.0))
S.street('vave-n', 'North Vernal Avenue', [(XV, ZM), (XV, ZS(4))], 12.0, ends=(0.0, 4.0), running=True)
# Uinta Street: the Dyer line's own street, from the loop north of Main out of town to the northwest
u = VU[(VU[:, 1] > ZS(0.75)) & (VU[:, 1] < ZS(4))]; u = u[np.argsort(u[:, 1])][::6]
S.street('uinta', 'Uinta Street', [tuple(q) for q in u], 10.0, ends=(0.0, 4.0), running=True)
for j, nm in ((1, '100 North'), (2, '200 North'), (3, '300 North'), (-1, '100 South'), (-2, '200 South')):
    S.street(f'n{j}' if j > 0 else f's{-j}', nm, [(XS(-3), ZS(j)), (XS(3), ZS(j))], 10.0, ends=(4.0, 4.0))
for i, nm in ((-1, '100 West'), (-2, '200 West'), (1, '100 East'), (2, '200 East'), (3, '300 East')):
    z0 = ZS(-2) if i != -2 else ZS(-1.2)                       # 200 West stops short of the tracks' southwest corner
    S.street(f'w{-i}' if i < 0 else f'e{i}', nm, [(XS(i), z0), (XS(i), ZS(3))], 10.0, ends=(4.0, 4.0))
# Depot Road: from the depot up the northwest side of the tracks, behind the freight house, into West Main
dp, doff = None, None
def outer(s, side):
    best = 0.0
    for o in np.arange(1.0, 16.0, 0.5):
        if S.track.dist([F.P(s, side * o)])[0][0] < 0.6: best = o
    return best
S.street('depot', 'Depot Road', [tuple(F.P(-40, -34)), tuple(F.P(300, -34)), tuple(F.P(520, -40)), (XS(-1.4), ZM - 40), (XS(-1.25), ZM)],
         10.0, ends=(4.0, 0.0))

# ---- the railroad's buildings -------------------------------------------------------------------------------------
off_d = outer(0, -1) + 1.9
p = S.facing(N_ + 'wp-y-carcross-station', F.P(0, -off_d), F.toward_track(-1, 0), label='Vernal depot', folder='Depot', clear=1.2,
             y=F.rail(0) + 0.05); p['street_ok'] = True
off_h = outer(430, -1) + 2.2                                   # the freight house's dock on the house track
p = S.facing('rr/freight-house-general', F.P(450, -off_h), F.toward_track(-1, 450), label='Vernal freight house', folder='Depot', clear=1.4)
p['street_ok'] = True
S.facing(N_ + 'wp-y-carcross-maintenance-shed', F.P(372, -off_h), F.toward_track(-1, 372), label='Ashley Valley Farm Supply warehouse', folder='Depot', clear=1.4)
S.facing('rr/frontier-store-front-01', F.P(352, -off_h - 3), F.toward_track(-1, 352), label='Ashley Valley Farm Supply', folder='Depot', clear=2.0)

# ---- Main Street: the business blocks, 100 West to 200 East -------------------------------------------------------
SB = 10.0
def sx(key, x): return S.s_of(key, x=x)
def sz(key, z): return S.s_of(key, z=z)
FF = store_ff
# The rails cross the block southwest of Main and Vernal Avenue on the diagonal and loop through the block northeast of
# it, so those two corners are railroad ground (the loop's inside a lawn, below); the business blocks are Main's north
# side west of Vernal Avenue, and both sides from 100 East to 300 East.
row_g(S, 'main', 'L', sx('main', XS(1) + 6.5), [{'id': T_ + 'terrah-2-story-urban-shop-corner-red', 'label': 'Bank of Vernal'},
      T_ + 'terrah-2-story-urban-shop-offset-door-green', T_ + 'terrah-2-story-urban-shop-white', 1.0,
      {'id': N_ + 'wp-y-carcross-general-store', 'label': 'Ashley Co-op Mercantile'}, 1.0, FF('Drug store', v=2), 0.4, FF('Hardware'), 2.0,
      T_ + 'terrah-1-story-urban-shop-blue', 1.0, {'id': N_ + 'wp-y-carcross-hotel', 'label': 'Vernal Hotel'}, 2.0, FF('Saloon', v=3, floor='mow21-terrah-first-floor-offset-door'),
      0.4, FF('Barber', v=1)], SB)
row_g(S, 'main', 'L', sx('main', XS(2) + 6.5), [{'id': T_ + 'terrah-1-story-urban-shop-corner-green', 'label': 'Cafe'}, FF('Millinery', v=2), 0.4,
      FF('Jeweler', v=3), 2.0, {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}, 3.0, {'id': N_ + 'blacksmith-shop-1', 'label': 'Wagon and blacksmith'}, 4.0,
      {'id': 'rr/barn', 'label': 'Livery stable', 'setback': 12.0}], SB)
row_g(S, 'main', 'L', sx('main', XV - 7.5), [{'id': T_ + 'terrah-2-story-urban-shop-corner-green', 'label': 'Uintah State Bank'},
      T_ + 'terrah-2-story-urban-shop-blue', T_ + 'terrah-1-story-urban-shop-offset-red', 1.0, FF('Land office', v=1), 0.4, FF('Abstract and title', v=2), 2.0,
      {'id': N_ + 'wp-y-carcross-post-office', 'label': 'Post office'}, 2.0, FF('Saddlery', v=3), 2.0, {'id': N_ + 'wp-y-carcross-general-store-red', 'label': 'Dry goods'}],
      SB, direction=-1)
row_g(S, 'main', 'R', sx('main', XS(1) + 6.5), [{'id': T_ + 'terrah-2-story-urban-shop-corner-red', 'label': 'Basin Hotel'}, T_ + 'terrah-2-story-urban-shop-offset-door-white',
      1.0, FF('Meat market', v=1), 0.4, FF('Bakery', v=3, floor='mow21-terrah-first-floor-offset-door'), 2.0, T_ + 'terrah-1-story-urban-shop-green', 2.0,
      FF('Furniture', v=2), 0.4, FF('Pool hall', v=1)], SB)
row_g(S, 'main', 'R', sx('main', XS(-1) - 7.5), [{'id': 'rr/frontier-store-front-01', 'label': 'Lumber and coal office'}, 3.0,
      {'id': 'rr/barn', 'label': 'Feed barn', 'setback': 12.0}, 3.0, FF('Harness shop', v=2)], SB, direction=-1)
# the courthouse square: south side of Main from Vernal Avenue to 100 East, a lawn ringed with poplars
CQ = np.array([XV + B / 2, ZM - B / 2])
p = S.facing('rr/school-01', (CQ[0], ZM - 22), np.array([0.0, 1.0]), label='Uintah County courthouse', folder='Civic')
q0, q1 = (XV + 14, ZS(-1) + 14), (XS(1) - 14, ZM - 14)
S.trees([(q0[0], q0[1]), (q1[0], q0[1]), (q1[0], q1[1] - 0), (q1[0] - 40, q1[1])], 4.0, 'Courthouse square poplars', folder='Civic', clear=6.0)
S.trees([(q0[0] + 40, q1[1]), (q0[0], q1[1]), (q0[0], q0[1])], 4.0, 'Courthouse square poplars', folder='Civic', clear=6.0)
row_g(S, 'main', 'R', sx('main', XS(2) + 6.5), [{'id': T_ + 'terrah-1-story-urban-shop-corner-blue', 'label': 'Telephone exchange'}, FF('Hardware and implements', v=2), 3.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Rooming house'}, 3.0, {'id': N_ + 'blacksmith-shop-2', 'label': 'Blacksmith'}], SB)
# civic: the stake tabernacle and the academy on 200 North, ward meetinghouses, the school
row_g(S, 'n2', 'R', sx('n2', XS(-1) - 30), [{'id': T_ + 'mow21-terrah-church', 'label': 'Uintah Stake Tabernacle', 'setback': 22.0}], 0.0, direction=-1, folder='Civic')
row_g(S, 'n2', 'L', sx('n2', XV + 40), [{'id': 'rr/school-01', 'label': 'Uintah Stake Academy', 'setback': 20.0}], 0.0, folder='Civic')
row_g(S, 'n1', 'L', sx('n1', XS(-2) + 60), [{'id': N_ + 'wp-y-carcross-church-2', 'label': 'Vernal Ward meetinghouse', 'setback': 14.0}], 0.0, folder='Civic')
row_g(S, 's1', 'R', sx('s1', XS(1) + 60), [{'id': N_ + 'wp-y-carcross-church-1', 'label': 'Ashley Ward meetinghouse', 'setback': 14.0}], 0.0, folder='Civic')
row_g(S, 'n1', 'R', sx('n1', XS(2) + 50), [{'id': 'rr/school-01', 'label': 'Central School', 'setback': 20.0}], 0.0, folder='Civic')

# ---- houses: big lots on the east-west streets, about two in three built on --------------------------------------
LOT = 36.0
def house_row(key, side, x0, x1):
    s0 = sx(key, x0); n = int(abs(x1 - x0) // LOT)
    for k in range(n):
        if rng.random() > 0.68: continue
        lots(S, rng, key, side, s0 + k * LOT, 1, lot=LOT, max_relief=2.0)
for key in ('n1', 'n2', 'n3', 's1', 's2'):
    for i in range(-3, 3):
        xa, xb = XS(i) + 8, XS(i + 1) - 8
        for side in ('L', 'R'):
            if (key, side, i) in (('s1', 'L', 0),): continue        # the courthouse square
            house_row(key, side, xa, xb)
for i in range(-2, 3):                                      # the north-south streets' block faces, a few houses each
    key = (f'w{-i}' if i < 0 else f'e{i}') if i else None
    if not key or key not in S.streets: continue
    for j in (-2, -1, 1, 2):
        za, zb = ZS(j) + 40, ZS(j + 1) - 40
        s0 = sz(key, za)
        for side in ('L', 'R'):
            if rng.random() < 0.6: lots(S, rng, key, side, s0, 2, lot=(zb - za) / 2, max_relief=2.0)

# ---- green yards and poplars ------------------------------------------------------------------------------------
SP = np.array([(*S.at(k_, v)[0], st['width'] / 2) for k_, st in S.streets.items() for v in np.arange(0, st['s'][-1], 2.0)])
from scipy.spatial import cKDTree as _KD
ST = _KD(SP[:, :2])
def yard(x, z):
    if not (XS(-3) - 20 < x < XS(3) + 20 and ZS(-2) - 30 < z < ZS(3) + 30): return False
    if abs(z - ZM) < 34 and XS(-1) - 10 < x < XS(2) + 10: return False   # Main Street's business frontage
    if XV < x < XS(1) and ZS(-1) < z < ZM: return False                   # the courthouse square (its own lawn below)
    d, i = ST.query((x, z))
    if d - SP[i, 2] < 2.5: return False
    if S.track.dist([(x, z)])[0][0] < 10: return False
    return S.creek_gap([(x, z)])[0] > 1.5
n_yards = S.fill((XS(-3) - 20, ZS(-2) - 30, XS(3) + 20, ZS(3) + 30), yard, cell=6.0, label='Yards')
S.trees([(XV + 20, ZS(-1) + 22), (XV + 20, ZM - 46)], 2.0, 'x', folder='Civic', clear=4.0, biome=30); S.trees_.pop()
S.fill((XV + 18, ZS(-1) + 18, XS(1) - 18, ZM - 18), lambda x, z: not any(Path_.contains_point((x, z), radius=3) for Path_ in []) and
       abs(x - CQ[0]) > 0 and S.track.dist([(x, z)])[0][0] > 10 and
       not (abs(x - CQ[0]) < 18 and z > ZM - 64), cell=6.0, biome=30, label='Courthouse lawn', folder='Civic')
# the loop's inside: a lawn ringed with poplars, as the wye park at Wellington
loop = lambda x, z: XV + 8 < x < XS(0.6) and ZM + 10 < z < ZS(0.75) and S.track.dist([(x, z)])[0][0] > 9 and \
    (ST.query((x, z))[0] - SP[ST.query((x, z))[1], 2]) > 3
S.fill((XV, ZM, XS(0.6), ZS(0.75)), loop, cell=5.0, biome=30, label='Loop park lawn', folder='Loop park')
for key in [k for k in S.streets if k not in ('depot',)]:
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
draw(S, os.path.join(HERE, 'town.jpg'), 'Vernal: red Western Structures, blue RTM, green base game; tan dirt streets (Main, Uinta Street and '
     'North Vernal Avenue street running); poplars dark green, lawns light green', box=(XS(-3.6), ZS(-2.6), XS(3.6), ZS(3.9)))
draw(S, os.path.join(HERE, 'town-centre.jpg'), 'Vernal, the centre', box=(XS(-1.6), ZS(-1.2), XS(2.2), ZS(1.6)))
json.dump({'props': [dict(id=p['id'], label=p['label'], x=round(p['x'], 2), z=round(p['z'], 2), yaw=round(p['yaw'], 2)) for p in S.props]},
          open(os.path.join(HERE, 'town.json'), 'w'), indent=1)
if a.write:
    if probs: sys.exit('not written: fix the problems first')
    mp, n = S.write('Vernal'); print(f'{mp}: wrote {n} objects')
