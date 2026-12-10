"""Split a whole-line optimize.py result into the main line's sections (mainline/A.json ... H.json)
for mainline.py, cutting at the points nearest the current sections' starts.
usage: python tosections.py reloc/opt1.json"""
import json, os, string, sys
import numpy as np

d = json.load(open(sys.argv[1])); X = np.c_[d['x'], d['z']]
keys = [k for k in string.ascii_uppercase if os.path.exists(f'mainline/{k}.json')]
starts = [0]
for k in keys[1:]:
    o = json.load(open(f'mainline/{k}.json')); p = np.array([o['x'][0], o['z'][0]])
    i = int(np.argmin(np.linalg.norm(X - p, axis=1))); starts.append(i)
assert starts == sorted(starts), starts
ends = starts[1:] + [len(X) - 1]
cols = ('x', 'z', 'ground', 'rail', 'radius', 'state', 'lat', 'lon', 'cut_e', 'cut_r', 'fill', 'km')   # km: the optimizer's own (stations are not all 25 m apart at joins)
for k, a, b in zip(keys, starts, ends):
    out = {c: d[c][a:b + 1] for c in cols if c in d}
    out.update(ds=d['ds'], params={'from': sys.argv[1], 'section': k})
    json.dump(out, open(f'mainline/{k}.json', 'w'))
    print(f'{k}: km {d["km"][a]:.2f}-{d["km"][b]:.2f}')
