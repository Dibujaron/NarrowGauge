"""Myton, the town: the 1905 townsite grid, Front Street along the railroad's station grounds, Shop Row, the houses.
usage (from the mod folder): python lore/myton/town/town.py [--write]
Checks the layout against the track, draws town.jpg, and with --write puts it into Data/Map.json as objects 'my-town-*'
(folder Myton). Tools: tools/scenery.py; prop footprints and fronts: tools/props.json. Site: site.py, osm-streets.json.

The story on the ground. The railroad came first: rails reached "the Bridge" in 1889, on reservation land, so the
first settlement (Bridgeton until 1905) grew on the company's station grounds: a street of saloons, boarding houses and the company's own
buildings facing the depot, parallel to the track (Front Street), and the shop men's cottages toward the shops (Shop
Row). In 1905 the reservation opened and the General Land Office platted the Myton townsite on the cardinal grid (the
real town's streets, from OSM: Main Street east-west, Center Street, 100-300 West, 100-400 East, 100 South to 300
North). The diagonal railroad street and the grid meet at the flatiron where Front Street runs into Main.
The tracks cut the grid on the line of 100 East, so the town is mostly west of them; across the tracks are the lumber
and coal yard, the livery and wagon trade and a few houses. The industries (flour mill, stockyard) are south of 100
South along the industry spur, the yard and shops south of town. Era about 1905-1925: a railroad headquarters town on
an irrigated bench, frame false fronts and a short brick block, houses on big lots with barns, poplars on the ditches.
The headquarters depot (two storeys, general offices upstairs) is bespoke and not built yet: its site is reserved.
"""
import sys, os, json, math, argparse, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Scene, unit, rot, brg, CATALOG

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()

S = Scene('my-town', box=(-800, -600, 600, 600))
WS = 'dibujaron/ws-'

# the railroad's frame: along the main through town (bearing 20.6, through (9, 0)); off > 0 east of the main
B = 20.6; U = unit(B); RT = np.array([U[1], -U[0]]); O = np.array([9.0, 0.0])
def P(s, off=0.0): return O + s * U + off * RT

# ---- streets: the 1905 grid (OSM lines) ----------------------------------------------------------------------------
X400W, X300W, X200W, X100W, XC, X100E, X200E, X300E, X400E = -710.0, -563.0, -416.0, -270.0, -125.0, 20.0, 168.0, 314.0, 456.0
Z100S, ZM, Z100N, Z200N, Z300N = -111.0, 18.5, 146.5, 276.0, 403.0
FRONT = -38.0                                                  # Front Street's centreline, m west of the main
def front_s(z): return (z - O[1] - FRONT * RT[1]) / U[1]      # s on Front Street's line at a given z
XF100S = P(front_s(Z100S), FRONT)[0]                           # where 100 South meets Front Street
S.street('main', 'Main Street', [(X400W, ZM), (X400E, ZM - 1.5)], 12.0, ends=(2.0, 2.0))
S.street('100s', '100 South', [(X300W, Z100S), (XF100S, Z100S)], 10.0, ends=(2.0, 0.0))
# Freight Street: east of the house track, from Main Street south past the team track and the freight house (plan.py's
# sites: team track driveway about 16 m east of the main, freight house 12-24 m on the house track), so wagons reach both from town
FREIGHT = 40.0
def at_z(z, off): return (z - O[1] - off * RT[1]) / U[1]
S.street('freight', 'Freight Street', [P(-205.0, FREIGHT), P(at_z(ZM - 1.0, FREIGHT), FREIGHT)], 10.0, ends=(2.0, 0.0))
S.street('100se', 'East 100 South', [P(at_z(Z100S + 1, FREIGHT), FREIGHT), (X300E, Z100S + 1)], 8.0, ends=(0.0, 2.0))
S.street('100n', '100 North', [(X300W, Z100N), (X400E, Z100N - 1.5)], 8.0, ends=(2.0, 2.0))
S.street('200n', '200 North', [(X300W, Z200N), (42.0, Z200N)], 8.0, ends=(2.0, 2.0))
S.street('300n', '300 North', [(X300W, Z300N), (14.0, Z300N)], 8.0, ends=(2.0, 2.0))
# ---- Mill Street: behind the flour mill and the stockyard, parallel to the industry spur 55 m south of it ------------
# The wagon side of the mill and the pens: farmers' grain and drovers' stock come in by road, cars go out on the spur.
# It leaves Shop Row's south end, crosses the spur, and runs west-northwest to 300 West; 100 West and 300 West come
# down to it from the grid, so the south side of town is one piece with the rest.
SPUR_A, SPUR_U = np.array([-260.0, -247.0]), np.array([-0.9355, 0.3534])     # the spur's straight (map track)
SOUTH = np.array([-SPUR_U[1], SPUR_U[0]])                                     # left of the spur heading west: south
def MS(t): return SPUR_A + t * SPUR_U + 55.0 * SOUTH
def MS_t(x): return (x - SPUR_A[0] - 55.0 * SOUTH[0]) / SPUR_U[0]
sF0 = front_s(Z100S - 14); SHOP_END = P(-330.0, FRONT)
S.street('mill', 'Mill Street', [SHOP_END, MS(-45.0), MS(MS_t(X300W))], 10.0)
for key, nm, x, z0, z1 in (('300w', '300 West', X300W, MS(MS_t(X300W))[1], Z300N), ('200w', '200 West', X200W, Z100S, Z300N),
                           ('100w', '100 West', X100W, MS(MS_t(X100W))[1], Z300N), ('center', 'Center Street', XC, Z100S, Z300N),
                           ('200e', '200 East', X200E, Z100S + 1, Z100N - 1.5), ('300e', '300 East', X300E, Z100S + 1, Z100N - 1.5),
                           ('400e', '400 East', X400E, ZM - 1.5, Z100N - 1.5)):
    S.street(key, nm, [(x, z0), (x, z1)], 8.0, ends=(2.0, 2.0) if key in ('300w', '200w', '100w', 'center') else (0.0, 0.0))
# ---- Shop Road: 100 West carries on south past Mill Street in one straight, a few degrees off the grid, down the west
# side of the shops and the engine terminal to the ash pit (author, 2026-12-13: the old road's two turns made a Z; the
# terminal now sits beside the yard). 13 m or more from every track; the shop yard is between it and the shop ladder.
SHOPRD = [MS(MS_t(X100W)), np.array([-338.0, -725.0])]
S.street('shoprd', 'Shop Road', SHOPRD, 8.0, ends=(0.0, 2.0))
def shoprd_x(z):
    (x0, z0), (x1, z1) = SHOPRD; return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
# ---- Front Street: the railroad street, from 100 South to Main, facing the depot across the station grounds --------
sF0, sF1 = front_s(Z100S - 14), front_s(ZM)
S.street('front', 'Front Street', [P(sF0, FRONT), P(sF1, FRONT)], 14.0, ends=(2.0, 0.0))
# ---- Shop Row: on from Front Street's south end toward the shops, the shop men's cottages on its west side ----------
S.street('shoprow', 'Shop Row', [P(sF0, FRONT), SHOP_END], 10.0)

# ---- the depot: reserved for the bespoke headquarters depot ---------------------------------------------------------
# On the station track's straight, between 100 South and Main; about 2x a base-game depot (premise.md): 32 x 11 m,
# axis 14.5 m west of the main (9.5 m from the station track). Drawn, not placed.
S_DEP, OFF_DEP = -62.0, -14.5
DEPOT = np.array([P(S_DEP - 16, OFF_DEP - 5.5), P(S_DEP + 16, OFF_DEP - 5.5), P(S_DEP + 16, OFF_DEP + 5.5), P(S_DEP - 16, OFF_DEP + 5.5)])
# depot park: lawn and poplars between Front Street and the depot drive, either side of the depot
S.trees([P(S_DEP - 55, -27.0), P(S_DEP - 20, -27.0)], 3.0, 'Depot park poplars', folder='Depot park', clear=6.0)
S.trees([P(S_DEP + 20, -27.0), P(S_DEP + 50, -27.0)], 3.0, 'Depot park poplars', folder='Depot park', clear=6.0)
for s0, s1 in ((S_DEP - 55, S_DEP - 20), (S_DEP + 20, S_DEP + 50)):
    S.trees([P(s0, -22.5), P(s1, -22.5)], 5.0, 'Depot park lawn', folder='Depot park', clear=4.0, biome=30)

# ---- helpers (as Wellington's) ------------------------------------------------------------------------------------
def FF(label, floor='mow21-terrah-first-floor', v=1):
    """A frame false-front store: Western Structures' falsefront.py, front v (1-3), the door in the middle or, for
    the Terrah offset-door floor names the towns were written with, at one side. Replaced the stores stacked from
    Terrah's parts (floor, slope roof, false front, cap), whose roof showed a diagonal stripe through the false
    front (author, 2026-12-21)."""
    return {'id': 'dibujaron/ws-falsefront-%d%s' % (v, '-offset' if 'offset' in floor else ''), 'label': label}
SB = 9.0                                                       # store fronts 3 m back from a 12 m street's edge
def sx(key, x): return S.s_of(key, x=x)
def sz(key, z): return S.s_of(key, z=z)

# ---- Main Street: the brick block, Center Street to Front Street -------------------------------------------------
xFM = P(sF1, FRONT)[0]                                         # Front Street meets Main here
S.row('main', 'L', sx('main', XC + 5.5), [{'id': WS + 'block-2-red-corner-left', 'label': 'Myton State Bank'},
      WS + 'block-2-white-side', WS + 'block-2-brown',
      {'id': WS + 'block-2-buff', 'label': 'Odd Fellows hall'}, WS + 'block-1-red', 1.0,
      {'id': WS + 'store-white', 'label': 'Uintah Mercantile'}, 1.5,
      {'id': WS + 'post-office', 'label': 'Post office'}, 2.0,
      FF('Drug store', 'mow21-terrah-first-floor-offset-door', v=2), 0.4, FF('Hardware'), 0.4, FF('Barber', v=3)], SB)
# south side: from Center east to the flatiron at Front Street
S.row('main', 'R', sx('main', XC + 5.5), [{'id': WS + 'block-2-brown-corner', 'label': 'Basin Abstract and Land'},
      WS + 'block-2-red', WS + 'block-1-buff-side', WS + 'block-1-brown', 1.0,
      FF('Cafe', v=1), 0.4, FF('Saddlery', 'mow21-terrah-first-floor-offset-door', v=2)], SB)
# ---- Main Street west of Center: false fronts giving way to houses -------------------------------------------------
S.row('main', 'L', sx('main', XC - 5.5), [{'id': WS + 'block-1-buff-corner', 'label': 'Meat market'}, 0.4,
      FF('Bakery', v=3), 0.4, FF('Millinery', 'mow21-terrah-first-floor-offset-door', v=1), 2.0,
      {'id': WS + 'store-red', 'label': 'Dry goods'}, 2.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Myton Free Press'}, 3.0, FF('Furniture and undertaking', v=2), 3.0,
      {'id': WS + 'office-green', 'label': 'Doctor'}], SB, direction=-1)
S.row('main', 'R', sx('main', XC - 5.5), [{'id': WS + 'block-1-red-corner-left', 'label': 'Pool hall'},
      WS + 'block-1-brown-side', 2.0, FF('Confectionery', v=3), 3.0,
      {'id': 'rr/frontier-store-front-01', 'label': 'Land locator', 'setback': SB + 1}, 3.0,
      {'id': 'rr/telegraph-office', 'label': 'Telephone exchange'}, 4.0,
      {'id': 'rr/barn', 'label': 'Livery stable', 'setback': SB + 3}], SB, direction=-1)
S.row('main', 'L', sx('main', X100W - 5.5), [{'id': WS + 'wagon-shop', 'label': 'Wagon maker'}, 4.0,
      FF('Second-hand store', v=1)], SB, direction=-1)
S.row('main', 'R', sx('main', X100W - 5.5), [{'id': WS + 'blacksmith', 'label': 'Blacksmith'}, 4.0,
      FF('Feed and seed', v=2)], SB, direction=-1)

# ---- Center Street, Main to 100 North: the second business street (hall, hotel, offices) -------------------------
S.row('center', 'R', sz('center', ZM + 28), [{'id': WS + 'block-2-white-corner', 'label': 'Commercial Hotel'},
      WS + 'block-2-brown-side', 2.0, {'id': WS + 'block-2-red', 'label': 'Masonic hall'}, 3.0,
      FF('Lawyer and notary', v=3), 3.0, {'id': WS + 'office-buff', 'label': 'Dentist'}], SB - 1)
S.row('center', 'L', sz('center', ZM + 28), [{'id': WS + 'block-2-buff-corner', 'label': 'Myton opera house'},
      WS + 'block-1-buff', 3.0, FF('Real estate', v=1), 3.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}], SB - 1)

# ---- Front Street: the railroad street, west side, facing the depot ---------------------------------------------
# walks south from Main (direction=-1): the flatiron hotel on the corner, then the old Bridge street. The railroad hotel
# (where the Railroad Hotel mod's passengers stay) closes the row at 100 South, its veranda to the street and the station:
# it stood on the depot park for a day and crowded the depot (author, 2026-12-21, playthrough 3: "Maybe across the
# street?"). It took the place of the railroad boarding house, the rooms, the Bridge saloon and the cigar store.
LF = S.streets['front']['s'][-1]
S.row('front', 'L', LF - 21.0, [{'id': WS + 'town-hotel-1', 'label': 'Hotel Myton'}, 1.0,
      FF('Saloon', v=1), 0.4, FF('Chop house', 'mow21-terrah-first-floor-offset-door', v=3), 0.4,
      {'id': WS + 'block-2-buff-side', 'label': 'Railroad YMCA'},
      {'id': WS + 'block-2-buff-corner', 'label': 'YMCA reading room'}, 3.0,
      {'id': WS + 'office-red', 'label': 'Wells Fargo express'}, 1.5,
      {'id': 'dibujaron/ws-railroad-hotel', 'label': 'Railroad hotel'}], 8.0, direction=-1)

# ---- Shop Row: the shop men's cottages, west side, and the bunkhouse ----------------------------------------------
rng = random.Random(1889)
LS = S.streets['shoprow']['s'][-1]
# its north end is the shop men's street: the company commissary, lunch room, union hall, a saloon, the barber
items = [{'id': WS + 'store-white', 'label': 'Company commissary'}, 1.0,
         {'id': WS + 'block-1-brown-corner', 'label': 'Lunch room'},
         {'id': WS + 'block-2-white-side', 'label': 'Brotherhood hall'}, 0.4,
         FF('Shop men\'s saloon', v=2), 0.4, FF('Barber and baths', 'mow21-terrah-first-floor-offset-door', v=3), 4.0,
         {'id': WS + 'bunkhouse', 'label': "Trainmen's bunkhouse", 'setback': 10.0}, 6.0]
for j in range(4):
    items += [{'id': WS + rng.choice(['house-buff', 'house-green', 'house-red']),
               'setback': 11.0, 'turn': rng.uniform(-3, 3),
               'back': [('rr/utility-shed', rng.uniform(-4, 4), 3.0, rng.uniform(-14, 14))] if rng.random() < 0.5 else []}, 5.0]
S.row('shoprow', 'R', 16.0, items, 9.0)

# ---- across the tracks: East Main and East 100 South -------------------------------------------------------------
S.row('main', 'L', sx('main', X200E - 5.5), [{'id': 'rr/barn', 'label': 'Basin Livery and Feed', 'setback': SB + 3}, 4.0,
      {'id': WS + 'blacksmith', 'label': 'Horseshoeing'}, 3.0, FF('Hay and grain', v=3), 3.0,
      {'id': 'rr/frontier-store-front-01', 'label': 'Freighters\' saloon', 'setback': SB + 1}], SB, direction=-1)
S.row('main', 'R', sx('main', X100E + 52), [{'id': 'rr/frontier-store-front-02', 'label': 'Wagon yard office'}, 6.0,
      {'id': WS + 'toolhouse', 'label': 'Implement shed'}, 4.0,
      {'id': WS + 'wagon-shop', 'label': 'Implement dealer'}], SB)
S.row('main', 'R', sx('main', X200E + 5.5), [FF('Harness', v=1), 0.4, FF('Saloon', 'mow21-terrah-first-floor-offset-door', v=2), 3.0,
      {'id': WS + 'store-red', 'label': 'East Side Store'}], SB)

# Freight Street's east side: the forwarding and storage trade, facing the freight house and team track
S.row('freight', 'R', 30.0, [{'id': 'rr/frontier-store-front-01', 'label': 'Transfer and storage', 'setback': SB + 1}, 4.0,
      {'id': WS + 'toolhouse', 'label': 'Wool warehouse'}, 4.0,
      {'id': WS + 'office-red', 'label': 'Forwarding agent'}, 4.0,
      {'id': WS + 'shed', 'label': 'Hide and pelt shed'}], SB)

# ---- civic ----------------------------------------------------------------------------------------------------------
S.row('100n', 'L', sx('100n', XC + 8), [{'id': WS + 'tabernacle', 'label': 'Myton Ward meetinghouse', 'setback': 20.0}], 0.0)
S.row('100n', 'R', sx('100n', X100W + 8), [{'id': WS + 'schoolhouse', 'label': 'Community church', 'setback': 12.0}], 0.0)
S.row('200n', 'R', sx('200n', X200W + 30), [{'id': 'rr/school-01', 'label': 'Myton school', 'setback': 22.0}], 0.0)

# ---- houses: big lots, barns and sheds behind ------------------------------------------------------------------
HOUSES = ['rr/1860s-farm-house', 'rr/farm-house-02', 'rr/suburban-cottage-01', 'rr/town-house-01', 'rr/rural-house-01',
          'rr/house-sunbeam', 'rr/bungalow-01', WS + 'house-buff', WS + 'house-green',
          WS + 'house-red', 'rr/farm-house-02', 'rr/1860s-farm-house', 'rr/suburban-cottage-01',
          WS + 'section-house']
def house(lot=31.0):
    h = rng.choice(HOUSES); w = Scene.frontage(h); back = []
    r = rng.random()
    if r < 0.16: back = [('rr/barn', rng.uniform(-6, 6), rng.uniform(8, 14))]              # the red barn, one of several
    elif r < 0.36: back = [('dibujaron/ws-farmbarn', rng.uniform(-6, 6), rng.uniform(7, 12))]
    elif r < 0.46: back = [(WS + 'toolhouse', rng.uniform(-6, 6), rng.uniform(6, 10))]
    elif r < 0.64: back = [('rr/utility-shed', rng.uniform(-8, 8), rng.uniform(4, 8))]
    elif r < 0.8: back = [(WS + 'shed', rng.uniform(-8, 8), rng.uniform(4, 8))]
    back = [b + (rng.uniform(-14, 14),) for b in back]                 # outbuildings well off square
    pad = max(0.5, (lot - w) / 2)
    return [pad, {'id': h, 'setback': rng.uniform(12.5, 16.0), 'back': back, 'turn': rng.uniform(-4.5, 4.5)}, pad]
def lots(key, side, v0, v1, n, along='x', direction=1):
    lot = abs(v1 - v0) / n
    s0 = S.s_of(key, x=v0) if along == 'x' else S.s_of(key, z=v0)
    it = []
    for _ in range(n): it += house(lot)
    S.row(key, side, s0, it, 0.0, direction=direction)
blocks_w = ((X300W, X200W), (X200W, X100W), (X100W, XC))
for xa, xb in blocks_w:                                         # 100, 200 and 300 North, west of Center
    lots('100n', 'R', xa + 5, xb - 5, 4) if (xa, xb) != (X100W, XC) else None
    lots('200n', 'L', xa + 5, xb - 5, 4); lots('300n', 'R', xa + 5, xb - 5, 4)
    if (xa, xb) != (X200W, X100W): lots('200n', 'R', xa + 5, xb - 5, 4)
    lots('100n', 'L', xa + 5, xb - 5, 4) if (xa, xb) != (X100W, XC) else None
lots('100n', 'L', X100W + 5, XC - 5, 3); lots('100n', 'R', X100W + 40, XC - 5, 3)
lots('200n', 'L', XC + 5, 30, 4); lots('200n', 'R', XC + 5, 30, 4); lots('300n', 'R', XC + 5, 0, 3)
lots('100n', 'L', XC + 40, 50, 2); lots('100n', 'R', XC + 5, 50, 4)
# 100 South's north side, west of Center: houses facing the industries' side of town
lots('100s', 'L', X300W + 5, X200W - 5, 4); lots('100s', 'L', X200W + 5, X100W - 5, 4); lots('100s', 'L', X100W + 5, XC - 5, 4)
# Main Street's west end: houses beyond the business
lots('main', 'L', X400W + 5, X300W - 5, 4); lots('main', 'R', X400W + 5, X300W - 5, 4)
lots('main', 'L', X300W + 5, X200W - 5, 4); lots('main', 'R', X300W + 5, X200W - 5, 4)
lots('main', 'L', X200W + 5, X100W - 55, 3); lots('main', 'R', X200W + 5, X100W - 55, 3)
# across the tracks: 100 North, 200 to 400 East
for xa, xb in ((X200E, X300E), (X300E, X400E)):
    lots('100n', 'L', xa + 5, xb - 5, 4); lots('100n', 'R', xa + 5, xb - 5, 4)
lots('100n', 'L', 85, X200E - 5, 2); lots('100n', 'R', 85, X200E - 5, 2)
lots('100se', 'L', X200E + 5, X300E - 5, 4)

# ---- the south side: Mill Street, the mill and the pens, 100 South and the streets down to them --------------------
# Mill Street's south side by Shop Row and 100 West: the drovers' and farmers' corner (hotel, saloon, store, grain buyer,
# smithy); its north side has the mill office and scale, the stock buyer and a feed barn between the mill and the pens
sM = lambda x: S.s_of('mill', x=x)
S.row('mill', 'L', sM(X100W) - 17.0, [{'id': WS + 'town-hotel-2', 'label': "Drovers' Hotel"}, 1.0,
      FF('Stockmen\'s saloon', v=1), 0.4, {'id': WS + 'office-red', 'label': 'Grain buyer'}, 2.0,
      {'id': WS + 'store-red', 'label': 'South Side Mercantile'}, 3.0,
      {'id': WS + 'blacksmith', 'label': 'Smithy'}], SB, direction=-1)
S.row('mill', 'L', sM(X100W) + 10.0, [FF('Cafe', v=2), 0.4, WS + 'block-1-buff-side', 2.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Rooming house'}, 3.0, {'id': 'rr/barn', 'label': 'Feed corral and barn', 'setback': SB + 3}], SB)
S.row('mill', 'R', sM(X100W) + 14.0, [{'id': WS + 'office-green', 'label': 'Mill office'}, 2.0,
      {'id': WS + 'shed', 'label': 'Wagon scale house'}], SB)
mill_w = S.s_of('mill', x=-358.0)
S.row('mill', 'R', mill_w, [{'id': WS + 'office-buff', 'label': 'Stock buyer'}, 4.0,
      {'id': 'dibujaron/ws-farmbarn', 'label': 'Feed barn', 'setback': SB + 3}], SB)
lots('mill', 'L', X100W - 75, X300W + 5, 4); lots('mill', 'R', -470.0, X300W + 5, 3)
# Shop Road's west side, by the shops: the master mechanic, the roundhouse foreman and a shop boarding house
S.row('shoprd', 'R', S.s_of('shoprd', z=-470.0), [{'id': 'rr/farm-house-02', 'label': "Master mechanic's house", 'setback': 14.0,
      'back': [('dibujaron/ws-farmbarn', 0.0, 8.0)]}, 12.0,
      {'id': WS + 'house-green', 'label': 'Roundhouse foreman', 'setback': 12.0}, 12.0,
      {'id': 'rr/frontier-store-front-02', 'label': 'Shop boarding house', 'setback': 10.0}, 6.0,
      FF('Shop lunch counter', v=2)], 10.0, direction=1)
# 100 South's south side: houses, then the farmers' trade toward Front Street
lots('100s', 'R', X300W + 5, X200W - 5, 4); lots('100s', 'R', X200W + 5, X100W - 5, 3)
S.row('100s', 'R', sx('100s', X100W + 5.5), [{'id': 'dibujaron/ws-farmbarn', 'label': "Farmers' wagon yard", 'setback': SB + 3}, 3.0,
      {'id': WS + 'block-1-red-corner', 'label': 'Creamery'}, 2.0, FF('Feed and grain', v=3), 2.0,
      FF('Harness and saddlery', 'mow21-terrah-first-floor-offset-door', v=1), 2.0,
      {'id': 'rr/frontier-store-front-01', 'label': 'Implements', 'setback': SB + 1}], SB)
# 100 West and 300 West, from 100 South down to Mill Street
lots('100w', 'L', Z100S - 32, -228.0, 3, along='z', direction=-1); lots('100w', 'R', -175.0, -235.0, 2, along='z', direction=-1)
lots('300w', 'L', Z100S - 8, -180.0, 2, along='z', direction=-1)

# ---- green yards: irrigated lots between the streets, so the tan dirt streets show against them (as Wellington's) ---
# Not on the business frontages (Main, Center, Front Street, Shop Row's north end, the Mill Street corner), the station
# grounds and the railroad side of Front Street and Shop Row, the industries' sites, or out past the town's edge.
_SP = []
for k_, st_ in S.streets.items():
    for v_ in np.arange(0, st_['s'][-1], 2.0): _SP.append((*S.at(k_, v_)[0], st_['width'] / 2))
_SP = np.array(_SP); from scipy.spatial import cKDTree as _KD; _ST = _KD(_SP[:, :2])
from matplotlib.path import Path as _MP
plan_ = json.load(open(os.path.join(HERE, '..', 'plan.json')))
RESERVED = [('depot', DEPOT)]
for f in plan_['features']:
    if f['name'] in ('Flour mill and elevator', 'Stockyard', 'Freight house', 'Team track', 'Lumber and coal') and f['w']:
        c_ = np.array([f['x'], f['z']]); u_ = unit(f['bearing']); r_ = np.array([u_[1], -u_[0]])
        RESERVED.append((f['name'], np.array([c_ + a_ * u_ * (f['w'] / 2 + 3) + b_ * r_ * (f['l'] / 2 + 3) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])))
_RES_POLYS = [_MP(p_) for _, p_ in RESERVED]
def _frame(x, z): d_ = np.array([x, z]) - O; return float(d_ @ U), float(d_ @ RT)
def yard(x, z):
    if not (X400W - 20 < x < X400E + 45 and z < Z300N + 40): return False
    s_, off_ = _frame(x, z)
    if x < X300W - 5 and abs(z - ZM) > 45 and not (x > X300W - 60 and Z100S > z > -185): return False   # west edge
    if x > 25 and z > Z100N + 45: return False                        # east of the tracks: up to the houses on 100 North
    if FRONT - 8 < off_ < 48 and z < ZM + 40: return False             # Front Street's block toward the tracks, station grounds
    if x > 0 and z < ZM - 10 and x < 90: return False                   # Freight Street and the team track side
    if z < Z100S - 4 and off_ > -130: return False                      # Shop Row and the yard side
    if z < MS(MS_t(min(max(x, X300W), -150.0)))[1] - 70: return False   # south of Mill Street's houses
    if z < -340 and x > shoprd_x(max(z, -725.0)) - 60: return False      # Shop Road, the shop yard and the shops
    if X100W - 10 < x < 20 and abs(z - ZM) < 32: return False           # Main Street's business frontage
    if abs(x - XC) < 32 and ZM < z < ZM + 95: return False             # Center Street's business
    if X100W - 40 < x < X100W + 50 and -345 < z < -260: return False    # the Mill Street corner
    if abs(z - Z100S) < 30 and X100W - 5 < x < XF100S: return False     # 100 South's farmers' trade
    d, i = _ST.query((x, z))
    if d - _SP[i, 2] < 2.5: return False
    if S.track.dist([(x, z)])[0][0] < 8: return False
    if S.creek_gap([(x, z)])[0] < 1.5: return False
    for poly in _RES_POLYS:
        if poly.contains_point((x, z)): return False
    return True
n_yards = S.fill((X400W - 20, -420.0, X400E + 45, Z300N + 45), yard, cell=4.0, label='Yards')

# ---- street trees: poplars on the ditches --------------------------------------------------------------------
for key in ('100n', '200n', '300n', '100w', '200w', '300w', 'center', '200e', '300e', '400e', '100s', '100se', 'shoprow', 'mill', 'freight'):
    L_ = S.streets[key]['s'][-1]
    for side in ('L', 'R'): S.street_trees(key, side, 0.0, L_)
for side in ('L', 'R'): S.street_trees('main', side, 0.0, sx('main', X100W - 60))
S.street_trees('shoprd', 'R', sz('shoprd', -420.0), S.streets['shoprd']['s'][-1])   # the west side only: the shop yard is east

# ---- check, draw, write ------------------------------------------------------------------------------------------
probs = S.check()
# The game plants trees on a grid of about 4 m, so a 2.5 m row came up empty (2027-01-01, seen in game: 4.5 m gives a
# few trees, 7 m a row). Each row is widened about its centreline, up to 7 m, as far as buildings and track allow. After
# the check, which wants rows out of the streets: here the street's own dirt (a later stamp) covers the overlap.
def sat_(A, B):                                                   # two convex outlines overlap
    for P_ in (A, B):
        for i_ in range(len(P_)):
            e_ = P_[(i_ + 1) % len(P_)] - P_[i_]; m_ = np.array([-e_[1], e_[0]]); a_, b_ = A @ m_, B @ m_
            if a_.max() <= b_.min() or b_.max() <= a_.min(): return False
    return True
for t in S.trees_:
    if t['biome'] != 50: continue
    for w_ in np.arange(7.0, t['width'], -0.5):
        n_ = np.array([t['b'][1] - t['a'][1], t['a'][0] - t['b'][0]]) / t['L'] * w_ / 2
        po_ = np.array([t['a'] - n_, t['b'] - n_, t['b'] + n_, t['a'] + n_])
        ed_ = np.vstack([po_[i_] + (po_[(i_ + 1) % 4] - po_[i_]) * np.linspace(0, 1, 30)[:, None] for i_ in range(4)])
        if S.track.dist(ed_)[0].min() >= t['clear'] and not any(sat_(po_, np.array(q['poly'])) for q in S.props):
            t['width'] = float(w_); t['poly'] = po_; break
from matplotlib.path import Path as MPath
for nm_, poly_ in RESERVED:
    dp = MPath(poly_)
    for p in S.props:
        if any(dp.contains_point(q) for q in p['poly']) or any(MPath(p['poly']).contains_point(q) for q in poly_):
            probs.append(f"{p['label'] or p['id']} is on the {nm_} site")
    for k, st in S.streets.items():
        for v in np.arange(0, st['s'][-1], 2.0):
            q, d = S.at(k, v)
            l_ = np.array([-d[1], d[0]]) * st['width'] / 2
            if any(dp.contains_point(q + f_ * l_) for f_ in (-1, -0.5, 0, 0.5, 1)):
                probs.append(f"street {st['name']} runs over the {nm_} site"); break
print(f"{n_yards} yard rectangles; {len(S.streets)} streets, {len(S.props)} props ({sum(1 for p in S.props if p['pad'])} pads)")
for k, st in S.streets.items():
    S._road_object(st)
    if st['crossings']: print(f"  {st['name']}: level crossings at " + ', '.join(f'{(a_ + b_) / 2:.0f} m (rail {y:.2f})' for a_, b_, y in st['crossings']))
for n in S.notes: print('  note:', n)
print(f'{len(probs)} problems' + ''.join('\n  ' + p for p in probs))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
plan = json.load(open(os.path.join(HERE, '..', 'plan.json')))
def draw(xl, zl, fn, fs):
    fig, ax = plt.subplots(figsize=(17, 13))
    xs = np.arange(xl[0], xl[1], 4.0); zs = np.arange(zl[0], zl[1], 4.0)
    G = np.array([[S.ground.h(x, z) for x in xs] for z in zs])
    ax.contour(xs, zs, G, levels=np.arange(1530, 1570, 0.5), colors='#cdbf9f', linewidths=0.4)
    for k, st in S.streets.items():
        for v in np.arange(0, st['s'][-1], 0.5):
            q, d = S.at(k, v); l = np.array([-d[1], d[0]]) * st['width'] / 2
            ax.plot(*np.array([q - l, q + l]).T, '-', color='#d8c39a', lw=1.2, zorder=1)
        m = st['P'][0] + (st['P'][-1] - st['P'][0]) * 0.5 if len(st['P']) == 2 else st['P'][len(st['P']) // 2]
        ax.text(*m, st['name'], fontsize=fs, color='#6b5530', ha='center', va='center', zorder=5, clip_on=True)
    for t in S.trees_:
        ax.add_patch(Polygon(t['poly'], closed=True, fc='#3a7d2c' if t['biome'] == 50 else '#b5d99c', ec='none',
                             alpha=0.85 if t['biome'] == 50 else 0.6, zorder=1.5))
    for sid in np.unique(S.track.sid):
        q = S.track.P[S.track.sid == sid]; ax.plot(q[:, 0], q[:, 2], '-', color='#333', lw=0.8, zorder=2)
    ax.add_patch(Polygon(DEPOT, closed=True, fc='none', ec='#c0392b', lw=1.2, ls='--', zorder=3))
    ax.text(*DEPOT.mean(axis=0), 'HQ depot\n(reserved)', fontsize=fs, color='#c0392b', ha='center', zorder=6)
    for f in plan['features']:
        if f['name'] in ('Flour mill and elevator', 'Stockyard', 'Freight house', 'Lumber and coal', 'Team track') and f['w']:
            c_ = np.array([f['x'], f['z']]); u_ = unit(f['bearing']); r_ = np.array([u_[1], -u_[0]])
            box = [c_ + a_ * u_ * f['w'] / 2 + b_ * r_ * f['l'] / 2 for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            ax.add_patch(Polygon(box, closed=True, fc='#999', alpha=0.35, ec='#666', lw=0.5, zorder=2))
            ax.text(*c_, f['name'], fontsize=fs, color='#444', ha='center', zorder=6, clip_on=True)
    for p in S.props:
        col = '#c0392b' if p['id'].startswith('dibujaron') else '#27ae60'
        ax.add_patch(Polygon(p['poly'], closed=True, fc=col, ec='k', lw=0.3, alpha=0.8, zorder=3))
        if p['label']: ax.text(p['x'], p['z'], p['label'], fontsize=fs * 0.85, zorder=6, clip_on=True)
    ax.set_xlim(*xl); ax.set_ylim(*zl); ax.set_aspect('equal')
    ax.set_title('Myton, the town (red: Western Structures, green: base game; tan: dirt streets; dark green: poplars, '
                 'light green: lawn;\ngrey: industries from plan.json; dashed red: the headquarters depot, reserved)')
    ax.set_xlabel('x, m east'); ax.set_ylabel('z, m north')
    fig.savefig(os.path.join(HERE, fn), dpi=110, bbox_inches='tight'); plt.close(fig)
draw((-760, 520), (-780, 460), 'town.jpg', 5.0)
draw((-260, 120), (-200, 120), 'town-centre.jpg', 7.5)
draw((-600, -20), (-760, -90), 'town-south.jpg', 6.5)

json.dump({'streets': {k: dict(name=v['name'], width=v['width'], points=v['P'].round(2).tolist()) for k, v in S.streets.items()},
           'depot_reserved': DEPOT.round(2).tolist(),
           'props': [dict(id=p['id'], label=p['label'], x=round(p['x'], 2), z=round(p['z'], 2), y=round(p['y'], 2), yaw=round(p['yaw'], 2),
                          parts=p['parts']) for p in S.props]},
          open(os.path.join(HERE, 'town.json'), 'w'), indent=1)
if a.write:
    if probs: sys.exit('not written: fix the problems first')
    mp, n = S.write('Myton'); print(f'{mp}: wrote {n} objects')
