"""Helper bases on the main line (punchlist 34), milestones (src/Progression.cs IndustrySpurs).
usage (from the mod folder): python lore/helpers/plan.py SITE
Writes lore/helpers/<site>.json (tracks for tools/yard_to_map.py --site <site>) and prints the ground along each track.

Author, 2026-12-29: "ideally we'd have a helper station at each of the three grades but let's start with this one.
Should be similar to the sawmill engine service; a small wye or turntable, enginehouse, coal and water".
So the kit is the sawmills' (lore/sawmills/plan.py): an engine track 8 m off the main with the coal conveyor on it and a
one-stall enginehouse over its end, and a coal spur 25 m off where hoppers unload; both single-ended on one switch.
Beside it a wye for the engine alone, fitted by lore/wyes/plan.py (its json is read here, so the base is one plan and
one track group). Water is a tower beside the main (lore/engine-service.json).
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, ladder
import terrain_paths as tp, rrterrain as rt

SITES = {
    # Minnie Maud: at the foot of the climb to Soldier Summit that loads for Wellington face. The main is straight from
    # km 45.17 to 46.17 and level at 45.33-45.43; north of it (left, facing Myton) the ground is within 1.5 m.
    'hm': dict(name='Minnie Maud', line='ml', k_e=45376, e_dir=1, side=-1, wye='bw'),
}
a = sys.argv[1]; C = SITES[a]; nm = C['name']; sd = C['side']
N = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['graph']['nodes']
ks = [k for k in N if k.startswith(f"N-{C['line']}-") and k.endswith(f"-{C['k_e']:06d}")]
assert len(ks) == 1, ks; ke = ks[0]
pe = np.array(N[ke]['position'])[[0, 2]]; B = N[ke]['rotation'][1]
U = np.array([math.sin(math.radians(B)), math.cos(math.radians(B))]); RT = np.array([U[1], -U[0]]); ue = U * C['e_dir']
def a_of(p): return float((np.array(p) - pe) @ ue)            # metres along the main from the engine switch

ER, EF, OE, OK = 55.0, 20.0, 8.0, 25.0                         # as lore/sawmills/plan.py
lead, se = ladder(Path(*pe, B, '', 'main').straight(10), 0.0, [sd * OE, sd * OK], ER, EF, reverse=C['e_dir'] < 0)
lead.name, lead.kind = f'{nm} engine track: ladder', 'engine'
def stub(start, name, a_end):
    p = Path(*start.pts[0], start.verts[0][2], name, 'engine')
    p.pts = list(start.pts); p.verts = list(start.verts); p.b = start.b
    return p.straight(a_end - a_of(start.end))
a_conv = a_of(se[1].end) + 10.0
eng = stub(se[0], f'{nm} engine track (coal conveyor, enginehouse)', a_conv + 34.0)
coal = stub(se[1], f'{nm} engine track: coal spur', a_conv + 14.0)
def metres(p):
    q = np.array(p.pts); return q, np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
q, m = metres(eng); conv_m = float(np.interp(a_conv, [a_of(x) for x in q], m))

# heights: level across with the main at the same distance along it (the sawmills' rule)
ln = sorted((a_of(np.array(n['position'])[[0, 2]]), n['position'][1]) for k, n in N.items()
            if k.startswith(f"N-{C['line']}-") and abs(float((np.array(n['position'])[[0, 2]] - pe) @ RT)) < 0.5)
ls, lh = np.array(ln).T
def profile(p):
    # the engine track is level from the conveyor on, so the enginehouse floor meets the rail at its doors too
    q, m = metres(p); lim = a_conv if p is eng else 1e9
    return [[round(float(s), 2), round(float(np.interp(min(a_of(x), lim), ls, lh)), 3)] for s, x in zip(m, q)]
tracks = [{'name': p.name, 'kind': p.kind, 'points': [[round(x, 2), round(z, 2)] for x, z in p.pts],
           'verts': [[round(x, 3), round(z, 3), round(b % 360, 4)] for x, z, b in p.verts], 'profile': profile(p)} for p in (lead, eng, coal)]
wye = json.load(open(os.path.join(ROOT, 'lore', 'wyes', C['wye'] + '.json')))
tracks += wye['tracks']
T = rt.Terrain(tp.PRECARVE)
for t in tracks:
    q = np.array(t['points']); m = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; pr = np.array(t['profile'])
    out = []
    for s in np.arange(0, m[-1], 15.0):
        x, z = np.interp(s, m, q[:, 0]), np.interp(s, m, q[:, 1])
        out.append(T.height(float(x), float(z)) - (np.interp(s, pr[:, 0], pr[:, 1]) - 0.5))
    print(f"{t['name']:52s}{m[-1]:5.0f} m  ground over the roadbed: " + ' '.join(f'{v:4.1f}' for v in out))
json.dump({'_doc': f'{nm} helper base: written by lore/helpers/plan.py {a}, laid by tools/yard_to_map.py --site {a}.',
           'tracks': tracks, 'turntables': [], 'switches': [ke] + wye['switches'],
           'features': [{'name': f'{nm} engine track: enginehouse', 'x': round(float(eng.end[0]), 1), 'z': round(float(eng.end[1]), 1), 'bearing': round(B, 1), 'w': 7, 'l': 24}] + wye['features']},
          open(os.path.join(HERE, a + '.json'), 'w', newline='\n'), indent=1)
print(f'conveyor at m {conv_m:.1f} on the engine track; engine track ends at {a_of(eng.end):.0f} m along the main, the wye starts at {a_of(np.array(N[wye["switches"][0]]["position"])[[0, 2]]):.0f}')
