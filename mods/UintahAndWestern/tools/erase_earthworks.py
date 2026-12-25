"""Erase a modern earthwork (a road fill, a canal bank) from the terrain inside a box, in the live tiles and the
pre-carve set alike, so a later carve doesn't bring it back (punchlist 107, 2026-12-17: "a sort of weird lump
structure in the ground" between Fort Duchesne and Roosevelt, a 4-6 m straight ridge from the survey lidar).

The lidar carries every 20th-century earthwork. smooth.py erases them from a whole fetched set, but it was only ever run
on the original Myton block; this does the same to one spot of the built tiles: grey closing then opening with a
--width square, the change softened and applied in full where under --keep m, fading out by --keep-max m, and only
inside the box (--edge m soft edge). Track is left alone: no change within --track-clear m of any track node or segment
chord (so the carved roadbed and its cuts stay), nor on Water land cover within --protect-water m.

usage: python tools/erase_earthworks.py --box X0 Z0 X1 Z1 [--width 60] [--keep 6] [--keep-max 9] [--png out.png]
       [--sets live,precarve] [--from-pristine] [--write]
"""
import argparse, json, os, sys
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from smooth import read_heights, write_heights, read_bio, name
import terrain_paths as tp

ap = argparse.ArgumentParser()
ap.add_argument('--box', type=float, nargs=4, required=True, metavar=('X0', 'Z0', 'X1', 'Z1'))
ap.add_argument('--width', type=float, default=60.0)
ap.add_argument('--keep', type=float, default=6.0)
ap.add_argument('--keep-max', type=float, default=9.0)
ap.add_argument('--track-clear', type=float, default=30.0)
ap.add_argument('--edge', type=float, default=30.0, help='soft edge outside the box (m)')
ap.add_argument('--protect-water', type=float, default=10.0)
ap.add_argument('--png', help='before/after hillshade of the live set')
ap.add_argument('--write', action='store_true')
ap.add_argument('--from-pristine', action='store_true', help='start from the fetched heights where a tile has them, so a rerun does not erase twice (not for tiles with a pit or seam)')
ap.add_argument('--sets', default='live,precarve', help='tile sets to work on: live, precarve (comma separated)')
a = ap.parse_args()
x0, z0, x1, z1 = a.box

G = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['graph']
P = []
for s in G['segments'].values():                                   # chords sampled every 2 m
    p, q = np.array(G['nodes'][s['a']]['position']), np.array(G['nodes'][s['b']]['position'])
    n = max(2, int(np.linalg.norm(q - p) / 2))
    P.extend(p[[0, 2]] + (q - p)[[0, 2]] * t for t in np.linspace(0, 1, n))
TRK = cKDTree(np.array(P))


def run(tdir, live):
    meta = json.load(open(os.path.join(tdir, 'Terrain.json')))
    size, res = meta['tileDimension'], meta['heightmapResolution']; n = res - 1; cell = size / n
    pad = 3 * a.width
    have = {(t['x'], t['y']) for t in meta['tiles']}
    txs = range(int(np.floor((x0 - pad) / size)), int(np.floor((x1 + pad) / size)) + 1)
    tys = range(int(np.floor((z0 - pad) / size)), int(np.floor((z1 + pad) / size)) + 1)
    keys = [(tx, ty) for tx in txs for ty in tys if (tx, ty) in have]
    M = np.full((len(tys) * n + 1, len(txs) * n + 1), np.nan)
    Wat = np.zeros(M.shape, bool)
    for tx, ty in keys:
        r, c = (ty - tys[0]) * n, (tx - txs[0]) * n
        M[r:r+res, c:c+res] = read_heights(os.path.join(tdir, name(tx, ty)))
        if a.from_pristine and os.path.exists(os.path.join(tp.PRISTINE, name(tx, ty))):
            M[r:r+res, c:c+res] = read_heights(os.path.join(tp.PRISTINE, name(tx, ty)))
        bio = read_bio(os.path.join(tdir, name(tx, ty)))
        Wat[r:r+n, c:c+n] |= np.kron(bio == 10, np.ones((n // bio.shape[0], n // bio.shape[1]), bool))
    hole = np.isnan(M); M0 = M.copy(); M[hole] = np.nanmedian(M)
    X = txs[0] * size + np.arange(M.shape[1]) * cell; Z = tys[0] * size + np.arange(M.shape[0]) * cell
    k = max(3, int(round(a.width / cell)) | 1)
    oc = ndimage.grey_opening(ndimage.grey_closing(M, size=(k, k)), size=(k, k))
    delta = ndimage.gaussian_filter(oc - M, sigma=k / 6)
    w = np.clip((a.keep_max - np.abs(delta)) / (a.keep_max - a.keep), 0, 1)
    XX, ZZ = np.meshgrid(X, Z)
    edge = a.edge                                                     # soft box edge
    dbox = np.maximum.reduce([x0 - XX, XX - x1, z0 - ZZ, ZZ - z1])
    w *= np.clip(1 - dbox / edge, 0, 1) * (dbox < edge)
    d, _ = TRK.query(np.c_[XX.ravel(), ZZ.ravel()]); d = d.reshape(XX.shape)
    w *= np.clip((d - a.track_clear) / 20.0, 0, 1)                    # nothing within track_clear, full 20 m further out
    if a.protect_water:
        w[ndimage.binary_dilation(Wat, iterations=max(1, int(a.protect_water / cell)))] = 0
    w = ndimage.gaussian_filter(w, sigma=2)
    out = M + w * delta
    out[hole] = np.nan
    ch = np.abs(out - M0)[~hole]
    print(f'{tdir}: {len(keys)} tiles, max |dh| {np.nanmax(ch):.1f} m, {np.mean(ch > 0.5) * 100:.2f}% of samples moved > 0.5 m, '
          f'volume moved {np.nansum(np.abs(out - M0)) * cell * cell / 1000:.0f}k m3')
    if live and a.png:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        from matplotlib.colors import LightSource
        ls = LightSource(azdeg=315, altdeg=35)
        sel = np.ix_((Z > z0 - 200) & (Z < z1 + 200), (X > x0 - 200) & (X < x1 + 200))
        fig, ax = plt.subplots(1, 3, figsize=(18, 7))
        ext = [X[sel[1]].min(), X[sel[1]].max(), Z[sel[0]].min(), Z[sel[0]].max()]
        for i, (H, t) in enumerate(((M0, 'before'), (out, 'after'))):
            ax[i].imshow(ls.hillshade(np.nan_to_num(H[sel], nan=np.nanmedian(M)), vert_exag=4, dx=cell, dy=cell), cmap='gray', origin='lower', extent=ext)
            ax[i].set_title(t)
        im = ax[2].imshow((out - M0)[sel], cmap='RdBu', vmin=-6, vmax=6, origin='lower', extent=ext); ax[2].set_title('change (m)')
        fig.colorbar(im, ax=ax[2]); tr = np.array(P); m_ = (tr[:, 0] > ext[0]) & (tr[:, 0] < ext[1]) & (tr[:, 1] > ext[2]) & (tr[:, 1] < ext[3])
        for x_ in ax: x_.plot(tr[m_, 0], tr[m_, 1], ',', color='orange')
        fig.savefig(a.png, dpi=90, bbox_inches='tight'); print('wrote', a.png)
    if not a.write: return
    tiles = {(t['x'], t['y']): t for t in meta['tiles']}
    for tx, ty in keys:
        r, c = (ty - tys[0]) * n, (tx - txs[0]) * n
        blk = out[r:r+res, c:c+res]
        if np.allclose(np.nan_to_num(blk), np.nan_to_num(M0[r:r+res, c:c+res]), atol=0.01): continue
        lo, hi = write_heights(os.path.join(tdir, name(tx, ty)), blk)
        tiles[(tx, ty)]['min'], tiles[(tx, ty)]['max'] = lo, hi
    tmp = os.path.join(tdir, 'Terrain.json.tmp')
    json.dump(meta, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, os.path.join(tdir, 'Terrain.json'))


for i, set_ in enumerate(a.sets.split(',')):
    d_ = {'live': tp.LIVE, 'precarve': tp.PRECARVE}[set_]
    if os.path.isdir(d_): run(d_, i == 0)                             # the picture is of the first set
    else: print('no', set_, 'set at', d_)
