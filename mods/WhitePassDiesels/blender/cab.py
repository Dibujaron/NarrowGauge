"""Cab interior shared by both locos: lining, floor, control stand with moving
levers, gauge panel, seats, electrical cabinet.

No photo of either cab's inside was found (README.md "Cab"). From evidence: the
shell and windows, the engineer on the right at the side window (whitepassfan.net,
90 in 1990) and the DL-535E's 26-L brakes (Alco data sheet MI-10120). The furniture
is a plausible stand-in for a 1950s-60s export diesel, not a copy of either cab.

Coordinates as shovelnose.py (x right, y forward, z up). tools/definitions.py
imports LOCOS and CONTROLS for the matching game components, so this file must load
without Blender: bpy and the mesh helpers are imported inside the functions.

The game seats the player's eyes 0.78 m above a Seat (its feet 0.47 below it and
eyeHeightSeated 1.25), so a seat is placed from the eye height wanted.
"""
import math

EYE = 0.78                      # eye height over the Seat component
SEAT_X = 0.74

# Per loco: yb the back wall (inside), eye the seated eye (y, z), floor, hw the inside
# half-width, roof the inside roof height on the centre line, switch the headlight switch (y, z)
LOCOS = {
    "shovelnose": dict(yb=3.87, eye=(4.85, 2.88), floor=1.40, hw=1.398, roof=3.728, switch=(5.30, 2.95)),
    "dl535e": dict(yb=2.17, eye=(2.99, 3.22), floor=1.75, hw=1.398, roof=3.91, switch=(3.70, 3.02)),
}

# Moving parts. pivot: x, then y and z from the eye; axis: "x" (swings fore and aft) or "z"
# (sweeps flat); handle: the lever's direction at value 0 (x, y, z); length; degrees over the
# control's travel, positive = Unity's sense about car right / up: top forward / clockwise
# from above.
CONTROLS = {
    # idle forward, notch 8 pulled back; reverser forward = lever forward
    "throttle": dict(purpose="Throttle", name="Throttle", pivot=(0.45, 0.40, -0.55), axis="x",
                     handle=(0, 0.50, 0.866), length=0.20, degrees=-60.0),
    "reverser": dict(purpose="Reverser", name="Reverser", pivot=(0.45, 0.60, -0.68), axis="x",
                     handle=(0, -0.42, 0.907), length=0.15, degrees=50.0),
    "horn": dict(purpose="Whistle", name="Horn", pivot=(0.45, 0.23, -0.52), axis="x",
                 handle=(0, 0.17, 0.985), length=0.12, degrees=-20.0, momentary=True),
    # brake valve handles sweep toward the engineer, from the left (release) to the right
    "trainbrake": dict(purpose="TrainBrake", name="Train Brake", pivot=(0.63, 0.62, -0.46), axis="z",
                       handle=(-0.94, -0.34, 0), length=0.19, degrees=-100.0),
    "independent": dict(purpose="LocomotiveBrake", name="Independent Brake", pivot=(0.88, 0.62, -0.53), axis="z",
                        handle=(-0.94, -0.34, 0), length=0.15, degrees=-80.0),
    # a click toggle on the game's "bell" key, as the SD7's bell valve
    "bellvalve": dict(purpose="Bell", name="Bell", pivot=(0.30, 0.22, -0.40), axis="x",
                      handle=(0, -0.50, 0.866), length=0.06, degrees=60.0, toggle=True),
}
# gauge faces on the sloped panel: x, style, scale
PANEL = dict(dy=0.80, dz=-0.37, tilt=25.0, x0=0.16, x1=0.94, h=0.19, d=0.10)
GAUGES = [(0.27, "DualBrakeBlackReservoirMainEq", 0.45), (0.42, "DualBrakeBlackCylinderLine", 0.45),
          (0.59, "AmpsArc1000", 1.0), (0.78, "Speedometer100", 0.50)]


def pivot(loco, part):
    x, dy, dz = CONTROLS[part]["pivot"]
    ey, ez = LOCOS[loco]["eye"]
    return x, ey + dy, ez + dz


def seat(loco):
    """(y, z) of the Seat components: the top of the cushion."""
    ey, ez = LOCOS[loco]["eye"]
    return ey, ez - EYE


def panel_frame(loco):
    """Centre of the gauge panel's face, its up and outward (toward the engineer) in (y, z)."""
    ey, ez = LOCOS[loco]["eye"]
    t = math.radians(PANEL["tilt"])
    return (ey + PANEL["dy"], ez + PANEL["dz"]), (math.sin(t), math.cos(t)), (-math.cos(t), math.sin(t))


def clip_lines(loco):
    """One line per moving part for tools/LocoHeadlessBuild.cs: part|axis|degrees|toggle"""
    return [f"{k}|{c['axis']}|{c['degrees']}|{int(c.get('toggle', False))}" for k, c in CONTROLS.items()]


# --- Blender side -------------------------------------------------------------

MATS = {"cabwall": "Cab Interior", "cabdark": "Cab Equipment", "cabfloor": "Cab Floor", "cabseat": "Cab Seat",
        "steel": "Steel", "black": "Interior", "red": "Marker"}
PREVIEW = {"cabwall": (0.37, 0.43, 0.33), "cabdark": (0.05, 0.055, 0.05), "cabfloor": (0.03, 0.025, 0.02),
           "cabseat": (0.02, 0.03, 0.022), "steel": (0.3, 0.3, 0.3), "black": (0.02, 0.02, 0.02),
           "red": (0.35, 0.02, 0.01)}


def materials(preview):
    import bpy
    out = {}
    for key, name in MATS.items():
        if preview:
            m = bpy.data.materials.new("cab_" + key)
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*PREVIEW[key], 1)
            b.inputs["Roughness"].default_value = 0.6
        else:
            m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        out[key] = m
    return out


def line_shell(ob, inside, yb, floor, mat):
    """The faces of the dark shell lining that bound the cab, cut at the back wall and the
    floor, become the cab's painted wall. ob: the "interior" object; inside(x, y, z): in the
    cab's space, clear of the shell and the window reveals."""
    import bmesh
    import bpy
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for co, no in (((0, yb, 0), (0, 1, 0)), ((0, 0, floor), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    pick = []
    for f in bm.faces:
        c = f.calc_center_median()
        p = c + f.normal * 0.02
        if c.y > yb and c.z > floor and inside(*p):
            pick.append(f)
    new = bm.copy()
    keep = {f.index for f in pick}
    bm.faces.index_update()
    new.faces.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    keep = {f.index for f in pick}
    bmesh.ops.delete(new, geom=[f for i, f in enumerate(new.faces) if i not in keep], context="FACES")
    bmesh.ops.delete(bm, geom=pick, context="FACES")
    bm.to_mesh(ob.data)
    me = bpy.data.meshes.new("cab_lining")
    new.to_mesh(me)
    me.materials.append(mat)
    wall = bpy.data.objects.new("cab_lining", me)
    bpy.context.scene.collection.objects.link(wall)
    print(f"cab lining: {len(pick)} faces")
    bm.free()
    new.free()
    return wall


def seat_mesh(m, x, y, z, floor, back=True):
    m.cyl("steel", (x, y, (floor + z - 0.10) / 2), "z", 0.045, z - 0.10 - floor, seg=12)
    m.cyl("steel", (x, y, floor + 0.015), "z", 0.17, 0.03, seg=16)
    m.box("steel", x - 0.17, x + 0.17, y - 0.17, y + 0.17, z - 0.12, z - 0.09)

    def pad(c, u, v, d, w, h, t):
        from shovelnose import rounded_rect
        r = [rounded_rect(w - k, h - k, 0.05) for k in (0.03, 0.0, 0.0, 0.03)]
        rings = [[c + a * u + b * v + o * d for a, b in ring] for ring, o in zip(r, (0.0, 0.02, t - 0.02, t))]
        m.loft("cabseat", rings)
        m.faces("cabseat", [rings[0][::-1], rings[-1]])
    from mathutils import Vector
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    pad(Vector((x, y, z - 0.09)), X, Y, Z, 0.44, 0.42, 0.09)
    if back:
        lean = Vector((0, -0.17, 0.985))
        pad(Vector((x, y - 0.21, z + 0.24)), X, lean, lean.cross(X), 0.42, 0.40, 0.07)
        for s in (-1, 1):
            m.box("steel", x + s * 0.12 - 0.015, x + s * 0.12 + 0.015, y - 0.215, y - 0.19, z - 0.10, z + 0.12)


def furniture(m, loco, front):
    """Everything fixed. front(x, z): y of the front wall's inside at x, z."""
    from mathutils import Vector
    L = LOCOS[loco]
    yb, fl, hw = L["yb"], L["floor"], L["hw"]
    ey, ez = L["eye"]
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    # floor, to the front wall's own line
    n = 24
    xs = [-hw + 2 * hw * i / n for i in range(n + 1)]
    edge = [(x, front(x, fl)) for x in xs]
    m.prism("cabfloor", [(-hw, yb - 0.02), (hw, yb - 0.02)] + edge[::-1], (0, 0, fl), X, Y, Z, 0.03, 0.0)
    # seats
    sy, sz = seat(loco)
    for s in (-1, 1):
        seat_mesh(m, s * SEAT_X, sy, sz, fl)
        # footrest: the seats are high, to see out
        yf = ey + 0.40
        m.box("steel", s * SEAT_X - 0.20, s * SEAT_X + 0.20, yf - 0.01, yf + 0.15, sz - 0.50, sz - 0.48)
        for e in (-1, 1):
            m.box("steel", s * SEAT_X + e * 0.18 - 0.015, s * SEAT_X + e * 0.18 + 0.015, yf, yf + 0.03, fl, sz - 0.50)
        # armrest on the window sill side
        m.box("cabseat", s * (hw - 0.05) - 0.05, s * (hw - 0.05) + 0.05, sy - 0.18, sy + 0.22, sz + 0.08, sz + 0.12)
    # control stand at the engineer's left
    top = ez - 0.40
    side = [(ey + 0.12, fl), (ey + 0.78, fl), (ey + 0.78, top - 0.06), (ey + 0.70, top), (ey + 0.18, top),
            (ey + 0.12, top - 0.10)]
    m.prism("cabdark", side, (0.17, 0, 0), Y, Z, X, 0.0, 0.25)
    # escutcheon plates behind the levers, with notch marks
    for part, r in (("throttle", 0.13), ("reverser", 0.10)):
        px, py, pz = pivot(loco, part)
        m.cyl("steel", (0.424, py, pz), "x", r * 0.55, 0.012, seg=24)
        a0 = math.atan2(CONTROLS[part]["handle"][1], CONTROLS[part]["handle"][2])
        steps = 8 if part == "throttle" else 2
        for k in range(steps + 1):
            a = a0 + math.radians(CONTROLS[part]["degrees"]) * k / steps
            cy, cz = py + r * math.sin(a), pz + r * math.cos(a)
            m.box("steel", 0.419, 0.426, cy - 0.005, cy + 0.005, cz - 0.011, cz + 0.011)
    # access door and a row of switches on the stand
    m.box("steel", 0.419, 0.424, ey + 0.20, ey + 0.70, fl + 0.12, fl + 0.13)
    for k in range(5):
        y = ey + 0.36 + 0.06 * k
        m.cyl("black", (0.24, y, top + 0.012), "z", 0.014, 0.024, seg=8)
    # brake pedestal under the two valves
    tx, ty, tz = pivot(loco, "trainbrake")
    ix, iy, iz = pivot(loco, "independent")
    m.box("cabdark", tx - 0.10, ix + 0.09, ty + 0.0, ty + 0.12, fl, iz - 0.10)
    for x, y, z in ((tx, ty, tz), (ix, iy, iz)):
        m.cyl("steel", (x, y, z - 0.07), "z", 0.055, 0.09, seg=16)
        m.cyl("cabdark", (x, y, z - 0.155), "z", 0.075, 0.09, seg=16)
        m.cyl("steel", (x, y + 0.04, (fl + z - 0.2) / 2), "z", 0.017, z - 0.2 - fl, seg=8)
    # gauge panel, sloped to face the engineer, on two posts
    (cy, cz), up, out = panel_frame(loco)
    P = PANEL
    c = Vector(((P["x0"] + P["x1"]) / 2, cy, cz))
    w = P["x1"] - P["x0"]
    from shovelnose import rounded_rect
    m.prism("cabdark", rounded_rect(w, P["h"], 0.03), c, X, Vector((0, *up)), Vector((0, *out)), P["d"], 0.0)
    for x in (P["x0"] + 0.10, P["x1"] - 0.10):
        zb = cz - 0.05
        m.cyl("cabdark", (x, cy + 0.05, (fl + zb) / 2), "z", 0.022, zb - fl, seg=10)
    # electrical cabinet against the back wall, two doors with latches
    zt = min(L["roof"] - 0.28, fl + 1.95)
    m.box("cabdark", -0.55, 0.55, yb, yb + 0.22, fl, zt)
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.02, s * 0.52))
        m.box("cabwall", x0, x1, yb + 0.20, yb + 0.232, fl + 0.10, zt - 0.04)
        m.box("steel", s * 0.07 - 0.012, s * 0.07 + 0.012, yb + 0.23, yb + 0.26, fl + 0.95, fl + 1.09)
    # extinguisher by the cabinet
    m.cyl("red", (0.66, yb + 0.09, fl + 0.36), "z", 0.07, 0.42, seg=16)
    m.cyl("black", (0.66, yb + 0.09, fl + 0.61), "z", 0.022, 0.08, seg=8)
    # heater on the left at the front
    yh = min(front(-1.12, fl + z) for z in (0.0, 0.47)) - 0.02      # its outer corner, where the nose curves back
    m.box("cabdark", -1.10, -0.50, yh - 0.20, yh, fl + 0.06, fl + 0.45)
    for k in range(6):
        m.box("steel", -1.06, -0.54, yh - 0.206, yh - 0.199, fl + 0.12 + 0.05 * k, fl + 0.135 + 0.05 * k)


def moving(m, loco, mats):
    """{part: objects}, each built about its own pivot and then put there."""
    from mathutils import Vector
    from shovelnose import tube
    out = {}
    for part, c in CONTROLS.items():
        h = Vector(c["handle"]).normalized()
        tip = h * c["length"]
        if c["axis"] == "x":
            r = 0.007 if part in ("horn", "bellvalve") else 0.011
            m.cyl("steel", (-0.01, 0, 0), "x", r * 2.6, 0.03, seg=14)
            tube(m, "steel", [Vector((0, 0, 0)), tip], r, seg=8)
            if part == "bellvalve":
                m.cyl("red", tuple(tip), "x", 0.016, 0.035, seg=12)
            else:                               # a grip out toward the engineer's hand
                m.cyl("black", (0.03, tip.y, tip.z), "x", 0.019 if part != "horn" else 0.014, 0.09, seg=14)
        else:
            m.cyl("steel", (0, 0, -0.005), "z", 0.028, 0.045, seg=16)
            tube(m, "steel", [Vector((0, 0, 0.005)), tip * 0.6 + Vector((0, 0, 0.012)),
                              tip * 0.75 + Vector((0, 0, 0.012))], 0.010, seg=8)
            tube(m, "black", [tip * 0.62 + Vector((0, 0, 0.012)), tip + Vector((0, 0, 0.012))], 0.017, seg=12)
        objs = m.finish(part, mats)
        for ob in objs:
            ob.location = pivot(loco, part)
        out[part] = objs
    return out


def build(m, loco, mats, shell, inside, front, partitions=None):
    """The whole cab: (fixed objects, moving {part: objects}). m: an empty Mesh helper.
    shell: the loco's dark interior object. partitions(m): extra walls of this loco."""
    L = LOCOS[loco]
    wall = line_shell(shell, inside, L["yb"], L["floor"], mats["cabwall"])
    if partitions:
        partitions(m)
    furniture(m, loco, front)
    return [wall] + m.finish("cab", mats), moving(m, loco, mats)


def camera(loco, which):
    """Preview eye and target: the engineer's own view, or one from the left rear."""
    ey, ez = LOCOS[loco]["eye"]
    return {"engineer": ((SEAT_X, ey - 0.02, ez), (0.50, ey + 0.9, ez - 0.42)),
            "ahead": ((SEAT_X, ey, ez), (SEAT_X - 0.1, ey + 3, ez - 0.1)),
            "conductor": ((-SEAT_X, ey, ez), (0.45, ey + 0.55, ez - 0.55)),
            "back": ((0.0, ey + 0.75, ez + 0.25), (0.0, ey - 1.0, ez - 0.7))}[which]
