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
portal: the portal house over the adit, built into the portal cut, bents inside and the adit a dark pocket behind a
        bulkhead. Origin at rail head on the centreline at the bulkhead (the adit's face); the house runs out
        toward +Y and the adit into the hill toward -Y (Unity +Z: a prop placed with yaw = the line's bearing into
        the adit). The line itself is real game track (U&W lore/dyer/mineline.py).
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
    p.add_argument("--cam", help="custom view: tx,ty,tz,dist,azimuth,elevation")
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
    # the mine line runs in through an open door in the north-west gable (Blender -Y) to a bumper 5 m inside (U&W punchlist
    # 44, 2026-12-14): the body is built around a 6 m vestibule, so the doorway's sides, head and back are the faces of the
    # wall pieces around it, lined dark; a plank floor under the ties.
    DX0, DX1, DH, DD = 52.8, 55.2, 2.9, 6.0                  # door x span, height over the floor, vestibule depth
    gy0 = -hy * 0.7
    b.box("siding", xa, xb, gy0 + DD, hy * 0.7, hf - sink, E)                # behind the vestibule
    b.box("siding", xa, DX0, gy0, gy0 + DD, hf - sink, E)                   # beside it
    b.box("siding", DX1, xb, gy0, gy0 + DD, hf - sink, E)
    b.box("siding", DX0, DX1, gy0, gy0 + DD, hf + DH, E)                    # over it
    b.box("stone", DX0, DX1, gy0, gy0 + DD, hf - sink, hf - 0.5)            # under its floor
    b.box("deck", DX0, DX1, gy0 - 0.6, gy0 + DD, hf - 0.5, hf - 0.3)        # plank floor (the old sill, carried in)
    b.box("window_dark", DX0, DX1, gy0 + DD - 0.04, gy0 + DD, hf - 0.3, hf + DH)   # back, sides and head in shadow
    for xx0, xx1 in ((DX0, DX0 + 0.03), (DX1 - 0.03, DX1)):
        b.box("window_dark", xx0, xx1, gy0 + 0.25, gy0 + DD - 0.04, hf - 0.3, hf + DH)
    b.box("window_dark", DX0 + 0.03, DX1 - 0.03, gy0 + 0.25, gy0 + DD - 0.04, hf + DH - 0.03, hf + DH)
    r = gable_roof(b, "roof", (xa + xb) / 2, 5.0, E, 32, -hy * 0.7, hy * 0.7)
    for ey, d in ((-hy * 0.7, -0.1), (hy * 0.7, 0.1)):
        ya, yb = sorted((ey, ey + d))
        b.prism("siding", [(xa, E), (xb, E), ((xa + xb) / 2, r)], (0, ya, 0), (0, yb, 0))
        windows_y(b, ey + d, xa + 1, xb - 1, hf + 5.5, hf + 7.0, every=3.0, face=1 if d > 0 else -1)
    windows_x(b, xa, -hy * 0.7 + 1, hy * 0.7 - 1, hf + 5.5, hf + 7.0, face=-1)
    # the mine line's door (U&W lore/dyer/mineline.py, real 2 ft track): in the head house's north-west gable (Blender
    # -Y, Unity +Z: the track's direction), floor level; the 2 ft track ends at it. Ore enters at the top of the mill.
    # (Until 2026-12-14 an aerial-tram terminal stood here; with no rope or towers it read as a broken deck.)
    gy = -hy * 0.7 - 0.1
    for xx in (52.6, 55.4):
        b.box("timber", xx - 0.2, xx + 0.2, gy - 0.2, gy, hf - 0.2, hf + 3.1)
    b.box("timber", 52.4, 55.6, gy - 0.22, gy, hf + 2.9, hf + 3.2)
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
    """The portal house (author 2026-12-15, after the open collar read as a wall in a crater): a timber house built
    into the end of the portal cut over the 2 ft line, bents inside, the adit itself a dark timbered pocket behind a
    lagged bulkhead at its back, so the track (and its bumper) run on out of sight. Origin at rail head on the
    centreline at the bulkhead's face; the house runs out toward +Y (Unity -Z, back down the line), the adit and the
    back wall toward -Y. The carve's flat bench reaches the back wall (U&W yard_to_map rail_trim for dm); the cut's
    faces stand at its sides and the hill rises behind it."""
    b = kit.Builder()
    FRONT, BACK = 10.8, -3.4          # gable ends: front over the line, back wall against the cut's end face
    HX, E, PITCH, SINK = 3.0, 4.2, 30, 1.6
    t = 0.15
    # walls, each its own board so the inside is open
    for s in (-1, 1):
        xa, xb = sorted((s * HX, s * (HX - t)))
        b.box("siding", xa, xb, BACK, FRONT, -SINK, E)
        xa, xb = sorted((s * (HX + 0.02), s * (HX - t - 0.02)))
        # corner boards, 2 cm proud of the gable walls too (author 2026-12-17: z-fighting at the portal; their faces lay in
        # the front wall's plane)
        for y0, y1 in ((BACK - 0.02, BACK + 0.12), (FRONT - 0.12, FRONT + 0.02)):
            b.box("trim", xa, xb, y0, y1, -0.3, E)
    b.box("siding", -HX, HX, BACK, BACK + t, -SINK, E)                       # back wall
    tan = math.tan(math.radians(PITCH)); ridge = E + HX * tan
    for y0, y1 in ((BACK, BACK + t), (FRONT - t, FRONT)):
        b.prism("siding", [(-HX, E), (HX, E), (0, ridge)], (0, y0, 0), (0, y1, 0))   # gables
    gable_roof(b, "roof", 0, HX, E, PITCH, BACK, FRONT, oh=0.4)
    # front: the doorway over the track, both doors swung back flat against the wall
    DW, DH = 1.5, 3.4
    for s in (-1, 1):
        xa, xb = sorted((s * DW, s * HX))
        b.box("siding", xa, xb, FRONT - t, FRONT, -SINK, E)
        xa, xb = sorted((s * DW, s * (DW + 1.45)))
        b.box("door", xa, xb, FRONT, FRONT + 0.08, 0.05, DH - 0.05)
        xa, xb = sorted((s * (DW - 0.12), s * (DW + 0.02)))
        b.box("trim", xa, xb, FRONT - 0.02, FRONT + 0.1, -0.3, DH + 0.12)    # jambs
    b.box("siding", -DW, DW, FRONT - t, FRONT, DH, E)
    b.box("trim", -DW - 0.12, DW + 0.12, FRONT - 0.02, FRONT + 0.1, DH, DH + 0.15)  # head
    b.box("window_dark", -0.5, 0.5, FRONT + 0.0, FRONT + 0.04, E + 0.2, E + 1.0)   # loft vent
    for s in (-1, 1):                                                         # small windows down each side
        windows_x(b, s * HX, 1.5, FRONT - 1.0, 1.4, 2.3, every=3.0, w=0.8, face=s)
    # bents: posts, caps and knee braces every 2 m, the line running through them
    PX = HX - 0.45
    y = FRONT - 1.0
    while y > 0.6:
        for s in (-1, 1):
            b.box("timber", s * PX - 0.13, s * PX + 0.13, y - 0.13, y + 0.13, -0.4, E - 0.3)
            strut(b, "timber", (s * PX, y, E - 1.3), (s * (PX - 0.9), y, E - 0.4), s=0.08)
        b.box("timber", -HX + 0.15, HX - 0.15, y - 0.14, y + 0.14, E - 0.3, E)
        y -= 2.0
    b.box("timber", -0.1, 0.1, BACK, FRONT, ridge - 0.45, ridge - 0.25)     # ridge beam
    # the bulkhead: lagging across the house at the adit's face, the adit's timber set framing the opening
    AW, AH, DEEP = 1.1, 2.6, 2.8
    for s in (-1, 1):
        xa, xb = sorted((s * AW, s * (HX - t)))
        b.box("timber", xa, xb, -0.1, 0.0, -0.4, E)
    b.box("timber", -AW, AW, -0.1, 0.0, AH, E)
    b.prism("timber", [(-HX + t, E), (HX - t, E), (0, ridge - 0.05)], (0, -0.1, 0), (0, 0.0, 0))
    for s in (-1, 1):
        b.box("timber", s * AW - 0.12 if s > 0 else -AW - 0.12, s * AW + 0.12 if s > 0 else -AW + 0.12, 0.0, 0.25, -0.3, AH)
    b.box("timber", -AW - 0.35, AW + 0.35, 0.0, 0.25, AH, AH + 0.3)          # cap
    # the adit: a dark pocket (matte, so it holds no reflection), lagged, the track running on into it (rail ends 2.2 m in)
    for s in (-1, 1):
        xa, xb = sorted((s * AW, s * (AW + 0.05)))
        b.box("cinders", xa, xb, -DEEP, -0.1, -0.35, AH)
    b.box("cinders", -AW, AW, -DEEP, -0.1, AH, AH + 0.05)
    b.box("cinders", -AW, AW, -DEEP - 0.05, -DEEP, -0.35, AH)
    b.box("cinders", -AW, AW, -DEEP, -0.1, -0.33, -0.29)                  # floor, under the ties
    b.box("timber", -AW + 0.02, AW - 0.02, -1.2, -0.95, AH - 0.28, AH)       # one more set, just in the light
    for s in (-1, 1):
        b.box("timber", s * AW - 0.2 if s > 0 else -AW, s * AW if s > 0 else -AW + 0.2, -1.2, -0.95, -0.3, AH)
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
               "portal": dict(target=(0, 4, 2), dist=28, azimuth=-150, elevation=18)}[o.kind]
        if o.cam:
            v = [float(c) for c in o.cam.split(",")]
            cam = dict(target=tuple(v[:3]), dist=v[3], azimuth=v[4], elevation=v[5])
        kit.preview(o.render, **cam)


main()
