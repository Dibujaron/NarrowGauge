"""Mount Royal smelter: the office and the blower house (author, 2026-12-13: "you can add an office").

Run: blender -b --factory-startup --python smelter_office.py -- --kind office|blower [--sink 1.5]
     [--render out.png] [--fbx out.fbx]

office: the smelter office: a two-storey frame building, clapboard under a shingled gable roof, 7.5 x 12 m, a porch
        along its front (Blender +X; Unity -X after the export's mirror) with steps, a brick chimney. Origin at ground
        level in the middle of the body; the floor 0.6 m up; the footing runs --sink below.
blower: the blower and power house: the furnaces' blowing engines and the dynamo for the conveyors. Brick, 10 x 20 m,
        an iron-roofed gable with a ventilator monitor, tall arched windows; a boiler room lean-to along its back
        (Blender -X), its iron stack (30 m) at the lean-to's -Y end; a wide door in the +Y end. Origin at ground level in
        the middle of the engine room; the footing runs --sink below.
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
    p.add_argument("--kind", default="office", choices=["office", "blower"])
    p.add_argument("--sink", type=float, default=1.5)
    p.add_argument("--render")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def gable_roof(b, mat, hx, hy, E, tan, oh=0.45, t=0.1):
    """A gable roof over a body +-hx across, +-hy long, eaves at E, rise tan per metre; returns the ridge height."""
    ridge = E + hx * tan
    for s in (-1, 1):
        x0 = s * (hx + oh)
        prof = [(x0, E - oh * tan), (0, ridge + 0.02), (0, ridge + 0.02 + t), (x0, E - oh * tan + t)]
        if s > 0:
            prof = prof[::-1]
        b.prism(mat, prof, (0, -hy - oh, 0), (0, hy + oh, 0))
    return ridge


def gable_ends(b, mat, hx, hy, E, tan, z0, t=0.12):
    for ey, d in ((-hy, 1), (hy, -1)):
        ya, yb = sorted((ey, ey + d * t))
        b.box(mat, -hx + t, hx - t, ya, yb, z0, E)
        b.prism(mat, [(-hx, E), (hx, E), (0, E + hx * tan - 0.03)], (0, ya, 0), (0, yb, 0))


def window(b, x, y, z0, z1, w, face, frame="sash"):
    """A sash window on a wall facing +X (face=1) or -X (face=-1) at x, centred on y."""
    xo = x + face * 0.03
    xa, xb = sorted((x - face * 0.01, xo))
    b.box("glass", xa, xb, y - w / 2, y + w / 2, z0, z1)
    xa, xb = sorted((x, x + face * 0.07))
    b.box(frame, xa, xb, y - w / 2 - 0.08, y + w / 2 + 0.08, z0 - 0.1, z0)          # sill
    b.box(frame, xa, xb, y - w / 2 - 0.08, y + w / 2 + 0.08, z1, z1 + 0.12)          # head
    for yy in (y - w / 2 - 0.08, y + w / 2):
        b.box(frame, xa, xb, yy, yy + 0.08, z0, z1)
    b.box(frame, xa, xb, y - w / 2, y + w / 2, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03)   # meeting rail


def end_window(b, y, x, z0, z1, w, face, frame="sash"):
    """The same on a wall facing +Y (face=1) or -Y (face=-1) at y, centred on x."""
    ya, yb = sorted((y - face * 0.01, y + face * 0.03))
    b.box("glass", x - w / 2, x + w / 2, ya, yb, z0, z1)
    ya, yb = sorted((y, y + face * 0.07))
    b.box(frame, x - w / 2 - 0.08, x + w / 2 + 0.08, ya, yb, z0 - 0.1, z0)
    b.box(frame, x - w / 2 - 0.08, x + w / 2 + 0.08, ya, yb, z1, z1 + 0.12)
    for xx in (x - w / 2 - 0.08, x + w / 2):
        b.box(frame, xx, xx + 0.08, ya, yb, z0, z1)


def build_office(o):
    b = kit.Builder()
    hx, hy, F, E, sink = 3.75, 6.0, 0.6, 6.6, o.sink
    tan = math.tan(math.radians(35))
    b.box("stone", -hx - 0.1, hx + 0.1, -hy - 0.1, hy + 0.1, -sink, F)                  # stone footing to the floor
    for s in (-1, 1):
        x0, x1 = sorted((s * hx, s * (hx - 0.12)))
        b.box("clapboard", x0, x1, -hy, hy, F, E)
    gable_ends(b, "clapboard", hx, hy, E, tan, F)
    ridge = gable_roof(b, "shingle", hx, hy, E, tan)
    for s in (-1, 1):                                                                    # corner boards, belt course
        for ey in (-hy, hy):
            b.box("trim", s * hx - 0.08, s * hx + 0.08, ey - 0.08, ey + 0.08, F, E)
        x0, x1 = sorted((s * hx, s * (hx + 0.06)))
        b.box("trim", x0, x1, -hy, hy, F + 2.95, F + 3.1)
    for ey in (-hy, hy):
        ya, yb = sorted((ey, ey + (0.06 if ey > 0 else -0.06)))
        b.box("trim", -hx, hx, ya, yb, F + 2.95, F + 3.1)
    # windows: four bays on each side, upstairs and down; two in each gable end
    for face in (-1, 1):
        for i, y in enumerate((-4.2, -1.4, 1.4, 4.2)):
            if face > 0 and i == 1:
                continue                                                                 # the front door's bay
            window(b, face * hx, y, F + 0.85, F + 2.45, 0.9, face)
            window(b, face * hx, y, F + 3.75, F + 5.25, 0.9, face)
    for face, ey in ((-1, -hy), (1, hy)):
        for x in (-1.4, 1.4):
            end_window(b, ey, x, F + 0.85, F + 2.45, 0.9, face)
            end_window(b, ey, x, F + 3.75, F + 5.25, 0.9, face)
        end_window(b, ey, 0.0, E + 0.5, E + 1.4, 0.6, face)                             # attic
    b.box("door", hx - 0.02, hx + 0.05, -1.4 - 0.55, -1.4 + 0.55, F, F + 2.3)           # front door, transom
    b.box("glass", hx + 0.03, hx + 0.06, -1.4 - 0.55, -1.4 + 0.55, F + 2.4, F + 2.8)
    b.box("trim", hx, hx + 0.08, -1.4 - 0.65, -1.4 + 0.65, F + 2.8, F + 2.95)
    # the porch along the front: deck at floor level, posts, a shed roof, steps at the door
    px = hx + 2.2
    b.box("deck", hx, px, -hy + 0.3, hy - 0.3, F - 0.12, F)
    b.box("timber", hx, px, -hy + 0.3, hy - 0.3, -0.3, F - 0.12)                        # skirting
    for y in (-hy + 0.45, -3.0, 0.4, 3.0, hy - 0.45):
        b.box("trim", px - 0.24, px - 0.1, y - 0.07, y + 0.07, F, F + 2.75)
    b.box("trim", px - 0.26, px - 0.08, -hy + 0.3, hy - 0.3, F + 2.75, F + 2.9)
    b.prism("roof", [(hx, F + 3.25), (px + 0.25, F + 2.85), (px + 0.25, F + 2.93), (hx, F + 3.33)],
            (0, -hy + 0.1, 0), (0, hy - 0.1, 0))
    b.box("trim", px - 0.2, px - 0.14, -hy + 0.3, -2.3, F + 0.85, F + 0.93)              # railing, open at the steps
    b.box("trim", px - 0.2, px - 0.14, -0.5, hy - 0.3, F + 0.85, F + 0.93)
    for k in range(3):                                                                   # steps down to the ground
        z = F - 0.2 * (k + 1)
        b.box("deck", px + 0.3 * k, px + 0.3 * (k + 1), -2.3, -0.5, z - 0.05, z)
    # chimney through the ridge, toward the -Y end
    b.box("brick", -0.35, 0.35, -hy + 2.0, -hy + 2.7, E - 0.5, ridge + 1.1)
    b.box("stone", -0.42, 0.42, -hy + 1.93, -hy + 2.77, ridge + 1.1, ridge + 1.2)
    return b.finish("smelter_office")


def build_blower(o):
    b = kit.Builder()
    hx, hy, E, sink = 5.0, 10.0, 8.0, o.sink
    tan = math.tan(math.radians(26))
    b.box("flue_stone", -hx - 0.15, hx + 0.15, -hy - 0.15, hy + 0.15, -sink, 0.3)
    for s in (-1, 1):
        x0, x1 = sorted((s * hx, s * (hx - 0.45)))
        b.box("brick", x0, x1, -hy, hy, 0.3, E)
    gable_ends(b, "brick", hx, hy, E, tan, 0.3, t=0.45)
    ridge = gable_roof(b, "roof", hx, hy, E, tan, oh=0.5)
    # ventilator monitor along the ridge
    mw, mh = 1.4, 1.3
    mz = ridge - mw * tan
    for s in (-1, 1):
        x0, x1 = sorted((s * mw, s * (mw - 0.06)))
        b.box("rust_iron", x0, x1, -hy + 2.0, hy - 2.0, mz, mz + mh)
        xa, xb = sorted((s * mw, s * (mw + 0.03)))
        b.box("window_dark", xa, xb, -hy + 2.3, hy - 2.3, mz + mh * 0.45, mz + mh * 0.8)          # louvres
    for ey in (-hy + 2.0, hy - 2.0):
        b.box("rust_iron", -mw, mw, ey - 0.03, ey + 0.03, mz, mz + mh)
    b.prism("roof", [(-mw - 0.35, mz + mh - 0.1), (0, mz + mh + mw * 0.45), (mw + 0.35, mz + mh - 0.1)],
            (0, -hy + 1.8, 0), (0, hy - 1.8, 0))
    # tall windows down the front side (+X), brick piers between; dark panes, round-arched heads in soot brick
    for i in range(5):
        y = -hy + 2.0 + i * 4.0
        b.box("window_dark", hx + 0.01, hx + 0.05, y - 0.8, y + 0.8, 1.6, 6.0)
        b.box("soot", hx, hx + 0.08, y - 1.0, y + 1.0, 6.0, 6.5)
        b.box("stone", hx, hx + 0.1, y - 0.95, y + 0.95, 1.45, 1.6)
    for i in range(1, 5):                                                                # pilasters
        y = -hy + i * 4.0
        b.box("brick", hx, hx + 0.25, y - 0.35, y + 0.35, 0.3, E)
    # the +Y end: a wide door for the engines' parts, a window over it
    b.box("door", -1.6, 1.6, hy + 0.01, hy + 0.07, 0.3, 4.3)
    b.box("stone", -1.8, 1.8, hy, hy + 0.12, 4.3, 4.6)
    b.box("window_dark", -1.2, 1.2, hy + 0.01, hy + 0.05, 5.6, 7.6)
    # the boiler room: a lean-to along the back (-X), lower, iron roof
    lw, lh, lo = 6.0, 6.5, 4.6
    b.box("flue_stone", -hx - lw - 0.1, -hx, -hy - 0.1, hy + 0.1, -sink, 0.3)
    b.box("brick", -hx - lw, -hx - lw + 0.4, -hy, hy, 0.3, lo)
    for ey, d in ((-hy, 1), (hy, -1)):
        ya, yb = sorted((ey, ey + d * 0.4))
        b.prism("brick", [(-hx - lw, 0.3), (-hx, 0.3), (-hx, lh), (-hx - lw, lo)], (0, ya, 0), (0, yb, 0))
    b.prism("roof", [(-hx - lw - 0.4, lo - 0.4 * (lh - lo) / lw), (-hx + 0.05, lh + 0.05),
                     (-hx + 0.05, lh + 0.15), (-hx - lw - 0.4, lo - 0.4 * (lh - lo) / lw + 0.1)],
            (0, -hy - 0.3, 0), (0, hy + 0.3, 0))
    for y in (-6.0, -2.0, 2.0, 6.0):
        b.box("window_dark", -hx - lw - 0.05, -hx - lw - 0.01, y - 0.6, y + 0.6, 1.4, 3.6)
    b.box("door", -hx - lw - 0.07, -hx - lw - 0.01, -1.3 + 8.0, 1.3 + 8.0, 0.3, 3.4)      # coal door
    # the stack: riveted iron on a brick base, at the lean-to's -Y end
    sx, sy = -hx - lw / 2, -hy - 2.2
    b.box("stack_brick", sx - 1.3, sx + 1.3, sy - 1.3, sy + 1.3, -sink, 3.0)
    b.cylinder("iron", sx, sy, 3.0, 30.0, 0.75, seg=16)
    b.cylinder("iron", sx, sy, 29.4, 30.0, 0.9, seg=16)
    b.box("rust_iron", sx - 0.3, sx + 0.3, sy + 0.6, -hy + 0.1, 4.0, 4.8)                # breeching from the boilers
    return b.finish("smelter_blower")


def main():
    o = args()
    kit.reset_scene()
    objs = build_office(o) if o.kind == "office" else build_blower(o)
    print(f"OFFICE kind={o.kind}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        kit.preview(o.render, target=(0, 0, 4 if o.kind == "office" else 8), dist=30 if o.kind == "office" else 55,
                    azimuth=-50, elevation=20)


main()
