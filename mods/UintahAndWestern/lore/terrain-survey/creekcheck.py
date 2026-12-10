"""Every crossing of a traced creek (creeks/, the water in the map) by a line, and what the line
stands on there: trestle (good), tunnel, or ground (the water would cut the roadbed).
usage: python creekcheck.py reloc/n3d.json"""
import json, sys
import numpy as np
import cost

d = json.load(open(sys.argv[1])); x, z = np.array(d['x']), np.array(d['z']); st = np.array(d['state'])
km = np.array(d['km']); h = np.array(d['rail']) - np.array(d['ground'])
s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
bad = 0; xs = cost.creek_crossings(cost.creeks(), s, x, z)
for sc, A, w, sn, cid in xs:
    i = int(np.argmin(np.abs(s - sc))); k = float(np.interp(sc, s, km))
    on = {0: 'GROUND', 1: 'trestle', 2: 'tunnel'}[int(st[i])]
    bad += on == 'GROUND'
    print(f'km {k:7.2f}  creek-{cid:03d}  {A:6.0f} km2  water {w:4.1f} m  angle {np.degrees(np.arcsin(min(sn, 1))):3.0f} deg  {on:8s} deck {h[i]:5.1f} m')
print(f'{len(xs)} crossings, {bad} on the ground')
