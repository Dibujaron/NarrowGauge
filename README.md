# NarrowGauge

Narrow-gauge railroading for Railroader (0.6.3 and later, the Maintenance of Way update). Many of the most scenic and most operationally interesting railroads were narrow gauge; these mods bring them to Railroader.

## Mods

Released on Nexus Mods:

- **[Narrow Gauge](mods/NarrowGauge/README.md)** (`dibujaron/narrow-gauge`, [Nexus](https://www.nexusmods.com/railroader/mods/2607)): the base mod. Track of any gauge, set per map and per segment, editable in the map editor; cars kept to their own gauge; Home Fleet interchanges for a captive fleet; ballast levels per segment.
- **[Narrow Gauge - Kitbashed Equipment](mods/NarrowGaugeKitbash/README.md)** (`dibujaron/narrow-gauge-kitbash`, [Nexus](https://www.nexusmods.com/railroader/mods/2609)): base-game steam locos, freight cars and coaches rebuilt for 3 ft, metre and 3 ft 6 in (Cape) gauge.
- **[Narrow Gauge - Base Maps](mods/NarrowGaugeBaseMap)** (`dibujaron/narrow-gauge-base-map`): the base game map with every track narrow gauge, as four maps (3 ft, metre, 3 ft 6 in, 2 ft): testbeds and example map setups.

In progress:

- **[Uintah & Western](mods/UintahAndWestern/README.md)** (`dibujaron/uintah-and-western`): a 3 ft railroad on real Utah terrain (map and lore).
- **[Western Structures](mods/WesternStructures/README.md)** (`dibujaron/western-structures`): parametric western railroad buildings (Blender scripts, built with the Railroader ADK), starting with a frame enginehouse.
- **[White Pass Diesels](mods/WhitePassDiesels/README.md)**: original models of the White Pass & Yukon GE shovelnose diesels.
- **[Three Foot Steam](mods/ThreeFootSteam/README.md)** (name provisional): original models of prototype 3 ft steam, starting with the Sumpter Valley 2-6-6-2. Nothing modelled yet.

`docs/` and `tools/` at the root are shared and for development only. Design decisions are in [docs/open-questions.md](docs/open-questions.md).

## Setting up on a new PC

[docs/setup.md](docs/setup.md): from a Railroader install and a clone of this repository to the Uintah & Western running, mostly with one script (`python tools/setup.py`).

## Building

Each C# mod builds with `dotnet build -c Release` from its folder, after copying its `Paths.user.example` to `Paths.user` and pointing it at your Railroader install and ModDev folder. See each mod's README.

## License

[MIT](LICENSE). Contributions, bug reports and ideas are welcome: open an issue or a pull request.

No game assets are included: the mods build their equipment and maps from the player's own install at load time.
