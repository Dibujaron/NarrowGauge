"""Rebuild some pre-carve tiles from the pristine set, with build_terrain.py's own passes, without a whole-map build.

The incremental build the author asked for "the next time a small change would mean a full rebuild" (2026-12-11):
new fetches (a line moved onto new ground) or a land-cover rule changed for one district. For the listed tiles:

  1. a work folder with each listed tile and its ring of neighbours, from the pristine set (green.py reads the
     neighbours' heights so it leaves no seams; only the listed tiles are kept);
  2. desertify.py with build_terrain.py's arguments (DESERTIFY there), creek_trees.py, then green.py from a snapshot of
     desertify's land cover, as build_terrain.py does;
  3. the listed tiles copied into the pre-carve set; each gets its manifest entry (min/max) in Terrain/Terrain.json
     and the pre-carve set's Terrain.json, added if new (a fresh fetch);
  4. the same tiles copied into Terrain/ uncarved; then carve them (--carve: tools/roadbed.py --tiles "<the same list>",
     which recarves the ones with track near them from the pre-carve set). Live tiles are written: take the map slot.

Not for the Myton block (|x|, |y| <= 5: hand-made, never rebuilt) or trimmed tiles (trim.json).
The seam pass is left out: it only blends tiles that touch the Myton block.

usage: python tools/build_terrain_tiles.py --tiles "tx,ty;tx,ty;..." [--carve]
"""
import argparse, json, os, shutil, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import terrain_paths as tp
from rrterrain import fmt
from smooth import read_heights, chunks

ap = argparse.ArgumentParser()
ap.add_argument('--tiles', required=True)
ap.add_argument('--carve', action='store_true', help='then roadbed.py --tiles for the same list')
a = ap.parse_args()
name = lambda t: f'tile_{fmt(t[0])}_{fmt(t[1])}.riff'
want = sorted({tuple(map(int, s.split(','))) for s in a.tiles.split(';') if s})
trimmed = {tuple(t) for t in json.load(open(os.path.join(HERE, '..', 'trim.json')))['tiles']}
bad = [t for t in want if (abs(t[0]) <= 5 and abs(t[1]) <= 5) or t in trimmed or not os.path.exists(os.path.join(tp.PRISTINE, name(t)))]
if bad: sys.exit(f'not rebuildable (Myton block, trimmed, or not in the pristine set): {bad}')

work = os.path.join(os.environ.get('TEMP', '.'), 'uw-build-tiles'); pw, ow = os.path.join(work, 'pristine'), os.path.join(work, 'out')
if os.path.isdir(work): shutil.rmtree(work)
os.makedirs(pw); os.makedirs(ow)
ring = {(t[0] + dx, t[1] + dy) for t in want for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
for t in ring:
    src = os.path.join(tp.PRISTINE, name(t))
    if t in trimmed or (abs(t[0]) <= 5 and abs(t[1]) <= 5): src = os.path.join(tp.PRECARVE, name(t))   # neighbours only
    if os.path.exists(src):
        shutil.copy2(src, ow)
        if t in want: shutil.copy2(src, pw)
shutil.copy2(os.path.join(tp.LIVE, 'Terrain.json'), ow)
print(f'{len(want)} tiles to build, {len(os.listdir(ow)) - 1 - len(want)} neighbours')

import build_terrain_args as BA        # build_terrain.py's pass arguments, one place
run = lambda *cmd: subprocess.run([sys.executable, *cmd], check=True)
only = ';'.join(f'{x},{y}' for x, y in want)
run(os.path.join(HERE, 'desertify.py'), pw, ow, *BA.DESERTIFY, '--only', only)
run(os.path.join(HERE, 'creek_trees.py'), '--tiles', ow)
base = os.path.join(work, 'landcover'); os.makedirs(base)
for t in ring:
    p = os.path.join(ow, name(t))
    if not os.path.exists(p): continue
    b = open(p, 'rb').read()
    if b'RBIO' not in chunks(b): continue
    i, n = chunks(b)[b'RBIO']; open(os.path.join(base, name(t)[:-5] + '.rbio'), 'wb').write(b[i:i + 8 + n])
run(os.path.join(HERE, 'green.py'), '--tiles', ow, '--base', base, *BA.GREEN)

for man_path in (os.path.join(tp.LIVE, 'Terrain.json'), os.path.join(tp.PRECARVE, 'Terrain.json')):
    man = json.load(open(man_path)); ent = {(e['x'], e['y']): e for e in man['tiles']}
    for t in want:
        H = read_heights(os.path.join(ow, name(t)))
        e = ent.get(t) or {'x': t[0], 'y': t[1]}
        if t not in ent: man['tiles'].append(e)
        e['min'], e['max'] = int(np.floor(H.min())), int(np.ceil(H.max()))
    tmp = man_path + '.tmp'; json.dump(man, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, man_path)
for t in want:
    shutil.copy2(os.path.join(ow, name(t)), tp.PRECARVE)
    shutil.copy2(os.path.join(ow, name(t)), tp.LIVE)   # uncarved; roadbed.py --tiles then carves those with track
print(f'{len(want)} pre-carve tiles rebuilt; manifests updated')
if a.carve:
    run(os.path.join(HERE, 'roadbed.py'), '--tiles', only)
