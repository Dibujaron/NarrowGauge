"""Fetch terrain tiles without the map editor: the editor's own fetch, reproduced in Python.

Reverse-engineered from Map.Runtime.dll (2026-12-10): TerrainFetchService.FetchTiles ->
MapStore.RebuildTile (Mapterhorn elevation, ElevationLoader.FetchHeights) -> TileData.SaveRiff,
then LandcoverService.ApplyToTile (ESA WorldCover 2021, z14, LandcoverMaskBuilder with the default
profile and dither). Output is what the "Fetch" button writes: tile_XXX_YYY.riff in Terrain/ plus
a manifest entry in Terrain/Terrain.json. Then run tools/build_terrain.py as after any fetch.

- Elevation: https://tiles.mapterhorn.com/{z}/{x}/{y}.webp (512 px, terrarium-style
  r*256 + g + b/256 - 32768). Zoom from Utilities.CalculateZoom (z15 for 500 m tiles), bilinear
  sampling at 513 x 513, row 0 = south. Overzoom up to 4 levels where a tile is missing.
- Land cover: WorldCover WMTS z14 PNG tiles, nearest sample per 256 x 256 mask pixel after the
  game's Perlin dither (9 m / 45 m + 3 m / 13 m). The dither uses a classic Perlin noise, not
  Unity's own Mathf.PerlinNoise, so class edges differ by a few metres from an editor fetch;
  build_terrain.py's desertify/green passes repaint the cover anyway.
- Caches are the editor's own (%TEMP%/Giraffe Lab LLC/Railroader/Map.GIS.*), same file names,
  so downloads are shared both ways.

Do not run it while the map editor has the U&W map open: the editor rewrites Terrain.json on save.

usage: python tools/fetch_tiles.py [--list corridor.json] [--tiles="x,y;x,y"] [--workers 4] [--dry]
       python tools/fetch_tiles.py --missing [--dry]   (every manifest tile not in the pristine set yet, straight into
           that set: a clean clone, or a PC set up from the release, whose Terrain/ holds carved tiles)
       python tools/fetch_tiles.py --check tile_x_y.riff   (re-fetch one tile to a temp file and compare)
"""
import argparse, io, json, math, os, struct, sys, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE); from rrterrain import fmt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
LIVE = tp.LIVE
CACHE = os.path.join(os.environ.get('TEMP', os.path.expanduser('~/AppData/Local/Temp')), 'Giraffe Lab LLC', 'Railroader')
ELEV_CACHE = os.path.join(CACHE, 'Map.GIS.MapterhornLoader_Cache')
LC_CACHE = os.path.join(CACHE, 'Map.GIS.WorldCover')
UA = 'UintahAndWestern-map-tools/1.0 (terrain fetch for a Railroader map mod)'
f32 = np.float32

# ---- web ---------------------------------------------------------------------------------------
# Requests are paced per server. The land cover server limits each address: about 70 quick requests brought 429 "Too
# Many Requests" for minutes, and every tile after it failed (2026-12-25). So it gets one request every 2 s (the whole
# map needs ~600 of its tiles), and a 429 makes every thread wait before the next request to that server.
PACE = {'wmts.terrascope.be': 2.0}
_hosts = {}; _hosts_lock = threading.Lock()
def http_get(url, tries=4):
    host = url.split('/')[2]
    with _hosts_lock: h = _hosts.setdefault(host, {'lock': threading.Lock(), 'next': 0.0})
    k = limited = 0
    while True:
        with h['lock']:                               # politeness: the game waits 250 ms per request
            w = h['next'] - time.time()
            if w > 0: time.sleep(w)
            h['next'] = time.time() + PACE.get(host, 0.25 / max(1, ARGS.workers))
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (204, 404, 410): return None  # definitively missing (TileNotFoundException)
            if e.code == 429 and limited < 8:
                limited += 1; ra = e.headers.get('Retry-After') or ''
                wait = int(ra) if ra.isdigit() else min(60 * limited, 300)
                print(f'  {host} asks for fewer requests: waiting {wait} s', flush=True)
                h['next'] = max(h['next'], time.time() + wait); continue
            if k >= tries - 1: raise
        except Exception:
            if k >= tries - 1: raise
        k += 1; time.sleep(2 * k)

# ---- tile maths (Map.Runtime.Utilities, LatLng) ------------------------------------------------
def latlong_to_tile(lon, lat, zoom):
    s = math.sin(lat * math.pi / 180.0)
    x = (lon + 180.0) / 360.0
    y = 0.5 - math.log((1.0 + s) / (1.0 - s)) / (math.pi * 4.0)
    n = 256 << zoom
    tx = min(max(x * n + 0.5, 0.0), n - 1); ty = min(max(y * n + 0.5, 0.0), n - 1)
    return tx / 256.0, ty / 256.0

def calc_zoom(rlon, rlat, res, tile_px, maxz):
    num = f32(res) / f32(max(rlon, rlat))
    for i in range(5, maxz):
        if f32(tile_px * (1 << i)) / f32(360) > num: return i
    return maxz

def tile_latlng(origin, t, dim=500):
    lat0, lon0 = f32(origin[0]), f32(origin[1])
    def add(mlat, mlon):
        c = f32(math.cos(f32(math.pi / 180) * lat0))
        return f32(lat0 + f32(mlat) / f32(111111)), f32(lon0 + f32(mlon) / f32(f32(111111) * c))
    return add(dim * t[1], dim * t[0]), add(dim * (t[1] + 1), dim * (t[0] + 1))

# ---- elevation ---------------------------------------------------------------------------------
_dec = {}; _dec_lock = threading.Lock()
def elev_tile(x, y, z):
    """512 x 512 heights, row 0 = north, or None if the tile doesn't exist."""
    key = (x, y, z)
    with _dec_lock:
        if key in _dec: return _dec[key]
    png = os.path.join(ELEV_CACHE, f'MapterhornLoader_Cache-{x}-{y}-{z}.png')
    miss = png[:-4] + '.missing'
    if os.path.exists(miss): return None
    if os.path.exists(png): im = Image.open(png)
    else:
        b = http_get(f'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp')
        if b is None: open(miss, 'wb').close(); return None
        im = Image.open(io.BytesIO(b)); tmp = f'{png}.{threading.get_ident()}.tmp'
        im.convert('RGBA').save(tmp, format='PNG'); os.replace(tmp, png)   # whole files only: another thread may be reading it
    a = np.asarray(im.convert('RGB'), np.float32)
    h = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    with _dec_lock:
        if len(_dec) > 64: _dec.pop(next(iter(_dec)))
        _dec[key] = h
    return h

def elev_source(x, y, z):
    for lv in range(5):
        if z - lv < 0: break
        h = elev_tile(x >> lv, y >> lv, z - lv)
        if h is None: continue
        if lv == 0: return h
        n = 1 << lv; s = 512 / n; ox, oy = (x % n) * s, (y % n) * s      # BlitTileRegion
        i = oy + (np.arange(512) + 0.5) / n - 0.5; j = ox + (np.arange(512) + 0.5) / n - 0.5
        i0 = np.clip(np.floor(i).astype(int), 0, 511); i1 = np.clip(i0 + 1, 0, 511); ti = np.clip(i - i0, 0, 1)[:, None]
        j0 = np.clip(np.floor(j).astype(int), 0, 511); j1 = np.clip(j0 + 1, 0, 511); tj = np.clip(j - j0, 0, 1)[None, :]
        a = h[i0][:, j0] * (1 - tj) + h[i0][:, j1] * tj; b = h[i1][:, j0] * (1 - tj) + h[i1][:, j1] * tj
        print(f'  overzoom z{z} {x},{y} from z{z - lv}', flush=True)
        return (a * (1 - ti) + b * ti).astype(np.float32)
    raise RuntimeError(f'no elevation tile for z{z}/{x}/{y} nor 4 ancestors')

def fetch_heights(mn, mx, res=513):
    rlon, rlat = f32(mx[1] - mn[1]), f32(mx[0] - mn[0])
    z = calc_zoom(rlon, rlat, res, 512, 15)
    X0, Y0 = latlong_to_tile(float(mn[1]), float(mx[0]), z)
    X1, Y1 = latlong_to_tile(float(mx[1]), float(mn[0]), z)
    ix0, iy0, ix1, iy1 = int(X0), int(Y0), int(X1), int(Y1)
    H = np.zeros(((iy1 - iy0 + 1) * 512, (ix1 - ix0 + 1) * 512), np.float32)
    for tx in range(ix0, ix1 + 1):
        for ty in range(iy0, iy1 + 1):
            H[(ty - iy0) * 512:(ty - iy0 + 1) * 512, (tx - ix0) * 512:(tx - ix0 + 1) * 512] = elev_source(tx, ty, z)
    n3, n4 = f32(X0 - ix0) * 512, f32(Y0 - iy0) * 512
    n5, n6 = f32(X1 - X0) * 512, f32(Y1 - Y0) * 512
    k = np.arange(res, dtype=np.float32)
    xs = (n3 + n5 * k / f32(res - 1)).astype(np.float32); ys = (n4 + n6 * k / f32(res - 1)).astype(np.float32)
    mxc, myc = H.shape[1] - 1, H.shape[0] - 1
    x0 = np.clip(np.floor(xs).astype(int), 0, mxc); x1 = np.clip(x0 + 1, 0, mxc)
    y0 = np.clip(np.floor(ys).astype(int), 0, myc); y1 = np.clip(y0 + 1, 0, myc)
    tx = np.where(x1 != x0, (xs - x0) / np.maximum(x1 - x0, 1), 0)[None, :]
    ty = np.where(y1 != y0, (ys - y0) / np.maximum(y1 - y0, 1), 0)[:, None]
    tx = np.clip(tx, 0, 1); ty = np.clip(ty, 0, 1)
    a = H[y0][:, x0] + (H[y0][:, x1] - H[y0][:, x0]) * tx
    b = H[y1][:, x0] + (H[y1][:, x1] - H[y1][:, x0]) * tx
    S = (a + (b - a) * ty).astype(np.float32)          # S[j, i]: j from north
    return S[::-1].copy()                              # row 0 = south (heights[(res-1-j)*res + i])

# ---- land cover --------------------------------------------------------------------------------
RGB2CLASS = {25600: 10, 16759586: 20, 16777036: 30, 15767295: 40, 16384000: 50, 11842740: 60,
             15790320: 70, 25800: 80, 38560: 90, 53109: 95, 16443040: 100}
CLASS2BIOME = np.zeros(256, np.uint8)
for c, b in {0: 0, 10: 50, 20: 40, 30: 30, 40: 70, 50: 80, 60: 20, 70: 90, 80: 10, 90: 60, 95: 50, 100: 30}.items():
    CLASS2BIOME[c] = b
_lc = {}; _lc_lock = threading.Lock(); _lc_get = threading.Lock()
def lc_tile(x, y, z=14):
    key = (x, y)
    with _lc_lock:
        if key in _lc: return _lc[key]
    p = os.path.join(LC_CACHE, f'{z}-{x}-{y}.png')
    with _lc_get:                                      # one thread at a time, so neighbours don't fetch the same tile twice
        if os.path.exists(p): b = open(p, 'rb').read()
        else:
            b = http_get('https://wmts.terrascope.be/wmts?service=WMTS&request=GetTile&version=1.0.0&layer=esa-worldcover-map-10m-2021-v2_map'
                         f'&style=default&tilematrixset=EPSG:3857&TileMatrix={z}&TileCol={x}&TileRow={y}&format=image/png&time=2021-01-01')
            if b is None: raise RuntimeError(f'land cover tile {z}/{x}/{y} missing')
            tmp = f'{p}.{threading.get_ident()}.tmp'; open(tmp, 'wb').write(b); os.replace(tmp, p)
    a = np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'))
    rgb = (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]
    cls = np.zeros((256, 256), np.uint8)
    for k, v in RGB2CLASS.items(): cls[rgb == k] = v
    bad = (a[..., 3] >= 128) & ~np.isin(rgb, list(RGB2CLASS))
    if bad.any(): raise RuntimeError(f'land cover tile {x},{y}: {bad.sum()} pixels off the WorldCover colormap')
    cls[a[..., 3] < 128] = 0
    with _lc_lock:
        if len(_lc) > 256: _lc.pop(next(iter(_lc)))
        _lc[key] = cls
    return cls

def _perm():
    p = [151,160,137,91,90,15,131,13,201,95,96,53,194,233,7,225,140,36,103,30,69,142,8,99,37,240,21,10,23,190,6,148,247,120,234,75,0,26,197,62,94,252,219,203,117,35,11,32,57,177,33,88,237,149,56,87,174,20,125,136,171,168,68,175,74,165,71,134,139,48,27,166,77,146,158,231,83,111,229,122,60,211,133,230,220,105,92,41,55,46,245,40,244,102,143,54,65,25,63,161,1,216,80,73,209,76,132,187,208,89,18,169,200,196,135,130,116,188,159,86,164,100,109,198,173,186,3,64,52,217,226,250,124,123,5,202,38,147,118,126,255,82,85,212,207,206,59,227,47,16,58,17,182,189,28,42,223,183,170,213,119,248,152,2,44,154,163,70,221,153,101,155,167,43,172,9,129,22,39,253,19,98,108,110,79,113,224,232,178,185,112,104,218,246,97,228,251,34,242,193,238,210,144,12,191,179,162,241,81,51,145,235,249,14,239,107,49,192,214,31,181,199,106,157,184,84,204,176,115,121,50,45,127,4,150,254,138,236,205,93,222,114,67,29,24,72,243,141,128,195,78,66,215,61,156,180]
    return np.array(p + p, np.int64)
PERM = _perm()
def perlin01(x, z):
    """Classic improved Perlin noise in 2D, mapped to about 0..1 (Mathf.PerlinNoise stands in)."""
    xi = np.floor(x).astype(np.int64); zi = np.floor(z).astype(np.int64)
    xf, zf = x - xi, z - zi; xi &= 255; zi &= 255
    fade = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    u, v = fade(xf), fade(zf)
    def grad(h, x, y):
        h = h & 3
        return np.where(h & 1, -x, x) + np.where(h & 2, -y, y)
    aa = PERM[PERM[xi] + zi]; ab = PERM[PERM[xi] + zi + 1]; ba = PERM[PERM[xi + 1] + zi]; bb = PERM[PERM[xi + 1] + zi + 1]
    l1 = grad(aa, xf, zf) + u * (grad(ba, xf - 1, zf) - grad(aa, xf, zf))
    l2 = grad(ab, xf, zf - 1) + u * (grad(bb, xf - 1, zf - 1) - grad(ab, xf, zf - 1))
    return np.clip((l1 + v * (l2 - l1)) * 0.5 + 0.5, 0, 1)

def landcover(t, mn, mx, dim=500, res=256):
    Z = 14; margin = 12.0
    X0, Y0 = latlong_to_tile(float(mn[1]), float(mx[0]), Z); X1, Y1 = latlong_to_tile(float(mx[1]), float(mn[0]), Z)
    lat = (float(mn[0]) + float(mx[0])) * 0.5
    m = margin / (156543.03392 * math.cos(lat * math.pi / 180) / 16384.0) / 256.0
    x0, y0, x1, y1 = (int(math.floor(v)) for v in (X0 - m, Y0 - m, X1 + m, Y1 + m))
    G = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.uint8)
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            G[(ty - y0) * 256:(ty - y0 + 1) * 256, (tx - x0) * 256:(tx - x0 + 1) * 256] = lc_tile(tx, ty, Z)
    PW, PN, PE, PS = X0 * 256, Y0 * 256, X1 * 256, Y1 * 256
    dx, dy = PE - PW, PS - PN
    f = (np.arange(res, dtype=np.float32) + 0.5) / res
    fz, fx = np.meshgrid(f, f, indexing='ij')            # [i (north), j (east)]
    wx = t[0] * dim + fx * dim; wz = t[1] * dim + fz * dim
    def sgn(a, b): return perlin01(a, b) * 2 - 1
    cx, cz, fx2, fz2 = wx / 45, wz / 45, wx / 13, wz / 13
    east = 9 * sgn(cx + 17.13, cz + 91.77) + 3 * sgn(fx2 + 207.91, fz2 + 33.07)
    north = 9 * sgn(cx + 143.51, cz + 61.29) + 3 * sgn(fx2 + 79.43, fz2 + 181.63)
    gx = PW + fx * dx + east * dx / dim; gy = PN + (1 - fz) * dy - north * dy / dim
    ix = np.clip(np.floor(gx).astype(int) - x0 * 256, 0, G.shape[1] - 1)
    iy = np.clip(np.floor(gy).astype(int) - y0 * 256, 0, G.shape[0] - 1)
    return CLASS2BIOME[G[iy, ix]]                       # row 0 = south

# ---- RIFF --------------------------------------------------------------------------------------
def riff(H, bio):
    lo, hi = int(math.floor(float(H.min()))), int(math.ceil(float(H.max())))
    if hi == lo: hi = lo + 1
    q = np.clip((H - f32(lo)) / f32(hi - lo) * f32(65535) + f32(0.5), 0, 65535).astype(np.uint16)
    out = [b'RHGI', struct.pack('<I', 12), struct.pack('<Iii', 1, lo, hi)]
    d = H.shape[0]
    out += [b'RHGT', struct.pack('<I', 12 + q.nbytes), b'R16 ', struct.pack('<II', d, d), q.astype('<u2').tobytes()]
    out += [b'RBIO', struct.pack('<I', 12 + bio.nbytes), b'R8  ', struct.pack('<II', 256, 256), bio.tobytes()]
    body = b'RRT0' + b''.join(out)
    return b'RIFF' + struct.pack('<I', len(body)) + body, lo, hi

def build(t, origin):
    mn, mx = tile_latlng(origin, t)
    H = fetch_heights(mn, mx)
    return riff(H, landcover(t, mn, mx))

# ---- main --------------------------------------------------------------------------------------
ap = argparse.ArgumentParser()
ap.add_argument('--list', help='json with {"tiles": [[x, y], ...]} (default corridor.json)')
ap.add_argument('--tiles', default='', help='"x,y;x,y" (one string: negative numbers)')
ap.add_argument('--workers', type=int, default=4)
ap.add_argument('--dry', action='store_true')
ap.add_argument('--check')
ap.add_argument('--missing', action='store_true', help='fetch every manifest tile (Terrain.json) that is not in the pristine set into that set, but the Myton block (tools/myton_block.py). Terrain/ is neither read nor written: tools/setup.py installs carved tiles there, which are not a fetch (2026-12-25)')
ARGS = ap.parse_args()
os.makedirs(ELEV_CACHE, exist_ok=True); os.makedirs(LC_CACHE, exist_ok=True)
man_path = os.path.join(LIVE, 'Terrain.json'); man = json.load(open(man_path))
origin = (man['origin']['latitude'], man['origin']['longitude'])
assert man['tileDimension'] == 500 and man['heightmapResolution'] == 513

if ARGS.check:
    sys.path.insert(0, HERE); from rrterrain import read_tile
    b = os.path.basename(ARGS.check)[:-5].split('_'); t = (int(b[1]), int(b[2]))
    ref = read_tile(ARGS.check); data, lo, hi = build(t, origin)
    p = os.path.join(os.environ.get('TEMP', '.'), 'fetch_check.riff'); open(p, 'wb').write(data); new = read_tile(p)
    d = new['height'] - ref['height']
    print(f'{t}: min/max {ref["min"]}/{ref["max"]} -> {lo}/{hi}; height diff mean {d.mean():+.3f} max |{np.abs(d).max():.3f}| m')
    if 'bio' in ref: print(f'land cover agrees on {(new["bio"] == ref["bio"]).mean() * 100:.1f}% of pixels')
    sys.exit()

have = {(e['x'], e['y']) for e in man['tiles']}
want = [tuple(map(int, s.split(','))) for s in ARGS.tiles.split(';') if s]
if ARGS.list or not want:
    want += [tuple(v) for v in json.load(open(ARGS.list or os.path.join(ROOT, 'corridor.json')))['tiles']]
OUT = tp.PRISTINE if ARGS.missing else LIVE
if ARGS.missing:                                             # the manifest's tiles the pristine set hasn't got
    os.makedirs(OUT, exist_ok=True)
    want = sorted(t for t in have if not (abs(t[0]) <= 5 and abs(t[1]) <= 5)); have = {t for t in have if os.path.exists(os.path.join(tp.PRISTINE, 'tile_%s_%s.riff' % (fmt(t[0]), fmt(t[1]))))}
todo = [t for t in dict.fromkeys(want) if t not in have and not os.path.exists(os.path.join(OUT, 'tile_%s_%s.riff' % (fmt(t[0]), fmt(t[1]))))]
print(f'{len(todo)} tiles to fetch ({len(want) - len(todo)} already have)', flush=True)
if ARGS.dry or not todo: sys.exit()

done = [0]; failed = []; mlock = threading.Lock(); t0 = time.time()
def save_manifest():
    if ARGS.missing: return                            # these tiles are in it already
    tmp = man_path + '.tmp'; json.dump(man, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, man_path)
def one(t):
    try:
        data, lo, hi = build(t, origin)
        p = os.path.join(OUT, 'tile_%s_%s.riff' % (fmt(t[0]), fmt(t[1])))
        open(p + '.tmp', 'wb').write(data); os.replace(p + '.tmp', p)
        with mlock:
            man['tiles'].append({'x': t[0], 'y': t[1], 'min': lo, 'max': hi}); done[0] += 1
            if done[0] % 25 == 0:
                save_manifest()
                el = time.time() - t0
                print(f'{done[0]}/{len(todo)} ({el / done[0] * (len(todo) - done[0]) / 60:.0f} min left)', flush=True)
    except Exception as e:
        failed.append(t); print(f'tile {t} failed: {e}', flush=True)
try:
    with ThreadPoolExecutor(ARGS.workers) as ex: list(ex.map(one, todo))
finally:
    with mlock: save_manifest()
print(f'done: {done[0]} fetched, {len(failed)} failed {failed[:10]}')
if ARGS.missing and failed: sys.exit(1)                 # build_world_terrain.py must not go on without them
