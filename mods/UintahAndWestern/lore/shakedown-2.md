# Beta shakedown, round 2

Things built since the first shakedown run ([`shakedown.md`](shakedown.md), 2026-12-14). They're in the order you'd come to them in a **new Company game**, unless an item says otherwise. Restart the game first (the DLLs changed). Results go in [`beta-punchlist.md`](beta-punchlist.md) under the item number given.

**Note from the code side:** the game's code has no "MoW yard" (item 24). Nothing marks a yard as one, so there's nothing to set up.

## 0. Anywhere
- [ ] **38**: `/tp` alone lists the new one-word names. Town aliases: minnie, minniemaud, fortduchesne, duchesne, fort, mountainhome, moonlake, lakefork, soldier, soldiersummit, gate, gatesummit. Sites: wells, wellsdraw, smelter, slag, docks, ewing, pit, ninemile, gravelpit, coalmine, tavaputs, mine, tiecamp, pens. Each lands on its track.

- [ ] **30**: car tags (restart; for cars already waybilled, the colour comes from the destination). Main-line towns run from red (Wellington) through orange to gold (Myton); the Tabiona Branch towns are blues, the Mountain Home Branch towns teals, and the Vernal Sub towns purples to pink. Look at a few cars bound for different towns in the car inspector or on the tags over the cars, and say if any two are hard to tell apart.

## 1. Loading an old save
- [ ] **ewh-steam**: load an existing U&W save. The log has no `Failed to find setup: ewh-steam`.
- [ ] **29**: an old save that had the Nine Mile pit open loses the pit's track until its milestone is built. This is expected.

## 2. Myton, the first minutes
- [ ] **25** Car inspector, Operations tab, on an owned freight car: the Home Fleet section is now the first of the mod sections, on one row: a Hold toggle, the copy-to-coupled icon button (copies this car's hold to every coupled freight car), and Release, shown only while the car is claimed for an order (Narrow Gauge 109b5ee).
- [ ] **35**: the engines start with their handbrakes off. The freight cars and the work train are still braked.
- [ ] **23** Road numbers: An-17s are Nos. 4 and 5, Gn-24s 6 and 7, the Gn-16 is 10 (tenders 4T and so on). Boxcars are numbered from 101 and 151, flats from 301, hoppers from 501, ore hoppers from 601. Gondolas are 401–404, the work coach W1, the coaches 20–21. Buy an engine afterwards: its number doesn't collide with these (it may take 1–3, 8 or 9).
- [ ] **24** Work gondolas on Myton MoW track 2: one empty, one ballast at about 55%, one rails at about 40%, one ties at about 65%.
- [ ] **27**: three boxcars and a flat in Myton Yard 2. Wellington Yard 1 now has seven boxcars and a flat.
- [ ] **28**: two 42 ft coaches on the Myton station track by the depot. Kitbash has no 3 ft combine or baggage car.

## 3. Wellington
- [ ] **34**: a D&RG T-17 4-6-0 and three wooden coaches on the union depot's standard-gauge track. The engine stands west of the depot, clear of the plank crossing.
- [ ] **22** Slag bank: four loaded cars (coal standing in for slag) and the 0-4-2 on the 60 m tipping track. They're not the player's: off the roster and braked. The log says "Scenery train (...)".

- [ ] **26**: `/tp wellington`, then go to the engine service tracks by the wye. The 2-stall enginehouse stands over the ends of both tracks. Check that the tracks run straight through its doors 4.5 m apart (no splay), that it isn't floating or buried, and that a car pushed in gets repaired (the repair spans are now inside the stalls). The coaling tower has moved ~7 m along its track, and on a new game the Gn-16 starter loco stands on track 2 with its nose out of the enginehouse door (about 9 m of loco outside, the tender inside), easy to spot from the yard (author 2026-12-14: players must see it). **Saves:** a car that stood on the old enginehouse track 2 may be lost or moved.
- [ ] **Still lake**: `/tp moonlake`. The lake surface stands still: no streaming, no sideways ripple, no flow seams where the ribbons overlap. The log should have one "Lake water: flow zeroed on lake-moon-..." line, and the creeks and the Duchesne should still flow. If it looks frozen or blotchy instead of calm, say so (a slow uniform flow is the fallback).

- [ ] **32**: Wellington docks, east of the yard. General dock: a plank platform at car-floor height between the two gauges under a long open shed, with crates and barrels. Liquid transfer: a pump house between the tracks, pipe headers along both, and standpipes with spouts over the tank cars. Coal transload: a hopper house over the standard-gauge track, a covered conveyor climbing across to a timber bin on legs over the 3 ft track. Stock dock: a row of pens between the tracks, with loading chutes up to both gauges' car doors. Check clearances by running a car of each gauge along each dock: the platform edges, the coal bin (it should clear 3 ft engines' stacks), and the chutes. The tracks bend away near the dock ends, so a gap opens between platform and car there; that's expected.

## 4. Main line and Vernal Sub
- [ ] **29** Nine Mile Gravel Pit is now a milestone (`uw-gravel-pit`, $750). At the start its track, equipment and industry are hidden, but the dug pit ground shows. MoW builds it, and the industry comes on when it's finished.

- [ ] **39**: `/tp gilsonite`. The mine's house track across the main from the depot is single-ended: one switch at the Wellington end and a 100 m stub, so the old far switch is gone and the main runs plain there. Behind the sacking house, three shafts stand along one vein, each a timber headframe (sheave, bucket, plank hoist shed) with a pale waste dump beside it. There's also a mine road along the vein, a freight wagon of ore sacks by the sacking house, the mine shed and the office. Check that nothing floats: the dumps sit into the slope with no pad, and the No. 3 dump has the most fall under it (3.2 m). Cars still load at the sacking house.

- [ ] **37**: `/tp wells`. The pens sit on their pad. The wool house now stands level with the house track on a built-up pad about 3.4 m high, so its dock is at car-floor height. Check that the pad's fill looks like an embankment and not a cliff, and that the building isn't floating or buried at the downhill end.

## 5. Dyer
- [ ] **22** Mine line: an Industrial Railways 0-4-0 Porter and five loaded ore cars (MRC) on the contour. They're not the player's: off the roster and braked. Without Industrial Railways installed they're skipped, with one log line.

- [ ] **43**: `/tp mine`. The mine line's ties sit on the ground and show along the whole line: no game roadbed under it, and the ground carved 0.30 m under the rail.
- [ ] **44**: the 2 ft track runs 5 m into the mill's head house, through an open, dark doorway with a plank floor. It also runs 2.5 m into the adit, which now has a 2.7 m recess with timber sets fading into the dark. Check there's no hump of ground over the rails in the adit, and that the portal hasn't moved.
- [ ] **42** Dyer turntable: it now stands 32 m off the main (it was 21). The main's rails show all the way past it; the game's pit flattens the ground out to 29 m from its centre, which had buried them. An engine runs from the main through the switch onto the table and turns. The pad cut into the hill (up to 9 m) looks dug, and nothing of the camp sits in or on the pit's edge (there are two fewer miner's cabins).

## 6. Branches and milestones
- [ ] **40** (code side): with "Mountain Home - Moon Lake" unbuilt, the Moon Lake camp, its road and lane show. Only the depot, its pad and its station agent are hidden.
- [ ] **41 Logging milestones** (`uw-log-moraine`, `uw-log-ridge`): at the start neither shows, and neither do the landings or camps. Once "Mountain Home - Moon Lake" is complete, "Moraine Spur" ($500) can be built. When it's done, the Moraine Spur Landing, its camp and the Lake Fork Woods area appear, and "Ridge Switchback" ($500) becomes buildable. The log shows a track-group count for each and no "prerequisite not found".
- [ ] **41 Logging, the look**: `/progression advance uw-mtnhome-1`, `uw-mtnhome-2`, `uw-log-moraine`, `uw-log-ridge`, then `/tp mountainhome` and ride up the Moon Lake line to km 15.2. The Moraine Spur leaves on the left: 2.7 km at 4% up between the moraines to a switchback with a 100 m tail, then the Ridge Switchback climbs 1 km back south. Check the junction switch, that the switchback can be run (up into the tail, back down onto the ridge line), and the two landings: log decks, a gin-pole loader over the stub, and the camp by the lower landing. Nothing should float on the slope (the decks and loader level their own pads). Bring an empty log car: it loads at a landing, and its auto destination takes it to the Mountain Home mill, which unloads it.
- [ ] **41 Hanna woods**: `uw-tabiona-1`, `uw-tabiona-2`, `uw-log-hanna`, `uw-log-northfork`, then `/tp hanna`. The line goes on from the end of track up the draw north of town (2.6 km at 4%), then up the north fork to the camp. Hanna Draw Landing and North Fork Landing load logs, and the Hanna mill unloads them.
- [ ] **41 Hanna milestones**: at the start neither "Hanna Draw" nor "North Fork" shows, and neither do the Hanna Draw Landing or the North Fork camp. Once Tabiona stage 2 is complete, "Hanna Draw" ($500) can be built. Completing it brings its landing, the Hanna Woods area and "North Fork" ($500), which brings its landing and camp.
- [ ] **Forest and conifers** (restart the game): `/tp hanna`, then go up the logging line. The high ground round both districts has Trees land cover again (above 2,250 m). The valley cottonwoods (beeches) should thin out above about 2,150 m, with firs and pines taking over above about 2,300 m; there should be no conifers below 2,150 m. If no conifers show up high, look for the Fir prefabs in the log's "Profile trees:" line. Say whether the woods read as woods.
- [ ] **40 dam** (new game, before any branch is built): `/tp moonlake`, then walk up to the dam. The camp is there, and so is the dam: riprap stone on the lake face above the water, a gravel crest road with timber guard rails, and a concrete spillway down the cut at the west end, with the crest road crossing its head on a timber bridge. A concrete gate tower with a little gatehouse stands in the lake, reached by a footbridge from the crest, and an outlet house sits at the downstream toe with its pipe into the pool. Check that nothing floats or sinks: the model follows the ground to within about 0.2 m, so look closely at the riprap's edges, the spillway walls and the footbridge's bents.
- [ ] **Mills as Whittier** (needs the Progression change from the other session): with the Mountain Home and Tabiona branches built but no logging, there is no sawmill track, mill or mill buildings at Mountain Home or Hanna, and no lumber traffic. Completing "Moraine Spur" or "Hanna Draw" builds the mill track and brings the mill and its buildings. The mill then ships lumber only after log cars loaded at the landings are set out on its track (no lumber, and no supply orders, before that).
