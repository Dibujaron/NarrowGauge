"""Grade- and curvature-limited alignment finder on Copernicus GLO-30.

State = (cell, heading in 16 directions). A step moves one 16-direction move
(orthogonal, diagonal or knight). Heading may change by at most 2 notches
(45 deg) per step. A step is forbidden if its grade on the smoothed DEM exceeds
gmax. Cost = length * (1 + SIDE * terrain slope) + turn penalties.
Smoothing the DEM stands in for modest cut and fill; tunnels and big bridges
are not modelled.
"""
import math, os, sys, json, heapq
import numpy as np
import rasterio
from numba import njit
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "dem30")
os.makedirs(CACHE, exist_ok=True)
URL = "https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif"

def tile(lat, lon):
    n = f"Copernicus_DSM_COG_10_N{lat:02d}_00_W{abs(lon):03d}_00_DEM"
    p = os.path.join(CACHE, n + ".tif")
    if not os.path.exists(p):
        import urllib.request
        print("  downloading", n, flush=True); urllib.request.urlretrieve(URL.format(n=n), p)
    return p

def load(bbox, block):
    lat0, lat1, lon0, lon1 = bbox
    rows = []
    for lat in range(math.floor(lat1 - 1e-9), math.floor(lat0) - 1, -1):
        rows.append(np.hstack([rasterio.open(tile(lat, lon)).read(1).astype(np.float32)
                               for lon in range(math.floor(lon0), math.floor(lon1 - 1e-9) + 1)]))
    big = np.vstack(rows); px = 1 / 3600
    north = math.floor(lat1 - 1e-9) + 1; west = math.floor(lon0)
    r0 = int(round((north - lat1) / px)); r1 = int(round((north - lat0) / px))
    c0 = int(round((lon0 - west) / px)); c1 = int(round((lon1 - west) / px))
    z = big[r0:r1, c0:c1]
    H, W = (z.shape[0] // block) * block, (z.shape[1] // block) * block
    z = np.median(z[:H, :W].reshape(H // block, block, W // block, block).transpose(0, 2, 1, 3)
                  .reshape(H // block, W // block, block * block), axis=2).astype(np.float32)
    return z, (lat1, lon0, px * block)

# 16 directions, starting east, counter-clockwise (row axis points south)
MOVES = np.array([(0, 1), (-1, 2), (-1, 1), (-2, 1), (-1, 0), (-2, -1), (-1, -1), (-1, -2),
                  (0, -1), (1, -2), (1, -1), (2, -1), (1, 0), (2, 1), (1, 1), (1, 2)], dtype=np.int64)

@njit(cache=True)
def search(zs, slope, dy, dx, sr, sc, tr, tc, gmax, side, turn1, turn2, xcost):
    H, W = zs.shape
    N = H * W * 16
    dist = np.full(N, np.inf); pred = np.full(N, -1, dtype=np.int64)
    heap = [(0.0, np.int64(0))]; heap.pop()
    for h in range(16):
        s = (sr * W + sc) * 16 + h; dist[s] = 0.0; heap.append((0.0, np.int64(s)))
    heapq.heapify(heap)
    best = -1
    while heap:
        d, s = heapq.heappop(heap)
        if d > dist[s]: continue
        cell = s // 16; h = s % 16; r = cell // W; c = cell % W
        if r == tr and c == tc: best = s; break
        for dh in range(-2, 3):
            h2 = (h + dh) % 16
            mr = MOVES[h2, 0]; mc = MOVES[h2, 1]
            r2 = r + mr; c2 = c + mc
            if r2 < 1 or r2 >= H - 1 or c2 < 1 or c2 >= W - 1: continue
            L = math.sqrt((mr * dy) ** 2 + (mc * dx) ** 2)
            # grade, checked at endpoints and at the midpoint for long (knight) moves
            dz = abs(zs[r2, c2] - zs[r, c])
            if abs(mr) + abs(mc) == 3:
                rm = r + int(round(mr / 2.0)); cm = c + int(round(mc / 2.0))
                dz = max(dz, 2.0 * abs(zs[rm, cm] - zs[r, c]), 2.0 * abs(zs[r2, c2] - zs[rm, cm]))
            excess = dz - gmax * L
            if excess > 0.0 and dz / L > 4.0 * gmax: continue  # cliffs: not even with heavy work
            w = L * (1.0 + side * slope[r2, c2])
            if excess > 0.0: w += xcost * excess
            if dh == 1 or dh == -1: w += turn1
            elif dh != 0: w += turn2
            s2 = (r2 * W + c2) * 16 + h2
            nd = d + w
            if nd < dist[s2]:
                dist[s2] = nd; pred[s2] = s; heapq.heappush(heap, (nd, s2))
    return best, pred, dist

def route(z, geo, a, b, gmax, smooth=2.0, side=3.0, turn1=15.0, turn2=60.0, xcost=400.0):
    top, left, px = geo
    lat_mid = top - px * z.shape[0] / 2
    dy = px * 111_320.0; dx = px * 111_320.0 * math.cos(math.radians(lat_mid))
    zs = gaussian_filter(z, smooth).astype(np.float64)
    gy, gx = np.gradient(zs, dy, dx); slope = np.hypot(gx, gy)
    best, pred, dist = search(zs, slope, dy, dx, a[0], a[1], b[0], b[1], gmax, side, turn1, turn2, xcost)
    if best < 0: return None
    W = z.shape[1]; path = [best]
    while pred[path[-1]] >= 0: path.append(pred[path[-1]])
    path = path[::-1]
    rr = np.array([(p // 16) // W for p in path]); cc = np.array([(p // 16) % W for p in path])
    seg = np.hypot(np.diff(rr) * dy, np.diff(cc) * dx)
    km = np.concatenate([[0], np.cumsum(seg)]) / 1000
    ez = zs[rr, cc]
    excess = np.concatenate([[0], np.clip(np.abs(np.diff(ez)) - gmax * seg, 0, None)])
    return rr, cc, km, ez, excess
