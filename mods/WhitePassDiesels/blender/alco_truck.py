"""Alco/MLW cast C-C truck for the DL-535E, modelled from the close crop of D&S
107's trucks (L.R. Myers, 2022): a one-piece cast side frame, its top member
level, its lower member sagging between the axles where the coil spring
nests stand, rising over each journal box; round journal box lids; brake
cylinders on the frame top; traction motors hung inside.

Truck space as truck.py: X across, Y along the track, Z up, origin at the
middle axle on the rail head, symmetric along Y. 40" wheels, axles 5'-3"
apart (dl535e.py).

Run:  blender -b --factory-startup --python alco_truck.py -- --render out.png [--gauge 36]
"""
import argparse
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dl535e as D  # noqa: E402
import shovelnose as S  # noqa: E402
import truck as T  # noqa: E402  (lathe, coil, make_materials)

IN = D.IN
R = D.WHEEL_D / 2
PITCH = D.PITCH
AXLES = (-PITCH, 0.0, PITCH)
TOP = 1.00                       # top of the side frame
LEN = PITCH + 0.55               # half length of the side frame
UPPER_BOT = TOP - 0.16           # underside of the top member
LOW_T = 0.13                     # depth of the lower member
LOW_CREST = R + 0.10             # lower member's centre line where it meets the journal boxes
LOW_SAG = 0.36                   # its centre line mid-bay, under the springs


def low_z(y):
    """Centre line of the lower member: up over each axle, sagging between."""
    u = min(abs(y - a) for a in AXLES) / (PITCH / 2)
    v = min(max((u - 0.38) / 0.45, 0.0), 1.0)
    return LOW_CREST - (LOW_CREST - LOW_SAG) * (0.5 - 0.5 * math.cos(math.pi * v))


def wheelset(m, gauge):
    xb = gauge / 2 - 0.012
    for s in (-1, 1):
        prof = [(0.000, R - 0.06), (0.000, R + 0.025), (0.012, R + 0.028), (0.028, R + 0.005),
                (0.034, R), (0.135, R - 0.005), (0.140, R - 0.05), (0.110, R - 0.07),
                (0.090, 0.19), (0.120, 0.12), (0.140, 0.11), (0.140, 0.08)]
        T.lathe(m, "wheel", s * xb - s * 0.02, s, prof, 0.0, 0.0)
    m.cyl("wheel", (0, 0, 0), "x", 0.09, 2 * xb + 0.30, seg=16)
    m.cyl("motor", (0, 0, 0), "x", 0.14, max(2 * xb - 0.30, 0.2), seg=16)


def side_frame(m, x, s):
    d = 0.12
    # top member, ends sloping down
    m.prism("frame", [(-LEN + 0.18, TOP), (LEN - 0.18, TOP), (LEN, TOP - 0.10), (LEN, UPPER_BOT - 0.06),
                      (-LEN, UPPER_BOT - 0.06), (-LEN, TOP - 0.10)],
            (x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), d / 2, d / 2)
    m.box("frame", x - d / 2 - 0.025, x + d / 2 + 0.025, -LEN + 0.18, LEN - 0.18, TOP - 0.03, TOP)   # top flange
    # lower member: one swept casting, from end to end
    n = 120
    ye = LEN - 0.05
    ys = [-ye + 2 * ye * k / n for k in range(n + 1)]
    top = [(y, low_z(y) + LOW_T / 2) for y in ys]
    bot = [(y, low_z(y) - LOW_T / 2) for y in ys]
    m.prism("frame", top + bot[::-1], (x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), d / 2 + 0.01, d / 2 + 0.01)
    # its bottom flange, wider, following the sag
    flange = [(y, low_z(y) - LOW_T / 2) for y in ys]
    m.prism("frame", [(y, z) for y, z in flange] + [(y, z - 0.025) for y, z in flange[::-1]],
            (x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), d / 2 + 0.03, d / 2 + 0.03)
    # ends: the casting closes down from the top member to the lower member
    for e in (-1, 1):
        y0, y1 = sorted((e * (LEN - 0.20), e * (LEN - 0.02)))
        m.box("frame", x - d / 2 - 0.006, x + d / 2 + 0.006, y0, y1, low_z(e * ye) - LOW_T / 2, TOP - 0.10)
    for y in AXLES:
        # pedestal: the casting round the journal box, top member down to the lower
        for j in (-1, 1):
            ya, yb = sorted((y + j * 0.17, y + j * 0.25))
            m.box("frame", x - d / 2 - 0.014, x + d / 2 + 0.014, ya, yb, R - 0.05, UPPER_BOT - 0.004)
        # journal box and its round lid
        m.box("frame", x - 0.09, x + 0.09, y - 0.17, y + 0.17, R - 0.15, R + 0.16)
        m.cyl("frame", (x + s * 0.10, y, R), "x", 0.125, 0.04, seg=24)
        m.cyl("frame", (x + s * 0.125, y, R), "x", 0.095, 0.02, seg=24)
        for k in range(6):                                   # lid bolts
            a = 2 * math.pi * k / 6
            m.cyl("frame", (x + s * 0.13, y + 0.105 * math.cos(a), R + 0.105 * math.sin(a)), "x", 0.012, 0.02, seg=6)
    for a, b in zip(AXLES, AXLES[1:]):
        mid = (a + b) / 2
        seat = low_z(mid) + LOW_T / 2
        # spring seat and cap, two coil nests between them
        m.box("frame", x - 0.085, x + 0.085, mid - 0.19, mid + 0.19, seat, seat + 0.03)
        m.box("frame", x - 0.085, x + 0.085, mid - 0.19, mid + 0.19, UPPER_BOT - 0.03, UPPER_BOT)
        for j in (-1, 1):
            T.coil(m, "spring", (x + s * 0.01, mid + j * 0.095), 0.075, seat + 0.03, UPPER_BOT - 0.03, turns=5)
        # lightening hole in the web above the springs is open: the springs show
    # brake cylinders on the frame top, over each bay
    for y in (-PITCH / 2, PITCH / 2):
        m.cyl("frame", (x + s * 0.02, y, TOP + 0.10), "y", 0.10, 0.30, seg=16)
        m.cyl("frame", (x + s * 0.02, y - math.copysign(0.17, y), TOP + 0.10), "y", 0.11, 0.03, seg=16)
        m.box("frame", x - 0.06, x + 0.06, y - 0.12, y + 0.12, TOP - 0.01, TOP + 0.03)


def brake_shoes(m, gauge):
    xb = gauge / 2 + 0.06
    for y in AXLES:
        for side in (-1, 1):
            for e in (-1, 1):
                if y + e * R > LEN - 0.1:
                    continue
                a0, a1 = math.radians(-25), math.radians(25)
                rings = []
                for k in range(5):
                    a = a0 + (a1 - a0) * k / 4
                    rings.append([(rr * math.cos(a) * e, rr * math.sin(a)) for rr in (R + 0.012, R + 0.055)])
                pts = [r[0] for r in rings] + [r[1] for r in rings][::-1]
                m.prism("shoe", [(y + py, R + pz) for py, pz in pts],
                        (side * xb, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), 0.05, 0.05)


def bolster_and_motors(m, gauge, xf):
    m.box("frame", -xf, xf, -0.32, 0.32, TOP - 0.30, TOP - 0.06)          # bolster
    m.cyl("frame", (0, 0, TOP + 0.02), "z", 0.22, 0.08, seg=24)          # centre plate
    for e in (-1, 1):
        y = e * (LEN - 0.12)
        m.box("frame", -xf, xf, y - 0.10, y + 0.10, TOP - 0.26, TOP - 0.06)  # end transom
    for i, y in enumerate(AXLES):
        k = -1 if i < 2 else 1
        cy = y + k * 0.36
        m.cyl("motor", (0, cy, R + 0.02), "x", 0.31, max(gauge - 0.26, 0.4), seg=20)
        m.box("motor", -0.12, 0.12, cy + k * 0.20, cy + k * 0.36, R + 0.05, R + 0.25)


def build_all(gauge, mats):
    xf = gauge / 2 + 0.20
    m = S.Mesh()
    for s in (-1, 1):
        side_frame(m, s * xf, s)
    bolster_and_motors(m, gauge, xf)
    brake_shoes(m, gauge)
    objs = m.finish("truck", mats)
    S.smooth(objs, deg=40)
    for i, y in enumerate(AXLES):
        wheelset(m, gauge)
        ws = m.finish(f"wheelset{i}", mats)
        S.smooth(ws, deg=40)
        for ob in ws:
            ob.location = (0, y, R)
        objs += ws
    return objs


GAUGES = {"sg": 56.5, "n3": 36.0, "cape": 42.0, "metre": 1000 / 25.4}


def export(models):
    for key, inches in GAUGES.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = T.make_materials()
        objs = build_all(inches * IN, mats)
        for ob in objs:
            name = T.EXPORT[ob.data.materials[0].name]
            ob.data.materials[0] = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        S.export_fbx(os.path.join(models, f"wpy-alco-truck-{key}.fbx"), objs)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--gauge", type=float, default=36.0)
    p.add_argument("--cam", default="-120,12,7,0,0.6")
    p.add_argument("--export")
    o = p.parse_args(argv)
    if o.export:
        export(os.path.join(os.path.abspath(o.export), "Models"))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = T.make_materials()
    m = S.Mesh()
    build_all(o.gauge * IN, mats)
    for s in (-1, 1):
        x = s * (o.gauge * IN / 2 + 0.03)
        m.box("steel", x - 0.03, x + 0.03, -4, 4, -0.12, 0.0)
    m.finish("rails", mats)
    if o.render:
        S.preview(o.render, view=tuple(float(v) for v in o.cam.split(",")))


if __name__ == "__main__":
    main()
