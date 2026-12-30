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

## Which engines (author, 2026-12-30)

The T-12 is the holy grail. After it, pick whichever is easiest or fills a gap in the Kitbash lineup.

| Candidate | Interest | Known so far |
|---|---|---|
| D&RG T-12 4-6-0 | The goal | [`T-12.md`](T-12.md). Kitbash has no 4-6-0, since its T-17 became the 4-4-0 An-17 |
| Mallet, 2-6-6-2 or 2-8-8-2 | Maybe | The Sumpter Valley 2-6-6-2 already has notes and photos in `mods/Mallet`. One quick search found no 3 ft 2-8-8-2 prototype. Kitbash's only articulated is the 2-4-4-2 Ln-27 |
| Walt Disney World's Baldwins, preferably as built for the United Railways of Yucatan | Possible, for the look | Four engines: 4-4-0 No. 251 (1916), 4-6-0s Nos. 274 and 275 (1925), 2-6-0 No. 260 (1928). Disney rebuilt them heavily to look like the 1880s, so today's engines are a poor guide to the Yucatan form |
| Colorado & Southern 2-6-0 | Maybe | Not researched |
| D&RG C-16 2-8-0 | Begrudging, common | Not researched. Kitbash has the 2-8-0 Cn-25 |
| D&RGW K classes | Not planned, everyone does them | |

SMU DeGolyer's Baldwin [erecting drawing index](https://www.smu.edu/~/media/site/libraries/degolyer/pdfs/blw-edwg-class.pdf) has entries worth asking the library about. The scan's columns are misaligned, so road numbers and dates in it can't be trusted.

- **United Railway of Yucatan**, class 10-24 D, two 4-6-0 entries with side elevation and cross-section (class numbers 34 and 114-117). Whether either covers 274 and 275 is not confirmed.
- **Colorado & Southern**, a 2-6-6-2 proposal, class 16-26/26 1/4 DD, tracing 10512, side elevation and tender. The gauge is not stated, and the C&S also had standard-gauge lines.
