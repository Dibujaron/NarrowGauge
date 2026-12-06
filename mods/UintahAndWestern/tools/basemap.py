"""Shared base map for plans: hillshade + contours + land cover of the map's terrain tiles.
mosaic(root) -> (height [z,x] array at 500/H m, biome array, x0, z0, cell sizes)."""
import glob, os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

def mosaic(root):
    tiles = {}
    for f in glob.glob(os.path.join(root, 'Terrain', 'tile_*.riff')):
        tx, ty = map(int, os.path.basename(f)[5:-5].split('_'))
        tiles[tx, ty] = rt.read_tile(f)
    txs = sorted({k[0] for k in tiles}); tys = sorted({k[1] for k in tiles})
    t0 = next(iter(tiles.values())); nh = t0['height'].shape[0]; nb = t0['bio'].shape[0]
    # height tiles share an edge sample; drop the last row/col of each
    s = nh - 1 if nh % 2 == 1 else nh
    H = np.zeros((len(tys) * s, len(txs) * s)); B = np.zeros((len(tys) * nb, len(txs) * nb), np.uint8)
    for (tx, ty), t in tiles.items():
        i, j = ty - tys[0], tx - txs[0]
        H[i*s:(i+1)*s, j*s:(j+1)*s] = t['height'][:s, :s]
        B[i*nb:(i+1)*nb, j*nb:(j+1)*nb] = t['bio']
    return H, B, 500 * txs[0], 500 * tys[0], 500 / s, 500 / nb
