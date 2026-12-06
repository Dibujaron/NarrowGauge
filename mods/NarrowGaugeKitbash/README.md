# Narrow Gauge Kitbash

`dibujaron/narrow-gauge-kitbash`: base-game steam locos rebuilt for 3 ft gauge, outside-frame style, the way a narrow-gauge shop would rebuild second-hand standard-gauge engines.

| Stock | Kitbash | |
|---|---|---|
| G-16 (2-6-2) | Gn-16 | |
| G-24 (2-6-0) | Gn-24 | |
| T-17 (4-6-0) | An-17 (4-4-0) | front driver removed |
| C-25 (2-8-0) | Cn-25 | |
| K-35 (2-8-2) | Kn-35 | |

How it works: when a loco's model loads, the mod copies its wheelset meshes (GPU readback, so non-readable bundle meshes work), moves the wheels in to 3 ft, keeps counterweights and crank pins outboard, and generates the outside frame and Hartford-style cranks. Brake shoes and pony/trailing wheels move in too. Nothing from the game is redistributed. Design notes: `docs/kitbash-anatomy.md`.

Status (0.1.0):
- The five are separate locos (`dibujaron/ls-262-gn16`, `ls-260-gn24`, `ls-440-an17`, `ls-280-cn25`, `ls-282-kn35`, each with a `dibujaron/lt-…` tender). `Scripts/Data.rl` defines them as variants of the stock definitions (`definitions.modifyAs`), so they reuse the stock models and options; the stock locos are untouched.
- Tender trucks are narrowed (`TruckNarrower`: outboard parts move in by Δ, the parts between the wheels are compressed).
- Freight cars and cabooses under 40 ft come as `dibujaron/<stock id>-n3` variants: the stock car on narrowed trucks, at stock body width (the locos keep standard-gauge width too). Their stock paint and lettering options don't carry over, because those scripts match on the stock identifiers.
- The Pullman 1900 open-platform coach also comes shortened (`CarShortener`: window bays cut out of the middle, underframe squeezed). There are two versions: 16 windows (53 ft) and 12 windows (42 ft). The stock MoW conversion of the coach (Pullman 1900 Open Platform Work Car) comes the same two ways: `dibujaron/mwx-pullman-lw-wood-19xx-16w-n3` (53 ft) and `dibujaron/mwx-pullman-lw-wood-19xx-n3` (42 ft).
- Track is still standard gauge: narrow track is the base mod's job (`dibujaron/narrow-gauge`). This mod will require it once it exists.

Build: copy `Paths.user.example` to `Paths.user`, set `ModOutputDir` (e.g. `Documents\Railroader\ModDev\NarrowGaugeKitbash`), then `dotnet build -c Release`. Log lines are prefixed `[NarrowGaugeKitbash]` in `Player.log`.
