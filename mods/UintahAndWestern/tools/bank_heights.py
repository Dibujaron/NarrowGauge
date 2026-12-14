"""Heights for a slag bank's skin model, from the live (carved) terrain.

tools/pit_dig.py builds a "heap" into the pre-carve tiles; tools/roadbed.py then carves the live tiles from them, and its
own fill slopes and smoothing near the tracks leave the ground up to ~1.4 m off the heap in places (2026-12-13). A skin
made from the heap heights let that ground poke through, so the skin follows the live ground instead: this writes the
npz that Western Structures' smelter_yard.py --kind bank reads (H: live ground, H0: the ground before the heap, from
pit_dig's _pit-base snapshots; raised: the bank, i.e. where the live ground stands over H0 near the heap).

usage: python tools/bank_heights.py --plan lore/wellington/smelter/plan.json --out bank.npz
Run it after pit_dig.py --write and roadbed.py; rebuild the skin model from it whenever either changes.

T: near the bank's 2 ft track (Data/Map.json narrowGauge "2ft" segments), the skin's floor (NaN elsewhere); TF: where the
skin takes T outright (else the higher of T and the bank skin). The game draws its own roadbed under track
(Track/RoadbedBuilder: the ground at 0.217 m under the rail head within 1 m, blended back over 20 m; ties' tops ~0.18 m
under it, so only a few cm between), up to 0.28 m over these tiles (carved 0.5 m under the rail).
- Under the track (--rib-half of the centre line) the skin is a ribbon that follows the line exactly (RB: x, height,
  z; RI: run id), --rib-cover over the roadbed, under the tie tops; the grid skin dives under it within --dive. A grid skin
  alone (1 m cells) left a sawtooth of roadbed dirt along the line and buried the ties where the bank's own lift won
  (author, 2026-12-14, screenshot).
- Beside it the grid follows the game's roadbed estimate (flat to --flat-half, smoothstep back to the ground over
  20 m) plus --cover, rising to it over 1 m from --dive, so it stands clear of the roadbed at the ribbon's edge; only where the ground lies within 1 m under the
  bed (the bank's top and the incline, not its faces).
"""
import argparse, json, math, os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smooth import read_heights, name
import terrain_paths as tp

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--plan', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--margin', type=float, default=40.0, help='m round the heap lines to take')
ap.add_argument('--cover', type=float, default=0.12, help='m of skin over the game roadbed beside the 2 ft track')
ap.add_argument('--rib-half', type=float, default=1.6, help='m each side of the 2 ft centre line: the ribbon')
ap.add_argument('--dive', type=float, default=1.0, help='m each side of the centre line where the grid lies under the ribbon')
ap.add_argument('--rib-cover', type=float, default=0.02, help='m of ribbon over the game roadbed (tie tops ~0.04)')
ap.add_argument('--flat-half', type=float, default=1.5, help='m each side of the centre line where the game bed is flat')
a = ap.parse_args()
P = json.load(open(os.path.join(ROOT, a.plan) if not os.path.isabs(a.plan) else a.plan))
heaps = [q for q in P['pit']['parts'] if q['kind'] == 'heap']
pts = np.vstack([np.array(L, float)[:, :2] for q in heaps for L in q['lines']])
meta = json.load(open(os.path.join(tp.LIVE, 'Terrain.json')))
size, res = meta['tileDimension'], meta['heightmapResolution']; n = res - 1; c = size / n
x0, z0 = pts.min(0) - a.margin; x1, z1 = pts.max(0) + a.margin
txs = range(int(math.floor(x0 / size)), int(math.floor(x1 / size)) + 1); tys = range(int(math.floor(z0 / size)), int(math.floor(z1 / size)) + 1)
H = np.full((len(tys) * n + 1, len(txs) * n + 1), np.nan); H0 = H.copy()
for i, ty in enumerate(tys):
    for j, tx in enumerate(txs):
        sl = np.s_[i * n:i * n + res, j * n:j * n + res]
        H[sl] = read_heights(os.path.join(tp.LIVE, name(tx, ty)))
        base = os.path.join(tp.PRECARVE, '_pit-base', name(tx, ty))
        H0[sl] = read_heights(base if os.path.exists(base) else os.path.join(tp.PRECARVE, name(tx, ty)))
gx = txs[0] * size + np.arange(H.shape[1]) * c; gz = tys[0] * size + np.arange(H.shape[0]) * c
ci = (gx >= x0) & (gx <= x1); ri = (gz >= z0) & (gz <= z1)
H, H0, gx, gz = H[np.ix_(ri, ci)], H0[np.ix_(ri, ci)], gx[ci], gz[ri]
# the bank: ground raised over its pre-heap level, in one piece with the heap's lines
X, Z = np.meshgrid(gx, gz)
from scipy.spatial import cKDTree
d, _ = cKDTree(pts).query(np.c_[X.ravel(), Z.ravel()]); d = d.reshape(H.shape)
up = (H - H0 > 0.05) & (d < a.margin)
lab, _ = ndimage.label(up); keep = np.unique(lab[up & (d < 3.0)]); raised = np.isin(lab, keep[keep > 0])
# the 2 ft track over the bank: sample each segment (straight between its nodes) every 0.25 m with its rail height
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
N, S = M['graph']['nodes'], M['graph']['segments']
tp_ = []
for sid, gauge in M['narrowGauge']['segments'].items():
    if gauge != '2ft' or sid not in S: continue
    pa, pb = (np.array(N[S[sid][k]]['position'], float) for k in ('a', 'b'))
    k = max(2, int(np.hypot(*(pb - pa)[[0, 2]]) / 0.25) + 1)
    tp_.append(pa + (pb - pa) * np.linspace(0, 1, k)[:, None])
T = np.full(H.shape, np.nan); TF = np.zeros(H.shape, bool); RB = np.zeros((0, 3)); RI = np.zeros(0, int)
if tp_:
    TP = np.vstack(tp_); dt, it = cKDTree(TP[:, [0, 2]]).query(np.c_[X.ravel(), Z.ravel()])
    dt, it = dt.reshape(H.shape), it.reshape(H.shape)
    bed = TP[it, 1] - 0.217                                   # the game's roadbed level at the nearest track point
    sx_ = np.clip((dt - a.flat_half) / 20.0, 0, 1); w = 1 - sx_ * sx_ * (3 - 2 * sx_)
    G = H + (bed - H) * w                                     # the game's ground, estimated
    ramp = np.clip(dt - a.dive, 0, 1)                         # cover rises over 1 m from --dive (inside the ribbon's edge)
    F = np.where(dt <= a.dive, bed - 0.03, G + a.rib_cover + (a.cover - a.rib_cover) * ramp)
    near = ndimage.binary_dilation(raised, iterations=2)
    on = (w > 0) & (bed - H > -0.3) & (bed - H < 1.0) & near
    T[on] = F[on]; TF = on & (dt <= a.dive + 1.0)
    # the ribbon: the track samples over the bank, in runs (a break wherever the line leaves it)
    ri, rj = (np.clip(np.round((TP[:, k] - g0) / c).astype(int), 0, m - 1) for k, g0, m in ((2, gz[0], len(gz)), (0, gx[0], len(gx))))
    keep = near[ri, rj] & (gx[0] <= TP[:, 0]) & (TP[:, 0] <= gx[-1]) & (gz[0] <= TP[:, 2]) & (TP[:, 2] <= gz[-1])
    seg = np.concatenate([np.full(len(q), k) for k, q in enumerate(tp_)])
    brk = np.r_[True, (seg[1:] != seg[:-1]) | ~keep[:-1]]
    run = np.cumsum(brk) - 1
    RB = np.c_[TP[keep, 0], TP[keep, 1] - 0.217 + a.rib_cover, TP[keep, 2]]; RI = run[keep]
np.savez_compressed(a.out, H=H, H0=H0, gx=gx, gz=gz, raised=raised, T=T, TF=TF, RB=RB, RI=RI)
print(f'2 ft track over the bank: {np.isfinite(T).sum()} cells ({TF.sum()} forced), ribbon {len(RB)} samples in {len(np.unique(RI))} runs')
print(f'bank: {raised.sum()} cells ({raised.sum() * c * c / 1e4:.2f} ha), up to {np.max(np.where(raised, H - H0, 0)):.1f} m; wrote {a.out}')
