"""Cut and fill the terrain tiles under the main line.

The game's own roadbed (Track.RoadbedBuilder) only blends the ground toward the rail and cuts
at most 1 m, so where the line runs through a rise the track is buried (2026-12-06). This
carves the cuts and builds the fills into the tiles themselves:

- Roadbed surface --below m under the rail (the game's roadbed then dresses the last bit).
- Cuts: ground above the roadbed is cut down, flat for --cut-half m either side of the
  centre line (roadbed and ditches), then sloping up at --cut-slope (rise per metre; 2.0 is
  1/2:1, usual for sandstone and shale; 1:1 earth cuts read as sand, author 2026-12-06).
- Fills: ground below the roadbed is filled, flat for --fill-half m, then sloping down at
  --fill-slope (1/1.5: the usual 1.5:1 earth embankment). No fill under trestles.
- Land cover on the cut and fill surfaces becomes Dirt (22, the compacted ground the game
  uses for roads and yards), so fills don't read as drifting sand.

Reads heights and land cover from a pre-carve copy of the tiles (made from the live tiles on
the first run), so reruns after the line changes don't compound. Rerun smooth.py / seam.py
on the pre-carve copy, not the live tiles, or delete the copy to retake it.

Needs lore/terrain-survey/mainline-rail.npy from tools/mainline_to_map.py (the game's own
track curve). Updates the tile headers and Terrain.json min/max.

Only tiles near the line are written: after changing the pre-carve tiles elsewhere (green.py,
desertify.py), copy them all to Terrain/ first, then run this.

usage: python tools/roadbed.py [--precarve C:/Users/dibuj/dev/uw-terrain-precarve]
"""
import argparse, glob, json, os, shutil, struct, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from smooth import read_heights, write_heights, chunks

ROOT = os.path.join(os.path.dirname(__file__), '..')
ap = argparse.ArgumentParser()
ap.add_argument('--precarve', default='C:/Users/dibuj/dev/uw-terrain-precarve')
ap.add_argument('--below', type=float, default=0.5)
ap.add_argument('--cut-half', type=float, default=4.0)
ap.add_argument('--cut-slope', type=float, default=2.0)
ap.add_argument('--fill-half', type=float, default=2.5)
ap.add_argument('--fill-slope', type=float, default=1 / 1.5)
ap.add_argument('--dirt-over', type=float, default=0.3, help='mark Dirt where the ground moved more than this (m)')
a = ap.parse_args()

terrain = os.path.join(ROOT, 'Terrain')
if not os.path.isdir(a.precarve):
    os.makedirs(a.precarve)
    for f in glob.glob(os.path.join(terrain, 'tile_*.riff')) + [os.path.join(terrain, 'Terrain.json')]: shutil.copy2(f, a.precarve)
    open(os.path.join(a.precarve, 'README.txt'), 'w').write(
        'U&W terrain tiles before tools/roadbed.py carved the main line (smooth.py, seam.py and desertify.py applied). roadbed.py reads from here.\n')
    print('pre-carve copy made:', a.precarve)

R = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', 'mainline-rail.npy')).astype(np.float64)
tree = cKDTree(R[:, :2])
reach = 70.0                                  # metres from the line that can change (a 66 m cut slope)
fmt = lambda v: ('-%03d' % -v) if v < 0 else '%03d' % v
man_path = os.path.join(terrain, 'Terrain.json'); man = json.load(open(man_path))
entry = {(t['x'], t['y']): t for t in man['tiles']}
tiles = {(int(x // 500), int(z // 500)) for x, z in R[::20, :2] for x, z in [(x + dx, z + dz) for dx in (-reach, 0, reach) for dz in (-reach, 0, reach)]}
cut_v = fill_v = 0.0; n_tiles = 0
for (tx, ty) in sorted(tiles):
    name = f'tile_{fmt(tx)}_{fmt(ty)}.riff'
    src = os.path.join(a.precarve, name)
    if (tx, ty) not in entry or not os.path.exists(src): continue
    H0 = read_heights(src); n = H0.shape[0]; c = 500.0 / (n - 1)
    zz, xx = np.mgrid[0:n, 0:n]                 # row 0 = south edge, col 0 = west edge
    X = tx * 500 + xx * c; Z = ty * 500 + zz * c
    d, idx = tree.query(np.c_[X.ravel(), Z.ravel()], distance_upper_bound=reach)
    near = np.isfinite(d)
    H = H0.ravel().copy()
    if near.any():
        rail, kind = R[idx[near], 2], R[idx[near], 3]
        br, tn = (kind > 0.5) & (kind < 1.5), kind > 1.5          # 1 bridge (no fill), 2 tunnel (no cut)
        bed = rail - a.below; dd = d[near]; g = H[near]
        cut = np.where(tn, np.inf, bed + np.maximum(0, dd - a.cut_half) * a.cut_slope)
        fill = np.where(br, -np.inf, bed - np.maximum(0, dd - a.fill_half) * a.fill_slope)
        H[near] = np.maximum(np.minimum(g, cut), fill)
    H = H.reshape(n, n); delta = H - H0
    # Copy land cover from the pre-carve tile, marking moved ground as Dirt.
    sb = open(src, 'rb').read(); i, _ = chunks(sb)[b'RBIO']; bw, bh = struct.unpack('<II', sb[i+12:i+20])
    bio = np.frombuffer(sb[i+20:i+20+bw*bh], 'u1').reshape(bh, bw).copy()
    rows = np.minimum(((np.arange(bh) + .5) * (n - 1) / bh).round().astype(int), n - 1)
    cols = np.minimum(((np.arange(bw) + .5) * (n - 1) / bw).round().astype(int), n - 1)
    moved = np.abs(delta[np.ix_(rows, cols)]) > a.dirt_over
    bio[moved & (bio != 10)] = 22
    dst = os.path.join(terrain, name)
    if np.abs(delta).max() == 0 and not moved.any():
        shutil.copy2(src, dst)                 # restore untouched tiles (the line may have moved off them)
        continue
    write_heights(dst, H)
    db = bytearray(open(dst, 'rb').read()); j, _ = chunks(db)[b'RBIO']
    db[j+20:j+20+bw*bh] = bio.tobytes(); open(dst + '.tmp', 'wb').write(db); os.replace(dst + '.tmp', dst)
    e = entry[(tx, ty)]; e['min'], e['max'] = int(np.floor(H.min())), int(np.ceil(H.max()))
    cut_v += -delta[delta < 0].sum() * c * c; fill_v += delta[delta > 0].sum() * c * c; n_tiles += 1
json.dump(man, open(man_path, 'w'), separators=(',', ':'))
print(f'{n_tiles} tiles carved; cut {cut_v / 1e3:,.0f}k m3, fill {fill_v / 1e3:,.0f}k m3')
