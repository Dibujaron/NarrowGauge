"""Gauge-transfer structures for the U&W's Wellington docks (punchlist 32; second pass 2026-12-16, author: "the transfer
points definitely all need strong models").

At each dock the 3 ft track and the standard-gauge track run parallel 14 m apart (U&W lore/wellington/plan.py, DOCKS).
Frame: origin at rail head midway between the two tracks at the dock's middle; the tracks run along Y (Unity -Z), the
3 ft track at x = +7 and the standard gauge at x = -7 (Unity -7 and +7: the FBX mirrors X). --grade tilts the whole
thing along the tracks (the dock tracks fall ~0.7-1%): rise per metre toward Unity +Z.

Clearances (checked on every build, CLEARANCE lines): nothing below 3.9 m within 1.45 m of the 3 ft track's centre, nor
below 4.7 m within 1.65 m of the standard gauge's. Outside the two tracks there is other track close by (the dock lead
4.5 m beyond the 3 ft track, the Rio Grande siding 5 m beyond the standard gauge), so everything stands between them or
overhead.

- dock:   the general transfer: a car-floor platform between the gauges the length of the dock, a board-and-batten
          transfer house over its middle with a sliding door at every car spot on both sides, its eaves out over the
          car roofs; an office at one end; open platform at the ends with freight, hand trucks and a derrick for heavy
          pieces; ramps down at both ends.
- liquid: the liquid transfer: a brick pump house with its steam pump's stack, two receiving tanks on saddles, a
          raised catwalk along each track at dome height with fold-down gangways and swinging spouts at each spot, the
          headers on piers, fire barrels, oil-stained ground.
- coal:   the bulk transload: a board-and-batten track-hopper house over the standard gauge, a drive house with its
          stack, an enclosed conveyor gallery on braced trestle bents up across to a timber bin on heavy braced bents
          over the 3 ft track, apron chutes with counterweights, a walkway and railing on top, coal spilled about.
- stock:  the livestock transfer: pens with gates and an alley between the tracks, an open feed shed over part of them,
          troughs, a windmill and tank, hay stacked, and cleated loading chutes up to the car doors on both tracks.

Run: blender -b --factory-startup --python transload.py -- --kind dock|liquid|coal|stock --length 90 [--grade -0.009]
         [--seed 1] [--render out.png] [--view a|b|top] [--fbx out.fbx]
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402
import signs as S  # noqa: E402
import enginehouse as EH  # noqa: E402

NG, SG = 7.0, -7.0          # track centres (x)
NG_HALF, SG_HALF = 1.55, 1.75   # clear half-widths for cars beside a platform (3 ft, standard gauge)
NG_FLOOR, SG_FLOOR = 1.0, 1.2   # car floors over rail head
NG_TOP, SG_TOP = 3.6, 4.4       # car roofs over rail head (box cars; tank domes lower)


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["dock", "liquid", "coal", "stock"], required=True)
    p.add_argument("--length", type=float, default=90.0)
    p.add_argument("--grade", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--view", default="a", choices=["a", "b", "top", "low", "c", "d"])
    p.add_argument("--cars", action="store_true", help="preview: car-sized blocks on both tracks")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def railing(b, pts, z, h=1.05, mat="timber", every=1.8):
    """A post-and-rail railing along a polyline of (x, y) at deck height z."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L // every))
        for k in range(n + 1):
            f = k / n
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            b.box(mat, x - 0.04, x + 0.04, y - 0.04, y + 0.04, z, z + h)
        for zz in (z + h * 0.5, z + h):
            P.strut(b, mat, (x0, y0, zz), (x1, y1, zz), 0.03)


def platform(b, x0, x1, y0, y1, z, posts_every=2.4):
    """A plank deck at z between x0..x1 on timber posts and sills, fascia boards along the track edges, a heavy
    rubbing timber at each edge (the car doors swing over it)."""
    b.box("deck", x0, x1, y0, y1, z - 0.1, z)
    for x in (x0, x1 - 0.12):
        b.box("timber", x, x + 0.12, y0, y1, z - 0.4, z - 0.1)
    b.box("timber", x0 + 0.12, x1 - 0.12, y0, y0 + 0.2, z - 0.4, z - 0.1)
    b.box("timber", x0 + 0.12, x1 - 0.12, y1 - 0.2, y1, z - 0.4, z - 0.1)
    n = int((y1 - y0) // posts_every)
    for k in range(n + 1):
        y = y0 + 0.1 + k * (y1 - y0 - 0.2) / n
        for x in (x0 + 0.06, x1 - 0.06):
            b.box("timber", x - 0.1, x + 0.1, y - 0.1, y + 0.1, -0.9, z - 0.4)
    # skirt boards between the posts (dark gap under the deck reads as a void otherwise)
    for x in (x0 + 0.02, x1 - 0.06):
        b.box("timber", x, x + 0.04, y0, y1, -0.6, z - 0.4)


def ramp(b, x0, x1, y_top, y_foot, z):
    s = 1 if y_foot > y_top else -1
    b.prism("deck", [(-(x1 - x0) / 2, -0.12), ((x1 - x0) / 2, -0.12), ((x1 - x0) / 2, 0.0), (-(x1 - x0) / 2, 0.0)],
            ((x0 + x1) / 2, y_top, z), ((x0 + x1) / 2, y_foot, 0.05))
    for x in (x0, x1):
        b.prism("timber", [(-0.06, -0.3), (0.06, -0.3), (0.06, 0.0), (-0.06, 0.0)], (x, y_top, z - 0.05), (x, y_foot, 0.0))


def derrick(b, x, y, z, boom_to):
    """A guyed timber derrick: mast, boom with its fall, a hand winch at the foot."""
    mz = z + 8.5
    b.box("timber", x - 0.16, x + 0.16, y - 0.16, y + 0.16, z, mz)
    b.box("iron", x - 0.2, x + 0.2, y - 0.2, y + 0.2, mz, mz + 0.25)
    bx, by = boom_to
    tip = (bx, by, z + 6.2)
    P.strut(b, "timber", (x, y, z + 0.8), tip, 0.11)
    P.strut(b, "iron", (x, y, mz), tip, 0.015)
    P.strut(b, "iron", tip, (bx, by, z + 4.3), 0.012)                                    # hook held up over car tops
    b.box("iron", bx - 0.12, bx + 0.12, by - 0.12, by + 0.12, z + 3.9, z + 4.3)
    for k in range(3):                     # guys
        t = 2 * math.pi * k / 3 + 0.5
        P.strut(b, "iron", (x, y, mz + 0.1), (x + math.cos(t) * 3.6, y + math.sin(t) * 3.6, z), 0.012)   # to deadmen in the deck
    b.box("iron", x + 0.3, x + 1.0, y - 0.35, y + 0.35, z, z + 0.9)                    # the winch
    b.cylinder("iron", x + 0.65, y, z + 0.9, z + 0.95, 0.3, seg=10)


# ---------------------------------------------------------------------------------------------------------- dock ------
SILL = 0.04     # door thresholds stand over the deck: a sill flush with it lay in the deck's face (z-fighting)


def dock(b, L, rng):
    x0, x1 = SG + SG_HALF + 0.05, NG - NG_HALF - 0.05       # deck edges: -5.20 .. 5.40
    z = 1.1
    platform(b, x0, x1, -L / 2, L / 2, z)
    ramp(b, x0 + 1.5, x1 - 1.5, -L / 2, -L / 2 - 8.0, z)
    ramp(b, x0 + 1.5, x1 - 1.5, L / 2, L / 2 + 8.0, z)
    # the transfer house: y -Lh/2 .. Lh/2, walls 0.35 in from the deck edges
    Lh = min(54.0, L - 30.0)
    hy0, hy1 = -Lh / 2, Lh / 2
    wx0, wx1 = x0 + 0.35, x1 - 0.35
    E = z + 4.7                                                   # eave over rail head 5.8 (fascia bottom 5.0)
    spots = [hy0 + 4.5 + 6.0 * i for i in range(int((Lh - 6) // 6) + 1)]
    for wx, out in ((wx0, -1), (wx1, 1)):
        ops = []
        for k, y in enumerate(spots):
            if k % 2 == 0:
                ops.append((y - 1.5, y + 1.5, z + SILL, z + 2.9, "door"))
            else:
                ops.append((y - 0.6, y + 0.6, z + 1.2, z + 2.6))  # window
        EH.wall(b, "x", wx, out, hy0, hy1, -0.9, E, ops, glazed=True)
        for lo, hi, zl, zh, *_ in ops:
            if zl <= z + SILL + 0.01:
                # sliding door, pushed half open along its track, the track rail over it; it hangs clear of the
                # casings (0.05 out) so its back doesn't lie in their faces
                b.box("door", min(wx + out * 0.06, wx + out * 0.16), max(wx + out * 0.06, wx + out * 0.16), hi - 0.4, hi + 1.4, zl, zh + 0.1)
                for zz in (zl + 0.5, zh - 0.5):
                    b.box("door", min(wx + out * 0.16, wx + out * 0.2), max(wx + out * 0.16, wx + out * 0.2), hi - 0.35, hi + 1.35, zz - 0.07, zz + 0.07)
                b.box("iron", min(wx, wx + out * 0.22), max(wx, wx + out * 0.22), lo - 0.2, hi + 1.8, zh + 0.13, zh + 0.23)
    for y, out in ((hy0, -1), (hy1, 1)):
        EH.wall(b, "y", y, out, wx0, wx1, -0.9, E, [(-1.6, 1.6, z + SILL, z + 3.0, "door")])
        b.box("door", -1.6 - 1.9, -1.6 + 0.0, min(y + out * 0.06, y + out * 0.18), max(y + out * 0.06, y + out * 0.18), z + SILL, z + 3.05)
    hw = (wx1 - wx0) / 2
    rise = hw * 0.45
    cx = (wx0 + wx1) / 2
    for y in (hy0, hy1):
        b.prism("siding", [(-hw, 0.0), (hw, 0.0), (0.0, rise)], (cx, y - 0.0, E), (cx, y + (0.15 if y < 0 else -0.15), E))
    # roof with deep eaves out over the car roofs (eave edge ~5.3 m over the rail at x 6.6 / -6.4). A thick slab (0.2):
    # the wall tops and gable infill end inside it, and at 7 cm under its top they flickered through at a distance
    # (author, 2026-12-20, playthrough 1: z-fighting on this roof)
    P.roof_gable(b, wx0, wx1, hy0, hy1, E, rise, oh=1.3, t=0.2)
    for y in [hy0 + 1.0 + 6.0 * i for i in range(int((Lh - 2) // 6) + 1)]:     # eave brackets
        for wx, out in ((wx0, -1), (wx1, 1)):
            P.strut(b, "timber", (wx + out * 0.05, y, E - 1.0), (wx + out * 1.15, y, E - 0.4), 0.06)
    for y in (hy0 + Lh * 0.25, hy0 + Lh * 0.75):                                # ventilators on the ridge
        b.box("siding", cx - 0.6, cx + 0.6, y - 0.6, y + 0.6, E + rise - 0.2, E + rise + 0.8)
        P.roof_gable(b, cx - 0.6, cx + 0.6, y - 0.6, y + 0.6, E + rise + 0.8, 0.4, oh=0.25, fascia=None, gable="siding")
    # the house's name on both long walls, under the eave soffit (E - 0.59) between two brackets (y -2 and 4). Until
    # 2026-12-20 the boards faced the wall (along was (0, -out, 0)) and ran up into the roof slab.
    # Two hands, one a side; nobody at the railroad had the time to match them (author, 2026-12-30).
    S.sign(b, "TRANSFER HOUSE", (wx0 - 0.06, 1.0, E - 1.05), (0, -1, 0), (0, 0, 1), 5.0, 0.7, 0.42, board="paint_white",
           ink="paint_black", hand=4, shape="planks", tilt=0.5)
    S.sign(b, "TRANSFER HOUSE", (wx1 + 0.06, 1.0, E - 1.05), (0, 1, 0), (0, 0, 1), 4.6, 0.6, 0.38, board="timber", ink="paint_white",
           hand=2, shape="planks", crowd=1.0, tilt=-0.7)
    # the agent's office at the west (+Y) end of the house, on the platform
    oy0, oy1 = hy1, hy1 + 6.0
    EH.wall(b, "x", wx0, -1, oy0, oy1, z, z + 3.2, [(oy0 + 2.0, oy0 + 3.3, z + 1.0, z + 2.4)])
    EH.wall(b, "x", wx1, 1, oy0, oy1, z, z + 3.2, [(oy0 + 2.0, oy0 + 3.3, z + 1.0, z + 2.4)])
    EH.wall(b, "y", oy1, 1, wx0, wx1, z, z + 3.2, [(cx - 2.6, cx - 1.6, z, z + 2.2, "door"), (cx + 0.4, cx + 1.8, z + 1.0, z + 2.4)])
    b.box("door", cx - 2.6, cx - 1.6, oy1 - 0.05, oy1, z, z + 2.2)
    P.roof_gable(b, wx0, wx1, oy0 + 0.15, oy1, z + 3.2, hw * 0.3, oh=0.35, gable="siding")
    P.iron_stack(b, cx + 1.5, oy0 + 3.0, z + 3.2 + hw * 0.3 - 0.4, 1.6, r=0.12)
    # railroad-neutral (author, 2026-12-20, playthrough 1: the player names their own railroad; was "U & W  FREIGHT  AGENT")
    S.sign(b, "FREIGHT AGENT", (cx - 0.4, oy1 + 0.05, z + 2.75), (-1, 0, 0), (0, 0, 1), 3.4, 0.44, 0.26, board="trim", ink="sash", hand=3)
    b.box("iron", cx - 3.4, cx - 2.6, oy1 + 0.4, oy1 + 1.4, z, z + 0.15)                    # platform scale
    b.box("iron", cx - 3.3, cx - 3.2, oy1 + 0.4, oy1 + 0.5, z + 0.15, z + 1.3)
    b.box("iron", cx - 3.3, cx - 2.8, oy1 + 0.4, oy1 + 0.5, z + 1.25, z + 1.35)
    # the derrick at the east (-Y) end, its boom swung over the standard-gauge track's flatcars
    derrick(b, cx, -L / 2 + 5.0, z, (SG + 0.2, -L / 2 + 9.0))
    # freight on the open platform beyond the house, and inside under the roof
    for yr in ((-L / 2 + 9.5, hy0 - 1.0), (oy1 + 3.5, L / 2 - 1.5), (hy0 + 1.0, hy1 - 1.0)):
        n = int((yr[1] - yr[0]) / 3.5)
        for _ in range(max(1, n)):
            y = rng.uniform(*yr)
            x = rng.uniform(wx0 + 1.0, wx1 - 1.0)
            k = rng.random()
            if k < 0.45:
                h = P.crate(b, rng, x, y, z, big=rng.random() < 0.3)
                if rng.random() < 0.35:
                    P.crate(b, rng, x, y, z + h)
            elif k < 0.7:
                P.barrels(b, x - 0.6, y, z, n=rng.randint(1, 4), along="x" if rng.random() < 0.5 else "y")
            elif k < 0.88:
                P.sacks(b, x - 0.8, y, z, n=rng.randint(2, 5))
            else:
                P.hand_truck(b, x, y, z, ang=rng.uniform(0, 6.28))
    # a stack of rails and a bundle of ties waiting for the derrick, at the east end
    for i in range(6):
        b.box("iron", cx - 2.5 + i * 0.16, cx - 2.42 + i * 0.16, -L / 2 + 0.6, -L / 2 + 9.0, z, z + 0.15)
    for i in range(3):
        for j in range(2):
            b.box("timber", cx + 0.4 + i * 0.3, cx + 0.62 + i * 0.3, -L / 2 + 6.0, -L / 2 + 8.4, z + j * 0.18, z + j * 0.18 + 0.16)
    for y in (-L / 2 + 1.0, L / 2 - 1.0):
        P.lamp(b, cx, y, z, h=4.0, arm=0.6, toward=(0, -1 if y > 0 else 1))


# --------------------------------------------------------------------------------------------------------- liquid -----
def tank_h(b, x, y0, y1, zc, r):
    """A horizontal tank along Y on concrete saddles, a manway dome and a vent."""
    seg = 20
    b.prism("tank", [(r * math.cos(t), r * math.sin(t)) for t in (2 * math.pi * i / seg for i in range(seg))], (x, y0, zc), (x, y1, zc))
    for y, d in ((y0, -1), (y1, 1)):
        b.prism("tank", [(r * 0.8 * math.cos(t), r * 0.8 * math.sin(t)) for t in (2 * math.pi * i / seg for i in range(seg))], (x, y, zc), (x, y + d * 0.25, zc))
    for y in (y0 + 1.2, y1 - 1.2):
        b.box("concrete", x - r * 0.85, x + r * 0.85, y - 0.35, y + 0.35, -0.6, zc - r * 0.55)
    b.cylinder("tank", x, (y0 + y1) / 2, zc + r - 0.1, zc + r + 0.4, 0.38, seg=10)
    b.cylinder("iron", x, y0 + 1.5, zc + r - 0.1, zc + r + 0.9, 0.06, seg=6)


def liquid(b, L, rng):
    # pump house between the tracks at the middle: brick, gable, a stack for its steam pump's boiler
    hx0, hx1, hy0, hy1 = -3.0, 3.0, -4.0, 4.0
    E = 3.6
    for x, out in ((hx0, -1), (hx1, 1)):
        ops = [(-2.6, -1.4, 1.0, 2.4), (1.4, 2.6, 1.0, 2.4)]
        P.wall(b, "brick", "x", x, out, hy0, hy1, -0.9, E, ops, t=0.35)
        for lo, hi, zl, zh in ops:
            P.sash_window(b, "x", x, out, lo, hi, zl, zh, t=0.35, cols=2, rows=3)
            P.arch_ring(b, "brick", "x", x, out, (lo + hi) / 2, zh, hi - lo, 0.18, band=0.22)
    for y, out in ((hy0, -1), (hy1, 1)):
        ops = [(-0.7, 0.7, 0.0, 2.4)]
        P.wall(b, "brick", "y", y, out, hx0, hx1, -0.9, E, ops, t=0.35)
        P.board_door(b, "y", y, out, -0.7, 0.7, 0.0, 2.4, t=0.35)
        P.gable_wall(b, "brick", "y", y, out, hx0, hx1, E, 3.0 * 0.6, t=0.35)
    P.corbel(b, "brick", "x", hx0, -1, hy0, hy1, E - 0.3, courses=2, step=0.05, h=0.1)
    P.corbel(b, "brick", "x", hx1, 1, hy0, hy1, E - 0.3, courses=2, step=0.05, h=0.1)
    P.roof_gable(b, hx0, hx1, hy0, hy1, E, 3.0 * 0.6, oh=0.45)
    P.iron_stack(b, 1.2, 2.2, E + 1.0, 5.5, r=0.25, guys=3)
    S.sign(b, "OIL TRANSFER", (0.0, hy0, E - 0.65), (1, 0, 0), (0, 0, 1), 4.4, 0.6, 0.4, board=None, ink="paint_white", face="stencil",
           spacing=1.1)
    # receiving tanks at both ends between the tracks
    for ya, yb in ((-L / 2 + 3.0, -L / 2 + 13.0), (L / 2 - 13.0, L / 2 - 3.0)):
        tank_h(b, 0.0, ya, yb, 2.3, 1.7)
    # catwalks along each track at dome height, with fold-down gangways and a swinging spout at each spot
    for tx, s, top in ((NG, -1, 3.0), (SG, 1, 3.6)):
        cw = tx + s * 2.2                                          # catwalk's car-side edge
        c0, c1 = min(cw, cw + s * 1.0), max(cw, cw + s * 1.0)
        b.box("deck", c0, c1, -L / 2 + 2.0, L / 2 - 2.0, top - 0.08, top)
        n = int((L - 4) // 3.0)
        for k in range(n + 1):
            y = -L / 2 + 2.0 + k * (L - 4) / n
            for x in (c0 + 0.1, c1 - 0.1):
                b.box("timber", x - 0.09, x + 0.09, y - 0.09, y + 0.09, -0.6, top - 0.08)
            if k % 2 == 0:
                P.strut(b, "timber", (c0 + 0.1, y, 0.2), (c1 - 0.1, y, top - 0.3), 0.05)
        railing(b, [((c0 if s < 0 else c1), -L / 2 + 2.0), ((c0 if s < 0 else c1), L / 2 - 2.0)], top, mat="timber")
        P.ladder(b, "timber", (c0 + c1) / 2, -L / 2 + 1.7, -0.2, top + 0.9, along="x")
        for k in range(int((L - 10) // 10) + 1):
            y = -L / 2 + 6.0 + k * 10.0
            if abs(y) < 5.5:
                continue
            # a gangway folded up (hinged at the catwalk edge, standing clear of the cars)
            b.box("deck", min(cw, cw - s * 0.08), max(cw, cw - s * 0.08), y - 0.45, y + 0.45, top, top + 1.2)
            P.strut(b, "iron", (cw + s * 0.5, y, top + 2.2), (cw - s * 0.02, y, top + 1.2), 0.012)
            # standpipe and spout swung back over the catwalk
            px = cw + s * 0.8
            b.cylinder("rust_iron", px, y + 0.9, -0.3, top + 2.4, 0.09, seg=8)
            P.strut(b, "rust_iron", (px, y + 0.9, top + 2.3), (px + s * 0.1, y + 2.3, top + 2.3), 0.06)
            P.strut(b, "rust_iron", (px + s * 0.1, y + 2.3, top + 2.3), (px + s * 0.1, y + 2.3, top + 1.4), 0.055)
            b.cylinder("iron", px, y + 0.9, top + 0.95, top + 1.05, 0.25, seg=10)
        # the header along the catwalk's back, on the catwalk's posts
        hx = c1 + 0.15 if s < 0 else c0 - 0.15
        b.prism("rust_iron", [(0.13 * math.cos(t), 0.13 * math.sin(t)) for t in (2 * math.pi * i / 10 for i in range(10))],
                (hx, -L / 2 + 2.0, 0.6), (hx, L / 2 - 2.0, 0.6))
        b.prism("rust_iron", [(-0.09, -0.09), (0.09, -0.09), (0.09, 0.09), (-0.09, 0.09)], (hx, 0.0, 0.6), (hx0 if s > 0 else hx1, 0.0, 0.6))
        # (no oil-stain slab along the track: at rail head it covered the rails and ties, author 2026-12-16)
    for x, y in ((-1.5, -6.0), (1.6, 6.2), (-1.2, L / 2 - 15.5)):    # fire barrels with buckets, a sand box
        P.barrels(b, x, y, 0.0, n=1)
        b.cylinder("rust_iron", x + 0.45, y, 0.88, 1.1, 0.12, seg=8)
    b.box("timber", 1.4, 2.6, -7.2, -6.4, 0.0, 0.7)
    P.barrels(b, -2.4, 5.2, 0.0, n=4, along="y")
    P.barrels(b, -1.75, 5.2, 0.0, n=3, along="y")
    P.lamp(b, 0.0, -L / 2 + 1.0, 0.0, h=4.5, arm=0.01)
    P.lamp(b, 0.0, L / 2 - 1.0, 0.0, h=4.5, arm=0.01)


# ----------------------------------------------------------------------------------------------------------- coal -----
def braced_bent(b, xs, y, z0, z1, s=0.16):
    """A timber bent of posts at xs across X at y, a cap, sills, and X bracing between each pair of posts."""
    for x in xs:
        b.box("timber", x - s, x + s, y - s, y + s, z0, z1)
    b.box("timber", min(xs) - 0.35, max(xs) + 0.35, y - s - 0.03, y + s + 0.03, z1, z1 + 0.32)
    for xa, xb in zip(xs, xs[1:]):
        P.strut(b, "timber", (xa, y, z0 + 0.5), (xb, y, z1 - 0.4), 0.06)
        P.strut(b, "timber", (xb, y, z0 + 0.5), (xa, y, z1 - 0.4), 0.06)


def coal(b, L, rng):
    import mathutils
    # track-hopper house over the standard-gauge track, toward the -Y end
    hy = -L / 2 + 22
    x0, x1 = SG - 2.6, SG + 3.4                           # outer wall 2.6 m out: the Rio Grande siding is 5 m beyond
    hl = 7.0
    b.box("concrete", x0 - 0.3, x1 + 0.3, hy - hl - 0.3, hy + hl + 0.3, -1.2, -0.2)
    E = 6.2
    EH.wall(b, "x", x0, -1, hy - hl, hy + hl, -0.2, E, [(hy - 4.0, hy - 2.8, 3.4, 4.8), (hy + 2.8, hy + 4.0, 3.4, 4.8)])
    EH.wall(b, "x", x1, 1, hy - hl, hy + hl, -0.2, E, [(hy - 4.0, hy - 2.8, 3.4, 4.8), (hy + 2.8, hy + 4.0, 3.4, 4.8)])
    for y, out in ((hy - hl, -1), (hy + hl, 1)):
        EH.wall(b, "y", y, out, x0, x1, -0.2, E, [(SG - 2.2, SG + 2.2, -0.2, 5.4)], glazed=False)
        b.prism("siding", [(-(x1 - x0) / 2, 0.0), ((x1 - x0) / 2, 0.0), (0.0, (x1 - x0) / 2 * 0.5)],
                ((x0 + x1) / 2, y, E), ((x0 + x1) / 2, y - out * 0.15, E))
    P.roof_gable(b, x0, x1, hy - hl, hy + hl, E, (x1 - x0) / 2 * 0.5, oh=0.45)
    # the drive house beside it (between the tracks), with its boiler stack
    dx0, dx1, dy0, dy1 = x1 + 0.4, x1 + 4.6, hy - 4.0, hy + 1.0
    # on a concrete foundation down into the ground: it falls away beside the track and the walls hung in the air (punchlist 106)
    b.box("concrete", dx0 - 0.05, dx1 + 0.1, dy0 - 0.1, dy1 + 0.1, -2.6, -0.35)
    EH.wall(b, "x", dx1, 1, dy0, dy1, -0.4, 3.4, [(dy0 + 1.6, dy0 + 2.8, 1.2, 2.6)])
    EH.wall(b, "y", dy0, -1, dx0, dx1, -0.4, 3.4, [(dx0 + 1.4, dx0 + 2.6, 0.0, 2.3)], glazed=False)
    EH.wall(b, "y", dy1, 1, dx0, dx1, -0.4, 3.4, [(dx0 + 1.4, dx0 + 2.6, 1.2, 2.6)])
    # its own wall on the hopper house's side and a gable roof (author, 2026-12-17: the lean-to roof read wrong on a
    # house standing clear of its neighbour), the ridge along Y, the gable ends boarded
    EH.wall(b, "x", dx0, -1, dy0, dy1, -0.4, 3.4, [])
    gr = (dx1 - dx0) / 2 * 0.5
    for y, out in ((dy0, -1), (dy1, 1)):
        b.prism("siding", [(-(dx1 - dx0) / 2, 0.0), ((dx1 - dx0) / 2, 0.0), (0.0, gr)],
                ((dx0 + dx1) / 2, y, 3.4), ((dx0 + dx1) / 2, y - out * 0.15, 3.4))
    P.roof_gable(b, dx0, dx1, dy0, dy1, 3.4, gr, oh=0.35)
    P.iron_stack(b, dx1 - 1.0, dy0 + 1.0, 3.6, 6.0, r=0.22, guys=3)
    # the bin over the 3 ft track, on heavy braced bents
    by0, by1 = 4.0, 17.0
    bz0, bz1 = 4.9, 10.4                                  # bin floor clear of 3 ft cars and engine stacks
    bx0, bx1 = NG - 3.1, NG + 3.1
    for y in (by0, by0 + (by1 - by0) / 3, by0 + 2 * (by1 - by0) / 3, by1):
        for x in (NG - 2.7, NG + 2.7):
            b.box("timber", x - 0.2, x + 0.2, y - 0.2, y + 0.2, -0.8, bz0)
        b.box("timber", bx0 - 0.25, bx1 + 0.25, y - 0.22, y + 0.22, bz0 - 0.45, bz0)
        # a raking strut on the inner side only: the dock lead runs 4.5 m outside the 3 ft track
        P.strut(b, "timber", (NG - 2.7 - 1.4, y, -0.8), (NG - 2.7, y, bz0 - 1.4), 0.14)
    for x in (NG - 2.7, NG + 2.7):                         # longitudinal bracing along each row of posts, high
        for ya, yb in zip((by0, by0 + (by1 - by0) / 3, by0 + 2 * (by1 - by0) / 3), (by0 + (by1 - by0) / 3, by0 + 2 * (by1 - by0) / 3, by1)):
            P.strut(b, "timber", (x, ya, 2.4), (x, yb, bz0 - 0.5), 0.07)
            P.strut(b, "timber", (x, yb, 2.4), (x, ya, bz0 - 0.5), 0.07)
    EH.wall(b, "x", bx0, -1, by0, by1, bz0, bz1, [])
    EH.wall(b, "x", bx1, 1, by0, by1, bz0, bz1, [])
    for y, out in ((by0, -1), (by1, 1)):
        EH.wall(b, "y", y, out, bx0, bx1, bz0, bz1, [(NG - 0.6, NG + 0.6, bz0 + 2.0, bz0 + 3.2)])
    hw = (bx1 - bx0) / 2
    P.roof_gable(b, bx0, bx1, by0, by1, bz1, hw * 0.55, oh=0.5)
    for y in (by0, by1):
        b.prism("siding", [(-hw, 0.0), (hw, 0.0), (0.0, hw * 0.55)], (NG, y + (0.15 if y == by0 else -0.15), bz1), (NG, y, bz1))
    # apron chutes over the car, raised, with counterweights; a walkway with a railing along the bin's track side
    for y in (by0 + 2.2, by0 + 6.5, by0 + 10.8):
        b.prism("rust_iron", [(-0.5, 0.0), (0.5, 0.0), (0.5, 0.07), (-0.5, 0.07)], (NG, y, bz0 - 0.05), (NG - 1.4, y + 0.2, bz0 - 0.75))
        for d in (-0.55, 0.55):
            b.box("rust_iron", NG - 0.05 + 0.0, NG + 0.05, y + d - 0.04, y + d + 0.04, bz0 - 0.75, bz0)
        P.strut(b, "iron", (bx1 + 0.3, y, bz0 + 1.5), (NG - 1.3, y + 0.2, bz0 - 0.7), 0.012)
        b.box("iron", bx1 + 0.15, bx1 + 0.55, y - 0.2, y + 0.2, bz0 + 0.6, bz0 + 1.3)       # counterweight
    b.box("deck", bx0 - 1.2, bx0, by0, by1, bz0 - 0.1, bz0)
    for y in (by0 + 1.0, by1 - 1.0):
        P.strut(b, "timber", (bx0 - 1.1, y, bz0 - 0.1), (bx0 - 0.1, y, bz0 - 1.2), 0.06)
    railing(b, [(bx0 - 1.15, by0), (bx0 - 1.15, by1)], bz0, mat="timber")
    P.ladder(b, "timber", bx0 - 0.7, by1 + 0.4, -0.6, bz0 + 1.0, along="x")
    # the conveyor gallery from the hopper house up across to the bin's top, on braced trestle bents
    a = (x1 - 0.2, hy + 5.0, 4.6)                         # from inside the hopper house's 3 ft-side wall, clear of the cars
    c = (bx0 + 0.6, by0 + 6.5, bz1 + 0.3)
    A, C = mathutils.Vector(a), mathutils.Vector(c)
    d = C - A
    Lg = d.length
    dn = d.normalized()
    side = dn.cross(mathutils.Vector((0, 0, 1))).normalized()
    up = side.cross(dn).normalized()
    gw, gh = 1.25, 2.3
    b.prism("siding", [(-gw, 0.0), (gw, 0.0), (gw, gh), (-gw, gh)], a, c)
    b.prism("roof", [(-gw - 0.3, gh), (gw + 0.3, gh), (gw + 0.3, gh + 0.06), (0.0, gh + 0.6), (-gw - 0.3, gh + 0.06)], a, c)
    nwin = int(Lg // 3.0)
    for k in range(1, nwin):                                # a band of small windows along both sides
        p = A + dn * (Lg * k / nwin)
        for sgn in (-1, 1):
            q = p + side * sgn * (gw + 0.01) + up * 1.2
            b.prism("window_dark", [(-0.02, -0.35), (0.02, -0.35), (0.02, 0.35), (-0.02, 0.35)],
                    tuple(q - dn * 0.5), tuple(q + dn * 0.5))
            q2 = p + side * sgn * (gw + 0.04) + up * 0.8
            b.prism("sash", [(-0.02, -0.04), (0.02, -0.04), (0.02, 0.04), (-0.02, 0.04)], tuple(q2 - dn * 0.6), tuple(q2 + dn * 0.6))
    for sgn in (-1, 1):                                     # the gallery's chords
        for zz in (0.0, gh):
            p0 = A + side * sgn * (gw + 0.08) + up * zz
            p1 = C + side * sgn * (gw + 0.08) + up * zz
            b.prism("timber", [(-0.08, -0.08), (0.08, -0.08), (0.08, 0.08), (-0.08, 0.08)], tuple(p0), tuple(p1))
    n = int(Lg // 8)
    for k in range(1, n):                                   # trestle bents under the gallery, clear of both tracks
        p = A + dn * (Lg * k / n)
        if min(abs(p.x - NG), abs(p.x - SG)) < 2.7:
            continue
        top = p.z - 0.1
        xs = [p.x - 1.0, p.x + 1.0]
        braced_bent(b, xs, p.y, -0.8, top - 0.3, s=0.14)
    # coal: spilled along the standard gauge at the hopper, a stock pile beside the bin, dust under the chutes
    for _ in range(14):
        x = rng.uniform(SG - 2.4, SG + 2.4)
        if abs(x - SG) < 0.9:
            continue
        y = hy + rng.uniform(-hl - 2.5, hl + 2.5)
        r = rng.uniform(0.3, 0.8)
        P.cone(b, "coal", x, y, -0.05, rng.uniform(0.08, 0.3), r, seg=8)
    P.cone(b, "coal", NG - 6.6, by1 + 6.0, -0.1, 2.0, 3.2, seg=14)
    P.cone(b, "coal", NG - 5.6, by1 + 9.5, -0.1, 1.3, 2.2, seg=12)
    # (no dust sheet under the chutes: a 5 cm slab at rail head across the 3 ft track read as a black plate over the
    # rails in game, U&W punchlist 96, 2026-12-17; dust between the rails would lie below the tie tops, out of sight)
    P.lamp(b, x1 + 1.5, hy + hl + 1.5, 0.0, h=4.5, arm=0.6, toward=(-1, 0))
    P.lamp(b, bx0 - 2.0, by0 - 1.0, 0.0, h=4.5, arm=0.01)


# ---------------------------------------------------------------------------------------------------------- stock -----
def pen_fence(b, x0, y0, x1, y1, h=1.7, gate_at=None):
    """A plank stock fence: posts every 2.4 m, five boards. gate_at: a fraction along it for a swung-open gate."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(L // 2.4))
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    for k in range(n + 1):
        f = k / n
        x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        b.box("timber", x - 0.08, x + 0.08, y - 0.08, y + 0.08, -0.6, h + 0.1)
    gap = None
    if gate_at is not None:
        g0 = gate_at * L - 1.5
        gap = (g0, g0 + 3.0)
    for zz in (0.35, 0.7, 1.05, 1.4, h - 0.05):
        segs = [(0.0, L)] if gap is None else [(0.0, gap[0]), (gap[1], L)]
        for s0, s1 in segs:
            p0 = (x0 + ux * s0, y0 + uy * s0, zz)
            p1 = (x0 + ux * s1, y0 + uy * s1, zz)
            b.prism("siding", [(-0.02, -0.08), (0.02, -0.08), (0.02, 0.08), (-0.02, 0.08)], p0, p1)
    if gap is not None:                                      # the gate, swung open 90 deg
        hx, hy = x0 + ux * gap[0], y0 + uy * gap[0]
        gx, gy = -uy, ux
        for zz in (0.35, 0.75, 1.15, 1.5):
            P.strut(b, "siding", (hx, hy, zz), (hx + gx * 2.9, hy + gy * 2.9, zz), 0.03)
        P.strut(b, "siding", (hx, hy, 0.3), (hx + gx * 2.9, hy + gy * 2.9, 1.5), 0.03)


def chute(b, tx, s, y, floor):
    """A loading chute alongside track tx: a cleated, fenced ramp 6 m long rising along the track to the car door at
    y, floor height `floor`; its foot opens into the pens (s: the side toward the pens, -1 or +1 in x)."""
    w = 0.9
    xe = tx + s * (1.65 if abs(tx - NG) < 0.1 else 1.85)
    xc = xe + s * w
    ys, ye = y - 6.0, y
    b.prism("deck", [(-w, -0.1), (w, -0.1), (w, 0.0), (-w, 0.0)], (xc, ys, 0.05), (xc, ye, floor))
    for k in range(1, 12):                                   # cleats
        f = k / 12
        yy = ys + (ye - ys) * f
        zz = 0.05 + (floor - 0.05) * f
        b.box("timber", xc - w + 0.05, xc + w - 0.05, yy - 0.04, yy + 0.04, zz, zz + 0.05)
    b.box("deck", min(xe, xc + s * w), max(xe, xc + s * w), ye, ye + 1.6, floor - 0.1, floor)
    for xf in (xc - w, xc + w):
        for k in range(5):
            f = k / 4
            yy = ys + (ye + 1.5 - ys) * f
            z = 0.05 + (floor - 0.05) * min(1.0, (yy - ys) / 6.0)
            b.box("timber", xf - 0.08, xf + 0.08, yy - 0.08, yy + 0.08, -0.6, z + 1.7)
        for dz in (0.45, 0.9, 1.35, 1.7):
            b.prism("siding", [(-0.1, -0.02), (0.1, -0.02), (0.1, 0.02), (-0.1, 0.02)], (xf, ys, 0.05 + dz), (xf, ye, floor + dz))
            b.prism("siding", [(-0.1, -0.02), (0.1, -0.02), (0.1, 0.02), (-0.1, 0.02)], (xf, ye, floor + dz), (xf, ye + 1.5, floor + dz))
    for yy in (ye, ye + 1.5):
        for xf in (xc - w + 0.1, xc + w - 0.1):
            b.box("timber", xf - 0.08, xf + 0.08, yy - 0.08, yy + 0.08, -0.6, floor)


def windmill(b, x, y, z0, h=9.0):
    """A steel-towered windmill: four tapering legs with girts and braces, the wheel, the vane, a pump rod down."""
    top = z0 + h
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.strut(b, "iron", (x + sx * 1.3, y + sy * 1.3, z0 - 0.4), (x + sx * 0.3, y + sy * 0.3, top), 0.04)
    for k in range(1, 5):
        f = k / 5
        zz = z0 + h * f
        r = 1.3 - 1.0 * f
        for s in (-1, 1):
            P.strut(b, "iron", (x - r, y + s * r, zz), (x + r, y + s * r, zz), 0.025)
            P.strut(b, "iron", (x + s * r, y - r, zz), (x + s * r, y + r, zz), 0.025)
    b.box("iron", x - 0.35, x + 0.35, y - 0.35, y + 0.35, top, top + 0.35)
    hub = (x, y - 0.6, top + 0.6)
    for i in range(16):                                      # the wheel's blades
        t = 2 * math.pi * i / 16
        p0 = (hub[0] + 0.5 * math.cos(t), hub[1], hub[2] + 0.5 * math.sin(t))
        p1 = (hub[0] + 1.6 * math.cos(t), hub[1] - 0.05, hub[2] + 1.6 * math.sin(t))
        b.prism("tank", [(-0.12, -0.01), (0.12, -0.01), (0.12, 0.01), (-0.12, 0.01)], p0, p1)
    P.strut(b, "iron", (x, y, top + 0.6), (x, y + 2.4, top + 0.6), 0.03)
    b.prism("tank", [(-0.01, -0.5), (0.01, -0.5), (0.01, 0.5), (-0.01, 0.5)], (x, y + 2.0, top + 0.6), (x, y + 2.9, top + 0.6))
    b.cylinder("iron", x, y, z0, top, 0.03, seg=6)


def mound(b, mat, x0, x1, y0, y1, z, foot, run_x, run_y):
    """A flat-topped earth pad: top x0..x1, y0..y1 at z, sloping out run_x / run_y metres to its foot."""
    from mathutils import Vector
    bm = b.bm(mat)
    top = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    bot = [(x0 - run_x, y0 - run_y, foot), (x1 + run_x, y0 - run_y, foot), (x1 + run_x, y1 + run_y, foot), (x0 - run_x, y1 + run_y, foot)]
    vt = [bm.verts.new(Vector(p)) for p in top]; vb = [bm.verts.new(Vector(p)) for p in bot]
    bm.faces.new(vt); bm.faces.new(list(reversed(vb)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([vb[i], vb[j], vt[j], vt[i]])


def stock(b, L, rng):
    xa, xb = -3.2, 3.2
    Lp = L - 12
    y0, y1 = -Lp / 2, Lp / 2
    pen_fence(b, xa, y0, xa, y1)
    pen_fence(b, xb, y0, xb, y1)
    pen_fence(b, xa, y0, xb, y0, gate_at=0.5)
    pen_fence(b, xa, y1, xb, y1, gate_at=0.5)
    n = int(Lp // 12)
    for k in range(1, n):
        y = y0 + k * Lp / n
        pen_fence(b, xa, y, xb, y, gate_at=0.35 if k % 2 else 0.65)
    # water troughs and feed racks in the pens
    for k in range(n):
        y = y0 + (k + 0.5) * Lp / n
        if k % 2 == 0:
            b.box("timber", xa + 0.3, xa + 1.0, y - 1.8, y + 1.8, -0.2, 0.55)
            b.box("glass", xa + 0.38, xa + 0.92, y - 1.72, y + 1.72, 0.4, 0.5)
        else:
            for yy in (y - 1.6, y + 1.6):
                b.box("timber", xb - 1.3, xb - 1.18, yy - 0.06, yy + 0.06, -0.3, 1.3)
                b.box("timber", xb - 0.42, xb - 0.3, yy - 0.06, yy + 0.06, -0.3, 1.3)
            b.prism("hay", [(-0.45, 0.0), (0.45, 0.0), (0.25, 0.6), (-0.25, 0.6)], (xb - 0.74, y - 1.6, 0.6), (xb - 0.74, y + 1.6, 0.6))
            for yy in (y - 1.5, y - 0.5, y + 0.5, y + 1.5):
                P.strut(b, "timber", (xb - 1.2, yy, 0.6), (xb - 0.75, yy, 1.3), 0.025)
                P.strut(b, "timber", (xb - 0.3, yy, 0.6), (xb - 0.75, yy, 1.3), 0.025)
    # an open feed shed over the middle pens: posts, a shed roof
    sy0, sy1 = -12.0, 12.0
    for y in (sy0, 0.0, sy1):
        for x in (xa + 0.2, xb - 0.2):
            b.box("timber", x - 0.12, x + 0.12, y - 0.12, y + 0.12, -0.6, 3.6 if x < 0 else 3.0)
    b.box("timber", xa + 0.05, xa + 0.35, sy0, sy1, 3.4, 3.65)
    b.box("timber", xb - 0.35, xb - 0.05, sy0, sy1, 2.8, 3.05)
    P.roof_shed(b, xa - 0.1, xb + 0.1, sy0, sy1, 3.7, 3.1, oh=0.4)
    # chutes: two to each track, from the pens' sides
    for y in (-Lp / 4 - 6.0, Lp / 4 + 6.0):
        chute(b, NG, -1, y, NG_FLOOR)
        chute(b, SG, 1, y, SG_FLOOR)
    # trampled bedding on an earth pad (U&W punchlist 97, author 2026-12-17: the pens floated; at Wellington the ground
    # between the dock's tracks is a ditch 1-2.3 m below rail head): flat under the pens and the windmill, sloping
    # to its foot clear of both tracks' cars. The haystack at the west end went (it read as a beige lump).
    mound(b, "gravel", xa - 0.3, xb + 0.3, y0 - 1.0, y1 + 6.0, -0.5, -3.0, 1.5, 2.5)
    b.box("straw", xa, xb, y0, y1, -0.55, 0.02)
    windmill(b, 0.0, y1 + 3.6, -0.5, h=9.5)
    P.frustum(b, "siding", -1.4, y1 + 3.6, -0.5, 1.4, 1.5, 1.5, seg=18)
    for zz in (0.3, 0.9):
        P.frustum(b, "iron", -1.4, y1 + 3.6, zz, zz + 0.05, 1.53, 1.53, seg=18, cap=False)
    b.box("timber", -0.6, 0.6, y1 + 0.2, y1 + 2.0, -0.2, 0.55)                # trough fed from the tank
    # (no "STOCK YARDS" sign: author 2026-12-17, "they don't need to announce themselves")
    P.lamp(b, xa - 0.4, 0.0, 0.0, h=4.2, arm=0.01)


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    {"dock": dock, "liquid": liquid, "coal": coal, "stock": stock}[o.kind](b, o.length, rng)
    # the dock tracks' grade: rise o.grade per metre toward Unity +Z, i.e. Blender -Y
    if o.grade:
        for bm in b.parts.values():
            for v in bm.verts:
                v.co.z += -o.grade * v.co.y
    # clearance check: geometry inside either track's car envelope (half-width, height over rail), chutes and spouts
    # over the cars excepted by height. Faces count, not just vertices: a long board can span an envelope.
    bad = {}
    for mat, bm in b.parts.items():
        for f in bm.faces:
            xs = [v.co.x for v in f.verts]; zs = [v.co.z + o.grade * v.co.y for v in f.verts]
            for tx, hw, top in ((NG, 1.45, 3.9), (SG, 1.65, 4.7)):
                if min(xs) < tx + hw and max(xs) > tx - hw and min(zs) < top and max(zs) > (0.35 if mat in ("coal", "oil_stain") else 0.02):
                    bad.setdefault(mat, []).append((round(sum(xs) / len(xs), 2), round(sum(v.co.y for v in f.verts) / len(xs), 1), round(min(zs), 2)))
    for mat, l in bad.items():
        print(f"CLEARANCE {o.kind} {mat}: {len(l)} faces, e.g. {l[:4]}")
    objs = b.finish(f"transload-{o.kind}")
    print(f"TRANSLOAD kind={o.kind} length={o.length}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        # preview only (not exported): rails and car-sized blocks on both tracks, to judge the clearances
        pv = kit.Builder()
        for tx, g, hw, top in ((NG, 0.914, 1.3, 3.5), (SG, 1.435, 1.55, 4.3)):
            for s_ in (-1, 1):
                pv.box("iron", tx + s_ * g / 2 - 0.04, tx + s_ * g / 2 + 0.04, -o.length / 2 - 15, o.length / 2 + 15, -0.15, 0.0)
            for yc in ((-o.length / 4, o.length / 4) if o.cars else ()):
                pv.box("door", tx - hw, tx + hw, yc - 5.5, yc + 5.5, 0.9, top)
            if o.grade:
                for bm in pv.parts.values():
                    for v in bm.verts:
                        v.co.z += -o.grade * v.co.y
        pv.finish("preview-cars")
        d = max(30, o.length * 0.55)
        views = {"a": dict(target=(0, 0, 2.5), dist=d, azimuth=-50, elevation=24),
                 "b": dict(target=(0, 0, 2.5), dist=d, azimuth=130, elevation=20),
                 "top": dict(target=(0, 0, 0), dist=o.length * 0.9, azimuth=-90, elevation=80),
                 "low": dict(target=(0, o.length * 0.2, 2.5), dist=d * 0.5, azimuth=-110, elevation=8),
                 "c": dict(target=(0, o.length * 0.1, 2.5), dist=max(26, o.length * 0.42), azimuth=-55, elevation=20),
                 "d": dict(target=(0, -o.length * 0.1, 2.5), dist=max(26, o.length * 0.42), azimuth=125, elevation=20)}
        kit.preview(o.render, **views[o.view])


if __name__ == "__main__":
    main()
