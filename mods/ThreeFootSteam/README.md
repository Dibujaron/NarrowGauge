# Three Foot Steam

Original models of prototype 3 ft gauge American steam locomotives for Railroader MoW. The name is provisional. The first engine is the Denver & Rio Grande T-12 ten-wheeler.

These are engines that were built narrow, so they keep their inside frames. That is the difference from Narrow Gauge - Kitbashed Equipment, whose engines are standard-gauge designs converted to 3 ft with outside frames (decision D14 in `docs/open-questions.md`).

**Status (2026-12-30): research only.** The T-12's drawings and dimensions are collected in [`T-12.md`](T-12.md). Nothing is modelled yet.

## Layout

The layout follows White Pass Diesels, with one notes file per engine beside this README.

| Path | What |
|---|---|
| `T-12.md` | Sources, dimensions and variants for the T-12 |
| `reference/` | Drawings, photos and CAD, one folder per engine. Git-ignored, because most of it is other people's copyright. The links are in the engine's notes file |
| `blender/`, `tools/`, `pack/` | Not started. The same roles as in `mods/WhitePassDiesels` |

White Pass Diesels is the pattern for the folders and the paint maps. For the running gear, start from `mods/IndustrialRailways`, which already has a steam pipeline (keyframed drivers, rods and valve gear, throttle and reverser clips, cab controls). A tender engine is new to both. The tender is a separate car, named by the engine's `tenderIdentifier`.
