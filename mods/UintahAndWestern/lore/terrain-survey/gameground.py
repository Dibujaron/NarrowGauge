"""Ground from the game's own terrain tiles (~1 m, Mapterhorn lidar), the pristine fetch
(before smooth.py, roadbed.py and seam.py touched it). Located lines must fit this ground,
not the 30 m Copernicus DEM: on the Gate Canyon sidehill the two differ by up to 30 m
(sharp draws and spurs the DEM blurs), which turned a DEM-perfect trace into 33 m cuts
(2026-12-07).

    from gameground import Ground; G = Ground(x0, z0, x1, z1, res=5); G(x, z)

Mosaics the tiles over the box at `res` m (block mean), falling back to the DEM where a
tile is missing. Coordinates are game world metres (x east, z north), same as dem.xy.
"""
import json, os, sys
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
import rrterrain, dem

import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRISTINE = _tp.PRISTINE
PRECARVE = _tp.PRECARVE   # smoothed, not carved; has the tiles the pristine fetch lacks
META = os.path.join(HERE, '..', '..', 'Terrain', 'Terrain.json')

class Ground:
    def __init__(self, x0, z0, x1, z1, res=5.0, smooth=0.0):
        meta = json.load(open(META)); S = meta['tileDimension']; n = meta['heightmapResolution']
        tx0, tx1 = int(np.floor(x0 / S)), int(np.floor(x1 / S)); tz0, tz1 = int(np.floor(z0 / S)), int(np.floor(z1 / S))
        k = int(round(S / res)); self.res = S / k
        H = np.full(((tz1 - tz0 + 1) * k, (tx1 - tx0 + 1) * k), np.nan, np.float32)
        have = 0
        for tz in range(tz0, tz1 + 1):
            for tx in range(tx0, tx1 + 1):
                nm = 'tile_%s_%s.riff' % (rrterrain.fmt(tx), rrterrain.fmt(tz))
                p = os.path.join(PRISTINE, nm)
                if not os.path.exists(p): p = os.path.join(PRECARVE, nm)     # the Myton block predates the corridor fetch
                if not os.path.exists(p): continue
                h = rrterrain.read_tile(p)['height'][:n - 1, :n - 1]          # drop the shared edge row/col
                m = (n - 1) // k
                b = h[:m * k, :m * k].reshape(k, m, k, m).mean(axis=(1, 3))
                H[(tz - tz0) * k:(tz - tz0 + 1) * k, (tx - tx0) * k:(tx - tx0 + 1) * k] = b; have += 1
        self.x0, self.z0 = tx0 * S + self.res / 2, tz0 * S + self.res / 2       # centre of cell [0, 0]
        miss = np.isnan(H)
        if miss.any():                                                         # fill from the DEM
            zz, xx = np.nonzero(miss)
            la_a, lo_a = dem.latlon(x0 - 2000, z0 - 2000); la_b, lo_b = dem.latlon(x1 + 2000, z1 + 2000)
            Zd, (top, left, px) = dem.load((float(la_a), float(la_b), float(lo_a), float(lo_b)))
            la, lo = dem.latlon(self.x0 + xx * self.res, self.z0 + zz * self.res)
            H[zz, xx] = map_coordinates(Zd, [(top - la) / px, (lo - left) / px], order=1, mode='nearest')
        if smooth: H = gaussian_filter(H, smooth / self.res)
        self.H = H; self.coverage = 1 - miss.mean(); self.M = ~miss
        print(f'game ground: {have} tiles, {self.coverage*100:.0f}% of box from tiles, grid {H.shape[1]}x{H.shape[0]} at {self.res:.1f} m', flush=True)

    def covered(self, X, Z):
        """True where a game tile exists (the line must stay on them: no ground elsewhere)."""
        r = np.round((np.asarray(Z) - self.z0) / self.res).astype(int); c = np.round((np.asarray(X) - self.x0) / self.res).astype(int)
        ok = (r >= 0) & (r < self.M.shape[0]) & (c >= 0) & (c < self.M.shape[1])
        out = np.zeros(np.shape(r), bool); out[ok] = self.M[r[ok], c[ok]]; return out

    def __call__(self, X, Z):
        return map_coordinates(self.H, [(np.asarray(Z) - self.z0) / self.res, (np.asarray(X) - self.x0) / self.res], order=1, mode='nearest')
