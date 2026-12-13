"""Soldier Creek coal mine track plan: the road's own coal mine, at the horseshoe in lower Soldier Creek canyon.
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

LENGTH = 275.0                   # switch to the end of track 1, at the foot of the face (m)
S_T2 = 120.0                     # track 2's turnout, metres along the spur
OFF_T2 = 4.5                     # track 2 to the right, track centres (m)
S_TIPPLE = (195.0, 265.0)        # the tipple spans both tracks here (m along the spur)

spur = Path(*SW, B_SP, 'Mine spur (tipple track 1)', 'spur').straight(LENGTH)
T(spur)
t2 = turnout_to_offset(spur, S_T2, OFF_T2, 0, R=120, frog=9.5, name='Tipple track 2', kind='spur')
t2.straight(LENGTH - 5.0 - S_T2 - t2.length())          # ends 5 m short of track 1's end
T(t2)

# no two tracks closer than 4.4 m away from their shared switches
for i, p1 in enumerate(tracks):
    for p2 in tracks[i + 1:]:
        A, B = p1.array(), p2.array(); D = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
        bad = [(a_, b_) for a_, b_ in zip(*np.nonzero(D < 4.4)) if min(np.hypot(*(A[a_] - np.array(q))) for q in (p1.pts[0], p2.pts[0], B[0], A[0])) > 40]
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
mid = sum(S_TIPPLE) / 2
x, z, b = beside(spur, mid, OFF_T2 / 2); features.append(('Tipple (over tracks 1 and 2)', x, z, b, 16, S_TIPPLE[1] - S_TIPPLE[0]))
x, z, b = beside(spur, LENGTH + 35, 0); features.append(('Mine portal (in the face at the head of the draw)', x, z, b, 10, 10))
x, z, b = beside(spur, LENGTH + 10, -18); features.append(('Fan house and powder house', x, z, b, 12, 12))
x, z, b = beside(spur, 110, -8); features.append(('Mine office (north bank)', x, z, b, 4, 4))   # no camp: off the scene (author)
features.append(('Switch on the main (N-ml)', *SW, B_SP, 0, 0))

# ---- report: ground under each track, relative to the main's rail at the switch ----------------------------------------
PRE = 'C:/Users/dibuj/dev/uw-terrain-precarve'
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
Y0 = _n['position'][1]; DS = spur.length() / 6
LEVEL = Y0 + 0.5
spur.profile = [[0.0, round(Y0, 3)], [round(DS, 2), round(Y0 - 0.7, 3)], [round(2 * DS, 2), round(Y0, 3)],
                [S_T2 - 5.0, round(LEVEL, 3)], [round(spur.length() + 1, 1), round(LEVEL, 3)]]
json.dump({'tracks': [{**({'profile': p.profile} if getattr(p, 'profile', None) else {}), 'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None} for p in tracks],
           'turntables': [],
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track; level at node y {LEVEL:.2f}')
