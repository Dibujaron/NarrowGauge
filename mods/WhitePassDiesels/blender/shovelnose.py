"""GE 90-class "shovelnose" (White Pass & Yukon 90-100), 3 ft gauge C-C.

Run inside Blender:
  blender -b --factory-startup --python blender/shovelnose.py -- [--render out.png] [--side side.png] [--fbx body.fbx]

Conventions: 1 unit = 1 m, Z up, +Y = front (the shovel nose, cab end).
Origin on the car centre (midway between knuckles) at rail head; in Unity
the nose faces +Z like the base-game diesels.

Dimensions are from the GE diagram (reference/shovelnose/ge90-diagram.jpg):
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

import cab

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
# The game's coupler sat too far out at the diagram's knuckle line (test, 2026-12-11), so
# the definition's coupled length is 2 x COUPLER_IN shorter than L_KNUCKLES
# (tools/definitions.py) and the striker and plow toe follow it in.
COUPLER_IN = 0.08
TOE_Z, TOE_SCOOP = 0.15, 0.12   # plow foot: height, and how far it scoops ahead of the line
PLOW_RECESS = 0.17              # how far the plow face is hollowed back between band and foot
PLOW_BAND = 0.18                # depth of the riveted band at the top of the plow (fraction of its height)
PLOW_WINGS = 1.0                # how far the plow wraps back along the body sides


def plow_offset(s, scoop, recess):
    """How far the plow face stands ahead of the nose line at depth s (0 at the
    top, 1 at the foot): straight through the band, then hollowed, then swept
    forward into a pronounced foot (photos of 90, 95)."""
    if s <= PLOW_BAND:
        return 0.0
    t = (s - PLOW_BAND) / (1 - PLOW_BAND)
    return scoop * t ** 4 - recess * 6.75 * t * (1 - t) ** 2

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
        # Wound outward whatever the frame: a counter-clockwise outline in a
        # right-handed (u, v, d). Mirrored frames (left and right cab sides)
        # turned the prism inside out, a hole in game where finish() does
        # not recalc (glazing).
        outline = [tuple(p) for p in outline]
        area = sum(a0 * b1 - a1 * b0 for (a0, b0), (a1, b1) in zip(outline, outline[1:] + outline[:1]))
        if (area < 0) != (u.cross(v).dot(d) < 0):
            outline = list(reversed(outline))
        ra =[c + a * u + b * v - back * d for a, b in outline]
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
        "handrail": mat("handrail", (0.80, 0.55, 0.06), 0.45),
        "step": mat("step", (0.03, 0.22, 0.08), 0.45),
        "marker": mat("marker", (0.6, 0.05, 0.03), 0.2),
        "chrome": mat("chrome", (0.85, 0.85, 0.85), 0.05, 1.0),
        "hose": mat("hose", (0.02, 0.02, 0.02), 0.6),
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
        for k, (yc, zc, w, h) in enumerate(side):
            # the six engine-room openings are louvres, not windows (photos of 93, 95, 99)
            out.append(((s * HW, yc, zc), Y, Z, n, w, h, "louvre" if k < 6 else "side"))
    # windshields: a centre pane and two on the curve, each square to it (photos of 95, 98)
    zc = 2.95
    out.append(((0.0, nose_y(0.0, zc), zc), X, Z, Y, 0.78, 0.66, "front"))
    for s in (-1, 1):
        th = plan_angle(1.12)
        d = Vector((s * math.sin(th), math.cos(th), 0))
        u = Vector((math.cos(th), -s * math.sin(th), 0)) * s
        xc = s * 1.12
        out.append(((xc, nose_y(xc, zc), zc), u, Z, d, 0.60, 0.64, "front_outer"))
    return out


# The outer windshields follow the roof roll-over at the corners: their top edge
# drops toward the outside and their outer edge leans in (photos of 90, 95).
OUTER_DROP, OUTER_LEAN = 0.09, 0.07


def pane_warp(a, b, w, h, kind):
    """Map a point of the w x h pane rectangle to the pane's real shape."""
    if kind != "front_outer":
        return a, b
    fa, fb = (a + w / 2) / w, (b + h / 2) / h           # 0..1 across (outward) and up
    return a - OUTER_LEAN * fa * fb, b - OUTER_DROP * fa * fb


def cutters(m):
    for c, u, v, d, w, h, kind in openings():
        outline = [pane_warp(a, b, w, h, kind) for a, b in rounded_rect(w, h, 0.06)]
        m.prism("interior", outline, c, u, v, d, 0.30, 0.30)


def glazing(m):
    """Glass set into each opening, half way through the shell."""
    polys = []
    for c, u, v, d, w, h, kind in openings():
        if kind == "louvre":
            continue
        nu, nv = (1, 1) if kind == "side" else (6, 3)
        g = []
        for i in range(nu + 1):
            col = []
            for j in range(nv + 1):
                a, b = pane_warp(-w / 2 + w * i / nu, -h / 2 + h * j / nv, w, h, kind)
                if kind in ("side", "louvre"):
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


def two_sided(pts, t=0.01):
    """A flat wall seen from both sides: pts and, t behind it, the same
    outline reversed (own vertices, so faces() keeps both). A one-sided
    bulkhead was a hole in game, seen from behind through the louvres."""
    pts = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for a, b in zip(pts, pts[1:] + pts[:1]):          # Newell normal
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    n = n.normalized() * t
    return [pts, [p - n for p in pts][::-1]]


def slat_faces(q, t=0.003):
    """A slat as a closed slab t thick, wound outward (the cab mesh is not
    recalculated), q facing out and p = q moved back by t.
    Before, the slat was q plus q reversed: faces() shares points by value,
    so bmesh refused the reversed quad as a duplicate, and the slat was one
    face, its upper side missing (a hole in game, where back faces are
    culled). A lone open face is no better: recalc may flip it."""
    n = (q[1] - q[0]).cross(q[3] - q[0]).normalized() * t
    p = [x - n for x in q]
    return [q, p[::-1]] + [[q[i], p[i], p[(i + 1) % 4], q[(i + 1) % 4]] for i in range(4)]


def louvres(m, pitch=0.055, depth=0.045):
    """Angled slats across each louvre opening, shedding rain outward and
    down, set back in the shell; the dark interior shows between them."""
    polys = []
    for c, u, v, d, w, h, kind in openings():
        if kind != "louvre":
            continue
        c = Vector(c)
        n = int((h - 0.03) / pitch)
        for j in range(n):
            b = -h / 2 + 0.03 + (j + 0.5) * (h - 0.03) / n
            top_out = c + b * v + (pitch * 0.45) * v - d * 0.008
            bot_in = c + b * v - (pitch * 0.45) * v - d * depth
            a0, a1 = -w / 2 + 0.01, w / 2 - 0.01
            q = [top_out + a0 * u, top_out + a1 * u, bot_in + a1 * u, bot_in + a0 * u]
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            q = q if nrm.dot(d) > 0 else q[::-1]
            polys += slat_faces(q)
    m.faces("grille", polys)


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
    m.faces("interior", two_sided(pts))                         # faces the cab, and the engine room
    glazing(m)
    louvres(m)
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
    # top: fan grating (a grid of bars), sides: horizontal shutters
    framed_grille(m, "z", 1, z1, -hw + 0.12, hw - 0.12, y0 + 0.15, y1 - r - 0.05, "grid", 0.06)
    for s in (-1, 1):
        framed_grille(m, "x", s, s * hw, y0 + 0.25, y1 - 0.55, z0 + 0.2, z1 - 0.12, "h", 0.05)


def _slab(m, mat, plane, side, c, d0, d1, a0, a1, b0, b1):
    """Box on a face: plane 'x' (a = y, b = z) or 'z' (a = x, b = y); d0..d1
    is the distance out from the face at c, on the side `side` points to."""
    e0, e1 = sorted((c + side * d0, c + side * d1))
    if plane == "x":
        m.box(mat, e0, e1, a0, a1, b0, b1)
    else:
        m.box(mat, a0, a1, b0, b1, e0, e1)


def framed_grille(m, plane, side, c, a0, a1, b0, b1, bars, pitch, frame=0.035):
    """A grille standing on a face: dark backing, bars (vertical 'v',
    horizontal 'h', or a 'grid'), and a body-colour frame round it, so it
    has depth instead of being a flat dark panel."""
    _slab(m, "interior", plane, side, c, 0.0, 0.006, a0, a1, b0, b1)
    bw = 0.016
    if bars in ("v", "grid"):
        n = max(1, int((a1 - a0 - 2 * frame) / pitch))
        for i in range(n + 1):
            a = a0 + frame + (a1 - a0 - 2 * frame) * i / n
            _slab(m, "grille", plane, side, c, 0.006, 0.024, a - bw / 2, a + bw / 2, b0 + frame, b1 - frame)
    if bars in ("h", "grid"):
        n = max(1, int((b1 - b0 - 2 * frame) / pitch))
        for i in range(n + 1):
            b = b0 + frame + (b1 - b0 - 2 * frame) * i / n
            _slab(m, "grille", plane, side, c, 0.006, 0.020 if bars == "grid" else 0.026,
                  a0 + frame, a1 - frame, b - bw / 2, b + bw / 2)
    for fa0, fa1, fb0, fb1 in ((a0, a1, b0, b0 + frame), (a0, a1, b1 - frame, b1),
                               (a0, a0 + frame, b0, b1), (a1 - frame, a1, b0, b1)):
        _slab(m, "body", plane, side, c, 0.0, 0.032, fa0, fa1, fb0, fb1)


def side_panel(m, mat, side, y0, y1, z0, z1, bars="v", pitch=0.045):
    """A framed grille on the straight side sheet."""
    framed_grille(m, "x", side, side * HW, y0, y1, z0, z1, bars, pitch)


def grab_iron(m, x, y, z0, z1, side, out=0.07, r=0.011):
    """A vertical grab iron on two standoffs, on the side sheet at x."""
    m.cyl("handrail", (x + side * out, y, (z0 + z1) / 2), "z", r, z1 - z0, seg=10)
    for z in (z0 + 0.02, z1 - 0.02):
        x0, x1 = sorted((x, x + side * out))
        m.box("handrail", x0, x1, y - 0.01, y + 0.01, z - 0.01, z + 0.01)


def greeblies(m):
    """Grab irons, door handles, steps under the cab doors, marker lights,
    the rear door and ladder (photos of 95, 99; rear photo of 95)."""
    for s in (-1, 1):
        x = s * HW
        # grab irons either side of the cab door, at the cab front, at the rear corner
        grab_iron(m, x, 4.60, 1.45, 2.95, s)
        grab_iron(m, x, 3.91, 1.45, 2.95, s)
        grab_iron(m, x, 5.25, 2.30, 2.95, s)
        grab_iron(m, x, Y_REAR + 0.12, 1.30, 2.90, s)
        # door handle
        x0, x1 = sorted((x, x + s * 0.035))
        m.box("handrail", x0, x1, 4.40, 4.48, 2.12, 2.16)
        # steps hung from the sill under the door: stringers and two treads
        xi, xo = sorted((s * (HW - 0.12), s * (HW + 0.02)))
        for yy in (4.00, 4.51):
            m.box("step", xi, xo, yy - 0.012, yy + 0.012, 0.42, Z_SILL_BOT)
        for zt in (0.42, 0.75):
            m.box("step", xi, xo, 4.00, 4.51, zt, zt + 0.025)
    # rear end: door frame and a ladder to the roof on the left (rear photo of 95)
    yr = Y_REAR - 0.012
    for x0, x1, z0, z1 in ((-0.42, -0.38, 1.25, 3.25), (0.38, 0.42, 1.25, 3.25),
                           (-0.42, 0.42, 3.21, 3.25), (-0.42, 0.42, 1.25, 1.29)):
        m.box("body", x0, x1, yr - 0.02, yr + 0.01, z0, z1)
    m.box("handrail", 0.25, 0.30, yr - 0.05, yr, 2.15, 2.30)         # door handle
    for xs in (-1.05, -0.70):
        m.cyl("handrail", (xs, yr - 0.10, 2.35), "z", 0.012, 2.1, seg=10)
    for k in range(9):
        z = 1.45 + k * 0.24
        m.cyl("handrail", (-0.875, yr - 0.10, z), "x", 0.01, 0.35, seg=8)


def pane_frame(x, z):
    """Centre, across (u), up (v) and outward (d) directions of the nose surface
    at (x, z), square to the plan curve."""
    th = plan_angle(x)
    s = 1 if x >= 0 else -1
    d = Vector((s * math.sin(th), math.cos(th), 0))
    u = Vector((math.cos(th), -s * math.sin(th), 0)) * s if x else Vector((1, 0, 0))
    return Vector((x, nose_y(x, z), z)), u, Vector((0, 0, 1)), d


def nose_plate(m, mat, c, u, v, d, a0, a1, b0, b1, out, nu=4, nv=4):
    """A slab on the nose, conforming to it: its back just inside the surface,
    its face out along d."""
    def g(off):
        return [[nose_point(c, d, a0 + (a1 - a0) * i / nu, b0 + (b1 - b0) * j / nv, u, v) + d * off
                 for j in range(nv + 1)] for i in range(nu + 1)]
    top, bot = g(out), g(-0.01)
    m.grid(mat, top)
    m.grid(mat, bot)
    for edge in ([(i, 0) for i in range(nu + 1)], [(i, nv) for i in range(nu + 1)],
                 [(0, j) for j in range(nv + 1)], [(nu, j) for j in range(nv + 1)]):
        m.faces(mat, [[top[i][j], top[k][l], bot[k][l], bot[i][j]]
                      for (i, j), (k, l) in zip(edge, edge[1:])])


def window_trim(m):
    """Window surrounds, after the close photo of 99's cab: each windshield sits
    in a broad flat raised frame (~7 cm) whose top edge stands further out, the
    eyebrow; the cab side and door windows have only a thin rim."""
    for c, u, v, d, w, h, kind in openings():
        if kind == "louvre":
            continue
        c, u, v, d = Vector(c), Vector(u), Vector(v), Vector(d)
        front = kind.startswith("front")
        lip, rise, brow = (0.07, 0.010, 0.016) if front else (0.025, 0.007, 0.0)

        def at(a, b, out):
            a, b = pane_warp(a, b, w, h, kind)
            p = c + a * u + b * v if kind == "side" else nose_point(c, d, a, b, u, v)
            return p + d * out

        def lift(b):
            """Frame height at b: the eyebrow rises over the top edge."""
            t = min(max((b - h / 4) / (h / 4 + lip), 0.0), 1.0)
            return rise + brow * t * t * (3 - 2 * t)
        rin = rounded_rect(w, h, 0.06, n=6)
        rout = rounded_rect(w + 2 * lip, h + 2 * lip, 0.06 + lip, n=6)
        bevel = 0.012                                  # the frame's outer edge rolls down
        rmid = rounded_rect(w + 2 * (lip - bevel), h + 2 * (lip - bevel), 0.06 + lip - bevel, n=6)
        rings = [[at(a, b, -0.006) for a, b in rin],
                 [at(a, b, lift(b)) for a, b in rin],
                 [at(a, b, lift(b)) for a, b in rmid],
                 [at(a, b, lift(b) * 0.35) for a, b in rout],
                 [at(a, b, -0.006) for a, b in rout]]
        m.loft("body", rings + [rings[0]])


def nose_details(m):
    """The front of the nose (photos of 90, 95): wipers on each windshield, the
    box above the herald, two small doors below the outer windshields, the
    corner marker lights in square housings, footholds on the sill ledge."""
    window_trim(m)
    mirrors(m)
    # wipers: parked, pivot at the bottom of each pane, arm and blade up to the left
    for c, u, v, d, w, h, kind in openings():
        if not kind.startswith("front"):
            continue
        u, v, d = Vector(u), Vector(v), Vector(d)
        pa, pb = 0.12, -h / 2 + 0.03          # outer panes mirror, since their u points outward
        ang = math.radians(118)
        L = 0.30
        tip = (pa + L * math.cos(ang), pb + L * math.sin(ang))
        arm = [nose_point(c, d, pa + (tip[0] - pa) * t, pb + (tip[1] - pb) * t, u, v) + d * 0.03
               for t in (0, 0.5, 1)]
        tube(m, "steel", arm, 0.007, seg=6)
        piv = nose_point(c, d, pa, pb - 0.015, u, v)
        tube(m, "steel", [piv - d * 0.01, piv + d * 0.035], 0.016, seg=8)
        ba = math.radians(100)
        blade = [nose_point(c, d, tip[0] + k * 0.15 * math.cos(ba), tip[1] + k * 0.15 * math.sin(ba), u, v)
                 + d * 0.04 for k in (-1, 0, 1)]
        tube(m, "steel", blade, 0.010, seg=6)
    # box above the herald, centred under the middle windshield
    c, u, v, d = pane_frame(0.0, 2.47)
    nose_plate(m, "body", c, u, v, d, -0.13, 0.13, -0.10, 0.10, 0.11)
    nose_plate(m, "body", c, u, v, d, -0.10, 0.10, -0.13, -0.10, 0.06, nv=1)   # foot bracket
    # two small doors under the outer windshields: raised frame and a latch
    for sx in (-1, 1):
        c, u, v, d = pane_frame(sx * 0.98, 2.42)
        w, h, t = 0.28, 0.30, 0.02
        for a0, a1, b0, b1 in ((-w / 2, w / 2, h / 2 - t, h / 2), (-w / 2, w / 2, -h / 2, -h / 2 + t),
                               (-w / 2, -w / 2 + t, -h / 2, h / 2), (w / 2 - t, w / 2, -h / 2, h / 2)):
            nose_plate(m, "body", c, u, v, d, a0, a1, b0, b1, 0.008, nu=2, nv=2)
        la = -sx * (w / 2 - 0.06) if sx < 0 else (w / 2 - 0.06)
        nose_plate(m, "handrail", c, u, v, d, la - 0.015, la + 0.015, -0.04, 0.04, 0.025, nu=1, nv=1)
    # corner marker lights: square housings just below the outer windshields
    for sx in (-1, 1):
        c, u, v, d = pane_frame(sx * 1.24, 2.50)
        nose_plate(m, "body", c, u, v, d, -0.07, 0.07, -0.07, 0.07, 0.10, nu=2, nv=2)
        lens = nose_point(c, d, 0, 0, u, v) + d * 0.10
        tube(m, "marker", [lens - d * 0.01, lens + d * 0.02], 0.045, seg=14)
    # footholds on the sill ledge either side of the herald
    for sx in (-1, 1):
        c, u, v, d = pane_frame(sx * 0.80, Z_SILL_TOP)
        nose_plate(m, "body", c, u, v, d, -0.14, 0.14, -0.02, 0.01, 0.15, nu=2, nv=1)


def details(m):
    for s in (-1, 1):
        # rear side radiator grille, and the small mesh window behind it
        side_panel(m, "grille", s, -5.12, -3.46, 2.08, 3.18, "v", 0.045)
        side_panel(m, "grille", s, -6.12, -5.46, 2.31, 3.05, "h", 0.05)
        # cab door: a raised frame round the opening
        x0, x1 = s * (HW - 0.01), s * (HW + 0.012)
        xa, xb = min(x0, x1), max(x0, x1)
        for y0, y1, z0, z1 in ((3.97, 4.01, 1.28, 3.22), (4.50, 4.54, 1.28, 3.22),
                               (3.97, 4.54, 3.18, 3.22), (3.97, 4.54, 1.28, 1.32)):
            m.box("body", xa, xb, y0, y1, z0, z1)
    # headlight box on the roof roll-over above the windshields
    yh = nose_y(0.0, H_ROOF)
    # a round housing on a low plinth, after the F7's: a chrome bezel, a deep
    # conical chrome reflector with the bulb at its apex, and a clear lens
    # (the game's Headlight is round, so the lamp is round too)
    zl = H_ROOF + 0.06
    m.box("body", -0.16, 0.16, yh - 0.20, yh + 0.22, H_ROOF - 0.14, zl)
    headlight(m, (0.0, yh + 0.30, zl))
    # the stack is a separate option (stack_short / stack_tall)
    # long low roof hatch over the engine
    m.box("body", -0.85, 0.85, -2.0, 3.25, H_ROOF - 0.1, H_ROOF + 0.06)
    # horns on the cab roof
    m.box("steel", -0.3, 0.3, 3.85, 3.95, H_ROOF - 0.05, H_ROOF + 0.12)


def _ring_y(r, y, xc, zc, seg=32):
    """Circle of radius r in the plane y = const, centred on (xc, zc)."""
    return [(xc + r * math.cos(2 * math.pi * k / seg), y, zc + r * math.sin(2 * math.pi * k / seg))
            for k in range(seg)]


REAR_LAMP_Y = Y_REAR - 0.17          # rear lamp face (tools/definitions.py rear Headlight)


def headlight(m, front, r=0.17, aim=1, housing=0.50):
    """F7-style headlight facing +y (aim=-1: facing -y), its face at `front`: a body-colour housing
    with a rolled lip, a slim chrome bezel, a conical chrome reflector, the bulb,
    a clear lens. Housing and reflector are each one closed solid, so their
    normals come out right from every side (an open tube vanished from behind)."""
    x, yf, z = front

    def ring(rr, yy):
        """A ring at depth yf - yy along the aim (yy measured back from the face)."""
        return _ring_y(rr, yf - aim * (yf - yy), x, z)
    depth, ra = min(0.15, housing / 2), 0.035      # a short housing (DL-535E twins, 0.10) takes a shallower
                                                    # reflector: at 0.15 it came out through the back, inside out
    ri = r - 0.012                                  # reflector mouth / bezel inside
    # housing: revolved closed profile (radius, y), from the back centre round the
    # outside, over the lip, in to the bezel, back down the reflector's outside
    prof = [(0.001, yf - housing), (r * 0.86, yf - housing), (r, yf - 0.08), (r + 0.010, yf - 0.035),
            (r + 0.006, yf - 0.012), (r - 0.002, yf - 0.012),
            (ri + 0.010, yf - 0.03), (ra + 0.012, yf - 0.03 - depth), (0.001, yf - 0.03 - depth)]
    rings = [ring(rr, yy) for rr, yy in prof]
    m.loft("body", rings)
    m.faces("body", [rings[0][::-1], rings[-1]])
    # slim chrome bezel ring just inside the lip
    bz = [(r - 0.002, yf - 0.014), (r - 0.004, yf - 0.002), (ri + 0.002, yf - 0.002), (ri, yf - 0.02)]
    bzr = [ring(rr, yy) for rr, yy in bz]
    m.loft("chrome", bzr + [bzr[0]])
    # reflector: a 5 mm shell cone from the bezel's inner edge back to the bulb
    inner = [ring(ri, yf - 0.02), ring(ri * 0.62, yf - 0.02 - depth * 0.45),
             ring(ra, yf - 0.02 - depth)]
    outer = [ring(ra + 0.005, yf - 0.025 - depth), ring(ri * 0.62 + 0.005, yf - 0.025 - depth * 0.45),
             ring(ri + 0.005, yf - 0.025)]
    m.loft("chrome", inner + outer + [inner[0]])
    # bulb and its socket at the apex
    m.cyl("lamp", (x, yf - aim * (0.02 + depth - 0.03), z), "y", ra * 0.9, 0.06, seg=16)
    # clear lens just inside the bezel
    lens = ring(ri + 0.002, yf - 0.012)
    m.faces("glass", [lens[::-1] if aim > 0 else lens])         # faces out, along the aim


def mirrors(m):
    """Rear-view mirrors at the front edge of the cab side windows (photo of 99):
    an aluminium-backed plate on two arms, standing off the side."""
    y0, y1 = 5.17, 5.20
    for s in (-1, 1):
        x0, x1 = sorted((s * (HW + 0.06), s * (HW + 0.22)))
        m.box("steel", x0, x1, y0, y1, 2.58, 2.98)                       # mirror head
        m.box("chrome", x0 + 0.01, x1 - 0.01, y0 - 0.004, y0, 2.59, 2.97)   # glass, facing aft
        for zz in (2.66, 2.90):                                          # arms from a hinge post
            xa, xb = sorted((s * HW, s * (HW + 0.08)))
            m.box("steel", xa, xb, 5.175, 5.195, zz - 0.01, zz + 0.01)
        xa, xb = sorted((s * HW, s * (HW + 0.02)))
        m.box("steel", xa, xb, 5.16, 5.21, 2.62, 2.94)                   # hinge post


def underframe(m):
    yj = nose_y(HW, Z_SILL_BOT)
    # main sill / deck edge, back from where the nose rounds in
    m.box("under", -HW + 0.02, HW - 0.02, Y_REAR - 0.05, yj, Z_SILL_BOT - 0.10, Z_SILL_BOT + 0.01)
    under_equipment(m)
    # couplers are the game's own (drawn at the knuckles): no shank of ours, it stuck
    # out square in front of the knuckle. Rear: end sill.
    m.box("under", -HW + 0.05, HW - 0.05, -HALF + 0.30, Y_REAR, 0.55, Z_SILL_BOT)
    # rear headlight: the same F7-style lamp, smaller, on a short housing off the end sheet
    headlight(m, (0.0, REAR_LAMP_Y, 3.45), r=0.14, aim=-1, housing=0.24)


def reservoir(m, x, y0, y1, z, r):
    """Air reservoir hung under the sill: barrel with dished heads, two band
    straps on hangers up to the sill, a drain cock underneath."""
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    m.cyl("under", (x, yc, z), "y", r, 2 * half - 0.08, seg=24)
    for e in (-1, 1):
        prof = [(0.0, r), (0.02, r * 0.97), (0.04, r * 0.85), (0.055, r * 0.55), (0.06, 0.0001)]
        rings = [[(x + rr * math.cos(2 * math.pi * k / 24), yc + e * (half - 0.04 + dy),
                   z + rr * math.sin(2 * math.pi * k / 24)) for k in range(24)] for dy, rr in prof]
        m.loft("under", rings)
    sill = Z_SILL_BOT - 0.10
    for ys in (yc - half * 0.6, yc + half * 0.6):
        m.cyl("under", (x, ys, z), "y", r + 0.012, 0.05, seg=24)                      # band
        m.box("under", x - 0.03, x + 0.03, ys - 0.025, ys + 0.025, z + r * 0.7, sill)   # hanger
        m.box("under", x - 0.08, x + 0.08, ys - 0.04, ys + 0.04, sill - 0.02, sill)     # foot on the sill
    m.cyl("steel", (x, yc + half * 0.3, z - r - 0.03), "z", 0.018, 0.06, seg=8)          # drain cock


def under_equipment(m):
    """Between the trucks (they swing to about |y| 1.13): the fuel tank, with
    chamfered lower edges, straps, filler and sight gauge; an air reservoir
    each side above its top corner; brake and main-reservoir pipes along both
    sides of the sill on hangers; conduit and junction boxes."""
    sill = Z_SILL_BOT - 0.10
    y0, y1 = -0.98, 0.98
    hx, zb, zt = 0.92, 0.32, 0.86
    c = 0.12
    m.prism("under", [(-hx, zt), (hx, zt), (hx, zb + c), (hx - c, zb), (-hx + c, zb), (-hx, zb + c)],
            (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), -y0, y1)
    m.box("under", -0.75, 0.75, y0 + 0.05, y1 - 0.05, zt, sill)                           # hanger web
    for ys in (-0.62, 0.0, 0.62):                                                       # straps
        m.prism("under", [(-hx - 0.012, zt), (hx + 0.012, zt), (hx + 0.012, zb + c), (hx - c + 0.005, zb - 0.012),
                          (-hx + c - 0.005, zb - 0.012), (-hx - 0.012, zb + c)],
                (0, ys, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 0.025, 0.025)
    for s in (-1, 1):
        m.cyl("under", (s * (hx + 0.04), 0.45, zt - 0.06), "x", 0.055, 0.08, seg=16)   # filler neck
        m.cyl("steel", (s * (hx + 0.085), 0.45, zt - 0.06), "x", 0.065, 0.02, seg=16)  # cap
        m.box("under", s * hx - 0.01, s * (hx + 0.03), -0.45, -0.25, zb + 0.20, zb + 0.42)   # sight gauge
        m.box("glass", s * (hx + 0.03) - 0.004, s * (hx + 0.03) + 0.004, -0.40, -0.30, zb + 0.24, zb + 0.38)
        reservoir(m, s * 1.07, y0, y1, 0.885, 0.135)
        # pipes along the sill: brake pipe and main reservoir, on hangers
        for k, (dx, r) in enumerate(((0.12, 0.022), (0.20, 0.018))):
            x = s * (HW - dx)
            z = sill - 0.05 - 0.02 * k
            m.cyl("steel", (x, (Y_REAR + 0.4 + 4.8) / 2, z), "y", r, 4.8 - Y_REAR - 0.4, seg=8)
        for y in (-5.6, -4.4, -1.6, -0.2, 1.2, 4.4):
            m.box("under", s * (HW - 0.24), s * (HW - 0.08), y - 0.015, y + 0.015, sill - 0.09, sill) \
                if s > 0 else m.box("under", -(HW - 0.08), -(HW - 0.24), y - 0.015, y + 0.015, sill - 0.09, sill)
        # junction boxes and conduit under the sill behind each truck
        for y in (-5.75, 5.45):
            m.box("under", s * 0.95 - 0.12, s * 0.95 + 0.12, y - 0.20, y + 0.20, sill - 0.26, sill)
            m.box("steel", s * 0.95 - 0.13, s * 0.95 + 0.13, y - 0.21, y + 0.21, sill - 0.27, sill - 0.25)
        m.cyl("under", (s * 0.55, 0.0, sill - 0.04), "y", 0.03, 10.6, seg=8)              # conduit
    # main air compressor discharge / equalizing reservoir across the tank end
    m.cyl("under", (0, y1 + 0.02, zt - 0.10), "x", 0.10, 1.4, seg=20)


NW = 8          # columns along each plow wing
PROUD = 0.004   # skirt outer sheet stands off the body line


def skirt(m, mat, z_bot, scoop, wings, thick=0.04, recess=0.0):
    """A sheet hanging under the nose: the nose line carried on down (the
    plow, its foot scooped ahead and swept-back side wings rising toward
    their ends), or a shallow apron for the plain pilot."""
    zt = Z_SILL_BOT + 0.03
    cols = []                                 # (x, side offset back from the corner, e)
    if wings:
        cols += [(-HW, wings * k / NW, 1 - k / NW) for k in range(NW, 0, -1)]
    cols += [(HW * XN[i], 0.0, 1.0) for i in range(NX + 1)]
    if wings:
        cols += [(HW, wings * k / NW, 1 - k / NW) for k in range(1, NW + 1)]
    K = 8
    outer, inner = [], []
    for c, (x, back, e) in enumerate(cols):
        zb = z_bot + (zt - 0.25 - z_bot) * (1 - e) ** 2        # wings sweep up toward their ends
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
            y += plow_offset(s, scoop, recess) * e * max(ny, 0.0) if scoop else 0.0
            # the outer sheet stands 4 mm proud, so where it overlaps the body
            # sides at the top it isn't coplanar with them (z-fighting)
            co.append((x + nx * PROUD, y + ny * PROUD, z))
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


STACK_Y = -2.45
STACK_TOP = {"short": H_ROOF + 0.42, "tall": H_ROOF + 0.66}


def _rounded_ring(a, b, z, n=4.0, seg=32):
    """Superellipse section (half-widths a across, b along) at height z."""
    out = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        c, s_ = math.cos(t), math.sin(t)
        out.append((a * math.copysign(abs(c) ** (2 / n), c),
                    STACK_Y + b * math.copysign(abs(s_) ** (2 / n), s_), z))
    return out


def stack_shape(m, top, a, b, taper=0.0):
    """A stack of rounded-rectangle section: base flange on the roof, the
    barrel (tapering by `taper` toward the top), a rolled lip, and a dark
    opening just inside the lip, instead of a plain box."""
    z0 = H_ROOF - 0.10
    rings = [_rounded_ring(a + 0.06, b + 0.06, z0),
             _rounded_ring(a + 0.06, b + 0.06, H_ROOF + 0.025),
             _rounded_ring(a, b, H_ROOF + 0.025),
             _rounded_ring(a - taper, b - taper, top - 0.045),
             _rounded_ring(a - taper + 0.022, b - taper + 0.022, top - 0.035),
             _rounded_ring(a - taper + 0.022, b - taper + 0.022, top),
             _rounded_ring(a - taper - 0.012, b - taper - 0.012, top)]
    m.loft("exhaust", rings)
    inner = _rounded_ring(a - taper - 0.012, b - taper - 0.012, top)
    floor = [(x, y, top - 0.20) for x, y, _ in inner]
    m.loft("interior", [inner, floor])
    m.faces("interior", [floor])                 # faces up, into the opening


def stack_short(m):
    """The low stack (most photos)."""
    stack_shape(m, STACK_TOP["short"], 0.14, 0.18)


def stack_tall(m):
    """The tall Alco stack (photos of 93, 95). Optional."""
    stack_shape(m, STACK_TOP["tall"], 0.14, 0.18, taper=0.015)
    # small round auxiliary (heater) stack over the back of the cab (photo of 95)
    m.cyl("steel", (0.0, 3.30, H_ROOF + 0.10), "z", 0.09, 0.30, seg=20)
    m.cyl("steel", (0.0, 3.30, H_ROOF + 0.265), "z", 0.115, 0.03, seg=20)


def plow(m):
    """Snow plow ("shovel"): the nose carried down nearly to the rail in body
    colour, flared forward at the foot. Optional part (customize menu)."""
    skirt(m, "body_bottom", TOE_Z, TOE_SCOOP, PLOW_WINGS, recess=PLOW_RECESS)
    plow_band(m, "body_bottom")
    front_end(m, "body_bottom", plow=True)


def outline_path(z, x_lim=HW):
    """Plan points (x, y, nx, ny) along the nose outline at height z, with the
    outward normal."""
    path = [(x_lim * XN[i], nose_y(x_lim * XN[i], z)) for i in range(NX + 1)]
    out = []
    for k, (x, y) in enumerate(path):
        a, b = path[max(k - 1, 0)], path[min(k + 1, len(path) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / ln, -tx / ln
        if nx * x + ny * (y - 4.0) < 0:
            nx, ny = -nx, -ny
        out.append((x, y, nx, ny))
    return out


def rivet(m, mat, p, n, r=0.013, h=0.012, seg=8):
    """A rivet head: a short octagonal stud standing out from p along n."""
    n = Vector(n).normalized()
    a = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
    b = n.cross(a)
    ring = [(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    m.prism(mat, ring, p, a, b, n, 0.01, h)


def plow_band(m, mat, out=0.03):
    """The riveted band across the top of the plow (photos of 90, 95): a strip
    standing proud of the nose line, two rows of rivets."""
    zt = Z_SILL_BOT + 0.03
    zb = zt - PLOW_BAND * (zt - TOE_Z)
    pts = outline_path(zt)
    sec = [(-0.02, zb), (out, zb + 0.015), (out, zt), (-0.02, zt)]
    rings = []
    for x, y, nx, ny in pts:
        ring = []
        for d, z in sec:
            dy = nose_y(x, z) - nose_y(x, zt)            # follow the rake down the band
            ring.append((x + nx * d, y + dy + ny * d, z))
        rings.append(ring)
    m.loft(mat, rings)
    m.faces(mat, [rings[0][::-1], rings[-1]])
    # rivets every ~12 cm along the outline, two rows
    acc, last = 0.0, None
    for x, y, nx, ny in pts:
        if last is not None:
            acc += math.hypot(x - last[0], y - last[1])
        last = (x, y)
        if acc < 0.12 and last != pts[0][:2]:
            continue
        acc = 0.0
        for z in (zb + 0.045, zt - 0.035):
            dy = nose_y(x, z) - nose_y(x, zt)
            rivet(m, mat, (x + nx * out, y + dy + ny * out, z), (nx, ny, 0))


def tube(m, mat, pts, r, seg=8):
    """A round tube along a polyline (hoses, curved grab rails)."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized()
        b = t.cross(a)
        rings.append([p + r * (math.cos(2 * math.pi * k / seg) * a + math.sin(2 * math.pi * k / seg) * b)
                      for k in range(seg)])
    m.loft(mat, rings)
    m.faces(mat, [rings[0][::-1], rings[-1]])


def front_end(m, mat, plow):
    """What sits on the plow or pilot (photos of 90, 95, 99): the coupler's
    striker casting standing proud of the sheet, MU and air hoses hanging free
    either side, the train line and angle cocks under the band, the cut lever,
    and on the plow, grab rails and foot steps."""
    zt = Z_SILL_BOT + 0.03

    def face_y(x, z):
        if not plow:
            return nose_y(x, z)
        s_ = max(0.0, (zt - z) / (zt - TOE_Z))
        return nose_y(x, z) + plow_offset(s_, TOE_SCOOP, PLOW_RECESS)

    # striker casting: a heavy box round the coupler opening, its face plate
    # just behind the coupler head
    Y_POCKET = HALF - COUPLER_IN - 0.30
    zb, zp, hw = 0.62, 1.00, 0.25
    yb = min(face_y(0.0, z) for z in (zb, (zb + zp) / 2, zp)) - 0.06
    th = 0.07
    m.box("under", -hw, hw, yb, Y_POCKET - 0.03, zp - th, zp)                # top
    m.box("under", -hw, hw, yb, Y_POCKET - 0.03, zb, zb + th)                # bottom
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw - th), s * hw))
        m.box("under", x0, x1, yb, Y_POCKET - 0.03, zb, zp)                  # cheeks
        # gusset back to the sheet, below the cheek
        x0, x1 = sorted((s * (hw - 0.03), s * (hw + 0.0)))
        m.box("under", x0, x1, yb, Y_POCKET - 0.10, zb - 0.12, zb)
    # face plate (striker), a frame a little larger than the box
    yf0, yf1 = Y_POCKET - 0.03, Y_POCKET
    m.box("under", -hw - 0.04, hw + 0.04, yf0, yf1, zp - th, zp + 0.03)
    m.box("under", -hw - 0.04, hw + 0.04, yf0, yf1, zb - 0.03, zb + th)
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw - th), s * (hw + 0.04)))
        m.box("under", x0, x1, yf0, yf1, zb - 0.03, zp + 0.03)
    m.box("interior", -hw + th, hw - th, yb - 0.02, yb, zb + th, zp - th)

    # train line across under the band, with an angle cock at each hose
    zl = zt - PLOW_BAND * (zt - TOE_Z) - 0.05 if plow else zt - 0.10
    xs = [-0.62 + 1.24 * k / 16 for k in range(17)]
    tube(m, "hose", [(x, face_y(x, zl) + 0.05, zl) for x in xs], 0.018)
    # MU cables and air hoses: three each side, hanging free of the sheet
    for s in (-1, 1):
        for k, x in enumerate((0.36, 0.45, 0.54)):
            x *= s
            y0 = face_y(x, zl) + 0.09
            m.box("hose", x - 0.03, x + 0.03, y0 - 0.06, y0 + 0.02, zl - 0.04, zl + 0.03)   # angle cock
            bot = 0.36 + 0.05 * k
            pts = []
            for j in range(9):
                t = j / 8
                z = zl - 0.04 - (zl - 0.04 - bot) * t
                y = max(y0, face_y(x, z) + 0.07)
                pts.append([x, y, z])
            for _ in range(2):                    # soften the bend where it meets the foot
                for j in range(1, len(pts) - 1):
                    pts[j][1] = max(pts[j][1], (pts[j - 1][1] + pts[j + 1][1]) / 2)
            tube(m, "hose", pts, 0.019)
            yh = pts[-1][1]
            m.box("hose", x - 0.035, x + 0.035, yh - 0.025, yh + 0.03, bot - 0.07, bot)   # glad hand

    # cut lever: a rod across the face from the striker to the left corner,
    # on brackets, its handle bent down at the end
    zc = 0.86
    xs = [-0.30 - 0.70 * k / 10 for k in range(11)]
    rod = [(x, max(face_y(x, zc) + 0.10, face_y(x, zc + 0.08) + 0.06), zc) for x in xs]
    xe, ye, _ = rod[-1]
    tube(m, mat, rod + [(xe - 0.03, ye + 0.04, zc - 0.06), (xe - 0.04, ye + 0.05, zc - 0.18)], 0.011)
    for x, y, z in (rod[2], rod[7]):
        yf = face_y(x, z)
        m.box(mat, x - 0.012, x + 0.012, yf - 0.02, y + 0.015, z - 0.03, z + 0.015)
    if plow:
        # lift/grab bars on the upper plow either side of the striker, and a step
        for s in (-1, 1):
            zg = 0.78
            xs = [s * (0.66 + 0.40 * k / 6) for k in range(7)]
            tube(m, "handrail", [(x, face_y(x, zg) + 0.08, zg) for x in xs], 0.012)
            for x_ in (xs[0], xs[-1]):
                y_ = face_y(x_, zg)
                m.box("handrail", x_ - 0.01, x_ + 0.01, y_ - 0.03, y_ + 0.08, zg - 0.01, zg + 0.01)
            # a foot step in the plow side, a tread with a toe plate
            xt = s * 1.02
            yt = face_y(xt, 0.55)
            x0, x1 = sorted((xt - s * 0.16, xt + s * 0.16))
            m.box("handrail", x0, x1, yt - 0.05, yt + 0.14, 0.53, 0.555)


def pilot(m):
    """Plain pilot for engines without the plow: an apron under the nose and
    footboards."""
    skirt(m, "under", 0.45, 0.0, 0.0)
    front_end(m, "under", plow=False)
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


def preview(path, side=False, size=(1600, 800), view=(-125, 12, 21, 1.0, 2.0), render=True):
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
    if render:
        bpy.ops.render.render(write_still=True)


# --- export -----------------------------------------------------------------

# internal material -> exported (game) material name, per model
EXPORT_BODY = {"body": "Exterior Colorable", "interior": "Interior",
               "under": "Underframe", "glass": "Glass", "grille": "Grille", "steel": "Steel",
               "lamp": "Lamp", "exhaust": "Exhausts", "handrail": "Handrails", "step": "Pilot",
               "marker": "Marker", "chrome": "Chrome"}
EXPORT_PLOW = {"body_bottom": "Pilot", "under": "Underframe", "hose": "Underframe",
               "interior": "Interior", "handrail": "Handrails"}
EXPORT_PILOT = {"under": "Pilot", "hose": "Underframe", "interior": "Interior", "handrail": "Handrails"}
EXPORT_STACK = {"exhaust": "Exhausts", "steel": "Steel", "interior": "Interior"}
PAINT_SIZE = 2048
NORMAL_SIZE = 4096
WEATHERING = ("clean", "weathered")      # body texture looks (Customize > Weathering)


def surface_geom():
    """Where the surface details go (surface.py), from the model's own numbers."""
    side = [o for o in openings() if o[6] == "louvre" and o[0][0] > 0]
    return {
        "hw": HW, "sill_top": Z_SILL_TOP, "roof": H_ROOF,
        "roof_seam_z": H_ROOF - R_ROOF,
        # vertical side seams: behind the cab, either side of the louvre groups,
        # and ahead of the radiator grille (photos of 93, 99)
        "seams_y": [3.70, 2.70, 0.30, -1.05, -2.20, -3.40],
        # outlined access doors (y0, y1, z0, z1): under the radiator grille, and the cab
        "panels": [(-4.60, -3.95, 1.50, 2.15), (4.62, 5.10, 1.50, 2.05), (-1.95, -1.35, 1.45, 2.10)],
        "roof_seams_y": [3.10, 1.55, 0.0, -1.55],
        "louvres": [(c[1] - w / 2, c[1] + w / 2, c[2] - h / 2) for c, u, v, d, w, h, k in side],
        "trucks_y": [TRUCK_F, TRUCK_R],
        "stack": (STACK_Y, H_ROOF),
    }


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


def write_paintmaps(ob, outdir, prefix="wpy-shovelnose", geom=None, schemes=None):
    """One paint-map control image per scheme (paintmap.py). Defaults: the shovelnose's."""
    import numpy as np
    import paintmap
    me = ob.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    tris_uv = np.array([[uvl[li].uv[:] for li in t.loops] for t in me.loop_triangles])
    tris_co = np.array([[me.vertices[vi].co[:] for vi in t.vertices] for t in me.loop_triangles])
    geom = geom or {"band": Z_BAND, "roof": H_ROOF, "front": Y_FRONT}
    for name, rule in (schemes or paintmap.SCHEMES).items():
        rgba = paintmap.rasterize(tris_uv, tris_co, PAINT_SIZE, rule, geom)
        img = bpy.data.images.new(f"paintmap-{name}", PAINT_SIZE, PAINT_SIZE, alpha=True)
        img.pixels.foreach_set((rgba.astype(np.float32) / 255.0).ravel())
        path = os.path.join(outdir, f"{prefix}-paintmap-{name}.png")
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
        o.location = (-o.location.x, -o.location.y, o.location.z)     # cab levers sit at their pivots
        o.rotation_euler = (0, 0, math.pi)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, axis_forward="Y", axis_up="Z",
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False,
        mesh_smooth_type="OFF", use_triangles=True, use_tspace=False,
        add_leaf_bones=False, path_mode="STRIP")
    print("fbx", path)


def bake_body(ob, tex_dir, hide=(), size=PAINT_SIZE, prefix="wpy-shovelnose", geom=None):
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

    img = bake(ao, "Non-Color")
    px = np.array(img.pixels[:], np.float32).reshape(size, size, 4)
    ao_g = px[..., 0]

    # surface detail from 3D-position rules (surface.py): normal map at twice the
    # paint-map resolution, grime and wear at the paint-map size
    import surface
    me = ob.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    tris_uv = np.array([[uvl[li].uv[:] for li in t.loops] for t in me.loop_triangles], np.float64)
    tris_co = np.array([[me.vertices[vi].co[:] for vi in t.vertices] for t in me.loop_triangles], np.float64)
    tris_no = np.array([t.normal[:] for t in me.loop_triangles], np.float32)
    big = NORMAL_SIZE
    P, Nrm, cov = surface.fields(tris_uv, tris_co, tris_no, big)
    g = geom or surface_geom()
    hgt, lines = surface.height(P, Nrm, g)
    nmap = surface.normal_map(hgt, P, cov)
    k = big // size
    looks = {}
    for look in WEATHERING:
        rgb, clean = surface.grime(P, Nrm, g, lines, weathered=(look != "clean"))
        looks[look] = (rgb.reshape(size, k, size, k, 3).mean(axis=(1, 3)),
                       clean.reshape(size, k, size, k).mean(axis=(1, 3)))
    del P, Nrm

    def save(name, arr, n):
        rgba = np.ones((n, n, 4), np.float32)
        rgba[..., :arr.shape[-1]] = arr
        im = bpy.data.images.new(name, n, n, alpha=True)
        im.colorspace_settings.name = "Non-Color"          # bytes written as given
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw = os.path.join(tex_dir, name)
        im.file_format = "PNG"
        im.save()
        print("baked", im.filepath_raw)

    # One albedo and one mask per weathering look; a car script swaps them
    # (Customize > Weathering). Mask G is the car shader's AO factor (1 = fully lit;
    # G near 0 turned the shaded side black in the second and fourth tests). A is
    # smoothness, duller where grimy.
    for look, (rgb, clean) in looks.items():
        mask = np.zeros((size, size, 4), np.float32)
        mask[..., 1] = ao_g
        # paint in service is satin, not showroom gloss (the user: the old clean
        # look, 0.55-1.0, gleamed): the default look keeps the weathered finish
        # without its dirt; weathered is chalky all over and duller still where grimy
        mask[..., 3] = (0.42 + 0.12 * clean) if look == "clean" else (0.30 + 0.30 * clean)
        save(f"mgs_{prefix}-{look}.png", mask, size)
        # albedo is imported as sRGB: encode the linear grime multiplier
        srgb = np.where(rgb <= 0.0031308, rgb * 12.92,
                        1.055 * np.power(np.clip(rgb, 0, None), 1 / 2.4) - 0.055)
        save(f"{prefix}-albedo-{look}.png", np.clip(srgb, 0, 1), size)
    save(f"{prefix}-normal.png", nmap, big)
    mat.use_nodes = False
    for o in hide:
        o.hide_render = False


def cab_inside(x, y, z, t=SHELL * 0.8):
    """In the cab, clear of the shell."""
    return abs(x) < HW - t and z < top_at(x, HW, H_ROOF, R_ROOF) - t and y < nose_y(x, z) - t


def cab_back_wall(m):
    """Painted wall in front of the dark bulkhead."""
    hw, top, r = HW - SHELL + 0.01, H_ROOF - SHELL + 0.01, R_ROOF - SHELL
    pts = [(x, max(z, cab.LOCOS["shovelnose"]["floor"])) for x, z in perimeter(hw, top, r)]
    m.prism("cabwall", pts, (0, cab.LOCOS["shovelnose"]["yb"], 0), Vector((1, 0, 0)), Vector((0, 0, 1)),
            Vector((0, 1, 0)), 0.005, 0.002)


def build_cab(objs, preview=False):
    """Cab interior (cab.py), after the body: takes the cab's part of the dark lining."""
    shell = [o for o in objs if o.data.materials and o.data.materials[0].name in ("interior", "Interior")]
    if len(shell) > 1:
        shell = join_by_material(shell)
    fixed, moving = cab.build(Mesh(), "shovelnose", cab.materials(preview), shell[0], cab_inside,
                              lambda x, z: nose_y(x, z) - SHELL - 0.01, cab_back_wall)
    return shell[0], fixed, moving


def cab_objects(body, fixed, moving, clip_path, loco):
    """Merge the cab into the exported body: fixed parts by material, levers as <part>__<material>."""
    names = {o.data.materials[0].name: o for o in body}
    out = list(body)
    for ob in fixed:
        smooth([ob], 30)
        if ob.name.startswith("cab_lining"):
            # the flat walls keep their own normals: averaged with the roof bend's, their long
            # triangles showed saw-tooth shading in game
            mod = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
            mod.keep_sharp = True
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.modifier_apply(modifier=mod.name)
        box_uv(ob)
    fixed = join_by_material(fixed)
    for ob in fixed:
        name = ob.data.materials[0].name
        if name in names:
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            names[name].select_set(True)
            bpy.context.view_layer.objects.active = names[name]
            bpy.ops.object.join()
        else:
            out.append(ob)
    for part, objs in moving.items():
        for ob in objs:
            smooth([ob], 30)
            box_uv(ob)
            ob.name = ob.data.name = f"{part}__{ob.data.materials[0].name}"
            out.append(ob)
    with open(clip_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(cab.clip_lines(loco)) + "\n")
    return out


def cab_preview(path, loco, which, size=(1000, 640)):
    """A quick render from inside the cab."""
    preview(path, size=size, render=False)            # sets up the scene and light
    sc = bpy.context.scene
    sc.cycles.samples = 16
    cam = bpy.data.objects["cam"]
    eye, target = (Vector(v) for v in cab.camera(loco, which))
    cam.data.lens = 20
    cam.data.clip_start = 0.02
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    bpy.data.worlds["sky"].node_tree.nodes["Background"].inputs[1].default_value = 1.6
    bpy.ops.render.render(write_still=True)


def export_all(models_dir, tex_dir, paint_dir, bake=True):
    """Build the three models with game material names and export them."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = export_materials(EXPORT_BODY)
    m = Mesh()
    parts = build_body(m, mats)
    roof_radiator(m)
    details(m)
    greeblies(m)
    nose_details(m)
    underframe(m)
    sill_ledge(m)
    body = join_by_material(parts + m.finish("body", mats))
    smooth(body)
    plow(m)
    plow_objs = join_by_material(m.finish("plow", export_materials(EXPORT_PLOW)))
    pilot(m)
    pilot_objs = join_by_material(m.finish("pilot", export_materials(EXPORT_PILOT)))
    smooth(plow_objs + pilot_objs)
    stack_short(m)
    short_objs = join_by_material(m.finish("stack-short", export_materials(EXPORT_STACK), recalc=False))
    stack_tall(m)
    tall_objs = join_by_material(m.finish("stack-tall", export_materials(EXPORT_STACK), recalc=False))
    smooth(short_objs + tall_objs)
    for ob in body + plow_objs + pilot_objs + short_objs + tall_objs:
        if ob.name == "Exterior Colorable":
            unwrap(ob)
            if bake:
                write_paintmaps(ob, paint_dir)
                bake_body(ob, tex_dir, hide=plow_objs + pilot_objs + tall_objs)
        else:
            box_uv(ob)
    # after the bake, so the body's textures stay as they were
    _, fixed, moving = build_cab(body)
    body = cab_objects(body, fixed, moving, os.path.join(models_dir, "wpy-shovelnose-clips.txt"), "shovelnose")
    export_fbx(os.path.join(models_dir, "wpy-shovelnose.fbx"), body)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose-plow.fbx"), plow_objs)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose-pilot.fbx"), pilot_objs)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose-stack-short.fbx"), short_objs)
    export_fbx(os.path.join(models_dir, "wpy-shovelnose-stack-tall.fbx"), tall_objs)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render")
    p.add_argument("--side")
    p.add_argument("--export", help="pack dir: writes Models/*.fbx, PaintMaps/*.png, Textures/*albedo.png")
    p.add_argument("--pilot", action="store_true", help="preview with the plain pilot instead of the plow")
    p.add_argument("--tall-stack", action="store_true", help="preview with the tall Alco stack")
    p.add_argument("--no-bake", action="store_true",
                   help="with --export: keep the paint maps and baked textures (only the cab or other unpainted parts changed)")
    p.add_argument("--cab", help="render from inside the cab: view=path (engineer, ahead, conductor, back), comma separated")
    p.add_argument("--cam", default="-125,12,21,1.0,2.0", help="azimuth,elevation,dist,target y,target z")
    o = p.parse_args(argv)
    if o.export:
        d = os.path.abspath(o.export)
        export_all(os.path.join(d, "Models"), os.path.join(d, "Textures"), os.path.join(d, "PaintMaps"),
                   bake=not o.no_bake)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    m = Mesh()
    body = build_body(m, mats)
    roof_radiator(m)
    details(m)
    greeblies(m)
    nose_details(m)
    underframe(m)
    sill_ledge(m)
    body += m.finish("body", mats)
    plow(m)
    plow_objs = m.finish("plow", mats)
    pilot(m)
    pilot_objs = m.finish("pilot", mats)
    (stack_tall if o.tall_stack else stack_short)(m)
    body += m.finish("stack", mats, recalc=False)   # wound by hand: an open pocket in the lip
    smooth(body + plow_objs + pilot_objs)
    for ob in (pilot_objs if not o.pilot else plow_objs):
        ob.hide_render = True
    build_cab(body, preview=True)
    for item in (o.cab.split(",") if o.cab else ()):
        cab_preview(item.split("=")[1], "shovelnose", item.split("=")[0])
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


if __name__ == "__main__":
    main()
