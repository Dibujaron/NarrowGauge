"""Clip check for the kitbash locos: how much non-wheel geometry (frame plates, springs, equalizers) sits inside
the narrowed drivers, before and after FrameSqueezer's map. Reads the stock models from the game's asset bundles.
Keep INNER, GAP, BLEND, RZ, RY and the 0.15 above the wheel tops (AboveWheel) in step with src/FrameSqueezer.cs.
Not modelled here: FrameSqueezer moves whole islands that lie inside the old wheel slab in by Delta instead of
mapping them (they were between the wheels, so they stay clear of them).

    python tools/clip_check.py ls-280-c25 ls-282-k35 ...     (stock pack names; needs UnityPy and numpy)

Counts hidden geometry too (the Gn-16's plates clip but its generated frame covers them), so read it as "what could
show", and judge in game. Area is sampled at 2 cm, so small numbers are noise.
"""
import sys, re, json, UnityPy, numpy as np
def quat(q):
    x,y,z,w=q.x,q.y,q.z,q.w
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def local(t):
    M=np.eye(4); R=quat(t.m_LocalRotation); S=np.diag([t.m_LocalScale.x,t.m_LocalScale.y,t.m_LocalScale.z])
    M[:3,:3]=R@S; M[:3,3]=[t.m_LocalPosition.x,t.m_LocalPosition.y,t.m_LocalPosition.z]; return M
def world(t):
    M=local(t)
    p=t.m_Father
    while p and p.path_id in tr:
        t=tr[p.path_id]; M=local(t)@M; p=t.m_Father
    return M
def path(t):
    n=[]
    while t:
        n.append(t.m_GameObject.read().m_Name)
        p=t.m_Father; t=tr.get(p.path_id) if p else None
    return "/".join(reversed(n))

AP="D:/SteamLibrary/steamapps/common/Railroader/Railroader_Data/StreamingAssets/AssetPacks/"
DELTA=(1.435-0.9144)/2
INNER,GAP,BLEND,RZ,RY=0.15,0.03,0.10,0.35,0.20
def load(pack):
    env=UnityPy.load(AP+pack+"/Bundle")
    global tr
    tr={o.path_id:o.read() for o in env.objects if o.type.name=="Transform"}
    out=[]
    for o in env.objects:
        if o.type.name!="MeshFilter":continue
        mf=o.read()
        try: mesh=mf.m_Mesh.read(); go=mf.m_GameObject.read()
        except Exception: continue
        t=None
        for c in go.m_Component:
            cc=c.component if hasattr(c,'component') else c
            try:
                r=cc.read()
                if r.object_reader.type.name=="Transform": t=r;break
            except Exception: pass
        if t is None: continue
        p=path(t)
        if re.search(r'LOD[123]',p) or 'collision' in p.lower() or not p.startswith('ls-'): continue
        try: txt=mesh.export(); assert isinstance(txt,str)
        except Exception: continue
        V=[];F=[]
        for l in txt.splitlines():
            if l.startswith('v '): V.append(list(map(float,l.split()[1:4])))
            elif l.startswith('f '): F.append([int(x.split('/')[0])-1 for x in l.split()[1:4]])
        if not V or not F: continue
        V=np.array(V);V[:,0]*=-1
        W=(world(t)@np.c_[V,np.ones(len(V))].T).T[:,:3]
        par=t.m_Father.path_id if t.m_Father else None
        out.append((p,W,np.array(F),par))
    return out
def wheelish(W,dia):
    lo,hi=W.min(0),W.max(0); s=hi-lo; c=(lo+hi)/2
    return abs(s[1]-dia)<0.12*dia and abs(s[2]-dia)<0.12*dia and lo[0]<-0.6 and hi[0]>0.6 and abs(c[0])<0.15 and abs(c[1]-dia/2)<0.15
def sample(W,F,step=0.02):
    a,b,c=W[F[:,0]],W[F[:,1]],W[F[:,2]]
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
    n=np.clip((area/(step*step)).astype(int),1,400)
    idx=np.repeat(np.arange(len(F)),n)
    u=np.random.rand(len(idx),2); m=u.sum(1)>1; u[m]=1-u[m]
    pts=a[idx]+u[:,:1]*(b[idx]-a[idx])+u[:,1:]*(c[idx]-a[idx])
    return pts,(area/n)[idx]
def run(pack):
    d=json.load(open(AP+pack+"/Definitions.json",encoding='utf-8-sig'))['objects'][0]['definition']
    dia=d['wheelsets'][d['mainDriverIndex']]['diameter']
    meshes=load(pack)
    drv=[m for m in meshes if wheelish(m[1],dia)]
    wheelpar={m[3] for m in drv}
    axles=[];ti=9;to=0
    for p,W,F,par in drv:
        lo,hi=W.min(0),W.max(0); ay,az=(lo[1]+hi[1])/2,(lo[2]+hi[2])/2; r=(hi[1]-lo[1])/2
        rad=np.hypot(W[:,1]-ay,W[:,2]-az); ax=np.abs(W[:,0])
        tyre=ax[(rad>0.88*r)]
        ti=min(ti,tyre.min()); to=max(to,tyre[tyre<tyre.min()+0.25].max())
        axles.append((ay,az,r))
    axles=sorted(set((round(a,2),round(b,2),round(c,3)) for a,b,c in axles))
    z0=min(a[1]-a[2] for a in axles); z1=max(a[1]+a[2] for a in axles); ytop=max(a[0]+a[2] for a in axles)+0.15  # AboveWheel
    tgt=ti-DELTA-GAP
    def mapx(ax):
        out=ax.copy()
        m1=(ax>INNER)&(ax<=ti); out[m1]=INNER+(ax[m1]-INNER)*(tgt-INNER)/(ti-INNER)
        m2=(ax>ti)&(ax<ti+BLEND); out[m2]=tgt+(ax[m2]-ti)*(ti+BLEND-tgt)/BLEND
        return out
    def weight(P):
        wz=np.where(P[:,2]<z0,1-(z0-P[:,2])/RZ,np.where(P[:,2]>z1,1-(P[:,2]-z1)/RZ,1))
        wy=np.where(P[:,1]>ytop,1-(P[:,1]-ytop)/RY,1)
        return np.clip(wz,0,1)*np.clip(wy,0,1)
    def inwheel(P):
        ax=np.abs(P[:,0]); hit=np.zeros(len(P),bool)
        for ay,az,r in axles:
            hit|=(np.hypot(P[:,1]-ay,P[:,2]-az)<r*0.98)&(ax>ti-DELTA+0.005)&(ax<to-DELTA-0.005)
        return hit
    before=0;after=0;worst={}
    for p,W,F,par in meshes:
        if par in wheelpar or re.search(r'/(Brake Rig[^/]*|[^/]*Brakes)/',p) or wheelish(W,dia): continue
        P,A=sample(W,F)
        h=inwheel(P); before+=A[h].sum()
        Q=P.copy(); ax=np.abs(P[:,0]); w=weight(P); Q[:,0]=np.sign(P[:,0])*(ax+(mapx(ax)-ax)*w)
        h2=inwheel(Q); after+=A[h2].sum()
        if A[h].sum()>0.002: worst[p.split('/')[-1]]=(round(A[h].sum()*1e4),round(A[h2].sum()*1e4))
    print(f"{pack}: drivers {len(axles)} r {axles[0][2]:.3f} tyre |x| {ti:.3f}..{to:.3f} -> {ti-DELTA:.3f}..{to-DELTA:.3f}; clipping area before {before*1e4:.0f} cm2, after squeeze {after*1e4:.0f} cm2")
    for k,v in sorted(worst.items(),key=lambda kv:-kv[1][0])[:6]: print(f"   {k}: {v[0]} -> {v[1]} cm2")
np.random.seed(1)
for pack in sys.argv[1:]: run(pack)
