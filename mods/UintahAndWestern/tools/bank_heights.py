"""Heights for a slag bank's skin model, from the live (carved) terrain.

tools/pit_dig.py builds a "heap" into the pre-carve tiles; tools/roadbed.py then carves the live tiles from them, and its
own fill slopes and smoothing near the tracks leave the ground up to ~1.4 m off the heap in places (2026-12-13). A skin
made from the heap heights let that ground poke through, so the skin follows the live ground instead: this writes the
npz that Western Structures' smelter_yard.py --kind bank reads (H: live ground, H0: the ground before the heap, from
pit_dig's _pit-base snapshots; raised: the bank, i.e. where the live ground stands over H0 near the heap).

usage: python tools/bank_heights.py --plan lore/wellington/smelter/plan.json --out bank.npz
Run it after pit_dig.py --write and roadbed.py; rebuild the skin model from it whenever either changes.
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
np.savez_compressed(a.out, H=H, H0=H0, gx=gx, gz=gz, raised=raised)
print(f'bank: {raised.sum()} cells ({raised.sum() * c * c / 1e4:.2f} ha), up to {np.max(np.where(raised, H - H0, 0)):.1f} m; wrote {a.out}')
