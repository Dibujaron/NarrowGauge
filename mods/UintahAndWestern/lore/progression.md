# Progression and industry scale

Status: first draft, 2026-12-07. Owner: the worldbuilding session. Story: [`premise.md`](premise.md). Lines: [`nine-mile-route.md`](nine-mile-route.md), [`branches.md`](branches.md).

The U&W has to work as a game as well as a history: the player should grow the road from a small, run-down operation into a busy one. This doc holds the two systems that do that. **Contracts** set how much traffic an industry offers. **Milestones** set what is built.

## How the game does it (checked 2026-12-07)

From the decompiled game (`Railroader.dll`, MoW experimental branch):

- **Contracts.** An industry with `usesContract` offers traffic at a share of its listed rates, set by the contract tier the player signs (`ContractExtensions.NumbersForTier`):

  | Tier | T1 | T2 | T3 | T4 | T5 |
  |---|---|---|---|---|---|
  | Share of listed rates | 12.5% | 25% | 50% | 75% | 100% |

  So a map's listed rates (`productionRate`, `storageConsumptionRate`, the formula's `unitsPerDay`) are its **T5**. Storage is not scaled.
- **MoW milestones (re-checked 2026-12-12, same decompile build as the MoW update).** There are now three kinds, all under `Game.Progression`:
  - `TrackConstructionMilestone`: the player pays, its `constructTrackGroups` are set to *unconstructed*, and MoW equipment builds them segment by segment (`TrackConditionController`). The milestone tracks metres built and completes when every segment is `Complete`. Its panel lists "materials still needed". **This is the one for our sidings and branches.**
  - `TrackActivationMilestone`: instant. Pay, and existing track groups become available.
  - `DeliveryMilestone`: the old model, with deliveries to a site.
  - **Base-game prices** (read from the scene, `level5`, 2026-12-12). Cheap: the real cost is the materials the MoW crews use.

    | Kind | Examples | Cost |
    |---|---|---|
    | Spur extension, wye, water column, storage tracks | Connelly Creek extensions (1–1.1 mi), Alarka Jct wye, Dillsboro storage tracks | $250 |
    | Diesel fuelling stand | East Whittier, Andrews | $350 |
    | Small yard, logging extension, wye and interchange | Dillsboro yard, Walker extension (1.2 mi), McClain | $500 |
    | Branch, line section | Alarka Branch, Almond – Wesser (3.9 mi), Wesser – Nantahala (6.6 mi), Rock Products | $750 |
    | Long line section | Nantahala – Andrews (12.7 mi, over the 4.6% grade) | $1,000 |
    | Main-line extension with a big bridge | Bryson – Alarka Jct (7 mi), Alarka Jct – Almond (6.7 mi, over Fontana Lake) | $1,500 |
    | Engine service, signals | McClain engine shed $2,500; signal sections $2,500–4,500; Dillsboro engine service, CTC | up to $10,000 |

    U&W follows this: branch stages $1,000–1,500 (author, 2026-12-12).
  - Every milestone may also enable `MapFeature`s on start or completion, and disable them on completion. A feature can enable track groups, **`mapObjectsEnableOnUnlock` (Map.json object keys, so our scenery)**, areas, industries and industry components.
- **How they're found.** Everything is a plain MonoBehaviour. `ProgressionManager` collects `Progression` children; `Progression.Configure` collects `Milestone` children; `MapFeatureManager.Awake` collects `MapFeature` children. `SetupDescriptor` (money, spawn point, car placements with load and style, track class per group, initial track wear, initial industry storage) is found by `FindObjectsByType` and matched on its id. So a plugin can add these objects at load time, **before** those `Awake`/`Configure` calls run.
- **Custom maps get no choice.** `NewGameMenu.GetMapOptions` is hardcoded: every map offers only "East Whittier Start", progression `ewh`, setup `ewh-steam`.
- **Company game on U&W (tested 2026-12-12).** U&W loads with no map layers, so the base game's progression objects aren't in the scene: the log has `RR-546 Couldn't find progression ewh` and `Failed to find setup: ewh-steam`. The game runs on without them: no milestones, no opening money or cars, all track open. The spawn comes from Map.json `spawns`: highest `priority`, then the alphabetically first key, which was Altamont until Myton got `"priority": 1`. **So there is nothing of the base game's to suppress.** A plugin that adds a `Progression` with id `ewh` and a `SetupDescriptor` with id `ewh-steam` would be picked up as they are, without patching the menu. A U&W-named start would need a menu patch.
- **Milestones (older notes).** A `Milestone` takes deliveries (e.g. ties, rails, ballast to a `ProgressionIndustryComponent` "site", like the base map's *Alarka Jct Site*) and, when complete, unlocks `MapFeature`s. A feature can enable **track groups**, map objects, whole areas, single industries or single industry components. In the base game these are Unity objects in the scene, **not data in `Map.json`**. A custom map can't declare them in JSON on this build. U&W already ships a C# plugin, so we can build them at load time, but that is a project of its own and not yet tried.

## Industry scale

**Rule: at T5, a U&W industry ships about half as many cars per day as its base-game equivalent** (author, 2026-12-07: "our T5 ≈ base T3"). Our trains are shorter and the base game gets dense. We do this by **listing lower rates**; the game's tier percentages are untouched.

- **Measure in cars, not pounds.** Rates are in pounds per day, so the car counts depend on car capacity. Kitbash's 3 ft freight cars currently keep their stock capacities (boxcars 60–80k lb; the 80-ton ore hopper `hma-hopper-u18` 154k; the 36 ft 2-bay coal hopper `hm-hopper02` 100k; covered hopper 154k; flat 80k; gondolas 80–100k; log car 49.5k). A D&RG 3 ft car of the 1890s was rated about 25 tons (the Colorado Railroad Museum's 1898 stock car), so the ore hopper carries about three times what a real 3 ft car would, the coal hopper about twice, the boxcars a little over one and a half times. If capacities are ever cut, the rates below must be cut with them to keep the car counts.
- **Floor: at least one car a week at T1** (author, 2026-12-07). Since T1 is 12.5%, that means **at least 8 cars a week at T5**: about 91,000 lb/day for an 80k boxcar, 114,000 lb/day for a 100k hopper. Small industries get the floor even where half the base rate would be lower.

### First cut

Base rates are from the base map (`nc-bryson-terrain/Data/Map.json`). Car counts use an 80k boxcar, the 154k ore hopper for copper ore (Kitbash's `hma-hopper-u18-n3`, the 3 ft version of the game's 80-ton ore hopper) and the 100k 2-bay hopper for coal. `rr/copper-ore` accepts any `HM*` car, so the 2-bay hopper can carry ore too; `rr/coal` takes `HM` and `HT`.

| Industry | Load | Base equivalent | Base rate /day | **U&W T5 /day** | T5 cars/day | T1 cars/week |
|---|---|---|---|---|---|---|
| **Dyer mine and concentrator** | `rr/copper-ore` out | Alarka Copper M1 + M2 | 1,800,000 | **4,600,000** (exception, see below) | 30 ore hoppers | 26 |
| | `rr/mining-supplies` in | Alarka Copper M1 + M2 | 140,000 | **91,000** (floor) | 1.1 | 1 |
| **Wellington smelter** | `rr/copper-ore` in | (sink for the mine) | | **4,600,000** | 30 ore hoppers | 26 |
| **Myton flour mill and elevator** | `rr/grain` out | Tatham Grain & Seed | 400,000 | **200,000** | 2.5 | 2.2 |
| | `rr/farming-supplies` in | Tatham Grain & Seed | 100,000 | **91,000** (floor) | 1.1 | 1 |
| **Minnie Maud stock pens** (on the Minnie Maud milestone siding) | `dibujaron/uw-livestock` out (boxcars for now) | none | | **91,000** (floor) | 1.1 | 1 |
| **Myton lumber and coal** | `rr/coal` in | Bryson Lumber Coal & Supply | 265,000 | **133,000** | 1.3 hoppers | 1.2 |
| | `rr/lumber-dimensional` in | Bryson Lumber Coal & Supply | 90,000 | **91,000** (floor) | 1.1 | 1 |
| **Nine Mile gravel pit** | `rr/ballast` out | Rock Products (Dillsboro) | 1,500,000 | **750,000** | 7.5 hoppers | 6.5 |
| **Tavaputs No. 2** (Soldier Creek coal mine, milestone) | `rr/coal` out | none (the base map has no coal mine) | | **400,000** | 4 hoppers | 3.5 |
| Tavaputs No. 2 (milestone) | `rr/mining-supplies` in | Dyer's supply house, scaled down | | **40,000** | 1 boxcar every 2–3 days | |
| **Vernal farm supply** | `rr/farming-machinery` in | Ela Farm Supply | 40,000 | **91,000** (floor) | 1.1 | 1 |
| | `rr/farming-supplies` in | Ela Farm Supply | 200,000 | **100,000** | 1.25 | 1.1 |
| **Black Dragon Asphaltum Co.** (Gilsonite Draw) | `dibujaron/uw-gilsonite` out (sacked, boxcars) | none | | **91,000** (floor) | 1.1 | 1 |
| | `rr/mining-supplies` in | Tavaputs No. 2's supply house | | **40,000** | 1 boxcar every 2 days | |
| **Uintah Wool Growers' Assn.** (Roosevelt) | `dibujaron/uw-wool` out (sacked, boxcars) | none | | **91,000** (floor) | 1.1 | 1 |
| | `rr/hides` out | none | | **45,500** | 0.6 | 0.5 |
| **Etcheverry Shearing Corrals** (Wells Draw) (Gate plateau) | `dibujaron/uw-wool` out | none | | **91,000** (floor) | 1.1 | 1 |
| | `dibujaron/uw-livestock` out (sheep) | none | | **91,000** (floor) | 1.1 | 1 |
| **Hanna Lumber Co.**, **Rhoades Lumber Co.** (Mountain Home) (each, with its branch stage) | `rr/lumber-dimensional` out | a base-game sawmill, halved | | **182,000** | 2.3 | 2 |
| | `rr/boxcar-generic` in (supplies) | | | **91,000** (floor) | 1.1 | 1 |
| **Fort Duchesne Quartermaster** (post and agency) | `rr/boxcar-generic` in (stores) | none | | **91,000** (floor) | 1.1 | 1 |
| | `rr/farming-supplies` in (forage) | none | | **91,000** (floor) | 1.1 | 1 |
| | `rr/coal` in | Myton lumber and coal, scaled down | | **100,000** | 1 hopper | 0.9 |
| Roosevelt Freight House | team track, as Vernal's | | | | | |

**Dyer is the exception to the half-scale rule** (author, 2026-12-07): it is the road's reason to exist. At T5 it should fill **two, maybe three ore trains a day of 12–15 cars**. Thirty ore hoppers a day is two 15-car trains; 45 would be three. That is about 2.5× the base game's Alarka Copper M1 + M2 in pounds, but the game's ore hopper carries about three times what a real 3 ft car did. A real 3 ft road would move the same 40 or so carloads with cars of about 25 tons, about 1,000 tons of ore a day, a plausible output for a mid-sized copper camp of the 1900s (order of magnitude, not checked). At T1 it is about 4 cars a day: a short ore train every few days, which suits the start.

Each ore train runs about 240 km, Dyer to Wellington, and the empties come back the same way, with helpers once the player has built them (see [no helpers at the start](#no-helpers-at-the-start-author-2026-12-08)). Game time runs 1:1 and a game day can be up to 24 real hours (author, 2026-12-07), so three trains a day is a busy but playable schedule: at about 25 km/h a one-way run takes most of a working day, so each train set does about one round trip a day and three or four sets circulate. Interchanges and engine-service facilities don't use contracts and aren't scaled.

Open: stock traffic is seasonal in reality (fall shipping); the game has no seasons, so for now it is flat.

## Milestones: building the road back up

### The idea (author, 2026-12-07, a sketch)

The player starts with the main line open but bare: **no passing sidings, or only one**, and the branches unbuilt, except perhaps one, probably the copper branch. **Each passing siding is its own buildable milestone.** The feel: the old management never invested in the road and it is in bad shape, but now it's yours, and the copper mine has just hit it big.

### How it fits the lore

The timeline already has most of this:

- **The lean 1890s** ([premise](premise.md#the-rebuild-program)): army and agency freight and little else, a road that made do with nothing.
- **1901: the D&RG takes control of the RGW (real), and with it the road.** The new owners look at their little Utah subsidiary and find it run down.
- **~1902–04: copper.** Mount Royal reopens Dyer, and the branch goes in.
- **1905: the reservation opens (real).** The farm lines (the River Branch, the Mountain Home Branch) *can't* exist before this: the land was reservation. They are natural later milestones with a real date behind them.

So a natural start is **about 1903**. As in Railroader generally, there is no strong "you": **the protagonist is the company**. The story is the road's: neglected through the 1890s, it gets a **new president sent over from the D&RG** after the 1901 takeover, and copper gives it the money to rebuild. The road stays a fairly independent subsidiary with its own name, charter and habits (author, 2026-12-07); the parent supplies the president and the capital, not the day-to-day running.

**Why there are no sidings:** the old management **lifted the sidings to patch the main line**, robbing rail and ties to keep the main running. Their roadbed is still there. In game, each milestone site can show the old siding grade, so the player sees where the next siding goes.

### Starting state (proposal)

| | At the start (~1903) | Milestones |
|---|---|---|
| Main line Wellington – Myton | Open, worn | One milestone per passing siding |
| Sidings | **The minimum to work the line** (author, 2026-12-09): a **short** siding at the foot and the top of each climb, for doubling (foot of Soldier Creek, Soldier Creek summit, Dutch, Gate Summit), plus the terminal tracks at Wellington, Myton, Vernal and Dyer. Sized for the start's short trains, not the final ones | Every other siding in the [siding list](nine-mile-route.md#stations-and-sidings-first-cut), one at a time, **in the order the player chooses**; then **extensions** of the short ones (see below) |
| Water stops | **Working** (author, 2026-12-08): it is a working railroad, if barely. The old tanks are worn but hold water | Not a milestone; more tanks only if a new siding or helper station needs one |
| Soldier Creek coal mine | Not built | A milestone, "Tavaputs No. 2 Mine" ($750; [`coalmine/`](coalmine/README.md)): a gravity tipple at the km 29 horseshoe, close to the main where the seam crosses it (author, 2026-12-12; was 1–3 km): tipple track, loads track and supplies track (layout v2, 2026-12-13). Then basin coal can come from the road's own mine instead of over the Wellington dock ([route](nine-mile-route.md#more-along-the-line-options)) |
| Helpers | **None.** Every train is what one engine can lift | Helper stations (foot of Soldier Creek, Dutch, the summits) are milestones like the sidings |
| Vernal Subdivision, Myton – Vernal – Dyer | **Open** (author, 2026-12-07): to Vernal since ~1897–1900, on to Dyer just finished; no contracts signed: the player signs each when ready, at any tier their reputation allows (author, 2026-12-13: "don't start with any contract at all") | Sidings, the plateau water stops |
| River Branch | Not built | After "1905": to Theodore first, then on to Tabiona and Hanna (Hanna sawmill) |
| Mountain Home Branch to Mountain Home and Moon Lake | Not built | After "1905": the homestead boom wants lumber. Mountain Home sawmill opens with it |
| Grade relocations | Not built | Late milestones, if the final line has any (the lore's 1920s bypasses; ruling grade 3% or 4% not yet settled, 2026-12-08) |

### No helpers at the start (author, 2026-12-08)

The road doesn't start with helpers. A thin, run-down road might not keep any, and the old management certainly didn't. The main line starts with **only the sidings it needs to run at all**: short ones at the foot and top of each climb, so a train can double the hill (author, 2026-12-09). The player decides which of the rest to build. (A 2026-12-08 draft had no sidings at all; an earlier one opened with full helper bases.)

This works because the start is light, if the player starts light: Dyer at T1 is about 4 cars a day (above). One engine with a short train, and one train at a time on each district, needs no meets and no helper. Each siding milestone then fixes a real problem, and the order is up to the player:

- a **meet siding** lets two trains run on a district at once;
- **doubling** works from the start, on the short sidings at the foot and the top: take half up, set it out, go back for the rest. Without a siding at the top the first half would have nowhere to wait clear of the main, and the engine couldn't get round it;
- a **siding extension** lets longer trains double, or meet;
- a **helper station** (siding, water, wye or tail track at the foot and the top) lets trains run at full length. This is the late, expensive one.

Any later grade relocation pays off in the same terms: fewer helpers, or none.

### Short sidings first, extended later (author, 2026-12-09)

Starting sidings should be sized for the start's trains: a long siding with a tiny train on it looks wrong. A starting train is an engine and 4–6 cars, so about 80–100 m; a siding of about 120–150 m holds it, or half a doubled train. The late trains (12–15 cars, perhaps with a helper) want 250–350 m.

Extending a siding normally means moving its far switch, which means **removing track**. Milestones so far only *add* track (they enable track groups); whether a `MapFeature` can also disable a group is untested. Ways round it:

- **Mid-length crossover (preferred).** Build the short siding with its final layout in mind. Its far end joins the main through a crossover, with a short stub past it on the siding side. The extension continues from that stub to a new switch farther on. Nothing is taken out: the old connection stays as a crossover in the middle of the long siding, which real roads also built, and which lets two short trains, or a train and a cut of cars, use one siding.
- **Tandem sidings.** Add a second short siding end to end with the first instead of extending it.
- **Disable the old switch**, if the game allows it. Test this along with the other milestone tests.

### Starting fleet (author, 2026-12-12)

Old, small, worn power: a well-built road that hasn't been looked after. All from the Kitbash roster, one generation (the An-17 and Gn-24 look like family). **No branch lines at the start**; the main line and the Vernal Subdivision to Dyer only.

| Engine | Count | Job |
|---|---|---|
| Gn-16 (2-6-2) | 1 | Switcher (Wellington, the interchange) |
| Gn-24 (2-6-0) | 2 | Road freight; double every hill. One also switches Myton between runs |
| An-17 (4-4-0) | 2 | Mixed and passenger: the daily mixed over the mountain, Myton – Vernal |

**Work train** (author, 2026-12-12): the short work coach (Kitbash's 42 ft `mwx-pullman-lw-wood-19xx-n3`) and four 3 ft gondolas (`gb-gondola3-n3`) for ties, rail and ballast. The game has no MoW-specific gondola: any gondola is a MoW car if it carries materials. Starts on Myton MoW track 2.

**Freight cars** (2026-12-14, with the home fleet below): the company owns its freight cars, since nothing spawns at the interchange. Twelve boxcars (Kitbash 35 ft and 36 ft), two flats and three hoppers (no covered hoppers: a 1930s car; grain goes in boxcars, as it did then; author, 2026-12-14), worn like the rest, in Wellington Yards 1 and 2 beside the docks. The work train's four gondolas are **held** (never given home-fleet orders). More cars are bought in the equipment window as traffic grows: a full order book with no cars is the sign to buy.

**Where the fleet starts** (author, 2026-12-12): at the engine terminal, not in the yard. Myton: the good Gn-24 and An-17 on the ready track; the other An-17 in roundhouse stall 1; the worst-kept Gn-24 already in the back shop. The Gn-16 on the Wellington engine service track. Handbrakes on everything (the game's setup places cuts without them). The player spawns on the platform of the reserved headquarters depot. Opening money $38,640.

**Each car worn to its own degree** (author, 2026-12-12), set in `src/Progression.cs` (`Wear`): one Gn-24 kept up and not yet due for overhaul, the other run hard and two intervals over; the good An-17 just due, the other half an interval past; the Wellington Gn-16 long neglected (repairs top out at 70%); the work cars middling to poor.

**The ladder, bought later:** Cn-25 (first real freight engine, eight drivers) → Pn-18 → Kn-35 (big road freight) → Ln-27 (slow, heavy mountain engine) → beyond Kitbash (GN M-2, White Pass diesels). The **Pn-18 is the An-17's successor**: same niche, bought when passenger trains outgrow a 4-4-0. That needs passenger traffic that grows, mostly from the branch-line milestones (River Branch towns) and the Vernal Subdivision. Check in game that it really beats the An-17 (same two coaches, flat and 3%); if not, give it a modest bump in its definition.

**Superheated Pn-18 (author, 2026-12-12, an idea).** It probably needs a boost; ideally it keeps its name. The story: the road bought it superheated, or superheated it in the shop. Real superheaters gave roughly 15–25% more power **at speed**, with little change in starting tractive effort, which is exactly the "keeps time with a longer train" niche. In game terms: more steam or power at speed, not more pull at a standstill. "Pns-18" would be a funny name if it ever needs one. The change belongs in Kitbash's `Data.rl` (the mod session's file), as a definition tweak like the An-17's `weightOnDrivers`; it applies to every map, so agree it there first.

**Condition, not wrecks.** The setup's `wreck` flag derails the cars (derailment 0.5, condition 0.7, tender emptied), so no wrecks. Instead the plugin sets car properties after placing them (decompile, 2026-12-12):
- **condition** (`PropertyChange.Control.Condition`, 0–1; shows as wear on the model and raises wear and oil use per mile): about 0.6–0.8, varied per engine.
- **Slightly overdue for overhaul**: the repair cap drops 10% for each full `OverhaulMiles` interval since the last overhaul (`RepairTrack.RepairCapForKilometersSinceOverhaul`, at most −50%). Set the service odometer (`_odosvc`, km) a little past one interval beyond `_lastOverhaul`, so repairs top out at 90% until the engine is overhauled. `OverhaulMiles` is a player setting, so set it relative to that.
- `oiled` below 1 and low coal and water, through the setup itself.

**How much can one engine lift?** Rough figures, real-world rules of thumb (grade 20 lb/ton per 1%, about 5 lb/ton rolling for narrow gauge, curves compensated), at near-rated tractive effort at walking speed. In practice ratings were set a little lower so a train could restart on the grade.

| Engine | Engine + tender | Trailing tons, 4% | 3% | Loaded 3 ft cars (~33 t), 4% | 3% |
|---|---|---|---|---|---|
| ~18,000 lb TE (a 1903 Mogul or small Consolidation) | ~75 t | ~135 t | ~200 t | ~4 | ~6 |
| ~35,000 lb TE (the late-1920s Kn-35) | ~130 t | ~280 t | ~410 t | ~8 | ~12 |

The ruling grade is not settled: the route optimizer is trying 3%, and it may end at 4% (author, 2026-12-08). On 3% a big Mikado takes a 12-car train alone, which is the case for skipping helpers; on 4% it is about 8. A 1903 engine takes about 6 on 3%, about 4 on 4%. These are real-car figures; the game's ore hopper carries about three times a real 3 ft car, so check in game with a test train before settling ratings.

**Which way the heavy trains climb:** both steep sides face the interchange ([route](nine-mile-route.md); confirmed by the author 2026-12-08), so outbound ore mostly runs downhill and goes down the steep sides under brakes. The trains that need doubling or helpers are the **inbound** ones: Carbon County coal, merchandise, and the strings of empty ore cars. The empties are light (~8 t a car), so coal is what sets the rating. On the Vernal Subdivision the loads come down the Uinta front and the empties climb it.

Station kilometres past km 61 are provisional: the mainline session is still choosing the Gate Canyon line (2026-12-07).

## Wellington transfer docks (home fleet, 2026-12-14)

The author chose the **home fleet** (Narrow Gauge README, "Home fleet"; decision D20) for the beta: nothing spawns at the Wellington interchange. Industry orders go to it as before, and the player's own free cars fill them. Loads cross to and from the Rio Grande at the transfer docks (`lore/wellington/industries.json`):

| Dock | In (loader: orders your empties, fills them, sends them on full) | Out (unloader: orders loads from the line) |
|---|---|---|
| General transfer dock | merchandise, building supplies, farm supplies and machinery, mining supplies, parts | merchandise, grain, gilsonite, wool, hides, lumber, ties |
| Liquid transfer | diesel fuel (company purchase only; no line industry takes tank-car loads yet) | |
| Bulk transload (coal, ballast) | Carbon County coal for the dealers (Myton, Fort Duchesne), and company coal for the towers | the line's own coal (Tavaputs No. 2), ballast and concrete (Nine Mile) |
| Livestock transfer | | livestock and sheep |

**Rates, first cut:** the dock gang is fast (cars filled or emptied at 1,500,000 lb/day, about an hour a boxcar, as the base map's Rock Products; 400,000 until 2026-12-14, when a boxcar took four hours) and the docks never run dry or full: loaders make 1,000,000 lb/day (so production never holds a car up) and store about one car's worth (80,000 lb; coal 120,000), so each asks for one car at a time (2026-12-14, after the first service took every free boxcar; Narrow Gauge also sends an empty to a loader only while someone has ordered its load); unloaders take 1,000,000 lb/day. So the line's own industries and the fleet set the pace, not the docks. **No lumber comes in:** the line makes its own (Grasshopper Flat from the start, the sawmills later), so the dealers and team tracks are served from there.

**Pay:** a load is paid by the industry that unloads it, by distance from where it was loaded (the game's captive-service payment): inbound loads by the line's consignees, outbound by the dock. Empties pay nothing (2026-12-14): your own car to your own dock earns nothing, and so worn cars draw no condition fine.

**Two rules in Narrow Gauge 0.9.3** (`HomeFleet.ShipsOn`): a load the company bought for itself (an interchange purchase or an industry seller: coal for the towers, ballast and ties) is never handed to an order; and no load goes back into the industry that loaded it (the bulk dock both brings coal in and ships the line's coal out).

## Repairs (2026-12-14)

The author: engine repair at Myton and Wellington. As the base map's engine services (a `RepairTrack` and a repair-parts unloader on the same tracks; parts bought from a locomotive works at the interchange):

- **Myton Shops** (`lore/myton/industries.json`): the back shop, the three roundhouse stalls and the two car shop tracks. **Overhauls** here; Myton is the road's shop town. Parts unload on the back shop and car shop tracks (400,000 lb).
- **Wellington Enginehouse** (`lore/wellington/industries.json`): the last ~40 m of the engine service track and enginehouse track 2. Running repairs only, no overhauls (as the base map's McClain). Parts on track 2 (200,000 lb). The enginehouse itself is not built yet (punchlist item 26).
- **Repair parts** are bought from **Ewing Locomotive Works** at the Wellington interchange, on the general transfer dock (ledger: repair supplies). Under the home fleet a bought load stays put until the player moves it.

## Open

- [x] The line to Dyer: open at the start (author, 2026-12-07).
- [x] Who the player is: nobody in particular; the company is the protagonist. A new president from the D&RG marks the turn (author, 2026-12-07).
- [ ] Does the parent ever sell? The premise says "never sells"; that came from Claude's reading of "a subsidiary from the start" and isn't firmly the author's. Open.
- [ ] Building milestones in our C# plugin: test whether a `Progression` with `Milestone`s and `MapFeature`s can be built at load time for a custom map. Also test whether a `MapFeature` can *disable* a track group (for siding extensions).
- [x] Ballast: a gravel pit in **Nine Mile Canyon**, between the two climbs (author, 2026-12-08; was at the foot of Soldier Creek, 2026-12-07); no tie plant. See [`nine-mile-route.md`](nine-mile-route.md#settlements-and-line-side-industry).
- [x] Main-line settlements: **Minnie Maud** and **Harper**, plus a station at **Gilsonite** (author, 2026-12-07).
- [x] Move the stockyard from Myton to Minnie Maud? Yes (2026-12-13): the Minnie Maud stock pens, with the Minnie Maud Siding milestone; plus the Wells Draw shearing pens. Myton keeps none.
- [ ] Rates for the industries not yet listed (Fort Duchesne, wool and hides, Roosevelt and Gilsonite set 2026-12-13; the Wellington docks 2026-12-14, above): the log loaders (once the logging branches exist), the plateau tie camp. Theodore and the sawmills set 2026-12-13 (Theodore's mill at the floor, as Vernal's farm supply).
