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

Base rates are from the base map (`nc-bryson-terrain/Data/Map.json`). Car counts use an 80k boxcar, the 40k ore gondola for copper ore (Kitbash's `gb-gondola3-ore-n3`, the 35 ft wooden gondola rated for 20 tons of ore, car type `GBO`; since 2026-12-20, below) and the 100k 2-bay hopper for coal. Dyer and the smelter take only the ore gondola (`GBO`); `rr/coal` takes `HM` and `HT`.

**Ore gondolas, not ore hoppers** (author, 2026-12-20, playthrough 1: "Ore cars are too heavy and too big! Best solution: 35ft gondolas for early ore cars"). Until then the ore car was the game's 80-ton ore hopper narrowed (`hma-hopper-u18-n3`, 154,000 lb of ore, 115 tons loaded), and a Gn-24 couldn't lift four of them up the reverse grade below Grasshopper Flat. The ore gondola is 15,000 lb empty and 40,000 lb of ore, 27.5 tons loaded, close to a real 3 ft car of the 1900s. The mine and smelter rates were cut with it to keep the car counts (1,200,000 lb/day at T5, was 4,600,000). **Reweighted 2026-12-21** (Kitbash 0.8.0, author's decision): the car is now the "Drop-bottom Gondola, 35 ft", 40,000 lb empty and 78,500 lb of ore, about 59 tons loaded, the plain gondola's gross. The rates doubled to keep the car counts (author: "keep the car counts"): 2,400,000 lb/day at T5, twice the ore. A Gn-24 takes about four loads over the main line's 3% pitches, so the ore trains are four cars.

| Industry | Load | Base equivalent | Base rate /day | **U&W T5 /day** | T5 cars/day | T1 cars/week |
|---|---|---|---|---|---|---|
| **Dyer mine and concentrator** | `rr/copper-ore` out | Alarka Copper M1 + M2 | 1,800,000 | **2,400,000** (exception, see below; 1,200,000 for the 40,000 lb gondola on 2026-12-20, 4,600,000 for the hoppers before) | 30 ore gondolas | 26 |
| | `rr/mining-supplies` in | Alarka Copper M1 + M2 | 140,000 | **91,000** (floor) | 1.1 | 1 |
| **Wellington smelter** (Mount Royal Smelter; holds the contract, from L1) | `rr/copper-ore` in | (sink for the mine) | | **2,400,000** | 30 ore gondolas | 26 |
| **Myton Mill & Elevator** (Bridgeton Roller Mills until 2026-12-20) | `rr/grain` out | Tatham Grain & Seed | 400,000 | **200,000** | 2.5 | 2.2 |
| | `rr/farming-supplies` in | Tatham Grain & Seed | 100,000 | **91,000** (floor) | 1.1 | 1 |
| **Minnie Maud stock pens** (on the Minnie Maud milestone siding) | `dibujaron/uw-livestock` out (stock cars or boxcars) | none | | **91,000** (floor) | 1.1 | 1 |
| **Myton Stockyard** (2026-12-20, playthrough 1: "Myton elevator and stockyard not set up as industries") | `dibujaron/uw-livestock` out (stock cars or boxcars) | none | | **91,000** (floor) | 1.1 | 1 |
| **Myton lumber and coal** | `rr/coal` in | Bryson Lumber Coal & Supply | 265,000 | **133,000** | 1.3 hoppers | 1.2 |
| | `rr/lumber-dimensional` in | Bryson Lumber Coal & Supply | 90,000 | **91,000** (floor) | 1.1 | 1 |
| **Nine Mile gravel pit** | `rr/ballast` out | Rock Products (Dillsboro) | 1,500,000 | **750,000** | 7.5 hoppers | 6.5 |
| **Tavaputs No. 2** (Soldier Creek coal mine, milestone) | `rr/coal` out | none (the base map has no coal mine) | | **1,200,000** (tripled 2026-12-28, author: "It should be a big traffic source"; was 400,000. Half of Dyer, which stays the biggest) | 12 hoppers | 10.5 |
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

**Dyer is the exception to the half-scale rule** (author, 2026-12-07): it is the road's reason to exist. At T5 it should fill **two, maybe three ore trains a day of 12–15 cars**. Thirty ore cars a day is two 15-car trains; 45 would be three. With the 20-ton ore gondola (2026-12-20) that is 600 tons of ore a day at T5, two-thirds of the base game's Alarka Copper M1 + M2 in pounds; with the 77-ton hoppers it had been about 2.5× it. A real 3 ft road would move 40 or so carloads with cars of about 25 tons, about 1,000 tons of ore a day, a plausible output for a mid-sized copper camp of the 1900s (order of magnitude, not checked). At T1 it is about 4 cars a day: a short ore train every few days, which suits the start.

Each ore train runs about 240 km, Dyer to Wellington, and the empties come back the same way, with helpers once the player has built them (see [no helpers at the start](#no-helpers-at-the-start-author-2026-12-08)). Game time runs 1:1 and a game day can be up to 24 real hours (author, 2026-12-07), so three trains a day is a busy but playable schedule: at about 25 km/h a one-way run takes most of a working day, so each train set does about one round trip a day and three or four sets circulate. Interchanges and engine-service facilities don't use contracts and aren't scaled.

Open: stock traffic is seasonal in reality (fall shipping); the game has no seasons, so for now it is flat.

## Milestones: building the road back up

### The idea (author, 2026-12-07, a sketch)

The player starts with the main line open but bare: **no passing sidings, or only one**, and the branches unbuilt, except perhaps one, probably the copper branch. **Each passing siding is its own buildable milestone.** The feel: the old management never invested in the road and it is in bad shape, but now it's yours, and the copper mine has just hit it big.

### How it fits the lore

The timeline already has most of this:

- **The first copper boom, 1897–99** ([premise](premise.md#where-our-timeline-splits); revised 2026-12-28): it carries the rails to Vernal and on to Dyer.
- **The brink, ~1900–02:** the ore thins out, the mines close, and the road nearly fails with them. No money for repairs.
- **1901: the D&RG takes control of the RGW (real), and with it the road.** The new owners look at their little Utah subsidiary and find it run down.
- **~1902–03: the copper comes back.** Mount Royal finds the deeper ore and reopens Dyer. The player rebuilds the road while the ore is already moving.
- **1905: the reservation opens (real).** The farm lines (the River Branch, the Mountain Home Branch) *can't* exist before this: the land was reservation. They are natural later milestones with a real date behind them.

So a natural start is **about 1903**. As in Railroader generally, there is no strong "you": **the protagonist is the company**. The story is the road's: nearly ruined when the first copper boom failed, it gets a **new president sent over from the D&RG** after the 1901 takeover, and copper gives it the money to rebuild. The road stays a fairly independent subsidiary with its own name, charter and habits (author, 2026-12-07); the parent supplies the president and the capital, not the day-to-day running.

**Why there are no sidings:** the old management **lifted the sidings to patch the main line**, robbing rail and ties to keep the main running. Their roadbed is still there. In game, each milestone site can show the old siding grade, so the player sees where the next siding goes.

### Starting state (proposal)

| | At the start (~1903) | Milestones |
|---|---|---|
| Main line Wellington – Myton | Open, worn | One milestone per passing siding |
| Sidings | **The minimum to work the line** (author, 2026-12-09): a **short** siding at the foot and the top of each climb, for doubling (foot of Soldier Creek, Soldier Creek summit, Dutch, Gate Summit) and, since 2026-12-22 (author, playthrough 4), Minnie Maud and Vernal, plus the terminal tracks at Wellington, Myton, Vernal and Dyer. Sized for the start's short trains, not the final ones | Every other siding in the [siding list](nine-mile-route.md#stations-and-sidings-first-cut), one at a time, **in the order the player chooses**; then **extensions** of the short ones (see below). At Dyer, the **ore track's tail** (`uw-sd-dyer-tail`, $250, 2026-12-21): the bins' drop-off holds eight empties at the start, sixteen with it. In Nine Mile Canyon, a **storage yard** (`uw-sd-ninemile-yard`, $500, 2026-12-28; [`ninemile-yard/`](ninemile-yard/README.md)) |
| Water stops | **Working** (author, 2026-12-08): it is a working railroad, if barely. The old tanks are worn but hold water | Not a milestone; more tanks only if a new siding or helper station needs one |
| Soldier Creek coal mine | Not built | A milestone, "Tavaputs No. 2 Mine" ($750; [`coalmine/`](coalmine/README.md)): a gravity tipple at the km 29 horseshoe, close to the main where the seam crosses it (author, 2026-12-12; was 1–3 km): tipple track, loads track and supplies track (layout v2, 2026-12-13). Then basin coal can come from the road's own mine instead of over the Wellington dock ([route](nine-mile-route.md#more-along-the-line-options)) |
| Helpers | **None.** Every train is what one engine can lift | Helper stations (foot of Soldier Creek, Dutch, the summits) are milestones like the sidings. The first is **Minnie Maud** (`uw-sd-minnie-maud-helper`, $1,500, 2026-12-29; [`helpers/`](helpers/README.md)) |
| Vernal Subdivision, Myton – Vernal – Dyer | **Open** (author, 2026-12-07): to Vernal and Dyer since the first copper boom, 1897–99; no contracts signed: the player signs each when ready, at any tier their reputation allows (author, 2026-12-13: "don't start with any contract at all") | Sidings, the plateau water stops |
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
| An-17 (4-4-0) | 2 | Mixed and passenger: one at Wellington with the coaches (the passenger train, since 2026-12-20), one at Myton for the Myton – Vernal mixed |

**The fleet's story since playthrough 1** (author, 2026-12-20: "railroad suddenly brought back into service this week. Long-term problems still problems, but short term we have stuff"). The short-term stuff is fuel, oil and the first loads (below). The long-term problems stay: much of the fleet is due for overhaul soon. A lighter wear table (9 of 46 due, both Gn-24s good) was tried on 2026-12-20 and dropped the next day (author, 2026-12-21: "I like that many things require overhaul soon").

Everything is oiled and every engine fuelled and watered: the shop forces got it ready this week.

**Work train** (author, 2026-12-12): the short work coach (Kitbash's 42 ft `mwx-pullman-lw-wood-19xx-n3`) and four 3 ft gondolas (`gb-gondola3-n3`) for ties, rail and ballast. The game has no MoW-specific gondola: any gondola is a MoW car if it carries materials. Starts on Myton MoW track 2.

**Freight cars** (2026-12-14, with the home fleet below): the company owns its freight cars, since nothing spawns at the interchange. Twenty-two boxcars (Kitbash 35 ft and 36 ft; six of them added 2026-12-30, since shippers on a Tier 1 contract hold one for days), three flats, three coal hoppers and two gondolas (no covered hoppers: a 1930s car; grain goes in boxcars, as it did then; author, 2026-12-14), worn like the rest, in Wellington Yards 1 and 2 beside the docks. The work train's four gondolas are **held** (never given home-fleet orders). More cars are bought in the equipment window as traffic grows: a full order book with no cars is the sign to buy.

**Ore cars** (2026-12-20; four-car trains since 2026-12-21): eight 35 ft drop-bottom gondolas (`gb-gondola3-ore-n3`, about 59 tons loaded since Kitbash 0.8.0, near black since 2026-12-28, to tell them from the brown-red plain gondolas), two trains of four, which one Gn-24 takes over the loaded ruling grade (below). Four empty in Myton Yard 3; four loaded at Dyer on the teleporting loader's loads span (36–79 m along the ore track, at the switch end, where its own loads come out; the bins at 143.5–176.5 m stay clear for empties). Each has its auto destinations (empty to the Dyer loader, loaded to the smelter) and so starts waybilled: the Myton four to Dyer, the Dyer four to the smelter (author, 2026-12-20: "ore cars should initially be waybilled for the smelter / mine").

**First orders, billed empty** (author, 2026-12-20: "to help the player out"; cut down 2026-12-21, playthrough 3: "We should only auto-waybill one coal car and one parts car at Myton. Right now it's a lot of forced-choice on the player"): one coal hopper for the Myton coaling tower and one boxcar for repair parts for the Myton Shops. Each starts empty at the ladder (east) end of its Wellington yard track, the hopper in Yard 2 and the boxcar in Yard 1, with the game's own auto destinations: empty to the seller at the docks (Carbon County Fuel Co. at the bulk transload, Baldwin Locomotive Works at the general dock), loaded to Myton. They show on the car, so the player can change or clear them. The player pays for the load as it fills.

**Coaling towers** at the start: only Wellington and Myton have them (Vernal's and Dutch's are gone), each 35–50% full (random per game; was 75–90%), since each has a hopper billed to the coal dock for it. The Myton MoW yard's stock is unchanged.

**Stock cars** (author, 2026-12-30: "boxcars are boring ... diversify the starting kit a bit"): four of the six boxcars added that day are Kitbash's 36 ft stock car, two in Myton Yard 2 and two in Wellington Yard 2 (UWR 201-204, mineral red), so the kit is 18 boxcars and 4 stock cars. They carry livestock only (`SM`). The pens and the Wellington livestock transfer still take boxcars, and the home fleet sends a stock car first.

**Some shippers start with freight on hand** (author, 2026-12-30; `ShipperStock` in `src/Progression.cs`), about a boxcar each of grain at the Myton mill, livestock at Minnie Maud, gilsonite and Roosevelt wool, and two cars of ties at the Grasshopper Flat tie camp, for the flats and gondolas. It waits in their storage until they are signed. Production rates stay below the base game's (author, same day: "I like the idea of it being less traffic than the basegame at T5").

**The Dyer mine's supply house starts full** (80,000 lb of mining supplies, its unloader's maxStorage; author, 2026-12-21, playthrough 2: "!! Production stopped: mining supplies immediately for copper mine"). The mine's formula burns about 3,000 lb of supplies for each car of ore and stops the moment its storage is empty, as it was at the start. A full house is about 26 cars of ore, a week of the first contract, time for the first boxcar of supplies to come up from Wellington. The mine still shows "Production Stopped: Copper Ore" once its ore storage (10 cars) is full and no empties are under the bins; that is the game's normal warning for a full mine.

**Lake Fork Jct** (author, 2026-12-20: "If possible, Lake Fork Jct shouldn't exist until the junction does"): the flag stop at the Mountain Home Branch switch is hidden until the branch's first stage is complete: its depot industry and passenger stop off, its station agent hidden (`src/Progression.cs`, `LakeForkJctPatch`). It stays in the lines (the game allows one branch per junction station, so the branch must join there); while it is hidden, Myton and Roosevelt are joined directly for passenger routing, which won't pass through a disabled stop.

**Where the fleet starts** (author, 2026-12-12; changed 2026-12-20): at the engine terminals, not in the yard. Myton: the good Gn-24 on the ready track and the worst-kept one in the back shop (both on the ready track for a day, 2026-12-20; author, 2026-12-21: "if one Gn-24 can do the whole job to Wellington, let's go back to only having one serviceable one"); An-17 No. 5 in roundhouse stall 1. Wellington: the Gn-16 nosing out of enginehouse track 2. An-17 No. 4 is on the Myton ready track behind the Gn-24, and the two coaches stand alone on the station track at the depot (author, 2026-12-21, playthrough 3: "#4 should start on the ready track where it used to; only the pax cars should be at the depot as per v1"). From 2026-12-20 it was Wellington-based, because the game's 4-hour passenger limit lost the Vernal run's riders; the Railroad Hotel mod now makes that 8 hours, with overnight transfers at Myton's hotel (`railroad-hotel.json`). The engines held by their independent brakes, the cars by their handbrakes. The player spawns on the platform of the reserved headquarters depot at Myton.

**Opening money $2,000** (author, 2026-12-21, playthrough 2: "Given the possibility of loan, still too much starting cash. I should have to repair my existing equipment before immediately buying the next upgrade. Start me with like, 2k"). It pays for the first coal and repair parts and the shop crews' wages; a new engine needs a loan. It was $38,640 (two Cn-25s, a Pn-20, two coaches and four carloads on day one), then $11,850 from 2026-12-20 (author: "should have maybe 10k, max 15k"). Kitbash is required (since 0.2.0), so the whole fleet is always there.

**New equipment takes the game's own time**, the first service at least 1 day after the order (author, 2026-12-28: "Four days is a massive amount of time, the base game's default is ok"). It was 4 days from 2026-12-21, so that overhauling the starting fleet (about 4.5 days at the 1X crew rate for the worst-kept Gn-24, 1.5 days at 3X) beat buying new. What favours overhauling now is that nothing can be bought until Ewing's workshop is built (next).

**Ewing Locomotive Works is a milestone** (author, 2026-12-29: getting the existing equipment in good order should be "your first big win", and the first new equipment "your second big win"). $2,500 and four cars of building supplies, unloaded two at a time (8 hours a pair) on the end of the shortened 3 ft main at Wellington. No work train is needed. On completion the rest of the 3 ft track, the Rio Grande's spur and the shops appear, and equipment can be bought and sold there. Equipment is no longer delivered to the Wellington Interchange (`src/EquipmentRules.cs`, `DeliverOnlyToEwing`), or that would be a way around it. Starting the player in debt was considered and dropped: the game lends against the trade-in value of the whole fleet, far more than any starting debt would use up.

Why are the supplies transloaded to 3 ft cars for a site beside the Rio Grande's own track? The Rio Grande won't lay a spur for a shop that doesn't exist yet, so the materials come as ordinary U&W freight to the transfer dock and the U&W hauls them the last half mile. The spur comes with the finished shop, once there are engines to bring to it.

**Equipment is sold only at Ewing** (author, 2026-12-21, playthrough 2: "Wellington Interchange shouldn't be a sell destination, only ewing"). The Wellington interchange keeps its `*` car filter (the home fleet's order desk) and is only left out of the sell menu (`src/EquipmentRules.cs`, `SellOnlyAtEwing`).

**Each car worn to its own degree** (author, 2026-12-12; the 2026-12-20 rework undone 2026-12-21), set in `src/Progression.cs` (`Wear`): one Gn-24 kept up and not yet due for overhaul, the other run hard and two intervals over; the good An-17 just due, the other half an interval past; the Wellington Gn-16 long neglected (repairs top out at 70%); the work cars middling to poor; the freight cars from nearly due to two intervals over, none below condition 0.6. Since playthrough 2 (2026-12-21: "caboose got hotbox immediately; nothing should be unoiled!") the two cabooses (0.85–0.88, kept up: the crews live in them) and the ore gondolas (0.90–0.93, bought new for the mine) start in good order. Every car did start fully oiled; Player.log showed the caboose, then at 0.72, reached oil 0 after 351 km, and an ore car at 0.49 burned 71% of its oil in 85 km. A car at 0.49 drops below 50% oil, where hotboxes start, after about 40 miles; at 0.72 after about 80; at 0.85 or better after 95–100, one leg (Wellington – Myton or Myton – Dyer) on one oiling. Cars still need oiling at the terminals.

**The ladder, bought later:** Cn-25 (first real freight engine, eight drivers) → Pn-18 → Kn-35 (big road freight) → Ln-27 (slow, heavy mountain engine) → beyond Kitbash (GN M-2, White Pass diesels). The **Pn-18 is the An-17's successor**: same niche, bought when passenger trains outgrow a 4-4-0. That needs passenger traffic that grows, mostly from the branch-line milestones (River Branch towns) and the Vernal Subdivision. Check in game that it really beats the An-17 (same two coaches, flat and 3%); if not, give it a modest bump in its definition.

**Superheated Pn-18 (author, 2026-12-12, an idea).** It probably needs a boost; ideally it keeps its name. The story: the road bought it superheated, or superheated it in the shop. Real superheaters gave roughly 15–25% more power **at speed**, with little change in starting tractive effort, which is exactly the "keeps time with a longer train" niche. In game terms: more steam or power at speed, not more pull at a standstill. "Pns-18" would be a funny name if it ever needs one. The change belongs in Kitbash's `Data.rl` (the mod session's file), as a definition tweak like the An-17's `weightOnDrivers`; it applies to every map, so agree it there first.

**Condition, not wrecks.** The setup's `wreck` flag derails the cars (derailment 0.5, condition 0.7, tender emptied), so no wrecks. Instead the plugin sets car properties after placing them (decompile, 2026-12-12):
- **condition** (`PropertyChange.Control.Condition`, 0–1; shows as wear on the model and raises wear and oil use per mile): 0.6–0.97, by the car's generation (above). It also scales an engine's tractive effort (`Config.tractiveEffortMultForCondition`, read from the game's `sharedassets4` 2026-12-20): about 0.77 at 0.5, 0.91 at 0.7, 0.95 at 0.78, 0.99 at 0.9, so it only matters for an engine in poor shape. Oil use per mile (`oilUsePerMileForCondition`) is about 0.8% at 0.6 and 0.5% at 0.9; a hotbox becomes possible below 50% oil (`hotboxChanceForOil`).
- **Slightly overdue for overhaul**: the repair cap drops 10% for each full `OverhaulMiles` interval since the last overhaul (`RepairTrack.RepairCapForKilometersSinceOverhaul`, at most −50%). Set the service odometer (`_odosvc`, km) a little past one interval beyond `_lastOverhaul`, so repairs top out at 90% until the engine is overhauled. `OverhaulMiles` is a player setting, so set it relative to that.
- `oiled` 1 (was 0.6, which gave hotboxes within 10–20 miles; author, 2026-12-20: "should not immediately get hotbox; oil the cars"); engines and tenders full of coal and water (2026-12-17).

**How much can one engine lift?** Rough figures, real-world rules of thumb (grade 20 lb/ton per 1%, about 5 lb/ton rolling for narrow gauge, curves compensated), at near-rated tractive effort at walking speed. In practice ratings were set a little lower so a train could restart on the grade.

| Engine | Engine + tender | Trailing tons, 4% | 3% | Loaded 3 ft cars (~33 t), 4% | 3% |
|---|---|---|---|---|---|
| ~18,000 lb TE (a 1903 Mogul or small Consolidation) | ~75 t | ~135 t | ~200 t | ~4 | ~6 |
| ~35,000 lb TE (the late-1920s Kn-35) | ~130 t | ~280 t | ~410 t | ~8 | ~12 |

The ruling grade is not settled: the route optimizer is trying 3%, and it may end at 4% (author, 2026-12-08). On 3% a big Mikado takes a 12-car train alone, which is the case for skipping helpers; on 4% it is about 8. A 1903 engine takes about 6 on 3%, about 4 on 4%. These are real-car figures; check in game with a test train before settling ratings.

**The Gn-24 on the Grasshopper Flat reverse grade** (2026-12-20, from the game's physics: `TractiveEffortRating`, `IntegrationSet.CalculateRetardingForce`). Loaded ore trains from Dyer climb 4.0% for about 250 m at Vernal Sub km 59.1–59.35, just below the Grasshopper Flat siding, with an R 58 m curve at 3% right below it (about as hard: 0.75 lb/ton per degree). The Gn-24: 23,790 lb starting tractive effort, peak power at about 10 mph (1,415 sq ft), 95 tons with its tender loaded. The game's resistance: grade 20 lb/ton per 1%, Davis rolling resistance (about 1.5 lb/ton + 29 lb a car at walking speed).

| Car (loaded) | 4%, 5 mph | 4%, standing start | 3%, 5 mph |
|---|---|---|---|
| 80-ton ore hopper (115 t) | 1.7 | 1.7 | 2.5 |
| 35 ft ore gondola (27.5 t) | 6.9 | 7.0 | 10.2 |
| ore gondola, empty (7.5 t) | 24 | | 36 |

So the hoppers were the problem, not the engine's condition: even a perfect Gn-24 took fewer than two up the 4%. With the ore gondola a Gn-24 in good order takes **six loads** (with a caboose, and some margin to restart on the grade), which is why the ore trains were six cars. At condition 0.78 it is 6.4; it falls off only below about 0.7. Since Kitbash 0.8.0 the car is about 59 tons loaded (2026-12-21), and a Gn-24 takes about 4.5 over the main line's 3.15% at 5 mph, 4.3 at condition 0.78, so the ore trains are four cars and a caboose, with little margin.

**Grasshopper Flat, regraded** (author, 2026-12-20: "we can't do 4% climbs for loaded trains"; the 4% allowed above Vernal is for the up direction only). The 4.05% pitch came from the branch optimizer applying its 4% ruling grade both ways: the line dropped 71 m into a canyon at km 60.4 and loads climbed back out. On 2026-12-20 stations 54.35–64.20 were relocated by hand to 1.3% for loads, with a 125 m, 33 m high canyon trestle and heavy cuts and fills. The next day the author found that too expensive to be realistic and set the loads' limit above Vernal to the main line's 3% ("once it's 3%, might as well be 3%"). With the directional cost (4% up, 3% down) the cheapest line is the original alignment with its grade line re-solved: stations 54.35–64.45 regraded, 9.84 km, one 75 m, 23 m high trestle at the old canyon crossing, cut and fill 68k / 77k m³ (the relocation had 194k / 146k). Loads now climb at most 2.90% (100 m, curves counted; 1.79% raw on the R 58 curve at km 59.36), and nowhere on the line over 3%. Empties climb at most 4.27% there, as before. A Gn-24 takes about ten ore gondolas at 2.9%, as on the main line's 3% pitches (Soldier Summit ml 39.9, Sheep Canyon 52.6, Harper 63.5, out of Myton 132.7, about 3.1% with curves counted), so one Gn-24 took a six-car ore train to Wellington. Since Kitbash 0.8.0's heavier car the trains are four cars (above).

**Which way the heavy trains climb:** both steep sides face the interchange ([route](nine-mile-route.md); confirmed by the author 2026-12-08), so outbound ore mostly runs downhill and goes down the steep sides under brakes. The trains that need doubling or helpers are the **inbound** ones: Carbon County coal, merchandise, and the strings of empty ore cars. The empties are light (~7.5 t an ore gondola), so coal is what sets the rating. On the Vernal Subdivision the loads come down the Uinta front and the empties climb it.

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

- **Myton Shops** (`lore/myton/industries.json`; its repair track is the **Myton Repair Track**): the back shop, the three roundhouse stalls and the two car shop tracks. **Overhauls** here; Myton is the road's shop town. Parts unload on the back shop and car shop tracks (400,000 lb).
- **Wellington Shops** (`lore/wellington/industries.json`, was Wellington Enginehouse; its repair track is the **Wellington Repair Track**; names matched to Myton's 2026-12-20, playthrough 1): the last ~40 m of the engine service track and enginehouse track 2. Running repairs only, no overhauls (as the base map's McClain). Parts on track 2 (200,000 lb). The enginehouse itself is not built yet (punchlist item 26).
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
