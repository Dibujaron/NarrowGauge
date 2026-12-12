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
from trackgeom import Path, point_on, ladder_track, ladder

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
for p_, nm, s_end in zip(starts, names, ends):
    p_.name, p_.kind = nm, 'spur'
    # run on parallel to the main up to s_end (measured along the main)
    x0, z0, _ = point_on(M, s_end); u = math.radians(p_.b)
    along = (x0 - p_.end[0]) * math.sin(u) + (z0 - p_.end[1]) * math.cos(u)
    p_.straight(along); T(p_)
ore = [t for t in tracks if t.name.startswith('Ore track')][0]

# ---- features ------------------------------------------------------------------------------------------------------------
x, z, b = beside(M, L - 70, -26); features.append(('Concentrator (above the ore bins)', x, z, b, 60, 30))
x, z, b = beside(M, LAD + 110, -22); features.append(('Supply house', x, z, b, 25, 10))
x, z, b = beside(M, L - 20, -30); features.append(('Mine portal and tram terminal (Mount Royal)', x, z, b, 20, 20))
x, z, b = beside(M, s_curve - 60, 30); features.append(('Camp ("Camp Misery")', x, z, b, 60, 40))
features.append(('Line end (N-vu)', *END, B_END, 0, 0))

# ---- report: ground beside each track, relative to the end rail ------------------------------------------------------------
PRE = 'C:/Users/dibuj/dev/uw-terrain-precarve'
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
           'turntables': [],
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track; main {L:.0f} m, bearing {M.b % 360:.1f}')
