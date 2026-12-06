# Uintah & Western

A Railroader map mod: the **Uintah & Western** (U&W), a freelance 3 ft railroad on real terrain in Utah's Uinta Basin. It runs from the standard-gauge Rio Grande at Wellington, over Soldier Creek, down Nine Mile Canyon and over Gate Canyon to Myton. From Myton, lines fan out across the basin to Vernal and up the Uinta front to the Dyer copper district. Era: about 1900 to the 1930s.

Status: **lore, route survey, and a first test map** (standard-gauge track until the base mod exists).

## Relationship to the other mods

This is one of the NarrowGauge project's mods (D13, D18 in [`docs/open-questions.md`](../../docs/open-questions.md)):

| Mod | What it is |
|---|---|
| `dibujaron/narrow-gauge` (base) | Gauge system, track, map support |
| `dibujaron/narrow-gauge-kitbash` (stock) | Narrowed base-game locos and cars: Gn-16, Gn-24, An-17, Cn-25, Kn-35 |
| **`UintahAndWestern` (this)** | The U&W map, its industries and its lore. **Requires the base mod. Does not require any particular stock mod**: any 3 ft equipment works, ours or someone else's. |

The dependency runs one way only: the map needs 3 ft track (base mod), but not our locomotives. Lore and the locomotive rebuild story are written for the U&W, and our kitbashed stock is the recommended companion. Still, someone else could build better narrow-gauge equipment, and the map should work with it. The stock mod stays railroad-neutral too, so it can be used on any map.

The base mod's identifier `dibujaron/narrow-gauge` in `Info.json` is **provisional** until the base mod exists.

## Contents

| Path | What it holds |
|---|---|
| [`lore/`](lore/README.md) | Premise, route, basin lines, naming, history, terrain survey |
| [`lore/terrain-survey/`](lore/terrain-survey/) | Survey scripts, maps, and KML for Google Earth (`system.kml` = whole system) |
| `Info.json` | Mod manifest. The base-mod dependency is left out until `dibujaron/narrow-gauge` exists, so the test map loads now. |
| `tools/` | Map tooling. `rrterrain.py` reads the editor's terrain tiles. |
| `Data/`, `Terrain/` | Map data and terrain written by the in-game map editor. Dev setup: `Documents\Railroader\ModDev\UintahAndWestern` is a junction to this folder. Terrain tiles (`*.riff`) are git-ignored for now; they can be fetched again from Mapterhorn. |

## Before release

- [ ] **Desert colouring and flora.** Required to ship (author, 2026-12-06). The Uinta Basin is sagebrush, greasewood, pinyon-juniper and bare shale, not Smokies forest. With the default palette, even fetched land cover renders "quite green".
  What we know so far (2026-12-06, not yet researched in depth): the game has a biome system in `Map.Runtime.dll` (`BiomeDefinition`, `BiomePalette`, `MapProfile`, `LandcoverProfile`, `WorldCoverBiomeMap`), with classes including `GrasslandDry` and `BareOrSparseVegetation`. But `MapDefinition` has no field for a biome or profile, and the editor's land-cover fetch hardcodes `LandcoverProfile.Default`. So a map pack may not be able to set its own colours and vegetation yet. Open: are textures, colours and tree prototypes data a pack can supply, does it need a code mod, or do we ask Giraffe Lab?
- [ ] **Terrain axes are assumed, not verified.** From the tiles: sample [0,0] is the tile's southwest corner at world (500·x, 500·y), rows run +y, columns +x, and neighbouring edges match to 0.0001 m. That +x is east and +y (world z) is north has not been checked against real elevation. Check before placing track at surveyed lat/long.
- [ ] **Exact lat/long → world conversion.** It lives in `Map.Runtime.dll` (not decompiled yet; needs `ilspycmd` 9.1, as the latest won't install on .NET SDK 9).
- [ ] **Commit terrain tiles?** Currently git-ignored (each tile is ~0.6 MB; the base map's terrain is ~525 MB). Decide on LFS or a release-only artifact.
