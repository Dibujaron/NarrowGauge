# Helper bases

Engine service for helper engines at the foot of a climb. Punchlist item 34. The author (2026-12-29) would like one at each of the three grades eventually, starting with Minnie Maud.

## Minnie Maud (`hm`)

A milestone, **Minnie Maud Engine Service**: `uw-sd-minnie-maud-helper`, $1,500, listed under Mainline Improvements. The work train builds it. Nothing is delivered, because no track stands there before it.

**Where.** North of the main at km 45.38-45.78, about 500 m past the passing siding toward Myton. The climb to Soldier Summit, the longest one loads for Wellington face, starts just west of town. The main is straight here and level at km 45.33-45.43.

**Layout**, the sawmills' engine service with a wye added:

- An engine track 8 m from the main, with the coal conveyor on it and a one-stall enginehouse over its end. It is level from the conveyor on.
- A coal spur 25 m from the main, where hoppers unload. Coal is hauled in, as everywhere else.
- A wye at km 45.63-45.78 with a 40 m tail, for turning an engine alone. Legs R 66-72 m, 3.4% at the steepest.
- A water tower beside the main at km 45.55, which through trains can use too. It comes with the milestone.

**Files.** `lore/wyes/plan.py bw --tangent-apex` fits the wye, and `plan.py hm` adds the engine tracks and writes `hm.json`. Then, in order: `tools/yard_to_map.py --site hm --write`, `tools/roadbed.py --no-wall 42.62-42.69 --tiles "-75,-93;-74,-93"`, `scenery.py hm --write` (the enginehouse), `tools/service_to_map.py --write` (coal and water). `/tp helperbase`.

**After laying the track again**, run `tools/switch_check.py`. The wye's east switch needed `--nudge N-ml-ee86-045776 S-yd-hm-102e-0014` (2.5 cm), which `yard_to_map.py --site hm` undoes.
