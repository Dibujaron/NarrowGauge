"""Broaden tight curves, after the optimizer (author, 2026-12-10: "curve broadening could be a
post-pass; it shouldn't increase the grade hardly at all, so unless the grade is already at the
limit we can just... do it where curves are tight").

Every curve under --below m radius is widened toward --target m, keeping its PI: as far as the
tangents either side leave room for (LIMIT['reverse_tangent'] between reverse curves), and no
further than moves the curve's middle --shift m toward the inside (its external distance
R (sec(D/2) - 1) grows with R), so the line stays on the ground the optimizer chose and a hairpin
only widens a little. Tightest curves first, then the rest in turn, a few sweeps.

Then regrade and write with the optimizer itself, which also re-chooses the structures:
  python broaden.py reloc/n3i.json reloc/n3i-b-pi.json
  python optimize.py --init reloc/n3i-b-pi.json --rail reloc/n3i.json --out reloc/n3j --rounds 0 --ruling 0.03 --helpers none --keep ''

usage: python broaden.py IN.json OUT.json [--below 100] [--target 150] [--shift 6]
"""
import argparse, json, math
import numpy as np
from cost import Layout, LIMIT

ap = argparse.ArgumentParser()
ap.add_argument('inp'); ap.add_argument('out')
ap.add_argument('--below', type=float, default=100.0, help='widen curves tighter than this (m)')
ap.add_argument('--target', type=float, default=150.0, help='widen toward this radius (m)')
ap.add_argument('--shift', type=float, default=6.0, help='most the middle of a curve may move inward (m)')
a = ap.parse_args()

f = json.load(open(a.inp)); PI = np.array(f['pi'], float); P, R = PI[:, :2], PI[:, 2].copy()
lay = Layout(P, R); assert lay.ok, 'input layout not valid'
R0 = R.copy(); D = np.abs(lay.D)

def ext(r, d): return r * (1 / math.cos(min(d, math.radians(179)) / 2) - 1)

def fits(k, r):
    R2 = R.copy(); R2[k] = r; L2 = Layout(P, R2)
    return L2.ok

todo = [k for k in range(1, len(P) - 1) if D[k] > math.radians(0.5) and R[k] < a.below]
for sweep in range(3):
    for k in sorted(todo, key=lambda k: R[k]):
        cap = a.target
        # the middle of the curve moves inward by ext(new) - ext(old) (same PI)
        lo, hi = R[k], cap
        while ext(hi, D[k]) - ext(R0[k], D[k]) > a.shift and hi - lo > 0.5: hi = (lo + hi) / 2
        hi = min(hi, cap)
        if hi <= R[k] + 0.5: continue
        if fits(k, hi): R[k] = hi; continue
        for _ in range(12):                                   # largest radius that fits, by bisection
            mid = (lo + hi) / 2
            if fits(k, mid): lo = mid
            else: hi = mid
        R[k] = lo
R = np.where(R > R0, np.floor(R * 10) / 10, R); lay = Layout(P, R); assert lay.ok
ch = [k for k in todo if R[k] > R0[k] + 1]
print(f'{len(todo)} curves under {a.below:.0f} m; {len(ch)} widened, '
      f'median {np.median(R0[ch]):.0f} -> {np.median(R[ch]):.0f} m' if ch else 'none widened')
for lim in (61, 73, 80, 100):
    print(f'  curves <= {lim} m: {int(np.sum((R0[1:-1] <= lim) & (D[1:-1] > math.radians(0.5))))} -> {int(np.sum((R[1:-1] <= lim) & (D[1:-1] > math.radians(0.5))))}')
g = dict(f); g['pi'] = np.c_[P, R].tolist()
json.dump(g, open(a.out, 'w'))
print('wrote', a.out)
