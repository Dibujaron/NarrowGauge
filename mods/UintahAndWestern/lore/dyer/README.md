# Dyer

The top of the Vernal Subdivision: Mount Royal Copper's mine and concentrator, about 2,980 m up the Uinta front. The road exists for its ore (lore/premise.md, lore/progression.md).

![plan](plan-overview.jpg)

## Track (2026-12-12)

`plan.py` → `plan.json` → `tools/yard_to_map.py --site dy` (ids `N-yd-dy-*`, `S-yd-dy-*`; rail `lore/terrain-survey/rail-yd-dy-*.npy`, carved with `roadbed.py --only 'rail-yd-dy-*'`).

- **Site.** The line (vu) ends at `N-vu-a5a3-076738` on a ~33% side hill falling north-east into a deep draw; straight ahead the ground rises ~20%. The terminal runs on from the end along the rail-height contour: 80 m straight, 10° right, 70 m, 30° right, then a 350 m straight heading 347°. The alignment came from a small grid search against the pre-carve ground (within ~5 m of the rail along the main and the tracks beside it). Turning straight onto the contour (330°) crossed the head of the draw on 20 m fills.
- **Grades.** yard_to_map follows the ground smoothed over 400 m at this site (120 m elsewhere): the yard tracks are under 1%, and the tail eases off the line's 1.6% climb at up to 1.7%.
- **Runaround**, downhill side: ~250 m switch to switch, with a 75 m tail beyond the far switch for the engine.
- **Mine ladder**, uphill side, facing trains from Vernal: the **ore track** (~220 m stub) and the **supplies track** (~95 m stub). Switches sit midway between the main's 50 m nodes: a diverging leg needs ~19 m of segment to reach 1.435 m apart at R 120.
- Earthwork: about 31k m³ of cut (into the hill under the concentrator) and 11k m³ of fill.
- **Turntable** (2026-12-14, punchlist "Turning at Dyer"): the game's one turntable model is a 30 m table, so it needs a 32 m pad. Surveyed for a level pad at rail height: past the tail or anywhere on the downhill side it lands in the draw (5-11k m³ of fill); uphill of the yard it cuts 4-8k m³; uphill of the line's end, 21 m off and just short of it, it costs ~0.3k m³ of cut and 1k of fill. So it stands there, beside the last of the Vernal Sub, on a stub (`Turntable track`, R 40) trailing off the terminal's first straight at 70 m: the engine cuts off, runs back down the main, through the switch and onto the table, one track, turned end for end. The pad is `plan.json` "pit" (`tools/pit_dig.py --plan lore/dyer/plan.json`, pre-carve tile 083_120): level 0.6 m under the rim, cut uphill, filled downhill at the angle of repose. Rerun pit_dig if the table moves.
- **Turntable moved 2026-12-14** (punchlist 42: it buried the main). The game's turntable prefab carries an "Outer Mask" (sharedassets5, `30m Turntable`): the ground is set to rim − 0.25 m out to 17 m from the centre and blended over 12 m more, to 29 m, after the track roadbed. The main passed 21 m from the centre and ~0.7 m under the rim, so the game raised the ground over its rails. Now `TT_OFF` −32: the table's centre is 32 m off the main (outside the 29 m), rim 2981.99, pad re-dug (3k m³ cut, up to 9 m into the hill; tiles 083_120 and 084_120), Dyer re-carved. Keep any track not at rim height more than ~31 m from a turntable's centre. The pit model itself reaches 18.3 m; `tools/scenery.py` now counts turntable pits as track, so props keep clear (a miner's cabin landed in the moved pit; the camp was re-placed).

## Mine line (2 ft, 2026-12-14)

`mineline.py` → `mineline.json` → `tools/yard_to_map.py --site dm` (ids `N-yd-dm-*`, `S-yd-dm-*`, carved with `roadbed.py --only 'rail-yd-dm-*'`). Real 2 ft game track (as the smelter's slag line: ties 0.85 m apart, no ballast) for Industrial Railways mine cars, standing alone, its own site so it never renumbers Dyer's ids.

- Ore enters a gravity mill at the top, so the line runs level with the **crusher head house's floor**, 18.6 m above the ore track. That contour runs north-west from the head house 55-65 m up the hill. From a door in the head house's north-west gable: 20 m straight, 10° left, 60 m along the contour, 60° left at R 25 into the hill, then 10 m in a portal cut to the **adit**. 127 m, level, within ±0.5 m of the ground to the portal cut (from a small search over the pre-carve ground).
- The adit's collar (`ws-dyer-portal`) moved from the old plan spot to the line's end, facing down it. The model's own trestle, track and ore house are gone. `rail_trim` in yard_to_map's `dm` site stops the rail file 1 m short of the end, so roadbed.py's bench doesn't run on past the collar and the hill rises behind it.
- **Portal house** (2026-12-15, author: the open collar stood as a wall in a crater, because the cut ran on past it; "model the adit entrance as more of a deeper building ... with bents inside", the bumper out of sight). `ws-dyer-portal` is now a timber portal house, 6 m by 14 m, in the end of the portal cut. Its doors stand open over the line and bents run every 2 m inside. At the back, a lagged bulkhead holds the adit's timber set, with a matte-dark pocket 2.8 m deep behind it. The track runs 4 m past the cut's end (`mineline.py` `ADIT`), 13 m inside the house; the bumper is 2.2 m into the pocket (`BULKHEAD`, the prop's origin). `rail_trim` 2.1 m. A **pad** in `roadbed.py` (`lore/terrain-survey/pads.json`, written by `scenery.py --write`) makes the footprint a flat floor 0.30 m under the rail and puts the hill back at the house's back and sides at a 4:1 face. The cut runs out of the doors as cut. The line's ballast is `minimal` (author: slight ballast, the lowest setting above none).
- **Into the buildings** (2026-12-14, punchlist 44): the track runs 5 m into the head house through an open door (`ws-dyer-mill`'s 6 m vestibule, plank floor) and 2.5 m on into the adit past the collar's face (`ws-dyer-portal`: open 2.7 m deep, timber sets fading into a dark back). `mineline.py` `INSIDE`, `ADIT`; the portal stays at the collar's face (mineline.json `portal`). `rail_trim` is 0.5 m now, so the carve's flat bench reaches the track's end inside the adit and the hill rises behind the adit's back wall.
- **Ties showing** (2026-12-14, punchlist 43): the game raises the ground under all track to 0.217 m under the rail and 2 ft ties stand only ~3 cm over it, so they were buried. The line is in `noroadbed.json` (no game roadbed, `src/NoRoadbed.cs`) and `roadbed.py` carves it 0.30 m under the rail (`BELOW`), just under the ties.
- The mill's aerial-tram terminal is gone (it read as a broken deck with no rope or towers); the line comes in at its place.

## Industry

`industries.json` → `tools/industry_to_map.py --site dy` (spans given by plan track and metres along it; the tool finds the segments). In the `uw-tp-dyer` area.

`uw-dyer-mine`, **Mount Royal Copper Co.**, under contract (rates from progression.md: 4,600,000 lb/day of `rr/copper-ore` at T5, 91,000 of `rr/mining-supplies` in):
- **Ore bins** (`TeleportLoadingIndustry`, as the base game's Alarka mines; since 2026-12-20, author, playthrough 1). Empties are left past the bins, on the empties span at the stub end (s 176.5-222, about four cars). The mine crew (offstage) takes the one nearest the bins through them every 10 minutes, and it comes out loaded on the switch side of the bins, on the loads span (s 35-138, up to nine cars), to wait for pickup. Keep the bins clear of cars and the engine off the loads span while it works. Takes the 35 ft ore gondola (GBO) and, as an upgrade and for old saves, the ore hopper (HM, HMA). Captive: each car's auto destinations take it loaded to the Mount Royal smelter at Wellington and empty back here. Full notes in the `_doc` of `industries.json`. From 2026-12-12 to 2026-12-20 it was an `IndustryLoader` that loaded hoppers where they stood under the bins.
- **Supply house** (`IndustryUnloader`, boxcars `XM`) on the supplies track.
- A new game starts the mine on a **tier 1 contract** (`src/Progression.cs`, StartContracts): about 4 cars a day.
- Ore goes to the smelter at Wellington ([`../wellington/README.md`](../wellington/README.md#the-smelter-on-the-bluff-2026-12-12)); mining supplies still come through the interchange.

## Scenery (2026-12-13)

`scenery.py` → Map.json objects `dy-*` (folder Fdy); models from Western Structures (`blender/dyer.py`). Not yet seen in game. The camp ("Camp Misery") is the line towns' (`lore/linetowns`, `lt-dy-*`).

- **Concentrator** (`ws-dyer-mill`), at s 160 of the ore track, inside the bins' span: a gravity mill stepping up the hill from timber loading bins over the ore track (a chute per pocket, lips 4.75 m above the rail and 0.85 m off centre) through four shed-roofed tiers to the crusher head house, where the 2 ft mine line comes in through its north-west gable (the aerial-tram terminal was taken off 2026-12-14), and a boiler stack. Tier floors were fitted to the ground here; each tier's front lands within 0.3 m of it. About 70 m up the hill and 38 m high.
- **Supply house** (`ws-dyer-supply`), mid-span on the supplies track: two storeys against the cut, a dock at car-floor height, the upper floor level with the hill behind.
- **Mine portal** (`ws-dyer-portal`), at the 2 ft mine line's end, ~18.6 m above the ore track: a stone collar in a short portal cut (see Mine line).
- No terrain edits: the walls and footings run 7 m below the floors and the slope buries them.

## Open

- Check in game: the bins clear a loaded hopper on the ore track, nothing floats or pokes through the hill.
- Check in game (2026-12-14): the mine line, its gable door, the portal in its cut (the collar may stand a few metres proud of the slope right behind it: the hill is +1 m at the collar's back, +4.6 m 6 m in), and an Industrial Railways engine and mine cars on the R 25 curve. The turntable: an engine runs off the main onto it and turns.
- Not yet seen in game: the track, the carve, the spans, the starting contract.
- Water for engines at the top of the climb (punchlist item 14).
