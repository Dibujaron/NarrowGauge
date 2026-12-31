# Hostler

A scripting and test harness for Railroader modders. A hostler moves engines around the terminal on
someone else's orders; this one moves the camera, loads saves and takes pictures for a script.

Hostler does nothing unless the game is started with `-hostler` (port 47250) or `-hostler=PORT`.
Then it listens on `127.0.0.1` only. It patches nothing and ships no Harmony.

## Start

```
python tools/launch.py --load dev-test-prod-railroad
curl -s localhost:47250/status
```

Enable Hostler once in Manage Mods. The boot "Mods Not Available" dialog comes before any mod loads, so
Hostler can't answer it; `launch.py` records the installed mod versions in Preferences.json before it
starts the game (backup `.hostler-bak`), which is what "Use Installed Versions" does, and refuses to
touch anything while the game runs. Until the load is done it also hands focus back to the window you
were using whenever the game window takes it (`--let-focus` to skip). `tools/wincap.ps1` saves a picture of the game window without
focusing it, for anything Hostler can't see.

`tools/game_status.py` says whether the game is running and which map is loaded, in any session (it reads the process list and
`Player.log`, not Hostler). `--wait closed` and `--wait free --map MAP_ID` return when it is safe to install a DLL or to write that map.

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
| `/spawn?def=ID[,ID...]&near=CARID` | Place a cut by definition ids, locos with their default tender, on the nearest free track clear of a car (`reach`, default 300 m); or `at=x,y,z`; or `loc=LOCATION`. `flip=1` turns it. Answers with the new cars |
| `/defs?q=dn46` | Car definition ids for `/spawn`; `q` matches id or car type |
| `/light?time=12:00&weather=NAME` | Set the time of day and fix the weather (game state, saved with the game); no arguments lists the weathers |
| `/quit` | Quit the game |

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
dotnet build -c Release -p:ModOutputDir=%USERPROFILE%\Documents\Railroader\ModDev\Hostler
```

Only install while the game is closed.

## Ideas

- Couple, uncouple, move a cut through a curve and report clipping.
- A contact-sheet script that shoots every variant of a mod's cars.
