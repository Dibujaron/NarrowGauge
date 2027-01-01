"""Town buildings for the U&W (2026-12-28; same footprints as the RTM props they replaced).

Run: blender -b --factory-startup --python townbuildings.py -- --kind store --paint red [--render out.png] [--fbx out.fbx]

- store: a general store 21 m along the street, false front over a boardwalk porch, GENERAL MERCHANDISE. --paint white|red
- postoffice: a small false-fronted office, 6.6 x 9 m
- office: a one-room office, gable to the street. --paint buff|green|red
- hotel: a two-storey frame hotel with a double veranda, a dining wing behind. --paint green (white with green), red
  (buff with oxide red). Not the railroad's brick hotel (rrhotel.py) nor the lake resort (hotel.py)
- smithy: --style 1 blacksmith with an open shoeing shed, 2 wagon shop, in red
- meetinghouse: a white frame meetinghouse, a louvred belfry and a short spire (no cross), front toward +Z
- school: a one-room school with its bell, front toward +Z
Front toward +X unless said, origin on the ground.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F  # noqa: E402
import kit  # noqa: E402
import parts as P  # noqa: E402
import signs as S  # noqa: E402

PAINT = {"buff": ("clapboard", "trim"), "green": ("ff_white", "ff_green"), "red": ("ff_white", "trim"), "white": ("ff_white", "ff_green")}


def falsefront(b, x, y0, y1, z0, steps, body, trim, t=0.18):
    """A false front on the wall plane x (facing +x): steps [(y_lo, y_hi, top)] with a moulded cap each."""
    for a, c, top in steps:
        b.box(body, x - t, x, a, c, z0, top)
        b.box(trim, x - t - 0.03, x + 0.2, a - 0.06, c + 0.06, top - 0.02, top + 0.14)
        b.box(trim, x, x + 0.08, a, c, top - 0.32, top - 0.02)
        n = max(2, round((c - a) / 1.1))
        for i in range(n + 1):
            y = a + 0.08 + (c - a - 0.16) * i / n
            b.box(trim, x + 0.08, x + 0.17, y - 0.05, y + 0.05, top - 0.26, top - 0.02)


def shopfront(b, x, y0, y1, zf, zh, trim, door):
    """Display windows on panelled bulkheads either side of a double door, on the wall plane x (an opening there)."""
    d0, d1 = door
    b.box("window_dark", x - 0.1, x - 0.08, y0, y1, zf, zh)
    for a, c in ((y0, d0), (d1, y1)):
        b.box(trim, x - 0.08, x, a, c, zf, zf + 0.6)
        n = max(1, round((c - a) / 1.2))
        for i in range(n + 1):
            y = a + (c - a) * i / n
            b.box("sash", x - 0.08, x - 0.01, max(a, y - 0.04), min(c, y + 0.04), zf + 0.6, zh)
    b.box("door", x - 0.08, x - 0.03, d0 + 0.05, d1 - 0.05, zf, zf + 1.0)
    for y in (d0, (d0 + d1) / 2, d1):
        b.box("door", x - 0.08, x - 0.02, y - 0.06, y + 0.06, zf, zf + 2.2)
    b.box("sash", x - 0.08, x - 0.005, y0, y1, zf + 2.2, zf + 2.3)
    b.box(trim, x - 0.02, x + 0.05, y0 - 0.12, y1 + 0.12, zh, zh + 0.18)


def store(b, paint, _):
    body, trim = ("lap_red", "sash") if paint == "red" else PAINT["white"]
    f, e, xw = 0.4, 4.1, 3.45
    F.shell(b, -6.6, xw, -10.35, 10.35, e, body, trim,
            {"x+": [("o", -8.8, -2.2, f, 3.15), ("o", 2.2, 8.8, f, 3.15), ("d", -0.6, 0.6, f, 2.55)],
             "x-": [("D", -7.0, -4.6, f, 2.8), ("w", -1.0, 0.1, 1.5, 2.8), ("d", 3.0, 4.0, f, 2.5), ("w", 6.4, 7.5, 1.5, 2.8)],
             "y-": [("w", -3.6, -2.5, 1.5, 2.8), ("w", 0.2, 1.3, 1.5, 2.8)], "y+": [("w", -3.6, -2.5, 1.5, 2.8), ("w", 0.2, 1.3, 1.5, 2.8)]}, base="stone")
    for s in (-1, 1):
        shopfront(b, xw, s * 5.5 - 3.3, s * 5.5 + 3.3, f, 3.15, trim, (s * 5.5 - 0.75, s * 5.5 + 0.75))
    # two gables running back behind the one false front, a valley between them
    for y0, y1 in ((-10.35, 0.0), (0.0, 10.35)):
        F.gable(b, -6.6, xw - 0.35, y0 + 0.3, y1 - 0.3, e, 1.75, "x", "roof", trim, body, oh=0.28)
    b.box("roof", -6.6, xw - 0.35, -0.35, 0.35, e - 0.1, e + 0.05)
    falsefront(b, xw, -10.4, 10.4, e - 0.02, [(-10.4, -4.3, 5.9), (4.3, 10.4, 5.9), (-4.24, 4.24, 6.95)], body, trim)
    if paint == "red":
        S.sign(b, "DRY GOODS & GROCERIES", (xw + 0.02, 0.0, 5.75), (0, 1, 0), (0, 0, 1), 7.6, 0.8, 0.52, board="paint_black",
               ink="paint_gold", face="gothic", spacing=1.12)
    else:
        S.sign(b, "GENERAL MERCHANDISE", (xw + 0.02, 0.0, 5.75), (0, 1, 0), (0, 0, 1), 8.0, 0.95, 0.5, board="ff_green",
               ink="sash", face="bevan", border="frame")
    F.porch(b, xw, 5.5, -10.3, 10.3, f, 3.75, 3.3, trim, 8, roof="roof", rail=False, gap=(-9.6, 9.6), oh=0.18, posts="sash")
    P.barrels(b, 3.95, 1.2, f, n=2, along="y")
    P.crate(b, random.Random(1), 3.95, -1.35, f)
    F.chimney(b, -4.6, 5.2, 5.3, 7.1)


def postoffice(b, paint, _):
    body, trim, f, e = "clapboard", "ff_green", 0.3, 3.0
    F.shell(b, -8.5, -0.95, -2.95, 2.95, e, body, trim,
            {"x+": [("d", -0.55, 0.55, f, 2.45), ("w", -2.4, -1.1, 1.0, 2.4), ("w", 1.1, 2.4, 1.0, 2.4)], "x-": [("d", 0.8, 1.8, f, 2.4)],
             "y-": [("w", -7.2, -6.2, 1.2, 2.4), ("w", -4.0, -3.0, 1.2, 2.4)], "y+": [("w", -7.2, -6.2, 1.2, 2.4), ("w", -4.0, -3.0, 1.2, 2.4)]}, base="stone")
    F.gable(b, -8.5, -1.3, -2.95, 2.95, e, 1.15, "x", "roof", trim, body, oh=0.26)
    falsefront(b, -0.95, -3.05, 3.05, e - 0.02, [(-3.05, -1.62, 4.05), (1.62, 3.05, 4.05), (-1.56, 1.56, 4.55)], body, trim)
    b.box("deck", -0.95, 0.4, -3.1, 3.1, -0.3, f - 0.08)
    P.iron_stack(b, -6.6, 1.2, 3.6, 1.2, r=0.08)


def office(b, paint, _):
    body, trim = PAINT[paint]
    f, e = 0.25, 2.8
    F.shell(b, -3.25, 2.6, -1.95, 1.95, e, body, trim,
            {"x+": [("d", -1.35, -0.4, f, 2.35), ("w", 0.35, 1.45, 0.95, 2.3)], "y-": [("w", -2.2, -1.3, 0.95, 2.2), ("w", 0.4, 1.3, 0.95, 2.2)],
             "y+": [("w", -2.2, -1.3, 0.95, 2.2), ("w", 0.4, 1.3, 0.95, 2.2)], "x-": [("d", -0.5, 0.4, f, 2.3)]}, base="stone")
    F.gable(b, -3.25, 2.6, -1.95, 1.95, e, 1.45, "x", "shingle", trim, body, oh=0.24)
    b.box("deck", 2.6, 3.45, -1.7, 0.0, -0.3, f - 0.06)
    P.roof_shed(b, 2.6, 3.4, -1.7, -0.05, 2.72, 2.5, oh=0.1, mat="shingle")
    for y in (-1.6, -0.15):
        P.strut(b, trim, (2.63, y, 1.95), (3.25, y, 2.48), 0.035)
    F.chimney(b, -1.9, 0.0, 3.6, 4.8, w=0.42)


def hotel(b, paint, _):
    body, trim = ("clapboard", "trim") if paint == "red" else PAINT["green"]
    f, e, y0, y1 = 0.45, 6.5, -9.8, 10.8
    lo, hi = (1.2, 2.85), (4.35, 5.8)
    cols = [-8.6, -6.0, -3.4, 3.4, 6.0, 8.5]
    F.shell(b, -7.6, 0.3, y0, y1, e, body, trim,
            {"x+": [("w", a, a + 1.1, *lo) for a in cols] + [("d", -0.4, 1.4, f, 2.9)] + [("w", a, a + 1.1, *hi) for a in cols] + [("d", 0.0, 1.0, 3.95, 6.0)],
             "x-": [("w", a, a + 1.0, *hi) for a in (-8.6, -6.4, -1.6, 0.6, 2.8, 7.0, 9.0)] + [("w", a, a + 1.0, *lo) for a in (-8.6, -6.4, 7.0, 9.0)],
             "y-": [("w", a, a + 1.0, *z) for a in (-6.2, -2.4) for z in (lo, hi)], "y+": [("w", a, a + 1.0, *z) for a in (-6.2, -2.4) for z in (lo, hi)]},
            base="stone")
    F.gable(b, -7.6, 0.3, y0, y1, e, 2.7, "y", "shingle", trim, body, oh=0.4)
    F.shell(b, -12.7, -7.6, -4.2, 5.6, 3.6, body, trim,                                # dining room and kitchen
            {"x-": [("d", 2.4, 3.4, f, 2.6), ("w", -3.0, -1.9, *lo), ("w", -0.4, 0.7, *lo)], "y-": [("w", -11.4, -10.3, *lo)],
             "y+": [("w", -11.4, -10.3, *lo)]}, base="stone")
    F.gable(b, -12.7, -7.6, -4.2, 5.6, 3.6, 2.3, "x", "shingle", trim, body, oh=0.35)
    # the double veranda
    F.porch(b, 0.3, 2.4, y0 + 0.1, y1 - 0.1, f, 3.62, 3.58, trim, 8, gap=(-0.6, 1.6), oh=0.0, roof="deck")
    F.porch(b, 0.3, 2.4, y0 + 0.1, y1 - 0.1, 3.75, 6.35, 5.9, trim, 8, oh=0.18, roof="shingle", skirt=False)
    if paint == "red":
        S.sign(b, "ROOMS & BOARD", (2.42, 0.5, 6.35), (0, 1, 0), (0, 0, 1), 4.6, 0.7, 0.42, board="paint_white", ink="trim", hand=1)
    else:
        S.sign(b, "HOTEL", (2.42, 0.5, 6.35), (0, 1, 0), (0, 0, 1), 3.6, 0.85, 0.52, board=trim, ink="paint_gold", face="holtwood",
               shape="clipped", border="rules", spacing=1.15)
    for y in (-0.9, 1.9):
        b.box("iron", 2.3, 2.42, y - 0.03, y + 0.03, 5.8, 6.6)
    for y in (-6.0, 7.0):
        F.chimney(b, -3.65, y, 8.6, 9.8)
    F.chimney(b, -11.6, 0.7, 5.3, 6.9, w=0.6)


def wheel(b, x, y, z, r, lean=0.0):
    """A wagon wheel standing on the ground, its axle along y."""
    seg = 14
    pts = [(x + r * math.cos(2 * math.pi * i / seg), y + lean * (1 + math.sin(2 * math.pi * i / seg)), z + r + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    for i in range(seg):
        P.strut(b, "wagon_gear", pts[i], pts[(i + 1) % seg], 0.035)
        if i % 2 == 0:
            P.strut(b, "wagon_gear", (x, y + lean, z + r), pts[i], 0.018)


def smithy(b, _, style):
    red = style == 2
    body, trim, e = ("lap_red", "sash", 3.5) if red else ("siding", "timber", 3.4)
    x0, x1, y0, y1 = -3.7, 4.2, -7.3, 2.4
    F.shell(b, x0, x1, y0, y1, e, body, trim,
            {"x+": [("D", -4.4, -1.4, 0.05, 2.9), ("w", -6.6, -5.4, 1.2, 2.3), ("w", 0.2, 1.4, 1.2, 2.3)], "x-": [("w", -5.6, -4.4, 1.2, 2.3), ("D", -1.6, 0.6, 0.05, 2.6)],
             "y-": [("w", -1.6, -0.4, 1.2, 2.3), ("w", 1.2, 2.4, 1.2, 2.3)]})
    F.gable(b, x0, x1 - 0.32 if red else x1, y0, y1, e, 2.2, "x" if red else "y", "roof", trim, body, oh=0.3)
    if red:                                                                             # the wagon shop's false front
        falsefront(b, x1 + 0.1, y0, y1, e - 0.02, [(y0, -5.0, 4.9), (0.1, y1, 4.9), (-4.94, 0.04, 5.9)], body, trim)
        S.sign(b, "WAGONS", (x1 + 0.1, -2.45, 4.75), (0, 1, 0), (0, 0, 1), 4.3, 0.8, 0.62, board=None, ink="paint_white", hand=2)
    # the open shed at the side, a shed roof on posts
    ys, zo = 7.8, 2.5
    b.box(body, x0 + 0.5, x0 + 0.62, y1, ys, F.SB, 2.9)
    for x in (x0 + 0.6, 0.2, x1 - 0.5):
        b.box("timber", x - 0.1, x + 0.1, ys - 0.2, ys, F.SB, zo)
    b.box("timber", x0 + 0.5, x1 - 0.4, ys - 0.2, ys - 0.02, zo - 0.2, zo)
    F.swapped(b, lambda q: P.roof_shed(q, y1, ys, x0 + 0.6, x1 - 0.5, 3.3, zo, oh=0.3, mat="roof"))
    if not red:
        b.box("brick", -2.8, -1.2, 3.0, 4.3, F.SB, 0.85)                                # an outside forge under the shed
        b.box("coal", -2.6, -1.4, 3.2, 4.1, 0.85, 0.93)
        F.chimney(b, -3.0, -4.9, 3.2, 6.05, w=0.8)
        b.box("endgrain", 0.3, 0.8, 4.3, 4.8, -0.2, 0.55)                               # anvil on its block
        b.box("iron", 0.35, 0.75, 4.47, 4.63, 0.55, 0.75)
        b.box("iron", 0.12, 0.98, 4.45, 4.65, 0.75, 0.88)
    else:
        b.box("wagon_box", -2.4, 1.0, 4.4, 5.6, 0.75, 1.3)                              # a wagon box on trestles
        for x in (-1.9, 0.5):
            b.box("timber", x - 0.08, x + 0.08, 4.3, 5.7, -0.1, 0.75)
        F.chimney(b, -2.6, -6.2, 4.2, 6.0, w=0.6)
    for i, (x, y) in enumerate([(x1 + 0.5, 1.2), (x1 + 1.35, 1.25)][:2]):               # wheels against the wall
        wheel(b, x, y + 0.75, 0.0, 0.62 if i else 0.72, lean=-0.02)
    P.strut(b, "timber", (7.3, -6.8, 1.1), (7.3, -1.4, 1.1), 0.06)                       # hitching rail
    for y in (-6.6, -4.1, -1.6):
        b.box("timber", 7.22, 7.38, y - 0.08, y + 0.08, F.SB, 1.05)
    b.box("timber", 6.0, 6.7, 3.2, 5.6, -0.1, 0.55)                                      # water trough
    b.box("window_dark", 6.08, 6.62, 3.28, 5.52, 0.55, 0.565)


def tall_windows(ys, zl=1.35, zh=3.6, w=0.95):
    return [("w", y - w / 2, y + w / 2, zl, zh, 2, 4) for y in ys]


def meetinghouse(b, _p, _s):
    body, trim, f, e = "ff_white", "sash", 0.5, 4.5
    F.shell(b, -3.05, 3.05, -7.7, 5.3, e, body, trim,
            {"x+": tall_windows((-6.0, -3.2, -0.4, 2.4)), "x-": tall_windows((-6.0, -3.2, -0.4, 2.4)), "y-": [("d", -0.5, 0.5, f, 2.6)]}, base="stone")
    F.gable(b, -3.05, 3.05, -7.7, 5.3, e, 3.1, "y", "shingle", trim, body, oh=0.33)
    # the tower stands half in the front gable
    r, y0, y1 = 1.25, 4.7, 7.2
    F.shell(b, -r, r, y0, y1, 8.6, body, trim, {"y+": [("p", -0.8, 0.8, f, 3.3), ("w", -0.45, 0.45, 4.6, 6.2, 2, 3)]}, base="stone")
    b.box(trim, -r - 0.18, r + 0.18, y0 - 0.18, y1 + 0.18, 8.6, 8.82)
    cy, q = (y0 + y1) / 2, 0.95
    b.box(body, -q, q, cy - q, cy + q, 8.82, 10.6)                                       # belfry, louvres on each face
    for s, c in (("x+", q), ("x-", -q), ("y+", cy + q), ("y-", cy - q)):
        plane, out = F.SIDES[s]
        m = cy if plane == "x" else 0.0
        P.put(b, "wainscot", plane, c, out, m - 0.5, m + 0.5, 0.0, 0.02, 9.1, 10.3)
        for i in range(6):
            P.put(b, trim, plane, c, out, m - 0.5, m + 0.5, 0.02, 0.06, 9.12 + i * 0.2, 9.21 + i * 0.2)
    b.box(trim, -q - 0.2, q + 0.2, cy - q - 0.2, cy + q + 0.2, 10.6, 10.78)
    F.pyramid(b, "shingle", 0.0, cy, 10.78, 14.4, q + 0.12)
    b.cylinder("iron", 0.0, cy, 14.25, 15.0, 0.03, seg=6)
    for i in range(3):
        b.box("stone", -1.1 - i * 0.012, 1.1 + i * 0.012, y1, y1 + 0.6 - i * 0.2, F.SB, 0.15 + i * 0.14)
    F.chimney(b, 0.0, -6.6, 6.9, 8.3)


def school(b, _p, _s):
    body, trim, f, e = "ff_white", "ff_green", 0.5, 4.0
    x0, x1 = -3.2, 4.1
    F.shell(b, x0, x1, -8.7, 3.0, e, body, trim,
            {"x+": tall_windows((-7.2, -5.4, -3.6, -1.8, 0.0), 1.3, 3.4), "x-": tall_windows((-6.6, -3.0, 0.6), 1.3, 3.4),
             "y+": tall_windows((-2.2, 3.1), 1.3, 3.1, 0.8)}, base="stone")
    F.gable(b, x0, x1, -8.7, 3.0, e, 2.9, "y", "shingle", trim, body, oh=0.35)
    cx = (x0 + x1) / 2
    F.shell(b, cx - 1.4, cx + 1.4, 3.0, 4.75, 3.1, body, trim, {"y+": [("d", cx - 0.55, cx + 0.55, f, 2.7)]}, base="stone")
    F.gable(b, cx - 1.4, cx + 1.4, 2.4, 4.75, 3.1, 1.2, "y", "shingle", trim, body, oh=0.22)
    b.box("deck", cx - 0.9, cx + 0.9, 4.75, 5.3, -0.4, 0.32)
    yb, r = 1.7, 0.75                                                                    # an open belfry, its bell in it
    b.box(body, cx - r, cx + r, yb - r, yb + r, 5.6, 7.15)
    b.box(trim, cx - r - 0.1, cx + r + 0.1, yb - r - 0.1, yb + r + 0.1, 7.15, 7.27)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box("sash", cx + sx * 0.62 - 0.07, cx + sx * 0.62 + 0.07, yb + sy * 0.62 - 0.07, yb + sy * 0.62 + 0.07, 7.27, 8.6)
    b.box(trim, cx - r - 0.14, cx + r + 0.14, yb - r - 0.14, yb + r + 0.14, 8.6, 8.72)
    F.pyramid(b, "shingle", cx, yb, 8.72, 10.3, r + 0.2)
    P.frustum(b, "brass", cx, yb, 7.65, 8.2, 0.33, 0.16, seg=12)
    b.box("timber", cx - 0.62, cx + 0.62, yb - 0.05, yb + 0.05, 8.2, 8.3)
    F.chimney(b, cx, -7.3, 6.2, 7.9)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kind", required=True, choices=["store", "postoffice", "office", "hotel", "smithy", "meetinghouse", "school"])
    p.add_argument("--paint", default="green")
    p.add_argument("--style", type=int, default=1)
    o = F.arguments(p)
    kit.reset_scene()
    b = kit.Builder()
    globals()[o.kind](b, o.paint, o.style)
    F.run(f"{o.kind}-{o.paint}-{o.style}", b, o, target=(-1 if o.kind != "smithy" else 1, 0, 3.0),
          dist={"store": 34, "hotel": 38, "smithy": 27, "meetinghouse": 34, "school": 28}.get(o.kind, 18),
          front="y+" if o.kind in ("meetinghouse", "school") else "x+")


if __name__ == "__main__":
    main()
