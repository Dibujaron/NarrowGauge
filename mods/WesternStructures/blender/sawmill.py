"""Sawmill props for the U&W's logging mills at Hanna and Mountain Home (punchlist 61; author 2026-12-16: "really not
much of a sawmill here? I expected a log pond and a building ... Look at East Whittier").

Run: blender -b --factory-startup --python sawmill.py -- --kind mill|burner|shed [--seed 1] [--render out.png] [--fbx out.fbx]

- mill:   the mill: a two-storey frame mill, long along Y, the saws on the upper floor over an open ground floor of posts
          (sawdust and slabs fall through), board-and-batten upper walls with windows, a gable roof with a monitor along
          the ridge. A jack ladder (the inclined log slip with its chain) runs out of the -X wall near the -Y end, down
          into the pond. On the +X side a lean-to boiler house with its tall iron stack; at the +Y end an open sorting
          deck (the green chain) at floor height, with lumber on it. Origin on the ground at the mill's centre; the body
          is x -7..7, y -18..18; the jack ladder reaches x -29 (its foot 1.5 m under the ground, in the pond).
- burner: a wigwam burner: a sheet-iron cone 9 m across and 12 m high on a brick ring, a screen dome on top. Origin
          on the ground at its centre.
- shed:   an open lumber shed, 10 x 30 m along Y: posts, a gable roof, stacked lumber under it, and a loading platform at
          3 ft car-floor height along its -X side for the cars on the track beside it. Origin on the ground at the shed's
          centre; the platform's edge is at x -6.4 (a 3 ft car's side ~1.25 m from its track centre: the track ~1.5 m
          further out, at x -7.9).
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["mill", "burner", "shed", "chipbin"], required=True)
    p.add_argument("--hl", type=float, default=18.0, help="mill: half its length (body y -hl..hl); 13 small, 24 large")
    p.add_argument("--pipe", type=float, default=9.5, help="chipbin: the blower pipe's run toward +X to the mill wall (m)")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def lumber_stack(b, rng, x0, x1, y0, y1, z, layers):
    """Boards stacked in courses with stickers between, along Y."""
    for k in range(layers):
        zz = z + k * 0.16
        for i in range(int((x1 - x0) / 0.32)):
            x = x0 + i * 0.32
            jitter = rng.uniform(-0.15, 0.15)
            b.box("lumber", x, x + 0.28, y0 + jitter, y1 + jitter, zz, zz + 0.1)
        for yy in (y0 + 0.4, (y0 + y1) / 2, y1 - 0.4):
            b.box("timber", x0, x1, yy - 0.05, yy + 0.05, zz + 0.1, zz + 0.16)


def mill(b, rng, hl=18.0):
    x0, x1, y0, y1 = -7.0, 7.0, -hl, hl
    F, E, rise = 3.6, 8.2, 7.0 * 0.6                       # floor, eave, roof rise
    # ground floor: posts on a 4 m grid, sills, the floor over them
    for x in (x0 + 0.2, -2.3, 2.3, x1 - 0.2):
        for k in range(10):
            y = y0 + 0.2 + k * (y1 - y0 - 0.4) / 9
            b.box("timber", x - 0.16, x + 0.16, y - 0.16, y + 0.16, -0.3, F)
        b.box("timber", x - 0.2, x + 0.2, y0, y1, F - 0.35, F - 0.05)           # girders along Y
    b.box("deck", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, F - 0.05, F + 0.15)
    # upper walls: board and batten, windows along both sides
    win = [(y0 + 3 + 5 * i, y0 + 4.6 + 5 * i, F + 1.4, F + 3.0) for i in range(int((y1 - y0 - 4.4) / 5) + 1)]
    for x, out in ((x0, -1), (x1, 1)):
        ops = [o for o in win if not (out < 0 and o[0] < -9 < o[1] + 2)]   # the jack ladder's door on -X
        if out < 0:
            ops = ops + [(-11.4, -8.6, F + 0.2, F + 3.2)]
        P.wall(b, "siding", "x", x, out, y0, y1, F + 0.15, E, ops, t=0.15)
        for lo, hi, zl, zh in ops:
            if hi - lo < 2.0:
                P.sash_window(b, "x", x, out, lo, hi, zl, zh, t=0.15, cols=2, rows=3)
    for y, out in ((y0, -1), (y1, 1)):
        ops = [(-2.0, 2.0, F + 0.15, F + 3.4)] if out > 0 else [(-1.2, 1.2, F + 1.4, F + 3.0)]
        P.wall(b, "siding", "y", y, out, x0, x1, F + 0.15, E, ops, t=0.15)
        P.gable_wall(b, "siding", "y", y, out, x0, x1, E, rise, t=0.15)
        if out < 0:
            P.sash_window(b, "y", y, out, -1.2, 1.2, F + 1.4, F + 3.0, t=0.15, cols=2, rows=3)
    P.roof_gable(b, x0, x1, y0, y1, E, rise, oh=0.6)
    # the monitor along the ridge (light and air over the saws)
    mx = 1.6
    P.wall(b, "siding", "x", -mx, -1, y0 + 5, y1 - 5, E + rise - 0.9, E + rise + 0.6, t=0.1)
    P.wall(b, "siding", "x", mx, 1, y0 + 5, y1 - 5, E + rise - 0.9, E + rise + 0.6, t=0.1)
    P.roof_gable(b, -mx, mx, y0 + 5, y1 - 5, E + rise + 0.6, mx * 0.6, oh=0.3, gable="siding")
    for y, out in ((y0 + 5, -1), (y1 - 5, 1)):                       # its ends, boarded
        P.wall(b, "siding", "y", y, out, -mx, mx, E + rise - 0.9, E + rise + 0.6, t=0.1)
    # jack ladder: from the door in the -X wall down into the pond, a trough on bents with its chain
    ya, yb = -11.0, -9.0
    top = (x0 - 0.2, F + 0.15); foot = (x0 - 22.0, -1.5)
    n = 6
    for side in (ya, yb):
        P.strut(b, "timber", (top[0], side, top[1] + 0.35), (foot[0], side, foot[1] + 0.35), 0.13)
    for i in range(14):                                             # trough floor planks
        t0, t1 = i / 14, (i + 0.92) / 14
        xa, za = top[0] + (foot[0] - top[0]) * t0, top[1] + (foot[1] - top[1]) * t0
        xb, zb = top[0] + (foot[0] - top[0]) * t1, top[1] + (foot[1] - top[1]) * t1
        b.prism("deck", [(-0.0, -0.0), (yb - ya, 0.0), (yb - ya, 0.08), (0.0, 0.08)], (xa, ya, za), (xb, ya, zb))
    P.strut(b, "rust_iron", (top[0] + 0.3, (ya + yb) / 2, top[1] + 0.12), (foot[0], (ya + yb) / 2, foot[1] + 0.12), 0.04)
    for i in range(1, n):
        t = i / n
        x, z = top[0] + (foot[0] - top[0]) * t, top[1] + (foot[1] - top[1]) * t
        if z < 0.3:
            continue
        for yy in (ya - 0.2, yb + 0.2):
            b.box("timber", x - 0.13, x + 0.13, yy - 0.13, yy + 0.13, -0.6, z - 0.05)
        b.box("timber", x - 0.15, x + 0.15, ya - 0.4, yb + 0.4, z - 0.3, z - 0.05)
    # a log on its way up
    b.prism("bark", [(0.3 * math.cos(2 * math.pi * k / 8), 0.3 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
            (top[0] - 8.0, (ya + yb) / 2 - 2.4, top[1] - 1.6), (top[0] - 8.0, (ya + yb) / 2 + 2.4, top[1] - 1.6))
    # boiler house: a lean-to on the +X side, its stack well above the ridge
    bx0, bx1, by0, by1 = x1, x1 + 6.0, y1 - 12.0, y1 - 2.0
    P.wall(b, "brick", "x", bx1, 1, by0, by1, -0.3, 5.0, [(by0 + 3.6, by0 + 6.4, 0.0, 3.2)], t=0.35)
    P.wall(b, "brick", "y", by0, -1, bx0, bx1, -0.3, 5.0, [(bx0 + 2.2, bx0 + 3.8, 1.6, 3.4)], t=0.35)
    P.wall(b, "brick", "y", by1, 1, bx0, bx1, -0.3, 5.0, [], t=0.35)
    P.board_door(b, "x", bx1, 1, by0 + 3.6, by0 + 6.4, 0.0, 3.2, t=0.35)
    P.roof_shed(b, bx0, bx1, by0, by1, 6.4, 5.0)
    P.iron_stack(b, bx0 + 3.0, by0 + 5.0, 5.0, 17.0, r=0.55, guys=3)
    # the green chain: an open sorting deck at floor height past the +Y end, lumber on it
    for x in (x0 + 0.5, 0.0, x1 - 0.5):
        for y in (y1 + 3.0, y1 + 7.0):
            b.box("timber", x - 0.15, x + 0.15, y - 0.15, y + 0.15, -0.3, F)
    b.box("deck", x0 + 0.3, x1 - 0.3, y1, y1 + 7.5, F - 0.05, F + 0.15)
    for k in range(5):                                             # the chains, running across the deck
        y = y1 + 1.0 + k * 1.4
        b.box("rust_iron", x0 + 0.5, x1 - 0.5, y - 0.04, y + 0.04, F + 0.15, F + 0.22)
    lumber_stack(b, rng, -5.5, -1.5, y1 + 1.5, y1 + 6.5, F + 0.15, 4)
    lumber_stack(b, rng, 1.5, 4.5, y1 + 2.0, y1 + 6.0, F + 0.15, 3)
    P.ladder(b, "timber", x1 - 0.8, y1 + 7.6, 0.0, F + 0.15, along="x")
    # slabs and sawdust under the floor
    for k in range(6):
        x, y = rng.uniform(-5, 5), rng.uniform(y0 + 3, y1 - 3)
        b.box("bark", x - 1.2, x + 1.2, y - 0.2, y + 0.2, 0.0, 0.12)
    b.box("waste", x0 + 1.0, x1 - 1.0, y0 + 2.0, y1 - 2.0, -0.05, 0.08)


def burner(b, rng):
    R0, R1, H = 4.5, 1.9, 12.0
    b.cylinder("brick", 0, 0, -0.4, 0.9, R0 + 0.35, seg=20)
    P.frustum(b, "pot_iron", 0, 0, 0.9, H, R0, R1, seg=20, cap=False)
    # bands round the shell
    for z in (3.0, 6.0, 9.0):
        r = R0 + (R1 - R0) * (z - 0.9) / (H - 0.9)
        P.frustum(b, "iron", 0, 0, z, z + 0.15, r + 0.04, r + 0.03, seg=20, cap=False)
    # screen dome on top: ribs of iron over the opening
    for k in range(8):
        t = 2 * math.pi * k / 8
        P.strut(b, "iron", (R1 * math.cos(t), R1 * math.sin(t), H), (0, 0, H + 1.4), 0.04)
    P.frustum(b, "iron", 0, 0, H, H + 0.6, R1, R1 * 0.75, seg=16, cap=False)
    # a feed door and the conveyor stub coming in high on one side
    b.box("iron", -0.8, 0.8, -R0 - 0.1, -R0 + 0.3, 0.9, 2.6)
    P.strut(b, "timber", (0, -R1 - 0.6, H - 1.5), (0, -R0 - 9.0, 4.0), 0.35)
    for t in (0.35, 0.75):
        y = -R1 - 0.6 + (-R0 - 9.0 + R1 + 0.6) * t; z = H - 1.5 + (4.0 - H + 1.5) * t
        b.box("timber", -0.15, 0.15, y - 0.15, y + 0.15, -0.3, z - 0.3)


def shed(b, rng):
    x0, x1, y0, y1 = -5.0, 5.0, -15.0, 15.0
    E = 4.8
    for x in (x0, x1):
        for k in range(7):
            y = y0 + k * (y1 - y0) / 6
            b.box("timber", x - 0.13, x + 0.13, y - 0.13, y + 0.13, -0.3, E)
        b.box("timber", x - 0.18, x + 0.18, y0 - 0.2, y1 + 0.2, E - 0.3, E)
    for k in range(7):
        y = y0 + k * (y1 - y0) / 6
        b.box("timber", x0, x1, y - 0.1, y + 0.1, E - 0.3, E)
    P.roof_gable(b, x0, x1, y0, y1, E, 5.0 * 0.5, oh=0.6, gable="siding")
    # lumber under the roof on sleepers
    for (ya, yb) in ((-14, -6), (-5, 3), (4, 13)):
        for xa in (-4.0, 0.4):
            b.box("timber", xa, xa + 3.6, ya + 0.3, ya + 0.5, 0.0, 0.15)
            b.box("timber", xa, xa + 3.6, yb - 0.5, yb - 0.3, 0.0, 0.15)
            lumber_stack(b, rng, xa, xa + 3.6, ya, yb, 0.15, rng.randint(6, 12))
    # loading platform at 3 ft car-floor height along -X (car floor ~0.9 m over a rail head ~0.5 m above the ground)
    pf = 1.4
    for k in range(8):
        y = y0 + k * (y1 - y0) / 7
        b.box("timber", -6.3, -6.0, y - 0.12, y + 0.12, -0.3, pf - 0.1)
    b.box("deck", -6.4, x0, y0, y1, pf - 0.12, pf)


def chipbin(b, rng, pipe=9.5):
    """A chip bin on four legs straddling the chip track (along Y at x 0): the mill's blower pipe comes in over the top
    from +X; a gate and spout under the hopper bottom drop chips into a gondola (3 ft gondola sides ~2.4 m over the
    rail). Origin at the rail head's level on the track centre."""
    lx, ly, Z0, Z1, Z2 = 2.35, 2.2, 5.6, 6.6, 10.0       # leg spacing; hopper bottom, bin floor, bin top
    for x in (-lx, lx):
        for y in (-ly, ly):
            b.box("timber", x - 0.18, x + 0.18, y - 0.18, y + 0.18, -0.6, Z1)
        P.strut(b, "timber", (x, -ly, 0.6), (x, ly, Z1 - 0.6), 0.09)            # sway bracing along the track
        P.strut(b, "timber", (x, ly, 0.6), (x, -ly, Z1 - 0.6), 0.09)
    for y in (-ly, ly):                                     # above-car bracing across: only from 4.6 m up (clearance)
        P.strut(b, "timber", (-lx, y, 4.6), (lx, y, Z1 - 0.3), 0.09)
        b.box("timber", -lx - 0.2, lx + 0.2, y - 0.2, y + 0.2, Z1 - 0.35, Z1)
    # the bin: board walls on the deck, a hopper bottom to the gate
    b.box("deck", -lx - 0.3, lx + 0.3, -ly - 0.3, ly + 0.3, Z1, Z1 + 0.15)
    for x0_, x1_, y0_, y1_ in ((-lx - 0.3, -lx - 0.15, -ly - 0.3, ly + 0.3), (lx + 0.15, lx + 0.3, -ly - 0.3, ly + 0.3),
                               (-lx - 0.3, lx + 0.3, -ly - 0.3, -ly - 0.15), (-lx - 0.3, lx + 0.3, ly + 0.15, ly + 0.3)):
        b.box("siding", x0_, x1_, y0_, y1_, Z1 + 0.15, Z2)
    P.roof_gable(b, -lx - 0.3, lx + 0.3, -ly - 0.3, ly + 0.3, Z2, 1.0, oh=0.3, gable="siding")
    P.frustum(b, "iron", 0, 0, Z0, Z1, 0.45, 1.6, seg=4, cap=False)           # hopper bottom
    b.box("rust_iron", -0.4, 0.4, -0.4, 0.4, Z0 - 0.3, Z0)                    # the gate
    P.strut(b, "rust_iron", (0, 0, Z0 - 0.3), (0, -0.9, Z0 - 1.7), 0.22)        # the spout, swung down over the car
    # the blower pipe: up out of the roof, across to the mill (+X), sloping down to its wall
    P.strut(b, "pot_iron", (0.6, 0, Z2 - 0.2), (0.6, 0, Z2 + 1.6), 0.28)
    P.strut(b, "pot_iron", (0.6, 0, Z2 + 1.6), (pipe, 0, Z2 + 0.4), 0.28)
    # a ladder up a leg to the bin
    P.ladder(b, "timber", lx + 0.5, -ly, 0.0, Z1, along="y")


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    if o.kind == "mill":
        mill(b, rng, o.hl)
    elif o.kind == "chipbin":
        chipbin(b, rng, o.pipe)
    else:
        {"burner": burner, "shed": shed}[o.kind](b, rng)
    objs = b.finish(f"sawmill-{o.kind}")
    print(f"SAWMILL kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        tgt = {"mill": (-6, 0, 5), "burner": (0, 0, 6), "shed": (0, 0, 2), "chipbin": (3, 0, 6)}[o.kind]
        dist = {"mill": 60, "burner": 30, "shed": 34, "chipbin": 26}[o.kind]
        kit.preview(o.render, target=tgt, dist=dist, azimuth=-50, elevation=22)


if __name__ == "__main__":
    main()
