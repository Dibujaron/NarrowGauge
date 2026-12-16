"""Dyer mine line: real 2 ft track from the Mount Royal adit into the concentrator's crusher head house (punchlist,
Dyer review, author 2026-12-13: the portal model's own mine-car trestle was overgrown; "real 2 ft track", Industrial
Railways mine cars on it).
usage (from the mod folder): python lore/dyer/mineline.py
Writes lore/dyer/mineline.json (one track for tools/yard_to_map.py --site dm) and prints the ground along it.

The line stands alone (no switch to anything, as the smelter's slag line), so it is a site of its own: a re-run of
--site dy keeps its ids, and this one doesn't renumber Dyer's.

Where it runs: ore enters a gravity mill at the top, so the line comes in level with the crusher head house's floor
(18.6 m above the ore track's rail, the mill prop's frame: ws-dyer-mill tier floors 7.6/10.3/13.0/15.8, head house
+2.8). That contour runs north-west from the head house's north-west gable 55-65 m up the hill from the ore track. The
line leaves the gable, follows the contour, then turns into the hill and runs on in a cut until the hill stands ~5 m over the rail at the
collar (its headwall is 5.6 m), rising gently toward it if the ground asks (loads run downhill). Chosen by a small search over straight / curve / straight / curve-into-the-hill on the pre-carve ground.
The portal (ws-dyer-portal) moves to the line's end: scenery.py reads "portal" from mineline.json. Since 2026-12-15 it is a
portal house over the end of the cut (the open collar stood in a crater), the track running 13 m into it.
"""
import sys, os, json, math, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path
import rrterrain as rt, terrain_paths as tp

M_ = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
mill = M_['objects']['dy-mill']
X0, Y0, Z0 = mill['position']; YAW = mill['rotation'][1]; _r = math.radians(YAW)
def W(lx, lz): return X0 + lx * math.cos(_r) + lz * math.sin(_r), Z0 - lx * math.sin(_r) + lz * math.cos(_r)
TER = rt.Terrain(tp.PRECARVE if os.path.isdir(tp.PRECARVE) else os.path.join(ROOT, 'Terrain'))
def g(x, z): return float(TER.height(x, z)) - Y0              # ground above the mill's rail datum

HEAD_FLOOR = 18.6                                              # head house floor (dyer.py: floors[-1] + 2.8)
HEAD_LX, HEAD_GABLE = -54.0, 10.5                              # its centreline up the hill; its NW gable (hy * 0.7)
START = W(HEAD_LX, HEAD_GABLE + 0.3)                           # the bumper just outside the gable's door
R1, R2 = 60.0, 25.0
INSIDE = 5.0                                                   # metres of track inside the head house (punchlist 44, 2026-12-14: into the building through its open door; ws-dyer-mill's vestibule is 6 m deep)
ADIT = 4.0                                                     # and on past the portal cut's end, into the portal house's adit (2026-12-15)
BULKHEAD = 2.2                                                 # ws-dyer-portal's origin (the adit's face) this far short of the track's end:
                                                               # its house runs 10.8 m back down the line, its adit pocket 3 m on past the face,
                                                               # so the bumper stands in the dark; yard_to_map's rail_trim (2.1) ends the carve's
                                                               # flat bench at the house's back wall
HILL = 5.0                                                     # the hill 3 m behind the collar, over the rail (the collar is 5.6 m tall)

def build(a1, t1, a2, t2, inh, inside=0.0):
    start = W(HEAD_LX, HEAD_GABLE + 0.3 - inside) if inside else START
    p = Path(*start, YAW % 360, 'Dyer mine line, 2 ft', '2ft')
    p.straight(a1 + inside)
    if t1: p.curve(R1, -t1)
    p.straight(a2).curve(R2, -t2).straight(inh)
    return p

def score(p, grade, inh):
    A = p.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    rail = HEAD_FLOOR + grade * d
    gr = np.array([g(x, z) for x, z in A])
    e = gr - rail                                              # + cut, - fill
    x, z, b = *A[-1], p.b; r = math.radians(b)
    ahead = g(x + 3 * math.sin(r), z + 3 * math.cos(r)) - rail[-1]   # the hill over the adit
    out = d <= d[-1] - inh                                     # the portal cut itself is meant to be a cut
    cost = float(np.mean(np.where(e[out] < 0, 2.0 * e[out], e[out]) ** 2)) + 4.0 * max(0.0, HILL - ahead) ** 2 + 0.02 * inh
    return cost, d, rail, gr, ahead

if __name__ == '__main__':
    best = None
    for a1, t1, a2, t2, inh, gd in itertools.product(range(20, 71, 10), (0, 10, 20, 30), range(10, 61, 10), (40, 60, 80), range(6, 27, 4), (0.0, 0.005, 0.01, 0.015)):
        p = build(a1, t1, a2, t2, inh); c = score(p, gd, inh)[0]
        if best is None or c < best[0]: best = (c, (a1, t1, a2, t2, inh, gd))
    a1, t1, a2, t2, inh, gd = best[1]
    p = build(a1, t1, a2, t2, inh); c, d, rail, gr, ahead = score(p, gd, inh)
    print(f'straight {a1}, left {t1} (R {R1:.0f}), straight {a2}, left {t2} into the hill (R {R2:.0f}), {inh} m into the portal cut; grade {gd * 100:.1f}% up to the adit; {d[-1]:.0f} m; cost {c:.2f}')
    print('ground - rail every ~10 m: ' + ' '.join(f'{v:+.1f}' for v in (gr - rail)[::2]))
    print(f'hill 3 m behind the collar: {ahead:+.1f} m over the rail')
    ex, ez = p.end                                             # the portal cut's end
    y_portal = Y0 + HEAD_FLOOR + gd * float(d[-1])
    # the track as laid: INSIDE m more at the head house end, ADIT m more into the adit (level there)
    p = build(a1, t1, a2, t2, inh + ADIT, inside=INSIDE)
    L = p.length()
    prof = [[0.0, round(Y0 + HEAD_FLOOR, 3)], [round(INSIDE + float(d[-1]), 2), round(y_portal, 3)], [round(L, 2), round(y_portal, 3)]]
    if gd == 0: prof = [prof[0], prof[-1]]
    bx, bz = p.end; rb = math.radians(p.b)                     # the bulkhead: the portal prop's origin
    bx, bz = bx - BULKHEAD * math.sin(rb), bz - BULKHEAD * math.cos(rb)
    # ballast 'minimal' (author 2026-12-15: slight ballast, the lowest setting above none)
    json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'ballast': 'minimal', 'profile': prof,
                           'points': [[round(a, 2), round(c_, 2)] for a, c_ in p.pts],
                           'verts': [[round(a, 3), round(c_, 3), round(b % 360, 4)] for a, c_, b in p.verts]}],
               'turntables': [], 'features': [],
               'portal': {'x': round(bx, 2), 'z': round(bz, 2), 'y': round(y_portal, 3), 'bearing': round(p.b % 360, 2)}},
              open(os.path.join(HERE, 'mineline.json'), 'w'), indent=1)
    print(f'wrote mineline.json: portal cut ends at ({ex:.1f}, {ez:.1f}), bulkhead ({bx:.1f}, {bz:.1f}), rail {prof[-1][1]:.2f}, facing {(p.b + 180) % 360:.0f}')
