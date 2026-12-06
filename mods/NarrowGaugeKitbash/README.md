# Wheel narrowing prototype (throwaway)

Narrows the G-24 Mogul's driver wheelsets to 3 ft at load time, outside-frame style: tyre and wheel centre move in by ~0.26 m, counterweight and crank pin stay outboard, axle shortens. See `docs/kitbash-anatomy.md`.

Tests two things: (1) whether non-readable bundle meshes can be copied via GPU readback (`Mesh.GetVertexBuffer`), and (2) how the conversion looks in game.

Not included: narrow track, outside frame, cranks, pony/tender trucks, brake shoes.

Build: copy `Paths.user.example` to `Paths.user`, set `ModOutputDir`, then `dotnet build -c Release`. Log lines are prefixed `[WheelNarrowing]` in `Player.log`.
