# One cost model for the whole line (plan, 2026-12-08)

The author, after two flights of field notes: "given all the feedback so far, a larger more
holistic approach might be useful. I'm a bit surprised we don't have one algorithm to rule them
all which plots the whole route." Agreed; this is the plan for the next session. Flying the line
is costly for the author (no teleport yet), so the goal is to get far more right per flight.

## Why the patching keeps going

Five stages each judge the line by a different measure, and none sees the whole cost:

| Stage | Optimizes | Doesn't know |
|---|---|---|
| `trace.py` (beam search) | earthwork on smoothed ground, grade, length | trestles and tunnels cost money; tangent/curve geometry |
| `fit.py` (tangents + curves) | staying near the trace's line and rail (lateral 40 m, vertical 3-6 m) | what a curve actually costs; can't move a curve onto the hillside to save a fill |
| hand patches (`reloc/myton_hand.py`, `nudge.py`, leg re-traces) | my judgment on the spot | everything else |
| `locate.py --fixed` (grade line) | grade + earthwork with the line fixed | can't move the line sideways |
| `mainline_to_map.py` (structures) | trestle/tunnel by thresholds, after the fact | nothing upstream knew these choices were coming |

That's the author's "two algos fighting?". Most field notes are cost judgments no single stage
can act on: "bridges are expensive", "fill down the canyon wall instead for a bit farther, then
short bridge over floodplain", "probably would be broader; that'd shorten the cut", "hug the
wall", "just far enough upstream so the ground is the same level", "lines weren't built on
trestle the whole way".

## Design

**1. One price list (`cost.py`)**, evaluated on real cross-sections of game ground (pre-carve
copy, `gameground.Ground`, 2-5 m), per station every ~10-25 m:
- cut: prism with a 5 m floor; top `--earth` 2 m of each face at 1:1, rock below at 2:1 (as
  `roadbed.py`); volume x price, rock dearer than earth;
- fill: 5 m top, 1.25:1 sides; toe found on the cross-section; volume x price;
- trestle: per m by height (timber, rises steeply with height; cap ~45 m: AutoTrestle bents
  only reach ground within 50 m);
- tunnel: per m, large; minimum bore ~45 m (shorter read as broken);
- per station take the cheapest of cut/fill, trestle, tunnel: structures are chosen inside the
  cost, not by thresholds afterwards (`mainline_to_map.py` should then just read the choice);
- curvature (per degree), length (per m), grade (operating cost rising above 2%, hard 4%),
  adverse grade (climbing back after a fall);
- channels and floodplain: pit-filled drainage (`drainage.py`, `fill=True, down=2`), cost by
  log area for running along a channel, plus a crossing cost (bridge length) so crossings are
  few and square;
- starting prices: earth cut 1 / m3, rock 3, fill 0.7, trestle ~(40 + 6 h) per m, tunnel ~300
  per m, length ~15 per m, curvature ~2 per degree. Tune these from the author's notes: each note
  becomes a price change, not a new rule.

**2. Hard limits:** grade <= 4% (3.5% fixed climbs as now), radius 60-300 m, a district
standard radius (curves within x1.4 of the median of their neighbours within 2.5 km unless the
ground forces it), minimum curve length ~80 m of arc, minimum tangent between reverse curves
(~30-50 m), no loops (no self-approach within 50 m beyond 600 m back), no switchbacks.

**Reverse curves:** still the most common complaint after this evening's refit (author, 2026-12-08, `N-ml-cc01-016750`: "reverse curves are still there ... bends backwards"). There, km 16.7-17.0: left 21 deg at R 219, 140 m of tangent, right 30 deg at R 152. Small-deflection S-bends with a short tangent between read as a wiggle. Price a reverse pair by its tangent and deflections (or require a long tangent between reverse curves, ~200 m+, unless both deflections are large), so the optimizer straightens through them or shifts them into one bend.

**Cut faces and depth:** after the rebuild the first cut (km 1.6-1.7, 8.7 m deep, 100 m long, through a knob on open ground) is "still wide and still as steep, though it's at least rockier" (author, 2026-12-08). The new template barely changes a cut that deep: top width ~15.7 m vs ~14.7 m before, faces still 2:1 rock. Narrow *and* gentle can't both come from the template; they come from shallower cuts. So: (1) flatter faces to suit the ground (the basin is soft Mancos shale and sandstone: about 1:1 in rock, 1.5:1 (run:rise) in earth, steep only in hard ledges) and (2) price cut volume with those wider prisms, so the optimizer goes round a knob or lifts the grade line instead of a deep short cut. Use the same template in `roadbed.py` and in the cost model.

**Cut floor width:** the author meant the flat floor beside the track, not the top opening (2026-12-08: "as far as width, I'm talking about horizontally, across the track. like, they wouldn't dig that much space on either side of track"). Now 5 m (`roadbed.py --cut-half 2.5`), i.e. ~1.5 m of flat either side of the ~2.1 m ties. Next version: ~3.5 m floor (`--cut-half 1.75`, ~0.7 m beyond the tie ends) and a ~4 m fill top (`--fill-half 2.0`); same template in the cost model.

**Radius from cost, not a standard alone:** `N-ml-4fd6-103500` (2026-12-08): "a very wide curve that probably wouldn't be that wide." It is km 103.2-103.7: 97 deg at R 253, 440 m of arc, followed by a same-hand R 113 after 60 m of tangent (broken back). The district standard (median ~230 m on km 90-104) pulled it wide. A narrow gauge uses the tightest curve that's comfortable; a big deflection on a big radius is long and costly. So radius should come from the cost (length, earthwork, curvature) inside [60, 300]; the standard is only a mild consistency term, weaker for big deflections. Author, more: "That curve specifically was on a high fill, but fairly close to a hill that it could've just hugged instead, with several smaller curves." So the optimizer must be free to *add* PIs (split one big curve into several smaller ones that contour round the hill) when that trades fill for curvature, not only move or drop them. Test case. This rebuild is the last flown before the optimizer (author: "I'm gonna stop flying this version now").

**3. Grade line by DP:** for a window of stations, rail heights on a 0.5 m lattice, grade and
grade-change limits, cost = the per-station table above (precomputed per station over the
lattice, vectorised over offsets x heights). Ends pinned to the neighbouring rail and grade. Fast
enough to call thousands of times.

**4. Optimizer (`optimize.py`):** works directly on PIs (x, z, radius). Start from the current
line (`reloc/all-f21.json` PIs). Moves: slide a PI sideways or along (10/25/50/100 m), change a
radius (x0.8, x1.25, to the district standard), drop a PI, split a tangent with a new PI, merge
two same-hand PIs. Each move re-evaluated over a window (PI k-2 .. k+2) with the DP grade line;
keep improvements; sweep the line repeatedly, coarse to fine; simulated-annealing temperature if
it sticks. Output the same `pi`/`x`/`z`/`rail` JSON the pipeline already reads.

**5. Keep `trace.py` for the corridor** (which side of a valley, which canyon), priced with the
same cost model so it stops choosing routes that only look cheap because trestles are free.

**Test stretches first:** Gate Canyon km 61-67 (trestles, tunnels, fins, "hug the wall") and
km 41-49 (floodplain trestles, "slightly above the river", "huge curves"). Then the whole line,
then the branches (`branchline.py` re-run on the newly fetched game tiles with the same model).

## Open field notes this should settle (README, flown 2026-12-08)

Old node ids (from the map before this evening's rebuild; `README.md` field notes have the
quotes and the new km): Gate Canyon fill sticking out (old km 70.35), deep fill with a tight
curve (old 75.35), free-standing fill (old 104.2), floodplain trestles (old 41-49), S-curve
trestle that could be a longer tunnel (old 65.5), cut-off fill toe on the valley floor
(old 63.7), "lazy" trestle that could be fill down the canyon wall (old 62.0).

Keep: the S-curve set piece at old km 86.85 ("a nice set-piece, hope it stays"); the Myton final
tangent (the yard plan is drawn on it: heading 69.4 deg, ending at (11.0, 4.4)); Dutch; the
termini.

## Current state (to start from)

- Line: `reloc/all-t6` (trace) -> `fit.py` -> `reloc/all-f20` -> `reloc/myton_hand.py 60 150 150
  reloc/all-f20.json reloc/all-f21.json kink` -> `locate.py --fixed` -> `reloc/all-g21` -> split
  `mainline/A..H` -> `mainline.py` -> `tools/mainline_to_map.py` -> `tools/roadbed.py`. Full
  commands in the README "Where we stopped" paragraph. 118.0 km, ~3.7 M m3, 61 trestles / 2.9 km,
  4 tunnels. Commit f524ec1.
- Terrain: 3,713 tiles fetched (corridor + branches); pristine copy
  `C:/Users/dibuj/dev/uw-terrain-pristine`, pre-carve copy `C:/Users/dibuj/dev/uw-terrain-precarve`
  (roadbed.py carves from it). `tile_085_056` has no land cover: fetch again.
- Not yet seen in game: this evening's rebuild (curve standardisation, fewer trestles, earth-over-
  rock cut faces with rock left unpainted: does the game draw them as rock?).

## Side quest: teleport

The author has no way to jump to a spot ("Flying the route is costly; I don't know how to
teleport"). A small addition to the U&W code mod: a box where a node id (or km) is pasted and the
camera jumps there. Check first whether the game already has a camera-jump or console command.

Found (author, 2026-12-08): the game can teleport to **named places**. So the cheapest fix is to add named places along the line soon: stations and sidings first (the lore session owns station definitions: coordinate with it), plus survey markers every few km (or at each field-note spot) so a flight can start anywhere. Find out what defines a teleport target in the map data (Map.json areas/spans or similar) before building a custom jump box.
