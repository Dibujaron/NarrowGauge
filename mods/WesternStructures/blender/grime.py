"""Grime on every model, put on by kit.export_fbx (U&W punchlist R3; author, 2026-12-29: "most everything could use some
grime at various levels").

The game's Standard Environment shader has two ways to dirty a surface, and both are used:
  _Wear              blotches of dark brown from a world-space noise, heavier in the texture's own creases. One value per
                     material, so each level has its own copy of the material: "<material>_g<level>".
  _UV1DiffuseColor   a tint laid over the paint by the second UV's V: none at V = 0, full at V = 0.5. That puts dirt in
                     places: mud splashed up from the ground, dust where a wall is sheltered (eaves, corners, under
                     sills), soot round smoke jacks and stacks and over the engine doors.
Large walls and roofs are cut into pieces of about 2 m so the second UV has corners to change at. tools/pack_textures.py
writes the levels' materials, for the ones the models use.
"""
import fnmatch
import math

try:
    import bmesh
    import bpy
    from mathutils import Vector, noise
    from mathutils.bvhtree import BVHTree
except ImportError:                                          # tools/pack_textures.py only wants LEVELS
    Vector = None

# level: wear added to the material's own; strength of the tint; its colour (sRGB; mid grey 0.73 changes nothing);
# how much each kind of dirt counts
LEVELS = {
    1: dict(wear=0.08, tint=0.55, colour=(0.42, 0.37, 0.30), splash=0.55, shelter=0.55, soot=0.4, all=0.04),
    2: dict(wear=0.18, tint=0.75, colour=(0.38, 0.33, 0.27), splash=0.80, shelter=0.80, soot=0.6, all=0.12),
    3: dict(wear=0.30, tint=0.88, colour=(0.31, 0.28, 0.24), splash=0.90, shelter=1.00, soot=1.0, all=0.24),
    4: dict(wear=0.42, tint=0.95, colour=(0.26, 0.24, 0.22), splash=0.95, shelter=1.10, soot=1.1, all=0.38),
}
# model (first match wins): level. 0: rock, earth and wire, left alone
MODELS = [
    ("fremont-*", 0), ("moonlake-dam", 0), ("smelter-bank", 0), ("gravel-pile", 0), ("gilsonite-dump", 0), ("telegraph-*", 0),
    ("smelter-office", 2), ("smelter-*", 4), ("sawmill-burner", 4), ("coalbin", 4), ("transload-coal", 4), ("dyer-mill", 4),
    ("roundhouse-*", 3), ("backshop-*", 3), ("carshop-*", 3), ("enginehouse-*", 3), ("ewing-works", 3), ("blacksmith", 3),
    ("oilplant", 3), ("transload-*", 3), ("sawmill-*", 3), ("gilsonite-*", 3), ("logging-jammer", 3), ("dyer-*", 3), ("toolhouse-*", 3),
    ("lumber-stack", 1), ("logging-deck", 1), ("house-*", 1), ("store-*", 1), ("post-office", 1), ("office-*", 1), ("town-hotel-*", 1),
    ("depot-hq", 1), ("depot-union", 1), ("meetinghouse", 1), ("schoolhouse", 1), ("tabernacle", 1), ("hotel", 1), ("rrhotel", 1),
    ("boathouse", 1), ("vehicle-modelt", 1), ("vehicle-buggy", 1),
    ("*", 2),
]
CLEAN = {"glass", "window_dark", "coal", "gilsonite", "cinders", "oil_stain", "insulator", "wire", "straw", "hay", "hay_load", "slag", "slag_crust"}
# walls and roofs whose large faces are cut up
CUT = {"siding", "roof", "clapboard", "wainscot", "shingle", "brick", "stack_brick", "soot", "flue_stone", "rust_iron", "ff_white", "barn_red",
       "lap_grey", "lap_red", "brick_buff", "brick_white", "concrete", "adobe", "door", "tank"}
SMOKE = {"iron", "soot", "brick", "stack_brick", "brick_buff", "brick_white"}        # what a chimney can be made of
PAINT = {"trim", "door", "sash", "ff_green"}      # fresh paint shows most on these at the working buildings
SHOPS = ("enginehouse-*", "backshop-*", "roundhouse-*", "smelter-dinkyshed", "ewing-works")   # engines smoke at their doors


def level(model):
    return next(v for k, v in MODELS if fnmatch.fnmatch(model, k))


def pieces(me):
    par = list(range(len(me.vertices)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for e in me.edges:
        par[find(e.vertices[0])] = find(e.vertices[1])
    out = {}
    for v in me.vertices:
        out.setdefault(find(v.index), []).append(v.co)
    for vs in out.values():
        lo = Vector(min(c[i] for c in vs) for i in range(3))
        yield lo, Vector(max(c[i] for c in vs) for i in range(3))


def chimneys(objs, top):
    """(x, y, z) of the tops of upright slim pieces that end near or above the roof: smoke jacks, stovepipes, stacks."""
    out = []
    for ob, mat in objs:
        if mat in SMOKE:
            for lo, hi in pieces(ob.data):
                w, d, h = hi - lo
                if h > 0.9 and max(w, d) < min(6.0, 0.9 * h) and hi.z > 0.75 * top and hi.z > 3.0:
                    p = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z))
                    if all((p.xy - q.xy).length > 0.8 for q in out):
                        out.append(p)
    return out


def cut(me, step=2.0):
    bm = bmesh.new()
    bm.from_mesh(me)
    lo = [min((v.co[i] for v in bm.verts), default=0) for i in range(3)]
    hi = [max((v.co[i] for v in bm.verts), default=0) for i in range(3)]
    for ax in (2, 0, 1):
        at = [lo[ax] + step * k for k in range(1, int((hi[ax] - lo[ax]) / step) + 1)]
        if ax == 2:
            at = [0.5, 1.3] + [z for z in at if z > 2.2]
        for x in at:
            faces = []
            for f in bm.faces:
                c = [v.co[ax] for v in f.verts]
                a, b = min(c), max(c)
                if b - a > (1.6 if ax == 2 else 1.5 * step) and a + 0.15 < x < b - 0.15:
                    faces.append(f)
            if faces:
                n = Vector((ax == 0, ax == 1, ax == 2))
                geom = list({e for f in faces for e in f.edges}) + faces + list({v for f in faces for v in f.verts})
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=n * x, plane_no=n, dist=1e-4)
    bm.to_mesh(me)
    bm.free()


def rays(n=20):
    g = math.pi * (3 - math.sqrt(5))
    for i in range(n):                                       # cosine-weighted hemisphere about +Z
        r = math.sqrt((i + 0.5) / n)
        yield Vector((r * math.cos(i * g), r * math.sin(i * g), math.sqrt(1 - r * r)))


RAYS = list(rays()) if Vector else []
REACH = 1.6


def apply(model, objs):
    """Cut, write the second UV and swap in the level's materials. objs: the Blender objects of one model."""
    lv = level(model)
    if not lv:
        return
    L = LEVELS[lv]
    todo = [(o, o.data.materials[0].name) for o in objs if o.type == "MESH" and o.data.materials]
    before = sum(len(p.vertices) - 2 for o, _ in todo for p in o.data.polygons)
    top = max(v.co.z for o, _ in todo for v in o.data.vertices)
    stacks = chimneys(todo, top)
    vehicle = model.startswith("vehicle-")
    for o, mat in todo:
        if mat in CUT and not vehicle:
            cut(o.data)
    vs, fs = [], []
    for o, _ in todo:
        k = len(vs)
        vs += [v.co.copy() for v in o.data.vertices]
        fs += [[k + i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(vs, fs)
    doors = [(lo + hi) / 2 for o, m in todo if m == "door" for lo, hi in pieces(o.data) if hi.z - lo.z > 3.0] \
        if any(fnmatch.fnmatch(model, s) for s in SHOPS) else []
    door_top = max((v.co.z for o, m in todo if m == "door" for v in o.data.vertices), default=0)
    seen = {}

    def dirt(co, n, mid):
        key = (round(co.x, 2), round(co.y, 2), round(co.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
        if key in seen:
            return seen[key]
        p = co.lerp(mid, 0.04) + n * 0.03
        q = n.to_track_quat("Z", "Y")
        shut = 0.0
        for r in RAYS:
            d = q @ r
            hit = tree.ray_cast(p, d, REACH)[3]
            if hit is not None:
                shut += 1 - hit / REACH
        s = L["all"] + L["shelter"] * max(0.0, shut / len(RAYS) - 0.06)
        if n.z < 0.5:
            s += L["splash"] * max(0.0, min(1.0, 1 - co.z / 1.3)) ** 1.5       # mud and dust off the ground
        for c in stacks:
            far = (co.xy - c.xy).length
            s += L["soot"] * 0.85 * math.exp(-(far / 2.6) ** 2) * (1.0 if n.z > 0.2 or co.z > c.z - 3 else 0.3)
        if doors and n.z < 0.5 and co.z > door_top - 0.6:
            near = min((co.xy - d.xy).length for d in doors)
            s += L["soot"] * 0.7 * math.exp(-(near / 2.8) ** 2)
        s *= 1.0 + 0.55 * noise.noise(co * 0.45) + 0.25 * noise.noise(co * 1.7)
        seen[key] = max(0.0, min(1.0, s))
        return seen[key]

    for o, mat in todo:
        if mat in CLEAN:
            continue
        me, more = o.data, 0.2 if lv >= 3 and mat in PAINT else 0.0
        uv = me.uv_layers.new(name="Grime", do_init=False).data
        for f in me.polygons:
            for li in f.loop_indices:
                uv[li].uv = (0.0, 0.5 * min(1.0, more + dirt(me.vertices[me.loops[li].vertex_index].co, f.normal, f.center)))
        me.uv_layers.active = me.uv_layers["UVMap"]
        me.uv_layers["UVMap"].active_render = True
        me.materials[0] = dirty_material(mat, lv)
    after = sum(len(p.vertices) - 2 for o, _ in todo for p in o.data.polygons)
    print(f"GRIME {model} level {lv}: {before} -> {after} triangles, {len(stacks)} chimneys, {len(doors)} engine door leaves")


def lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def dirty_material(mat, lv):
    """The level's copy of a material, its nodes doing what the game's shader does (Wear as a multiply by its brown, the
    second UV's tint as an overlay), so previews show the grime. Wear's noise stands in for the game's texture."""
    name = f"{mat}_g{lv}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    from materials import MATERIALS
    m = bpy.data.materials[mat].copy()
    m.name = name
    L, nt = LEVELS[lv], m.node_tree
    N, link = nt.nodes, nt.links.new
    bsdf = N["Principled BSDF"]
    base = bsdf.inputs["Base Color"]
    src = base.links[0].from_socket if base.links else None

    def mix(kind, fac, a, b):
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", kind
        link(fac, x.inputs[0])
        if a is None:
            x.inputs[6].default_value = base.default_value
        else:
            link(a, x.inputs[6])
        x.inputs[7].default_value = (*b, 1)
        return x.outputs[2]

    def calc(op, a, b=0.0, clamp=False):
        x = N.new("ShaderNodeMath")
        x.operation, x.use_clamp = op, clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                link(v, x.inputs[i])
        return x.outputs[0]
    geo, nz = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35
    nz.inputs["Detail"].default_value = 6
    link(geo.outputs["Position"], nz.inputs["Vector"])
    blot = calc("MULTIPLY", calc("SUBTRACT", nz.outputs[0], 0.4), 5.0, True)
    src = mix("MULTIPLY", calc("MULTIPLY", blot, min(1.0, MATERIALS[mat].get("wear", 0.0) + L["wear"])), src, lin((0.239, 0.184, 0.055)))
    uv, sep = N.new("ShaderNodeUVMap"), N.new("ShaderNodeSeparateXYZ")
    uv.uv_map = "Grime"
    link(uv.outputs[0], sep.inputs[0])
    src = mix("OVERLAY", calc("MULTIPLY", sep.outputs[1], 2 * L["tint"], True), src, lin(L["colour"]))
    link(src, base)
    return m
