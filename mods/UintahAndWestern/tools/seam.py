"""Blend new terrain tiles into the edited original block so no step shows at the join.

The original 11 x 11 tiles round Myton (x, y in -5..5) were smoothed by smooth.py; tiles
fetched later (the main-line corridor) are raw lidar, so heights jump where a smoothed
feature meets the block edge (up to ~6 m south of Myton, 2026-12-06). For every new tile that
shares an edge with the block, the step along that edge (old minus new, lightly smoothed) is
added to the new tile, fading linearly to zero --fade metres from the edge. Old tiles are
not touched. Reads the new tiles' heights from PRISTINE_DIR (as fetched) so runs don't
compound; updates the tile headers and Terrain.json min/max.

usage: python tools/seam.py PRISTINE_DIR Terrain [--fade 150] [--block 5]
"""
import argparse, json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, os.path.dirname(__file__))
from smooth import read_heights, write_heights

fmt = lambda v: ('-%03d' % -v) if v < 0 else '%03d' % v
name = lambda tx, ty: f'tile_{fmt(tx)}_{fmt(ty)}.riff'

ap = argparse.ArgumentParser()
ap.add_argument('pristine_dir'); ap.add_argument('terrain_dir')
ap.add_argument('--fade', type=float, default=150.0)
ap.add_argument('--block', type=int, default=5, help='original block is -B..B in both axes')
a = ap.parse_args()
B = a.block
old = lambda tx, ty: -B <= tx <= B and -B <= ty <= B
manifest_path = os.path.join(a.terrain_dir, 'Terrain.json')
man = json.load(open(manifest_path))
entry = {(t['x'], t['y']): t for t in man['tiles']}
done = []
for (tx, ty) in sorted(entry):
    if old(tx, ty) or not os.path.exists(os.path.join(a.pristine_dir, name(tx, ty))): continue
    H = read_heights(os.path.join(a.pristine_dir, name(tx, ty))); n = H.shape[0]
    dist = np.arange(n) * 500.0 / (n - 1)          # metres from row/col 0
    w0 = np.clip(1 - dist / a.fade, 0, 1)          # weight near index 0
    w1 = w0[::-1]                                  # weight near index n-1
    add = np.zeros_like(H); steps = []
    # rows: 0 = south, n-1 = north; cols: 0 = west, n-1 = east
    for (dx, dy, mine, theirs, w, axis) in (
            (0, 1, lambda h: h[-1, :], lambda h: h[0, :], w1, 0),     # old tile to the north
            (0, -1, lambda h: h[0, :], lambda h: h[-1, :], w0, 0),    # to the south
            (1, 0, lambda h: h[:, -1], lambda h: h[:, 0], w1, 1),     # to the east
            (-1, 0, lambda h: h[:, 0], lambda h: h[:, -1], w0, 1)):   # to the west
        if not (old(tx + dx, ty + dy) and (tx + dx, ty + dy) in entry): continue
        O = read_heights(os.path.join(a.terrain_dir, name(tx + dx, ty + dy)))
        d = gaussian_filter1d(theirs(O) - mine(H), 3, mode='nearest')
        add += (w[:, None] * d[None, :]) if axis == 0 else (d[:, None] * w[None, :])
        steps.append(np.abs(d).max())
    if not steps: continue
    H2 = H + add
    write_heights(os.path.join(a.terrain_dir, name(tx, ty)), H2)
    e = entry[(tx, ty)]; e['min'], e['max'] = int(np.floor(H2.min())), int(np.ceil(H2.max()))
    done.append((tx, ty, max(steps)))
json.dump(man, open(manifest_path, 'w'), separators=(',', ':'))   # compact, as the game writes it
big = [d for d in done if d[2] > 0.5]
print(f'{len(done)} border tiles blended; steps over 0.5 m: ' + ', '.join(f'({x},{y}) {s:.1f} m' for x, y, s in big))
