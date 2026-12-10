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

1. **Enginehouses**, from the parametric kit: Wellington (2 stalls, room for 2 more), Myton's terminal, Dutch, Mountain Home, Hanna. Done: 2 stalls.
2. **Ewing Locomotive Works**: long erecting shop, standard gauge on one side and 3 ft on the other. Same kit, scaled up.
3. **Mount Royal smelter**: the landmark. See [wellington/README.md](wellington/README.md#the-smelter-in-the-draw) (Argo look, Garfield as a second reference). **Candidate found** (author, 2026-12-09): RTM's **Copper Concentrate Mill** (`rtm.mow.nick-building-pack/copper-concentrate-mill`) "looks near perfect" and is built for a hillside. So the plant itself may not need modelling. What may still be ours: the ore trestle and bins at the top, tall brick stacks (a concentrator has none, a smelter must), the slag dump, and coke and copper docks on the standard-gauge side.
4. **False-front towns** (Myton, Vernal, Roosevelt), since RTM's false fronts are only parts.
5. **Set-piece bridges**: the Duchesne at Myton ("the Bridge"), the 46 m Gate Canyon head trestle. Check RTM's truss and girder bridges first.

## Placing them

Map editor: the outline's Map Objects section → **Create Object** / **Add Prop** → pick from the catalog. Packs must be enabled under Mods → Manage Mods. Once the map places another pack's props, add that pack to `Info.json` as a required dependency.
