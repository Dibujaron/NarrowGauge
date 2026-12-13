# Line towns, camps and farmland

Scenery for the places along the line other than Myton and Wellington (they have their own folders). Built 2026-12-13.
Everything goes through `tools/scenery.py` (Scene: dirt streets with automatic level crossings, street running,
props facing the track, land-cover masks); shared helpers are in `common.py`.

| Script | Map objects | What |
|---|---|---|
| `towns.py [--only mm,ha,du,gl,ro,fd,dy,camps,c-<code>] [--write]` | `lt-<code>-*` | Minnie Maud, Harper, Dutch, Gilsonite, Roosevelt, Fort Duchesne, the Dyer camp, and the section camps at the water stops (`lt-c-*`: Soldier Creek foot and summit, Gate Summit, Asphalt Ridge, Ashley, Dry Fork, Gompers Canyon, Taylor Mountain, Grasshopper Flat) |
| `farms.py [--only ro,fd,my,av] [--write]` | `lt-farm-<code>-*` | Irrigated farmland: Roosevelt, the Uinta bottoms at Fort Duchesne, the Myton bench, the Ashley Valley |
| `../vernal/town/town.py [--write]` | `ve-town-*` | Vernal on its Mormon grid |

Each script checks the layout (track clearance, creeks, the Duchesne River, slopes, overlaps) and draws a `.jpg`. `--write` reads
Map.json fresh and replaces only its own prefixes: **ask the other sessions for the write slot first.**

## Choices

- **Street running** wherever the track meets the real street grid (author, 2026-12-13): Roosevelt's 100 East from 100 South to
  Main; at Vernal, Main Street from where the line enters it to Vernal Avenue, North Vernal Avenue, and Uinta Street, the
  Dyer line's own diagonal street out of town to the north-north-west.
- **Vernal's grid** is the plat's: 201.2 m blocks through Main and Vernal Avenue at (45265, 29022). OSM's servers were down
  (2026-12-13), so the grid hasn't been checked against `osm-streets.json` yet. The block south-west of the corner
  holds the depot road and the house track. The loop through the block to the north-east is a lawn (the loop park).
- **Farmland**: 10 m raster of level, irrigable ground (slope < 2.5%, today's WorldCover crops, grass or built-up nearby, off
  track, creeks and the river) cut into quarter-quarter sections (402 m) and 1, 2 or 4 fields each: alfalfa and pasture on
  Grass, small grain on Crops, plowed on Dirt. Section roads run on the half-mile lines, with farmsteads and poplar windbreaks.
  Keep-out boxes: the towns, and Myton's yard and engine terminal (to z -1000; Myton session's request).
- **Crops look**: the game's Crops biome is half-strength Grass with no texture of its own, and `desert.json` maps the grass
  slots to sage-tinted dirt. Fields read by contrast with the buff desert, poplars and farmsteads, not as green. Tinting
  the grass slots greener would also green the sagebrush country: the author's call.

## Open

- In game: how the fields read; the mask count (Roosevelt 518, Myton bench 585, Ashley Valley 831) and performance; the
  steep-ground camps (Dyer's buildings sit on up to 3.5 m of relief).
- Vernal: check the grid against OSM when Overpass answers.
- Dyer: the concentrator, ore bins, supply house and tram terminal still want Western Structures models (`lore/dyer/README.md`).
- Fort Duchesne's quartermaster building was left out (4.3 m of relief at its spot).
