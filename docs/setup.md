# Setting up on another PC

How to get everything here running on a PC that has Railroader 0.6.3 or later and nothing else: the Uintah & Western, the mods it needs, and the ones the author plays with. Written so that Claude Code can follow it from a clone of this repository.

Git holds the source, the map data and the definitions. It doesn't hold the terrain tiles (2.8 GB), the model packs built with Unity, or other people's mods. The first two are on this repository's [`setup-files` release](https://github.com/Dibujaron/NarrowGauge/releases/tag/setup-files); the third come from Nexus.

## What you need

- Windows, and Railroader 0.6.3 or later from Steam, **started once** so that `Documents\Railroader` exists, then closed.
- About 15 GB free.
- Git, the .NET SDK (8 or later; the author's PC has 9) and Python 3.10 or later. In PowerShell:

  ```
  winget install Git.Git Microsoft.DotNet.SDK.9 Python.Python.3.13
  ```

  Open a new terminal afterwards, so that they are on the path.

## Steps

1. Clone this repository into a folder of its own that can stay there, such as `C:\Users\<you>\dev`. The game reads the U&W map straight from the clone, and three more repositories are cloned beside it.

   ```
   git clone https://github.com/Dibujaron/NarrowGauge.git
   cd NarrowGauge
   ```

2. Run the setup script with the game closed. The download is about 1.5 GB.

   ```
   python tools/setup.py
   ```

   It builds the C# mods into `Documents\Railroader\ModDev`, links `ModDev\UintahAndWestern` to the clone, builds Railroad Hotel, Interactive Fast Forward and Long Hood Forward, and installs the terrain and the model packs. It ends with a list of what is there and what is missing. Run it again at any time, or with `--check` to only get the list.

3. Install the mods the list still calls missing. They are other people's, so they come from Nexus, by hand (a Nexus login is needed). Unzip each into `Documents\Railroader\Mods`, so that its `Info.json` is at `Mods\<mod>\Info.json`.

   | Mod | Version here | Needed for |
   |---|---|---|
   | [RTM Asset Pack](https://www.nexusmods.com/railroader/mods/1020) (`rtm.mow/asset-pack`), the file marked MOW ONLY | 6.8.3 | the U&W map: it doesn't load without it. A 3.7 GB download |
   | [Waypoint Queue](https://www.nexusmods.com/railroader/mods/1029) (`princeofpluto/waypointqueue`), the file marked MOW | 2.2.2 | the author's save, not the map |
   | [General Waybilling](https://www.nexusmods.com/railroader/mods/2081) (`crzbp/general-waybilling`) | 0.2.2 | the author's save, not the map |

4. Run `python tools/setup.py --check`. It should end with `all there`.

5. Start the game. For a new game, turn on Uintah & Western in **Mods** in the main menu (the mods it requires come with it) and start a new game on its map. For an existing save, load it: the game compares the mods with the ones the save was played with and offers to switch to them.

## The save

Steam Cloud carries saves (`Documents\Railroader\Saves`) between PCs on the same Steam account, so it should be there once Steam has synced. Close the game on the old PC first and let Steam finish. If Steam reports a conflict, take the newer one. Failing that, copy the `.railroad` file across.

- Industrial Railways isn't required by the map, but it draws the 2 ft trains at Dyer and the smelter, and games started with it have its cars in the save. The setup script installs it.
- The author's PC runs a development build of Waypoint Queue, version 0.0.0 (branch `feat/roster-status` of `Dibujaron/WaypointQueue`). With the Nexus version, the game says that the versions differ: choose to use the installed one.
- Mod settings (`Documents\Railroader\ModSettings`) and the game's preferences aren't in Steam Cloud.

## If something goes wrong

- **"Railroader not found"**: give the folder, `--game "D:\SteamLibrary\steamapps\common\Railroader"`.
- **The game keeps its data somewhere other than Documents**: `--home <folder>`.
- **The download fails**: run the script again; it goes on from the parts it already has. Without a usable connection, copy `uw-terrain.tar.xz` and `model-packs.tar.xz` from the old PC's `build\setup-files` and give their folder with `--files`.
- **A mod is missing in game**: look for its name in `%USERPROFILE%\AppData\LocalLow\Giraffe Lab LLC\Railroader\Player.log`.
- **Never build or replace a mod while the game is running**: it can crash it.

## Working on the mods there

Building and playing needs nothing more. For the rest:

- **Building by hand**: copy each mod's `Paths.user.example` to `Paths.user` and set its folders. `UintahAndWestern` needs only `RrInstallDir`; its DLL goes in its own folder. `Hostler` has no example file: give it both, with its own `ModDev\Hostler` as `ModOutputDir`.
- **Laying track or carving terrain**: the U&W's Python tools need `pip install numpy scipy pillow`, and a set of tiles from before the track was carved (`uw-terrain-precarve`, beside the clone). **Make that set before running `tools/roadbed.py`**: if it is missing, the script takes the already carved tiles for it, and old cuts and fills become permanent ground. Copy the folder from the old PC, or run `python tools/build_world_terrain.py --skip carve` in `mods/UintahAndWestern`, which fetches about 4,800 tiles first ([U&W README, Building the terrain](../mods/UintahAndWestern/README.md#building-the-terrain)).
- **Changing models**: Blender, Unity and the ADK, see [Western Structures](../mods/WesternStructures/README.md#build) and [White Pass Diesels](../mods/WhitePassDiesels/README.md).

## Keeping the release current

After the terrain or a model pack changes, on the PC that has them:

```
python tools/make_setup_files.py --upload
```

The archives go up in 100 MB parts; if it is interrupted, `--upload-only` goes on with the ones not there yet. Commit `tools/setup-files.json` (the checksums) with it. On a PC that is already set up, delete the old tiles or packs before running `tools/setup.py` again: it doesn't replace ones that are there.

The terrain is made from Mapterhorn elevation and ESA WorldCover 2021 land cover (© ESA WorldCover project, contains modified Copernicus Sentinel data, CC BY 4.0). The model packs' textures are CC0 or our own.
