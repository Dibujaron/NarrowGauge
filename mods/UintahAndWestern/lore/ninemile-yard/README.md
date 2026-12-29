# Nine Mile Yard

A small storage yard on the main line in Nine Mile Canyon, km 65.93-66.23, between Harper and Dutch. Punchlist item 25 (playthrough 4). A milestone: `uw-sd-ninemile-yard`, $500, listed under Mainline Improvements.

**What it is for.** A train for Myton leaves cars here for the sidings behind it that only a train for Wellington can work (the Minnie Maud stock pens, the Nine Mile gravel pit), and the other way round, so neither hauls them over a second summit.

**Where.** Every 360 m of the main from km 43 to 87.5 was compared on grade, curves, ground, creeks and switches (2026-12-28). Here the main is straight and lies in a shallow sag on open canyon floor. Dutch, the first suggestion, has a creek crossing at km 68.7, a rock spur at km 69.2 and grades to 2%.

**Layout.** Two tracks 4.5 m apart, on the left of the main facing Myton (the creek side; about 850 m3 of fill and hardly any cut). The right side runs into the foot of a spur. About 170 m clear on track 1 and 150 m on track 2.

- **Both ends open**, unlike the road's other yard and industry tracks: trains of both directions set out and pick up here, each backing in over the switch behind it. With one end, one direction would run around its cars every time.
- **Level in the middle, up to 1.9% up to the switches**, so loose cars roll to the middle, not onto the main.

**Around it** (author, 2026-12-28: "it shouldn't just be like two isolated tracks in nowhere"). No road reaches here: the nearest is Dutch's street, 2.5 km off, and the old wagon road is gone (punchlist 51). So the yard has a neighbour: a **ranch** on the bench under the canyon wall, across the main at the west end, there from the start with its lane down to the track. With the milestone the lane goes on over a level crossing and along track 2 as the **yard road**, past a section house, a tool shed, tie stacks and a freight wagon. `scenery.jpg` is the plan.

**Files.** `scenery.py` places the ranch (`nyr-*`) and the yard's buildings and road (`ny-*`, listed in `src/Progression.cs`). `plan.py` writes `plan.json` (`--compare` prints the earthwork on both sides); `tools/yard_to_map.py --site ny --write` lays it (`S-yd-ny-*`); `tools/roadbed.py --no-wall 42.62-42.69 --tiles "-42,-85"` carves its one tile. The grading shows before the yard is built, as at the gravel pit.
