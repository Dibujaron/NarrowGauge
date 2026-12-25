"""Build the whole U&W terrain from the repository: the one script for it (author, 2026-12-12: "maintain one script
which builds the whole shebang", and anyone, not only this machine, can reproduce it).

Steps, in order (each can be skipped with --skip, or run alone with --only):
  fetch  tools/fetch_tiles.py --missing: every tile in Terrain/Terrain.json the pristine set hasn't got, into that
         set, from Mapterhorn and ESA WorldCover (the editor's caches are shared). Not the Myton block (next step). On
         a fresh clone, or a PC set up from the release, this is the long one, ~5,000 tiles.
  build  tools/build_terrain.py: the pre-carve set from the pristine (fetched) tiles and the Myton block
         (lore/terrain-survey/myton-block.tar.xz): seam, desertify, creek groves, green. The old set is kept as
         <precarve>-old-<date>.
  pits   tools/pit_dig.py for every lore/**/plan.json with a "pit" (the Nine Mile gravel pit, ...).
  edits  hand edits to the ground that aren't pits (2026-12-25; a rebuild lost them before): the earthworks erased by
         tools/erase_earthworks.py (lore/earthworks.json), and Moon Lake's spillway and shore
         trees (lore/moonlake).
  cover  tools/cover_paint.py: land cover painted into the pre-carve tiles along lore/**/cover.json lines (Wellington's
         Front Street: only the tiles' own Built draws as town ground).
  carve  tools/roadbed.py, full: every line, siding and yard (the rail-*.npy files in lore/terrain-survey) carved
         into Terrain/, every other tile restored from the pre-carve set.
Data/Map.json (track, industries, scenery, creeks) is committed and isn't rebuilt here. Releases ship the built
Terrain/ as a zip (README, Before release).

Where the tile sets live: tools/terrain_paths.py (beside the repository, or UW_PRISTINE / UW_PRECARVE / UW_TERRAIN).
--out DIR builds a test copy instead: pre-carve in DIR/precarve and the carved tiles in DIR/terrain, from the usual
pristine set; the real ones are not touched. --compare then checks it against the real pre-carve set and Terrain/.

usage: python tools/build_world_terrain.py [--dry] [--skip fetch] [--only carve] [--out DIR [--compare]]
"""
import argparse, glob, json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import terrain_paths as tp

STEPS = ['fetch', 'build', 'pits', 'edits', 'cover', 'carve']
ap = argparse.ArgumentParser()
ap.add_argument('--skip', default='', help='steps to leave out, comma separated')
ap.add_argument('--only', default='', help='steps to run, comma separated (default: all)')
ap.add_argument('--out', default='', help='build a test copy here instead of the real sets')
ap.add_argument('--compare', action='store_true', help='with --out: compare the test copy with the real sets')
ap.add_argument('--dry', action='store_true', help='say what would run')
a = ap.parse_args()
steps = [s for s in (a.only.split(',') if a.only else STEPS) if s and s not in a.skip.split(',')]
bad = [s for s in steps if s not in STEPS]
if bad: sys.exit(f'unknown steps {bad}; steps are {STEPS}')
env = dict(os.environ)
if a.out:
    out = os.path.abspath(a.out); pre, live = os.path.join(out, 'precarve'), os.path.join(out, 'terrain')
    env.update(UW_PRECARVE=pre.replace('\\', '/'), UW_TERRAIN=live)
    if 'fetch' in steps: print('--out: no fetch (a test copy builds from the usual pristine set)'); steps.remove('fetch')
    if not a.dry:
        os.makedirs(pre, exist_ok=True); os.makedirs(live, exist_ok=True)
        shutil.copy2(os.path.join(tp.LIVE, 'Terrain.json'), live)      # the manifest the build and the carve read
PRE = env.get('UW_PRECARVE') or tp.PRECARVE
plans = sorted(p for p in glob.glob(os.path.join(tp.ROOT, 'lore', '**', 'plan.json'), recursive=True)
               if 'pit' in json.load(open(p, encoding='utf-8')))
cmds = {'fetch': [['fetch_tiles.py', '--missing']],
        'build': [['build_terrain.py']],
        'pits': [['pit_dig.py', '--plan', os.path.relpath(p, tp.ROOT), '--write', '--tiles', PRE] for p in plans],
        'edits': [['erase_earthworks.py', *e['args'], '--sets', 'precarve', '--from-pristine', '--write']
                  for e in json.load(open(os.path.join(tp.ROOT, 'lore', 'earthworks.json'), encoding='utf-8'))['erase']]
                 + [[f'../lore/moonlake/{s}.py', '--sets', 'precarve', '--write'] for s in ('spillway_carve', 'shore_trees')],
        'cover': [['cover_paint.py', '--write', '--sets', 'precarve']],
        'carve': [['roadbed.py', '--precarve', PRE]]}
print(f'pristine {tp.PRISTINE}\npre-carve {PRE}\nterrain {env.get("UW_TERRAIN") or tp.LIVE}')
for s in steps:
    for c in cmds[s]:
        print(f'== {s}: python tools/{" ".join(c)}', flush=True)
        if a.dry: continue
        t0 = time.time()
        subprocess.run([sys.executable, os.path.join(HERE, c[0]), *c[1:]], check=True, env=env, cwd=tp.ROOT)
        print(f'   ({time.time() - t0:.0f} s)', flush=True)

if a.out and a.compare and not a.dry:                        # the test copy against the real sets
    sys.path.insert(0, HERE); from smooth import read_heights, read_bio
    import numpy as np
    for name_, A, B in (('pre-carve', PRE, tp.PRECARVE), ('terrain', env['UW_TERRAIN'], tp.LIVE)):
        fa = {os.path.basename(f) for f in glob.glob(os.path.join(A, 'tile_*.riff'))}
        fb = {os.path.basename(f) for f in glob.glob(os.path.join(B, 'tile_*.riff'))}
        hmax, bdiff, worst = 0.0, 0, []
        for f in sorted(fa & fb):
            d = np.abs(read_heights(os.path.join(A, f)) - read_heights(os.path.join(B, f))).max()
            b = int((read_bio(os.path.join(A, f)) != read_bio(os.path.join(B, f))).sum())
            hmax = max(hmax, d); bdiff += b
            if d > 0.05 or b: worst.append((d, b, f))
        worst.sort(reverse=True)
        print(f'{name_}: {len(fa & fb)} tiles in both, {len(fa - fb)} only in the test copy, {len(fb - fa)} only in the real set; '
              f'heights differ up to {hmax:.3f} m, land cover on {bdiff} cells; {len(worst)} tiles differ'
              + ''.join(f'\n   {f}: {d:.2f} m, {b} cells' for d, b, f in worst[:10]))
