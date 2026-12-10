# Narrow Gauge Kitbash

`dibujaron/narrow-gauge-kitbash`: base-game steam locos rebuilt for 3 ft gauge, outside-frame style, the way a narrow-gauge shop would rebuild second-hand standard-gauge engines.

| Stock | Kitbash | |
|---|---|---|
| G-16 (2-6-2) | Gn-16 | |
| G-24 (2-6-0) | Gn-24 | |
| T-17 (4-6-0) | An-17 (4-4-0) | front driver removed |
| C-25 (2-8-0) | Cn-25 | |
| K-35 (2-8-2) | Kn-35 | |
| P-18 (4-6-2) | Pn-18 | |
| L-27 (2-4-4-2) | Ln-27 | articulated: both engines narrowed, each with its own frame |

How it works: when a loco's model loads, the mod copies its wheelset meshes (GPU readback, so non-readable bundle meshes work), moves the wheels in to 3 ft, keeps counterweights and crank pins outboard, and generates the outside frame and Hartford-style cranks. Brake shoes and pony/trailing wheels move in too. Nothing from the game is redistributed. Design notes: `docs/kitbash-anatomy.md`.

Status (0.1.0):
- The kitbash locos are separate locos (`dibujaron/ls-262-gn16`, `ls-260-gn24`, `ls-440-an17`, `ls-280-cn25`, `ls-282-kn35`, `ls-462-pn18`, `ls-2442-ln27`, each with a `dibujaron/lt-…` tender). `Scripts/Data.rl` defines them as variants of the stock definitions (`definitions.modifyAs`), so they reuse the stock models and options; the stock locos are untouched.
- Paint and customize options carry over. Paint schemes match on car type, which the copies keep. Some stock scripts (G-16, G-24, L-27) register paint editors and Configurations panels (stack, headlight, pilot) for the exact stock identifier; `StockOptionSharing` repeats those registrations for the kitbash copies. A new copy in `Data.rl` needs an entry in its `Copies` map, unless it is a plain `dibujaron/<stock>-n3` car.
- Tender trucks are narrowed (`TruckNarrower`: outboard parts move in by Δ, the parts between the wheels are compressed).
- Freight cars and cabooses under 40 ft, plus the 40 ft skeleton log car, come as `dibujaron/<stock id>-n3` variants: the stock car on narrowed trucks, at stock body width (the locos keep standard-gauge width too).
- The Pullman 1900 open-platform coach also comes shortened (`CarShortener`: window bays cut out of the middle, underframe squeezed). There are two versions: 16 windows (53 ft) and 12 windows (42 ft). The stock MoW conversion of the coach (Pullman 1900 Open Platform Work Car) comes the same two ways: `dibujaron/mwx-pullman-lw-wood-19xx-16w-n3` (53 ft) and `dibujaron/mwx-pullman-lw-wood-19xx-n3` (42 ft).
- Requires the base mod (`dibujaron/narrow-gauge` >= 0.4.0), which owns the track gauge and keeps 3 ft cars out of standard-gauge industry orders (the `-n3` cars share car type and loads with stock). At load, `GaugeRegistration` registers every definition above (locos, tenders, `-n3` cars) as 3 ft through `NarrowGauge.TrackGauge.SetCarGauge`; unregistered cars count as standard gauge and derail on 3 ft track. A new definition in `Data.rl` must be added there too.

- **Map editor.** The game turns off every pack's `Data.rl` in the editor, because a `modifyMap` handler would be saved into the map being edited. Without `Data.rl`, none of the kitbash definitions exist there. `EditorDataScript` patches `AssetPackManager.LoadDefinitions` so this pack's `Data.rl` still runs in the editor. It only defines cars, and `modifyMap` stays off. The game's "Data.rl doesn't run in the editor" message for this pack is stale.

Build: build `mods/NarrowGauge` first (this project references its `bin/Release/NarrowGauge.dll`), then copy `Paths.user.example` to `Paths.user`, set `ModOutputDir` (e.g. `Documents\Railroader\ModDev\NarrowGaugeKitbash`), then `dotnet build -c Release`. Log lines are prefixed `[NarrowGaugeKitbash]` in `Player.log`.
