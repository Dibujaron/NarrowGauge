# Kitbash Anatomy: How Base Locos Are Built

Status: first look, 2026-12-06. Inspected `ls-260-g24` (G-24 Mogul) with `tools/unity/tree.py` and `tools/unity/bounds.py` (UnityPy). The other kitbash picks (K-35, T-17, C-25, G-16) have not been checked yet but are presumably built the same way.

Coordinates: X is across the track (left negative), Y is up, Z is forward. Metres.

## What's in the prefab

- Prefabs `ls-260-g24` (engine) and `lt-260-g24` (tender) live in one bundle, along with swappable parts (`smokestack-straight`, `smokestack-capped`, `pilot-cowcatcher`, `pilot-switcher`).
- **Very granular.** Hundreds of small meshes (`Boiler_NN`, `Cab_NN`, `Frame_NN`, `Driversnstuff_NN`, `Interior_NN`), each with LOD0–LOD3, under named bones that drive animations.
- **One big body mesh:** `Engine_LOD0`, X ±1.57, Y 0.07–4.07. It spans the whole loco and almost certainly includes the **cylinders and saddle**, since no separate cylinder mesh turned up.

## Running gear

| Part | Meshes | Lateral extent | Built as |
|---|---|---|---|
| Driver wheelsets | `Driversnstuff_03/04/05` | ±1.02 to ±1.21 | **One mesh per axle, spanning both sides** (wheels + axle + crank bosses) |
| Crank pins / eccentrics | `Driversnstuff_01/02` | 0.88–1.02, one side each | Separate per side |
| Side rods, main rods, crosshead, valve gear | `Rods_NN_L/R` bones → `Driversnstuff_10–29` | 0.9–1.2 (outside), 0.2–0.45 (inside) | **Separate per side (L/R)**, animated by bones |
| Brake rigging, frame cross members | `Frame_NN` | ±0.8–0.98 | Mesh per piece, spanning both sides |
| Pilot | `Driversnstuff_09/37` | ±0.84 | Spans both sides |

Standard gauge puts the wheel treads at about ±0.72. A 3 ft gauge puts them at about ±0.46, so each side moves inward by **Δ ≈ 0.26 m**.

## Conversion approach: outside-frame (decision D14)

All narrowed steam becomes **outside-frame**. Only the wheels move in. Cylinders, rods, valve gear, crank pins and counterweights stay where they are, and an outside frame fills the gap between them. Visual reference: Bachmann On30 outside-frame locos (2-6-0, 2-8-0), and the D&RG K-27/K-28/K-36/K-37.

This touches *less* of the existing model than an inside-frame squeeze would:

| Part | Change |
|---|---|
| `Engine_LOD0` (body, cylinders, saddle) | **None.** That avoids the riskiest deformation. |
| Rods, valve gear, crank pins (per-side bones) | **None.** Animation overrides stop being a concern for these. |
| Driver wheelsets (`Driversnstuff_03/04/05`, one mesh per axle) | **Split by vertex.** Wheel disc, tread and flange move in by Δ ≈ 0.26 m. Counterweight and crank boss stay. They overlap in X on the outer wheel face, so the split needs care, possibly per vertex with a radius test (counterweight sits within the spoke area, the tread at the rim). |
| Pony and trailing trucks, tender trucks | Narrow (move wheels in). The tender may use shared `TruckDefinition` trucks, which become narrow-gauge truck variants. |
| Frame members spanning both sides (`Frame_NN`, brake rigging) | Probably narrow, or leave them hidden inside the new outside frame. |
| **New: outside frame** | A frame member each side between the wheels and the cranks, with journal boxes at each driving axle. |
| **New: cranks** | A Hartford-style crank arm and counterweight on each axle end, replacing the counterweight that used to be cast into the wheel centre. |

### The new parts

The outside frame and cranks are simple shapes (beams, boxes, discs, crank arms). Two options:

1. **Generate them procedurally in code,** sized from the wheelset definitions (axle positions, diameters) and the existing crank-pin positions. No asset files at all, and in principle it works on any base steam loco. That is the "convert anything" idea, now outside-frame.
2. **Model them in Blender** for each loco (light Blender work, D6). Better looking, but needs per-loco assets.

Start with option 1 and fall back to option 2 for any loco where it looks bad.

### Wheelset split: confirmed (G-24 `Driversnstuff_04_LOD0`)

The wheelset mesh is made of separate **islands** (connected pieces), and they line up with the parts we need. Per side:

| Island | Verts | Lateral extent | Radius | Part | Action |
|---|---|---|---|---|---|
| A | 694 | 0.68–0.82 | 0.55–0.65 | tyre | move in by Δ |
| B | 3275 | 0.68–0.85 | 0–0.56 | wheel centre (spokes, hub, axle stub) | move in by Δ |
| C | 146 | 0.69–0.89 | 0.22–0.53 | **counterweight** | stay, flattened outboard of the frame |
| D | 397 + 30 | 0.68–1.02 | 0.25–0.40 | crank pin and cap | stay, flattened outboard of the frame |

![G-24 wheelset before and after](img/g24-wheelset-split.png)

So the outside-frame split is **code only** for this wheelset. Islands are found by union-find over triangles, with vertices welded by position. Classification here is by radius (tyre and centre reach the rim; counterweight and crank do not), which a generic rule would need to confirm on other locos.

Remaining for wheelsets:
- The axle stub belongs to island B. It needs scaling along X (not moving) so it still spans the narrowed wheels.
- Flattening the counterweight and crank pin outboard (x ≥ 0.86) leaves room for a frame about 0.14 m wide between 0.72 and 0.86. Check against the rods: the main and side rods sit at about 0.9–1.2, so they still clear.
- The old counterweight face that was inside the wheel becomes a free-standing crescent. A new crank boss/arm connecting the axle end to it is part of the generated crank (see above).

### Still unknown

- What the inside of the loco looks like once wheels move in. Brake shoes and hangers (`Frame_NN`) line up with the old wheel position and must move with the wheels.

## Risks and checks

- [x] **Wheel/counterweight separation**: works by mesh island for `Driversnstuff_04` (see above). Check `03`/`05` and the other locos.
- [ ] **Animation.** Wheels rotate via bones. Check that moving the wheel vertices doesn't disturb the rotation axis (it shouldn't; the axle is on the centreline).
- [ ] **Do all LODs and collision meshes deform consistently?** `collision` (±1.49) probably doesn't matter for narrowing; check clearances anyway.
- [ ] **Shared meshes.** If a mesh asset is shared with an unmodified standard-gauge loco, deforming it in place changes both. Deform a copy.
- [ ] **Multiplayer.** Deformation is purely visual and deterministic, so no sync is needed beyond "this car is the narrow-gauge variant".
- [ ] Repeat the inspection for the K-35, T-17, C-25 and G-16.

## Tools

```
python tools/unity/tree.py   <Bundle> [maxdepth]          # hierarchy with components and mesh names
python tools/unity/bounds.py <Bundle> <prefab> [ymax]     # LOD0 mesh world-space X/Y extents, L/R/BOTH
python tools/unity/meshprofile.py <Bundle> <Mesh> [out.obj] # vertex histogram |x| vs radius; optional OBJ export
python tools/unity/islands.py <Bundle> <Mesh> [L|R|all]     # mesh islands with |x| and radius ranges
python tools/unity/wheelsets.py <Bundle> <prefab> <dia> [plot.png]  # find wheelsets by diameter, simulate v3 rules
python tools/unity/brakes.py <Bundle> <prefab> [ti so]     # simulate the brake shoe pass
python tools/unity/subtree_bounds.py <Bundle> <prefab> <name-prefix>  # body-space extents of meshes under a transform
```

Requires `pip install UnityPy`. Bundles are at `Railroader_Data/StreamingAssets/AssetPacks/<pack>/Bundle`.

## Prototype result (2026-12-06)

The prototype (now `mods/NarrowGaugeKitbash`) ran in game on the G-24. Findings:

- **Non-readable bundle meshes can be copied at runtime** via `Mesh.GetVertexBuffer`/`GetIndexBuffer` + `GraphicsBuffer.GetData`. All 12 wheelset meshes (3 axles × 4 LODs) narrowed without errors. Runtime kitbash is viable: no game meshes need to be redistributed.
- The look was approved ("looks AMAZING"). The first version flattened the counterweights too thin (clamped to the old wheel face).
- Classification rules that work on every LOD (v2):
  - **Axle:** spans both sides; shorten.
  - **Moves:** sits in the wheel zone (outboard of the tyre's inner face) and covers the full 360°. These are the tyre and wheel centre; move in by Δ. The first version tested "reaches the hub", which failed on LOD1+ because those wheel centres have no hub vertices.
  - **Outboard:** in the wheel zone but a partial circle (counterweight, crank pin). Kept as is, compressed only where it intrudes on the frame space (moved wheel face + 0.10 m). On the G-24 this leaves the counterweights at their full ~0.20 m thickness.
  - **Fixed:** inboard of the wheel zone (inside eccentrics on `Driversnstuff_03`); untouched.

## Naming: distinct locos (2026-12-06)

The conversions will ship as their own mod, **Narrow Gauge Kitbash** (`dibujaron/narrow-gauge-kitbash`, folder `mods/NarrowGaugeKitbash/`, depending on the base `dibujaron/narrow-gauge`), with converted cars alongside the locos. Mod identifiers are hyphenated.

Each conversion becomes its own loco, with its own definition and identifier, rather than replacing the stock one. Class names insert an **n** after the wheel-arrangement letter, following the modellers' convention (On30, HOn3):

| Stock | Narrow | Notes |
|---|---|---|
| G-16 (2-6-2) | Gn-16 | |
| G-24 (2-6-0) | Gn-24 | |
| T-17 (4-6-0) | **An-17** (4-4-0) | front driver removed; the letter changes with the wheel arrangement |
| C-25 (2-8-0) | Cn-25 | |
| K-35 (2-8-2) | Kn-35 | |

Consequences:
- Stock locos stay untouched, and both versions can coexist.
- The patch keys off our own identifiers instead of the stock ones.
- The An-17's definition can declare 2 driving axles, so physics and animation match what's drawn. The prototype only hides the third axle visually.
- The number stays as the stock tractive effort, since cylinders and drivers are unchanged. The An-17 has less weight on drivers, though.

## Generalised to all five kitbash locos (v3, 2026-12-06)

v2 only worked on the G-24. The others are built differently:

| Loco | Driver meshes | What broke v2 |
|---|---|---|
| G-24 | `Driversnstuff_03/04/05_LOD*` | (reference) |
| T-17 | `Cylinder.001/.070/.021` (no LODs; two different meshes are both named `Cylinder.001`) | spokes are 12 separate partial islands |
| C-25 | `Driversnstuff.001/.002/.003/.010_LOD*` | ~16 separate spoke islands; counterweight proud of the tyre |
| G-16 | `Driversnstuff_38/39/41_LOD*` | wheel centres welded into the axle island |
| K-35 | `48in'`, `48in'.001/.003/.005` | authored ~3x scale with the axle along local Z |

v3 changes (`WheelsetNarrower.cs`, mirrored in `tools/unity/wheelsets.py`):

- **Detection by geometry, not names:** a mesh whose body-space bounds are about one driver diameter tall and long (±12%), span both sides and sit at axle height. The diameter comes from `SteamLocomotiveDefinition.Wheelsets[MainDriverIndex]`. The other wheelset diameters pick up pony and trailing wheels, which are narrowed with no cranks or frame.
- **Axle space:** vertices go through mesh-to-body and are measured with the origin on the axle. Edits are mapped back into mesh space, so scale and rotation don't matter.
- **Wheel slab:** the tyre islands (one-sided, reach ≥95% R) give the slab [tyre inner face - 0.02, tyre outer face + 0.03].
  - Within the slab: **moves**. This covers tyres, spokes and hubs whatever their island structure.
  - Inboard of it: **fixed**.
  - Starting in it but reaching outboard: **outboard**, i.e. crank pin and proud counterweight.
  - Spanning both sides, or a tyre fused with crank parts: **welded**, using a continuous per-vertex map. The axle scales, the slab shifts by Δ, and there is a 5 cm stretch back to unchanged outboard.
- **One-piece wheelsets** (G-24 and T-17 pony wheels, which are a single island): the tyre faces come from the rim vertices, which must cover ≥30 of 36 sectors.
- Generated cranks are placed in axle space. The frame uses the axle centres, not the wheel transform origins.

Offline results (tyre |x| ≈ 0.68–0.84 on all five; new outer face ≈ 0.59, frame space to ≈ 0.69):
- every driver axle is found (G-24 3, T-17 3, C-25 4, G-16 3, K-35 4);
- pony and trailing wheels are found on all five, one-piece ones via the rim fallback;
- the K-35 has separate lead (0.73 m) and trailing (0.88 m) diameters.

**Brake shoes** (`BrakeNarrower.cs`): applies only to meshes under a `Brake Rig*` transform.
- Islands entirely inside the old wheel slab move in by Δ.
- Islands that span both sides but stay within the slab get the axle map.
- Everything else is untouched.

Offline, this moves the shoes on all five locos: G-24 `Frame_01/02/03/12`, T-17 and K-35 `Brake Shoes 01*`, C-25 part of `BrakeRig.001`, G-16 part of `Frame_10`.

## Open issues from in-game testing (G-24)

- [~] **Brake shoes hover** at the old wheel positions. `BrakeNarrower` now moves them; untested in game. Known gap: the K-35's `Brake hanger*` meshes reach outboard and stay put, so they will be disconnected from the moved shoes.
- [ ] **Sand pipe hovering over the old rail** in front of the second driver (screenshots 2026-12-06 11:43 and 11:50). It is not a separate mesh: no standalone part reaches rail level, so it must be baked into `Engine_LOD0` (217k verts, 1678 islands). Engine_LOD0 has its own local transform (offset and probably a Blender axis rotation), so finding it needs island analysis in body space; `bounds.py` has the transform maths. Fix: move the pipe islands' lower ends inward by Δ, blended up the pipe, so they aim at the narrow-gauge railhead.
- [ ] **Inside Stephenson valve gear:** the eccentrics (`Driversnstuff_03` "fixed" islands, |x| 0.25–0.45) are left in place, but the moved wheel's inner face is now at |x| ≈ 0.42. The outer eccentric probably overlaps the wheel hub by up to ~3 cm. It wasn't visible in game. A proper fix narrows the inside valve gear too (eccentrics and eccentric rods, `Rods_07`–`Rods_11`).
- [x] Counterweights hovered → crank built in the counterweight's outer plane.
- [x] Crank shape: a full disc read as a second wheel. Replaced with a Hartford-style **arm** (hub → pin, counterweight opposite) with a pin boss. Approved in game ("counterweights look great now").

## Packaging: Narrow Gauge Kitbash 0.1.0 (2026-12-06)

The code lives in `mods/NarrowGaugeKitbash` (assembly and namespace `NarrowGaugeKitbash`, deploying to `Documents\Railroader\ModDev\NarrowGaugeKitbash`). Do not reuse the old `ModDev\NarrowGaugeWheelNarrowing` folder: the map editor once saved a map into it. The U&W map has its own dev pack, `ModDev\UintahAndWestern`, a junction to `mods/UintahAndWestern`. Builds and clean-ups must never touch that path.

**Separate locos via a data script.** `Scripts/Data.rl` runs `definitions.modifyAs(stockId, newId, fn)` (decompile: `Game.Scripting.Modding.DefineContext`), which deep-copies a stock definition. `AssetPackManager.LoadDefinitions` attaches each copy to the pack that holds the base identifier, so `./` references (model, G-16 options with names shared across packs, builder photos) resolve in the stock pack. Copying the JSON into our own Definitions.json would not work, because `rr/<name>` resolves to the first `rr/*` pack that has an asset of that name. `Info.json` requires the five stock packs so they load before the script runs.

| Kitbash | Identifier | Tender |
|---|---|---|
| Gn-16 Prairie | `dibujaron/ls-262-gn16` | `dibujaron/lt-262-gn16`, `dibujaron/lt-460-an17` |
| Gn-24 Mogul | `dibujaron/ls-260-gn24` | `dibujaron/lt-260-gn24` |
| An-17 American | `dibujaron/ls-440-an17` | `dibujaron/lt-460-an17` |
| Cn-25 Consolidation | `dibujaron/ls-280-cn25` | `dibujaron/lt-280-cn25` |
| Kn-35 Logging Mikado | `dibujaron/ls-282-kn35` | `dibujaron/lt-282-kn35` |

- **An-17:** the driver wheelset is changed to 2 axles with `length` = one spacing (2.181 m), and its `offset` (the group's centre) moves back half a spacing. `weightOnDrivers` is set to 60,000 lb (stock 66,000). An earlier cut to 2/3 (44,000 lb) left adhesion below the unchanged cylinders' tractive effort, so the loco slipped under heavy throttle.
- **Tender pairings:** `retender` copies each pairing's settings onto the new tender ID. The T-17, C-25 and K-35 use the legacy `tenderIdentifier`, which deserialisation migrates into `tenders`.
- **Narrowing scope:** `SteamLocomotivePatch` matches the exact kitbash IDs, so stock locos are untouched.

**Status:** deployed but not yet tested in game. The Relay syntax is inferred from the demo and stock scripts (there are no language docs). If the locos are missing, check `Player.log` for `narrow-gauge-kitbash/Data.rl` errors.

**Next: narrow the tenders.** The tender variants exist but are not narrowed. Add a Harmony hook for tender cars, filtered on the `dibujaron/lt-*` IDs, that moves the truck wheelsets and brake gear in by Δ. Tenders are kind `Car`, so `SteamLocomotive.DidLoadModels` does not fire for them. Find the equivalent car or truck model-load hook in the decompile.

## Trucks and rolling stock (2026-12-06)

**Truck narrowing** (`TruckNarrower`, hooked after `Car.SetupTrucks`). This covers tenders as well as cars. It is one per-vertex map in truck space. Anything at |x| ≥ 0.64 m, just inside the wheel backs, moves in by Δ without changing shape: wheels, side frames, journal boxes, brake shoes. Anything between the wheels is compressed to fit: axles, bolster, brake beams. On the archbar trucks the side frames go from ±1.17 m to ±0.91 m.

**Narrow-truck cars.** Car bodies stay at stock width, because the kitbash locos keep their standard-gauge width too. Freight cars and cabooses under 40 ft are `dibujaron/<stock id>-n3` variants. The DLL narrows the trucks of any `dibujaron/*-n3` car. Their stock paint and lettering UI doesn't carry over, because those scripts match on the stock IDs.

## Shortening cars: Pullman 1900 coach (2026-12-06)

The Pullman is narrowed and also shortened from 20 windows to 12: 19.85 m → 12.86 m (42 ft). The model has no LODs. Four big meshes sit at the car origin: body, colorable panels, frame, side glass. The doors, gates and handbrake are separate groups at the ends. Their animation clips only rotate the inner `Bone`s, so moving the group transforms is safe. The brake rigging clip also moves `Bone.003` and `Controller`, but only by small offsets local to the rigging.

The cut is done by `CarShortener`, hooked before `Car.SetupTrucks`, so it runs ahead of the couplers and trucks:
- **Above the floor (y ≥ 1.15 m):** the band z ∈ (−a, a) is removed. Outboard of it, everything moves in by a. Inside it, everything collapses onto z = 0.
- **Where to cut:** a must be a window-post centre, so the two half-posts either side of the band join into one whole post. Post centres are at 0, 0.886, 1.769, 2.632, 3.495 and 4.357 m. The clerestory windows are centred about 0.02–0.08 m away from those posts, which is close enough. Joined windows keep their width.
- **Below the floor:** the underframe is squeezed evenly between ±6.4 m and moves rigidly outboard of that, so the bolsters (±7.18 m) and steps keep their shape. Both maps agree outboard of 6.4 m.
- **Animated groups:** any transform without its own mesh whose whole subtree lies beyond the band on one side moves rigidly. That keeps the hinges.
- **Definition (`Data.rl` `shortenCar`):** length and truckSeparation shrink by 2a. Seats and ladders move by the same map; seats inside the band are parked at ±0.5 m. Seat rows keep the rows outside the band. Capacity, weight and price scale by the kept length.
- **Variants:** two are built, 16 windows (a = 1.769, 53 ft, `…-16w-n3`) and 12 windows (a = 3.4945, 42 ft, `…-n3`). Also possible: 14 windows (2.632) and 10 (4.357). Each is one `shortPullman` line in Data.rl plus one `Specs` entry in CarShortener.cs.

Analysis used UnityPy on the pack's `Bundle`, reading meshes and the transform hierarchy in body space, plus matplotlib side-view renders. The scripts were in a session scratchpad.
