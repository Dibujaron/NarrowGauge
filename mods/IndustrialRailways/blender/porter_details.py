"""Detail parts for the Porter-type saddle tank (porter.py): rivets and bolts, springs and brake
gear, plumbing, the air pump, the cab fittings and the crew's controls.

Everything here reads its positions from porter.py's numbers, so it follows the gauge and the
proportions there. Coordinates as in porter.py: X across, Y forward, Z up, metres.
"""
import math

from mathutils import Vector

import porter as P
from geom import bar, handwheel, nut, revolve, rivet, tube
import porter_coal


# --- helpers ---------------------------------------------------------------------

def spaced(a, b, step, ref=None):
    """Points from a to b (scalars) at about step apart, ends included. With ref (the same span
    on 3 ft gauge) the count is ref's, so a row across the engine has as many items on every
    gauge: the gauges share one UV layout (texbake.py) and need the same topology."""
    n = max(1, round(abs(b - a if ref is None else ref) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def ring_points(cy, cz, r, n, a0=0.0, a1=2 * math.pi, closed=True):
    k = n if closed else n - 1
    return [(cy + r * math.cos(a0 + (a1 - a0) * i / k), cz + r * math.sin(a0 + (a1 - a0) * i / k))
            for i in range(n)]


def leaf_spring(m, x, yc, z_top, length=0.56, leaves=7, camber=0.045, t=0.011, w=0.06):
    """An overhung leaf spring centred at (x, yc): longest leaf on top, ends rising by camber,
    a buckle at the bottom centre, hangers at the ends."""
    for i in range(leaves):
        half = length / 2 - i * (length / 2 - 0.06) / leaves
        zt = z_top - i * t
        top, bot = [], []
        for k in range(13):
            y = -half + 2 * half * k / 12
            z = zt + camber * (y / (length / 2)) ** 2 - camber
            top.append((yc + y, z))
            bot.append((yc + y, z - t))
        m.xprism("steel", top + bot[::-1], x - w / 2, x + w / 2)
    zb = z_top - leaves * t
    m.box("body", x - w / 2 - 0.01, x + w / 2 + 0.01, yc - 0.05, yc + 0.05, zb - 0.06, z_top - t * 2)  # buckle
    return zb - 0.06


# --- smokebox, tank, dome, stack -----------------------------------------------

def smokebox_details(m):
    r = P.R_SMOKEBOX + 0.003
    for y in (P.Y_SB1 - 0.045, P.Y_SB0 + 0.04):
        for cy, cz in ring_points(0, P.ZB, r, 40):
            rivet(m, "body", (cy, y, cz), (cy, 0, cz - P.ZB))
    # door dogs round the rim, hinge lugs on the right
    for cy, cz in ring_points(0, P.ZB, 0.40, 8, a0=math.pi / 8):
        nut(m, "steel", (cy, P.Y_SB1 + 0.035, cz), (0, 1, 0), r=0.022)
    for dz in (0.14, -0.14):
        m.box("body", 0.37, 0.45, P.Y_SB1 - 0.01, P.Y_SB1 + 0.07, P.ZB + dz - 0.03, P.ZB + dz + 0.03)
        m.cyl("steel", (0.43, P.Y_SB1 + 0.05, P.ZB + dz), "z", 0.018, 0.09, seg=8)
    # grab irons on the smokebox front
    for s in (-1, 1):
        x = s * 0.30
        y0, y1 = P.Y_SB1 + 0.02, P.Y_SB1 + 0.09
        tube(m, "steel", [(x, y0, P.ZB - 0.25), (x, y1, P.ZB - 0.25), (x, y1, P.ZB + 0.05),
                          (x, y0, P.ZB + 0.05)], 0.011)


def tank_seam_points(front, step=0.07, inset=0.035):
    """Rivet positions and normals along a tank end seam (sides and arch, not the bottom)."""
    sec = P.tank_section(0.0, n_arc=72)
    sec = sec[:-2]                                       # drop the flat bottom
    pts = []
    acc = step
    for (x0, z0), (x1, z1) in zip(sec, sec[1:]):
        seg = math.hypot(x1 - x0, z1 - z0)
        while acc <= seg:
            f = acc / seg
            x, z = x0 + (x1 - x0) * f, z0 + (z1 - z0) * f
            y = P.tank_end(z, front) + (-inset if front else inset)
            n = (x, 0, z - P.ZB) if z > P.ZB else (math.copysign(1, x), 0, 0)
            pts.append(((x * (1 + 0.004 / P.R_TANK), y, z), n))
            acc += step
        acc -= seg
    return pts


def tank_details(m):
    for front in (True, False):
        for p, n in tank_seam_points(front):
            rivet(m, "body", p, n)
    # a girth seam round the middle, and the bottom angles
    ym = (P.Y_TANK0 + P.Y_TANK1) / 2
    for p, n in [((x * 1.006, ym, z), (x, 0, z - P.ZB) if z > P.ZB else (math.copysign(1, x), 0, 0))
                 for x, z in P.tank_section(0.0, n_arc=40)[1:-3:2]]:
        rivet(m, "body", p, n)
    for s in (-1, 1):
        x = s * (P.R_TANK + 0.017)
        for y in spaced(P.Y_TANK0 + P.TANK_BULGE + 0.04, P.Y_TANK1 - P.TANK_BULGE - 0.04, 0.075):
            rivet(m, "body", (x, y, P.Z_TANK_BOT + 0.02), (s, 0, 0), r=0.009)
        # handrail stanchions (the rail itself is in porter.steps_and_rails)
        zr = P.ZB + 0.12
        for y in spaced(P.Y_TANK0 + 0.06, P.Y_TANK1 - 0.08, 0.42)[1:-1]:
            tube(m, "steel", [(s * (P.R_TANK - 0.01), y, zr), (s * (P.R_TANK + 0.07), y, zr)], 0.008, seg=6)
            revolve(m, "steel", (s * (P.R_TANK + 0.07), y, zr), (s, 0, 0),
                    [(-0.02, 0.0), (-0.015, 0.018), (0.015, 0.018), (0.02, 0.0)], seg=8)
    # filler lid: hinge at the back, handle at the front
    zl = P.Z_TANK_TOP + 0.10
    yf = P.Y_FILLER
    m.box("body", -0.06, 0.06, yf - 0.24, yf - 0.18, zl - 0.04, zl)
    m.cyl("steel", (0, yf - 0.21, zl - 0.01), "x", 0.015, 0.16, seg=8)
    tube(m, "steel", [(-0.05, yf + 0.12, zl - 0.01), (-0.05, yf + 0.16, zl + 0.03),
                      (0.05, yf + 0.16, zl + 0.03), (0.05, yf + 0.12, zl - 0.01)], 0.008, seg=6)
    for cy, cz in ring_points(0, yf, 0.19, 12):
        nut(m, "steel", (cy, cz, P.Z_TANK_TOP + 0.05), (0, 0, 1), r=0.012, h=0.01)
    # tank vent at the rear of the top
    yv = P.Y_TANK0 + P.TANK_BULGE + 0.12
    revolve(m, "body", (0.22, yv, P.ZB + math.sqrt(P.R_TANK ** 2 - 0.22 ** 2) - 0.02), (0, 0, 1),
            [(0, 0.025), (0.10, 0.025), (0.10, 0.05), (0.13, 0.05), (0.15, 0.0)], seg=10)


def dome_stack_details(m):
    # dome: rivets round the base flange, a band below the cap
    for cy, cz in ring_points(0, P.Y_DOME, 0.265, 20):
        rivet(m, "body", (cy, cz, P.Z_TANK_TOP + 0.012), (cy * 0.5, (cz - P.Y_DOME) * 0.5, 0.9))
    m.lathe("steel", (0, P.Y_DOME, 0), "z", [(P.Z_TANK_TOP + 0.33, 0.207), (P.Z_TANK_TOP + 0.36, 0.211),
                                             (P.Z_TANK_TOP + 0.37, 0.207)], seg=32, cap=False)
    # whistle-like steam turret on the dome's back with a valve to the cab (blower, injectors)
    yt = P.Y_DOME - 0.20
    zt = P.Z_TANK_TOP + 0.15
    revolve(m, "brass", (0, yt, zt), (0, -1, 0), [(0, 0.04), (0.10, 0.04), (0.10, 0.0)], seg=10)
    for s in (-1, 1):
        revolve(m, "brass", (s * 0.03, yt - 0.06, zt), (s, 0, 0), [(0, 0.022), (0.08, 0.022), (0.08, 0)], seg=8)
    # stack base nuts
    for cy, cz in ring_points(0, P.Y_STACK, 0.225, 10):
        nut(m, "steel", (cy, cz, P.Z_STACK0 + 0.012), (cy * 0.4, (cz - P.Y_STACK) * 0.4, 1), r=0.016)


# --- cylinders, frames, springs, brakes ------------------------------------------------

def cylinder_details(m, g, pl):
    xc = pl["cyl"]
    rc = P.BORE / 2 + 0.06
    for s in (-1, 1):
        x = s * xc
        # head bolts front and back
        for y, ny in ((P.Y_CYL1 + 0.006, 1), (P.Y_CYL0 - 0.006, -1)):
            for cy, cz in ring_points(x, P.Z_CYL, rc + 0.007, 10, a0=0.3):
                nut(m, "steel", (cy, y, cz), (0, ny, 0), r=0.014, h=0.012)
        # lagging bands
        for f in (0.33, 0.66):
            m.cyl("steel", (x, P.Y_CYL0 + (P.Y_CYL1 - P.Y_CYL0) * f, P.Z_CYL), "y", rc + 0.004, 0.025, seg=24)
        # steam-chest lid bolts
        zl = P.Z_CYL + rc + 0.20
        for y in spaced(P.Y_CYL0 + 0.06, P.Y_CYL1 - 0.06, 0.07):
            for dx in (-0.095, 0.095):
                nut(m, "steel", (x + dx, y, zl), (0, 0, 1), r=0.012, h=0.01)
        # cylinder cocks at each end of the bore, drain pipes forward, and the cock rod
        zcock = P.Z_CYL - rc - 0.02
        for y in (P.Y_CYL0 + 0.05, P.Y_CYL1 - 0.05):
            revolve(m, "brass", (x, y, zcock + 0.02), (0, 0, -1), [(0, 0.02), (0.05, 0.018), (0.05, 0.0)], seg=8)
            m.box("brass", x - 0.012, x + 0.012, y - 0.035, y + 0.035, zcock - 0.04, zcock - 0.015)
            tube(m, "body", [(x, y + 0.02, zcock - 0.05), (x, y + 0.08, zcock - 0.10),
                             (x + s * 0.02, P.Y_CYL1 + 0.10, 0.24)], 0.012, seg=6)
        tube(m, "steel", [(x + s * 0.03, P.Y_CYL0 + 0.05, zcock - 0.03), (x + s * 0.03, P.Y_CYL1 - 0.05, zcock - 0.03)],
             0.008, seg=6)
        # the operating rod goes in to the frame at the cylinder's back, under the guides and ahead
        # of the front crank's sweep (it first ran back diagonally through it), then along the frame
        xf = s * (pl["frame_out"] + 0.012)
        tube(m, "steel", [(x + s * 0.03, P.Y_CYL0 + 0.05, zcock - 0.03), (x + s * 0.03, P.Y_CYL0 - 0.02, zcock - 0.03),
                          (xf, P.Y_CYL0 - 0.02, zcock - 0.03), (xf, P.Y_AXF + P.R + 0.12, 0.62),
                          (xf, P.Y_CAB0, 0.62)], 0.008, seg=6)
        # oil cup on the steam-chest lid, fed by the lubricator line from the cab
        revolve(m, "brass", (x, P.Y_CYL0 + 0.15, zl), (0, 0, 1),
                [(0, 0.02), (0.05, 0.02), (0.06, 0.035), (0.11, 0.032), (0.125, 0.0)], seg=10)
        xl = s * (P.R_TANK + 0.03)
        zl2 = P.Z_TANK_BOT + 0.07
        tube(m, "brass", [(xl, P.Y_CAB0 + 0.01, zl2), (xl, P.Y_SB0 + 0.02, zl2),
                          (x + s * 0.04, P.Y_CYL0 + 0.25, zl + 0.05), (x + s * 0.04, P.Y_CYL0 + 0.15, zl + 0.05),
                          (x, P.Y_CYL0 + 0.15, zl + 0.05)], 0.009, seg=6)
        # guide-yoke bolts and the guide-bar bolts at the cylinder back
        for dz in (-0.08, 0.08):
            nut(m, "steel", (x, P.Y_CYL0 - 0.04, P.Z_CYL + dz + math.copysign(0.03, dz)), (0, 0, math.copysign(1, dz)),
                r=0.012, h=0.01)
        # rocker bearing bracket on the frame
        # (the shaft crosses over the front driver: a bearing on a pedestal from the frame top,
        # inside the splasher)
        xa, xb = sorted((s * (pl["frame_in"] + 0.005), s * pl["frame_out"]))
        m.box("body", xa, xb, P.Y_ROCKER - 0.05, P.Y_ROCKER + 0.05, 0.78, P.Z_ROCKER - 0.03)
        m.cyl("body", (s * (pl["frame_in"] + pl["frame_out"]) / 2, P.Y_ROCKER, P.Z_ROCKER), "x", 0.05,
              pl["frame_out"] - pl["frame_in"], seg=14)
    # saddle bolts
    for s in (-1, 1):
        for y in spaced(P.Y_CYL0 + 0.07, P.Y_CYL1 - 0.07, 0.11):
            for z in (P.Z_CYL + 0.20, P.ZB - P.R_SMOKEBOX - 0.02):
                nut(m, "steel", (s * (xc - 0.06), y, z), (s, 0, 0), r=0.014, h=0.012)


def frame_details(m, g, pl):
    xf = (pl["frame_in"] + pl["frame_out"]) / 2
    for s in (-1, 1):
        # rivet rows along the frame top, outside face
        for y in spaced(P.Y_BEAM_R + 0.08, P.Y_BEAM_F - 0.08, 0.12):
            if abs(y - P.Y_AXF) > 0.22 and abs(y - P.Y_AXR) > 0.22:
                rivet(m, "body", (s * pl["frame_out"], y, 0.74), (s, 0, 0), r=0.01)
                if P.ARR != "042" or y > P.Y_SILL0 - 0.25:
                    rivet(m, "body", (s * pl["frame_out"], y, 0.52), (s, 0, 0), r=0.01)
        for ya in (P.Y_AXF, P.Y_AXR):
            # leaf spring over the journal box, hung from brackets on the frame top
            zb = leaf_spring(m, s * xf, ya, 0.93)
            m.box("steel", s * xf - 0.012, s * xf + 0.012, ya - 0.012, ya + 0.012, 0.78, zb)   # spring pin
            for e in (-1, 1):
                ye = ya + e * 0.27
                m.box("steel", s * xf - 0.035, s * xf + 0.035, ye - 0.012, ye + 0.012, 0.78, 0.93)
                m.box("body", s * xf - 0.04, s * xf + 0.04, ye - 0.04, ye + 0.04, 0.78, 0.82)
                nut(m, "steel", (s * xf, ye, 0.935), (0, 0, 1), r=0.016)
            # horn-stay bolts
            for dy in (-0.15, 0.15):
                nut(m, "steel", (s * pl["frame_out"], ya + dy, P.ZA - 0.14), (s, 0, 0), r=0.012, h=0.01)


def unsprung_details(m, g, pl):
    """Parts at the axles' true heights (not lowered with the body): box-lid bolts, brakes."""
    for s in (-1, 1):
        for ya in (P.Y_AXF, P.Y_AXR):
            xl = s * (pl["frame_out"] + 0.04)
            for dy in (-0.07, 0.07):
                for dz in (-0.06, 0.08):
                    nut(m, "steel", (xl, ya + dy, P.R + dz), (s, 0, 0), r=0.01, h=0.008)
    brakes(m, g, pl)


def brakes(m, g, pl):
    """Steam brake: shoes on the inner sides of the drivers, hung from the frames, a beam across
    each pair, pull rods back to the cylinder and lever under the cab."""
    xi, xo = pl["wheel_in"], pl["wheel_out"]
    xh = pl["frame_out"] + 0.022
    shoes = [(P.Y_AXF, -1), (P.Y_AXR, 1)]          # (axle, which side of it the shoe sits)
    for ya, d in shoes:
        a0 = math.pi if d < 0 else 0.0
        ys = ya + d * (P.R + 0.035)
        for s in (-1, 1):
            band = [(ya + (P.R + 0.008) * math.cos(a0 + t), P.R + (P.R + 0.008) * math.sin(a0 + t))
                    for t in [-0.38 + 0.76 * k / 8 for k in range(9)]]
            band += [(ya + (P.R + 0.05) * math.cos(a0 + t), P.R + (P.R + 0.05) * math.sin(a0 + t))
                     for t in [0.38 - 0.76 * k / 8 for k in range(9)]]
            xa, xb = sorted((s * (xi + 0.04), s * (xo - 0.01)))
            m.xprism("body", band, xa, xb)
            hx0, hx1 = sorted((s * xh, s * (xo - 0.02)))
            m.box("body", hx0, hx1, ys - 0.02 * -d, ys + d * 0.05, P.R - 0.05, P.R + 0.05)    # head
            bar(m, "body", (ys + d * 0.02, 0.56), (ys + d * 0.02, P.R + 0.04), 0.035, 0.02, s * xh)  # hanger
            nut(m, "steel", (s * (pl["frame_out"] + 0.032), ys + d * 0.02, 0.56), (s, 0, 0), r=0.014)
        # brake beam across, under the frames
        m.cyl("body", (0, ys + d * 0.045, P.R - 0.06), "x", 0.022, 2 * xh, seg=8)
    # pull rods from the beams back to the lever under the cab, and the steam brake cylinder
    yb1 = P.Y_AXF - P.R - 0.08
    yb2 = P.Y_AXR + P.R + 0.08
    for x in (-0.10, 0.10):
        tube(m, "steel", [(x, yb1, P.R - 0.06), (x, yb2, P.R - 0.06)], 0.012, seg=6)
        tube(m, "steel", [(x, yb2, P.R - 0.06), (x, P.Y_AXR - 0.20, 0.28), (x, -1.30, 0.34)], 0.012, seg=6)
    zc = 0.56
    m.cyl("body", (0, -1.55, zc), "y", 0.10, 0.28, seg=20)
    m.cyl("body", (0, -1.55, zc), "y", 0.115, 0.03, seg=20)
    for yy in (-1.42, -1.68):
        m.cyl("body", (0, yy, zc), "y", 0.115, 0.025, seg=20)
    m.cyl("steel", (0, -1.32, zc), "y", 0.02, 0.20, seg=8)
    bar(m, "body", (-1.30, 0.34), (-1.24, zc + 0.06), 0.05, 0.10, 0.0)                    # lever
    xi2 = pl["frame_in"]
    m.box("body", -xi2, xi2, -1.73, -1.70, 0.40, 0.68)                                     # mounting stretcher


# --- beams and steps ---------------------------------------------------------------------

def beam_details(m, pl, hw_cab):
    hw = pl["cyl"] + 0.16
    for sgn in (1, -1):
        half = P.end_half(sgn)
        yf = sgn * (half + 0.008)
        n = (0, sgn, 0)
        for x in (-hw + 0.22, -hw + 0.36, hw - 0.36, hw - 0.22):
            for z in (P.Z_BEAM0 + 0.08, P.Z_BEAM1 - 0.08):
                nut(m, "steel", (x, yf, z), n, r=0.018)
        for x in (-0.19, 0.19):
            for z in (P.ZC - 0.07, P.ZC + 0.07):
                nut(m, "steel", (x, yf, z), n, r=0.016)
        # push-pole pockets at the corners
        for x in (-hw + 0.09, hw - 0.09):
            revolve(m, "body", (x, yf - sgn * 0.004, P.ZC - 0.04), n,
                    [(0, 0.06), (0.04, 0.06), (0.04, 0.045), (0.01, 0.045), (0.01, 0.0)], seg=12)
        # coupling pin hole and chain eye on the drawhead top
        m.cyl("steel", (0, sgn * (half + 0.012), P.ZC + 0.13), "z", 0.012, 0.06, seg=8)


# --- plumbing -------------------------------------------------------------------------------

def injector_pos(hw):
    # between the drivers on both arrangements: on the 0-4-2 the cab is further back, and under its
    # front the injector stood over the rear crank, in the main rod's sweep
    return min(0.66, hw - 0.14), P.Y_CAB0_040 - 0.16, 0.80


def plumbing(m, g, pl, hw):
    xi_, yi, zi = injector_pos(hw)
    for s in (-1, 1):
        xi = s * xi_
        # injector: a lifting injector body under the cab front, branches up and down
        revolve(m, "brass", (xi, yi + 0.13, zi), (0, -1, 0),
                [(0, 0.0), (0, 0.03), (0.04, 0.045), (0.20, 0.045), (0.24, 0.03), (0.26, 0.0)], seg=12)
        for yy, zz, up in ((yi + 0.08, zi, 1), (yi - 0.06, zi, 1), (yi - 0.04, zi, -1), (yi + 0.04, zi, -1)):
            revolve(m, "brass", (xi, yy, zz), (0, 0, up), [(0, 0.022), (0.08, 0.022), (0.08, 0.03),
                                                          (0.095, 0.03), (0.095, 0.0)], seg=8)
        # check valve on the boiler side in the gap ahead of the cab, delivery pipe from the injector
        xcv = s * 0.465
        ycv = P.Y_CAB0 + 0.11
        zcv = P.ZB - 0.12
        revolve(m, "brass", (s * 0.44, ycv, zcv), (s, 0, 0),
                [(0, 0.05), (0.03, 0.05), (0.03, 0.035), (0.09, 0.035), (0.10, 0.045), (0.12, 0.045),
                 (0.13, 0.0)], seg=10)
        revolve(m, "brass", (s * 0.51, ycv, zcv), (0, 0, 1), [(0, 0.03), (0.07, 0.03), (0.07, 0.0)], seg=8)
        # (on the 0-4-2 the injector is ahead of the cab, under the tank's back: delivery from its
        # rear branch straight up the gap, the steam pipe into the front one)
        yd = yi - 0.06 if P.ARR == "042" else yi + 0.08
        tube(m, "brass", [(xi, yd, zi + 0.09), (xi, yd + 0.02, zi + 0.20),
                          (s * 0.53, ycv, zcv - 0.10), (s * 0.53, ycv, zcv - 0.03)], 0.016)
        # water from the tank: tank valve under the tank, pipe back to the injector
        ytv = P.Y_TANK0 + P.TANK_BULGE + 0.15
        xtv = s * (P.R_TANK - 0.10)
        revolve(m, "brass", (xtv, ytv, P.Z_TANK_BOT), (0, 0, -1),
                [(0, 0.05), (0.03, 0.05), (0.03, 0.03), (0.10, 0.03), (0.10, 0.0)], seg=10)
        tube(m, "brass", [(xtv, ytv, P.Z_TANK_BOT - 0.09), (xtv, ytv - 0.08, 0.80),
                          (xi, yi - 0.04, zi - 0.20), (xi, yi - 0.04, zi - 0.09)], 0.018)
        # tank-valve rod up through the tank side to a handle in the cab front
        # overflow down to the rail
        tube(m, "body", [(xi, yi + 0.04, zi - 0.09), (xi, yi + 0.06, 0.45), (xi + s * 0.02, yi + 0.10, 0.25)],
             0.014, seg=6)
    # blow-off cock at the foot of the firebox, its pipe pointing down
    yb = P.Y_CAB0 - 0.75
    tube(m, "body", [(0.30, yb + 0.05, P.Z_FLOOR - 0.10), (0.36, yb + 0.05, 0.42), (0.36, yb + 0.10, 0.30)],
         0.016, seg=6)


def air(m, pl, hw):
    """A Westinghouse 6-inch pump hung on the right of the smokebox, reservoir under the cab."""
    x = P.R_SMOKEBOX + 0.13
    y = (P.Y_SB0 + P.Y_SB1) / 2 - 0.02
    z0 = P.Z_CYL + P.BORE / 2 + 0.06 + 0.24
    # air cylinder below, steam cylinder above, centre piece between, top head with the valve
    revolve(m, "body", (x, y, z0), (0, 0, 1),
            [(0, 0.0), (0, 0.095), (0.02, 0.105), (0.25, 0.105), (0.27, 0.09), (0.31, 0.09), (0.33, 0.085),
             (0.55, 0.085), (0.57, 0.095), (0.60, 0.095), (0.62, 0.07), (0.66, 0.06), (0.67, 0.0)], seg=20)
    for zz in (z0 + 0.02, z0 + 0.25, z0 + 0.33, z0 + 0.57):
        for cy, cz in ring_points(x, y, 0.10, 8):
            nut(m, "steel", (cy, cz, zz), (0, 0, 1 if zz in (z0 + 0.25, z0 + 0.57) else -1), r=0.01, h=0.008)
    # bracket to the smokebox
    m.box("body", P.R_SMOKEBOX - 0.02, x - 0.06, y - 0.08, y + 0.08, z0 + 0.26, z0 + 0.34)
    # steam pipe up and back to the turret on the dome; exhaust into the smokebox; discharge back
    zt = P.Z_TANK_TOP + 0.15
    tube(m, "brass", [(x, y, z0 + 0.67), (x, y, z0 + 0.74), (0.34, P.Y_SB0 - 0.05, P.ZB + 0.58),
                      (0.11, P.Y_DOME + 0.10, zt + 0.02), (0.11, P.Y_DOME - 0.26, zt)], 0.014, seg=8)
    tube(m, "body", [(x - 0.07, y + 0.05, z0 + 0.45), (P.R_SMOKEBOX - 0.01, y + 0.10, z0 + 0.45)], 0.02, seg=8)
    xr = (pl["frame_out"] + hw) / 2 + 0.03
    zr = 0.70
    tube(m, "steel", [(x, y, z0), (x, y, z0 - 0.06), (P.R_TANK + 0.05, P.Y_SB0, P.Z_TANK_BOT - 0.05),
                      (P.R_TANK + 0.05, P.Y_CAB0 + 0.05, P.Z_TANK_BOT - 0.05),
                      (xr, -1.22, zr + 0.10), (xr, -1.25, zr + 0.10)], 0.012, seg=6)
    # main reservoir under the cab, hung on two straps from the cab sill
    m.lathe("body", (xr, 0, zr), "y", [(-1.85, 0.0), (-1.85, 0.08), (-1.82, 0.12), (-1.78, 0.13), (-1.27, 0.13),
                                       (-1.23, 0.12), (-1.20, 0.08), (-1.20, 0.0)], seg=24)
    for yy in (-1.35, -1.72):
        m.lathe("steel", (xr, 0, zr), "y", [(yy - 0.02, 0.134), (yy + 0.02, 0.134)], seg=24, cap=False)
        m.box("steel", xr - 0.015, xr + 0.015, yy - 0.02, yy + 0.02, zr + 0.13, P.Z_FLOOR - 0.12)
    revolve(m, "brass", (xr, -1.52, zr - 0.13), (0, 0, -1), [(0, 0.015), (0.05, 0.015), (0.05, 0.0)], seg=8)


# --- cab ------------------------------------------------------------------------------------

def cab_details(m, gname, hw):
    """Inside the cab, whichever cab is fitted (porter_cab.py builds the walls and roof)."""
    t = 0.05
    # floor boards and seat boxes
    for x in spaced(-hw + 0.08, hw - 0.08, 0.10):
        m.box("interior", x - 0.045, x + 0.045, P.Y_CAB1 + t, P.Y_CAB0 - 0.75 - 0.01, P.Z_FLOOR, P.Z_FLOOR + 0.008)
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw - 0.40), s * (hw - t)))
        # the 0-4-0 carries its coal in a bin in the fireman's back corner, his seat ahead of it
        ya = P.Y_CAB1 + t + (BIN_LEN + 0.05 if s < 0 and P.ARR == "040" else 0.0)
        yb = ya + (0.35 if ya > P.Y_CAB1 + t else 0.40)
        m.box("wood", x0, x1, ya, yb, P.Z_FLOOR, P.Z_FLOOR + 0.40)
        m.box("interior", x0 + 0.02, x1 - 0.02, ya + 0.02, yb - 0.02, P.Z_FLOOR + 0.40, P.Z_FLOOR + 0.46)
    if P.ARR == "040":
        coal_bin(m, hw)
    backhead_fittings(m)


# coal bin (0-4-0): an open steel box in the back left corner of the cab, clear of the doorway
BIN_LEN, BIN_H, BIN_T = 0.50, 0.55, 0.008
BIN_COAL_DROP = BIN_H - 0.07            # empty, the coal surface is this much lower


def bin_box(hw):
    """x0, x1, y0, y1 (outside) of the bin."""
    xo = hw - 0.05
    xi = max(0.30, xo - 0.55)               # the doorway is +-0.28
    return -xo, -xi, P.Y_CAB1 + 0.05, P.Y_CAB1 + 0.05 + BIN_LEN


def coal_bin(m, hw):
    x0, x1, y0, y1 = bin_box(hw)
    z0, z1 = P.Z_FLOOR, P.Z_FLOOR + BIN_H
    t = BIN_T
    m.box("cabsteel", x0, x1, y0, y1, z0, z0 + 0.01)                      # bottom
    m.box("cabsteel", x1 - t, x1, y0, y1, z0, z1)                         # sides and ends
    m.box("cabsteel", x0, x0 + t, y0, y1, z0, z1)
    m.box("cabsteel", x0, x1, y0, y0 + t, z0, z1)
    m.box("cabsteel", x0, x1, y1 - t, y1, z0 + 0.20, z1)                  # front sheet, open at the foot
    # a shovel plate at the front foot, where the coal comes out
    m.box("cabsteel", x0 + t, x1 - t, y1 - 0.12, y1, z0 + 0.01, z0 + 0.02)
    # angle round the top and down the open corners, rivets on the angles
    for (a0, a1, b0, b1) in ((x0, x1, y1 - 0.03, y1 + 0.005), (x1 - 0.03, x1 + 0.005, y0, y1)):
        m.box("cabsteel", a0, a1, b0, b1, z1 - 0.03, z1)
    for x in (x1,):
        for z in spaced(z0 + 0.05, z1 - 0.05, 0.09):
            rivet(m, "cabsteel", (x, y1 - 0.02, z), (1, 0, 0), r=0.007)
    for y in spaced(y0 + 0.05, y1 - 0.05, 0.09):
        rivet(m, "cabsteel", (x1, y, z1 - 0.015), (1, 0, 0), r=0.007)
    m.box("cabsteel", x1 - 0.005, x1 + 0.02, y1 - 0.03, y1 + 0.005, z0, z1)   # the open corner's post


def bin_coal(m, gname):
    """The coal in the bin: the moving part "coalload" (porter_coal.py)."""
    x0, x1, y0, y1 = bin_box(P.CAB_HW[gname])
    z1 = P.Z_FLOOR + BIN_H
    porter_coal.coal_load(m, x0 + BIN_T + 0.002, x1 - BIN_T - 0.002, y0 + BIN_T + 0.002, y1 - BIN_T - 0.002,
                          z1 - 0.04, z1 + 0.10, seed=7, res=0.035)



def backhead_fittings(m):
    yb = P.Y_CAB0 - 0.75
    # washout plugs round the backhead edge
    for cy, cz in ring_points(0, P.ZB, 0.44, 14, a0=0.15, a1=math.pi - 0.15, closed=False):
        nut(m, "steel", (cy, yb, cz), (0, -1, 0), r=0.018)
    # fire door: frame ring, door plate, latch and handle, hinge
    zf = P.Z_FLOOR + 0.44
    m.box("body", -0.17, 0.17, yb - 0.03, yb, zf - 0.17, zf + 0.17)
    m.box("interior", -0.13, 0.13, yb - 0.031, yb - 0.02, zf - 0.13, zf + 0.13)
    m.box("body", -0.14, 0.12, yb - 0.05, yb - 0.03, zf - 0.12, zf + 0.12)
    m.cyl("steel", (-0.15, yb - 0.05, zf), "z", 0.015, 0.26, seg=8)
    tube(m, "steel", [(0.10, yb - 0.05, zf), (0.10, yb - 0.10, zf), (0.18, yb - 0.10, zf + 0.04)], 0.01, seg=6)
    # injector steam valves and the blower on a manifold across the top
    zm = P.ZB + 0.30
    m.cyl("brass", (0, yb - 0.06, zm), "x", 0.03, 0.56, seg=10)
    for x in (-0.26, 0.26):
        revolve(m, "brass", (x, yb - 0.06, zm), (0, -1, 0), [(0, 0.035), (0.08, 0.035), (0.08, 0.0)], seg=10)
        handwheel(m, "body", (x, yb - 0.16, zm), (0, -1, 0), r=0.055)
    revolve(m, "brass", (-0.10, yb - 0.06, zm), (0, 0, 1), [(0, 0.025), (0.08, 0.025), (0.08, 0.0)], seg=8)
    handwheel(m, "body", (-0.10, yb - 0.06, zm + 0.10), (0, 0, 1), r=0.04)
    # try cocks on the engineer's side
    for k in range(3):
        revolve(m, "brass", (0.30, yb, P.ZB - 0.05 + 0.08 * k), (0, -1, 0), [(0, 0.015), (0.06, 0.012), (0.07, 0.0)],
                seg=8)
    # sight-feed lubricator on the fireman's side
    revolve(m, "brass", (-0.33, yb - 0.10, P.ZB - 0.10), (0, 0, 1),
            [(0, 0.0), (0, 0.05), (0.04, 0.06), (0.20, 0.06), (0.24, 0.05), (0.26, 0.0)], seg=14)
    m.box("glass", -0.35, -0.31, yb - 0.165, yb - 0.155, P.ZB - 0.03, P.ZB + 0.10)
    tube(m, "brass", [(-0.33, yb - 0.10, P.ZB + 0.16), (-0.33, yb - 0.04, P.ZB + 0.22), (-0.33, yb, P.ZB + 0.22)],
         0.01, seg=6)
    # whistle valve on top, rod up through the roof to the whistle
    m.cyl("brass", (0, yb - 0.04, P.ZB + 0.43), "z", 0.025, 0.08, seg=8)
    # throttle stuffing box (the lever is a control, see controls())
    revolve(m, "brass", (THROTTLE_PIVOT[0], yb, THROTTLE_PIVOT[2]), (0, -1, 0),
            [(0, 0.045), (0.04, 0.045), (0.04, 0.03), (0.07, 0.03), (0.07, 0.0)], seg=12)
    # reverser quadrant: a short notched arc near the top of the bar, on a bracket from the floor
    px, py, pz = REVERSER_PIVOT
    a0, a1, r0, r1 = 74, 106, 0.58, 0.62
    outer = [(py + r1 * math.cos(math.radians(a0 + (a1 - a0) * k / 10)),
              pz + r1 * math.sin(math.radians(a0 + (a1 - a0) * k / 10))) for k in range(11)]
    inner = [(py + r0 * math.cos(math.radians(a1 - (a1 - a0) * k / 10)),
              pz + r0 * math.sin(math.radians(a1 - (a1 - a0) * k / 10))) for k in range(11)]
    for dx in (0.03, -0.03):
        m.xprism("steel", outer + inner, px + dx - 0.006, px + dx + 0.006)
    m.box("body", px - 0.04, px + 0.04, py - 0.05, py + 0.05, P.Z_FLOOR, pz + 0.03)       # pivot stand
    bar(m, "body", (py + 0.02, P.Z_FLOOR), (py + 0.02, pz + r0), 0.03, 0.015, px + 0.045)  # quadrant bracket


# --- bell rope, whistle lever ------------------------------------------------------------

def roof_and_bell(m):
    zt = P.Z_TANK_TOP - 0.02
    zb0 = zt + 0.10
    # bell crank on the yoke and the rope back to the cab front
    bar(m, "steel", (P.Y_BELL, zb0 + 0.30), (P.Y_BELL - 0.12, zb0 + 0.40), 0.02, 0.015, 0.16)
    p0 = (0.16, P.Y_BELL - 0.12, zb0 + 0.40)
    p1 = (0.24, P.Y_CAB0 + 0.01, P.Z_EAVE - 0.20)
    rope = []
    for i in range(13):
        f = i / 12
        sag = 0.14 * 4 * f * (1 - f)              # slack: a parabola 14 cm deep at mid-span
        rope.append(tuple(a + (b - a) * f for a, b in zip(p0, p1))[:2] + (p0[2] + (p1[2] - p0[2]) * f - sag,))
    tube(m, "rope", rope, 0.008, seg=6)
    # whistle lever on the roof, rod down into the cab
    yw = P.Y_CAB0 - 0.18
    zw = P.Z_CROWN + 0.10
    bar(m, "steel", (yw, zw), (yw - 0.20, zw - 0.04), 0.02, 0.015, 0.04)
    m.cyl("steel", (0.04, yw - 0.20, P.Z_CROWN), "z", 0.008, 0.16, seg=6)


# --- controls (animated by the game's RadialControl components) ---------------------------

THROTTLE_PIVOT = REVERSER_PIVOT = None


def refresh():
    """Recompute the control pivots, which follow the cab (porter.set_arrangement)."""
    global THROTTLE_PIVOT, REVERSER_PIVOT
    THROTTLE_PIVOT = (0.12, P.Y_CAB0 - 0.75 - 0.07, P.ZB + 0.36)
    REVERSER_PIVOT = (0.42, P.Y_CAB0 - 0.75 - 0.30, P.Z_FLOOR + 0.12)


refresh()


def controls(m, gname, mats):
    """Throttle lever and Johnson bar, each built in its own pivot space."""
    out = {}
    x = 0.0                       # the object sits at the pivot, so the mesh is built about it
    bar(m, "steel", (0.0, 0.0), (-0.42, -0.10), 0.035, 0.02, x)
    m.cyl("steel", (x, 0, 0), "x", 0.03, 0.05, seg=10)
    m.cyl("interior", (x, -0.42, -0.10), "x", 0.02, 0.10, seg=8)                 # wooden grip
    out["throttle"] = m.finish("throttle", mats)
    bar(m, "steel", (0.0, 0.0), (0.0, 0.72), 0.04, 0.025, x)
    m.cyl("steel", (x, 0, 0), "x", 0.035, 0.06, seg=10)
    m.box("steel", x - 0.02, x + 0.02, -0.02, 0.02, 0.56, 0.68)                    # latch rod
    m.box("steel", x - 0.02, x + 0.03, -0.03, 0.03, 0.58, 0.62)                    # latch block at the quadrant
    m.cyl("interior", (x, 0, 0.78), "z", 0.022, 0.12, seg=8)                       # grip
    out["reverser"] = m.finish("reverser", mats)
    return out


def control_pose(throttle=0.0, reverser=0.0):
    """throttle 0..1 (shut to open, the lever swings back); reverser -1..1 (back to forward)."""
    return {"throttle": (THROTTLE_PIVOT, math.radians(-30 * throttle)),
            "reverser": (REVERSER_PIVOT, math.radians(25 * reverser))}


def all_details(m, gname):
    g = P.GAUGES[gname]
    pl = P.planes(g)
    hw = P.CAB_HW[gname]
    smokebox_details(m)
    tank_details(m)
    dome_stack_details(m)
    cylinder_details(m, g, pl)
    frame_details(m, g, pl)
    beam_details(m, pl, hw)
    plumbing(m, g, pl, hw)
    air(m, pl, hw)
    cab_details(m, gname, hw)
    roof_and_bell(m)
