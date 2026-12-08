# Myton: track plan

A first plan for the hub, drawn on the in-game map's own terrain (the `dibujaron/uintah-and-western` test map, origin at Myton, 5.5 km square). Status: **proposal**, not yet laid in `Data/Map.json`.

| File | What it is |
|---|---|
| [`plan-overview.jpg`](plan-overview.jpg) | The whole test map: main line, yard, branches, the Bridge, Lake Fork Jct, on hillshade with 1 m contours |
| [`plan-yard.jpg`](plan-yard.jpg) | Close-up of the yard, engine terminal, shops and town end |
| [`line-diagram-myton.png`](line-diagram-myton.png) | Terminal schematic (straight-line track diagram) |
| `plan.py` → `plan.json` | The layout as code (track polylines in map metres). `render.py` and `linediagram.py` draw the pictures. The whole-system diagram is one level up: [`../line-diagram-system.png`](../line-diagram-system.png). Geometry helpers: `tools/trackgeom.py` |

Regenerate from the mod folder: `python lore/myton/plan.py && python lore/myton/render.py && python lore/myton/linediagram.py`.

## Why it's laid out this way

- **The approach is surveyed, not sketched.** The last 18 km into town come from `terrain-survey/locate.py` (see below). The line comes off the last bench southwest of town in one descent, then runs a **1.9 km tangent** at bearing about 21° straight into town. That tangent is the obvious place for the yard: flat plain, falling only about 5 m over its length (about 0.5%, a little steep for a yard; ease it in the grading).
- **Yard, engine terminal and shops all west of the main.** Six classification tracks plus a passing / arrival-departure track, about 600 m clear, with ladders at both ends. It is switched from the town end (yard lead). The roundhouse, turntable, coal, water and sand, the **back shops (heavy repairs and overhauls)** and the **car shop (car repairs)** sit just west of the yard, alongside its north half. The engine lead leaves the outside yard track near the north ladder, so engines off arriving trains reach the turntable through the yard and never cross the main. The shops don't depend on the turntable: a **shop lead** from the south end of the yard joins the far end of the shop track. The back shops have **two tracks** through the building; the car shop has **two stub tracks** entered from the shop lead end, so cars come and go without touching the engine terminal. The roundhouse has **5 stalls** (author, 2026-12-06), like Bryson in the base game; the back shops do the heavy work.
- **Town end.** The town lies **west of the main** around the depot, at the north end of the yard. The depot has its own **station track**, about 180 m, so a passenger train can stand clear of the main. The **yard lead** runs north from the yard's north ladder to the edge of town, so the switcher can pull cuts without fouling the main. Off it, an **industry spur curves west along the south edge of town** to the flour mill and elevator and, at the far end, the stockyard (edge of town, downwind). East of the main, facing the town, a **double-ended house track** serves the freight house, the team track and the lumber and coal dealer. The town itself (buildings, streets) still needs modelling; Nexus building packs are the likely source.
- **The Bridge.** The main crosses the Duchesne about 650 m north of the depot, where the river runs straight. The line was "the Bridge" before it was Myton.
- **North of the Bridge** there is one line, the **Vernal Subdivision**, heading north-northeast to Roosevelt and then east to Fort Duchesne and Vernal (author, 2026-12-07). A few hundred metres out, at **Lake Fork Jct**, the **Mountain Home Branch** leaves to the west-northwest, as a plain junction: its trains run into Myton. The Roosevelt–Whiterocks branch and the old North Junction are gone.
- **River Branch** (to Theodore, the real Duchesne, and on to Hanna) leaves the south throat and runs west-northwest up the river plain. It clears the toe of the bench southwest of town. The junction (**River Jct**) gets a **wye** (still to fit): branch trains can run into the yard or head straight for Wellington, and branch engines turn there.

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

## Open questions

- ~~3% or 4% approach~~: **the 3% line** (author, 2026-12-06). It costs barely more than the 4% one, so the builders would have taken it (see the grade policy in [`../nine-mile-route.md`](../nine-mile-route.md)).
- Run `locate.py` over the whole main line and the branches. It is local (pattern search), so in the canyons it needs a sensible starting line, such as the historic road.
- ~~Timber branch: left off this plan~~: the **Mountain Home Branch** leaves the Vernal Subdivision at **Lake Fork Jct**, a few hundred metres past North Junction, not as a three-way split (author, 2026-12-07). See [`../branches.md`](../branches.md#the-timber-branch).
- Track centres are 4.5 m (standard gauge, for now); tighten for 3 ft when the base mod exists.
