"""What stands on a station platform: an open shelter with benches, and the baggage, milk and freight of the day.

Run: blender -b --factory-startup --python station_shelter.py -- --kind shelter|goods|front [--name WELLINGTON]
         [--render out.png] [--fbx out.fbx]

Made for station_platform.py's island platform (U&W Wellington, where the bare deck looked like a slab; author,
2027-01-01). Same origin: ground level, X across, Y along the track, the deck 0.3 m up, so a piece goes down at the
platform's own height and pitch. Blender +Y is the end away from the depot (Unity -Z).
- shelter: 20 m, a shingled roof on two rows of braced posts, benches back to back, the station's name on both ends
- goods:   9 m, by the depot's freight end: two baggage wagons, trunks, crates and barrels
- front:   9 m, the open end: two lamps, milk cans waiting for the train, a bench, a hand truck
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
import vehicles as V  # noqa: E402

D = 0.3                                                          # the deck


def bench(b, x, y, length, out, mat="wainscot"):
    """A slatted bench along Y, its back at x, facing out (+-1) along X."""
    at = lambda u0, u1: sorted((x + out * u0, x + out * u1))
    for u in (.10, .24, .38):
        x0, x1 = at(u, u + .11)
        b.box(mat, x0, x1, y - length / 2, y + length / 2, D + .42, D + .46)
    for z in (.58, .74):
        x0, x1 = at(.03, .06)
        b.box(mat, x0, x1, y - length / 2, y + length / 2, D + z, D + z + .11)
    for i in range(3):
        yy = y + (i - 1) * (length / 2 - .12)
        for u, h in ((.0, .87), (.42, .42)):
            x0, x1 = at(u, u + .05)
            b.box("iron", x0, x1, yy - .025, yy + .025, D, D + h)
        x0, x1 = at(.0, .47)
        b.box("iron", x0, x1, yy - .025, yy + .025, D + .38, D + .42)


def shelter(b, name):
    L, hw, px, eave, rise = 20.0, 2.9, 1.35, D + 3.0, 1.15
    hl = L / 2
    ys = [-hl + 1.0 + i * (L - 2.0) / 4 for i in range(5)]
    for y in ys:
        for s in (-1, 1):
            b.box("trim", s * px - .09, s * px + .09, y - .09, y + .09, D - .1, eave + .18)
            b.box("trim", s * px - .14, s * px + .14, y - .14, y + .14, D, D + .32)         # the post's boxed foot
            P.strut(b, "trim", (s * px, y, eave - .75), (s * (hw - .25), y, eave + .02), .05)
            P.strut(b, "trim", (s * px, y, eave - .6), (s * (px - .6), y, eave + .02), .04)
            for t in (-1, 1):
                if abs(y + t * .8) < hl:
                    P.strut(b, "trim", (s * px, y, eave - .7), (s * px, y + t * .75, eave + .05), .045)
        b.box("timber", -hw + .1, hw - .1, y - .07, y + .07, eave + .0, eave + .16)          # tie beam
        b.box("timber", -.06, .06, y - .06, y + .06, eave + .16, eave + rise - .12)
    for s in (-1, 1):
        b.box("timber", s * px - .07, s * px + .07, -hl + .2, hl - .2, eave + .17, eave + .33)
    P.roof_gable(b, -hw, hw, -hl, hl, eave + .16, rise, oh=.4, mat="shingle")
    for y in (ys[i] + (L - 2.0) / 8 for i in range(4)):
        for s in (-1, 1):
            bench(b, s * .06, y, 3.3, s)
    for s, along in ((1, (-1, 0, 0)), (-1, (1, 0, 0))):
        S.sign(b, name, (0, s * (hl + .02), eave + .02), along, (0, 0, 1), 4.2, .62, .36, board="paint_white", ink="paint_black",
               face="bevan", border="frame", spacing=1.1)


def trunk(b, x, y, z, w=.9, d=.5, h=.5, mat="wainscot"):
    b.box(mat, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h)
    for u in (-.3, .3):
        b.box("iron", x + u * w - .025, x + u * w + .025, y - d / 2 - .012, y + d / 2 + .012, z, z + h + .012)
    return h


def baggage_wagon(b, rng, x, y, load):
    """A station baggage wagon standing along Y: a high slatted deck on four spoked wheels, a rack at each end."""
    tmp = kit.Builder()
    for wx, r in ((-.95, .46), (.95, .46)):
        for s in (-1, 1):
            V.wheel(tmp, wx, s * .5, r, spokes=10)
        V.axle(tmp, wx, r, 1.0)
    tmp.box("wagon_box", -1.5, 1.5, -.55, .55, .96, 1.04)
    for u in (-1.0, 1.0):
        tmp.box("timber", u - .07, u + .07, -.45, .45, .5, .96)
    for e in (-1, 1):
        for v in (-.5, -.17, .17, .5):
            tmp.box("wagon_box", e * 1.47 - .03, e * 1.47 + .03, v - .03, v + .03, 1.0, 1.75)
        tmp.box("wagon_box", e * 1.47 - .035, e * 1.47 + .035, -.55, .55, 1.68, 1.76)
    P.strut(tmp, "wagon_gear", (1.45, 0, .55), (2.45, 0, .12), .035)
    u = -1.0
    while u < 1.1 and load:
        w = rng.uniform(.55, .95)
        h = trunk(tmp, u, rng.uniform(-.06, .06), 1.04, w=w, d=rng.uniform(.5, .8), h=rng.uniform(.4, .6),
                  mat=rng.choice(["wainscot", "crate", "trim", "burlap"]))
        if rng.random() < .55:
            trunk(tmp, u, 0, 1.04 + h + .01, w=w * .8, d=.42, h=.28, mat=rng.choice(["crate", "wainscot"]))
        u += w + .1
    import frame as F
    F.merge(b, tmp, lambda a, c, z: (x - c, y + a, z + D))


def milk_can(b, x, y):
    b.cylinder("paint_white", x, y, D, D + .46, .17, seg=12)
    P.frustum(b, "paint_white", x, y, D + .46, D + .6, .17, .09, seg=12)
    b.cylinder("iron", x, y, D + .6, D + .68, .11, seg=12)


def goods(b, rng):
    baggage_wagon(b, rng, -4.6, 1.2, True)
    baggage_wagon(b, rng, 3.9, -1.6, True)
    for x, y, big in ((-1.5, -2.8, True), (-.2, -2.9, False), (.9, -2.7, True), (-1.4, -1.6, False)):
        h = P.crate(b, rng, x, y, D, big)
        if big:
            P.crate(b, rng, x, y, D + h)
    P.barrels(b, 1.2, 1.9, D, n=4, along="y")
    P.hand_truck(b, 1.9, .4, D, ang=.7)
    trunk(b, -.9, .6, D)
    trunk(b, -.8, 1.3, D, w=.75, mat="trim")


def front(b, rng):
    for x, tw in ((-4.2, (-1, 0)), (4.2, (1, 0))):
        P.lamp(b, x, 2.6, D, h=3.6, arm=.55, toward=tw)
    for i in range(9):
        milk_can(b, -6.1 + .42 * (i % 3) + rng.uniform(-.03, .03), -2.4 + .44 * (i // 3) + rng.uniform(-.03, .03))
    baggage_wagon(b, rng, 5.3, -1.6, True)
    bench(b, -.06, -.6, 2.4, -1)
    bench(b, .06, -.6, 2.4, 1)
    P.hand_truck(b, -4.1, -1.2, D, ang=2.4)
    P.crate(b, rng, 1.9, -2.9, D, True)
    P.barrels(b, 2.9, -3.2, D, n=2, along="y")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", choices=["shelter", "goods", "front"], required=True)
    p.add_argument("--name", default="WELLINGTON")
    p.add_argument("--render")
    p.add_argument("--fbx")
    o = p.parse_args(argv)
    kit.reset_scene()
    b = kit.Builder()
    rng = random.Random(7 if o.kind == "goods" else 4)
    shelter(b, o.name) if o.kind == "shelter" else (goods if o.kind == "goods" else front)(b, rng)
    vs = [v.co for bm in b.parts.values() for v in bm.verts]
    print("BOUNDS", o.kind, [(round(min(v[i] for v in vs), 2), round(max(v[i] for v in vs), 2)) for i in range(3)], "tris",
          sum(len(f.verts) - 2 for bm in b.parts.values() for f in bm.faces), sorted(b.parts))
    objs = b.finish("station_" + o.kind)
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, 0, 1.5), dist=26 if o.kind == "shelter" else 17, azimuth=150, elevation=20, size=(900, 600))


if __name__ == "__main__":
    main()
