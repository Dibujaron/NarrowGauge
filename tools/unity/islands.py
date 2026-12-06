"""List a mesh's connected islands (union-find over faces + position weld) with x/radius extents.
Usage: python islands.py <Bundle> <MeshName> [side: L|R|all]"""
import sys, UnityPy
import numpy as np
env = UnityPy.load(sys.argv[1])
mesh = next(o.read() for o in env.objects if o.type.name == "Mesh" and o.peek_name() == sys.argv[2])
side = sys.argv[3] if len(sys.argv) > 3 else "L"
L = mesh.export().splitlines()
V = np.array([[float(t) for t in l.split()[1:4]] for l in L if l.startswith("v ")]); V[:, 0] = -V[:, 0]
F = [[int(t.split("/")[0]) - 1 for t in l.split()[1:]] for l in L if l.startswith("f ")]
par = list(range(len(V)))
def f(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for tri in F:
    for v in tri[1:]: par[f(v)] = f(tri[0])
key = {}
for i, p in enumerate(np.round(V, 4)):
    k = tuple(p)
    if k in key: par[f(i)] = f(key[k])
    else: key[k] = i
roots = np.array([f(i) for i in range(len(V))]); r = np.hypot(V[:, 1], V[:, 2]); R = r.max()
print(f"{sys.argv[2]}: {len(V)} verts, R={R:.3f}")
for k in sorted(set(roots), key=lambda k: V[roots == k, 0].min()):
    m = roots == k; x = V[m, 0]
    if side == "L" and x.max() > 0.1: continue
    if side == "R" and x.min() < -0.1: continue
    print(f"  x[{x.min():+.3f},{x.max():+.3f}] r[{r[m].min():.3f},{r[m].max():.3f}] ({r[m].min()/R:.2f}R-{r[m].max()/R:.2f}R) n={m.sum()}")
