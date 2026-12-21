# Stable ids (punchlist item 19)

Drafted 2026-12-13 for the beta release. A save stores cars by **track segment id**, industries and contracts by **industry id**, and milestones by **milestone / track-group id**. Any of these that change between versions breaks a save: cars on a vanished segment are lost or thrown off, a renamed industry loses its contract, a renamed milestone shows as unbuilt again.

## What a save leans on, and how each is made

| Ids | Made by | Stable across re-runs? |
|---|---|---|
| Main and branch track `S-ml-*`, `S-vs-*`, `S-vu-*`, `S-rv-*`, `S-mh-*`, `S-mu-*` (nodes `N-<tag>-<hash>-<station>`) | `mainline_to_map.py` | **Yes, as long as the line keeps its stations.** Ids come from the station (metres along the line). Moving the line renumbers everything past the change, unless the line file's km is the map station: branches/vernal-hi.json since the Grasshopper Flat relocation (2026-12-20), where `mainline_to_map.py --station km` (chosen by itself from the file's params.hybrid) lays nodes and ids on the km, so the ids past the window stay. |
| Sidings and house tracks `S-sd-<name>-<hash>-<n>` | `siding_to_map.py` | Yes, if re-laid with the same name and the same switch nodes. Re-laying at a different km changes the hash. |
| Yards and spurs `S-yd-<site>-*` (Wellington, Myton, smelter, Dyer, Dyer mine line, Nine Mile, coal mine) | `yard_to_map.py` | **Yes, since 2026-12-14**, where the track stays put: a re-run keeps the id of every node within 0.5 m of one of the site's nodes already in the map, and of every segment between the same two nodes; new or moved track gets fresh ids numbered past the highest. (Before, ids came from the node's index, so adding one track renumbered the rest of the site.) `--renumber` brings back the old all-fresh numbering: don't use it after release. |
| Industries `uw-*` (34 on 2026-12-13) and areas `uw-tp-*`, `uw-*` | the `lore/<site>/industries.json` files, `places_to_map.py`, `stations_to_map.py`, `service_to_map.py` | Yes: hand-named. |
| Milestones and track groups: `uw-tabiona-1/2`, `uw-mtnhome-1/2`, `uw-coal-mine`, `uw-sd-<siding>`, `uw-diesel-wellington`, `uw-diesel-myton`; features `uw-sd-<name>-works`, `uw-coal-mine-works` | `src/Progression.cs` | Yes: hand-named. A siding's group id is its siding name. |
| Stations `wellington` … `dyer`, timetable lines | `lore/stations.json` | Yes. |
| Loads `dibujaron/uw-gilsonite`, `uw-wool`, `uw-livestock` | `Definitions.json` | Yes. A car loaded with one keeps the id in the save. |

## Before the release

- [x] ~~Freeze the yards~~: `yard_to_map.py` keeps ids (2026-12-14, above). A track that moves still gets new ids, so after release say in the notes when one does ("cars standing on the Myton elevator track may be lost").
- [ ] Don't rename an industry, area, milestone or siding once the beta is out. Retire an id instead of reusing it for something else.
- [ ] Try it: an old save on a new build with one new siding and one renamed milestone (the punchlist's "Old saves" check).
- [ ] Release notes: "Beta saves should carry over between beta versions; if a yard is rebuilt, the notes will say so. Starting a new game is safest after a big update."
