# Buildings

Status: sources surveyed and pipeline proven, 2026-12-09. The look: strongly western. Unpainted or railroad-painted frame buildings, corrugated iron, false fronts, adobe and stone. Few trees.

## Where buildings come from

| Source | What we use it for | Notes |
|---|---|---|
| **RTM Asset Pack** (MoW, `rtm.mow/asset-pack`, Nexus 1020) | **Lineside buildings**: the WP&Y set (Carcross station, section houses, general store, coal bin; Summit and Whiteshore stations). Author's verdict: "B+ models, perfectly good for us" | 3.7 GB dependency for players. EULA: personal and non-commercial, no modifying its assets; using it as a dependency with credit is allowed. Its false fronts are only building parts, not usable as is. Its **Copper Concentrate Mill** is the smelter candidate (below). Also has stockyards, water towers, coaling trestles, an ore dumper and other mills: not yet looked at in game |
| **Western Structures** (ours, `mods/WesternStructures`, `dibujaron/western-structures`) | **Bespoke**: frame enginehouses (done: 2 stalls), then the Ewing Locomotive Works, the Mount Royal smelter, false-front towns | Parametric Blender scripts with CC0 textures, built headless through the Railroader ADK. Original work, so releasable |
| **Base game** (`scenery-structures00–02`) | Filler: frontier storefronts, 1860s farmhouse, tipples, conveyors, tanks, small railroad buildings | Always available |
| **BMR Building Assets** (Nexus 2339) | Maybe: timber docks, platforms and locomotive canopies | Needs BMR Placeable Lights and DLL mods; pins the game to exactly 0.6.3. Its brick buildings read as eastern |

Not usable: Strange Customs and UMM/FUSE packs (ALW Scenery Assets and others) are the pre-MoW ecosystem.

## Bespoke list

1. **Enginehouses**, from the parametric kit: Wellington (2 stalls, room for 2 more), Myton's terminal, Dutch, Mountain Home, Hanna. Done: 2 stalls; Myton's 3-stall roundhouse (`roundhouse.py`, radial), back shop and car shop (2026-12-13).
2. **Ewing Locomotive Works**: long erecting shop, standard gauge on one side and 3 ft on the other. Same kit, scaled up.
3. **Mount Royal smelter**: the landmark. See [wellington/README.md](wellington/README.md#the-smelter-in-the-draw) (Argo look, Garfield as a second reference). **Candidate found** (author, 2026-12-09): RTM's **Copper Concentrate Mill** (`rtm.mow.nick-building-pack/copper-concentrate-mill`) "looks near perfect" and is built for a hillside. So the plant itself may not need modelling. What may still be ours: the ore trestle and bins at the top, tall brick stacks (a concentrator has none, a smelter must), the slag dump, and coke and copper docks on the standard-gauge side.
4. **False-front towns** (Myton, Vernal, Roosevelt), since RTM's false fronts are only parts.
5. **Set-piece bridges**: the Duchesne at Myton ("the Bridge"), the 46 m Gate Canyon head trestle. Check RTM's truss and girder bridges first.
6. **Landmark depots** (author, 2026-12-09). **Wellington: first version done** (`ws-depot-union`: frame Victorian, clock tower and porch on the street end; see [wellington/README.md](wellington/README.md#west-end-the-wye-by-town)). The brief: a showpiece at one or both ends, with a junction-station feel, perhaps a little **Victorian tower**. Wellington's is already a **union depot between the gauges** (Rio Grande platform on one side, 3 ft on the other, [plan](wellington/README.md)), the natural junction station. Myton, the hub with River Jct, is the second candidate. RTM's WP&Y stations are too plain for this, so it is ours: frame, board-and-batten or stone, a corner or centre tower with a hipped or pyramid roof.

## Placing them

Map editor: the outline's Map Objects section → **Create Object** / **Add Prop** → pick from the catalog. Packs must be enabled under Mods → Manage Mods. Once the map places another pack's props, add that pack to `Info.json` as a required dependency (done for RTM and Western Structures, 2026-12-11).

**Scripted** (2026-12-11): `tools/scenery.py` lays dirt streets (the road builtin, with level crossings at the rails' height) and places props in rows facing them, checks clearances to track, streets and each other, and writes them into `Data/Map.json`. Footprints and fronts of the props used so far are in `tools/props.json`. First use: [Wellington's town](wellington/README.md#the-town-2026-12-11). For Myton and the line towns, write a `town.py` the same way.

**Terrah's windows** (2026-12-11): Terrah's City Structures (RTM) render their glass flat white: the `window` material has its white spec/gloss map in the base-colour slot. `src/TerrahWindows.cs` repairs those materials as each prop loads (dark glass), only where that fault is present; worth reporting to the pack's author.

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
- [ ] **Drop the RTM dependency** (author, 2026-12-23: "I wonder if we could wean ourselves off of it"): it is a 3.7 GB download for players and the map uses it only for props (no track, ops or industry needs it). Count from `Data/Map.json`, 2026-12-23: **1,174 RTM placements of 49 models**, beside 2,238 base-game and 848 of our own. Three models are 72% of them, all farmstead and town filler (the `lt-farm-*-farmsteads`, `my-town-town`, `we-town-town`, `ve-town-houses` folders): `nick-building-pack/wp-y-carcross-shed` 441, `rex-house-pack4/rex-am-barn` 234, `nick-building-pack/wp-y-carcross-maintenance-shed` 172. The other 46 are mostly named buildings placed once to a few times: Wellington's hotel, bank and express office, the WP&Y section houses, stations (Summit, Carcross, Whiteshore), stores, churches, company houses, Terrah's urban shops (65), blacksmith shops, stockyards, lumber piles (11), gravel piles (2), a tractor (1). Plan: a parametric shed, barn and maintenance shed in Western Structures first, then the named buildings (ours or base-game stand-ins); add each to `tools/props.json` and rerun the town and farmstead generators rather than editing `Map.json`; then drop `rtm.mow/asset-pack` from `Info.json`, `tools/setup.py` and `docs/setup.md`, and `src/TerrahWindows.cs` with the Terrah shops. The smelter candidate (Copper Concentrate Mill, bespoke item 3) was never placed, so nothing there.
