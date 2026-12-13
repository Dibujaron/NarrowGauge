# Soldier Creek coal mine

The road's own coal mine, in lower Soldier Creek canyon where the line meets the Book Cliffs. Its coal goes north into the basin on the narrow gauge (towns, the Dyer mine, the road's engines), never back onto the Rio Grande ([route](../nine-mile-route.md#more-along-the-line-options)). A milestone: not there at the start ([progression](../progression.md#starting-state-proposal)). Punchlist item 4.

## Site (2026-12-12)

- **Where the seams cross the line.** The line climbs out of the Mancos Shale desert on the km 22–26 loops and enters the cliffs at about km 27. The Book Cliffs coal is in the Blackhawk Formation, in the ledgy slope at the foot of the cliffs. At km 28.6–29.4 the line runs into the first side draw from the east, round a tight horseshoe at its head (km 29.01, about R 60, 2,055 m) and back out on a 210 m straight along the north wall. The mine is there, **close to the main, where the seam crosses it** (author, 2026-12-12), not up a long side draw.
- **Real.** A Soldier Creek Mine, about 12 miles north-east of Wellington, worked the Rock Canyon seam of the Blackhawk from about 1976 (Soldier Creek Coal Co.; [utahrails](https://utahrails.net/utahcoal/soldier-creek.php)); the Gilson and Sunnyside seams were drilled there too. Its coal went out by truck. Ours is the 1890s version of the same idea.
- **Ground.** Run the straight on downhill past the horseshoe (bearing 122°) and it lands on the draw floor: the ground stays within about 3 m of rail height for 250 m, then the draw head rises 40 m in 150 m. That face is the mine's: portal, tipple against it, the camp on the draw floor.

## Track

`plan.py` → `plan.json` → `tools/yard_to_map.py --site cm` (ids `N-yd-cm-*`, `S-yd-cm-*`; rail `lore/terrain-survey/rail-yd-cm-*.npy`, carved with `roadbed.py --only 'rail-yd-cm-*'`).

- **Switch** on the main at `N-ml-fd31-029079` (km 29.079), the straight's lower end. The spur runs straight on and the main curves away into the horseshoe. The frog is about 13.5 m out on the game's curves, inside the spur's first segment (46 m) and the main's (53 m). Facing for trains coming down from the summit; a train up from Wellington pulls onto the straight past the switch and shoves in.
- **Spur** (tipple track 1): 275 m. It goes down 0.7 m with the main through the frog and is back at the switch's height by 92 m. It then rises 0.5 m more by 115 m and runs level to the face (rail 0.5 m above the switch).
  The first lay climbed straight from the switch, and in game the switch failed with "Switch tracks do not intersect" (2026-12-13). The game checks the frog in 3D: the two legs' rails must meet within 2 cm (`SwitchGeometry.LayOutLegs` → `Core.LineSegment.Intersects`, at 3 ft under the narrow-gauge mod). The spur's other leg is the main, falling about 2.2% into the horseshoe, so the spur missed by 15 cm. Now 0.2 cm. `yard_to_map.py`'s own frog check is flat, so it doesn't catch this. **Tipple track 2**, on the right (the draw floor's side), leaves at 120 m (R 120, 4.5 m centres) and ends 5 m short of track 1.
- Earthwork: 2–3 m of cut along the spur, rising to about 7 m where track 1 ends against the face.

## Industry

`industries.json` → `tools/industry_to_map.py --site cm`, in its own area `uw-soldier-mine` ("Soldier Creek Mine").

`uw-soldier-mine`, **Soldier Creek Mine**, under contract: an `IndustryLoader` for `rr/coal` into hoppers (`HM*`, `HT*`) on both tipple tracks (70 m each, about 5 hoppers). **400,000 lb/day at T5** (first cut): about 4 of the 100k 2-bay hoppers a day, half a car a day at T1. Three times Myton Lumber & Coal's 133,000, so there is coal left for the coaling towers once they stop being infinite (punchlist item 14).

## Scenery

`scenery.py` → Map.json objects `cm-*` (folder "Soldier Creek Mine"), all base game, hidden until the mine is built:

- **Tipple**: `rr/robinson-mine` (Robinson Gap Coal Mine Tipple) over track 1 at 230 m, at the track's node height, as the base map seats it at its Alarka Jct coal loader. Turned to face back down the spur, so its building stands on the uphill north side against the draw wall and track 2 stays clear.
- **Mine head** (portal): `rr/robinson-mine-head` at the head of the draw past track 1's end, on a bench 3 m above the tipple track, its pad cut into the face.
- **Mine office**: `rr/coal-dealer-shed` on the north bank at 110 m, facing the spur. **Powder house**: `rr/utility-shed` up the draw's south side, well away from the tipple.
- **No camp** (author, 2026-12-12): modellers assume it's nearby, off the scene.

## Milestone

`src/Progression.cs`, `IndustrySpurs`: **"Soldier Creek Mine"**, $750 (the base game's Rock Products spur). Two map features:

- `uw-coal-mine`, unlocked when the milestone is bought: track group `uw-coal-mine` (every `S-yd-cm-*` segment, the switch on the main included), hidden until then, then built by MoW crews like the sidings.
- `uw-coal-mine-works`, unlocked when it **completes**: the industry (`includeIndustryIds`) and the scenery (`mapObjectsEnableOnUnlock`). A feature not unlocked disables its industries at load (`MapFeatureEnablePolicy`, initial pass), so the mine isn't in the Company window and orders nothing, and its buildings are hidden. `MapFeatureManager.Awake` indexes map objects by feature before our features exist, so `EnsureFeatures` adds ours to that index (otherwise an object no feature lists is always shown).

The table takes other industry spurs too (the logging spurs, say).

## Open

- Not yet seen in game: the hidden spur, the milestone, the MoW build, the switch, the tipple spans, the industry and buildings appearing when the mine is built. The tipple's south-side reach (4.2 m) over track 2's cars: the base map has it with tracks 5 m either side, so it should be the chutes, high up.
- A conveyor or tram from the mine head down to the tipple (the base game has open and covered conveyor pieces).
- **Where the coal goes.** The Wellington interchange is not Home Fleet yet, so loads are waybilled to it like any loader's, and leave the line. The lore wants the coal kept on the narrow gauge; that needs Home Fleet at Wellington (base mod, untested), or captive service by hand.
- Water: the nearest tank (`lore/engine-service.json`); a coaling stop here for the road's own engines is a natural later idea.
