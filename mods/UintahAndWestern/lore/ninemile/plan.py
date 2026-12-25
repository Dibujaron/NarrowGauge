"""Nine Mile gravel pit track plan: the road's ballast pit, in the Sheep Canyon fan, Nine Mile Canyon.
usage (from the mod folder): python lore/ninemile/plan.py
Writes lore/ninemile/plan.json (tracks for tools/yard_to_map.py --site nm) and prints the ground along each track.

The site (surveyed 2026-12-12 on the pre-carve ground): the main line runs dead straight at bearing 19.3 deg from km 55.9
to 56.76, level to about km 56.48 and then falling ~1%. The Sheep Canyon side canyon opens to the west (left, facing
up-km) between km 56.3 and 56.7 and spreads a broad gravel apron ~200 m wide that rises gently away from the main
(about +2 m at 20 m out, +4 m at 50 m, +8 m at 95 m). The creek is on the other side, beyond the Sheep Canyon siding
(km 56.13-56.38, right side, a milestone). The pit is dug into the apron: its tracks fan out across it, and the rising
ground beyond their ends is the pit face.

Layout, after the base game's Rock Products pit at Dillsboro (a fan of loading tracks and a runaround; author,
2026-12-12), at about half its size:
- Pit lead: off the main at N-ml-f589-056176 (left; a facing switch for trains from Wellington), just past the Sheep
  Canyon siding's south switch, swinging away from the main to run north across the apron (~60 m off at its end).
- Runaround beside the lead, on the main's side: ~145 m switch to switch, for a train that came up from Wellington
  with the engine ahead. A train from Myton backs in and needs none. Once the Sheep Canyon siding is built, that works
  too.
- Ladder near the far end: three loading tracks off the lead, and the lead itself as the fourth. At one line across
  them (S_BEND) each bends a little further left than the last, so the four splay into the pit face at the foot of the
  spur north of the canyon mouth. Track 4 is the company's own (MoW ballast); 1-3 load ballast for sale.
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, turnout_to_offset, ladder_track, ladder

M_ = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
SW_ID = 'N-ml-f589-056176'
_n = M_['graph']['nodes'][SW_ID]
SW = (_n['position'][0], _n['position'][2]); B_ML = _n['rotation'][1]
G = Path(*SW, B_ML, 'main line (not laid here)').straight(600)       # the main, straight here (km 55.9-56.76)
tracks, features = [], []
def T(p): tracks.append(p); return p
def beside(path, s, off):
    x, z, b = point_on(path, s); r = math.radians(b)
    return x + off * math.cos(r), z - off * math.sin(r), b

LEAD_TURN = -6.0                # the lead swings this much further left once clear of the turnout: away from the main
S_RA = (75.0, 200.0)             # runaround, metres along the lead (right of it: between the lead and the main)
S_LAD = 215.0                    # ladder, metres along the lead
S_BEND = 320.0                   # beyond the ladder all tracks bend at this line across the lead (m along it)
# (2026-12-13, author: the tracks ran into the wall at the canyon's north spur and the bench cut into it. The ladder and
# bend line moved 35 m back toward the main, so the tracks keep their lengths and end at ~390 m, short of the wall.)
REACH = 70.0                    # and run on this far past it (m, along the lead's direction)
FAN = [0.0, 0.0, -6.0, -12.0]    # extra bend left beyond the bend line: the lead, then the tracks outward. The lead and
# track 2 stay parallel, 5.2 m apart: the base game's stone hopper (the loading bin) is built over two tracks, legs at
# its sides and centre and track centres 2.6 m either side of it (mesh, scenery-structures02; author, 2026-12-13: "the
# loading bins are designed for two tracks, not one").
LAD_OFF = [-5.2, -9.7, -14.2]    # tracks 2-4 off the lead at the ladder (m)

lead = Path(*SW, B_ML, 'Pit lead (loading track 1)', 'main').curve(120, -12).straight(15).curve(200, LEAD_TURN)
lead.straight(S_LAD - lead.length() + 30)                           # on to just past the ladder's switch
T(ladder_track(lead, *S_RA, 4.5, R=120, frog=9.5, name='Runaround', kind='pass'))

lad, starts = ladder(lead, S_LAD, LAD_OFF, R=120, frog=9.5)
lad.name, lad.kind = 'Pit ladder', 'spur'; T(lad)
names = ['Loading track 2', 'Loading track 3', 'Loading track 4 (company ballast)']
xb, zb, bb = point_on(lead, S_BEND); ub = math.radians(bb)
def along(q): return (q[0] - xb) * math.sin(ub) + (q[1] - zb) * math.cos(ub)   # metres past the bend line
for p_, nm, bend in zip(starts, names, FAN[1:]):
    p_.name, p_.kind = nm, 'spur'
    p_.straight(max(0.0, -along(p_.end)))
    if bend: p_.curve(150, bend)
    u = math.radians(p_.b); xe, ze, _ = point_on(lead, S_BEND); xe += math.sin(ub) * REACH; ze += math.cos(ub) * REACH
    p_.straight(max(15.0, along(p_.end) and (REACH - along(p_.end)) / max(math.cos(math.radians(bend)), 0.5))); T(p_)
lead.straight(S_BEND + REACH - lead.length())
tracks.insert(0, lead)
# no two tracks closer than 4.4 m away from their shared switches
for i, p1 in enumerate(tracks):
    for p2 in tracks[i + 1:]:
        A, B = p1.array(), p2.array(); D = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
        bad = [(a_, b_) for a_, b_ in zip(*np.nonzero(D < 4.4)) if min(np.hypot(*(A[a_] - np.array(q))) for q in (p1.pts[0], p2.pts[0], B[0], A[0])) > 40]
        if bad: print(f'FOUL: {p1.name} / {p2.name} at {A[bad[0][0]]}')

# ---- features ------------------------------------------------------------------------------------------------------------
S_BIN = 360.0                    # the loading bin's centre, m along the lead (over the lead and track 2)
x, z, b = beside(lead, S_BIN, LAD_OFF[0] / 2); features.append(('Loading bin (stone hopper over tracks 1 and 2)', x, z, b, 11, 19))
x, z, b = beside(lead, S_BEND + REACH + 25, -20); features.append(('Pit face (gravel bank, foot of the spur)', x, z, b, 90, 30))
x, z, b = beside(lead, 160, 25); features.append(('Pit camp and section house (between the runaround and the main)', x, z, b, 30, 25))
features.append(('Switch on the main (N-ml)', *SW, B_ML, 0, 0))

# ---- the pit (tools/pit_dig.py), after Dillsboro: the tracks and the tipple on a bench at about rail height, the pit
# itself a hole beside them, 8 m deeper, dug into the apron west of the fan (faces up to ~20 m), and a ramp road from
# its floor up the pit's east wall to the bench at the tipple, where the wagons come up to the loading tracks. The main's side stays open: the
# ground there is already at bench height.
PIT_FROM = 190.0                 # the bench starts this far along the lead (m): short of the runaround's north switch (200)
BENCH_RISE = 3.8                 # the bench over the switch's rail (m). The apron rises along the lead and is 3-6 m over
# the switch at the bench; the first bench (0.8 m) sat in a trench 3-6 m below the ground around it, with an undug strip
# left between it and the hole (author, 2026-12-13: "depressed below surrounding terrain a bit for no clear reason").
# At 3.8 m it is cut ~1-3 m on the pit side and on fill toward the main: a level bench across a sloping apron. The tiers
# and ramps are set from it, so they rose with it.
BENCH = _n['position'][1] - 0.6 + BENCH_RISE
HOLE = BENCH - 8.0
def _part(p_, s_from):
    A = p_.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]; return A[d >= s_from]
def _xz(L_): return [[round(float(a_), 2), round(float(c_), 2)] for a_, c_ in L_]
bench_lines = [_part(lead, PIT_FROM)] + [p_.array() for p_ in tracks if p_.kind == 'spur']
# Three tiers, worked at different times (author, 2026-12-13: bigger, into the canyon behind, uneven tiers): the old hole
# at the canyon mouth, deepest; a middle tier on the apron north-west of it; the newest, highest tier cut into the canyon
# floor itself, where the faces stand tallest. Ramps join them; each tier's faces are benched a little differently.
MID, UPPER = BENCH - 3.0, BENCH + 14.0
hole_line = [beside(lead, 285, -92)[:2], beside(lead, 345, -100)[:2], beside(lead, 370, -135)[:2]]   # the canyon mouth's apron
mid_line = [beside(lead, 380, -165)[:2], beside(lead, 420, -190)[:2], beside(lead, 450, -215)[:2]]   # apron, 19-26 m over the bench
up_line = [beside(lead, 478, -236)[:2], beside(lead, 512, -246)[:2]]    # the canyon floor, 32-49 m (floor 12 m up)
yard_line = [beside(lead, 290, -38)[:2], beside(lead, 330, -38)[:2], beside(lead, 362, -34)[:2]]
ramp_pts = [(*beside(lead, 378, -27)[:2], BENCH), (*beside(lead, 360, -42)[:2], BENCH), (*beside(lead, 290, -60)[:2], HOLE)]   # from the bench
# floor beside track 4 (level ~23 m, so the road runs onto the bench rather than stopping at its edge), then down the
# hole's east wall, ~75 m, 11%
ramp2 = [(*beside(lead, 350, -125)[:2], HOLE), (*beside(lead, 392, -160)[:2], MID)]      # hole up to the middle tier, ~55 m
ramp3 = [(*beside(lead, 440, -205)[:2], MID), (*beside(lead, 488, -238)[:2], UPPER)]    # middle up to the upper tier, ~60 m
pit = {'face': 1.5, 'top': 22.0, 'parts': [
    {'kind': 'floor', 'name': 'track bench', 'h': round(BENCH, 2), 'radius': 14.0, 'depth': 12.0, 'steps': {'h': 4.0, 'w': 3.0}, 'lines': [_xz(L_) for L_ in bench_lines]},
    # the strip between track 4 and the ramp road, levelled into the bench (author, 2026-12-13: left standing 2-4 m, it
    # came out jagged, too low for the bench's 4 m lifts); one plain face from it down to the ramp
    {'kind': 'floor', 'name': 'bench by the ramp road', 'h': round(BENCH, 2), 'radius': 11.0, 'depth': 12.0, 'lines': [_xz(yard_line)]},
    {'kind': 'floor', 'name': 'old hole', 'h': round(HOLE, 2), 'radius': 30.0, 'depth': 26.0, 'lines': [_xz(hole_line)], 'steps': {'h': 6.0, 'w': 4.0}},
    {'kind': 'floor', 'name': 'middle tier', 'h': round(MID, 2), 'radius': 26.0, 'depth': 24.0, 'lines': [_xz(mid_line)], 'steps': {'h': 4.0, 'w': 5.0}},
    {'kind': 'floor', 'name': 'upper tier', 'h': round(UPPER, 2), 'radius': 20.0, 'depth': 22.0, 'lines': [_xz(up_line)], 'steps': {'h': 7.0, 'w': 3.5}},
    {'kind': 'ramp', 'name': 'ramp road', 'width': 8.0, 'line': [[round(x_, 2), round(z_, 2), round(h_, 2)] for x_, z_, h_ in ramp_pts]},
    {'kind': 'ramp', 'name': 'ramp to the middle tier', 'width': 7.0, 'line': [[round(x_, 2), round(z_, 2), round(h_, 2)] for x_, z_, h_ in ramp2]},
    {'kind': 'ramp', 'name': 'ramp to the upper tier', 'width': 7.0, 'line': [[round(x_, 2), round(z_, 2), round(h_, 2)] for x_, z_, h_ in ramp3]}]}
features.append(('Ramp road (pit floor up to the bench)', *ramp_pts[1][:2], 0, 8, 85))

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
    print(f'{p_.name:40s} {d[-1]:6.0f} m  ground-rail: ' + ' '.join(f'{h:5.1f}' for h in g))

# the lead's own heights (yard_to_map "profile", node y = ground + 0.6): from the switch, up 3.8 m (2.5%) to the bench, level from short of the runaround's north switch
# The game builds a switch only if the two legs' rails meet in 3D within 2 cm (Track.SwitchGeometry.LayOutLegs,
# Core.LineSegment.Intersects): the lead must leave on the main's grade through the frog (~15 m out). The main falls
# ~5 cm in the 25 m to the lead's first node (the end of the turnout curve); that node's height is tuned to it
# (0.0 cm at the frog on the game's curves at 3 ft, 2026-12-13; the first lay climbed from the switch, missed by 6.6 cm, and the switch failed in game).
FROG_NODE, FROG_Y = 25.1, 1913.289
lead.profile = [[0.0, round(_n['position'][1], 3)], [FROG_NODE, FROG_Y], [PIT_FROM, round(BENCH + 0.6, 3)], [round(lead.length() + 1, 1), round(BENCH + 0.6, 3)]]
json.dump({'tracks': [{**({'profile': p.profile} if getattr(p, 'profile', None) else {}), 'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None} for p in tracks],
           'turntables': [], 'pit': pit,
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track')

if '--grid' in sys.argv:                                 # ground beside the lead, relative to the bench (to place the pit)
    print('s \\ off ' + ' '.join(f'{o:5d}' for o in range(-20, -141, -15)))
    for s_ in range(160, 460, 20):
        print(f'{s_:6d}  ' + ' '.join(f'{TER.height(*beside(lead, s_, o)[:2]) - BENCH:5.1f}' for o in range(-20, -141, -15)))
