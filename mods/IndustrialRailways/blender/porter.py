"""Porter-type light four-wheel-connected saddle-tank locomotive (0-4-0ST), class B-S.

Built to H. K. Porter Co., "Light Locomotives", 10th ed. (1907), pp. 64-65: the 8 x 14 size
(code word Kismet), from the photograph of No. 26 (36 in gauge, "showing proportions of
8 x 14 cylinders size") and the table on the facing page:

  cylinders 8 x 14 in, drivers 26 in, wheelbase 5 ft 0 in, 14 ft 0 in over bumpers,
  extreme height 9 ft 10 in, 24,000 lb in working order (all on drivers), saddle tank
  250 gal, coal 300 lb, 160 psi, tractive force 4,680 lb.

Shapes the table does not give (boiler, tank and cab sizes, axle positions) are judged from
the No. 26 and No. 246 photographs (reference/porter/crop-idx67.png, crop-idx69.png).
Valve gear is Stephenson, inside the frames (eccentrics on the front axle, rocker to the
valve rod above the guides); outside motion is cylinder, two-bar guides, crosshead, main
rod to the rear crank pin, and the side rod.

Run:  blender -b --factory-startup --python porter.py -- --render out.png [--side side.png] [--cab wood|steel]
          [--front-end steps|footboard|woodpilot|ironpilot] [--rear-end steps|footboard]
          [--gauge 3ft|2ft|sg] [--stack straight|taper|diamond|balloon|sunflower] [--theta deg]
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from geom import FT, IN, Mesh, bar, preview, smooth, tube  # noqa: E402


# --- catalogue dimensions (Kismet) ------------------------------------------
WHEEL_D = 26 * IN
R = WHEEL_D / 2                      # 0.330
WHEELBASE = 5 * FT
LENGTH = 14 * FT                     # over bumpers
HALF = LENGTH / 2
STROKE = 14 * IN
RC = STROKE / 2                      # crank radius
BORE = 8 * IN
H_EXTREME = 9 * FT + 10 * IN         # top of stack, 2.997

GAUGES = {"600mm": 0.600, "2ft": 24 * IN, "2ft3in": 27 * IN, "2ft6in": 30 * IN, "800mm": 0.800,
          "3ft": 36 * IN, "metre": 1.0, "cape": 42 * IN, "sg": 56.5 * IN}
# cab half-width by gauge (Porter cabs widened with the gauge; the boiler did not)
CAB_HW = {"600mm": 0.74, "2ft": 0.74, "2ft3in": 0.775, "2ft6in": 0.81, "800mm": 0.83,
          "3ft": 0.88, "metre": 0.90, "cape": 0.94, "sg": 1.10}

# --- judged from the photographs ---------------------------------------------
Y_AXF = 0.70                         # front axle
Y_AXR = Y_AXF - WHEELBASE            # rear axle, -0.824
Z_CYL = 0.56                         # cylinder centre line (horizontal cylinders)
ZB = 1.42                            # boiler centre
R_SMOKEBOX = 0.43
Y_SB0, Y_SB1 = 1.25, 1.92            # smokebox
R_TANK = 0.66                        # saddle tank outer radius about the boiler centre
Z_TANK_BOT = 0.98                    # where its straight sides end
# The tank ends are flat vertical plates, flanged onto the wrapper with a small rounded edge.
# Bare boiler shows between the tank and the cab. On the 0-4-2 the tank reaches back as far as
# the cab moves back (more water, and no long bare gap ahead of the cab).
Y_TANK0, Y_TANK1 = -0.06, 1.32
Y_TANK0_040 = Y_TANK0
TANK_BULGE = 0.0                     # straight run of the sides starts this far in from an end
TANK_EDGE = 0.05                     # radius of the flanged edge at the crown and the bottom
Z_TANK_TOP = ZB + R_TANK             # 2.08
Y_STACK = 1.62
Y_DOME = 0.30
Y_FILLER = 0.66
Y_BELL = 1.00
Y_CAB0, Y_CAB1 = -0.29, -1.98        # cab front and back walls (0-4-0; set_arrangement moves them)
Y_CAB0_040, Y_CAB1_040 = Y_CAB0, Y_CAB1
Z_FLOOR = 1.02
Z_EAVE = 2.52
Z_CROWN = 2.70
Y_BEAM_F = HALF - 0.20               # inner face of the front bumper beam
Y_BEAM_R = -HALF + 0.16
# Wheel arrangement: "040" (the Kismet as catalogued) or "042", the same engine with the frames
# carried back over a radial trailing truck under a coal bunker (Porter's "back-truck" engines,
# class 2-B-R, p. 50-51; the catalogue's code TRASHY is an engine with both saddle and rear tanks).
# set_arrangement() moves the rear beam; the 8x14 back-truck size (HUMAIN) has 16 in truck
# wheels, 11 ft 8 in total wheelbase and is 18 ft 3 in over all.
ARR = "040"
TAIL = HALF                          # front of the engine to the rear beam face is HALF + TAIL
# Laid out after No. 37 (p. 50): the cab moved back off the drivers (Porter's back-truck cabs
# start just behind the rear driver; ours is longer, so it still overlaps it), a short gangway,
# and the truck axle at the bunker's front face, the wheel half under the gangway.
EXT_042 = 1.75                       # how much longer the 0-4-2 is, all of it at the back
CAB_SHIFT_042 = 0.38                 # cab (and backhead, controls) this much further back
Y_AXT = -2.80                        # trailing axle, under the gangway's back half
R_T = 8 * IN                         # 16 in truck wheels
Y_BUNK0 = -2.96                      # bunker front; the deck between it and the cab is the gangway (0.60)
Y_SILL0 = -1.45                      # the frames are shallow sills from here back (0-4-2)
Z_SILL_042 = 0.68                    # sill bottom (body heights): 0.58 m above the rail, clear of the truck


def set_arrangement(arr):
    global ARR, TAIL, Y_BEAM_R, Y_CAB0, Y_CAB1, Y_TANK0
    ARR = arr
    TAIL = HALF + (EXT_042 if arr == "042" else 0.0)
    Y_BEAM_R = -TAIL + 0.16
    shift = CAB_SHIFT_042 if arr == "042" else 0.0
    Y_CAB0, Y_CAB1 = Y_CAB0_040 - shift, Y_CAB1_040 - shift
    Y_TANK0 = Y_TANK0_040 - shift
    # run as a script this is __main__, and the part modules read their numbers from the
    # "porter" module they imported: keep that copy in step
    other = sys.modules.get("porter")
    if other is not None and other is not sys.modules[__name__]:
        other.ARR, other.TAIL, other.Y_BEAM_R = ARR, TAIL, Y_BEAM_R
        other.Y_CAB0, other.Y_CAB1, other.Y_TANK0 = Y_CAB0, Y_CAB1, Y_TANK0
    for name in ("porter_cab", "porter_details"):     # their numbers derived from the cab's
        mod = sys.modules.get(name)
        if mod is not None:
            mod.refresh()


def end_half(sgn):
    """Distance from the origin to the beam face at the front (sgn 1) or rear (sgn -1)."""
    return HALF if sgn > 0 else TAIL
# The sprung body (frames up) is drawn in these coordinates and then lowered by DROP at
# assembly: first built too high, it rode 10 cm above the No. 26 photograph (cab sill, beams).
# Wheels, rods, axle boxes and brakes are placed at the true rail-head heights.
DROP = 0.10
ZA = R + DROP                        # the axle centre, in body coordinates
Z_COUPLER = 0.62                     # coupler centre above the rail, about 24 in: industrial height (the game's
                                     # knuckle is drawn at the definition's couplerHeight; stock cars run 0.80-0.93)
ZC = Z_COUPLER + DROP
Z_STEP = 0.32 + DROP                 # step boards front and rear
Z_BEAM0, Z_BEAM1 = ZC - 0.22, ZC + 0.10
Y_CYL0, Y_CYL1 = 1.33, 1.83          # cylinder back and front covers
# crosshead travel: front dead centre just behind the back cover
XH_FRONT = Y_CYL0 - 0.12
XH_MID = XH_FRONT - RC
MAIN_ROD = math.hypot(XH_MID - Y_AXR, Z_CYL - ZA)


def planes(gauge):
    """Lateral positions (x > 0 side) of the wheel faces, rods and cylinder centre."""
    xi = gauge / 2 - 0.03            # back of the flange
    xo = xi + 0.100                  # outer face of the wheel: a 4 in tyre over the flange
    return {
        "wheel_in": xi, "wheel_out": xo,
        "side_rod": gauge / 2 + 0.12,
        # the main rod hangs outside the crosshead on its wrist pin, clear of the guide bars
        # (in the crosshead's own plane it passed through the lower bar)
        "main_rod": gauge / 2 + 0.255,
        "cyl": gauge / 2 + 0.17,
        "frame_out": xi - 0.05, "frame_in": xi - 0.085,
    }


# --- materials ----------------------------------------------------------------

def make_materials():
    def mat(name, rgb, rough=0.5, metal=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return m
    mats = {
        "body": mat("body", (0.035, 0.035, 0.035), 0.45),
        "smokebox": mat("smokebox", (0.03, 0.03, 0.03), 0.8),
        "wood": mat("wood", (0.22, 0.09, 0.04), 0.55),
        "cabsteel": mat("cabsteel", (0.035, 0.035, 0.035), 0.5),
        "pilot": mat("pilot", (0.22, 0.09, 0.04), 0.65),
        "trim": mat("trim", (0.12, 0.05, 0.02), 0.5),
        "roof": mat("roof", (0.05, 0.05, 0.05), 0.7),
        "beam": mat("beam", (0.07, 0.055, 0.045), 0.7),
        "ties": mat("ties", (0.30, 0.12, 0.06), 0.8),
        "chrome": mat("chrome", (0.9, 0.9, 0.9), 0.05, 1.0),
        "steel": mat("steel", (0.42, 0.42, 0.42), 0.5, 1.0),
        "wheel": mat("wheel", (0.04, 0.04, 0.04), 0.5),
        "tyre": mat("tyre", (0.40, 0.40, 0.40), 0.35, 1.0),
        "brass": mat("brass", (0.50, 0.36, 0.15), 0.5, 1.0),          # worked brass, not polished
        "glass": mat("glass", (0.6, 0.65, 0.7), 0.02),
        "interior": mat("interior", (0.06, 0.06, 0.06), 0.8),
        "lamp": mat("lamp", (0.9, 0.88, 0.75), 0.1),
        "lampcase": mat("lampcase", (0.10, 0.11, 0.13), 0.35, 0.7),       # Russia iron
        "rope": mat("rope", (0.55, 0.48, 0.35), 0.9),
        "rail": mat("rail", (0.3, 0.28, 0.26), 0.5, 0.8),
        "coal": mat("coal", (0.007, 0.007, 0.009), 0.28),     # darker than the paint, glossy
    }
    g = mats["glass"].node_tree.nodes["Principled BSDF"]
    g.inputs["Transmission Weight"].default_value = 0.9
    g.inputs["Alpha"].default_value = 0.3
    return mats


# --- running gear (each part built in its own pivot space) --------------------

def wheelset(m, gauge, crank_sign, main=True):
    """Two spoked drivers and the axle, axle along X at the origin. crank_sign: which way the
    left crank points (the right one leads by 90 degrees). Crank pins at angle 0 point +Y."""
    p = planes(gauge)
    xi, xo = p["wheel_in"], p["wheel_out"]
    for s in (-1, 1):
        # tyre with flange and coned tread
        prof = [(0.0, R - 0.050), (0.0, R + 0.022), (0.012, R + 0.025), (0.026, R + 0.004),
                (0.035, R), (xo - xi, R - 0.006), (xo - xi, R - 0.050), (0.0, R - 0.050)]
        m.lathe("tyre", (s * xi, 0, 0), "x", [(s * t, r) for t, r in prof], seg=48, cap=False)
        # wheel-centre rim inside the tyre, with a lip on the outer face
        rim = [(0.012, R - 0.050), (0.012, R - 0.072), (0.022, R - 0.078), (0.082, R - 0.078),
               (0.092, R - 0.072), (0.092, R - 0.050), (0.012, R - 0.050)]
        m.lathe("wheel", (s * xi, 0, 0), "x", [(s * t, r) for t, r in rim], seg=48, cap=False)
        xm = s * (xi + 0.055)
        # hub, boss, and the axle end with its cap
        m.lathe("wheel", (s * xi, 0, 0), "x", [(s * t, r) for t, r in
                ((0.0, 0.0), (0.0, 0.11), (0.02, 0.115), (0.09, 0.115), (0.11, 0.10), (0.115, 0.08),
                 (0.115, 0.0))], seg=24)
        m.lathe("steel", (s * (xi + 0.115), 0, 0), "x", [(s * t, r) for t, r in
                ((0.0, 0.0), (0.0, 0.065), (0.012, 0.065), (0.018, 0.05), (0.02, 0.0))], seg=6)
        # ten spokes, tapering toward the rim and thinner across
        n_sp = 10
        for k in range(n_sp):
            a = 2 * math.pi * (k + 0.5) / n_sp
            ca, sa = math.cos(a), math.sin(a)
            r0, r1, w0, w1 = 0.10, R - 0.072, 0.026, 0.018
            pts = [(r0 * ca - w0 * sa, r0 * sa + w0 * ca), (r1 * ca - w1 * sa, r1 * sa + w1 * ca),
                   (r1 * ca + w1 * sa, r1 * sa - w1 * ca), (r0 * ca + w0 * sa, r0 * sa - w0 * ca)]
            m.xprism("wheel", pts, xm - 0.022, xm + 0.022)
        ang = 0.0 if s * crank_sign < 0 else math.pi / 2
        # counterweight: a crescent opposite the crank pin, cast in with the spokes
        cw = []
        for i in range(17):
            t = ang + math.pi - 0.95 + 1.9 * i / 16
            cw.append(((R - 0.075) * math.cos(t), (R - 0.075) * math.sin(t)))
        for i in range(17):
            t = ang + math.pi + 0.75 - 1.5 * i / 16
            cw.append((0.14 * math.cos(t), 0.14 * math.sin(t)))
        m.xprism("wheel", cw, xm - 0.028, xm + 0.03)
        # crank boss, crank pin out to the main-rod plane, collar and nut
        cy, cz = RC * math.cos(ang), RC * math.sin(ang)
        bx0, bx1 = xi + 0.02, xo + 0.015
        m.lathe("wheel", (s * bx0, cy, cz), "x", [(s * t, r) for t, r in
                ((0.0, 0.0), (0.0, 0.08), (bx1 - bx0 - 0.01, 0.08), (bx1 - bx0, 0.07), (bx1 - bx0, 0.0))], seg=20)
        # only the rear (main) pins reach out to the main rod; the front ones end at the side
        # rod, or the main rod swept through their collars
        pin_out = (p["main_rod"] if main else p["side_rod"]) + 0.035
        m.cyl("steel", (s * (bx1 + pin_out) / 2, cy, cz), "x", 0.034, pin_out - bx1, seg=12)
        m.cyl("steel", (s * (pin_out + 0.008), cy, cz), "x", 0.052, 0.016, seg=16)   # collar
        m.lathe("steel", (s * (pin_out + 0.016), cy, cz), "x", [(s * t, r) for t, r in
                ((0.0, 0.0), (0.0, 0.035), (0.022, 0.035), (0.022, 0.0))], seg=6)      # nut
    m.cyl("steel", (0, 0, 0), "x", 0.065, 2 * xi + 0.02, seg=16)


def eccentrics(m, gauge, crank_sign):
    """Stephenson gear on the front axle: two sheaves per side inside the frames (they turn
    with the axle; the rods and links are in valve_gear())."""
    p = planes(gauge)
    for s in (-1, 1):
        ang = 0.0 if s * crank_sign < 0 else math.pi / 2
        x0 = s * (p["frame_in"] - 0.06)
        for j, lead in enumerate((math.pi / 2 + 0.25, -math.pi / 2 - 0.25)):
            e = 0.035
            a = ang + lead
            m.cyl("steel", (x0 - s * 0.05 * j, e * math.cos(a), e * math.sin(a)), "x", 0.11, 0.04, seg=20)


def oil_cup(m, x, y, z, h=0.05):
    """A rod oil cup standing on (x, y, z)."""
    m.lathe("brass", (x, y, 0), "z", [(z - 0.005, 0.018), (z + h * 0.4, 0.016), (z + h * 0.5, 0.024),
                                       (z + h, 0.022), (z + h + 0.008, 0.012), (z + h + 0.012, 0.0)], seg=10)


def side_rod(m, gauge, s):
    """Side rod for side s, pivot at its middle; it translates with the crank pins."""
    x = s * planes(gauge)["side_rod"]
    half = WHEELBASE / 2
    bar(m, "steel", (-half + 0.06, 0), (half - 0.06, 0), 0.07, 0.035, x)
    bar(m, "steel", (-half + 0.25, 0), (half - 0.25, 0), 0.085, 0.028, x)    # I-section web flanges
    for y in (-half, half):
        m.cyl("steel", (x, y, 0), "x", 0.078, 0.048, seg=20)                 # bosses
        m.cyl("brass", (x, y, 0), "x", 0.045, 0.046, seg=16)                 # bushing (clear of the guide bars)
        oil_cup(m, x, y, 0.075)


def main_rod(m, gauge, s):
    """Main rod for side s: big end at the origin (rear crank pin), small end at +Y MAIN_ROD."""
    x = s * planes(gauge)["main_rod"]
    bar(m, "steel", (0.06, 0), (MAIN_ROD - 0.05, 0), 0.065, 0.035, x)
    bar(m, "steel", (0.24, 0), (MAIN_ROD - 0.22, 0), 0.08, 0.028, x)        # fluted middle
    # big end: strap, brasses, key and bolts
    m.box("steel", x - 0.026, x + 0.026, -0.10, 0.14, -0.09, 0.09)
    m.cyl("brass", (x, 0, 0), "x", 0.045, 0.058, seg=16)
    m.box("steel", x - 0.03, x + 0.03, 0.105, 0.125, -0.13, 0.11)            # cotter key
    for zz in (0.06, -0.06):
        m.cyl("steel", (x, 0.08, zz), "x", 0.012, 0.07, seg=6)
    oil_cup(m, x, 0.02, 0.09)
    # small end with its strap and oil cup
    m.box("steel", x - 0.024, x + 0.024, MAIN_ROD - 0.09, MAIN_ROD + 0.05, -0.055, 0.055)
    m.cyl("brass", (x, MAIN_ROD, 0), "x", 0.028, 0.054, seg=12)
    # (no oil cup on the small end: it works between the guide bars; the crosshead has one)


def crosshead(m, gauge, s):
    """Crosshead and piston rod for side s, pivot at the wrist pin."""
    x = s * planes(gauge)["cyl"]
    m.box("steel", x - 0.05, x + 0.05, -0.09, 0.09, -0.055, 0.055)
    m.box("steel", x - 0.065, x + 0.065, -0.10, 0.10, 0.07, 0.10)          # slippers on the bars
    m.box("steel", x - 0.065, x + 0.065, -0.10, 0.10, -0.10, -0.07)
    m.box("steel", x - 0.03, x + 0.03, -0.08, 0.08, 0.055, 0.07)
    m.box("steel", x - 0.03, x + 0.03, -0.08, 0.08, -0.07, -0.055)
    xm = s * planes(gauge)["main_rod"]
    m.cyl("steel", ((x + xm) / 2 + s * 0.01, 0, 0), "x", 0.026, abs(xm - x) + 0.06, seg=12)   # wrist pin
    m.cyl("steel", (xm + s * 0.04, 0, 0), "x", 0.03, 0.016, seg=6)          # its nut
    m.cyl("steel", (x, 0.30, 0), "y", 0.025, 0.42, seg=10)                  # piston rod
    m.cyl("steel", (x, 0.10, 0), "y", 0.04, 0.04, seg=10)                   # piston-rod nut
    oil_cup(m, x, -0.03, 0.10, 0.04)


# outside valve motion: the inside Stephenson gear works a rocker whose shaft crosses over the
# front driver, above its splasher and under the tank; the outside arm hangs down to the valve
# rod, which runs forward over the guides into the steam-chest gland. (It first stood beside the
# guide yoke in the crosshead's plane, its shaft through the front wheel: the crosshead, main
# rod and spokes all passed through it.)
Z_VALVE = Z_CYL + BORE / 2 + 0.06 + 0.07     # valve-rod line (gland on the steam chest back)
Y_ROCKER = Y_AXF
Z_ROCKER = Z_VALVE + 0.12                    # rocker shaft, over the splasher top (ZA + R + 0.11)
ROCKER_ARM = Z_VALVE - Z_ROCKER
VALVE_TRAVEL = 0.032                         # half travel at full gear (visual)


def rocker(m, gauge, s):
    """Rocker for side s, pivot at its shaft; the arm hangs down to the valve-rod pin."""
    p = planes(gauge)
    x = s * p["cyl"]
    bar(m, "steel", (0, 0), (0, ROCKER_ARM), 0.05, 0.03, x)
    m.cyl("steel", (x, 0, 0), "x", 0.04, 0.05, seg=12)
    m.cyl("steel", (x, 0, ROCKER_ARM), "x", 0.025, 0.06, seg=10)
    # shaft back to the frame (it turns with the rocker)
    x0, x1 = s * p["frame_out"], x
    m.cyl("steel", ((x0 + x1) / 2, 0, 0), "x", 0.028, abs(x1 - x0), seg=10)


def valve_rod(m, gauge, s):
    """Valve rod for side s, pivot at the rocker pin; it slides along Y into the gland."""
    x = s * planes(gauge)["cyl"]
    yl = Y_CYL0 + 0.02 - Y_ROCKER
    m.cyl("steel", (x, yl / 2 + 0.03, 0), "y", 0.016, yl - 0.02, seg=8)
    m.box("steel", x - 0.02, x + 0.02, -0.04, 0.07, -0.03, 0.03)            # fork on the rocker pin


def pose(theta, gauge):
    """Transforms of the moving parts at crank angle theta (radians): {name: (loc, rot_x)}.
    Left crank at theta, right crank at theta + 90 degrees."""
    out = {"wheels_f": ((0, Y_AXF, R), theta), "wheels_r": ((0, Y_AXR, R), theta)}
    zc, zr, zv = Z_CYL - DROP, Z_ROCKER - DROP, Z_VALVE - DROP
    for s, name in ((-1, "l"), (1, "r")):
        a = theta + (0 if s < 0 else math.pi / 2)
        py, pz = RC * math.cos(a), R + RC * math.sin(a)
        out["siderod_" + name] = ((0, (Y_AXF + Y_AXR) / 2 + py, pz), 0.0)
        cpy = Y_AXR + py
        xh = cpy + math.sqrt(MAIN_ROD ** 2 - (zc - pz) ** 2)
        out["mainrod_" + name] = ((0, cpy, pz), math.atan2(zc - pz, xh - cpy))
        out["crosshead_" + name] = ((0, xh, zc), 0.0)
        v = VALVE_TRAVEL * math.sin(a + 0.35)
        out["rocker_" + name] = ((0, Y_ROCKER, zr), -math.asin(v / ROCKER_ARM))
        out["valverod_" + name] = ((0, Y_ROCKER + v, zv), 0.0)
    if ARR == "042":
        # the truck frame stays square to the body here (the game turns it to the track); its
        # wheels roll with the drivers, turning faster for their size
        out["trailing"] = ((0, Y_AXT, R_T), 0.0)
        out["trailingwheels"] = ((0, Y_AXT, R_T), theta * R / R_T)
    out["coalload"] = ((0, 0, -DROP), 0.0)          # built about the body origin
    return out


def coal_drop():
    """How far the coal surface goes down from full to empty (the Coal clip)."""
    return porter_trailing.COAL_DROP if ARR == "042" else porter_details.BIN_COAL_DROP


# --- frames, cylinders, smokebox ---------------------------------------------

def frames(m, gauge):
    p = planes(gauge)
    for s in (-1, 1):
        x0, x1 = sorted((s * p["frame_in"], s * p["frame_out"]))
        # plate with horn gaps at the axles
        outline = [(Y_BEAM_R, 0.78), (Y_BEAM_F, 0.78), (Y_BEAM_F, 0.48), (Y_AXF + 0.16, 0.48),
                   (Y_AXF + 0.16, ZA - 0.13), (Y_AXF - 0.16, ZA - 0.13), (Y_AXF - 0.16, 0.48),
                   (Y_AXR + 0.16, 0.48), (Y_AXR + 0.16, ZA - 0.13), (Y_AXR - 0.16, ZA - 0.13),
                   (Y_AXR - 0.16, 0.48), (Y_BEAM_R, 0.48)]
        if ARR == "042":
            # behind the firebox the frames step up to a shallow sill under the deck (Nos. 37
            # and 48, p. 50 and 52), leaving the truck free to swing beneath
            outline[-1] = (Y_SILL0, 0.48)
            outline += [(Y_SILL0 - 0.30, Z_SILL_042), (Y_BEAM_R, Z_SILL_042)]
        m.xprism("body", outline, x0, x1)
        for ya in (Y_AXF, Y_AXR):
            # horn stay under the box, and the horn cheeks either side of the gap
            m.box("body", x0, x1, ya - 0.20, ya + 0.20, ZA - 0.16, ZA - 0.12)
            for yy in (ya - 0.17, ya + 0.17):
                xa, xc2 = sorted((s * (p["frame_out"]), s * (p["frame_out"] + 0.02)))
                m.box("body", xa, xc2, yy - 0.015, yy + 0.015, ZA - 0.14, 0.50)
    # cross-stretchers
    xi = p["frame_in"]
    # (the 0-4-2's rear one is its bolster over the trailing axle, porter_trailing.body_bolster)
    for y in (Y_BEAM_F - 0.3, (Y_AXF + Y_AXR) / 2) + (() if ARR == "042" else (Y_BEAM_R + 0.3,)):
        m.box("body", -xi, xi, y - 0.06, y + 0.06, 0.55, 0.75)


def splashers(m, gauge):
    """Splashers over the front drivers (No. 26): a curved sheet from the frame out over the
    tyre, a flat face plate above the crank throw, brass beading round the arc."""
    p = planes(gauge)
    rs = R + 0.10                                   # sheet radius about the axle (No. 26 stands well clear)
    zcut = 0.34                                     # face plate stops above the side-rod oil cups
    a0 = math.asin(zcut / rs)
    for sgn in (1, -1):
        xa = p["frame_out"]
        xf0, xf1 = p["wheel_out"] + 0.018, p["wheel_out"] + 0.024
        prof = [(xa, rs - 0.006), (xf1, rs - 0.006), (xf1, rs), (xa, rs), (xa, rs - 0.006)]
        m.lathe("body", (0, Y_AXF, ZA), "x", [(sgn * x, r) for x, r in prof], seg=24, a0=a0, a1=math.pi - a0)
        arc = [(Y_AXF + rs * math.cos(a), ZA + rs * math.sin(a))
               for a in [a0 + (math.pi - 2 * a0) * i / 24 for i in range(25)]]
        m.xprism("body", arc, *sorted((sgn * xf0, sgn * xf1)))
        bead = [(xf0 - 0.002, rs), (xf1 + 0.006, rs), (xf1 + 0.006, rs + 0.010), (xf0 - 0.002, rs + 0.010),
                (xf0 - 0.002, rs)]
        m.lathe("brass", (0, Y_AXF, ZA), "x", [(sgn * x, r) for x, r in bead], seg=24, a0=a0, a1=math.pi - a0)


def axleboxes(m, gauge):
    """Journal boxes and their lids, at the axles (true heights: not lowered with the body)."""
    p = planes(gauge)
    for s in (-1, 1):
        for ya in (Y_AXF, Y_AXR):
            xb0, xb1 = sorted((s * (p["frame_in"] - 0.04), s * (p["frame_out"] + 0.03)))
            m.box("body", xb0, xb1, ya - 0.12, ya + 0.12, R - 0.12, R + 0.14)
            xl0, xl1 = sorted((s * (p["frame_out"] + 0.03), s * (p["frame_out"] + 0.04)))
            m.box("body", xl0, xl1, ya - 0.09, ya + 0.09, R - 0.08, R + 0.10)


def beams(m, gauge):
    p = planes(gauge)
    hw = p["cyl"] + 0.16
    m.box("beam", -hw, hw, Y_BEAM_F, HALF, Z_BEAM0, Z_BEAM1)
    m.box("beam", -hw, hw, -TAIL, Y_BEAM_R, Z_BEAM0, Z_BEAM1)
    # iron end straps, top plate, and the cast drawheads with their open mouths
    for sgn in (1, -1):
        e = end_half(sgn)
        y0, y1 = sorted((sgn * (e - 0.004), sgn * (e + 0.008)))
        for xs in (-hw + 0.03, hw - 0.03):
            m.box("body", xs - 0.03, xs + 0.03, y0, y1, Z_BEAM0, Z_BEAM1)
        yb0, yb1 = sorted((sgn * (e - 0.20), sgn * e))
        m.box("body", -hw, hw, yb0, yb1, Z_BEAM1, Z_BEAM1 + 0.01)
        ya, yb = sorted((sgn * (e - 0.01), sgn * (e + 0.035)))
        m.box("body", -0.15, 0.15, ya, yb, ZC - 0.11, ZC - 0.07)
        m.box("body", -0.15, 0.15, ya, yb, ZC + 0.07, ZC + 0.11)
        m.box("body", -0.15, -0.11, ya, yb, ZC - 0.07, ZC + 0.07)
        m.box("body", 0.11, 0.15, ya, yb, ZC - 0.07, ZC + 0.07)
        yi0, yi1 = sorted((sgn * (e - 0.012), sgn * (e - 0.002)))
        m.box("interior", -0.11, 0.11, yi0, yi1, ZC - 0.07, ZC + 0.07)


def cylinders(m, gauge):
    p = planes(gauge)
    xc = p["cyl"]
    yc, ln = (Y_CYL0 + Y_CYL1) / 2, Y_CYL1 - Y_CYL0
    rc = BORE / 2 + 0.06
    for s in (-1, 1):
        x = s * xc
        m.cyl("body", (x, yc, Z_CYL), "y", rc, ln - 0.06, seg=24)
        for y in (Y_CYL0 + 0.02, Y_CYL1 - 0.02):
            m.cyl("body", (x, y, Z_CYL), "y", rc + 0.02, 0.05, seg=24)
        m.lathe("steel", (x, Y_CYL1, Z_CYL), "y", [(0, rc - 0.01), (0.03, rc - 0.03), (0.05, 0.06), (0.055, 0)], seg=24)
        # gland at the back cover
        m.cyl("steel", (x, Y_CYL0 - 0.03, Z_CYL), "y", 0.05, 0.06, seg=12)
        # slide-valve steam chest on top, and its lid
        m.box("body", x - 0.10, x + 0.10, Y_CYL0 + 0.05, Y_CYL1 - 0.05, Z_CYL + rc - 0.03, Z_CYL + rc + 0.17)
        m.box("body", x - 0.115, x + 0.115, Y_CYL0 + 0.03, Y_CYL1 - 0.03, Z_CYL + rc + 0.17, Z_CYL + rc + 0.20)
        m.cyl("steel", (x, Y_CYL0 - 0.02, Z_CYL + rc + 0.07), "y", 0.035, 0.05, seg=10)     # valve-rod gland
        # two-bar guides back to the yoke. The yoke is a bridge: a cross-bar from the frame over
        # the front splasher (under the tank, behind the rocker shaft) and a hanger down outside
        # the bars, between them and the main rod. (A plate across from the frame stood in the
        # side rod's path and the front crank pin passed through it.)
        y_yoke = Y_AXF + 0.07
        for dz in (0.085, -0.085):
            m.box("steel", x - 0.025, x + 0.025, y_yoke, Y_CYL0, Z_CYL + dz - 0.015, Z_CYL + dz + 0.015)
        xh0, xh1 = xc + 0.038, xc + 0.058
        zt0, zt1 = ZA + R + 0.13, ZA + R + 0.17           # over the splasher bead (ZA + R + 0.11)
        y0, y1 = y_yoke, y_yoke + 0.04
        m.box("body", *sorted((s * p["frame_out"], s * xh1)), y0, y1, zt0, zt1)      # cross-bar
        m.box("body", *sorted((s * xh0, s * xh1)), y0, y1, Z_CYL - 0.115, zt0)       # hanger
        for dz in (0.085, -0.085):                                                 # lugs to the bars
            m.box("body", *sorted((s * (xc + 0.025), s * xh0)), y0, y1, Z_CYL + dz - 0.02, Z_CYL + dz + 0.02)
        xa, xb = sorted((s * p["frame_out"], s * (p["frame_out"] + 0.03)))
        m.box("body", xa, xb, y0 - 0.03, y1 + 0.03, 0.70, zt1)                       # foot on the frame
    # saddle between the cylinders, carrying the smokebox
    m.box("body", -xc + 0.06, xc - 0.06, Y_CYL0 + 0.03, Y_CYL1 - 0.03, Z_CYL - 0.12, ZB - R_SMOKEBOX + 0.08)


def smokebox(m):
    yc = (Y_SB0 + Y_SB1) / 2
    m.cyl("smokebox", (0, yc, ZB), "y", R_SMOKEBOX, Y_SB1 - Y_SB0, seg=40)
    m.cyl("smokebox", (0, Y_SB1 - 0.02, ZB), "y", R_SMOKEBOX + 0.012, 0.04, seg=40)   # front ring
    # dished door, hinge straps, dart handle
    m.lathe("smokebox", (0, Y_SB1, ZB), "y",
            [(0, 0.37), (0.035, 0.365), (0.06, 0.30), (0.08, 0.18), (0.088, 0.0)], seg=40)
    for dz in (0.14, -0.14):
        m.box("body", 0.05, 0.40, Y_SB1 + 0.035, Y_SB1 + 0.06, ZB + dz - 0.022, ZB + dz + 0.022)
    m.cyl("steel", (0, Y_SB1 + 0.10, ZB), "y", 0.02, 0.06, seg=8)
    m.box("steel", -0.10, 0.10, Y_SB1 + 0.12, Y_SB1 + 0.14, ZB - 0.012, ZB + 0.012)
    # number plate boss on the door
    m.cyl("brass", (0, Y_SB1 + 0.075, ZB + 0.22), "y", 0.09, 0.012, seg=24)


def tank_section(inset=0.0, n_arc=36):
    """(x, z) round the tank section: straight sides, the arch over the boiler, a flat bottom."""
    r = R_TANK - inset
    pts = [(r, Z_TANK_BOT + inset)] + [(r, Z_TANK_BOT + (ZB - Z_TANK_BOT) * k / 6) for k in range(1, 6)]
    pts += [(r * math.cos(math.pi * i / n_arc), ZB + r * math.sin(math.pi * i / n_arc)) for i in range(n_arc + 1)]
    pts += [(-r, Z_TANK_BOT + (ZB - Z_TANK_BOT) * k / 6) for k in range(5, 0, -1)]
    pts += [(-r, Z_TANK_BOT + inset), (-r * 0.5, Z_TANK_BOT + inset), (r * 0.5, Z_TANK_BOT + inset)]
    return pts


Z_TANK_MID = (Z_TANK_BOT + Z_TANK_TOP) / 2


def tank_end(z, front):
    """y of a tank end at height z: a vertical plate, rounded back over TANK_EDGE at top and bottom."""
    d = max(z - (Z_TANK_TOP - TANK_EDGE), (Z_TANK_BOT + TANK_EDGE) - z, 0.0)
    off = TANK_EDGE * (1 - math.sqrt(max(0.0, 1 - (min(d, TANK_EDGE) / TANK_EDGE) ** 2)))
    return Y_TANK1 - off if front else Y_TANK0 + off


def saddle_tank(m):
    us = [0.0, 0.006] + [0.02 + 0.96 * i / 24 for i in range(25)] + [0.994, 1.0]
    ins = [0.03, 0.01] + [0.0] * 25 + [0.01, 0.03]
    rings = []
    for u, inset in zip(us, ins):
        sec = tank_section(inset)
        rings.append([(x, tank_end(z, False) + (tank_end(z, True) - tank_end(z, False)) * u, z) for x, z in sec])
    ends = []
    for ring, front in ((rings[0], False), (rings[-1], True)):
        c = (0.0, tank_end(Z_TANK_MID, front) + (-0.01 if front else 0.01), Z_TANK_MID)
        n = len(ring)
        ends += [[c, ring[(k + 1) % n], ring[k]] if front else [c, ring[k], ring[(k + 1) % n]] for k in range(n)]
    m.loft("body", rings, caps=ends)                  # one closed piece (see Mesh.loft)
    # bottom angle along each side
    for s in (-1, 1):
        x0, x1 = sorted((s * (R_TANK - 0.01), s * (R_TANK + 0.015)))
        m.box("body", x0, x1, Y_TANK0 + TANK_BULGE, Y_TANK1 - TANK_BULGE, Z_TANK_BOT, Z_TANK_BOT + 0.04)
    # bare boiler between the tank and the cab, with a band
    m.cyl("body", (0, (Y_CAB0 + Y_TANK0 + 0.3) / 2, ZB), "y", 0.45, Y_TANK0 + 0.3 - Y_CAB0, seg=36)
    m.cyl("steel", (0, Y_CAB0 + 0.12, ZB), "y", 0.455, 0.035, seg=36)


def headlight(m, y_face, zb, facing=1):
    """Oil box headlight standing on zb, glass at y_face, facing +Y (1) or -Y (-1): a Russia-iron
    case open at the front, a brass door frame with a square pane, silvered reflector and burner
    inside, number boards in the sides, an overhanging roof with a capped chimney and a bail."""
    def Y(d):
        return y_face - facing * d

    def yy(d0, d1):
        return sorted((Y(d0), Y(d1)))

    z0, z1, t, hw = zb + 0.04, zb + 0.32, 0.008, 0.13
    zc = zb + 0.18
    for s in (-1, 1):                                                          # sides
        m.box("lampcase", *sorted((s * (hw - t), s * hw)), *yy(0.0, 0.24), z0, z1)
    m.box("lampcase", -hw, hw, *yy(0.0, 0.24), z0, z0 + t)                    # bottom
    m.box("lampcase", -hw, hw, *yy(0.0, 0.24), z1 - t, z1)                    # top
    m.box("lampcase", -hw, hw, *yy(0.232, 0.24), z0, z1)                      # back door
    m.box("interior", -hw + t, hw - t, *yy(0.115, 0.12), z0 + t, z1 - t)      # behind the reflector
    # reflector dish, its rim, burner and wick
    m.lathe("chrome", (0, Y(0.005), zc), "y", [(-facing * 0.0, 0.105), (-facing * 0.03, 0.09),
                                              (-facing * 0.07, 0.055), (-facing * 0.105, 0.012),
                                              (-facing * 0.11, 0.0)], seg=28)
    m.lathe("brass", (0, Y(0.005), zc), "y", [(0.0, 0.112), (facing * 0.006, 0.112),
                                             (facing * 0.006, 0.100), (0.0, 0.100)], seg=28, cap=False)
    m.cyl("brass", (0, Y(0.08), zc - 0.05), "z", 0.025, 0.06, seg=10)
    m.cyl("lamp", (0, Y(0.08), zc - 0.005), "z", 0.012, 0.03, seg=8)
    # front door: brass frame round a square pane, hinged on one side, a latch on the other
    fi = 0.105
    for a0, a1, b0, b1 in ((-hw, hw, z0, z0 + 0.025), (-hw, hw, z1 - 0.025, z1),
                           (-hw, -fi, z0 + 0.025, z1 - 0.025), (fi, hw, z0 + 0.025, z1 - 0.025)):
        m.box("brass", a0, a1, *yy(-0.014, 0.0), b0, b1)
    m.box("glass", -fi, fi, *yy(-0.009, -0.005), z0 + 0.025, z1 - 0.025)
    for zh in (z0 + 0.05, z1 - 0.05):
        m.cyl("brass", (-hw - 0.004, Y(-0.007), zh), "z", 0.007, 0.04, seg=8)
    m.cyl("brass", (hw - 0.01, Y(-0.022), zc), "y", 0.009, 0.016, seg=8)
    # number boards in the sides, framed in brass
    for s in (-1, 1):
        da, db = 0.05, 0.19
        m.box("glass", *sorted((s * hw, s * (hw + 0.003))), *yy(da, db), zc - 0.06, zc + 0.06)
        for a0, a1, b0, b1 in ((da - 0.012, db + 0.012, zc - 0.072, zc - 0.06),
                               (da - 0.012, db + 0.012, zc + 0.06, zc + 0.072),
                               (da - 0.012, da, zc - 0.06, zc + 0.06), (db, db + 0.012, zc - 0.06, zc + 0.06)):
            m.box("brass", *sorted((s * hw, s * (hw + 0.008))), *yy(a0, a1), b0, b1)
        # brass corner beads down the back edges and a band round the foot
        m.box("brass", *sorted((s * (hw - 0.002), s * (hw + 0.006))), *yy(0.226, 0.246), z0, z1)
        m.box("brass", *sorted((s * hw, s * (hw + 0.004))), *yy(0.0, 0.24), z0, z0 + 0.018)
    m.box("brass", -hw, hw, *yy(0.24, 0.244), z0, z0 + 0.018)
    m.cyl("brass", (0.07, Y(0.248), zc), "y", 0.01, 0.016, seg=8)            # back door knob
    # roof: overhanging lid with a raised vent hood, chimney with a cap, carrying bail
    m.box("lampcase", -hw - 0.02, hw + 0.02, *yy(-0.035, 0.265), z1, z1 + 0.014)
    m.box("lampcase", -0.09, 0.09, *yy(0.02, 0.22), z1 + 0.014, z1 + 0.034)
    m.box("brass", -hw - 0.022, hw + 0.022, *yy(-0.037, 0.267), z1 + 0.004, z1 + 0.010)
    m.lathe("lampcase", (0, Y(0.16), 0), "z",
            [(z1 + 0.03, 0.035), (z1 + 0.11, 0.035), (z1 + 0.115, 0.062), (z1 + 0.135, 0.062),
             (z1 + 0.17, 0.0)], seg=16)
    tube(m, "steel", [(-0.07, Y(0.05), z1 + 0.034), (-0.07, Y(0.05), z1 + 0.09),
                      (0.07, Y(0.05), z1 + 0.09), (0.07, Y(0.05), z1 + 0.034)], 0.006, seg=6)
    m.box("body", -0.07, 0.07, *yy(0.06, 0.18), zb, z0)                        # bracket


def top_fittings(m, stack):
    # steam dome at the rear of the tank
    m.lathe("body", (0, Y_DOME, 0), "z",
            [(Z_TANK_TOP - 0.10, 0.30), (Z_TANK_TOP - 0.01, 0.29), (Z_TANK_TOP + 0.04, 0.23),
             (Z_TANK_TOP + 0.07, 0.205), (Z_TANK_TOP + 0.36, 0.205), (Z_TANK_TOP + 0.42, 0.19),
             (Z_TANK_TOP + 0.47, 0.15), (Z_TANK_TOP + 0.50, 0.08), (Z_TANK_TOP + 0.51, 0.0)], seg=32)
    # pop safety valve on the dome
    m.lathe("brass", (0, Y_DOME, 0), "z",
            [(Z_TANK_TOP + 0.49, 0.04), (Z_TANK_TOP + 0.60, 0.035), (Z_TANK_TOP + 0.62, 0.05),
             (Z_TANK_TOP + 0.65, 0.0)], seg=12)
    # filler hatch at the front of the tank
    m.lathe("body", (0, Y_FILLER, 0), "z",
            [(Z_TANK_TOP - 0.05, 0.19), (Z_TANK_TOP + 0.05, 0.185), (Z_TANK_TOP + 0.05, 0.205),
             (Z_TANK_TOP + 0.08, 0.205), (Z_TANK_TOP + 0.10, 0.0)], seg=28)
    # bell in a yoke
    zt = Z_TANK_TOP - 0.02
    m.box("body", -0.16, 0.16, Y_BELL - 0.06, Y_BELL + 0.06, zt, zt + 0.04)
    m.box("body", -0.05, 0.05, Y_BELL - 0.04, Y_BELL + 0.04, zt + 0.04, zt + 0.12)      # pedestal
    zb0 = zt + 0.10
    for s in (-1, 1):
        m.box("body", s * 0.13 - 0.018, s * 0.13 + 0.018, Y_BELL - 0.025, Y_BELL + 0.025, zt + 0.08, zb0 + 0.36)
    m.box("body", -0.15, 0.15, Y_BELL - 0.03, Y_BELL + 0.03, zt + 0.08, zt + 0.11)
    m.lathe("brass", (0, Y_BELL, 0), "z",
            [(zb0 + 0.12, 0.115), (zb0 + 0.14, 0.11), (zb0 + 0.22, 0.075), (zb0 + 0.30, 0.06),
             (zb0 + 0.33, 0.03), (zb0 + 0.34, 0.0)], seg=24)
    m.box("body", -0.15, 0.15, Y_BELL - 0.015, Y_BELL + 0.015, zb0 + 0.30, zb0 + 0.33)
    if stack:
        STACKS[stack](m)
    # headlights: on the smokebox front, over the door (No. 246), and on the cab roof at the back
    zs = ZB + R_SMOKEBOX - 0.03
    m.box("body", -0.06, 0.06, Y_SB1 - 0.14, Y_SB1 - 0.02, zs - 0.03, zs + 0.03)
    headlight(m, Y_SB1 + 0.16, zs, 1)
    headlight(m, Y_CAB1 - 0.10, Z_CROWN + 0.04, -1)
    # whistle on the cab roof front
    m.lathe("brass", (0, Y_CAB0 - 0.18, 0), "z",
            [(Z_CROWN - 0.02, 0.025), (Z_CROWN + 0.06, 0.025), (Z_CROWN + 0.06, 0.045),
             (Z_CROWN + 0.22, 0.04), (Z_CROWN + 0.25, 0.05), (Z_CROWN + 0.27, 0.0)], seg=16)


# --- stacks (catalogue p. 11-12) --------------------------------------------------

Z_STACK0 = ZB + R_SMOKEBOX - 0.06


def _stack(m, prof):
    """Lathe a stack about its axis; profile (z above the smokebox top, r), then a dark bore."""
    pts = [(Z_STACK0 + z, r) for z, r in prof]
    top_z, top_r = pts[-1]
    pts += [(top_z, top_r - 0.03), (top_z - 0.25, top_r - 0.03)]
    m.lathe("body", (0, Y_STACK, 0), "z", pts, seg=32)
    m.cyl("interior", (0, Y_STACK, top_z - 0.24), "z", top_r - 0.031, 0.02, seg=24)


def _base(h=0.0):
    return [(-0.04, 0.26), (0.03, 0.24), (0.07, 0.17), (0.10 + h, 0.145)]


def stack_straight(m):
    """No. 2: straight stack with cast top."""
    top = H_EXTREME + DROP - Z_STACK0
    _stack(m, _base() + [(top - 0.10, 0.145), (top - 0.07, 0.175), (top - 0.02, 0.19), (top, 0.19)])


def stack_taper(m):
    """No. 1: taper stack, wider at the top (coal)."""
    top = H_EXTREME + DROP - Z_STACK0
    _stack(m, _base() + [(top - 0.08, 0.20), (top - 0.06, 0.225), (top, 0.225)])


def stack_diamond(m):
    """No. 3: old-style diamond stack with cast cone."""
    top = H_EXTREME + DROP - Z_STACK0 + 0.05
    _stack(m, _base() + [(top - 0.55, 0.145), (top - 0.30, 0.36), (top - 0.10, 0.36),
                         (top - 0.02, 0.20), (top, 0.20)])


def stack_balloon(m):
    """No. 4: balloon stack with spiral cone (wood)."""
    top = H_EXTREME + DROP - Z_STACK0 + 0.10
    _stack(m, _base() + [(top - 0.75, 0.145), (top - 0.45, 0.40), (top - 0.12, 0.44),
                         (top - 0.06, 0.46), (top - 0.03, 0.45), (top, 0.38)])


def stack_sunflower(m):
    """No. 5: sunflower stack, shallow flared top (hard wood)."""
    top = H_EXTREME + DROP - Z_STACK0
    _stack(m, _base() + [(top - 0.40, 0.15), (top - 0.20, 0.24), (top - 0.08, 0.40),
                         (top - 0.03, 0.42), (top, 0.40)])


STACKS = {"straight": stack_straight, "taper": stack_taper, "diamond": stack_diamond,
          "balloon": stack_balloon, "sunflower": stack_sunflower}


# --- cab ----------------------------------------------------------------------------

def wall_x(m, mat, x, t, y0, y1, z0, z1, holes, glass=None):
    """A wall in the plane x (thickness t) from y0 to y1 (y0 > y1 fine), z0..z1, with
    rectangular holes [(ya, yb, za, zb)]; built as strips so the holes stay open."""
    ylo, yhi = sorted((y0, y1))
    xa, xb = sorted((x - t / 2, x + t / 2))
    cuts = sorted({ylo, yhi, *[v for h in holes for v in sorted(h[:2])]})
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        zs = [(z0, z1)]
        for h in holes:
            ha, hb = sorted(h[:2])
            if ha <= mid <= hb:
                zs = [(lo, hi) for lo0, hi0 in zs for lo, hi in ((lo0, min(hi0, h[2])), (max(lo0, h[3]), hi0))
                      if hi - lo > 1e-4]
        for lo, hi in zs:
            m.box(mat, xa, xb, a, b, lo, hi)
    for h in holes:
        ha, hb = sorted(h[:2])
        if glass and h[2] > z0 + 0.05:
            m.box(glass, x - 0.003, x + 0.003, ha, hb, h[2], h[3])


def wall_y(m, mat, y, t, x0, x1, z0, z1, holes, glass=None):
    """Same as wall_x for a wall across the cab (plane y), holes [(xa, xb, za, zb)]."""
    xlo, xhi = sorted((x0, x1))
    ya, yb = sorted((y - t / 2, y + t / 2))
    cuts = sorted({xlo, xhi, *[v for h in holes for v in sorted(h[:2])]})
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        zs = [(z0, z1)]
        for h in holes:
            ha, hb = sorted(h[:2])
            if ha <= mid <= hb:
                zs = [(lo, hi) for lo0, hi0 in zs for lo, hi in ((lo0, min(hi0, h[2])), (max(lo0, h[3]), hi0))
                      if hi - lo > 1e-4]
        for lo, hi in zs:
            m.box(mat, a, b, ya, yb, lo, hi)
    if glass:
        for h in holes:
            m.box(glass, h[0], h[1], y - 0.003, y + 0.003, h[2], h[3])


Z_WIN0, Z_WIN1 = 1.86, 2.36


def backhead(m, gauge):
    """Firebox, backhead and the crew's view: boiler in the cab, fire door, the ash pan."""
    p = planes(gauge)
    yb = Y_CAB0 - 0.75                                   # backhead face
    m.cyl("body", (0, (Y_CAB0 + yb) / 2, ZB), "y", 0.47, Y_CAB0 - yb, seg=32)
    m.box("body", -0.47, 0.47, yb, Y_CAB0, Z_FLOOR, ZB)
    # firebox and ash pan below the floor, between the frames
    xi = p["frame_in"] - 0.01
    m.box("body", -xi, xi, yb, Y_CAB0, ZA + 0.10, Z_FLOOR - 0.04)


def steps_and_rails(m, gauge_name):
    hw = CAB_HW[gauge_name]
    gauge = GAUGES[gauge_name]
    for s in (-1, 1):
        # grab irons at the doorway (the crew boards at the back, from the rear end's steps)
        yg = Y_CAB1 - 0.06
        xg = s * 0.33
        tube(m, "steel", [(xg, Y_CAB1, Z_FLOOR + 0.15), (xg, yg, Z_FLOOR + 0.15),
                          (xg, yg, Z_WIN1 - 0.05), (xg, Y_CAB1, Z_WIN1 - 0.05)], 0.012)
        # handrail along the tank
        xr = s * (R_TANK + 0.07)
        zr = ZB + 0.12
        tube(m, "steel", [(s * R_TANK, Y_TANK0 + 0.06, zr), (xr, Y_TANK0 + 0.06, zr),
                          (xr, Y_TANK1 - 0.08, zr), (s * R_TANK, Y_TANK1 - 0.08, zr)], 0.012)
        # injector steam pipe from the dome down the tank side (No. 26)
        pts = []
        for i in range(13):
            a = math.pi / 2 - (math.pi / 2) * i / 12 * 0.98
            r = R_TANK + 0.03
            pts.append((s * (0.20 + (r * math.cos(a) - 0.20) * min(1, i / 3)), Y_DOME - 0.20 - 0.03 * i,
                        ZB + r * math.sin(a) if i >= 2 else Z_TANK_TOP + 0.05))
        xi, yi, zi = porter_details.injector_pos(hw)
        ys = yi + 0.08 if ARR == "042" else yi - 0.06      # the branch it feeds (see plumbing)
        pts.append((s * (R_TANK + 0.03), ys if ARR == "042" else Y_CAB0 + 0.04, Z_TANK_BOT - 0.04))
        pts.append((s * xi, ys, zi + 0.16))
        pts.append((s * xi, ys, zi + 0.09))
        tube(m, "brass", pts, 0.02)
        # sand pipes ahead of the front wheels
        tube(m, "body", [(s * planes(gauge)["frame_out"], Y_AXF + 0.30, 0.70),
                         (s * (planes(gauge)["wheel_in"] + 0.05), Y_AXF + R + 0.03, 0.10 + DROP)], 0.015)


def rails(m, gauge, n=0):
    for s in (-1, 1):
        x = s * (gauge / 2 + 0.03)
        m.box("rail", x - 0.03, x + 0.03, -4, 4, -0.12, 0.0)
    for i in range(-7, 8):
        m.box("ties", -gauge / 2 - 0.45, gauge / 2 + 0.45, i * 0.55 - 0.1, i * 0.55 + 0.1, -0.30, -0.12)


# --- assembly -------------------------------------------------------------------------

CRANK_SIGN = 1


def build(gauge_name, stack, theta, mats, with_rails=False, cab="wood", front="steps", rear="steps", arr="040"):
    """The engine. The game swaps the stack, the cab and the end equipment as separate models
    (see part()); pass None for any of them to leave it out, as the export does. arr "042"
    builds the back-truck version (porter_trailing.py)."""
    set_arrangement(arr)
    g = GAUGES[gauge_name]
    m = Mesh()
    frames(m, g)
    splashers(m, g)
    beams(m, g)
    cylinders(m, g)
    smokebox(m)
    saddle_tank(m)
    top_fittings(m, None)
    porter_cab.cab_floor(m, gauge_name)
    backhead(m, g)
    steps_and_rails(m, gauge_name)
    porter_details.all_details(m, gauge_name)
    if ARR == "042":
        porter_trailing.body_parts(m, gauge_name)
    body = m.finish("body", mats)
    for ob in body:
        ob.location.z -= DROP
    axleboxes(m, g)
    porter_details.unsprung_details(m, g, planes(g))
    body += m.finish("axleboxes", mats)
    moving = {}
    for name in ("wheels_f", "wheels_r"):
        wheelset(m, g, CRANK_SIGN, main=(name == "wheels_r"))
        if name == "wheels_f":
            eccentrics(m, g, CRANK_SIGN)
        moving[name] = m.finish(name, mats)
    if ARR == "042":
        porter_trailing.trailing_truck(m, g)
        moving["trailing"] = m.finish("trailing", mats)
        porter_trailing.trailing_wheelset(m, g)
        moving["trailingwheels"] = m.finish("trailingwheels", mats)
    if ARR == "042":
        porter_trailing.coal_load(m, gauge_name)
    else:
        porter_details.bin_coal(m, gauge_name)
    moving["coalload"] = m.finish("coalload", mats)
    for side, name in ((-1, "l"), (1, "r")):
        for part_, fn in (("siderod", side_rod), ("mainrod", main_rod), ("crosshead", crosshead),
                          ("rocker", rocker), ("valverod", valve_rod)):
            fn(m, g, side)
            moving[part_ + "_" + name] = m.finish(part_ + "_" + name, mats)
    for name, objs in porter_details.controls(m, gauge_name, mats).items():
        moving[name] = objs
    tr = pose(math.radians(theta), g)
    for name, (loc, rx) in porter_details.control_pose().items():   # meshes are built about x = 0
        tr[name] = ((loc[0], loc[1], loc[2] - DROP), rx)
    for name, objs in moving.items():
        loc, rx = tr[name]
        for ob in objs:
            ob.location = loc
            ob.rotation_euler = (rx, 0, 0)
    extra = []
    if with_rails:
        rails(m, g)
        extra = m.finish("rails", mats)
    parts = []
    for kind, choice in (("stack", stack), ("cab", cab), ("end", front)):
        if choice:
            parts += part(kind, choice, gauge_name, mats)
    if rear:
        for ob in part("end", rear, gauge_name, mats, name="rear"):
            ob.rotation_euler = (0, 0, math.pi)          # the game turns the same model round
            ob.location.y -= TAIL - HALF                 # and sets it back to this engine's rear beam
            parts.append(ob)
    allobjs = body + parts + [o for v in moving.values() for o in v]
    smooth(allobjs)
    return allobjs, extra


def part(kind, choice, gauge_name, mats, name=None):
    """One swappable part (kind 'stack', 'cab' or 'end'), in the engine's own coordinates."""
    m = Mesh()
    if kind == "stack":
        STACKS[choice](m)
    elif kind == "cab":
        porter_cab.CABS[choice](m, gauge_name)
    else:
        porter_ends.ENDS[choice](m, GAUGES[gauge_name])
    objs = m.finish(name or f"{kind}-{choice}", mats)
    for ob in objs:
        ob.location.z -= DROP
    return objs


# model names of the parts (stacks are the same for every gauge)
def part_model(kind, choice, gauge_name):
    return f"ir-stack-{choice}" if kind == "stack" else f"ir-{kind}-{choice}-{gauge_name}"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--side")
    p.add_argument("--front")
    p.add_argument("--gauge", default="3ft", choices=sorted(GAUGES))
    p.add_argument("--stack", default="straight", choices=sorted(STACKS))
    p.add_argument("--cab", default="wood", choices=["wood", "steel"])
    p.add_argument("--front-end", dest="front_end", default="steps")
    p.add_argument("--rear-end", dest="rear", default="steps")
    p.add_argument("--theta", type=float, default=30.0)
    p.add_argument("--arr", default="040", choices=["040", "042"])
    p.add_argument("--cam", default="-128,9,8.5,0.0,1.25", help="azimuth,elevation,dist,target y,target z")
    p.add_argument("--tex", action="store_true", help="dress with the baked textures (texbake.py)")
    p.add_argument("--size", default="1600,1000")
    p.add_argument("--lens", type=float, default=50)
    o = p.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    objs, extra = build(o.gauge, o.stack, o.theta, mats, with_rails=True, cab=o.cab, front=o.front_end,
                        rear=o.rear, arr=o.arr)
    if o.tex:
        import texbake
        texbake.dress(objs, o.arr, o.rear, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack", "Textures"))
    if o.render:
        preview(o.render, view=tuple(float(v) for v in o.cam.split(",")),
                size=tuple(int(v) for v in o.size.split(",")), lens=o.lens,
                hdri="courtyard.exr" if o.tex else None)
    if o.side:
        for ob in extra:
            ob.hide_render = True
        if o.arr == "042":
            preview(o.side, side=True, size=(2500, 1300), ortho=6.7, view=(0, 0, 0, -0.80, 0))
        else:
            preview(o.side, side=True, size=(2000, 1300), ortho=5.2)
    if o.front:
        for ob in extra:
            ob.hide_render = False
        preview(o.front, view=(180, 3, 9, 0, 1.4), size=(1000, 1000), lens=60)
    print(f"main rod {MAIN_ROD:.3f} m, crosshead mid {XH_MID:.3f}, axles {Y_AXF:.3f} {Y_AXR:.3f}")


# last: these import this module back for its numbers
import porter_details  # noqa: E402
import porter_cab  # noqa: E402
import porter_ends  # noqa: E402
import porter_trailing  # noqa: E402

if __name__ == "__main__":
    main()
