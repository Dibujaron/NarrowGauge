"""Place Ewing Locomotive Works (WS ws-ewing-works, blender/ewing.py) over its two tracks.

The shop spans plan.py's Ewing feature (s 2318-2440): the 3 ft main (offset -46.5) and the standard-gauge track in
(offset -30), parallel there. The prop's origin is at rail head on the building's centreline at the west door face;
it runs east along its -Z, so its rotation is the strip's bearing + 180. Its --grade (along) and --cross (across, toward
the standard gauge) are fitted here to the yard nodes of both tracks inside the shop: rebuild the prop with the printed
arguments if the yard moves.

usage: python lore/wellington/ewing.py [--write]
"""
import argparse, json, math, os
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
p = json.load(open(os.path.join(ROOT, 'lore', 'wellington', 'plan.json')))
A = np.array(p['frame']['A']); BRG = p['frame']['bearing']; b = math.radians(BRG)
U = np.array([math.sin(b), math.cos(b)]); RT = np.array([U[1], -U[0]])
S0, S1 = 2318.0, 2440.0                       # the shop's west and east walls (plan.py S_EW0, S_EW1)
OFF_NG, OFF_SG = -46.5, -30.0                 # the two tracks
OFF_C = (-51.25 + -25.0) / 2                  # the shop's centreline (plan.py OFF_EW_N, OFF_EW_S)
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8'))
rows = []
for k, v in M['graph']['nodes'].items():
    if not k.startswith('N-yd-we'): continue
    x, y, z = v['position']; d = np.array([x, z]) - A; s, off = float(d @ U), float(d @ RT)
    if S0 - 40 < s < S1 + 5 and min(abs(off - OFF_NG), abs(off - OFF_SG)) < 0.3:
        rows.append((s - S0, off - OFF_C, y))      # along (east), across (+ toward the standard gauge, south), rail height
R = np.array(rows)
(ga, gc, y0), *_ = np.linalg.lstsq(np.c_[R[:, 0], R[:, 1], np.ones(len(R))], R[:, 2], rcond=None)
res = R[:, 2] - (ga * R[:, 0] + gc * R[:, 1] + y0)
o = A + S0 * U + OFF_C * RT
print(f'{len(R)} nodes; fit residual {np.abs(res).max():.3f} m at most')
print(f'blender ewing.py -- --grade {-ga:.4f} --cross {gc:.4f}   (rail {y0:.2f} m at the door face, {o.round(2)})')
oid = 'uw-ewing-works-shops'
M['objects'][oid] = {'kind': 'Prop', 'identifier': 'dibujaron/ws-ewing-works', 'position': [round(float(o[0]), 3), round(float(y0), 3), round(float(o[1]), 3)],
                     'rotation': [0.0, round((BRG + 180.0) % 360.0, 2), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fwellington-docks'}
if a.write:
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote {oid}')
