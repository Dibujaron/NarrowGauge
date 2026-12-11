# Wellington: the interchange terminal

Status: **ready to lay** (2026-12-10), except the smelter: `tools/yard_to_map.py --site we`; see [Into the map](#into-the-map-2026-12-10). Wellington is MP 0, where the 3 ft line meets the Rio Grande's standard gauge.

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
- **The depot building** (2026-12-09) is Western Structures' `ws-depot-union`: a frame Victorian depot, 8 × 31 m, with a freight wing, a two-storey centre block with an operator's bay on each platform, a waiting-room wing, and a **clock tower and porch on the east end, facing town**; 38.5 m long in all. Its awnings reach 6.6 m either side of its axis. **Both trains stand close under them** (author, 2026-12-09): each track is 9.5 m from the depot's axis, about 3 m outside the awning edge. The 3 ft station track stays at -37, so the depot's axis is at -27.5, and the Rio Grande gets its own **depot track** off the siding at -18 (straight from s 561 to 696); the siding stays where the real one was. Between the two tracks is one **island platform**, 15.8 m wide, with the depot standing on it (Western Structures' `ws-platform-island-20` segments). The station track is straight at full offset only from about s 544 to 681 (its ladders take the rest), so the platforms, the depot and the crossing all sit on that straight, with the depot at its east end.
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
| -60, -64.5 | Engine service track, enginehouse track 2 |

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

### The smelter, in the draw

- **Ore arrives from above** (author, 2026-12-09). A plain spur (no loop) leaves the main up on the fan at **Smelter Jct** (opth5 km 2.8, rail 1,684 m), where the located line's tangent toward Soldier Creek passes the head of the draw. It runs due south down the draw, falling about 2% with the fan (1.3 km to the trestle; it could ease to ~1.4% by running out onto the trestle high), onto the **ore trestle and bins**: 300 m, one ore train, ending at a bumper.
- **Working it:** a loaded train comes down the main and runs onto the spur and the trestle, engine first. The engine runs around on the **run-around track** just above the trestle (320 m). It pulls the empties back up the spur and goes north on the main. Ore trains never come into Wellington itself: the heaviest traffic on the road stays off the strip.
- **The plant** steps down the draw below the bins (roasters, furnaces, converters), against the knob's west toe. The **Rio Grande's smelter spur** comes off its siding east of the strip and runs north up the east side of the draw to the plant's foot: coke in, matte and blister copper out. The **slag dump** is below the plant, east side. The prevailing westerlies carry the smoke away from town.
- **The look** (author, 2026-12-09): like the **Argo mill** at Idaho Springs. A big multi-storey frame and corrugated-iron plant stepping down the slope, with the ore trestle at the top, tall stacks, and the slag dump below. **Garfield** (ASARCO, Utah, 1906) is the same hillside idea, less dramatic ([utahrails](https://utahrails.net/mining/smelters-garfield.php); Shipler photos from 1905–06 at the Marriott Library). It is the line's landmark building. **Model:** RTM's Copper Concentrate Mill, built for a hillside, "looks near perfect" (author, 2026-12-09), plus our own stacks, ore trestle and slag dump as needed. See [`../buildings.md`](../buildings.md).

### Ewing Locomotive Works, at the east end of the strip

**In line with the docks** (author, 2026-12-09), at the end of the 3 ft main between it and the Rio Grande siding. Standard-gauge engines and cars come in off the siding on their own wheels. They leave on 3 ft trucks along the main, whose east end runs into the erecting shop. Each gauge has its own track into the shop, with a crane between them: **no dual-gauge track** (author, 2026-12-09). The 3 ft track is the equipment delivery point.

### Notes

- **The transfers are small in game.** Each is a loader or unloader with a few car spots on the 3 ft side. The standard-gauge side is scenery for now. So the narrow-gauge tracks are what need to fit, not two full yards.
- **The ground falls about 0.9% west to east along the strip** (about 1,651 m at the throat, 1,643 m at Ewing's). Grade the yard flatter, as at Myton.
- **The main line's end.** `opth5`'s frozen end tangent (PIs 0–1) gives way to this plan's throat: the valley tangent (PI 2 → PI 1) now ends at the throat PI on the strip, at about (-57164, -72521). The optimizer's fixed terminus should come from `plan.json`, as Myton's does.
- **Track centres are 4.5 m** (standard gauge, for now), as at Myton.

## Into the map (2026-12-10)

The main line (the terrain session's `N-ml-*`) now stops at km 0.326 on n3t's valley straight, at `N-ml-a537-000326`. Below that point the main, the throat, the wye and everything on the strip are the terminal's. The plan is drawn on `reloc/n3t.json`; opth5's last tangent is gone. **The smelter is tabled** (author, 2026-12-10): n3t no longer passes the head of the draw, so the spur off opth5's tangent no longer works. The author leans toward moving the smelter beside the main in the west valley. `yard_to_map.py` leaves the smelter tracks out until then.

Changes from the first sketch: real No. 6 ladders for the yard (one lead each end, a switch about every 27 m; the sketch's tracks crossed each other), and docks 60 m apart so each stub's turnout clears the next. That needed about 400 m more strip, so **Ewing's works moved east to s 2220-2330**. The Rio Grande follows the exact tangent through the strip (s 350-2650), since all its turnouts come off it. Outside that it follows OSM.

`tools/yard_to_map.py --site we` lays `plan.json` into `Data/Map.json` as yard track (`N-yd-we-*` / `S-yd-we-*`) and writes one `lore/terrain-survey/rail-yd-we-NN.npy` per track for `tools/roadbed.py` to carve. Without `--write` it only checks. It checks each switch (in the game, any node with three segments: its two diverging segments' rails have to cross within them, or there is no frog), tracks fouling each other without a switch, the steepest grades and the sharpest game curves. Heights follow the game ground (pre-carve copy), smoothed, plus the 0.6 m roadbed lift `mainline_to_map.py` uses. Tracks beside the main take the main's height, so the yard is level crosswise. Yard, passing, engine and spur tracks get full ballast; standard-gauge tracks are marked `standard`.

## Steps

1. [x] **Site** (2026-12-09): [`site.jpg`](site.jpg), [`osm-site.json`](osm-site.json). Re-rendered on the full tile fetch.
2. [x] **Plan as code** (2026-12-09): `plan.py` → `plan.json`, `render.py`. [ ] `linediagram.py` (terminal schematic, as Myton's).
3. [ ] **Connect the main line:** the optimizer's Wellington terminus from `plan.json`; `mainline_to_map.py`, `roadbed.py`.
4. [ ] **Into `Data/Map.json`** (perhaps with Myton): the Home Fleet interchange, the transfer docks as loaders/unloaders, the smelter as the copper-ore sink, the equipment delivery spot at Ewing.
5. [ ] **Docs:** the system line diagram, and rates for the Wellington docks in [`progression.md`](../progression.md) (an open item there).
