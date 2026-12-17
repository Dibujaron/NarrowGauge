# Kitbash punchlist

Quality pass, started 2026-12-16 (plan agreed with the author).

1. [x] Measure D-46, C-40, K-28T meshes (stack/cab height above rail, boiler centreline, rigid wheelbase, drivers). Pick C-40 vs D-46: the lower, more realistic one.
2. [x] K-28T: is the boiler modelled under the saddle tank? Decides whether a tender K-28 ("K-28 as a real engine") is practical.
3. [x] ~~Narrower tenders and cabs~~ dropped (author agreed 2026-12-16): the stock bodies are 2.64–3.06 m wide over the cab (D-46 3.58 m). A K-37 is about 3.2 m wide and 4.26 m tall (Accucraft 1:20.3 model). Width is not the problem; height is (+0.45 m). Only the D-46 cab might need it.
4. [ ] Quality pass on the outside-frame equipment (author: don't forget it)
   - [~] **Stock frame clips the narrowed drivers on every engine** (found 2026-12-16 in the author's stills: An-17, Cn-25, Pn-20, Kn-35, Dn-46; Gn-16's is hidden by its generated frame). `tools/clip_check.py`: 6–21 m² of frame inside the wheels per engine. `FrameSqueezer.cs` pulls the stock frame in behind the wheel backs; the check gives 0 after, except G-24 (~270 cm²) and D-46 (~760 cm²) from the blend band. Built, untested in game.: bolt rows, spring hangers/equalizers, shaped frame ends, better Hartford cranks and counterweights. Judged from the author's stills.
   - [~] Outside frame and cranks look like flat black boxes (author 2026-12-17). All of it built 2026-12-17, untested in game (checked offline: harness renders of the frame mesh and textures). Needs stills: frame side close-up in sun, crank close-up turning, and the log line "Frame material from ..." (which texture slots the shader took):
     - [~] a. Texture: own generated textures on a clone of the stock frame material. A stock-plate UV patch was tried offline and dropped: the stock frame albedo is pure black (0–10 of 255) and its AO would bake in shadows of parts that aren't there
     - [~] b. Frame: pedestal jaws + binders, journal boxes with lids, bolt-head rows, stepped/tapered ends, bevelled edges
     - [~] c. Cranks: hub keeper nut, arm stepped behind it, counterweight rim + bolts. No crank-pin nut: the side rods sit outboard of the crank face
     - [~] d. Springs/equalizers over the journal boxes
     - [~] e. Grime: darker oil streaks below the box lids, darker undersides
     - [~] f. First stills (2026-12-17): textures more interesting but grey (fixed in 8cedea5: specular map was gamma-encoded, ~2× stock); K-35 brake hangers stood outside the frame in the counterweights' path (BrakeNarrower now moves them in). Second stills: better; An-17 had floating brackets under the running board from a FrameSqueezer rule that moved whole islands in the old wheel slab; rule removed (it never caught the C-25 sand pipe it was for, which climbs to the dome, and would also have detached the L-27's cylinder cocks). Sand pipes still run down outside the frame, as on a real engine.
4b. [~] **Bend the stock frame out, not in** (author 2026-12-17). The narrowed wheels (back ~0.42, face ~0.59 m) land inside the stock plates (~0.44–0.68 m), so the plates were nearly an outside frame already; squeezing them in made the engines double-framed and the generated bar looked weak beside them. Built 2026-12-17 (`FrameBender`): pieces below the wheel tops bend out into [wheel face + 12 mm, crank hub − 6 mm] (`MinFrameSpace` 0.14), firebox/ash pan/boiler squeeze in, meshes sliced so nothing twists through the wheels; generated frame bar dropped, cranks kept. `tools/frame_sim.py` (replaces clip_check.py): 0–0.01 m² inside the wheels on all seven. Author's first look in game: "very good", the look wanted. G-24 fix (same day): its springs and hangers rise above the wheel tops and were squeezed in with the firebox, leaving them inside the wheels; one-sided pieces within the frame band now bend out at any height. Second G-24 fix: its left plate is welded into a structure spanning both sides up to 0.28 m above the wheel tops, so only pieces reaching 0.5 m above the wheel tops (firebox, boiler, cab) squeeze in now. frame_sim renders both sides. Needs: glamour stills of each engine; check the log for "frame bend" lines and errors; look for holes where stretchers tear behind the wheels (from low and end-on).
   - Superseded by 4b: the generated frame items in 4 (a texture now only on the cranks, b, d, e frame parts gone).
   - [ ] Dn-46: run `tools/frame_sim.py ls-2100-d46` (or its pack name) before shipping it.
5. [ ] Dn-46: built and working (d834bb5), taken out of 0.5.0 by the author until it has good photos (three-quarter front and rear in light, low driver close-up, in a train). New top engine: Dn-46 chosen. Maybe narrow its 3.58 m cab.: Dn-46 (or Cn-40), 30° curves, priced above the Kn-35.
6. [x] ~~Tender K-28~~ dropped 2026-12-16 after an in-game try: the saddle stayed and the tender joint looked bad; hooking a tank engine to a tender is too much surgery.
7. [ ] Ask the author for stills once item 3 is built: three-quarter front and rear and end-on, both ends, for every engine; low close-ups of the Kn-35 and Cn-25 drivers; cab interior from the engineer's seat.
8. [ ] Release Kitbash 0.5.0.

Dropped: T-21/T-22 (too high-stepping for outside frame), K-28T as a tank engine, G-25, F-71, A-23/A-26 inside-frame. Pn-20 stays as it is.

## Measurements (2026-12-16, world bounds from the bundles)
- Height (top of engine): K-35 4.73, D-46 4.74, C-40 4.78, K-28T 4.43 with headlight / cab roof 4.07.
- Drivers over the flange: D-46 1.47 m ×5 at 1.5 m (rigid 6.0 m); C-40 1.46 m ×4 (rigid 4.7 m); K-35 1.28 m (rigid ~3.9 m); K-28T 1.155 m (rigid ~4.0 m).
- Width over the cab: G-16 2.64, C-25 2.96, K-35 3.06, K-28T 2.90, C-40 3.3, D-46 3.58. Tenders: G-16 2.66, C-25 2.92, K-35 3.0, D-46 3.16, C-40 3.2 (top 4.62 m: tall).
- K-28T: full 360° boiler barrel under the tank (`Boiler jacket`). Hiding `Tank`, `Cube.011` and the water hatch exposes it. The safety valve and whistle stand on the tank (top 4.11) and would float about 0.45 m above the boiler. `Cab Body.001` runs back over the trailing truck (the bunker is in the same mesh).
