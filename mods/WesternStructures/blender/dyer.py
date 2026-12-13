"""Mount Royal Copper at Dyer: the concentrator, the supply house and the mine portal (U&W punchlist item 11).

Run: blender -b --factory-startup --python dyer.py -- --kind mill|supply|portal [--render out.png] [--fbx out.fbx]

All three stand on the Uinta front's ~30% side hill above the Dyer terminal (U&W lore/dyer). Their walls and footings
run well below their floors (--sink), so the slope buries them instead of the ground being levelled: no terrain edits.

mill:   a gravity concentrator stepping down the hill, the classic western mill. From the top: the crusher head house,
        four shed-roofed tiers (rolls and jigs, tables, vanners) each a few metres below the last, and at the bottom the
        timber loading bins over the ore track, chutes reaching out over the cars. Origin at the ore track's rail head on
        its centreline, mid-length; the track runs along Y (Unity -Z); the mill climbs toward Blender +X (Unity -X: to
        the left of a prop placed with yaw = the track's bearing). Tier floors (--floors, metres above the rail) were
        fitted to the ground at Dyer (2026-12-13: the cut's toe at x 2-3 m, 1:1 to x 10, then ~28%).
supply: the mine's supply house, two storeys against the cut: a dock at car-floor height on the track side (Blender -X)
        and the upper floor's door on the hill side. Origin at rail head on the supplies track's centreline, mid-length;
        the house on +X.
portal: the mine adit's timbered portal in a stone collar, with a short mine-car track out to an ore house on a
        trestle. Origin at the portal floor on its centreline; the adit runs into the hill toward -Y (Unity +Z: a prop
        placed with yaw = the uphill bearing), the ore house stands out on +Y.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", default="mill", choices=["mill", "supply", "portal"])
    p.add_argument("--length", type=float, default=30.0, help="mill: along the track (m)")
    p.add_argument("--floors", default="7.6,10.3,13.0,15.8", help="mill: tier floors above the rail, downhill to uphill")
    p.add_argument("--tier", type=float, default=10.0, help="mill: depth of each tier up the hill (m)")
    p.add_argument("--sink", type=float, default=7.0)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def strut(b, mat, a, c, s=0.12):
    b.prism(mat, [(-s, -s), (s, -s), (s, s), (-s, s)], a, c)


def shed_roof(b, mat, x0, x1, z0, z1, y0, y1, oh=0.4, t=0.1):
    """A shed roof from (x0, z0) up to (x1, z1), along Y from y0 to y1, overhanging oh all round."""
    tan = (z1 - z0) / (x1 - x0)
    xa, xb = x0 - oh, x1 + 0.05
    za, zb = z0 - oh * tan, z1 + 0.05 * tan
    b.prism(mat, [(xa, za), (xb, zb), (xb, zb + t), (xa, za + t)], (0, y0 - oh, 0), (0, y1 + oh, 0))


def gable_roof(b, mat, cx, hx, E, pitch, y0, y1, oh=0.45, t=0.1):
    tan = math.tan(math.radians(pitch))
    ridge = E + hx * tan
    for s in (-1, 1):
        xe = cx + s * (hx + oh)
        prof = [(xe, E - oh * tan), (cx, ridge + 0.02), (cx, ridge + 0.02 + t), (xe, E - oh * tan + t)]
        if s > 0:
            prof = prof[::-1]
        b.prism(mat, prof, (0, y0 - oh, 0), (0, y1 + oh, 0))
    return ridge


def windows_x(b, x, y0, y1, z0, z1, every=3.2, w=1.0, face=1):
    """Small-pane windows (dark panels with trim heads and sills) in a wall at x facing +X (face 1) or -X (-1)."""
    n = max(1, int((y1 - y0) / every))
    for i in range(n):
        y = y0 + (i + 0.5) * (y1 - y0) / n
        xa, xb = sorted((x, x + face * 0.04))
        b.box("window_dark", xa, xb, y - w / 2, y + w / 2, z0, z1)
        xa, xb = sorted((x, x + face * 0.07))
        b.box("trim", xa, xb, y - w / 2 - 0.1, y + w / 2 + 0.1, z1, z1 + 0.12)
        b.box("trim", xa, xb, y - w / 2 - 0.1, y + w / 2 + 0.1, z0 - 0.1, z0)


def windows_y(b, y, x0, x1, z0, z1, every=3.2, w=1.0, face=1):
    n = max(1, int((x1 - x0) / every))
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        ya, yb = sorted((y, y + face * 0.04))
        b.box("window_dark", x - w / 2, x + w / 2, ya, yb, z0, z1)
        ya, yb = sorted((y, y + face * 0.07))
        b.box("trim", x - w / 2 - 0.1, x + w / 2 + 0.1, ya, yb, z1, z1 + 0.12)


def build_mill(o):
    b = kit.Builder()
    hy = o.length / 2
    floors = [float(v) for v in o.floors.split(",")]
    D, sink = o.tier, o.sink
    FRONT, BACK = 7.6, 8.2                       # each tier's wall above its floor: downhill face, and under the roof's high end
    # (a tier ~2.7 m up from the last: the roof below meets its front wall ~5.5 m up, leaving a 2 m clerestory)
    # ---- loading bins over the ore track (x 2.6 .. 9) --------------------------------------------------------------
    bx0, bx1, btop = 2.6, 9.0, 12.4
    floor0 = floors[0]
    b.box("siding", bx0, bx1, -hy, hy, floor0 - sink, btop)
    n = int(round(o.length / 3.75))
    step = o.length / n
    for i in range(n + 1):                                                   # posts and wales on the track face
        y = -hy + i * step
        b.box("timber", bx0 - 0.32, bx0, y - 0.18, y + 0.18, -0.4, btop + 0.2)
    for z in (6.0, 8.8, 11.6):
        b.box("timber", bx0 - 0.52, bx0 - 0.32, -hy - 0.4, hy + 0.4, z, z + 0.3)
        for ey in (-hy - 0.25, hy):
            b.box("timber", bx0 - 0.5, bx1, ey, ey + 0.25, z, z + 0.3)
    for i in range(n):                                                       # a chute per pocket, out over the cars
        y = -hy + (i + 0.5) * step
        prof = [(bx0, 6.4), (bx0, 5.6), (0.9, 4.75), (0.9, 5.1)]
        b.prism("timber", prof, (0, y - 0.65, 0), (0, y + 0.65, 0))
        b.box("iron", 0.85, 0.95, y - 0.55, y + 0.55, 4.6, 5.15)             # the gate
        strut(b, "iron", (bx0 - 0.4, y, 7.6), (1.0, y, 5.2), 0.04)          # its hanger
        b.box("iron", bx0 - 1.4, bx0 - 0.4, y - 0.04, y + 0.04, 6.7, 6.8)    # lever
    b.box("deck", bx0 - 0.5, bx1, -hy - 0.4, hy + 0.4, btop, btop + 0.2)    # bin top: the tier above feeds it
    for y in (-hy - 0.3, hy + 0.3):                                          # rail along the bin-top walk
        b.box("timber", bx0 - 0.5, bx0 - 0.38, y - 0.06, y + 0.06, btop + 0.2, btop + 1.2)
    b.box("timber", bx0 - 0.5, bx0 - 0.38, -hy - 0.3, hy + 0.3, btop + 1.1, btop + 1.2)
    # ---- the tiers ---------------------------------------------------------------------------------------------
    x = bx1
    tops = []
    for k, f in enumerate(floors):
        xa, xb = x, x + D
        zf, zb = f + FRONT, f + BACK
        b.box("siding", xa, xb, -hy, hy, f - sink, zf)                      # body to the front eave
        b.prism("siding", [(xa, zf), (xb, zf), (xb, zb), (xa, zf)], (0, -hy, 0), (0, hy, 0))   # side gables of the shed
        for s in (-1, 1):                                                    # corner boards
            y0, y1 = sorted((s * hy, s * (hy + 0.06)))
            b.box("trim", xa, xa + 0.2, y0, y1, f - 1.0, zf)
        if k == 0:                                                           # the downhill face's rows of small panes
            windows_x(b, xa, -hy + 1, hy - 1, f + 3.4, f + 5.0, face=-1)
        else:                                                                # above the roof of the tier below
            windows_x(b, xa, -hy + 1, hy - 1, f + 5.9, f + 7.1, every=2.6, w=1.2, face=-1)
        for s in (-1, 1):
            windows_y(b, s * hy, xa + 0.5, xb - 0.5, f + 3.4, f + 5.0, face=s)
        shed_roof(b, "roof", xa, xb, zf, zb, -hy, hy)
        tops.append((xa, xb, f, zf, zb))
        x = xb
    # clerestory: each tier's front wall stands above the roof below it; give that strip windows too (done by the
    # downhill-face row when it clears the roof); a ventilator monitor on every other tier
    for k, (xa, xb, f, zf, zb) in enumerate(tops):
        if k % 2 == 1:
            cx, cz = (xa + xb) / 2, (zf + zb) / 2
            b.box("siding", cx - 1.2, cx + 1.2, -hy + 3, hy - 3, cz, cz + 1.4)
            gable_roof(b, "roof", cx, 1.2, cz + 1.4, 30, -hy + 3, hy - 3, oh=0.3)
    # ---- crusher head house (taller, gable roof along the track) and the tram terminal deck on its uphill end -----
    hf = floors[-1] + 2.8
    xa, xb = x, x + 10.0
    E = hf + 9.0
    b.box("siding", xa, xb, -hy * 0.7, hy * 0.7, hf - sink, E)
    r = gable_roof(b, "roof", (xa + xb) / 2, 5.0, E, 32, -hy * 0.7, hy * 0.7)
    for ey, d in ((-hy * 0.7, -0.1), (hy * 0.7, 0.1)):
        ya, yb = sorted((ey, ey + d))
        b.prism("siding", [(xa, E), (xb, E), ((xa + xb) / 2, r)], (0, ya, 0), (0, yb, 0))
        windows_y(b, ey + d, xa + 1, xb - 1, hf + 5.5, hf + 7.0, every=3.0, face=1 if d > 0 else -1)
    windows_x(b, xa, -hy * 0.7 + 1, hy * 0.7 - 1, hf + 5.5, hf + 7.0, face=-1)
    # tram terminal: an open shed on posts beyond the head house, the bullwheel under it, the rope's way out uphill
    ta, tb = xb, xb + 8.0
    tf = hf + 5.5
    b.box("deck", ta, tb, -5.0, 5.0, tf - 0.25, tf)
    for xx in (ta + 0.4, tb - 0.4):
        for yy in (-4.6, 4.6):
            b.box("timber", xx - 0.2, xx + 0.2, yy - 0.2, yy + 0.2, tf - sink, tf + 5.5)
    shed_roof(b, "roof", ta, tb, tf + 5.5, tf + 5.0, -5.0, 5.0)
    b.cylinder("iron", tb - 3.0, 0.0, tf + 1.2, tf + 1.45, 2.6, seg=24)     # bullwheel rim
    b.cylinder("timber", tb - 3.0, 0.0, tf, tf + 1.2, 0.35, seg=10)          # its post
    for yy in (-2.6, 2.6):                                                    # the rope, out to the first tower (off the prop)
        b.box("iron", tb - 3.0, tb + 0.6, yy - 0.03, yy + 0.03, tf + 1.3, tf + 1.36)
    # boiler house stack beside the head house (steam for the crushers and rolls)
    b.cylinder("iron", xa - 2.5, hy * 0.7 + 2.0, floors[-1], floors[-1] + 22.0, 0.55, seg=14)
    return b.finish("dyer_mill")


def build_supply(o):
    b = kit.Builder()
    L, hy = 18.0, 9.0
    x0, x1 = 2.4, 9.4
    sink = o.sink
    F1, F2, E = 1.1, 7.0, 11.0                # upper floor at the hill behind it (Dyer: ground ~7 m up at the back wall)
    b.box("stone", x0, x1, -hy, hy, F1 - sink, F1)                            # footing, buried by the cut behind
    b.box("siding", x0, x1, -hy, hy, F1, E)
    b.box("trim", x0 - 0.06, x1 + 0.06, -hy - 0.06, hy + 0.06, F2 - 0.15, F2)  # belt at the upper floor
    r = gable_roof(b, "roof", (x0 + x1) / 2, (x1 - x0) / 2, E, 28, -hy, hy)
    for ey, d in ((-hy, -0.1), (hy, 0.1)):
        ya, yb = sorted((ey, ey + d))
        b.prism("siding", [(x0, E), (x1, E), ((x0 + x1) / 2, r)], (0, ya, 0), (0, yb, 0))
    # track side: dock at car-floor height, two sliding doors, upper windows
    b.box("deck", 1.65, x0, -hy - 1.0, hy + 1.0, F1 - 0.15, F1)
    for i in range(7):
        y = -hy - 1.0 + i * (L + 2.0) / 6
        b.box("timber", 1.7, 2.0, y - 0.15, y + 0.15, F1 - sink, F1 - 0.15)
    for y in (-4.0, 4.0):
        b.box("door", x0 - 0.06, x0, y - 1.4, y + 1.4, F1, F1 + 2.9)
        b.box("iron", x0 - 0.1, x0 - 0.06, y - 2.9, y + 2.9, F1 + 3.0, F1 + 3.08)  # door track
    windows_x(b, x0, -hy + 1, hy - 1, F2 + 0.9, F2 + 2.3, every=3.6, face=-1)
    shed_roof(b, "roof", 1.4, x0, F1 + 3.3, F1 + 3.9, -hy - 1.0, hy + 1.0, oh=0.1)   # dock canopy
    # hill side: the upper floor's door to the wagon road
    b.box("door", x1, x1 + 0.06, -1.3, 1.3, F2, F2 + 2.8)
    windows_y(b, -hy - 0.1, x0 + 1, x1 - 1, F2 + 0.9, F2 + 2.3, every=3.0, face=-1)
    windows_y(b, hy + 0.1, x0 + 1, x1 - 1, F2 + 0.9, F2 + 2.3, every=3.0, face=1)
    return b.finish("dyer_supply")


def build_portal(o):
    b = kit.Builder()
    sink = o.sink
    # stone collar: a retaining face into the hill, the adit through it
    W, H = 3.2, 3.4
    b.box("flue_stone", -6.0, -W / 2 - 0.3, -2.0, 0.0, -sink, H + 2.2)
    b.box("flue_stone", W / 2 + 0.3, 6.0, -2.0, 0.0, -sink, H + 2.2)
    b.box("flue_stone", -W / 2 - 0.3, W / 2 + 0.3, -2.0, 0.0, H + 0.6, H + 2.2)
    b.box("window_dark", -W / 2, W / 2, -1.9, -0.3, -0.05, H)               # the adit: a dark recess inside the collar (on a 30% slope the hill covers little behind it)
    for s in (-1, 1):                                                        # timber set: posts and cap
        b.box("timber", s * W / 2 - 0.15, s * W / 2 + 0.15, -0.6, 0.0, -0.2, H + 0.3)
    b.box("timber", -W / 2 - 0.4, W / 2 + 0.4, -0.6, 0.0, H + 0.3, H + 0.62)
    b.box("deck", -6.0, 6.0, -2.0, 0.3, H + 2.2, H + 2.35)                 # cap on the collar
    # mine-car track out of the adit on a short trestle to the ore house
    for x in (-0.31, 0.31):
        b.box("iron", x - 0.03, x + 0.03, -8.0, 16.0, 0.0, 0.08)
    b.box("deck", -1.2, 1.2, -1.0, 16.0, -0.2, 0.0)
    for y in range(1, 16, 3):
        b.box("timber", -1.2, 1.2, y - 0.15, y + 0.15, -0.5, -0.2)
        for x in (-1.0, 1.0):
            b.box("timber", x - 0.15, x + 0.15, y - 0.15, y + 0.15, -sink, -0.5)
    # ore house: a small frame shed over the track's end, a chute out its downhill end
    ya, yb = 8.0, 16.0
    b.box("siding", -3.0, 3.0, ya, yb, -0.2, 4.2)
    gable_roof(b, "roof", 0.0, 3.0, 4.2, 30, ya, yb, oh=0.35)
    b.prism("siding", [(-3.0, 4.2), (3.0, 4.2), (0.0, 4.2 + 3.0 * math.tan(math.radians(30)))], (0, yb, 0), (0, yb + 0.1, 0))
    b.box("window_dark", -1.0, 1.0, ya - 0.04, ya, -0.1, 2.4)               # the track's way in
    b.prism("timber", [(-0.6, 1.0), (0.6, 1.0), (0.6, 0.6), (-0.6, 0.6)], (0, yb, -0.8), (0, yb + 2.5, -2.6))
    for x in (-2.9, 2.9):
        for y in (ya + 0.2, yb - 0.2):
            b.box("timber", x - 0.15, x + 0.15, y - 0.15, y + 0.15, -sink, -0.2)
    return b.finish("dyer_portal")


def main():
    o = args()
    kit.reset_scene()
    objs = {"mill": build_mill, "supply": build_supply, "portal": build_portal}[o.kind](o)
    print(f"DYER kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        cam = {"mill": dict(target=(26, 0, 12), dist=95, azimuth=-150, elevation=20),
               "supply": dict(target=(5, 0, 4), dist=32, azimuth=-130, elevation=15),
               "portal": dict(target=(0, 6, 1), dist=30, azimuth=-60, elevation=22)}[o.kind]
        kit.preview(o.render, **cam)


main()
