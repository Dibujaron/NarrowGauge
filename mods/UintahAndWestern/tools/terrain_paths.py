"""Where the terrain tile sets live, for every tool (one place, not a path per tool).

- PRISTINE: every fetched tile exactly as fetched (tools/fetch_tiles.py -> Terrain/ -> build_terrain.py copies them).
- PRECARVE: the built set before the track is carved (tools/build_terrain.py), which roadbed.py and the planning
  tools read as "the ground".
- LIVE: the map's own Terrain/ folder (roadbed.py writes it; the game reads it).

PRISTINE and PRECARVE default to uw-terrain-pristine and uw-terrain-precarve beside the repository (on the author's
machine C:/Users/dibuj/dev/, where they have always been). Override with the environment variables UW_PRISTINE,
UW_PRECARVE and UW_TERRAIN, e.g. to build a test set elsewhere (tools/build_world_terrain.py --out).
"""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))           # mods/UintahAndWestern
DEV = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))                      # the folder holding the repository
PRISTINE = os.environ.get('UW_PRISTINE') or os.path.join(DEV, 'uw-terrain-pristine').replace('\\', '/')
PRECARVE = os.environ.get('UW_PRECARVE') or os.path.join(DEV, 'uw-terrain-precarve').replace('\\', '/')
GROUND_CACHE = os.environ.get('UW_GROUND_CACHE') or os.path.join(DEV, 'uw-ground-2m5-v4').replace('\\', '/')   # lore/terrain-survey/cost.py's 2.5 m ground
LIVE = os.environ.get('UW_TERRAIN') or os.path.join(ROOT, 'Terrain')
