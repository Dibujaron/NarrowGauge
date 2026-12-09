# Myton bluff descent by hand: replace fit PIs 270-277 with a two-curve diagonal down the bluff face
import json, sys, math, numpy as np
sys.path.insert(0, '.'); import hand
SRC = sys.argv[4] if len(sys.argv) > 4 else 'reloc/all-f6.json'; DST = sys.argv[5] if len(sys.argv) > 5 else 'reloc/all-f8.json'
f = json.load(open(SRC)); P = np.array(f['pi'])
b = int(np.argmin(np.linalg.norm(P[:, :2] - [-2464., -5326.], axis=1)))   # f6's PI 268, where the hand staking starts
MERGE_KINK = len(sys.argv) > 6 and sys.argv[6] == 'kink'
def isect(p1, d1, p2, d2):
    s_ = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1); return p1 + d1 * s_[0]
bench_p = np.array([-1389., -2348.]); bench_d = np.array([-1149., -2280.]) - bench_p
off = float(sys.argv[1]) if len(sys.argv) > 1 else 0          # shift the bench tangent sideways (m, + = north-west)
n_ = np.array([-bench_d[1], bench_d[0]]) / np.linalg.norm(bench_d); bench_p = bench_p + n_ * off
north_p = np.array([-1830., -3595.]); north_d = np.array([-1767., -2597.]) - north_p       # old line's tangent north along the bench
X1 = isect(north_p, north_d, bench_p, bench_d)
# final tangent: the old one the Myton yard plan is drawn on (lore/myton: 1.9 km at bearing ~21 deg,
# heading 69.4 deg here, ending at (11.0, 4.4))
M = np.array([11.0, 4.4]); md = np.array([math.cos(math.radians(69.4)), math.sin(math.radians(69.4))])
X2 = isect(bench_p, bench_d, M, md)
R1, R2 = (float(v) for v in sys.argv[2:4]) if len(sys.argv) > 3 else (200., 200.)
Y = isect(P[b - 1, :2], P[b, :2] - P[b - 1, :2], X1, np.array([-2375., -5243.]) - X1)   # f6's PI 269 sets the bench tangent's far end     # PIs 268 and 269 (both right, short tangent) -> one
Pn = np.vstack([P[:b], [[*Y, 200.0]], [[*X1, R1], [*X2, R2]], [[*(M + md * 300), 0.0]]])
if MERGE_KINK:   # f6's PIs 266 (R 274) and 267 (R 60): same hand, 200 m apart, read as a kink (author 2026-12-08, N-ml-2278-111850)
    K_ = isect(Pn[b - 3, :2], Pn[b - 2, :2] - Pn[b - 3, :2], Pn[b, :2], Pn[b - 1, :2] - Pn[b, :2])
    Pn = np.vstack([Pn[:b - 2], [[*K_, 300.0]], Pn[b:]]); b -= 1
    print('kink merged at', K_.round(0))
print('Y', Y.round(0))
for _ in range(60):                                    # shrink curves that don't fit
    line, ov = hand.build(Pn[:, :2], Pn[:, 2], 5.0)
    if ov < 0.5: break
    for i in range(1, len(Pn) - 1):
        if b - 6 <= i <= b + 3: Pn[i, 2] = max(60.0, Pn[i, 2] * 0.95)
E0 = np.array([f['x'][0], f['z'][0]]); E1 = M
i0 = int(np.argmin(np.linalg.norm(line - E0, axis=1))); i1 = int(np.argmin(np.linalg.norm(line - E1, axis=1)))
line = np.vstack([E0, line[i0 + 1:i1], E1])             # trim to the true termini (fit.py's PIs run 300 m past them)
print('X1', X1.round(0), 'X2', X2.round(0), 'overlap', ov)
json.dump({'x': line[:, 0].round(2).tolist(), 'z': line[:, 1].round(2).tolist(), 'pi': Pn.round(1).tolist(), 'params': {'note': f'fit.py {SRC} with the Myton bluff descent staked by hand (PIs 270-277 replaced)'}}, open(DST, 'w'))
