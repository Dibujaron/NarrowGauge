# Industrial Railways: open ideas

Things to do later. Nothing here is started.

## Couplers

Settled 2026-12-14: the game's knuckle couplers, at standard spacing, lowered to industrial
heights with the definitions' `couplerHeight` (Porter 0.62 m, mine car 0.50 m; the models'
beams and bumper blocks follow). Link-and-pin was built in the Narrow Gauge mod (commit
2ba9505) and tried in game; the author found it too far from how the game works and it was
reverted (8d5618b). The game keeps coupled knuckle cars at least 1 m apart end to end
(`IntegrationSet.MinCouplerSeparation`), whatever the drawn couplers look like.

## Mine car loads

The car takes any load, and the game draws a heap (`AggregateLoadModel`) for any load that has an
aggregate material. The game has heap materials for `rr/coal`, `rr/copper-ore`, `rr/ballast`,
`rr/gravel`, `rr/limestone`, `rr/schist`, `rr/talc`, `rr/debris` and `rr/gondola-woodchips`.
Other mine loads would need our own heap material (a `Material` definition with
`fields.aggregateModelLoadId` set to the load id, and a material asset in our pack). SCOLD ids
worth covering: `iron-ore`, `gold-ore`, `silver-ore`, `lead-ore`/`galena-ore`, `zinc-ore`,
`mine-tailings`, `gypsum`, `clay`, `salt`, `slag`. Check the heap size in game first.
