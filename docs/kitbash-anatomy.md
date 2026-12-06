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
```

Requires `pip install UnityPy`. Bundles are at `Railroader_Data/StreamingAssets/AssetPacks/<pack>/Bundle`.

## Prototype result (2026-12-06)

`prototype/WheelNarrowing` ran in game on the G-24. Findings:

- **Non-readable bundle meshes can be copied at runtime** via `Mesh.GetVertexBuffer`/`GetIndexBuffer` + `GraphicsBuffer.GetData`. All 12 wheelset meshes (3 axles × 4 LODs) narrowed without errors. Runtime kitbash is viable: no game meshes need to be redistributed.
- The look was approved ("looks AMAZING"). The first version flattened the counterweights too thin (clamped to the old wheel face).
- Classification rules that work on every LOD (v2):
  - **Axle:** spans both sides; shorten.
  - **Moves:** sits in the wheel zone (outboard of the tyre's inner face) and covers the full 360°. These are the tyre and wheel centre; move in by Δ. The first version tested "reaches the hub", which failed on LOD1+ because those wheel centres have no hub vertices.
  - **Outboard:** in the wheel zone but a partial circle (counterweight, crank pin). Kept as is, compressed only where it intrudes on the frame space (moved wheel face + 0.10 m). On the G-24 this leaves the counterweights at their full ~0.20 m thickness.
  - **Fixed:** inboard of the wheel zone (inside eccentrics on `Driversnstuff_03`); untouched.

## Open issues from in-game testing (G-24)

- [ ] **Brake shoes hover** at the old wheel positions, over where the standard-gauge rails were. They need to move in with the wheels (`Frame_NN` brake rigging, per side).
- [ ] **Sand pipe hovering over the old rail** in front of the second driver (screenshots 2026-12-06 11:43 and 11:50). It is not a separate mesh: no standalone part reaches rail level, so it must be baked into `Engine_LOD0` (217k verts, 1678 islands). Engine_LOD0 has its own local transform (offset and probably a Blender axis rotation), so finding it needs island analysis in body space; `bounds.py` has the transform maths. Fix: move the pipe islands' lower ends inward by Δ, blended up the pipe, so they aim at the narrow-gauge railhead.
- [ ] **Inside Stephenson valve gear:** the eccentrics (`Driversnstuff_03` "fixed" islands, |x| 0.25–0.45) are left in place, but the moved wheel's inner face is now at |x| ≈ 0.42. The outer eccentric probably overlaps the wheel hub by up to ~3 cm. It wasn't visible in game. A proper fix narrows the inside valve gear too (eccentrics and eccentric rods, `Rods_07`–`Rods_11`).
- [x] Counterweights hovered → crank built in the counterweight's outer plane.
- [x] Crank shape: a full disc read as a second wheel. Replaced with a Hartford-style **arm** (hub → pin, counterweight opposite) with a pin boss. Approved in game ("counterweights look great now").
