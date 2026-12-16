"""Quality checks on the shipped models (pack/Models/*.fbx), after the
Industrial Railways quality pass (2026-12-16).

  blender -b --factory-startup --python tools/qa.py -- clip [--yaw 9]
      Trucks swung through +-yaw degrees at their centre plates, against the
      body, plow/pilot and topside: BVH overlap, reporting what is hit and where.
  blender -b --factory-startup --python tools/qa.py -- culled OUTDIR
      Workbench renders with back-face culling (as Unity draws), 8 views of
      each loco: inside-out faces show as holes here, though Blender's normal
      preview hides them.
  blender -b --factory-startup --python tools/qa.py -- islands
      Every closed island of every shipped mesh by signed volume: a negative
      one is an inside-out solid. Open islands are counted per object.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(HERE, "pack", "Models")
sys.path.insert(0, os.path.join(HERE, "tools"))
import definitions as D  # noqa: E402

LOCOS = {
    "shovelnose": dict(body="wpy-shovelnose", extras=("plow", "pilot", "stack-short", "stack-tall"),
                       truck="wpy-ge-truck", sep=D.TRUCK_SEP),
    "dl535e": dict(body="wpy-dl535e", extras=("plow", "pilot", "topside"),
                   truck="wpy-alco-truck", sep=D.DL_TRUCK_SEP),
}
GAUGES = ("sg", "metre", "cape", "n3")


def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, name + ".fbx"),
                             axis_forward="Y", axis_up="Z")
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in objs:
        o["src"] = name
    return objs


def tree(objs):
    verts, polys, tag = [], [], []
    for ob in objs:
        mw = ob.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in ob.data.vertices]
        for p in ob.data.polygons:
            polys.append([base + i for i in p.vertices])
            tag.append(f'{ob["src"]}/{ob.name}')
    return BVHTree.FromPolygons(verts, polys), verts, polys, tag


def centre(verts, poly):
    c = sum((verts[i] for i in poly), verts[0] * 0) / len(poly)
    return tuple(round(x, 2) for x in c)


def clip(max_yaw):
    yaws = sorted({0.0, *[s * a for a in (max_yaw / 3, 2 * max_yaw / 3, max_yaw) for s in (-1, 1)]})
    for loco, L in LOCOS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        static = load(L["body"])
        for e in L["extras"]:
            static += load(f'{L["body"]}-{e}')
        sb = tree(static)
        for g in GAUGES:
            hits = {}
            for end in (-1, 1):
                objs = load(f'{L["truck"]}-{g}')
                for yaw in yaws:
                    M = Matrix.Translation((0, end * L["sep"] / 2, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
                    for o in objs:
                        o.matrix_world = M
                    bpy.context.view_layer.update()
                    tt = tree(objs)
                    for a, b in tt[0].overlap(sb[0]):
                        key = (tt[3][a].split("/")[1].split(".")[0], sb[3][b])
                        h = hits.setdefault(key, [set(), 0, centre(sb[1], sb[2][b])])
                        h[0].add(round(yaw, 1))
                        h[1] += 1
                for o in objs:
                    bpy.data.objects.remove(o)
            print(f"== {loco} on {g}: {'clear' if not hits else f'{len(hits)} contacts'}")
            for (tp, sp), (ys, n, pt) in sorted(hits.items(), key=lambda kv: -kv[1][1]):
                print(f"   truck {tp:28s} x {sp:44s} {n:5d} tri pairs, yaw {sorted(ys)}, e.g. {pt}")


def culled(out):
    os.makedirs(out, exist_ok=True)
    for loco, L in LOCOS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        objs = load(L["body"]) + load(f'{L["body"]}-plow') + load(f'{L["body"]}-topside' if loco == "dl535e" else f'{L["body"]}-stack-short')
        for end in (-1, 1):
            for o in load(f'{L["truck"]}-n3'):
                o.matrix_world = Matrix.Translation((0, end * L["sep"] / 2, 0))
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "OBJECT"
        sh.background_type = "VIEWPORT"
        sh.background_color = (1.0, 0.0, 1.0)   # magenta: a hole shows through as magenta
        sc.world = bpy.data.worlds.new("w")
        sc.render.resolution_x, sc.render.resolution_y = 2400, 1200
        sc.render.film_transparent = False
        for i, o in enumerate(objs):
            o.color = (0.55 + 0.1 * (i % 3), 0.55, 0.5, 1)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.data.lens = 40
        views = [(a, 12) for a in range(0, 360, 45)] + [(30, 45), (210, 45), (60, -10), (240, -10)]
        for k, (az, el) in enumerate(views):
            r = 20
            a, e = math.radians(az), math.radians(el)
            cam.location = (r * math.cos(e) * math.sin(a), -r * math.cos(e) * math.cos(a), 2 + r * math.sin(e))
            d = cam.location - Vector((0, 0, 2))
            cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            px = {}
            for cull in (False, True):
                sh.show_backface_culling = cull
                f = os.path.join(out, f"{loco}-{k:02d}-az{az}-el{el}{'' if cull else '-both'}.png")
                sc.render.filepath = f
                bpy.ops.render.render(write_still=True)
                im = bpy.data.images.load(f)
                px[cull] = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[:, :, :3]
                bpy.data.images.remove(im)
            diff = np.abs(px[True] - px[False]).max(axis=2) > 0.02
            n = int(diff.sum())
            if n:
                hi = px[True].copy()
                hi[diff] = (1.0, 0.0, 1.0)
                im = bpy.data.images.new("d", hi.shape[1], hi.shape[0])
                im.pixels = np.concatenate([hi, np.ones(hi.shape[:2] + (1,))], axis=2).ravel()
                im.filepath_raw = os.path.join(out, f"{loco}-{k:02d}-DIFF.png")
                im.file_format = "PNG"
                im.save()
                ys, xs = np.nonzero(diff)
                # what is seen from behind: cast rays through a sample of the pixels
                from bpy_extras.object_utils import world_to_camera_view  # noqa: F401
                dg = bpy.context.evaluated_depsgraph_get()
                W, H = sc.render.resolution_x, sc.render.resolution_y
                fr = cam.data.view_frame(scene=sc)
                seen = {}
                for i in np.linspace(0, len(xs) - 1, min(400, len(xs))).astype(int):
                    fx, fy = (xs[i] + 0.5) / W, (ys[i] + 0.5) / H
                    pl = fr[2] + (fr[1] - fr[2]) * fx + (fr[0] - fr[1]) * fy
                    dirn = (cam.matrix_world.to_3x3() @ pl).normalized()
                    hit, loc, nrm, fi, ob, _ = sc.ray_cast(dg, cam.location, dirn)
                    if hit and nrm.dot(dirn) > 0:
                        key = (ob["src"], ob.name)
                        n0, l0 = seen.get(key, (0, loc))
                        seen[key] = (n0 + 1, l0)
                for (src, name), (cnt, l0) in sorted(seen.items(), key=lambda kv: -kv[1][0]):
                    print(f"   back face of {src}/{name}: {cnt} rays, e.g. at {tuple(round(c, 2) for c in l0)}")
                print(f"BACKFACE {loco} view {k} az {az} el {el}: {n} px, box x {xs.min()}-{xs.max()} y {ys.min()}-{ys.max()} (from bottom)")
            else:
                print(f"clean {loco} view {k} az {az} el {el}")
        print("culled", loco, out)


def islands():
    import bmesh
    for f in sorted(os.listdir(MODELS)):
        if not f.endswith(".fbx"):
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for ob in load(f[:-4]):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            seen, inside_out, open_n, closed_n, where = set(), 0, 0, 0, []
            for f0 in bm.faces:
                if f0 in seen:
                    continue
                isl, stack, ok = [], [f0], True
                seen.add(f0)
                while stack:
                    fa = stack.pop()
                    isl.append(fa)
                    for e in fa.edges:
                        if len(e.link_faces) != 2:
                            ok = False
                        for g in e.link_faces:
                            if g not in seen:
                                seen.add(g)
                                stack.append(g)
                if not ok:
                    open_n += 1
                    continue
                closed_n += 1
                vol = sum(fa.verts[0].co.dot(fa.verts[i].co.cross(fa.verts[i + 1].co))
                          for fa in isl for i in range(1, len(fa.verts) - 1)) / 6
                if vol < 0:
                    inside_out += 1
                    c = sum((v.co for fa in isl for v in fa.verts), isl[0].verts[0].co * 0) / sum(len(fa.verts) for fa in isl)
                    where.append(tuple(round(x, 2) for x in c))
            bm.free()
            flag = "INSIDE-OUT" if inside_out else "ok"
            print(f"ISL {flag:10s} {f[:-4]}/{ob.name}: {closed_n} closed, {inside_out} inside out, {open_n} open"
                  + (f"; e.g. {where[:4]}" if where else ""))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv and argv[0] == "clip":
        yaw = float(argv[argv.index("--yaw") + 1]) if "--yaw" in argv else 9.0
        clip(yaw)
    elif argv and argv[0] == "islands":
        islands()
    elif argv and argv[0] == "culled":
        culled(argv[1])
    else:
        print(__doc__)


main()
