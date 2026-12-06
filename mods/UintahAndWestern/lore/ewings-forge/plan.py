"""Ewing's Forge (Myton) track plan on the in-game terrain.
usage (from the mod folder): python lore/ewings-forge/plan.py
Writes lore/ewings-forge/plan.json (track polylines) and plan-overview.jpg / plan-yard.jpg."""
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
south = Path(float(AX[0]), float(AZ[0]), 0, 'Main line (from Wellington)', 'main')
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
M.straight(d_cross - 55).mark('Bridge S').straight(110).mark('Bridge N').straight(200).mark('North Junction')
V = T(Path(*M.end, M.b, 'Vernal line (to Fort Duchesne, Vernal)', 'main'))
V.curve(260, 82).straight(2600)
R_ = T(Path(*M.end, M.b, 'Roosevelt - Whiterocks branch', 'branch'))
R_.curve(320, 47).straight(2200)

# ---- yard (west of the main) -------------------------------------------------------------------
s_south, s_north = sO - 1380, sO - 380
T(ladder_track(M, s_south, s_north, -4.5, name='Passing track / arrival-departure', kind='pass'))
for k in range(6):
    off = -9.0 - 4.5 * k
    T(ladder_track(M, s_south + 30 + 10 * k, s_north - 30 - 10 * k, off, R=120, frog=12, name=f'Yard {k+1}', kind='yard'))
T(turnout_to_offset(M, s_north + 15, -40, 160, R=120, frog=12, name='Yard lead (switching from the town end)', kind='yard'))

# ---- house track, freight house, depot (north end, by the town) --------------------------------
T(turnout_to_offset(M, sO - 260, 8, 200, name='House track (freight house, team track)', kind='spur'))
def beside(path, s, off):
    x, z, b = point_on(path, s); r = math.radians(b)
    return x + off * math.cos(r), z - off * math.sin(r), b
x, z, b = beside(M, sO - 120, -12); features.append(('Depot', x, z, b, 30, 9))
x, z, b = beside(M, sO - 170, 20); features.append(('Freight house', x, z, b, 45, 12))
x, z, b = beside(M, sO - 90, 18); features.append(('Team track', x, z, b, 60, 6))

# ---- engine terminal and shops (east of the main, mid-yard) -------------------------------------
lead = T(turnout_to_offset(M, sO - 520, 75, 0, R=100, frog=40, name='Engine lead', kind='engine', reverse=True))
lead.straight(60).mark('Coal, water, sand')
features.append(('Coal, water, sand', *beside(lead, lead.length() - 20, 10), 0, 0))
tt_r = 10; bl = math.radians(lead.b)
x2, z2 = lead.end[0] + tt_r * math.sin(bl), lead.end[1] + tt_r * math.cos(bl)
features.append(('Turntable', x2, z2, 0, 2 * tt_r, 2 * tt_r))
east = (B_MAIN + 90) % 360
for k, ang in enumerate(np.linspace(-45, 45, 9)):
    a = math.radians(east + ang)
    T(Path(x2 + tt_r * math.sin(a), z2 + tt_r * math.cos(a), east + ang, f'Roundhouse stall {k+1}', 'engine').straight(28))
features.append(('Roundhouse (9 stalls)', x2 + 40 * math.sin(math.radians(east)), z2 + 40 * math.cos(math.radians(east)), 0, 0, 0))
a = math.radians(lead.b)
shop = T(Path(x2 + tt_r * math.sin(a), z2 + tt_r * math.cos(a), lead.b, 'Back shop track', 'engine')).straight(170)
features.append(('Back shops: the rebuild program', *beside(shop, 100, -18), 90, 24))
features.append(('Car shop', *beside(shop, 100, 16), 60, 14))

# ---- stockyard (south end, east side) -----------------------------------------------------------
T(turnout_to_offset(M, sO - 1560, 9, 150, name='Stock pens', kind='spur'))
features.append(('Stockyard', *beside(M, sO - 1480, 32), 110, 30))

# ---- Duchesne branch: leaves the south throat, west-northwest up the river plain (Duchesne lies upriver) ------------------
D = T(turnout_to_offset(M, sO - 1450, -6, 0, name='Duchesne branch (to Bridgeland, Duchesne)', kind='branch', reverse=True))
D.to_bearing(302, 220)
D.straight(2200)
T(turnout_to_offset(D, 450, 8, 160, name='Flour mill and elevator', kind='spur'))
features.append(('Flour mill', *beside(D, 540, 28), 50, 25))
T(turnout_to_offset(D, 800, -8, 140, name='Lumber and coal dealer', kind='spur'))
features.append(('Lumber and coal', *beside(D, 880, -28), 80, 20))

for label, (x, z), b in M.marks: features.append((label, x, z, b, 0, 0))

json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts]} for p in tracks],
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks)/1000:.1f} km of track; main bearing {B_MAIN:.1f} deg')
