"""Four-wheel wooden mine car (a "mine tub"), any gauge.

  blender -b --factory-startup --python minecar.py -- --gauge 3ft --render out.png [--side side.png]

An American coal-mine car of the 1890s-1910s: a plank box with iron corner angles, straps
and a top band, an end door hung from a hinge rod on top (dumped end-first in a tipple),
two timber sills carrying pedestals and journal boxes outside 14 in plate wheels, and a
wooden bumper block at each end.

The game has no four-wheel car, so the car is a normal "Car" whose two "trucks" are each one
axle (a Truck definition with numberOfAxles 1): the axle model is ir-minecar-axle-<gauge>,
origin on the rail head under the axle, and the game sets the trucks at +-truckSeparation / 2.
The game raises a truckSeparation under 1 m to half the car's length, so the wheelbase is
1.0 m (39 in), which is a large mine car's (US cars ran about 30-42 in). The trucks turn a
little on curves; at 1 m that is under 2 degrees, invisible.

Couplers: the game draws its own knuckle couplers at couplerHeight. The bumper block carries a
plain drawbar pocket there. See the coupler note in NOTES.md.

Conventions as geom.py: 1 unit = 1 m, z up, +y front, x across; origin on the rail head
at the car's centre. The body model is drawn as it sits; nothing in it moves.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from geom import IN, Mesh, nut, preview, rivet, smooth, tube  # noqa: E402

GAUGES = {"600mm": 0.600, "2ft": 24 * IN, "2ft3in": 27 * IN, "2ft6in": 30 * IN, "800mm": 0.800,
          "3ft": 36 * IN, "metre": 1.0, "cape": 42 * IN, "sg": 56.5 * IN}

R = 7 * IN                     # 14 in wheels (tread radius)
WHEELBASE = 1.0                # the game's floor for truckSeparation; see above
Y_AX = WHEELBASE / 2
L_BOX = 2.10                   # over the box's end planks
HL = L_BOX / 2
Z_SILL0, Z_SILL1 = 0.27, 0.42  # timber sills (bottom, top)
Z_FLOOR = Z_SILL1 + 0.05       # top of the floor planks
Z_TOP = 1.08                   # top of the sides (iron band)
T_PLANK = 0.05                 # side and end planks
Z_COUPLER = 0.50               # about 20 in, at the floor line (the Porter's is 0.62)
BUMPER_OUT = 0.10              # bumper block past the end planks
HEAD = HL + BUMPER_OUT         # the bumper face, from the centre


def box_hw(g):
    """Half width over the side planks: 0.21 m outside the gauge each side, at least 0.50."""
    return max(0.50, g / 2 + 0.21)


def sill_x(g):
    """Centre of the timber sills: just outside the wheels' outer faces."""
    return g / 2 + 0.07 + 0.065


def inside(g):
    """The box's load space: (half width, half length, floor z, top z)."""
    hw = box_hw(g) - T_PLANK
    return hw, HL - T_PLANK, Z_FLOOR, Z_TOP


def make_materials():
    def mat(name, rgb, rough=0.5, metal=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return m
    return {
        "wood": mat("wood", (0.16, 0.12, 0.085), 0.85),      # weathered, coal-stained boards
        "iron": mat("iron", (0.035, 0.032, 0.03), 0.7),       # black-painted strap iron
        "wheel": mat("wheel", (0.04, 0.04, 0.04), 0.6),
        "tread": mat("tread", (0.38, 0.37, 0.36), 0.4, 1.0),
        "steel": mat("steel", (0.30, 0.30, 0.30), 0.55, 1.0),
        "rail": mat("rail", (0.3, 0.28, 0.26), 0.5, 0.8),
        "ties": mat("ties", (0.30, 0.12, 0.06), 0.8),
        "coal": mat("coal", (0.018, 0.018, 0.02), 0.6),
    }


# --- the box -----------------------------------------------------------------------------

def planks_along(m, x0, x1, y0, y1, z0, z1, n, gap=0.006):
    """n horizontal planks stacked from z0 to z1, each a box, with a small gap between."""
    h = (z1 - z0) / n
    for i in range(n):
        m.box("wood", x0, x1, y0, y1, z0 + i * h + (gap / 2 if i else 0), z0 + (i + 1) * h - gap / 2)


def box_body(m, g):
    hw = box_hw(g)
    t = T_PLANK
    zb = Z_FLOOR - 0.05                      # bottom of the side planks: flush with the floor's underside
    # floor planks, laid across
    n_floor = 12
    for i in range(n_floor):
        y0 = -HL + i * L_BOX / n_floor
        m.box("wood", -hw, hw, y0 + 0.003, y0 + L_BOX / n_floor - 0.003, Z_SILL1, Z_FLOOR)
    # sides: four planks each, running the length between the end planks' faces
    for s in (-1, 1):
        planks_along(m, s * (hw - t), s * hw, -HL, HL, zb, Z_TOP, 4)
    # ends: four planks across, between the sides. The front end is the door (hung from the top
    # rod, see door()); it stands a little proud so it reads as a separate panel
    planks_along(m, -(hw - t), hw - t, -HL, -HL + t, zb, Z_TOP, 4)
    planks_along(m, -(hw - t) + 0.01, hw - t - 0.01, HL - t, HL + 0.005, zb + 0.02, Z_TOP - 0.04, 4)
    # inside faces darker with coal dust would be texture work; the load hides the floor


def ironwork(m, g):
    hw = box_hw(g)
    zb = Z_FLOOR - 0.05
    a = 0.055                                  # corner angle legs
    ti = 0.008
    # corner angles, both legs, top to bottom
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * hw, sy * HL
            m.box("iron", min(x, x + sx * ti), max(x, x + sx * ti), min(y, y - sy * a), max(y, y - sy * a),
                  zb - 0.01, Z_TOP - 0.002)
            m.box("iron", min(x, x - sx * a), max(x, x - sx * a), min(y, y + sy * ti), max(y, y + sy * ti),
                  zb - 0.01, Z_TOP - 0.002)
            for zz in (zb + 0.08, (zb + Z_TOP) / 2, Z_TOP - 0.09):
                rivet(m, "iron", (x + sx * ti, y - sy * a / 2, zz), (sx, 0, 0), 0.009)
                rivet(m, "iron", (x - sx * a / 2, y + sy * ti, zz), (0, sy, 0), 0.009)
    # top band: a strap down the outside of the sides and the back end, and a flat cap over the
    # plank tops. The pieces only touch (no two faces share a plane where they overlap), or the
    # game z-fights them
    w, tb, tc = 0.06, 0.012, 0.006
    for s in (-1, 1):
        x0, x1 = sorted((s * hw, s * (hw + tb)))
        m.box("iron", x0, x1, -HL - tb, HL + tb, Z_TOP - w, Z_TOP)                  # side strap
        x0, x1 = sorted((s * (hw - T_PLANK), s * (hw + tb)))
        m.box("iron", x0, x1, -HL - tb, HL + tb, Z_TOP, Z_TOP + tc)                # side cap
    m.box("iron", -hw, hw, -HL - tb, -HL, Z_TOP - w, Z_TOP)                         # back strap
    m.box("iron", -(hw - T_PLANK), hw - T_PLANK, -HL - tb, -HL + T_PLANK, Z_TOP, Z_TOP + tc)   # back cap
    # side stakes: two vertical straps a side, carried down onto the sills
    for s in (-1, 1):
        x = s * hw
        for y in (-0.36, 0.36):
            m.box("iron", min(x, x + s * ti), max(x, x + s * ti), y - 0.03, y + 0.03, Z_SILL0 + 0.03, Z_TOP - w)
            for zz in (zb + 0.06, zb + 0.24, zb + 0.42):
                nut(m, "iron", (x + s * ti, y, zz), (s, 0, 0), r=0.012, h=0.01)
        # a low strap along the side at the floor line
        m.box("iron", min(x, x + s * ti), max(x, x + s * ti), -HL + 0.06, HL - 0.06, zb + 0.01, zb + 0.06)
    # rear end: two vertical straps
    for x in (-0.22, 0.22):
        m.box("iron", x - 0.03, x + 0.03, -HL - ti, -HL, zb, Z_TOP - w)


def door(m, g):
    """The front end is a door hung from a rod across the top: straps from the rod down the
    door, a latch bar across the bottom held by a hasp on each side."""
    hw = box_hw(g)
    y = HL + 0.005
    ti = 0.008
    zr = Z_TOP + 0.03
    # hinge rod across the top, in eyes on the corner angles
    m.cyl("steel", (0, y + 0.02, zr), "x", 0.016, 2 * hw + 0.08, seg=10)
    for s in (-1, 1):
        m.cyl("iron", (s * (hw + 0.03), y + 0.02, zr), "x", 0.03, 0.03, seg=10)
        x0, x1 = sorted((s * (hw + 0.012), s * (hw + 0.022)))     # outside the side strap
        m.box("iron", x0, x1, y - 0.02, y + 0.03, Z_TOP - 0.04, zr)
    # door straps: from the rod down the door, bent over the rod at the top
    for x in (-0.22, 0.22):
        m.box("iron", x - 0.03, x + 0.03, y, y + ti, Z_FLOOR - 0.02, Z_TOP + 0.01)
        tube(m, "iron", [(x, y + ti / 2, Z_TOP + 0.01), (x, y + 0.02, zr + 0.022), (x, y + 0.04, zr)], 0.012, seg=6)
        for zz in (Z_FLOOR + 0.10, Z_FLOOR + 0.30, Z_FLOOR + 0.50):
            rivet(m, "iron", (x, y + ti, zz), (0, 1, 0), 0.009)
    # latch bar across the bottom of the door, in a hasp each side
    zl = Z_COUPLER + 0.18                     # above the bumper block
    m.box("iron", -hw - 0.03, hw + 0.03, y + 0.01, y + 0.04, zl - 0.025, zl + 0.025)
    for s in (-1, 1):
        m.box("iron", s * hw - 0.02, s * hw + 0.02, y - 0.06, y + 0.055, zl - 0.04, zl - 0.025)
        m.box("iron", s * hw - 0.02, s * hw + 0.02, y + 0.04, y + 0.055, zl - 0.04, zl + 0.04)


def underframe(m, g):
    hw = box_hw(g)
    xs = sill_x(g)
    # two timber sills the length of the car, and two cross timbers at the ends under the floor
    for s in (-1, 1):
        m.box("wood", s * xs - 0.05, s * xs + 0.05, -HL, HL, Z_SILL0, Z_SILL1)
    for sy in (-1, 1):
        m.box("wood", -hw + 0.02, hw - 0.02, sy * (HL - 0.12) - 0.06, sy * (HL - 0.12) + 0.06, Z_SILL0 + 0.04, Z_SILL1)
    # bumper block (deadwood) at each end at coupler height, with an iron face plate and a
    # drawbar pocket; bolted through the end with two long bolts
    zc = Z_COUPLER
    for sy in (-1, 1):
        y0, y1 = sy * HL, sy * HEAD
        lo, hi = min(y0, y1), max(y0, y1)
        m.box("wood", -0.20, 0.20, lo, hi, zc - 0.13, zc + 0.13)
        face = sy * (HEAD + 0.012)
        m.box("iron", -0.21, 0.21, min(y1, face), max(y1, face), zc - 0.14, zc + 0.14)
        # pocket for the drawbar: a dark recess, the game's coupler shank sits in it
        m.box("iron", -0.07, 0.07, min(face, face + sy * 0.004), max(face, face + sy * 0.004), zc - 0.05, zc + 0.05)
        for x in (-0.14, 0.14):
            for zz in (zc - 0.08, zc + 0.08):
                nut(m, "iron", (x, face, zz), (0, sy, 0), r=0.016, h=0.012)
        # tie rods from the bumper back under the floor to the cross timber
        for x in (-0.12, 0.12):
            tube(m, "iron", [(x, sy * (HL + 0.02), zc - 0.13), (x, sy * (HL - 0.04), Z_SILL0 + 0.06),
                             (x, sy * (HL - 0.18), Z_SILL0 + 0.06)], 0.013, seg=6, caps=True)
    # end grab irons on the corner posts, for the brakeman
    for sy in (-1, 1):
        for s in (-1, 1):
            x, y = s * (hw - 0.09), sy * (HL + 0.004)
            tube(m, "iron", [(x, y, Z_TOP - 0.30), (x, y + sy * 0.06, Z_TOP - 0.28),
                             (x, y + sy * 0.06, Z_TOP - 0.12), (x, y, Z_TOP - 0.10)], 0.011, seg=6)


def pedestals(m, g):
    """Pedestal jaws on the sills either side of each axle (the boxes ride in them, in the
    axle model)."""
    xs = sill_x(g)
    for ya in (-Y_AX, Y_AX):
        for s in (-1, 1):
            x = s * xs
            for sy in (-1, 1):
                y = ya + sy * 0.085
                m.box("iron", x - 0.045, x + 0.045, y - 0.015, y + 0.015, R - 0.06, Z_SILL0)
            m.box("iron", x - 0.05, x + 0.05, ya - 0.11, ya + 0.11, Z_SILL0 - 0.012, Z_SILL0)
            # tie bar under the jaws
            m.box("iron", x - 0.02, x + 0.02, ya - 0.10, ya + 0.10, R - 0.075, R - 0.06)
            for sy in (-1, 1):
                nut(m, "iron", (x + s * 0.05, ya + sy * 0.085, Z_SILL0 + 0.07), (s, 0, 0), r=0.014, h=0.012)


# --- the axle (the game's "truck") ----------------------------------------------------------

def axle(m, g):
    """One wheelset at the origin's axle: plate wheels, axle, and the journal boxes. Drawn with
    the axle at (0, 0, R); the export splits off the turning part (the wheels and axle)."""
    xi = g / 2 - 0.03                          # back of the flange (porter.planes)
    w = 0.085                                  # wheel width over the tread
    for s in (-1, 1):
        prof = [(0.0, R - 0.03), (0.0, R + 0.018), (0.010, R + 0.021), (0.022, R + 0.003),
                (0.030, R), (w, R - 0.005), (w, R - 0.03)]
        m.lathe("tread", (s * xi, 0, R), "x", [(s * t, r) for t, r in prof], seg=32, cap=False)
        # the plate: dished, from the rim in to a heavy hub
        plate = [(0.006, R - 0.03), (0.03, R - 0.045), (0.05, 0.08), (0.075, 0.055), (0.085, 0.0)]
        m.lathe("wheel", (s * xi, 0, R), "x", [(s * t, r) for t, r in plate], seg=32, cap=False)
        back = [(0.0, R - 0.03), (0.0, 0.0)]
        m.lathe("wheel", (s * xi, 0, R), "x", [(s * t, r) for t, r in back], seg=32, cap=False)
        m.lathe("wheel", (s * xi, 0, R), "x", [(s * t, r) for t, r in
                ((-0.02, 0.0), (-0.02, 0.065), (0.0, 0.075), (0.09, 0.075), (0.10, 0.06), (0.10, 0.0))], seg=16)
    m.cyl("steel", (0, 0, R), "x", 0.04, 2 * xi, seg=12)
    # journals out to the boxes
    xs = sill_x(g)
    for s in (-1, 1):
        x0, x1 = xi + 0.09, xs + 0.02
        m.cyl("steel", (s * (x0 + x1) / 2, 0, R), "x", 0.03, x1 - x0, seg=10)


def journal_boxes(m, g):
    """The boxes ride in the pedestals; they don't turn."""
    xs = sill_x(g)
    for s in (-1, 1):
        x = s * xs
        m.box("iron", x - 0.055, x + 0.055, -0.07, 0.07, R - 0.065, R + 0.075)
        m.box("iron", x - 0.06, x + 0.06, -0.075, 0.075, R + 0.075, R + 0.09)
        # hinged lid on the outer face
        m.box("iron", x + s * 0.055 - 0.004, x + s * 0.055 + 0.004 if s > 0 else x + s * 0.055 + 0.004,
              -0.05, 0.05, R - 0.04, R + 0.06)
        m.cyl("iron", (x + s * 0.06, 0, R + 0.065), "y", 0.01, 0.08, seg=6)


# --- assembly ---------------------------------------------------------------------------

def build_body(gauge_name, mats, name="minecar"):
    g = GAUGES[gauge_name]
    m = Mesh()
    box_body(m, g)
    ironwork(m, g)
    door(m, g)
    underframe(m, g)
    pedestals(m, g)
    objs = m.finish(name, mats)
    smooth(objs)
    return objs


def build_axle(gauge_name, mats, name="axle"):
    """(wheels and axle objects, journal box objects), origin on the rail head under the axle."""
    g = GAUGES[gauge_name]
    m = Mesh()
    axle(m, g)
    turning = m.finish(name, mats)
    m = Mesh()
    journal_boxes(m, g)
    fixed = m.finish(name + "box", mats)
    smooth(turning + fixed)
    return turning, fixed


def coal_heap(m, g):
    """A preview of the load (the game draws its own heap from AggregateLoadModel)."""
    hw, hl, zf, zt = inside(g)
    m.box("coal", -hw + 0.01, hw - 0.01, -hl + 0.01, hl - 0.01, zf, zt - 0.05)
    m.prism("coal", [(-hw + 0.02, 0), (hw - 0.02, 0), (0.0, 0.16)], (0, 0, zt - 0.05),
            (1, 0, 0), (0, 0, 1), (0, 1, 0), hl - 0.12, hl - 0.12)


def rails(m, g):
    for s in (-1, 1):
        x = s * (g / 2 + 0.03)
        m.box("rail", x - 0.03, x + 0.03, -3, 3, -0.12, 0.0)
    for i in range(-5, 6):
        m.box("ties", -g / 2 - 0.4, g / 2 + 0.4, i * 0.6 - 0.09, i * 0.6 + 0.09, -0.26, -0.12)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--gauge", default="3ft", choices=sorted(GAUGES))
    p.add_argument("--render")
    p.add_argument("--side")
    p.add_argument("--end")
    p.add_argument("--loaded", action="store_true")
    p.add_argument("--cam", default="-130,16,5.2,0.0,0.6")
    p.add_argument("--tex", action="store_true", help="dress with the baked textures (texbake_minecar.py)")
    o = p.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    g = GAUGES[o.gauge]
    body = build_body(o.gauge, mats)
    axles = []
    for ya in (-Y_AX, Y_AX):
        turning, fixed = build_axle(o.gauge, mats)
        for ob in turning + fixed:
            ob.location.y = ya
        axles.append(turning + fixed)
    if o.tex:
        import texbake as TB
        import texbake_minecar as TBM
        TBM.apply_uvs(body, "body")
        for a in axles:
            TBM.apply_uvs(a, "axle")
        TB.PREFIX = "ir-minecar-"
        tex = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack", "Textures")
        TB.dress_materials({ob.data.materials[0] for ob in body + sum(axles, [])}, tex)
    m = Mesh()
    rails(m, g)
    if o.loaded:
        coal_heap(m, g)
    m.finish("extra", mats)
    if o.render:
        preview(o.render, view=tuple(float(v) for v in o.cam.split(",")), size=(1400, 1000),
                hdri="courtyard.exr" if o.tex else None)
    if o.side:
        preview(o.side, view=(-90, 2, 7, 0.0, 0.55), size=(1600, 800), lens=60)
    if o.end:
        preview(o.end, view=(180, 4, 6, 0, 0.6), size=(1000, 1000), lens=60)
    hw, hl, zf, zt = inside(g)
    print(f"box {2 * box_hw(g):.3f} x {L_BOX:.2f} m, inside {2 * hw * 2 * hl * (zt - zf):.2f} m3; "
          f"over bumpers {2 * HEAD:.2f} m")


if __name__ == "__main__":
    main()
