"""Draws the Uintah & Western heralds and speed lettering as SVG.

Needs shapely, numpy, pillow, potracer. Run: python make_logo.py   (writes the .svg files beside it)
Letters are built from strokes, with softened corners, so the SVGs need no fonts.
The scenic herald's landscape is traced from the scene-*.png colour separations (see scene_ink.py).
"""
import math
from pathlib import Path
import numpy as np
import potrace
import shapely
from PIL import Image
from shapely import affinity as af
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

OUT = Path(__file__).parent
# the U&W's deep red (sampled from its shovelnose No. 90) and golden brown
BLACK, RED, CREAM, GOLD, SAND = "#231d1a", "#782825", "#f3ecda", "#cd8f3a", "#cd8f3a"


# ---------------------------------------------------------------- strokes
def st(pts, t, cap=2):
    return LineString(pts).buffer(t / 2, cap_style=cap, join_style=2, mitre_limit=2.5)


def curve(pts, n=10):
    """Catmull-Rom through the points."""
    p = [pts[0], *pts, pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = (np.array(q, float) for q in p[i - 1:i + 3])
        for j in range(n):
            u = j / n
            out.append(tuple(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)))
    return out + [pts[-1]]


def arc(cx, cy, rx, ry, a0, a1, e=2.25, n=36):
    """Arc of a slightly squared ellipse, as sign painters make a round letter."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(a), math.sin(a)
        out.append((cx + rx * math.copysign(abs(c) ** (2 / e), c), cy + ry * math.copysign(abs(s) ** (2 / e), s)))
    return out


def soften(g, r):
    return g.buffer(-r).buffer(2 * r).buffer(-r)


# ---------------------------------------------------------------- plain gothic capitals, 100 high
def cap(ch, t=20):
    h = t / 2
    J = unary_union
    if ch == " ":
        return 30, Polygon()
    if ch == "I":
        return t, box(0, 0, t, 100)
    if ch == "U":
        return 68, st([(h, 100)] + arc(34, 34, 34 - h, 34 - h, 180, 360) + [(68 - h, 100)], t)
    if ch == "N":
        return 70, J([box(0, 0, t - 1, 100), box(71 - t, 0, 70, 100), Polygon([(0, 100), (t + 2, 100), (70, 0), (68 - t, 0)])])
    if ch == "T":
        return 62, J([box(31 - h, 0, 31 + h, 100), box(0, 82, 62, 100)])
    if ch == "A":
        return 78, J([Polygon([(0, 0), (28, 100), (50, 100), (78, 0), (57, 0), (39, 72), (21, 0)]), box(20, 20, 58, 36)])
    if ch == "H":
        return 70, J([box(0, 0, t, 100), box(70 - t, 0, 70, 100), box(5, 42, 65, 59)])
    if ch == "W":
        return 106, J([Polygon(q) for q in ([(0, 100), (21, 100), (41, 0), (22, 0)], [(22, 0), (41, 0), (62, 100), (44, 100)],
                                            [(106, 100), (85, 100), (65, 0), (84, 0)], [(84, 0), (65, 0), (44, 100), (62, 100)])])
    if ch == "E":
        return 56, J([box(0, 0, t, 100), box(0, 0, 56, 17), box(0, 83, 55, 100), box(0, 42, 50, 58)])
    if ch == "F":
        return 54, J([box(0, 0, t, 100), box(0, 83, 54, 100), box(0, 40, 48, 56)])
    if ch == "L":
        return 54, J([box(0, 0, t, 100), box(0, 0, 54, 17)])
    if ch == "S":
        c = curve([(56, 72), (50, 85), (34, 91), (17, 86), (10, 73), (17, 60), (34, 52), (50, 43), (56, 28), (49, 14), (33, 9),
                   (16, 14), (8, 29)])
        return 66, st(c, t - 1)
    if ch == "R":
        bowl = [(4, 91)] + [(38, 91)] + arc(38, 68, 18, 23, 90, -90, n=20) + [(4, 45)]
        return 68, J([box(0, 0, t, 100), st(bowl, 18), Polygon([(25, 48), (46, 48), (69, 0), (46, 0)])])
    if ch == "C":
        return 70, st(arc(37, 50, 37 - h, 50 - h, 42, 318), t)
    if ch == "O":
        o = Polygon(arc(38, 50, 38, 51, 0, 360, n=72))
        return 76, o.difference(Polygon(arc(38, 50, 38 - t, 51 - t + 2, 0, 360, n=72)))
    if ch == "Y":
        return 72, J([Polygon([(0, 100), (22, 100), (36, 64), (50, 100), (72, 100), (46, 42), (26, 42)]), box(36 - h, 0, 36 + h, 50)])
    if ch == "&":
        c = curve([(86, -14), (62, 14), (38, 44), (22, 66), (19, 80), (31, 91), (45, 85), (45, 70), (30, 55), (13, 41), (9, 24),
                   (20, 10), (38, 9), (56, 21), (68, 44)])
        return 78, st(c, t - 2).intersection(box(-5, 0, 80, 105))
    raise KeyError(ch)


def hand(g):
    """Take the machine sharpness off the corners; the strokes themselves stay true."""
    return g if g.is_empty else soften(g, 1.5)


def straight(txt, height, track, t=20, stretch=1.0):
    x, out = 0, []
    for ch in txt:
        w, g = cap(ch, t)
        out.append(af.translate(hand(g), x, 0))
        x += w + track
    g = af.scale(unary_union(out), height / 100 * stretch, height / 100, origin=(0, 0))
    return af.translate(g, -(x - track) * height / 200 * stretch, 0)


def around(txt, r_in, height, span, bottom=False, stretch=1.0, t=20):
    """Set each letter upright on its own radius, spread to fill span degrees."""
    k = height / 100
    L = [cap(c, t) for c in txt]
    wid = [w * k * stretch for w, _ in L]
    rm = r_in + height / 2
    gap = (math.radians(span) * rm - sum(wid)) / (len(txt) - 1)
    x, out = -math.radians(span) * rm / 2, []
    for (w, g), d in zip(L, wid):
        a = (x + d / 2) / rm
        g = af.scale(af.translate(hand(g), -w / 2, 0), k * stretch, k, origin=(0, 0))
        if bottom:
            g = af.rotate(af.translate(g, 0, -(r_in + height)), a, origin=(0, 0), use_radians=True)
        else:
            g = af.rotate(af.translate(g, 0, r_in), -a, origin=(0, 0), use_radians=True)
        out.append(g)
        x += d + gap
    return unary_union(out)


# ---------------------------------------------------------------- output
def d_of(geom):
    d = []
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type == "Polygon" and p.area > .5:
            for ring in (p.exterior, *p.interiors):
                d.append("M" + "L".join(f"{x:.1f} {-y:.1f}" for x, y in list(ring.coords)[:-1]) + "Z")
    return "".join(d)


def svg(name, layers, title, pad=5):
    b = unary_union([g for g, _ in layers if not isinstance(g, str)]).bounds
    x, y, w, h = b[0] - pad, -b[3] - pad, b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad
    body = "\n".join(f'<path fill="{c}" fill-rule="evenodd" d="{g if isinstance(g, str) else d_of(g.simplify(.06))}"/>' for g, c in layers)
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.0f} {y:.0f} {w:.0f} {h:.0f}" width="{w:.0f}" '
                            f'height="{h:.0f}" role="img">\n<title>{title}</title>\n{body}\n</svg>\n', encoding="utf-8")


def disc(r):
    return Point(0, 0).buffer(r, quad_segs=48)


def trace(name, radius, erase=None):
    """Trace a square drawing, cropped to the circle, less anything in erase (herald coordinates)."""
    a = np.asarray(Image.open(OUT / name).convert("L")) < 128
    n = a.shape[0]
    yy, xx = np.mgrid[:n, :n]
    k = 2 * radius / n
    X, Y = (xx + .5) * k - radius, radius - (yy + .5) * k
    a = a & (X ** 2 + Y ** 2 < radius ** 2)
    if erase is not None:
        a &= ~shapely.contains_xy(erase, X, Y)
    q = lambda p: f"{p.x * k - radius:.1f} {p.y * k - radius:.1f}"
    d = []
    for c in potrace.Bitmap(~a).trace(turdsize=14, alphamax=.9, opttolerance=.4):
        d.append("M" + q(c.start_point))
        for s in c.segments:
            d.append(f"L{q(s.c)}L{q(s.end_point)}" if s.is_corner else f"C{q(s.c1)} {q(s.c2)} {q(s.end_point)}")
        d.append("Z")
    return "".join(d)


def scenic():
    R, IN = 500, 312
    r = IN - 10
    plaque = box(-154, -254, 154, -168)
    drawn = trace("scene-ink.png", r, plaque)
    gold, red = trace("scene-gold.png", r), trace("scene-red.png", r)
    words = [around("UINTAH &", 335, 124, 150, stretch=1.28), around("WESTERN", 335, 124, 134, bottom=True, stretch=1.28)]
    dots = [Point(s * 397, -34).buffer(17) for s in (-1, 1)]
    slog = [af.translate(straight("ROUTE OF", 26, 20, 17, 1.12), 0, -204), af.translate(straight("THE CANYONS", 26, 20, 17, 1.12), 0, -243)]

    def build(name, ring, ink, sand, coach):
        svg(name, [(disc(R), ink), (disc(R - 20), CREAM), (disc(R - 31), ring), (disc(IN + 10), CREAM), (disc(IN), ink),
                   (disc(IN - 8), CREAM), (gold, sand), (red, coach), (drawn, ink),
                   (plaque, ink), (plaque.buffer(-5, join_style=2), CREAM),
                   (unary_union(slog), ink), (unary_union(words + dots), CREAM)], "Uintah &amp; Western, Route of the Canyons")
    build("uw-herald-scenic.svg", RED, BLACK, SAND, RED)
    build("uw-herald-scenic-black.svg", BLACK, BLACK, CREAM, CREAM)


# ---------------------------------------------------------------- speed lettering: x-height 66, capitals 100
def low(ch, t=16):
    h, X = t / 2, 66
    J = unary_union
    bowl = lambda w: arc(w / 2, X / 2, w / 2 - h, X / 2 - h, 0, 360, n=60)
    if ch == " ":
        return 20, Polygon()
    if ch == "U":
        return 66, st([(h, 100)] + arc(33, 33, 33 - h, 33 - h, 180, 360) + [(66 - h, 100)], t)
    if ch == "W":
        return 100, st([(h, 100), (h + 11, 9), (50, 78), (89 - h, 9), (100 - h, 100)], t).intersection(box(-9, 0, 120, 100))
    if ch == "i":
        return t, J([box(0, 0, t, X), box(0, 80, t, 96)])
    if ch in "nh":
        return 50, J([box(0, 0, t, X if ch == "n" else 100), st([(h, 36)] + arc(25, 34, 25 - h, 32 - h, 165, 0, n=24) + [(50 - h, 0)], t)])
    if ch == "t":
        return 36, J([st([(h + 5, 90), (h + 5, 20)] + arc(27, 21, 14, 21 - h, 180, 285, n=14), t), box(0, X - 13, 37, X)])
    if ch == "a":
        return 54, J([st(bowl(54), t), box(54 - t, 0, 54, X)])
    if ch == "e":
        return 54, J([st(arc(27, 33, 27 - h, 33 - h, 0, 318), t), box(6, 27, 54, 39)])
    if ch == "s":
        return 47, st(curve([(42, 49), (36, 57), (24, 59), (12, 55), (9, 46), (14, 39), (25, 34), (36, 28), (39, 19), (34, 10), (23, 7), (11, 9),
                             (4, 18)]), t - 2)
    if ch == "r":
        return 38, J([box(0, 0, t, X), st([(h, 34)] + arc(28, 32, 28 - h, 34 - h, 165, 80, n=14), t)])
    if ch == "&":
        return 62, af.scale(cap("&", 21)[1], .78, .78, origin=(0, 0))


def spur(length, thick, y=100, x=8):
    """The long pointed flag that trails back from the top of a stem."""
    under = [(x + 8, y - thick - 16), (x - 10, y - thick - 1), (x - length * .35, y - thick * .72), (x - length * .7, y - thick * .38), (x - length, y)]
    return Polygon([(x + 8, y)] + curve(under))


def word(txt, spurs, track=11):
    x, out = 0, []
    for i, ch in enumerate(txt):
        w, g = low(ch)
        if i in spurs:
            g = unary_union([g, spur(*spurs[i])])
        out.append(af.translate(g, x, 0))
        x += w + track
    return x - track, unary_union(out)


def speed():
    slant = lambda g: soften(af.skew(g, xs=17, origin=(0, 0)), .8)
    w, one = word("Uintah & Western", {0: (74, 13), 5: (104, 12), 9: (62, 13)})
    one = slant(one)
    for base, g in (("uw-speed", one),):
        for suffix, col in (("", GOLD), ("-cream", CREAM)):
            svg(f"{base}{suffix}.svg", [(g, col)], "Uintah &amp; Western")


scenic()
speed()
