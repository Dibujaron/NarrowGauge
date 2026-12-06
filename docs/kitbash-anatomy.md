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

## What this means for runtime kitbash

**An inside-frame narrow-gauge look (T-12/C-16 style) can be done with one deformation, without hand modelling.** The wheels, frame, cylinders and rods move in under a full-width boiler, cab and running boards, which is how real inside-frame narrow-gauge locos look. The deformation is a height-dependent lateral squeeze applied to every mesh and bone below the running boards:

- Below about Y 1.3 (top of the cylinders): pull geometry inward by Δ. Points near the centreline (|x| < Δ) are scaled instead of shifted, so nothing crosses over.
- Blend to zero by running-board height. The boiler, cab and tender body above stay unchanged.

How each kind of part takes the squeeze:
- **Per-side parts** (rods, valve gear, crank pins): move the transform. Cheap.
- **Parts spanning both sides** (wheelsets, frame, pilot, brake rigging): deform the vertices at load time. Cheap, done once per mesh, per LOD.
- **`Engine_LOD0`** (cylinders inside the body mesh): vertex deformation with the height blend. This is the riskiest part, because pipes and the saddle run through the blend zone and may smear. It needs checking visually.

This is the "algorithmic conversion" idea brought back for **inside-frame** locos. It may apply to all the base steam locos, not just the five picks.

**Outside-frame (K-class) still needs new parts.** It narrows the wheels while leaving the frame, counterweights and rods outboard, which requires outside frames and Hartford cranks that don't exist in any base model. For the K-35 that means modelled add-on meshes (Blender, small) on top of the same deformation.

## Risks and checks

- [ ] **Animation overrides.** If the rod animation clips keyframe local X positions, they will overwrite our transform shifts every frame. Fixes: add an offset parent transform, rewrite the clip curves at load, or reapply the shift in `LateUpdate`. Check the clips.
- [ ] **Do all LODs and collision meshes deform consistently?** `collision` (±1.49) probably doesn't matter for narrowing; check clearances anyway.
- [ ] **Shared meshes.** If a mesh asset is shared with an unmodified standard-gauge loco, deforming it in place changes both. Deform a copy.
- [ ] **Multiplayer.** Deformation is purely visual and deterministic, so no sync is needed beyond "this car is the narrow-gauge variant".
- [ ] Repeat the inspection for the K-35, T-17, C-25 and G-16.

## Tools

```
python tools/unity/tree.py   <Bundle> [maxdepth]          # hierarchy with components and mesh names
python tools/unity/bounds.py <Bundle> <prefab> [ymax]     # LOD0 mesh world-space X/Y extents, L/R/BOTH
```

Requires `pip install UnityPy`. Bundles are at `Railroader_Data/StreamingAssets/AssetPacks/<pack>/Bundle`.
