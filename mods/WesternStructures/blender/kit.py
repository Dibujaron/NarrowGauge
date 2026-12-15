"""Shared helpers for the parametric structures (run inside Blender).

Conventions: 1 Blender unit = 1 m, Z up. Buildings are built in world space
and joined per material at the end, so each export is a handful of meshes.
UVs are box-projected in world metres, so texel density is the same on every
building: a material's `tile` is how many metres one texture repeat covers.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(os.path.dirname(HERE), "textures")

import sys
sys.path.insert(0, HERE)
from materials import MATERIALS, diff_name  # noqa: E402


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    spec = MATERIALS[name]
    maps, tile = spec.get("src"), spec.get("tile", 1.0)
    diff = diff_name(spec) if maps else None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if diff:
        def img(suffix, prefix, non_color):
            path = os.path.join(TEX, f"{prefix}_{suffix}.png")
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(path, check_existing=True)
            if non_color:
                n.image.colorspace_settings.name = "Non-Color"
            return n
        d = img("diff", diff, False)
        ao = img("ao", maps, True)
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.8
        nt.links.new(d.outputs[0], mix.inputs[1])
        nt.links.new(ao.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        r = img("rough", maps, True)
        nt.links.new(r.outputs[0], bsdf.inputs["Roughness"])
        n = img("nor", maps, True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*spec["colour"], 1)
        bsdf.inputs["Roughness"].default_value = spec["rough"]
        if spec.get("shared", "").startswith("Window"):
            bsdf.inputs["Transmission Weight"].default_value = 0.85
            bsdf.inputs["Base Color"].default_value = (0.8, 0.85, 0.85, 1)
    bsdf.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    m["tile"] = tile
    return m


class Builder:
    """Collects quads per material into one bmesh each."""

    def __init__(self):
        self.parts = {}

    def bm(self, mat):
        if mat not in self.parts:
            self.parts[mat] = bmesh.new()
        return self.parts[mat]

    def poly(self, mat, pts):
        bm = self.bm(mat)
        vs = [bm.verts.new(Vector(p)) for p in pts]
        bm.faces.new(vs)

    def box(self, mat, x0, x1, y0, y1, z0, z1):
        if x1 - x0 <= 1e-4 or y1 - y0 <= 1e-4 or z1 - z0 <= 1e-4:
            return
        c = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        bm = self.bm(mat)
        vs = [bm.verts.new(Vector(p)) for p in c]
        for q in f:
            bm.faces.new([vs[i] for i in q])

    def prism(self, mat, profile, axis_from, axis_to):
        """Extrude a closed 2D profile (list of (u, v) in the plane normal to
        the axis) between two points; u is world X-ish, v is Z."""
        a, b = Vector(axis_from), Vector(axis_to)
        d = (b - a).normalized()
        up = Vector((0, 0, 1))
        side = d.cross(up).normalized() if abs(d.dot(up)) < 0.99 else Vector((1, 0, 0))
        up = side.cross(d).normalized()
        bm = self.bm(mat)
        ring0 = [bm.verts.new(a + side * u + up * v) for u, v in profile]
        ring1 = [bm.verts.new(b + side * u + up * v) for u, v in profile]
        n = len(profile)
        bm.faces.new(list(reversed(ring0)))
        bm.faces.new(ring1)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([ring0[i], ring0[j], ring1[j], ring1[i]])

    def cylinder(self, mat, x, y, z0, z1, r, seg=12):
        bm = self.bm(mat)
        bot = [bm.verts.new((x + r * math.cos(t), y + r * math.sin(t), z0))
               for t in (2 * math.pi * i / seg for i in range(seg))]
        top = [bm.verts.new((v.co.x, v.co.y, z1)) for v in bot]
        bm.faces.new(list(reversed(bot)))
        bm.faces.new(top)
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new([bot[i], bot[j], top[j], top[i]])

    def finish(self, name):
        objs = []
        for mat, bm in self.parts.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(f"{name}_{mat}")
            bm.to_mesh(me)
            bm.free()
            m = material(mat)
            me.materials.append(m)
            box_uv(me, m["tile"])
            ob = bpy.data.objects.new(f"{name}_{mat}", me)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        self.parts = {}
        return objs


def box_uv(me, tile):
    """World-metre box projection: each face picks the plane its normal
    faces most. Vertical walls map (horizontal, z); roofs map along slope."""
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 2:
                u, v = co.x, co.y
            elif ax == 0:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            if ax == 2 and abs(n.z) < 0.97:
                # sloped roof: run the texture down the slope
                horiz = Vector((n.x, n.y, 0)).normalized()
                along = Vector((-horiz.y, horiz.x, 0))
                u = co.dot(along)
                v = co.dot(horiz) / abs(n.z)  # distance down the slope
            uv.data[li].uv = (u / tile, v / tile)


def preview(path, target=(0, 0, 3), dist=40, azimuth=-35, elevation=18, size=(1400, 900), ground_z=0.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    world = bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(210)
    world.node_tree.links.new(sky.outputs[0], world.node_tree.nodes["Background"].inputs[0])
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.12
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(1.0)
    sun.rotation_euler = (math.radians(52), 0, math.radians(210))
    sc.collection.objects.link(sun)
    # desert ground
    g = bpy.data.materials.new("ground")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.52, 0.42, 0.30, 1)
    g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, ground_z - 0.01))
    bpy.context.object.data.materials.append(g)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 35
    t = Vector(target)
    az, el = math.radians(azimuth), math.radians(elevation)
    cam.location = t + dist * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -0.6
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def export_fbx(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    if len(objs) < 2:
        # A one-object FBX: Unity's importer collapses the lone node into the prefab's root and puts the Z-up fix-up
        # (-90 about X) on it, and the game overwrites the root's rotation when it places the prop, so the model stands
        # on end (the first slag dump, 2026-12-13; an empty parent doesn't help, the importer collapses that too).
        # Give the model a second material/object.
        raise SystemExit(f"export_fbx {path}: only {len(objs)} object; a prop needs at least two (see kit.export_fbx)")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, axis_forward="Y", axis_up="Z",
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False,
        mesh_smooth_type="FACE", use_triangles=True, use_tspace=False,
        add_leaf_bones=False, path_mode="STRIP")
