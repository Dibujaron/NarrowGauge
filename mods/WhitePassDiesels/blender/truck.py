"""GE C-C truck for the White Pass shovelnose, modelled from photos of 93 and
100 (side views): a deep cast side frame with V-shaped openings between the
axles, coil spring nests over the journal boxes, round journal box lids,
brake cylinders on the frame top, traction motors hung inside.

Truck space (Blender): X across, Y along the track, Z up; the origin is the
truck centre (the middle axle) at the rail head. The game puts both trucks
of a car in the same orientation, so the truck is symmetric along Y: the
diagram's 57" / 60 3/8" axle spacings become their mean each side.

Run:  blender -b --factory-startup --python truck.py -- --render out.png [--gauge 36]
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shovelnose as S  # noqa: E402

IN = S.IN
R = S.WHEEL_D / 2                              # 34" wheels
PITCH = (57 * IN + 60.375 * IN) / 2            # axle spacing, symmetric
AXLES = (-PITCH, 0.0, PITCH)
TOP = 0.98                                     # top of the side frame
LEN = PITCH + 0.62                             # half length of the side frame


def lathe(m, mat, x0, sign, profile, cy, cz, seg=32):
    """Solid of revolution about the X axis: profile is (offset along x from x0
    in direction sign, radius) pairs, closed at both ends."""
    rings = []
    for dx, r in profile:
        x = x0 + sign * dx
        rings.append([(x, cy + r * math.cos(2 * math.pi * k / seg), cz + r * math.sin(2 * math.pi * k / seg))
                      for k in range(seg)])
    m.loft(mat, rings)
    m.faces(mat, [rings[0][::-1], rings[-1]])


def wheelset(m, gauge):
    """Two wheels and the axle, centred on the axle (the game spins this about X)."""
    xb = gauge / 2 - 0.012                     # back of flange, about gauge/2 less flange-back clearance
    for s in (-1, 1):
        # from the flange back outward: flange, tread (coned), rim face, web, hub
        prof = [(0.000, R - 0.06), (0.000, R + 0.025), (0.012, R + 0.028), (0.028, R + 0.005),
                (0.034, R), (0.135, R - 0.005), (0.140, R - 0.05), (0.110, R - 0.07),
                (0.090, 0.17), (0.120, 0.11), (0.140, 0.10), (0.140, 0.075)]
        lathe(m, "wheel", s * xb - s * 0.02, s, prof, 0.0, 0.0)
    m.cyl("wheel", (0, 0, 0), "x", 0.085, 2 * xb + 0.30, seg=16)
    m.cyl("motor", (0, 0, 0), "x", 0.13, 2 * xb - 0.30, seg=16)     # gear case / axle sleeve


def beam(m, mat, x, a, b, w, d):
    """A straight bar in the side-frame plane (x) from (y, z) a to b."""
    ay, az = a
    by, bz = b
    ln = math.hypot(by - ay, bz - az)
    ny, nz = -(bz - az) / ln * w / 2, (by - ay) / ln * w / 2
    m.prism(mat, [(ay + ny, az + nz), (by + ny, bz + nz), (by - ny, bz - nz), (ay - ny, az - nz)],
            (x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), d / 2, d / 2)


def coil(m, mat, c, r, z0, z1, turns=4.5, wire=0.022, seg=8):
    pts = []
    n = int(turns * 16)
    for i in range(n + 1):
        t = i / n
        a = 2 * math.pi * turns * t
        pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z0 + (z1 - z0) * t))
    S.tube(m, mat, pts, wire, seg=seg)


RAIL_BOT = TOP - 0.17                           # underside of the upper frame rail
EQ_T = 0.17                                     # equalizer bar depth (vertical)
EQ_CREST = R + 0.17 + EQ_T / 2                  # centre line over the journal boxes
EQ_TROUGH = 0.30                                # centre line between the axles
EQ_END = PITCH + 0.36                           # where the bar ends beyond the outer axles


def eq_z(y):
    """Centre line of the equalizer: humps over each axle, dips between."""
    u = min(abs(y - a) for a in AXLES) / (PITCH / 2)       # 0 over an axle, 1 mid-bay
    v = min(max((u - 0.30) / 0.42, 0.0), 1.0)              # flat crest, S-bend, flat trough
    return EQ_CREST - (EQ_CREST - EQ_TROUGH) * (0.5 - 0.5 * math.cos(math.pi * v))


def side_frame(m, x, s):
    """One side (s = -1 left, +1 right): the straight upper frame rail, the
    wavy equalizer bar over the journal boxes (photo of 90), the coil spring
    nests standing in its dips, pedestal guides, brake cylinders."""
    d = 0.12
    # upper rail, its ends sloping down
    m.prism("frame", [(-LEN + 0.15, TOP), (LEN - 0.15, TOP), (LEN, TOP - 0.12), (LEN - 0.05, RAIL_BOT - 0.05),
                      (-LEN + 0.05, RAIL_BOT - 0.05), (-LEN, TOP - 0.12)],
            (x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), d / 2, d / 2)
    m.box("frame", x - d / 2 - 0.03, x + d / 2 + 0.03, -LEN + 0.15, LEN - 0.15, TOP - 0.03, TOP)   # top flange
    # cast web behind the bars and springs, down to the bar (wheels show below it)
    yw = LEN - 0.06
    low = [(y, eq_z(y) - EQ_T / 2 + 0.03) for y in
           [-yw + 2 * yw * k / 80 for k in range(81)]]
    m.prism("frame", [(-yw, RAIL_BOT + 0.02), (yw, RAIL_BOT + 0.02)] + low[::-1],
            (x - s * 0.025, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), 0.02, 0.02)
    # equalizer: a swept bar, outboard of the rail face
    xe = x + s * 0.05
    n = 120
    ys = [-EQ_END + 2 * EQ_END * k / n for k in range(n + 1)]
    top = [(y, eq_z(y) + EQ_T / 2) for y in ys]
    bot = [(y, eq_z(y) - EQ_T / 2) for y in ys]
    m.prism("frame", top + bot[::-1], (xe, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), 0.05, 0.05)
    for y in AXLES:
        # journal box under the crest, round lid, pedestal guides either side
        m.box("frame", x - 0.09, x + 0.09, y - 0.18, y + 0.18, R - 0.16, R + 0.17)
        m.cyl("frame", (x + s * 0.10, y, R), "x", 0.12, 0.04, seg=20)
        m.cyl("frame", (x + s * 0.125, y, R), "x", 0.09, 0.02, seg=20)
        for j in (-1, 1):
            m.box("frame", x - 0.05, x + 0.05, y + j * 0.18 - 0.04 * (j < 0), y + j * 0.18 + 0.04 * (j > 0),
                  R - 0.12, RAIL_BOT)
    for a, b in zip(AXLES, AXLES[1:]):
        mid = (a + b) / 2
        seat = eq_z(mid) + EQ_T / 2
        m.box("frame", xe - 0.08, xe + 0.08, mid - 0.16, mid + 0.16, seat, seat + 0.03)
        m.box("frame", xe - 0.08, xe + 0.08, mid - 0.16, mid + 0.16, RAIL_BOT - 0.03, RAIL_BOT)
        for j in (-1, 1):
            coil(m, "spring", (xe, mid + j * 0.08), 0.07, seat + 0.03, RAIL_BOT - 0.03, turns=5)
    for y in (-PITCH / 2, PITCH / 2):
        m.cyl("frame", (x + s * 0.02, y, TOP + 0.10), "y", 0.10, 0.30, seg=16)
        m.cyl("frame", (x + s * 0.02, y - math.copysign(0.17, y), TOP + 0.10), "y", 0.11, 0.03, seg=16)
        m.box("frame", x - 0.06, x + 0.06, y - 0.12, y + 0.12, TOP - 0.01, TOP + 0.03)


def brake_shoes(m, gauge):
    """Shoes on the tread, inboard face of each wheel pair (the game animates
    these toward the wheels when braking)."""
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
                    ring = []
                    for rr in (R + 0.012, R + 0.055):
                        ring.append((rr * math.cos(a) * e, rr * math.sin(a)))
                    rings.append(ring)
                pts = [p for p in [r[0] for r in rings]] + [p for p in [r[1] for r in rings][::-1]]
                m.prism("shoe", [(y + py, R + pz) for py, pz in pts],
                        (side * xb, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), 0.05, 0.05)


def bolster_and_motors(m, gauge, xf):
    """Bolster across the middle, transoms at the ends, traction motors hung
    between axle and transom (mostly hidden, seen past the wheels)."""
    m.box("frame", -xf, xf, -0.32, 0.32, TOP - 0.30, TOP - 0.06)          # bolster
    m.cyl("frame", (0, 0, TOP + 0.02), "z", 0.22, 0.08, seg=24)          # centre plate
    for e in (-1, 1):
        y = e * (PITCH + 0.36)
        m.box("frame", -xf, xf, y - 0.10, y + 0.10, TOP - 0.26, TOP - 0.06)  # end transom
    for i, y in enumerate(AXLES):
        k = -1 if i < 2 else 1                       # motors nose toward the bolster/transom
        cy = y + k * 0.34
        m.cyl("motor", (0, cy, R + 0.02), "x", 0.30, gauge - 0.26, seg=20)
        m.box("motor", -0.12, 0.12, cy + k * 0.20, cy + k * 0.36, R + 0.05, R + 0.25)   # nose suspension lug


def build(m, gauge, mats):
    xf = gauge / 2 + 0.20                          # side frames outboard of the wheels
    objs = []
    for s in (-1, 1):
        side_frame(m, s * xf, s)
    bolster_and_motors(m, gauge, xf)
    brake_shoes(m, gauge)
    return objs


def make_materials():
    mats = S.make_materials()

    def mat(name, rgb, rough, metal):
        mt = bpy.data.materials.new(name)
        mt.use_nodes = True
        b = mt.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return mt
    mats["frame"] = mat("frame", (0.05, 0.05, 0.05), 0.6, 0.2)
    mats["spring"] = mat("spring", (0.04, 0.04, 0.04), 0.5, 0.4)
    mats["wheel"] = mat("wheel", (0.12, 0.11, 0.10), 0.5, 0.6)
    mats["motor"] = mat("motor", (0.03, 0.03, 0.03), 0.6, 0.2)
    mats["shoe"] = mat("shoe", (0.10, 0.07, 0.05), 0.8, 0.3)
    return mats


GAUGES = {"sg": 56.5, "n3": 36.0, "cape": 42.0, "metre": 1000 / 25.4}
EXPORT = {"frame": "Truck", "spring": "Truck", "motor": "Truck", "shoe": "Truck", "wheel": "Wheels"}


def build_all(gauge, mats):
    """The truck's objects: frame parts, then wheelset{i}_* at each axle (the
    headless build groups those under a transform the game spins)."""
    m = S.Mesh()
    objs = build(m, gauge, mats)
    objs += m.finish("truck", mats)
    S.smooth(objs, deg=40)
    for i, y in enumerate(AXLES):
        wheelset(m, gauge)
        ws = m.finish(f"wheelset{i}", mats)
        S.smooth(ws, deg=40)
        for ob in ws:
            ob.location = (0, y, R)
        objs += ws
    return objs


def export(models):
    for key, inches in GAUGES.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = make_materials()
        objs = build_all(inches * IN, mats)
        for ob in objs:
            name = EXPORT[ob.data.materials[0].name]
            ob.data.materials[0] = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        S.export_fbx(os.path.join(models, f"wpy-ge-truck-{key}.fbx"), objs)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--gauge", type=float, default=36.0, help="track gauge, inches")
    p.add_argument("--cam", default="-120,12,7,0,0.6")
    p.add_argument("--export", help="pack dir: writes Models/wpy-ge-truck-{sg,n3,cape,metre}.fbx")
    o = p.parse_args(argv)
    if o.export:
        export(os.path.join(os.path.abspath(o.export), "Models"))
        return
    gauge = o.gauge * IN
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    m = S.Mesh()
    build_all(gauge, mats)
    for s in (-1, 1):
        x = s * (gauge / 2 + 0.03)
        m.box("steel", x - 0.03, x + 0.03, -4, 4, -0.12, 0.0)
    m.finish("rails", mats)
    if o.render:
        S.preview(o.render, view=tuple(float(v) for v in o.cam.split(",")))


if __name__ == "__main__":
    main()
