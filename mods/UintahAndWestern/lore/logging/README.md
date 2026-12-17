# Logging (punchlist items 3 and 41)

Built 2026-12-14. Two logging districts, each feeding the sawmill already on its branch. Four milestones in all, two per district, in the shape of the base game's Walker and Connelly Creek extensions.

## What the base game does (Walker, Connelly Creek)

Measured from `nc-bryson-terrain/Data/Map.json`:

| Group | Length | Rise | Grade | Switches / stub ends |
|---|---|---|---|---|
| `walker` | 3.9 km | 72 m | up to 3.5% (median 2.2%) | 9 / 6 |
| `walker-upper` | 2.0 km | 25 m | up to 3.7% | 5 / 3 |
| `connelly-l2` | 1.6 km | 25 m | up to 2.9% | 2 / 2 |
| `connelly-l3` | 1.8 km | 10 m | up to 2.9% | 6 / 4 |

The pattern: a 2–4 km line off the branch, ending in a fan of short landing stubs (30–110 m). Extensions are bought later as milestones ($500 for Walker's). Landings are `IndustryLoader`s for `rr/logs` with no contract, ordering no empties and leaving loads unwaybilled: the logs are captive and go to the mill by auto destination. Each loader makes about 742,500 lb/day. The Whittier mill turns 2,376,000 lb of logs into 1,864,800 lb of lumber a day (a formula).

## Mountain Home woods (the main district)

![Mountain Home woods](mountainhome.jpg)

The moraines west of the Moon Lake line are timbered: on the fetched land cover, 35–70% of those tiles are Trees. The ground rises about 6% to the west, steeper than a 4% logging grade, so **the line switches back**.

- **Moraine Spur** (`lgm1`, milestone `uw-log-moraine`, $500, after "Mountain Home - Lake Fork Mill"): leaves the Moon Lake line at mu km 15.24 (switch on `N-mu-fcfa-015239`, facing trains from Mountain Home). It climbs 2.7 km at 4%, from 2,330 m to 2,435 m, up a trough between the moraine ridges, with cuts and fills of 6 m at most. The **Moraine Spur Landing** sits on a stub at km 1.40, with the woods camp beside it: bunkhouses, cook house, office, filer's shed, horse barn and powder house. The line ends at **the switchback**: a 100 m level tail (`lgm1t`) for the engine and a few cars.
- **Ridge Switchback** (`lgm2`, `uw-log-ridge`, $500, after the Moraine Spur): from the switchback, back south along the next ridge, 1.0 km at 4% to 2,471 m. The **Ridge Landing** sits on a stub at km 0.75.
- Landings: 232,000 lb/day each (about five 49,500 lb log cars) into the Mountain Home mill, which saws 464,000 lb of logs into 364,000 lb of lumber.

## Hanna woods

![Hanna](hanna.jpg)

- **Hanna Draw** (`lgh1`, `uw-log-hanna`, after "Theodore - Hanna"): on from the end of track at Hanna (joined to `N-rv-adaa-075569`). It runs 2.6 km at 4% up the draw north of town, through the timbered slopes, from 2,063 m to 2,156 m, with cuts and fills under 4.5 m. The **Hanna Draw Landing** sits on a stub at km 1.70.
- **North Fork** (`lgh2`, `uw-log-northfork`, after Hanna Draw): 1.25 km on up the north fork's floor to 2,204 m, along the foot of the timbered escarpment. The **North Fork Landing** and the Hanna woods camp are at km 1.00. There's no switchback here: the escarpment rises about 200 m in 300 m, too steep even for one.
- Landings: 116,000 lb/day each into the Hanna mill (232,000 lb of logs giving 182,000 lb of lumber).
- 24 terrain tiles were fetched for the draw.

## The low-yield fan (stages 3 and 4, punchlist 66)

Added 2026-12-17 (author: "a fan of low-yield timber routes. Ideally not just one long stretch, but with some forks ... up to like six stages ... wherever, in the vicinity of the sawmill"). Short spurs into the nearest timber, each a $400 milestone after its parent, with an 80 m landing stub (a jammer and two cold decks, `lore/logging/landings.py`, `lt-<key>-*`). Each landing makes half an early landing's logs: 58,000 lb/day at Hanna, 116,000 at Mountain Home. The mills' formulas were raised to match (Hanna 348,000 lb of logs a day, Mountain Home 696,000).

| Line | Milestone | From | Length | Landing |
|---|---|---|---|---|
| `lgh3` | Mesa Spur (`uw-log-mesa`, after Hanna Draw) | rv km 72.30, the Tabiona Branch below Hanna | 1.3 km east and up into the pine woods on the mesa's flank, to 4.1% | Mesa Spur Landing, km 1.00 |
| `lgh4` | South Slope Spur (`uw-log-mesapoint`, after Hanna Draw) | rv km 73.30 | 1 km south-west, over the creek on a 50 m trestle, to the foot of the timbered slope | South Slope Landing, km 0.76 |
| `lgm3` | Upper Moraine (`uw-log-upmoraine`, after Moraine Spur) | the end of the switchback tail `lgm1t` | 0.83 km on up the trough, to 3.9% | Upper Moraine Landing, km 0.60 |
| `lgm4` | Ridge End (`uw-log-ridgeend`, after Ridge Switchback) | the end of `lgm2` | 0.53 km on south along the ridge, to 3.9% | Ridge End Landing, km 0.32 |

The Hanna pair was re-traced the same day (punchlist 73): the first traces (Mesa Spur and a Mesa Point fork off it) ran in open sage close to the main and each other. The Hanna woods were brought down instead: the fetched cover has pine woods on these slopes from about 2,050 m, now kept from 2,040 m in the district (`tools/desertify.py --upland-box`, `tools/build_terrain_args.py`), with the forest pines growing from 2,030 m (`desert.json`), and painted behind the four Hanna landings (`lore/logging/cover.json`). Cut and fill are under 3 m on Upper Moraine; Mesa Spur has up to 5.6 m of fill, the South Slope Spur up to 7 m at its creek trestle. Ridge End starts in the Ridge Switchback's own 9 m end cut. All stay on the live (trimmed) tiles: no fetch. The two junction switches off a through line (rv 72.30, `lgh3` 100 m) needed `switch_check.py --fix`. For the fix to reach, a branch's turnout curve must start at the switch (the second PI at the curve's tangent length), or the frog lands past the first segment.

**Routing:** `lore/logging/trace.py NAME --to X Z [--write]` replaces hand-laid PIs. It is a beam search on the pristine game ground: 20 m steps, curves no sharper than R 80, the rail following the ground but capped at 4%, cut and fill squared in the cost, 25 m off all other track. Its bends become the PIs for `locate_lines.py`. Tried and dropped: a spur south off the Moon Lake line at mu 14.75 (every trace looped back along the main or cut deep through the moraine ridges); the canyon into the mesa (its floor climbs ~10%). More stages, up to the author's six per district, can come the same way: the timber north-west of the switchback (past `lgm3`), and the mesa top at Hanna (2,150-2,200 m, needs a switchback).

## The network doubled (punchlist 78, 2026-12-17)

Author: "the log camps are still too close together here at Lake Fork, and the track is oddly jagged; the turns are sharp between straights", then "I'd like 2-3x as much logging track as there is now, with about 1.5x as many camps total, spread out". The table above is superseded by this one. In all, about 21.2 km of logging line (was 11.3 km) and 12 landings (was 8), six per district, each landing at the end of its line or on a stub in timber, 1-2.5 km from the next.

| Line | Milestone | From | Length, rail | Landing |
|---|---|---|---|---|
| `lgh1` | Hanna Draw (`uw-log-hanna`) | end of track at Hanna | 2.59 km, 2,063 -> 2,155 m | Hanna Draw Landing, stub at km 1.70 |
| `lgh2` | North Fork (`uw-log-northfork`) | end of `lgh1` | 2.17 km, -> 2,241 m (extended) | North Fork Landing, at the end |
| `lgh3` | Mesa Spur (`uw-log-mesa`) | rv km 72.30 | 2.23 km, 2,030 -> 2,070 m | Mesa Spur Landing, at the end |
| `lgh4` | South Slope Spur (`uw-log-mesapoint`) | rv km 73.30 | 1.72 km, -> 2,058 m | South Slope Landing, at the end |
| `lgh5` | Pine Bench (`uw-log-pinebench`, after South Slope) | end of `lgh4` | 1.90 km, -> 2,050 m | Pine Bench Landing, at the end |
| `lgh6` | Wolf Creek Spur (`uw-log-wolfcreek`, after Hanna Draw) | `lgh1` km 0.70 | 2.07 km, 2,090 -> 2,108 m | Wolf Creek Landing, at the end |
| `lgm1` | Moraine Spur (`uw-log-moraine`) | mu km 15.24 | 2.68 km, 2,330 -> 2,435 m | Moraine Spur Landing, stub at km 1.40 |
| `lgm2` | Ridge Switchback (`uw-log-ridge`) | the switchback at the end of `lgm1` | 0.98 km, -> 2,471 m | Ridge Landing, stub at km 0.75 |
| `lgm3` | Upper Moraine (`uw-log-upmoraine`) | end of the tail `lgm1t` | 0.95 km, -> 2,455 m | Upper Moraine Landing, at the end |
| `lgm4` | Ridge End (`uw-log-ridgeend`) | end of `lgm2` | 1.47 km, -> 2,448 m | Ridge End Landing, at the end |
| `lgm5` | Brown Duck Spur (`uw-log-brownduck`, after Moraine Spur) | mu km 18.75 | 1.32 km, 2,343 -> 2,331 m | Brown Duck Landing, at the end |
| `lgm6` | Yellowstone Spur (`uw-log-yellowstone`, after Moraine Spur) | mu km 17.25 | 1.04 km, 2,332 -> 2,324 m | Yellowstone Landing, at the end |

- **Smooth curves:** `lore/logging/smooth.py` drops PIs that bend under 0.5 deg and gives each remaining bend the largest radius its neighbours allow (R 80-400), so the lines flow instead of R 80 kinks between straights. All lines went through it; the new ones were traced with `trace.py --rmin 100 --eps 20`, which calls it.
- **Landings at the ends:** an end landing's stub switches off about 130 m before the end of the line and runs beside it to its end, so no line runs on past its camp.
- **Decks at track level:** `landings.py` and the towns' camp props stand the decks and jammer at the stub's formation (rail - 0.45 m), and their foundation masks flatten the ground to it, not on the hillside above.
- The mills saw a third more (Hanna 464,000 lb of logs a day, Mountain Home 928,000) to take the new landings (58,000 lb at Hanna, 116,000 at Lake Fork each).
- Three terrain tiles were fetched for it: (-116, 48) by Wolf Creek, and (-117, 39) and (-116, 38) by Pine Bench, which were never fetched and left holes beside the South Slope Spur.
- Junction switches: each branch takes the parent's profile through the frog (`switch_check.py --fix`) and then an even grade to its own over 100-350 m.
- Forest painted behind six Hanna landings and two Lake Fork ones (`cover.json`).

## The mills (as Whittier)

Author, 2026-12-14: the mills run like the base game's Whittier mill. Each is on contract and saws only the captive logs its own landings send. The landings order no empties and send no waybills; the log cars' auto destination is the mill's log unloader. A formula at Whittier's ratio turns logs into lumber, which ships out on the contract. There's no baseline production and no supplies, so **no mill service until the logging is built**. The mill, its house track and its buildings (`lt-mthm-*`, `lt-hnm-*`) come with the first logging milestone of each district (Moraine Spur, Hanna Draw), not with the branch stage. The player brings log cars to the landings, as at Walker.

## Forest

The map's desert pass (`tools/desertify.py`) used to turn every upland Tree into shrub, so the woods had no trees in game. Now `--upland 2250` keeps Trees at 2,250 m and higher as montane forest (`tools/build_terrain_args.py`, shared by the full build and the new incremental `tools/build_terrain_tiles.py`). The 103 tiles around both districts have been rebuilt; the rest of the high country (the Uinta front, Grasshopper Flat, the summits) gets it at the next full build.

**Still needed: conifers.** desert.json lets only beeches grow on Trees (the cottonwood stand-ins), and the game's altitude bands can't tell our lowland from our high country (all bands end below 940 m). Asked of the code side: a per-species height ramp in desert.json, so firs and forest pines grow only above about 2,200 m and the beeches only below.

## Props

Western Structures `ws-logging-deck` (a cold deck of 10 m pine logs) and `ws-logging-jammer` (a guyed gin pole with its steam donkey on a sled), from `blender/logcamp.py`, with Poly Haven `pine_bark`. The camp buildings are the WP&Y set and base-game sheds (`lore/linetowns/towns.py`, `lt-lgml`, `lt-lgmu`, `lt-lghl`, `lt-lghu`).

## Tools

- `lore/logging/lines.json`: each line's PIs (hand-laid from a fixed-grade trace), ruling grade and start height.
- `lore/logging/locate_lines.py NAME`: hand.py, then locate.py on game ground (sliding the PIs if `steps`), giving `lines/NAME.json` for `tools/mainline_to_map.py --line ... --tag NAME --join-start`. A line that starts at another's end must start on that line's **last node** (not its last survey point, which can be a few metres past it).
- `tools/switch_check.py` after joining a line (`--join-start`): the game lays out a switch only if the two legs' rails meet within 2 cm in height at the frog, so a branch climbing off a falling main fails ("Switch tracks do not intersect" in the log; the Moraine Spur and Ridge Switchback switches, 2026-12-15). `--fix NODE LEG` splits the branch's first segment 24 m out, matching the other leg's profile through the frog.
- `lore/logging/trace.py NAME --to X Z [--via X Z ...] [--rmin 100] [--eps 20] [--ignore PREFIX] [--write]`: `--via` routes through waypoints in order, `--rmin` the sharpest curve, `--eps` the simplification tolerance (m) before smoothing, `--ignore` track it may run near (the line's own old track always is).
- `lore/logging/smooth.py NAME... [--from-located] [--rmin --rmax --tail] [--write]`: the curve fit above, for existing lines.
- `tools/split_curves.py` names a split node after its own line's station (a junction node from another line has that line's station, which put the split node out of order for `siding_to_map.py`).
- Landings: `tools/siding_to_map.py --line <tag> --km A B --stub a --stub-length 80 --radius 50 --offset 5`. Industries: `tools/industry_to_map.py --site lgm|lgh`.

## Open

- Conifers (above).
- Pulpwood: the base game loads it too, but it isn't of the era. Left out.
- More extensions later: Hanna's West Fork valley (flat, 7 km, needs a fetch), and the Lake Fork drainage east of the Moon Lake line.
