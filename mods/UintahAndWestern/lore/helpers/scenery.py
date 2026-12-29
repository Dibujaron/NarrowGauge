"""The one-stall enginehouse over a helper base's engine track (lore/helpers/plan.py), hidden until its milestone.
usage (from the mod folder): python lore/helpers/scenery.py SITE [--write]     after yard_to_map.py --site SITE --write
As lore/sawmills/scenery.py: WS ws-enginehouse-1, the stall on the track's centre line, doors --inside m back from its end.
"""
import argparse, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); sys.path.insert(0, os.path.join(ROOT, 'tools'))
ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--inside', type=float, default=20.0); ap.add_argument('--write', action='store_true')
a = ap.parse_args(); town = {'hm': 'minnie-maud'}[a.site]
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N, S = M['graph']['nodes'], M['graph']['segments']
deg = {}
for v in S.values():
    for k in (v['a'], v['b']): deg[k] = deg.get(k, 0) + 1
P = np.array([t for t in json.load(open(os.path.join(HERE, a.site + '.json')))['tracks'] if 'enginehouse' in t['name']][0]['points'])
off = lambda k: math.hypot(N[k]['position'][0] - P[-1, 0], N[k]['position'][2] - P[-1, 1])
k = min((k for k in N if k.startswith(f'N-yd-{a.site}-') and deg.get(k) == 1), key=off); assert off(k) < 0.5, (k, off(k))
q = N[k]['position']; d = P[-1] - P[-4]; d = d / np.linalg.norm(d); door = np.array([q[0], q[2]]) - d * a.inside
obj = {'kind': 'Prop', 'identifier': 'dibujaron/ws-enginehouse-1', 'position': [round(float(door[0]), 3), q[1], round(float(door[1]), 3)],
       'rotation': [0.0, round(math.degrees(math.atan2(-d[0], -d[1])) % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fuw-service'}
key = f'uw-svc-{town}-enginehouse'; print(key, obj['position'], 'yaw', obj['rotation'][1])
if a.write:
    M['objects'][key] = obj; import mapio; mapio.dump(M, mp); print('wrote')
