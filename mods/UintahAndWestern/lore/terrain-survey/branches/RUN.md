# Locating the branches on game ground (2026-12-10)

The main line's tools, with caches of their own for the branch country (the main line's caches cover
x -80..30 km, z -90..15 km; the branches run to x +49, z +60).

## Terrain

- Fetched without the editor: `tools/fetch_tiles.py --list C:/Users/dibuj/dev/uw-branch-corridor.json`
  (1,361 tiles: 1.25 km either side of the 12-08 paper lines, 2.5 km on the climbs: Vernal Sub
  km 40-60 and 80 to Dyer, Mountain Home Branch km 38 to Moon Lake). Then `tools/build_terrain.py`.
- `fetch_tiles.py` is the editor's fetch reproduced from Map.Runtime.dll: heights identical to an
  editor fetch (checked on 4 tiles, max 0.001 m), land cover 90-93% identical (the dither noise is
  Unity's own, not public; build_terrain repaints the cover anyway). `--check tile.riff` compares.

## Caches (environment)

    UW_GROUND_CACHE=C:/Users/dibuj/dev/uw-ground-branches
    UW_TILES=C:/Users/dibuj/dev/uw-branch-tiles.json        # tiles within 2.6 km of the paper lines + Myton block
    UW_DRAIN_BOX=-70000,-15000,55000,70000                  # 30 m whole-basin areas
    UW_CREEKS=<repo>/lore/terrain-survey/creeks-branches    # bcreek-NNN traces

Creeks: `tools/creeks_all.py --prefix bcreek --avoid lore/terrain-survey/creeks` (same env) puts the
branch water in the map as `bcreek-*` objects and leaves the main line's `creek-*` alone.

## Segments

Split where the ruling grade changes (author, 2026-12-10: "Vernal sub should be 3% to vernal, then
up to 4%. Logging branches similarly can get steep past the end of their last civilian towns").

| Key | From | Via | Ruling |
|---|---|---|---|
| `river` | Myton plan track end (-2668, -323), heading 148 | Duchesne, Tabiona, Hanna | 3% |
| `vernal-lo` | Myton plan track end (1280, 2985), heading 54 | Roosevelt, Fort Duchesne, Vernal | 3% |
| `vernal-hi` | Vernal, on vernal-lo's last tangent | Dyer | 4% up (empties), 3% down (loads, as the main line); see OPTIMIZER.md, directional ruling grades |
| `mtnhome-lo` | Myton plan track end (-2933, 2333), heading 170 | Upalco, Altamont, Mountain Home | 3% |
| `mtnhome-hi` | Mountain Home, on mtnhome-lo's last tangent | Moon Lake | 4% |

`branchseed.py KEY --start x,z,heading,rail --via "x,z;..." --ruling R` -> `optimize.py --init
branches/KEY-seed.json --rail branches/KEY-route.json --out branches/KEY --ruling R --helpers none
--keep '' --start-z .. --end-z ..`.

## First pass (2026-12-10)

Fresh seeds, steps 100/50/25/12 m. Plots: `branches/KEY-game.jpg` (game ground where fetched,
30 m DEM around; green to 2%, orange 2-3%, red over 3%).

| Segment | Length | Max grade | Curves | Tangent | Max cut / fill | Trestles | Cost (round 0 -> end) |
|---|---|---|---|---|---|---|---|
| river | 75.4 km | 2.80% | 53 | 92% | 10.6 / 20.7 m | 4 | 4.42 -> 3.19 M |
| vernal-lo | 72.1 km | 2.97% | 90 | 83% | 10.6 / 15.3 m | 4 | 4.22 -> (see log) |
| mtnhome-lo | 40.7 km | 2.80% | 32 | 91% | 5.1 / 5.5 m | 3 | 2.87 -> 1.48 M |
| mtnhome-hi | 23.8 km | 4.00% | 33 | 87% | 10.1 / 9.6 m | 1 | 1.49 -> 1.05 M |

Known faults, for the next pass:
- **Towns as exact points.** Each leg must hit a town's GNIS point, and the next leg may leave in any
  direction, so the route runs into the point and doubles back (Altamont: a 750 m spur, cut off by
  fit.py, so the line passes ~700 m from the centre; Vernal line: square corners and hooks at
  Roosevelt km ~20 and near the Uinta km ~45). Better: towns as "pass within R m", or one route with a
  town reward.
- **Seams where the ruling grade changes.** mtnhome-hi starts on mtnhome-lo's last tangent and hooks
  round at Mountain Home. Better: one line per branch with the ruling grade by stretch (optimize.py has
  one ruling grade per run).
- **Start tangents.** The fixed lead PI out of Myton was dropped by optimize.py's buildability check
  (no room for 30 m of tangent before the next curve), and the route doubles back right after the lead
  (mtnhome-lo km 1.0-1.5).
- The benches between Myton and Fort Duchesne run at 2-3% (the lore said at most ~1.6%): the cost model
  climbs over rather than round. Branch traffic (--tons) is the main line's.
- River Branch: one creek crossing in 75 km (keeps to one side of the Duchesne); 2-2.8% at km 6-12
  climbing out of the Myton bottoms onto a bench (the floodplain price).

## Second pass: towns as tangents (2026-12-10)

The author: "The hooks in the towns are big red flags." Fixed in the seeds:
- **Town tangents.** Each town the line goes on from is a level 600 m tangent through its point
  (`branchseed.py --town`); a leg ends at its near end and the next starts at its far end, and
  `route.py --tangent` closes the ground within 250 m of it except a 45 deg cone behind the near end
  and ahead of the far end, so the search can only come in and leave along it. A heading at the town
  alone was not enough (the search turned 90 deg in one 50 m step and hooked in its last two cells).
  The tangents go to optimize.py as `--keep` ranges (the seed's `keep`).
- **Heading of a town tangent**: the bisector of pass 1's way in and way on where it passes nearest
  (`--headings-from branches/pass1/KEY.json`; pass 1 is the line located without towns). The bisector
  of the straight lines to the neighbouring towns made the route loop round Altamont and Mountain
  Home to enter from the side it named. A segment's last town (`--then`) takes the way in: the next
  segment does the turning.
- **route.py turns at most 45 deg a step** on cells too small for 90 at rmin (50 m cells: a 90 deg
  step is R 32 m). The main line's 100 m search is unchanged.
- **Mountain Home leaves Myton heading north** (95, not the track plan's 170).

| Segment | Length | Max grade | Curves (median R) | Tangent | Max cut / fill | Trestles |
|---|---|---|---|---|---|---|
| river | 75.5 km | 2.80% | 53 (141 m) | 93% | 10.7 / 20.3 m | 2 |
| vernal-lo | 73.7 km | 2.97% | 93 (106 m) | 84% | 12.0 / 12.3 m | 6 |
| vernal-hi | 76.5 km | 4.00% | 217 (94 m) | 67% | 13.0 / 15.2 m | 7 |
| mtnhome-lo | 42.7 km | 2.95% | 46 (106 m) | 87% | 8.6 / 6.7 m | 3 |
| mtnhome-hi | 23.7 km | 4.00% | 26 (99 m) | 89% | 7.0 / 7.2 m | 1 |

All eight towns are passed through on their tangents. Still open:
- **Out of Myton, Mountain Home**: a 21 m bluff starts ~250 m north of the plan's track end; the
  line loops to gain the length (~700 m at 3%). A yard question (where Myton yard sits against the
  bench), for when the yard is done.
- **The Uinta front (vernal-hi km 25-48)** develops at 4% in loops and turnbacks: 217 curves, median
  94 m. Author to look at.
- Myton to Fort Duchesne still climbs the benches at 2-3%.
- Terrain trimmed to 1.5 km of these lines (trim.json): a branch moved further needs
  tools/fetch_tiles.py first.
