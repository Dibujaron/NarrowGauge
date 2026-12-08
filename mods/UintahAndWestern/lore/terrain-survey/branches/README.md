# Basin lines: located (2026-12-08)

The River Branch, the Vernal Subdivision and the Mountain Home Branch, located with the main line's tools instead of the old grid sketch (`branches.py`, `system.kml`): `branchline.py KEY` runs `trace.py` town to town, then `fit.py` (tangents and circular curves, 60 m minimum radius) and `locate.py --fixed` (grade line). `branchreport.py` makes the maps, the KML and the tables below.

**These are paper locations.** The game tiles only cover the main line and the Myton test map, so the lines are on the 30 m Copernicus DEM. Expect them to move by tens of metres once tiles are fetched and the lines are re-traced on game ground, as the main line did. Each line starts where the Myton track plan (`lore/myton/plan.json`) leaves it at the edge of the test map. Kilometres are from the Myton depot.

Files: `branches/KEY.jpg` (map: green up to 2%, orange 2-3%, red over 3%; blue lines are drainage of 10, 100 and 1,000 km2), `branches/branches.kml` (all lines, for Google Earth), `branches/KEY-trace|fit|located.json`.

## How it went

- **Drainage had to be fixed first.** On the 30 m DEM the big rivers' flat, pitted bottoms stopped the flow: the Duchesne at Myton showed about 0 km2, so the line was free to run in its floodplain. `drainage.py` now fills pits first (priority-flood, `--drain-fill` in `trace.py`); the Duchesne at Myton comes out at about 4,000 km2. With that the River Branch keeps to the valley side instead of cutting across it.
- **The Uinta front is a fixed 3.5% leg**, from the foot at Brush Creek (about 1,800 m) to the top of the front (2,624 m), as the Gate Canyon climb was. Left to the free tracer it wandered 64 km for 31 km of straight line. At a fixed grade it contours round the side canyons, with horseshoes and no switchbacks: 23.4 km on the face.
- **Where the curves can't follow the trace**, at tight development loops on the front and the plateau, `fit.py --splice-trace 25` puts the trace itself back (15 places on the Vernal Subdivision). The trace never turns tighter than 60 m per step, but measured over 25 m a few spots on the plateau come out at 31-54 m radius (km ~104-142). Fix these when the line is re-traced on game ground.
- **Fort Duchesne to Vernal is about 46 km**, not the sketch's 37. Left free, the tracer crosses the ridge east of where the lore puts the Asphalt Ridge summit siding. Forced over the sketch's summit (40.416 N, 109.584 W) it comes out the same: 45.9 km against 45.6, summit 1,749 m against 1,741, about 490 m of climbing either way, 2.8% at most. Either will do. The kept line (`vernal`) is the free one.
- **Dyer.** The railhead ends about 30 m below the GNIS point (2,953 m), which fits the lore's "the railhead may sit a bit lower".

## Lines


### River Branch: 81.8 km from Myton, 1562 -> 2061 m, max grade 2.0%, over 3%: 0.0 km, max cut 5 m, max fill 7 m

| km | Elev | Place |
|---|---|---|
| 4.1 | 1,562 m | edge of the Myton test map (plan track ends) |
| 32.6 | 1,681 m | Duchesne (15 m from the GNIS point) |
| 74.3 | 1,990 m | Tabiona (12 m from the GNIS point) |
| 81.8 | 2,061 m | Hanna (27 m from the GNIS point) |

### Vernal Subdivision: 145.2 km from Myton, 1567 -> 2953 m, max grade 4.0%, over 3%: 26.1 km, max cut 24 m, max fill 24 m

| km | Elev | Place |
|---|---|---|
| 3.4 | 1,567 m | edge of the Myton test map (plan track ends) |
| 15.8 | 1,555 m | Roosevelt (7 m from the GNIS point) |
| 29.6 | 1,521 m | Fort Duchesne (8 m from the GNIS point) |
| 75.2 | 1,627 m | Vernal (12 m from the GNIS point) |
| 145.2 | 2,953 m | Dyer (30 m from the GNIS point) |

### Variant: Vernal Subdivision over Asphalt Ridge, to Vernal only: 75.5 km from Myton, 1567 -> 1627 m, max grade 2.8%, over 3%: 0.0 km, max cut 11 m, max fill 11 m

| km | Elev | Place |
|---|---|---|
| 3.4 | 1,567 m | edge of the Myton test map (plan track ends) |
| 15.8 | 1,555 m | Roosevelt (6 m from the GNIS point) |
| 29.6 | 1,521 m | Fort Duchesne (5 m from the GNIS point) |
| 75.5 | 1,627 m | Vernal (19 m from the GNIS point) |

### Mountain Home Branch: 69.7 km from Myton, 1578 -> 2478 m, max grade 2.8%, over 3%: 0.0 km, max cut 8 m, max fill 7 m

| km | Elev | Place |
|---|---|---|
| 4.8 | 1,578 m | edge of the Myton test map (plan track ends) |
| 20.7 | 1,754 m | Upalco (26 m from the GNIS point) |
| 32.0 | 1,946 m | Altamont (17 m from the GNIS point) |
| 45.4 | 2,134 m | Mountain Home (11 m from the GNIS point) |
| 69.7 | 2,478 m | Moon Lake (22 m from the GNIS point) |

