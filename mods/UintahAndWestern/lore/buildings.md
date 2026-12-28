# Buildings

Status: sources surveyed and pipeline proven, 2026-12-09. The look: strongly western. Unpainted or railroad-painted frame buildings, corrugated iron, false fronts, adobe and stone. Few trees.

## Where buildings come from

| Source | What we use it for | Notes |
|---|---|---|
| **Western Structures** (ours, `mods/WesternStructures`, `dibujaron/western-structures`) | **Most of the buildings**: enginehouses and shops, the Ewing Locomotive Works, the Mount Royal smelter, false-front stores, and since 2026-12-28 the depots, section houses, stores, hotels, brick blocks, barns, sheds and pens that came from the RTM Asset Pack | Parametric Blender scripts with CC0 textures, built headless through the Railroader ADK. Original work, so releasable |
| **Base game** (`scenery-structures00–02`) | Filler: frontier storefronts, 1860s farmhouse, tipples, conveyors, tanks, small railroad buildings | Always available |
| **BMR Building Assets** (Nexus 2339) | Maybe: timber docks, platforms and locomotive canopies | Needs BMR Placeable Lights and DLL mods; pins the game to exactly 0.6.3. Its brick buildings read as eastern |

**No longer used:** the RTM Asset Pack (`rtm.mow/asset-pack`, Nexus 1020), a 3.7 GB download for players. The map needed it until 2026-12-28 (scenery to-do, below).

Not usable: Strange Customs and UMM/FUSE packs (ALW Scenery Assets and others) are the pre-MoW ecosystem.

## Bespoke list

1. **Enginehouses**, from the parametric kit: Wellington (2 stalls, room for 2 more), Myton's terminal, Dutch, Mountain Home, Hanna. Done: 2 stalls; Myton's 3-stall roundhouse (`roundhouse.py`, radial), back shop and car shop (2026-12-13).
2. **Ewing Locomotive Works**: long erecting shop, standard gauge on one side and 3 ft on the other. Same kit, scaled up.
3. **Mount Royal smelter**: the landmark. See [wellington/README.md](wellington/README.md#the-smelter-in-the-draw) (Argo look, Garfield as a second reference). **Candidate found** (author, 2026-12-09): RTM's **Copper Concentrate Mill** (`rtm.mow.nick-building-pack/copper-concentrate-mill`) "looks near perfect" and is built for a hillside. So the plant itself may not need modelling. What may still be ours: the ore trestle and bins at the top, tall brick stacks (a concentrator has none, a smelter must), the slag dump, and coke and copper docks on the standard-gauge side.
4. **False-front towns** (Myton, Vernal, Roosevelt), since RTM's false fronts are only parts.
5. **Set-piece bridges**: the Duchesne at Myton ("the Bridge"), the 46 m Gate Canyon head trestle. Check RTM's truss and girder bridges first.
6. **Landmark depots** (author, 2026-12-09). **Wellington: first version done** (`ws-depot-union`: frame Victorian, clock tower and porch on the street end; see [wellington/README.md](wellington/README.md#west-end-the-wye-by-town)). The brief: a showpiece at one or both ends, with a junction-station feel, perhaps a little **Victorian tower**. Wellington's is already a **union depot between the gauges** (Rio Grande platform on one side, 3 ft on the other, [plan](wellington/README.md)), the natural junction station. Myton, the hub with River Jct, is the second candidate. RTM's WP&Y stations are too plain for this, so it is ours: frame, board-and-batten or stone, a corner or centre tower with a hipped or pyramid roof.

## Placing them

Map editor: the outline's Map Objects section → **Create Object** / **Add Prop** → pick from the catalog. Packs must be enabled under Mods → Manage Mods. Once the map places another pack's props, add that pack to `Info.json` as a required dependency (Western Structures is there).

**Scripted** (2026-12-11): `tools/scenery.py` lays dirt streets (the road builtin, with level crossings at the rails' height) and places props in rows facing them, checks clearances to track, streets and each other, and writes them into `Data/Map.json`. Footprints and fronts of the props used so far are in `tools/props.json`. First use: [Wellington's town](wellington/README.md#the-town-2026-12-11). For Myton and the line towns, write a `town.py` the same way.

## Scenery to-do

Recorded 2026-12-09. Order not chosen.

- [x] **Landmark depot at Wellington** (union depot, tower): first version built, 2026-12-09. Platforms done (timber island, tracks 9.5 m either side). Still to do: see it in game, a station name board, the street crossing.
- [x] A landmark depot at **Myton** (2026-12-13: `ws-depot-hq`, [myton/README.md](myton/README.md#the-railroads-buildings-2026-12-13)): the **headquarters depot** (author, 2026-12-09), because the general offices are at Myton ([premise.md](premise.md#headquarters)). Smaller footprint than Wellington's (that one is about 4× a base-game depot such as Bryson's; Myton about 2×), but two storeys: the station on the ground floor, the general offices upstairs, and the dispatcher's bay facing the main. Perhaps the same kit in another arrangement.
- [ ] **Station plans for the line towns**: track, depot, tank, section house and a few buildings for **Minnie Maud** (stock pen), **Harper** (stage barn as freight house, the inn), **Dutch** (helper base: engine house, wye, water), **Gilsonite**, and the two summits (wye, water, snow shed or tool house). Same method as [`myton/`](myton/README.md) and [`wellington/`](wellington/README.md): plan on the live terrain, then place. Mostly RTM lineside buildings plus base-game filler. Station list: [nine-mile-route.md](nine-mile-route.md#stations-and-sidings-first-cut).
- [x] **Soldier Creek coal mine**: the base game's Robinson Gap tipple and mine head, a mine office and a powder house, no camp (2026-12-12, `coalmine/scenery.py`). Site and track done 2026-12-12 at the km 29 horseshoe ([`coalmine/`](coalmine/README.md)). A milestone, so the spur and site are planned but not built at the start ([route](nine-mile-route.md#more-along-the-line-options)).
- [ ] **The towns themselves**: Wellington done (2026-12-11, [town](wellington/README.md#the-town-2026-12-11)). Next Myton, then Vernal and Roosevelt. Needs the false-front kit (bespoke item 4) for the main streets; base-game storefronts and farmhouses as filler.
- [ ] Line-side interest from the [options list](nine-mile-route.md#more-along-the-line-options): section houses every 12–15 km, the Nine Mile gravel pit, telegraph line and wagon road, rock art, shearing pens.
- [ ] Industry scenery: Mount Royal smelter extras (stacks, ore trestle, slag dump), Dyer mine and concentrator, Ewing works. (Ewing done 2026-12-16: WS `ewing.py`.)
- [x] Set-piece bridges (bespoke item 5): dropped (author, 2026-12-16); the game's timber trestles stay.
- [x] **Drop the RTM dependency** (author, 2026-12-23: "I wonder if we could wean ourselves off of it"). **Done 2026-12-28.** A new game loads without the RTM pack, and every kind of model but the gravel pile was looked at in it (the pit and the branch towns are not built at the start). All 1,174 RTM placements (49 models) are now 58 new Western Structures models (WS 0.3.0), except the Nine Mile tractor, now a base-game dump truck.
  - **Same footprints.** Each model is our own design, drawn to the footprint, front and origin of the RTM prop it replaces, so no layout, ground pad or station agent moved. The ten plain two-storey Terrah shops sat 1.59 m off their origin; ours are centred, so those origins moved and the buildings did not.
  - **Families.** The shed, barn and tool house were 72% of the placements, so they come in 3, 2 and 2 versions. `Scene.prop` picks one from the prop's position (`variants` in `tools/props.json`), the same one on every rerun; a labelled building takes the first.
  - **`Map.json` was swapped id by id, not regenerated**, because Harper's and Roosevelt's generators no longer give what the map has (the ground or the scripts have changed since), and a rerun would have moved those towns. The generators carry the new ids too. Dry runs of Wellington, Myton, Vernal and the other line towns give the map's objects back, apart from a few heights a few millimetres to centimetres off, the Grasshopper windmill, the Nine Mile bench pile, and one Wellington street, which differ for older reasons.
  - Milestones can unlock scenery by object key (`src/Progression.cs`, the Nine Mile pit), so a renamed key has to be changed there too.
  - Corner shops whose cross street is on their -Z side use the `-corner-left` blocks.
