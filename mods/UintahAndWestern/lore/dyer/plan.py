"""Dyer terminal track plan: the mine, the concentrator's ore bins and the runaround, at the top of the Vernal Subdivision.
usage (from the mod folder): python lore/dyer/plan.py
Writes lore/dyer/plan.json (tracks for tools/yard_to_map.py --site dy) and prints the ground along each track.

The site (surveyed 2026-12-12 on the pre-carve ground): the line (vu) ends at N-vu-a5a3-076738, rail ~2980.7 m, heading
307 deg and climbing ~1.6%, on a side hill of about 33% that falls to the north-east into a deep draw. Straight ahead the
ground rises ~20%. The rail-height contour runs on from the end at about 330 deg for 300+ m, so the terminal is a
level tail along it, curving right off the end: the uphill (west) side for the mine's tracks under the concentrator,
which stands above them on the hillside (ore falls into the bins); the downhill side for the runaround.

Sized for the start's short ore trains and for 12-15 car trains later (lore/progression.md: terminal tracks at Dyer are
open from the start). An 80-ton ore hopper is ~13 m over couplers: 15 cars ~200 m.
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, ladder_track, ladder, turnout_to_offset

M_ = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
END_ID = 'N-vu-a5a3-076738'
_e = M_['graph']['nodes'][END_ID]
END = (_e['position'][0], _e['position'][2]); B_END = _e['rotation'][1]
tracks, features = [], []
def T(p): tracks.append(p); return p
def beside(path, s, off):
    x, z, b = point_on(path, s); r = math.radians(b)
    return x + off * math.cos(r), z - off * math.sin(r), b

# ---- main: off the line's end, onto the contour ------------------------------------------------------------------------
# Chosen by a small grid search over straight-curve-straight-curve-straight (R 150) against the pre-carve ground at the
# main and at -13.5 .. +4.5 m beside its last straight, with the best-fit grade (2026-12-12): ground within ~5 m of a 1%
# rail everywhere. Turning straight onto 330 deg instead ran across the head of the draw (fills of 20 m).
R_MAIN = 150.0
M = T(Path(*END, B_END, 'Dyer main (tail)', 'main'))
M.straight(80).curve(R_MAIN, 10).straight(70).curve(R_MAIN, 30)
s_curve = M.length()                                    # the terminal's straight starts here
M.straight(350)                                         # yard_to_map puts a node every 50 m along it
L = M.length()

# Runaround, downhill side (right): switch to switch ~300 m, ~250 m clear.
# Switches midway between the main's nodes (every 50 m from s_curve): a diverging leg needs ~19 m of segment to reach
# 1.435 m apart at R 120, so a main node close to a switch kills the frog (yard_to_map's check).
RA0, RA1 = s_curve + 25, L - 75              # 75 m of tail beyond: an engine clears the far switch
T(ladder_track(M, RA0, RA1, 4.5, R=120, frog=9.5, name='Runaround', kind='pass'))

# Mine tracks, uphill side (left), on one ladder facing a train coming up from Vernal. The ore track is laid out as the
# base game's mines (Alarka M1, M2): the bins (empties span) at the far end of a stub, the loads span between them and the
# switch, on the same track. The game's TeleportLoadingIndustry moves each loaded car along a route search to the loads
# span, so the two must be joined without a reversal. Working it: pull the loads, shove the empties up to the bins.
LAD = s_curve + 75
lead, starts = ladder(M, LAD, [-4.5, -9.0], R=120, frog=9.5)
lead.name, lead.kind = 'Mine ladder', 'spur'; T(lead)
names = ['Ore track (loads, then the bins)', 'Supplies track (mining supplies in)']
ends = [L - 25, LAD + 150]
# The ore track runs on 15 m more, to 10 m short of the main's end (2026-12-21, playthrough 2: "the dropoff point may
# not be long enough"), so the empties span (under the bins and past them) holds eight 35 ft ore gondolas. A straight of
# its own, so the nodes of the old straight (where the starting loads and the spans stand) keep their places and ids.
more = [15.0, 0.0]
for p_, nm, s_end, extra in zip(starts, names, ends, more):
    p_.name, p_.kind = nm, 'spur'
    # run on parallel to the main up to s_end (measured along the main)
    x0, z0, _ = point_on(M, s_end); u = math.radians(p_.b)
    along = (x0 - p_.end[0]) * math.sin(u) + (z0 - p_.end[1]) * math.cos(u)
    p_.straight(along)
    if extra: p_.straight(extra)
    T(p_)
ore = [t for t in tracks if t.name.startswith('Ore track')][0]

# Ore track tail, a milestone (playthrough 2, 2026-12-21; author: "a milestone to extend the tail track a few hundred
# more feet"; eight cars at first, extensible to 12-16). It runs on from the ore track's stub end, ~86 m (280 ft), room
# for eight more empties. Not part of this plan: its own yard_to_map site 'dt' (lore/dyer/tail.json, ids S-yd-dt-*),
# so src/Progression.cs can make it a track group (uw-sd-dyer-tail), hidden until built. Straight ahead the ground
# falls into the draw (16 m under the rail 90 m on); the rail-height contour bends left there, so the tail follows it:
# 5 m straight, 30 deg left at R 80, 25 m, 10 deg right. Picked by a small grid search on the pre-carve ground
# (2026-12-21): fills up to ~4.4 m, no cut, falling 0.5% to its end so cars stand toward the bumper. ~57 m below and
# east of the 2 ft mine line.
TAIL = Path(*ore.end, ore.b, 'Ore track tail (milestone)', 'spur')
TAIL.straight(5).curve(80, -30).straight(25).curve(80, 10)
TAIL_GRADE = -0.005

# Turntable (punchlist, Dyer review, author 2026-12-13: no way to turn at the end of the line; the nearest are Myton's
# wye and table, 148 km round trip tender-first). The game has one turntable model, a 30 m table (15 m pit radius,
# Track.Turntable.ModelRadius), so it needs a 32 m pad. Surveyed 2026-12-14 on the pre-carve ground for a level pad at
# rail height: past the tail or anywhere downhill it lands in the draw (fills of 5-11k m3); uphill of the yard it cuts
# 4-8k m3; uphill of the line's end, ~21 m off and 10-30 m short of it, about 0.4k m3 cut and 0.6k fill. So there,
# beside the last of the Vernal Sub, fed by a stub trailing off the terminal's first straight: an engine off the train
# runs back down the main, through the switch and onto the table. One track on the table (it turns end for end).
# Last in the plan so the ids of the tracks before it stay put (the main's split at the switch aside).
TT_R, TT_STOPS, TT_OFF, TT_SW = 15.0, 36, -32.0, 70.0          # pit radius (fixed), stops, offset (left), switch (m along the main)
TTK = T(turnout_to_offset(M, TT_SW, TT_OFF, 0.0, R=40.0, frog=25.0, name='Turntable track', kind='engine', reverse=True))
TTK.straight(10.0)                                              # onto the table's rim, square to it
(xr, zr), br = TTK.end, TTK.b
xt, zt = xr + TT_R * math.sin(math.radians(br)), zr + TT_R * math.cos(math.radians(br))
features.append(('Turntable (30 m)', xt, zt, br, 2 * TT_R, 2 * TT_R))
# the game's stop i is at bearing yaw + i * 360 / stops: yaw = the track's heading onto the table, so the track ends
# on stop 0 (yard_to_map reports which)
# its pad (tools/pit_dig.py, plan.json "pit"): level 0.6 m under the rim (the rim's node height, from yard_to_map's
# report: the formation, as roadbed.py puts it under the rail), 17 m round the centre: cut on the uphill side, filled
# on the downhill side at the angle of repose. Rerun pit_dig.py if the table moves or the rim height changes.
TT_RIM = 2981.99   # yard_to_map report, 2026-12-14 (table moved to 32 m off the main)
PIT = {'face': 1.5, 'top': 12, 'parts': [
    {'kind': 'floor', 'name': 'Turntable pad', 'h': round(TT_RIM - 0.6, 2), 'radius': 17.0, 'lines': [[[round(xt, 2), round(zt, 2)], [round(xt + 0.5, 2), round(zt, 2)]]]},
    {'kind': 'heap', 'name': 'Turntable pad fill', 'half': 17.0, 'face': 0.7, 'noise': 0.0, 'seed': 1,
     'lines': [[[round(xt, 2), round(zt, 2), round(TT_RIM - 0.6, 2)], [round(xt + 0.5, 2), round(zt, 2), round(TT_RIM - 0.6, 2)]]]}]}
turntables = [dict(name='Dyer turntable', x=xt, z=zt, yaw=(br + 180) % 360, radius=TT_R, subdivisions=TT_STOPS, default=0)]

# ---- features ------------------------------------------------------------------------------------------------------------
x, z, b = beside(M, L - 70, -26); features.append(('Concentrator (above the ore bins)', x, z, b, 60, 30))
x, z, b = beside(M, LAD + 110, -22); features.append(('Supply house', x, z, b, 25, 10))
x, z, b = beside(M, L - 20, -30); features.append(('Mine portal and tram terminal (Mount Royal)', x, z, b, 20, 20))
x, z, b = beside(M, s_curve - 60, 30); features.append(('Camp ("Camp Misery")', x, z, b, 60, 40))
features.append(('Line end (N-vu)', *END, B_END, 0, 0))

# ---- report: ground beside each track, relative to the end rail ------------------------------------------------------------
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRE = _tp.PRECARVE
import rrterrain as rt
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
y_end = _e['position'][1] - 0.6                          # node y = rail + 0.6 lift
for p_ in tracks:
    A = p_.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    q = np.arange(0, d[-1] + 1e-6, 25.0)
    g = [TER.height(float(np.interp(s, d, A[:, 0])), float(np.interp(s, d, A[:, 1]))) - y_end for s in q]
    print(f'{p_.name:40s} {d[-1]:6.0f} m  ground-rail: ' + ' '.join(f'{h:5.1f}' for h in g))

json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None} for p in tracks],
           'pit': PIT,
           'turntables': [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in t_.items()} for t_ in turntables],
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track; main {L:.0f} m, bearing {M.b % 360:.1f}')

# ---- the tail milestone's own plan (yard_to_map --site dt): it starts on the ore track's end node, which must be in
# Map.json already (run yard_to_map --site dy --write first, then this again): the anchor and the profile's first height.
A = TAIL.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
y_end_ore = None
for nid, n in M_['graph']['nodes'].items():
    if nid.startswith('N-yd-dy-') and math.hypot(n['position'][0] - A[0, 0], n['position'][2] - A[0, 1]) < 0.5:
        y_end_ore, end_id = n['position'][1], nid
q = np.arange(0, d[-1] + 1e-6, 10.0)
rail_t = [(y_end_ore if y_end_ore is not None else y_end + 0.6) - 0.6 + TAIL_GRADE * s for s in q]
g = [TER.height(float(np.interp(s, d, A[:, 0])), float(np.interp(s, d, A[:, 1]))) - r for s, r in zip(q, rail_t)]
print(f'{TAIL.name:40s} {d[-1]:6.0f} m  ground-rail: ' + ' '.join(f'{h:5.1f}' for h in g))
if y_end_ore is None:
    print('the ore track\'s end node is not in Map.json yet: tail.json not written (yard_to_map --site dy --write, then rerun)')
else:
    json.dump({'_doc': 'Dyer ore track tail, a milestone (uw-sd-dyer-tail): written by lore/dyer/plan.py, laid by tools/yard_to_map.py --site dt.',
               'tracks': [{'name': TAIL.name, 'kind': TAIL.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in TAIL.pts],
                           'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in TAIL.verts],
                           'profile': [[0.0, round(y_end_ore, 3)], [round(float(d[-1]), 2), round(y_end_ore + TAIL_GRADE * float(d[-1]), 3)]]}],
               'switches': [end_id], 'features': []},
              open(os.path.join(HERE, 'tail.json'), 'w'), indent=1)
    print(f'tail.json: {d[-1]:.0f} m from {end_id}')
