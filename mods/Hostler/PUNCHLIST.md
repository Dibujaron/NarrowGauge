# Hostler punchlist

1. [x] Don't grab the mouse at launch (author, 2026-12-21: "can we make it not grab my mouse if possible, I think it claims it when game starts"). launch.py gives focus back to the last window you used. First try (AttachThreadInput) failed: the game kept focus. Now taps Alt before SetForegroundWindow: worked first time on the tester's relaunch ("Gave focus back 1x").
2. [x] /spawn a car by definition id near a car / at a point / at a location, loco with its default tender coupled (Kitbash tester). Dn-46 placed on the test save 2026-12-21.
3. [x] Place a short consist (loco + tender + 3-4 cars): /spawn def=A,B,C. Tested: Sn-23 + boxcar + gondola + caboose.
4. [x] /defs?q= listing car definition ids (ContentLibrary.AllCarDefinitionInfos), so /spawn ids can be looked up.
5. [x] /screenshot scale < 1 downscales (Kitbash tester).
6. [x] Overwritten shot files keep the old name's case on Windows: delete first (Kitbash tester).
7. [x] Lighting control (author: "it's shadowy under the wheels"): /light time+weather, fill= light on shots. fill 1.5 doubles the shaded side's brightness; 0.5-1 looks natural.
8. [~] side=sun on /camera and /shoot: mirror a view to the car's sunlit side. The dim shots were the camera on the shaded flank, not weather (author: "weather is perfectly clear right now, it's not about weather"). Install after the author's new test save is done.
9. [~] fill blows bright steel (rods, valve gear) to white at 0.7 (Kitbash tester): the light is on the camera axis, so its specular bounces straight into the lens. Bring it in 30-45 deg off-axis (above and to one side).
10. [ ] Spawned cars vanish on reload unless saved: document /console?cmd=/savegame (exists), maybe a save=1 on /spawn.
11. [~] /spawn near= gave up with a 500 "Blocked by DTPR 500" (Kitbash tester): CanPlaceAt passed on the raw location, PlaceTrain checks it after a snapshot round trip. Now checks the round-tripped location, tries the next spot if placing throws, 409 if none.

[~] = built, not installed: needs a game restart (ask the author; the game is in use).
