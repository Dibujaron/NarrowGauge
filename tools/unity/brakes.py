"""Simulate BrakeNarrower.cs: per-island brake shoe narrowing under "Brake Rig*" transforms.
Usage: python brakes.py <Bundle> <prefab> [ti so]"""
import sys, UnityPy
import numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from wheelsets import mat, load_mesh, islands, vertex_map, DELTA  # noqa
env = UnityPy.load(sys.argv[1]); prefab = sys.argv[2]
ti, so = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (0.68, 0.85)
root = None
for o in env.objects:
    if o.type.name == "Transform":
        t = o.read()
        if (not t.m_Father or t.m_Father.path_id == 0) and t.m_GameObject.read().m_Name == prefab: root = t
def walk(t, M, inside):
    go = t.m_GameObject.read(); M = M @ mat(t)
    inside = inside or go.m_Name.lower().startswith("brake rig")
    if inside:
        for c in go.m_Component:
            ptr = c.component if hasattr(c, "component") else c
            try:
                if ptr.deref().type.name != "MeshFilter": continue
                mesh = ptr.read().m_Mesh.read()
            except Exception: continue
            if any(f"_LOD{i}" in mesh.m_Name for i in (1, 2, 3)): continue
            V, F = load_mesh(mesh); B = (M @ np.c_[V, np.ones(len(V))].T).T[:, :3]
            roots = islands(V, F); ax = np.abs(B[:, 0]); moved = mapped = 0
            for k in set(roots):
                m = roots == k; x = B[m, 0]
                if ax[m].max() > so + 0.02: continue
                if x.min() < -0.1 and x.max() > 0.1: mapped += m.sum()
                elif ax[m].min() >= ti - 0.02: moved += m.sum()
            print(f"  {mesh.m_Name:28} n={len(V):6} moved {moved:5} mapped {mapped:5} untouched {len(V)-moved-mapped}")
    for ch in t.m_Children: walk(ch.read(), M, inside)
walk(root, np.eye(4), False)
