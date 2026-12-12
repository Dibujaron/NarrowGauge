# The Nine Mile Route

Status: first alignment study, 2026-12-06. Owner: the worldbuilding session. Decision D15 chose this corridor; see [`terrain-survey.md`](terrain-survey.md) for why.

The railroad is the Uintah & Western ([`naming.md`](naming.md)). *Dutch*, *Bull Creek* and some other names from [the original concept](original-concept-mrs.md) are used for railroad-made places. The towns keep their real names: **Wellington** and **Myton** (author, 2026-12-07; the concept's *Ewing's Forge* and *Corona* were dropped as confusing).

## Summary

A 3 ft line from the **D&RGW at Wellington, Utah** to **Myton in the Uinta Basin**, about **117 km (73 mi)** of main line. It follows the **1886 Army freight road**: up **Soldier Creek**, over the West Tavaputs Plateau, down **Nine Mile Canyon**, up **Gate Canyon**, and down **Wells Draw** to Myton.

The grade-limited router was given only the two end points and found this same line by itself. The army surveyors picked the right route.

It is **two climbs, not one**:

| Section | km | Elevation | Character |
|---|---|---|---|
| Wellington (D&RGW interchange) | 0 | 1,650 m | Desert benches below the Book Cliffs. Coal country: Sunnyside, Columbia and Castle Gate nearby. |
| Desert approach | 0–8 | 1,650–1,710 m | Gentle and fairly straight. |
| **Soldier Creek climb** | 8–32 | to **2,275 m** | 565 m rise, 2.3% average, about 3.5% on the upper part. Heavy work in the upper canyon (km 21–23). **Helper district 1.** |
| Soldier Creek summit | 32 | 2,275 m | Top of the West Tavaputs. Near the GNIS "Nine Mile Fill". |
| **Nine Mile Canyon** | 32–65 | 2,275 → 1,760 m | 33 km down the canyon at 1.6% average, past Minnie Maud Creek and Argyle Canyon. Fremont rock art and the Harper stage-station ghost town. The scenic heart of the line. |
| Foot of Gate Canyon | 65 | 1,760 m | Junction of Gate Canyon and Nine Mile. Natural site for a canyon-bottom station and helper base. |
| **Gate Canyon climb** | 65–77 | to **2,177 m** | 417 m in 12 km, 3.4% average, with a **7.6% pitch at the canyon mouth** that needs a loop, horseshoe or switchback. **Helper district 2.** |
| Gate Canyon summit | 77 | 2,177 m | |
| **Wells Draw descent** | 77–112 | 2,177 → 1,600 m | 35 km at 1.6% average, opening out onto the basin. |
| Basin run to Myton | 100–117 | 1,745 → 1,550 m | **The long straight desert run**, down Wells Draw and across Pleasant Valley. |
| Myton ("the Bridge") | 117 | 1,550 m | Hub on the Duchesne River. Branches fan out up the Duchesne (Theodore, Hanna), the Lake Fork (Mountain Home) and east through Roosevelt and Fort Duchesne toward the Uintas. |

Images: [overview map](terrain-survey/ninemile-overview.jpg), [elevation profiles](terrain-survey/ninemile-profiles.jpg). For Google Earth or Google My Maps: [`terrain-survey/ninemile-routes.kml`](terrain-survey/ninemile-routes.kml).

### Grades favour the outbound loads

The steep sides face the interchange: Soldier Creek climbs northbound, Gate Canyon climbs northbound. The long, gentle sides face the basin. Traffic out of the basin (copper ore, farm produce, livestock, wool) climbs only about 1.6% and goes down the steep pitches under brakes. Inbound traffic (Carbon County coal, merchandise, empties) is what needs the helpers. Coal inbound and ore outbound means loads both ways.

That is a good operating shape, and it gives the two helper districts a reason to exist.

### Alternatives studied

| Option | Length | Result |
|---|---|---|
| Free route, 4% max | 117 km | The historic road (above). |
| Free route, **3% max** | 125 km | Same corridor, 7 km longer from extra development. Ten heavy-work spots instead of five, mostly in upper Soldier Creek and Gate Canyon. **3% is possible but costs the builders a lot more.** See "3% vs 4% up close" below. |
| Historic road via waypoints, 4% | 117 km | Identical to the free route. |
| To **Duchesne** instead of Myton, 4% | 127 km | Same line to the Gate Canyon summit, then west across the basin. Duchesne works as the hub or as the first branch. |

### 3% vs 4% up close

At 30 m: [upper Soldier Creek](terrain-survey/ninemile-zoom-soldier.jpg), [head of Nine Mile Canyon](terrain-survey/ninemile-zoom-ninemile.jpg), [Gate Canyon](terrain-survey/ninemile-zoom-gate.jpg).

- **The two routes are almost the same line.** The 3% route's extra 7 km come from two modest detours: a hook in lower Soldier Creek (km 17–20) and a longer way round the top of Gate Canyon (km 76–84). Neither is dramatic.
- **The extra 3% heavy-work spots sit in the same places as the 4% ones.** They are the narrow upper Soldier Creek canyon (km 21–27) and the Gate Canyon wall, plus two minor ones at the head of Nine Mile Canyon. At 3% the same canyons are simply too steep for longer stretches. The router can't build tunnels or spirals, so it marks them instead of developing distance there.
- **Both routes share the best set-piece: a hairpin up the Gate Canyon wall (km 70–73).** The line leaves the canyon floor, doubles back up a side gully, and swings round onto the bench above. As drawn it is too tight to build. In the lore it becomes a horseshoe, a loop or a switchback.
- So the drama comes from what we design at those spots, not from the ruling grade. At 3%, upper Soldier Creek would need real development, such as a loop or a spiral tunnel, where the 4% line just climbs the canyon.
- The original concept had "the treacherous 4% grade up the gorge wall", so 4% also fits the story.

## The located main line (2026-12-06)

`terrain-survey/locate.py` located the whole main line in eight sections, split at the summits and canyon bottoms. Each section was seeded from the old 4% sketch, except H, which is the 3% approach already located. It follows the grade policy above: 4% is the limit, and grade has a running cost (+15 per metre above 2%, +40 more above 3%), so the line uses 4% only where that saves real construction. `terrain-survey/mainline.py` joins the sections and draws them.

| File | What |
|---|---|
| [`mainline-located.jpg`](terrain-survey/mainline-located.jpg) | Whole line, coloured by grade |
| [`mainline-profile.png`](terrain-survey/mainline-profile.png) | Profile, coloured by grade |
| [`mainline-soldier.jpg`](terrain-survey/mainline-soldier.jpg), [`mainline-gate.jpg`](terrain-survey/mainline-gate.jpg) | The two climbs |
| `terrain-survey/mainline.kml` | For Google Earth |

| Sec | Section | km | Length | Elev | Max grade | km at ≤2% / 2–3% / 3–4% | Min radius | Curvature | Max cut / fill | Earthwork |
|---|---|---|---|---|---|---|---|---|---|---|
| A | Wellington - foot of Soldier Creek | 0.0 | 8.0 km | 1650 → 1715 m | 2.99% | 7.8 / 0.2 / 0.0 | 206 m | 60° | 5 / 2 m | 14k m³ |
| B | Lower Soldier Creek | 8.0 | 12.1 km | 1715 → 1983 m | 4.00% | 6.6 / 5.0 / 0.6 | 88 m | 516° | 10 / 18 m | 170k m³ |
| C | Upper Soldier Creek to the summit | 20.1 | 11.1 km | 1983 → 2276 m | 3.98% | 3.0 / 3.9 / 4.2 | 111 m | 458° | 15 / 16 m | 332k m³ |
| D | Upper Nine Mile Canyon | 31.2 | 15.3 km | 2275 → 1924 m | 3.99% | 8.2 / 5.1 / 2.0 | 158 m | 549° | 6 / 7 m | 207k m³ |
| E | Nine Mile Canyon to the side canyon | 46.4 | 14.8 km | 1925 → 1762 m | 3.00% | 13.9 / 1.0 / 0.0 | 131 m | 649° | 3 / 2 m | 30k m³ |
| F | Side-canyon horseshoe and Gate Canyon climb | 61.2 | 10.8 km | 1763 → 2032 m | 3.99% | 1.3 / 1.9 / 7.7 | 90 m | 2148° | 31 / 46 m | 2,933k m³ |
| G | Over the summit to the basin | 72.0 | 26.6 km | 2033 → 1774 m | 3.99% | 13.9 / 10.2 / 2.4 | 97 m | 511° | 18 / 16 m | 1,238k m³ |
| H | Approach to Myton | 98.6 | 18.3 km | 1774 → 1550 m | 3.00% | 16.1 / 2.2 / 0.0 | 104 m | 439° | 7 / 11 m | 200k m³ |
| | **Whole line** | | **116.8 km** | 1650 → 1550 m | 4.00% | 70.7 / 29.4 / 16.8 | 88 m | 5329° | | 5,125k m³ |

Sections E–H were relocated the same day (below); A–D are unchanged.

**What it shows**
- **Only about 17 km of the 117 km is steeper than 3%.** That is mainly upper Soldier Creek (km 21–27) and the Gate Canyon climb (km 61–76). More than half the line is at 2% or less.
- **Soldier Creek reads like a real railroad.** The line follows the canyon up, with a horseshoe at km 18–19 to gain height, and runs at 4% only in the narrow upper canyon. Earthwork is modest.
- **Gate Canyon is the line's one heavy piece of work**: about 3 of its 5 million m³, and most of its trestles. See below.
- **Adverse humps** left to look at: about 15 m just before the Soldier Creek summit (km 27–28), and two of 16 m and 26 m just past the Gate Canyon summit (km 81–83).
- Station kilometres in the table below are still from the old sketch past km 61; the Gate Canyon stations are re-placed by hand there.

### Gate Canyon: why here, and how the climb was laid out

**Why Gate Canyon.** The basin's south rim gets lower to the east, but Nine Mile Canyon's floor drops just as fast, so the climb out stays about 450–500 m from Gate Canyon to 6 km east of Myton (measured north–south every 2 km). Gate Canyon is as good a place to leave as any, and it is where the 1886 Army freight road climbed out **(real)**. On the basin side the land is cut by parallel draws running northeast. The chosen line (G) runs down them, along one ridge and then Wells Draw. A line swinging east has to cross them all: the best eastern run was 46 km with 13.3 million m³ of earthwork. The one real alternative is a **water-level route** down Nine Mile to the Green River and up the Green: no summit, but 75–85 km against about 50. Not taken.

**Why by hand.** The canyon floor rises too fast (6–9%) to follow, and the 1,750 m canyon bottom and the 2,033 m bench are only 5 km apart, so a 4% line needs about 3 km of extra distance. The automatic locator found it by tying knots, which can't be built. With 60–90 m curves forced on, it tunnelled instead (cuts up to 117 m). A grade-contour tracer and the grid router up the side canyon failed too.

**How.** A locating engineer chooses the route and then refines it. `hand.py` builds an alignment from turning points joined by true circular curves, and `locate.py --pis` slides the turning points to cut cost. Every turning point is about 200 m apart and every curve is at least 90 m. The line may not pass within 20 m of itself more than 300 m further on, so it can't knot. The route:

1. Leave the Nine Mile floor at the mouth of the side canyon west of Gate Canyon (km 61.2, 1,763 m).
2. Climb the side canyon's west wall and horseshoe round its head (about km 64, 1,855 m).
3. Come back out down the east wall, still climbing. Near the canyon mouth the line passes **129 m from its own track and 113 m above it**: from the bottom, a train is visible on two levels.
4. Wind east along the face above Nine Mile, round the spur into Gate Canyon, and up the bench west of it.
5. Cross the head of Gate Canyon on a **46 m trestle** (km 70.2), and on over the summit (km 76.2, 2,174 m).

It is about 10 km of nearly continuous 4% with almost no tangent track. It is the bad spot the grade policy allows, and the place for helpers and a later 3% relocation. Runs rejected along the way: a short-ledge version (A3: 4.0 million m³, less dramatic) and straight-legged versions (7.3 million m³).

**Bridges are timber trestles.** They are the only bridges the game's map editor has, and they suit an 1888 narrow gauge. The cost model prices any fill above 15 m at a flat rate per metre of height, which stands in for a trestle. There are about 18 fills over 12 m on the line, 13 of them on the Gate Canyon climb, mostly 50–150 m long and 13–24 m high. The two big ones are at the foot of the horseshoe (km 62.0, 275 m long, 20 m high) and at the head of Gate Canyon (km 70.2, 250 m long, 46 m high). Where the earthwork gets heavy, a longer trestle is the answer.

## Stations and sidings (first cut)

`terrain-survey/sidings.py` scans the 4% line for near-level stretches (at least 500 m at no more than about 1.2%) and names each after the nearest GNIS feature. Summit stations are added by hand: a real railroad would cut a level spot there for helpers to cut off and turn.

Sidings don't need level ground, though. A passing track can sit on the grade if three things hold: the stretch is easy enough for a train to stop and restart (2–3% rather than the full 4%), the curves are gentle, and the hillside is not so steep that a second track means a huge cut. `terrain-survey/sidings2.py` scans the two climbs on those terms: at most 3% over 400 m, with a sidehill of at most 28°. It finds good sites on both climbs (rows marked *on grade* below). Builders typically eased the grade through a siding and made it up on either side, so these spots are where the 4% gets steeper around a breather.

| km | Elev | Site (real name) | Proposed role | Original-concept name |
|---|---|---|---|---|
| 0 | 1,650 m | **Wellington** | Interchange with the Rio Grande: **Mount Royal copper smelter** (narrow-gauge ore trains straight onto its trestle), **transload dock** for coal onto the narrow gauge, **Ewing Locomotive Works** (converts standard-gauge engines and cars; in game, new stock arrives here), freight platform, small yard, engine house. Price, where the Army road started **(real)**, is 9 km west on the Rio Grande | |
| 4 | 1,680 m | Coal Creek flats | Passing siding (desert) | |
| 8 | 1,710 m | **Foot of Soldier Creek** | Helper station: wye, water, helper tie-up | *Gorge Entrance* |
| 10 | 1,730 m | Fish Creek | Siding, water | |
| 18 | 1,930 m | Bitter Creek bench | Passing siding on the climb (sharp curve) | |
| 20.5 | 1,980 m | Pine Canyon | Short siding, the last before the summit | |
| 24.5 | 2,145 m | upper Soldier Creek | Passing siding *on grade* (about 1.8% over 900 m, sidehill about 17°). Mid-climb meet point | |
| 26.3 | 2,185 m | upper Soldier Creek | Short siding *on grade*, or a water stop | |
| 29.4 | 2,210 m | Soldier Creek bench | Passing siding, almost level (1 km at 1%, open ground). The last breather before the summit pitch | |
| 32 | 2,275 m | **Soldier Creek summit** | Summit: helpers cut off, wye, water, snow equipment | |
| 38 | 2,105 m | **Minnie Maud** (confluence) | **Settlement** and station: first canyon stop. Ranch country, see below | |
| 40 | 2,080 m | Big Sulphur Canyon | Passing siding | |
| 43.5 | 2,020 m | Cow Canyon | Siding | |
| 48 | 1,940 m | Sheep Canyon | Passing siding | |
| 54 | 1,860 m | **Harper** (mouth of Argyle Canyon) | **Settlement** and station: the old stage stop. Possible branch junction up Argyle Canyon. Was "Argyle Creek" | |
| 55.3 | 1,850 m | Harmon Canyon | Siding (rock-art country) | |
| 57.5 | 1,825 m | Trail Canyon | Siding | |
| 60 | 1,805 m | Currant Canyon | Passing siding | |
| 61.2 | 1,763 m | **Dutch** (foot of Gate Canyon, mouth of the side canyon) | Canyon-bottom station and **helper base**: wye, water, engine house. Not a junction, so not "Gate Canyon Jct" | *Dutch* |
| ~64 | 1,855 m | **The horseshoe** (head of the side canyon) | Meet point on the climb if a siding fits: trains in view of each other across the canyon, and of the track 113 m below. Sidings on the new climb are still to be scanned (`sidings2.py`) | *Bull Creek* |
| 76.2 | 2,174 m | **Gate Canyon summit** | Summit: helpers cut off, wye | |
| 84 | 2,110 m | Fivemile Canyon | Passing siding | |
| 88.5 | 2,030 m | Horner Knoll | Siding | |
| 101 | 1,740 m | **Gilsonite** (at Gilsonite Draw, *real name*) | Station; the desert straight begins | |
| 103 | 1,715 m | | Passing siding | |
| 109 | 1,610 m | South Myton Bench | Siding | |
| 113 | 1,615 m | | Passing siding | |
| 117 | 1,550 m | **Myton** | Hub: yard, shops, engine terminal, branch junction | |

### Settlements and line-side industry

Draft, 2026-12-07. Myton has most of the action and the main line too little (author), so the line gets two small towns and an industry of its own. Kilometres are the sketch's. On the current line (`terrain-survey/mainline.json`, 2026-12-06) Minnie Maud Creek comes in at km 36.8 and Argyle Creek at km 52.1.

- **Minnie Maud** (km 38). Ranches where Minnie Maud Creek joins Nine Mile: a depot, a store, a few houses, a water tank. The canyon floor was irrigated hay and cattle country *(real character; specific ranches still to check)*. The obvious place for a **stock pen**: cattle off the canyon ranches and the Minnie Maud range load here, which also takes livestock off Myton (see below).
- **Harper** (km 52, the mouth of Argyle Canyon). **(Real)**: a stage stop on the Nine Mile Road, first called Lee Station after Ed Lee, who bought Tom Taylor's homestead. It had an inn, a big barn for the stage teams, a school and a post office, and took the name Harper when the post office opened. It was abandoned by the 1920s–30s, and its log buildings still stand. Sources differ on dates (1886 or 1905). **In our world the railroad keeps it alive**: the stage barn becomes a freight house, and the inn serves train crews and the canyon ranches. It is the canyon's main town, halfway between the summits. The **Argyle** name stays with the canyon, and with the branch junction if a spur ever goes up it.
- **Gilsonite** (km 101). A station and section house at the head of the desert straight, named for the draw, not for any mine. A siding, a water tank and a couple of houses.
- **Nine Mile gravel pit** (in Nine Mile Canyon between the summits; **sited 2026-12-12 in the Sheep Canyon fan, game km 56.2-56.7**, see [`ninemile/`](ninemile/README.md)). Moved from the foot of Soldier Creek (author, 2026-12-08): the canyon is a long, pretty, empty stretch that needs something on it, and a pit there sits between the two climbs, so ballast trains to either one are short. The road's **ballast**: a pit in the creek's gravel terraces, a short spur, a loading tipple, maybe a section house and a camp for the pit crew. The canyon-floor gravel is plausible but not checked. Possible sites: the stretch from Cow Canyon to Sheep Canyon (km 43.5–48), between Minnie Maud and Harper. In game it loads `rr/ballast` (hoppers and gondolas, `HM,HT,GB,GS`). The model is the base map's Rock Products at Dillsboro (1.5 million lb/day at T5); half scale is about 750,000 lb/day, roughly seven hopper loads. Ballast rolls both ways from here, to every siding milestone on the line. A tie plant is less likely: ties come in over the transload dock at Wellington, or from the copper branch's forests.

#### More along the line (options)

Recorded 2026-12-08, all as options, none chosen yet. The author's view: the main line has long, scenic but stale stretches with nothing on them, and needs more interest along the way, whether scenery, towns or industries. **(Real)** marks documented history; the rest is plausible but not checked. Kilometres are the sketch's.

*Desert approach and Soldier Creek climb (km 0–32)*
- **Soldier Creek coal mine**, in the lower canyon where the line cuts through the Book Cliffs coal seams. **A buildable milestone**, not there at the start, and **on a short spur of a mile or two** (author, 2026-12-09), up a side draw along the seam rather than beside the main line: more interesting to work. The spur is a good place for a **switchback** if the ground calls for one; otherwise another mountain industry can have one. The seams outcrop all along the cliffs **(real)**, and there was a later Soldier Canyon mine nearby (dates not checked). **Its coal only goes north, into the basin, on the narrow gauge** (the copper mine, the towns, the road's own engines). It never goes back onto standard gauge: loading 3 ft cars only to transfer them onto the Rio Grande a few km later would make no sense (author, 2026-12-09). The Rio Grande's own Carbon County mines serve the standard-gauge market. Keep it **well up the canyon**, not near the interchange; the exact site depends on where the seams cross the line (not checked; perhaps km 12–20). The road would load some of its basin coal itself instead of taking it all over the Wellington dock. **How the game handles it:** the base mod's [Home Fleet](../../NarrowGauge/README.md#home-fleet-prototype) already covers an inbound flow like this: the mine is an ordinary loader that fills your empties and releases them, and a basin industry's coal order goes to the nearest free car holding coal, from the mine or from the Wellington dock. Without Home Fleet, the game's own captive service (a standing destination per car) does it by hand. Open: Home Fleet is untested in game, and it picks the nearest car by straight-line distance, so the split between the mine and the dock needs a play test.
- **A section house on the climb**, with a Ute section crew ([premise](premise.md)), to put people in the canyon.
- **A tie camp near the summit**, on a short spur up a side draw into the fir and aspen of the Tavaputs top.

*Nine Mile Canyon (km 32–65)*
- **Fremont rock art and granaries** placed where they can be seen from the train **(real: the canyon is famous for them)**.
- **The 1886 Army telegraph line and the Nine Mile wagon road** beside the track **(real)**: poles along the line, the road crossing and recrossing it, freighters' camps.
- **A big cattle outfit's ranch headquarters**, with its own stock pen and chute. Preston Nutter ran cattle in this country **(real; where his headquarters was is not checked)**.
- **The Nine Mile gravel pit** and its camp (above).

*Gate Canyon summit and Wells Draw (km 76–112), the emptiest stretch*
- **Sheep shearing pens and a wool siding** on the plateau. Sheep were big in the basin's economy, and wool is already one of the road's loads ([premise](premise.md)).
- **A section house and water stop near km 90**, with a windmill and pumphouse in the open country.
- **Gilsonite as a real small mine** rather than only a name: the premise's gilsonite stretch goal, brought onto the main line.

*Everywhere*
- **Section houses every 12–15 km.** Real roads had them, they are cheap, and each is a named place for the game's teleport list.

Claude's pick if only three: the Soldier Creek coal mine, the shearing pens and the section houses, one for each empty stretch, with no new town.

**Taking load off Myton:** the stockyard is the easiest industry to move out of Myton. Stock pens at Minnie Maud (and later on the branches, where the farms are) are more realistic than one big yard in town. Myton would keep the flour mill and elevator, the freight house, the team track and the lumber and coal dealer.

An earlier draft said the two climbs had 11–12 km with nowhere to pass. That came from scanning only for level ground and was wrong: both climbs have siding sites on the grade. How many to build is now a **design choice**:

- **Build them** for a line that runs a lot of trains, with meets on the mountain.
- **Leave the climbs bare at first**, as the original concept's gorge was ("no siding until the far end"), so each summit is worked one train at a time. The mid-climb sidings then come later, as traffic grows, and the player can build them in game.

## Why not the water-level route by Ouray?

Looked at 2026-12-07. On the elevation model, the easy way from Vernal to Dutch looks like the water grade: down to **Ouray** (1,424 m), down the Green River to the **mouth of Nine Mile Canyon** at Sand Wash (1,410 m), then up lower Nine Mile to Dutch (1,767 m) at well under 1%. That is roughly 140–150 km against about 114 km by Myton and Gate Canyon, but it would spare loaded ore trains the 4% Gate Canyon climb and leave Soldier Creek as the only summit. (Rough figures: straight-line distances and valley-floor elevations, not a routed line.)

**The story (author, 2026-12-07): the low route is flat but useless.** The Green below Ouray and the lower Nine Mile run in canyon country that a railroad can't get through at a sensible cost. The locating engineers looked, as the router did: earlier runs repeatedly rejected the more eastern lines that avoid Gate Canyon. So the road goes by Myton and over Gate Canyon, as the Army road did. This is the canon whether or not the real canyons are quite that bad.

## Real history the lore can lean on

Verified 2026-12-06:

- **The Nine Mile Road** was built in **1886** by the **9th Cavalry (Buffalo Soldiers)**. It supplied the roughly 300 soldiers at the new **Fort Duchesne** from the nearest railhead, **Price**. It ran through Nine Mile and Gate Canyons to "the Bridge", later Myton. Stage, mail, freight and telegraph traffic for the basin used it **until the Uintah Railway arrived around 1905**. A Price settler, John A. Powell, reportedly helped the Army locate the route. ([UHQ 1981](https://issuu.com/utah10/docs/uhq_volume49_1981_number1/s/133705), [HMDB marker](https://www.hmdb.org/m.asp?m=72729), [Visit Utah](https://www.visitutah.com/Articles/Buffalo-Soldier-Historic-Trail))
- **The Uinta Basin never got a railroad** apart from the Uintah Railway on its eastern edge. A 1919 proposal, Bamberger's Salt Lake & Denver from Provo to Craig, was rejected for lack of traffic. The UP and the D&RGW both claimed plans of their own and built neither. ([utahrails: Salt Lake & Denver](https://utahrails.net/utahrails/salt-lake-denver.php))
- **The modern Uinta Basin Railway** (approved 2021, since held up in court) studied a **"Wells Draw Alternative"**, which partly retraces the old road. ([Wikipedia](https://en.wikipedia.org/wiki/Uinta_Basin_Rail), [Trains](https://www.trains.com/trn/news-reviews/news-wire/stb-clears-path-for-uinta-basin-railway-project))

- **Harper** was a stage stop at the mouth of Argyle Canyon, first Lee Station, later a post office town; its log buildings survive. ([Wikipedia](https://en.wikipedia.org/wiki/Harper,_Utah), [Legends of America](https://www.legendsofamerica.com/harper-utah/), [Utah Outdoor Activities](https://utahoutdooractivities.com/ninemileharper.html))

So the fictional railroad is the one that was talked about for a century and never built. Ours got built, on the Army's road.

## How the original concept maps onto this

| MR&S (original concept) | Nine Mile route |
|---|---|
| Ewing's Forge: interchange with the Santa Fe, ore dock, dual platforms | Wellington: interchange with the D&RGW, the copper smelter, a transload dock between the two gauges (D5) |
| The Painted Desert run | Desert benches out of Wellington, plus the Wells Draw / Pleasant Valley run into Myton |
| Gorge entrance with a helper wye | Foot of Soldier Creek, and again at the foot of Gate Canyon |
| Bull Creek Bridge, the turnback up a side canyon | The loop or horseshoe needed at the Gate Canyon mouth |
| Dutch, the helper shop at the top of the falls | A helper base at the Gate Canyon / Nine Mile junction or at Soldier summit |
| Corona: hub, main shops, mills, branches | Myton: hub, main shops, branches up the basin rivers |
| Mount Royal over the north end | The Uinta Mountains on the northern skyline |

## Method and limits

`terrain-survey/align.py` and `ninemile.py` search on Copernicus GLO-30 elevation data, resampled to 60 m and smoothed to stand in for modest cut and fill:

- The search tracks the line's heading, so curves are limited to 45° of turn per step.
- The grade limit is soft. Steps over the limit cost a lot per metre of excess, and very steep steps are forbidden. "Heavy-work spots" (X on the map) are where at least 8 m of over-limit height builds up within 1 km. Expect a tunnel, a deep cut, or a loop there.
- GLO-30 is a surface model that includes trees and rock, so short-range grades are noisy. Trust averages over a kilometre or more, not 60 m spikes.
- **Curves fit the game.** `terrain-survey/curves.py` measures radius over a 120 m span. The tightest curve on the 4% main line is about **71 m (24.5°)**, at the Gate Canyon hairpin (km 70.8). That is just past `CarDefinition`'s 23° default (about 76 m) and well inside the 40° permissive limit (about 44 m). The basin lines: 147 m on the Vernal Subdivision, and 73 m on the copper branch's Uinta front climb (km 23–27) and at the top of the Mountain Home Branch. This is at sketch resolution, and real alignment work will change it.
- Tunnels and bridges are not modelled. This is a sketch: real station sites, curve radii and loop locations need a closer look.

To rerun: `python gnis.py -111.0 39.4 -109.85 40.4 gnis.json`, then `python ninemile.py <outdir> gnis.json`. It needs numpy, scipy, rasterio, matplotlib and numba.

## Open questions

- [x] **Name: Uintah & Western** (see [`naming.md`](naming.md)).
- [ ] Hub: Myton, Duchesne, or Myton with Duchesne as the first branch?
- [x] Ruling grade: **4%, as originally built.** The 3% line stays open for study wherever it is convenient, in case it turns out unexpectedly scenic (gorges, cliff-hung ledges, tunnels, bridges). Lore and gameplay: the 3% stretches become a **later line relocation**, built in the railroad's prosperous years to cut helper costs. Players could build it in game as a bypass, since the two lines differ only in a few stretches. *Reconfirmed 2026-12-06* after a brief switch to 3%-as-built: the upgrade is worth having in game. Caveat: the 3% loops in `ninemile-zoom-soldier.jpg` come from the old grid router, which overstated the work on the approach to Myton; `locate.py` on the climbs may find gentler 3% development. **Upgrade ladder (option, author 2026-12-06):** 4% as built, then 3%, and perhaps 2% on the climbs. 2% roughly doubles the climbing distance (about 28 km for Soldier Creek's 565 m, against 14 km at 4%), so it means loops or side-canyon development on the scale of the Rio Grande's Gilluly Loops.
- [x] **Switchbacks** (author, 2026-12-09): **not anywhere that has to carry more than one train at a time**, so never in the middle of the trunk lines (Wellington – Myton – Vernal). Fine on logging spurs, short mountain industry spurs (the Soldier Creek coal mine spur is a candidate), and potentially the **copper end of the Vernal Subdivision**, up the Uinta front to Dyer. Note the tension there: Dyer at T5 sends two or three ore trains a day, so a switchback climb has to be worked one train at a time, with meets at its foot or top.
- [x] **Grade policy** (author, 2026-12-06): 4% is the *maximum*, not the target. The locating engineers used 2–3% wherever it cost little more, and went to 4% only in the bad spots (upper Soldier Creek and the Gate Canyon wall). Example: on the approach to Myton the 3% line is barely more expensive than the 4% one, so the 3% line *is* the as-built line there. So the later upgrades only ease the 4% spots. **To do in `locate.py`:** add an operating-cost term on grade (and on rise and fall), so it uses steep grade only where that saves real construction, instead of running separate fixed-limit 3% and 4% locations.
- [ ] Where are the loop or horseshoe at Gate Canyon (km 70–73 hairpin) and the helper bases?
- [ ] Branches in the basin: which rivers, and what traffic each one carries.
- [x] Interchange: a **transload dock at Wellington** (author, 2026-12-06). Copper ore drops from narrow-gauge into standard-gauge hoppers, and coal goes the other way. No gauge-swapping. Wellington rather than Price because it is where the line meets the Rio Grande. Reaching Price would mean 9 km of narrow gauge alongside the standard gauge, and more Rio Grande to build on the map.
- [x] Premise and timeline: see [`premise.md`](premise.md).
- [ ] **Open:** a water-level "low line" by Ouray and lower Nine Mile, as a late milestone that takes ore off Gate Canyon? Parked: for now the low route is impassable (see above), and Myton is the route.
- [ ] How many sidings go on the climbs at first (see "Stations and sidings")?
