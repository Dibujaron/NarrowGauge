"""Copernicus GLO-30 loader without rasterio (tifffile), in local metres about Myton.
load(bbox) -> z (north-up rows), (lat_top, lon_left, deg_per_px). xy(lat, lon) -> (x east, z north) m."""
import math, os, urllib.request
import numpy as np, tifffile
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'dem30')
URL = 'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif'
LAT0, LON0 = 40.1944, -110.0618          # the in-game map origin (Myton)
M = 111111.0

def _tile(lat, lon):
    n = f'Copernicus_DSM_COG_10_N{lat:02d}_00_W{abs(lon):03d}_00_DEM'
    p = os.path.join(CACHE, n + '.tif')
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True); urllib.request.urlretrieve(URL.format(n=n), p)
    return p

def load(bbox):
    lat0, lat1, lon0, lon1 = bbox; px = 1 / 3600
    rows = [np.hstack([tifffile.imread(_tile(la, lo)) for lo in range(math.floor(lon0), math.floor(lon1 - 1e-9) + 1)])
            for la in range(math.floor(lat1 - 1e-9), math.floor(lat0) - 1, -1)]
    big = np.vstack(rows); north = math.floor(lat1 - 1e-9) + 1; west = math.floor(lon0)
    r0, r1 = round((north - lat1) / px), round((north - lat0) / px); c0, c1 = round((lon0 - west) / px), round((lon1 - west) / px)
    # Tiles are PixelIsPoint: pixel centres sit on whole multiples of px. Return the
    # snapped corner, not the requested one (was off by up to half a pixel, ~15 m,
    # which on steep sidehill moved the ground under a line by 10-15 m; fixed 2026-12-07).
    return big[r0:r1, c0:c1].astype(np.float32), (north - r0 * px, west + c0 * px, px)

def xy(lat, lon):
    return (np.asarray(lon) - LON0) * M * math.cos(math.radians(LAT0)), (np.asarray(lat) - LAT0) * M

def latlon(x, z):
    return LAT0 + np.asarray(z) / M, LON0 + np.asarray(x) / (M * math.cos(math.radians(LAT0)))
