"""The 0-4-2 version of the Porter saddle tank (porter.py with set_arrangement("042")).

Porter's back-truck engines (catalogue p. 50-53, classes 2-B-R and 2-C-R) carry the frames back
past the firebox over a small radial truck, with the fuel (and a rear water tank) in a bunker
behind the cab. Here the saddle-tank engine keeps its front end, tank and cab unchanged; behind
the cab come an open gangway with a step down each side (the crew boards there and goes in by
the back doorway), the bunker over the truck, and the rear beam 1.25 m further back.

The truck is outside-framed after the No. 37 photograph (p. 50): journal boxes outside the
wheels in pedestals, a short leaf spring over each, a transom ahead of the wheels, and a radius
bar forward to its pin. The caption says it "has pivotal, lateral, and radial-bar motion": the
radius bar only steers and draws it; the engine's weight comes down through a centre bearing on
a bolster over the axle, which turns and slides sideways under a wide slide plate on the
engine's own cross-bolster. Load path: frame sills, body bolster, slide plate, centre bearing,
truck bolster, side frames, spring hangers, springs, saddle pins, journal boxes, axle. With the
bearing over the axle it sits on the game's pivot, so the two stay together on curves; the truck
shifts a few cm sideways under the plate there, as the real one did. The game swings it to the track about its axle (the wheelset transform
"trailing") and turns its wheels with the "Trailing" clip ("trailingwheels", inside it).

Coordinates as porter.py: X across, Y forward, Z up, metres; the bunker and gangway are body
parts (drawn high, lowered by DROP), the truck sits at true height about its axle.
"""
import math

import porter as P
from geom import nut, revolve, rivet, tube
import porter_details as D
from porter_ends import slab
import porter_coal

Z_BK = 1.86                       # bunker top, level with the cab's window sills
FLARE, FLARE_H = 0.07, 0.13       # coping flared out round the top
T = 0.012                         # sheet


def bunker_hw(gname):
    return P.CAB_HW[gname] - 0.03


def bunker_back():
    return P.Y_BEAM_R + 0.03


# --- body: deck, gangway, bunker -------------------------------------------------------

def gangway(m, gname):
    """Deck from the cab back to the rear beam, the gangway floor, steps and grab irons."""
    hw = P.CAB_HW[gname]
    zd0, zd1 = P.Z_FLOOR - 0.12, P.Z_FLOOR - 0.04
    m.box("body", -hw, hw, P.Y_BEAM_R, P.Y_CAB1 - 0.02, zd0, zd1)
    m.box("interior", -hw + 0.04, hw - 0.04, P.Y_BUNK0, P.Y_CAB1 - 0.02, zd1, P.Z_FLOOR)
    for x in D.spaced(-hw + 0.08, hw - 0.08, 0.10):                      # floor boards
        m.box("interior", x - 0.045, x + 0.045, P.Y_BUNK0 + 0.01, P.Y_CAB1 - 0.03, P.Z_FLOOR, P.Z_FLOOR + 0.008)
    # angle along the deck edges, and brackets down to the frames
    pl = P.planes(P.GAUGES[gname])
    for s in (-1, 1):
        x0, x1 = sorted((s * hw, s * (hw + 0.008)))
        m.box("body", x0, x1, P.Y_BEAM_R, P.Y_CAB1 - 0.02, zd0 - 0.03, zd1)
        for y in D.spaced(P.Y_BEAM_R + 0.06, P.Y_CAB1 - 0.08, 0.10):
            rivet(m, "body", (s * (hw + 0.008), y, zd0 - 0.01), (s, 0, 0), r=0.008)
        for y in (P.Y_CAB1 - 0.15, P.Y_BUNK0 - 0.35, P.Y_BEAM_R + 0.10):
            xa, xb = sorted((s * pl["frame_out"], s * (pl["frame_out"] + 0.02)))
            m.box("body", xa, xb, y - 0.05, y + 0.05, 0.74, zd0)
    # steps down each side of the gangway: two treads on hangers from the deck edge, standing
    # out from it like a stair, the lower one further
    y0, y1 = P.Y_BUNK0 + 0.05, P.Y_CAB1 - 0.06
    for s in (-1, 1):
        for zs, xout in ((P.Z_STEP, 0.24), (P.Z_STEP + 0.30, 0.12)):
            x0, x1 = sorted((s * (hw - 0.06), s * (hw + xout)))
            m.box("beam", x0, x1, y0, y1, zs, zs + 0.03)
            for xx in D.spaced(x0 + 0.03, x1 - 0.03, 0.06):
                m.box("steel", xx - 0.004, xx + 0.004, y0 + 0.01, y1 - 0.01, zs + 0.03, zs + 0.035)
        for yh in (y0 + 0.02, y1 - 0.02):
            # a hanger down each end, out to the lower tread's edge and up to the upper one
            xh, xl = s * (hw - 0.01), s * (hw + 0.23)
            m.box("body", xh - 0.012, xh + 0.012, yh - 0.012, yh + 0.012, P.Z_STEP + 0.30, zd0)
            tube(m, "body", [(xh, yh, P.Z_STEP + 0.30), (s * (hw + 0.11), yh, P.Z_STEP + 0.30),
                             (xl, yh, P.Z_STEP + 0.03), (xl, yh, P.Z_STEP - 0.01)], 0.012, seg=6)
            m.box("body", *sorted((s * (hw - 0.06), xl)), yh - 0.01, yh + 0.01, P.Z_STEP - 0.012, P.Z_STEP)
        # grab irons: up the cab's back corner and the bunker's front corner, either side of the steps
        xg = s * (hw + 0.06)
        for yg, ya in ((P.Y_CAB1 - 0.06, P.Y_CAB1 - 0.01), (P.Y_BUNK0 + 0.06, P.Y_BUNK0 + 0.01)):
            tube(m, "steel", [(s * (hw - 0.01), ya, P.Z_FLOOR + 0.12), (xg, yg, P.Z_FLOOR + 0.12),
                              (xg, yg, P.Z_FLOOR + 0.80), (s * (hw - 0.01), ya, P.Z_FLOOR + 0.80)], 0.012)


TANK_LEN = 0.34                   # the rear water tank's length, from the bunker back
COAL_DROP = 0.68                  # empty, the coal surface is this much lower (a layer on the floor)


def coal_load(m, gname):
    """The coal in the bunker ahead of the tank: the moving part "coalload" (porter_coal.py),
    edges just under the coping, heaped above it in the middle."""
    bw = bunker_hw(gname) - T - 0.002
    yf, yt = P.Y_BUNK0 - T - 0.002, bunker_back() + TANK_LEN + 0.002
    porter_coal.coal_load(m, -bw, bw, yt, yf, Z_BK - 0.10, Z_BK + 0.16, seed=42)


def bunker(m, gname):
    """The bunker over the truck: a rear water tank and the coal space ahead of it, a flared
    coping round the top, a coal gate in the front sheet, angle-iron corners."""
    bw = bunker_hw(gname)
    yf, yr = P.Y_BUNK0, bunker_back()
    z0 = P.Z_FLOOR - 0.04
    # sides and back: full height
    for s in (-1, 1):
        m.box("body", *sorted((s * (bw - T), s * bw)), yr, yf, z0, Z_BK)
    m.box("body", -bw, bw, yr, yr + T, z0, Z_BK)
    # front sheet with the coal gate (a shovelling hole with a sliding door half up)
    P.wall_y(m, "body", yf - T / 2, T, -bw, bw, z0, Z_BK, [(-0.20, 0.20, P.Z_FLOOR + 0.04, P.Z_FLOOR + 0.36)])
    m.box("body", -0.23, 0.23, yf, yf + 0.01, P.Z_FLOOR + 0.36, P.Z_FLOOR + 0.40)          # lintel
    for sx in (-1, 1):
        m.box("steel", *sorted((sx * 0.20, sx * 0.24)), yf + 0.005, yf + 0.02, P.Z_FLOOR + 0.04,
              P.Z_FLOOR + 0.62)                                                           # door guides
    m.box("body", -0.21, 0.21, yf + 0.008, yf + 0.016, P.Z_FLOOR + 0.24, P.Z_FLOOR + 0.58)  # the door
    m.box("steel", -0.06, 0.06, yf + 0.016, yf + 0.03, P.Z_FLOOR + 0.52, P.Z_FLOOR + 0.55)  # its handle
    m.box("coal", -0.20, 0.20, yf - 0.20, yf - 0.02, P.Z_FLOOR, P.Z_FLOOR + 0.12)           # coal at the gate
    # coping: the top sheets flare outward; a bead rolled round the edge
    for s in (-1, 1):
        slab(m, "body", (s * (bw - T / 2), (yf + yr) / 2, Z_BK),
             (s * (bw + FLARE - T / 2), (yf + yr) / 2, Z_BK + FLARE_H), (0, 1, 0), yf - yr + 2 * FLARE * 0.9, T)
    for ye, out in ((yf, 1), (yr, -1)):
        slab(m, "body", (0, ye - out * T / 2, Z_BK), (0, ye + out * (FLARE - T / 2), Z_BK + FLARE_H), (1, 0, 0),
             2 * (bw + FLARE * 0.9), T)
    ze = Z_BK + FLARE_H
    xe, yfe, yre = bw + FLARE, yf + FLARE, yr - FLARE
    tube(m, "body", [(-xe, yfe, ze), (xe, yfe, ze), (xe, yre, ze), (-xe, yre, ze), (-xe, yfe, ze)], 0.012, seg=6)
    # rear water tank: a closed top over the back of the bunker, a bulkhead, a filler hatch
    yt = yr + TANK_LEN
    m.box("body", -bw + T, bw - T, yr + T, yt, Z_BK - 0.08, Z_BK - 0.07)
    m.box("body", -bw + T, bw - T, yt - T, yt, z0, Z_BK - 0.07)
    yh = (yr + yt) / 2
    revolve(m, "body", (0, yh, Z_BK - 0.07), (0, 0, 1), [(0, 0.15), (0.06, 0.15), (0.06, 0.165), (0.08, 0.165),
                                                          (0.09, 0.0)], seg=24)
    m.cyl("steel", (0, yh - 0.14, Z_BK + 0.0), "x", 0.012, 0.12, seg=8)                   # hatch hinge
    for cy, cz in D.ring_points(0, yh, 0.165, 10):
        nut(m, "steel", (cy, cz, Z_BK - 0.065), (0, 0, 1), r=0.01, h=0.008)
    # (the coal heaped in the space ahead of the tank is the moving part, coal_load)
    # angle-iron corners and rivet rows: the vertical corners, along the foot, under the coping
    for sx in (-1, 1):
        for ye, out in ((yf, 1), (yr, -1)):
            m.box("body", *sorted((sx * bw, sx * (bw + 0.008))), *sorted((ye, ye - out * 0.06)), z0, Z_BK)
            m.box("body", *sorted((sx * (bw - 0.06), sx * (bw + 0.008))), *sorted((ye, ye + out * 0.008)), z0, Z_BK)
            for z in D.spaced(z0 + 0.05, Z_BK - 0.05, 0.09):
                rivet(m, "body", (sx * (bw + 0.008), ye - out * 0.03, z), (sx, 0, 0), r=0.009)
                rivet(m, "body", (sx * (bw - 0.03), ye + out * 0.008, z), (0, out, 0), r=0.009)
        for y in D.spaced(yr + 0.08, yf - 0.08, 0.09):
            for z in (z0 + 0.03, Z_BK - 0.03):
                rivet(m, "body", (sx * bw, y, z), (sx, 0, 0), r=0.009)
    for x in D.spaced(-bw + 0.08, bw - 0.08, 0.09, ref=2 * (bunker_hw("3ft") - 0.08)):
        for z in (z0 + 0.03, Z_BK - 0.03):
            rivet(m, "body", (x, yr, z), (0, -1, 0), r=0.009)
    # a lamp bracket and a pair of grab irons on the back, a step on the beam top under them
    for sx in (-1, 1):
        xg = sx * (bw - 0.12)
        tube(m, "steel", [(xg, yr, P.Z_FLOOR + 0.10), (xg, yr - 0.06, P.Z_FLOOR + 0.10),
                          (xg, yr - 0.06, Z_BK - 0.10), (xg, yr, Z_BK - 0.10)], 0.012)
    m.box("body", -0.06, 0.06, yr - 0.06, yr, Z_BK - 0.20, Z_BK - 0.17)


BEARING_Z = 0.345                 # truck centre bearing top, above the axle (true heights)


def body_bolster(m, gname):
    """The engine's cross-bolster between the frame sills over the trailing axle, and the slide
    plate under it that the truck's centre bearing carries (body heights)."""
    pl = P.planes(P.GAUGES[gname])
    xi = pl["frame_in"]
    y = P.Y_AXT
    zs = P.Z_SILL_042
    m.box("body", -xi, xi, y - 0.08, y + 0.08, zs, 0.78)
    for s in (-1, 1):                                       # gussets to the sills
        m.box("body", *sorted((s * (xi - 0.12), s * xi)), y - 0.11, y + 0.11, zs, zs + 0.03)
    zp = BEARING_Z + P.R_T + P.DROP                         # plate face, in body heights
    m.box("steel", -0.16, 0.16, y - 0.09, y + 0.09, zp, zs)
    for x in (-0.12, 0.12):
        for dy in (-0.06, 0.06):
            nut(m, "steel", (x, y + dy, zp), (0, 0, -1), r=0.012, h=0.01)


PIN_Y = 0.88                      # radius-bar pin, ahead of the truck axle (truck_planes space)


def pin_bracket(m, gname):
    """The radius bar's pin carried in a jaw under a cross-member between the frame sills: a
    drop casting from the cross-member, cheeks over and under the bar's eye (wide, as the eye
    swings sideways on curves) and a web ahead of it (body heights)."""
    pl = P.planes(P.GAUGES[gname])
    xi = pl["frame_in"]
    yp = P.Y_AXT + PIN_Y - 0.03                                  # pin centre
    zs = P.Z_SILL_042
    za = P.R_T + P.DROP                                          # axle height, body coordinates
    m.box("body", -xi, xi, yp - 0.07, yp + 0.07, zs, zs + 0.10)  # cross-member
    for s in (-1, 1):
        m.box("body", *sorted((s * (xi - 0.10), s * xi)), yp - 0.10, yp + 0.10, zs, zs + 0.025)
    ztop, zbot = za + 0.145, za + 0.025                          # cheek faces: over and under the eye
    m.box("body", -0.10, 0.10, yp - 0.05, yp + 0.08, ztop + 0.03, zs)          # drop casting
    m.box("body", -0.17, 0.17, yp - 0.09, yp + 0.08, ztop, ztop + 0.03)        # upper cheek
    m.box("body", -0.17, 0.17, yp - 0.09, yp + 0.08, zbot - 0.03, zbot)        # lower cheek
    m.box("body", -0.17, 0.17, yp + 0.05, yp + 0.08, zbot - 0.03, ztop + 0.03)  # web
    m.cyl("steel", (0, yp, ztop + 0.04), "z", 0.03, 0.02, seg=10)              # pin head
    nut(m, "steel", (0, yp, zbot - 0.03), (0, 0, -1), r=0.025, h=0.02)


def body_parts(m, gname):
    gangway(m, gname)
    pin_bracket(m, gname)
    bunker(m, gname)
    body_bolster(m, gname)


# --- the truck (its own pivot space: origin on the axle centre) -----------------------------

def truck_planes(gauge):
    xo = P.planes(gauge)["wheel_out"]
    return xo + 0.03, xo + 0.13                      # journal box, inner and outer face


def trailing_truck(m, gauge):
    """Truck frame for the radial trailing axle: outside journal boxes in pedestals, a leaf spring
    over each, the side frames, a transom ahead of the wheels and the radius bar to its pin."""
    xb0, xb1 = truck_planes(gauge)
    xm = (xb0 + xb1) / 2
    for s in (-1, 1):
        def bx(mat, a0, a1, y0, y1, z0, z1):
            m.box(mat, *sorted((s * a0, s * a1)), y0, y1, z0, z1)
        bx("body", xb0, xb1, -0.09, 0.09, -0.09, 0.11)                                 # journal box
        bx("body", xb1, xb1 + 0.012, -0.07, 0.07, -0.06, 0.08)                         # lid
        for dy in (-0.05, 0.05):
            nut(m, "steel", (s * (xb1 + 0.012), dy, 0.065), (s, 0, 0), r=0.009, h=0.007)
        for yy in (-0.115, 0.115):                                                     # pedestal legs
            bx("body", xb0 + 0.01, xb1 - 0.01, yy - 0.025, yy + 0.025, -0.13, 0.15)
        bx("body", xb0 + 0.01, xb1 - 0.01, -0.14, 0.14, -0.15, -0.12)                  # pedestal binder
        bx("body", xb0, xb1, -0.34, 0.44, 0.15, 0.20)                                  # side frame
        # spring on the frame, hangers down to the frame at each end
        zb = D.leaf_spring(m, s * xm, 0.0, 0.30, length=0.42, leaves=5, camber=0.03, t=0.01, w=0.05)
        bx("steel", xm - 0.01, xm + 0.01, -0.01, 0.01, 0.20, zb)
        for e in (-1, 1):
            bx("steel", xm - 0.025, xm + 0.025, e * 0.21 - 0.01, e * 0.21 + 0.01, 0.20, 0.30)
        for y in (-0.30, 0.40):
            nut(m, "steel", (s * xb1, y, 0.175), (s, 0, 0), r=0.011, h=0.008)
    # bolster across over the axle, just clear of the wheel tops, on knees from the side frames;
    # the centre bearing on it carries the engine (body_bolster)
    zb0, zb1 = 0.25, 0.32
    m.box("body", -xb0, xb0, -0.08, 0.08, zb0, zb1)
    for s in (-1, 1):
        m.box("body", *sorted((s * (xb0 - 0.025), s * xb1)), -0.10, 0.10, 0.20, zb1)     # knee onto the frame
        for dy in (-0.06, 0.06):
            nut(m, "steel", (s * xb1, dy, 0.27), (s, 0, 0), r=0.011, h=0.008)
    revolve(m, "body", (0, 0, zb1), (0, 0, 1), [(0, 0.11), (0.012, 0.11), (0.012, 0.085), (0.015, 0.085),
                                                (0.015, 0.0)], seg=24)            # centre casting
    m.cyl("steel", (0, 0, (zb1 + 0.015 + BEARING_Z) / 2), "z", 0.075,
          BEARING_Z - zb1 - 0.015, seg=24)                                      # the bearing
    m.cyl("steel", (0, 0, BEARING_Z + 0.02), "z", 0.02, 0.06, seg=10)           # king pin up into the plate's slot
    # transom across ahead of the wheels, under the engine's frames; radius bars to the pin
    yt = 0.42
    m.box("body", -xb1, xb1, yt - 0.04, yt + 0.04, 0.05, 0.13)
    for s in (-1, 1):
        m.box("body", *sorted((s * xb0, s * xb1)), yt - 0.04, yt + 0.04, 0.05, 0.20)
    ypin = PIN_Y
    for s in (-1, 1):
        tube(m, "body", [(s * (xb0 - 0.02), yt + 0.03, 0.09), (s * 0.05, ypin - 0.06, 0.09)], 0.02, seg=8)
    m.box("body", -0.07, 0.07, ypin - 0.08, ypin + 0.02, 0.06, 0.12)                   # pin eye
    m.cyl("steel", (0, ypin - 0.03, 0.09), "z", 0.025, 0.10, seg=10)                    # the pin


def trailing_wheelset(m, gauge):
    """Two 16 in spoked wheels and their axle, axle along X at the origin."""
    p = P.planes(gauge)
    xi, xo = p["wheel_in"], p["wheel_out"]
    r = P.R_T
    xb0, _ = truck_planes(gauge)
    for s in (-1, 1):
        prof = [(0.0, r - 0.04), (0.0, r + 0.022), (0.012, r + 0.025), (0.026, r + 0.004),
                (0.035, r), (xo - xi, r - 0.005), (xo - xi, r - 0.04), (0.0, r - 0.04)]
        m.lathe("tyre", (s * xi, 0, 0), "x", [(s * t, rr) for t, rr in prof], seg=36, cap=False)
        rim = [(0.012, r - 0.04), (0.012, r - 0.058), (0.08, r - 0.058), (0.088, r - 0.04), (0.012, r - 0.04)]
        m.lathe("wheel", (s * xi, 0, 0), "x", [(s * t, rr) for t, rr in rim], seg=36, cap=False)
        m.lathe("wheel", (s * xi, 0, 0), "x", [(s * t, rr) for t, rr in
                ((0.0, 0.0), (0.0, 0.07), (0.02, 0.075), (0.08, 0.075), (0.10, 0.06), (0.10, 0.0))], seg=20)
        xm = s * (xi + 0.05)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            ca, sa = math.cos(a), math.sin(a)
            r0, r1, w0, w1 = 0.065, r - 0.056, 0.02, 0.015
            pts = [(r0 * ca - w0 * sa, r0 * sa + w0 * ca), (r1 * ca - w1 * sa, r1 * sa + w1 * ca),
                   (r1 * ca + w1 * sa, r1 * sa - w1 * ca), (r0 * ca + w0 * sa, r0 * sa - w0 * ca)]
            m.xprism("wheel", pts, xm - 0.018, xm + 0.018)
        # journal out to the box, and a collar
        m.cyl("steel", (s * (xo + xb0) / 2 + s * 0.02, 0, 0), "x", 0.045, xb0 - xo + 0.06, seg=12)
    m.cyl("steel", (0, 0, 0), "x", 0.05, 2 * xi + 0.02, seg=14)
