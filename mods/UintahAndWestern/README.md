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
| `Data/`, `Terrain/` | Map data and terrain written by the in-game map editor. Dev setup: `Documents\Railroader\ModDev\UintahAndWestern` is a junction to this folder. Terrain tiles (`*.riff`) are git-ignored for now; they can be fetched again from Mapterhorn. |
