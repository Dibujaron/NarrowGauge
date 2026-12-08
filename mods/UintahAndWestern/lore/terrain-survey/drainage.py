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

def priority_flood(Z, eps=1e-3):
    """Fill pits so every cell drains off the edge (Barnes et al. 2014, priority-flood + epsilon):
    flats get a tiny gradient toward their spill point. Without it the big rivers' flat, pitted
    bottoms stopped the flow and the Duchesne at Myton showed ~0 km2 (2026-12-08)."""
    import heapq
    from collections import deque
    h, w = Z.shape; W = w + 2
    out = np.pad(Z.astype(np.float64), 1, constant_values=-1e9).ravel().tolist()
    closed = bytearray(np.pad(np.zeros((h, w), np.uint8), 1, constant_values=1).ravel().tobytes())
    nb = (-W - 1, -W, -W + 1, -1, 1, W - 1, W, W + 1)
    heap = []
    for r in range(1, h + 1):
        for c in ((1, w) if 1 < r < h else range(1, w + 1)):
            i = r * W + c; closed[i] = 1; heap.append((out[i], i))
    heapq.heapify(heap); pit = deque(); push = heapq.heappush; pop = heapq.heappop
    while heap or pit:
        if pit: i = pit.popleft(); zc = out[i]
        else: zc, i = pop(heap)
        for o in nb:
            n = i + o
            if closed[n]: continue
            closed[n] = 1
            if out[n] <= zc + eps: out[n] = zc + eps; pit.append(n)
            else: push(heap, (out[n], n))
    return np.array(out).reshape(h + 2, W)[1:-1, 1:-1]

class Drainage:
    def __init__(self, x0, z0, x1, z1, fill=False, down=1):
        """fill: priority-flood the pits first (needed for big rivers); down: work on a grid this
        many times coarser (fill is pure Python: 2 makes the basin ~1 min)."""
        la_a, lo_a = dem.latlon(x0, z0); la_b, lo_b = dem.latlon(x1, z1)
        key = np.round([x0, z0, x1, z1], -2)
        main_box = np.array_equal(key, np.round([-80000, -90000, 30000, 15000], -2)) and not fill
        cache = os.path.join(HERE, 'drainage-cache.npz' if main_box else
                             'drainage-cache-%d_%d_%d_%d%s.npz' % (*key, '-fill%d' % down if fill else ''))
        if os.path.exists(cache):
            c = np.load(cache)
            if np.array_equal(c['key'], key):
                self.A, self.geo = c['A'], tuple(c['geo']); return
        Z, geo = dem.load((float(la_a), float(la_b), float(lo_a), float(lo_b)))
        Z = gaussian_filter(Z.astype(np.float64), 1.0)
        top, left, px = geo
        if down > 1:
            hh, ww = Z.shape[0] // down * down, Z.shape[1] // down * down
            Z = Z[:hh, :ww].reshape(hh // down, down, ww // down, down).mean(axis=(1, 3))
            top, left, px = top - px * (down - 1) / 2, left + px * (down - 1) / 2, px * down; geo = (top, left, px)
        if fill: Z = priority_flood(Z)
        h, w = Z.shape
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
