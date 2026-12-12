# Myton: track plan

A first plan for the hub, drawn on the in-game map's own terrain (the `dibujaron/uintah-and-western` test map, origin at Myton, 5.5 km square). Status: **ready to lay** (2026-12-10): `tools/yard_to_map.py --site my`; see [Into the map](#into-the-map-2026-12-10).

| File | What it is |
|---|---|
| [`plan-overview.jpg`](plan-overview.jpg) | The whole test map: main line, yard, branches, the Bridge, Lake Fork Jct, on hillshade with 1 m contours |
| [`plan-yard.jpg`](plan-yard.jpg) | Close-up of the yard, engine terminal, shops and town end |
| [`line-diagram-myton.png`](line-diagram-myton.png) | Terminal schematic (straight-line track diagram) |
| `plan.py` → `plan.json` | The layout as code (track polylines in map metres). `render.py` and `linediagram.py` draw the pictures. The whole-system diagram is one level up: [`../line-diagram-system.png`](../line-diagram-system.png). Geometry helpers: `tools/trackgeom.py` |

Regenerate from the mod folder: `python lore/myton/plan.py && python lore/myton/render.py && python lore/myton/linediagram.py`.

## Why it's laid out this way

- **The approach is surveyed, not sketched.** The last 18 km into town come from `terrain-survey/locate.py` (see below). The line comes off the last bench southwest of town in one descent, then runs a **1.9 km tangent** at bearing about 21° straight into town. That tangent is the obvious place for the yard: flat plain, falling only about 5 m over its length (about 0.5%, a little steep for a yard; ease it in the grading).
- **Yard, engine terminal and shops all west of the main.** Six classification tracks and a passing / arrival-departure track, about 600 m clear, with ladders at both ends. The yard is switched from the town end (yard lead). The **A-D track is double-ended**, from just south of River Jct to the north ladder, with **a pair of crossovers to the main mid-way** (author, 2026-12-09), so it can also work as two shorter tracks and engines can get around a train.
- **Engine terminal and shops: one compact group by the wye** (2026-12-09). They used to be strung along one long track; the author found that odd and too far from the wye. The model now is small narrow-gauge terminals like the [EBT at Rockhill Furnace](https://oldeastie.com/Tour/rhyard.html) (roundhouse, turntable and shops side by side off one ladder at the yard throat) and the D&RGW at Chama (engine terminal in the yard throat). The group sits in the flat ground west of the yard's south ladder, about 95 m west of the main. One **engine lead** leaves the A-D track just north of River Jct, so engines go between the terminal, the yard and the wye without touching the main. Off it: an **inbound service track** (ash pit, coal, water, sand) and a **ready track**, both into a **24 m turntable with a 3-stall roundhouse** (author: the wye is the main turning facility, the turntable is an option, and a turntable means a roundhouse). West of them, a short **shop ladder** to a **one-track back shop**, a **car shop** (two tracks) and two **maintenance-of-way tracks** of about 5 cars each (author, 2026-12-09).
- **Town end.** The town lies **west of the main** around the depot, at the north end of the yard. The depot has its own **station track**, about 180 m, so a passenger train can stand clear of the main. The **yard lead** runs north from the yard's north ladder to the edge of town, so the switcher can pull cuts without fouling the main. Off it, an **industry spur curves west along the south edge of town** to the flour mill and elevator and, at the far end, the stockyard (edge of town, downwind). East of the main, facing the town, a **double-ended house track** serves the freight house, the team track and the lumber and coal dealer. The town itself (buildings, streets) still needs modelling; Nexus building packs are the likely source.
- **The Bridge.** The main crosses the Duchesne about 650 m north of the depot, where the river runs straight. The line was "the Bridge" before it was Myton.
- **North of the Bridge** there is one line, the **Vernal Subdivision**, heading north-northeast to Roosevelt and then east to Fort Duchesne and Vernal (author, 2026-12-07). A few hundred metres out, at **Lake Fork Jct**, the **Mountain Home Branch** leaves to the west-northwest, as a plain junction: its trains run into Myton. The Roosevelt–Whiterocks branch and the old North Junction are gone.
- **River Branch** (to Theodore, the real Duchesne, and on to Hanna) leaves the south throat and runs west-northwest up the river plain. It clears the toe of the bench southwest of town.
- **River Jct wye** (fitted 2026-12-09). The branch leaves the **A-D track** heading south, so trains between the wye and the yard stay off the main. The wye's second leg, the **Wellington leg**, joins the main about 1.9 km south of the depot, on the 3% climb out of town; it is the through connection for branch trains bound for Wellington. Beside the branch just past the wye is a **320 m tail track** (author: turn entire passenger trains, not just engines). Turning a train: off the A-D track onto the branch leg, into the tail, back down the Wellington leg onto the main, then north on the main into the A-D track. That uses about 400 m of main for a few minutes, and the author accepts that. (An earlier draft ran the A-D track 330 m on up the climb so turns never touched the main; dropped, 2026-12-09.) The branch curve was tightened from R 220 to R 180 m to fit the wye.

## The new survey: `terrain-survey/locate.py`

The old routes (`align.py`) came from a grid search that only allowed track where the smoothed ground itself was under the ruling grade. Real railroads cut and fill, so those routes zig-zagged at every bench; the 3% line's detour southeast and back north through a butte was one example. `locate.py` locates a line the way a locating engineer does:

- a smooth alignment (B-spline through movable control points);
- the best grade line for that alignment, solved exactly, with **curve compensation** (0.035% per degree of curve);
- a price on cut and fill (5 m roadbed, 1.5:1 slopes, trestle or tunnel beyond 15 m), on length and on curvature, with a hard minimum radius of 100 m.

Results for the last 18 km into Myton ([`../terrain-survey/approach-located.jpg`](../terrain-survey/approach-located.jpg)):

| | Length | Max grade | Curvature | Max cut / fill | Earthwork |
|---|---|---|---|---|---|
| 3% line | 18.1 km | 2.99% | 403° | 6 m / 8 m | ~125k m³ |
| 4% line | 17.5 km | 3.99% | 228° | 5 m / 4 m | ~55k m³ |

Across the basin the two lines are nearly the same: this part of the route only falls about 1.2% on average, so the ruling grade matters only on the short bench descents. Both have a 20–25 m adverse hump around km 11–12.5 that a wider search might avoid.

## Into the map (2026-12-10)

The main line (the terrain session's `N-ml-*`) now stops at the yard limit, km 133.55, at `N-ml-1b3e-133550`, on n3t's straight into Myton. From there on, the main through the yard, the bridge, and the Vernal and Mountain Home leads are the yard's. The three leads end on the branches' first nodes (`N-rv-`, `N-vs-`, `N-mh-6b59-000000`), exactly at their pinned starts (`PIN_*` in `plan.py`). The plan is drawn on the located line `reloc/n3t.json`.

Changes from the first sketch: the yard comes off the A-D track on real No. 6 ladders (one lead each end, a switch about every 27 m; the sketch's tracks crossed each other). The car shop and MoW tracks come off a small ladder. The service track runs straight at the turntable, which in the game has to be met radially. The ready track is a double-ended track beside it. The **turntable** is the game's own: 24 m, 36 stops 10 deg apart. The approach is stop 18, the stalls are stops 33, 35 and 1, and it rests lined for the approach.

`tools/yard_to_map.py --site my` lays `plan.json` into `Data/Map.json` as yard track (`N-yd-my-*` / `S-yd-my-*`) and writes one `lore/terrain-survey/rail-yd-my-NN.npy` per track for `tools/roadbed.py` to carve. Without `--write` it only checks. It checks each switch (in the game, any node with three segments: its two diverging segments' rails have to cross within them, or there is no frog), tracks fouling each other without a switch, the steepest grades and the sharpest game curves. Heights follow the game ground (pre-carve copy), smoothed, plus the 0.6 m roadbed lift `mainline_to_map.py` uses. Tracks beside the main take the main's height, so the yard is level crosswise. Yard, passing, engine and spur tracks get full ballast; standard-gauge tracks are marked `standard`.

## The town (2026-12-11, first pass, not yet in the map)

`python lore/myton/town/town.py [--write]` (from the mod folder) lays out the civilian town the way [Wellington's](../wellington/README.md#the-town-2026-12-11) is done (`tools/scenery.py`), as objects `my-town-*` in the editor folder Myton. [`town/site.jpg`](town/site.jpg) is the site (live terrain, the real town's streets from OSM, our track; `town/site.py`), [`town/town.jpg`](town/town.jpg), [`town/town-centre.jpg`](town/town-centre.jpg) and [`town/town-south.jpg`](town/town-south.jpg) the plan.

- **The story on the ground.** The railroad came first (1889) onto reservation land, so the first settlement grew on its station grounds: **Front Street**, a 14 m diagonal street parallel to the tracks, facing the depot across a strip of lawn and poplars, with the hotel, saloons, chop house, rooms, the **Railroad YMCA**, the express office and the railroad boarding house. **Shop Row** carries on south from it toward the shops: the trainmen's bunkhouse and eight company cottages facing the yard. In **1905** the Land Office platted the townsite on the **cardinal grid** of the real town (OSM): Main Street, Center Street, 100-300 West, 200-400 East, 100 South to 300 North, blocks of about 130-145 m. Front Street runs into Main at a flatiron corner (Hotel Myton).
- **The tracks cut the grid on the line of 100 East**, so the town is mostly west of them. Main Street and 100 North cross at grade; 100 South stops at Front Street (a train at the station would block it), and East 100 South serves the team track from the east. **Across the tracks:** the lumber and coal yard, the livery, horseshoeing, hay and grain, an implement dealer, a freighters' saloon, and houses along 100 North.
- **Business:** Main Street from 100 West to Front Street (a short brick block between Center and Front: bank, abstract and land office, Odd Fellows hall, mercantile, post office; frame false fronts west of Center), and Center Street north of Main (opera house, Commercial Hotel, Masonic hall, lawyer, dentist). **Civic:** ward meetinghouse on 100 North at Center, a community church, the school on 200 North.
- **The south side** (second pass, author 2026-12-11: the mill and stockyard were cut off from town, and Shop Row was isolated). **Mill Street** runs behind the flour mill and the stockyard, 55 m south of the industry spur, from Shop Row's south end to 300 West; 100 West and 300 West come down to it from the grid (100 West crosses the spur at grade). Its corner at 100 West is the drovers' and farmers' corner: Drovers' Hotel, stockmen's saloon, grain buyer, mercantile, smithy, cafe, rooming house; the mill office and wagon scale, a stock buyer and a feed barn face the spur side. 100 South's south side has the farmers' trade (wagon yard, creamery, feed, harness, implements) and houses. **Shop Row's north end is commercial** (company commissary, lunch room, brotherhood hall, saloon, barber and baths), so Front Street's business runs on into it. The flour mill moved 50 m west along the spur (`plan.py`) to clear 100 West.
- **Freight Street** (author: East 100 South must reach the freight house and team track): 40 m east of the main, from Main Street south past the team track and the freight house, with East 100 South joining it; transfer and storage, a wool warehouse and a forwarding agent on its east side. In `plan.py` the freight house moved onto the house track (it was south of the track's turnout), the team track just north of it, and the lumber and coal yard north of Main Street (its box straddled the street).
- **Houses** on big lots with barns and sheds, 100 South to 300 North and down to Mill Street, thinning out west along Main. 364 props in all, poplars along the streets.
- **The headquarters depot is reserved, not placed** (bespoke, [buildings.md](../buildings.md)): 32 × 11 m on the station track's straight between 100 South and Main, its axis 9.5 m west of the station track.
- **Open:** the depot model; the freight house, team track, lumber and coal yard, mill and pens as props; a wagon road to the river bridge; see it in game.

## Open questions

- ~~3% or 4% approach~~: **the 3% line** (author, 2026-12-06). It costs barely more than the 4% one, so the builders would have taken it (see the grade policy in [`../nine-mile-route.md`](../nine-mile-route.md)).
- Run `locate.py` over the whole main line and the branches. It is local (pattern search), so in the canyons it needs a sensible starting line, such as the historic road.
- ~~Timber branch: left off this plan~~: the **Mountain Home Branch** leaves the Vernal Subdivision at **Lake Fork Jct**, a few hundred metres past North Junction, not as a three-way split (author, 2026-12-07). See [`../branches.md`](../branches.md#the-timber-branch).
- Track centres are 4.5 m (standard gauge, for now); tighten for 3 ft when the base mod exists.
