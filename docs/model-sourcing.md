# Model Sourcing for the Proof-of-Concept Map

Status: first survey, 2026-12-06.

The question: which models can we easily get to run a first, exemplary map? The answer decides between a **real line** (needs stock that matches it) and a **freelance line** (kitbashed stock, but then the map is the hard part, because this game favours real terrain).

## Summary

1. **Free models of prototype American narrow-gauge locos barely exist, whatever the license.** No K-27, K-36, C-16, T-12 or Maine forney turned up as .blend/.fbx/.obj. Most hits are 3D-printing STLs (dense print geometry, scale-specific, varied licenses). The narrow-gauge models that do exist are European (e.g. the German BR 99 222, CC-BY-NC) or generic: [Narrow Gauge Railway Locomotive Pack (WIP)](https://sketchfab.com/3d-models/narrow-gauge-railway-locomotive-pack-wip-71889a62198f4860a1bd25295e78c92a), CC-BY, unfinished. **We should assume prototype D&RG and Maine stock is not available for free.** The obstacle is that the models don't exist, not their licenses (see "License policy").
2. **The base game roster is a rich kitbash source** (see below). Its K-35 Logging Mikado weighs about the same as a D&RG K-36.
3. **Geared and articulated community locos are the easiest conversions.** A Shay or Climax drives through its trucks, so there is no outside-frame problem: narrow the trucks and you are done. Railroader already has community Shay, Climax and 2-6-6-2ST mods. These need their authors' permission.
4. **The real Uintah Railway fits almost exactly.** It is a real 3 ft line with real terrain (Baxter Pass), and its roster was Shays, 2-8-0s and Baldwin 2-6-6-2Ts. Every one of those has a kitbash path (see "Candidate: the Uintah").

## The base game roster

From `Railroader_Data/StreamingAssets/AssetPacks/*/Definitions.json`. Weights are engine only (`weightEmpty`, lb). For comparison, a D&RG K-36 engine is about 187,000 lb and a K-27 about 135,000 lb.

| Pack | Loco | Weight (lb) | Narrow-gauge kitbash notes |
|---|---|---|---|
| `ls-282-k35` | K-35 Logging Mikado | 179,000 | **K-36-sized.** Outside-frame conversion gives a freelance K-37/K-36-style Mikado. |
| `ls-282-k28t` | K-28T Logging Tank Mikado | 168,000 | Tank 2-8-2; Uintah 2-8-2T analogue. |
| `ls-280-c25` | C-25 Consolidation | 123,600 | Narrow-gauge 2-8-0 (Uintah, D&RG C-class-ish). |
| `ls-260-g24` | G-24 Mogul | 112,000 | Narrow-gauge mogul. |
| `ls-262-g16` | G-16 Prairie | 90,000 | Small; good narrow-gauge size. |
| `ls-460-t17` | T-17 Ten Wheeler | 87,250 | **Closest base loco to a T-12.** |
| `ls-060-s23` | S-23 Switcher | 130,500 | Yard engine. |
| `ls-2442-l27` | L-27 Articulated (2-4-4-2) | — | Logging Mallet. |

Base cars that are already near narrow-gauge length (D&RG freight cars were about 30 ft / 9.1 m) and mostly ride on archbar trucks:

| Pack | Car | Length (m) | Truck |
|---|---|---|---|
| `ne-usra-wood` | Wood caboose | 9.1 | archbar.small |
| `ne-caboose01` | Caboose | 9.4 | andrews.type-a |
| `fm-flatcar03` | Flatcar | 10.45 | archbar.tatum |
| `gb-gondola03` | Gondola | 10.69 | archbar.tatum |
| `xm-boxcar05` | Boxcar | 10.98 | archbar.diamond |
| `xm-sou-class-su-36ft` | Boxcar | 11.3 | archbar.diamond |

These are still standard-gauge width (about 3 m against about 2.4 m for narrow-gauge cars). For cars, scaling the whole body along its width is probably acceptable. Cars are simple boxes, unlike locos.

## License policy for third-party models

The mod is free, so **NC (non-commercial) licenses are fine**. Conditions:

- **Don't let the mod earn money.** Opt files that contain NC assets out of Nexus Donation Points, and don't accept paid early access, Patreon-gated builds and the like for them. Ordinary Nexus hosting with ads is standard practice and is not our commercial use.
- **ND (no derivatives) is a blocker.** We must at least re-rig, re-scale and narrow models.
- **SA (share-alike)** applies to the model files only. Our derived model must carry the same license; our code can be licensed separately.
- **Attribution** is required by all CC-BY variants. Keep a credits file with the source URL, author and license for every model.
- 3D-printing STLs are legally usable when licensed this way, but they are rarely practical: print geometry needs retopology before it works in a game.

## Other games' mods

The well-loved D&RG engines exist mostly as **paid** content (Trainz payware, Train Sim Classic DLC like Clear Creek Narrow Gauge, Railroads Online's own roster). Free hobby modellers have largely gone to Minecraft's Immersive Railroading. Anything from another game needs its author's permission. Ripping game assets or other people's mods is out.

| Source | What | License | Usability |
|---|---|---|---|
| [D&RGW Narrow Gauge Locomotive Pack (IR)](https://www.curseforge.com/minecraft/texture-packs/d-rgw-narrow-gauge-locomotive-pack-ir) | D&RGW locos "from 0-6-0Ts to 2-8-2 Mikados" | "Custom License" (terms unread) | **Best lead.** IR models are OBJ, so they convert easily. Detail is Minecraft-grade but better than nothing. Read the license and ask the author. |
| [D&RGW Narrow Gauge Rolling Stock Pack (IR)](https://www.curseforge.com/minecraft/texture-packs/d-rgw-narrow-gauge-pack-ir) | D&RGW freight cars | "Custom License" | Same as above. |
| [IR – North American Narrow Gauge (Modrinth)](https://modrinth.com/resourcepack/ir-north-american-narrow-gauge) | Includes a K-36 | All rights reserved | Only with explicit permission. |
| [International Narrow Gauge 2ft Pack (IR)](https://www.curseforge.com/minecraft/texture-packs/international-narrow-gauge-2ft-pack) | 2 ft stock, possibly Maine | unchecked | Check for forneys. |
| Trainz DLS ([K-27 example](https://community.trainz.com/MT-0162575/Accucraft-12-830-Dog-House-K-27-Mudhen/)) | Many D&RG assets | Per-asset, usually no redistribution | Ask individual authors. |

## Licensing: base game assets

The base packs' `Info.json` have `"license": ""`. Redistributing modified copies of the game's meshes is legally murky.

**Runtime kitbash** avoids that. The mod ships no meshes. At load time it takes the game's own prefab and changes it: moves wheel transforms inward, narrows trucks, moves cylinder and rod groups, and if needed edits mesh vertices in memory. That brings back a small version of the "algorithmic conversion" idea, done per loco by recipe rather than automatically for every loco. Whether it is feasible depends on how the prefabs are split into parts (open question).

## Community mods

Known from the Nexus and Steam listings (not all pages could be fetched, so authors and licenses are unverified):

- Lima C-60-3 Shay, 60 t (Nexus)
- Climax C-70, 70 t (Nexus)
- "Lima Shay Class B" by HuskyDynamics (Steam)
- Baldwin 2-6-6-2ST Articulated Logger by MarquetteCreations ([Nexus 1033](https://www.nexusmods.com/railroader/mods/1033)), installed locally; packs `ls-2662-l42a`, `ls-2662-l50`
- Green Fox Works 0-4-0VB vertical-boiler geared loco
- Raider Locomotive Works freelance 2-6-6 tank

Any narrow-gauge version of these needs the author's permission. We could ship it as a patch that requires their mod, rather than redistributing their files.

## Decision: kitbash list and route

- First locos to narrow: **K-35, T-17, C-25, G-24, G-16** (D11).
- The real Uintah is ruled out: its curves are too tight for the game. The route is the freelance **Ewing & Northern** in the same area, on real terrain (D10). The Uintah notes below remain as reference for the E&N's character and roster.

## Reference: the Uintah

Real 3 ft line, Mack CO to Dragon/Watson UT, built to haul gilsonite. Famous for Baxter Pass: about 7.5 % grades and extremely tight curves.

| Uintah power | Role | Kitbash path |
|---|---|---|
| Shays | Baxter Pass freight | Community Shay with narrowed trucks (needs permission) |
| 2-8-0s | Atchee to Mack freight | Base `ls-280-c25`, narrowed |
| Baldwin 2-6-6-2T #50/#51 (1926/1928) | Replaced Shays over the pass | MarquetteCreations 2-6-6-2ST, narrowed (needs permission) |
| 2-8-2T | | Base `ls-282-k28t`, narrowed |

Sources: [Wikipedia](https://en.wikipedia.com/wiki/Uintah_Railway), [UtahRails](https://utahrails.net/utahrails/uintah.php).

Concerns:
- **Operations.** It is mostly a single-commodity line (gilsonite) plus passengers and general freight to the Uintah Basin. Is it more fun to operate than the WP&Y? Possibly: helper districts, a switchback-grade pass and a terminal-to-terminal mine run are distinctive. It still needs checking against the "not one giant gold mine" goal.
- **Curvature.** Baxter Pass curves were far tighter than the game's `CarDefinition.PermissiveMaximumCurveDegrees` (40°). We need to check what the game's track tools and physics accept.
- It is close to the "Ewing & Northern" idea: Uintah-like, but real, with real terrain.

## To explore

- [x] Look at base loco prefab hierarchies. Done: runtime kitbash works (see kitbash-anatomy.md).
- [ ] Check authors and licenses for the Shay, Climax and 2-6-6-2ST mods. Contact the authors if the Uintah is the route.
- [ ] How tight can track curves be in-game, and how do the game's curve limits behave below 40°?
- [ ] Look for any community modellers already doing narrow-gauge work (Railroader Discord).
- [ ] **3 ft open-top ore hopper** for the main train (lore: copper ore). The game's `rr/copper-ore` load only goes in `HM*` car types, so the narrowed hopper must keep an HM class. Start from the base game's HM hoppers (narrowed trucks).
- [ ] **Top-line power above the Kn-35** (noted 2026-12-09). U&W traffic is probably heavy enough that the Kn-35 shouldn't be the biggest engine. The heavier base-game locos look top-heavy as kitbashes. Candidates:
  - **Great Northern M-2 2-6-8-0** by Eilelwen of Elvish Locomotive Works ([Nexus 1032](https://www.nexusmods.com/railroader/mods/1032)). Looks right, and close enough to the Uintah / Sumpter Valley 2-6-6-2s to be plausible. It is old and needs updating first. That needs Eilelwen's agreement: probably an updated standard-gauge release first, then the 3 ft kitbash, either as an optional feature of this mod (active when Eilelwen's mod is installed) or as a separate add-on mod.
  - **Diesels.** WP&YR's are good, especially the shovelnoses. Might be easier to model from scratch than a steam loco. Search 2026-12-09: no free or open model of the GE shovelnose (90 class) or the DL-535E. All that exists is paid print shells (James Will's shovelnose on Shapeways; First Person Scale Models' DL-535E STL, $20), print geometry in any case, and Doggard's ArtStation shovelnose made for Studio 346's *Century of Steam* (another game's asset, so only usable with permission). Plan: model the body ourselves and put it on a base-game diesel (GP9 or F7) for trucks, sounds and controls. It must not look like an F7. If we do diesels, eventually both the shovelnose and the DL-535E. The FPSM DL-535E STL (firstpersonscalemodels.com/dl535e, $15) is a 1:87 shell plus fuel tank, with no license text on the site. It is fine as a reference for proportions; shipping a mesh derived from it needs the author's written permission (contact form on the site).
    - Both classes are C-C (six-axle), unlike the B-B GP9 and F7. The base-game SD7 (`ld-sd7`, `truck.emd.flexcoil`, 17.4 m, 360,000 lb) is C-C, so its truck narrowed by `TruckNarrower` could stand in until we model GE/ALCO trucks.
    - Separate idea (user, 2026-12-09): a GP9/SD7 on narrowed trucks as a Kitbash "what-if" EMD for 3 ft. EMD's export G-series (G8, G12 and others) ran on narrow gauge, so it is plausible. It would not be used for the WP&YR locos. Low priority: the G-series looks uninspiring.
    - Bodies modelled from scratch make these a separate mod (original models), not part of Kitbash. A base loco would contribute only the definition template, cab and controls, and possibly the truck. The SD7's EMD sounds are wrong for the ALCO 251 in both classes anyway.
    - **Drawings** (search 2026-12-09, none free online): published plans listed at [wpyphotos.com/pubplan.html](https://wpyphotos.com/pubplan.html) (2002 list): 90 class GE in HO, *Railroad Model Craftsman* 7/64, and S, *S Gaugian* 11/12-82; 101 class ALCO/MLW in HO, *Railroad Modeler* 3/76 and *Short & Narrow Rails* #23, and S, *S Gaugian* 9/10-82; both also in the *Narrow Gauge Data Book*. Sheet sets sold by the White Pass fan list ([whitepassfan.net](https://whitepassfan.net/fan-list/drawings/index.html), order by email or phone): LD-1a,b GE 90 class, 11.00; LD-2a,b,c ALCO 101 class, 16.50; plus postage. Books: Barrett, *Equipment of the White Pass & Yukon Route* (1996); *White Pass Plans* (Railhead Publications).
    - **Dimensions**, DL-535E ([Diesel Shop](http://www.thedieselshop.us/DataDL535EW.HTML)): 53'-5" over couplers, 37'-3" pilot to pilot, 40" wheels, 11'-0" truck wheelbase, hood 12'-8" high and 9'-6" wide, cab 13'-0". GE shovelnose builder roster: [Diesel Shop](https://thedieselshop.us/GE_Shovelnose.HTML) (36" wheels).
- [ ] **3 ft stock car** if we run stock trains. The base game has no stock car and no livestock loads. The community mod SCOLD (Standard Catalog of Load IDs) defines Sheep, Cows, Pigs, Livestock and Wool. Gilsonite, if used, would be our own sacked load carried in boxcars.
