"""Nine Mile Yard track plan: a small storage yard on the main line in Nine Mile Canyon, a milestone (punchlist 25).
usage (from the mod folder): python lore/ninemile-yard/plan.py [--compare]
Writes lore/ninemile-yard/plan.json (tracks for tools/yard_to_map.py --site ny) and prints the ground along each track.
--compare prints the earthwork for both sides of the main and writes nothing.

What it is for (author, 2026-12-22): a train for Myton leaves the cars for sidings behind it that only a train for
Wellington can work, and the other way round, so neither hauls them over a second summit.

The site (every 360 m of the main from km 43 to 87.5 compared, 2026-12-28): km 65.93-66.23, between Harper (km 61) and
Dutch (km 69). The main is dead straight from km 65.85 to 66.83 and lies in a shallow sag here, level from km 66.03 to
66.18 and rising about 1% or more both ways, on open canyon floor. Dutch itself, the first guess, has a creek crossing
at km 68.7, a rock spur at km 69.2 and grades to 2%.

Layout: two tracks, 4.5 m apart, joined to the main at both ends. Both directions set out and pick up here, and each
backs in over the switch behind it, so the yard needs both ends (the usual single-ended track would make one direction
run around its cars every time).
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, ladder_track
import terrain_paths as tp, rrterrain as rt

N = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['graph']['nodes']
SW = ['N-ml-992d-065926', 'N-ml-a931-066226']               # the yard's two switches on the main: through nodes
SIDE = -1                                                    # -1 left of the main facing up-km: within ~1 m of the ground all along; right (+1)
# runs into the foot of a spur at km 66.13 (3 m cuts, about three times the earthwork; --compare)
OFF, R, FROG = 4.5, 120, 9.5                                 # track centres, turnout radius and frog, as the main-line sidings
LEVEL = None                                                 # node height of the level part; None: the main's lowest node between the switches

A, B = (N[k] for k in SW)
main = Path(A['position'][0], A['position'][2], A['rotation'][1], 'main line (not laid here)')
main.straight(math.hypot(B['position'][0] - A['position'][0], B['position'][2] - A['position'][2]))
assert math.dist(main.end, (B['position'][0], B['position'][2])) < 0.1, 'the main is not straight between the switches'
TER = rt.Terrain(tp.PRECARVE)

def build(side):
    t1 = ladder_track(main, 0.0, main.length(), side * OFF, R=R, frog=FROG, name='Yard track 1', kind='yard')
    t1.verts[0] = (*t1.verts[0][:2], main.b)
    par = [i for i, v in enumerate(t1.verts) if abs((v[2] - main.b + 180) % 360 - 180) < 1e-6]    # where it is parallel
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(t1.array(), axis=0).T))]
    s_par = [float(d[np.argmin(np.hypot(*(t1.array() - np.array(t1.verts[i][:2])).T))]) for i in par[1:-1]]
    # track 2 leaves right where track 1 comes parallel: a switch on that node, no sliver of track beside it (0.1 m on: the bearing is then the straight's)
    t2 = ladder_track(t1, s_par[0] + 0.1, s_par[-1], side * OFF, R=R, frog=FROG, name='Yard track 2', kind='yard')
    t2.verts[0] = (*t2.verts[0][:2], main.b)
    return t1, t2, s_par

def heights(t1, s_par):
    """Track 1's node heights (rail + 0.6, as yard_to_map; roadbed.py cuts to 0.5 under them): on the main's grade past each frog, then down to one level."""
    lv = LEVEL if LEVEL is not None else min(n['position'][1] for k, n in N.items() if k.startswith('N-ml-') and 65926 <= int(k[-6:].replace('x', '0')) <= 66226)
    L = t1.length()
    ga, gb = -math.tan(math.radians(A['rotation'][0])), -math.tan(math.radians(B['rotation'][0]))
    ya, yb = A['position'][1], B['position'][1]
    F = 25.0
    return [[0.0, ya], [F, ya + ga * F], [s_par[0] + 40, lv], [s_par[-1] - 40, lv], [L - F, yb - gb * F], [L + 0.1, yb]]

def report(tracks, prof):
    p = np.array(prof); cut = fill = 0
    for t in tracks:
        a = t.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(a, axis=0).T))]; q = np.arange(0, d[-1], 10.0); out = []
        for s in q:
            x, z = np.interp(s, d, a[:, 0]), np.interp(s, d, a[:, 1])
            along = (x - a[0][0]) * math.sin(math.radians(main.b)) + (z - a[0][1]) * math.cos(math.radians(main.b))
            s1 = along if t is tracks[0] else along + math.dist(tracks[0].pts[0], t.pts[0])
            g = TER.height(float(x), float(z)) - (np.interp(s1, p[:, 0], p[:, 1]) - 0.5); out.append(g)
            cut += max(g, 0) * 70; fill += max(-g, 0) * 40
        print(f'{t.name:14s} {d[-1]:5.0f} m  ground over the roadbed: ' + ' '.join(f'{v:4.1f}' for v in out))
    print(f'  about {cut:,.0f} m3 cut, {fill:,.0f} m3 fill')

if __name__ == '__main__':
    for side in ((1, -1) if '--compare' in sys.argv else (SIDE,)):
        t1, t2, s_par = build(side); prof = heights(t1, s_par)
        print('right' if side > 0 else 'left', 'of the main; level part', round(prof[2][1], 2), 'm node height'); report((t1, t2), prof)
    if '--compare' in sys.argv: sys.exit()
    t1.profile = [[round(a, 1), round(b, 3)] for a, b in prof]
    json.dump({'_doc': 'Nine Mile Yard, a milestone (uw-sd-ninemile-yard): written by lore/ninemile-yard/plan.py, laid by tools/yard_to_map.py --site ny.',
               'tracks': [{**({'profile': t.profile} if getattr(t, 'profile', None) else {}), 'name': t.name, 'kind': t.kind,
                           'points': [[round(a, 3), round(c, 3)] for a, c in t.pts], 'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in t.verts]} for t in (t1, t2)],
               'turntables': [], 'switches': SW, 'features': []}, open(os.path.join(HERE, 'plan.json'), 'w', newline='\n'), indent=1)
    print(f'plan.json: {t1.length() + t2.length():.0f} m of track')
