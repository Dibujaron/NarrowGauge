# One cost model for the whole line (built 2026-12-08: `cost.py`, `optimize.py`)

The author, after two flights of field notes: "given all the feedback so far, a larger more
holistic approach might be useful. I'm a bit surprised we don't have one algorithm to rule them
all which plots the whole route." Agreed; this is the plan for the next session. Flying the line
is costly for the author (no teleport yet), so the goal is to get far more right per flight.

## The engineer's view

The author (2026-12-08): "the current notes and prior version had a lot of overcorrection and
special cases, I think, because of notes i left. You want to get in the headspace of a surveying
engineer and develop a cohesive vision of what *you* think a good route is." And: "generally
surveyors tried to balance cuts and fills, to minimize dirt movement. bridges are expensive,
tunnels very expensive."

So one brief, the one Wellington's *Economic Theory of the Location of Railways* (1877) gave
locating engineers of the period: **the best line is the one whose cost to build, plus the
capitalised cost of running trains over it, is least, within what the engines allow.** For the
U&W that means a cheap 3 ft road on borrowed money, in dry soft country (Mancos shale, sandstone),
worked by small engines over two summits. The notes are the mentor's corrections of a young
engineer's prices, not rules for particular spots. Each note sets a price or a limit, and every
spot on the line is judged by the same prices.

What the engineer pays for (`cost.py`, `PRICE`):
- **Earthwork on true cross-sections** of the game's ground (2.5 m), out to where the face
  daylights or the toe lands: earth dug at 1 per m3, rock (below the top 2 m) at 2.5, fill placed
  at 0.4. **Mass haul:** material moves only short distances, so each 1 km block carries a shadow
  price for material. A block short of fill makes its fill dearer and its cuts cheaper, up to the
  price of a borrow pit, and a block with spoil makes cuts dearer, down to the cost of wasting it.
  The price moves each round until cut and fill balance as far as balancing pays: "balance cuts
  and fills". The optimizer does this through the price, with no rule for it.
- **Timber trestles** at 300 + 30 h per m plus 5,000 per bridge. They were cheap to put up and dear
  to keep: renewed every 10-15 years, and a fire risk, so the price carries the renewals. On open
  ground a fill pays up to ~20 m. On steep sidehill the fill's toe runs far down the slope and
  the trestle wins much sooner. "Bridges are expensive" and "fill down the canyon wall, then a
  short bridge" both come out of this.
- **Tunnels** at 1,500 per m plus 40,000 for the portals, only under 12 m of cover: "very
  expensive", so only where the alternative is a very deep cut over a long distance. A short bore
  through a thin fin never pays its portals.
- **Track and running**, per m (25).
- **Curvature**, per degree turned (4: resistance and wear), and **per curve** (1,200: every curve
  is staked, superelevated, maintained and slows trains). A curve has to earn its keep, so small
  wiggles, kinks and S-bends don't pay. A long curve round a hill that saves earthwork does.
- **Rise and fall**, per m of rail climbed either way (150). Dropping into a hollow and climbing out
  costs twice, so adverse grade is priced, not forbidden.
- **Ruling grade 3%, with helper districts the DP places itself** (2026-12-09, replacing a flat
  2,000 per m above 3%). The steepest pitch sets the tonnage of every train, so outside a helper
  district grade over the ruling grade is all but forbidden (`ruling_c`, 20,000 per m,
  compensated for curvature). A helper district is one contiguous climb in one direction, where
  the grade may go to the 4% limit. The DP carries a helper mode per station (none, climbing
  up-chainage, climbing down) and prices it by Wellington from the line's traffic
  (`cost.WORK`, `cost.helper_prices()`): to enter a district, a helper station and an engine
  standing by plus every climbing train stopping twice to cut the helper in and out (~17 km of
  train time each); per m, only the helper's engine-km. On the main line that is ~410,000 to
  enter a district climbing eastbound (coal, merchandise, empties, ~600 t a day) and ~640,000
  westbound (loaded ore, ~1,300 t a day). About as costly to work as the line again for a ~15 km
  district: author, 2026-12-09, "a helper district is like, twice as costly as the same line
  without", and the overhead is per district, not per m, so it doesn't change a district's
  length once one pays. Nothing names a place: a branch gives its own traffic (`--tons up,down`).
  Grade over 2% pays a little everywhere (40 per m).
  **The 10% rule** (author, 2026-12-09): take helper districts only if they save more than 10% of
  the line's cost; otherwise the line holds 3% throughout, with no helpers.
  **Result (main line, 2026-12-09):** plain 3% 14.9 M (global-route seed; F-r4 seed 15.6 M); 3% with
  helper districts 10.1 M (`reloc/opth3`, after the window-mode fix below): ~30% less, so helpers. The DP put two, both eastbound: Soldier
  Creek and Gate Canyon, foot to summit; none on the ore's side. 4% everywhere was 8.8 M to build
  but needs ~2.1 trains a day more (~2.1 M capitalised): ~10.9 M, close to the helper line but
  4% on every climb both ways, ore included. History: the D&RG's mountain lines (Cumbres, Marshall,
  La Veta) were 4% worked with helpers.
- **Washes.** The game has no culverts, so a bank can't cross a watercourse. Wherever the line
  crosses drainage over 0.05 km2, the stations over the channel (12.5 m + 3 m x sqrt(km2) either
  side) may not be on fill over 1 m. The DP puts a pile trestle there, crosses at grade, or the
  search moves the line to a better crossing. Drainage is worked out on the game's own ground at
  10 m (priority-flood, D8: `cost.Washes`), since the 30 m DEM can't tell a wash from the river
  beside it. The author, 2026-12-08: "there should be trestles elsewhere besides Gate Canyon, at
  least because of wash crossings."
- **Floodplains**, per m of line on ground within 3 m of the level of the nearest creek draining
  over 2 km2 (height above nearest drainage, HAND, on the same 10 m grid). 80 per m beside a 2 km2
  creek, rising with log area to ~280 per m beside Nine Mile Creek (600 km2), easing off with height
  above the creek. Washouts, scour, a long bank to keep up. The bench above is free, so the line
  keeps to firm ground at the foot of the slope, and crosses a valley only where the other side
  pays for the floodplain and the bridge. Author, 2026-12-08: "crossing floodplains is bad ...
  Generally one avoids crossing rivers if the side you're on is perfectly good." The current line
  (f21/g21) has 19.5 km on floodplain, most of it in Nine Mile Canyon and around km 100-110.

The book (`LIMIT`, hard): no grade over 4%, compensated 0.035% per degree of curve; radius 60-300
m; 30 m of tangent between reverse curves (superelevation runoff); no loops (nothing within 40 m
of the line more than 800 m away along it); trestles at most 45 m (AutoTrestle). Stay on the
game's tiles.

Cross-section (`TEMPLATE`, also `tools/roadbed.py`'s carve): cut floor 3.5 m, faces 1:1 in rock
and 1.5:1 in the 2 m of earth above; fill top 4 m, sides 1.5:1.

**Dropped:** the district standard radius, the merge-under-250 m and wiggle/drop rules of
`fit.py`, the trestle/sidehill/trestle-end/tunnel thresholds of `mainline_to_map.py` (it now
builds the structures the optimizer chose), and the deep-cut multipliers. Each of these was a
note turned into a rule. The ones that were right come back out of the prices.

## Directional ruling grades (2026-12-21)

The author: "should be able to treat one direction differently". On the Vernal Sub above Vernal the
empties climb at up to 4%, but the loads coming down must never face 4% (pass 3 put a 4.05% loaded
climb at Grasshopper Flat). The cost now takes a ruling grade per direction.
"Up" is increasing chainage (km). A rise up-chainage is climbed by the trains going up, a rise
down-chainage by the trains coming down. A level curve counts against the lower of the two.

- `cost.PRICE` `ruling_up` and `ruling_down` (env `UW_RULING_UP`, `UW_RULING_DOWN`), both
  curve-compensated like the ruling grade. Unset, each is `ruling`, so the old rule holds both ways
  (`cost.rulings()`). The DP, `total_cost`, the helper prices and the curve-slowing price (train
  tonnage per direction) all read them.
- `rise_by_tons` (env `UW_RISE_DIR=1`): each m of rise is priced by the tons a day climbing it,
  `rise * 2 * tons_dir / (tons_up + tons_down)`, the same total as the even price. Off by default.
- Flags: `optimize.py --ruling-up R --ruling-down R --rise-by-tons` (with `--tons up,down`).
  `route.py` and `branchseed.py` take the same flags; in route.py up is from the start toward
  the end. `broaden.py` and `tweak.py` read them from the line's `params`.
- Without the flags every result is the old one. Checked on the old Grasshopper window (km
  54.6-64.0 of the pre-relocation vernal-hi, 377 stations): at a symmetric 4% the new DP gives the
  same cost and the same rail to the bit as before. With `--ruling-up 0.04 --ruling-down 0.015`
  the loads climb at most 1.45% (compensated) and the empties 4.00%, where the symmetric line had
  4.00% both ways; on that alignment it costs 1.69 M against 0.43 M (26 more trestle stations),
  so a 1.5% limit was met on that stretch by a hand relocation (2026-12-20).
- Vernal-hi runs with `--ruling-up 0.04 --ruling-down 0.03 --rise-by-tons --tons 600,1300`
  (`branches/run-branches.sh`, and `params` in `branches/vernal-hi.json`). The loads' limit is
  the main line's 3%: the ore crosses the main's 3% grades on the way to Wellington anyway, so a
  lower limit above Vernal buys no tonnage (author, 2026-12-21). It was 1.5% for a day. At 3%
  the original alignment regraded was the cheapest Grasshopper window (841 k against 894 k for a
  window run and 1.37 M for the hand relocation), so it went back in on 2026-12-21 (loads 2.90%).

## How it searches (`optimize.py`)

Same shape as the alignment literature (Jong & Schonfeld's 3D alignment GA; Kim, Jha & Schonfeld
on bridges and tunnels; Goh & Chew, Easa on DP/LP vertical alignment with mass haul): the
horizontal line is a list of PIs with radii, searched heuristically. For each trial the vertical
is solved exactly, by DP over rail heights (0.1 m) and structure state (ground / trestle / tunnel)
at stations every 25 m.

- Moves per PI: slide 8 ways (100, 50, 25, 12 m), open or close the curve, drop it, split it into
  two (so a big curve can become several that contour round a hill), bend a tangent with a new
  PI, merge two same-hand curves.
- Each move is priced on the stretch it changes plus 400 m either side, rail pinned at both ends.
  All moves of a round are priced in parallel. The best per PI is taken, best first, if its
  stretch doesn't overlap one already taken.
- Every round re-solves the grade line for the whole line in one DP and moves the mass-haul prices.
- The DP and the cross-sections are compiled with numba. A round of ~3,000 trial moves over 118 km
  takes ~8 s on 22 cores. Ground: the pre-carve tiles stacked at 2.5 m in
  `C:/Users/dibuj/dev/uw-ground-2m5` (built on first use from `uw-terrain-precarve`).

Fixed: the termini and their tangents (Wellington yard; the Myton yard plan's tangent) and the
S-curve set piece at km 85.3-86.3 (`--keep`).

Pipeline: `optimize.py --init reloc/all-f21.json --out reloc/opt1` -> `tosections.py
reloc/opt1.json` -> `mainline.py` -> `tools/mainline_to_map.py` (structures from `state`) ->
`tools/roadbed.py`. `optreport.py LINE.json KM0 KM1` lists curves and works over a stretch.

## Sidehill and cliff work (2026-12-09, evening)

The author: "our algorithm possibly prioritizes low-lying track too much; fills way up on hillsides
require a lot of dirt ... the way we're calculating cut-and-fill makes sense for lowlands but breaks
down when it's more 'blast track out of a rock cliff' than 'dig dirt cut'." And: a dramatic set
piece at Gate Canyon, ideally one the "realistic" route "just happens" to have.

The section was the lowlands' everywhere: rock faces at 1:1 and every fill sloped 1.5:1 to its toe.
On a uniform slope the cheapest bench cost (per m, units of 1 m3 of earth dug) 4 at 25 deg, 30 at 35,
56 at 40, and **could not be built at 45 deg or steeper**: the 1:1 face never met the ground and the
fill's toe never landed. So the line kept off every cliff, and only a trestle or a tunnel could get
onto one. Around Gate Canyon 35% of the ground is over 35 deg and 8% over 45.

Period practice, as prices (`cost.TEMPLATE`, `PRICE`):
- **Rock faces 1/4:1** (Vose, *Handbook of Railroad Construction*, 1857, para. 105-106: rock sections
  with "slopes one quarter to one"; para. 125: "sometimes cut quite perpendicularly"; earth over the
  rock at its own slope). The earth at 1.5:1 above is kept.
- **Soil thins on steep ground:** 2 m of earth up to 20 deg across the line, 0.3 m by 45 deg, rock below.
  Steep cuts are mostly rock (dearer per m3, far less of it).
- **Dry rubble walls** hold the low side where a fill's toe would run far down the slope or never land
  (the half-bench of mountain sidehill work, stone from the cut): a wall at the formation's edge up
  to 8 m, hw x (0.6 + 0.2 hw) m2 per m, at 6 per m3 (~$1.50-2.50 a yard against ~$0.25 for earth). Each
  side takes whichever is cheaper. `wside` per station (bit 0 the side along +n = (-hd_z, hd_x)) goes
  to `tools/roadbed.py`, which carves the wall face at 5:1 and paints it rock; it reads the walls from the
  line `mainline/A.json` was split from (`--line` to override).
- **Deep excavation:** each m3 more than 12 m below the original ground costs one more rock price
  (spoil lifted out, benches in the faces, drainage). Without it the steep faces made a 50 m slot
  through a fin as cheap per m3 as a 10 m cut, where the engineer tunnels.

Uniform slope now: 2.5 at 25 deg, 7.6 at 35, 19 at 45, 26 at 50, 51 at 60, 120 at 70 (impossible past ~75:
a trestle or tunnel). Easy ground (under 20 deg) is within +-0.4 of before. Against a floodplain
(80-280 per m) a bench on a 50 deg wall is now cheap: the canyon wall should pay where the floor
doesn't. `opt2r` re-scored with no moves: 22.8 M -> 20.2 M, tunnels 5 -> 2, fill 1.85 -> 1.33 M m3.
Not yet changed in roadbed.py: its earth depth is still 2 m everywhere (looks only).

## New lines from fresh routes; speed; creeks (2026-12-09, evening)

The author: opt2r and the like were "several generations old"; plot new lines with the newer tech.
Lines wanted: **3% (no helpers), 3% + helper districts to 3.5%, 3% + helper districts to 4%**,
rendered from above before flying. One helper district is attractive; two is "a lot to handle".

- **Terrain:** the 2.5 km corridor fetched and built (`tools/build_terrain.py`, 5,243 tiles). Old
  ground cache kept as `uw-ground-2m5-old-2026-12-09`. Four tiles have no land cover (fetch again):
  `tile_-023_-079`, `tile_-111_-143`, `tile_000_-008`, `tile_085_056`. **The side canyon west of
  Gate Canyon (x -16.5..-15.5 km, z -40..-37.5 km) was not on yesterday's tiles**: yesterday's
  lines couldn't use it (offmap price); all of today's lines climb it.
- **route.py:** `--ruling` (hard grade limit, curve-compensated per turning step; was 4% always),
  rail lattice `--hs` (0.5 m default; at 1 m a 100 m step could only climb 0-3 m, so 3.5% was 3%),
  `ZIGZAG` 0.9 (the 8-direction path runs ~10% longer than the line fitted to it), NaN cells
  impassable (inf x 0 in the wash blend made NaN steps and a 160,000 km "route"), creeks priced as the
  optimizer does (trestle h^2, x3 in the channel, opening short of clearance). Ends at the start of
  the fixed Myton tangent (`--end=-786,-2115,1571.3`), not at Myton. `--cell 50 --hs 0.25` needs ~20 GB
  (fine beside two optimizer runs on this 96 GB machine).
- **seedsplice.py:** a fitted route between the termini of a reference line (opth5's first two and
  last two PIs: Wellington yard tangent; Myton's final tangent, 2.56 km, of which the terminal plan
  uses ~2.18 km).
- **optimize.py:** `--gmax` (steepest grade in a helper district), `--helper-play` (player workload
  per helper district, on top of its money; 1 M used), `--keep ''` (the km 85-86 S-curve is no longer
  kept: "nice but we can do better"). **Speed** (~3x a round, more moves taken a round): DP within
  +-8 m of the current grade line first (full range if the answer touches the band; identical results
  on every window tested), one helper mode where there can be none, before-move window priced once
  per PI, don't-look bits (skip PIs that found nothing and whose neighbours haven't moved; full sweep
  every 4th round), moves taken together when their own stretches are 200 m apart (not their 400 m
  margins). Grade past the book limit is soft in the DP (+1%, 200,000 per m) so a seed a little over
  doesn't die at round 0. **Orphaned workers:** killing a run's parent leaves its 7-11 workers
  running; kill by parent pid.
- **cost.py:** `bed_reach`: no formation below a creek's bed within 25 m of its channel (the 3% line
  ran 3 km in a trench 4-22 m below a 12 km2 creek's bed); `UW_GMAX`, `UW_HELPER_PLAY`.
- **Runs:** `reloc/run-n.sh`, `run-n-fast.sh` (n3, n35h, n4h: before the creek fixes; author: none
  realistic in the side canyon, n3.5 the best; n3 wobbles across the canyon with loops; opt2w "the
  most realistic railroad from on high"), `run-n2.sh` / `run-n2-resume.sh` (n3b, n35hb: after them; resumed from round-9 checkpoints after the
  terminal closed and took every run with it).
  n4h merged both climbs into one 64 km helper district (km 24-88, down through Nine Mile): too long;
  **to do:** a helper district ends at its summit. On hold until the 3% / 3.5% lines settle.
- **Drama:** none of the lines climbs high on Gate Canyon's walls; the side canyon's floor is the
  cheap way up. Proposed: price the drama (rerun with the side canyon closed) before any scenery price.
- **Still coarse:** the 100 m route grid can't follow one wall of a ~150 m canyon; it gains length
  with small loops, and the optimizer inherits them. Next: the 50 m route.

## The optimizer was pricing noise (2026-12-10, day) -- start here

n3m (from n3l, the planned pass) wandered 12.5-14.1 M for 24 rounds; every round claimed ~4 M of gains
and the whole line realized -0.7 to +1 M. Checking single moves (claimed against realized on the
whole line) found the window price and the whole-line price disagreeing by up to 2 M on one move.
Four causes, all fixed; afterwards 25 of 25 top moves realized within a few % of their claim:
1. **Station phase.** The whole-line regrade sampled stations every 25 m from the start, so a move
   that changed the line's length re-sampled everything downstream. Same line, phase shifted: price
   +-0.25 M. Now `Line.joins`: stations run forward from the start and from each join (`cost.anchored`
   with an array), a move adds joins at its start and at the first old station past it, so the line
   outside a move keeps its exact stations. Move windows start and end on the line's own stations
   with the joins the move will leave. Joins are written to the output (`joins`) and read on `--init`.
2. **Window edges.** Draw detection on 5 m samples stopped at the window's ends: a draw at the edge had
   no far bank, `min(lb, nan)` returned the near bank, and the window opened a phantom crossing. Now
   detection looks 200 m past both ends and only opens stations inside.
3. **Creek-sized draws.** Beside a big creek the 10 m D8 channel showed up at some sample phases, 40-100
   m off the trace, as a "237 km2 draw" with a 54 m opening each side. D8 draws over `trace_area` (5 km2,
   creeks_all's threshold) within `trace_reach` (300 m) of a trace now defer to the traces.
4. **The banded whole-line DP.** Banded around the current grade line, which a move leaves running
   straight across its stretch, it missed the stretch's best grade line without touching the band's
   edge (0.87 M on a 40k move). The whole-line regrade now uses the full height range (~1 s).
Then the line had been fitted to its own sampling: n3n (11.36 M) re-priced at other phases came out
12.06-12.92 M, mostly trestles. Two more fixes for that: drainage read as the largest within 7 m of each
5 m sample (a 10 m channel is caught whatever the phase), and openings get round(length / spacing)
stations centred on them (`cost.span`), not whatever stations fell inside. Openings now steady across
phases (406-419); the trestle-height price in deep ravines (h^2 at 25 m stations) still moves +-3% with
phase. Not exploitable the same way; leave it unless it shows.
Also: a regrade-only run (`--rounds 0`) started the mass-haul prices from zero and came out 1 M dearer
on the same line; `--init` now reads `lam` (and `joins`) and steps the prices gently (eta 0.05).
`mainline.py` numbered stations as 25 m apart: with joins a 2.94% pitch over 34 m read 4%; it now uses
the optimizer's km (tosections passes it through), which also ends the export km drift.

**Lines.** n3n (from n3m's best, consistent pricing): 12.46 -> 11.36 M in 33 rounds, steady descent.
n3p (from n3n under the phase-robust openings, which price ~1 M of draws the old sampling missed): 13.38
-> 11.79 M. `--rounds 0` on n3p reproduces it (11.84 M).
**Broadening, priced.** Blind broadening was no longer cheap: n3p hugs Gate Canyon's walls, and pushing
curves 6 m inward put them out over the re-entrants (+1.29 M, +11%, 57 more trestle stations, km 71-75;
3 m: +4%). The author: "for any curve, can we make this bigger easily? cool do it." `broaden.py` now
prices each widening as an optimizer move (price_move): a few radii toward the goal, PI kept / moved
out along the bisector / halfway, and a curve takes the largest radius costing at most --budget (3k).
On n3p: 127 curves tight or short of arc, 18 widened (median 111 -> 150 m), +0.3% (11.84 -> 11.87 M);
curves <= 100 m 101 -> 93. The rest cost more than 3k each: the optimizer already tries radius x1.33
and keeps it when it pays, so on a converged line what's left to widen costs earthwork. **n3r** (n3p,
priced broaden) is the line in the map: 135.40 km, max 2.94%, 26 creek crossings all on trestle.

**Terrain without the editor:** `tools/fetch_tiles.py` (see its docstring; decompiled Map.Runtime.dll).
Heights identical to an editor fetch. Branch corridors fetched with it (branches/RUN.md).
`tools/trim_tiles.py` drops tiles beyond --width of the final lines (trim.json; build_terrain skips them).

## Round after n3c's flight (2026-12-10)

The fixes for the n3c flight notes below, all as prices or drawing, none for a spot. Run `reloc/n3d`
from n3c (`--ruling 0.03 --helpers none --keep ''`).

- **Ground:** cache rebuilt with all 5,310 tiles (`uw-ground-2m5-v3`; the 67 fetched on 12-09 evening were
  missing). The old caches stay until nothing reads them.
- **Water** (`tools/creeks_all.py`): every channel draining over 5 km2 on the 10 m drainage of the natural
  ground (author: "more water than less ... assume it just rained a lot"): 109 creeks, 447 km, as
  `creek-NNN` river objects in the map and `creeks/creek-NNN.npy` (x, water y, z, width, area). Area
  is carried downstream as a running maximum (the 30 m whole-basin areas jump cell to cell); width
  12 m at 10 km2 + 3 m per tenfold (the game's bed is width - 10). Channels within 150 m of the
  `duchesne-river` object are left to it. n3c crossed the traces 34 times, 28 of them on fill.
- **Crossings from the traces** (`cost.creek_crossings`): opening = (water / 2 + 10 m) / sin(angle)
  either side, clearance by area, bents in the channel x3 as before. A wash detection on the
  10 m drainage within 100 m of a trace gives way to it. Small washes' openings 8 + 3 sqrt(A) m
  either side (was 12.5 +): long openings made long low trestles (km 70.99, 74.3).
- **Speed:** top speed passenger 72 km/h (45 mph), freight 56 (35); radius limit 600 m (was 300).
  A curve now costs by the speed the train can have reached since the curve before it, in its own
  direction of travel (`curve_slowing`, `gap`): a chain of curves on a climb or in a canyon is cheap,
  a sharp curve after a long fast straight dear. Before, every curve was priced at full speed for
  its grade.
- **Moves:** drop a run of 2-3 PIs; fold 3 PIs into one at the crossing of the tangents either side,
  either hand (two turnbacks -> one hairpin, km 24.25).
- **Deep cuts and tunnels:** deep-cut premium from 8 m (was 12) and quadratic (e + e^2 / 8 per m2 of
  face past it); tunnel 700 per m + 30,000 portals (was 1,500 + 40,000: ~$65/ft for a small bore,
  cut/tunnel break near Wellington's 15-20 m).
- **Cut faces:** rock face from the ground's slope across the line, 1:1 (soft shale) on gentle ground
  to 1/4:1 over 45 deg, with the soil depth (`cost.soil`), in the price and in `roadbed.py` (its
  carve and rock paint per rail point; `--earth-fixed` for the old way).
- **Fills and walls:** a fill whose toe lands at the lip of a drop (over 50 deg for the next 10 m) is
  walled or has no section. `roadbed.py` walls a gap of up to 4 stations of fill between two walls
  on one side (`--wall-gap`).
- `creekcheck.py LINE.json`: every creek crossing and what the line stands on there.

**Results.** n3c re-priced under all this: 12.69 M. `reloc/n3d` (full run): ~11.2 M, but 3 of its 21
creek crossings on the ground (creek_short 2,000 per m paid rather than lift the grade). So
`creek_short` 20,000 per m, creeks widened 2 m (`--width-at 14`, author: water "after a strong rain,
not a 100 yr flood"), and `reloc/n3e` polished from n3d (steps 25, 12): **11.31 M, 136.4 km, 22
trestles, 7 tunnels (1.07 km, all km 71-85 in Gate Canyon country), max cut 18.8 m (n3c 22.7), all
21 creek crossings on trestles.** In the map; plots `reloc/n3e-km*.png` against n3c.
- km 71.4-72.0: the line tunnels the spur instead of looping round it.
- **km 23-26: the double turnback is still there.** The fold moves didn't take it: the 3% climb needs
  the length. A whole-stretch search (`lattice.py`, experiment) is the test of that.
- Export: `mainline.py` needs `PYTHONIOENCODING=utf-8` on Windows (it prints a "<=").

**The world "ending" at km 124 (2026-12-10):** not a game limit. n3e ran within 100 m of 4 unfetched
tiles at km 122.8-124.05, and `mainline_to_map.py` leaves track out there, so the line stopped and the
unfetched column looked like the edge of the world. Fixes: `corridor.json` rebuilt around the new line
(`tools/corridor.py --width 2500`, 243 tiles fetched; 5,553 in all), ground cache v4, and
`PRICE['edge']` (5,000 per m within 150 m of unfetched ground) so the optimizer can't drift there
unseen. Rebuilt and polished as **`reloc/n3g`**: 135.94 km, 2.80%, max cut 16.9 m, 22 trestles,
7 tunnels; 126 creeks / 357 km of water, 19 crossings all on trestles; track continuous end to end.
After any re-route, re-run `corridor.py` and check "not fetched" is 0 before building the map.

**Flight of n3g (2026-12-10) and the fixes after it** (n3h, n3i, n3j):
- Structures slid along the track in the map (a trestle beside its creek at km 116.87): the export
  placed nodes by mainline.json's km, which drifts from the optimizer's chainage (~1 m per 12.5 km).
  `mainline_to_map.py` now maps through the optimizer's own km.
- Dry draws on 8-22 m fills (km 99.7, 85.05, 80.45, 78.95, 78.0, 77.0): `stations()` dropped every
  draw within 30 m *before* `washes[-1]`, which held the stretch's last creek crossing, i.e. all
  draws before it; the whole-line regrade that writes the line lost most of them. Fixed (draws
  checked against draws and crossings by distance), and openings centred on the draw's bed.
- High fills: `PRICE['fill_deep']` past 8 m (a 20 m fill had undercut a 20 m trestle).
- Ghost fills (km 71.9-72.7): roadbed.py's fill plane passed under a rib beside a cut and came out
  over a cliff, ending in a vertical face at its 70 m reach. Fills and cuts now must connect to
  the track; 155k m3 of unconnected fill gone.
- Single walled stations drawn as fill (`roadbed.py --wall-min 2`).
- Creeks: tributaries carried into the creek they join; no creek stops within 500 m of its
  confluence or for gaps under 400 m (creek-099 ended 200 m short across a flat); cottonwood
  groves (`tools/creek_trees.py`); greener land cover after rain (`build_terrain.py` settings).
- Tight curves (84 of 277 at 80 m or less, 40 in cuts): **`broaden.py` post-pass**, the author's
  call ("it shouldn't increase the grade hardly at all ... just do it where curves are tight"):
  widen each curve under 100 m toward 150 m within its tangent room and 6 m of inward shift, then
  `optimize.py --rounds 0` regrades. On n3h: median radius 119 -> 139 m, p10 60 -> 69, curves
  <= 80 m 88 -> 45, cost +0.3%, max grade unchanged. Pricing sharpness in the optimizer instead
  (rmin 73 m, a per-degree price rising below 150 m) was tried and backed out.

**Where we stopped, 2026-12-10 late -- start here.** In the map: **n3l** (n3i, broadened with the
fixed `broaden.py`, regraded; 135.97 km, 2.80%, radius median 150 / p10 65, 53 trestles, 5 tunnels /
0.72 km; 22 creek crossings all on trestle; roadbed with connected fills and dry walls where a fill's
toe never lands). The author flew n3j end to end: "looks great. Real potential here". After n3l was
built, `cost.py` changed twice and **n3l has not been re-priced under them**:
1. creek_edge: stations within 4 m of a creek's water (alongside, not crossing) are held like a
   crossing (km 52.6: the bank buried the water and dammed the creek; the only such place).
2. The rule that skips a draw already traced as a creek was too loose (any trace within 100 m with
   30% of the combined channel's area): a 2.67 km2 draw 73 m above its 14 km2 creek was filled 20 m
   deep at km 41.5. Now: trace within 40 m and area within 3x of the draw's own. Openings 127 -> 149.
Next, in order:
- Optimizer pass from n3l under these prices (`optimize.py --init reloc/n3l.json --rail reloc/n3l.json
  --out reloc/n3m --ruling 0.03 --helpers none --keep '' --steps 25,12`, ~30 min), so the line can
  step off the creek at km 52.6 rather than trestle along it; then `broaden.py` from n3m's own result
  (broaden only a line the optimizer left, never a broadened one: the tangent rule compares with the
  input) -> `optimize.py --rounds 0` -> creekcheck -> tosections -> mainline.py -> mainline_to_map ->
  roadbed. Check km 41.5 and 52.6.
- Long straight high fills a few metres off good hillside (km 80.15, 80.83-81.13: 9-12 m for 300 m
  across a bowl, hillside at rail level 20-30 m to the side). The optimizer's moves can't add the
  bend toward the hill; a large-step local rerun didn't find it. Idea: a move that splits a long
  tangent on high fill and pushes the new PI toward the nearest ground at rail level.
- Grown-over earthworks (author, 2026-12-10: cut and fill sides "all look like they were built
  yesterday ... less stark"): roadbed.py now paints Dirt only on the formation (+`--bench-dirt` 1.5 m);
  slopes keep the ground's cover and bare slope takes grass/shrub (`--slope-green` 0.6). Written that
  night, **not yet run**: check it in the next roadbed build, and look at it in game.
- The full terrain rebuild (`build_terrain.py`) resets the groves: creek_trees.py only adds, so
  groves from older creek versions (old joins and heads) stay until then.
- **Dug pits live in the pre-carve set** (2026-12-12): the Nine Mile gravel pit (`lore/ninemile/`) is dug into
  pre-carve tiles (-57,-90) and (-57,-89) by `tools/pit_dig.py`, which keeps their undug originals in
  `<precarve>/_pit-base/`. A fresh set from `build_terrain.py` has no pit: rebuild with
  `tools/build_world_terrain.py` (fetch, build, pits, carve; mods README, Building the terrain), which digs it.
- Map km labels (node ids) are mainline.json's km, which drift from the optimizer's ~1 m per
  12.5 km; the author's node ids read ~0.01 km off reloc km near Myton. Harmless; mind it when
  looking up a reported node.

**Experiment, dropped (author, 2026-12-10): growing the line from real track pieces** (`lattice.py`,
`lattice_plot.py`; the author's "tendrils"). A* over (node, 16 headings, rail height, hand of the
last curve), pieces tangent + arc meeting the book by construction, priced from cost.py, scored as
optimize.py scores a move. At 12.5 m / 0.5 m (313 M states) the heuristic (33k) was far below the
true cost (600k+) and the search never finished. At 25 m / 1 m, weight 1.5: 3.5 min for km 23.4-27.0,
**772k against n3c's 607k** (5.66 km, 30 curves, twice the fill; `reloc/lat-a25w.png`). It too
climbs the face with two turnbacks, not one hairpin: the 3% needs the length there. Not worth
pursuing against route -> fit -> optimize.

## n3c in the map (2026-12-09, night)

**Results** (one price list, all lines finished):

| Line | From | Money | Length | Notes |
|---|---|---|---|---|
| **`reloc/n3c`** (in the map) | 50 m route `r3c` (`--cell 50 --hs 0.25`) | **10.81 M** | 136.0 km | hard 3%, no helpers; 37 trestles, tunnel km 77.99-78.11 |
| `reloc/n35hb` | 100 m route `r35b` | 10.87 M + 1 M workload | 134.8 km | one helper district, Gate Canyon km 71.7-86.0 (summit rule) |
| `reloc/n3b` | 100 m route `r3b` | 12.81 M | 141.3 km | hard 3%; loops in the side canyon |

The side-canyon loops were the 100 m route grid, not the terrain: from the 50 m route the 3% line
climbs the canyon in one run. Helper districts now end at their summit (`cost._dp`: no descent in
helper mode); `n35hb-merged` / `n35hb-2d` are the earlier versions.

**First flight notes on n3c (author):** "the route looks great"; n3c "could be fairly scenic". To do:
- Curves on the long straight sections still feel a bit abrupt (wants longer, gentler curves or
  spirals where trains run fast).
- Cuts very deep and sharp in places; probably a couple more tunnels (tunnel vs deep cut price).
- Trestle at `S-ml-4828-074289` (km 74.3) oddly long and straight.
- n3b and n35hb loop at the top of the canyon.

**Flight notes on n3c, km 74 back toward Wellington (author, 2026-12-09, night), with diagnosis:**
- Cuts "quite steep and rocky even for the ones that probably should be cuts", "still quite wide",
  "would look better if not so sharply vertical". *`roadbed.py` paints every cut below 2 m as a
  1/4:1 rock face; the cost model uses rock faces only where its soil depth (from the slope) is
  thin. Fix: roadbed uses the optimizer's per-station soil depth and earth slopes; narrower floor.*
- km 73.2 (`N-ml-79f2-073200`), 73.3, 71.4: 45 deg sandy fill between walled sections, the fill
  ending on a sheer rock wall below. *Wall vs fill is chosen per station and flips; no check that a
  fill toe lands. Fix: walls in runs (min length), no fill whose toe falls off a cliff.*
- km 72.29 (`N-ml-351b-072289`): high fill on a floodplain-ish flat with a creek outlet: a trestle.
- km 72.1 (`N-ml-3a44-072100`), 39.15 (`N-ml-3fd9-039150`, "really bad": up to 19 m, ~1 km over
  8 m), 52.05 (`N-ml-9155-052050`, "long, long deep cut"; crossing the river should be cheaper),
  58.3 (`N-ml-4682-058300`, would chicane left instead): cuts. *Deep-cut premium too weak against
  bridges and alignment moves.*
- km 70.99 (`S-ml-4848-070989`) trestle: upper half could be fill.
- **km 70.55 (`N-ml-79d9-070551`) rollercoaster. FIXED:** 11 places had two nodes 1-2 m apart (a
  curve end beside a trestle or wash end); the pitch from their height difference was 5-11 deg.
  `mainline_to_map.py` now merges nodes within 3 m and takes pitch over +-10 m.
- km 69.85 (`S-ml-62e8-069850`): a cut with open land a couple of metres to the left.
- km 68.96 (`N-ml-4a73-068961`): zigzags (R60 curves at km 68.35-68.95) where it should follow the
  valley wall. km 68.0 (`N-ml-bc1b-068000`): a horseshoe (R68, 126 deg) that doesn't climb
  (rail 1807 -> 1807). km 65.11 (`S-ml-3a32-065113`): R80 (~30 km/h) after 600 m of tangent.
  "Some curves are massive and some are teensy. Seems like... built to different scale."
  *Curves are priced only by train slowing against a 40 km/h line speed: a sharp curve costs less
  than a few thousand m3. No consistency rule. Fix: a design speed per district and curves under
  it priced as a standing speed restriction; no sharp curve after a long tangent.*
- km 41.0 (`N-ml-03bf-041000`): should be a trestle over the creek; "I thought we put in the creek
  here? We definitely need to do that, make sure bridges look good". *The creek traces were taken
  out of the map (fills cut them); the optimizer prices creeks from 60 m D8 drainage, up to 300 m
  off the real channel. Fix: price crossings from the traced creeks, then add the water.*

- km 32.4 (`N-ml-8614-032400`): fill "really long too; but not so bad"; needs a culvert (the game
  has none: a wash opening or short trestle where drainage crosses under a long fill).
- km 29.05 (`N-ml-c16d-029050`): the climb is "great ... otherwise fantastic"; only the wall-to-fill
  transitions are wrong (same fix as km 73.2). Keep this character.

- km 24.25 (`N-ml-298a-024250`): "the zigzags are wild ... maaaaybe" realistic. Two 143 deg
  turnbacks at R60 (km 23.77-23.93, 24.55-24.70), then a 191 deg horseshoe (km 25.2-25.4). More
  likely the middle leg runs straight out to one big hairpin. *PI moves are local and can't merge
  two turnbacks into one; needs a move that drops a pair of PIs (or a route re-search there).*

**Decision (author, 2026-12-09): design speed 45 mph (72 km/h) top, on straight level track**
("surely the D&RG T-12s ... hit that"). Curves are priced against the speed a train would hold
there by grade and direction, capped at 72 km/h (was 40). A 72 km/h curve wants R ~475 m by the
model's 3.3 sqrt(R).

Not re-optimized on the 67 tiles fetched this evening (the line ran along the old edge at km 78-81).

## Where we stopped (2026-12-09, late)

**Plan for the next session (author: "let's do the water first before we do track next time"):**
1. **Fetch.** `corridor.json` now lists every tile within 2.5 km of the line (2,613; 1,415 new,
   ~850 MB): the author fetches with the editor's "Fetch main-line corridor" button. The flown line
   runs within ~1 km of unfetched land for nearly all of its length, and a hard-3% line needs
   room to develop. Then `tools/build_terrain.py` (new live tiles go to pristine; rebuild).
2. **Water.** For Nine Mile Creek "and any other reasonable watercourses" (author). Make
   it general rather than a hand list: every channel in the corridor over a drainage threshold
   (pick it so Nine Mile, Minnie Maud and Soldier Creek qualify and dry side washes don't; try
   ~20 km2, and check with the author) gets traced on the natural ground (the pre-carve tiles)
   by `tools/creek.py`. Ends come from the drainage grid automatically, the width from the
   drainage area. The hand-found ends below are a check. Valley-bottom ends found on the natural ground, lowest within 400 m of
   the flown line and over 2 km2 (extend them if the new line strays):
   - Nine Mile: `--from=-36640,-46696 --to=-15880,-42780` (traced: 24.6 km, 2080 -> 1751 m)
   - Minnie Maud: from about `-41409,-49532` (3 km2) down to the Nine Mile junction near `-36231,-46545`
   - Soldier Creek: `-48289,-57740` (60 km2) to `-44880,-50736` (13 km2). Check its direction (`--from` is upstream).
   Each trace is written as a river object to `Data/Map.json` and as `creeks/<id>.npy` (x, water
   y, z, width).
3. **Crossings from the traces (to build in cost.stations).** The line crosses a creek where
   it crosses the trace, at the angle it crosses it. The opening along the line is the channel's
   width plus its 6 m banks, over sin(angle), so a skewed crossing is longer and dearer. The
   coarse 60 m drainage is still used for small washes, but a creek detection within ~500 m of
   a trace gives way to the trace. Why: the optimizer's creek crossings were 300 m or more
   from the real channel. On the flown line opth5 the traced Nine Mile Creek crosses the track
   14 times, 10 of them on fill, and the trestles (km 47.4, 52.5, ...) stand on dry ground
   beside it. Adding the water as it is would cut the roadbed in those 10 places, so it was
   taken out of the map again.
4. **Track.** Then run the optimizer at **hard 3% and at 3.5%, no helpers** (`--helpers none`,
   `--ruling 0.03` / `0.035`; two runs side by side, ~11 workers each). The author: "I want the
   drama". The helper lines lost the Gate Canyon cliffs. Seed from `reloc/opt2r` / `opt2w`
   (the 3% lines). Rebuild the map, add the creek water, fly.

**Flight notes on `reloc/opth5` (author, 2026-12-09), as general rules:**
- Fixed and confirmed: no side-flick at curve ends; open-country curves good; the curves at
  km 78.5 are "more realistic somehow"; the valley floor is "a lot better"; the km 35.5 hairpin
  is better than before.
- km 128.5, a trestle on the open floor by Myton: drainage routed across a flat. Rule
  `channel_depth`: an opening only where the bed is at least 1 m below the ground on both sides.
- km 118.93, R 106 on open ground: on a gentle climb freight runs slower than the curve forces,
  so it was free. Rule: passenger and mixed trains (55 km/h, one each way a day, assumed) in
  `curve_slowing`. They set the radius in open country (about R 280 for full speed).
- km 71.2, a 150 m trestle along the creek ("looks like it'd get knocked down"): rule
  `channel_trestle` x3 per m for a trestle in a creek's channel. With the traces (step 3) the
  skew will be priced directly.
- km 67.8 and km 69.4 (a horseshoe, "nobody would build this"): 28-35 m fills either side of a
  25-50 m trestle, one of them at the 45 m limit. Rule `abut`: 200 x (bank height - 6 m)^2 per
  trestle end. A gulch is then filled or trestled across, not filled high with a short
  trestle in the bank.
- km 61.6, long valley trestles (175 m at 6 m): skewed and along-channel openings, from merging
  repeated crossings. Should go with `channel_trestle` and the traces. Check.
- km 56.26, a curveback, "I assume to get out of the streambed ... maybe justifiable". The
  creek there was misplaced (step 3); check again after the traces.
- km 22.4, a reverse curve on an open face: "railroads did more of their climbing in side
  valleys rather than just reversing on an open face". Not yet a rule. Idea: development
  should follow the ground's folds, and the search (local PI moves) can't find a side valley.
  Global search seed (`route.py` at 50 m, same prices).
- km 18.5, a loop (the line crossing over itself): "not against them but they were typically a
  last resort. This one looks maybe not tall enough. or barely". Rule needed: where a line
  passes over itself, the clearance between the two tracks (~5 m for 3 ft gauge, plus
  structure) is a hard limit, and a loop takes a bridge over the lower track.
- Tabled: drama over realism at Gate Canyon (below).

**Code since commit 9b241bf (unflown):** `channel_depth`, passenger trains in curve slowing,
`channel_trestle`, `abut` (DP and `total_cost`). Runs `opth6`-`opth8` were stopped part-way and
are superseded. Use the plan above.

## Where we stopped (2026-12-09)

**Flight notes on `reloc/opth3` (author, 2026-12-09), each turned into a general rule** (author:
"General rules only please; we're building software that knows how to build railroads"):
- *Reverse-curve flicks at the ends of short sharp curves* (km 120.5): the map, not the line. A
  spline through the 25 m points rang where tangent met curve, and nodes took a +-10 m heading.
  `mainline_to_map.py` now builds from the optimizer's PIs: exact tangents and arcs, a node at each
  end of every curve with its exact heading, so each segment is all tangent or all one arc.
- *Tight curves on open ground between long straights* (km 118.35, 108.9: "no reason for trains to
  slow here"): radius had no price, so curves kept whatever radius the search left them. Now
  `cost.curve_slowing`: a curve whose safe speed (~3.3 sqrt(R) km/h) is below what trains would
  run there costs every train its braking, crawl and acceleration, capitalised.
- *A wide sweep on the Gate Canyon climb, "optimizing for speed that nobody will be actually
  using here on the steep"*: the speed trains would run is grade- and direction-aware
  (`cost.run_speed`): ~12 km/h climbing the ruling grade (helpers keep that on 4%), faster on
  easier grades to the 40 km/h line speed; ~25 km/h on the brakes descending over ~3%. On a climb
  even R 60 is faster than the trains, so radius there is earthwork's call.
- *Nine Mile Creek crossed in a cut* (km 59: "a perennial watercourse, there will be water
  here"): a creek (drainage over 2 km2) is bridged, deck 1.5 m + 0.75 m per tenfold of drainage
  above the channel's width (4.5 m at Nine Mile); short of that, or tunnelled under it, 2,000 per m.
  Crossings of the same creek within 150 m are one opening (the line running along the channel).
  The flown line crossed its creeks ~90 times, ~25 each in Soldier Creek, Gate Canyon and Nine Mile.
- *A 30 m trestle leaping a side canyon between deep cuts* (km 67.3): trestle price now
  300 + 30 h + 0.8 h^2 per m (a bent's timber grows with height squared as its foot spreads), so a
  deep crossing pays for turning up the side canyon to a shallow one.
- *A double hairpin crossing the valley* (km 35.25, developing length for the ore's 3% climb):
  the trestle and creek prices make each valley crossing dear. If it persists it is the search
  (local PI moves can't find "develop up the side draw"): next, `route.py` at 50 m with the same
  prices as a seed.
- *Not as high on the cliffs as the F-r4 line*: helper districts let the climb take 4%, so it
  needs less length. Not priced; noted.
- *The S-curve at km 100.9* ("really really good. Really realistic"): 127 and 146 deg at R ~80
  with 60 m between, where the ground forces it. Kept: the new curve price leaves forced curves
  alone (widening them costs earthwork; on a 2% descent their slowing is small).
- `optimize.py` also fixed: pinning the helper mode at move windows' ends (claims came true).
- *Tabled (author, 2026-12-09):* the Gate Canyon climb at 4% with helpers "lost most of its
  jaw-dropping drama" against the 3% lines (`reloc/opt2r`, `opt2w`) that ran high on the canyon
  walls; the curves at km 78.5 now "look better, more realistic somehow". "We may need to bend
  realism for the sake of excitement, and try the 3% versions again." Options when it comes back:
  a price on scenery (running high on a canyon wall worth so much per m, traded against cost), or
  a game-design choice of ruling grade per climb (4% with helpers at Soldier Creek, 3% through Gate
  Canyon), taken for the whole line rather than as a rule for a spot.

- Runs from the 2026-12-08 seeds: the global route (`route.py`, `reloc/route1-seed.json`) beat the
  F-r4 seed at both 3% (14.9 vs 15.6 M) and 4% (8.8 vs 9.7 M). Lines: `reloc/opt2r`, `opt2w` (3%),
  `opt4r`, `opt4w` (4%). The helper-district runs started from `opt2r` and `opt4r`:
  `reloc/opth-from3`, `reloc/opth-from4`.
- `optimize.py`: `--ruling`, `--tons`, `--helpers up|down|both|none` (directions allowed helper
  districts; default both, priced). Moves that are fine one by one but leave no grade line for the
  whole line together are applied one at a time, keeping those that stay feasible. Scored on the
  whole line's real cost: keeps the best line and goes to the next step after 8 rounds without a
  0.1% gain (claimed gains don't always come true and the cost wandered +-3% for 100+ rounds at
  100 m). Output carries `helper` per station.
- **Window-mode bug (fixed):** each move's window solved its grade line starting outside any
  helper district, so a window starting partway up a district paid its entry again, and a trial
  that dodged the district inside the window claimed up to 410,000 the whole line never saw (a
  run stuck at its starting line, claimed 745,000 vs realized -225,000). The helper mode is now
  pinned at both window ends to the whole line's (`grade_line(..., modes=)`). Claims then mostly
  come true; 10.94 -> 10.11 M.
- The first helper line hugged the edge of the fetched ground (11 km within 250 m of unfetched
  tiles: the offmap price was a wall). After fetching 115 tiles round it, `reloc/opth3` is nowhere
  within 250 m of the edge. Check this after every run that moves the corridor.
- `wellington.py`: compares lines summit by summit with the working cost of each ruling grade
  (more trains vs helpers). Written before helper districts were in the DP. Still useful for
  4%-everywhere against the helper line.

## Where we stopped (2026-12-08, late)

Built and tested; not yet run to convergence, so there is no new line and the map is not rebuilt.

- `cost.py` (prices, template, compiled cross-sections and grade-line DP, 10 m drainage/HAND),
  `optimize.py` (PI refinement, parallel, checkpoints `OUT.json` every 10 rounds), `route.py`
  (global corridor search from the termini, ~35 s for the whole line), `optplot.py`,
  `routeplot.py`, `optreport.py`, `tosections.py`. Downstream: `mainline.py` carries `state`;
  `tools/mainline_to_map.py` builds the optimizer's trestles and tunnels (its own threshold rules
  only without `state`); `tools/roadbed.py` takes its template from `cost.TEMPLATE`.
- Caches outside the repo: `C:/Users/dibuj/dev/uw-ground-2m5` (ground stack, `drain10/`).
- Bugs found and fixed on the way (each made the search chase noise): free cut at the top of
  the mass-haul price; stations a few mm short of 25 m making the ruling grade 3.6%; trial and
  base lines sampled at different ground points. Check that "realized on the whole line"
  tracks "claimed" in the log.
- Two runs were going when stopped (both at the 100 m step, still improving):
  1. **F-r4 seeded** (`reloc/all-f21w.json`: the flown line with the Gate Canyon climb from
     `mainline/F-r4`, up the side canyon west of Gate Canyon): round 30, 126.7 km, 17.7 M, 74
     trestles, 5 tunnels.
  2. **Global route** (`reloc/route1.json` from `route.py`, fitted `reloc/route1-fit.json`, termini
     from f21 spliced: `reloc/route1-seed.json`): round 0 at 33.8 M. Fitting curves to the 100 m
     path cost it development length, so it starts over 3%. `route.py` didn't choose the west
     side canyon: it climbs Gate Canyon itself, on the west side above the floor.
- Next: rerun both (`python optimize.py --init reloc/all-f21w.json --out reloc/opt1w` and
  `--init reloc/route1-seed.json --out reloc/opt1r`; ~8 s a round alone, about an hour each to
  converge), compare totals under the one price list, plot the climbs (`optplot.py`), then
  `tosections.py` -> `mainline.py` -> `mainline_to_map.py` -> `roadbed.py` for the next flight.
- **Ruling grade by Wellington's method, not fixed** (author, 2026-12-08: "the choice between 3 and 4% is still up in
  the air, depending on cost. We'll want to decide that like ... Wellington would"). The 2,000 per m above 3% in
  `PRICE['steep']` is a placeholder that decides in advance; replace it. Per climb (Soldier Creek, Gate Canyon):
  ruling grade sets tonnage per engine (resistance ~20 lb/ton per % + ~6 rolling: 66 lb/ton at 3%, 86 at 4%, so
  ~30% more trains or helpers at 4%); capitalise that from the lore's traffic (`lore/progression.md`, Dyer ore
  trains etc.) as a fixed cost per climb; run the optimizer with each climb at 3% and at 4% as its hard limit,
  and take the cheaper total per climb.
- Open: `route.py` at 100 m is coarse in narrow canyons (try `--cell 50`: ~4x the states, RAM is
  fine), and its grid staircase is a poor seed for fitting. Better: carry heading-change cost
  (curves) properly, and seed `optimize.py` with the route's own development rather than a
  corner-cutting fit. The wash openings still use the old km 104.7 "swale vs wash" test as their
  only check.

## Before: the plan (2026-12-08)

### Why the patching keeps going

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
