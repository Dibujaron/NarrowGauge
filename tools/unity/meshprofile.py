"""Profile a mesh's vertices: histogram of |x| (across-track) against radius from the axle.
Usage: python meshprofile.py <Bundle> <MeshName> [obj_out]"""
import sys, UnityPy
import numpy as np
env = UnityPy.load(sys.argv[1])
name = sys.argv[2]
mesh = next(o.read() for o in env.objects if o.type.name == "Mesh" and o.peek_name() == name)
obj = mesh.export()
if len(sys.argv) > 3:
    open(sys.argv[3], "w").write(obj)
V = np.array([[float(t) for t in l.split()[1:4]] for l in obj.splitlines() if l.startswith("v ")])
V[:, 0] = -V[:, 0]  # UnityPy's OBJ export mirrors X; undo it
print(f"{name}: {len(V)} verts  x[{V[:,0].min():+.3f},{V[:,0].max():+.3f}] y[{V[:,1].min():+.3f},{V[:,1].max():+.3f}] z[{V[:,2].min():+.3f},{V[:,2].max():+.3f}]")
cy, cz = (V[:,1].min()+V[:,1].max())/2, (V[:,2].min()+V[:,2].max())/2
r = np.hypot(V[:,1]-cy, V[:,2]-cz); ax = np.abs(V[:,0])
print(f"axle centre (y,z)=({cy:.3f},{cz:.3f})  max radius {r.max():.3f}")
xb = np.arange(0, ax.max()+0.02, 0.02); rb = np.linspace(0, r.max()+1e-6, 13)
H, _, _ = np.histogram2d(ax, r, bins=[xb, rb])
print(r"|x|  r  " + " ".join(f"{b:5.2f}" for b in rb[:-1]))
for i, row in enumerate(H):
    if row.sum(): print(f"{xb[i]:.2f}-{xb[i+1]:.2f} " + " ".join(f"{int(c):5d}" for c in row))
