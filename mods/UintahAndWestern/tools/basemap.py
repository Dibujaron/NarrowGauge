"""Shared base map for plans: hillshade + contours + land cover of the map's terrain tiles.
mosaic(root, bbox=None) -> (height [z,x] array at 500/H m, biome array, x0, z0, cell sizes)."""
import glob, os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt

def mosaic(root, bbox=None):
    """bbox = (x0, x1, z0, z1) in map metres: load only the 500 m tiles that touch it (the full map has thousands)."""
    tiles = {}
    for f in glob.glob(os.path.join(root, 'Terrain', 'tile_*.riff')):
        tx, ty = map(int, os.path.basename(f)[5:-5].split('_'))
        if bbox and not (bbox[0] < 500 * (tx + 1) and 500 * tx < bbox[1] and bbox[2] < 500 * (ty + 1) and 500 * ty < bbox[3]):
            continue
        tiles[tx, ty] = rt.read_tile(f)
    txs = sorted({k[0] for k in tiles}); tys = sorted({k[1] for k in tiles})
    t0 = next(iter(tiles.values())); nh = t0['height'].shape[0]; nb = next((t['bio'].shape[0] for t in tiles.values() if 'bio' in t), 1)
    # height tiles share an edge sample; drop the last row/col of each
    s = nh - 1 if nh % 2 == 1 else nh
    H = np.zeros((len(tys) * s, len(txs) * s)); B = np.zeros((len(tys) * nb, len(txs) * nb), np.uint8)
    for (tx, ty), t in tiles.items():
        i, j = ty - tys[0], tx - txs[0]
        H[i*s:(i+1)*s, j*s:(j+1)*s] = t['height'][:s, :s]
        if 'bio' in t: B[i*nb:(i+1)*nb, j*nb:(j+1)*nb] = t['bio']   # tiles without a biome layer stay 0
    return H, B, 500 * txs[0], 500 * tys[0], 500 / s, 500 / nb
