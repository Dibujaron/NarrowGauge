# Lore: the Uintah & Western

Worldbuilding for the proof-of-concept narrow-gauge route (D10, D15 in [`docs/open-questions.md`](../../../docs/open-questions.md)). The railroad is the **Uintah & Western** (U&W); see [`naming.md`](naming.md).

| Doc | What it holds |
|---|---|
| [`premise.md`](premise.md) | Why the road exists and why the Rio Grande keeps it, why it is 3 ft, the copper, the timeline, the locomotive rebuild program, traffic, alternative premises |
| [`nine-mile-route.md`](nine-mile-route.md) | Main line Wellington – Myton: profile, the two summits, 3% vs 4%, stations and sidings (including sidings on the grade), history |
| [`branches.md`](branches.md) | Basin lines from Myton: the Vernal Subdivision through Roosevelt and Vernal to Dyer, the River Branch to Theodore and Hanna, the Mountain Home Branch |
| [`progression.md`](progression.md) | Game progression: industry scale (contract tiers, rates vs the base game), milestones (sidings and branches to build), the starting state |
| [`line-diagram-system.png`](line-diagram-system.png) | Straight-line diagram of the whole system, with the main-line profile. Drawn by `linediagram_system.py` from the station table in `nine-mile-route.md` (kept by hand) |
| [`myton/`](myton/README.md) | Track plan for the hub (Myton) on the in-game terrain, terminal straight-line diagram, and the new survey (`terrain-survey/locate.py`) |
| [`wellington/`](wellington/README.md) | Wellington, the interchange terminal: what has to fit between the two gauges, and the track plan (proposal: depot by the wye, strip along the Rio Grande, smelter in the draw) |
| [`beta-punchlist.md`](beta-punchlist.md) | What a minimal, fully playable beta still needs, in order |
| [`buildings.md`](buildings.md) | Where the buildings come from (RTM, our Western Structures, base game), the bespoke list, and the **scenery to-do** |
| [`naming.md`](naming.md) | Name options for the railroad and its places |
| [`terrain-survey.md`](terrain-survey.md) | How the location was chosen: nine candidates compared |
| [`original-concept-mrs.md`](original-concept-mrs.md) | The author's original mock-Wikipedia concept (source material, not canon) |
| `terrain-survey/` | Maps, KML for Google Earth (`system.kml` = whole system), and the scripts that made them |

## Short version

A 3 ft line chartered in 1888 as a Rio Grande subsidiary, built along the Army's 1886 Nine Mile freight road from Wellington, Utah to the Uinta Basin. In 1890 the parent standard-gauged its main line, but the road stayed 3 ft: a narrow-gauge vassal with a break of gauge at Wellington, where the copper smelter stands. It reached the Dyer copper district in the Uintas north of Vernal and made the district pay. With copper ore going out and Carbon County coal coming in, it was too valuable for the Rio Grande ever to sell.

The main line is 117 km over two summits: Soldier Creek at 2,275 m and Gate Canyon at 2,177 m, with Nine Mile Canyon between them. From Myton, lines fan out across the basin. The Vernal Subdivision runs through Vernal, the second hub, and on up the Uinta front to the Dyer mine at about 2,990 m. The road's heavy power is second-hand standard-gauge locomotives rebuilt in its own shops as outside-frame 3 ft engines.

## Canon rules

- **(real)** marks a fact checked against sources, cited in each doc. Everything else is fiction.
- Road numbers, paint and the railroad's in-game name are **the player's choice**. The lore names the road for our own use only.
- Era: about **1900 to the 1930s**.
- Decisions that affect the mod go in the decisions table in `../../../docs/open-questions.md`.
