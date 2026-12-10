# White Pass Diesels

`dibujaron/white-pass-diesels` (name provisional). Original models of the White Pass & Yukon's narrow-gauge diesels for Railroader MoW: first the GE 90-class "shovelnose" (1954–66, C-C, Alco 251), later the MLW/Alco DL-535E (101 class). Each ships in a 3 ft version and a standard-gauge version. The standard-gauge one is plausible: GE built shovelnose-family units for export, some to standard gauge. This mod does not require the narrow-gauge mods.

Shipped liveries carry no White Pass herald or lettering. The default is green over yellow; players paint and letter it themselves.

| Path | What |
|---|---|
| `blender/shovelnose.py` | Parametric GE 90 body: one closed hull (rings to the cab, then the nose as a height field: raked profile, crowned face, 0.85 m plan corners, roll-over into the roof), one straight raked nose line from roof to plow toe (GE diagram), given a 5 cm shell and with the windows cut through it (dark interior, glass in the openings, cab bulkhead); radiator housing, grilles, underframe; plow and plain pilot as separate models following the nose outline. `--render` preview (`--cam`, `--pilot`), `--side` ortho side view, `--export pack/` writes the FBXs, paint maps and the baked body textures (AO mask, grime albedo) |
| `blender/paintmap.py` | Paint schemes as rules on 3D position, rasterized into the body's UV space as control maps (R/G/B = Primary/Secondary/Tertiary, black = Extra/roof) |
| `tools/definitions.py` | Writes `pack/Definitions.json`: the loco and one CarStyle per scheme |
| `tools/build.sh`, `tools/LocoHeadlessBuild.cs` | Blender export, definitions, headless ADK build into `ModDev/WhitePassDiesels` (a plain folder) |
| `pack/` | Asset pack: `Info.json`, `Build.json` (bundles `PaintMaps/` by name), `Scripts/Main.rl` (Customize panel: paint zones, plow/pilot). `Models/`, `PaintMaps/`, utility textures and `Definitions.json` are generated |
| `reference/` | GE diagram sheet and photos (not committed; sources below) |

## Build

`tools/build.sh` needs Blender 4.2, Unity 6000.3.28f1 and the ADK clone. Conventions: Blender +Y is the nose, turned to Unity +Z at export; origin midway between the knuckles at rail head; `length` is 45'-7¾" over knuckles, since the game's `length` is the coupled pitch (couplers sit 0.276 m inside each end).

## Sources

- **GE diagram sheet** for WP&Y 90 (side elevation plus spec table): [wpyphotos.com/diesel/90class-specs-plans](https://wpyphotos.com/diesel/90class-specs-plans/index.php), image `gallery/90-diagram.jpg`. Key figures: 45'-7¾" inside knuckles, 21'-2½" between centre plates, 30'-9" total wheelbase, axles 57" + 60⅜", 34" wheels, 12'-4¾" to top of cab, 14'-1½" overall, 9'-6" over cab sheets, 10'-7¾" over bay windows, 167,400 lb loaded, 50,220 lb TE at 30%, 40 mph, Alco 251 at 800 hp, GE GT-584 generator, six GE-842 motors, 540 gal fuel (400 gal fill), 26° minimum curve.
- Photos: [wpyphotos.com](https://wpyphotos.com/diesel/diesel.html), per-unit pages (`/diesel/90/`, `/95/`, `/98/` and others).
- Roster: [The Diesel Shop](https://thedieselshop.us/GE_Shovelnose.HTML). 92+ had the 900 hp 6-251B. Most units were repowered with Cummins engines from 2008 (CERES 140), so modern recordings are the wrong sound.
- Plans by mail (ordered, not yet received): White Pass fan list sheets LD-1a,b.

The side view is checked against the diagram by overlay (`--side`, then compositing at 131.7 px/m with the front knuckle at x = 178, rail at y = 686 in the 2184-px-wide view). Length, heights, trucks, windows, grilles and radiator housing line up.

## How a mod diesel works in game (decompile, 2026-12-09)

- **Definition:** `kind: DieselLocomotive` (`Model.Definition.Data.DieselLocomotiveDefinition`): `numMotors` must be 4 or 6, plus `notchRpm[9]`, `maxHorsepower`, `startingTractiveEffort`, `gearRatio`, `wheelDiameterIn`, `maxSpeedMph`, `maxVoltage`, `motorContinuousAmps`, and exactly one `rr/diesel-fuel` load slot. The truck comes from `truckIdentifier` as a separate model. The base-game SD7 uses `rr/truck.emd.flexcoil` (C-C).
- **Smoke:** a `DieselExhaust` component at each stack instantiates the game's `diesel-exhaust` prefab (`DieselExhaustParticleController`). Rate, size, velocity, lifetime and colour come from its `SmokeEffectProfile` curves, driven by `NormalizedExhaustOutput`. A throttle step darkens the smoke through `accelInfluence`. The shovelnose has one stack, so it gets one `DieselExhaust`.
- **Sound, and the catch:** prime mover audio is a `PrimeMoverAudioPlayer` MonoBehaviour *inside the base models' prefabs*. Its `PrimeMoverAudioProfile` (ScriptableObject) holds 9 notch loops, 8 transitions up and 8 down. No definition component adds it, and the ADK can't attach game scripts to our prefab. That player also drives the smoke (`NormalizedExhaustOutputEvent`), so **without it the loco is silent and its exhaust never varies**. Plan: a small DLL patches `DieselLocomotive.DidLoadModels` (prefix) for our identifiers. It adds a `PrimeMoverAudioPlayer` to the body, with a profile borrowed from a loaded EMD model (via `ModelAssetManager` and `AssetLocator("rr/emd-sd7")`). Later it can use our own Alco clips, which means 25 clips in the same layout. The same DLL can clone the `SmokeEffectProfile` with heavier, darker curves for the Alco smoke.
- **Material mask:** the car shader reads `_MetallicGlossMap` as a mask: R metallic, **G ambient occlusion**, A smoothness (times `_Smoothness`). A texture with G = 0 removes all ambient light, so shaded sides go black and lit ones look harsh (our first build did this). The body's mask carries baked AO in G; the other parts use plain white-G masks.
- **Paint finish:** a plain `#hex` style colour has paint smoothness 0; `smooth(#hex, s)` and `metallic(#hex, m[, s])` set it explicitly (`Helpers.PaintMaterial`).
- **Paint:** data-driven. `RendererGroup` components with a `styleClass`, `styles` entries with `customize-color` (the SD7 exposes Primary, Underframe, Trucks, Handrails…), and `Decal` components for name and number. The ADK shared pack has `Standard Car Shader Metallic (Shared)` and the `rr/PaintMap*` Relay scripts that mod cars use for paint maps.
- **No cab interior needed.** Cab controls (`RadialControl` and others) and gauges are optional components. Without them the player drives from the HUD. `Seat` components still give the cab camera.

## Plan

1. [x] Massing from the diagram, checked by overlay.
2. [x] Nose from photos: three windshield panes wrapping the corners, roof-edge headlight box, full-width plow in body colour (optional, with a plain pilot as the alternative).
3. [x] Export and pack: body, plow and pilot models; paint-map body (`Exterior Colorable`) plus colourable underframe, pilot, grilles and stack; box colliders on layer 8; a `MaterialMap` on each prefab. Standard gauge on the SD7's `rr/truck.emd.flexcoil`.
4. [ ] In game (first test 2026-12-09): spawns and runs. Feedback fixed: nose was a flat slab (now rebuilt from photos 95-389, 98-184, 90-812); the paint showed behind the window glass (windows now cut through the shell); body looked like a default material (flat white albedo, 0.55 smoothness: now a baked AO/grime albedo, 0.35, smooth normals). The Bell component threw an NRE (`BellComponentBuilder` needs an Animator on the model) and is left out until the model has one. Second test: the nose still bulged like a tram, and shaded sides were black. The nose is now one straight raked line from the roof corner to the plow toe, measured off the GE diagram (0.242 m back per m up, toe 0.15 m above rail) and checked by overlay; 0.70 m plan corners, nearly flat face, riveted ledge at the top of the main sill. The black shading came from the mask textures (see "Material mask"). Still to check: spawn, scale and orientation, trucks, couplers, paint schemes, plow/pilot switch, decal placement, cab seats. Then the sound/smoke DLL.
   **Open after the third test (2026-12-09, build uncommitted at the time):**
   - **Roof black.** Everything in the Extra zone (roof, radiator housing, headlight box) renders near-black. It was green in the build before. The only change between them is the body's mask map (`mgs_wpy-shovelnose`: G = baked AO, and the plain masks' G went from 0 to 255). Checked and fine: FBX vertex normals, and the mask (G = 1) and albedo (0.98) at roof UVs. The user did not change colours (save: style `dibujaron/wpy-shovelnose-wings`, no overrides). So the game's built-in car shader probably reads the mask channels differently from the ADK stand-in graph (R metallic, G AO, A smoothness), at least in paint-map mode for zone 0. Next: read the F7's `Exterior Colorable` material and mask texture from `StreamingAssets/AssetPacks/ld-f7/Bundle` with UnityPy (1.25.3 is installed) and copy its channel convention. Fallback if needed: go back to the `mgs_dielectric` mask on the body (roof was green then) and put the AO back into the albedo.
   - **Face too flat in plan.** The side profile is now right (straight line, matches the diagram). Across the front, the user wants one smooth curve from side to side, with no flat centre and corners (a "shovel"). Replace the CROWN plus R_PLAN corner roll in `nose_y` with a single plan curve (e.g. an ellipse or superellipse from side to side), keeping the outer windshields on it.
   - **Colours slightly off** next to the F7. Re-judge after the roof fix: maybe a paler, less orange yellow, and maybe an explicit `smooth(#hex, s)` finish.
5. [x] Paint schemes, F7-style: Two-Tone (default), Two-Tone with Nose Wings, Belt Stripe, Solid. All four zones can be edited in Customize.
6. [ ] Own C-C truck model (GE, 34" wheels) at both gauges; 3 ft variant registered with the base mod's `TrackGauge` when present (optional dependency).
7. [ ] Details: handrails, steps, horns, headlights (`Headlight` components), number boards, snow plow option.
8. [ ] DL-535E.
