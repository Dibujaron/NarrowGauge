# Flags from flying the map

The author's flags from flying the map, each with what was found and how it was solved. Ids are
map node (N-) or segment (S-) ids; the number at the end is metres from Wellington. Solving by
manual tweak is acceptable (author, 2026-12-10).

## 2026-12-10 evening, n3r in the map

| # | Where | Flag | Status |
|---|---|---|---|
| 1 | fills generally (screenshot 19:05) | pale strips of "sand" either side of fills, parallel to the track | open: cause not found yet |
| 2 | all track | ballast looks like none, not light ("I kind of like the look") | open: ask whether to keep |
| 3 | N-ml-55d8-122800 | curve unrealistically wide | fixed by hand (R 200) |
| 4 | N-ml-6aad-117122 | curve still quite sharp (a kink) | fixed by hand (R 500) |
| 5 | N-ml-ab24-117009 | trestle slipped: fill in the river (screenshot 19:07) | fixed: trestles span the water |
| 6 | N-ml-27d4-108000 | overbroad curve ("not sure they'd be good enough to survey that, in this era") | fixed by hand (R 200) |
| 7 | N-ml-9fcd-099950 | no culvert where one is expected | fixed: openings under high fills |
| 8 | N-ml-f168-085810 | odd-man-out section of wall | fixed: walls at least 75 m |
| 9 | N-ml-ceb6-078932 | odd-man-out section of wall | fixed: walls at least 75 m |
| 10 | S-ml-67ef-078644 | very tight loop, right over itself (first bad part of Gate Canyon; widening?) | open: horseshoe, author's call |
| 11 | S-ml-7e19-077850 | appears to block a creek | fixed by #5 (check in game) |
| 12 | N-ml-75d1-031350 | long straight fill right next to a wall it could hug | fixed: creek openings priced on the hillside (cost.py); n3t hugs the wall |
| 13 | Mountain Home Branch out of Myton | loops to climb the bluff | parked (main line first) |
| 14 | Vernal to Dyer, km 25-48 | hairpin zigzag up the Uinta front | parked (main line first) |

Repeat flags (raised before, back again): odd single walls (#8, #9), trestles off their crossings (#5), curve radii (#3, #4, #6).

## Findings and fixes

**#1 sand strips beside fills.** Open. Not the roadbed's land cover: beyond 5 m of the track the live
tiles' land cover is identical to the pre-carve copy, class for class (sampled over the line), and no
terrain-build step uses the line. Next: find what draws them at a known spot (a node id where they
show), compare the game's land cover and slope there; suspect the terrain shader on 1.5:1 fill faces.

**#2 ballast.** Map.json has "ballast": "light" (Narrow Gauge 0.6.0). Showing none: either the game
was not restarted after the build, or light reads as none here. The author likes the look: keep,
unless asked.

**#3, #6 over-broad curves (km 122.0, km 108.0).** The optimizer's choice, not the broaden: R 600
over 89 deg (934 m of arc) at km 122, R 332 / 247 reverse pair at km 108. The 45 mph speed price
(n3e) rewards big radii wherever the ground is easy, up to LIMIT rmax 600 (was 300). Fixed by hand
(tweak.py): PI 270 -> R 200, PIs 256, 257 -> R 200; +9k. Rule proposed, not made: largest radius
max(300, 60 m / turn), so wide radii only on gentle bends.

**#4 sharp kink (km 117.12).** PI 268 turned 6.9 deg on 24 m of arc (R 200) between 750 m and
820 m tangents. Fixed by hand: R 500 (60 m of arc), +8.6k.

**#5 fill in the river (km 117.0).** The optimizer opens whole 25 m stations; the river (18 m wide)
crossed 12 m from a station, so its trestle began mid-channel. Fixed generally in
mainline_to_map.py: every trestle within 30 m of water is stretched over the water it crosses (the
map's river objects, by width) plus 4 m either side.

**#7 no culvert (km 99.95).** A 9.5 m fill across a dry draw too small for the optimizer to open
(under its wash area), and mainline_to_map.py's wash rule was switched off whenever the optimizer's
structures were used. Fixed generally: the wash rule runs always, so a channel under 8 m or more of
fill gets a short timber opening (at least 12 m), standing in for the culvert the game lacks.

**#8, #9 odd-man-out walls (km 85.81, 78.93).** Walled runs of one or two 25 m stations amid fill
(km 78.93-78.96, 85.96-85.99; the single one at 85.80 was already drawn as fill). Fixed generally in
roadbed.py: a wall must run at least 3 stations (75 m), else it is drawn as fill (--wall-min 3).

**#10 tight loop over itself (km 78.2-78.9).** Not the broaden (n3p the same). A horseshoe up a side
canyon to gain height: PIs 184 and 185 are one 197 deg turn at R 60 (13 m of tangent between them),
and the line returning passes ~70 m from itself at the creek trestle (km 77.9). Merging them into
one curve doesn't fit the canyon; widening each costs 21-32k and leaves the loop. Open: the author's
call whether to keep the horseshoe or price a different climb.

**#11 blocks a creek (km 77.85).** At the same loop: the creek trestle at km 77.88-77.95 starts short
of the water. Fixed by #5's rule (trestles stretched over the water they cross); check in game.

**#12 long straight fill beside a wall (km 31.2-31.5).** A general pricing bug, fixed in cost.py.
Shifting the tangent toward the wall priced +0.4 to +1.0 M, erratically. Cause: a creek crossing's
opening was sized along the line alone (the water's width and banks over sin(angle), or a draw's
8 + 3 sqrt(area) m), blind to the ground. At a skewed crossing at the foot of a wall the opening ran
up the hillside, and each station there, in a 10-18 m cut, paid creek_short as "a creek crossed on
the ground": 500k a station. Now an opening holds only stations whose ground the water can reach
(no higher than the lowest ground in it plus the creek's clearance and 1 m). After: the shift prices
smoothly, cheapest 10-15 m toward the wall (-80k). On n3s the fix removes 68 phantom opening
stations at ~40 places (km 8 to 118) and 0.28 M of phantom cost; the optimizer had been keeping the
line off canyon walls beside creeks. n3t (re-optimized from n3s, hand-fixed curves held with --keep):
11.74 -> 11.20 M in 27 rounds, fill 1,390k -> 1,232k m3; km 31.15-31.55 from 10.5 m mean fill (15 max)
to at grade on the sidehill.

**#13, #14 (branches).** Parked: main line only for now (author: "clearly our routing has more issues
than I thought"). The branch tracks are out of Map.json; their rail files are in branches/parked/.

## 2026-12-10 late, n3t in the map ("the version I just flew is amazing")

n3t is the main line (snapshot: C:/Users/dibuj/dev/uw-snapshots/n3t-2026-12-10). The radius rule
(cost.rmax_of / rmin_of: 250 m largest unless a gentle bend needs more for 60 m of arc) is in the
optimizer for the branches and later lines; n3t keeps its hand-fixed curves.

| # | Where | Flag | Status |
|---|---|---|---|
| 15 | N-ml-6eed-042650 | odd wall | hand fix: roadbed --no-wall 42.62-42.69 |
| 16 | S-ml-5342-031599 | trestle too short, walls either side fill in around it | fixed: roadbed keeps a short trestle's middle half open |
| 17 | long trestles | want a couple of signature bridges | to do |

**#15.** A 75 m wall (the minimum) on a 4-5 m fill along the rim of a gully cut into the terrace above
the creek; the ground falls 10-16 m within 5-15 m on the right. A reasonable wall, odd alone. Hand
fix: no wall at km 42.62-42.69 (drawn as fill). The general fix, the optimizer pricing a minimum wall
length, is for a later line.

**#16.** The optimizer filled the gully (8.4 m); the map's wash rule (#7) put a 12 m opening at its
floor, and from 8 m up the end banks' spill slopes met mid-span. Lengthening the openings until the
fill was under 3 m added 1.85 km of trestle, much of it in Gate Canyon: dropped. Instead roadbed.py
keeps the middle half of every trestle under 30 m open ground; the banks spill only under its outer
quarters.

**Wellington end (2026-12-10, with the yard session).** The main line is drawn from km 0.325 (end node
N-ml-34d4-000325, x -57195.9 z -72142.1, rail 1653.60, on the valley straight); the yard's throat (its
track, N-yd/S-yd, rail-yd-*.npy) takes the stretch below, down to the strip beside the Rio Grande. Write
with `mainline_to_map.py --km 0.325 133.55`: the Myton yard owns the main from km 133.55 (end node
N-ml-1b3e-133550; its switches must be in the main's node chain). Wellington end node is N-ml-a537-000326.
Branches are written without --join-start; the yard joins its leads onto N-rv/N-vs/N-mh-6b59-000000.
If the main is re-optimized, hold km 0-0.325 and 133.55-end.

**Map edge (2026-12-10, author at N-vs-2c7d-020650: "gets reaaal close to the map edge").** The trim
(1.5 km, trim.json) was taken from the pass-2 branch lines; the branches have moved since, and the
optimizer's ground cache predates the trim, so it sees ground the game no longer has. Lines come within
175-300 m of the trimmed edge on four branches. Fix after the valley re-runs: re-trim from the final
lines (main, branches, yards), restore the tiles now needed from uw-terrain-pristine (all 2,073 trimmed
tiles are there), rebuild, re-carve.

**Teleport (2026-12-10).** `/tp` reads Map.json "spawns" (Railroader.dll TeleportCommand), not
ops.areas. tools/places_to_map.py writes 53 spawns (towns and a milepost every 10 km per line: /tp
vernal, /tp main-70, /tp river-30) and the towns as areas.

**DONE 2026-12-11** (re-run finished; rv/vs/mh written, vu/mu re-joined; re-trimmed on n3t + branches, 50 tiles back, 22 dropped; terrain rebuilt (desertify now skips trimmed tiles); full carve; spawns refreshed). Was: **RESUME (stopped 2026-12-10 22:35 for the night).** Valley re-run (floodplain by rail height, multi-dir
creeks, ends_ok, all-NaN draw guard):
- mtnhome-lo: DONE (branches/mtnhome-lo.json, 42.80 km, cost 1.61 M; 5 trestles).
- river: seed done (river-seed.json, -route.json, 22:20); optimizer was stopped early, river.json is partial.
- vernal-lo: legs 1-2 routed, leg 3 not; vernal-lo.json is the OLD (pre-fix) line.
- The map still has the pass-3 lines (backups in branches/pass3/).
Resume, from lore/terrain-survey:
  `SEEDED="river" sh branches/run-branches.sh river vernal-lo > branches/run.log 2>&1`
Then:
1. Check the River branch follows the Duchesne, the new creek crossings have trestles, and ends_ok holds.
2. Ask the author to close the map (the yard session is gone; this session owns the yards too).
3. Write rv/vs/mh with mainline_to_map --line branches/<k>.json --tag <t> (upper vu/mu with --join-start
   if their join nodes changed).
4. Re-trim (tools/trim_tiles.py with the final lines + rail-yd), restore the needed tiles from
   uw-terrain-pristine, rebuild.
5. Full carve: UW_GROUND_CACHE=C:/Users/dibuj/dev/uw-ground-all python tools/roadbed.py --no-wall 42.62-42.69.
   This also clears the old Myton yard grading.
6. python tools/places_to_map.py (refresh the spawns).

**2026-12-11: small changes should be small (to do the next time it's needed).** A few branch fixes cost 3 full
terrain rebuilds and 3 full carves (~2 h). Before the next small change that would need one, build:
1. an incremental carve: roadbed.py on only the tiles under changed lines (old and new path), restoring just those;
2. an incremental build_terrain.py: only the tiles new or restored since the last build;
3. a coverage check before any map write: every line point with live tiles within 100 m (mainline_to_map drops those
   nodes silently: a 1 km gap on Mountain Home this time). Fetch or restore them in one go first.
Also: keep the trim for when the lines are final, or a wider margin; refine a km window, not a whole line.
