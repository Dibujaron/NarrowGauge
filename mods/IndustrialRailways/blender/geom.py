"""Mesh-building helpers for the Industrial Railways models (after WhitePassDiesels/blender).

Conventions: 1 unit = 1 m, Z up, +Y = front, X across (left negative).
"""
import math

import bmesh
import bpy
from mathutils import Vector

IN = 0.0254
FT = 12 * IN


class Mesh:
    """Geometry collected per material, turned into Blender objects by finish()."""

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

    def cyl(self, mat, centre, axis, r, length, seg=16, r2=None):
        """Cylinder (or frustum, radius r to r2) along 'x', 'y' or 'z' centred on centre."""
        r2 = r if r2 is None else r2
        rings = []
        cx, cy, cz = centre
        for s, rr in ((-length / 2, r), (length / 2, r2)):
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                u, v = rr * math.cos(a), rr * math.sin(a)
                ring.append({"x": (cx + s, cy + u, cz + v), "y": (cx + u, cy + s, cz + v),
                             "z": (cx + u, cy + v, cz + s)}[axis])
            rings.append(ring)
        self.loft(mat, rings, caps=[rings[0][::-1], rings[1]])

    def faces(self, mat, polys):
        """Faces from point lists; points shared by value become one vertex."""
        bm = self.bm(mat)
        cache = getattr(bm, "_cache", None)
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

    def loft(self, mat, rings, closed=True, caps=()):
        """Quads between successive rings; caps (end polygons) go in the same faces() call, so
        they share the side's vertices and finish() can orient the closed piece as a whole."""
        n = len(rings[0])
        last = n if closed else n - 1
        self.faces(mat, [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
                         for a, b in zip(rings, rings[1:]) for i in range(last)] + list(caps))

    def prism(self, mat, outline, c, u, v, d, back, front):
        """Closed prism: a 2D outline in the (u, v) plane at c, extruded along d."""
        c, u, v, d = Vector(c), Vector(u), Vector(v), Vector(d)
        ra = [c + a * u + b * v - back * d for a, b in outline]
        rb = [c + a * u + b * v + front * d for a, b in outline]
        self.loft(mat, [ra, rb], caps=[list(reversed(ra)), rb])

    def xprism(self, mat, outline_yz, x0, x1):
        """Prism of a (y, z) outline between x0 and x1 (side-view shapes)."""
        self.prism(mat, outline_yz, ((x0 + x1) / 2, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0),
                   abs(x1 - x0) / 2, abs(x1 - x0) / 2)

    def lathe(self, mat, axis_pt, axis, profile, seg=24, a0=0.0, a1=2 * math.pi, cap=True):
        """Solid of revolution. profile: (t along axis, r) pairs. axis 'x', 'y' or 'z'."""
        full = abs(a1 - a0 - 2 * math.pi) < 1e-6
        n = seg if full else seg + 1
        cx, cy, cz = axis_pt
        rings = []
        for t, r in profile:
            ring = []
            for i in range(n):
                a = a0 + (a1 - a0) * i / seg
                u, v = r * math.cos(a), r * math.sin(a)
                ring.append({"x": (cx + t, cy + u, cz + v), "y": (cx + u, cy + t, cz + v),
                             "z": (cx + u, cy + v, cz + t)}[axis])
            rings.append(ring)
        self.loft(mat, rings, closed=full, caps=[rings[0][::-1], rings[-1]] if cap and full else ())

    def finish(self, name, mats, recalc=True):
        objs = []
        for mat, bm in self.parts.items():
            # normals first, while each primitive is still its own closed piece: merged into its
            # neighbours (boxes touching at a corner or overlapping), a piece is no longer
            # closed and recalc_face_normals turned some inside out (dark squares in the
            # renders; the game culls their back faces, so they would vanish there)
            if recalc and mat != "glass":
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            me = bpy.data.meshes.new(f"{name}_{mat}")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mats[mat])
            ob = bpy.data.objects.new(f"{name}_{mat}", me)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        self.parts = {}
        return objs


def tube(m, mat, pts, r, seg=8, caps=True):
    """A round tube along a polyline (pipes, handrails). The cross-section frame is carried
    along the path (parallel transport), so it never flips where the path turns."""
    pts = [Vector(p) for p in pts]
    tangents = []
    for i in range(len(pts)):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        tangents.append(t.normalized())
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    a = t0.cross(ref).normalized()
    rings = []
    for i, p in enumerate(pts):
        t = tangents[i]
        if i:
            a = (a - t * a.dot(t)).normalized()       # carry the previous frame onto this tangent
        b = t.cross(a)
        rings.append([p + r * (math.cos(2 * math.pi * k / seg) * a + math.sin(2 * math.pi * k / seg) * b)
                      for k in range(seg)])
    m.loft(mat, rings, caps=[rings[0][::-1], rings[-1]] if caps else ())


def frame_of(n):
    """Two unit vectors perpendicular to n."""
    n = Vector(n).normalized()
    ref = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    u = n.cross(ref).normalized()
    return u, n.cross(u)


def revolve(m, mat, base, axis, profile, seg=12, cap=True):
    """Solid of revolution about an arbitrary axis through base. profile: (t along axis, r)."""
    base, n = Vector(base), Vector(axis).normalized()
    u, v = frame_of(n)
    rings = [[base + n * t + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v)
              for k in range(seg)] for t, r in profile]
    m.loft(mat, rings, caps=[rings[0][::-1], rings[-1]] if cap else ())


def rivet(m, mat, p, n, r=0.011):
    """A round rivet head on a surface at p, normal n."""
    revolve(m, mat, Vector(p) - Vector(n).normalized() * 0.004, n,
            [(0, r), (0.006, r * 0.85), (0.010, r * 0.45), (0.0115, 0.0)], seg=6)


def nut(m, mat, p, n, r=0.02, h=0.016):
    """A hex nut (or bolt head) on a surface at p, normal n, with the bolt end proud of it."""
    revolve(m, mat, Vector(p) - Vector(n).normalized() * 0.003, n, [(0, r), (h, r), (h, 0)], seg=6)
    revolve(m, mat, Vector(p), n, [(h, r * 0.5), (h + 0.008, r * 0.45), (h + 0.010, 0)], seg=6)


def handwheel(m, mat, c, n, r=0.06, spokes=4, rim=0.008):
    """A valve handwheel: rim, spokes, hub; c the centre, n the stem axis."""
    c, n = Vector(c), Vector(n).normalized()
    u, v = frame_of(n)
    pts = [c + r * (math.cos(2 * math.pi * k / 16) * u + math.sin(2 * math.pi * k / 16) * v) for k in range(17)]
    tube(m, mat, pts, rim, seg=6, caps=False)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        tube(m, mat, [c, c + r * (math.cos(a) * u + math.sin(a) * v)], rim * 0.7, seg=5)
    revolve(m, mat, c - n * 0.01, n, [(0, 0.012), (0.02, 0.012), (0.02, 0)], seg=8)


def bar(m, mat, a, b, w, t, x):
    """A flat bar in the plane x = const from (y, z) a to b: w deep (in the plane), t thick (along x),
    with round-ish ends (bosses are added separately)."""
    (ay, az), (by, bz) = a, b
    ln = math.hypot(by - ay, bz - az)
    ny, nz = -(bz - az) / ln * w / 2, (by - ay) / ln * w / 2
    m.xprism(mat, [(ay + ny, az + nz), (by + ny, bz + nz), (by - ny, bz - nz), (ay - ny, az - nz)],
             x - t / 2, x + t / 2)


def smooth(objs, deg=35):
    for ob in objs:
        mats = ob.data.materials
        if mats and mats[0] and mats[0].name.endswith("coal"):
            ob.data.shade_flat()                 # lumps read by their facets
            continue
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(deg))


def preview(path, side=False, size=(1600, 1000), view=(-125, 12, 9, 0.0, 1.4), ortho=6.0, lens=50, hdri=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 96 if hdri else 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    world = bpy.data.worlds.get("sky") or bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.75, 0.8, 0.88, 1)
    bg.inputs[1].default_value = 0.7
    if hdri and "hdri" not in world:
        # an outdoor light probe from Blender's own studio lights, for honest reflections
        import os
        probe = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", hdri)
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(probe)
        world.node_tree.links.new(env.outputs["Color"], bg.inputs[0])
        bg.inputs[1].default_value = 0.9
        world["hdri"] = True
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
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
        cam.location = (-30, view[3], 1.5)                # view[3]: the y to centre on
        cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens
        az, el, dist, ty, tz = view
        t = Vector((0, ty, tz))
        az, el = math.radians(az), math.radians(el)
        cam.location = t + dist * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.view_settings.view_transform = "AgX" if hdri else "Standard"
    sc.render.film_transparent = side
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
