"""Export the Porter-type 0-4-0ST for the game: one FBX per gauge, and the keyframes of
its clips (pack/Models/<model>-clips.json) for tools/IndustrialHeadlessBuild.cs, which
builds the AnimationClips (the ADK build does not import FBX animation).

  blender -b --factory-startup --python export.py -- --pack ../pack [--gauge 3ft] [--stacks] [--arr 042]

Besides the engine (ir-porter-<gauge>), each swappable part is its own model for the game's
DetailModel components: ir-cab-<wood|steel>-<gauge>, ir-end-<option>-<gauge> (built at the
front; the rear uses the same model turned round) and ir-stack-<style>. --arr 042 exports the
back-truck engine (ir-porter042-<gauge>) alone: it fits the same part models.

Moving parts leave at their zero pose (crank angle 0, controls shut and centred), each an
object pair named <part>__<material> with its origin on the part's pivot. The headless
build puts each part under a pivot transform and keys that.

Clips (sampled here in Blender space: x right, y forward, z up; the build maps them):
  Drivers   one wheel revolution, rolling forward, over 1 s (the game sets clip time to
            the revolution fraction)
  Throttle  shut (0) to wide open (1)
  Reverser  full reverse (0), centre (0.5), full forward (1)
  Trailing  (0-4-2) one revolution of the truck wheels, over 1 s; the game swings the truck
            itself (the "trailing" transform) and keeps it out of the other clips
  Coal      the coal load ("coalload") from empty (0, lowered) to full (1); the game's
            LoadAnimation sets the time to the fuel slot's fill fraction
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import porter as P  # noqa: E402
import porter_cab as PC  # noqa: E402
import porter_details as D  # noqa: E402
import porter_ends as PE  # noqa: E402
import texbake  # noqa: E402
from geom import smooth  # noqa: E402

DRIVER_SAMPLES = 72
MAT_PREFIX = "porter-"


def model_name(gauge, arr="040"):
    return f"ir-porter-{gauge}" if arr == "040" else f"ir-porter{arr}-{gauge}"


def clips(gauge, arr="040"):
    P.set_arrangement(arr)
    g = P.GAUGES[gauge]
    base = P.pose(0.0, g)
    base.update(D.control_pose())

    def delta(tr, names):
        out = {}
        for n in names:
            (loc, rx), (loc0, rx0) = tr[n], base[n]
            out[n] = [loc[0] - loc0[0], loc[1] - loc0[1], loc[2] - loc0[2], rx - rx0]
        return out

    running = [n for n in base if n not in ("throttle", "reverser", "trailing", "trailingwheels", "coalload")]
    drivers = []
    for i in range(DRIVER_SAMPLES + 1):
        # rolling forward (+y) turns the wheels by negative angles about +x
        theta = -2 * math.pi * i / DRIVER_SAMPLES
        drivers.append(delta(P.pose(theta, g), running))
    # unwrap: the wheel angle runs on to -2 pi rather than jumping back
    throttle = [delta(D.control_pose(throttle=i / 10), ["throttle"]) for i in range(11)]
    # Johnson bar forward = top toward the smokebox = negative angle about +x
    reverser = [delta(D.control_pose(reverser=-(2 * i / 10 - 1)), ["reverser"]) for i in range(11)]

    def pack(samples):
        names = list(samples[0])
        return {"length": 1.0, "parts": {n: [s[n] for s in samples] for n in names}}

    out = {"Drivers": pack(drivers), "Throttle": pack(throttle), "Reverser": pack(reverser),
           # fill fraction 0 (empty, lowered) to 1 (full, as built)
           "Coal": pack([{"coalload": [0.0, 0.0, -(1 - i / 10) * P.coal_drop(), 0.0]} for i in range(11)])}
    if arr == "042":
        out["Trailing"] = pack([{"trailingwheels": [0.0, 0.0, 0.0, -2 * math.pi * i / DRIVER_SAMPLES]}
                                for i in range(DRIVER_SAMPLES + 1)])
    return out


MOVING = {"wheels_f", "wheels_r", "throttle", "reverser", "trailing", "trailingwheels", "coalload"} | {
    f"{p}_{s}" for p in ("siderod", "mainrod", "crosshead", "rocker", "valverod") for s in "lr"}


def write_fbx(path, objs):
    """Name, turn and export objects; returns the triangle count."""
    tris = 0
    turn = Matrix.Rotation(math.pi, 4, "Z")
    for ob in objs:
        mat = ob.data.materials[0].name[len(MAT_PREFIX):]
        part = ob.name[: -(len(mat) + 1)]
        ob.name = f"{part}__{mat}" if part in MOVING else f"body__{mat}"
        # bake the pose rotation into the mesh, then turn the model so the smokebox
        # faces Unity +Z (with these FBX axes Blender +y lands on Unity -z)
        rot = ob.matrix_basis.to_3x3().to_4x4()
        ob.data.transform(turn @ rot)
        ob.location = turn @ ob.location
        ob.rotation_euler = (0, 0, 0)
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
    return tris


def uv_check(bad, gauge, model):
    """The baked textures' UVs (texbake.py, made on 3 ft) are copied by loop index: an object
    whose topology differs on this gauge keeps no UVs and would show its texture scrambled."""
    if bad:
        print(f"UV MISMATCH {model} {gauge}: {', '.join(bad)} (keep counts gauge-independent: spaced(ref=))")


def export(pack_dir, gauge, stacks, arr="040"):
    """The engine without its swappable parts, then the parts: cabs and end equipment for
    this gauge, and (with stacks) the stacks, which are the same for every gauge. The 0-4-2
    is the engine alone (it uses the 0-4-0's part models)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = P.make_materials()
    for key, m in mats.items():
        m.name = MAT_PREFIX + key
    models = os.path.join(pack_dir, "Models")
    os.makedirs(models, exist_ok=True)
    objs, _ = P.build(gauge, None, 0.0, mats, cab=None, front=None, rear=None, arr=arr)
    uvs = texbake.load_uv_cache()
    uv_check(texbake.apply_uvs(objs, "engine" + arr, uvs), gauge, "engine" + arr)
    name = model_name(gauge, arr)
    write_fbx(os.path.join(models, name + ".fbx"), objs)
    with open(os.path.join(models, name + "-clips.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(clips(gauge, arr), f)
    if arr != "040":
        return
    P.set_arrangement("040")
    parts = [("cab", c) for c in PC.CABS] + [("end", e) for e in PE.ENDS]
    if stacks:
        parts += [("stack", s) for s in P.STACKS]
    for kind, choice in parts:
        objs = P.part(kind, choice, gauge, mats)
        smooth(objs)
        uv_check(texbake.apply_uvs(objs, f"{kind}-{choice}", uvs), gauge, f"{kind}-{choice}")
        write_fbx(os.path.join(models, P.part_model(kind, choice, gauge) + ".fbx"), objs)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--pack", required=True)
    p.add_argument("--gauge", default="3ft", choices=sorted(P.GAUGES))
    p.add_argument("--stacks", action="store_true", help="also export the stacks (gauge-independent)")
    p.add_argument("--arr", default="040", choices=["040", "042"])
    o = p.parse_args(argv)
    export(os.path.abspath(o.pack), o.gauge, o.stacks, o.arr)


if __name__ == "__main__":
    main()
