"""Remap fetched land cover toward high-desert scrub (experiment).

Reads each tile's RBIO (biome code) grid from a pristine copy of the fetched tiles and
writes the remapped grid into the live tiles, so runs don't compound. Codes from
Map.Runtime.Biome.BiomeCode: 10 Water, 20 Bare, 22 Dirt, 30 Grass, 40 Shrub, 50 Trees,
60 Wetland, 70 Crops. Palette (trees, shrubs, grass, water) from BiomePalette.Default:
Shrub (0.1, 1, 0.44), Trees (1, 0.4, 0.25), Wetland (0, 0.35, 0.6), Grass (0, 0.15, 1),
Bare (0, 0, 0.1); Dirt is undeclared (no vegetation) and is what the base map's yard and
road masks stamp.

Rules:
  Grass  -> Bare, keeping --keep-grass as Grass (scattered)
  Shrub  -> Bare, keeping --keep-shrub as Shrub (pines are blocked by name in the code mod,
            so Shrub's tree weight no longer matters)
  Trees  -> kept in valley bottoms (the code mod lets only poplars grow: riparian
            cottonwoods); with --riparian, Trees more than that many metres above the lowest
            ground within --riparian-window m become Shrub instead (pinyon-juniper on slopes
            and mesas reads as the dwarf-pine junipers). --no-trees turns all Trees into Wetland.
            With --upland H, Trees standing H m or higher are kept too: the montane forest of the
            Uinta and Tavaputs high country (fir, spruce, lodgepole), the logging districts' timber
            (2026-12-14, lore/logging/). desert.json grows conifers only up there.
  Bare   -> Dirt in noise patches covering about --dirt of it
  Water, Crops, Built unchanged.

usage: python tools/desertify.py PRISTINE_DIR Terrain [--riparian 4 --riparian-window 200]
Only the tiles in PRISTINE_DIR are rewritten. Pristine copy of the corridor tiles:
C:/Users/dibuj/dev/uw-terrain-pristine (outside the repo).
"""
import argparse, glob, os, struct, zlib
import numpy as np

WATER, BARE, DIRT, GRASS, SHRUB, TREES, WETLAND = 10, 20, 22, 30, 40, 50, 60

def find_rbio(b):
    i = 12
    while i < len(b):
        cid, n = bytes(b[i:i+4]), struct.unpack('<I', b[i+4:i+8])[0]
        if cid == b'RBIO':
            w, h = struct.unpack('<II', b[i+12:i+20])
            return i + 20, w, h
        i += 8 + n + (n & 1)
    raise ValueError('no RBIO chunk')

def patches(shape, rng, cell=12):
    """Smooth value noise in [0,1): random grid every `cell` samples, bilinear upsampled."""
    h, w = shape
    g = rng.random((h // cell + 2, w // cell + 2))
    y, x = np.mgrid[0:h, 0:w] / cell
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    return (g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x0 + 1] * fx * (1 - fy)
            + g[y0 + 1, x0] * (1 - fx) * fy + g[y0 + 1, x0 + 1] * fx * fy)

def remap(src, rng, keep_grass, keep_shrub, dirt, keep_trees=True, valley=None):
    out = src.copy()
    if valley is not None:
        out[(src == TREES) & ~valley] = SHRUB
    r = rng.random(src.shape)
    out[src == GRASS] = np.where(r[src == GRASS] < keep_grass, GRASS, BARE)
    out[src == SHRUB] = np.where(r[src == SHRUB] < keep_shrub, SHRUB, BARE)
    if not keep_trees:
        out[src == TREES] = WETLAND
    p = patches(src.shape, rng)
    out[(out == BARE) & (p < dirt)] = DIRT
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pristine_dir')
    ap.add_argument('terrain_dir')
    ap.add_argument('--keep-grass', type=float, default=0.15)
    ap.add_argument('--keep-shrub', type=float, default=0.35)
    ap.add_argument('--dirt', type=float, default=0.45)
    ap.add_argument('--no-trees', action='store_true')
    ap.add_argument('--riparian', type=float, help='keep Trees only this many metres or less above the valley bottom')
    ap.add_argument('--riparian-window', type=float, default=200)
    ap.add_argument('--upland', type=float, help='with --riparian: also keep Trees at or above this ground height (m): the montane forest')
    ap.add_argument('--upland-box', action='append', default=[], metavar='X0,Z0,X1,Z1,H',
                    help='with --riparian: in this world box keep Trees from H m up instead of --upland (repeatable): a district whose woods stand lower (Hanna, punchlist 73)')
    ap.add_argument('--only', default='', help='only these tiles, "tx,ty;tx,ty" (an incremental build, tools/build_terrain_tiles.py)')
    a = ap.parse_args()
    def _name(s):
        import rrterrain as _rt; x, y = map(int, s.split(',')); return f'tile_{_rt.fmt(x)}_{_rt.fmt(y)}.riff'
    ONLY = {_name(s) for s in a.only.split(';') if s}
    total = np.zeros(256, int)
    for k, p in enumerate(sorted(glob.glob(os.path.join(a.pristine_dir, 'tile_*.riff')))):
        if not os.path.exists(os.path.join(a.terrain_dir, os.path.basename(p))): continue   # trimmed (trim.json)
        if a.only and os.path.basename(p) not in ONLY: continue
        src = open(p, 'rb').read()
        try: off, w, h = find_rbio(src)
        except ValueError: print('no land cover (RBIO) in', os.path.basename(p), '- skipped (fetch it again)'); continue
        bio = np.frombuffer(src[off:off+w*h], 'u1').reshape(h, w)
        dst_path = os.path.join(a.terrain_dir, os.path.basename(p))
        dst = bytearray(open(dst_path, 'rb').read())
        doff, dw, dh = find_rbio(dst)
        assert (dw, dh) == (w, h)
        valley = None
        if a.riparian is not None:
            import sys; sys.path.insert(0, os.path.dirname(__file__)); import rrterrain as rt
            from scipy import ndimage
            H = rt.read_tile(p)['height']; n = H.shape[0]
            rel = H - ndimage.minimum_filter(H, size=max(3, int(a.riparian_window / 500 * n)), mode='nearest')
            rows = (np.arange(h) + .5) / h * (n - 1); cols = (np.arange(w) + .5) / w * (n - 1)
            ix = np.ix_(rows.round().astype(int), cols.round().astype(int))
            valley = rel[ix] <= a.riparian
            if a.upland is not None: valley |= H[ix] >= a.upland
            if a.upland_box:
                import re as _re
                tx_, ty_ = [int(v) for v in _re.findall(r'-?\d+', os.path.basename(p))[:2]]; size_ = 500.0
                wx = tx_ * size_ + (np.arange(w) + .5) / w * size_; wz = ty_ * size_ + (np.arange(h) + .5) / h * size_
                WX, WZ = np.meshgrid(wx, wz)
                for bx in a.upland_box:
                    x0_, z0_, x1_, z1_, hb = [float(v) for v in bx.split(',')]
                    valley |= (WX >= x0_) & (WX <= x1_) & (WZ >= z0_) & (WZ <= z1_) & (H[ix] >= hb)
        # seeded by the tile's name, not its place in the list: a tile comes out the same however
        # many others were fetched (2026-12-09: the index seed reshuffled every tile on a new fetch)
        new = remap(bio, np.random.default_rng(zlib.crc32(os.path.basename(p).encode())), a.keep_grass, a.keep_shrub, a.dirt, not a.no_trees, valley)
        dst[doff:doff+w*h] = new.tobytes()
        tmp = dst_path + '.tmp'
        open(tmp, 'wb').write(dst)
        os.replace(tmp, dst_path)
        total += np.bincount(new.ravel(), minlength=256)
    s = total.sum()
    print({int(c): '%.1f%%' % (100 * total[c] / s) for c in np.nonzero(total)[0]})
