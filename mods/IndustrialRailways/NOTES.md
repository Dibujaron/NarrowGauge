# Industrial Railways: open ideas

Things to do later. Nothing here is started.

## Couplers look mainline

The game draws its own AAR knuckle couplers on every car, at `couplerHeight`. On the Porter and the
mine car they look too big and too modern. Industrial and mine lines used link-and-pin, or a plain
bumper block with a hook and chain. Options to look at:

- Hide the game's coupler on our cars and model a link-and-pin drawhead in the body. That needs a
  look at how the game builds and animates couplers (decompile: the coupler prefab, how it is
  scaled and placed, whether a definition can swap or hide it). The knuckle still has to work,
  so maybe draw it smaller or hide it behind the drawhead.
- Coupler height: the mine car uses the Porter's 0.78 m so they line up. Real mine cars coupled
  much lower (about 14-18 in). Change both together if the coupler changes.
- The air hose is drawn as well, and mine cars had no air brakes.

## Mine car loads

The car takes any load, and the game draws a heap (`AggregateLoadModel`) for any load that has an
aggregate material. The game has heap materials for `rr/coal`, `rr/copper-ore`, `rr/ballast`,
`rr/gravel`, `rr/limestone`, `rr/schist`, `rr/talc`, `rr/debris` and `rr/gondola-woodchips`.
Other mine loads would need our own heap material (a `Material` definition with
`fields.aggregateModelLoadId` set to the load id, and a material asset in our pack). SCOLD ids
worth covering: `iron-ore`, `gold-ore`, `silver-ore`, `lead-ore`/`galena-ore`, `zinc-ore`,
`mine-tailings`, `gypsum`, `clay`, `salt`, `slag`. Check the heap size in game first.
