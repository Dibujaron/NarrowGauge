# Industrial Railways: open ideas

## Quality pass (started 2026-12-16)

The author asked for a quality pass on all models ("wow me"). Released as 0.2.0.

**Motion clipping (Discord feedback, fixed in 0.2.0).** Check every change to the running gear with a BVH sweep: pose the moving parts at 24 crank angles and overlap-test each against every other part and the static body, tagging static hits by object. Only joints touching at all 24 angles (pin in boss, crosshead in guides, rocker in bearing) are expected. What it found: rocker in the front wheel plane, front crank pins out to the main-rod plane, main rod through the lower guide bar (main rod now outside the crosshead, gauge/2+0.255), guide-yoke plate in the side rod's path (now a bridge over the splasher), cock rod through the crank sweep, small-end oil cup through the guide bar, 0-4-2 injector in the main rod's swing (moved between the drivers at the 0-4-0 position, pipes re-routed).

Plan, in order:

1. **Surface textures** (the biggest gap: every surface was one flat colour). Bake one texture set
   per material (albedo multiplier under the paint colour, mask = metallic/AO/smoothness, normal),
   with each material's UV islands from every model that uses it packed into one atlas. Baked on 3 ft;
   the other gauges copy the UVs by loop index (same topology), so one set serves all nine gauges.
   Contents: AO, bevelled edges in the normal map (no extra polygons), wood grain per board,
   paint mottling, dust on top surfaces, grime low down, soot round the stack and smokebox,
   burnt smokebox, edge wear from convexity, oil on the motion, polished tyre treads, Russia-iron
   lamp cases, tarnished brass.
2. Same for the mine car.
3. Geometry pass against the No. 26 / No. 246 photographs.
4. Previews with the textures, build (stage only while the game runs), the author tests in game.

Status 2026-12-16: 1 and 2 done and built (staged; game was running). blender/texbake.py,
texbake_minecar.py, texrules.py; build.sh rebakes when a model or texture script is newer than
build/uv/*-uv.npz (BAKE=1 forces). Bundle 60 MB (was ~20): baked textures are crunched (quality 70;
50 saved only 2 MB), masks 1024; capping normals at 2048 saved only 8 MB, so they stay 4096.
Fixed on the way: Mesh.finish recalculated normals after merging touching boxes, which turned
small boxes inside out (dark squares at the cab sashes; the game would cull them); sash stiles
overlapped their rails. Previews: `porter.py --tex` / `minecar.py --tex` (HDRI light).
Not yet checked in game: that the car shader multiplies _BaseColor by _MainTex (the White Pass
diesels' textures say it does), tangent-space normals' handedness, crunch artefacts.
Open: one dark square left at a side sill end (drip ledge inside the front post); step 3.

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
