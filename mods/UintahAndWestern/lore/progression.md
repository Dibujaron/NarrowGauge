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
- **Milestones.** A `Milestone` takes deliveries (e.g. ties, rails, ballast to a `ProgressionIndustryComponent` "site", like the base map's *Alarka Jct Site*) and, when complete, unlocks `MapFeature`s. A feature can enable **track groups**, map objects, whole areas, single industries or single industry components. In the base game these are Unity objects in the scene, **not data in `Map.json`**. A custom map can't declare them in JSON on this build. U&W already ships a C# plugin, so we can build them at load time, but that is a project of its own and not yet tried.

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
| **Stock pens** (Minnie Maud; Myton's stockyard may move there) | `livestock` out (boxcars for now) | none | | **91,000** (floor) | 1.1 | 1 |
| **Myton lumber and coal** | `rr/coal` in | Bryson Lumber Coal & Supply | 265,000 | **133,000** | 1.3 hoppers | 1.2 |
| | `rr/lumber-dimensional` in | Bryson Lumber Coal & Supply | 90,000 | **91,000** (floor) | 1.1 | 1 |
| **Nine Mile gravel pit** | `rr/ballast` out | Rock Products (Dillsboro) | 1,500,000 | **750,000** | 7.5 hoppers | 6.5 |
| **Vernal farm supply** | `rr/farming-machinery` in | Ela Farm Supply | 40,000 | **91,000** (floor) | 1.1 | 1 |
| | `rr/farming-supplies` in | Ela Farm Supply | 200,000 | **100,000** | 1.25 | 1.1 |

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
| Sidings | **None on the main line** (author, 2026-12-08). Only the terminal tracks at Wellington, Myton, Vernal and Dyer | Every siding in the [siding list](nine-mile-route.md#stations-and-sidings-first-cut), one at a time, **in the order the player chooses** |
| Water stops | **Working** (author, 2026-12-08): it is a working railroad, if barely. The old tanks are worn but hold water | Not a milestone; more tanks only if a new siding or helper station needs one |
| Helpers | **None.** Every train is what one engine can lift | Helper stations (foot of Soldier Creek, Dutch, the summits) are milestones like the sidings |
| Vernal Subdivision, Myton – Vernal – Dyer | **Open** (author, 2026-12-07): to Vernal since ~1897–1900, on to Dyer just finished; mine at its first contract tier | Sidings, the plateau water stops |
| River Branch | Not built | After "1905": to Theodore first, then on to Tabiona and Hanna (Hanna sawmill) |
| Mountain Home Branch to Mountain Home and Moon Lake | Not built | After "1905": the homestead boom wants lumber. Mountain Home sawmill opens with it |
| Grade relocations | Not built | Late milestones, if the final line has any (the lore's 1920s bypasses; ruling grade 3% or 4% not yet settled, 2026-12-08) |

### No helpers at the start (author, 2026-12-08)

The road doesn't start with helpers. A thin, run-down road might not keep any, and the old management certainly didn't. The main line starts **with no sidings at all, and the player decides which to build.** This replaces the earlier proposal, which opened with sidings at the helper bases because helpers need somewhere to cut off.

This works because the start is light: Dyer at T1 is about 4 cars a day (above), and the rest of the traffic is at its first tier too. One engine with a short train, and one train at a time on each district, needs no meets and no helper. Each siding milestone then fixes a real problem, and the order is up to the player:

- a **meet siding** lets two trains run on a district at once;
- a **summit siding** lets a train **double the hill**: take half up, set it out, go back for the rest. Without one, the first half has nowhere to wait clear of the main, and the engine can't get round it;
- a **helper station** (siding, water, wye or tail track at the foot and the top) lets trains run at full length. This is the late, expensive one.

Any later grade relocation pays off in the same terms: fewer helpers, or none.

**How much can one engine lift?** Rough figures, real-world rules of thumb (grade 20 lb/ton per 1%, about 5 lb/ton rolling for narrow gauge, curves compensated), at near-rated tractive effort at walking speed. In practice ratings were set a little lower so a train could restart on the grade.

| Engine | Engine + tender | Trailing tons, 4% | 3% | Loaded 3 ft cars (~33 t), 4% | 3% |
|---|---|---|---|---|---|
| ~18,000 lb TE (a 1903 Mogul or small Consolidation) | ~75 t | ~135 t | ~200 t | ~4 | ~6 |
| ~35,000 lb TE (the late-1920s Kn-35) | ~130 t | ~280 t | ~410 t | ~8 | ~12 |

The ruling grade is not settled: the route optimizer is trying 3%, and it may end at 4% (author, 2026-12-08). On 3% a big Mikado takes a 12-car train alone, which is the case for skipping helpers; on 4% it is about 8. A 1903 engine takes about 6 on 3%, about 4 on 4%. These are real-car figures; the game's ore hopper carries about three times a real 3 ft car, so check in game with a test train before settling ratings.

**Which way the heavy trains climb:** both steep sides face the interchange ([route](nine-mile-route.md); confirmed by the author 2026-12-08), so outbound ore mostly runs downhill and goes down the steep sides under brakes. The trains that need doubling or helpers are the **inbound** ones: Carbon County coal, merchandise, and the strings of empty ore cars. The empties are light (~8 t a car), so coal is what sets the rating. On the Vernal Subdivision the loads come down the Uinta front and the empties climb it.

Station kilometres past km 61 are provisional: the mainline session is still choosing the Gate Canyon line (2026-12-07).

## Open

- [x] The line to Dyer: open at the start (author, 2026-12-07).
- [x] Who the player is: nobody in particular; the company is the protagonist. A new president from the D&RG marks the turn (author, 2026-12-07).
- [ ] Does the parent ever sell? The premise says "never sells"; that came from Claude's reading of "a subsidiary from the start" and isn't firmly the author's. Open.
- [ ] Building milestones in our C# plugin: test whether a `Progression` with `Milestone`s and `MapFeature`s can be built at load time for a custom map.
- [x] Ballast: a gravel pit in **Nine Mile Canyon**, between the two climbs (author, 2026-12-08; was at the foot of Soldier Creek, 2026-12-07); no tie plant. See [`nine-mile-route.md`](nine-mile-route.md#settlements-and-line-side-industry).
- [x] Main-line settlements: **Minnie Maud** and **Harper**, plus a station at **Gilsonite** (author, 2026-12-07).
- [ ] Move the stockyard from Myton to Minnie Maud?
- [ ] Rates for the industries not yet listed: Fort Duchesne (army post, agency), Wellington transload dock, wool and hides, Roosevelt and Theodore, the Mountain Home and Hanna sawmills and its log loaders, the plateau tie camp.
