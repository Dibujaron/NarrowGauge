# Nine Mile gravel pit

The road's ballast pit, in Nine Mile Canyon between the two climbs (lore/nine-mile-route.md, lore/progression.md). Sited 2026-12-12.

## Site

Game km 56.2-56.7, left of the main (west, facing up-km), across from the Sheep Canyon siding (right, a milestone). The main runs dead straight here at bearing 19.3 deg. The Sheep Canyon side canyon opens to the west and spreads a gravel apron ~200 m wide that rises gently away from the line, up to 16 m over it at the canyon mouth. The alternatives looked at: the bench at km 50.5-50.8 (wide and flat, but no siding near), and Minnie Maud (the town and stock-pen site).

## Track

`plan.py` → `plan.json` → `tools/yard_to_map.py --site nm` (ids `N-yd-nm-*`, `S-yd-nm-*`; rail `lore/terrain-survey/rail-yd-nm-*.npy`, carved with `roadbed.py --only 'rail-yd-nm-*'`). After the base game's Rock Products pit at Dillsboro (author, 2026-12-12: a fan of loading tracks and a runaround), at about half its size.

- **Pit lead**: the switch is the main's own node `N-ml-f589-056176`, a through node that gets a third segment (as siding_to_map's switches do), facing trains from Wellington. It swings away from the main to run north across the apron. Its heights come from a profile: from the switch up 0.8 m to the bench, then level.
- **Runaround**, between the lead and the main, ~125 m switch to switch: for a train up from Wellington with the engine ahead. A train from Myton backs in. Once the Sheep Canyon siding is built, it works as a runaround too.
- **Ladder** and **four loading tracks** splaying out at one line across them (each bends 6 deg more than the last), ending at ~390 m along the lead, short of the wall at the foot of the spur north of the canyon mouth (2026-12-13, author: they ran into the wall and the bench cut it; the ladder moved 35 m back, the tracks kept their lengths). Track 4 is the company's own. The switch on the main: the lead's first node is set to the main's grade so the frog meets in 3D (the game's check, 2 cm; the first lay missed by 6.6 cm and the switch failed in game).

## The pit

`plan.json`'s `pit` → `tools/pit_dig.py --plan lore/ninemile/plan.json --write`, into the pre-carve tiles (then yard_to_map and roadbed; `tools/build_world_terrain.py` does it on a rebuild). Author, 2026-12-12: "a big pit in the terrain ... it looks cool at Dillsboro"; 2026-12-13: bigger, into the canyon behind, tiers as if dug unevenly at different times, and equipment.

- **Track bench**: level, ~0.8 m over the switch's ground, out to 14 m from the tracks; its faces in 4 m lifts.
- **Old hole**, the first worked: 8 m below the bench, ~0.8 ha in the canyon mouth's apron beside the fan; faces in 6 m lifts with 4 m ledges.
- **Middle tier**, 3 m below the bench, on the apron north-west of the hole, 4 m lifts with wide ledges.
- **Upper tier**, the newest, 14 m above the bench, cut into the Sheep Canyon floor itself, where the faces are tallest (7 m lifts).
- Faces at 1.5:1 between ledges; above 22 m over a floor a 3:1 highwall up to the hill (pit_dig `steps`, `top`).
- **Ramp roads**: bench down to the hole (~75 m, 11%), hole up to the middle tier, middle up to the upper tier.
- ~860k m3 dug, cuts up to 50 m at the canyon end. Dirt on floors and ramps, Bare on the faces.
- pit_dig keeps the undug tiles in `<precarve>/_pit-base/` and always digs from them, so it can be rerun.

## Scenery

`scenery.py --write` → Map.json objects `nm-*` (folder Fnm), open from the start. The base game's stone hopper as the loading bin astride the lead's end (the trucks tip into it from the bench), dump trucks at the ramp, in the hole and on the middle tier, portable conveyors at the faces, the truck scale and pit office (linemen's tool shed) at the ramp head, RTM gravel piles, the Rex tractor on the upper tier, and the WP&Y section house at the camp. Each prop is snapped to level ground on its floor, at least 6-10 m from any track. No steam shovel exists in the base game or RTM.

## Industry

`industries.json` → `tools/industry_to_map.py --site nm`, in its own area `uw-ninemile-pit` (made from `areaDef`).

`uw-ninemile-pit`, **Nine Mile Gravel Pit**, under contract:
- **Ballast** (`IndustryLoader`, `rr/ballast`, hoppers and gondolas) on tracks 1-3: 750,000 lb/day at T5 (progression.md). Loads are ordered away, so what the road doesn't take sells outside, over the Wellington interchange, as Dillsboro's does.
- **MoW ballast** (`InterchangedIndustryLoader`, ledger MaintenanceOfWay) on track 4, as at the Wellington dock: the milestones' ballast, near the line.

## Open

- Concrete, as Dillsboro sells: the game's load id isn't known here.
- Not yet seen in game: the switch on the main, the spans, MoW ballast at a non-interchange industry, the contract.
