"""Place an enginehouse (WS ws-enginehouse-2) over the end of a wye's tail (the sawmills' engine service, punchlist 49).

The tail (track '<name>: leg 1 and tail' of lore/wyes/<site>.json, in the map as S-yd-<site>-*) ends in a bumper; the
house stands with its doors `--inside` m back from that end and the tail running in on one stall (the building's
tracks are at X = -2.25 and +2.25 of its origin, rail head at the door face, 26 m deep along -Z: tools/props.json).
The empty stall goes on the side with more room from other track. The object is hidden until its milestone (key
uw-svc-<town>-enginehouse, src/Progression.cs SawmillEngineService).

usage: python lore/wyes/enginehouse.py <site> <town> [--inside 24] [--write]
"""
import argparse, json, math, os
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('town')
ap.add_argument('--inside', type=float, default=24.0); ap.add_argument('--write', action='store_true')
a = ap.parse_args()
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']
deg = {}
for s in S.values():
    for k in (s['a'], s['b']): deg[k] = deg.get(k, 0) + 1
plan = json.load(open(os.path.join(ROOT, 'lore', 'wyes', f'{a.site}.json')))
P = np.array([t for t in plan['tracks'] if t['name'].endswith('leg 1 and tail')][0]['points'])[:, :2]
ends = [k for k in N if k.startswith(f'N-yd-{a.site}-') and deg.get(k) == 1]
k = min(ends, key=lambda k: math.hypot(N[k]['position'][0] - P[-1, 0], N[k]['position'][2] - P[-1, 1]))
q = np.array(N[k]['position']); d = P[-1] - P[-6]; d = d / np.linalg.norm(d)
print(f'tail end node {k} ({math.hypot(q[0] - P[-1, 0], q[2] - P[-1, 1]):.2f} m off the plan end)')
yaw = math.degrees(math.atan2(-d[0], -d[1])) % 360       # local +Z (out of the doors) points back along the tail
fz = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))]); fx = np.array([fz[1], -fz[0]])
door_on_track = np.array([q[0], q[2]]) - d * a.inside
# other track: every node not on this tail's last 60 m
others = np.array([[n['position'][0], n['position'][2]] for kk, n in N.items()
                   if math.hypot(n['position'][0] - q[0], n['position'][2] - q[2]) < 120 and
                   np.min(np.hypot(P[-40:, 0] - n['position'][0], P[-40:, 1] - n['position'][2])) > 3.0] or [[1e9, 1e9]])
best = None
for sx in (1.0, -1.0):                                    # tail on the +2.25 stall (sx 1) or the -2.25 one
    origin = door_on_track - fx * 2.25 * sx
    foot = np.array([origin + fx * x + fz * z for x in (-5, 0, 5) for z in (0, -13, -26)])
    room = float(np.min(np.hypot(foot[:, None, 0] - others[None, :, 0], foot[:, None, 1] - others[None, :, 1])))
    print(f'  tail in the {"+" if sx > 0 else "-"}2.25 stall: nearest other track {room:.1f} m from the footprint')
    if best is None or room > best[0]: best = (room, origin)
room, origin = best
obj = {'kind': 'Prop', 'identifier': 'dibujaron/ws-enginehouse-2', 'position': [round(float(origin[0]), 3), round(float(q[1]), 3), round(float(origin[1]), 3)],
       'rotation': [0.0, round(yaw, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fuw-service'}
key = f'uw-svc-{a.town}-enginehouse'
print(key, obj['position'], 'yaw', obj['rotation'][1])
if a.write:
    M['objects'][key] = obj
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
