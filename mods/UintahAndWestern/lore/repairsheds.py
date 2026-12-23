"""The car inspector's shed beside each lineside repair track (Dutch, Vernal, Theodore, Mountain Home), so the track shows what it is.

Author, 2026-12-21: "did you put a prop or something there to indicate what they are? little shed maybe?" The repair
tracks are in lore/dutch and lore/vernal industries.json (uw-dutch-rip, uw-vernal-rip); they refill oil and clear
hotboxes. One base-game utility shed each, its front 4.2 m from the track's centre on the level ground at the foot of the bank, objects uw-rip-dutch-* and
uw-rip-vernal-*. Kept apart from the towns' scripts, so placing them moves nothing else.

usage: python lore/repairsheds.py [--write]
"""
import os, sys, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Scene

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
# name, rail file, metres along it, side (+1 right of the file's direction, -1 left): away from the main on both
SHEDS = [('dutch', 'rail-sd-dutchcoal-00.npy', 24.0, +1), ('vernal', 'rail-sd-vernal-house-00.npy', 165.0, -1),
         ('theodore', 'rail-sd-theodore-house-00.npy', 60.0, -1), ('mountain-home', 'rail-sd-mountain-home-rip-00.npy', 90.0, +1)]
bad = 0; scenes = []
for name, f, m, side in SHEDS:
    r = np.load(os.path.join(HERE, 'terrain-survey', f))[:, :2]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]
    at = lambda s: np.array([np.interp(s, d, r[:, 0]), np.interp(s, d, r[:, 1])])
    c = at(m); t = at(m + 4) - at(m - 4); t /= np.hypot(*t); n = side * np.array([t[1], -t[0]])
    S = Scene(f'uw-rip-{name}', (c[0] - 120, c[1] - 120, c[0] + 120, c[1] + 120))
    p = S.facing('rr/utility-shed', c + 4.2 * n, -n, label="Car inspector's shed", folder='Repair track', clear=1.2)
    probs = S.check()
    # the towns' buildings are not in this scene: check them by their origins
    for k, v in S.M['objects'].items():
        if v.get('kind') == 'Prop' and not k.startswith('uw-rip-'):
            e = np.hypot(v['position'][0] - p['x'], v['position'][2] - p['z'])
            if e < 25: print(f'  {name}: {k} stands {e:.1f} m away')
    print(f"{name}: shed at ({p['x']:.1f}, {p['z']:.1f}) yaw {p['yaw']:.1f} y {p['y']}")
    for q in S.notes + probs: print('  ', q)
    bad += len(probs); scenes.append((name, S))
print(f'{bad} problems')
if a.write:
    if bad: sys.exit('not written: fix the problems first')
    for name, S in scenes: print(S.write(f'{name.title()} repair track'))
