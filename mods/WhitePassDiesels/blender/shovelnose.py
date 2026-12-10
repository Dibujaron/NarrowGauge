"""GE 90-class "shovelnose" (White Pass & Yukon 90-100), 3 ft gauge C-C.

Run inside Blender:
  blender -b --factory-startup --python blender/shovelnose.py -- [--render out.png] [--side side.png] [--fbx body.fbx]

Conventions: 1 unit = 1 m, Z up, +Y = front (the shovel nose, cab end).
Origin on the car centre (midway between knuckles) at rail head; in Unity
the nose faces +Z like the base-game diesels.

Dimensions are from the GE diagram (reference/ge90-diagram.jpg):
  45'-7 3/4" inside knuckles, 21'-2 1/2" between centre plates,
  12'-4 3/4" to top of cab, 14'-1 1/2" overall, 9'-6" over cab sheets,
  10'-7 3/4" over bay windows, 34" wheels, truck wheelbase 57" + 60 3/8",
  7'-5 3/4" front knuckle to front axle, 7'-5" rear knuckle to rear axle.
Shapes the diagram does not give (nose roll-over, plan rounding, roof
radius, radiator housing width) are judged from photos.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Vector

IN = 0.0254
FT = 12 * IN

# --- principal dimensions -------------------------------------------------
L_KNUCKLES = 45 * FT + 7.75 * IN          # 13.913
HALF = L_KNUCKLES / 2
W_BODY = 9.5 * FT                          # over cab sheets
HW = W_BODY / 2
H_ROOF = 12 * FT + 4.75 * IN               # top of cab / carbody roof
H_OVERALL = 14 * FT + 1.5 * IN             # top of radiator housing
Z_SILL_BOT = 1.11                          # underside of main sill (diagram)
Z_SILL_TOP = 53.625 * IN                   # 53 5/8" rail to top of main sill
WHEEL_D = 34 * IN
GAUGE = 36 * IN

# axles: front outer 7'-5 3/4" from front knuckle, then 57", 60 3/8"
Y_AX_F = HALF - (7 * FT + 5.75 * IN)
AXLES_F = [Y_AX_F, Y_AX_F - 57 * IN, Y_AX_F - 57 * IN - 60.375 * IN]
Y_AX_R = -HALF + (7 * FT + 5 * IN)
AXLES_R = [Y_AX_R, Y_AX_R + 57 * IN, Y_AX_R + 57 * IN + 60.375 * IN]
# centre plates sit over the middle axles (the diagram's 1/4" offsets)
TRUCK_F = AXLES_F[1]
TRUCK_R = AXLES_R[1]

# --- carbody shape (judged from photos and the diagram's side elevation) --
Y_FRONT = HALF - 0.47       # nose face at sill height
Y_REAR = -HALF + 0.42       # flat rear end sheet
RAKE = 0.64                 # nose leans back this far from sill to roof
R_ROOF = 0.55               # roof-to-side radius
R_NOSE_TOP = 0.50           # nose roll-over into the roof (unsheared)
R_NOSE_PLAN = 0.40          # nose corners in plan
R_REAR_TOP = 0.22
R_REAR_PLAN = 0.12
Z_BAND = 2.32               # yellow over green


def nose_shear(y, z):
    """Lean the nose back: points ahead of the cab slide aft with height."""
    t = min(max((y - 4.4) / 1.1, 0.0), 1.0)
    t = t * t * (3 - 2 * t)
    return y - t * RAKE * (z - Z_SILL_BOT) / (H_ROOF - Z_SILL_BOT)


def round_off(y, y_end, r, sign):
    """How far a rounded end of radius r pulls in at station y (0 away from it)."""
    d = (y - (y_end - sign * r)) * sign
    if d <= 0:
        return 0.0
    d = min(d, r)
    return r - math.sqrt(max(r * r - d * d, 0.0))


def station(y):
    """Half-width, top height and roof radius of the body at unsheared y."""
    hw, top = HW, H_ROOF
    hw -= round_off(y, Y_FRONT, R_NOSE_PLAN, +1) + round_off(y, Y_REAR, R_REAR_PLAN, -1)
    top -= round_off(y, Y_FRONT, R_NOSE_TOP, +1) + round_off(y, Y_REAR, R_REAR_TOP, -1)
    r = min(R_ROOF, hw - 0.05, top - Z_SILL_BOT - 0.05)
    return hw, top, r


def section(hw, top, r, n=6):
    """Closed cross-section (x, z), counter-clockwise seen from the front:
    bottom corners square, roof corners round, a vertex on each side at the
    paint band. Always 4 + 2 (n + 1) points; index 2 and -1 are the band."""
    zb = min(Z_BAND, top - r - 0.01)
    pts = [(-hw, Z_SILL_BOT), (hw, Z_SILL_BOT), (hw, zb)]
    for i in range(n + 1):                  # right roof corner, side to top
        a = math.pi / 2 * i / n
        pts.append((hw - r + r * math.cos(a), top - r + r * math.sin(a)))
    for i in range(n + 1):                  # left roof corner, top to side
        a = math.pi / 2 + math.pi / 2 * i / n
        pts.append((-hw + r + r * math.cos(a), top - r + r * math.sin(a)))
    pts.append((-hw, zb))
    return pts


class Mesh:
    def __init__(self):
        self.parts = {}

    def bm(self, mat):
        return self.parts.setdefault(mat, bmesh.new())

    def box(self, mat, x0, x1, y0, y1, z0, z1):
        c = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        bm = self.bm(mat)
        vs = [bm.verts.new(p) for p in c]
        for q in f:
            bm.faces.new([vs[i] for i in q])

    def cyl(self, mat, centre, axis, r, length, seg=16):
        """Cylinder along 'x', 'y' or 'z' centred on centre."""
        bm = self.bm(mat)
        cx, cy, cz = centre
        rings = []
        for s in (-length / 2, length / 2):
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                u, v = r * math.cos(a), r * math.sin(a)
                p = {"x": (cx + s, cy + u, cz + v), "y": (cx + u, cy + s, cz + v),
                     "z": (cx + u, cy + v, cz + s)}[axis]
                ring.append(bm.verts.new(p))
            rings.append(ring)
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[1])
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new([rings[0][i], rings[0][j], rings[1][j], rings[1][i]])

    def loft(self, mat_fn, sections, cap_front=True, cap_rear=True, split=False):
        """sections: list of point lists (3D), all the same length, rear to front."""
        bms = {}
        rings = []
        for sec in sections:
            rings.append(sec)
        n = len(rings[0])

        def face(pts):
            c = sum((Vector(p) for p in pts), Vector()) / len(pts)
            bm = self.bm(mat_fn(c))
            key = id(bm)
            cache = bms.setdefault(key, {})
            vs = []
            for p in pts:
                k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
                if k not in cache:
                    cache[k] = bm.verts.new(p)
                vs.append(cache[k])
            if len(set(vs)) >= 3:
                try:
                    bm.faces.new(vs)
                except ValueError:
                    pass

        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                face([a[i], a[j], b[j], b[i]])

        def cap(ring, rev):
            # split body caps at the paint band (indices 2 and n-1)
            parts = [ring] if not split else [ring[:3] + [ring[-1]], ring[2:]]
            for pts in parts:
                face(list(reversed(pts)) if rev else pts)
        if cap_rear:
            cap(rings[0], True)
        if cap_front:
            cap(rings[-1], False)

    def finish(self, name, mats):
        objs = []
        for mat, bm in self.parts.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(f"{name}_{mat}")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mats[mat])
            ob = bpy.data.objects.new(f"{name}_{mat}", me)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        self.parts = {}
        return objs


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
        "body_top": mat("body_top", (0.80, 0.55, 0.06), 0.45),
        "body_bottom": mat("body_bottom", (0.03, 0.22, 0.08), 0.45),
        "glass": mat("glass", (0.02, 0.025, 0.03), 0.05, 0.0),
        "grille": mat("grille", (0.05, 0.05, 0.05), 0.7, 0.3),
        "under": mat("under", (0.02, 0.02, 0.02), 0.6, 0.3),
        "steel": mat("steel", (0.25, 0.25, 0.25), 0.4, 0.8),
        "lamp": mat("lamp", (0.9, 0.88, 0.75), 0.1),
        "exhaust": mat("exhaust", (0.03, 0.03, 0.03), 0.7, 0.2),
    }


# --- surface helpers: place flat details on the (sheared) carbody ----------

def side_panel(m, mat, side, y0, y1, z0, z1, proud=0.012):
    """A flat rectangle on the straight side sheet (windows, grilles)."""
    x = side * (HW + proud)
    m.box(mat, min(x, x - side * 0.03), max(x, x - side * 0.03), y0, y1, z0, z1)


def build_body(m):
    ys = []
    # dense near the ends, sparse along the straight middle
    for i in range(0, 25):
        ys.append(Y_REAR + (R_REAR_TOP + 0.02) * i / 24)
    for i in range(1, 12):
        ys.append(Y_REAR + R_REAR_TOP + 0.02 + (4.3 - (Y_REAR + R_REAR_TOP + 0.02)) * i / 12)
    for i in range(0, 41):
        ys.append(4.3 + (Y_FRONT - 4.3) * i / 40)
    ys = sorted(set(round(y, 5) for y in ys))
    secs = []
    for y in ys:
        hw, top, r = station(y)
        sec = section(hw, top, r)
        secs.append(sec)
    # resample every section to the same vertex count (they already match)
    n = len(secs[0])
    assert all(len(s) == n for s in secs), "section vertex counts differ"
    rings = []
    for y, sec in zip(ys, secs):
        rings.append([(x, nose_shear(y, z), z) for x, z in sec])

    def colour(c):
        return "body_top" if c.z > Z_BAND else "body_bottom"

    m.loft(colour, rings, split=True)


def roof_radiator(m):
    """Raised radiator housing over the rear of the roof, rounded at the front."""
    y0, y1 = -5.43, -2.93          # from the diagram
    hw = 1.10
    z0, z1 = H_ROOF - 0.15, H_OVERALL
    r = 0.35
    secs = []
    for i in range(13):
        y = y0 + (y1 - y0) * i / 12 if i < 12 else y1
        secs.append(y)
    # rounded front in side view: top pulls down near y1
    rings = []
    ys = [y0 + (y1 - r - y0) * i / 6 for i in range(7)] + [y1 - r + r * math.sin(math.pi / 2 * i / 8) for i in range(1, 9)]
    for y in ys:
        d = max(0.0, y - (y1 - r))
        top = z1 - (r - math.sqrt(max(r * r - d * d, 0.0)))
        sec = [(-hw, z0), (hw, z0), (hw, top - 0.08), (hw - 0.08, top), (-hw + 0.08, top), (-hw, top - 0.08)]
        rings.append([(x, y, z) for x, z in sec])
    m.loft(lambda c: "body_top", rings)
    # top grille and side shutters
    m.box("grille", -hw + 0.12, hw - 0.12, y0 + 0.15, y1 - r - 0.05, z1, z1 + 0.012)
    for s in (-1, 1):
        x = s * (hw + 0.01)
        m.box("grille", min(x, x - s * 0.02), max(x, x - s * 0.02), y0 + 0.25, y1 - 0.55, z0 + 0.2, z1 - 0.12)


def nose_surface_y(x, z):
    """Unsheared y of the carbody surface at (x, z), seen from the front."""
    y = Y_FRONT
    while y > Y_FRONT - 2.0:
        hw, top, r = station(y)
        ax = abs(x)
        inside = ax <= hw and z <= top
        if inside and ax > hw - r and z > top - r:
            inside = (ax - (hw - r)) ** 2 + (z - (top - r)) ** 2 <= r * r
        if inside:
            return y
        y -= 0.003
    return y


def nose_panel(m, mat, x0, x1, z0, z1, nu=8, nv=3, proud=0.015):
    """A panel draped over the nose: a grid projected onto the surface."""
    bm = m.bm(mat)
    grid = []
    for j in range(nv + 1):
        z = z0 + (z1 - z0) * j / nv
        row = []
        for i in range(nu + 1):
            x = x0 + (x1 - x0) * i / nu
            y = nose_shear(nose_surface_y(x, z), z)
            # push out along the plan normal: forward, plus sideways on the corners
            hw = HW - R_NOSE_PLAN
            nx = 0.0 if abs(x) <= hw else math.copysign(min((abs(x) - hw) / R_NOSE_PLAN, 1.0), x)
            row.append(bm.verts.new((x + nx * proud, y + proud, z)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])


def details(m):
    # engine-room windows: four, then two (diagram)
    zw0, zw1 = 2.55, 3.16
    for s in (-1, 1):
        for k in range(4):
            a = 2.50 - k * 0.53
            side_panel(m, "glass", s, a - 0.46, a, zw0, zw1)
        for k in range(2):
            a = -1.22 - k * 0.43
            side_panel(m, "glass", s, a - 0.38, a, zw0, zw1)
        # rear side radiator grille, and the small mesh window behind it
        side_panel(m, "grille", s, -5.12, -3.46, 2.08, 3.18)
        side_panel(m, "grille", s, -6.12, -5.46, 2.31, 3.05)
        # cab: side window, door (with window), the angled window by the nose
        side_panel(m, "glass", s, 4.68, 5.11, 2.51, 3.11)
        side_panel(m, "body_top", s, 3.99, 4.52, 1.30, 3.20, proud=0.02)   # door skin
        side_panel(m, "glass", s, 4.08, 4.43, 2.51, 3.11, proud=0.03)
    # windshields: three panes across the raked face, the outer two wrapping
    # into the rounded corners (photos of 95, 98)
    for x0, x1 in ((-1.20, -0.43), (-0.33, 0.33), (0.43, 1.20)):
        nose_panel(m, "glass", x0, x1, 2.62, 3.20)
    # headlight in a box on the roof edge above the windshields
    yh = nose_shear(Y_FRONT - R_NOSE_TOP, H_ROOF)
    m.box("body_top", -0.22, 0.22, yh - 0.30, yh + 0.08, H_ROOF - 0.10, H_ROOF + 0.24)
    m.box("lamp", -0.15, 0.15, yh + 0.08, yh + 0.10, H_ROOF - 0.02, H_ROOF + 0.17)
    # stack just ahead of the radiator housing
    m.box("exhaust", -0.16, 0.16, -2.65, -2.25, H_ROOF - 0.1, H_ROOF + 0.42)
    # long low roof hatch over the engine
    m.box("body_top", -0.85, 0.85, -2.0, 3.25, H_ROOF - 0.1, H_ROOF + 0.06)
    # horns on the cab roof
    for y in (3.9,):
        m.box("steel", -0.3, 0.3, y - 0.05, y + 0.05, H_ROOF - 0.05, H_ROOF + 0.12)


def underframe(m):
    # main sill / deck edge
    m.box("under", -HW + 0.02, HW - 0.02, Y_REAR - 0.05, Y_FRONT, Z_SILL_BOT - 0.10, Z_SILL_BOT + 0.01)
    # fuel tank between the trucks, air reservoirs beside it
    m.box("under", -1.05, 1.05, -0.80, 0.79, 0.26, Z_SILL_BOT - 0.1)
    for s in (-1, 1):
        m.cyl("under", (s * 1.18, 1.25, 0.80), "y", 0.17, 1.1)
        m.cyl("under", (s * 1.18, -1.30, 0.80), "y", 0.17, 1.1)
    # front: pilot with the snow plow ("shovel"), coupler
    yf = Y_FRONT
    m.box("steel", -0.12, 0.12, yf, HALF, 0.72, 0.96)
    # rear: end sill, steps, coupler
    m.box("under", -HW + 0.05, HW - 0.05, -HALF + 0.30, Y_REAR, 0.55, Z_SILL_BOT)
    m.box("steel", -0.12, 0.12, -HALF, Y_REAR, 0.72, 0.96)


def plow(m):
    """Snow plow ("shovel"): a full-width blade in body colour, raked forward
    at the bottom, its ends swept back. Optional part (customize menu)."""
    yf = Y_FRONT
    xs = [-1.42 + 2.84 * i / 16 for i in range(17)]
    rings = []
    for x in xs:
        e = max(0.0, (abs(x) - 1.0) / 0.42)
        sweep = 0.45 * e * e
        outer, inner = [], []
        for k in range(9):
            s = k / 8
            z = 1.14 - 1.07 * s
            y = yf + 0.02 + 0.50 * s * s - sweep * s
            outer.append((x, y, z))
            inner.append((x, y - 0.05, z))
        rings.append(outer + inner[::-1])
    m.loft(lambda c: "body_bottom", rings)
    # coupler pocket through the blade
    m.box("under", -0.22, 0.22, yf + 0.05, yf + 0.40, 0.66, 1.02)


def pilot(m):
    """Plain pilot for engines without the plow: end sill plate and footboards."""
    yf = Y_FRONT
    m.box("under", -1.30, 1.30, yf - 0.05, yf + 0.12, 0.45, Z_SILL_BOT)
    for s in (-1, 1):
        m.box("under", s * 0.35 if s > 0 else -1.25, 1.25 if s > 0 else -0.35, yf + 0.12, yf + 0.42, 0.42, 0.47)


def trucks(m):
    """Stand-in C-C trucks: wheels, side frames, motors. The game draws
    trucks from a separate truck model; these are for the preview only."""
    r = WHEEL_D / 2
    xw = GAUGE / 2 + 0.035 + 0.05
    for axles in (AXLES_F, AXLES_R):
        for y in axles:
            for s in (-1, 1):
                m.cyl("steel", (s * xw, y, r), "x", r, 0.10)
            m.cyl("under", (0, y, r), "x", 0.07, 2 * xw)
        ya, yb = min(axles), max(axles)
        for s in (-1, 1):
            x = s * (xw + 0.14)
            m.box("under", x - 0.06, x + 0.06, ya - 0.45, yb + 0.45, r - 0.12, r + 0.32)
        m.box("under", -0.9, 0.9, (ya + yb) / 2 - 0.25, (ya + yb) / 2 + 0.25, r + 0.2, Z_SILL_BOT - 0.1)


def rails(m):
    for s in (-1, 1):
        x = s * (GAUGE / 2 + 0.03)
        m.box("steel", x - 0.03, x + 0.03, -12, 12, -0.12, 0.0)


def preview(path, side=False, size=(1600, 800), view=(-125, 12, 21, 1.0, 2.0)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    world = bpy.data.worlds.get("sky") or bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.75, 0.8, 0.88, 1)
    bg.inputs[1].default_value = 0.6
    if "sun" not in bpy.data.objects:
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 3.5
        sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
        sc.collection.objects.link(sun)
    cam = bpy.data.objects.get("cam")
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
    sc.camera = cam
    if side:
        # orthographic broadside from the left (-X), nose to the left of frame
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 16.0
        cam.location = (-30, 0, 2.2)
        cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
    else:
        cam.data.type = "PERSP"
        cam.data.lens = 40
        az, el, dist, ty, tz = view
        t = Vector((0, ty, tz))
        az, el = math.radians(az), math.radians(el)
        cam.location = t + dist * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = side
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# --- export -----------------------------------------------------------------

# internal material -> exported (game) material name, per model
EXPORT_BODY = {"body_top": "Exterior Colorable", "body_bottom": "Exterior Colorable",
               "under": "Underframe", "glass": "Glass", "grille": "Grille", "steel": "Steel",
               "lamp": "Lamp", "exhaust": "Exhausts"}
EXPORT_PLOW = {"body_bottom": "Pilot", "under": "Underframe"}
EXPORT_PILOT = {"under": "Pilot"}
PAINT_SIZE = 2048


def export_materials(mapping):
    out = {}
    for key, name in mapping.items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        out[key] = mat
    return out


def join_by_material(objs):
    """One object per material."""
    groups = {}
    for ob in objs:
        groups.setdefault(ob.data.materials[0].name, []).append(ob)
    result = []
    for name, obs in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for ob in obs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        obs[0].name = obs[0].data.name = name
        result.append(obs[0])
    return result


def unwrap(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0,
                             scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def box_uv(ob, tile=1.0):
    me = ob.data
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            uv.data[li].uv = (u / tile, v / tile)


def write_paintmaps(ob, outdir):
    import numpy as np
    import paintmap
    me = ob.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    tris_uv = np.array([[uvl[li].uv[:] for li in t.loops] for t in me.loop_triangles])
    tris_co = np.array([[me.vertices[vi].co[:] for vi in t.vertices] for t in me.loop_triangles])
    geom = {"band": Z_BAND, "roof": H_ROOF, "front": Y_FRONT}
    for name, rule in paintmap.SCHEMES.items():
        rgba = paintmap.rasterize(tris_uv, tris_co, PAINT_SIZE, rule, geom)
        img = bpy.data.images.new(f"paintmap-{name}", PAINT_SIZE, PAINT_SIZE, alpha=True)
        img.pixels.foreach_set((rgba.astype(np.float32) / 255.0).ravel())
        path = os.path.join(outdir, f"wpy-shovelnose-paintmap-{name}.png")
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        print("paintmap", path)


def export_fbx(path, objs):
    # With these axis settings Blender +Y lands on Unity -Z; turn the model
    # round so the nose faces Unity +Z like the base-game locos.
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        o.rotation_euler = (0, 0, math.pi)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, axis_forward="Y", axis_up="Z",
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False,
        mesh_smooth_type="FACE", use_triangles=True, use_tspace=False,
        add_leaf_bones=False, path_mode="STRIP")
    print("fbx", path)


def export_all(models_dir, tex_dir):
    """Build the three models with game material names and export them."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = Mesh()
    build_body(m)
    roof_radiator(m)
    details(m)
    underframe(m)
    body = join_by_material(m.finish("body", export_materials(EXPORT_BODY)))
    plow(m)
    plow_objs = join_by_material(m.finish("plow", export_materials(EXPORT_PLOW)))
    pilot(m)
    pilot_objs = join_by_material(m.finish("pilot", export_materials(EXPORT_PILOT)))
    for ob in body + plow_objs + pilot_objs:
        if ob.name == "Exterior Colorable":
            unwrap(ob)
            write_paintmaps(ob, tex_dir)
        else:
            box_uv(ob)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose.fbx"), body)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose-plow.fbx"), plow_objs)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose-pilot.fbx"), pilot_objs)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--side")
    p.add_argument("--export", help="pack dir: writes Models/*.fbx and PaintMaps/*.png")
    p.add_argument("--pilot", action="store_true", help="preview with the plain pilot instead of the plow")
    p.add_argument("--cam", default="-125,12,21,1.0,2.0", help="azimuth,elevation,dist,target y,target z")
    o = p.parse_args(argv)
    if o.export:
        d = os.path.abspath(o.export)
        export_all(os.path.join(d, "Models"), os.path.join(d, "PaintMaps"))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    m = Mesh()
    build_body(m)
    roof_radiator(m)
    details(m)
    underframe(m)
    body = m.finish("body", mats)
    plow(m)
    plow_objs = m.finish("plow", mats)
    pilot(m)
    pilot_objs = m.finish("pilot", mats)
    for ob in (pilot_objs if not o.pilot else plow_objs):
        ob.hide_render = True
    trucks(m)
    preview_only = m.finish("truck", mats)
    if o.render or o.side:
        rails(m)
        preview_only += m.finish("rails", mats)
    if o.render:
        preview(o.render, view=tuple(float(v) for v in o.cam.split(",")))
    if o.side:
        for ob in preview_only:
            if ob.name.startswith("rails"):
                ob.hide_render = True
        preview(o.side, side=True, size=(2400, 1000))
    print(f"axles F {[round(a, 3) for a in AXLES_F]} R {[round(a, 3) for a in AXLES_R]}; "
          f"truck centres {TRUCK_F:.3f} {TRUCK_R:.3f} (sep {TRUCK_F - TRUCK_R:.3f})")


main()
