"""Move single PIs of a fitted line sideways by hand and rebuild it (hand.build), for spots
where the line sits on fill or trestle beside ground at rail level (author, 2026-12-08, km 79:
"just far enough upstream so the ground is the same level as where it is now").

usage: python reloc/nudge.py IN.json OUT.json PI:OFFSET [PI:OFFSET ...]
OFFSET in metres, + = left of the line's direction of travel (away from Wellington).
"""
import json, sys, numpy as np
sys.path.insert(0, '.'); import hand
d = json.load(open(sys.argv[1])); P = np.array(d['pi'])
for arg in sys.argv[3:]:
    k, off = arg.split(':'); k = int(k); off = float(off)
    t = P[k + 1, :2] - P[k - 1, :2]; t /= np.linalg.norm(t); P[k, :2] += np.array([-t[1], t[0]]) * off
for _ in range(60):
    line, ov = hand.build(P[:, :2], P[:, 2], 5.0)
    if ov < 0.5: break
    P[1:-1, 2] = np.maximum(60.0, P[1:-1, 2] * 0.97)
E0 = np.array([d['x'][0], d['z'][0]]); E1 = np.array([d['x'][-1], d['z'][-1]])
i0 = int(np.argmin(np.linalg.norm(line - E0, axis=1))); i1 = int(np.argmin(np.linalg.norm(line - E1, axis=1)))
line = np.vstack([E0, line[i0 + 1:i1], E1])
d.update({'x': line[:, 0].round(2).tolist(), 'z': line[:, 1].round(2).tolist(), 'pi': P.round(1).tolist()})
d.setdefault('params', {})['nudged'] = sys.argv[3:]
json.dump(d, open(sys.argv[2], 'w')); print('overlap', round(ov, 2), 'length %.2f km' % (np.sum(np.linalg.norm(np.diff(line, axis=0), axis=1)) / 1000))
