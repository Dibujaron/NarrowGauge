"""Moon Lake terminal (punchlist 67; author 2026-12-17: "turntable"): the Mountain Home Branch's turning facility, at its end.

usage (from the mod folder): python lore/moonlake/terminal.py
Writes lore/moonlake/plan.json for tools/yard_to_map.py --site ml.

- The turntable: the game's one model (15 m pit radius, Track.Turntable.ModelRadius), 36 stops, centred on the line's
  end tangent past the end of track; a short level lead from the end node (an anchor) onto its rim at stop 18, so
  stop 0 points straight on. The pit's ground is flattened at the rim by a mask (lore/moonlake/terminal.py writes none:
  tools/yard_to_map's write and this script's --pad).
- The hotel track: its own spur off the lead (punchlist 76b, author 2026-12-17: the hotel "off the turntable ... isn't
  right"; it was a radial off stop 3): the lead runs level LEAD m out from the end of track, a turnout HOTEL_SW m along
  it curves right at R HOTEL_R through HOTEL_TURN deg, clear of the pit, then straight; the Moon Lake Hotel's supplies
  (lore/moonlake/industries.json).
- The runaround: a double-ended siding on the line's last long straight below the depot (mu 23.05-23.45, bearing
  324.8, left side going up), switches on the line's own nodes, its heights the line's at the same distance along.
"""
import sys, os, json, math, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, ladder_track
ap = argparse.ArgumentParser(); ap.add_argument('--pad', action='store_true', help='write the pit flattening mask into Data/Map.json')
a = ap.parse_args()
LEAD, TT_R, STOPS = 52.0, 15.0, 36
HOTEL_SW, HOTEL_R, HOTEL_TURN = 5.0, 80.0, 45.0
LEAD_G, LEAD_FLAT = 0.025, 25.0   # level through the hotel switch, then the lead climbs on at near the line's own grade (2.7%
# into the end of track), so the pit sits less deep in the ground rising beyond it
END = 'N-mu-dcc4-023927'; SW_A, SW_B = 'N-mu-0b42-023050', 'N-mu-a34e-023450'; SIDE = -1   # left of the line going up
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']
e = N[END]; ex, ey, ez = e['position']; be = e['rotation'][1]; u = np.array([math.sin(math.radians(be)), math.cos(math.radians(be))])
lead = Path(ex, ez, be, 'Moon Lake turntable lead', 'engine').straight(HOTEL_SW).straight(LEAD_FLAT - HOTEL_SW).straight(LEAD - LEAD_FLAT)   # vertices at the hotel switch and where the climb starts (the game grades each segment evenly: without one, the frog sat 9 cm off the hotel track)
c = np.array([ex, ez]) + u * (LEAD + TT_R)
tt = dict(name='Moon Lake turntable', x=float(c[0]), z=float(c[1]), yaw=be % 360, radius=TT_R, subdivisions=STOPS, default=STOPS // 2)
pa, pb = (np.array(N[k]['position'])[[0, 2]] for k in (SW_A, SW_B)); B = math.degrees(math.atan2(*(pb - pa))) % 360
L = float(np.hypot(*(pb - pa)))
LINE = Path(*pa, B, '', 'main').straight(L)
run = ladder_track(LINE, 0.0, L, SIDE * 4.5, R=80.0, frog=9.5, name='Moon Lake runaround', kind='yard')
U = np.array([math.sin(math.radians(B)), math.cos(math.radians(B))])
ln = sorted((float((np.array(v['position'])[[0, 2]] - pa) @ U), v['position'][1]) for k, v in N.items()
            if k.startswith('N-mu-') and abs(float((np.array(v['position'])[[0, 2]] - pa) @ np.array([U[1], -U[0]]))) < 0.5)
ls, lh = np.array(ln).T
def prof(p, h=None):
    q = np.array(p.pts); m = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    return [[round(float(mm), 2), round(h if h is not None else float(np.interp(float((pt - pa) @ U), ls, lh)), 3)] for mm, pt in zip(m, q)]
def tr(p, profile): return {'name': p.name, 'kind': p.kind, 'points': [[round(x, 2), round(z, 2)] for x, z in p.pts],
                            'verts': [[round(x, 3), round(z, 3), round(b % 360, 4)] for x, z, b in p.verts], 'profile': profile}
# The hotel track (author, 2026-12-17: Moon Lake must draw its own traffic): passengers in the game come from a stop's
# base population plus the employees of contract industries in its area (OpsController.RebuildPopulations, track
# length / 13 m per car). The line is on 4% at the depot and the runaround must stay clear, so the hotel's supplies
# come in on a level spur off the turntable lead (was a radial off stop 3; punchlist 76b).
HOTEL_L = 60.0
hs = np.array([ex, ez]) + u * HOTEL_SW
hotel = Path(float(hs[0]), float(hs[1]), be, 'Moon Lake hotel track', 'industry').curve(HOTEL_R, HOTEL_TURN).straight(HOTEL_L)
_c = np.array([tt['x'], tt['z']]); _d = min(float(np.hypot(*(np.array(q) - _c))) for q in hotel.pts)
assert _d > TT_R + 2.5, f'hotel track {_d:.1f} m from the pit centre'
HL_ = hotel.length()
plan = {'tracks': [tr(lead, [[0.0, round(ey, 3)], [LEAD_FLAT, round(ey, 3)], [LEAD, round(ey + LEAD_G * (LEAD - LEAD_FLAT), 3)]]), tr(run, prof(run)), tr(hotel, [[0.0, round(ey, 3)], [round(HL_, 2), round(ey, 3)]])],
        'features': [{'name': 'Turntable (30 m)', 'x': round(tt['x'], 1), 'z': round(tt['z'], 1), 'bearing': 0, 'w': 30, 'l': 30}],
        'turntables': [tt], 'switches': [SW_A, SW_B]}
json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'turntable at ({tt["x"]:.1f}, {tt["z"]:.1f}), rim {ey:.2f}; lead {LEAD} m off {END}; runaround {run.length():.0f} m between {SW_A} and {SW_B} ({L:.0f} m apart)')
print(f"anchor for yard_to_map: '{END}': ({[round(v, 3) for v in e['position']]}, {[round(v, 3) for v in e['rotation']]})")
if a.pad:
    M['objects']['uw-moonlake-turntable-pad'] = {'kind': 'RectangleMask', 'sizeX': 2 * TT_R + 4, 'sizeZ': 2 * TT_R + 4, 'order': 1, 'radius': TT_R + 2, 'falloff': 4.0,
        'flattenHeightmap': True, 'biomeClass': 80, 'maskTargets': {'cutTrees': 1.0},
        'position': [round(tt['x'], 3), round(ey + LEAD_G * (LEAD - LEAD_FLAT) - 0.25, 3), round(tt['z'], 3)], 'rotation': [0.0, round(be % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fuw-service'}
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: pit pad written')
