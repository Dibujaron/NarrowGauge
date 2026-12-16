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

- **Moraine Spur** (`lgm1`, milestone `uw-log-moraine`, $500, after "Mountain Home - Moon Lake"): leaves the Moon Lake line at mu km 15.24 (switch on `N-mu-fcfa-015239`, facing trains from Mountain Home). It climbs 2.7 km at 4%, from 2,330 m to 2,435 m, up a trough between the moraine ridges, with cuts and fills of 6 m at most. The **Moraine Spur Landing** sits on a stub at km 1.40, with the woods camp beside it: bunkhouses, cook house, office, filer's shed, horse barn and powder house. The line ends at **the switchback**: a 100 m level tail (`lgm1t`) for the engine and a few cars.
- **Ridge Switchback** (`lgm2`, `uw-log-ridge`, $500, after the Moraine Spur): from the switchback, back south along the next ridge, 1.0 km at 4% to 2,471 m. The **Ridge Landing** sits on a stub at km 0.75.
- Landings: 232,000 lb/day each (about five 49,500 lb log cars) into the Mountain Home mill, which saws 464,000 lb of logs into 364,000 lb of lumber.

## Hanna woods

![Hanna](hanna.jpg)

- **Hanna Draw** (`lgh1`, `uw-log-hanna`, after "Theodore - Hanna"): on from the end of track at Hanna (joined to `N-rv-adaa-075569`). It runs 2.6 km at 4% up the draw north of town, through the timbered slopes, from 2,063 m to 2,156 m, with cuts and fills under 4.5 m. The **Hanna Draw Landing** sits on a stub at km 1.70.
- **North Fork** (`lgh2`, `uw-log-northfork`, after Hanna Draw): 1.25 km on up the north fork's floor to 2,204 m, along the foot of the timbered escarpment. The **North Fork Landing** and the Hanna woods camp are at km 1.00. There's no switchback here: the escarpment rises about 200 m in 300 m, too steep even for one.
- Landings: 116,000 lb/day each into the Hanna mill (232,000 lb of logs giving 182,000 lb of lumber).
- 24 terrain tiles were fetched for the draw.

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
- Landings: `tools/siding_to_map.py --line <tag> --km A B --stub a --stub-length 80 --radius 50 --offset 5`. Industries: `tools/industry_to_map.py --site lgm|lgh`.

## Open

- Conifers (above).
- Pulpwood: the base game loads it too, but it isn't of the era. Left out.
- More extensions later: Hanna's West Fork valley (flat, 7 km, needs a fetch), and the Lake Fork drainage east of the Moon Lake line.
