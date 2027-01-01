# Wellington: the interchange terminal

Status: **ready to lay** (2026-12-10); the smelter is laid on its own site (2026-12-12, [below](#the-smelter-on-the-bluff-2026-12-12)): `tools/yard_to_map.py --site we`; see [Into the map](#into-the-map-2026-12-10). Wellington is MP 0, where the 3 ft line meets the Rio Grande's standard gauge.

| File | What it is |
|---|---|
| [`plan-overview.jpg`](plan-overview.jpg) | The whole terminal: main line, wye, strip, smelter in the draw, on hillshade with 1 m contours |
| [`plan-strip.jpg`](plan-strip.jpg) | Close-up of the strip along the Rio Grande: depot and wye, yard, docks, Ewing works |
| [`plan-depot.jpg`](plan-depot.jpg) | The union depot, its two platforms, the street crossing and the depot square at the west end of Main Street |
| [`depot-on-platform.jpg`](depot-on-platform.jpg) | The union depot (Western Structures `ws-depot-union`) on its island platform: Rio Grande standard gauge in front, the 3 ft station track behind |
| [`depot-street-end.jpg`](depot-street-end.jpg) | The street end: clock tower and entrance porch, facing the depot square at the west end of Main Street |
| [`depot-freight-end.jpg`](depot-freight-end.jpg) | The freight end and the stick-work gables |
| [`depot-cross-gable.jpg`](depot-cross-gable.jpg) | Close-up: the cross gable over an operator's bay, brick chimneys, ridge cresting |
| [`site.jpg`](site.jpg) | The site before the plan: terrain, the real Rio Grande, Price River and US-6 |
| `plan.py` → `plan.json` | The layout as code (track polylines in map metres); `render.py` draws it, `site.py` the site. Geometry helpers: `tools/trackgeom.py` |
| [`town/`](town/) | The town (2026-12-11): `town.py` lays out the streets, the depot and the town and writes them into the map; [`town.jpg`](town/town.jpg) the plan, `preview-*.jpg` clay previews of the placed models. See [The town](#the-town-2026-12-11) |
| [`osm-site.json`](osm-site.json) | The Rio Grande, Price River and US-6 from OpenStreetMap, in map metres ((c) OpenStreetMap contributors, ODbL) |

Regenerate from the mod folder: `python lore/wellington/plan.py && python lore/wellington/render.py`. Both draw on the live map tiles (`Terrain/`), the DEM where there are none. See the station table in [`nine-mile-route.md`](../nine-mile-route.md), the progression notes in [`progression.md`](../progression.md) and Myton's plan in [`../myton/`](../myton/README.md), which this folder follows.

## What has to fit (author, 2026-12-09)

All of it sits on the interface between the two gauges:

| Facility | What it does | In game |
|---|---|---|
| **Mount Royal copper smelter** | Dyer ore trains run straight onto the smelter's trestle; matte and blister copper leave on standard gauge, coke comes in on it | An unloader (`rr/copper-ore`), the line's biggest sink. In place from the start |
| **Coal transload** | Carbon County coal from standard-gauge hoppers into 3 ft cars, for the basin (towns, the road's own engines) | A loader on the NG side that fills our empties (Home Fleet) |
| **General transfer dock** | Merchandise, grain, wool and the like between the gauges, by hand or by truck across a platform | Home Fleet [transfer dock](../../../NarrowGauge/README.md#home-fleet-prototype): loader and unloader, a few spots |
| **Liquid transfer** | Fuel oil, gasoline, kerosene, tank car to tank car through a pump house. **Its own dock** (author, 2026-12-09) | A second transfer dock, tank-car spots only |
| **Livestock transfer** | Pens and chutes on both gauges: stock comes off narrow-gauge cars, is rested and watered, then goes onto standard-gauge cars. **Yes** (author, 2026-12-09): Minnie Maud's stock has to go somewhere off the line | A loader/unloader at the pens |
| **Ewing Locomotive Works** | Rebuilds standard-gauge engines and cars to 3 ft; in game, new stock arrives here | The equipment delivery point |
| **Passenger station** | 3 ft trains terminate here; passengers change to the Rio Grande through a union depot between the gauges | Station track and depot |
| **A wye with a long tail** | Turns engines and whole passenger trains (same as River Jct: 320 m tail). Wellington is on open desert benches, so space is no problem | Track only |

**No narrow-gauge local industries in Wellington** (author): the Rio Grande runs through town, so local shippers use the standard gauge. Everything the 3 ft line does here is transfer, the works and the smelter.

## The site

- **The Rio Grande** (today the UP Green River Subdivision) comes down the Price River from the northwest, runs **straight through town for about 2.7 km at bearing ~109°**, from the end of a curve at about (-57750, -72370) to (-55169, -73261) (`plan.py` fits the line to the OSM nodes), then curves southeast toward Mounds at about (-54800, -73450). The OSM "Wellington" station box is at (-57690, -72374), and the passing siding is on the north side from (-57674, -72394) to (-55746, -73061). The coal-loading yard southeast of town is postwar, so it's out of our era.
- **The town** is north of the Rio Grande around Main Street (US-6, due east–west at z ≈ -72440), at about 1,650 m. The **Price River** meanders south of the tracks.
- **North of town** three bench fingers stand 25–50 m above it. The main line (`opth5`) comes down the **west valley** (x ≈ -57170), due south into town. East of the big middle finger, a **draw** (x ≈ -56300 to -56000, between it and a small knob) runs down to the flat at about 1,650 m. The main's placeholder end, (-57184, -72464), is about 100 m from the Rio Grande main.
- **East of town** the ground is open, flat and falls gently toward the river, about 1,645–1,640 m. North of the Rio Grande it is about 500–700 m wide. This is the room the brief means.
- **Prevailing winds** are westerly, so smoke from a smelter east or northeast of town blows away from it.

## The plan (2026-12-09)

**The main line stays as located** (author, 2026-12-09). It comes down the west valley unchanged. Only its last few hundred metres are new: at town it curves east onto the strip, running 46.5 m north of the Rio Grande. An earlier draft brought it down the draw instead (about 1.4%, against 1.1% in the valley) to put the smelter up on the bench. That was dropped: the located line stays, and the smelter goes in the draw.

### West end: the wye, by town

- **Wellington Jct.** The throat curve (R 150) leaves the valley tangent eastward onto the strip. The **west leg** (R 150) leaves 105 m higher up and curves the other way, onto the same line westward. As at River Jct, the throat, the leg and the strip between them form the wye.
- **The tail** runs on west along the Rio Grande, **320 m past the west leg**, to turn whole passenger trains (author).
- **The joint depot is here, by the wye**, at the west edge of town and near where the real Wellington depot stood (author, 2026-12-09: not out past the yard). It is a union depot between the gauges: the Rio Grande siding on its south side and the 3 ft **station track** on its north, with a platform each side. The station track runs beside the tail, about 275 m, and is double-ended, so it is also the passenger run-around.
- **The depot building** (2026-12-09) is Western Structures' `ws-depot-union`: a frame Victorian depot, 8 × 31 m, with a freight wing, a two-storey centre block with an operator's bay on each platform, a waiting-room wing, and a **clock tower and porch on the east end, facing town**; 38.5 m long in all. Its awnings reach 6.6 m either side of its axis. **Both trains stand close under them** (author, 2026-12-09): each track is 9.5 m from the depot's axis, about 3 m outside the awning edge. The 3 ft station track stays at -37, so the depot's axis is at -27.5, and the Rio Grande gets its own **depot track** at -18; the siding stays where the real one was. Since 2026-12-11 the depot track leaves the Rio Grande main at s 390, west of the siding's own switch (its first switch, on the siding's idealised line at s 448, hung in the air), and rejoins the siding at s 906: straight from s 525 to 799, 274 m, for a long passenger train (author). Between the two tracks is one **island platform**, 15.8 m wide, with the depot standing on it (Western Structures' `ws-platform-island-20` segments). The station track is straight at full offset only from about s 544 to 681 (its ladders take the rest), so the platforms, the depot and the crossing all sit on that straight, with the depot at its east end.
- **The street:** the depot square is at the west end of Main Street, north of the tail. A plank crossing over the tail and the station track, just east of the porch, leads onto the island and to the tower door. A passenger train standing at the platform has its engine at the west end, so it stays clear of the crossing. Main Street reaches the square from the east, inside the wye, and crosses the west leg on the way.
- **Passenger trains:** a train from the north takes the west leg and runs straight into the station. To leave, the engine runs around and the train goes back up the west leg. To turn the whole train instead, it goes east along the base, backs up the throat curve, and comes down the west leg.

### The strip along the Rio Grande

Offsets north of the Rio Grande main:

| m | Track |
|---|---|
| 0 | Rio Grande main (OSM alignment) |
| -5 | Rio Grande passing siding (where the real one is) |
| -10 | Rio Grande dock tracks (stubs off the siding) |
| | the docks |
| -24 | 3 ft dock tracks (stubs off the dock lead) |
| -28.5 | Dock lead (double-ended) |
| -33, -37.5, -42 | Yard 1–3 (sorting for the docks) |
| -46.5 | 3 ft main |
| -51 | A-D track (double-ended) |
| -55.5 | Storage track (2026-12-21; s 1605-1760, off the A-D track) |
| -60, -64.5, -69 | Engine service track, enginehouse track 2, coach track (2026-12-21) |

From west to east:

1. **Yard and docks**, from the throat east for about 550 m. The docks, west to east:
   - **general transfer dock** (platform between the gauges);
   - **liquid transfer** (pump house, tank cars only);
   - **coal transload** (standard-gauge hopper pit, conveyor, bin over the 3 ft track);
   - **livestock transfer** (pens and chutes on both gauges), at the downwind east end.

   Each dock has a 3 ft stub on one side and a standard-gauge stub on the other.
2. **Engine servicing** on the north side by the wye: an ash pit, coal, water and sand, and a **2-stall enginehouse with room for two more**. Myton has the shops, so Wellington only lays engines over. **Helpers:** if Soldier Creek gets helpers (not guaranteed), they are fuelled and stabled here, since the foot of the climb (km 8) isn't far (author, 2026-12-09).
3. **Ewing Locomotive Works** at the east end, past the docks (below).

**The Rio Grande is kept clear for live trains later** (author, 2026-12-09: automatic RG operations someday, or at least the occasional through train). Its main runs through the whole scene on the real alignment. Everything of ours is north of it, and all standard-gauge tracks come off it or its siding with real turnouts. No 3 ft track crosses a standard-gauge one anywhere.

### The smelter, in the draw (superseded 2026-12-12)

Superseded by [the smelter on the bluff](#the-smelter-on-the-bluff-2026-12-12): n3t no longer passes the head of the draw. The draw tracks are still in `plan.py` (kind `ore`, skipped by `yard_to_map.py --site we`).


- **Ore arrives from above** (author, 2026-12-09). A plain spur (no loop) leaves the main up on the fan at **Smelter Jct** (opth5 km 2.8, rail 1,684 m), where the located line's tangent toward Soldier Creek passes the head of the draw. It runs due south down the draw, falling about 2% with the fan (1.3 km to the trestle; it could ease to ~1.4% by running out onto the trestle high), onto the **ore trestle and bins**: 300 m, one ore train, ending at a bumper.
- **Working it:** a loaded train comes down the main and runs onto the spur and the trestle, engine first. The engine runs around on the **run-around track** just above the trestle (320 m). It pulls the empties back up the spur and goes north on the main. Ore trains never come into Wellington itself: the heaviest traffic on the road stays off the strip.
- **The plant** steps down the draw below the bins (roasters, furnaces, converters), against the knob's west toe. The **Rio Grande's smelter spur** comes off its siding east of the strip and runs north up the east side of the draw to the plant's foot: coke in, matte and blister copper out. The **slag bank** is north-west of the plant, between the bluff and the Rio Grande (2026-12-13, below). The prevailing westerlies carry the smoke away from town.
- **The look** (author, 2026-12-09): like the **Argo mill** at Idaho Springs. A big multi-storey frame and corrugated-iron plant stepping down the slope, with the ore trestle at the top, tall stacks, and the slag dump below. **Garfield** (ASARCO, Utah, 1906) is the same hillside idea, less dramatic ([utahrails](https://utahrails.net/mining/smelters-garfield.php); Shipler photos from 1905–06 at the Marriott Library). It is the line's landmark building. **Model:** at first RTM's Copper Concentrate Mill, built for a hillside, "looks near perfect" (author, 2026-12-09); on the site it chose it stood up too tall and bare, so the works are now our own (2026-12-13, below) and the mill goes to Dyer. See [`../buildings.md`](../buildings.md).

### Ewing Locomotive Works, at the east end of the strip

**In line with the docks** (author, 2026-12-09), at the end of the 3 ft main between it and the Rio Grande siding. Standard-gauge engines and cars come in off the siding on their own wheels. They leave on 3 ft trucks along the main, whose east end runs into the erecting shop. Each gauge has its own track into the shop, with a crane between them: **no dual-gauge track** (author, 2026-12-09). The 3 ft track is the equipment delivery point.

**Built 2026-12-16.** The main ran on to s 2432 (it stopped at s 2330, so the planned shop had both tracks for ~30 m); both tracks now run parallel 16.5 m apart through the shop, s 2318-2440 (3 ft at offset -46.5, standard gauge at -30). Industry `uw-ewing-works` (`industries.json`): one Interchange on the 3 ft track in the shop, Narrow Gauge Equipment Only. Building: Western Structures `ws-ewing-works` (`blender/ewing.py`), placed and fitted by [`ewing.py`](ewing.py) (prints the `--grade`/`--cross` to build it with).

### Notes

- **The transfers are small in game.** Each is a loader or unloader with a few car spots on the 3 ft side. The standard-gauge side is scenery for now. So the narrow-gauge tracks are what need to fit, not two full yards.
- **The ground falls about 0.9% west to east along the strip** (about 1,651 m at the throat, 1,643 m at Ewing's). Grade the yard flatter, as at Myton.
- **The main line's end.** `opth5`'s frozen end tangent (PIs 0–1) gives way to this plan's throat: the valley tangent (PI 2 → PI 1) now ends at the throat PI on the strip, at about (-57164, -72521). The optimizer's fixed terminus should come from `plan.json`, as Myton's does.
- **Track centres are 4.5 m** (standard gauge, for now), as at Myton.

## Into the map (2026-12-10)

The main line (the terrain session's `N-ml-*`) now stops at km 0.326 on n3t's valley straight, at `N-ml-a537-000326`. Below that point the main, the throat, the wye and everything on the strip are the terminal's. The plan is drawn on `reloc/n3t.json`; opth5's last tangent is gone. **The smelter is tabled** (author, 2026-12-10): n3t no longer passes the head of the draw, so the spur off opth5's tangent no longer works. The author leans toward moving the smelter beside the main in the west valley. `yard_to_map.py` leaves the smelter tracks out until then.

Changes from the first sketch: real No. 6 ladders for the yard (one lead each end, a switch about every 27 m; the sketch's tracks crossed each other), and docks 60 m apart so each stub's turnout clears the next. That needed about 400 m more strip, so **Ewing's works moved east to s 2220-2330**. The Rio Grande follows the exact tangent through the strip (s 350-2650), since all its turnouts come off it. Outside that it follows OSM.

`tools/yard_to_map.py --site we` lays `plan.json` into `Data/Map.json` as yard track (`N-yd-we-*` / `S-yd-we-*`) and writes one `lore/terrain-survey/rail-yd-we-NN.npy` per track for `tools/roadbed.py` to carve. Without `--write` it only checks. It checks each switch (in the game, any node with three segments: its two diverging segments' rails have to cross within them, or there is no frog), tracks fouling each other without a switch, the steepest grades and the sharpest game curves. Heights follow the game ground (pre-carve copy), smoothed, plus the 0.6 m roadbed lift `mainline_to_map.py` uses. Tracks beside the main take the main's height, so the yard is level crosswise. Yard, passing, engine and spur tracks get full ballast; standard-gauge tracks are marked `standard`.

### Playthrough 2 changes (2026-12-21)

From the author's second playthrough (`lore/beta-punchlist.md`, items 10-13). Positions are `plan.py`'s s along the Rio Grande tangent.

- **Engine ladder.** The way into the enginehouse was "awkwardly sinuous": the service track left the A-D track and enginehouse track 2 left the service track, so an engine bound for track 2 took three reverse curves in a row. Now one No. 6 lead (R 120) leaves the main north at s 1137, where the A-D track's switch was, and the A-D track, the service track, track 2 and the coach track each leave it on their own switch, as the yard ladder does on the south side. The service track and track 2 end where they did, so the enginehouse, coaling tower, water column, diesel stand and repair spans stand where they stood (their metres along the tracks changed: `industries.json`, `../engine-service.json`).
- **Coach track** (coach repair): the ladder's last track, single-ended, 4.5 m north of track 2, about 75 m of straight ending 10 m short of the enginehouse doors (s 1366). Part of the Wellington Repair Track since 2027-01-01 (author: "it should just repair whatever, not just coaches"): any equipment, and repair parts can be unloaded there.
- **Short run-around**: a pair of No. 6 crossovers between the main and the A-D track, the main's switches at s 1400 and 1527 (127 m), east of the engine terminal. Nearer it, the A-D track's switches stood within 30 m of the coaling tower and water column.
- **Storage track**: single-ended, off the A-D track to the north (switch s 1560, R 100), straight from about s 1605 to its stub at s 1760.
- **Yard crossover**: a No. 6 crossover from the dock lead (s 1375) back west onto Yard 3 (s 1328), midway along the yard, so a cut off the docks goes into the yard without running round by the west ladder. At s 1360 and 1350 its frog's rails stood 5 cm apart in height.

## The smelter on the bluff (2026-12-12)

![plan](smelter/plan-overview.jpg)

**Site.** Three sites were compared on the in-game ground ([`smelter_sites.py`](smelter_sites.py), [`smelter-sites.jpg`](smelter-sites.jpg), close-ups `smelter-site-a/b/c.jpg`): A, the bench toe beside the main in the west valley; B, the draw (the old site); C, the nose of the west bench above the Rio Grande at the west end of town. **C** (author, 2026-12-12). Real smelters sat on the parent road, near water and facing down a slope: here the bench falls ~10 m in 40 m to the flat by the Rio Grande, 250 m from the Price River. Its Rio Grande side costs almost nothing, and the westerly smoke drifts over the bench, away from town. No standard-gauge track may cross a 3 ft one, so the plant had to be west of the 3 ft main or past its east end: C is west of it.

**Track** ([`smelter/plan.py`](smelter/plan.py) → `plan.json` → `tools/yard_to_map.py --site sm`; ids `N-yd-sm-*`, `S-yd-sm-*`; carved with `roadbed.py --only 'rail-yd-sm-*'`: cut 18k m³, fill 5k m³):
- **Smelter Jct** is the main line's node `N-ml-1f42-001976` (km 1.976). The spur leaves it southbound with an S-curve west, so a loaded train from Soldier Creek runs straight in. The frog is checked against the main's own segment (rails 0.3 cm apart in height).
- **Level, not climbing** (author, 2026-12-12). A junction at km 0.97 would have climbed 7 m through the gap, leaving a choice between shoving loads uphill or a run-around in a deep cut. From km 1.976 (1670.9 m) the spur runs almost level to the trestle (1668.5 m): the main's grade for 100 m, then an even 0.08% fall. It runs 2.0 km along the foot of the west bench, ~90 m west of the main, then turns west through the saddle between the bench lobe and the knob (cut 5 m at most), across the terrace and round onto the bluff edge.
- **Run-around** on the bench-toe straight, on the main's side: 344 m switch to switch, within ±2 m of the ground.
- **Ore trestle**: along the bluff edge to a bumper, partly on the R 120 curve onto it. The bins span is ~180 m (about 13 hoppers). The bins stand below it on the bluff face, and the plant on the flat below. Scenery placeholders: `features` in `smelter/plan.json`.
- **Working it**: a loaded train runs in engine first, runs around on the bench toe and shoves the cars onto the trestle, all on the level. The empties come out engine first, facing north onto the main.
- **Rio Grande siding** (author, 2026-12-12): standard gauge, 275 m switch to switch on the plant side of the Rio Grande main below the plant, between it and the bluff toe. Coke and supplies in; matte and copper out. Its switches are two of the main's own through nodes (`N-yd-we-0131-0040`, `N-yd-we-5575-0051`), so no Wellington id changes. Each gets a third segment. The turnouts are 22 m curves (R 120; R 100 at the south switch, where the main curves toward the siding), so each frog falls inside the main's 25 m segments. Rails at the frogs match within 1.3 cm. The siding stays 4.7–5 m from the main round its curve and takes its heights from the main's nodes. A re-run of `--site we` renumbers those two nodes: re-run `--site sm` after it and update the anchors.
- `yard_to_map.py` gained a per-track **profile** (`[[metres, node height], ...]`) for this: it replaces the smoothed ground on a site's main.

**Industry** ([`smelter/industries.json`](smelter/industries.json) → `industry_to_map.py --site sm`): `uw-wellington-smelter`, **Mount Royal Smelter**, in the Wellington area. An `IndustryUnloader` for `rr/copper-ore` (any `HM*` hopper) on the trestle, with no contract, sized for Dyer's T5 output (4,600,000 lb/day). **Ore is captive traffic** (author, 2026-12-12), as the base game's logs and sawmills: the smelter orders nothing and sends no empties away. Each hopper's auto destinations take it here loaded and back to Dyer empty, and the smelter pays both legs by distance. It needs neither the interchange nor the home fleet.

**Smelter Road**: a dirt street about 350 m long from the west end of West 100 North to the plant's east end, on the flat (1654–1656 m) between the bench toe and the Rio Grande. It crosses no track. It lives in `town/town.py` (street `smelter`, object `we-town-st-smelter`).

**Buildings** (2026-12-13, [`smelter/scenery.py`](smelter/scenery.py) → objects `we-smelter-*`, editor folder Mount Royal smelter; plan [`smelter/scenery.jpg`](smelter/scenery.jpg)). Our own works (Western Structures, `blender/smelter_*.py`), **between the ore track and the Rio Grande** (author, 2026-12-13). The RTM Copper Concentrate Mill tried here first is made for a much steeper hillside: on this slope its 54 m tower stood up bare and bright. It goes to **Dyer** as the concentrator (author: "might be better to just use at Dyer").
- **The ground** between the tracks, square to the ore track: a bench at 1667–1668 for ~45 m, an ~8 m step over 25–30 m, a terrace at ~1658 for ~40 m, then down to the Rio Grande siding (1654.5). The strip is ~165 m long, 100–155 m wide. The works use the step as terraced smelters did; nothing is graded.
- **Track-hopper house** (`ws-smelter-hopper`, 20 × 9 m) over the ore track at the start of the trestle's straight, open at both ends (drive-through): hoppers dump into its pits, and a 103 m tail runs on beyond it to the bumper. The belt leaves the pits underground, and a covered **conveyor gallery** (`ws-smelter-gallery`, made for this site) runs square from the house's downhill wall up to the conveyor house on top of the bins.
- **Ore bins** (`ws-smelter-bins`, 70 × 10 m, 9 m tall, timber) at the top of the step, gates and charge-car deck at 1666 on the downhill side. Three level **charge-car bridges** (`ws-smelter-bridge-20`, 20.5 m) cross the step to the feed floor; a small turntable on the deck's 2 ft track turns the charge cars onto each.
- **Blast-furnace building** (`ws-smelter-furnace`, brick, 75 × 20 m, 12 m eaves, louvred monitor, five furnace downtakes) on the lower terrace, floor 1658, feed floor 8 m up level with the bins' deck; its open tapping shed faces the Rio Grande. The **converter shed** (`ws-smelter-converter`, corrugated iron, 40 × 18 m, 16 m eaves) stands beside it to the south-east, the brick **roaster house** (`ws-smelter-roaster`, 28 × 22 m, two iron stacks to 28 m) on the bench between the ore track and the bins.
- **Flue and stack**: the brick dust flue (`ws-smelter-flue-12`) climbs from the furnace building's north end up the step in eight ~11.7 m segments pitched to the ground, 1658.4 to 1666.7, to the 80 m stack (`ws-smelter-stack-80`, lip ~1747 m) on the bench. As at Garfield and Murray, the stack stands above the works and is the only tall thing.
- Everything is laid out in a frame along the ore track (u along it, v square to it toward the Rio Grande). The WS FBX export mirrors X (Blender +X is Unity −X), so the long buildings take yaw 329.3 to put their downhill side toward the Rio Grande.
- **Smelter Road** was in the map but invisible: on bare ground a dirt street is the same colour as the desert (Dirt and Bare draw one ground slot). It now has 3 m bands of brush (land cover Shrub) along both ditches, in `town/town.py`.

- **Slag line** (author, 2026-12-13: "a little 2ft line to the slag pits", then "use real 2ft track", then "extend the 2ft the other way instead, into the empty desert"): slag is the plant's waste, tapped into pots under the furnace building's shed and run out on the smelter's own 2 ft line, as at many western smelters. Real game track, 2 ft gauge (`smelter/plan.py`, kind `2ft`, ties 0.85 m apart, no ballast: laid on slag), standing alone: from a bumper inside the south-east end of the tapping shed, out of its north-west end screen, past a spur to the dinky's one-stall **engine shed** (`ws-smelter-dinkyshed`, cut into the bluff toe), then up a 3.5% incline (200 m, 7 m up) onto the **slag bank** in the empty strip between the bluff and the Rio Grande, north-west of the works. On top it fans into three **tipping tracks** along the bank's edges. The bank is ground: `tools/pit_dig.py` builds it into the pre-carve tiles (a `heap` part in plan.json's `pit`: level between the top tracks, faces at the angle of repose, ~27,000 m³, up to 8 m high), land cover Dirt (no plants); a slag skin model made for this site lies over it (`ws-smelter-bank`; `tools/bank_heights.py` makes its heights from the carved ground). Its toe stays 25 m or more from the Rio Grande. No cars on the line for now (author: "I'll do it at some point when I make real 2ft kit").
- **Copper out by rail**: the converters' blister copper (pigs) goes east to a refinery by the Rio Grande. The **copper house** (`ws-smelter-yard-copperhouse`, corrugated iron on a timber dock at car-floor height, pigs stacked on the dock) stands on the new **plant track**, between the furnace building and the converter shed.
- **Unloading** (author, 2026-12-13: "cars to unload should be spotted at the upper end of the spur and then teleport through to the lower end"): loads are spotted on the hopper span (the bins' north end to the house's exit); the game's unloader empties them, and the mod's `TeleportThrough` (`src/TeleportThrough.cs`, `teleports.json`) moves each emptied lead car through to the open end of the tail, coupled to the empties already there, one car every 90 game seconds when the way is clear. The game itself only teleports the other way (its mines' loaders).
- **Blower and power house** (`ws-smelter-blower`): the furnaces' blowing engines and the conveyors' dynamo, brick with a boiler lean-to and a 30 m iron stack, on the flat north-west of the furnace building. **Office** (`ws-smelter-office`): two-storey frame, at the end of Smelter Road where it comes in from the town. No locomotive engine house for standard gauge: the U&W switches the ore track and the Rio Grande its plant track.
- **Later, maybe** (author, 2026-12-13): old slag dumps were dug again for railroad ballast or reworked for their zinc and lead, which would make a standard-gauge loading spot at the bank's foot.
- **Plant track** (author: the siding is "pretty wimpy for an industry of this scale"): standard gauge, a 174 m stub off the Rio Grande siding's south-east end (switch at 195 m along it) running back north-west along the plant 5 m to its plant side, following the siding's curve. In `smelter/plan.py`, laid by `yard_to_map.py --site sm` and carved (`roadbed.py --only 'rail-yd-sm-*'`). Coke, flux and supplies in, copper out. Scenery traffic for now: the game's smelter industry only takes ore in.

**Not done:**
- Smoke; a copper loader on the plant track if the Rio Grande ever carries traffic.
- Not yet seen in game.

## The town (2026-12-11)

`python lore/wellington/town/town.py [--write]` (from the mod folder) lays out the town and, with `--write`, puts it into `Data/Map.json` as objects `we-town-*`, in the editor folders Wellington / Streets, Depot, Town. A rerun replaces only those. The tooling is `tools/scenery.py`; prop footprints and the side each front faces are in `tools/props.json` (read from the packs' bundles, fronts checked on clay renders).

| | |
|---|---|
| [`town/town.jpg`](town/town.jpg), [`town-west.jpg`](town/town-west.jpg) | Plan: streets, track, footprints (red Western Structures, green base game), poplars and lawn; close-up of the west end |
| [`town/preview-overview.jpg`](town/preview-overview.jpg), [`preview-main-street.jpg`](town/preview-main-street.jpg), [`preview-depot.jpg`](town/preview-depot.jpg) | Clay renders of the placed models on the terrain (Blender, untextured) |
| [`town/osm-streets.json`](town/osm-streets.json) | The real town's streets, from OpenStreetMap ((c) OpenStreetMap contributors, ODbL) |

- **Streets** follow the real grid: Mormon blocks of about 132 m, Main Street east-west at z ≈ -72441, 100 West, 200 West and 100 East to 400 East, 100 and 200 North. The 3 ft main comes down the line of Center Street, so the town lies mostly east of it. They are **dirt streets**: the game's road builtin with `renderMesh` off, which flattens and paints the ground but draws no paved mesh. Main is 12 m wide, the others 8 m.
- **Level crossings:** Main Street crosses the west leg and the 3 ft main, 200 North crosses the main north of the junction, and a plank crossing leads from the depot square over the tail and the station track to the island. Each is held level at the rails' height minus 0.1 m, as the base game's crossings are, and ramps back to the ground over 12 m. Elsewhere every street edge stays at least 3 m clear of track (checked).
- **Main Street's west end** bends north of the west leg and the tail to the **depot square** (plan.py's, 50 × 25 m), where the real street bends toward the old depot.
- **The depot:** `ws-depot-union` on five `ws-platform-island-20` segments (100 m, s 568-668 on plan.py's frame, inside both tracks' straights), tower and porch toward town. Its height is the two tracks' mean minus 0.1 m, so the deck stands about 0.2 m above the rails. The **Union Hotel** (`ws-town-hotel-1`, a frame hotel; Western Structures' `ws-railroad-hotel` stood here for an hour on 2026-12-21 and went back, author: better than showing our own asset prominently twice; the Railroad Hotel mod's overnight stop is Myton), a Wells Fargo express office and a saloon face the square.
- **Main Street, 3 ft main to 300 East:** a brick block (Terrah's 1- and 2-storey shops: bank, cafe, pool hall and others, butted in rows from the corners), the WP&Y general store as the **Co-op Mercantile** and a red one as dry goods, the WP&Y post office, frame false fronts, a livery stable and a blacksmith on the south side, the section foreman's house and bunkhouse toward the engine terminal, and the **ward meetinghouse** (Terrah's brick church) set back on the north side. The **false fronts** are stacked from Terrah's parts: a storefront floor, a gable roof behind, the false front raised one storey (3.49 m) and its cap. Check these first in game.
- **Houses** on big lots along 100 and 200 North, 400 East and South 200 East, most with a barn or shed behind: base-game farmhouses, cottages and bungalows and Western Structures' frame houses. **School** and **St. Anthony's mission** on 200 North. In all 91 buildings and 39 barns and sheds, besides the depot and its platforms.
- **Pads:** props with no foundation of their own (most of the town buildings, the barn) get a RectangleMask that flattens the ground to the prop's height, paints it Built and cuts trees. The ground is flat (1,648-1,653 m), so the only places it varies more than 1.5 m under a building are two lots near the bench toe on 200 North.
- **Dependencies:** the map needs Western Structures (`dibujaron/western-structures`), in `Info.json`. It needed the RTM Asset Pack too until 2026-12-28.
- **Not done:** the enginehouse. `ws-enginehouse-2` needs its two tracks 4.5 m apart, but enginehouse track 2 diverges from the service track (7-8.7 m apart over the last 60 m). Also not done: the docks, Ewing's works, the water tank and coal (ops builtins), trees (Lombardy poplars along the streets would read as Mormon Utah), fences.

### Second pass (2026-12-11)

[`town/town-west.jpg`](town/town-west.jpg) is a close-up of the west end: depot square, Front Street, the wye. Checked clean and written to `Data/Map.json` (820 `we-town-*` objects: 17 streets, 287 props and parts, 516 masks).

- **Center Street** (12 m) runs down the 3 ft main from 200 North to Main Street, **street running**: `scenery.py`'s `street(..., running=True)` holds the surface at rail − 0.1 m point by point (within 2 cm along its length) and waives the track-clearance check. The wye switch lies in the street.
- **Wye Street** (10 m), street running down the wye's west leg from the switch to Main Street, ending on Main's centreline: the short way from the depot square to 100 North, which people would walk anyway.
- **100 North** crosses Center Street on the grid line, both halves (an earlier draft offset the west half to keep it off the switch; with street running that isn't needed). West 100 North runs on past 100 West and 200 West to x −57585.
- **300 North** and 100 to 300 East carried north to it: houses east of the main (west of it the bench rises to 1,665 m).
- **More business**: **Front Street** west from the depot square, its north side facing the tracks (saloons, a boarding house, rooms, a chop house, a laundry, a freight forwarder, the trainmen's bunkhouse, the Wellington Commercial Co.); Main Street's north side from the square to 100 West; the first blocks of 200 West (Uintah Hotel, telegraph and assay offices) and 100 West (land office, doctor, undertaker, wagon shop).
- **The wye square**: north of Main, the **Junction House** hotel on the Center Street corner and a short row; south of Main, **Wye Park**, a lawn (land cover Grass, biomeClass 30) ringed with poplars, open toward Main Street.
- **Street trees**: poplar rows along the residential streets and Main (land cover Trees, biomeClass 50, which grows only poplars under the code mod), broken at intersections, track and buildings. Masks stamping land cover come from the decompiled `Map.Runtime` (`MaskTarget.Biome`); **check in game first** that trees and lawn appear.
- Residential balance: more lots on West 100 North, 300 North and 200 North's north side. Totals: 17 streets, 236 props (plus 51 stacked parts), 120 pads, 396 tree and lawn bands.
- **The creek at the east end** (creek-006, 2026-12-11): it comes down the line of 300 East and turns east north of Main. `scenery.py` now checks streets and props against the creeks' beds. **300 East follows its west bank** (14 m off the creek's centreline) instead of the grid; 200 and 300 North end at it; **100 North and 400 East cross on timber bridges** (Western Structures `ws-road-bridge-14`, 14 m, 6 m deck, since 2026-12-13; RTM's `rex-bridge-pack/bridge-1` turned out to be a 3.2 m steel footbridge, set a metre too low; street ends held at deck height). The street ends at a deck have 1 m butt caps, so their roadbed doesn't fill the channel the river builtin cuts (punchlist, item 8). [`town/town-east.jpg`](town/town-east.jpg) is the close-up.
- **Barns**: the red `rr/barn` was everywhere; outbuildings now mix it with `ws-farmbarn-1..2`, `ws-shed-1..3` and the utility shed.
- **Street colour**: dirt streets are the same colour as bare desert, because Dirt, Bare and Built all draw the base ground slot. A tint on one slot (`desert.json`) moved nothing, and the road mesh (`renderMesh`) is asphalt and clips. Instead the town is **greened**: land cover Grass on the house blocks (irrigated lots and pasture; `scenery.py`'s `fill`, 77 rectangles), so the tan streets show against them. Not on Main's business frontage, the railroad district, south of Main, the wye or the creek banks.
- **Front Street's ground** (2026-12-14): the railroad district isn't greened, and west of x -57500 the fetched land cover is Bare, so Front Street read as desert; a Built mask band (biome 80) over it didn't show in game. Only the tiles' own Built draws as the light town ground seen east of it, so the street and its frontage are painted Built into the tiles (`town/cover.json`, written by town.py; `tools/cover_paint.py`, also a step of `tools/build_world_terrain.py`). The street moved 8 m toward the tracks (its edge 8 m from the nearest track, was 16) and the row's fronts to 1 m off it.
- **Off square**: houses turned up to ±4.5° and outbuildings up to ±14° from their street (author: "feels like SimCity 2000"); the butted brick rows stay square.
- **Platform**: the five island-platform segments are tilted to the track's 0.8% grade, so they no longer step 16 cm each; the depot stays level.
- Still open: the enginehouse (track 2 spacing), fences, docks, Ewing's works. (2026-12-16: enginehouse, docks and Ewing done; fences left.)

## Steps

1. [x] **Site** (2026-12-09): [`site.jpg`](site.jpg), [`osm-site.json`](osm-site.json). Re-rendered on the full tile fetch.
2. [x] **Plan as code** (2026-12-09): `plan.py` → `plan.json`, `render.py`. [ ] `linediagram.py` (terminal schematic, as Myton's).
3. [ ] **Connect the main line:** the optimizer's Wellington terminus from `plan.json`; `mainline_to_map.py`, `roadbed.py`.
4. [ ] **Into `Data/Map.json`** (perhaps with Myton): the Home Fleet interchange, the transfer docks as loaders/unloaders, ~~the smelter as the copper-ore sink~~ (done 2026-12-12, captive), the equipment delivery spot at Ewing.
5. [x] **Town** (2026-12-11): streets, depot and platforms, the civilian town ([above](#the-town-2026-12-11)). [ ] See it in game.
6. [ ] **Docs:** the system line diagram, and rates for the Wellington docks in [`progression.md`](../progression.md) (an open item there).
