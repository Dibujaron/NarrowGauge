"""Build the pre-carve terrain set from its sources, the whole map at once.

Every pass reads its own source, so the build is reproducible: run it after any fetch instead of
patching new tiles in (author, 2026-12-09: "converting to map format doesn't take long").

Sources:
  PRISTINE (C:/Users/dibuj/dev/uw-terrain-pristine): every fetched corridor tile, exactly as
    fetched. New fetches go here first (this script copies in any live tile it hasn't got,
    except the Myton block).
  The original 11 x 11 Myton block (x, y in -5..5): smoothed and greened by hand early on
    (smooth.py, green.py, 2026-12-06), so it can't be fetched again: its tiles are kept in the
    repository, lossless, as lore/terrain-survey/myton-block.tar.xz (tools/myton_block.py; 2026-12-12).
    Never greened again here.

Passes, into a fresh OUT directory:
  1. copy the pristine tiles and the Myton block, and Terrain.json (the live manifest);
  2. seam.py: blend corridor tiles that touch the block into it;
  3. desertify.py --riparian 4: land cover toward high-desert scrub (seeded by tile name);
  4. green.py: shrubs into the draws and onto north slopes, for the fetched tiles only;
     creek_trees.py: cottonwood groves along the creeks (lore/terrain-survey/creeks);
  5. Terrain.json min/max from the tiles' heights.
Then the old pre-carve set is kept as PRECARVE-old-<date> and OUT becomes PRECARVE. Afterwards run
tools/mainline_to_map.py and tools/roadbed.py (it carves the live tiles from PRECARVE and
restores every other tile from it), and delete the optimizer's ground cache
(C:/Users/dibuj/dev/uw-ground-2m5) so it is rebuilt from the new set.

usage: python tools/build_terrain.py [--pristine DIR] [--precarve DIR] [--dry]
"""
import argparse, datetime, glob, json, os, shutil, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from smooth import read_heights, chunks

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ROOT = os.path.join(HERE, '..'); LIVE = tp.LIVE
ap = argparse.ArgumentParser()
ap.add_argument('--pristine', default=tp.PRISTINE)
ap.add_argument('--precarve', default=tp.PRECARVE)
ap.add_argument('--block', type=int, default=5)
ap.add_argument('--dry', action='store_true', help='build OUT but do not swap it in')
a = ap.parse_args()

def xy(f):
    _, sx, sy = os.path.basename(f)[:-5].split('_'); return int(sx), int(sy)
in_block = lambda t: abs(t[0]) <= a.block and abs(t[1]) <= a.block

# 0. new fetches into the pristine set (the live copy is as fetched until a build has run on it)
pr = {os.path.basename(f) for f in glob.glob(os.path.join(a.pristine, 'tile_*.riff'))}
if not pr:                                                   # a PC set up from the release: Terrain/ is carved, not as fetched
    sys.exit(f'no pristine tiles in {a.pristine}: run tools/fetch_tiles.py --missing first (build_world_terrain.py does)')
new = [f for f in glob.glob(os.path.join(LIVE, 'tile_*.riff')) if os.path.basename(f) not in pr and not in_block(xy(f))]
for f in new:
    if os.path.exists(os.path.join(a.precarve, os.path.basename(f))):
        sys.exit(f'{os.path.basename(f)} is in the pre-carve set but not the pristine one: its fetched copy is lost; fetch it again')
    shutil.copy2(f, a.pristine)
print(f'{len(new)} new tiles copied into {a.pristine}')

# 1. fresh OUT
out = a.precarve.rstrip('/\\') + '-build'
if os.path.isdir(out): shutil.rmtree(out)
os.makedirs(out)
# tiles trimmed off the map (tools/trim_tiles.py, trim.json) stay out; their pristine copies stay
tp = os.path.join(ROOT, 'trim.json'); trimmed = {tuple(t) for t in json.load(open(tp))['tiles']} if os.path.exists(tp) else set()
for f in glob.glob(os.path.join(a.pristine, 'tile_*.riff')):
    if xy(f) not in trimmed: shutil.copy2(f, out)
# the Myton block: from its archive in the repository (tools/myton_block.py), so a clean clone can build; the old way,
# from the current pre-carve set, only if there is no archive
import myton_block
if os.path.exists(myton_block.ARCH):
    block = myton_block.read_archive()
    for k, v in block.items(): open(os.path.join(out, k), 'wb').write(v)
else:
    block = [f for f in glob.glob(os.path.join(a.precarve, 'tile_*.riff')) if in_block(xy(f))]
    for f in block: shutil.copy2(f, out)
shutil.copy2(os.path.join(LIVE, 'Terrain.json'), out)
print(f'{len(glob.glob(os.path.join(out, "tile_*.riff")))} tiles in {out} ({len(block)} from the Myton block)')

from build_terrain_args import DESERTIFY, GREEN
run = lambda *cmd: subprocess.run([sys.executable, *cmd], check=True)
# 2-3. seam, desertify (both read the pristine set)
run(os.path.join(HERE, 'seam.py'), a.pristine, out)
# greener than bare high desert: the creeks run bank-full after a strong rain, and the land blushes
# green with them (author, 2026-12-10: "all that water looks strange next to dry terrain"; was
# keep-grass 0.15, keep-shrub 0.35, dirt 0.45; green grass 0.25, hollow 1.5)
# montane forest kept above 2,250 m (2026-12-14, the logging districts: lore/logging/README.md)
run(os.path.join(HERE, 'desertify.py'), a.pristine, out, *DESERTIFY)
# 4. green the fetched tiles: snapshot their land cover as desertify left it, then green.py
base = out + '-landcover'
if os.path.isdir(base): shutil.rmtree(base)
# 4b. cottonwood groves along the creek traces (from the last creeks_all.py run)
run(os.path.join(HERE, 'creek_trees.py'), '--tiles', out)
os.makedirs(base)
for f in glob.glob(os.path.join(a.pristine, 'tile_*.riff')):
    if xy(f) in trimmed: continue
    b = open(os.path.join(out, os.path.basename(f)), 'rb').read()
    if b'RBIO' not in chunks(b): continue
    i, n = chunks(b)[b'RBIO']
    open(os.path.join(base, os.path.basename(f)[:-5] + '.rbio'), 'wb').write(b[i:i + 8 + n])
run(os.path.join(HERE, 'green.py'), '--tiles', out, '--base', base, *GREEN)
shutil.rmtree(base)
# 5. manifest min/max from the heights
mp = os.path.join(out, 'Terrain.json'); man = json.load(open(mp)); ent = {(t['x'], t['y']): t for t in man['tiles']}
for f in glob.glob(os.path.join(out, 'tile_*.riff')):
    t = xy(f)
    if t in ent:
        H = read_heights(f); ent[t]['min'], ent[t]['max'] = int(np.floor(H.min())), int(np.ceil(H.max()))
json.dump(man, open(mp, 'w'), separators=(',', ':'))
open(os.path.join(out, 'README.txt'), 'w').write(
    'U&W terrain tiles before tools/roadbed.py carved the main line: built by tools/build_terrain.py '
    'from the pristine set (seam, desertify --riparian 4, green) and the Myton block. roadbed.py reads from here.\n')
if a.dry: print('built', out, '(not swapped in: --dry)'); sys.exit()
old = a.precarve.rstrip('/\\') + '-old-' + datetime.date.today().isoformat()
if os.path.isdir(old): shutil.rmtree(old)
if os.path.isdir(a.precarve): os.rename(a.precarve, old)      # none yet on a clean clone
os.rename(out, a.precarve)
print(f'pre-carve set rebuilt: {a.precarve} (previous kept as {old})')
