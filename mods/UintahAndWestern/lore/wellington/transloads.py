"""Place the Wellington docks' transfer structures (WS ws-transload-*, blender/transload.py; punchlist 32).

Each dock in lore/wellington/plan.py (DOCKS) has a 3 ft track and a standard-gauge track parallel 14 m apart, either
side of the dock's plan feature (3 ft on the left looking along the strip's bearing, 109.1 deg). Each prop is built in
that frame (origin at rail head midway, tracks at x = -7 / +7) and on its dock's grade, fitted here from the yard nodes.
Rebuild a prop with the printed --length and --grade if the yard moves.

usage: python lore/wellington/transloads.py [--write]
"""
import argparse, json, math, os
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
KIND = {'General transfer dock': ('dock', 90), 'Liquid transfer': ('liquid', 50), 'Coal transload': ('coal', 110), 'Livestock transfer': ('stock', 90)}
p = json.load(open(os.path.join(ROOT, 'lore', 'wellington', 'plan.json')))
BRG = 109.1; b = math.radians(BRG); u = np.array([math.sin(b), math.cos(b)]); n = np.array([u[1], -u[0]])
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8'))
NP = np.array([[v['position'][0], v['position'][2], v['position'][1]] for k, v in M['graph']['nodes'].items() if k.startswith('N-yd-we')])
for f in p['features']:
    key = f['name'].split(' (')[0]
    if key not in KIND: continue
    kind, L = KIND[key]; c = np.array([f['x'], f['z']])
    o = (NP[:, :2] - c) @ n; al = (NP[:, :2] - c) @ u
    s = (np.minimum(np.abs(o - 7), np.abs(o + 7)) < 0.6) & (np.abs(al) < L / 2 + 15)
    g, y0 = np.linalg.lstsq(np.c_[al[s], np.ones(s.sum())], NP[s, 2], rcond=None)[0]
    oid = f'uw-wellington-transload-{kind}'
    print(f'{oid}: --kind {kind} --length {L} --grade {g:.4f}; rail {y0:.2f} m at {c.round(1)}')
    M['objects'][oid] = {'kind': 'Prop', 'identifier': f'dibujaron/ws-transload-{kind}', 'position': [round(float(c[0]), 3), round(float(y0), 3), round(float(c[1]), 3)],
                         'rotation': [0.0, BRG, 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fwellington-docks'}
if a.write:
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
