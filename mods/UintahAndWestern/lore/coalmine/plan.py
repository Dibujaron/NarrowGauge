"""Tavaputs No. 2 (the Soldier Creek coal mine) track plan: the road's own coal mine, at the horseshoe in lower Soldier Creek canyon.
usage (from the mod folder): python lore/coalmine/plan.py
Writes lore/coalmine/plan.json (tracks for tools/yard_to_map.py --site cm) and prints the ground along each track.

The site (surveyed 2026-12-12 on the pre-carve ground; lore/coalmine/README.md): the line climbs out of the Mancos desert
on the km 22-26 loops and meets the Book Cliffs at about km 27. At km 28.6-29.4 it runs into the first side draw from the
east, round a tight horseshoe at the draw's head (km 29.01, about R 60) and back out along the north wall on a 210 m
straight (km 29.08-29.29, bearing 302). The coal seams cross the line here, in the ledgy slope at the foot of the cliffs
(author, 2026-12-12: the mine close to the main, where the seam crosses it).

Run that straight on downhill past the horseshoe (bearing 122) and it lands on the draw floor: the ground stays within
about 3 m of the switch's rail height for 250 m, then the draw head rises 14 m in the next 50 m and 40 m in 150 m. That face is the mine's.

Layout:
- Switch on the main at N-ml-fd31-029079 (km 29.079), the straight's lower end, where the main turns into the horseshoe.
  The spur runs straight on; the main curves away (its frog ~13 m out, inside both segments). Facing for trains coming
  down from the summit; a train up from Wellington pulls past onto the straight and shoves in.
- Spur: down 0.7 m with the main through the frog, back up to the switch's height at 92 m, up 0.5 m more by 115 m, then
  level to the face (see the profile below: the game's 3D frog check). Track 1 runs to the face, under the tipple.
- Track 2 on the right (the draw floor's side, ground a few metres lower than the spur), from a turnout ~120 m in,
  also under the tipple: a two-track tipple, empties shoved in, loads pulled.
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, ladder_track, turnout_to_offset

M_ = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
SW_ID = 'N-ml-fd31-029079'
_n = M_['graph']['nodes'][SW_ID]
SW = (_n['position'][0], _n['position'][2]); B_SP = (_n['rotation'][1] + 180.0) % 360   # downhill along the straight
tracks, features = [], []
def T(p): tracks.append(p); return p
def beside(path, s, off):                                # off > 0: right of the path
    x, z, b = point_on(path, s); r = math.radians(b)
    return x + off * math.cos(r), z - off * math.sin(r), b

# Layout v2 (author, 2026-12-13: align the tracks with the draw, curve them where the tipple sits over them; a supplies
# track; somewhere for loaded cars to run down to; the top of the track ran under the mine head). The draw floor climbs
# ~7% to the bend at about 250 m and ~10% beyond it, so no track follows the floor: track 1 keeps to the north side at
# 1.5% up to the tipple, curves left with the draw at the bend, and climbs 2.5% above the tipple for gravity: empties are
# shoved up above the tipple, dropped through it one at a time, and the loads run down onto the loads track below.
DS = 275.0 / 6                   # the first lay's node spacing: the switch's frog fix keeps nodes at DS and 2 DS
S_CURVE = 230.0                  # track 1 curves left with the draw here...
R_CURVE, TURN = 100.0, -32.0     # ...round the bend (the tipple stands on this curve)
L_UP = 50.0                      # straight up the upper draw above the curve: the empties
S_TIPPLE = S_CURVE + R_CURVE * math.radians(abs(TURN)) / 2   # the tipple, mid-curve
S_LOADS = (2 * DS, 205.0)        # loads track (right, 4.5 m): its switches on track 1, both before the curve
S_SUP, L_SUP = 120.0, 16.0       # supplies track (left, 4.5 m): a one-car stub on the north side (author, 2026-12-13)
OFF_HOUSE = -6.0                 # the supply house's centre line off track 1: on the old (60 m) stub's line, 1.5 m out
                                 # so its south wall (house x +-3.07) clears cars on track 1 by ~1.6 m
G_YARD, G_UP = 0.015, 0.025      # up from 2 DS to the tipple; above the tipple

spur = Path(*SW, B_SP, 'Mine spur (tipple track 1)', 'spur').straight(DS).straight(DS).straight(S_CURVE - 2 * DS)
spur.curve(R_CURVE, TURN).straight(L_UP)
LENGTH = spur.length()
T(spur)
loads = ladder_track(spur, S_LOADS[0], S_LOADS[1], 4.5, R=120, frog=9.5, name='Loads track', kind='spur')
T(loads)
sup = turnout_to_offset(spur, S_SUP, -4.5, L_SUP, R=120, frog=9.5, name='Supplies track', kind='spur')
T(sup)

# no two tracks closer than 4.4 m away from their shared switches
for i, p1 in enumerate(tracks):
    for p2 in tracks[i + 1:]:
        A, B = p1.array(), p2.array(); D = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
        bad = [(a_, b_) for a_, b_ in zip(*np.nonzero(D < 4.4)) if min(np.hypot(*(A[a_] - np.array(q))) for q in (p1.pts[0], p2.pts[0], p1.pts[-1], p2.pts[-1])) > 50]   # a turnout at R 120 reaches 4.5 m centres ~47 m out
        if bad: print(f'FOUL: {p1.name} / {p2.name} at {A[bad[0][0]]}')
# clear of the main (the horseshoe curves away right of the spur's start)
mains = [(n['position'][0], n['position'][2]) for k, n in M_['graph']['nodes'].items()
         if k.startswith('N-ml-') and 28700 <= int(k.rsplit('-', 1)[1]) <= 29400 and k != SW_ID]
for p_ in tracks:
    A = p_.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    far = A[d > 30]
    if len(far):
        dm = min(math.dist(q, m) for q in far for m in mains)
        print(f'{p_.name}: nearest main-line node beyond 30 m from its start: {dm:.1f} m')

# ---- features ------------------------------------------------------------------------------------------------------------
x, z, b = beside(spur, S_TIPPLE, 0.0); features.append(('Tipple (over track 1, on the curve)', x, z, b, 16, 23))
S_HEAD = LENGTH + 15.6          # rr/robinson-mine-head's near face (local z -9.6) 6 m past the rails' end
x, z, b = beside(spur, S_HEAD, 0); features.append(('Mine head (past track 1\'s end, on its pad)', x, z, b, 20, 20))
# supply house on the old stub's line, just past the one-car stub's bumper, its long axis along the track (author,
# 2026-12-13: the house by the 60 m stub was dug too far into the hill; put it where the track was). Track 1's s at the
# stub's end, by projection; rr/engine-supply-house z -11.89..12.85, the mine office (rr/coal-dealer-shed, 3.6 m) past it.
_e = np.array(sup.pts[-1]); _A = spur.array(); _d = np.r_[0, np.cumsum(np.hypot(*np.diff(_A, axis=0).T))]
S_SUP_END = float(_d[np.argmin(np.hypot(*(_A - _e).T))])
S_HOUSE = S_SUP_END + 3.0 + 11.89                 # house origin: its near end 3 m past the bumper
S_OFFICE = S_HOUSE + 12.85 + 1.5 + 1.82
x, z, b = beside(spur, S_HOUSE, OFF_HOUSE); features.append(('Supply house (past the supplies stub, on its line)', x, z, b, 6, 25))
x, z, b = beside(spur, S_OFFICE, OFF_HOUSE); features.append(('Mine office (past the supply house)', x, z, b, 4, 4))   # no camp: off the scene (author)
features.append(('Switch on the main (N-ml)', *SW, B_SP, 0, 0))

# ---- report: ground under each track, relative to the main's rail at the switch ----------------------------------------
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRE = _tp.PRECARVE
import rrterrain as rt
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
y_sw = _n['position'][1] - 0.6                           # node y = rail + 0.6 lift
for p_ in tracks:
    A = p_.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    q = np.arange(0, d[-1] + 1e-6, 25.0)
    g = [TER.height(float(np.interp(s, d, A[:, 0])), float(np.interp(s, d, A[:, 1]))) - y_sw for s in q]
    print(f'{p_.name:32s} {d[-1]:6.0f} m  ground-rail(switch): ' + ' '.join(f'{h:5.1f}' for h in g))

# the spur's own heights (yard_to_map "profile", node y). The game builds a switch only if the two diverging legs' rails
# meet in 3D within 2 cm (Track.SwitchGeometry.LayOutLegs, Core.LineSegment.Intersects): the spur's other leg here is the
# main falling ~2.2% into the horseshoe, so the spur must leave on that grade through the frog (~11 m out). Its first node
# (yard_to_map spaces the 275 m straight at 275/6 m) sits 0.7 m down with a level pitch (its neighbours at the switch's
# height): 0.3 cm at the frog, on the game's curves at 3 ft (2026-12-13; the first lay, up 1 m from the switch, missed
# by 15 cm and the switch failed in game). Then up to level before track 2's turnout at 120 m.
Y0 = _n['position'][1]
# The first node's dip under the switch: with the loads track's switch at 2 DS, yard_to_map fits that switch's cluster to a
# plane and the first node takes the plane's pitch (-0.86 deg, the yard's 1.5%), not a level one; the frog's 3D gap is
# then least at a 0.5 m dip (0.0 cm simulated; 0.7 m gave 2.5 cm, over the game's 2 cm). Check with the 3D frog test.
DIP = 0.4                         # asked; the plane fit lowers the node ~0.1 m, so it lands near 0.5 m
LEVEL = Y0 + G_YARD * (S_TIPPLE - 2 * DS)                # rail height at the tipple (node y)
spur.profile = [[0.0, round(Y0, 3)], [round(DS, 2), round(Y0 - DIP, 3)], [round(2 * DS, 2), round(Y0, 3)],
                [round(S_TIPPLE, 1), round(LEVEL, 3)], [round(LENGTH + 1, 1), round(LEVEL + G_UP * (LENGTH + 1 - S_TIPPLE), 3)]]
# the mine head's pad (tools/pit_dig.py --plan lore/coalmine/plan.json): a level bench at the ground line under track 1's
# end (node y - 0.6), cut back into the upper draw, so the building stands at the rails' level 6 m past their end
# instead of up the 10% floor above them (author, 2026-12-13: the top of the tracks sat under the building)
H_PAD = spur.profile[-1][1] - 0.6 - G_UP * 1.0
def line_at(off, s0, s1): return [[round(c, 2) for c in beside(spur, s_, off)[:2]] for s_ in np.arange(s0, s1 + 0.1, 5.0)]
PIT = {'face': 1.2, 'top': 14.0, 'parts': [
    {'kind': 'floor', 'name': 'mine head pad', 'h': round(H_PAD, 2), 'radius': 11.0, 'depth': 9.0,   # footprint x -6.6..14
     'lines': [line_at(3.7, LENGTH - 3, S_HEAD + 11)]},
    # the supply house and office's bench past the stub's bumper, on the old stub's roadbed, level with track 1 at the house
    # (radius 4: the house is 6.1 m wide), so it cuts only ~2.5 m past the old roadbed into the north side
    {'kind': 'floor', 'name': 'supply house pad', 'h': round(Y0 + G_YARD * (S_HOUSE - 2 * DS), 2),
     'radius': 4.0, 'depth': 9.0, 'lines': [line_at(OFF_HOUSE, S_HOUSE - 13.5, S_OFFICE + 2.5)]}]}
json.dump({'tracks': [{**({'profile': p.profile} if getattr(p, 'profile', None) else {}), 'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None} for p in tracks],
           'turntables': [], 'pit': PIT,
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track; track 1 {LENGTH:.0f} m, supplies {sup.length():.0f} m (house at s {S_HOUSE:.0f}, ends {S_OFFICE + 2:.0f}), tipple at {S_TIPPLE:.0f} m (node y {LEVEL:.2f}), end node y {spur.profile[-1][1]:.2f}')
