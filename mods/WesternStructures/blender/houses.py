"""Houses for the U&W's towns and section points (2026-12-28; same footprints as the RTM props they replaced).

Run: blender -b --factory-startup --python houses.py -- --kind company --paint buff [--render out.png] [--fbx out.fbx]

- company: a two-storey frame house, gable to the street, front porch, a side wing and a kitchen ell behind. --paint
  buff (cream trim), green (white with green trim), red (white with oxide-red trim)
- section: the railroad's section house, a storey and a half in buff and oxide red, its porch the length of the front
- bunkhouse: two storeys, ten rooms, a porch and an outside stair at the end
Front toward +X, origin on the ground.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F  # noqa: E402
import kit  # noqa: E402
import parts as P  # noqa: E402

PAINT = {"buff": ("clapboard", "sash"), "green": ("ff_white", "ff_green"), "red": ("ff_white", "trim")}


def company(b, paint):
    body, trim = PAINT[paint]
    f, e = 0.5, 5.9
    lo, hi = (f + 0.8, f + 2.35), (3.95, 5.35)
    # the main block, its gable to the street
    F.shell(b, -3.6, 5.2, -3.7, 3.0, e, body, trim,
            {"x+": [("d", 1.0, 2.0, f, f + 2.15), ("w", -2.6, -1.5, *lo), ("w", -2.6, -1.6, *hi), ("w", 1.0, 2.0, *hi)],
             "x-": [("w", -2.6, -1.7, *hi), ("w", 1.0, 1.9, *hi)],
             "y-": [("w", -2.4, -1.4, *lo), ("w", 2.0, 3.0, *lo), ("w", -2.4, -1.4, *hi), ("w", 2.0, 3.0, *hi)],
             "y+": [("w", -2.4, -1.4, *hi), ("w", 2.0, 3.0, *hi)]}, base="stone")
    F.gable(b, -3.6, 5.2, -3.7, 3.0, e, 2.9, "x", "shingle", trim, body, oh=0.4)
    F.gable_window(b, "x+", 5.2, -0.35, e + 0.7, 0.8, 1.1, trim)
    F.porch(b, 5.2, 7.35, -3.7, 3.0, f, 3.45, 2.95, trim, 4, gap=(0.9, 2.1), oh=0.2)
    # side wing, one storey
    F.shell(b, -2.2, 3.0, 3.0, 6.75, 3.4, body, trim,
            {"x+": [("w", 4.3, 5.4, *lo)], "y+": [("w", -1.1, -0.1, *lo), ("w", 1.1, 2.1, *lo)], "x-": [("w", 4.3, 5.4, *lo)]}, base="stone")
    F.gable(b, -2.2, 3.0, 3.0, 6.75, 3.4, 1.7, "y", "shingle", trim, body, oh=0.3)
    # kitchen ell behind
    F.shell(b, -8.0, -3.6, -3.2, 1.4, 3.1, body, trim,
            {"x-": [("d", -0.4, 0.55, f, f + 2.05), ("w", -2.3, -1.4, f + 0.95, f + 2.1)],
             "y-": [("w", -6.6, -5.6, f + 0.95, f + 2.1)], "y+": [("w", -6.6, -5.6, f + 0.95, f + 2.1)]}, base="stone")
    F.gable(b, -8.0, -3.6, -3.2, 1.4, 3.1, 1.6, "x", "shingle", trim, body, oh=0.3)
    b.box("stone", -8.3, -8.0, -0.6, 0.75, F.SB, 0.3)
    F.chimney(b, 0.6, -0.35, 8.3, 10.0)
    F.chimney(b, -6.9, -0.9, 3.8, 5.6, w=0.45)


def section(b, _):
    body, trim, f, e = "clapboard", "trim", 0.45, 3.5
    lo = (f + 0.75, f + 2.25)
    F.shell(b, -3.75, 1.95, -5.35, 5.35, e, body, trim,
            {"x+": [("d", -0.5, 0.5, f, f + 2.1), ("w", -4.1, -3.1, *lo), ("w", -2.3, -1.3, *lo), ("w", 1.6, 2.6, *lo), ("w", 3.4, 4.4, *lo)],
             "x-": [("d", 1.6, 2.6, f, f + 2.1), ("w", -4.0, -3.0, *lo), ("w", -1.0, 0.0, *lo)],
             "y-": [("w", -2.6, -1.6, *lo), ("w", -0.2, 0.8, *lo)], "y+": [("w", -2.6, -1.6, *lo), ("w", -0.2, 0.8, *lo)]}, base="stone")
    F.gable(b, -3.75, 1.95, -5.35, 5.35, e, 2.7, "y", "shingle", trim, body, oh=0.28)
    for s, c in (("y-", -5.35), ("y+", 5.35)):
        F.gable_window(b, s, c, -0.9, e + 0.45, 0.9, 1.2, trim)
    F.porch(b, 1.95, 3.85, -5.3, 5.3, f, 3.2, 2.7, trim, 5, posts="trim", gap=(-0.6, 0.6), rail=False, oh=0.12)
    F.chimney(b, -0.9, 1.0, 5.5, 6.9)
    b.box("stone", -4.05, -3.75, 1.45, 2.75, F.SB, 0.27)


def bunkhouse(b, _):
    body, trim, f, e = "clapboard", "trim", 0.45, 6.0
    lo, hi = (f + 0.8, f + 2.25), (3.95, 5.3)
    row = [-5.9, -3.7, 2.7, 4.9]
    F.shell(b, -4.65, 2.75, -6.9, 6.9, e, body, trim,
            {"x+": [("d", -0.55, 0.55, f, f + 2.15)] + [("w", a, a + 1.0, *lo) for a in row] + [("w", a, a + 1.0, *hi) for a in row + [-0.5]],
             "x-": [("d", -0.5, 0.5, f, f + 2.1)] + [("w", a, a + 1.0, *lo) for a in row] + [("w", a, a + 1.0, *hi) for a in row + [-0.5]],
             "y-": [("w", -3.4, -2.4, *lo), ("w", 0.4, 1.4, *lo), ("w", -3.4, -2.4, *hi), ("w", 0.4, 1.4, *hi)],
             "y+": [("w", -3.4, -2.4, *lo), ("w", 0.4, 1.4, *lo), ("w", -3.4, -2.4, *hi), ("w", 0.4, 1.4, *hi)]}, base="stone")
    F.gable(b, -4.65, 2.75, -6.9, 6.9, e, 2.5, "y", "shingle", trim, body, oh=0.35)
    for s, c in (("y-", -6.9), ("y+", 6.9)):
        F.gable_window(b, s, c, -0.95, e + 0.5, 0.8, 1.0, trim)
    F.porch(b, 2.75, 4.65, -6.8, 6.8, f, 3.35, 2.85, trim, 6, posts="trim", gap=(-0.7, 0.7), oh=0.15)
    for y in (-3.4, 3.4):
        F.chimney(b, -0.95, y, 7.9, 9.5)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kind", required=True, choices=["company", "section", "bunkhouse"])
    p.add_argument("--paint", default="buff", choices=list(PAINT))
    o = F.arguments(p)
    kit.reset_scene()
    b = kit.Builder()
    globals()[o.kind](b, o.paint)
    F.run(f"{o.kind}-{o.paint}", b, o, target=(0, 0.5, 3.6), dist=31)


if __name__ == "__main__":
    main()
