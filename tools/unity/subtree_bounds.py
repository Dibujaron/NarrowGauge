"""Body-space X/Y extents of every LOD0/plain mesh under transforms whose name starts with a prefix.
Usage: python subtree_bounds.py <Bundle> <prefab> <name-prefix>"""
import sys, UnityPy
import numpy as np
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from wheelsets import mat, load_mesh  # noqa
env = UnityPy.load(sys.argv[1]); prefab = sys.argv[2]; prefix = sys.argv[3].lower()
root = None
for o in env.objects:
    if o.type.name == "Transform":
        t = o.read()
        if (not t.m_Father or t.m_Father.path_id == 0) and t.m_GameObject.read().m_Name == prefab: root = t
def walk(t, M, inside):
    go = t.m_GameObject.read(); M = M @ mat(t)
    inside = inside or go.m_Name.lower().startswith(prefix)
    if inside:
        for c in go.m_Component:
            ptr = c.component if hasattr(c, "component") else c
            try:
                if ptr.deref().type.name != "MeshFilter": continue
                mesh = ptr.read().m_Mesh.read()
                if any(f"_LOD{i}" in mesh.m_Name for i in (1, 2, 3)): continue
                V, _ = load_mesh(mesh)
                B = (M @ np.c_[V, np.ones(len(V))].T).T[:, :3]
                ax = np.abs(B[:, 0])
                print(f"  {mesh.m_Name:28} x[{B[:,0].min():+.2f},{B[:,0].max():+.2f}] y[{B[:,1].min():.2f},{B[:,1].max():.2f}] n={len(V)} "
                      f"|x|<0.66:{(ax<0.66).sum()} slab:{((ax>=0.66)&(ax<=0.86)).sum()} out:{(ax>0.86).sum()}")
            except Exception:
                pass
    for ch in t.m_Children: walk(ch.read(), M, inside)
walk(root, np.eye(4), False)
