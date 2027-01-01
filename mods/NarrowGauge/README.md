# Narrow Gauge (base mod)

`dibujaron/narrow-gauge`. Track of any gauge in Railroader (MoW branch, 0.6.3 and later).

A map has a **default gauge**, and any segment can **override** it. Track is drawn at its own gauge: rails, ties (near and far), switches, bumpers, diamonds where both tracks have the same gauge, and the selection highlight.

The mod doesn't touch saves or multiplayer. Gauge is map data, and every client loads the same map.

**Cars run on one gauge.** A car on track of another gauge derails as soon as it moves, and the car placer refuses to put it there. Cars are standard gauge unless a mod tags or registers them as something else (see below).

**One car, several gauges.** A car that a mod builds for several gauges (a gauge family, see below) is listed once in the placer and the equipment window. The placer puts down the version for the track you click. In the equipment window the gauge follows **Deliver to**: you get the version for that interchange's track. Only an interchange with track of more than one of the car's gauges adds a **Gauge** dropdown. The placer's rows list the gauges each car comes in after its weight ("17T (Std, Cape, 3ft)"), since the placer can't know which track you'll click.

**The equipment window only offers what can be delivered.** A car with no gauge that any enabled interchange has track for isn't listed, so a 3 ft map doesn't offer standard-gauge locos.

**Industries order cars of their own track's gauge.** An industry on 3 ft track orders only 3 ft cars, and one on standard track only standard cars. If no car of the right gauge exists for an order's car type, the order fails with the game's "Could not order cars" message, naming the gauge. Waybills and the auto-destination picker also leave out industries on track of another gauge.

**Bought equipment goes to an interchange with track of its gauge.** The equipment window's **Deliver to** list only offers interchanges with track of the equipment's gauge, and the tender's too. An interchange can have track of more than one gauge. Equipment fits if its gauge is one of them, and on delivery it is placed on track of its own gauge. If no interchange fits, the window says so and **Purchase** stays disabled. The host also refuses an order for an interchange of the wrong gauge.

**Delivery points** are for a narrow-gauge system with no narrow-gauge connection. A delivery point is an interchange that only receives equipment you buy: the track where a standard-gauge train sets out the flatcar with your narrow-gauge stock on it. Industries don't order cars from it or ship cars to it, and other roads' cars can't be waybilled there. You can still buy equipment for delivery there and sell your own equipment from there. In the map editor, set an Interchange component's **Use** to **Equipment Only**.

## In the map editor

- **Track panel** (nothing selected): **Map Gauge** (a dropdown) sets the default. Underneath, **Gauge Breaks** counts the nodes where track of different gauges meets, and **Select Gauge Breaks** selects them.
- **Segment inspector**: the **Gauge** dropdown sets the selected segments. Choosing the map default clears the override.
- **Node inspector**: shows a warning when the node is a gauge break.
- **Turntable inspector**: the **Gauge** dropdown sets the bridge's gauge (it follows the map gauge unless set). The bridge model's rails are redrawn at that gauge.
- **Ballast**: the Track panel's **Narrow Gauge Ballast** sets the map's level for narrow-gauge track, and the segment inspector's **Ballast** sets selected segments. Choosing what a segment would get anyway clears its override. New track keeps the ballast of the track it joins, and subdivided or dissolved track keeps its own. Undoable.
- **Tie spacing**: the Track panel's **Narrow Gauge Tie Spacing** sets the distance between tie centres on the map's narrow-gauge track (**By gauge**, the default, or one spacing for all of it), and the segment inspector's **Tie Spacing** sets selected segments: 0.55 m (the game's), 0.6, 0.65, 0.75 or 0.9 m. It is inherited and cleared the same way as ballast. Undoable.
- **Tie width** (0.9.4): the Track panel's **Narrow Gauge Tie Width** sets how wide the ties are along the track on the map's narrow-gauge track (**By gauge**, the default, or one width for all of it), and the segment inspector's **Tie Width** sets selected segments: 6, 7, 8, 9 (the game's), 10 or 12 in. Switch timbers and headblock ties take the widest ties of the track they join. Inherited and cleared the same way as ballast. Undoable.
- **Switch stand inset** (0.9.4): on any gauge a switch stand keeps its standard-gauge distance from its rail. Where track centres are close (a tight loading gauge), bring stands in further: the Track panel's **Narrow Gauge Switch Stand Inset** sets it for the map's narrow-gauge switches, and the node inspector's **Switch Stand Inset**, under the game's Switch Stand side, sets a selected switch: −0.2, 0, +0.15, +0.3, +0.45 or +0.6 m closer to the rail than on standard gauge. Undoable.
- **New track takes the gauge of the track it joins.** That covers Create Segment and Extrude. Subdivide keeps the segment's gauge on both halves. Dissolve gives the merged segment the gauge of the first segment, the same way it takes that segment's other settings.

Every gauge edit can be undone and is saved with the map.

The editor offers every named gauge in a dropdown, widest first: Standard, 3 ft 6 in, metre, 3 ft, 800 mm, 2 ft 6 in, 2 ft 3 in, 2 ft and 600 mm. Any other width can be typed into `Map.json` in metres.

## Map.json

A top-level `narrowGauge` section:

```json
"narrowGauge": {
  "default": "3ft",
  "segments": { "S1a2b3c": "standard" },
  "deliveryOnly": [ "some-industry.interchange" ]
}
```

- **Gauge names**: `standard` (1.435 m), `3ft6in`, `metre`, `3ft`, `800mm`, `2ft6in`, `2ft3in`, `2ft`, `600mm`. A number in metres, such as `0.914`, also works, and so does a width in millimetres with the unit, such as `762mm` (the same as `2ft6in`) or `1067mm` (`3ft6in`).
- **deliveryOnly**: the interchanges that are delivery points, by identifier (`industry.component`). Renaming the industry or component in the editor updates the list.
- **ballast**: how much ballast narrow-gauge track shows, unless a segment says otherwise. `"full"` is the game's ballast (the default), `"light"` a narrower band (strength 1.0, width 0.7), `"minimal"` a thin band, about half the game's (0.9, 0.5), suited to logging and industry branches, and `"none"` ties in the dirt, as the game draws track that still needs ballasting. For finer control, `{ "strength": 0.9, "width": 0.7 }`: strength 0–1, width relative to the game's band. Standard-gauge track without an override keeps the game's ballast. *Tried in game 2026-12-10: 0.6 / 0.5 left only specks between the ties; 1.0 / 0.85 looked like full; 1.0 / 0.5 and 0.9 / 0.7 were named "light" and "minimal" the wrong way round, since width is the knob and 0.7 is the wider band (reported on Discord 2026-12-11, issue #3). Now light is 1.0 / 0.7 and minimal 0.9 / 0.5. Strength works almost like a switch (the terrain shader seems to threshold the mask), so width is the knob. **Close parallel tracks:** below full, the fading band edges overlap between tracks a few metres apart and the gap shows dirt blotches through gravel. Give yards Full per segment. The Base Map, laid out at standard-gauge track spacing, stays on full.*
- **ballastSegments**: per-segment ballast, by segment id, any gauge: `{ "S1a2b3c": "minimal" }`.
- **tieSpacing**: distance between tie centres on narrow-gauge plain track, in metres, unless a segment says otherwise (0.3–1.5). Leave it out to go by gauge: Cape and wider 0.55 m, 3 ft 0.6 m, 2 ft and narrower 0.65 m, linear in between. The game lays all track at 0.55 m. Real narrow gauge was tied about as closely (White Pass: over 3,000 ties per mile, about 0.54 m; Maine two-footers: reportedly 21–24 in, 0.53–0.61 m); what looked lighter was the smaller ties, which the mod now draws narrower (see How it works). The by-gauge default suits a line of its period; 0.75–0.9 m suits a scrappy branch or logging line. Standard-gauge track without an override keeps 0.55 m. Switches and diamonds take the closest spacing of the track they join, for their long timbers and leg ties alike. Bridges keep the game's 0.33 m: open-deck bridges were close-tied anyway. The Base Map's four maps use the by-gauge default.
- **tieSpacingSegments**: per-segment tie spacing, by segment id, any gauge: `{ "S1a2b3c": 0.9 }`.
- **tieWidth**: width of each tie along the track on narrow-gauge track, in metres, unless a segment says otherwise (0.1–0.4). Leave it out to go by gauge, scaled like the tie's length: Cape 0.195 m, 3 ft 0.18 m, 2 ft 0.15 m. The game's tie is 0.23 m (9 in); give a line that laid big ties `0.23` or more. Standard-gauge track without an override keeps 0.23 m. Switches, diamonds and switch stands' headblock ties take the widest of the track they join.
- **tieWidthSegments**: per-segment tie width, by segment id, any gauge: `{ "S1a2b3c": 0.2 }`.
- **switchStandInset**: how much closer to its rail a narrow-gauge switch's stand sits than on standard gauge, in metres, unless a switch says otherwise (−0.5–0.8; negative is further out). Leave it out for 0: the stand keeps its standard-gauge distance from its rail (it is already moved in by half the difference in gauge). Standard-gauge switches without an override stay where the game puts them.
- **switchStandInsetNodes**: per-switch inset, by node id, any gauge: `{ "N1a2b3c": 0.3 }`.
- **No section** means all standard gauge. The editor doesn't write a section for an all-standard map, so maps that never use this mod are left unchanged.
- **Layered maps**: the section works in a map's own `Map.json` on top of `mapLayers`. [Narrow Gauge Base Map](../NarrowGaugeBaseMap) is the vanilla base map with `"default": "3ft"`, rebuilt from the current base map on every load.

## For other mods

### Narrow-gauge cars without a DLL

A data-only equipment mod marks a narrow-gauge car with a tag in its definition's metadata:

```json
"metadata": { "name": "...", "tags": ["gauge:3ft"] },
"definition": { "kind": "DieselLocomotive", "visibleInPlacer": false, ... }
```

The tag takes any gauge name or number that `Map.json` accepts (`gauge:3ft`, `gauge:2ft`, `gauge:762mm`, `gauge:0.914`). Untagged cars are standard gauge. If a DLL also registers the car with `SetCarGauge`, the DLL wins.

**Narrow cars on close tracks** (0.9.8). The game takes every car as 3 m wide, whatever its model, so trains on parallel tracks collide when the track centres are 3 m apart or less. Tag a narrower car with the width of its body at its widest point, in metres: `"tags": ["gauge:762mm", "width:2.1m"]` (`width:2.1` and `width:2100mm` work too). Trains then pass when the track centres are further apart than half of one car's width plus half of the other's, so 2.1 m cars pass each other on tracks 2.2 m apart. The collision check, the auto engineer and the route search all use it. Untagged cars stay at 3 m, because the width can't be told from the gauge: many narrow-gauge cars, Kitbash's among them, are as wide as standard-gauge ones. Tag every car, locos and tenders included. The range is 0.5 to 3 m.

**Shipping several gauges.** Ship one definition per gauge, a standard-gauge one and tagged narrow ones, which can share the body model. Give the narrow ones `"visibleInPlacer": false`. Players without Narrow Gauge only see the standard one, and your mod needs no dependency on this one. A tagged car can't stay hidden while this mod is loaded. Tenders are never listed in the placer anyway.

**Gauge families.** To list the gauges as one car, tag every other gauge with the main definition's identifier: `"tags": ["gauge:3ft", "family:yourname/your-loco"]`. The main definition needs no tag. The placer and the equipment window then list the family once, under the main definition's name:

- The **placer** puts down the member that runs on the track under the cursor. If the family has no member for that gauge, the placer refuses the track as usual.
- In the **equipment window**, **Deliver to** lists every interchange with track of one of the family's gauges, and the stats, price, tender and purchase are for the member of the chosen interchange's gauge. An interchange with track of several of them adds a **Gauge** dropdown, starting at the map's default gauge. A family is only listed if some interchange can receive one of its members. Members that aren't for sale (no price) are left out; the main is still listed if another member is for sale.

Members are still separate definitions, so orders, prices, waybills and saves see them as before. Locos with tenders: put the tenders in families too (the tender of each gauge in the family of the main gauge's tender), and pair each loco with the tender of its own gauge. A family whose main definition isn't loaded isn't grouped.

Tags are read the first time anything lists car definitions after packs load or change, so Relay data scripts that add definitions are covered too.

### Bundling Narrow Gauge in your mod

The usual way is to list `dibujaron/narrow-gauge` in your `Info.json` dependencies and link to it. You may also carry a copy inside your own mod, so that players need only one download:

1. Copy `NarrowGauge.dll`, `0Harmony.dll`, `LICENSE.txt` and `0Harmony.LICENSE.txt` into your mod's folder. Don't rename the DLLs or change them.
2. Add the DLL to your `Info.json`: `"assemblies": ["NarrowGauge.dll"]`. If you have a DLL of your own that uses it, list `NarrowGauge.dll` first. Leave `dibujaron/narrow-gauge` out of your dependencies.

If a player has more than one copy, the game runs the first one it loads and refuses the others with "Assembly 'NarrowGauge' is already loaded" in its message log. That does no harm, but the copy running may be the older one. From 0.9.8 the running copy says so in the message log if a newer one is installed. Update your copy when a new version comes out.

### The DLL API

Reference `NarrowGauge.dll`, and add `dibujaron/narrow-gauge >=0.3.0` to the dependencies in your `Info.json`. The API is the public static class `NarrowGauge.TrackGauge`:

| Member | What it gives |
| --- | --- |
| `Of(TrackSegment)` | The segment's gauge, in metres between the rail heads. |
| `At(Location)` | The gauge at a location on the track. |
| `MapDefault`, `Standard`, `AnyNonStandard` | The map default, standard gauge (1.435), and whether any track is other than standard. |
| `BreakAt(TrackNode)` | The gauges meeting at a node, if they differ; empty otherwise. |
| `Same`, `Label`, `TryParse` | Compare, display and parse gauges. |
| `SetCarGauge(definitionId, gauge)` | Registers the gauge a car definition runs on. Call it when your mod loads. Unregistered and untagged cars are standard. |
| `OfCar(Car)`, `OfCarDefinition(id)` | The gauge a car runs on. |
| `SetCarFamily(id, family)` | Puts a definition in a gauge family, named by its main definition's identifier (see Gauge families). `null` leaves it. Wins over a `family:` tag. |
| `FamilyOfCarDefinition(id)`, `FamilyMemberFor(id, gauge)` | A definition's family (its main identifier, or null), and the member of that family for a gauge. |
| `Changed` | Event raised after a map load or a gauge edit in the editor. |

## How it works

The game's track builders read `Gauge.Standard` directly. Harmony transpilers redirect those reads to the gauge of whatever is being built: a segment, a switch, a bumper or a diamond. Ties are scaled by the game's own rule, tie length = gauge + 1 m, and by default their width along the track by the same factor, since narrow gauge mostly used smaller ties (standard 9 in; NZR sleepers 8 in; Maine two-footers 5–6 in): Cape 0.195 m, 3 ft 0.18 m, 2 ft 0.15 m. The map or a segment can set another width (`tieWidth`). Switch timbers and tie plates follow the width. Thickness is unchanged.

The switch stand is a prefab modelled around the standard-gauge centreline. On other gauges it is moved in by half the difference in gauge, so it stands as far from its rail as on standard gauge, and its headblock ties are shortened by the whole difference (issue #11). The switch stand inset moves it in further, with the headblock ties' stand end.

The rail head and rail height stay standard, so cars ride at the same height.

Two models have standard-gauge rails or flangeways baked in. The turntable bridge's rails are hidden and redrawn at the bridge's gauge, with planks over the old rail slots. The plank road-crossing pads in the base game's world are a short mesh bent along the track; on narrow-gauge track the mod hands the game a copy with the flangeway gaps moved in to the rails, the centre plank narrowed and the outer planks widened, so the pad keeps its width under the road.

## Home fleet (prototype)

A narrow-gauge line didn't swap cars with the outside world. Its cars couldn't leave its own rails, so it ran its own fleet, and loads crossed to standard-gauge cars at a transfer. The game's interchange model, where foreign cars spawn loaded and disappear when delivered, doesn't fit that. Its interchange yards are also far bigger than a transfer dock would be. Decision D20 in [`docs/open-questions.md`](../../docs/open-questions.md).

**On an interchange set to Home Fleet, industry orders are filled by cars the player owns.** Nothing spawns there. A shipper or consignee orders a car as usual, through that interchange, and the order stays open until one of the player's cars fills it.

In the map editor, an Interchange component's **Use** is **Freight**, **Home Fleet** or **Equipment Only**. In `Map.json`: `"narrowGauge": { "homeFleet": [ "industry.interchange" ] }`. Equipment you buy is still delivered there, and loads bought off-map (an engine-coal loader on the interchange) still work.

On a map with interchanges of more than one gauge, an industry uses those on its own gauge of track. If there is none, it uses any interchange its track connects to, as in the base game.

| The industry asks for | Freight interchange | Home Fleet interchange |
| --- | --- | --- |
| A load (a store wants merchandise) | A loaded car spawns at the interchange | The nearest **free** car of yours holding that load is waybilled to the store. Loads come from a **transfer dock**: an ordinary loader that orders your empties, fills them, and releases them full. |
| An empty (the dock, or an elevator, wants a car) | An empty spawns at the interchange | The nearest free empty of yours that fits is waybilled there |
| Take away an empty (the store has unloaded) | Waybilled to the interchange, where it disappears | Takes the oldest open order it can fill, or stays free where it is |
| Take away a load (grain loaded at the elevator) | Waybilled to the interchange | Takes the oldest open order for that load (a transfer dock unloader that ships grain off the line orders it), or stays free |

- **A free car** is yours, has no waybill and no standing auto destination, isn't held, isn't a maintenance-of-way car (car type `MW…`), and isn't off-map. Cars you have given standing destinations (the game's captive service) are left alone and follow them. Either destination is enough, **When Empty** or **When Loaded**, and the car inspector's Home Fleet section says so on such a car.
- **Specialized cars first** (0.9.3). Of the free cars that fit an order, the ones that can carry the fewest kinds of load are used first (a hopper or a tank car before a boxcar, which can take almost anything), the nearest of those.
- **Empties only for wanted loads** (0.9.3). An empty is sent to a loader only while an open order somewhere wants that load (not into the loader's own industry), less the cars already loaded with it or on their way to be loaded. A transfer dock's loaders produce on their own; without this they would take every free car for freight nobody has ordered.
- **Customers before transfer docks** (0.9.9). A transfer dock takes the line's loads all the time, so it always has an order open. A loaded car goes to a customer's order first, even if the dock's is older.
- **Only the surplus leaves the line** (0.9.9). When a customer on the line also buys a load (coal from a mine on the line), its loader calls for empties on the dock's behalf only once it has a reserve on hand, and only until it is back to about that. The reserve is one day's output at its current contract, at most half its storage. Customers' orders call for empties at any level. A load that nobody on the line buys ships as before.
- **The line's own shippers before the dock** (0.9.9). When a shipper on the line (an industry with a contract) and a transfer dock can both supply a load, empties go to the shipper for as many cars as it can fill within a day. The dock brings in only the rest.
- **Purchases that load in place** (0.9.5). A seller (`IndustrySeller`) on the interchange's industry sells from off the map: its stock is topped up to two car loads before every service, so it never runs dry. A car billed to it fills where it stands at the dock. Use it for the line's own purchases (coal, ballast, ties, rails) instead of an interchange purchase (`InterchangedIndustryLoader`), which takes the cars off the map at the next service and returns them full about a day later. The base game puts no sellers on interchanges, so its maps are unchanged.
- **Sellers are paid before they load** (0.9.6, every `IndustrySeller`, on any map). The game charges for a car when it is full, so a car pulled away part filled could leave unpaid. Now a car is charged for what it takes to fill it when loading starts, and isn't loaded until that is paid ("Can't load ... until it is paid for"). A car taken away part filled has been paid for in full.
- **Loads that stay put** (0.9.3). A load the company bought for itself, from an interchange purchase (`InterchangedIndustryLoader`) or an industry seller (engine coal, MoW ballast and ties), is never given an order: it waits for you. A load never goes back into the industry that loaded it, so one dock can both bring a load in and ship the line's own out.
- **Hold.** The car inspector's Operations tab has a **Home Fleet** section for your freight cars. **Hold** keeps a car from ever being given an order: use it for ordinary gondolas and flats in work service. **Hold All** and **Unhold All** do the same for every freight car coupled to it.
- **Release.** A car on its way, empty, to an order it was given can be released: its waybill is cleared, and the order goes to the nearest other free car that fits, or waits for one. The released car isn't sent to the same place again before the interchange's next service. Holding such a car releases it too.
- **When.** Industries place their orders at the interchange's service, as in the base game. An order is given to a free car that fits, nearest first, as soon as there is one. A car released between services takes an open order at once, whether an industry releases it or you do, by unholding it or clearing its When Empty and When Loaded destinations.
- **Waiting orders** (0.9.7). The interchange's panel opens with **Fleet Status**, which says whether any orders are short of cars and of which type, counts your spare cars, and names idle empties that never take orders because they are held or have a standing destination. **Waiting Orders** below it lists the open orders that need a car or have one, with their status (an order for a load that no car has been sent for yet is left out): "Short 1 boxcar", "Car available, assigned by 6:00", "Take UWR 303 to load", "UWR 303 loading, 22%". The ones that ask you to move a car are yellow. Only a "Short" row calls for another car. The console message after a service says the same, "3 cars assigned to orders. No orders are short of cars." There is no message if no cars were assigned and none are short. A transfer dock's standing orders for whatever the line ships out are never filled for good, so they aren't counted; the panel names them in a line below. Open orders are also asked for again when a saved game is loaded (the game doesn't save them), so a car released before the next service finds one.
- **Tenders are not freight cars** (0.9.7). The coal in an engine's tender no longer counts as a load ready to deliver, which had kept hoppers from being sent for coal.
- **Any load can be ordered.** The game only orders loads that can be imported; through a Home Fleet interchange any load can be, since it comes from your own cars.
- **Pay.** A car sent to an order pays when it arrives, loaded or empty, as a car from a base-game interchange does. A load pays by weight and by distance from where it was loaded. An empty pays the game's rate for the move, $60 and a little for weight and distance. A contract's bonus for timely delivery applies to both, and a worn car pays less. Cars that follow a standing destination (captive service) are paid as in the base game: the industry that unloads them pays for both legs, once a day at midnight.
- **A fixed fleet.** If orders pile up with no cars to fill them, the railroad needs more cars. Freight cars are bought in the equipment window like engines. The game only sells cars with a price, and some stock types have none (flatcars, the ore hopper, the G-50-9 gondola), so their narrow-gauge copies would have none either. A narrow-gauge freight car without a price is given one, by empty weight: $0.022 a pound, so a 35 ft wooden flatcar is $560. Standard-gauge cars are unchanged.
- **A transfer dock is small.** It is an ordinary loader (loads in) and unloader (loads out), with a few spots and storage behind them. The dock gang moves loads to and from standard-gauge cars off-screen. Throughput is set by the dock's rates and storage, not by track length.

How it works: industries still order through the interchange, so the game's own order accounting still sees the orders. At service, `Interchange.ServeInterchange` hands the interchange's orders to the home fleet instead of spawning, and puts the unfilled ones back. A car the player owns, released by `OpsController.WaybillCarToInterchange` (`OrderAwayEmpty`, `OrderAwayLoaded`), isn't waybilled to the interchange.

Prototype; not yet tried in game. Still to do:
- [ ] Test: one Home Fleet interchange, a loader and an unloader, a few owned cars.
- [ ] An empty storage track, so freed empties don't sit on industry spots.
- [ ] Pick the nearest car by route, not straight-line distance.
- [ ] **Source priority** set by the player. The line's own shippers now come before a transfer dock (0.9.9); a player who wants it the other way round can't say so.

## Passenger lines of different gauges

A narrow-gauge passenger line can start at a station on another line, with passengers changing trains there (0.9.7). The tracks don't need to connect.

The station where they meet is **one station with a track span on each gauge**, not two stations. In the map editor:

1. Select the station both lines share. Under **Track Spans**, create one span on each gauge's platform track.
2. List that station on both lines. On the narrow-gauge line it must be the first or the last station.
3. Give the main line the lowest **Order** of all the lines.
4. Give the narrow-gauge track its own interchange. The game sends passengers only to stops whose track leads to an interchange. One set to **Equipment Only** is enough.

What the mod changes, on maps with track of a non-standard gauge:

- **A branch can join another branch at such a station.** The game only lets a branch join the main line. Each junction still serves one branch.
- **Fares are paid across the change of gauge.** The game measures a fare along the track between the first span of each stop and pays nothing if no track connects them. For those rides the mod adds up the distance on each gauge. A fare the game can work out itself is unchanged.
- **The "no track connects" warning** compares platforms of the same gauge.

Passengers change trains by the game's timetable, which plans journeys with one change. Without a timetable, a car keeps passengers for any stop ticked on it, so on a narrow-gauge car tick only the stops on its own line.

None of this is written to the save. If any of it fails, the game's own result is used and the error is logged.

*Checked outside the game against its own line checks, not yet tried in game.*

## Not done yet

- **Transloading** without a home fleet. An industry orders cars for the gauge of its own track, so a standard-gauge industry on a narrow-gauge map still gets standard cars, which spawn at the interchange and can't get there. Set the interchange and the industries it serves to one gauge.
- **Diamonds** between tracks of different gauges.
- **Dual-gauge track** isn't in this mod, but McKeenMan22's [Dual Gauge Track (MOW)](https://www.nexusmods.com/railroader/mods/2787) adds it on top of this one. It puts a third rail in standard-gauge track, switches included, and needs Narrow Gauge 0.9.4 or newer. We haven't tested it ourselves, but we've heard it works OK.
- **Far-detail tie plates.** These are drawn by the tie shader at the standard rail spacing, so they sit a few centimetres off the rails. That is only visible at a distance where it doesn't matter.
- **Far-detail tie width.** The far ribbon draws ties from a baked standard-width (0.23 m) texture, so distant narrow-gauge ties keep the standard width.
- **Ballast and roadbed** keep the game's terrain carving. This is already narrower than standard ties.
- **Too much ballast for the era.** Author, 2026-12-08, flying the U&W: "I'm not sure narrow gauge had this much ballast. This is a cheaply laid line on very dry ground ... The ballast right now looks like a class-1 in 2026." A cheap 1900 narrow gauge was often laid on the graded earth itself, or on a thin layer of cinders or gravel, with the ties half buried. **First cut (2026-12-10): the `ballast` setting above.** How the game draws it: ballast is not a mesh but a terrain texture, chosen by the map profile's density graph from a "Track" mask that `RoadbedBuilder.BuildStructureMasks` paints along every segment, switch, bumper and diamond (`MaskModifier(MaskName.Track, 1f, CurveMaskDescriptor(curve, 0.25f, 6f, 0f, 0f))`; skipped while the segment's construction state has `NeedsBallast`). `BallastPatches` scopes the four mask builders to their gauge and scales those three numbers, or sets `NeedsBallast` for "none". Still to do: try it in game and tune "light"; an earth-coloured ballast would need a different terrain layer, which lives in the map profile (a Unity asset, not data), so it is harder. Note for MoW: with "none", ballasting a track that needs it changes nothing visible.

## Building

```
dotnet build -c Release
```

Copy `Paths.user.example` to `Paths.user` and point `ModOutputDir` at `Documents\Railroader\ModDev\NarrowGauge`. The build copies the DLL and `Info.json` there. If the game isn't in the default Steam library, also set `RrInstallDir`.
