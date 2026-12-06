"""Read Railroader map-editor terrain tiles (Terrain/Terrain.json + tile_XXX_YYY.riff).

RIFF 'RRT0': RHGI = (version u32, min i32, max i32) metres; RHGT = 'R16 ', w u32, h u32,
then w*h u16 samples, height = min + v/65535*(max-min); RBIO = 'R8  ', w, h, u8 land-cover classes.
"""
import json, os, struct
import numpy as np

def read_tile(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'RIFF' and b[8:12] == b'RRT0', path
    i, out = 12, {}
    while i < len(b):
        cid, n = b[i:i+4], struct.unpack('<I', b[i+4:i+8])[0]
        d = b[i+8:i+8+n]
        if cid == b'RHGI':
            out['version'], out['min'], out['max'] = struct.unpack('<Iii', d[:12])
        elif cid == b'RHGT':
            w, h = struct.unpack('<II', d[4:12])
            out['h16'] = np.frombuffer(d[12:12+w*h*2], '<u2').reshape(h, w)
        elif cid == b'RBIO':
            w, h = struct.unpack('<II', d[4:12])
            out['bio'] = np.frombuffer(d[12:12+w*h], 'u1').reshape(h, w)
        i += 8 + n + (n & 1)
    out['height'] = out['min'] + out['h16'].astype(np.float64) / 65535.0 * (out['max'] - out['min'])
    return out

class Terrain:
    def __init__(self, terrain_dir):
        self.dir = terrain_dir
        self.meta = json.load(open(os.path.join(terrain_dir, 'Terrain.json')))
        self.size = self.meta['tileDimension']
        self.res = self.meta['heightmapResolution']
        self.tiles = {(t['x'], t['y']): None for t in self.meta['tiles']}
        o = self.meta['origin']
        self.origin = (o['latitude'], o['longitude'])

    def height(self, x, z):
        """Bilinear terrain height at world (x east, z north)."""
        tx, ty = int(np.floor(x / self.size)), int(np.floor(z / self.size))
        h = self.tile(tx, ty)['height']
        c = (x - tx * self.size) / self.size * (self.res - 1)
        r = (z - ty * self.size) / self.size * (self.res - 1)
        c0, r0 = min(int(c), self.res - 2), min(int(r), self.res - 2)
        fc, fr = c - c0, r - r0
        return (h[r0, c0] * (1 - fc) * (1 - fr) + h[r0, c0 + 1] * fc * (1 - fr)
                + h[r0 + 1, c0] * (1 - fc) * fr + h[r0 + 1, c0 + 1] * fc * fr)

    def tile(self, tx, ty):
        if self.tiles.get((tx, ty)) is None:
            p = os.path.join(self.dir, 'tile_%s_%s.riff' % (fmt(tx), fmt(ty)))
            self.tiles[(tx, ty)] = read_tile(p)
        return self.tiles[(tx, ty)]

def fmt(v):
    return ('-%03d' % -v) if v < 0 else ('%03d' % v)


M_PER_DEG = 111111.0  # Map.Runtime.LatLng

def latlng_to_world(lat, lon, origin):
    """Map.Runtime.MapStore.GamePositionAt: returns (x east, z north) in metres."""
    lat0, lon0 = origin
    return ((lon - lon0) * M_PER_DEG * np.cos(np.radians(lat0)), (lat - lat0) * M_PER_DEG)

def world_to_latlng(x, z, origin):
    """Map.Runtime.MapStore.LatLngAt."""
    lat0, lon0 = origin
    return (lat0 + z / M_PER_DEG, lon0 + x / (M_PER_DEG * np.cos(np.radians(lat0))))
