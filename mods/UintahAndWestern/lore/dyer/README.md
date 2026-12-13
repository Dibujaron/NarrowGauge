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

## Industry

`industries.json` → `tools/industry_to_map.py --site dy` (spans given by plan track and metres along it; the tool finds the segments). In the `uw-tp-dyer` area.

`uw-dyer-mine`, **Mount Royal Copper Co.**, under contract (rates from progression.md: 4,600,000 lb/day of `rr/copper-ore` at T5, 91,000 of `rr/mining-supplies` in):
- **Ore bins** (`IndustryLoader`, any ore hopper `HM*`), the whole ore track from 35 m to the stub end (~183 m, about 13 hoppers). **Captive** (author, 2026-12-12), as the base game's logs: hoppers load where they stand and are left without a waybill (`orderAwayLoaded` and `orderEmpties` off). The interchange never sees ore. Each hopper's **auto destinations** route it: loaded to the Mount Royal smelter at Wellington, empty back to these bins. The smelter pays for both legs by distance. Until 2026-12-12 this was a `TeleportLoadingIndustry` as at the base game's Alarka mines, which waybills every load to an interchange.
- **Supply house** (`IndustryUnloader`, boxcars `XM`) on the supplies track.
- A new game starts the mine on a **tier 1 contract** (`src/Progression.cs`, StartContracts): about 4 cars a day.
- Ore goes to the smelter at Wellington ([`../wellington/README.md`](../wellington/README.md#the-smelter-on-the-bluff-2026-12-12)); mining supplies still come through the interchange.

## Scenery (2026-12-13)

`scenery.py` → Map.json objects `dy-*` (folder Fdy); models from Western Structures (`blender/dyer.py`). Not yet seen in game. The camp ("Camp Misery") is the line towns' (`lore/linetowns`, `lt-dy-*`).

- **Concentrator** (`ws-dyer-mill`), at s 160 of the ore track, inside the bins' span: a gravity mill stepping up the hill from timber loading bins over the ore track (a chute per pocket, lips 4.75 m above the rail and 0.85 m off centre) through four shed-roofed tiers to the crusher head house, with an aerial-tram terminal on top (the rope to the mine goes off up the mountain) and a boiler stack. Tier floors were fitted to the ground here; each tier's front lands within 0.3 m of it. About 70 m up the hill and 38 m high.
- **Supply house** (`ws-dyer-supply`), mid-span on the supplies track: two storeys against the cut, a dock at car-floor height, the upper floor level with the hill behind.
- **Mine portal** (`ws-dyer-portal`), at the plan's portal spot, 8 m above the tracks north-west of the ore track's end: a stone collar facing downhill, a mine-car trestle out to an ore house.
- No terrain edits: the walls and footings run 7 m below the floors and the slope buries them.

## Open

- Check in game: the bins clear a loaded hopper on the ore track, nothing floats or pokes through the hill, the portal's headwall reads on the slope.
- Not yet seen in game: the track, the carve, the spans, the starting contract.
- Water for engines at the top of the climb (punchlist item 14).
