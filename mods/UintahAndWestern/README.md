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

## Field notes: second ride (author, 2026-12-07, after the Gate Canyon trace)

**Where we stopped (2026-12-08):** Whole line relocated (2026-12-07) and re-fitted after the author's look on 12-08 ("curve, straight, curve, straight, curve for what looks like it'd be one smooth curve", around old `N-ml-3475-117050`; "a slight turn to the right before the turn to the left", old `N-ml-978f-115900`). `fit.py` now simplifies like a locating engineer: same-hand curves with under 150 m of tangent between become one curve (112 merged), or else a compound curve with no tangent between (21); small reverse wiggles (<30 deg) beside a short tangent are dropped (29); each edit only where the ground under the new line stays within 3 m (6 m for compounds and wiggles) of the trace's rail. Broken-back pairs: 168 -> ~20 (left where the sidehill allows neither). The Myton bluff descent (km ~111-116), where the trace hooked round a knob, is staked by hand: north along the bench, one diagonal down the bluff face at ~2.5%, then the tangent into Myton. The last 2 km are back on the old final tangent (bearing ~21 deg), the one the Myton yard plan is drawn on (`reloc/myton_hand.py`). Now **118.3 km**, 280-odd curves, radius 59-300 m (median ~120); earthwork 3.4-3.7 M m3, max cut 31 m only at the Gate Canyon rock fin (km 65.4, a tunnel). Map: 2,493 nodes, 303 bridge segments, 5 tunnels (km 65.0-66.2). Node ids and km posts changed again. Scratch in `lore/terrain-survey/reloc/` (untracked): `all-t4` trace, `all-f6` fit, `all-f8`/`all-g8` final. **Next: fly it.** Then the open items below (slivers, fill colour, tunnel rock cover).


Node ids below are from build d141526 (they change when the line is rebuilt; the suffix is metres from Wellington, so `062050` = km 62.05). "Fixed" = in the build after d141526, not yet seen in game.

Liked: ground colour ("looks great now"); the traced Gate Canyon climb and summit ("extremely real").

**Alignment character (the big one; needs relocating the whole line with `trace.py` on game terrain):**
- [x] **Tangents and circular curves, not long barely-curving splines.** E.g. `N-ml-4cb6-059850`. "Surveying wasn't that perfect. It'd just be tangents and circles." "The largest curves would not be all that large. No point to it when you're optimized for sharp curves." Fit tangents + simple curves (cap the radius at a few hundred metres) to every section.
- [x] **No "air-lines."** Around `N-ml-69df-014527` (Soldier Creek): too straight for the era's surveying, and not what they'd choose; follow the ground.
- [x] **Canyon floors: stay on one side, on firm ground.** Around `N-ml-9ec8-055200` the line crosses the wash "willy-nilly, back and forth"; around `N-ml-a281-047750` it is "right in the floodplain". Keep to one side at the foot of the slope; cross the wash deliberately on a bridge. Use drainage area (`lore/terrain-survey/drainage.py`, D8 on the DEM) to price the channel and its crossings.
- [x] **Go around rather than build.** `N-ml-bb0d-034750`: two bridges and a big cut where "a couple curves" around would be much cheaper. `S-ml-9f36-020600`: giant trestles "for no clear reason; bit more curving would put it on the hillside".
- [x] **Long high trestle across the valley at the foot of the Gate Canyon climb** (km ~61-62, screenshot): "looks wild ... they'd probably make the route slightly longer to avoid having to do this." The trace started from E's end heading and crossed high; relocate the E/F junction so the line drops to the floor or swings round. *Whole-line relocation 2026-12-07: no trestle over 15 m at Dutch; to check in game.*

**Earthworks (`roadbed.py`, `mainline_to_map.py`):**
- [x] **Fills cut off in walls and floating plateaus on steep sidehill** (lower Gate Canyon, "fantastically butchered fills"): the fill toe never met ground steeper than the fill slope, so it ran out to the 70 m carve limit. Fixed: a segment whose fill toe would land more than 25 m out becomes trestle (30 segments); fills now 1.25:1 rock fill.
- [x] **Fill walls beside short trestles** (no fill under the deck, so a vertical face at each end; slot gullies under short trestles). Fixed: trestles run on until the deck is within 4 m of the ground; fill under a trestle's ends slopes down from the last solid track.
- [x] **Leftover carving from the old line** (up the valley from `N-ml-0812-062050`, the old horseshoe's embankment): `roadbed.py` only rewrote tiles near the new line. Fixed: every other tile is restored from the pre-carve copy (11 tiles).
- [x] **Jagged (sawtooth) cut edges**: the 2:1 face aliased on the 1 m grid. Fixed: the carve is supersampled 3x3.
- [x] **Cuts too wide for NG**: floor 8 m -> 6 m.
- [ ] **Leftover slivers** of ground standing beside a cut ("smooth down the tiny leftover which sticks up"): trim thin fins next to cuts (needs neighbouring tiles to avoid seams).
- [ ] **Fills still look sandy**, with light lines along both sides of a fill some metres out (screenshot 193552). Not the Dirt land cover (checked at km ~-1.5: Dirt matches the fill exactly); suspect the game's own roadbed paint. Look at `Track.RoadbedBuilder`.
- [x] **Chicane in a big curve** at `N-ml-398e-112100` / `N-ml-945e-112050`: node headings came from 50 m survey chords once the splice moved nodes off the survey points (10-14 deg out). Fixed: the line is resampled along a cubic spline (all nodes within 1.4 deg).

**Tunnels:**
- [ ] **The game drops a big rock "mountain" over each tunnel**, which sits oddly on a narrow fin ("I guess it ships rocks along with it"; also `N-ml-8c08-022252`). Find out in the game code what sizes the cover; otherwise only tunnel where the hill is big enough to hide it.

**Washes:** short trestle over a broad swale at `S-ml-24d7-105083` vs a real wash at `S-ml-488a-104683`: author "ok, don't worry about it too far". Drainage area separates them cleanly (0.02 vs 3.6 km2) if wanted later.

## Field notes: first ride over the full line (author, 2026-12-06)

Ids: track nodes and segments are `N-ml-<hash>-<metres from Wellington>` (since 2026-12-06; before that the suffix was the 50 m index, so `01508` = km 75.4). Click a node in the editor to name a spot.

- [ ] **Old node `01438` (km 71.9): cuts "too tryhard".** Cause found: sections F and G were located with curvature priced at 300 and 1,000 m3 per degree, and cuts over 15 m got the linear cost meant for trestles. Relocating F and G at 5 m3 per degree, rmin 75 m, `--cut-cap 1e9` (2026-12-06).
- [ ] **Summit approach, km 73–76: too engineered.** Old node `01462` (km 73.1) and around: "too sophisticated for an NG railroad. That's serious engineering. I think they'd probably follow the terrain more."
  Also too cutty. Around old node `01489` (km 74.45) the line is "unrealistic: should go curvier and less cutty"; old `01508` (km 75.4) sits in a cut 22 m deep and 115 m long, "probably too deep". Relocate section G's upper end with more curvature: `locate.py --pis` with a heavier cut penalty, or hand PIs following the contours.
- [ ] **Gate Canyon climb, km 63–68: deep sidehill cuts**, 25–40 m at km 63.7, 64.3, 65.8, 66.2, 67.0, 67.4, 67.8 (40 m, 95 m long). Same treatment, or a short spur tunnel or two (the game has a Tunnel flag, 8).
- [ ] **Old node `01372` (km 68.6): the 830 m cut, up to 20 m deep**: "unrealistically impressive for this podunk a railroad. Works like this'd be standard gauge for sure." Covered by the F/G relocation.
- [ ] **Tunnels** (author: "Tunnel'd be hype"). First six in (2026-12-07, see above); check portals in game. Where the relocated line still needs a short, deep cut through a spur, make it a tunnel (segment flag 8; the game builds portals and carves the bore). Shallower cuts: flatter walls in the sandy ground (about 1:1, not the 1/2:1 rock faces), "less steep walls in this sandy environment". Gate Canyon itself: "holy shit this canyon is amazing".
- [ ] **Old node `01334` (km 66.7): trestles too long, curves too broad.** "tighter curves are probably the answer, it's ng": hook into each side draw and cross near its head. Relocation uses rmin 75 m; consider 60 m on the steepest parts.
- [ ] **Trestle ends: fills too steep.** Old segment `01344` (km 67.2): beside the bridge "the fills are awkward ... the terrain is too steep. Trestle probably needs to be longer." Rule for `mainline_to_map.py`: run each trestle on until the deck is within ~3-4 m of the ground, and on steep sidehill also where the 1.5:1 fill toe would run far down the slope.
- [ ] **Trestles at most ~45 m tall.** Old node `01404` (km 70.2), "stunningly spectacular", but the middle span has no bents: AutoTrestle finds the ground with a 50 m raycast (`AutoTrestle.Raycast`, maxDistance 50), so deeper gaps get none. Keep fills under ~45 m when relocating; if a taller crossing is truly necessary, the author is open to a custom bridge model.
- [ ] **Cut faces must read as rock, not sand.** First look (2026-12-06): "rocky edges but not rocky all the way through"; rock appears only where the face is steepest (the game paints rock by slope). `roadbed.py` now cuts at 1/2:1 (63 deg); check that the game's slope-driven rock texture shows. If not, paint cut faces with a rockier land cover.
- [ ] **Fills look sandy, "like they'd blow away".** `roadbed.py` marks cut and fill surfaces as Dirt (22); check in game.
- [ ] **Washes.** The author found three within 1 km (km 78–79, "very washy area"). `mainline_to_map.py` now detects washes and spans each channel with a short pile trestle (254 of them, 12–54 m, median 22 m), the game having no culverts. Check they look right.
- [ ] **Bare from a distance, green close up**: cause: ground-cover plants are culled beyond a short range and the ground colour stands in for them; the stock look assumes green ground. Sage tint v1 read khaki with little contrast; v2 (darker grey-olive on the shrub and grass slots, 2026-12-06) to check. Further options: longer detail draw distance if the game exposes it; a far-distance colour map. (Was: (desert west of the basin). distant terrain colour and the near ground cover disagree.)
- [ ] **Custom desert trees.** The stock trees are all forest trees: "too tall and not scrubby ... should be in the middle of a forest ... quite green." Stopgap: beeches only along the river, 55% height, dusty olive tint. Real fix: Fremont cottonwood (gnarled, broad), Utah juniper and pinyon, tamarisk and greasewood scrub as custom models. Find out first how the game lets mods add tree and detail prototypes (MapProfile is baked; GPU Instancer prototypes are shared).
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
