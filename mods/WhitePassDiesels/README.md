# White Pass Diesels

`dibujaron/white-pass-diesels` (name provisional). Original models of the White Pass & Yukon's narrow-gauge diesels for Railroader MoW: first the GE 90-class "shovelnose" (1954–66, C-C, Alco 251; in game "GE 84-Ton C-C "Shovelnose"". GE's pattern GEX3341 is the nearest thing to an official name, but rests on railfan rosters; GE gave these export units no catalogue model name), later the MLW/Alco DL-535E (101 class). Each ships in a 3 ft version and a standard-gauge version. The standard-gauge one is plausible: GE built shovelnose-family units for export, some to standard gauge. This mod does not require the narrow-gauge mods.

Shipped liveries carry no White Pass herald or lettering. The default is green over yellow; players paint and letter it themselves.

| Path | What |
|---|---|
| `blender/shovelnose.py` | Parametric GE 90 body: one closed hull (rings to the cab, then the nose as a height field: raked profile, crowned face, 0.85 m plan corners, roll-over into the roof), one straight raked nose line from roof to plow toe (GE diagram), and in plan one smooth curve from side to side (`PLAN_DEPTH`, `PLAN_N`), given a 5 cm shell and with the windows cut through it (dark interior, glass in the openings, cab bulkhead); radiator housing, grilles, underframe; plow and plain pilot as separate models following the nose outline. `--render` preview (`--cam`, `--pilot`), `--side` ortho side view, `--export pack/` writes the FBXs, paint maps and the baked body textures (AO mask, grime albedo) |
| `blender/paintmap.py` | Paint schemes as rules on 3D position, rasterized into the body's UV space as control maps (R/G/B = Primary/Secondary/Tertiary, black = Extra/roof) |
| `tools/definitions.py` | Writes `pack/Definitions.json`: the loco and one CarStyle per scheme |
| `tools/build.sh`, `tools/LocoHeadlessBuild.cs` | Blender export, definitions, headless ADK build into `ModDev/WhitePassDiesels` (a plain folder) |
| `pack/` | Asset pack: `Info.json`, `Build.json` (bundles `PaintMaps/` by name), `Scripts/Main.rl` (Customize panel: paint zones, plow/pilot). `Models/`, `PaintMaps/`, utility textures and `Definitions.json` are generated |
| `reference/` | Photos, not committed (sources below): `shovelnose/` (GE diagram sheet and photos), `DL-535E/` (for the next loco) |

## Release

**0.3.2 (2026-12-29): Years of Service.** Both locos carry wear maps for Casper's mod (optional; see below). The models are unchanged.

**0.3.1 (2026-12-16): quality pass.** No more see-through louvres on either loco (from above or behind), no hole through the body behind the cab, the DL-535E's cab side window and twin headlights solid, and the DL-535E's box behind the cab no longer reaching into the cab. Found with `tools/qa.py` (truck swing clearance, back-face-culled renders, inside-out solids), after the Industrial Railways quality pass. The zip is `Documents/Railroader/Releases/WhitePassDiesels-0.3.1.zip`, a copy of the ModDev build.

**0.3.0 (2026-12-12): the DL-535E joins the shovelnose.** The MLW DL-535E (White Pass 100 class) in all four gauges, with the same schemes (White Pass, Durango & Silverton, Uintah & Western, Solid, Builder's Black), plow or pilot, and weathering; details in `DL535E.md`. Both locos gain a **metre-gauge** version (`gauge:metre`, shown with the Narrow Gauge mod). The default look on both is now a satin finish rather than gloss; Weathered adds the dirt. The zip is `Documents/Railroader/Releases/WhitePassDiesels-0.3.0.zip`, a copy of the ModDev build.

**0.2.0 (2026-12-11): the shovelnose alone, for Nexus.** Adds the 3 ft 6 in (Cape) version, schemes named by railroad (White Pass, Durango & Silverton, Uintah & Western, Solid; the game's ALW Diesel Standard shows Builder's Black, the base style) and gauge-family tags for Narrow Gauge 0.8.0. 0.1.0 was internal only. The zip is `Documents/Railroader/Releases/WhitePassDiesels-0.2.0.zip`, a copy of the ModDev build.

The DL-535E's goals, photo catalogue, dimensions and build passes are in `DL535E.md`.

## Build

`tools/build.sh` builds into `build/stage` and installs to the ModDev of the test copy (see [Hostler](../Hostler/README.md)) only when that copy is closed; otherwise run `tools/build.sh --install` afterwards. It needs Blender 4.2, Unity 6000.3.28f1 and the ADK clone. Conventions: Blender +Y is the nose, turned to Unity +Z at export; origin midway between the knuckles at rail head; `length` is 45'-7¾" over knuckles, since the game's `length` is the coupled pitch (couplers sit 0.276 m inside each end).

## Sources

- **GE diagram sheet** for WP&Y 90 (side elevation plus spec table): [wpyphotos.com/diesel/90class-specs-plans](https://wpyphotos.com/diesel/90class-specs-plans/index.php), image `gallery/90-diagram.jpg`. Key figures: 45'-7¾" inside knuckles, 21'-2½" between centre plates, 30'-9" total wheelbase, axles 57" + 60⅜", 34" wheels, 12'-4¾" to top of cab, 14'-1½" overall, 9'-6" over cab sheets, 10'-7¾" over bay windows, 167,400 lb loaded, 50,220 lb TE at 30%, 40 mph, Alco 251 at 800 hp, GE GT-584 generator, six GE-842 motors, 540 gal fuel (400 gal fill), 26° minimum curve.
- Photos: [wpyphotos.com](https://wpyphotos.com/diesel/diesel.html), per-unit pages (`/diesel/90/`, `/95/`, `/98/` and others).
- Photos the user found, in `reference/shovelnose/` and not committed (copyright with their photographers): `shovelnose.jpg` (99, modern, side), `shovelnose_2.jpeg` (93, weathered, tall stack), `shovelnose_3.webp` (95, tall stack plus heater stack), `shovelnose_trucks_1.jpg` (100, trucks and tanks), `shovelnose_trucks_2.jpeg` (93 at Whitehorse 1977, Doug Phillips), `shovelnose_truck_3.jpeg` (90, A.H. Morscher, the clearest truck view: equalizer and springs), `shovelnose_front.webp` (95, three-quarter front: plow, coupler, herald, windshields).
- Roster: [The Diesel Shop](https://thedieselshop.us/GE_Shovelnose.HTML). 92+ had the 900 hp 6-251B. Most units were repowered with Cummins engines from 2008 (CERES 140), so modern recordings are the wrong sound.
- Plans by mail (ordered, not yet received): White Pass fan list sheets LD-1a,b.

The side view is checked against the diagram by overlay (`--side`, then compositing at 131.7 px/m with the front knuckle at x = 178, rail at y = 686 in the 2184-px-wide view). Length, heights, trucks, windows, grilles and radiator housing line up.

## How a mod diesel works in game (decompile, 2026-12-09)

- **Definition:** `kind: DieselLocomotive` (`Model.Definition.Data.DieselLocomotiveDefinition`): `numMotors` must be 4 or 6, plus `notchRpm[9]`, `maxHorsepower`, `startingTractiveEffort`, `gearRatio`, `wheelDiameterIn`, `maxSpeedMph`, `maxVoltage`, `motorContinuousAmps`, and exactly one `rr/diesel-fuel` load slot. The truck comes from `truckIdentifier` as a separate model. The base-game SD7 uses `rr/truck.emd.flexcoil` (C-C).
- **Smoke:** a `DieselExhaust` component at each stack instantiates the game's `diesel-exhaust` prefab (`DieselExhaustParticleController`). Rate, size, velocity, lifetime and colour come from its `SmokeEffectProfile` curves, driven by `NormalizedExhaustOutput`. A throttle step darkens the smoke through `accelInfluence`. The shovelnose has one stack, so it gets one `DieselExhaust`.
- **Relay-only preferred** (user, 2026-12-10): the mod should ideally ship with no DLL. Before writing the sound/smoke DLL below, look for a Relay or definition route.
- **Sound, and the catch:** prime mover audio is a `PrimeMoverAudioPlayer` MonoBehaviour *inside the base models' prefabs*. Its `PrimeMoverAudioProfile` (ScriptableObject) holds 9 notch loops, 8 transitions up and 8 down. No definition component adds it, and the ADK can't attach game scripts to our prefab. That player also drives the smoke (`NormalizedExhaustOutputEvent`), so **without it the loco is silent and its exhaust never varies**. Plan: a small DLL patches `DieselLocomotive.DidLoadModels` (prefix) for our identifiers. It adds a `PrimeMoverAudioPlayer` to the body, with a profile borrowed from a loaded EMD model (via `ModelAssetManager` and `AssetLocator("rr/emd-sd7")`). Later it can use our own Alco clips, which means 25 clips in the same layout. The same DLL can clone the `SmokeEffectProfile` with heavier, darker curves for the Alco smoke.
- **Material mask:** in game, `CarShaderHelper` swaps the ADK's `Standard Car Shader Metallic (Shared)` for `… (Builtin)` (in `sharedassets4.assets`). That shader adds paint-map inputs (`_PAINTMAP_ENABLE`, `_PaintControlMap`, `_PaintColor1-3`, `_PaintParams*`), wear (`_Wear` defaults to 1, `_WearNoise`) and metal flake. `MaterialConfiguration.carPaintMap` only toggles the keyword. Mask channels: R metallic, **G an AO factor (1 = fully lit)**, A smoothness (times `_Smoothness`). This was settled by in-game tests. With G ≈ 0, the shaded side goes black (second test, and the fourth with G = 1 − AO). With G = AO, the sides are lit (third test). The base game's `*_MetalAOSm` masks *look* like G ≈ 0 on open panels when decoded with UnityPy, which misled the fourth build: don't trust that reading. The body mask carries the baked AO in G, and the plain masks have G = 255. The F7 instead uses `Standard Car Shader Specular (Shared)` (`_MainTex`, `_SpecGlossMap`, a separate `_OcclusionMap`).
- **Paint finish:** a plain `#hex` style colour has paint smoothness 0; `smooth(#hex, s)` and `metallic(#hex, m[, s])` set it explicitly (`Helpers.PaintMaterial`).
- **Paint:** data-driven. `RendererGroup` components with a `styleClass`, `styles` entries with `customize-color` (the SD7 exposes Primary, Underframe, Trucks, Handrails…), and `Decal` components for name and number. The ADK shared pack has `Standard Car Shader Metallic (Shared)` and the `rr/PaintMap*` Relay scripts that mod cars use for paint maps.
- **Cab controls are optional.** Cab controls (`RadialControl` and others) and gauges are optional components. Without them the player drives from the HUD. `Seat` components still give the cab camera.

## Plan

1. [x] Massing from the diagram, checked by overlay.
2. [x] Nose from photos: three windshield panes wrapping the corners, roof-edge headlight box, full-width plow in body colour (optional, with a plain pilot as the alternative).
3. [x] Export and pack: body, plow and pilot models; paint-map body (`Exterior Colorable`) plus colourable underframe, pilot, grilles and stack; box colliders on layer 8; a `MaterialMap` on each prefab. Standard gauge on the SD7's `rr/truck.emd.flexcoil`.
4. [ ] In game (first test 2026-12-09): spawns and runs. Feedback fixed: nose was a flat slab (now rebuilt from photos 95-389, 98-184, 90-812); the paint showed behind the window glass (windows now cut through the shell); body looked like a default material (flat white albedo, 0.55 smoothness: now a baked AO/grime albedo, 0.35, smooth normals). The Bell component threw an NRE (`BellComponentBuilder` needs an Animator on the model) and is left out until the model has one. Second test: the nose still bulged like a tram, and shaded sides were black. The nose is now one straight raked line from the roof corner to the plow toe, measured off the GE diagram (0.242 m back per m up, toe 0.15 m above rail) and checked by overlay; 0.70 m plan corners, nearly flat face, riveted ledge at the top of the main sill. The black shading came from the mask textures (see "Material mask"). Still to check: spawn, scale and orientation, trucks, couplers, paint schemes, plow/pilot switch, decal placement, cab seats. Then the sound/smoke DLL.
   **Open after the third test (2026-12-09, build uncommitted at the time):**
   - **Roof black: not our bug.** The third-party livery "ALW Diesel Standard" (from another mod) applies to every diesel and paints our Extra zone black. With our own schemes the roof is correct (fourth test, 2026-12-10).
   - **Face too flat in plan: done, and the user approves (fourth test).** Still to do: a logo or herald on the nose (as on the F7). The face is now a quarter-ellipse each way, tangent to the sides, 0.75 m deep, with the outer windshields square to it. Notes kept for reference: the side profile is now right (straight line, matches the diagram). Across the front, the user wants one smooth curve from side to side, with no flat centre and corners (a "shovel"). Replace the CROWN plus R_PLAN corner roll in `nose_y` with a single plan curve (e.g. an ellipse or superellipse from side to side), keeping the outer windshields on it.
   - **Colours and finish (2026-12-10): built, awaiting a test.** A plain hex in a paint-map zone gives smoothness 0 (`Helpers.PaintMaterial`), which is dead matte and gave the flat, cartoon shading next to the F7. Every zone is now `smooth(#hex, 0.45)`. Colours come from the game's F7 palette: green `2A5038`, yellow `E6BA23` (was `1E5A34` / `E2AC22`, too saturated and orange in game).
5. [x] Paint schemes, named by railroad and shared with the DL-535E: White Pass (default, two-tone with nose wings), Durango & Silverton (orange over maroon, the same wings), Uintah & Western (belt stripe with the nose chevron), Builder's Black (black with an aluminium stripe: the base style, shown by the game's ALW Diesel Standard), Solid. All four zones can be edited in Customize.
6. [ ] Own C-C truck model (GE, 34" wheels) at both gauges. The 3 ft variant is a second definition (`wpy-shovelnose-n3`) tagged `gauge:3ft` with `visibleInPlacer: false`. The Narrow Gauge base mod (from this change on) reads the tag and shows it, so this mod stays data-only, with no dependency on the base mod.
7. [ ] Surface pass (2026-12-10, built, awaiting a test). `blender/surface.py` writes textures from 3D-position rules, like the paint maps. A 4096 normal map carries the panel seams, the roof lap seam, roof seams, access-door outlines with latches, and rivets on the sill ledge, the seams and the roof. Features are at least 2 texels (~1.2 cm) wide, because narrower ones vanished. Two albedo + mask looks, **clean** (default) and **weathered** (photo of 93: road dirt low down, streaks, rust under the louvres, stack soot, duller gloss where grimy). An inline car script swaps them with `material.setTexture` (Customize > Weathering), so no DLL is needed. Geometry from the photos (93, 95, 99): the six engine-room openings are **louvres** with angled slats, not windows. The stack is an option: **Short** (default) or **Alco (tall)** with the small round cab-heater stack (photo of 95). Each has its own `DieselExhaust` at its top. Round headlight lenses front and rear; no coupler shanks of our own (the game draws the couplers). Fifth test: weathering works; rivets were too faint (now 6.5 mm tall, 15–16 mm radius); grilles and the radiator housing read flat. Those are now framed grilles with depth: vertical bars on the radiator grille, horizontal shutters on the small rear grille and the housing sides, a fan grating on top. First small parts (`greeblies`): grab irons at the cab door, cab front and rear corners, door handles, steps under the cab doors (Pilot colour), red marker lights on the nose corners, the rear door frame and the rear ladder. Grab irons have their own colour group, Handrails (default: the upper colour). Sixth test: paint matte next to the shiny F7, and the colours off. The material's `_Smoothness` (was 0.35) seems to multiply the zone finish, so it is now 1.0 with paint `smooth(#hex, 0.8)`. Colours are now WP-like: green `3A6B3A`, yellow `E8BC3C` (photo of 95). The stacks have a rounded section with a flange, a lip and a dark opening. The plow and pilot have a hooded coupler pocket (the coupler poked through bare sheet), three MU/air hoses each side hanging in a sag (`tube()`), and on the plow, grab rails following its face and foot steps.
8. [ ] Details: eventually to the F7's level. That means door handholds, grab irons, rivets, handrails, steps, horns, headlights (`Headlight` components), number boards and the snow plow option. Opening doors are not wanted. (The interior was not either, until players asked: see "Cab".)
9. [x] DL-535E.
10. [ ] Cab interiors and the bell, asked for in the Nexus comments (Dec 2026). First pass built 2026-12-30, then **shelved** by the author: weak interiors, better than nothing (see "Cab"). Not released.
11. [ ] Headlight size: one comment (13 Dec 2026) says the light objects could be "more properly sized". Not looked at yet.

## Cab (2026-12-30)

**Shelved after the first pass (author, 2026-12-30).** To pick up again: the interiors are plain and need more detail; the doors don't open, so the player can't walk out of the cab; faint jagged shading high on the DL-535E's side wall in sun; the bell's sound and dragging the levers have not been tried in game.

`blender/cab.py` builds one interior for both locos: painted lining, floor, control stand, brake valves, gauge panel, two seats, electrical cabinet. Its numbers also place the game components (`cab_components` in `tools/definitions.py`), so model and controls move together. Preview: `--cab engineer=out.png` (also `ahead`, `conductor`, `back`) on either loco script.

- **What is known and what is not.** No photo of either cab's inside was found (searched wpyphotos.com, whitepassfan.net, okthepk.ca and hawkinsrails.net, not every page). The shell, the windows, the engineer's place on the right (90 at Skagway, 1990, whitepassfan.net) and the DL-535E's 26-L brakes (Alco data sheet MI-10120, wpyphotos.com) are from evidence. The furniture and its colour are a plausible stand-in. Replace it if photos turn up.
- **Controls:** throttle, reverser, horn, independent and train brake are `RadialControl`s, each on its own animated part. The bell valve is a `ToggleAnimation` on the `bell` key, as on the SD7. Ammeter, speedometer and two air gauges are the game's own.
- **Bell:** `BellComponentBuilder` takes the Animator from the model's `AnimationMap` object, and our bodies had neither (the NRE of the first test). `SetUpCab` in `tools/LocoHeadlessBuild.cs` now adds both. The bell itself doesn't swing.
- **Seat height:** the game puts the eyes 0.78 m above a `Seat` (feet 0.47 below it, `eyeHeightSeated` 1.25). The old seats were set as if at eye height, which put the eyes near the ceiling (shovelnose) or above the roof (DL-535E).
- Customize > Paint has a **Cab Interior** colour. The Customize lists in `Main.rl` also lacked the two metre-gauge locos; added.

## Years of Service (2026-12-29, optional: Casper's mod, Nexus 2790)

The pack carries its own wear maps (`years-of-service.json` and `wear/`), made by `tools/years-of-service/wear.py` with the mod's Modder Kit at the end of `tools/build.sh`. Without the mod they are never read. They work with Customize > Weathering: that option swaps the body's textures, which would hide the body from the mod, so the weathered textures are listed as the same sheet as the clean ones. The mod's rust then goes on top of whichever look is chosen, and at full condition only our look shows. The cab interior, lamps and markers don't wear.

## Trucks (2026-12-10)

Our own GE C-C truck, `blender/truck.py`, modelled from side photos of 90, 93 and 100. It has a straight upper frame rail with a cast web behind it. Below the rail runs a wavy equalizer bar: flat over each journal box, then an S-bend down to a flat dip between the axles. Coil spring nests stand in those dips under the rail. There are round journal box lids and brake cylinders on top. Motors and brake shoes sit inside.

- **Axle spacing.** The game mounts both trucks in the same orientation, so the axle spacing is the mean of the diagram's 57" and 60 3/8", on both sides of the middle axle.
- **Packs.** There is one model per gauge: `wpy-ge-truck-sg` (56.5") and `wpy-ge-truck-n3` (36"). The headless build puts each `wheelset{i}_*` mesh under a `Wheelset{i}` transform at its axle, with identity rotation. The game spins each wheelset about local X.
- **Brake clip.** The build adds an AnimationMap with a `Brakes` clip. The clip is a placeholder: the shoes don't move yet.
- **Locos.** `dibujaron/wpy-shovelnose` runs on the SG truck. `dibujaron/wpy-shovelnose-3ft` is tagged `gauge:3ft`, hidden in the placer, and runs on the n3 truck. Its id must not end in `-n3`: the kitbash mod narrows the trucks of any `dibujaron/*-n3` car.

## Punch list (2026-12-10, after the first truck test)

Done in game: our own GE C-C truck at both gauges (the 3 ft loco loads and runs), and the wheels turn. Built since that test, not yet checked in game:
- **Truck web.** The web behind the equalizer ended too low and hid the upper wheels. That is why the Trucks colour seemed to paint half the wheels. It now stops at the bar.
- **Name.** Unquoted: `GE 84-Ton C-C Shovelnose`.
- **Lettering.** Belt Stripe and Solid letter in cream. They were red on red and blue on blue.
- **Undercarriage pass.** The fuel tank has chamfered edges, straps, fillers and a sight gauge. The air reservoirs hang on bands and hangers (they floated before). Pipe runs and conduit go under the sill, with junction boxes.

Front pass (2026-12-11, built, not yet checked in game), from `reference/shovelnose/shovelnose_front.webp` and photos 90-807, 95-389:
- **Plow.** Wraps further back along the sides (`PLOW_WINGS` 1.0, was 0.6). The profile (`plow_offset`) runs straight through a riveted band at the top, hollows back (`PLOW_RECESS`), then sweeps forward into a pronounced foot. The toe stays where it was, 9 cm behind the knuckle.
- **Riveted band** across the top of the plow, two rows of rivets.
- **Coupler.** A striker casting standing proud of the plow (Underframe colour), with a face plate and gussets, in place of the recessed hood.
- **Bars.** A train line with angle cocks under the band, a cut lever on brackets with its handle bent down, and the grab bars lower on the plow face.
- **Hoses** hang from the angle cocks and keep 7 cm clear of the plow face down to the glad hands.
- **Box above the herald** under the middle windshield.
- **Two small doors** under the outer windshields: a raised frame and a latch.
- **Outer windshields.** The top edge drops toward the outside and the outer edge leans in (`OUTER_DROP`, `OUTER_LEAN`), following the roof roll-over.
- **Wipers** on all three windshields, parked.
- **Marker lights** moved up to just below the outer windshields, in square housings (they were round, at the belt).
- **Footholds** on the sill ledge either side of the herald.

Second test (2026-12-11): front pass approved ("looks pretty good"). Fixed since, not yet checked in game:
- **Plow z-fighting** at its top edge: the wing's outer sheet was coplanar with the body sides over the top 3 cm. The skirt's outer sheet now stands 4 mm proud (`PROUD`).
- **Plow swoop** more pronounced, as on 90 and 99: deeper hollow (`PLOW_RECESS` 0.17), the foot flaring later (t^4), and the wing's lower edge sweeping up in a curve (8 columns, squared).
- **Stacks transparent from inside/above.** The open pocket's normals were recalculated outward, so its inside was culled. The stack meshes are now wound by hand (`recalc=False`); a check in Blender finds no wrong-facing side faces. The opening is 20 cm deep (was 5 cm). The earlier "flat brown shape" didn't come back.
- **Window surrounds** from the close photo of 99: each windshield sits in a broad flat raised frame (7 cm) whose top edge stands further out, the eyebrow. The cab side and door windows have a thin rim (`window_trim`).
- **Headlight** after the F7: a chrome bezel, a deep conical chrome reflector (a closed thin shell, so its inside faces out), the bulb at its apex and a clear lens. New material `Chrome` (metal mask, smoothness 0.95).
- **New scheme "Uintah & Western"**: the Belt Stripe colours with the stripe sweeping down the nose in the wings chevron (`stripewings`), cross-promotion for the map. The default stays White Pass green and yellow with wings. Loco base trim colours (pilot, handrails, lettering) now follow the first scheme (`scheme_trim`).

Third test (2026-12-11): "really coming together", releasable once these are fixed (built, not yet checked):
- **Coupler too long.** The game draws its coupler at the definition's knuckle line. The coupled `length` is now the diagram's figure less 8 cm each end (`COUPLER_IN`, in both `shovelnose.py` and `definitions.py`), 13.753 m. The striker follows in, and the plow toe (`TOE_SCOOP` 0.12) stays 3 cm behind the knuckle.
- **Headlight rim too strong, and the headlight invisible from behind.** The housing was an open tube with flippable normals. It is now one revolved closed solid in body colour, with a rolled lip and a slim chrome bezel inside it.
- **Mirrors** at the front edge of the cab side windows (photo of 99): a head with an aluminium back and a glass face aft, on two arms from a hinge post.

Still open:
1. **Tall stack shows wrong in game.** There's a flat brown shape where the stack should be and an odd wedge at the heater stack. The exported FBX checks out: 0.76 m tall, normals outward, like the short stack. Next step: side-on screenshots with Short and with Alco (tall).
2. **Nose herald** (decal spot), carried over.
3. **Brake shoes move** (the truck's `Brakes` clip is a placeholder).
4. **Sound DLL** (EMD prime mover from the SD7), carried over.
5. Headlight: the photos show a twin-lens rectangular housing on the roof roll-over; ours is the round single lamp that matches the game's round `Headlight`. Left as is unless it bothers in game.

## How a mod diesel works in game (decompile, 2026-12-09)

- **Definition:** `kind: DieselLocomotive` (`Model.Definition.Data.DieselLocomotiveDefinition`): `numMotors` must be 4 or 6, plus `notchRpm[9]`, `maxHorsepower`, `startingTractiveEffort`, `gearRatio`, `wheelDiameterIn`, `maxSpeedMph`, `maxVoltage`, `motorContinuousAmps`, and exactly one `rr/diesel-fuel` load slot. The truck comes from `truckIdentifier` as a separate model. The base-game SD7 uses `rr/truck.emd.flexcoil` (C-C).
- **Smoke:** a `DieselExhaust` component at each stack instantiates the game's `diesel-exhaust` prefab (`DieselExhaustParticleController`). Rate, size, velocity, lifetime and colour come from its `SmokeEffectProfile` curves, driven by `NormalizedExhaustOutput`. A throttle step darkens the smoke through `accelInfluence`. The shovelnose has one stack, so it gets one `DieselExhaust`.
- **Relay-only preferred** (user, 2026-12-10): the mod should ideally ship with no DLL. Before writing the sound/smoke DLL below, look for a Relay or definition route.
- **Sound, and the catch:** prime mover audio is a `PrimeMoverAudioPlayer` MonoBehaviour *inside the base models' prefabs*. Its `PrimeMoverAudioProfile` (ScriptableObject) holds 9 notch loops, 8 transitions up and 8 down. No definition component adds it, and the ADK can't attach game scripts to our prefab. That player also drives the smoke (`NormalizedExhaustOutputEvent`), so **without it the loco is silent and its exhaust never varies**. Plan: a small DLL patches `DieselLocomotive.DidLoadModels` (prefix) for our identifiers. It adds a `PrimeMoverAudioPlayer` to the body, with a profile borrowed from a loaded EMD model (via `ModelAssetManager` and `AssetLocator("rr/emd-sd7")`). Later it can use our own Alco clips, which means 25 clips in the same layout. The same DLL can clone the `SmokeEffectProfile` with heavier, darker curves for the Alco smoke.
- **Material mask:** in game, `CarShaderHelper` swaps the ADK's `Standard Car Shader Metallic (Shared)` for `… (Builtin)` (in `sharedassets4.assets`). That shader adds paint-map inputs (`_PAINTMAP_ENABLE`, `_PaintControlMap`, `_PaintColor1-3`, `_PaintParams*`), wear (`_Wear` defaults to 1, `_WearNoise`) and metal flake. `MaterialConfiguration.carPaintMap` only toggles the keyword. Mask channels: R metallic, **G an AO factor (1 = fully lit)**, A smoothness (times `_Smoothness`). This was settled by in-game tests. With G ≈ 0, the shaded side goes black (second test, and the fourth with G = 1 − AO). With G = AO, the sides are lit (third test). The base game's `*_MetalAOSm` masks *look* like G ≈ 0 on open panels when decoded with UnityPy, which misled the fourth build: don't trust that reading. The body mask carries the baked AO in G, and the plain masks have G = 255. The F7 instead uses `Standard Car Shader Specular (Shared)` (`_MainTex`, `_SpecGlossMap`, a separate `_OcclusionMap`).
- **Paint finish:** a plain `#hex` style colour has paint smoothness 0; `smooth(#hex, s)` and `metallic(#hex, m[, s])` set it explicitly (`Helpers.PaintMaterial`).
- **Paint:** data-driven. `RendererGroup` components with a `styleClass`, `styles` entries with `customize-color` (the SD7 exposes Primary, Underframe, Trucks, Handrails…), and `Decal` components for name and number. The ADK shared pack has `Standard Car Shader Metallic (Shared)` and the `rr/PaintMap*` Relay scripts that mod cars use for paint maps.
- **No cab interior needed.** Cab controls (`RadialControl` and others) and gauges are optional components. Without them the player drives from the HUD. `Seat` components still give the cab camera.

## Plan

1. [x] Massing from the diagram, checked by overlay.
2. [x] Nose from photos: three windshield panes wrapping the corners, roof-edge headlight box, full-width plow in body colour (optional, with a plain pilot as the alternative).
3. [x] Export and pack: body, plow and pilot models; paint-map body (`Exterior Colorable`) plus colourable underframe, pilot, grilles and stack; box colliders on layer 8; a `MaterialMap` on each prefab. Standard gauge on the SD7's `rr/truck.emd.flexcoil`.
4. [ ] In game (first test 2026-12-09): spawns and runs. Feedback fixed: nose was a flat slab (now rebuilt from photos 95-389, 98-184, 90-812); the paint showed behind the window glass (windows now cut through the shell); body looked like a default material (flat white albedo, 0.55 smoothness: now a baked AO/grime albedo, 0.35, smooth normals). The Bell component threw an NRE (`BellComponentBuilder` needs an Animator on the model) and is left out until the model has one. Second test: the nose still bulged like a tram, and shaded sides were black. The nose is now one straight raked line from the roof corner to the plow toe, measured off the GE diagram (0.242 m back per m up, toe 0.15 m above rail) and checked by overlay; 0.70 m plan corners, nearly flat face, riveted ledge at the top of the main sill. The black shading came from the mask textures (see "Material mask"). Still to check: spawn, scale and orientation, trucks, couplers, paint schemes, plow/pilot switch, decal placement, cab seats. Then the sound/smoke DLL.
   **Open after the third test (2026-12-09, build uncommitted at the time):**
   - **Roof black: not our bug.** The third-party livery "ALW Diesel Standard" (from another mod) applies to every diesel and paints our Extra zone black. With our own schemes the roof is correct (fourth test, 2026-12-10).
   - **Face too flat in plan: done, and the user approves (fourth test).** Still to do: a logo or herald on the nose (as on the F7). The face is now a quarter-ellipse each way, tangent to the sides, 0.75 m deep, with the outer windshields square to it. Notes kept for reference: the side profile is now right (straight line, matches the diagram). Across the front, the user wants one smooth curve from side to side, with no flat centre and corners (a "shovel"). Replace the CROWN plus R_PLAN corner roll in `nose_y` with a single plan curve (e.g. an ellipse or superellipse from side to side), keeping the outer windshields on it.
   - **Colours and finish (2026-12-10): built, awaiting a test.** A plain hex in a paint-map zone gives smoothness 0 (`Helpers.PaintMaterial`), which is dead matte and gave the flat, cartoon shading next to the F7. Every zone is now `smooth(#hex, 0.45)`. Colours come from the game's F7 palette: green `2A5038`, yellow `E6BA23` (was `1E5A34` / `E2AC22`, too saturated and orange in game).
5. [x] Paint schemes, named by railroad and shared with the DL-535E: White Pass (default, two-tone with nose wings), Durango & Silverton (orange over maroon, the same wings), Uintah & Western (belt stripe with the nose chevron), Builder's Black (black with an aluminium stripe: the base style, shown by the game's ALW Diesel Standard), Solid. All four zones can be edited in Customize.
6. [ ] Own C-C truck model (GE, 34" wheels) at both gauges. The 3 ft variant is a second definition (`wpy-shovelnose-n3`) tagged `gauge:3ft` with `visibleInPlacer: false`. The Narrow Gauge base mod (from this change on) reads the tag and shows it, so this mod stays data-only, with no dependency on the base mod.
7. [ ] Surface pass (2026-12-10, built, awaiting a test). `blender/surface.py` writes textures from 3D-position rules, like the paint maps. A 4096 normal map carries the panel seams, the roof lap seam, roof seams, access-door outlines with latches, and rivets on the sill ledge, the seams and the roof. Features are at least 2 texels (~1.2 cm) wide, because narrower ones vanished. Two albedo + mask looks, **clean** (default) and **weathered** (photo of 93: road dirt low down, streaks, rust under the louvres, stack soot, duller gloss where grimy). An inline car script swaps them with `material.setTexture` (Customize > Weathering), so no DLL is needed. Geometry from the photos (93, 95, 99): the six engine-room openings are **louvres** with angled slats, not windows. The stack is an option: **Short** (default) or **Alco (tall)** with the small round cab-heater stack (photo of 95). Each has its own `DieselExhaust` at its top. Round headlight lenses front and rear; no coupler shanks of our own (the game draws the couplers). Fifth test: weathering works; rivets were too faint (now 6.5 mm tall, 15–16 mm radius); grilles and the radiator housing read flat. Those are now framed grilles with depth: vertical bars on the radiator grille, horizontal shutters on the small rear grille and the housing sides, a fan grating on top. First small parts (`greeblies`): grab irons at the cab door, cab front and rear corners, door handles, steps under the cab doors (Pilot colour), red marker lights on the nose corners, the rear door frame and the rear ladder. Grab irons have their own colour group, Handrails (default: the upper colour). Sixth test: paint matte next to the shiny F7, and the colours off. The material's `_Smoothness` (was 0.35) seems to multiply the zone finish, so it is now 1.0 with paint `smooth(#hex, 0.8)`. Colours are now WP-like: green `3A6B3A`, yellow `E8BC3C` (photo of 95). The stacks have a rounded section with a flange, a lip and a dark opening. The plow and pilot have a hooded coupler pocket (the coupler poked through bare sheet), three MU/air hoses each side hanging in a sag (`tube()`), and on the plow, grab rails following its face and foot steps.
8. [ ] Details: eventually to the F7's level. That means door handholds, grab irons, rivets, handrails, steps, horns, headlights (`Headlight` components), number boards and the snow plow option. Opening doors and a good interior are not wanted.
9. [ ] DL-535E.

## Trucks (2026-12-10)

Our own GE C-C truck, `blender/truck.py`, modelled from side photos of 90, 93 and 100. It has a straight upper frame rail with a cast web behind it. Below the rail runs a wavy equalizer bar: flat over each journal box, then an S-bend down to a flat dip between the axles. Coil spring nests stand in those dips under the rail. There are round journal box lids and brake cylinders on top. Motors and brake shoes sit inside.

- **Axle spacing.** The game mounts both trucks in the same orientation, so the axle spacing is the mean of the diagram's 57" and 60 3/8", on both sides of the middle axle.
- **Packs.** There is one model per gauge: `wpy-ge-truck-sg` (56.5") and `wpy-ge-truck-n3` (36"). The headless build puts each `wheelset{i}_*` mesh under a `Wheelset{i}` transform at its axle, with identity rotation. The game spins each wheelset about local X.
- **Brake clip.** The build adds an AnimationMap with a `Brakes` clip. The clip is a placeholder: the shoes don't move yet.
- **Locos.** `dibujaron/wpy-shovelnose` runs on the SG truck. `dibujaron/wpy-shovelnose-3ft` is tagged `gauge:3ft`, hidden in the placer, and runs on the n3 truck. Its id must not end in `-n3`: the kitbash mod narrows the trucks of any `dibujaron/*-n3` car.

## Punch list (2026-12-10, after the first truck test)

Done in game: our own GE C-C truck at both gauges (the 3 ft loco loads and runs), and the wheels turn. Built since that test, not yet checked in game:
- **Truck web.** The web behind the equalizer ended too low and hid the upper wheels. That is why the Trucks colour seemed to paint half the wheels. It now stops at the bar.
- **Name.** Unquoted: `GE 84-Ton C-C Shovelnose`.
- **Lettering.** Belt Stripe and Solid letter in cream. They were red on red and blue on blue.
- **Undercarriage pass.** The fuel tank has chamfered edges, straps, fillers and a sight gauge. The air reservoirs hang on bands and hangers (they floated before). Pipe runs and conduit go under the sill, with junction boxes.

Open. Front items come from `reference/shovelnose/shovelnose_front.webp`:
1. **Tall stack shows wrong in game.** There's a flat brown shape where the stack should be and an odd wedge at the heater stack. The exported FBX checks out: 0.76 m tall, normals outward, like the short stack. Next step: side-on screenshots with Short and with Alco (tall).
2. **Plow curved.** The lower plow wraps round more, with a more pronounced foot. Re-hang the hoses to dangle free of it afterwards.
3. **Coupler mount protrudes.** A striker/pocket casting standing proud of the plow, not a recessed hood.
4. **Bars above the coupler.** Cut lever and grab/lift bars.
5. **Box above the herald.** Something sticks out of the nose above the eagle (bell or light housing?).
6. **Two small doors** in the nose below the outer windshields.
7. **Windshield shapes.** The outer windows differ from the middle one (sloped outer edge).
8. **Windshield wipers** on each window.
9. **Nose herald** (decal spot), carried over.
10. **Brake shoes move** (the truck's `Brakes` clip is a placeholder).
11. **Sound DLL** (EMD prime mover from the SD7), carried over.

## Next (author, 2026-12-16)

1. **WP&YR diesel switcher** ("so simple as to be... pretty easy"). Candidates: GE 25-ton Nos. 1-2 (1947, ex-Colorado Fuel & Iron 6/10, 150 hp, bought after the 1969 roundhouse fire) and GE 76-ton No. 81 (1957, ex-US Army 3000 multi-gauge test engine, 800 hp, Skagway switching). No diagram sheets online; photos on whitepassfan.net (`/engines/diesel-engines/1---2-general-electric/`, `/81-general-electric/`). **Author's pick (2026-12-16): the GE 25-ton Nos. 1-2.** Built alongside the Sumpter Valley 2-6-6-2 (see `mods/ThreeFootSteam/SV-2-6-6-2.md/NOTES.md`).
   Photos in `reference/ge25/` (whitepassfan, Boerries Burkhardt and others; six, 1972-1981): single end cab, deep frame hiding the wheels, radiator at the hood end, Nos. 1 and 2 in green/yellow, 2 later cream and black with chevrons. Game check needed: the diesel definition wants `numMotors` 4 or 6, and this has two axles (do it like the mine car: one-axle trucks).
