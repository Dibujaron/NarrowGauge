import sys, UnityPy
import numpy as np
env = UnityPy.load(sys.argv[1])
prefab = sys.argv[2]
def q2m(q):
    x,y,z,w = q.x,q.y,q.z,q.w
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def mat(t):
    M = np.eye(4); s=t.m_LocalScale; p=t.m_LocalPosition
    M[:3,:3] = q2m(t.m_LocalRotation) @ np.diag([s.x,s.y,s.z]); M[:3,3]=[p.x,p.y,p.z]; return M
roots=[]
for obj in env.objects:
    if obj.type.name=="Transform":
        t=obj.read()
        if (not t.m_Father or t.m_Father.path_id==0) and t.m_GameObject.read().m_Name==prefab: roots.append(t)
rows=[]
def walk(t,M,path):
    go=t.m_GameObject.read(); M=M@mat(t); path=path+"/"+go.m_Name
    for c in go.m_Component:
        ptr=c.component if hasattr(c,"component") else c
        try:
            if ptr.deref().type.name=="MeshFilter":
                mesh=ptr.read().m_Mesh.read()
                if not mesh.m_Name.endswith("_LOD0") and "LOD" in mesh.m_Name: continue
                a=mesh.m_LocalAABB; c0=np.array([a.m_Center.x,a.m_Center.y,a.m_Center.z]); e=np.array([a.m_Extent.x,a.m_Extent.y,a.m_Extent.z])
                pts=np.array([[c0[0]+sx*e[0],c0[1]+sy*e[1],c0[2]+sz*e[2],1] for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)])
                w=(M@pts.T).T[:,:3]
                rows.append((w[:,1].min(),mesh.m_Name,w[:,0].min(),w[:,0].max(),w[:,1].min(),w[:,1].max(),path))
        except Exception as ex: pass
    for ch in t.m_Children: walk(ch.read(),M,path)
for r in roots: walk(r,np.eye(4),"")
ymax=float(sys.argv[3]) if len(sys.argv)>3 else 99
for r in sorted(rows,key=lambda r:r[1]):
    if r[4] < ymax:
        side = "BOTH" if r[2] < -0.15 and r[3] > 0.15 else ("L" if r[3] <= 0.15 else "R")
        print(f"{side:4} x[{r[2]:+.2f},{r[3]:+.2f}] y[{r[4]:.2f},{r[5]:.2f}] {r[1]:28} {r[6].split('/',3)[-1][:70]}")
