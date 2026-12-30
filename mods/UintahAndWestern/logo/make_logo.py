"""Draws the Uintah & Western herald and speed lettering as SVG.

Needs shapely, numpy, pillow, potracer, fonttools. Run: python make_logo.py   (writes the .svg files beside it)
The herald is set in League Spartan and Archivo (SIL Open Font License, in font/), spaced by the white area between
letters and set round the ring. The speed lettering is built from strokes here. The SVGs hold outlines only and need no fonts.
The scene is traced from the scene-*.png colour separations (see scene_ink.py).
"""
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
import potrace
import shapely
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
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


def ampersand(t):
    c = curve([(86, -14), (62, 14), (38, 44), (22, 66), (19, 80), (31, 91), (45, 85), (45, 70), (30, 55), (13, 41), (9, 24),
               (20, 10), (38, 9), (56, 21), (68, 44)])
    return st(c, t - 2).intersection(box(-5, 0, 80, 105))


# ---------------------------------------------------------------- the herald's type
# file, axes, width: a heavy Futura-like sans drawn in a little for the ring, a wide gothic for the plaque
RING = ("LeagueSpartan-wght.ttf", (("wght", 900),), .88)
PLAQUE = ("Archivo-wdth-wght.ttf", (("wdth", 125), ("wght", 650)), 1)


@lru_cache
def face(which):
    name, axes, _ = which
    f = TTFont(OUT / "font" / name)
    if axes:
        f = instantiateVariableFont(f, dict(axes))
    return f.getGlyphSet(), f.getBestCmap(), f["OS/2"].sCapHeight


@lru_cache
def glyph(ch, which):
    """A letter's outline, 100 high, centred on x = 0."""
    if ch == "N" and which == RING:     # the font's own N is so heavy that its notches make the straight stems look bowed
        n = Polygon([(-50, 0), (-50, 100), (-19, 100), (22, 27), (22, 100), (50, 100), (50, 0), (19, 0), (-22, 73), (-22, 0)])
        return af.scale(n, which[2], 1, origin=(0, 0))
    glyphs, cmap, high = face(which)
    pen = DecomposingRecordingPen(glyphs)
    glyphs[cmap[ord(ch)]].draw(pen)
    rings, cur = [], []
    for op, a in pen.value:
        if op == "moveTo":
            cur = [a[0]]
        elif op == "lineTo":
            cur.append(a[0])
        elif op == "qCurveTo":
            pts = list(a)
            for i in range(len(pts) - 1):
                c = pts[i]
                e = pts[i + 1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                p = cur[-1]
                cur += [tuple((1 - u) ** 2 * p[d] + 2 * u * (1 - u) * c[d] + u * u * e[d] for d in (0, 1)) for u in np.linspace(0, 1, 13)[1:]]
        elif op in ("closePath", "endPath") and len(cur) > 2:
            rings.append(Polygon(cur).buffer(0))
    g = Polygon()
    for p in sorted(rings, key=lambda p: -p.area):          # counters are the rings that lie inside a letter
        g = g.difference(p) if g.contains(p.representative_point()) else g.union(p)
    x0, _, x1, _ = g.bounds
    return af.scale(af.translate(g, -(x0 + x1) / 2, 0), 100 / high * which[2], 100 / high, origin=(0, 0))


def reach(g):
    """How far a letter reaches left and right at each height (nan where it is absent)."""
    out = np.full((2, 48), np.nan)
    for i, y in enumerate(np.linspace(3, 97, 48)):
        hit = g.intersection(LineString([(-300, y), (300, y)]))
        if not hit.is_empty:
            out[:, i] = hit.bounds[0], hit.bounds[2]
    return out


def spaced(txt, shapes, white, word):
    """Positions that give every pair of letters the same white area between them, centred on 0.

    white is the average gap wanted between the two outlines. Deep recesses (beside a T or an A) only count to a
    limit, as the eye reads them, and no pair may close up beyond a floor.
    """
    limit, floor = white + 14, .25 * white
    pos, prev = [0.0], None
    gaps = [word if i and txt[i - 1] == " " else 0 for i, c in enumerate(txt) if c != " "]
    sides = [reach(g) for g in shapes]
    for a, b, extra in zip(sides, sides[1:], gaps[1:]):
        right = np.where(np.isnan(a[1]), np.nanmax(a[1]) - limit, a[1])
        left = np.where(np.isnan(b[0]), np.nanmin(b[0]) + limit, b[0])
        lo, hi = -50.0, 300.0
        for _ in range(40):
            mid = (lo + hi) / 2
            gap = mid + left - right
            lo, hi = (lo, mid) if np.minimum(gap, limit).mean() >= white and gap.min() >= floor else (mid, hi)
        pos.append(pos[-1] + hi + extra)
    start, end = np.nanmin(sides[0][0]), pos[-1] + np.nanmax(sides[-1][1])
    return [p - (start + end) / 2 for p in pos], end - start


def around(txt, r_in, height, white, bottom=False, word=22, which=RING):
    """Letters set round the ring. Each stays as drawn, square and upright, and is only turned to face the centre.

    The white between them is measured along the curve, where straight letters close up at the foot and open at the top.
    """
    k, rm = height / 100, r_in + height / 2
    base = -(r_in + height) if bottom else r_in
    letters = [af.translate(af.scale(glyph(c, which), k, k, origin=(0, 0)), 0, base) for c in txt.replace(" ", "")]

    def unroll(a):
        r = np.hypot(a[:, 0], a[:, 1])
        return np.c_[np.arctan2(a[:, 0], np.abs(a[:, 1])) * rm / k, ((r_in + height - r) if bottom else (r - r_in)) / k]
    pos, wide = spaced(txt, [shapely.transform(g.segmentize(2), unroll) for g in letters], white, word)
    turn = [math.degrees(p * k / rm) * (1 if bottom else -1) for p in pos]
    return unary_union([af.rotate(g, a, origin=(0, 0)) for g, a in zip(letters, turn)]), math.degrees(wide * k / rm)


def line(txt, height, white, y, word=34, which=PLAQUE):
    shapes = [glyph(c, which) for c in txt.replace(" ", "")]
    pos, _ = spaced(txt, shapes, white, word)
    g = unary_union([af.translate(s, p, 0) for s, p in zip(shapes, pos)])
    return af.translate(af.scale(g, height / 100, height / 100, origin=(0, 0)), 0, y)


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
    top, a_top = around("UINTAH", 338, 118, 36)
    bot, a_bot = around("& WESTERN", 338, 118, 26, bottom=True)
    words = [top, bot]
    side = math.radians((a_top / 2 + 180 - a_bot / 2) / 2)          # dots halfway between the words
    dots = [Point(s * 397 * math.sin(side), 397 * math.cos(side)).buffer(25) for s in (-1, 1)]
    print(f"UINTAH {a_top:.0f} deg, & WESTERN {a_bot:.0f} deg")
    slog = [line("ROUTE OF", 21, 30, -203), line("THE CANYONS", 21, 30, -241)]

    def build(name, ring, ink, sand, coach):
        svg(name, [(disc(R), ink), (disc(R - 20), CREAM), (disc(R - 31), ring), (disc(IN + 10), CREAM), (disc(IN), ink),
                   (disc(IN - 8), CREAM), (gold, sand), (red, coach), (drawn, ink),
                   (plaque, ink), (plaque.buffer(-5, join_style=2), CREAM),
                   (unary_union(slog), ink), (unary_union(words + dots), CREAM)], "Uintah &amp; Western, Route of the Canyons")
    build("uw-herald-scenic.svg", RED, BLACK, SAND, RED)
    build("uw-herald-scenic-black.svg", BLACK, BLACK, CREAM, CREAM)
    # what stands proud of the plate on the pressed-metal version (see metal.py)
    return unary_union(words + dots), [disc(R).difference(disc(R - 31)), disc(IN + 10).difference(disc(IN - 8))]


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
        return 62, af.scale(ampersand(21), .78, .78, origin=(0, 0))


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


if __name__ == "__main__":
    scenic()
    speed()
