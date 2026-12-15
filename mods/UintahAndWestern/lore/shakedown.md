# Beta shakedown script

A walk through a new U&W Company game, in the order you'd come to things. Results go in [`beta-punchlist.md`](beta-punchlist.md), "Check in game". Written 2026-12-14; ticks below are from that first run.

**Before you start:** restart the game whenever a DLL changed (U&W or Narrow Gauge). The log is `%USERPROFILE%\AppData\LocalLow\Giraffe Lab LLC\Railroader\Player.log`.

## 1. New Game menu
- [x] U&W picked: "Copper Boom Start", our Company blurb ("branches, sidings" order fixed 2026-12-14).
- [x] Another map: "East Whittier Start" and the flood blurb come back.
- [x] Start a **new Company game** (old saves are step 7).

## 2. Myton, the first five minutes
- [x] Spawn on the HQ depot platform; weather clear, staying clear till about 08:30.
- [x] Log (**clean** on the first two loads, except a harmless `Failed to find setup: ewh-steam` on loading a save, punchlist): no load errors; **"Scenery cars: 15 of 15"**; no "Wearing the starting fleet failed".
- [x] Engine terminal: good Gn-24 and An-17 on the ready track, other An-17 in stall 1, worn Gn-24 in the back shop; handbrakes on, visibly worn.
- [x] MoW track 2: work coach and four gondolas. A gondola's Operations tab has a **Home Fleet** section (**there**, second run; scroll down to it, punchlist item 25) with **Hold** ticked (not yet seen).
- [x] Balance $38,640.
- [x] Hidden at the start: branches, siding extensions, milestone sidings, coal mine spur.
- [x] The four doubling sidings: switches and carve.
- [x] `/weather forecast` (clear).

## 3. Wellington: Home Fleet's first run
- [x] Yard 1: ten boxcars, two flats. Yard 2: two covered hoppers, three hoppers (first run; a new game now has two boxcars there instead, and the Myton elevator loads boxcars). Worn, braked.
- [x] Enginehouse track 2: the Gn-16.
- [X] Rio Grande cars on the docks' standard-gauge stubs (3 boxcars general, 2 tanks liquid, 4 hoppers coal) and on the smelter siding (4 hoppers, 2 boxcars, not overlapping). On the rails, braked.
- [X] The General Transfer Dock, Bulk Transload and Livestock Transfer show as industries. Nothing spawns at the interchange.
- [X] Purchases (a waybill reads "General Transfer Dock to <seller>"): rails, ties, cement at the general dock; ballast and coal at the bulk dock; diesel at the liquid dock.
- [x] First interchange service: the console says how many cars were assigned and how many orders wait (**ran** 2026-12-14: 15 assigned, 20 waiting; punchlist 31).
- [ ] **Inbound:** a free boxcar waybilled to the general dock, filled there, then waybilled on full to a consignee (Myton mill, a freight house).
- [ ] **Outbound:** gilsonite or wool from up the line waybilled to the general dock and paid on unloading; Tavaputs coal to the bulk dock.
- [ ] **Purchases stay put:** tower coal bought at the bulk dock gets no home-fleet waybill and waits for you.
- [ ] A load filled at the bulk dock never goes to the bulk dock's own unloader.
- [ ] If cars ignore orders: check General Waybilling's auto-waybills on them (a car with one isn't free).
- [ ] Town: Front Street (street nearer the tracks, row fronts on it); 300 North where the creek bends, no barn, nothing in the water.
- [ ] **Slag bank (2 ft):** no tan dirt by the track, ties just proud of the slag, cinder shoulder, smooth toe; log says NoRoadbed 14 segments, 2 switches.

## 4. Main line, Wellington to Myton
- [ ] Trestles over open ground, no fill or float (worst old spots: main km 42.6, Vernal Sub km 48.2, `vu` km 60.5 and 74.9).
- [ ] Stations: passengers at the ten stations; the depot with no components accepted.
- [ ] Wells Draw: house track, pens and wool house, nothing floating on the slope.
- [ ] Gilsonite: house track, industry, contract; Gilsonite (sacked) loads a boxcar.
- [ ] A creek confluence or two: no square ends or trenches.

## 5. Myton to Vernal and Dyer
- [ ] Roosevelt and Fort Duchesne: house tracks, industries, contracts.
- [ ] Vernal: Ashley Valley Farm Supply, Vernal Freight House on the house track, the coal unloader at the tower.
- [ ] Grasshopper Flat tie camp: the single-ended house track's switch and stub end, a flatcar loading ties, the camp on its slope.
- [ ] Dyer: mill top without the tram deck, bullwheel and rope; the 2 ft mine line from the portal to the crusher head house floor, ties without ballast.

## 6. Milestones
Console: `/progression list`, then `/progression advance <id>` (prerequisites first).
- [ ] `uw-tabiona-1`, `uw-mtnhome-1`, `uw-mtnhome-2`.
- [ ] Mountain Home – Moon Lake: the depot at the platform and the dam camp along its road; Moon Lake water (no seams where the ribbons overlap, no folds at bends, clean shore, creeks running in).
- [ ] A few `uw-sd-*` sidings and their carve.
- [ ] Minnie Maud Siding: the pens appear. Myton – Theodore: Theodore's house track and industries appear.
- [ ] One the slow way, with MoW building it: `uw-coal-mine`; if there's time, a branch stage (how long 25–47 km takes).

## 7. Map and odds
- [ ] Map labels: shown, right way up, readable at both zoom ends, moving with the map.
- [ ] Kitbash disabled, new game: cars left out, their price added to the balance, the console note.
- [ ] An old save: what it does with new track and renamed milestones.
