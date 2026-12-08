# Open Questions

Status: second pass, 2026-12-06. Targets Railroader MoW experimental branch (game DLLs dated 2026-11-17).

## Pitch

Many of the most scenic and most operationally interesting railroads were narrow gauge. This mod brings them to Railroader.

Narrow gauge is the product. The emphasis is American (D&RG, Maine 2 ft), but not exclusively: the Talyllyn (2 ft 3 in) is a someday goal. Broad gauge is not a goal. At most we provide a foundation others could build on: the gauge system accepts any width, but we won't ship broad-gauge content or put effort into it.

## Decisions so far

| # | Decision |
|---|----------|
| D1 | Per-segment gauge storage is required. It must work in saves and in multiplayer. |
| D2 | **Multiplayer must work.** |
| D3 | **No gauge enforcement in the first release.** Putting a car on the wrong gauge is the player's mistake. Rules can come later. |
| D4 | **No dual gauge and no standard/narrow interaction in the first milestone.** Most of the operations we're aiming for don't mix the two. |
| D5 | Interchange happens without three-rail track: **transhipment** points where loads move between gauges, or the narrow-gauge line is simply captive. |
| D6 | **The goal of converting any steam loco automatically is dropped.** Narrowed versions of existing game locos are fine for freelance stock (precedent: the D&RGW K-37s were rebuilt from standard-gauge C-41 2-8-0s). Prototype locos come from existing open-source models where they exist. The author can do light Blender work, not models from scratch. |
| D7 | MoW loads custom models and custom maps (confirmed by the author). |
| D8 | We want **a real, distinct new map**, not another branch off the base map. Difficulty is unknown; see Q3. |
| D9 | The project is named **NarrowGauge**. |
| D10 | **Proof-of-concept route: the freelance Ewing & Northern**, a 3 ft line on real terrain in the Uintah Railway's area (eastern Utah / western Colorado). The real Uintah is ruled out: its curves are too tight for the game. |
| D11 | **First kitbash locos, narrowed from base-game stock:** K-35 Logging Mikado, T-17 Ten Wheeler, C-25 Consolidation, G-24 Mogul, G-16 Prairie. See `model-sourcing.md`. |
| D12 | **Non-commercial (NC) model licenses are acceptable.** The mod is free. No-derivatives (ND) licenses are not, because we modify models. See `model-sourcing.md` for conditions. |
| D13 | **Two mods.** `NarrowGauge` is the base mod (gauge system, track, map support). The kitbashed stock ships as a separate dependent mod (working name: KitbashedNarrowGauge / BasicNarrowGaugeStock / NarrowedRollingStock). |
| D14 | **All narrowed steam is outside-frame, done properly.** Wheels move in. Cylinders, rods, crank pins and counterweights stay where they are. Outside frames and cranks are added. No inside-frame squeeze. Rationale: the kitbash set represents standard-gauge designs converted for narrow gauge (like the K-37), which were almost always outside-frame; it also gives the set a distinct, intentional look. Natively narrow-gauge designs (e.g. the T-12) need their own models later. Visual reference: Bachmann On30 outside-frame models. See `kitbash-anatomy.md`. |
| D15 | **E&N terrain: the Uinta Basin via Nine Mile Canyon.** Interchange with the D&RGW at Price/Wellington, UT; climb over the West Tavaputs Plateau (lowest pass about 2,275 m, about 620 m of climb); descend through the Nine Mile Canyon country into the Uinta Basin, with a hub near Myton/Duchesne and branches fanning out along the basin rivers. Chosen over Mono Basin (wrong vibe) and Bear Lake (too fertile). It displaces no real railroad: the basin never got one. Map size is not a constraint. See `mods/UintahAndWestern/lore/README.md` and `mods/UintahAndWestern/lore/terrain-survey.md`. |
| D16 | **Kitbash class names: the stock class plus "n"**, each a distinct loco: **Gn-16, Gn-24, An-17, Cn-25, Kn-35**. The An-17 is the T-17 rebuilt as a 4-4-0 (front driver removed), because the 4-6-0's wheelbase was too long for narrow gauge. See `kitbash-anatomy.md`; lore in `mods/UintahAndWestern/lore/premise.md`. |
| D17 | **The railroad is the Uintah & Western (U&W)**, the official name for the lore and for naming the mods. It is a Rio Grande subsidiary from 1888, carrying copper and coal; era about 1900–1930s. Players can still set their own in-game railroad name, numbers and paint. In this world the real Uintah Railway is never built. See `mods/UintahAndWestern/lore/naming.md` and `mods/UintahAndWestern/lore/premise.md`. |
| D18 | **The Uintah & Western is its own mod**, `mods/UintahAndWestern/` (identifier `dibujaron/uintah-and-western`): the map, its industries and its lore, separate from the base mod (`dibujaron/narrow-gauge`) and the stock mod (`dibujaron/narrow-gauge-kitbash`) (D13). It **requires the base mod but not our stock mod**: any 3 ft equipment should work, including someone else's. U&W-specific story stays out of the base and stock mods, so they work on any map. |
| D19 | **Track gauge is map data.** Each map has a default gauge and per-segment overrides in a `narrowGauge` section of its `Map.json`, set in the map editor. Nothing goes into saves or over the network, because every client loads the same map. Only the distance between the rails changes; rail head and rail height stay standard, so cars ride at the same height. Ties follow the game's rule, tie length = gauge + 1 m. See `mods/NarrowGauge/README.md`. |
| D20 | **A narrow-gauge line runs a home fleet: cars the player owns, moved on car orders.** On a map that turns it on, nothing spawns at an interchange. Industry requests (send a load, send an empty, take away an empty or a load) become open car orders, filled by the player's own cars. Loads enter at a **transfer dock**, an ordinary loader where the player spots empties, and leave at a transfer-dock unloader, so the dock stays a few spots long. This refines D5. It is base-mod work, because a narrow-gauge line can't run without it; maps opt in. Design: `mods/NarrowGauge/README.md`, "Home fleet (prototype)". (2026-12-07) |

Prior art: [FUSE Narrow Gauge](https://github.com/F-U-S-E-E/Narrow_Gauge) (AGPL-3.0, last release v0.4.1 on 2026-08-23, targets 2025.1.x, needs the FUSE framework). We treat it as dead. It does track only (narrow, dual-gauge, special trackwork) and no rolling stock. Most of its code deals with dual-gauge turnouts and crossings, which D4 lets us skip. Because of the license, we can read it for ideas but should not copy its code into a differently licensed project.

Findings below come from a decompile of `Railroader.dll`. Class names are given so they can be found again after game updates.

---

## 1. Track gauge support

### Findings

- **The game already models gauge, but has only one.** `Track.Gauge` is a readonly struct (`Inside`, `HeadWidth`, `RailHeight`) with a private constructor and a single instance, `Gauge.Standard = (1.435, 0.076, 0.177)`.
- **Most mesh code already takes a `Gauge` parameter.** `SwitchGeometry`, `DiamondGeometry`, `JunctionTies.TieWidth(gauge)` (= `gauge.Inside + 1`), `TrackMeshBuilder.BuildColliderMesh/BuildIndicatorMesh` and `TiePlateLayout.Lay` all do. The callers hardcode `Gauge.Standard`, mainly in `TrackObjectBuilder`, `TrackSpan`, `SegmentIndicatorController`, `TieImpostor` (LOD) and `FlareManager`. So the rendering change is real but bounded: patch roughly 20 call sites to look up a per-segment gauge.
- **Physics does not use gauge.** Cars follow the graph centreline (`Graph.GetPosition(Location)`). The only other `1.435` in the code is a debug gizmo in `Car`. Narrow track needs no physics changes.
- **Segments have nowhere to store gauge.** `TrackSegment` has `id`, nodes, `priority`, `speedLimit`, `groupId`, `flags`, `PostedTrackClass`, `TiePaintStripe`, `ConstructionState`, … but no gauge. We need our own storage (D1).

### Remaining work

1. **Storage and sync (D1, D2).** Per-segment gauge in map data and saves, replicated to multiplayer clients. On a dedicated narrow-gauge map, a map-wide default gauge may cover nearly everything, with per-segment overrides only where needed.
2. **Rendering.** Patch the `Gauge.Standard` call sites. `Gauge` has a private constructor, so new instances need reflection or `RuntimeHelpers.GetUninitializedObject`, or a Harmony patch.
3. **Clearances.** Platforms, docks and loaders are positioned for standard gauge. That matters less on a new map, where we place them ourselves.

Deferred: enforcement (D3), dual gauge (D4).

### To explore

- [ ] How maps and saves serialise segments: is there an extension point, or do we need a side table keyed by segment id? How does it reach multiplayer clients?
- [ ] Whether track placement or editing in MoW (`TrackSegment.ConstructionState`, `Game.MapEditor`) can take a gauge choice.
- [ ] Ballast and roadbed width: does it scale off `TieWidth`, or is it separate?

---

## 2. Rolling stock

### Findings

- **Cars use separate truck definitions.** `CarDefinition.TruckIdentifier` points to a `TruckDefinition` with its own model (`ModelIdentifier`, `Diameter`, `Length`, `NumberOfAxles`, `WheelTransforms`). Swapping trucks therefore means changing data, not editing meshes.
- **Steam locos are different.** `SteamLocomotiveDefinition.Wheelsets` is a list of `WheelsetDefinition`, each a `TransformReference` into the loco's own model. Drivers, rods, valve gear, cylinders and frame are part of that model, so narrowing a steam loco is Blender work for each loco (D6).
- `CarDefinition.MaximumCurveDegrees` exists (default 23°, permissive 40°), which suits tight narrow-gauge curvature.

### Plan by type

- **Freight cars and diesels:** narrow-gauge truck swap, or narrow the standard truck by scaling. Small standard-gauge car bodies on narrow trucks are acceptable for freelance.
- **Steam:** narrowed existing locos (outside-frame conversion in Blender) for freelance, plus open-source prototype models where they exist.

### Wishlist

- **3 ft:** D&RG T-12 (top priority), a C-16, maybe a mogul, one of the K classes (K-27/K-28/K-36/K-37). Maybe EBT. White Pass narrow-gauge diesels.
- **2 ft:** one or two Maine forneys.
- **2 ft 3 in:** Talyllyn stock (someday).
- **Broad gauge:** none (see Pitch).

### To explore

- [ ] Survey open-source models of the wishlist locos and their licenses. We need ones that allow modification and redistribution on Nexus; watch out for NC and no-derivatives clauses.
- [ ] Open a few game loco prefabs: is running gear separable enough to narrow in Blender?
- [ ] Which game car models are small enough to pass as narrow-gauge cars on swapped trucks?

---

## 3. Map

We want a real, distinct new map (D8): a line where the operations come from the railroad's character, not from one huge industry.

Candidates:

- **White Pass & Yukon.** Our favourite, but possibly not much fun to operate: it is largely a bridge line.
- **Somewhere self-contained in the D&RG world.** The RGS, maybe.
- **SR&RL or another Maine 2 ft line.** Maybe aimed at single player.

### To explore

- [ ] **What does making a map involve?** Loading works (D7); the cost of authoring one is unknown. Look at `MapDefinition`, `Game.MapEditor`, `TerrainTileSetDefinition` and existing community maps: how terrain is produced (DEM import?), how track, industries and scenery are placed, and how big a credible first map has to be. This is the largest unknown in the project.
