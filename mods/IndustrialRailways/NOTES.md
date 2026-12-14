# Industrial Railways: open ideas

Things to do later. Nothing here is started.

## Couplers look mainline

The game draws its own AAR knuckle on every car, at `couplerHeight`. On the Porter and the
mine car it looks too big and too modern; industrial and mine lines used link-and-pin.
**Keep the air brakes** (author, 2026-12-14: they are core to the game), so the air hoses stay.

What the game does (decompile, `RollingStock/Coupler.cs`, `Model/Car.cs`):
- `Coupler` is its own prefab, instantiated per end under the car body by `Car.SetupCouplers`
  (right after `SetupTrucks`; if the trucks throw, no couplers). It carries the knuckle's mesh
  renderers, an Animator for open/close, a pickable, and sounds. Air hoses are separate end gear.
- `Car.PositionCoupler` puts it at the pivot `(0, couplerHeight, carLength / 2 - 0.276)` and
  turns it toward the coupled car's pivot every frame. On the 2.6 m mine car that pivot is 0.15 m
  inside the end wall, so the back of the knuckle shows inside the box.
- `Coupler.SetVisible` switches all of its MeshRenderers.

Plan (not started): a small C# mod (Railloader DLL, bundle 0Harmony) that, for our cars (a tag
such as `coupler:linkpin`), hides the knuckle's renderers and parents our own model to the
coupler transform: a cast drawhead with a bell mouth, and a link that shows when coupled. It
follows the game's coupling as is (positions, slack, open/close click); only the look changes.
The coupler height could then come down to real mine-car height (about 14-18 in) on both cars,
since our cars would couple only to each other and the Porter (check what a stock car looks
like coupled to one).

## Mine car loads

The car takes any load, and the game draws a heap (`AggregateLoadModel`) for any load that has an
aggregate material. The game has heap materials for `rr/coal`, `rr/copper-ore`, `rr/ballast`,
`rr/gravel`, `rr/limestone`, `rr/schist`, `rr/talc`, `rr/debris` and `rr/gondola-woodchips`.
Other mine loads would need our own heap material (a `Material` definition with
`fields.aggregateModelLoadId` set to the load id, and a material asset in our pack). SCOLD ids
worth covering: `iron-ore`, `gold-ore`, `silver-ore`, `lead-ore`/`galena-ore`, `zinc-ore`,
`mine-tailings`, `gypsum`, `clay`, `salt`, `slag`. Check the heap size in game first.
