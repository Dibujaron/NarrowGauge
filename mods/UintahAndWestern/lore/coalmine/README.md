# Tavaputs No. 2 (the Soldier Creek coal mine)

**Name** (author, 2026-12-13; was "Soldier Creek Mine"): **Tavaputs No. 2**, for the plateau the main line climbs and the coal under it, a real name of the Uintah Utes as well ([`naming.md`](../naming.md)). The place, not the owner: the mine is worked by the **Tavaputs Fuel Co.**, the U&W's coal subsidiary (railroads of the time mined through a fuel company, as the Rio Grande did through Utah Fuel, and the 1906 Hepburn Act's commodities clause made that the rule). **No. 1** was the construction contractors' drift up the same draw in 1889, opened to coal the work engines and abandoned with bad roof and water when the line was done; it is not on the map (an option: a caved portal and spoil pile up the draw).

The road's own coal mine, in lower Soldier Creek canyon where the line meets the Book Cliffs. Its coal goes north into the basin on the narrow gauge (towns, the Dyer mine, the road's engines), never back onto the Rio Grande ([route](../nine-mile-route.md#more-along-the-line-options)). A milestone: not there at the start ([progression](../progression.md#starting-state-proposal)). Punchlist item 4.

## Site (2026-12-12)

- **Where the seams cross the line.** The line climbs out of the Mancos Shale desert on the km 22–26 loops and enters the cliffs at about km 27. The Book Cliffs coal is in the Blackhawk Formation, in the ledgy slope at the foot of the cliffs. At km 28.6–29.4 the line runs into the first side draw from the east, round a tight horseshoe at its head (km 29.01, about R 60, 2,055 m) and back out on a 210 m straight along the north wall. The mine is there, **close to the main, where the seam crosses it** (author, 2026-12-12), not up a long side draw.
- **Real.** A Soldier Creek Mine, about 12 miles north-east of Wellington, worked the Rock Canyon seam of the Blackhawk from about 1976 (Soldier Creek Coal Co.; [utahrails](https://utahrails.net/utahcoal/soldier-creek.php)); the Gilson and Sunnyside seams were drilled there too. Its coal went out by truck. Ours is the 1890s version of the same idea.
- **Ground.** Run the straight on downhill past the horseshoe (bearing 122°) and it lands on the draw floor: the ground stays within about 3 m of rail height for 250 m, then the draw head rises 40 m in 150 m. That face is the mine's.

## Track

`plan.py` → `plan.json` → `tools/pit_dig.py --plan lore/coalmine/plan.json` (the two building pads) → `tools/yard_to_map.py --site cm` (ids `N-yd-cm-*`, `S-yd-cm-*`; rail `lore/terrain-survey/rail-yd-cm-*.npy`) → `tools/industry_to_map.py --site cm` → `scenery.py` → `roadbed.py --only 'rail-yd-cm-*'`.

![plan](plan-overview.jpg)

**Layout v2** (2026-12-13; author: align the tracks with the draw and curve them where the tipple sits; a supplies track; somewhere for loaded cars to run down to; the top of the tracks ran under the mine head). The draw's floor climbs about 7% to the bend at about 250 m and about 10% beyond it, so no track follows the floor itself. A gravity tipple instead:

- **Switch** on the main at `N-ml-fd31-029079` (km 29.079), the straight's lower end. The spur runs straight on and the main curves away into the horseshoe. Facing for trains coming down from the summit; a train up from Wellington pulls onto the straight past the switch and shoves in (engine downhill, which is how the yard works). The upper Soldier Creek milestone siding (km 28.6) is the nearest run-around on the main.
- **Track 1** (tipple track), 336 m. Straight down the north side of the draw to 230 m. It then curves left with the draw (R 100, 32°), **the tipple on the curve** at 258 m, and runs 50 m straight up the upper draw to its end. The grade is 1.5% up to the tipple, then 2.5% above it. Empties are shoved up above the tipple and dropped through it one at a time on the handbrake; the loads roll down below it.
- **Loads track**: to the right (south), 4.5 m centres, between switches on track 1 at 92 m and 205 m, both before the curve. Loads collect on it, clear of track 1, and the engine takes them from its lower end. It holds about 6 cars.
- **Supplies track**: a one-car stub to the left (north) from 120 m, 16 m beyond its turnout (63 m in all; author, 2026-12-13: it only needs one car), the supply house in line past its bumper.
- **The frog in 3D.** The game builds a switch only if the two diverging legs' rails meet within 2 cm in 3D (`SwitchGeometry.LayOutLegs` → `Core.LineSegment.Intersects`, at 3 ft under the narrow-gauge mod), and `yard_to_map.py`'s own frog check is flat. The spur's other leg is the main, falling about 2.2% into the horseshoe, so track 1 dips with the main through the frog: its first node (45.8 m) sits about 0.56 m below the switch, at the pitch the loads-track switch's plane gives it. 0.6 cm at the frog. The first lay climbed straight from the switch, missed by 15 cm, and the switch failed in game (2026-12-13). Check any change with a 3D frog test; the three yard switches are at 0.1 cm.
- **Pads** (`plan.json` "pit", dug by `pit_dig.py` into the pre-carve tiles): the mine head's bench at the ground line under track 1's end (2060.6 m, cut up to 12.7 m into the upper draw) and the supply house and office's bench past the supplies stub's bumper, on the old 60 m stub's line (2058.3 m, 4 m either side of the house's centre line, 6 m off track 1). After a fresh pre-carve build, run `pit_dig.py` again before the carve.
- Earthwork: 1–4 m of cut along track 1, a little fill under the loads track on the draw side.

## Industry

`industries.json` → `tools/industry_to_map.py --site cm`, in its own area `uw-soldier-mine` ("Tavaputs No. 2").

`uw-soldier-mine`, **Tavaputs No. 2** (industry "Tavaputs Fuel Co."), under contract:
- **Tipple**: an `IndustryLoader` for `rr/coal` into hoppers (`HM*`, `HT*`) on track 1 from 246 m (just below the tipple) to 331 m (85 m, about 8 hoppers): empties ordered there, loads ordered away. **1,200,000 lb/day at T5** (tripled 2026-12-28; the author wants the mine to be a big traffic source, with Dyer still the biggest): about 12 of the 100k 2-bay hoppers a day, one and a half a day at T1. Loading rate and storage are scaled with it (2,400,000 each). The storage has to be that big: Narrow Gauge sends only the surplus over the reserve to Wellington, worked out once a day, so a small storage would cap what leaves. The loads track has no span: loads wait there for the road.
- **Supply house**: an `IndustryUnloader` for `rr/mining-supplies` in boxcars (`XM`) on the supplies track (48–61 m, one car), 40,000 lb/day used (first cut), loads ordered in and empties sent away, as at Dyer.

## Scenery

`scenery.py` → Map.json objects `cm-*` (folder "Tavaputs No. 2"), all base game, hidden until the mine is built:

- **Tipple**: `rr/robinson-mine` (Robinson Gap Coal Mine Tipple) on track 1's curve at 258 m, at the track's height, as the base map seats it at its Alarka Jct coal loader. The building stands on the inside of the curve (north), against the draw's north side.
- **Mine head** (portal): `rr/robinson-mine-head` on its pad at the rails' level, its near face 6 m past the end of track 1.
- **Supply house**: `rr/engine-supply-house` on its pad in line past the supplies stub's bumper, its long side along track 1 and 6 m off it (2026-12-13: the first one stood beside a 60 m stub on a pad cut deep into the north side).
- **Mine office**: `rr/coal-dealer-shed` on the same pad, just past the supply house, facing track 1 (it stood on the north bank above the lead's cut at first, which looked odd). **Powder house**: `rr/utility-shed` up the draw's south side, well away from the tipple.
- **No camp** (author, 2026-12-12): modellers assume it's nearby, off the scene.

## Milestone

`src/Progression.cs`, `IndustrySpurs`: **"Tavaputs No. 2 Mine"**, $750 (the base game's Rock Products spur). Two map features:

- `uw-coal-mine`, unlocked when the milestone is bought: track group `uw-coal-mine` (every `S-yd-cm-*` segment, the switch on the main included), hidden until then, then built by MoW crews like the sidings.
- `uw-coal-mine-works`, unlocked when it **completes**: the industry (`includeIndustryIds`) and the scenery (`mapObjectsEnableOnUnlock`). A feature not unlocked disables its industries at load (`MapFeatureEnablePolicy`, initial pass), so the mine isn't in the Company window and orders nothing, and its buildings are hidden. `MapFeatureManager.Awake` indexes map objects by feature before our features exist, so `EnsureFeatures` adds ours to that index (otherwise an object no feature lists is always shown).

The table takes other industry spurs too (the logging spurs, say).

## Open

- Not yet seen in game: the hidden spur, the milestone, the MoW build, the switch, the tipple spans, the industry and buildings appearing when the mine is built. The tipple's south-side reach (4.2 m) over track 2's cars: the base map has it with tracks 5 m either side, so it should be the chutes, high up.
- A conveyor or tram from the mine head down to the tipple (the base game has open and covered conveyor pieces).
- **Where the coal goes** (2026-12-28). Wellington is Home Fleet, so the mine's coal goes to customers on the line first (Corona Supply at Myton, Fort Duchesne, the Moon Lake Hotel). The mine supplies them before the Wellington dock's Carbon County coal does. The surplus, over a reserve of one day's output (half the storage at T5), leaves over the Wellington Bulk Transload (Narrow Gauge 0.9.9). The company can also buy a car there for its own coaling towers (`company`, an `IndustrySeller`).
- Water: the nearest tank (`lore/engine-service.json`); a coaling stop here for the road's own engines is a natural later idea.
