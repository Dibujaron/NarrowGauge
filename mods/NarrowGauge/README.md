# Narrow Gauge (base mod)

`dibujaron/narrow-gauge`. Track of any gauge in Railroader (MoW branch, 0.6.3 and later).

A map has a **default gauge**, and any segment can **override** it. Track is drawn at its own gauge: rails, ties (near and far), switches, bumpers, diamonds where both tracks have the same gauge, and the selection highlight.

The mod doesn't touch saves or multiplayer. Gauge is map data, and every client loads the same map.

**Cars run on one gauge.** A car on track of another gauge derails as soon as it moves, and the car placer refuses to put it there. Cars are standard gauge unless a mod registers them as something else (see below).

**Industries order cars of their own track's gauge.** An industry on 3 ft track orders only 3 ft cars, and one on standard track only standard cars. If no car of the right gauge exists for an order's car type, the order fails with the game's "Could not order cars" message, naming the gauge. Waybills and the auto-destination picker also leave out industries on track of another gauge.

**Bought equipment goes to an interchange with track of its gauge.** The equipment window's **Deliver to** list only offers interchanges with track of the equipment's gauge, and the tender's too. An interchange can have track of more than one gauge. Equipment fits if its gauge is one of them, and on delivery it is placed on track of its own gauge. If no interchange fits, the window says so and **Purchase** stays disabled. The host also refuses an order for an interchange of the wrong gauge.

**Delivery points** are for a narrow-gauge system with no narrow-gauge connection. A delivery point is an interchange that only receives equipment you buy: the track where a standard-gauge train sets out the flatcar with your narrow-gauge stock on it. Industries don't order cars from it or ship cars to it, and other roads' cars can't be waybilled there. You can still buy equipment for delivery there and sell your own equipment from there. In the map editor, set an Interchange component's **Use** to **Equipment Only**.

## In the map editor

- **Track panel** (nothing selected): **Map Gauge** sets the default. Underneath, **Gauge Breaks** counts the nodes where track of different gauges meets, and **Select Gauge Breaks** selects them.
- **Segment inspector**: **Gauge** sets the selected segments. It reads "Gauge (map)" while they follow the map default. Choosing the map default clears the override.
- **Node inspector**: shows a warning when the node is a gauge break.
- **New track takes the gauge of the track it joins.** That covers Create Segment and Extrude. Subdivide keeps the segment's gauge on both halves. Dissolve gives the merged segment the gauge of the first segment, the same way it takes that segment's other settings.

Every gauge edit can be undone and is saved with the map.

The editor offers Standard, 3 ft and 2 ft. Other gauges can be typed into `Map.json`.

## Map.json

A top-level `narrowGauge` section:

```json
"narrowGauge": {
  "default": "3ft",
  "segments": { "S1a2b3c": "standard" },
  "deliveryOnly": [ "some-industry.interchange" ]
}
```

- **Gauge names**: `standard` (1.435 m), `3ft`, `2ft`, `3ft6in`, `metre`, `2ft6in`, `2ft3in`. A number in metres, such as `0.914`, also works.
- **deliveryOnly**: the interchanges that are delivery points, by identifier (`industry.component`). Renaming the industry or component in the editor updates the list.
- **No section** means all standard gauge. The editor doesn't write a section for an all-standard map, so maps that never use this mod are left unchanged.
- **Layered maps**: the section works in a map's own `Map.json` on top of `mapLayers`. [Narrow Gauge Base Map (test)](../NarrowGaugeBaseMap) is the vanilla base map with `"default": "3ft"`, rebuilt from the current base map on every load.

## For other mods

Reference `NarrowGauge.dll`, and add `dibujaron/narrow-gauge >=0.3.0` to the dependencies in your `Info.json`. The API is the public static class `NarrowGauge.TrackGauge`:

| Member | What it gives |
| --- | --- |
| `Of(TrackSegment)` | The segment's gauge, in metres between the rail heads. |
| `At(Location)` | The gauge at a location on the track. |
| `MapDefault`, `Standard`, `AnyNonStandard` | The map default, standard gauge (1.435), and whether any track is other than standard. |
| `BreakAt(TrackNode)` | The gauges meeting at a node, if they differ; empty otherwise. |
| `Same`, `Label`, `TryParse` | Compare, display and parse gauges. |
| `SetCarGauge(definitionId, gauge)` | Registers the gauge a car definition runs on. Call it when your mod loads. Unregistered cars are standard. |
| `OfCar(Car)`, `OfCarDefinition(id)` | The gauge a car runs on. |
| `Changed` | Event raised after a map load or a gauge edit in the editor. |

## How it works

The game's track builders read `Gauge.Standard` directly. Harmony transpilers redirect those reads to the gauge of whatever is being built: a segment, a switch, a bumper or a diamond. Plain-track ties are scaled by the game's own rule, tie length = gauge + 1 m.

The rail head and rail height stay standard, so cars ride at the same height.

## Not done yet

- **Transloading.** An industry orders cars for the gauge of its own track, so a standard-gauge industry on a narrow-gauge map still gets standard cars, which spawn at the interchange and can't get there. Set the interchange and the industries it serves to one gauge.
- **Diamonds** between tracks of different gauges.
- **Dual-gauge track.**
- **Far-detail tie plates.** These are drawn by the tie shader at the standard rail spacing, so they sit a few centimetres off the rails. That is only visible at a distance where it doesn't matter.
- **Ballast and roadbed** keep the game's terrain carving. This is already narrower than standard ties.

## Building

```
dotnet build -c Release
```

Copy `Paths.user.example` to `Paths.user` and point `ModOutputDir` at `Documents\Railroader\ModDev\NarrowGauge`. The build copies the DLL and `Info.json` there. If the game isn't in the default Steam library, also set `RrInstallDir`.
