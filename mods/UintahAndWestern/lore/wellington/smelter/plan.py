"""Mount Royal smelter track plan: the ore spur off the main line, its run-around and the ore trestle on the bluff above
the Rio Grande, at the west end of Wellington (site C of ../smelter_sites.py, chosen by the author 2026-12-12).
usage (from the mod folder): python lore/wellington/smelter/plan.py
Writes lore/wellington/smelter/plan.json (tracks for tools/yard_to_map.py --site sm) and prints the ground along each track.

A level spur (author, 2026-12-12): loaded ore trains never climb or shove uphill, and the run-around stands in the open.
- Junction: the main line's node N-ml-1f42-001976 (km 1.976, on the valley straight, 1670.9 m: a little above the
  trestle). The spur leaves it southbound with an S-curve west, so a loaded train coming down from Soldier Creek runs
  straight in. The main's node becomes a switch; the main line's tool keeps the node's id and position (station-based).
- The bench toe: ~90 m west of the main and parallel to it, on the contour at the foot of the west bench (site A's
  ground, almost no earthwork). The run-around is on this straight, on the main's side.
- The gap: the spur turns west through the saddle between the bench lobe and the knob (cut up to ~5 m), across the
  terrace and round onto the bluff edge.
- Ore trestle: along the bluff edge (the bench nose falls ~10 m in 40 m to the flat by the Rio Grande), ending at a
  bumper. The bins stand below it on the bluff face; the plant on the flat below, between the bluff and the Rio Grande.
  Its standard-gauge siding (coke in, copper out) is not laid yet: it hangs on the Wellington yard's ids.
- Working it: a loaded train runs in engine first, runs around on the bench toe, and shoves the cars onto the trestle,
  all on the level. Empties come out engine first, facing north onto the main.

Heights: an explicit node-height profile (the frame mainline_to_map uses: rail + 0.6 m), not yard_to_map's smoothed
ground: the main's grade for the first 100 m (the frog is ~24 m out; the first node's pitch must match the main's), then an even ~0.1% fall to the trestle, level on it.
Route: waypoints picked by a small search (2026-12-12) against the pre-carve ground (least cut and fill).
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, ladder_track, connect

M_ = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); NN = M_['graph']['nodes']
JCT_ID, NEXT_ID = 'N-ml-1f42-001976', 'N-ml-82d3-001926'  # the junction node and the main's next node south
_j = NN[JCT_ID]
JCT = (_j['position'][0], _j['position'][2]); Y_JCT = _j['position'][1]
B_SOUTH = (_j['rotation'][1] + 180) % 360                # the main southbound, toward Wellington
_n = NN[NEXT_ID]['position']
G_MAIN = (_n[1] - Y_JCT) / math.dist(JCT, (_n[0], _n[2]))  # the main's grade southbound from the junction

_ml = sorted([k for k in NN if k.startswith('N-ml-') and int(k.rsplit('-', 1)[1]) < 4000], key=lambda k: int(k.rsplit('-', 1)[1]))
_MS = np.array([int(k.rsplit('-', 1)[1]) / 1000 for k in _ml]); _MP = np.array([[NN[k]['position'][0], NN[k]['position'][2]] for k in _ml])
def on_main(km, off):
    """A point off km of the main, off m to the right of northbound (negative: west)."""
    p = np.array([np.interp(km, _MS, _MP[:, 0]), np.interp(km, _MS, _MP[:, 1])])
    q = np.array([np.interp(km + 0.01, _MS, _MP[:, 0]), np.interp(km + 0.01, _MS, _MP[:, 1])]); u = (q - p) / np.linalg.norm(q - p)
    return tuple(p + off * np.array([u[1], -u[0]]))
def brg(a, b): return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360

tracks, features = [], []
def T(p): tracks.append(p); return p

BENCH_A, BENCH_B = on_main(1.50, -90), on_main(1.10, -90)   # the bench-toe straight (its line)
PIS = [BENCH_B, (-57440.0, -71665.0), (-58040.0, -71950.0)]
RADII = [150.0, 150.0, 120.0]
TS = (-57905.0, -72170.0)                                  # the bumper, on the bluff edge

L = T(Path(*JCT, B_SOUTH, 'Smelter lead and ore trestle', 'main'))
connect(L, *BENCH_A, brg(BENCH_A, BENCH_B), 200.0)          # S-curve off the main onto the bench toe
s_bench = L.length()
for i, (pi, r) in enumerate(zip(PIS, RADII)):              # then through each waypoint, a curve of radius r at each
    nxt = PIS[i + 1] if i + 1 < len(PIS) else TS
    a_ = ((brg(pi, nxt) - L.b + 180) % 360) - 180; t_ = r * math.tan(math.radians(abs(a_)) / 2)
    run = math.dist(L.end, pi) - t_
    if run < -0.01: sys.exit(f'waypoint {i}: curve R {r} needs {t_:.0f} m, only {math.dist(L.end, pi):.0f} m there')
    L.straight(run)
    if i == 0: s_bench_end = L.length()
    L.curve(r, a_)
s_tr = L.length()
L.straight(math.dist(L.end, TS))                           # the trestle straight, to the bumper
s_end = L.length()
S0, S1 = s_bench, s_bench_end

# Run-around: switch to switch on the bench-toe straight, on the main's side (left of travel, southbound: east).
RA0, RA1 = S0 + 10, S1 - 10
T(ladder_track(L, RA0, RA1, -4.5, R=120, frog=9.5, name='Smelter run-around', kind='pass'))

# Profile: the main's grade for 100 m, then an even fall to the trestle; level on the trestle.
Y_TOP = 1668.5                                             # the trestle (node height): the bluff edge's 1668 m contour
S_MAIN = 100.0                                             # on the main's grade this far: the first node's pitch must match the main's at the frog
y40 = Y_JCT + G_MAIN * S_MAIN
s_top = s_tr - 60                                          # level from a little before the bins
profile = [[0.0, Y_JCT], [S_MAIN, y40], [s_top, Y_TOP], [s_end, Y_TOP]]
B_TR = brg(L.verts[-2][:2], TS)

# ---- features ------------------------------------------------------------------------------------------------------------
x, z, b = point_on(L, (s_tr - 60 + s_end) / 2)
u = np.array([math.sin(math.radians(b)), math.cos(math.radians(b))]); n = np.array([u[1], -u[0]])     # n: right of travel (SW, toward the Rio Grande)
features.append(('Ore bins (on the bluff face, under the trestle)', *(np.array([x, z]) + 8 * n), b, 12, s_end - s_tr + 60))
features.append(('Mount Royal smelter: roasters, furnaces, converters (on the flat below the bluff)', *(np.array([x, z]) + 55 * n), b, 70, 230))
features.append(('Stacks', *(np.array([x, z]) + 60 * n - 90 * u), b, 0, 0))
features.append(('Slag dump (downstream, by the river)', *(np.array(TS) + 120 * n + 80 * u), b, 0, 0))
features.append(('Smelter Jct', *JCT, B_SOUTH, 0, 0))
features.append(('Trestle end (bumper)', *TS, B_TR, 0, 0))

# ---- report ---------------------------------------------------------------------------------------------------------------
PRE = 'C:/Users/dibuj/dev/uw-terrain-precarve'
import rrterrain as rt
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
ps, py = np.array(profile).T
for p_ in tracks:
    A = p_.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    q = np.arange(0, d[-1] + 1e-6, 25.0)
    if p_ is L: y = np.interp(q, ps, py)
    else:                                                  # the run-around takes the lead's height across
        y = np.array([np.interp(RA0 + s, ps, py) for s in q])
    g = [TER.height(float(np.interp(s, d, A[:, 0])), float(np.interp(s, d, A[:, 1]))) + 0.6 - yy for s, yy in zip(q, y)]
    print(f'{p_.name:32s} {d[-1]:6.0f} m  ground-node (+ cut, - fill): ' + ' '.join(f'{h:5.1f}' for h in g))
print(f'lead {s_end:.0f} m: bench straight {S0:.0f}-{S1:.0f} ({S1 - S0:.0f} m), trestle {s_tr:.0f}-{s_end:.0f} '
      f'({s_end - s_tr:.0f} m straight; bins from {s_tr - 60:.0f}); run-around switches at {RA0:.0f} / {RA1:.0f}; fall {(y40 - Y_TOP) / (s_top - S_MAIN) * 100:.2f}%; main grade {G_MAIN*100:.2f}%')

json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None,
                **({'profile': [[round(s, 2), round(y, 3)] for s, y in profile]} if p is L else {})} for p in tracks],
           'turntables': [],
           'spans': {'trestle': [round(s_tr - 60, 1), round(s_end, 1)], 'runaround': [round(RA0, 1), round(RA1, 1)]},
           'features': [{'name': f[0], 'x': round(float(f[1]), 1), 'z': round(float(f[2]), 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': round(f[5], 1)} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track')
