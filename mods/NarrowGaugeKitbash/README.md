# Narrow Gauge Kitbash

`dibujaron/narrow-gauge-kitbash`: base-game steam locos rebuilt for 3 ft gauge, outside-frame style, the way a narrow-gauge shop would rebuild second-hand standard-gauge engines.

| Stock | Kitbash | |
|---|---|---|
| G-16 (2-6-2) | Gn-16 | |
| G-24 (2-6-0) | Gn-24 | |
| T-17 (4-6-0) | An-17 (4-4-0) | front driver removed |
| C-25 (2-8-0) | Cn-25 | |
| K-35 (2-8-2) | Kn-35 | |
| P-18 (4-6-2) | Pn-20 | superheated, 200 psi: 20,000 lbf, ~1,000 hp (id still `pn18`) |
| L-27 (2-4-4-2) | Ln-27 | articulated: both engines narrowed, each with its own frame |

How it works: when a loco's model loads, the mod copies its wheelset meshes (GPU readback, so non-readable bundle meshes work), moves the wheels in to 3 ft, keeps counterweights and crank pins outboard, and generates the outside frame and Hartford-style cranks. Brake shoes and pony/trailing wheels move in too. Nothing from the game is redistributed. Design notes: `docs/kitbash-anatomy.md`.

**Gauges (0.2.0).** Locos are 3 ft only. Freight cars, cabooses and the shortened Pullmans also come in 3 ft 6 in (Cape) and, since 0.3.0, metre. Each is one entry in the placer and the equipment window, through the base mod's gauge families (>= 0.8.0): the placer puts down the version for the track clicked, and the equipment window sells the version for the delivery interchange's track.
- Freight cars and cabooses: the stock car is the main, so a hopper is one entry offering standard, 3 ft 6 in, metre and 3 ft. If the stock car has no price (flatcars, the ore hopper), only the narrow gauges are for sale.
- Shortened Pullmans: the 3 ft version is the main; they are different cars from the stock coach. Names are short enough to read in the lists ("Pullman Coach, 42 ft").
- Ids: the 3 ft ids are unchanged from 0.1.x (saves name them). Cape versions add `-3ft6in`, metre versions `-metre`; the 42 ft Pullmans at those gauges are `-12w-3ft6in` and `-12w-metre`.
- `GaugeRegistration.cs` lists every definition `Scripts/Data.rl` makes, with its gauge, stock source and family. The narrowers, `TruckPatch`, `CarShortener` and `StockOptionSharing` all read that table, so a new definition goes in both places. The narrowing amount (`WheelsetNarrower.Delta`) follows each car's gauge, and the mesh caches key on it.
- **Why no Cape or 2 ft locos (tried 2026-12-11).** At 3 ft 6 in the drivers move in only ~0.18 m and land in the stock frame plates (on the T-17, a mesh at |x| 0.45-0.65 along the whole driver span); at 3 ft they clear them. At 2 ft, standard-width bodies on ~0.41 m-narrowed wheels look wrong, locos and cars alike. Metre (~0.22 m in) is no better. A Cape or metre loco would need the stock frame squeezed or hidden first. `Data.rl`'s loco functions still take a gauge.

Status (0.1.0):
- The kitbash locos are separate locos (`dibujaron/ls-262-gn16`, `ls-260-gn24`, `ls-440-an17`, `ls-280-cn25`, `ls-282-kn35`, `ls-462-pn18`, `ls-2442-ln27`, each with a `dibujaron/lt-…` tender). `Scripts/Data.rl` defines them as variants of the stock definitions (`definitions.modifyAs`), so they reuse the stock models and options; the stock locos are untouched.
- Paint and customize options carry over. Paint schemes match on car type, which the copies keep. Some stock scripts (G-16, G-24, L-27) register paint editors and Configurations panels (stack, headlight, pilot) for the exact stock identifier; `StockOptionSharing` repeats those registrations for the kitbash copies. They are found through `GaugeRegistration`.
- Tender trucks are narrowed (`TruckNarrower`: outboard parts move in by Δ, the parts between the wheels are compressed).
- Freight cars and cabooses under 40 ft, plus the 40 ft skeleton log car, come as `dibujaron/<stock id>-n3` variants: the stock car on narrowed trucks, at stock body width (the locos keep standard-gauge width too).
- **Pulpwood in the 35 ft wooden gondola (0.3.1, issue #7).** The game picks a load's model by whether the model's minimum size fits the car's load space (`LoadModelVolume`), else it shows the generic crates. The stock gondola's space is 1.3 m tall and the pulpwood model needs 1.8 m, so pulpwood showed as crates. The kitbash copies (`gb-gondola3-n3`, `-3ft6in`, `-metre`) raise it to 1.9 m, the stock steel pulpwood rack's own: the pile stands above the sides. This gondola is Kitbash's pulpwood car. The steel rack (`fb-pulpwood-1953`, the only pulpwood car since MoW removed the wooden one) was tried narrowed and dropped: the narrowed wheels clip its frame, and it looks too modern for a narrow-gauge line. Ties, rails and crates now keep their height instead of being squashed, and lumber shows as lumber. The stock standard-gauge gondola is unchanged and still shows crates. The G-50-9 steel gondola (GS) can't carry pulpwood at all: the load is for car types FP and GB.
- **Curves (0.4.0).** Kitbash locos, tenders and cars take curves down to 40° (about 44 m radius) at full curve speed; the Ln-27 45°. Without `maximumCurveDegrees` the game gives a car 23° and a steam loco a limit derived from its wheelbase, with pony and trailing trucks counted as rigid (stock K-35 21°, C-25 19°), and a train slows to 5 mph at 15° past its lowest limit. **0.4.1:** the big engines (Cn-25, Kn-35, Pn-20) take 30° (about 58 m), about what real 3 ft Consolidations and Mikados ran on; they keep the stock wheelbase, longer than a real 3 ft engine's. Below the limit the speed is the track's own (`143 × deg^-0.57` mph, less 3 mph or 20%), the same for every engine: about 15–17 mph on a 58 m curve.
- The Pullman 1900 open-platform coach also comes shortened (`CarShortener`: window bays cut out of the middle, underframe squeezed). There are two versions: 16 windows (53 ft) and 12 windows (42 ft). The stock MoW conversion of the coach (Pullman 1900 Open Platform Work Car) comes the same two ways: `dibujaron/mwx-pullman-lw-wood-19xx-16w-n3` (53 ft) and `dibujaron/mwx-pullman-lw-wood-19xx-n3` (42 ft).
- Requires the base mod (`dibujaron/narrow-gauge` >= 0.8.0 since 0.2.0), which owns the track gauge and keeps 3 ft cars out of standard-gauge industry orders (the `-n3` cars share car type and loads with stock). At load, `GaugeRegistration` registers every definition above (locos, tenders, `-n3` cars) as 3 ft through `NarrowGauge.TrackGauge.SetCarGauge`; unregistered cars count as standard gauge and derail on 3 ft track. A new definition in `Data.rl` must be added there too.

- **Map editor.** The game turns off every pack's `Data.rl` in the editor, because a `modifyMap` handler would be saved into the map being edited. Without `Data.rl`, none of the kitbash definitions exist there. `EditorDataScript` patches `AssetPackManager.LoadDefinitions` so this pack's `Data.rl` still runs in the editor. It only defines cars, and `modifyMap` stays off. The game's "Data.rl doesn't run in the editor" message for this pack is stale.

Build: build `mods/NarrowGauge` first (this project references its `bin/Release/NarrowGauge.dll`), then copy `Paths.user.example` to `Paths.user`, set `ModOutputDir` (e.g. `Documents\Railroader\ModDev\NarrowGaugeKitbash`), then `dotnet build -c Release`. Log lines are prefixed `[NarrowGaugeKitbash]` in `Player.log`.
