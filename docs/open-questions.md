# Open Questions

Status: first pass, 2026-12-06. Targets Railroader MoW experimental branch (game DLLs dated 2026-11-17).

## Pitch

Many of America's most scenic and most operationally interesting railroads were narrow gauge. This mod brings them to Railroader.

Narrow gauge is the product. Broad gauge is not a goal. At most we provide a foundation others could build on: the gauge system should accept any width, but we won't ship broad-gauge content or put effort into it.

---

Each question records our framing, then what we have found so far ("Findings") and what still needs checking ("To explore"). Findings come from a decompile of `Railroader.dll`; class names are given so they can be found again after game updates.

Prior art: [FUSE Narrow Gauge](https://github.com/F-U-S-E-E/Narrow_Gauge) (AGPL-3.0, last release v0.4.1 on 2026-08-23, targets 2025.1.x, needs the FUSE framework). We treat it as dead. It does track only (narrow, dual-gauge, special trackwork) and no rolling stock. Most of its code deals with dual-gauge turnouts and crossings, which tells us where the hard part is. Because of the license, we can read it for ideas but should not copy its code into a differently licensed project.

---

## 1. How hard is it to support other track gauges (ignoring rolling stock)?

Our hope: mostly a rendering change.

### Findings

- **The game already models gauge, but has only one.** `Track.Gauge` is a readonly struct (`Inside`, `HeadWidth`, `RailHeight`) with a private constructor and a single instance, `Gauge.Standard = (1.435, 0.076, 0.177)`.
- **Most mesh code already takes a `Gauge` parameter.** `SwitchGeometry`, `DiamondGeometry`, `JunctionTies.TieWidth(gauge)` (= `gauge.Inside + 1`), `TrackMeshBuilder.BuildColliderMesh/BuildIndicatorMesh` and `TiePlateLayout.Lay` all do. The callers hardcode `Gauge.Standard`, mainly in `TrackObjectBuilder`, `TrackSpan`, `SegmentIndicatorController`, `TieImpostor` (LOD) and `FlareManager`. So the rendering change is real but bounded: patch roughly 20 call sites to look up a per-segment gauge.
- **Physics does not use gauge.** Cars follow the graph centreline (`Graph.GetPosition(Location)`). The only other `1.435` in the code is a debug gizmo in `Car`. Narrow track needs no physics changes.
- **Segments have nowhere to store gauge.** `TrackSegment` has `id`, nodes, `priority`, `speedLimit`, `groupId`, `flags`, `PostedTrackClass`, `TiePaintStripe`, `ConstructionState`, … but no gauge. We need our own storage.
- **The game itself won't stop wrong-gauge running.** Since physics ignores gauge, a standard car will happily roll onto narrow track. Any enforcement has to come from us.

### Revised take

Drawing narrow plain track is close to "just rendering", and turnouts probably are too. The work is in:

1. **Storage and sync.** Where per-segment gauge lives: map data, the save file, and multiplayer sync.
2. **Compatibility rules.** Car placement, coupling, switch routing, AutoEngineer and waypoint pathfinding, and the ops system's car assignments must all respect gauge.
3. **Gauge breaks and dual gauge.** Dual-gauge (three-rail) track and especially dual-gauge turnouts are the expensive part (see FUSE). Interchange yards are a large part of why narrow gauge is fun to play, so this matters for gameplay.
4. **Clearances.** Platforms, docks, loaders, tunnels and bridges are placed for standard gauge. Narrow-gauge cars are lower and narrower, so platform edges will not line up.

### To explore

- [ ] How track is placed in MoW (`TrackSegment.ConstructionState`, `Game.MapEditor`). If players build track, gauge could be a choice in the builder.
- [ ] How maps and saves serialise segments, and whether there is an extension point or we need a side table keyed by segment id.
- [ ] Where pathfinding and switch routing live, to find the hook points for gauge rules.
- [ ] Ballast and roadbed width: does it scale off `TieWidth`, or is it separate?

---

## 2. Rolling stock

### 2a. Can existing stock be converted to another gauge algorithmically?

Some will be too big for a narrow-gauge loading gauge. Smaller stock might look fine.

#### Findings

- **Cars use separate truck definitions.** `CarDefinition.TruckIdentifier` points to a `TruckDefinition` with its own model (`ModelIdentifier`, `Diameter`, `Length`, `NumberOfAxles`, `WheelTransforms`). Swapping trucks therefore means changing data, not editing meshes.
- **Steam locos are different.** `SteamLocomotiveDefinition.Wheelsets` is a list of `WheelsetDefinition`, each a `TransformReference` into the loco's own model. Drivers, rods, valve gear, cylinders and frame are part of that model.
- `CarDefinition.MaximumCurveDegrees` exists (default 23°, permissive 40°), which suits tight narrow-gauge curvature.

#### 2ai. Freight cars and diesels

The plan is either to narrow the standard truck model along one axis or to swap in a dedicated narrow-gauge truck. This looks doable: truck swap is a data change, and narrowing a truck model by scaling should look acceptable at play distance. The car body stays standard width, which is fine for "small stock on narrow trucks" and wrong for anything big.

#### 2aii. Steam locomotives

The dream is an algorithm that turns any standard-gauge steam loco into an outside-frame narrow-gauge loco. The likely outcome is pre-built outside-frame conversions of the smaller locos.

To be checked:
- Are running gear, cylinders and frames separate meshes or transforms in the loco prefabs, or baked into one mesh? This decides whether even pre-built conversions are possible without hand modelling.
- An outside-frame conversion is more than moving wheels inward. The frame, counterweights, crank pins, rods and valve gear stay outboard while the wheels move in. That is mesh surgery for each loco family.

### 2b. Minimum useful set of stock

Depends on question 3.

- **2bi. 3 ft:** D&RG T-12 (top priority), a C-16, maybe a mogul, one of the K classes (K-27/K-28/K-36/K-37). Maybe EBT. White Pass, which has good narrow-gauge diesels.
- **2bii. 2 ft:** one or two Maine forneys.
- **2biii. Broad gauge:** out of scope (see Pitch). We ship no broad-gauge stock. The track gauge system stays width-agnostic so others can add it.

### To explore

- [ ] Can MoW load custom rolling stock assets (`AssetPack.Runtime`, `UI.CarEditor`, `Model.Definition.Serialization`)? This decides whether new models are possible at all.
- [ ] Open a few loco prefabs and look at their hierarchy (see 2aii).
- [ ] Look at the stock car models' widths against a narrow-gauge loading gauge, to see which could plausibly be narrowed.

---

## 3. Stock routes

- **3a. White Pass & Yukon.** Our favourite, but possibly not much fun to operate: it is largely a bridge line.
- **3b. Somewhere self-contained in the D&RG world.** The RGS, maybe.
- **3c. SR&RL or another Maine 2 ft line.** Maybe aimed at single player.

### To explore

- [ ] Can MoW load custom maps (`MapDefinition`, `Game.MapEditor`, `TerrainTileSetDefinition`)? Or is the option a narrow-gauge branch added onto the stock map?
