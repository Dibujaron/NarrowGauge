"""Trim terrain tiles no line uses (author, 2026-12-09/10: "this map is already huge"; "we really
should trim unused terrain, we have tons").

Keeps every tile within --width m of the given lines (optimizer / located line JSONs with x, z),
plus the Myton block (x, y in -5..5) and any --keep-tiles. The rest:
  - are listed in trim.json (mod root), which tools/build_terrain.py skips, so a rebuild doesn't
    bring them back;
  - are removed from Terrain/ and Terrain/Terrain.json (the live map) and from the pre-carve set
    (tools/roadbed.py restores every pre-carve tile into the live map).
The pristine copies (C:/Users/dibuj/dev/uw-terrain-pristine) are never touched: to bring a tile back,
take it out of trim.json and rebuild. Re-fetching is also cheap now (tools/fetch_tiles.py).

usage: python tools/trim_tiles.py LINE.json [LINE.json ...] [--width 1500] [--dry]
"""
import argparse, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
ap = argparse.ArgumentParser()
ap.add_argument('lines', nargs='+'); ap.add_argument('--width', type=float, default=1500.0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ap.add_argument('--precarve', default=tp.PRECARVE)
ap.add_argument('--keep-tiles', default='', help='extra tiles to keep, "x,y;x,y"')
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()

keep = {(x, y) for x in range(-5, 6) for y in range(-5, 6)}
keep |= {tuple(int(v) for v in t.split(',')) for t in a.keep_tiles.split(';') if t}
w = a.width
for f in a.lines:
    d = json.load(open(f)); x, z = np.array(d['x'], float), np.array(d['z'], float)
    l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; q = np.r_[np.arange(0, l[-1], 100), l[-1]]
    X, Z = np.interp(q, l, x), np.interp(q, l, z)
    for dx in np.arange(-w, w + 1, 125):
        for dz in np.arange(-w, w + 1, 125):
            if dx * dx + dz * dz <= w * w:
                keep |= set(zip(((X + dx) // 500).astype(int).tolist(), ((Z + dz) // 500).astype(int).tolist()))
mp = os.path.join(ROOT, 'Terrain', 'Terrain.json'); man = json.load(open(mp))
have = {(t['x'], t['y']) for t in man['tiles']}
drop = sorted(have - keep)
print(f'{len(have)} tiles; keep {len(have & keep)} within {w:.0f} m of {len(a.lines)} lines; drop {len(drop)} (~{len(drop) * 0.6 / 1000:.1f} GB)')
if a.dry: raise SystemExit
tp = os.path.join(ROOT, 'trim.json')
old = {tuple(t) for t in json.load(open(tp))['tiles']} if os.path.exists(tp) else set()
json.dump({'width': w, 'lines': a.lines, 'tiles': sorted(map(list, old | set(drop)))}, open(tp, 'w'))
import sys; sys.path.insert(0, HERE); from rrterrain import fmt
name = lambda t: 'tile_%s_%s.riff' % (fmt(t[0]), fmt(t[1]))
for t in drop:
    for d_ in (os.path.join(ROOT, 'Terrain'), a.precarve):
        p = os.path.join(d_, name(t))
        if os.path.exists(p): os.remove(p)
dset = set(drop)
man['tiles'] = [t for t in man['tiles'] if (t['x'], t['y']) not in dset]
json.dump(man, open(mp, 'w'), separators=(',', ':'))
pm = os.path.join(a.precarve, 'Terrain.json')
if os.path.exists(pm):
    m2 = json.load(open(pm)); m2['tiles'] = [t for t in m2['tiles'] if (t['x'], t['y']) not in dset]; json.dump(m2, open(pm, 'w'), separators=(',', ':'))
print(f'dropped {len(drop)} tiles (listed in trim.json; pristine copies kept)')
