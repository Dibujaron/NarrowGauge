"""Moon Lake spillway as an earth channel (punchlist 69d; author 2026-12-17: "the spillway is still kinda choppy ... I
think the spillway would look better as dirt than with these attempted concrete panels").

usage (from the mod folder): python lore/moonlake/spillway_carve.py [--write]

The spillway notch is in the fetched ground (the real dam's DEM), its floor uneven by ~2 m: the concrete chute laid over
it read as stepped blocks. This shapes the ground itself into a plain earth channel along lore/moonlake/dam.json's
spillway line: an 8 m bottom on the spec's straight grade (floor[0] at the weir to floor[1] at the outfall), banks
at 1:1.5 rising to meet the ground (cut only on the banks; the bottom cut or filled to grade), Dirt land cover over it.
WS blender/dam.py then builds only the weir sill, its piers and the crest road's bridge on the same grade.

Written into BOTH the pre-carve copy (tools/terrain_paths.PRECARVE, which roadbed.py rebuilds tiles from, so a later
re-carve of nearby track keeps the channel) and the live tiles, with their Terrain.json min/max. Idempotent: the
target heights are absolute, so a re-run changes nothing.
"""
import argparse, json, os, struct, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import terrain_paths as tp
from smooth import read_heights, write_heights, chunks, name
ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true')
ap.add_argument('--sets', default='precarve,live', help='tile sets to write: precarve, live (tools/build_world_terrain.py: precarve)')
a = ap.parse_args()
DIRT = 22; BANK = 1.5; BANK_W = 12.0                    # banks 1:1.5, at most 12 m wide (8 m of rise: up the dam's side of the notch)
S = json.load(open(os.path.join(HERE, 'dam.json'))); sp = S['spillway']
P = np.array(sp['line'], float); half = 4.0; f0, f1 = sp['floor']     # an 8 m bottom: the notch is ~10 m wide at its narrowest (the spec's 12 m was the concrete chute's)
L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
s_ = np.arange(0, L[-1] + 0.01, 0.5); D = np.c_[np.interp(s_, L, P[:, 0]), np.interp(s_, L, P[:, 1])]
KD = cKDTree(D); floor = lambda s: f0 + (f1 - f0) * s / L[-1]
meta = json.load(open(os.path.join(tp.LIVE, 'Terrain.json'))); size, res = meta['tileDimension'], meta['heightmapResolution']
band = half + 30.0
tx0, tx1 = int(np.floor((D[:, 0].min() - band) / size)), int(np.floor((D[:, 0].max() + band) / size))
ty0, ty1 = int(np.floor((D[:, 1].min() - band) / size)), int(np.floor((D[:, 1].max() + band) / size))

def shape(H, tx, ty):
    """The channel in one tile's heights; returns new heights and the channel mask (on the height grid)."""
    g = np.arange(res) / (res - 1) * size
    X, Z = np.meshgrid(tx * size + g, ty * size + g)                     # rows are z, columns x
    d, i = KD.query(np.c_[X.ravel(), Z.ravel()]); d = d.reshape(X.shape); i = i.reshape(X.shape)
    s = s_[i]; ends = (i == 0) | (i == len(s_) - 1)                         # beyond the line's ends: untouched
    fl = floor(s); tgt = fl + np.maximum(0, d - half) / BANK
    new = H.copy()
    bottom = (d <= half) & ~ends
    new[bottom] = fl[bottom]
    bank = (d > half) & (d <= half + BANK_W) & (H > tgt) & ~ends
    new[bank] = tgt[bank]
    return new, (bottom | bank), bottom

stats = []
for d_ in ([{'precarve': tp.PRECARVE, 'live': tp.LIVE}[s] for s in a.sets.split(',')] if a.write else [tp.LIVE]):
    man = json.load(open(os.path.join(d_, 'Terrain.json'))); tiles = {(t['x'], t['y']): t for t in man['tiles']}
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            p = os.path.join(d_, name(tx, ty))
            if not os.path.exists(p): continue
            H = read_heights(p); new, m, bot = shape(H, tx, ty)
            if not m.any(): continue
            dh = new - H; stats.append((d_ == tp.LIVE, tx, ty, int(m.sum()), float(-dh.min()), float(dh.max()), float(-dh[bot].min()) if bot.any() else 0.0, float(np.percentile(-dh[bot], 90)) if bot.any() else 0.0))
            if not a.write: continue
            lo, hi = write_heights(p, new); tiles[(tx, ty)]['min'], tiles[(tx, ty)]['max'] = lo, hi
            b = bytearray(open(p, 'rb').read()); c = chunks(b); j, _ = c[b'RBIO']; bw, bh = struct.unpack('<II', b[j+12:j+20])
            bio = np.frombuffer(bytes(b[j+20:j+20+bw*bh]), 'u1').reshape(bh, bw).copy()
            rr = (np.arange(bh) + 0.5) / bh * (res - 1); cc = (np.arange(bw) + 0.5) / bw * (res - 1)
            mb = m[np.ix_(np.round(rr).astype(int), np.round(cc).astype(int))]
            bio[mb & (bio != 10)] = DIRT
            b[j+20:j+20+bw*bh] = bio.tobytes(); open(p + '.tmp', 'wb').write(b); os.replace(p + '.tmp', p)
    if a.write:
        tmp = os.path.join(d_, 'Terrain.json.tmp'); json.dump(man, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, os.path.join(d_, 'Terrain.json'))
for live, tx, ty, n, cut, fill, bcut, b90 in stats:
    print(f"{'live' if live else 'precarve'} tile {tx},{ty}: {n} samples, cut {cut:.1f} m (bottom {bcut:.1f}, 90% under {b90:.1f}), fill {fill:.1f} m at most")
print(f'spillway {L[-1]:.0f} m, floor {f0} -> {f1} ({100 * (f0 - f1) / L[-1]:.1f}%), bottom {2 * half:.0f} m, banks 1:{BANK:.1f}' + ('' if a.write else ' (dry run)'))
