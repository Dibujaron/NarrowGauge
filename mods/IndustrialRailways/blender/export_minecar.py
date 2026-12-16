"""Export the four-wheel mine car for the game, one gauge per run:

  blender -b --factory-startup --python export_minecar.py -- --pack ../pack --gauge 3ft

  ir-minecar-<gauge>        the car body (everything but the wheelsets), one object per material
                            named body__<material>
  ir-minecar-axle-<gauge>   one wheelset, used as both of the car's "trucks": the turning part
                            (wheels and axle) is wheels__<material> with its origin on the axle
                            centre, the journal boxes body__<material>; origin on the rail head

tools/IndustrialHeadlessBuild.cs puts the wheels__ objects under a "wheels" transform, which the
truck definition names as its wheel transform (the game spins it about its local X).
Materials are exported as minecar-<key>.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import minecar as MC  # noqa: E402
import texbake_minecar as TBM  # noqa: E402

MAT_PREFIX = "minecar-"


def write_fbx(path, objs, part_of):
    """part_of(ob) -> the part name; the model is turned so the car's front (+y) faces Unity +Z."""
    turn = Matrix.Rotation(math.pi, 4, "Z")
    tris = 0
    for ob in objs:
        mat = ob.data.materials[0].name[len(MAT_PREFIX):]
        ob.name = f"{part_of(ob)}__{mat}"
        ob.data.transform(turn)
        ob.location = turn @ ob.location
        tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, axis_forward="Y", axis_up="Z",
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False,
        mesh_smooth_type="OFF", use_triangles=True, use_tspace=False,
        add_leaf_bones=False, path_mode="STRIP")
    print(f"fbx {path} ({len(objs)} objects, {tris} triangles)")


def uv_check(bad, gauge, model):
    if bad:
        print(f"UV MISMATCH {model} {gauge}: {', '.join(bad)}")


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)


def export(pack_dir, gauge):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = MC.make_materials()
    for key, m in mats.items():
        m.name = MAT_PREFIX + key
    models = os.path.join(pack_dir, "Models")
    os.makedirs(models, exist_ok=True)

    body = MC.build_body(gauge, mats)
    uv_check(TBM.apply_uvs(body, "body"), gauge, "minecar body")
    write_fbx(os.path.join(models, f"ir-minecar-{gauge}.fbx"), body, lambda ob: "body")
    clear()

    turning, fixed = MC.build_axle(gauge, mats)
    uv_check(TBM.apply_uvs(turning + fixed, "axle"), gauge, "minecar axle")
    for ob in turning:
        # origin on the axle centre, so the game spins it in place
        ob.data.transform(Matrix.Translation(Vector((0, 0, -MC.R))))
        ob.location = (0, 0, MC.R)
    tagged = {ob.name: "wheels" for ob in turning}
    write_fbx(os.path.join(models, f"ir-minecar-axle-{gauge}.fbx"), turning + fixed,
              lambda ob: tagged.get(ob.name, "body"))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--pack", required=True)
    p.add_argument("--gauge", default="3ft", choices=sorted(MC.GAUGES))
    o = p.parse_args(argv)
    export(os.path.abspath(o.pack), o.gauge)


if __name__ == "__main__":
    main()
