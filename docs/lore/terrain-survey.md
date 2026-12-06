# E&N Terrain Survey

*"E&N" was the working name during the survey. The railroad is now the **Uintah & Western**; see [`naming.md`](naming.md).*

Status: first pass, 2026-12-06. Owner: the worldbuilding session.

**Decision (D15): Uinta Basin via Nine Mile Canyon.** Mono Basin was not quite the right vibe; Bear Lake was too fertile.

**Naming is open.** With the move, the railroad is probably no longer the "Ewing & Northern". The author likes *Ewing's Forge* and the other MR&S town names (Corona, Dutch, Bull Creek), so they can be reused as fictional names for places on the real terrain.

Railroader maps are built on real terrain, so the E&N story has to start from a real place. This survey looks for terrain that can tell the story in [`original-concept-mrs.md`](original-concept-mrs.md), as loosened by the author:

- **Required:** an interchange with a standard-gauge mainline, a **climb over mountains**, then a **descent into a valley where branches fan out** to mines and towns.
- **Nice to have:** a long straight desert run somewhere, and a **big lake** at the hub town.
- **Optional:** the gorge and the falls.
- **Location is open:** wherever the terrain fits, starting from a mainline west of the Rockies (D&RGW, AT&SF, SP, UP, LA&SL, WP).

## Method

`terrain-survey/survey.py` takes Copernicus GLO-90 elevation data (90 m, free, from AWS) for each candidate and produces:

- **Lowest possible pass:** the lowest summit that *any* route between the interchange and the hub has to cross (a minimax path). **This is the number to trust.** From it come the minimum climb and descent, and the **minimum length of 4% grade**, (climb + descent) / 40 m per km.
- **Sketch route:** a least-cost path that penalises grades above 4% and every metre of rise, drawn on a shaded-relief map with an elevation profile. **It is only a rough idea, not an alignment.** It knows nothing about curvature or loops and often wanders. Use it to see the general corridor.

Run it with `python survey.py <outdir> [candidate ...]`. It needs numpy, scipy, rasterio, matplotlib and scikit-image, and caches DEM tiles next to the script.

## Results

| Candidate | Interchange (road) | Lowest pass | Min climb / descent | Min 4% grade | Lake at hub | Desert straight | Branches fan out |
|---|---|---|---|---|---|---|---|
| [Mono Basin](terrain-survey/terrain-mono.jpg) | Hawthorne NV (SP, ex-C&C) | 2,193 m | 874 / 122 m | 25 km | **Mono Lake** | **Yes** (Walker Lake / Hawthorne flats, Adobe Valley) | **Yes**: Bodie, Aurora, Lundy, Mono Mills timber |
| [Bear Lake](terrain-survey/terrain-bear-lake.jpg) | Logan UT (UP, ex-Utah & Northern) | 2,194 m | 813 / 375 m | 30 km | **Bear Lake** | Weak (Cache Valley is farmland) | Yes, valleys round the lake; real phosphate |
| [Rabbit Valley / Fish Lake](terrain-survey/terrain-fish-lake.jpg) | Sigurd UT (D&RGW Marysvale branch) | 2,404 m | 809 / 252 m | 27 km | Fish Lake is *on the climb*, not at the hub | Weak | Yes: Fremont River valleys (Loa, Bicknell, Torrey) |
| [Uinta Basin via Nine Mile Canyon](terrain-survey/terrain-nine-mile.jpg) | Wellington/Price UT (D&RGW) | 2,275 m | 624 / 725 m | 34 km | No | **Yes** (Uinta Basin flats) | **Best**: Duchesne, Strawberry, Lake Fork, Uinta, Whiterocks, Ashley |
| [Uinta Basin via Strawberry Valley](terrain-survey/terrain-strawberry.jpg) | Heber UT (D&RGW Heber branch) | 2,440 m | 732 / 759 m | 37 km | Strawberry, but a reservoir from 1913 | Basin end only | As Nine Mile |
| [Uinta Basin over the Book Cliffs](terrain-survey/terrain-book-cliffs.jpg) | Mack CO (D&RGW) | 2,376 m | 996 / 750 m | 44 km | No | **Yes** | As Nine Mile |
| [Panguitch](terrain-survey/terrain-panguitch.jpg) | Cedar City UT (UP/LA&SL) | 2,461 m | 675 / 442 m | 28 km | Panguitch Lake, on the climb | No | Weak |
| [Ruby Valley](terrain-survey/terrain-ruby.jpg) | Elko NV (SP / WP) | 1,970 m | 424 / 144 m | 14 km | Ruby Lake (marsh) | **Yes** | Weak: one long linear valley |
| [Over the Uinta Mountains](terrain-survey/terrain-uinta-mtns.jpg) | Green River WY (UP Overland) | 2,086 m* | 223 / 459 m* | 17 km* | No | **Yes**, 100+ km of Wyoming | As Nine Mile, from the north |

\* The Green River cuts *through* the Uintas (Red Canyon / Browns Park, now partly under Flaming Gorge Reservoir), so the "lowest pass" is a water-level canyon route, not a mountain crossing. Crossing the range over the top (the US-191 line) means a summit around 2,500 m and well over 1,000 m of climb.

Elevations come from the DEM at the named points and are ±10–20 m.

### What the numbers say

- **Every good candidate needs 600–1,000 m of climb.** At 4% that is **25–45 km of grade** before any desert or branch line. Ruby Valley is the only modest one, and its low pass goes *around* the north end of the Ruby Mountains rather than over them, which fails the main requirement. Crossing the Rubies properly (Harrison Pass) puts it with the others.
- **Map size is not a constraint.** A real-length E&N is probably 60–120 km of main line. The author confirms that community maps of hundreds of miles exist, so full length is fine.
- **A lake at the hub:** only Mono and Bear Lake have one.
- **Fanning branches:** the Uinta Basin wins clearly. Several rivers come out of the Uintas into one basin, so a hub at Duchesne or Myton has natural branches in every direction.

## Real railroads we'd be displacing

From memory; verify before the lore depends on any of it.

| Candidate | Real railroads in the area | What the E&N displaces |
|---|---|---|
| Mono Basin | **Carson & Colorado** (3 ft, 1880s, Mound House – Hawthorne – Benton – Owens Valley; bought by SP 1900, north end standard-gauged ~1905, south end the 3 ft "Slim Princess" until 1960). **Bodie & Benton** (3 ft, 1881–1918, Mono Mills – Bodie logging line; never reached Benton or any connection). | **The most overlap.** The E&N is essentially "the Bodie & Benton that actually got built, connected and kept going." It sits in real narrow-gauge country, which helps plausibility but keeps it close to real history. |
| Bear Lake | **Utah & Northern** (3 ft, 1870s, through Cache Valley / Logan; standard-gauged ~1890 by UP). **Oregon Short Line** main line through Montpelier, east of the lake. No railroad ever ran in Logan Canyon or to Garden City. | Almost nothing. The interchange town was narrow-gauge country once, which is nice lore. |
| Rabbit Valley / Fish Lake | **D&RGW Marysvale branch** (Sevier Valley; reached Marysvale ~1900; abandoned 1980s). No railroad ever reached Wayne County. | Nothing. |
| Uinta Basin (Nine Mile, Strawberry, Book Cliffs) | **Uintah Railway** (3 ft, 1904–1939, Mack – Baxter Pass – Dragon/Watson; gilsonite). **D&RGW** main line (Mack, Price) and **Heber branch** (now the Heber Valley heritage railroad). **Price – Myton freight road** through Nine Mile Canyon (wagon). The Uinta Basin itself **never got a railroad**, despite repeated plans, including Moffat's Denver & Salt Lake. | Via the Book Cliffs: **directly replaces the Uintah.** Via Nine Mile or Strawberry: displaces nothing built and becomes "the Uinta Basin railroad that never happened", which is a strong premise. |
| Panguitch | **UP (LA&SL) Cedar City branch** (1923, Utah Parks Co. tourist traffic). D&RGW Marysvale branch ended short of Panguitch; extensions were proposed. | Nothing. |
| Ruby Valley | **SP** and **WP** main lines along the Humboldt. Nothing ever entered Ruby Valley. | Nothing. |
| Uinta Mountains | **UP Overland** main line at Green River. No railroad ever crossed the Uintas. | Nothing. |

## Assessment

Written before the decision; kept for the record:

1. **Mono Basin** has every requested feature: desert straight, big climb, lake at the hub, mining branches. Its cost is the overlap with the real Bodie & Benton and C&C.
2. **Uinta Basin via Nine Mile Canyon** has the best branch fan, a good desert, displaces nothing, has the "railroad that never was" premise, and is the eastern-Utah setting of the original mental model. It has no lake.
3. **Bear Lake** has the best lake and the cleanest history. It has the weakest desert, and the climb is big.

Rabbit Valley is a solid fallback. Panguitch, Ruby Valley and the Uinta Mountains crossing are weaker.

## Next steps

- [x] Author picks: Nine Mile Canyon (D15).
- [x] For Nine Mile: alignment study with 4% and 3% options and real names. See [`nine-mile-route.md`](nine-mile-route.md).
- [x] Map size: community maps run to hundreds of miles, so a full-length route fits.
- [ ] Verify the railroad history for the Uinta Basin row.
