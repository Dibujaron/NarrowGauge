"""Period road vehicles for the U&W's towns and roads, parked (punchlist 56, author 2026-12-16: "civic signs of life";
parked wagons, unhitched, no people or animals). The map runs to the late 1920s, so wagons and Fords side by side.

Run: blender -b --factory-startup --python vehicles.py -- --kind <kind> [--seed 1] [--render out.png] [--fbx out.fbx]

All face +X (the front), origin on the ground under the middle of the wheelbase. Unhitched wagons and the buggy have
their tongue or shafts down on the ground ahead.
- farmwagon:    a farm wagon: green box with a top box, red running gear, spring seat, tongue down. ~6 m with tongue.
- haywagon:     the same running gear with a hay rack, half loaded.
- freightwagon: a freighter's wagon, high-sided, wide tyres, bows and a canvas sheet; tongue down.
- buggy:        a top buggy, black, folding top up, shafts down.
- modelt:       a Ford Model T touring car, top up.
- modeltt:      a Ford Model TT one-ton truck with an open cab and a stake bed.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402

KINDS = ["farmwagon", "haywagon", "freightwagon", "buggy", "modelt", "modeltt"]


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=KINDS, required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def ring(r, seg):
    return [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]


def rod(b, mat, a, c, s=0.03):
    b.prism(mat, [(-s, -s), (s, -s), (s, s), (-s, s)], a, c)


def wheel(b, x, y, r, spokes=12, rim="wagon_gear", tyre="iron", tw=0.05, tt=0.025, hub=0.09, felloe=0.05):
    """A spoked wheel in the XZ plane at (x, y), resting on the ground (centre at z = r). tyre 'tyre' = rubber."""
    zc = r
    seg = 20
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        rr = r - tt - felloe / 2
        b.prism(rim, [(-tw * 0.8, -felloe / 2), (tw * 0.8, -felloe / 2), (tw * 0.8, felloe / 2), (-tw * 0.8, felloe / 2)],
                (x + rr * math.cos(a0), y, zc + rr * math.sin(a0)), (x + rr * math.cos(a1), y, zc + rr * math.sin(a1)))
    # the tyre: a ring of quads round the felloe (iron band, or a rounder rubber tyre)
    th = tt if tyre == "iron" else tt * 1.0
    bm = b.bm(tyre)
    prof = [(-tw, r - th), (tw, r - th), (tw, r), (-tw, r)] if tyre == "iron" else \
        [(-tw, r - th), (tw * 0.8, r - th), (tw, r - th * 0.4), (tw * 0.6, r), (-tw * 0.6, r), (-tw, r - th * 0.4)]
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        rows.append([bm.verts.new((x + rad * math.cos(a), y + dy, zc + rad * math.sin(a))) for dy, rad in prof])
    n = len(prof)
    for i in range(seg):
        A, B = rows[i], rows[(i + 1) % seg]
        for k in range(n):
            bm.faces.new([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]])
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.5) / spokes
        rod(b, rim, (x, y, zc), (x + (r - tt - felloe) * math.cos(a), y, zc + (r - tt - felloe) * math.sin(a)), 0.018 + r * 0.012)
    b.prism(rim, ring(hub, 10), (x, y - 0.09, zc), (x, y + 0.09, zc))
    b.prism("iron", ring(hub * 0.7, 10), (x, y - 0.12, zc), (x, y - 0.09, zc))


def axle(b, x, r, track, mat="wagon_gear"):
    b.box(mat, x - 0.06, x + 0.06, -track / 2, track / 2, r - 0.06, r + 0.06)
    for s in (-1, 1):
        wheel(b, x, s * track / 2, r)


def running_gear(b, xf, xr, rf, rr, track, zb, tongue=True):
    """Wagon running gear: axles with bolsters up to the box floor zb, the reach pole, a tongue down on the ground."""
    axle(b, xf, rf, track)
    axle(b, xr, rr, track)
    for x, r in ((xf, rf), (xr, rr)):
        b.box("wagon_gear", x - 0.07, x + 0.07, -0.55, 0.55, r + 0.06, zb)              # bolster and sandboard
    b.box("wagon_gear", xr - 0.3, xf + 0.15, -0.04, 0.04, rr - 0.02, rr + 0.06)        # reach
    if tongue:
        for s in (-1, 1):                                                               # hounds to the tongue
            rod(b, "wagon_gear", (xf - 0.4, s * 0.35, rf + 0.02), (xf + 0.45, s * 0.06, rf - 0.05), 0.03)
        rod(b, "wagon_gear", (xf + 0.4, 0.0, rf - 0.04), (xf + 3.4, 0.25, 0.06), 0.045)
        rod(b, "wagon_gear", (xf + 3.0, -0.25, 0.1), (xf + 3.1, 0.7, 0.07), 0.03)        # neck yoke, dropped across it
        rod(b, "wagon_gear", (xf + 0.9, -0.45, rf * 0.6), (xf + 0.9, 0.45, rf * 0.6), 0.03)  # doubletree


def box_bed(b, x0, x1, w, z0, h, mat="wagon_box", top=0.0):
    b.box(mat, x0, x1, -w / 2, w / 2, z0, z0 + 0.05)
    for s in (-1, 1):
        b.box(mat, x0, x1, s * w / 2 - 0.025, s * w / 2 + 0.025, z0, z0 + h + top)
        for xx in [x0 + (x1 - x0) * k / 5 for k in range(6)]:                           # side cleats and irons
            b.box("iron", xx - 0.025, xx + 0.025, s * (w / 2 + 0.025), s * (w / 2 + 0.04), z0, z0 + h + top)
    for x in (x0, x1):
        b.box(mat, x - 0.025, x + 0.025, -w / 2, w / 2, z0, z0 + h + top)
    if top:
        b.box("wagon_gear", x0, x1, -w / 2 - 0.03, w / 2 + 0.03, z0 + h - 0.02, z0 + h + 0.02)  # top-box seam stripe


def spring_seat(b, x, z, w=0.95):
    for s in (-1, 1):
        rod(b, "iron", (x - 0.15, s * (w / 2 - 0.08), z), (x - 0.05, s * (w / 2 - 0.08), z + 0.28), 0.02)
        rod(b, "iron", (x + 0.15, s * (w / 2 - 0.08), z), (x + 0.05, s * (w / 2 - 0.08), z + 0.28), 0.02)
    b.box("wagon_box", x - 0.22, x + 0.22, -w / 2, w / 2, z + 0.28, z + 0.34)
    b.box("wagon_box", x - 0.24, x - 0.2, -w / 2, w / 2, z + 0.34, z + 0.62)


def farmwagon(b, rng, hay=False):
    xf, xr, rf, rr, track = 1.05, -1.05, 0.46, 0.58, 1.42
    zb = 0.98
    running_gear(b, xf, xr, rf, rr, track, zb)
    if not hay:
        box_bed(b, -1.75, 1.6, 0.98, zb, 0.36, top=0.3)
        spring_seat(b, 1.15, zb + 0.66)
        for i in range(rng.randint(0, 4)):                                             # a few sacks in the bottom
            x = rng.uniform(-1.4, 0.4); y = rng.uniform(-0.25, 0.25)
            b.prism("burlap", [(-0.22, 0.0), (0.22, 0.0), (0.24, 0.1), (0.2, 0.22), (-0.2, 0.22), (-0.24, 0.1)],
                    (x - 0.3, y, zb + 0.05), (x + 0.3, y, zb + 0.05))
        return
    # hay rack: a wide plank floor on the bolsters, ladders at the ends, half loaded
    W, x0, x1 = 2.2, -2.3, 2.0
    b.box("wagon_box", x0, x1, -W / 2, W / 2, zb, zb + 0.06)
    for s in (-1, 1):
        b.box("wagon_gear", x0, x1, s * W / 2 - 0.05, s * W / 2 + 0.05, zb - 0.12, zb)
    for x in (x0 + 0.03, x1 - 0.03):
        for y in (-0.75, -0.25, 0.25, 0.75):
            b.box("wagon_box", x - 0.03, x + 0.03, y - 0.04, y + 0.04, zb, zb + 1.5)
        for z in (zb + 0.5, zb + 1.0, zb + 1.5):
            b.box("wagon_box", x - 0.03, x + 0.03, -0.85, 0.85, z - 0.04, z + 0.04)
    b.prism("hay_load", [(-1.15, 0.0), (1.15, 0.0), (1.05, 0.55), (0.6, 0.85), (-0.6, 0.85), (-1.05, 0.55)],
            (x0 + 0.1, 0.0, zb + 0.06), (x1 - 0.6, 0.0, zb + 0.06))
    for k in range(6):
        x = rng.uniform(x0 + 0.4, x1 - 1.0)
        b.prism("hay_load", [(-0.5, 0.0), (0.5, 0.0), (0.3, 0.25), (-0.3, 0.25)], (x - 0.3, rng.uniform(-0.4, 0.4), zb + 0.8), (x + 0.3, rng.uniform(-0.4, 0.4), zb + 0.8))


def freightwagon(b, rng):
    xf, xr, rf, rr, track = 1.35, -1.45, 0.55, 0.72, 1.6
    zb = 1.2
    running_gear(b, xf, xr, rf, rr, track, zb)
    box_bed(b, -2.3, 2.0, 1.15, zb, 0.95, mat="wagon_box")
    b.box("wagon_gear", -2.3, 2.0, -0.6, 0.6, zb - 0.12, zb)
    spring_seat(b, 1.75, zb + 0.95, w=1.1)
    # brake: a beam ahead of the rear wheels, lever up the side
    b.box("timber", xr + rr + 0.06, xr + rr + 0.16, -track / 2 - 0.05, track / 2 + 0.05, rr - 0.05, rr + 0.12)
    rod(b, "iron", (xr + rr + 0.1, track / 2 + 0.05, rr), (xr + rr + 0.6, 0.72, zb + 1.3), 0.02)
    # bows and the sheet: five hoops, canvas over them, tied down the sides
    X0, X1, H = -2.25, 1.6, 1.35
    hw = 0.6
    for k in range(5):
        x = X0 + (X1 - X0) * k / 4
        pts = [(x, hw * math.cos(math.pi * t / 8), zb + 0.95 + H * 0.55 + H * 0.45 * math.sin(math.pi * t / 8)) for t in range(9)]
        for a, c in zip(pts, pts[1:]):
            rod(b, "timber", a, c, 0.02)
    bm = b.bm("canvas")
    cols = []
    for k in range(9):
        x = X0 - 0.12 + (X1 - X0 + 0.24) * k / 8
        sag = 0.0 if k % 2 == 0 else -0.04
        cols.append([bm.verts.new((x, (hw + 0.04) * math.cos(math.pi * t / 10),
                                   (zb + 0.95 + H * 0.55 + H * 0.45 * math.sin(math.pi * t / 10) + 0.03 + sag) if 0 < t < 10 else zb + 0.8))
                     for t in range(11)])
    inner = [[bm.verts.new((v.co.x, v.co.y * 0.98, v.co.z - 0.015)) for v in col] for col in cols]   # the sheet's inside
    for k in range(8):
        for t in range(10):
            A, B = cols[k], cols[k + 1]
            bm.faces.new([A[t], B[t], B[t + 1], A[t + 1]])
            A, B = inner[k], inner[k + 1]
            bm.faces.new([A[t + 1], B[t + 1], B[t], A[t]])


def buggy(b, rng):
    r, track = 0.6, 1.4
    zb = 0.85
    for x in (0.75, -0.75):
        b.box("enamel", x - 0.04, x + 0.04, -track / 2, track / 2, r - 0.04, r + 0.04)
        for s in (-1, 1):
            wheel(b, x, s * track / 2, r, spokes=14, rim="enamel", tyre="tyre", tw=0.03, tt=0.03, hub=0.06, felloe=0.035)
    for x in (0.75, -0.75):                                                            # elliptic springs
        b.prism("iron", [(-0.35, -0.02), (0.35, -0.02), (0.3, 0.1), (-0.3, 0.1)], (x, -0.5, r + 0.05), (x, 0.5, r + 0.05))
    # the body: a shallow box, the seat on it, dash at the front
    b.box("enamel", -0.85, 0.75, -0.42, 0.42, zb, zb + 0.28)
    b.box("enamel", 0.7, 0.75, -0.42, 0.42, zb + 0.28, zb + 0.7)
    b.box("leather", -0.75, -0.15, -0.44, 0.44, zb + 0.28, zb + 0.42)
    b.box("leather", -0.8, -0.7, -0.44, 0.44, zb + 0.42, zb + 0.8)
    for s in (-1, 1):
        b.box("enamel", -0.8, -0.15, s * 0.44 - 0.02, s * 0.44 + 0.02, zb + 0.42, zb + 0.6)
    # the folding top, up: bows on the seat's back corners, the leather hood over them
    for k, x in enumerate((-0.85, -0.55, -0.2, 0.1)):
        for s in (-1, 1):
            rod(b, "iron", (-0.75, s * 0.45, zb + 0.55), (x, s * 0.46, zb + 1.55), 0.012)
    b.box("leather", -0.9, 0.15, -0.5, 0.5, zb + 1.55, zb + 1.6)
    b.box("leather", -0.92, -0.87, -0.5, 0.5, zb + 0.6, zb + 1.6)
    for s in (-1, 1):
        b.prism("leather", [(0.0, 0.0), (0.25, 0.0), (0.0, 0.9)], (-0.9, s * 0.5, zb + 0.65), (-0.9, s * 0.48, zb + 0.65))
    # shafts, down on the ground ahead
    for s in (-1, 1):
        rod(b, "wagon_gear", (0.8, s * 0.38, r + 0.05), (3.3, s * 0.42, 0.06), 0.025)
    rod(b, "wagon_gear", (1.0, -0.4, r - 0.05), (1.0, 0.4, r - 0.05), 0.025)


def fender(b, x0, x1, y0, y1, zc, r):
    """A wheel fender: a curved strip over the wheel, flattening toward the running board."""
    pts = []
    for i in range(9):
        a = math.pi * (0.1 + 0.8 * i / 8)
        pts.append(((x0 + x1) / 2 + (r + 0.06) * math.cos(a), zc + (r + 0.06) * math.sin(a)))
    for (xa, za), (xc, zc2) in zip(pts, pts[1:]):
        bm = b.bm("enamel")
        q = ((xa, y0, za), (xc, y0, zc2), (xc, y1, zc2), (xa, y1, za))
        bm.faces.new([bm.verts.new(p) for p in q])                                     # both faces, separate verts
        bm.faces.new([bm.verts.new((p[0], p[1], p[2] - 0.012)) for p in reversed(q)])


def ford_chassis(b, wb, r_f, r_r, track=1.42, tyre_w=0.05):
    xf, xr = wb / 2, -wb / 2
    for x, r in ((xf, r_f), (xr, r_r)):
        b.box("enamel", x - 0.04, x + 0.04, -track / 2, track / 2, r - 0.04, r + 0.04)
        for s in (-1, 1):
            wheel(b, x, s * track / 2, r, spokes=12, rim="timber", tyre="tyre", tw=tyre_w, tt=0.07, hub=0.08, felloe=0.04)
    b.box("enamel", xr - 0.4, xf + 0.3, -0.33, 0.33, r_f + 0.0, r_f + 0.12)               # frame
    return xf, xr


def modelt(b, rng):
    wb, r = 2.54, 0.38
    xf, xr = ford_chassis(b, wb, r, r)
    zf = r + 0.12                                                                      # floor
    # radiator, hood, cowl and windshield
    b.box("enamel", xf + 0.05, xf + 0.15, -0.32, 0.32, zf, zf + 0.62)
    b.box("iron", xf + 0.14, xf + 0.16, -0.26, 0.26, zf + 0.05, zf + 0.56)
    b.prism("enamel", [(-0.3, 0.0), (0.3, 0.0), (0.3, 0.5), (0.22, 0.58), (-0.22, 0.58), (-0.3, 0.5)], (xf + 0.05, 0, zf), (xf - 0.75, 0, zf))
    b.box("enamel", xf - 1.0, xf - 0.75, -0.48, 0.48, zf, zf + 0.62)
    for s in (-1, 1):
        b.box("iron", xf - 0.92, xf - 0.89, s * 0.45 - 0.02, s * 0.45 + 0.02, zf + 0.62, zf + 1.12)
    b.box("iron", xf - 0.92, xf - 0.89, -0.47, 0.47, zf + 1.1, zf + 1.13)
    b.box("glass", xf - 0.915, xf - 0.895, -0.43, 0.43, zf + 0.66, zf + 1.08)
    for s in (-1, 1):
        b.prism("brass", ring(0.09, 10), (xf + 0.12, s * 0.42, zf + 0.42), (xf + 0.27, s * 0.42, zf + 0.42))   # lamps
    # the tub: sides, doors' lines, two seats
    X0, X1 = xr - 0.55, xf - 1.0
    b.box("enamel", X0, X1, -0.55, 0.55, zf, zf + 0.06)
    for s in (-1, 1):
        b.box("enamel", X0, X1, s * 0.55 - 0.03, s * 0.55 + 0.03, zf, zf + 0.62)
    b.box("enamel", X0 - 0.03, X0 + 0.03, -0.55, 0.55, zf, zf + 0.75)
    for xs in (xf - 1.55, xr - 0.15):
        b.box("leather", xs - 0.25, xs + 0.25, -0.5, 0.5, zf + 0.06, zf + 0.42)
        b.box("leather", xs - 0.3, xs - 0.2, -0.5, 0.5, zf + 0.42, zf + 0.85)
    b.box("iron", xf - 1.15, xf - 1.1, -0.2, -0.16, zf + 0.3, zf + 0.75)               # steering column
    b.prism("iron", ring(0.19, 14), (xf - 1.2, -0.18, zf + 0.78), (xf - 1.17, -0.18, zf + 0.8))
    # running boards, fenders
    for s in (-1, 1):
        b.box("enamel", xr + 0.35, xf - 0.35, s * 0.62, s * 0.86, zf - 0.05, zf - 0.02)
        y0, y1 = sorted((s * 0.58, s * 0.86))
        fender(b, xf - 0.3, xf + 0.3, y0, y1, r, r)
        fender(b, xr - 0.3, xr + 0.3, y0, y1, r, r)
    # the top, up: four bows to a flat fabric roof, the back curtain
    for x in (X0 + 0.05, xf - 0.9):
        for s in (-1, 1):
            rod(b, "iron", (x, s * 0.55, zf + 0.6), (x, s * 0.55, zf + 1.45), 0.015)
    b.box("fabric", X0 - 0.05, xf - 0.88, -0.58, 0.58, zf + 1.45, zf + 1.5)
    b.box("fabric", X0 - 0.06, X0 - 0.02, -0.58, 0.58, zf + 0.75, zf + 1.47)
    b.box("tyre", X0 - 0.3, X0 - 0.05, -0.2, 0.2, zf + 0.1, zf + 0.6)                  # spare on the back


def modeltt(b, rng):
    wb, rf, rr = 3.15, 0.38, 0.42
    xf, xr = ford_chassis(b, wb, rf, rr, tyre_w=0.06)
    zf = rf + 0.12
    b.box("enamel", xr - 0.9, xf + 0.3, -0.33, 0.33, zf - 0.12, zf)                   # long frame
    b.box("enamel", xf + 0.05, xf + 0.15, -0.32, 0.32, zf, zf + 0.62)
    b.box("iron", xf + 0.14, xf + 0.16, -0.26, 0.26, zf + 0.05, zf + 0.56)
    b.prism("enamel", [(-0.3, 0.0), (0.3, 0.0), (0.3, 0.5), (0.22, 0.58), (-0.22, 0.58), (-0.3, 0.5)], (xf + 0.05, 0, zf), (xf - 0.75, 0, zf))
    for s in (-1, 1):
        b.prism("brass", ring(0.09, 10), (xf + 0.12, s * 0.42, zf + 0.42), (xf + 0.27, s * 0.42, zf + 0.42))
        b.box("enamel", xf - 1.4, xf - 0.35, s * 0.62, s * 0.84, zf - 0.05, zf - 0.02)
        y0, y1 = sorted((s * 0.58, s * 0.84))
        fender(b, xf - 0.3, xf + 0.3, y0, y1, rf, rf)
    # open cab: cowl, seat box, a roof on four posts, the windshield
    b.box("enamel", xf - 1.0, xf - 0.75, -0.5, 0.5, zf, zf + 0.62)
    b.box("iron", xf - 0.92, xf - 0.89, -0.47, 0.47, zf + 1.1, zf + 1.13)
    b.box("glass", xf - 0.915, xf - 0.895, -0.43, 0.43, zf + 0.66, zf + 1.08)
    xc = xf - 1.75
    b.box("enamel", xc - 0.05, xc + 0.6, -0.55, 0.55, zf, zf + 0.4)
    b.box("leather", xc + 0.05, xc + 0.55, -0.5, 0.5, zf + 0.4, zf + 0.5)
    b.box("wagon_box", xc - 0.1, xc, -0.6, 0.6, zf, zf + 1.45)
    for x in (xc - 0.05, xf - 0.9):
        for s in (-1, 1):
            b.box("timber", x - 0.03, x + 0.03, s * 0.57 - 0.03, s * 0.57 + 0.03, zf + 0.4, zf + 1.5)
    b.box("wagon_box", xc - 0.15, xf - 0.8, -0.65, 0.65, zf + 1.5, zf + 1.56)
    b.box("iron", xf - 1.15, xf - 1.1, -0.2, -0.16, zf + 0.3, zf + 0.75)
    b.prism("iron", ring(0.19, 14), (xf - 1.2, -0.18, zf + 0.78), (xf - 1.17, -0.18, zf + 0.8))
    # stake bed
    X0, X1, W = xr - 1.25, xc - 0.15, 1.7
    zb = rr + 0.3
    b.box("timber", X0, X1, -W / 2, W / 2, zb, zb + 0.06)
    for x in (X0 + 0.05 + k * (X1 - X0 - 0.1) / 5 for k in range(6)):
        for s in (-1, 1):
            b.box("wagon_gear", x - 0.04, x + 0.04, s * W / 2 - 0.04, s * W / 2 + 0.04, zb - 0.1, zb + 0.75)
    for z in (zb + 0.3, zb + 0.7):
        for s in (-1, 1):
            b.box("timber", X0, X1, s * W / 2 - 0.02, s * W / 2 + 0.02, z - 0.06, z + 0.06)
        b.box("timber", X0 - 0.02, X0 + 0.02, -W / 2, W / 2, z - 0.06, z + 0.06)
    for s in (-1, 1):                                                                  # rear fenders over the bed's sides
        y0, y1 = sorted((s * 0.6, s * 0.84))
        b.box("enamel", xr - 0.45, xr + 0.45, y0, y1, zb - 0.06, zb - 0.02)
    for i in range(rng.randint(0, 3)):                                                 # a couple of barrels
        x = rng.uniform(X0 + 0.4, X1 - 0.4); y = rng.uniform(-0.4, 0.4)
        b.cylinder("barrel", x, y, zb + 0.06, zb + 0.9, 0.28, seg=10)


def main():
    o = args()
    kit.reset_scene()
    rng = random.Random(o.seed)
    b = kit.Builder()
    if o.kind == "haywagon":
        farmwagon(b, rng, hay=True)
    else:
        globals()[o.kind](b, rng)
    objs = b.finish(f"vehicle-{o.kind}")
    print(f"VEHICLE kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0.3, 0, 0.9), dist=9, azimuth=-35, elevation=16)


if __name__ == "__main__":
    main()
