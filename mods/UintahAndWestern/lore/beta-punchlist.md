# Beta punchlist

Status: drawn up 2026-12-12 with the author. Goal: a **minimal, fully playable beta** of the U&W map.

Starting point (checked 2026-12-12): track runs through, and the auto engineer finds a route Myton – Wellington. `Data/Map.json` has 19 teleport areas, Wellington to Moon Lake, and **no industries at all**. Wellington and Myton have their towns. So most of the beta is turning places that exist into places that do something.

Related: [`progression.md`](progression.md) (rates, milestones), [`buildings.md`](buildings.md) (sources, scenery to-do), [`branches.md`](branches.md), [`wellington/`](wellington/README.md), [`myton/`](myton/README.md).

## Order

1. **Progression test first** (item 9). It decides the starting state, and whether item 10 can be done at all.
2. **One complete ore cycle**: items 11, 5, 7, 14 and the starting fleet. Enough to run Dyer to the smelter and back.
3. The rest of the industries and the towns.
4. Playtest (item 21).
5. Release (item 20).
6. Item 10 last, if item 9 allows it.

## Check in game

Things built but not yet seen in game, gathered from the items below (2026-12-13). Tick one here once it has been seen working; if it hasn't, note what went wrong in its item below.

**Finishing a milestone without waiting** (decompile, `UI.Console.Commands.ProgressionCommand`): in the game console, `/progression list` shows the milestones you can start (identifier and title); `/progression advance <id>` starts one if it isn't started (with no charge) and finishes it at once (`TrackConstructionMilestone.DebugAdvance` marks every construction segment complete). Its prerequisites must be complete first. Our ids: `uw-coal-mine`; `uw-tabiona-1`, `uw-tabiona-2`, `uw-mtnhome-1`, `uw-mtnhome-2`; `uw-sd-<name>` for the sidings (the extensions too; `/progression list` shows the exact ones).

- [ ] **New game setup**: starting fleet still at Myton and Wellington; the Kitbash-disabled fallback (item 9): cars left out, their price added to the balance, the console note.
- [ ] **Hidden at the start**: branches, siding extensions, milestone sidings, the coal mine spur; each one shows and works once advanced (item 9).
- [ ] **One milestone built by MoW the slow way**, at least once: the coal mine (short) and one branch stage (how long 25–47 km takes).
- [ ] **Starting sidings**: the four doubling sidings' switches and carve (item 9).
- [ ] **Milestone sidings**: a few of the 18, and their carve (item 9).
- [ ] **Dyer** (item 11): terminal tracks, carve, an empty hopper loaded where it stands on the ore track, the contract.
- [ ] **Smelter** (item 5): Smelter Jct switch, the Rio Grande siding's switches, spur and run-around, carve; a hopper loaded at Dyer goes by its auto destination to the smelter and back, and is paid for.
- [ ] **Wellington interchange** (item 7): MoW ballast, rails and ties for sale on the General Transfer Dock.
- [ ] **Myton and Vernal industries** (item 2): flour mill, lumber and coal, freight houses, Ashley Valley Farm Supply, the Vernal house track; the contracts.
- [ ] **Nine Mile gravel pit** (item 2; km 56.2, across from the Sheep Canyon siding): the switch on the main (a through node), the lead, runaround and four-track fan on their bench; the spans; ballast loading on tracks 1-3 and MoW ballast bought on track 4; loads not taken by the road ordered away over the Wellington interchange; the contract. Rebuilt 2026-12-13: tracks end short of the wall; three tiers up Sheep Canyon with benched faces and ramps between; equipment (loading bin over the lead's end, trucks, conveyors, scale and office, piles, tractor, section house). Check: the switch builds now (it failed in game before), the pit reads as big and worked unevenly, the ramps look drivable, the props sit on their floors (none floating, none sunk), the loading bin clears cars on track 2. Reworked again 2026-12-13, after the first look: the bench is raised 3 m, so it no longer sits in a trench; the ramp road runs onto the bench; the hopper stands over the lead and track 2, which are now parallel 5.2 m apart. Check: cars pass under both bays of the hopper, the road meets the bench, and the switch on the main still builds.
- [ ] **Terrain rebuilt in full** (2026-12-13, `tools/build_world_terrain.py`): a full carve now leaves the ground open under every trestle span. Before, 33 tiles still had fill under spans from before they were flagged, up to 13 m (worst: Vernal–Dyer line `vu` km 60.5 and 74.9, Vernal Sub km 48.2, main km 42.6). Check that those trestles look right over the open ground, with no gaps or floating bents.
- [ ] **Tavaputs No. 2, the Soldier Creek coal mine** (item 4): spur hidden at the start, the milestone, the industry and buildings appearing on completion, cars loading at the tipple, empties dropped through it on the 2.5%, the supply house's boxcars, the main-line switch (0.6 cm at the frog in 3D).
- [ ] **Engine service** (item 14): water towers and coaling towers take water and coal; one tower's side checked.
- [ ] **Stations** (item 15): a depot with no components accepted; passengers at the ten stations.
- [ ] **Wellington road bridges** (item 8): known wrong, bare beams.
- [ ] **Weather** (Climate): `/weather forecast` over a day or two.
- [ ] **Map labels** (Map): shown, the right way up, sensible size at both zoom ends, moving with the map.
- [ ] **Old saves** (item 19): what an old save does with new track and new or renamed milestones.

## Progression and starting state

- [ ] **9. Progression.** ~~Find out how milestones work under MoW~~: done 2026-12-12, see [`progression.md`](progression.md#how-the-game-does-it-checked-2026-12-07) (`TrackConstructionMilestone`: MoW equipment builds the track segment by segment). What's left is building the real starting state.
  - [x] Can our C# plugin build a custom map's milestones (track groups, industries, scenery) at load time? **Yes** (tested 2026-12-12, `src/Progression.cs`): a track group added at graph load, a map feature that shows it, a `TrackConstructionMilestone` that turns it into a construction site when bought, and the new-game setup (spawn, money, fleet). Milestones need track reachable from an interchange: the placeholder Wellington interchange (General Transfer Dock) works, and equipment bought is delivered there at 3 ft. Not yet tried: industries and scenery (map objects) as milestone features.
  - [ ] **Next:** the starting state from [`progression.md`](progression.md#starting-state-proposal): short doubling sidings, branches unbuilt, everything else as milestones.
    - [x] **Branches as milestones** (2026-12-12; no separate test, the author expects it to work): four stages in `src/Progression.cs`, track picked by tag and station. Tabiona Branch: Myton – Theodore (`rv` up to station 28,439, just past Theodore's tangent), then Theodore – Hanna. Mountain Home Branch: Lake Fork Jct – Mountain Home (`mh`), then Mountain Home – Moon Lake (`mu`). Each second stage needs the first. Priced like the base game: $1,000 for each first stage, $1,500 for each second (author: the real cost is materials). The test milestone (Wellington liquid track) is gone. Check in game: the branches hidden at the start, a stage buildable from its Myton end, and how long MoW takes over 25–47 km (shorter stages if it drags).
    - [ ] **Logging branches** (author, 2026-12-12): more milestones beyond Hanna and Mountain Home, the log spurs into the timber (item 3). The track doesn't exist yet.
    - [x] **Starting sidings** (2026-12-12, `tools/siding_to_map.py`, carved with `roadbed.py --only 'rail-sd-*'`; not yet seen in game): four plain doubling sidings, 250 m switch to switch, ~157 m clear, R 120 turnouts, 4.5 m centres, each switch on a main-line node. Foot of Soldier Creek km 14.88–15.13 (left, +1.6%); Soldier Creek summit km 37.83–38.08 (right, +2.5%, below the deep summit cut); Dutch km 69.03–69.28 (right, −0.8%); Gate Summit km 87.38–87.63 (left, +1.6%). If the terrain session moves the main there, re-lay them with the tool.
    - [x] **Siding extensions** (2026-12-12; author: **no stubs or placeholders**, a starting siding looks complete until the extension is built): `siding_to_map.py --extend-of`. The extension leaves the siding at its last node before the end turnout and runs ~150 m on to a new turnout (siding then 400 m switch to switch); the old turnout stays as a crossover. Three milestones: Soldier Creek foot (toward the summit), Soldier summit (toward Wellington), Dutch (toward Myton). Gate Summit has sharp curves both ways: none there.
    - [x] **Milestone sidings** (2026-12-12): 18 passing sidings as hidden track groups (`uw-sd-<name>`), $250 each (the base game's storage tracks and wyes), in any order. Sites found by `siding_to_map.py --near` (generic score: ground miss, grade, curvature), near the old list's sites remapped onto n3t through the towns and summits. Nine Mile Sub: Bitter Creek 21, upper Soldier Creek 28.6, Minnie Maud 44.6, Sheep Canyon 56.1, Harper 61.0, Gate Canyon 77.5 (the one meet on that climb; the horseshoe dropped: 3.5 km above Dutch and heavy earthwork), Fivemile 94.3, Gilsonite 109.7, Myton Bench 121.0. Vernal Sub: Roosevelt 12.6, Fort Duchesne 27.3, Asphalt 41.7, Ashley 56.7, Vernal 70.5; above Vernal (`vu`): Dry Fork 12.1, Gompers Canyon 28.7, Taylor Mountain 47.6, Grasshopper Flat 58.3 (named from the lore's list by elevation; author, 2026-12-12: no look-alike names). Carved (59 tiles). Not yet seen in game.
    - [ ] **Terminal tracks at Vernal and Dyer**: Dyer done 2026-12-12 ([`dyer/`](dyer/README.md): runaround, ore track, supplies track; not yet seen in game). Vernal: a house track for its industries (2026-12-12); no runaround or engine track yet, so trains run around on the milestone siding or the house track.
  - [ ] Try an industry and a map object (scenery) as milestone rewards.
  - [x] Short milestone titles: the game has no categories, so put the place in the description (author, 2026-12-12). Checked 2026-12-12: branch stages are titled by their end points ("Myton - Theodore") with the branch named in the description; sidings by place ("Harper Siding") with the subdivision and km in the description; the sidings sit under the Mainline Improvements header.
  - [x] ~~If it can't: a beta with everything already built.~~ Not needed.
  - [x] **Starting fleet** (author, 2026-12-12; [`progression.md`](progression.md#starting-fleet-author-2026-12-12)): 1 Gn-16, 2 Gn-24, 2 An-17, each worn to its own degree, plus the short work coach and four gondolas. Placed at the Myton engine terminal (ready track facing the yard, roundhouse stall, back shop, MoW track 2) and the Wellington enginehouse track; handbrakes on; spawn at the Myton depot; $38,640. Tested in game.
  - [x] **Stock-engine fallback** for players without Kitbash (2026-12-12, `src/Progression.cs`, not yet tried in game): a starting car that isn't installed is left out (the game would otherwise throw at the first one and drop the whole fleet), and the price of the base-game car it was narrowed from, engines with their tenders, goes into the opening balance; the console says so and points to the Company window. Without Kitbash the player buys whatever 3 ft equipment they have (the White Pass diesels, say). To try: start a new U&W game with Kitbash disabled.
  - [ ] **New-game start name** (author, 2026-12-13): the new-game menus still offer the base game's "East Whittier start" on our map. Rename it to a U&W start, something like "Copper boom start" (name to settle with the author), with its description to match. The menus will need modding from `src/` (find where the setup screen takes its start names), on our map only.
- [ ] **10. Bonus: Gate Canyon 4% as the starting route.** Two separate milestones, both up to the player, who may keep both lines:
  - [ ] **Build the 3%.** Its cuts and fills appear only when it is built.
  - [ ] **Remove the 4%.** Done in steps, MoW-style, as vehicles work along the line. **Each step may start only when no vehicles are on the line.** Each stretch taken up gives **free materials**: ties, rail, ballast. The 4% grading runs nearly straight down the valley and can probably stay as an old grade, with no terrain swap.
  - [ ] The game has no track-removal milestone. **"Track removal milestones" may need to be a companion mod of its own**, usable on other maps too.
  - [ ] The 4% helper line: n4h / opth-series in `terrain-survey/reloc`.

## Terminals

- [x] **1. Myton depot**: the headquarters depot. Two storeys, with the dispatcher's bay facing the main ([`buildings.md`](buildings.md#scenery-to-do)). A placeholder is fine for the beta. Built and placed 2026-12-13 (`ws-depot-hq`, `lore/myton/scenery.py`), with the mill and elevator, roundhouse, shops, freight house, lumber and coal, and pens; not yet seen in game.
- [ ] **5. Copper smelter at Wellington**: the copper-ore sink. Model candidate: RTM's Copper Concentrate Mill.
  - [x] Smelter Road (2026-12-12): a dirt road from the west end of West 100 North to the plant, along the flat between the bench toe and the Rio Grande, crossing no track (`town/town.py`, street `smelter`).
  - [x] Site, track, carve and industry (2026-12-12, [`wellington/`](wellington/README.md#the-smelter-on-the-bluff-2026-12-12); not yet seen in game). Site C of three, on the bench nose above the Rio Grande at the west end of town. A level 2.0 km spur from **Smelter Jct** (main km 1.976) along the bench toe, with a 344 m run-around, then through the gap onto the ore trestle on the bluff edge (`yard_to_map.py --site sm`). `uw-wellington-smelter`, a copper-ore unloader with no contract.
  - [x] **Ore is captive** (author, 2026-12-12), as the base game's logs: Dyer's bins are now a plain loader that leaves loads unwaybilled, and each hopper's auto destinations take it to the smelter and back. No interchange and no home fleet needed.
  - [ ] Check in game: the junction switch, the Rio Grande siding's two switches, the spur and run-around, the carve, a hopper loaded at Dyer routed by its auto destination to the smelter and back, and payment.
  - [x] Rio Grande siding below the plant (2026-12-12): standard gauge, 275 m switch to switch, its switches on the Rio Grande main's own nodes (no Wellington ids change).
  - [ ] Scenery: the plant, bins, stacks, slag dump.
- [ ] **6. Ewing Locomotive Works**: also where newly bought equipment arrives, so it is operations as well as scenery.
- [ ] **7. Wellington transfer platforms**: the Home Fleet interchange. The boxcar transfer dock, the coal transfer trestle (6–8 spots) and the smelter ore trestle. Wellington README, step 4.
  - [x] Placeholder: `uw-wellington-interchange`, a plain game Interchange on the general transfer dock's 3 ft stub ("General Transfer Dock", ~110 m). Milestones open next to it, and bought equipment arrives there at 3 ft (tested 2026-12-12).
  - [x] MoW materials at the placeholder (2026-12-12): ballast, rails and ties for sale on the General Transfer Dock (`InterchangedIndustryLoader`, as the base game's Sylva and East Whittier interchanges). Without them the milestones had no source of materials. Not yet tried in game.
  - [ ] The real docks: transfer loaders and unloaders, liquid, coal, livestock.
- [ ] **Myton engine terminal room** (author, 2026-12-12): with five engines at the start, perhaps one or two more roundhouse stalls, or a track beside the roundhouse. Yard track is the terrain session's.
- [ ] Rates for the Wellington docks ([`progression.md`](progression.md#open)).

## Industries

- [ ] **11. Dyer mine and concentrator.** The road's reason to exist; nothing reaches the smelter without it. 4,600,000 lb/day at T5.
  - [x] Track, carve and the industry (2026-12-12, [`dyer/`](dyer/README.md)): `uw-dyer-mine`, Mount Royal Copper Co., ore bins (teleport loader, `HMA` hoppers) and a supply house; tier 1 contract at a new game. New tools: `tools/industry_to_map.py` (spans by plan track and metres), `yard_to_map.py --site dy`.
  - [ ] Check in game: track, carve, spans (an empty hopper on the ore track gets loaded where it stands), the contract.
  - [x] Ore is captive (2026-12-12): bins are an `IndustryLoader` over the whole ore track, no empties ordered; see item 5.
  - [ ] Scenery: concentrator, ore bins, supply house, tram terminal, camp.
- [ ] **2. Lineside industries**: locations, setup, at least placeholder buildings.
  - [ ] Myton flour mill and elevator; Myton lumber and coal; the stock pens (Myton, or move them to Minnie Maud?); Vernal farm supply. Rates already in [`progression.md`](progression.md#first-cut).
    - [x] Myton (2026-12-12, `lore/myton/industries.json` → `tools/industry_to_map.py --site my`, not yet seen in game): flour mill and elevator (grain out in covered hoppers `HMR`, farm supplies in) on the industry spur; lumber and coal on the house track's north end; the freight house and team track (a TeamTrack like the base game's) on its south end. Spans keep cars 3.5 m or more from the main. Mill and lumber and coal start on tier 1 contracts.
    - [ ] Stock pens: the game has no livestock load. A load of our own (base mod or map), or boxcars of `rr/boxcar-generic` for now?
    - [x] Vernal (2026-12-12, not yet seen in game): a double-ended **house track** left of the main at km 70.90–71.15 (`siding_to_map.py --name vernal-house`; it isn't a milestone, so it is open from the start), carved. On it, `lore/vernal/industries.json`: **Ashley Valley Farm Supply** (machinery and supplies, tier 1 at the start) and the **Vernal Freight House** team track. `industry_to_map.py` now also takes a span on a rail file (`rail:<name>`).
  - [ ] Nine Mile gravel pit (ballast), which also supplies the milestones.
    - [x] Placed (2026-12-12, [`ninemile/`](ninemile/README.md), not yet seen in game): in the **Sheep Canyon fan**, km 56.2-56.7, left of the main and across from the Sheep Canyon siding. After Dillsboro: a lead off the main at km 56.176, a runaround, a fan of four loading tracks on a dug bench, and the pit itself beside them (~0.7 ha, 8 m below the tracks, faces up to ~20 m) with a ramp road down its east wall. Open from the start. `uw-ninemile-pit` in its own area: ballast for sale on tracks 1-3 (750,000 lb/day at T5, loads ordered away, so they sell over the Wellington interchange when the road doesn't take them), MoW ballast on track 4. New: `tools/pit_dig.py` (digs a pit into the pre-carve tiles from a plan's `pit`).
    - [ ] Concrete, as Dillsboro sells: find the game's load id.
    - [ ] Check in game: the switch on the main (a through node), the spans, MoW ballast bought at a non-interchange industry, the contract.
    - [ ] Scenery: tipple and screens, camp and section house, wagons in the pit.
  - [ ] **Gilsonite**: the station has no industry yet. Gilsonite in sacks, by boxcar.
  - [ ] Fort Duchesne (army post, agency), wool and hides, Roosevelt and Theodore: placed, and rates set.
- [ ] **3. Timber spurs**: the Hanna and Mountain Home sawmills with their log loaders, beyond the Mountain Home and Tabiona branches. The logging branches into the timber are milestones of their own, after the branch stages that reach them (author, 2026-12-12). Elsewhere: the plateau tie camp is the candidate already in the lore. Scenery for all of this is itemized under item 8 ("Lineside scenery still to build").
- [ ] **4. Soldier Creek coal mine** (named **Tavaputs No. 2**, Tavaputs Fuel Co., author 2026-12-13): where the seams cross the line, the side draw, a 1–3 km spur (switchback allowed), tipple and camp. A milestone, so it depends on item 9.
  - [x] Site, track, industry and milestone (2026-12-12, [`coalmine/`](coalmine/README.md); not yet seen in game). **Close to the main, where the seam crosses it** (author): the km 29 horseshoe, where the line meets the Book Cliffs' Blackhawk coal in the first side draw. A 275 m spur straight on from the main's node at km 29.079 up the draw floor, and a second tipple track: `tools/yard_to_map.py --site cm`, carved. `uw-soldier-mine`, Soldier Creek Mine: `rr/coal` into hoppers on both tracks, 400,000 lb/day at T5 (first cut), in its own area. Milestone **"Soldier Creek Mine"**, $750: `IndustrySpurs` in `src/Progression.cs` makes `S-yd-cm-*` the track group, and its map feature carries the industry, so neither shows until bought.
  - [x] Scenery (2026-12-12, `coalmine/scenery.py`): the base game's Robinson Gap tipple over track 1, its mine head at the face, a mine office and a powder house; no camp (author). The industry and the buildings come on when the milestone completes (a second map feature, `uw-coal-mine-works`).
  - [x] **Layout v2** (author, 2026-12-13, after a look in game: align with the draw, curve under the tipple, a supplies track, somewhere for loads to run down to, the track's top end ran under the mine head). A gravity tipple: track 1 down the north side of the draw, curving left at the bend with the tipple on the curve, 2.5% above it for the empties. A loads track below the tipple, a supplies track with a supply house (`rr/mining-supplies` in, XM), and level pads dug for the mine head and the supply house (`pit_dig.py`). See [`coalmine/`](coalmine/README.md#track).
  - [ ] Check in game: spur hidden at the start, the milestone, MoW building it, the industry and buildings appearing, cars loading at the tipple. Also: dropping empties through the tipple on the 2.5%.
  - [ ] Where its coal goes: the Wellington interchange isn't Home Fleet yet, so loads leave the line there.


## Engine service and passengers

- [ ] **14. Engine service**: water tanks that give water. Coal and sand at Wellington, Myton, Vernal and Dutch. Diesel fuel, if the White Pass diesels should run here.
  - [x] Water and coal placed (2026-12-12, `lore/engine-service.json` → `tools/service_to_map.py`, not yet seen in game): 18 water towers (a water column in the cramped Wellington service track), every 15-30 km and at the foot and top of each climb, plus Dyer; wooden coaling towers at Wellington, Myton, Vernal and Dutch. All are the game's builtins with **infinite supply** for now. Coal hauled to the towers (`"source": "<industry>"`) can come with the Wellington coal dock. The tool puts the structure's body on the side with no track within 7.5 m, else the side whose carved ground is nearest the rail. The side rule is read off the base map; check one in game.
  - [ ] **Coaling towers must not have infinite supply** (author, 2026-12-12): coal is bought at the Wellington interchange and hauled to the towers. Needs a coal load for sale at the interchange (an `InterchangedIndustryLoader` for `rr/coal`, like the MoW materials), a coal unloader industry at each tower, and the towers switched to `{"supply":"industry","sourceIndustryId":...}` in `lore/engine-service.json`. Water stays infinite.
  - [x] Sand: the game has no sand load, builtin or mechanic (decompile, 2026-12-12). Nothing to place.
  - [ ] Diesel fuel for the White Pass diesels.
- [ ] **15. Passenger stops**: depots carry the passenger component, so the daily mixed train has riders.
  - [x] Ten stations on the open lines (2026-12-12, `lore/stations.json` → `tools/stations_to_map.py`, not yet seen in game): Wellington, Minnie Maud, Harper, Dutch, Gilsonite, Myton; Roosevelt, Fort Duchesne, Vernal, Dyer. Two timetable lines (Nine Mile and Vernal Subdivisions). Each station has a depot industry with no components, as the passenger stop's industry, in its town's area. Platforms: the station tracks at Wellington and Myton, 140 m of the main elsewhere, the tail's first 80 m at Dyer. Branch towns come with their milestones.
  - [ ] Check in game that a depot industry with no components is accepted (the base game's always have a team track or similar).

## Towns

- [ ] **8. Line towns**: at least depots and roads, some buildings preferred. Minnie Maud, Harper, Dutch, Gilsonite, the summits; then Vernal, Roosevelt, the branch towns. The method: `tools/scenery.py`, as for Wellington and Myton.
  - [x] Built 2026-12-13 (`lore/linetowns/README.md`): Minnie Maud, Harper, Dutch, Gilsonite, Roosevelt, Fort Duchesne, the Dyer camp, nine section camps, Vernal, and the farmland. Roosevelt: author, no notes.
  - [x] **Vernal re-laid** (author, 2026-12-13: too big, empty lots, the station outside town, a pointless U through town): the main follows the grid north from the freight house (`lore/vernal/reroute.py`, re-apply after a mainline_to_map of vs/vu). The depot is now by Main Street, and the town is three blocks by three with full house rows. Not yet seen in game.
  - [x] **Farmland reads as dry, with odd markings** (author, 2026-12-13; fixed the same day, author: "farmland looks good"). Two crops with their own ground layers (alfalfa 71, small grain 72; desert.json `cropGround`, `tintMul`). The Crops biome is half-strength Grass, and desert.json makes grass a sage-tinted dirt, so the fields have no crop look. Open: what the markings are (field edges, pad masks or section roads) and how to make fields read green.
    - [x] 2026-12-13: found the cause of "no crops". The game has five crop plants (meadow grasses, sunroot and goldenrod, each grown only by the `crop_field` computed layer, with no altitude band), and desert.json's whitelist dropped them. They're now listed, untinted. The DLL also logs the computed layers and the splat graph (`computed ...`, `splat:` in Player.log after a restart), which should show what paints the ground on Crops. Still bare in game (author): the log showed the `crop_field` layer itself has a lowland Altitude Band (3), so it was zero at our altitude. desert.json `computed` now moves it to band 4 on our map (DLL, restart needed). Crops now grow up close (author's screenshot), but fields didn't read from a distance: the splat graph never samples Crops. The DLL now rewires it on our map (desert.json `cropGround`: layer 5 paints Crops with the game's lawn grass texture, layer 5's dirt moved into layer 4). Alfalfa fields are now Crops too (farms.py rerun); pasture stays Grass, plowed stays Dirt. Check in game from a distance: Ashley Valley and Roosevelt fields.
  - [ ] **Lineside scenery still to build** (listed 2026-12-13 at the author's ask; Myton and Wellington are built by the other sessions). The open lines' towns, camps and farms are done; what's left:
    - [ ] **Branch towns**, shown when their branch stage is built (needs item 9's "map object as milestone reward"): Tabiona Branch: Bridgeland, Theodore (county seat, station and freight house), Tabiona, Hanna; Mountain Home Branch: Upalco, Altamont, Mountain Home, and the Moon Lake dam camp. Stations and stops for them too (item 15 covers only the open lines).
    - [ ] **Branch farmland**: the Duchesne bottoms at Bridgeland and Theodore, the Tabiona valley, Lake Fork at Upalco, Altamont and Mountain Home (`farms.py`, new districts).
    - [ ] **Sawmills and logging** (item 3): Hanna and Mountain Home mills with log ponds, log loaders and lumber sheds; the logging branches above them (track not laid yet; milestones after the branch stages); logging camps at their heads.
    - [ ] **Plateau tie and timber camp** at Grasshopper Flat (Vernal Sub above Vernal): a spur, a tie yard and a camp; loads ties for the road and timber for Dyer. Only the passing siding and section camp exist now.
    - [ ] **Industry buildings** where the industry exists but the scenery doesn't: the Dyer concentrator, ore bins and tram terminal (item 11), the Nine Mile pit's tipple and camp (item 2), Gilsonite (a small mine and sacking shed, once the industry exists), stock pens (wherever they land).
    - [ ] **Sheep shearing pens and a wool siding** on the Gate plateau (Wells Draw), the emptiest stretch; pairs with the wool load.
    - [ ] **Along the line**: telegraph poles beside the main (the 1886 Army line, real); the Nine Mile wagon road crossing and recrossing the track; Fremont rock art and granaries visible from the train in Nine Mile Canyon; a cattle ranch headquarters with a pen (Nutter); windmills and pumphouses at the open-country water stops.
    - [ ] **Moon Lake water** (listed separately).
    - [ ] **Wellington** (author, 2026-12-13: "still needs quite a few industries, and its bridges are fucko"; the transfer facilities in [`wellington/README.md`](wellington/README.md), step 4): the **coal transload trestle** (6–8 spots, a loader filling our empties); the **general transfer dock** as the real Home Fleet dock (today a placeholder interchange on its stub); the **liquid transfer dock** (tank-car spots, pump house); the **livestock transfer pens** (both gauges, where Minnie Maud's stock goes); **Ewing Locomotive Works** as the equipment delivery spot; the enginehouse (track 2 spacing), fences, and the **road bridges** (item below). The smelter is the smelter session's, in progress.
    - [x] **Myton**: done (author, 2026-12-13). Left out on purpose: the ash pit and a team-track driveway (`myton/README.md`); engine terminal room is its own item under Terminals.
  - [ ] **Wellington's road bridges look wrong in game** (author, 2026-12-12): the creek bridges on 100 North and 400 East show as bare beams. They are `rtm.mow.rex-bridge-pack/bridge-1`, placed by `tools/scenery.py` `bridge()` (deck 1.13 m). Find out why (a missing deck or part of the prop, the wrong variant, its height, or the road spline over it) and fix it in `scenery.py` before other towns use it.

## Climate

- [ ] **Weather** (author, 2026-12-12): foggy rain isn't the vibe for the Uinta Basin. High desert: mostly clear and dry, thunderstorms in summer, snow on the plateau in winter. Find out what the game's weather system lets a map or plugin control.
  - [x] Found out, and a first profile (2026-12-12, `src/Weather.cs`, not yet seen in game). The game drifts a noise field over the map with the wind and maps it to Enviro presets through a `WeatherProfile`: severity anchors, a morning fog window, a pressure field. **No seasons and no snow preset**, so winter snow on the plateau isn't possible. On U&W the plugin swaps in a copy: no fog; clear up to 0.40 of the noise range (the base game: 0.125), then cloudy, overcast, and the **rain-storm** preset at the top end instead of steady rain; wind from 240°. The original profile comes back on other maps.
  - [ ] Check in game: `/weather forecast` over a day or two. Too dry, or too stormy? The anchors are in `Anchors` at the top of `src/Weather.cs`.
  - [x] **Too stormy** (author, 2026-12-13: thunderstorming in game). The game's pressure field multiplies the noise by up to 1.5 under low pressure, which pushed it to the storm anchor about 17% of the time (simulated with the game's noise and pressure curve). Then fitted to the basin's record (WeatherSpark for Vernal airport, Roosevelt normals, the monsoon; sources in `src/Weather.cs`). Pressure stretch is now 0.05, and light rain sits below the storm. Simulated: clear 36%, partly cloudy 27%, mostly cloudy 19%, overcast 11%, light rain 4%, storm 3%. Not modelled: winter inversions with ice fog (fog is off). Check again in game.

## Map

- [ ] **Place-name labels on the in-game map** (author, 2026-12-12), as the base game has: towns, stations, summits, canyons, the sidings by name. They draw the eye to spots worth exploring. Find out how the base game places them (map labels, or area names) and whether a custom map can declare them in `Map.json` or needs the plugin.
  - [x] Built (2026-12-12, not yet seen in game). In the base game a label is a scene object: a world-space Canvas with a `MapLabel` and a TMP text, on the Map layer. MapBuilder scales every label with the zoom (×0.8 closest, ×32 widest). `Map.json` has no form for them, so `src/MapLabels.cs` builds them from `labels.json` (mod folder) when the map is first enabled, under the MapBuilder at game coordinates, like its own track container. `tools/map_labels.py` writes `labels.json`: 17 towns, 2 summits, 7 canyons and rivers, 11 milestone sidings (not those named for their town). Sizes and colours are in the file and read at each game load, so they can be tuned without a rebuild.
  - [x] Sizes (author, 2026-12-13: towns fine, sidings too small): sidings 7 → 11, features 11 → 12, towns 14.
  - [x] Towns and sidings only (author, 2026-12-13: Gate Summit is a siding but wore the point-of-interest style): the canyon, ridge and river labels dropped, summits in the siding style. 17 towns, 14 sidings (Gate Canyon siding now shows; the canyon label hid it).
  - [ ] Check in game: they show, the right way up, a sensible size at both ends of the zoom, and they move with the map (if not, the frame is wrong: world, not game coordinates). `labels.json` must go in the release zip.
- [ ] **Moon Lake has no lake** (author, 2026-12-13): the dam and spillway are there, but only the river crosses the lakebed; otherwise it's a dry bed. Fill the reservoir: a water surface at the spillway level over the bed behind the dam.
- [x] **Uinta River broke at the Vernal Sub near Fort Duchesne** (author, 2026-12-13: the river vanished, then reappeared smaller across the tracks). The branch trace `bcreek-005` ended 80 m north of the line, and the main trace `creek-051` restarted south of it as a 0.2 m head. Joined (the creek-051 trace starts at the bcreek end, 20.4 m wide, saved in `creeks/creek-051.npy`) and given a 100 m trestle (`S-vs-bfea-027150`, `-346d-027200`, `-42a3-027219`, flagged in `rail-vs.npy`, carved). Not yet seen in game. A full `creeks_all.py` rerun (not `--map-only`) would retrace it: check that it joins there.

## Release

- [ ] **19. Stable ids**: settle industry and track-group ids before release so beta saves survive updates. Say in the release notes what to expect. Seen 2026-12-12: new map track looked missing in an old save; it turned out to be there, just small on the map window. Still check what an old save does with new track and new or renamed milestones before promising saves carry over.
- [ ] **20. Housekeeping**:
  - [x] README status line, and the `Info.json` description (2026-12-12).
  - [x] Base mod in `Info.json`: `dibujaron/narrow-gauge >=0.9.1` required (2026-12-12; it wasn't listed at all). Version not bumped yet.
  - [ ] **Kitbash recommended, not required** (author, 2026-12-12): today it is the only 3 ft stock with a car for every U&W load, but someone else may build enough later. Say so plainly on the Nexus page.
  - [ ] Dependencies (RTM is 3.7 GB, Western Structures), Nexus page, screenshots, known issues.
  - [ ] **Terrain zip** with the release (author, 2026-12-12: terrain isn't committed, only reproducible from the tools): the built `Terrain/` (tiles and Terrain.json, ~2.8 GB raw).

## Playtest

- [ ] **21. Playtest**:
  - [ ] A whole ore cycle: Dyer to the smelter, empties back, doubling a climb.
  - [ ] **Myton – Dyer** end to end, the Uinta front especially (Myton – Wellington already routes).
  - [ ] How much one engine lifts on 3% and 4%, with the game's heavy ore hoppers.
  - [ ] Every industry gets the cars it asks for.
  - [ ] Load time and memory on a map this size; holes or seams at tile edges; teleport to every area.
