"""Line-town depots of the U&W, in the road's buff and oxide red (2026-12-28; they replaced RTM's WP&Y stations on the
same footprints).

Run: blender -b --factory-startup --python linedepot.py -- --size small|medium|large [--render out.png] [--fbx out.fbx]

- small: 4.2 x 16.4 m, one storey under a long gable: waiting room, office with the operator's bay, freight room
- medium: two storeys over the office for the agent's family, freight lean-to behind, a plank platform to 11.75 m
- large: a town's station, 9 x 32 m, a cross gable over the bay, waiting rooms and freight house, 61 m of platform
The track side is +X. The bay stands where U&W tools/stations_to_map.py BAYS puts the station agent: keep the two in step.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F  # noqa: E402
import kit  # noqa: E402
import parts as P  # noqa: E402

BODY, TRIM = "clapboard", "trim"


def wainscot(b, plane, c, out, a0, a1, holes=(), z1=1.0):
    """Brown boards to the window sills with a belt over them, between openings that reach the floor."""
    for p, q in P.solid_intervals(a0, a1, holes):
        P.put(b, "wainscot", plane, c, out, p, q, 0.0, 0.022, F.SB, z1)
        P.put(b, TRIM, plane, c, out, p, q, 0.0, 0.05, z1, z1 + 0.09)


def brackets(b, xw, reach, ys, z_wall, z_out):
    for y in ys:
        P.strut(b, TRIM, (xw + 0.03, y, z_wall), (xw + reach, y, z_out), 0.05)
        b.box(TRIM, xw, xw + 0.08, y - 0.06, y + 0.06, z_wall - 0.35, z_wall + 0.3)


def small(b):
    xw, y0, y1, f, e = -0.3, -8.2, 8.2, 0.15, 3.35
    w = (1.15, 2.65)
    F.shell(b, -4.5, xw, y0, y1, e, BODY, TRIM,
            {"x+": [("w", -7.4, -6.4, *w), ("d", -5.6, -4.6, f, 2.35), ("d", -1.7, -0.7, f, 2.35), ("w", 0.3, 1.3, *w), ("D", 3.4, 5.6, f, 2.6)],
             "x-": [("w", -6.4, -5.4, *w), ("w", -2.8, -1.8, *w), ("D", 3.4, 5.6, f, 2.6)],
             "y-": [("w", -2.9, -1.9, *w)], "y+": [("d", -2.9, -1.9, f, 2.35)]})
    wainscot(b, "x", xw, 1, y0 + 0.16, y1 - 0.16, [(-5.75, -4.45), (-4.05, -2.45), (-1.85, -0.55), (3.25, 5.75)])
    wainscot(b, "x", -4.5, -1, y0 + 0.16, y1 - 0.16, [(3.25, 5.75)])
    wainscot(b, "y", y0, -1, -4.34, xw - 0.16)
    F.gable(b, -4.5, xw, y0, y1, e, 2.3, "y", "shingle", TRIM, BODY, oh=0.32)
    F.bay(b, xw, 0.72, -4.0, -2.5, 0.8, 2.8, 3.12, BODY, TRIM)
    P.roof_shed(b, xw, 1.75, y0, y1, 3.3, 2.98, oh=0.3, mat="shingle")                # the platform canopy
    brackets(b, xw, 1.85, (-7.9, -5.95, -0.2, 2.6, 7.6), 2.1, 2.93)
    b.box("deck", xw, 2.1, y0 - 0.9, y1 + 0.9, -0.3, 0.13)
    F.chimney(b, -2.4, -2.0, 5.2, 6.75)
    F.chimney(b, -2.4, 2.5, 5.2, 6.5, w=0.45)
    P.crate(b, __import__("random").Random(5), 0.3, 6.6, 0.13)
    P.barrels(b, 0.1, 7.3, 0.13, n=2, along="x")


def medium(b):
    xw, f, e = 2.65, 0.15, 3.6
    w, hi = (1.15, 2.75), (4.3, 5.8)
    # freight room and waiting room wings, one storey, either side of the two-storey office
    F.shell(b, -4.5, xw, 0.0, 12.6, e, BODY, TRIM,
            {"x+": [("D", 2.2, 4.8, f, 2.8), ("w", 6.0, 7.0, *w), ("D", 8.6, 11.2, f, 2.8)], "y+": [("w", -1.5, -0.5, *w)]})
    F.gable(b, -4.5, xw, 0.0, 12.6, e, 2.6, "y", "shingle", TRIM, BODY, oh=0.4)
    F.shell(b, -4.5, xw, -14.6, -11.2, e, BODY, TRIM,
            {"x+": [("d", -12.6, -11.6, f, 2.35), ("w", -14.1, -13.1, *w)], "y-": [("w", -3.4, -2.4, *w), ("w", 0.4, 1.4, *w)]})
    F.gable(b, -4.5, xw, -14.6, -11.2, e, 2.6, "y", "shingle", TRIM, BODY, oh=0.4)
    F.shell(b, -4.5, xw + 0.06, -11.3, 0.1, 6.4, BODY, TRIM,
            {"x+": [("d", -4.6, -3.5, f, 2.4), ("w", -2.4, -1.3, *w), ("w", -10.2, -9.1, *hi), ("w", -7.4, -6.3, *hi), ("w", -4.6, -3.5, *hi), ("w", -2.2, -1.1, *hi)],
             "x-": [("w", -9.6, -8.5, *hi), ("w", -6.2, -5.1, *hi), ("w", -2.8, -1.7, *hi)],
             "y-": [("w", -2.8, -1.8, 4.9, 6.0), ("w", 0.2, 1.2, 4.9, 6.0)], "y+": [("w", -2.8, -1.8, 4.9, 6.0), ("w", 0.2, 1.2, 4.9, 6.0)]})
    F.gable(b, -4.5, xw + 0.06, -11.3, 0.1, 6.4, 2.7, "y", "shingle", TRIM, BODY, oh=0.45)
    for s, c in (("y-", -11.3), ("y+", 0.1)):
        F.gable_window(b, s, c, -0.9, 7.0, 0.8, 1.0, TRIM)
    F.bay(b, xw + 0.06, 3.75, -9.7, -6.8, 0.85, 2.85, 3.25, BODY, TRIM)
    P.roof_shed(b, xw + 0.06, 5.3, -14.6, 12.6, 3.62, 3.15, oh=0.35, mat="shingle")
    brackets(b, xw + 0.06, 2.3, (-14.3, -10.8, -5.6, -0.6, 5.5, 7.8, 12.3), 2.2, 3.08)
    wainscot(b, "x", xw + 0.06, 1, -11.1, -0.1, [(-9.72, -6.78), (-4.75, -3.35)])
    wainscot(b, "x", xw, 1, 0.16, 12.44, [(2.05, 4.95), (8.45, 11.35)])
    # freight lean-to on the street side
    F.shell(b, -8.6, -4.5, -5.0, 9.0, 2.6, BODY, TRIM, {"x-": [("D", -2.0, 0.6, f, 2.35), ("w", 2.4, 3.4, 1.1, 2.1), ("D", 5.0, 7.6, f, 2.35)]})
    P.roof_shed(b, -4.5, -8.6, -5.0, 9.0, 3.9, 2.6, oh=0.4, mat="shingle")
    for y, s in ((-5.0, 1), (9.0, -1)):                                               # its ends, up to the slope
        b.prism(BODY, [(-2.05, 0.0), (2.05, 0.0), (2.05, 1.28)][::1] if s > 0 else [(-2.05, 0.0), (2.05, 0.0), (-2.05, 1.28)],
                (-6.55, y, 2.6), (-6.55, y + s * 0.15, 2.6))
    b.box("deck", xw, 11.7, -15.2, 15.2, -0.3, 0.1)
    b.box("timber", 11.45, 11.75, -15.24, 15.24, -0.4, 0.115)
    F.chimney(b, -0.9, -8.6, 8.7, 10.1)
    F.chimney(b, -0.9, -2.2, 8.7, 10.1)
    P.hand_truck(b, 5.6, 10.4, 0.1, 0.4)
    P.crate(b, __import__("random").Random(6), 3.6, 11.9, 0.1, big=True)


def large(b):
    x0, xw, y0, y1, f, e = -4.41, 4.41, -16.0, 16.0, 0.15, 4.3
    w = (1.15, 3.0)
    F.shell(b, x0, xw, y0, y1, e, BODY, TRIM,
            {"x+": [("w", -15.0, -13.9, *w), ("w", -13.3, -12.2, *w), ("d", -5.9, -4.7, f, 2.5), ("w", -3.9, -2.8, *w), ("w", -2.0, -0.9, *w),
                    ("d", 0.2, 1.4, f, 2.5), ("w", 2.4, 3.5, *w), ("D", 6.0, 8.8, f, 3.0), ("D", 11.4, 14.2, f, 3.0)],
             "x-": [("w", -14.4, -13.3, *w), ("w", -11.6, -10.5, *w), ("d", -8.2, -7.0, f, 2.5), ("w", -5.2, -4.1, *w), ("w", -2.4, -1.3, *w),
                    ("w", 1.6, 2.7, *w), ("D", 6.0, 8.8, f, 3.0), ("D", 11.4, 14.2, f, 3.0)],
             "y-": [("w", -2.8, -1.7, *w), ("w", 1.7, 2.8, *w)], "y+": [("D", -1.4, 1.4, f, 3.0)]})
    F.gable(b, x0, xw, y0, y1, e, 3.9, "y", "shingle", TRIM, BODY, oh=0.7)
    for s, c in (("y-", y0), ("y+", y1)):
        F.gable_window(b, s, c, 0.0, e + 0.9, 1.3, 1.5, TRIM, cols=3)
    F.bay(b, xw, 5.32, -11.5, -7.0, 0.8, 2.7, 3.6, BODY, TRIM)
    # the cross gable over the bay, front and back
    F.shell(b, 0.0, xw + 0.08, -12.2, -6.3, 6.0, BODY, TRIM, {"x+": [("w", -10.9, -9.9, 4.25, 5.6), ("w", -8.6, -7.6, 4.25, 5.6)]}, sb=3.62)
    F.gable(b, 0.0, xw + 0.08, -12.2, -6.3, 6.0, 2.6, "x", "shingle", TRIM, BODY, oh=0.45)
    F.gable_window(b, "x+", xw + 0.08, -9.25, 6.7, 0.7, 0.9, TRIM)
    P.roof_shed(b, xw, 7.4, y0, y1, 3.85, 3.2, oh=0.5, mat="shingle")
    brackets(b, xw, 2.7, (-15.6, -12.0, -6.4, -0.3, 5.2, 10.1, 15.4), 2.2, 3.14)
    wainscot(b, "x", xw, 1, y0 + 0.16, y1 - 0.16, [(-11.55, -6.95), (-6.05, -4.55), (0.05, 1.55), (5.85, 8.95), (11.25, 14.35)])
    wainscot(b, "x", x0, -1, y0 + 0.16, y1 - 0.16, [(-8.35, -6.85), (5.85, 8.95), (11.25, 14.35)])
    wainscot(b, "y", y0, -1, x0 + 0.16, xw - 0.16)
    b.box("deck", xw, 10.5, -30.4, 30.4, -0.3, 0.1)
    b.box("deck", x0, xw, y1, 21.0, -0.3, 0.1)
    b.box("timber", 10.25, 10.55, -30.47, 30.47, -0.4, 0.115)
    for y in (-24.0, 25.0):
        P.lamp(b, 6.2, y, 0.1, h=3.8, toward=(1, 0))
    for y in (-13.6, -4.4, 3.8):
        F.chimney(b, -0.4 if y > -12 else 0.0, y, 7.4, 9.8 if y > 0 else 10.1)
    P.hand_truck(b, 6.4, 10.0, 0.1, 0.3)
    rng = __import__("random").Random(3)
    for y in (15.0, 16.4):
        P.crate(b, rng, 5.6, y, 0.1, big=True)
    b.box("timber", 5.0, 5.5, -3.6, -1.2, 0.45, 0.52)                                  # a bench by the waiting room
    for y in (-3.4, -1.4):
        b.box("timber", 5.05, 5.45, y - 0.05, y + 0.05, 0.1, 0.45)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--size", required=True, choices=["small", "medium", "large"])
    o = F.arguments(p)
    kit.reset_scene()
    b = kit.Builder()
    globals()[o.size](b)
    F.run(f"depot-{o.size}", b, o, target=(0, 0, 3.0), dist={"small": 30, "medium": 45, "large": 62}[o.size])


if __name__ == "__main__":
    main()
