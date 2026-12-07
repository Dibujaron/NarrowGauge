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
| `tools/` | Map tooling. `rrterrain.py` reads the editor's terrain tiles and converts lat/long; `desertify.py` thins fetched land cover toward desert scrub; `smooth.py` erases modern earthworks (canals, road fills, field edges) from the lidar elevation. Both rewrite tiles from a pristine copy of the fetch. `mainline_to_map.py` writes the located main line (`lore/terrain-survey/mainline.json`) into `Data/Map.json` as 3 ft track: a node every 50 m with the alignment's heading and grade (the game's segment curves match the survey to about 1 m), and the Bridge flag (timber trestle) where the fill is over 10 m. |
| `Data/`, `Terrain/` | Map data and terrain written by the in-game map editor. Dev setup: `Documents\Railroader\ModDev\UintahAndWestern` is a junction to this folder. Terrain tiles (`*.riff`) are git-ignored for now; they can be fetched again from Mapterhorn. |

## Field notes: first ride over the full line (author, 2026-12-06)

Ids: track nodes and segments are `N-ml-<hash>-<metres from Wellington>` (since 2026-12-06; before that the suffix was the 50 m index, so `01508` = km 75.4). Click a node in the editor to name a spot.

- [ ] **Old node `01438` (km 71.9): cuts "too tryhard".** Cause found: sections F and G were located with curvature priced at 300 and 1,000 m3 per degree, and cuts over 15 m got the linear cost meant for trestles. Relocating F and G at 5 m3 per degree, rmin 75 m, `--cut-cap 1e9` (2026-12-06).
- [ ] **Summit approach, km 73–76: too engineered.** Old node `01462` (km 73.1) and around: "too sophisticated for an NG railroad. That's serious engineering. I think they'd probably follow the terrain more."
  Also too cutty. Around old node `01489` (km 74.45) the line is "unrealistic: should go curvier and less cutty"; old `01508` (km 75.4) sits in a cut 22 m deep and 115 m long, "probably too deep". Relocate section G's upper end with more curvature: `locate.py --pis` with a heavier cut penalty, or hand PIs following the contours.
- [ ] **Gate Canyon climb, km 63–68: deep sidehill cuts**, 25–40 m at km 63.7, 64.3, 65.8, 66.2, 67.0, 67.4, 67.8 (40 m, 95 m long). Same treatment, or a short spur tunnel or two (the game has a Tunnel flag, 8).
- [ ] **Old node `01372` (km 68.6): the 830 m cut, up to 20 m deep**: "unrealistically impressive for this podunk a railroad. Works like this'd be standard gauge for sure." Covered by the F/G relocation.
- [ ] **Tunnels** (author: "Tunnel'd be hype"). Where the relocated line still needs a short, deep cut through a spur, make it a tunnel (segment flag 8; the game builds portals and carves the bore). Shallower cuts: flatter walls in the sandy ground (about 1:1, not the 1/2:1 rock faces), "less steep walls in this sandy environment". Gate Canyon itself: "holy shit this canyon is amazing".
- [ ] **Old node `01334` (km 66.7): trestles too long, curves too broad.** "tighter curves are probably the answer, it's ng": hook into each side draw and cross near its head. Relocation uses rmin 75 m; consider 60 m on the steepest parts.
- [ ] **Trestle ends: fills too steep.** Old segment `01344` (km 67.2): beside the bridge "the fills are awkward ... the terrain is too steep. Trestle probably needs to be longer." Rule for `mainline_to_map.py`: run each trestle on until the deck is within ~3-4 m of the ground, and on steep sidehill also where the 1.5:1 fill toe would run far down the slope.
- [ ] **Trestles at most ~45 m tall.** Old node `01404` (km 70.2), "stunningly spectacular", but the middle span has no bents: AutoTrestle finds the ground with a 50 m raycast (`AutoTrestle.Raycast`, maxDistance 50), so deeper gaps get none. Keep fills under ~45 m when relocating; if a taller crossing is truly necessary, the author is open to a custom bridge model.
- [ ] **Cut faces must read as rock, not sand.** `roadbed.py` now cuts at 1/2:1 (63 deg); check that the game's slope-driven rock texture shows. If not, paint cut faces with a rockier land cover.
- [ ] **Fills look sandy, "like they'd blow away".** `roadbed.py` marks cut and fill surfaces as Dirt (22); check in game.
- [ ] **Washes.** The author found three within 1 km (km 78–79, "very washy area"). `mainline_to_map.py` now detects washes and spans each channel with a short pile trestle (254 of them, 12–54 m, median 22 m), the game having no culverts. Check they look right.
- [ ] **Bare from a distance, green close up** (desert west of the basin). Distant terrain colour and the near ground cover disagree; find which ground cover is green there.
- [ ] **Green the draws.** Old node `01453` (km 72.65), a big trestle: "it'd be sweet if there was water below, or at least shrubbery in sheltered areas like that. It's a bit one-dimensional now." Idea: in `desertify.py`, compute drainage (flow accumulation) and hollows (ground below its surroundings) from the heights, and grow Shrub, plus Trees in the bigger draws, along them, thinning out up the slopes.
- [ ] **Livelier climate.** "It's awfully bare out here." Ideas: water in some washes and the canyon creeks (Nine Mile Creek is perennial, with cottonwoods and hay fields; Minnie Maud and Gate Canyon creeks too) as small river splines with riparian trees; denser sagebrush and greasewood; more bunchgrass. The long desert section itself is liked: "awesome".
- [ ] **Trestles bunched at every node.** Two bridge segments meeting at a node each end in a bent plus two extra bents, so bents clustered every 50 m. Fixed by merging bridge segments (longest game curve within 1 m of the line); check, especially on tight curves where segments stay ~50 m.
- [x] **Seam south of Myton**: a cliff about 1/3 tree high along the old-block edge (smooth.py had lowered the old tiles). Fixed by `seam.py`.
- [x] **Buried track** where the line cut through rises: the game's roadbed cuts at most 1 m. Fixed by `roadbed.py`.
- [x] **Cottonwoods too tall and piney** (the poplars are columnar). Beeches now stand in; check.
- [x] **Map-load crash** with the full line: the game's AABB tree of track masks overflowed the stack when segments loaded in order. Fixed with hashed ids.

## Before release

- [ ] **Desert colouring and flora.** Required to ship (author, 2026-12-06). The Uinta Basin is sagebrush, greasewood, pinyon-juniper and bare shale, not Smokies forest. With the default palette, even fetched land cover renders "quite green".
  Findings (2026-12-06): ground textures, plant prototypes and density graphs live in `MapProfile`, a Unity asset baked into the game, and map packs cannot replace it. The data we do control is the per-cell **biome code** in each tile's `RBIO` chunk (10 Water, 20 Bare, 22 Dirt, 23 Gravel, 30 Grass, 40 Shrub, 50 Trees, 70 Crops, 80 Built). A fixed palette (`BiomePalette.Default`) maps each code to tree, shrub and grass density. Fetched WorldCover around Myton is 34% Grass and 29% Shrub, which renders lush.
  **Easy-win experiment:** `tools/desertify.py` remaps a pristine copy of the fetched land cover: most Grass and Shrub becomes Bare; Dirt (22, what the base map's yard masks stamp) goes in patches; and Trees plus the surviving Shrub become Wetland (shrubs and grass, zero trees) because the game's trees are pines. Result 1 (Bare only): "unloved grasslands", with pines the main thing wrong and not sandy enough. Result 2 (Dirt patches, no pines; screenshot 2026-12-06): the **base ground texture is green grass everywhere**, so Bare stays green. Dirt is the only code that changes ground colour, and it draws reddish-brown Smokies soil, not basin buff. Brush shows as yellowish tufts. Conclusion: land cover alone can't get there; we need a code mod.
  **Altitude bands** (found 2026-12-06): every stock plant's density graph has an Altitude Band subgraph (bands 1–6) tuned for the Smokies. Our map sits at 1530–1610 m, so only band 4–6 plants grow: heath, dwarf pines, mountain grasses and firs. Lowland plants (poplars, willows, maple, hazel, meadow grasses; bands 1–3) never grow here, whatever the land cover. `desert.json` therefore uses heath tinted sage as sagebrush, dwarf pine as juniper, and mountain grass tinted straw as bunchgrass. Cottonwoods along the river would need the bands shifted for our map.
  **Code mod plan.** *Tier 1 (cheap):* a Harmony patch at map load, applied only when the U&W map is active. It swaps the grass terrain layer's textures for CC0 sand and dry-soil PNGs loaded at runtime, retints grass and shrub details toward sage and straw, and disables the pine prototypes. *Tier 2 (expensive):* sagebrush, greasewood, juniper and pinyon models. Scenery models ship as Unity AssetBundles (`StreamingAssets/AssetPacks/*/Bundle`), so this needs a matching Unity editor and sourced models. Plant *species* and ground textures stay the game's eastern ones; real sagebrush, juniper and desert textures need a code mod that patches `MapProfile`, or Giraffe Lab.
- [x] **Terrain axes and lat/long → world** (from `Map.Runtime.MapStore`/`LatLng`, 2026-12-06): world +x is east, +z is north, y is up. `x = (lon − lon0) × 111111 × cos(lat0)`, `z = (lat − lat0) × 111111`, about the `Terrain.json` origin. Tile (tx, ty) covers x from 500·tx and z from 500·ty; heightmap row = +z, column = +x, sample [0,0] at the southwest corner. Implemented in `tools/rrterrain.py`.
- [ ] **River and riverside scenery** (author, 2026-12-06: "more of a creek"; for later, no input needed). The Duchesne spline is 8–11 m wide because `tools/river.py` takes widths from modern WorldCover water, after a century of irrigation diversions; the 1900 river at Myton was bigger. **Widened 2026-12-06** (`river.py --rewidth 1.8 22 34`: smoothed, 22–34 m, mean 28). The game's river object carves its own bed, (width − 10) m flat at water level plus a 6 m bank, so no tile edits were needed. Still to check in game: the east end (x 2,000–3,000), where it runs against a bluff 10–20 m high and now cuts into it. The riverside should be lusher: cottonwoods and willows, greener ground. The game's poplars and willows are in altitude bands 1–3 and never grow at our 1,550 m, so `Desert.cs` needs to shift their bands for this map and favour them near water (land cover 10 / wetland).
- [ ] **Terrain scars.** The elevation is survey-grade US lidar and carries 20th-century canals, ditches, road fills and levelled fields, anachronistic for ~1900. `smooth.py` (60 m window, changes under 6 m, river protected) removes most of them. Left by hand: the highway cut through the bluff north of Myton (x ≈ −480 m).
- [ ] **Commit terrain tiles?** Currently git-ignored (each tile is ~0.6 MB; the base map's terrain is ~525 MB). Decide on LFS or a release-only artifact.
