"""Water-stop props for the U&W's open-country tanks (punchlist 50, author 2026-12-16).

A tank out on the line was filled by a pump: in a canyon a small frame pump house by the creek with a steam or gasoline
pump (an iron stack through the roof), on a dry bench a windmill over a well. Either one stands near the tank with
its discharge pipe heading off toward it; the map places them, the pipe only has to read as going somewhere.

Run: blender -b --factory-startup --python waterstop.py -- --kind windmill|pumphouse [--render out.png] [--fbx out.fbx]

- windmill:  a steel four-post windmill tower (12 m) on concrete footings, a 16-blade wheel facing -Y with its
             vane trailing +Y, a platform under the head, the pump rod down to a pump stand over the well, and a
             discharge pipe running off along +X at the ground. Origin on the ground at the tower's centre.
- pumphouse: a board-and-batten pump house, 4.2 x 5.5 m, on a stone footing, corrugated gable roof, a plank door
             in the -Y gable, a window each side, the pump's iron stack through the roof, the suction pipe out the
             -X side (toward the water) and the discharge out +X (toward the tank), cordwood stacked beside the door.
             Origin on the ground at the floor's centre; the footing goes 0.6 m down so it sits into a slope.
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
    p.add_argument("--kind", choices=["windmill", "pumphouse"], required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def pipe(b, a, c, r=0.07):
    b.prism("rust_iron", [(r * math.cos(2 * math.pi * i / 8), r * math.sin(2 * math.pi * i / 8)) for i in range(8)], a, c)


def windmill(b, rng):
    H = 12.0
    foot, head = 1.6, 0.35
    for sx in (-1, 1):                                         # concrete footings, legs, the tower's taper
        for sy in (-1, 1):
            b.box("concrete", sx * foot - 0.3, sx * foot + 0.3, sy * foot - 0.3, sy * foot + 0.3, -0.6, 0.15)
            P.strut(b, "iron", (sx * foot, sy * foot, -0.2), (sx * head, sy * head, H), 0.05)
    n = 6
    for k in range(1, n + 1):                                  # girts at each panel, X-braces (rods) between them
        f0, f1 = (k - 1) / n, k / n
        z0, z1 = H * f0, H * f1
        r0, r1 = foot + (head - foot) * f0, foot + (head - foot) * f1
        for s in (-1, 1):
            P.strut(b, "iron", (-r1, s * r1, z1), (r1, s * r1, z1), 0.03)
            P.strut(b, "iron", (s * r1, -r1, z1), (s * r1, r1, z1), 0.03)
            P.strut(b, "iron", (-r0, s * r0, z0), (r1, s * r1, z1), 0.012)
            P.strut(b, "iron", (r0, s * r0, z0), (-r1, s * r1, z1), 0.012)
            P.strut(b, "iron", (s * r0, -r0, z0), (s * r1, r1, z1), 0.012)
            P.strut(b, "iron", (s * r0, r0, z0), (s * r1, -r1, z1), 0.012)
    zp = H - 1.4                                               # the service platform, round, under the head
    P.frustum(b, "deck", 0.0, 0.0, zp - 0.06, zp, 1.05, 1.05, seg=16)
    for i in range(8):
        t = 2 * math.pi * i / 8
        P.strut(b, "iron", (1.0 * math.cos(t), 1.0 * math.sin(t), zp), (1.0 * math.cos(t), 1.0 * math.sin(t), zp + 0.9), 0.015)
    P.frustum(b, "iron", 0.0, 0.0, zp + 0.88, zp + 0.92, 1.0, 1.0, seg=16, cap=False)
    P.ladder(b, "iron", foot * 0.98 + 0.05, 0.0, 0.0, zp, along="y")
    # the head: gearbox, the wheel on its shaft toward -Y, tail vane toward +Y, all on a turntable
    zh = H + 0.25
    b.box("iron", -0.3, 0.3, -0.3, 0.3, H, H + 0.25)
    b.box("tank", -0.22, 0.22, -0.55, 0.45, zh, zh + 0.5)
    hub = (0.0, -0.85, zh + 0.25)
    b.prism("iron", [(0.11 * math.cos(2 * math.pi * i / 10), 0.11 * math.sin(2 * math.pi * i / 10)) for i in range(10)],
            (0.0, -0.6, hub[2]), (0.0, -0.95, hub[2]))
    R0, R1 = 0.45, 1.8
    for i in range(18):                                        # blades: curved sheet sails, slight pitch
        t = 2 * math.pi * i / 18
        p0 = (R0 * math.cos(t), hub[1], hub[2] + R0 * math.sin(t))
        p1 = (R1 * math.cos(t), hub[1] - 0.06, hub[2] + R1 * math.sin(t))
        b.prism("tank", [(-0.17, -0.012), (0.17, -0.012), (0.17, 0.012), (-0.17, 0.012)], p0, p1)
    for rr in (R0, 1.15, R1):                                  # the wheel's rims
        for i in range(18):
            t0, t1 = 2 * math.pi * i / 18, 2 * math.pi * (i + 1) / 18
            P.strut(b, "iron", (rr * math.cos(t0), hub[1] + 0.03, hub[2] + rr * math.sin(t0)),
                    (rr * math.cos(t1), hub[1] + 0.03, hub[2] + rr * math.sin(t1)), 0.012)
    for i in range(6):                                         # arms
        t = 2 * math.pi * i / 6
        P.strut(b, "iron", (0.0, hub[1] + 0.03, hub[2]), (R1 * math.cos(t), hub[1] + 0.03, hub[2] + R1 * math.sin(t)), 0.018)
    P.strut(b, "iron", (0.0, 0.4, zh + 0.3), (0.0, 2.6, zh + 0.45), 0.035)                     # vane stem
    P.strut(b, "iron", (0.0, 0.4, zh + 0.1), (0.0, 2.2, zh + 0.45), 0.015)
    b.prism("tank", [(-0.01, -0.55), (0.01, -0.55), (0.01, 0.55), (-0.01, 0.55)], (0.0, 2.1, zh + 0.5), (0.0, 3.4, zh + 0.5))
    b.cylinder("iron", 0.0, 0.0, 0.9, H, 0.025, seg=6)                                     # pump rod
    # pump stand over the well: a plank well cover, the pump's iron body and handle, the discharge pipe
    b.box("timber", -0.9, 0.9, -0.9, 0.9, -0.1, 0.12)
    b.cylinder("iron", 0.0, 0.0, 0.12, 1.0, 0.09, seg=10)
    b.cylinder("iron", 0.0, 0.0, 0.95, 1.05, 0.13, seg=10)
    pipe(b, (0.0, 0.0, 0.45), (0.9, 0.0, 0.45))
    pipe(b, (0.9, 0.0, 0.45), (1.2, 0.0, 0.05))
    pipe(b, (1.2, 0.0, 0.05), (6.0, 0.0, 0.05))
    pipe(b, (6.0, 0.0, 0.05), (6.4, 0.0, -0.4))                # into the ground: the line to the tank runs buried


def pumphouse(b, rng):
    X, Y = 2.1, 2.75
    E, RISE = 3.0, 1.5
    t = 0.15
    b.box("stone", -X - 0.12, X + 0.12, -Y - 0.12, Y + 0.12, -0.6, 0.3)                    # footing
    win = (-0.5, 0.5, 1.2, 2.1)
    for s in (-1, 1):
        P.wall(b, "siding", "x", s * X, s, -Y, Y, 0.3, E, openings=[win], t=t)
        P.sash_window(b, "x", s * X, s, *win, t=t, cols=2, rows=2, sill="trim")
        for a in [k * 0.5 - Y + 0.25 for k in range(11)]:                                 # battens
            if win[0] - 0.05 < a < win[1] + 0.05 and True:
                P.put(b, "siding", "x", s * X, s, a - 0.03, a + 0.03, 0.0, 0.03, 0.3, win[2] - 0.1)
                P.put(b, "siding", "x", s * X, s, a - 0.03, a + 0.03, 0.0, 0.03, win[3] + 0.05, E)
            else:
                P.put(b, "siding", "x", s * X, s, a - 0.03, a + 0.03, 0.0, 0.03, 0.3, E)
    door = (-0.55, 0.55, 0.3, 2.4)
    for s in (-1, 1):
        P.wall(b, "siding", "y", s * Y, s, -X, X, 0.3, E, openings=[door] if s < 0 else [], t=t)
        P.gable_wall(b, "siding", "y", s * Y, s, -X, X, E, RISE, t=t)
        for a in [k * 0.5 - X + 0.25 for k in range(9)]:
            if s < 0 and door[0] - 0.15 < a < door[1] + 0.15:
                continue
            ztop = E + RISE * (1 - abs(a) / X)
            P.put(b, "siding", "y", s * Y, s, a - 0.03, a + 0.03, 0.0, 0.03, 0.3, ztop - 0.05)
    P.board_door(b, "y", -Y, -1, *door, t=t)
    for sx in (-1, 1):                                                                    # corner boards
        for sy in (-1, 1):
            b.box("trim", sx * X - 0.06, sx * X + 0.06, sy * Y - 0.06, sy * Y + 0.06, 0.3, E)
    b.box("timber", -0.9, 0.9, -Y - 0.9, -Y, 0.0, 0.3)                                    # step
    P.roof_gable(b, -X, X, -Y, Y, E, RISE, oh=0.35)
    P.iron_stack(b, 0.9, 1.2, E + 0.6, 3.6, r=0.18, guys=3)                                # the pump's boiler stack
    # pipes: suction out the -X side and down, discharge out the +X side, along the ground and into it
    pipe(b, (-X - 0.05, -1.2, 0.7), (-X - 0.6, -1.2, 0.7), r=0.09)
    pipe(b, (-X - 0.6, -1.2, 0.7), (-X - 0.6, -1.2, -0.6), r=0.09)
    pipe(b, (X + 0.05, 1.4, 0.6), (X + 0.6, 1.4, 0.6))
    pipe(b, (X + 0.6, 1.4, 0.6), (X + 0.9, 1.4, 0.05))
    pipe(b, (X + 0.9, 1.4, 0.05), (X + 5.0, 1.4, 0.05))
    pipe(b, (X + 5.0, 1.4, 0.05), (X + 5.4, 1.4, -0.4))
    # cordwood for the boiler, stacked against the front wall beside the door between two pairs of stakes
    x0 = 1.0
    for k in range(5):
        z = 0.1 + k * 0.2
        for j in range(6):
            x = x0 + 0.1 + j * 0.2 + (0.1 if k % 2 else 0.0)
            if x > x0 + 1.15:
                continue
            b.prism("bark", [(0.09 * math.cos(2 * math.pi * i / 6), 0.09 * math.sin(2 * math.pi * i / 6)) for i in range(6)],
                    (x, -Y - 0.25, z), (x, -Y - 1.25, z))
    for x in (x0, x0 + 1.3):
        for y in (-Y - 0.25, -Y - 1.25):
            b.box("timber", x - 0.04, x + 0.04, y - 0.04, y + 0.04, -0.3, 1.2)


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    {"windmill": windmill, "pumphouse": pumphouse}[o.kind](b, rng)
    objs = b.finish(f"waterstop-{o.kind}")
    print(f"WATERSTOP kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        cam = {"windmill": dict(target=(0, 0, 6.5), dist=26), "pumphouse": dict(target=(0, 0, 2.2), dist=14)}[o.kind]
        kit.preview(o.render, azimuth=-40, elevation=14, **cam)


if __name__ == "__main__":
    main()
