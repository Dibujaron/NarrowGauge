"""Bake the Porters' surface textures: one texture set per material, shared by every gauge.

  blender -b --factory-startup --python texbake.py -- --pack ../pack [--only body,wood] [--density 330]

Every model that uses a material (the 0-4-0 and 0-4-2 engines, both cabs, the four end options,
the five stacks) has its UV islands for that material packed into the material's own atlas, so
the material names, and with them the paint RendererGroups, stay as they were. The models are
built on 3 ft gauge and laid out side by side, each on a full engine so occlusion between them is
right. The other gauges have the same topology (porter.py keeps counts the same on every gauge),
so export.py copies these UVs to them by loop index (build/uv/porter-uv.npz) and the 3 ft bake
serves all nine.

Per material, written to pack/Textures:
  ir-<mat>-albedo.png   linear multiplier under the paint colour, sRGB-encoded
  mgs_ir-<mat>.png      mask: R metallic, G ambient occlusion (1 = open), A smoothness
  ir-<mat>-normal.png   tangent space: Cycles' bevel-node bake (rounded edges) plus the fine
                        relief texrules.py describes

Cycles bakes ambient occlusion (long and short range; moving parts only see themselves, as their
neighbours move round them) and the bevel normals; numpy does the rest (texrules.py).
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import porter as P  # noqa: E402
import porter_cab as PC  # noqa: E402
import porter_ends as PE  # noqa: E402
import texrules  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
UV_CACHE = os.path.join(HERE, "..", "build", "uv", "porter-uv.npz")
PREFIX = "ir-"
UNTEXTURED = {"glass", "coal", "interior", "lamp", "rope", "rail", "ties"}
MOVING = ("wheels_f", "wheels_r", "throttle", "reverser", "trailing", "trailingwheels", "coalload",
          "siderod", "mainrod", "crosshead", "rocker", "valverod")
SPACING = 8.0                       # metres between the stations


def is_moving(part):
    return part.startswith(MOVING)


# --------------------------------------------------------------------------
# the scene: one station per set of part models, each on a whole engine

STATIONS = [
    # (arr, stack, cab, front, rear, models baked from this station)
    ("040", "straight", "wood", "steps", "steps", ["engine040", "stack-straight", "cab-wood", "end-steps"]),
    ("040", "taper", "steel", "footboard", "footboard", ["stack-taper", "cab-steel", "end-footboard"]),
    ("040", "diamond", "wood", "woodpilot", "steps", ["stack-diamond", "end-woodpilot"]),
    ("040", "balloon", "wood", "ironpilot", "steps", ["stack-balloon", "end-ironpilot"]),
    ("040", "sunflower", "wood", "steps", "steps", ["stack-sunflower"]),
    ("042", "straight", "wood", "steps", "steps", ["engine042"]),
]


def model_of(objname, arr):
    """The game model an object of P.build() belongs to, and its name within that model."""
    for pre in ("stack-", "cab-", "end-"):
        if objname.startswith(pre):
            return objname.split("_", 1)[0]
    if objname.startswith("rear_"):
        return None                          # the rear end: the same model as the front, turned
    return "engine" + arr


def strip(name):
    return name.rsplit(".", 1)[0] if name[-4:-3] == "." and name[-3:].isdigit() else name


def build_scene(gauge="3ft"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = P.make_materials()
    targets = {}                              # (model, objname) -> object
    for k, (arr, stack, cab, front, rear, models) in enumerate(STATIONS):
        objs, _ = P.build(gauge, stack, 0.0, mats, cab=cab, front=front, rear=rear, arr=arr)
        for ob in objs:
            name = strip(ob.name)
            ob.location.x += k * SPACING
            ob["station_x"] = k * SPACING
            ob.name = f"S{k}|{name}"
            model = model_of(name, arr)
            mat = ob.data.materials[0].name
            if model in models and mat not in UNTEXTURED:
                targets[(model, name)] = ob
    P.set_arrangement("040")
    # ground under all of them, for the occlusion under the frames
    bpy.ops.mesh.primitive_plane_add(size=1, location=(SPACING * len(STATIONS) / 2 - SPACING / 2, 0, -0.005))
    gnd = bpy.context.active_object
    gnd.scale = (SPACING * len(STATIONS) + 10, 20, 1)
    gnd.data.materials.append(mats["ties"])
    return mats, targets


# --------------------------------------------------------------------------
# UVs

def mesh_area(ob):
    return sum(p.area for p in ob.data.polygons) * abs(ob.matrix_world.determinant()) ** (2 / 3)


def unwrap(objs):
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        if not ob.data.uv_layers:
            ob.data.uv_layers.new(name="UVMap")
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0015, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def uv_array(ob):
    uv = np.zeros(len(ob.data.loops) * 2, np.float32)
    ob.data.uv_layers.active.data.foreach_get("uv", uv)
    return uv.reshape(-1, 2)


def set_uv(ob, uv):
    me = ob.data
    if len(me.loops) != len(uv):
        return False
    layer = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    return True


def load_uv_cache():
    if not os.path.exists(UV_CACHE):
        return {}
    with np.load(UV_CACHE) as z:
        return {k: z[k] for k in z.files}


def apply_uvs(objs, model, cache=None, part_name=None):
    """Give each object of one model its UVs from the cache (export.py, previews). Objects are
    named <objname> as P.build()/P.part() makes them; part_name renames a part's prefix (the
    preview's rear end is 'rear_*', the model 'end-<choice>'). Returns the names that did not fit."""
    cache = load_uv_cache() if cache is None else cache
    bad = []
    for ob in objs:
        name = strip(ob.name)
        if part_name:
            name = part_name + "_" + name.split("_", 1)[1]
        uv = cache.get(f"{model}|{name}")
        if uv is None:
            continue
        if not set_uv(ob, uv):
            bad.append(name)
    return bad


def dress(objs, arr, rear, tex_dir):
    """Preview: UVs from the cache and the baked textures on the Blender materials, wired as the
    game's shader reads them (paint colour x albedo, mask R metallic, A smoothness, normal map)."""
    cache = load_uv_cache()
    bad = []
    for ob in objs:
        name = strip(ob.name)
        if name.startswith("rear_"):
            model, name = f"end-{rear}", f"end-{rear}_" + name.split("_", 1)[1]
        else:
            model = model_of(name, arr)
        uv = cache.get(f"{model}|{name}")
        if uv is not None and not set_uv(ob, uv):
            bad.append(name)
    dress_materials({ob.data.materials[0] for ob in objs if ob.data.materials}, tex_dir)
    if bad:
        print("dress: UVs did not fit", bad)


def dress_materials(mats, tex_dir):
    for mat in mats:
        key = mat.name.split(".")[0]
        alb = os.path.join(tex_dir, f"{PREFIX}{key}-albedo.png")
        if not os.path.exists(alb) or mat.get("dressed"):
            continue
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        N, L = nt.nodes.new, nt.links.new

        def img(path, cs):
            n = N("ShaderNodeTexImage")
            n.image = bpy.data.images.load(path, check_existing=True)
            n.image.colorspace_settings.name = cs
            n.image.alpha_mode = "CHANNEL_PACKED"
            return n
        a = img(alb, "sRGB")
        m = img(os.path.join(tex_dir, f"mgs_{PREFIX}{key}.png"), "Non-Color")
        nm = img(os.path.join(tex_dir, f"{PREFIX}{key}-normal.png"), "Non-Color")
        mul = N("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
        L(a.outputs["Color"], mul.inputs[7])
        L(mul.outputs[2], bsdf.inputs["Base Color"])
        sep = N("ShaderNodeSeparateColor")
        L(m.outputs["Color"], sep.inputs[0])
        L(sep.outputs[0], bsdf.inputs["Metallic"])
        inv = N("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        L(m.outputs["Alpha"], inv.inputs[1])
        L(inv.outputs[0], bsdf.inputs["Roughness"])
        nmn = N("ShaderNodeNormalMap")
        L(nm.outputs["Color"], nmn.inputs["Color"])
        L(nmn.outputs["Normal"], bsdf.inputs["Normal"])
        mat["dressed"] = True


# --------------------------------------------------------------------------
# Cycles bakes

def _bake_image(name, size, colorspace):
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True)
    img.colorspace_settings.name = colorspace
    return img


def bake(objs, mat, size, kind):
    """kind 'ao': R long-range AO, G short-range (crevices), B long-range seeing only the object
    itself. kind 'normal': tangent-space normals with the bevel node's rounded edges."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24 if kind == "ao" else 16
    sc.render.bake.margin = 24
    sc.render.bake.margin_type = "EXTEND"
    sc.render.bake.use_clear = True
    nt = mat.node_tree
    keep = list(nt.nodes)
    N, L = nt.nodes.new, nt.links.new
    out = next(n for n in keep if n.type == "OUTPUT_MATERIAL")
    old = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
    new_nodes = []

    def node(t):
        n = N(t)
        new_nodes.append(n)
        return n
    if kind == "ao":
        comb = node("ShaderNodeCombineColor")
        for ch, dist, local in ((0, 0.45, False), (1, 0.06, False), (2, 0.45, True)):
            ao = node("ShaderNodeAmbientOcclusion")
            ao.samples = 8
            ao.only_local = local
            ao.inputs["Distance"].default_value = dist
            L(ao.outputs["AO"], comb.inputs[ch])
        em = node("ShaderNodeEmission")
        L(comb.outputs[0], em.inputs["Color"])
        L(em.outputs[0], out.inputs["Surface"])
        img = _bake_image("bake_ao", size, "Non-Color")
    else:
        bsdf = node("ShaderNodeBsdfDiffuse")
        bev = node("ShaderNodeBevel")
        bev.samples = 8
        bev.inputs["Radius"].default_value = 0.008
        L(bev.outputs["Normal"], bsdf.inputs["Normal"])
        L(bsdf.outputs[0], out.inputs["Surface"])
        img = _bake_image("bake_nrm", size, "Non-Color")
    tex = node("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    t0 = time.time()
    if kind == "ao":
        bpy.ops.object.bake(type="EMIT")
    else:
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
    px = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(px)
    for n in new_nodes:
        nt.nodes.remove(n)
    if old is not None:
        L(old, out.inputs["Surface"])
    print(f"  bake {kind} {mat.name} {size}: {time.time() - t0:.0f} s", flush=True)
    return px.reshape(size, size, 4)


# --------------------------------------------------------------------------
# texel fields

def pieces(tris_v, nverts):
    """Connected pieces: a label per triangle (min-label propagation over shared vertices)."""
    lab = np.arange(nverts)
    while True:
        m = lab[tris_v].min(1)
        new = lab.copy()
        for c in range(3):
            np.minimum.at(new, tris_v[:, c], m)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    return lab[tris_v[:, 0]]


def tri_data(objs, model_names):
    """Triangles of all objects in world space with their UVs and per-triangle piece data."""
    out = {k: [] for k in ("uv", "co", "no", "seed", "axis", "ctr", "ext", "part", "model", "moving")}
    parts = []
    for oi, (ob, model) in enumerate(zip(objs, model_names)):
        me = ob.data
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        tl = np.empty(nt * 3, np.int32)
        me.loop_triangles.foreach_get("loops", tl)
        tv = np.empty(nt * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tv)
        tl, tv = tl.reshape(-1, 3), tv.reshape(-1, 3)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        mw = np.array(ob.matrix_world, np.float32)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        co[:, 0] -= ob.get("station_x", 0.0)          # rules see the engine's own coordinates
        cn = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3) @ np.linalg.inv(mw[:3, :3]).T
        cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-9
        uv = uv_array(ob)
        lab = pieces(tv, len(me.vertices))
        ids, inv = np.unique(lab, return_inverse=True)
        tco = co[tv]
        lo = np.full((len(ids), 3), 1e9, np.float32)
        hi = np.full((len(ids), 3), -1e9, np.float32)
        np.minimum.at(lo, inv, tco.min(1))
        np.maximum.at(hi, inv, tco.max(1))
        ext = hi - lo
        ctr = (hi + lo) / 2
        axis = np.zeros_like(ext)
        axis[np.arange(len(ids)), ext.argmax(1)] = 1.0
        rng = np.random.default_rng(1000 + oi)
        seed = rng.random(len(ids)).astype(np.float32)
        name = strip(ob.name).split("|", 1)[1]
        mat = ob.data.materials[0].name
        part = name[: -(len(mat) + 1)]
        parts.append(part)
        out["uv"].append(uv[tl])
        out["co"].append(tco)
        out["no"].append(cn[tl])
        out["seed"].append(seed[inv])
        out["axis"].append(axis[inv])
        out["ctr"].append(ctr[inv])
        out["ext"].append(ext[inv])
        out["part"].append(np.full(nt, oi, np.int32))
        out["model"].append(np.full(nt, oi, np.int32))
        out["moving"].append(np.full(nt, is_moving(part), bool))
    return {k: np.concatenate(v) for k, v in out.items()}, parts


def rasterize(T, size, pad=12):
    """Per texel: the triangle covering it (or, in the padding, a neighbour's) and barycentrics.
    Row 0 is v = 0, as Blender's image pixels."""
    tri = np.full((size, size), -1, np.int32)
    bary = np.zeros((size, size, 3), np.float32)
    uvs = T["uv"] * size
    for i, p in enumerate(uvs):
        x0, y0 = np.floor(p.min(0)).astype(int)
        x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any():
            continue
        r = (ys[inside] - 0.5).astype(int)
        c = (xs[inside] - 0.5).astype(int)
        tri[r, c] = i
        bary[r, c] = np.stack([w0[inside], w1[inside], w2[inside]], -1)
    covered = tri >= 0
    # pad outward: copy a neighbour's triangle, extrapolating its barycentrics
    for _ in range(pad):
        empty = tri < 0
        if not empty.any():
            break
        t0, b0 = tri.copy(), bary.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            st = np.roll(t0, (dy, dx), (0, 1))
            fill = empty & (st >= 0) & (tri < 0)
            tri[fill] = st[fill]
            bary[fill] = np.roll(b0, (dy, dx), (0, 1))[fill]
    return tri, bary, covered


class Fields(dict):
    pass


def fields(T, tri, bary, names, models):
    have = tri >= 0
    t = tri[have]
    b = bary[have]
    F = Fields()
    F["P"] = (T["co"][t] * b[:, :, None]).sum(1).astype(np.float32)
    n = (T["no"][t] * b[:, :, None]).sum(1)
    F["N"] = (n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)).astype(np.float32)
    for k in ("seed", "axis", "ctr", "ext", "moving"):
        F[k] = T[k][t]
    part_idx = T["part"][t]
    F["part"] = part_idx
    F["model_idx"] = T["model"][t]
    F["model_is"] = lambda pre: np.isin(F["model_idx"], [i for i, m in enumerate(models) if m.startswith(pre)])
    F["part_is"] = lambda pre: np.isin(part_idx, [i for i, m in enumerate(names) if m.startswith(pre)])
    return F, have


def geometry():
    """Shapes the rules refer to (3 ft, body heights lowered by DROP as built)."""
    d = P.DROP
    axles = [(P.Y_AXF, P.R, P.R), (P.Y_AXR, P.R, P.R), (P.Y_AXT, P.R_T, P.R_T)]
    return {"stack_y": P.Y_STACK, "stack_top": P.H_EXTREME - 0.05, "filler_y": P.Y_FILLER,
            "tank_bot": P.Z_TANK_BOT - d, "tank_top": P.Z_TANK_TOP - d, "axles": axles}


def normal_from_height(h, P3, have, strength=1.0):
    """Tangent-space normal (x along u, y along v) from a height grid, slopes per metre."""
    def slope(axis):
        hp, hm = np.roll(h, -1, axis), np.roll(h, 1, axis)
        okp, okm = np.roll(have, -1, axis), np.roll(have, 1, axis)
        dp = np.linalg.norm(np.roll(P3, -1, axis) - np.roll(P3, 1, axis), axis=-1)
        ok = okp & okm & (dp > 1e-6) & (dp < 0.05)
        return np.where(ok, (hp - hm) / np.maximum(dp, 1e-6), 0.0) * strength
    su, sv = slope(1), slope(0)
    return -su, -sv


def save_png(path, arr):
    n = arr.shape[0]
    rgba = np.ones((n, n, 4), np.float32)
    rgba[..., :arr.shape[-1]] = arr
    im = bpy.data.images.new(os.path.basename(path), n, n, alpha=True)
    im.colorspace_settings.name = "Non-Color"           # bytes as given
    im.pixels.foreach_set(np.clip(rgba, 0, 1).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def texture_material(mat_name, objs, models, size, tex_dir, g):
    mat = objs[0].data.materials[0]
    ao = bake(objs, mat, size, "ao")
    nrm = bake(objs, mat, size, "normal")
    t0 = time.time()
    T, names = tri_data(objs, models)
    tri, bary, covered = rasterize(T, size)
    F, have = fields(T, tri, bary, names, models)
    ao_long = np.where(F["moving"], ao[..., 2][have], ao[..., 0][have])
    ao_short = ao[..., 1][have]
    bn = nrm[..., :3][have] * 2 - 1
    # the bevel node also rounds the shallow creases between the facets of curved surfaces
    # (5 degrees on the tank), which banded the highlights: keep only real edges
    bend = np.degrees(np.arccos(np.clip(bn[:, 2], -1, 1)))
    keep = texrules.smoothstep(6.0, 14.0, bend)
    bn = bn * keep[:, None] + np.array([[0, 0, 1.0]], np.float32) * (1 - keep[:, None])
    bn /= np.linalg.norm(bn, axis=1, keepdims=True) + 1e-9
    F["ao"] = np.clip(ao_long, 0, 1)
    F["edge"] = np.clip((1 - bn[:, 2]) * 10, 0, 1).astype(np.float32)
    F["cav"] = np.clip(smooth_cav(ao_short) * (0.4 + 0.6 * (1 - F["edge"])), 0, 1)
    alb, met, sm, h = texrules.RULES[mat_name](F, g)
    # grids
    A = np.ones((size, size, 3), np.float32)
    A[have] = alb
    M = np.zeros((size, size, 4), np.float32)
    M[..., 1] = 1
    M[..., 3] = 0.5
    occ = np.clip(0.3 + 0.7 * (0.75 * F["ao"] + 0.25 * ao_short), 0, 1)
    M[have] = np.stack([met, occ, np.zeros_like(met), sm], 1)
    H = np.zeros((size, size), np.float32)
    H[have] = h
    P3 = np.zeros((size, size, 3), np.float32)
    P3[have] = F["P"]
    dx, dy = normal_from_height(H, P3, have)
    bnx = np.zeros((size, size, 3), np.float32)
    bnx[..., 2] = 1
    bnx[have] = bn
    # whiteout blend of the bevel normal and the relief
    n = np.stack([bnx[..., 0] + dx, bnx[..., 1] + dy, bnx[..., 2]], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    base = os.path.join(tex_dir, PREFIX + mat_name)
    save_png(base + "-albedo.png", to_srgb(A))
    save_png(os.path.join(tex_dir, f"mgs_{PREFIX}{mat_name}.png"), M)
    save_png(base + "-normal.png", n * 0.5 + 0.5)
    print(f"  rules {mat_name}: {time.time() - t0:.0f} s ({have.sum()} texels)", flush=True)


def smooth_cav(ao_short):
    return np.clip((0.92 - ao_short) / 0.5, 0, 1)


# --------------------------------------------------------------------------

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True)
    ap.add_argument("--only", default="", help="comma-separated materials (UVs are redone for all)")
    ap.add_argument("--density", type=float, default=330.0, help="texels per metre")
    ap.add_argument("--max", type=int, default=4096)
    o = ap.parse_args(argv)
    tex_dir = os.path.join(os.path.abspath(o.pack), "Textures")
    os.makedirs(os.path.dirname(UV_CACHE), exist_ok=True)
    t0 = time.time()
    mats, targets = build_scene()
    by_mat = {}
    for (model, name), ob in targets.items():
        by_mat.setdefault(ob.data.materials[0].name, []).append((model, name, ob))
    cache = {}
    sizes = {}
    for mat_name, items in sorted(by_mat.items()):
        objs = [ob for _, _, ob in items]
        area = sum(mesh_area(ob) for ob in objs)
        px = math.sqrt(area / 0.55) * o.density
        size = int(min(o.max, max(256, 2 ** round(math.log2(px) + 0.15))))
        sizes[mat_name] = size
        unwrap(objs)
        for model, name, ob in items:
            cache[f"{model}|{name}"] = uv_array(ob)
        print(f"{mat_name}: {len(objs)} objects, {area:.1f} m2 -> {size}", flush=True)
    np.savez_compressed(UV_CACHE, **cache)
    print(f"uv cache {UV_CACHE} ({len(cache)} objects), {time.time() - t0:.0f} s", flush=True)
    only = set(filter(None, o.only.split(",")))
    g = geometry()
    for mat_name, items in sorted(by_mat.items()):
        if only and mat_name not in only:
            continue
        objs = [ob for _, _, ob in items]
        models = [model for model, _, _ in items]
        texture_material(mat_name, objs, models, sizes[mat_name], tex_dir, g)
    print(f"texbake done, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
