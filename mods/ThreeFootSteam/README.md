# Three Foot Steam

Original models of prototype 3 ft gauge American steam locomotives for Railroader MoW. The name is provisional. The first engine is the Denver & Rio Grande T-12 ten-wheeler.

These are engines that were built narrow, so they keep their inside frames. That is the difference from Narrow Gauge - Kitbashed Equipment, whose engines are standard-gauge designs converted to 3 ft with outside frames (decision D14 in `docs/open-questions.md`).

**Status (2026-12-30): research only.** The T-12 has drawings and dimensions in [`T-12.md`](T-12.md). The Sumpter Valley 2-6-6-2 has photos and notes in [`SV-2-6-6-2.md`](SV-2-6-6-2.md), moved here from `mods/Mallet`. Nothing is modelled yet.

## Layout

The layout follows White Pass Diesels, with one notes file per engine beside this README.

| Path | What |
|---|---|
| `T-12.md` | Sources, dimensions and variants for the T-12 |
| `SV-2-6-6-2.md` | Sources, numbers and game-side notes for the Sumpter Valley 2-6-6-2 |
| `reference/` | Drawings, photos and CAD, one folder per engine. Git-ignored, because most of it is other people's copyright. The links are in the engine's notes file |
| `blender/`, `tools/`, `pack/` | Not started. The same roles as in `mods/WhitePassDiesels` |

White Pass Diesels is the pattern for the folders and the paint maps. For the running gear, start from `mods/IndustrialRailways`, which already has a steam pipeline (keyframed drivers, rods and valve gear, throttle and reverser clips, cab controls). A tender engine is new to both. The tender is a separate car, named by the engine's `tenderIdentifier`.

## Which engines (author, 2026-12-30)

Pick whichever is easiest or fills a gap in the Kitbash lineup. The order is not settled.

| Candidate | Interest | Tractive effort | Notes |
|---|---|---|---|
| D&RG T-12 4-6-0 | Gorgeous, but its use is in doubt | 11,590 lbf | Kitbash's An-17 already makes 16,900, and nobody needs a lighter passenger engine. Only 50,643 lb on drivers, so more cylinder power would only slip |
| Sumpter Valley 2-6-6-2 | Maybe | 42,100 lbf (tank-engine form) | Heavy power, close to Kitbash's Dn-46 (about 46,500). Kitbash's only articulated is the 2-4-4-2 Ln-27. A quick search found no 3 ft 2-8-8-2 prototype |
| Walt Disney World 2-6-0 No. 2 and 4-4-0 No. 4 | The Disney engines of most interest, **in their Disney form** | Not found | See below |
| Walt Disney World 4-6-0s Nos. 1 and 3 | Less attractive, unless more powerful | Not found | See below |
| Colorado & Southern 2-6-0 | Maybe | | Not researched |
| D&RG C-16 2-8-0 | Begrudging, common | | Not researched. Kitbash has the 2-8-0 Cn-25 |
| D&RGW K classes | Not planned, everyone does them | | |

**Walt Disney World.** All four are Baldwins from the United Railways of Yucatan, rebuilt in Tampa for Disney. No. 2 is ex-260 (1928, 44 in drivers), No. 4 is ex-251 (1916, 46 in drivers), and Nos. 1 and 3 are ex-274 and 275 (1925). Fan sources give 160 psi, and dry weights with tender of 61,000 lb for No. 2 and 51,000 lb for No. 4. If those are right, both are lighter than the T-12 and probably weaker. No cylinder sizes and no drawings of the Disney form have turned up. Photos should be plentiful. The names and liveries are Disney's, so ship neutral paint and lettering.

SMU DeGolyer's Baldwin [erecting drawing index](https://www.smu.edu/~/media/site/libraries/degolyer/pdfs/blw-edwg-class.pdf) has entries worth asking the library about. The scan's columns are misaligned, so road numbers and dates in it can't be trusted.

- **United Railway of Yucatan**, class 10-24 D, two 4-6-0 entries with side elevation and cross-section (class numbers 34 and 114-117). Whether either covers 274 and 275 is not confirmed.
- **Colorado & Southern**, a 2-6-6-2 proposal, class 16-26/26 1/4 DD, tracing 10512, side elevation and tender. The gauge is not stated, and the C&S also had standard-gauge lines.
