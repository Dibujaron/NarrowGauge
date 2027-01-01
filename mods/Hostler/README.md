# Hostler

A scripting and test harness for Railroader modders. A hostler moves engines around the terminal on
someone else's orders; this one moves the camera, loads saves and takes pictures for a script.

Hostler does nothing unless the game is started with `-hostler` (port 47250) or `-hostler=PORT`.
Then it listens on `127.0.0.1` only. It patches nothing and ships no Harmony.

## Two copies of the game

Hostler's tools work on a second copy of the game, the test copy, so the player's own (main) one can be played meanwhile.
Both run from the same install. The test copy is started with the game's `-homedir` option, which gives it its own saves,
mods, ModDev, preferences and log.

| | Test copy (the default) | Main copy |
|---|---|---|
| Home | `RR_TEST_HOME`, or the path in `tools/home.user`, or `Documents\RailroaderTest` | `Documents\Railroader` |
| Start | `python tools/launch.py` | Steam, or `python tools/play.py` while the test copy runs; `launch.py --main` only when the player asks |
| Hostler port | 47250 | 47251 |
| Gets a build from | `dotnet build`, `build.sh` | `python tools/copies.py promote PACK` |

```
python tools/launch.py --load dev-test-prod-railroad
curl -s localhost:47250/status
python tools/copies.py promote                          which packs differ
python tools/copies.py promote UintahAndWestern --wait  copy one once the main game closes
```

Steam counts the test copy as Railroader, so its Play button is blocked while that one runs. The game quits under any other
app id, so the test copy can't avoid this. `tools/play.py` starts the main copy either way, through Steam when it can and from
the exe when it can't; `play.py --shortcut` puts it on the desktop.

The first launch makes the test home from the main one (`copies.py setup`; run it again to bring over mods added since).
The test copy runs in a 1280x720 window, muted, at half the screen's refresh rate, and sends no usage data. `--load` copies a
railroad over if the test home lacks it; delete it from the test home's Saves to get a fresh one.

Unity keeps the window size and fullscreen setting in the registry, one set for both copies. `launch.py` notes the main
game's and leaves a small process beside the test copy that puts them back.

`promote` needs the main game closed. It refuses to replace a file changed in the main home since the last promotion (an
edit made in the main game's map editor, say). Edit maps in the test copy: `launch.py --let-focus`.

The boot "Mods Not Available" dialog comes before any mod loads, so Hostler can't answer it; `launch.py` records the
installed mod versions in Preferences.json before it starts the game (backup `.hostler-bak`), which is what "Use Installed
Versions" does. Until the load is done it also hands focus back to the window you were using whenever that game's window
takes it (`--let-focus` to skip). `tools/wincap.ps1` saves a picture of the test copy's window without focusing it
(`-Main` for the main one), for anything Hostler can't see.

`tools/game_status.py` says which copies are running and which map each has loaded (it reads the process list and each
`Player.log`, not Hostler). `--wait closed` and `--wait free --map MAP_ID` return when it is safe to install a DLL in the test
home or to write that map; `--copy main|test|any` chooses the copy.

## Endpoints

All GET, all JSON. Positions are game coordinates (as `/location` and saves use them).

| Endpoint | Does |
|---|---|
| `/status` | Game version, session state, camera pose, log path |
| `/saves` | Railroads and their saves |
| `/load?railroad=NAME&save=SLUG&mods=keep` | Load a save (save defaults to the primary) and answer when the session is ready. Answers the mod dialogs on the way: `keep` (default) = Use Installed Versions + Keep My Current Mods, `save` = the save's mods, `ask` = leave them to `/click`. A dialog it can't answer comes back as a 409 with the buttons. `wait=0` returns at once |
| `/ui` | Open game windows (title, text, buttons) and dialog buttons; world-space labels left out |
| `/click?label=Cancel` | Click the visible button with that label |
| `/new?map=ID&name=N&mark=M` | From the main menu: start a new Company game on that map (`dibujaron/uintah-and-western`). Never overwrites a railroad |
| `/open?link=industry:ID` | Follow one of the game's console links: opens that industry's panel |
| `/close?window=Lost & Found` | Close an open game window (`all=1` for all) |
| `/console?cmd=/time 12` | Run a console command and return its output (or POST the line) |
| `/cars?q=&limit=` | Cars on the railroad; `q` matches id, name or definition id |
| `/car?id=` | One car: position, length, renderers, meshes and materials |
| `/camera?car=ID&view=front34` | Fly camera to a named view of a car; or `az=&el=&dist=&height=&fov=`; or `pos=x,y,z&look=x,y,z` |
| `/screenshot?path=&ui=0&settle=1&scale=1` | PNG of the screen, UI hidden unless `ui=1`. `fill=0.5` adds a shadowless light from above and left of the camera for the shot only (lifts the shade under boilers and around wheels; also on `/shoot`). `windows` in the answer lists the game windows open at the time (hidden from the shot, still there) |
| `/shoot?car=ID&views=front34,right,rear34,left,top&dir=` | Camera and screenshot per view |
| `/spawn?def=ID[,ID...]&near=CARID` | Place a cut by definition ids, locos with their default tender, on the nearest free track clear of a car (`reach`, default 300 m); or `at=x,y,z`; or `loc=LOCATION` (`SEGMENT\|a or b\|METRES`). `flip=1` turns it. `num=6,-,601` gives road numbers, one per id (`-` = the game's choice). Answers with the new cars |
| `/place?cars=ID[,ID...]&loc=LOCATION` | Move cars already on the railroad there as one cut, front to rear, keeping numbers, paint, wear and loads. An ID can be a name (`UW 601`); `-ID` turns that car round |
| `/cuttrees?at=x,z,radius[;...]` | Hide the trees in these circles (game coordinates), for a clear view, until the railroad is loaded again; never saved. `clear=1` brings them back |
| `/defs?q=dn46` | Car definition ids for `/spawn`; `q` matches id or car type |
| `/light?time=12:00&weather=NAME` | Set the time of day and fix the weather (game state, saved with the game); no arguments lists the weathers |
| `/quit` | Quit the game, by way of the main menu, without saving |

Views: `front`, `front34`, `right`, `rear34`, `rear`, `rear34l`, `left`, `front34l`, `top`, `low`.
Azimuth is measured from the car's front end, positive toward its right; the default distance puts
the car's length across about 60% of the frame. `dist`, `height` (target above the rail, default 1.6 m)
and `fov` (default 40) apply to every view of a `/shoot`. `side=sun` (also on `/camera`) mirrors each
view to the car's sunlit flank. End-on views of a coupled car land inside
its neighbour.

Requests run one at a time on the game's main thread. A request that waits (a save load, a camera
settle) holds the next one until it's done.

## Build

```
dotnet build -c Release -p:ModOutputDir=D:\RailroaderTest\ModDev\Hostler
```

(the ModDev folder that `python tools/copies.py moddev` prints). Only install while the test copy is closed.

## Ideas

- Couple, uncouple, move a cut through a curve and report clipping.
- A contact-sheet script that shoots every variant of a mod's cars.
