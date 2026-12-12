# Nine Mile gravel pit

The road's ballast pit, in Nine Mile Canyon between the two climbs (lore/nine-mile-route.md, lore/progression.md). Sited 2026-12-12.

## Site

Game km 56.2-56.7, left of the main (west, facing up-km), across from the Sheep Canyon siding (right, a milestone). The main runs dead straight here at bearing 19.3 deg. The Sheep Canyon side canyon opens to the west and spreads a gravel apron ~200 m wide that rises gently away from the line, up to 16 m over it at the canyon mouth. The alternatives looked at: the bench at km 50.5-50.8 (wide and flat, but no siding near), and Minnie Maud (the town and stock-pen site).

## Track

`plan.py` → `plan.json` → `tools/yard_to_map.py --site nm` (ids `N-yd-nm-*`, `S-yd-nm-*`; rail `lore/terrain-survey/rail-yd-nm-*.npy`, carved with `roadbed.py --only 'rail-yd-nm-*'`). After the base game's Rock Products pit at Dillsboro (author, 2026-12-12: a fan of loading tracks and a runaround), at about half its size.

- **Pit lead**: the switch is the main's own node `N-ml-f589-056176`, a through node that gets a third segment (as siding_to_map's switches do), facing trains from Wellington. It swings away from the main to run north across the apron. Its heights come from a profile: from the switch up 0.8 m to the bench, then level.
- **Runaround**, between the lead and the main, ~145 m switch to switch: for a train up from Wellington with the engine ahead. A train from Myton backs in. Once the Sheep Canyon siding is built, it works as a runaround too.
- **Ladder** and **four loading tracks** splaying out at one line across them (each bends 6 deg more than the last) into the pit face at the foot of the spur north of the canyon mouth. Track 4 is the company's own.

## The pit

`plan.json`'s `pit` → `tools/pit_dig.py --plan lore/ninemile/plan.json --write`, into the pre-carve tiles (then yard_to_map and roadbed). Author, 2026-12-12: "a big pit in the terrain ... it looks cool at Dillsboro", with "a road or ramp heading down into it from the fan of tracks".

- **Track bench**: level, ~0.8 m over the switch's ground, out to 30 m from the tracks (where the natural ground is within 12 m of it).
- **The pit**: ~0.7 ha, 8 m below the bench, in the canyon mouth's apron beside the fan; its west and north faces stand 18-24 m (1.5:1, dug no higher than 20 m over a floor, fading out above).
- **Ramp road**, 8 m wide, ~90 m at ~9%, down the pit's east wall from the tipple end of the bench.
- ~290k m3 dug. Dirt on floors and ramp, Bare on the faces.
- pit_dig keeps the undug tiles in `<precarve>/_pit-base/` and always digs from them, so it can be rerun. A fresh pre-carve set from `tools/build_terrain.py` has no pit: run pit_dig again after it (not yet a pass in build_terrain).

## Industry

`industries.json` → `tools/industry_to_map.py --site nm`, in its own area `uw-ninemile-pit` (made from `areaDef`).

`uw-ninemile-pit`, **Nine Mile Gravel Pit**, under contract:
- **Ballast** (`IndustryLoader`, `rr/ballast`, hoppers and gondolas) on tracks 1-3: 750,000 lb/day at T5 (progression.md). Loads are ordered away, so what the road doesn't take sells outside, over the Wellington interchange, as Dillsboro's does.
- **MoW ballast** (`InterchangedIndustryLoader`, ledger MaintenanceOfWay) on track 4, as at the Wellington dock: the milestones' ballast, near the line.

## Open

- Concrete, as Dillsboro sells: the game's load id isn't known here.
- Not yet seen in game: the switch on the main, the spans, MoW ballast at a non-interchange industry, the contract.
- Scenery: tipple and screens over tracks 2-4, the camp and section house (between the runaround and the main), wagons and a steam shovel in the pit. Placeholders: `features` in `plan.json`.
