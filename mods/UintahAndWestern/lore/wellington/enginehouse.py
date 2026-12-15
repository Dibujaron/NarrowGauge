"""Place Wellington's 2-stall enginehouse (WS ws-enginehouse-2) over the ends of its two tracks (punchlist 26).

The plan's engine service track and enginehouse track 2 (lore/wellington/plan.py) end side by side, 4.5 m apart. The
building's origin is at rail head between the tracks at the door face and it runs 26 m along -Z (tools/props.json), so
it stands with its doors `--inside` m back from the track ends and the tracks running in to near its back wall.
The repair spans (lore/wellington/industries.json: the last ~40 m of each track) then lie mostly inside it.

usage: python lore/wellington/enginehouse.py [--inside 24] [--write]
"""
import argparse, json, math, os
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ap = argparse.ArgumentParser(); ap.add_argument('--inside', type=float, default=24.0); ap.add_argument('--write', action='store_true')
a = ap.parse_args()
pl = {t['name']: np.array(t['points'])[:, :2] for t in json.load(open(os.path.join(ROOT, 'lore', 'wellington', 'plan.json')))['tracks']}
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']
deg = {}
for s in M['graph']['segments'].values():
    for k in (s['a'], s['b']): deg[k] = deg.get(k, 0) + 1
ends = [k for k in N if k.startswith('N-yd-we-') and deg.get(k) == 1]
E = []
for name in ('Engine service track (ash pit, coal, water, sand)', 'Enginehouse track 2'):
    P = pl[name]; e = P[-1]; k = min(ends, key=lambda k: math.hypot(N[k]['position'][0] - e[0], N[k]['position'][2] - e[1]))
    q = np.array(N[k]['position']); d = P[-1] - P[-6]; d = d / np.linalg.norm(d)
    print(f'{name}: end node {k} ({math.hypot(q[0] - e[0], q[2] - e[1]):.2f} m off the plan end)')
    E.append((q, d))
(q1, d1), (q2, d2) = E
print(f'ends {np.hypot(q1[0] - q2[0], q1[2] - q2[2]):.2f} m apart; bearings differ {math.degrees(math.acos(min(1, float(d1 @ d2)))):.2f} deg')
d = (d1 + d2) / np.linalg.norm(d1 + d2); mid = (q1 + q2) / 2
door = np.array([mid[0] - d[0] * a.inside, mid[2] - d[1] * a.inside])
y = float((q1[1] + q2[1]) / 2)                       # nodes sit at rail head
yaw = (math.degrees(math.atan2(-d[0], -d[1]))) % 360  # local +Z (out of the doors) points back along the tracks
obj = {'kind': 'Prop', 'identifier': 'dibujaron/ws-enginehouse-2', 'position': [round(door[0], 3), round(y, 3), round(door[1], 3)],
       'rotation': [0.0, round(yaw, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fwellington-engine'}
print('uw-wellington-enginehouse-building', obj['position'], 'yaw', obj['rotation'][1])
if a.write:
    M['objects']['uw-wellington-enginehouse-building'] = obj
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
