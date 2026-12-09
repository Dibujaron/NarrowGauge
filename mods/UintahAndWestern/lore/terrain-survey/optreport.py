"""Curves, tangents and works of a located line over a stretch, for checking optimize.py output
against the author's notes.  usage: python optreport.py LINE.json KM0 KM1 [OTHER.json]"""
import json, math, sys
import numpy as np
sys.path.insert(0, '.')
from cost import Layout

def report(path, k0, k1):
    d = json.load(open(path)); P = np.array(d['pi']); lay = Layout(P[:, :2], P[:, 2])
    km = np.array(d['km']) if 'km' in d else np.arange(len(d['rail'])) * d['ds'] / 1e3
    s0 = float(np.linalg.norm(np.array([d['x'][0], d['z'][0]]) - P[0, :2]))
    print(f'== {path}')
    for i in range(1, len(P) - 1):
        a, b = (lay.BC[i] - s0) / 1e3, (lay.EC[i] - s0) / 1e3
        if b < k0 or a > k1: continue
        print(f'  PI {i:3d} km {a:7.3f}-{b:7.3f}  {"L" if lay.D[i] > 0 else "R"} {math.degrees(abs(lay.D[i])):5.1f} deg  R {P[i, 2]:5.0f}  arc {b * 1e3 - a * 1e3:4.0f} m  then tangent {lay.tl[i]:5.0f} m')
    sel = (km >= k0) & (km <= k1)
    h = np.array(d['rail'])[sel] - np.array(d['ground'])[sel]
    st = np.array(d.get('state', [0] * len(km)))[sel]
    print(f'  max fill {h[st == 0].max():.1f} m, max cut {-h[st == 0].min():.1f} m, trestle {np.sum(st == 1) * d["ds"]:.0f} m, tunnel {np.sum(st == 2) * d["ds"]:.0f} m; '
          f'fill >8 m over {np.sum((h > 8) & (st == 0)) * d["ds"]:.0f} m, cut >8 m over {np.sum((h < -8) & (st == 0)) * d["ds"]:.0f} m')

k0, k1 = float(sys.argv[2]), float(sys.argv[3])
for p in [sys.argv[1]] + sys.argv[4:]: report(p, k0, k1)
