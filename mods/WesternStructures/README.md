# Western Structures

`dibujaron/western-structures` (name provisional). Parametric western railroad buildings for Railroader MoW, made as Blender scripts and built into an asset pack with the Railroader ADK. Used by the Uintah & Western map; see [`../UintahAndWestern/lore/buildings.md`](../UintahAndWestern/lore/buildings.md) for what goes where.

| Path | What |
|---|---|
| `blender/kit.py` | Geometry helpers, world-metre box UVs, preview render, FBX export |
| `blender/materials.py` | Materials: source texture, tint, tile, metallic, wear, texture size |
| `blender/enginehouse.py` | Frame enginehouse: `--stalls`, `--length` and others; also the shops (`--jacks 0` for a car shop, `--shift` to set the tracks off-centre). Myton: back shop `--stalls 1 --side-clear 5.5 --length 32 --eave 8 --shift -2`, car shop `--stalls 2 --centres 5 --side-clear 3 --length 40 --eave 6.5 --jacks 0`. Mount Royal smelter's 2 ft dinky shed (`smelter-dinkyshed`): `--stalls 1 --side-clear 1.9 --length 12 --eave 4.2 --door-w 2.4 --door-h 3.4 --jack-scale 0.6` (a house under 20 m gets one smoke jack) |
| `blender/depot.py` | Victorian union depot for an island between two tracks: freight wing, two-storey centre block with an operator's bay on each side, waiting wing, clock tower and porch on the street end. `--view platform\|street\|air` or `--cam=tx,ty,tz,dist,az,el` for previews |
| `blender/depot_hq.py` | Headquarters depot (Myton): baggage wing, two-storey office block with a two-storey dispatcher's bay and cross gable on the track side, entrance porch on the street side, waiting wing, cupola. Reuses `depot.py`'s helpers |
| `blender/roundhouse.py` | Frame roundhouse: radial stalls on a turntable (`--stalls`, `--spacing` degrees, `--r-in`, `--r-out`), shed roof, smoke jacks. Origin at the turntable centre |
| `blender/flourmill.py` | Flour mill complex beside a spur: roller mill, country elevator with spout and driveway shed, warehouse with dock, boiler house and stack. Origin on the track at rail head; `--mirror` swaps the ends |
| `blender/station_platform.py` | Timber platform segment: plank deck, heavy nosing and fascia on both track edges. `--width`, `--length` (not `platform.py`: that name shadows Python's own module) |
| `blender/smelter_stack.py`, `smelter_flue.py` | Smelter stack (80 m, brick on a stone-trimmed pedestal) and dust flue segment (12 m, pitched to the ground in the map) |
| `blender/smelter_works.py` | Smelter works buildings: `--kind furnace` (brick, monitor, tapping shed with the slag line's doorway, feed-floor doors), `roaster`, `converter` |
| `blender/smelter_office.py` | Smelter office and blower house: `--kind office` (two-storey frame, porch), `blower` (brick engine house, boiler lean-to, 30 m iron stack) |
| `blender/smelter_bins.py` | `--kind bins` (timber ore bins, conveyor house, charge-car deck) or `hopper` (track-hopper house) |
| `blender/smelter_trestle.py` | `--kind bridge` (charge-car bridge) or `gallery` (covered conveyor), `--length`, `--rise` |
| `blender/smelter_yard.py` | Smelter yard: `--kind bank` (the Mount Royal slag bank's skin, from U&W `tools/bank_heights.py`: `--heights bank.npz --origin=-58200,-71960,1658`), `copperhouse` (shed on a car-floor dock). `dump` (the first, small slag heap), `track`, `potcar`, `pottipped` are no longer in the pack |
| `blender/dyer.py` | Mount Royal Copper at Dyer (U&W), for a ~30% side hill, walls and footings 7 m below the floors so the slope buries them: `--kind mill` (gravity concentrator: loading bins over the ore track with a chute per pocket, four stepped shed-roofed tiers with clerestories, crusher head house with the 2 ft mine line's door in its north-west gable, boiler stack; `--floors` fitted to the ground), `supply` (two-storey supply house in a cut, dock at car floor), `portal` (a timber portal house built into the end of the portal cut, bents inside, the adit a dark pocket behind a lagged bulkhead; the mine line is real game track running 13 m in) |
| `blender/logcamp.py` | Logging landing props (U&W): `--kind deck` (cold deck of 10 m pine logs), `jammer` (guyed gin-pole loader with its steam donkey on a sled) |
| `blender/gilsonite.py` | Gilsonite mine props (U&W Gilsonite Draw): `--kind headframe` (four-post timber headframe over a cribbed shaft, sheave, bucket, plank hoist shed), `dump` (flat-topped waste dump, 4 m, plank runway; sits into a slope, no levelling), `wagon` (freight wagon with sacked ore) |
| `blender/dam.py` | Moon Lake dam's structure (U&W), fitted to the dam's ground from U&W `tools/dam_heights.py` (`--heights dam.npz`): riprap skin on the upstream face, crest road and guard rails, concrete spillway chute and weir with the road's bridge, gate tower and footbridge, outlet house and pipe. One prop at the spec's origin, no rotation; rebuild it if the terrain there changes |
| `blender/transload.py` | Wellington's gauge-transfer docks (U&W; second pass 2026-12-16): `--kind dock` (car-floor platform, board-and-batten transfer house with a sliding door at each car spot and deep eaves over the cars, agent's office, derrick, freight, ramps), `liquid` (brick pump house and stack, two receiving tanks, catwalks with gangways and swinging spouts along both tracks), `coal` (track-hopper house and drive house, enclosed conveyor gallery on braced bents, bin on braced bents over the 3 ft track with apron chutes), `stock` (pens with gates, feed shed, troughs and racks, windmill and tank, haystack, cleated chutes to both gauges). Every build prints CLEARANCE lines for geometry inside either track's car envelope; `--cars` puts car-sized blocks on the tracks in a preview |
| `blender/station_shelter.py` | Platform furniture for Wellington's union depot (U&W): `--kind shelter` (open shingled shelter, benches back to back, the station's name on both ends), `goods` (baggage wagons, trunks, crates, barrels), `front` (two lamps, milk cans, a bench, a hand truck) |
| `blender/falsefront.py` | Frame false-front store for the towns' main streets (`ws-falsefront-1..3`, `-offset` for a side door): `--front 1` white with green trim and a bracketed cornice, `2` buff with a stepped front, sign panel and hood, `3` a brick front with arched attic windows. Terrah's storefront-floor footprint, so it replaced the stores stacked from Terrah's parts (their roof striped the false front, 2026-12-21) one for one in every town |
| `blender/rrhotel.py` | Railroad hotel and eating house (`ws-railroad-hotel`, 2026-12-21; U&W Myton, where the Railroad Hotel mod's passengers stay overnight, and Wellington's Union Hotel for looks): a company-built two-storey brick hotel of the 1900s, 24 x 11 m under a hipped shingle roof, the lunch room and the dining room either side of the lobby facing the platform under a long veranda with a HOTEL sign, rooms upstairs, a one-storey kitchen wing at one end (32 m overall, 16.3 m deep with the steps and stoops), a street door at the back. Front toward Unity +X, the wing toward -Z; its own foundation mask levels the ground |
| `blender/oilplant.py` | Oil company bulk plant beside a house track (U&W Myton, Vernal): two horizontal tanks on saddles with a catwalk, oil house with a barrel platform, unloading riser at the track |
| `blender/frame.py` | Helpers for the frame buildings below: wall shells with openings, casings, doors, gables, porches, bays, chimneys |
| `blender/outbuildings.py` | Farm and lineside small stuff (U&W): `--kind shed --style 1..3`, `toolhouse --style 1..2`, `barn --style 1..2`, `coalbin`, `lumber`, `ties`, `gravel` |
| `blender/houses.py` | `--kind company --paint buff\|green\|red` (two-storey frame house), `section` (section house), `bunkhouse` |
| `blender/linedepot.py` | Line depots, `--size small\|medium\|large`; the bay windows' places are in U&W `tools/stations_to_map.py` BAYS |
| `blender/townbuildings.py` | `--kind store`, `postoffice`, `office`, `hotel` (each with `--paint`), `smithy --style 1..2`, `meetinghouse`, `school` |
| `blender/brickblock.py` | Party-wall brick commercial block: `--storeys 1\|2`, `--brick red\|buff\|brown\|white`, `--door centre\|side\|corner\|cornerleft`; `--tabernacle` for the brick meetinghouse |
| `blender/pens.py` | Plank stock pens: `--kind loading` (a chute at each end), `shearing` (pens and a shearing shed) |
| `blender/parts.py` | Shared parts for the larger buildings: walls with openings, brick piers, segmental arch rings, corbelled cornices, multi-pane sash windows, plank and folded-back doors, gable and shed roofs with fascia, brick and iron stacks, a water tank on its tower, wheelsets, a boiler on cribbing, cranes and runways, railings, ladders, lamps, freight |
| `blender/signs.py` | Signs, each lettered its own way so no two look like one shop made them (author, 2026-12-30). `face=` is a professional's lettering from the open-licensed fonts in `blender/fonts/` (SIL OFL), for stores, hotels and the Ewing works; `hand=1..4` is brush lettering drawn letter by letter, a different hand each, for the railroad and the small trades. Boards: `plain`, `planks`, `arched`, `clipped`, or none (painted on the wall) |
| `blender/ewing.py` | Ewing Locomotive Works (U&W Wellington): brick erecting shop (piers, arched windows, clerestory, travelling cranes, the works' name on the gable), frame car shop, blacksmith shop, boiler house and stack, water tank, office, yard clutter, over a 3 ft and a standard-gauge track 16.5 m apart. `--grade`, `--cross` from U&W `lore/wellington/ewing.py` |
| `blender/grime.py` | Dirt on every exported model: `MODELS` gives each a level, 0 (rock, earth, wire) to 4 (smelter, coal bins). Splash along the walls' feet, soot by the stacks and streaks are baked into a second UV set, which the game's shader reads as a tint, and the wear goes up with the level. `NO_GRIME=1` exports clean |
| `tools/pack_textures.py` | Recolours and packs textures into the game's layout (albedo, normal, metallic/AO/smoothness) |
| `tools/models.txt`, `tools/rebuild_models.py` | Every shipped model with the arguments it was built with, and a script that rebuilds them all (about 10 s) |
| `tools/HeadlessBuild.cs`, `tools/build.sh` | Headless ADK build: materials on the shared Environment shader, prefabs, bundle, install to ModDev |
| `pack/` | The asset pack: `Info.json`, `Definitions.json`, `Build.json`; `Models/` and `Textures/` are generated |
| `textures/` | Poly Haven CC0 sources (not committed; see `textures/SOURCES.md`) |

## Build

Needs Blender 4.2 (`C:\Users\dibuj\tools\blender-4.2`), Unity 6000.3.28f1 with a signed-in Hub, and the ADK clone at `C:\Users\dibuj\dev\railroader-adk`.

```
blender -b --factory-startup --python blender/enginehouse.py -- --stalls 2 --fbx pack/Models/enginehouse-2.fbx [--render preview.png]
blender -b --factory-startup --python blender/depot.py -- --fbx pack/Models/depot-union.fbx [--render preview.png --view street]
python tools/pack_textures.py
tools/build.sh
```

`build.sh` installs to the test copy's ModDev (see [Hostler](../Hostler/README.md)); `copies.py promote WesternStructures` takes it to the player's own game. An ADK build **mirrors** into ModDev, deleting files the pack lacks, so it must never point at a junctioned folder (such as `ModDev/UintahAndWestern`). Restart the game or reload the map to see changes. Keep each prop's textures under the ADK's 10 MB budget; the build log reports it.

## Conventions

- 1 Blender unit = 1 m. Origin at rail head on the building's centreline at the door face. In Unity the building runs along **-Z** from the doors.
- The FBX export **mirrors X**: Blender +Y is Unity -Z, and Blender +X is Unity **-X** (checked from the prefab bounds, 2026-12-13). Write props.json bounds from the build log's prefab bounds.
- Avoid coplanar faces (trim flush with the roof and the like): they z-fight in game. Offset by 5–35 mm.
- `kit.finish` turns the grain along each stick (`GRAIN`) and shades round things smooth (`smooth`). A new wooden material needs a line in `GRAIN`; a wall or roof material that should stay flat goes in `FLAT`.
- Gable roofs are two slabs (`parts.roof_slabs`), so the wall behind the overhang shows. Build the gable wall too, or pass `gable=` to `roof_gable`.
- Wear (the shader's brown grime) is set per material; the shader default of 1.0 is far too dirty.

## To do

- [ ] Enginehouse interior: rafters and trusses (author, 2026-12-09: "if we're gonna productionize this", not urgent)
- [ ] LODs and colliders (none yet)
- [ ] See the 2026-12-21 model pass in game: wood grain, round tanks and stacks, boarded gables, smelter end doors, pale lumber
- [ ] See the smelter slag bank in game: the smooth-edged version from 2026-12-14 only exported on 2026-12-21
- [ ] Depot: a station name board; see it and the platforms in game
- [ ] Smelter slag dump and office: see `lore/buildings.md` (Ewing works done 2026-12-16; false-front stores done 2026-12-21)
