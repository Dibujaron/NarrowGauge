"""Nine Mile Yard scenery: a ranch across the main, and the yard's own buildings and wagon road.
usage (from the mod folder): python lore/ninemile-yard/scenery.py [--write]
Checks the layout, draws scenery.jpg; --write puts it in Data/Map.json. Run after yard_to_map.py --site ny and roadbed.py.

Author, 2026-12-28: "it shouldn't just be like two isolated tracks in nowhere". The nearest road is Dutch's street, 2.5 km
away, and through roads are out (punchlist 51: the railroad is the main road; what remains is locally useful). So the
yard is the shipping point of the ranch beside it:
- nyr-*: the ranch on the bench under the canyon wall, and its lane down to the track. There from the start.
- ny-*: the wagon road over the main and along track 2, the section house, tool shed, tie stacks and a wagon. These come
  with the milestone: src/Progression.cs lists every ny-* key, printed here (update it when they change).
Positions are (s, off): metres along the main from the yard's west switch toward Myton, and to the right of it.
"""
import sys, os, json, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path[:0] = [os.path.join(ROOT, 'lore', 'linetowns'), os.path.join(ROOT, 'tools')]
from common import Scene, WS, ranch, place_free, draw, load_map, unit
M = load_map(); n0 = M['graph']['nodes']['N-ml-992d-065926']
O = np.array([n0['position'][0], n0['position'][2]]); U = unit(n0['rotation'][1]); R = np.array([U[1], -U[0]])   # the main is straight here
def P(s, off): return tuple(O + U * s + R * off)
def curve(pts, k=3):                                         # corners rounded (Chaikin)
    Q = np.array([P(*p) for p in pts])
    for _ in range(k):
        Q = np.vstack([Q[:1], np.vstack([[.75 * a + .25 * b, .25 * a + .75 * b] for a, b in zip(Q[:-1], Q[1:])]), Q[-1:]])
    keep = [Q[0]]
    for q in Q[1:-1]:
        if np.hypot(*(q - keep[-1])) > 4 and np.hypot(*(q - Q[-1])) > 4: keep.append(q)
    return [tuple(q) for q in keep + [Q[-1]]]

box = (O[0] - 450, O[1] - 450, O[0] + 550, O[1] + 450); rng = random.Random(66)
A = Scene('nyr', box, M=M); A.prefix_name = 'Nine Mile Yard: ranch'
B = Scene('ny', box, M=M); B.prefix_name = 'Nine Mile Yard'
JOIN = (-44, 20)                                             # the ranch lane ends here, the yard's road goes on
A.street('lane', 'Ranch lane', curve([(-165, 40), (-90, 38), (-52, 34), JOIN]), 4.5, ends=(4.0, 0.0))
B.street('road', 'Yard road', curve([JOIN, (-34, 6), (-28, -8), (-20, -21), (10, -21), (100, -21)]), 4.5, ends=(0.0, 4.0))
ranch(A, P(-130, 52), -R, rng, label='Ranch', barns=2)
place_free(A, WS + 'vehicle-farmwagon', P(-104, 47), -R, folder='Ranches', rng=rng, pad=False)
# the yard's side, facing the road and the tracks
for ident, s, off, label in ((WS + 'section-house', 42, -28, 'Section house'), ('rr/utility-shed', 64, -27, 'Tool shed'),
                             (WS + 'tie-stack', 78, -27, 'Tie stack'), (WS + 'tie-stack', 88, -27, 'Tie stack 2'),
                             (WS + 'vehicle-freightwagon', 22, -27, '')):
    place_free(B, ident, P(s, off), R, label=label, folder='Yard', rng=rng, clear=8.0, turn=rng.uniform(-3, 3))

bad = 0; objs, folders = {}, {}
for p in A.props + B.props:
    if p and ('vehicle' in p['id'] or 'tie-stack' in p['id']): p['pad'] = False      # these stand on the ground as it is
for S in (A, B):
    S.props = [p for p in S.props if p]; pr = S.check(); bad += len(pr)
    for m in S.notes + ['PROBLEM: ' + p for p in pr]: print(S.prefix, m)
    for k, st in S.streets.items(): print(S.prefix, st['name'], f"{st['s'][-1]:.0f} m, crossings", st['crossings'])
    o, f = S.objects(); objs.update(o); folders.update(f)
C = Scene('x', box, M=M); C.streets = {**A.streets, **B.streets}; C.props = A.props + B.props      # both together, to draw
c = P(-20, 10); draw(C, os.path.join(HERE, 'scenery.jpg'), 'Nine Mile Yard: ranch (from the start), yard road and section camp (milestone)', box=(c[0] - 200, c[1] - 170, c[0] + 200, c[1] + 170))
for k, v in objs.items(): print(f"  {k:36s} {v.get('identifier') or v.get('builtinId') or v['kind']}")
print('for Progression.cs:', ', '.join(f'"{k}"' for k in objs if k.startswith('ny-'))); print(f'{bad} problems')
if '--write' in sys.argv:
    if bad: sys.exit('not written')
    mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8'))
    M['objects'] = {**{k: v for k, v in M['objects'].items() if not k.startswith(('ny-', 'nyr-'))}, **objs}
    F = M.setdefault('folders', {})
    for k in [k for k in F if k in ('Fny', 'Fnyr') or k.startswith(('Fny-', 'Fnyr-'))]: del F[k]
    F.update(folders); import mapio; mapio.dump(M, mp); print(f'wrote {len(objs)} objects')
