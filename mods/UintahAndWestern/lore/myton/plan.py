"""Myton track plan on the in-game terrain.
usage (from the mod folder): python lore/myton/plan.py
Writes lore/myton/plan.json (track polylines) and plan-overview.jpg / plan-yard.jpg."""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, turnout_to_offset, ladder_track

appr = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'approach-3pct.json')))
AX, AZ = np.array(appr['x']), np.array(appr['z'])
i = int(np.argmin(np.abs(AZ + 1800)))                     # the approach tangent starts near z = -1800
B_MAIN = math.degrees(math.atan2(AX[-1] - AX[i], AZ[-1] - AZ[i]))
tracks, features = [], []
def T(p): tracks.append(p); return p

# ---- main line --------------------------------------------------------------------------------
south = Path(float(AX[0]), float(AZ[0]), 0, "Main line (from Wellington)", 'main')
south.pts = [(float(x), float(z)) for x, z in zip(AX[AZ >= -2600][:], AZ[AZ >= -2600][:])][:]  # approach inside the map
south.pts = [p for p in south.pts if p[1] <= AZ[i]]
T(south)
M = T(Path(float(AX[i]), float(AZ[i]), B_MAIN, 'Main line', 'main'))
sO = math.hypot(AX[i], AZ[i])                             # chainage of the map origin on M
M.straight(sO + 120).mark('North yard limit').curve(300, -32)
# find where this heading meets the river, and put the Bridge across it
river = np.array([p['position'] for p in json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['objects']['duchesne-river']['params']['points'].values()])
probe = Path(*M.end, M.b).straight(800, step=2).array()
dmin = np.min(np.hypot(probe[:, None, 0] - river[None, :, 0], probe[:, None, 1] - river[None, :, 2]), axis=1)
d_cross = float(np.argmin(dmin) * 2)
M.straight(d_cross - 55).mark('Bridge S').straight(110).mark('Bridge N').straight(200)
# North of the Bridge there is one line: the Vernal Subdivision, north-northeast to Roosevelt, then east to Fort Duchesne
# and Vernal (author, 2026-12-07; the Roosevelt-Whiterocks branch and the old North Junction are gone).
V = T(Path(*M.end, M.b, 'Vernal Subdivision (to Roosevelt, Fort Duchesne, Vernal)', 'main'))
V.curve(320, 47).straight(2200)
# Mountain Home Branch: leaves the Vernal Subdivision a few hundred metres past the Bridge at Lake Fork Jct, then swings
# west-northwest to the Lake Fork River, which it follows up to Upalco and Mountain Home. Plain junction, no wye:
# its trains run into Myton (author, 2026-12-07).
TB = T(turnout_to_offset(V, 320, -6, 0, name='Mountain Home Branch (up the Lake Fork: Upalco, Altamont, Mountain Home, Moon Lake)', kind='branch'))
TB.to_bearing(280, 350); TB.straight(2800)
features.append(('Lake Fork Jct', *point_on(V, 320), 0, 0))

# ---- yard (west of the main) -------------------------------------------------------------------
s_south, s_north = sO - 1380, sO - 380
T(ladder_track(M, s_south, s_north, -4.5, name='Passing track / arrival-departure', kind='pass'))
for k in range(6):
    off = -9.0 - 4.5 * k
    Y = T(ladder_track(M, s_south + 30 + 10 * k, s_north - 30 - 10 * k, off, R=120, frog=12, name=f'Yard {k+1}', kind='yard'))
YL = T(turnout_to_offset(M, s_north + 15, -40, 0, R=120, frog=12, name='Yard lead', kind='yard'))
features.append(('Yard lead (switching from the town end)', *YL.end, 0, 0, 0))

# ---- town end: the town lies west of the main around the depot; industries face it across the tracks ----
def beside(path, s, off):
    x, z, b = point_on(path, s); r = math.radians(b)
    return x + off * math.cos(r), z - off * math.sin(r), b
# industry spur off the yard lead, curving west along the south edge of town: flour mill, then the stockyard at the far end
IS = T(Path(*point_on(YL, 60)[:2], point_on(YL, 60)[2], 'Industry spur (flour mill, stockyard)', 'spur'))
IS.to_bearing(B_MAIN - 90, 110).straight(260)
features.append(('Flour mill and elevator', *beside(IS, IS.length() - 200, -20), 45, 22))
features.append(('Stockyard', *beside(IS, IS.length() - 40, -24), 70, 30))
u = (math.sin(math.radians(B_MAIN)), math.cos(math.radians(B_MAIN)))
s_edge = M.pts[0][0] * 0 + max((p[0] - M.pts[0][0]) * u[0] + (p[1] - M.pts[0][1]) * u[1] for p in IS.pts[-60:]) + 25  # town starts north of the spur
s_top = sO + 160
features.append(('Town of Myton', *beside(M, (s_edge + s_top) / 2, -190), s_top - s_edge, 320))
T(ladder_track(M, sO - 200, sO - 20, -5, name='Station track (passenger train)', kind='pass'))
x, z, b = beside(M, sO - 110, -14); features.append(('Depot', x, z, b, 30, 9))
# east side, south to north: stock pens (edge of town, downwind), flour mill, house track, lumber and coal
T(ladder_track(M, sO - 190, sO + 110, 8, name='House track (freight house, team track, lumber and coal; double-ended)', kind='spur'))
features.append(('Lumber and coal', *beside(M, sO + 45, 26), 60, 20))
x, z, b = beside(M, sO - 170, 20); features.append(('Freight house', x, z, b, 45, 12))
x, z, b = beside(M, sO - 90, 18); features.append(('Team track', x, z, b, 60, 6))

# ---- engine terminal and shops: west of the yard, alongside its north half ------------------------
# The engine lead leaves the outside yard track near the north ladder and runs back south, so engines
# off arriving trains reach coal, water and the turntable through the yard, without crossing the main.
lead = T(turnout_to_offset(Y, Y.length() - 190, -28, 0, R=100, frog=30, name='Engine lead', kind='engine', reverse=True))
lead.straight(60).mark('Coal, water, sand')
features.append(('Coal, water, sand', *beside(lead, lead.length() - 20, 8), 0, 0))
tt_r = 10; bl = math.radians(lead.b)
x2, z2 = lead.end[0] + tt_r * math.sin(bl), lead.end[1] + tt_r * math.cos(bl)
features.append(('Turntable', x2, z2, 0, 2 * tt_r, 2 * tt_r))
west = (B_MAIN - 90) % 360
for k, ang in enumerate(np.linspace(-30, 30, 5)):
    a = math.radians(west + ang)
    T(Path(x2 + tt_r * math.sin(a), z2 + tt_r * math.cos(a), west + ang, f'Roundhouse stall {k+1}', 'engine').straight(28))
features.append(('Roundhouse (5 stalls)', x2 + 40 * math.sin(math.radians(west)), z2 + 40 * math.cos(math.radians(west)), 0, 0, 0))
a = math.radians(lead.b)
# Shop lead: from the outside yard track's south end, so cars and dead engines reach the shops without the turntable.
SL = T(turnout_to_offset(Y, 250, -28, 0, R=100, frog=30, name='Shop lead (from the south end of the yard)', kind='engine'))
sx, sz = x2 + tt_r * math.sin(a), z2 + tt_r * math.cos(a); ex, ez = SL.end
shop = T(Path(sx, sz, lead.b, 'Shop track (turntable to shop lead)', 'engine')).straight((ex - sx) * math.sin(a) + (ez - sz) * math.cos(a))
shop.pts[-1] = SL.end
# back shops: two tracks through the building (east side of the shop track)
T(turnout_to_offset(shop, 15, -6, 100, name='Back shop track 2', kind='engine'))
features.append(('Back shops: heavy repairs (2 tracks)', *beside(shop, 105, -4), 90, 12))
# car shop: two stub tracks (west side), entered from the shop lead end
T(turnout_to_offset(shop, shop.length() - 8, 8, 60, R=60, frog=20, name='Car shop track 1', kind='engine', reverse=True))
T(turnout_to_offset(shop, shop.length() - 8, 13, 60, R=60, frog=20, name='Car shop track 2', kind='engine', reverse=True))
features.append(('Car shop: car repairs (2 tracks)', *beside(shop, 85, 11), 50, 14))

# ---- River Branch: leaves the south throat, west-northwest up the river plain (Theodore lies upriver) ----
D = T(turnout_to_offset(M, sO - 1450, -6, 0, name='River Branch (to Bridgeland, Theodore, Tabiona, Hanna)', kind='branch', reverse=True))
D.to_bearing(302, 220)
# River Jct: the turnout faces Wellington; a wye leg into the yard (still to fit) lets branch trains run either way.
features.append(('River Jct (wye to add)', *point_on(M, sO - 1450), 0, 0))
D.straight(2200)

for label, (x, z), b in M.marks: features.append((label, x, z, b, 0, 0))

json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts]} for p in tracks],
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks)/1000:.1f} km of track; main bearing {B_MAIN:.1f} deg')
