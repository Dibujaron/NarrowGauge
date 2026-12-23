# Sumpter Valley 2-6-6-2 (working name; folder and pack name provisional)

## Todo (author, 2026-12-16)

1. **Model the Sumpter Valley 2-6-6-2** (tender engine), not the Uintah 2-6-6-2T: ex-Uintah Railway Nos. 50 and 51 (Baldwin 1926 c/n 59261, 1928 c/n 60470), Sumpter Valley 250 and 251 from 1940, side tanks off, oil-fired, with tenders. "Pretty damn good" quality. Don't wait on drawings from anyone: build from photos plus published numbers, as the DL-535E was.
2. WP&YR diesel switcher alongside: see `mods/WhitePassDiesels/README.md` "Next".

## Sources

Author OK'd Chrome for the photo hunt (2026-12-16). Photos in `reference/` (git-ignored, copyright with their owners):
- `uintah50-builder-flickr-1024.jpg`: Baldwin builder's broadside of Uintah 50, right side (Historical Railway Images, Flickr 52377586782). Equal cylinders front and rear: simple.
- `sv251-1946-okhistory-full.jpg`: SV 251 with tender, right side, south wye at Sumpter, 19 Aug 1946, Henry R. Griffiths (OHS Gateway metadc2299506; canvas 3000 px exists, IIIF serves 1500).
- `irca251-1959-rypn.jpg`: 251 in Guatemala 1959, colour, 3/4 front left, tender (RyPN thread 25891).
- `uintah50-wm*.jpg`, `uintah51-wm.jpg`: small Commons shots of the tank engines.
- `sv250-tanks-tender-griffiths-hata.jpg`: SV 250 **still with side tanks and with a tender** (1940-41; Henry R. Griffiths Jr, Wil Hata collection, Flickr 17076876328). 251 lost its tanks at once, 250 kept them that first winter: a possible third variant.
- `pbl-*.jpg` (11): from P-B-L's Sn3 Mallet project page (p-b-l.com/pbl2002/New_Projects.html, images under /Upcoming/Locos/). Best: `pbl-SV_251_RH_Broadside.jpg` (Martin E. Hansen coll.) and `pbl-SV_251_LH.jpg`, true broadsides of the tankless SV engine with tender, both sides; also 250 arriving 1940, 250 with tanks, Uintah 50 rear view and on a tight curve, 51 at Atchee 1936.
- `model-pfm-hon3-250-*.jpg`: brass HOn3 model of 250 (Flickr onemd501), close-ups of the pilot, smokebox front and domes. A model: detail cross-check only.

Facts from P-B-L's page: after the tanks came off, the SV filled the running boards with concrete inside a 4 in strap-steel form, topped with plate, to get adhesion back, so **SV running boards are very thick**. The valve gear runs opposed: going forward the front engine's radius rod sits below the link pivot and the rear engine's above it (the weights balance for the reverse lever; valves mirrored inside the cylinders). Three domes on the SV version (sand, steam, second steam dome added on the Uintah). Oil burner, tender lettered SUMPTER VALLEY RY, from SV 2-8-2 19 or 20 (sources disagree which).

## Game side (2026-12-16 look)

- MarquetteCreations' 2-6-6-2ST (installed) needs LegosBetterSteam's `ArticulatedSteamEngineComponent` (in LegosBetterSteam.dll, not the base game). We don't need that: the base game already yaws a wheelset that has a `transform` to follow the track (the Porter 0-4-2's trailing truck, `IndustrialRailways`). So the front engine (frames, cylinders, 3 driver axles, rods, valve gear) can be one such wheelset; the boiler, rear engine and cab are the body. To check in the decompile: that a 3-axle wheelset with a transform yaws about its own middle, and how far the front frame then strays from the hinge on the tightest curve.
- Pipeline: IndustrialRailways' steam pipeline (export.py clip keyframes, IndustrialHeadlessBuild.cs). The tender is a separate car (`tenderIdentifier`), oil load (check which load the stock oil-burners use, if any).


- Numbers (loco-info.com id 11713): 2-6-6-2 simple, 4 cyl 15 x 22 in, 42 in drivers, wheelbase 38 ft total / 7 ft 2 in rigid, 107.2 t (Uintah tank form), 88 t adhesive, 210 psi, 42,100 lbf TE, 2,800 gal (tanks).
- No drawings online: not in SMU DeGolyer's Baldwin drawing-class indexes (checked 2026-12-16). Bender, "Uintah Railway: The Gilsonite Route" (1995) and Polley's pictorials are the likely print sources.
