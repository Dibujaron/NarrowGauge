"""Bottom maps of the pack's models, for the U&W ground check (tools/ground_check.py there; punchlist 106).

Run: blender -b --factory-startup --python tools/bottoms.py -- OUT.json [model ...]

For each pack/Models/*.fbx (or the named ones), casts rays straight up from below on a 0.5 m grid and keeps the lowest
surface hit in each cell. Written in Unity's local frame (the FBX export mirrors X: Blender +X is Unity -X, Blender +Y
is Unity -Z): {model: {"cell": 0.5, "x0": .., "z0": .., "nx": .., "nz": .., "y": [[lowest y or null, ...] per z row]}}.
"""
import json
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out, only = argv[0], set(argv[1:])
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "..", "pack", "Models")
CELL = 0.5

res = json.load(open(out)) if os.path.exists(out) and only else {}
for fn in sorted(os.listdir(MODELS)):
    name, ext = os.path.splitext(fn)
    if ext.lower() != ".fbx" or (only and name not in only):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, fn))
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.evaluated_get(dg).to_mesh()
        mw = ob.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[base + i for i in p.vertices] for p in me.polygons]
        ob.evaluated_get(dg).to_mesh_clear()
    if not verts:
        continue
    bvh = BVHTree.FromPolygons(verts, polys)
    xs = [v.x for v in verts]; ys = [v.y for v in verts]; zs = [v.z for v in verts]
    bx0, bx1, by0, by1, zmin = min(xs), max(xs), min(ys), max(ys), min(zs)
    # Unity local: ux = -bx, uz = -by, uy = bz
    ux0, uz0 = -bx1, -by1
    nx = int((bx1 - bx0) / CELL) + 1
    nz = int((by1 - by0) / CELL) + 1
    rows = []
    for j in range(nz):
        row = []
        for i in range(nx):
            ux, uz = ux0 + (i + 0.5) * CELL, uz0 + (j + 0.5) * CELL
            hit = bvh.ray_cast(Vector((-ux, -uz, zmin - 1.0)), Vector((0, 0, 1)))
            row.append(None if hit[0] is None else round(hit[0].z, 3))
        rows.append(row)
    res[name] = {"cell": CELL, "x0": round(ux0, 3), "z0": round(uz0, 3), "nx": nx, "nz": nz, "y": rows}
    print(f"bottoms: {name} {nx}x{nz} cells, lowest {zmin:.2f}")
json.dump(res, open(out, "w"), separators=(",", ":"))
print(f"bottoms: wrote {len(res)} models to {out}")
