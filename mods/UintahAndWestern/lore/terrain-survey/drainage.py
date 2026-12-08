"""Drainage area (flow accumulation) from the 30 m Copernicus DEM: how much ground drains
through each cell. A wash is where the line crosses real drainage, not any dip: a broad
shallow swale on a sloping plain got a low 54 m trestle at km 105.08 (author, 2026-12-07:
"a bit short to be a trestle"), next to a real wash at km 104.68.

D8 (each cell drains to its steepest lower neighbour), accumulated with a sparse triangular
solve in elevation order. Pits and flats drain nowhere; the DEM is smoothed slightly first
so small pits don't stop the flow.

    from drainage import Drainage; D = Drainage(x0, z0, x1, z1); D.area(x, z)  # km2
Areas are cached in drainage-cache.npz next to this file (keyed by the box).
"""
import os
import numpy as np
from scipy import sparse
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.sparse.linalg import spsolve_triangular
import dem
HERE = os.path.dirname(os.path.abspath(__file__))

class Drainage:
    def __init__(self, x0, z0, x1, z1):
        la_a, lo_a = dem.latlon(x0, z0); la_b, lo_b = dem.latlon(x1, z1)
        key = np.round([x0, z0, x1, z1], -2)
        cache = os.path.join(HERE, 'drainage-cache.npz')
        if os.path.exists(cache):
            c = np.load(cache)
            if np.array_equal(c['key'], key):
                self.A, self.geo = c['A'], tuple(c['geo']); return
        Z, geo = dem.load((float(la_a), float(la_b), float(lo_a), float(lo_b)))
        Z = gaussian_filter(Z.astype(np.float64), 1.0)
        h, w = Z.shape; top, left, px = geo
        dy = px * dem.M; dx = px * dem.M * np.cos(np.radians(top))
        idx = np.arange(h * w).reshape(h, w)
        best = np.zeros((h, w)); recv = idx.copy()
        P = np.pad(Z, 1, constant_values=np.inf); I = np.pad(idx, 1, constant_values=-1)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if di == dj == 0: continue
                dist = np.hypot(di * dy, dj * dx)
                nb = P[1 + di:1 + di + h, 1 + dj:1 + dj + w]
                s = (Z - nb) / dist
                better = s > best
                best = np.where(better, s, best); recv = np.where(better, I[1 + di:1 + di + h, 1 + dj:1 + dj + w], recv)
        src = idx.ravel(); dst = recv.ravel(); m = dst != src
        # a = 1 + sum of a over cells draining here: (I - D) a = 1, D[dst, src] = 1. Ordered by
        # descending elevation, every donor comes before its receiver: lower-triangular.
        order = np.argsort(-Z.ravel(), kind='stable'); rank = np.empty_like(order); rank[order] = np.arange(len(order))
        n = h * w
        Dm = sparse.csr_matrix((np.ones(m.sum()), (rank[dst[m]], rank[src[m]])), shape=(n, n))
        a = spsolve_triangular(sparse.identity(n, format='csr') - Dm, np.ones(n), lower=True)
        A = np.empty(n); A[order] = a
        self.A = (A * dx * dy / 1e6).reshape(h, w)           # km2
        # a channel is a line one cell wide: let a crossing within ~1 cell see it
        self.A = maximum_filter(self.A, 3)
        self.geo = geo
        np.savez_compressed(cache, A=self.A.astype(np.float32), geo=np.array(geo), key=key)

    def area(self, X, Z):
        top, left, px = self.geo
        la, lo = dem.latlon(np.asarray(X), np.asarray(Z))
        r = np.clip(np.round((top - la) / px).astype(int), 0, self.A.shape[0] - 1)
        c = np.clip(np.round((lo - left) / px).astype(int), 0, self.A.shape[1] - 1)
        return self.A[r, c]
