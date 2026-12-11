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
#
# The body is one closed hull: transverse rings from the flat rear end sheet
# to the cab, then the nose as a height field seen from the front, y(x, z).
# In side view the nose is one straight raked line from the roof corner to
# the plow's toe (the "shovel"; GE diagram, measured at 185 px/m: 0.242 m
# back per metre up, toe 0.15 m above rail). In plan the face is one smooth
# curve from side to side (a quarter-superellipse each way, tangent to the
# body sides; no flat centre, no separate corners), carrying the windshields.
# Openings (windows) are cut later, through a 5 cm thick shell.
Y_FRONT = HALF - 0.47       # nose face at the underside of the sill (diagram)
Y_REAR = -HALF + 0.42       # flat rear end sheet
RAKE_K = 0.242              # nose face: metres back per metre up
R_ROOF = 0.55               # roof-to-side radius
PLAN_DEPTH = 0.75          # how far the face pulls back from centre to the body sides
PLAN_N = 2.0               # plan curve exponent: 2 = ellipse, lower = pointier centre
R_TOP = 0.20                # nose into the roof
PNORM = 4.0                 # blend of plan and roof roll-off at the upper corners
R_REAR_TOP = 0.22
R_REAR_PLAN = 0.12
Z_BAND = 2.32               # yellow over green
SHELL = 0.05                # carbody sheet thickness as modelled (window reveals)
TOE_Z, TOE_SCOOP = 0.15, 0.15   # plow foot: height, and how far it scoops ahead of the line

# hull sampling: columns across (dense at the sides), rows up the side at
# fixed heights to Z_FIX, then up to the roof line (dense at the roof)
NX = 44
XN = [math.sin(math.pi / 2 * (-1 + 2 * i / NX)) for i in range(NX + 1)]
Z_FIX = 2.90
LOW_Z = sorted(set([Z_SILL_BOT + (Z_FIX - Z_SILL_BOT) * k / 14 for k in range(15)] + [Z_BAND]))
UP_T = [math.sin(math.pi / 2 * k / 12) for k in range(1, 13)]
NROW = len(LOW_Z) + len(UP_T)


def profile_y(z):
    """Centreline y of the nose face at height z: a straight raked line."""
    return Y_FRONT - RAKE_K * (z - Z_SILL_BOT)


def roll(d, r):
    """How far a quarter-round of radius r pulls back at distance d from its edge."""
    d = min(max(d, 0.0), r)
    return r - math.sqrt(max(r * r - (r - d) ** 2, 0.0))


def round_off(y, y_end, r, sign):
    """How far a rounded end of radius r pulls in at station y (0 away from it)."""
    d = (y - (y_end - sign * r)) * sign
    if d <= 0:
        return 0.0
    d = min(d, r)
    return r - math.sqrt(max(r * r - d * d, 0.0))


def top_at(x, hw, top, r):
    """Roof line of a section: flat top, quarter-round corners."""
    ax = abs(x)
    if ax <= hw - r:
        return top
    d = min(ax - (hw - r), r)
    return top - r + math.sqrt(max(r * r - d * d, 0.0))


def station(y):
    """Half-width, top and roof radius of the body at station y (rear end rounding)."""
    hw = HW - round_off(y, Y_REAR, R_REAR_PLAN, -1)
    top = H_ROOF - round_off(y, Y_REAR, R_REAR_TOP, -1)
    return hw, top, min(R_ROOF, hw - 0.05, top - Z_SILL_BOT - 0.05)


def grid_xz(i, j, hw=HW, top=H_ROOF, r=R_ROOF):
    """Section point at column i, row j."""
    x = hw * XN[i]
    if j < len(LOW_Z):
        return x, LOW_Z[j]
    t = UP_T[j - len(LOW_Z)]
    return x, Z_FIX + t * (top_at(x, hw, top, r) - Z_FIX)


def perimeter(hw=HW, top=H_ROOF, r=R_ROOF):
    """Section outline (x, z): up the left side, over the roof, down the right."""
    J = NROW - 1
    return ([grid_xz(0, j, hw, top, r) for j in range(NROW)]
            + [grid_xz(i, J, hw, top, r) for i in range(1, NX)]
            + [grid_xz(NX, j, hw, top, r) for j in range(J, -1, -1)])


def nose_y(x, z):
    """y of the nose surface at (x, z), for any point of the full section."""
    dt = top_at(x, HW, H_ROOF, R_ROOF) - z
    a = (plan_back(x) ** PNORM + roll(dt, R_TOP) ** PNORM) ** (1 / PNORM)
    return profile_y(z) - a


def plan_back(x):
    """How far the nose face stands back of its centre at x, in plan: one curve."""
    t = min(abs(x) / HW, 1.0)
    return PLAN_DEPTH * (1.0 - (1.0 - t ** PLAN_N) ** (1.0 / PLAN_N))


def plan_angle(x):
    """Angle of the plan curve at x off the transverse, radians (numeric slope)."""
    h = 1e-4
    return math.atan((plan_back(abs(x) + h) - plan_back(abs(x) - h)) / (2 * h))


Y_CAB = min(nose_y(x, z) for x, z in perimeter()) - 0.02   # last plain ring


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

    def faces(self, mat, polys):
        """Faces from point lists; points shared by value become one vertex."""
        bm = self.bm(mat)
        cache = {}
        for pts in polys:
            vs = []
            for p in pts:
                k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
                if k not in cache:
                    cache[k] = bm.verts.new(p)
                if not vs or vs[-1] is not cache[k]:
                    vs.append(cache[k])
            if len(vs) > 1 and vs[0] is vs[-1]:
                vs.pop()
            if len(set(vs)) >= 3:
                try:
                    bm.faces.new(vs)
                except ValueError:
                    pass

    def loft(self, mat, rings, closed=True):
        """Quads between consecutive rings of equal length."""
        n = len(rings[0])
        last = n if closed else n - 1
        self.faces(mat, [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
                         for a, b in zip(rings, rings[1:]) for i in range(last)])

    def grid(self, mat, g):
        """Quads over a 2D array of points g[i][j]."""
        self.faces(mat, [[g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]
                         for i in range(len(g) - 1) for j in range(len(g[0]) - 1)])

    def prism(self, mat, outline, c, u, v, d, back, front):
        """Closed prism: a 2D outline in the (u, v) plane at c, extruded along d."""
        c, u, v, d = Vector(c), Vector(u), Vector(v), Vector(d)
        ra = [c + a * u + b * v - back * d for a, b in outline]
        rb = [c + a * u + b * v + front * d for a, b in outline]
        self.loft(mat, [ra, rb])
        self.faces(mat, [list(reversed(ra)), rb])

    def finish(self, name, mats, recalc=True):
        objs = []
        for mat, bm in self.parts.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            if recalc and mat != "glass":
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


def smooth(objs, deg=35):
    """Smooth shading with sharp edges above deg (the nose and roof are curved)."""
    for ob in objs:
        me = ob.data
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(deg))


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
        "body": mat("body", (0.80, 0.55, 0.06), 0.45),
        "body_bottom": mat("body_bottom", (0.03, 0.22, 0.08), 0.45),
        "interior": mat("interior", (0.03, 0.03, 0.028), 0.8),
        "glass": mat("glass", (0.6, 0.65, 0.7), 0.02, 0.0),
        "grille": mat("grille", (0.05, 0.05, 0.05), 0.7, 0.3),
        "under": mat("under", (0.02, 0.02, 0.02), 0.6, 0.3),
        "steel": mat("steel", (0.25, 0.25, 0.25), 0.4, 0.8),
        "lamp": mat("lamp", (0.9, 0.88, 0.75), 0.1),
        "exhaust": mat("exhaust", (0.03, 0.03, 0.03), 0.7, 0.2),
    }
    g = mats["glass"].node_tree.nodes["Principled BSDF"]
    g.inputs["Transmission Weight"].default_value = 0.92
    g.inputs["Alpha"].default_value = 0.35
    # preview body: the two-tone scheme by height (the game uses the paint maps)
    nt = mats["body"].node_tree
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    green, yellow = (0.03, 0.22, 0.08, 1), (0.80, 0.55, 0.06, 1)
    span = 5.0
    cr.elements[0].position, cr.elements[0].color = 0.0, green
    cr.elements[1].position, cr.elements[1].color = (Z_BAND - 0.035) / span, (0.01, 0.01, 0.01, 1)
    e = cr.elements.new((Z_BAND + 0.035) / span)
    e.color = yellow
    e = cr.elements.new((H_ROOF - 0.28) / span)
    e.color = green
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = span
    nt.links.new(sep.outputs["Z"], div.inputs[0])
    nt.links.new(div.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return mats


# --- carbody --------------------------------------------------------------

def build_hull(m):
    """The closed carbody: rear end sheet, rings to the cab, the nose."""
    ys = [Y_REAR + (R_REAR_TOP + 0.02) * i / 12 for i in range(13)]
    y = ys[-1]
    while y < Y_CAB - 0.5:
        y += 1.0
        ys.append(min(y, Y_CAB))
    if ys[-1] < Y_CAB:
        ys.append(Y_CAB)
    rings = []
    for y in ys:
        hw, top, r = station(y)
        rings.append([(x, y, z) for x, z in perimeter(hw, top, r)])
    # the nose joins the body where it turns parallel to the sides and roof
    rings.append([(x, nose_y(x, z), z) for x, z in perimeter()])
    m.loft("body", rings)
    m.faces("body", [list(reversed(rings[0]))])                 # rear end sheet
    g = [[(lambda x, z: (x, nose_y(x, z), z))(*grid_xz(i, j)) for j in range(NROW)]
         for i in range(NX + 1)]
    m.grid("body", g)
    m.faces("body", [[g[i][0] for i in range(NX + 1)]])        # underside of the nose


def nose_point(c, d, a, b, u, v):
    """Where the line through c + a u + b v along d meets the nose surface."""
    p0 = Vector(c) + a * Vector(u) + b * Vector(v)
    d = Vector(d)
    lo, hi = -1.5, 1.5

    def g(t):
        p = p0 + t * d
        return p.y - nose_y(p.x, p.z)
    for _ in range(50):
        mid = (lo + hi) / 2
        if g(mid) > 0:
            hi = mid
        else:
            lo = mid
    return p0 + lo * d


def rounded_rect(w, h, r, n=4):
    """Outline of a w x h rectangle with corner radius r, counter-clockwise."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# Openings: (centre, u, v, d, width, height). Side ones are cut along x;
# the windshields along their own facing direction.
def openings():
    out = []
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    for s in (-1, 1):
        n = Vector((s, 0, 0))
        side = []
        for k in range(4):                       # engine room, four then two (diagram)
            a = 2.50 - k * 0.53
            side.append((a - 0.23, 2.855, 0.46, 0.61))
        for k in range(2):
            a = -1.22 - k * 0.43
            side.append((a - 0.19, 2.855, 0.38, 0.61))
        side.append((4.895, 2.81, 0.43, 0.60))   # cab side window
        side.append((4.255, 2.81, 0.35, 0.60))   # door window
        for yc, zc, w, h in side:
            out.append(((s * HW, yc, zc), Y, Z, n, w, h, "side"))
    # windshields: a centre pane and two on the curve, each square to it (photos of 95, 98)
    zc = 2.95
    out.append(((0.0, nose_y(0.0, zc), zc), X, Z, Y, 0.78, 0.66, "front"))
    for s in (-1, 1):
        th = plan_angle(1.12)
        d = Vector((s * math.sin(th), math.cos(th), 0))
        u = Vector((math.cos(th), -s * math.sin(th), 0)) * s
        xc = s * 1.12
        out.append(((xc, nose_y(xc, zc), zc), u, Z, d, 0.60, 0.64, "front"))
    return out


def cutters(m):
    for c, u, v, d, w, h, kind in openings():
        m.prism("interior", rounded_rect(w, h, 0.06), c, u, v, d, 0.30, 0.30)


def glazing(m):
    """Glass set into each opening, half way through the shell."""
    polys = []
    for c, u, v, d, w, h, kind in openings():
        nu, nv = (1, 1) if kind == "side" else (6, 3)
        g = []
        for i in range(nu + 1):
            col = []
            for j in range(nv + 1):
                a, b = -w / 2 + w * i / nu, -h / 2 + h * j / nv
                if kind == "side":
                    p = Vector(c) + a * u + b * v
                else:
                    p = nose_point(c, d, a, b, u, v)
                col.append(p - d * (SHELL / 2))
            g.append(col)
        for i in range(nu):
            for j in range(nv):
                q = [g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]
                nrm = (q[1] - q[0]).cross(q[3] - q[0])
                polys.append(q if nrm.dot(d) > 0 else q[::-1])
    m.faces("glass", polys)


def cut_openings(hull, cutter, interior):
    """Give the hull a sheet thickness, then cut the windows through it."""
    hull.data.materials.append(interior)
    cutter.data.materials.clear()
    cutter.data.materials.append(interior)
    bpy.context.view_layer.objects.active = hull
    sol = hull.modifiers.new("shell", "SOLIDIFY")
    sol.thickness = SHELL
    sol.offset = -1.0
    sol.use_even_offset = True
    sol.material_offset = 1
    sol.material_offset_rim = 1
    bpy.ops.object.modifier_apply(modifier=sol.name)
    cut = hull.modifiers.new("cut", "BOOLEAN")
    cut.operation = "DIFFERENCE"
    cut.solver = "EXACT"
    cut.object = cutter
    cut.use_hole_tolerant = True
    cut.material_mode = "TRANSFER"
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(cutter)
    # one object per material
    bpy.ops.object.select_all(action="DESELECT")
    hull.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = list(bpy.context.selected_objects)
    for ob in parts:
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.material_slot_remove_unused()
    return parts


def build_body(m, mats):
    """Hull with windows cut, glass, and the cab's back wall."""
    build_hull(m)
    hull = m.finish("hull", mats)[0]
    cutters(m)
    cutter = m.finish("cutter", mats)[0]
    parts = cut_openings(hull, cutter, mats["interior"])
    # bulkhead behind the cab, so the windows don't look down the whole body
    yb = 3.86
    hw, top, r = HW - SHELL - 0.01, H_ROOF - SHELL - 0.01, R_ROOF - SHELL
    pts = [(x, yb, z) for x, z in perimeter(hw, top, r)]
    pts = [(x, y, max(z, Z_SILL_BOT + SHELL)) for x, y, z in pts]
    m.faces("interior", [pts])                                  # faces the cab
    glazing(m)
    return parts + m.finish("cab", mats, recalc=False)


def roof_radiator(m):
    """Raised radiator housing over the rear of the roof, rounded at the front."""
    y0, y1 = -5.43, -2.93          # from the diagram
    hw = 1.10
    z0, z1 = H_ROOF - 0.15, H_OVERALL
    r = 0.35
    rings = []
    ys = [y0 + (y1 - r - y0) * i / 6 for i in range(7)] + [y1 - r + r * math.sin(math.pi / 2 * i / 8) for i in range(1, 9)]
    for y in ys:
        d = max(0.0, y - (y1 - r))
        top = z1 - (r - math.sqrt(max(r * r - d * d, 0.0)))
        sec = [(-hw, z0), (hw, z0), (hw, top - 0.08), (hw - 0.08, top), (-hw + 0.08, top), (-hw, top - 0.08)]
        rings.append([(x, y, z) for x, z in sec])
    m.loft("body", rings)
    m.faces("body", [list(reversed(rings[0])), rings[-1]])
    # top grille and side shutters
    m.box("grille", -hw + 0.12, hw - 0.12, y0 + 0.15, y1 - r - 0.05, z1, z1 + 0.012)
    for s in (-1, 1):
        x = s * (hw + 0.01)
        m.box("grille", min(x, x - s * 0.02), max(x, x - s * 0.02), y0 + 0.25, y1 - 0.55, z0 + 0.2, z1 - 0.12)


def side_panel(m, mat, side, y0, y1, z0, z1, proud=0.012):
    """A flat rectangle on the straight side sheet (grilles)."""
    x = side * (HW + proud)
    m.box(mat, min(x, x - side * 0.03), max(x, x - side * 0.03), y0, y1, z0, z1)


def details(m):
    for s in (-1, 1):
        # rear side radiator grille, and the small mesh window behind it
        side_panel(m, "grille", s, -5.12, -3.46, 2.08, 3.18)
        side_panel(m, "grille", s, -6.12, -5.46, 2.31, 3.05)
        # cab door: a raised frame round the opening
        x0, x1 = s * (HW - 0.01), s * (HW + 0.012)
        xa, xb = min(x0, x1), max(x0, x1)
        for y0, y1, z0, z1 in ((3.97, 4.01, 1.28, 3.22), (4.50, 4.54, 1.28, 3.22),
                               (3.97, 4.54, 3.18, 3.22), (3.97, 4.54, 1.28, 1.32)):
            m.box("body", xa, xb, y0, y1, z0, z1)
    # headlight box on the roof roll-over above the windshields
    yh = nose_y(0.0, H_ROOF)
    m.box("body", -0.22, 0.22, yh - 0.20, yh + 0.30, H_ROOF - 0.14, H_ROOF + 0.20)
    m.box("lamp", -0.15, 0.15, yh + 0.30, yh + 0.32, H_ROOF - 0.04, H_ROOF + 0.15)
    # stack just ahead of the radiator housing
    m.box("exhaust", -0.16, 0.16, -2.65, -2.25, H_ROOF - 0.1, H_ROOF + 0.42)
    # long low roof hatch over the engine
    m.box("body", -0.85, 0.85, -2.0, 3.25, H_ROOF - 0.1, H_ROOF + 0.06)
    # horns on the cab roof
    m.box("steel", -0.3, 0.3, 3.85, 3.95, H_ROOF - 0.05, H_ROOF + 0.12)


def underframe(m):
    yj = nose_y(HW, Z_SILL_BOT)
    # main sill / deck edge, back from where the nose rounds in
    m.box("under", -HW + 0.02, HW - 0.02, Y_REAR - 0.05, yj, Z_SILL_BOT - 0.10, Z_SILL_BOT + 0.01)
    # fuel tank between the trucks, air reservoirs beside it
    m.box("under", -1.05, 1.05, -0.80, 0.79, 0.26, Z_SILL_BOT - 0.1)
    for s in (-1, 1):
        m.cyl("under", (s * 1.18, 1.25, 0.80), "y", 0.17, 1.1)
        m.cyl("under", (s * 1.18, -1.30, 0.80), "y", 0.17, 1.1)
    # front coupler, out through the plow or pilot
    m.box("steel", -0.12, 0.12, Y_FRONT - 0.3, HALF, 0.72, 0.96)
    # rear: end sill, steps, coupler
    m.box("under", -HW + 0.05, HW - 0.05, -HALF + 0.30, Y_REAR, 0.55, Z_SILL_BOT)
    m.box("steel", -0.12, 0.12, -HALF, Y_REAR, 0.72, 0.96)


def skirt(m, mat, z_bot, scoop, wings, thick=0.04):
    """A sheet hanging under the nose: the nose line carried on down (the
    plow, its foot scooped ahead and swept-back side wings rising toward
    their ends), or a shallow apron for the plain pilot."""
    zt = Z_SILL_BOT + 0.03
    cols = []                                 # (x, side offset back from the corner, e)
    if wings:
        cols += [(-HW, wings * k / 4, 1 - k / 4) for k in range(4, 0, -1)]
    cols += [(HW * XN[i], 0.0, 1.0) for i in range(NX + 1)]
    if wings:
        cols += [(HW, wings * k / 4, 1 - k / 4) for k in range(1, 5)]
    K = 8
    outer, inner = [], []
    for c, (x, back, e) in enumerate(cols):
        zb = z_bot + (zt - 0.25 - z_bot) * (1 - e) ** 1.5      # wings rise toward their ends
        co, ci = [], []
        for k in range(K + 1):
            s = k / K
            z = zt - (zt - zb) * s
            y = nose_y(x, z) - back
            # plan normal from the outline at this height
            xa, xb = cols[max(c - 1, 0)], cols[min(c + 1, len(cols) - 1)]
            ya, yb = nose_y(xa[0], z) - xa[1], nose_y(xb[0], z) - xb[1]
            tx, ty = xb[0] - xa[0], yb - ya
            ln = math.hypot(tx, ty) or 1.0
            nx, ny = ty / ln, -tx / ln
            if nx * x + ny * (y - 4.0) < 0:
                nx, ny = -nx, -ny
            y += scoop * s * s * e * max(ny, 0.0)
            co.append((x, y, z))
            ci.append((x - nx * thick, y - ny * thick, z))
        outer.append(co)
        inner.append(ci)
    m.grid(mat, outer)
    m.grid(mat, inner)
    n = len(cols)
    m.faces(mat, [[outer[i][K], outer[i + 1][K], inner[i + 1][K], inner[i][K]] for i in range(n - 1)])
    m.faces(mat, [[outer[i][0], outer[i + 1][0], inner[i + 1][0], inner[i][0]] for i in range(n - 1)])
    for i in (0, n - 1):
        m.faces(mat, [[outer[i][k], outer[i][k + 1], inner[i][k + 1], inner[i][k]] for k in range(K)])


def sill_ledge(m):
    """The riveted ledge at the top of the main sill, round the nose and
    along both sides."""
    z0, z1, out = Z_SILL_TOP - 0.06, Z_SILL_TOP, 0.035
    yr = Y_REAR + 0.15
    path = [(-HW, yr), (-HW, Y_CAB - 0.3)]
    path += [(HW * XN[i], nose_y(HW * XN[i], z1)) for i in range(NX + 1)]
    path += [(HW, Y_CAB - 0.3), (HW, yr)]
    # outward offset of the path
    pts = []
    for k, (x, y) in enumerate(path):
        a, b = path[max(k - 1, 0)], path[min(k + 1, len(path) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / ln, -tx / ln
        if nx * x + ny * (y - 4.0) < 0:
            nx, ny = -nx, -ny
        pts.append((x, y, nx, ny))
    sec = [(-0.01, z0), (out, z0 + 0.01), (out, z1), (-0.01, z1)]
    rings = [[(x + nx * d, y + ny * d, z) for d, z in sec] for x, y, nx, ny in pts]
    m.loft("body", rings)
    m.faces("body", [rings[0][::-1], rings[-1]])


def plow(m):
    """Snow plow ("shovel"): the nose carried down nearly to the rail in body
    colour, flared forward at the foot. Optional part (customize menu)."""
    skirt(m, "body_bottom", TOE_Z, TOE_SCOOP, 0.6)
    # coupler pocket
    yp = nose_y(0.0, 0.84)
    m.box("under", -0.24, 0.24, yp - 0.05, yp + 0.06, 0.64, 1.04)


def pilot(m):
    """Plain pilot for engines without the plow: an apron under the nose and
    footboards."""
    skirt(m, "under", 0.45, 0.0, 0.0)
    yf = nose_y(0.8, 0.46)
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.35, s * 1.15))
        m.box("under", x0, x1, yf - 0.10, yf + 0.25, 0.42, 0.47)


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
EXPORT_BODY = {"body": "Exterior Colorable", "interior": "Interior",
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
        mesh_smooth_type="OFF", use_triangles=True, use_tspace=False,
        add_leaf_bones=False, path_mode="STRIP")
    print("fbx", path)


def bake_body(ob, tex_dir, hide=(), size=PAINT_SIZE):
    """Two textures in the paint-map UVs. The mask map (the car shader's
    _MetallicGlossMap: R metallic, G ambient occlusion, A smoothness) carries
    baked AO; the albedo carries a little grime toward the sill and
    low-frequency unevenness, under the paint colours."""
    import numpy as np
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    for o in hide:
        o.hide_render = True
    mat = ob.data.materials[0]
    mat.use_nodes = True
    nt = mat.node_tree
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

    def bake(build, colorspace):
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new

        def remap(src, a, b, c, d):
            mr = N("ShaderNodeMapRange")
            mr.clamp = True
            for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
                mr.inputs[k].default_value = v
            L(src, mr.inputs["Value"])
            return mr.outputs["Result"]

        def mul(a, b):
            n = N("ShaderNodeMath")
            n.operation = "MULTIPLY"
            L(a, n.inputs[0])
            L(b, n.inputs[1])
            return n.outputs[0]
        em = N("ShaderNodeEmission")
        L(build(N, L, remap, mul), em.inputs["Color"])
        out = N("ShaderNodeOutputMaterial")
        L(em.outputs[0], out.inputs["Surface"])
        img = bpy.data.images.new("bake", size, size)
        img.colorspace_settings.name = colorspace
        tex = N("ShaderNodeTexImage")
        tex.image = img
        nt.nodes.active = tex
        bpy.ops.object.bake(type="EMIT", margin=8, use_clear=True)
        return img

    def ao(N, L, remap, mul):
        n = N("ShaderNodeAmbientOcclusion")
        n.samples = 16
        n.inputs["Distance"].default_value = 0.8
        return remap(n.outputs["AO"], 0.0, 1.0, 0.25, 1.0)

    def grime(N, L, remap, mul):
        geo = N("ShaderNodeNewGeometry")
        sep = N("ShaderNodeSeparateXYZ")
        L(geo.outputs["Position"], sep.inputs[0])
        tc = N("ShaderNodeTexCoord")
        noise = N("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.7
        noise.inputs["Detail"].default_value = 6.0
        L(tc.outputs["Object"], noise.inputs["Vector"])
        return mul(remap(sep.outputs["Z"], 0.95, 1.9, 0.84, 1.0),
                   remap(noise.outputs["Fac"], 0.35, 0.65, 0.94, 1.02))

    img = bake(ao, "Non-Color")
    px = np.array(img.pixels[:], np.float32).reshape(size, size, 4)
    mask = np.zeros_like(px)
    # G is the car shader's AO factor (1 = fully lit). Tested in game: G near 0 turns the
    # shaded side black (second and fourth tests); G = AO lights it properly (third test).
    mask[..., 1] = px[..., 0]
    mask[..., 3] = 1.0
    out = bpy.data.images.new("mask", size, size, alpha=True)
    out.colorspace_settings.name = "Non-Color"
    out.pixels.foreach_set(mask.ravel())
    for im, name in ((out, "mgs_wpy-shovelnose.png"), (bake(grime, "sRGB"), "wpy-shovelnose-albedo.png")):
        im.filepath_raw = os.path.join(tex_dir, name)
        im.file_format = "PNG"
        im.save()
        print("baked", im.filepath_raw)
    mat.use_nodes = False
    for o in hide:
        o.hide_render = False


def export_all(models_dir, tex_dir, paint_dir):
    """Build the three models with game material names and export them."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = export_materials(EXPORT_BODY)
    m = Mesh()
    parts = build_body(m, mats)
    roof_radiator(m)
    details(m)
    underframe(m)
    sill_ledge(m)
    body = join_by_material(parts + m.finish("body", mats))
    smooth(body)
    plow(m)
    plow_objs = join_by_material(m.finish("plow", export_materials(EXPORT_PLOW)))
    pilot(m)
    pilot_objs = join_by_material(m.finish("pilot", export_materials(EXPORT_PILOT)))
    smooth(plow_objs + pilot_objs)
    for ob in body + plow_objs + pilot_objs:
        if ob.name == "Exterior Colorable":
            unwrap(ob)
            write_paintmaps(ob, paint_dir)
            bake_body(ob, tex_dir, hide=plow_objs + pilot_objs)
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
    p.add_argument("--export", help="pack dir: writes Models/*.fbx, PaintMaps/*.png, Textures/*albedo.png")
    p.add_argument("--pilot", action="store_true", help="preview with the plain pilot instead of the plow")
    p.add_argument("--cam", default="-125,12,21,1.0,2.0", help="azimuth,elevation,dist,target y,target z")
    o = p.parse_args(argv)
    if o.export:
        d = os.path.abspath(o.export)
        export_all(os.path.join(d, "Models"), os.path.join(d, "Textures"), os.path.join(d, "PaintMaps"))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    m = Mesh()
    body = build_body(m, mats)
    roof_radiator(m)
    details(m)
    underframe(m)
    sill_ledge(m)
    body += m.finish("body", mats)
    plow(m)
    plow_objs = m.finish("plow", mats)
    pilot(m)
    pilot_objs = m.finish("pilot", mats)
    smooth(body + plow_objs + pilot_objs)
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
          f"truck centres {TRUCK_F:.3f} {TRUCK_R:.3f} (sep {TRUCK_F - TRUCK_R:.3f}); "
          f"nose: cab ring {Y_CAB:.3f}, sill junction {nose_y(HW, Z_SILL_BOT):.3f}, roof junction {nose_y(0, H_ROOF):.3f}")


main()
