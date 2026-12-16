"""Bake the mine car's surface textures (as texbake.py does for the Porters).

  blender -b --factory-startup --python texbake_minecar.py -- --pack ../pack

One car body and its two axles on 3 ft gauge; the other gauges copy the UVs by loop index
(build/uv/minecar-uv.npz, export_minecar.py). Textures: ir-minecar-<mat>-albedo.png,
mgs_ir-minecar-<mat>.png, ir-minecar-<mat>-normal.png.
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import minecar as MC  # noqa: E402
import texbake as TB  # noqa: E402
import texrules as TR  # noqa: E402

UV_CACHE = os.path.join(TB.HERE, "..", "build", "uv", "minecar-uv.npz")
UNTEXTURED = {"coal", "rail", "ties"}


def wood(F, g):
    """Coal-car boards: rough sawn, black with coal dust inside and low down, scraped pale where
    the load slides and the door bangs."""
    alb, met, sm, h = TR.rough_timber(F, g)
    P, N = F["P"], F["N"]
    hw = g["box_hw"]
    inner = (np.abs(P[:, 0]) < hw - 0.02) & (np.abs(P[:, 1]) < g["hl"] - 0.02) & (P[:, 2] > g["floor"] - 0.01)
    coal = np.clip(0.55 * inner + 0.35 * TR.smoothstep(0.4, 0.8, TR.fbm(P, 4.0, 3, seed=201)), 0, 1)
    alb = alb * (1 - 0.6 * coal[:, None])
    scrape = inner * TR.smoothstep(0.55, 0.8, TR.fbm(P * np.array([1, 0.2, 1], np.float32), 25.0, 2, seed=202))
    alb = np.clip(alb * (1 + 0.25 * scrape[:, None]), 0, 1)
    sm = np.clip(sm + 0.15 * coal * TR.smoothstep(0.5, 0.8, TR.fbm(P, 30.0, 2, seed=203)), 0.05, 0.6)
    return alb, met, sm, h


def iron(F, g):
    return TR.paint(F, g, gloss=0.35, dirt=1.6, low_top=0.7, sheet=False)


RULES = {"wood": wood, "iron": iron, "wheel": TR.wheel, "tread": TR.tyre, "steel": TR.bright_steel}


def build_scene(gauge="3ft"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = MC.make_materials()
    targets = {}
    for ob in MC.build_body(gauge, mats):
        targets[("body", TB.strip(ob.name))] = ob
    for k, ya in enumerate((-MC.Y_AX, MC.Y_AX)):
        turning, fixed = MC.build_axle(gauge, mats)
        for ob in turning + fixed:
            ob.location.y = ya
            if k == 1:                      # the second axle is context only
                ob.name = "ctx|" + ob.name
                continue
            targets[("axle", TB.strip(ob.name))] = ob
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -0.005))
    bpy.context.active_object.data.materials.append(mats["ties"])
    return {k: v for k, v in targets.items() if v.data.materials[0].name not in UNTEXTURED}


def apply_uvs(objs, model, cache=None):
    if cache is None:
        cache = {}
        if os.path.exists(UV_CACHE):
            with np.load(UV_CACHE) as z:
                cache = {k: z[k] for k in z.files}
    return TB.apply_uvs(objs, model, cache)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True)
    ap.add_argument("--density", type=float, default=380.0)
    o = ap.parse_args(argv)
    tex_dir = os.path.join(os.path.abspath(o.pack), "Textures")
    t0 = time.time()
    targets = build_scene()
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob["station_x"] = 0.0
            if "|" not in ob.name:
                ob.name = "S0|" + ob.name
    by_mat = {}
    for (model, name), ob in targets.items():
        by_mat.setdefault(ob.data.materials[0].name, []).append((model, name, ob))
    cache, sizes = {}, {}
    for mat_name, items in sorted(by_mat.items()):
        objs = [ob for _, _, ob in items]
        area = sum(TB.mesh_area(ob) for ob in objs)
        px = math.sqrt(area / 0.55) * o.density
        sizes[mat_name] = int(min(2048, max(256, 2 ** round(math.log2(px) + 0.15))))
        TB.unwrap(objs)
        for model, name, ob in items:
            cache[f"{model}|{name}"] = TB.uv_array(ob)
        print(f"{mat_name}: {len(objs)} objects, {area:.1f} m2 -> {sizes[mat_name]}", flush=True)
    np.savez_compressed(UV_CACHE, **cache)
    g = {"box_hw": MC.box_hw(MC.GAUGES["3ft"]), "hl": MC.HL, "floor": MC.Z_FLOOR,
         "stack_y": 99.0, "stack_top": 99.0, "axles": [(-MC.Y_AX, MC.R, MC.R), (MC.Y_AX, MC.R, MC.R)]}
    saved = TB.PREFIX
    TB.PREFIX = "ir-minecar-"
    saved_rules = TB.texrules.RULES
    TB.texrules.RULES = RULES
    try:
        for mat_name, items in sorted(by_mat.items()):
            TB.texture_material(mat_name, [ob for _, _, ob in items], [m for m, _, _ in items],
                                sizes[mat_name], tex_dir, g)
    finally:
        TB.PREFIX = saved
        TB.texrules.RULES = saved_rules
    print(f"texbake minecar done, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
