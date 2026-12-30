"""Offline simulation of FrameBender (src/FrameBender.cs) on the stock locos: reads the models from the game's
asset bundles, narrows the wheels roughly, bends (or, with --old, squeezes) the frame the way the mod does,
and reports how much non-wheel surface ends up inside the narrowed wheels. Optionally renders views.

    python tools/frame_sim.py ls-280-c25 ls-282-k35 ...          (stock pack names)
    python tools/frame_sim.py --old ls-282-k35                    (also the pre-bend squeeze, for comparison)
    python tools/frame_sim.py --gauge 1.0668 ls-282-k35           (3 ft 6 in; the default is 3 ft)
    python tools/frame_sim.py --render OUTDIR ls-282-k35          (side, three-quarter and section PNGs)
    python tools/frame_sim.py --lod 1 ls-260-g24                  (a lower-detail model; the game bends every LOD)

Needs UnityPy, numpy, scipy; rendering needs numba and Pillow. Keep the constants in step with FrameBender.cs.
The wheel faces are estimated from the tyre vertices, so the frame band can differ from the game's by a few mm
(the game log's "frame bend" line has the real numbers). Clipping is measured against the real wheel shape (hubs and spokes stand proud of the tyre), on the mapped vertices (faces
twisted between moved and unmoved vertices count), unlike the old tools/clip_check.py, which mapped sample
points and so missed them. Area is sampled at 2 cm, so tens of cm2 are noise.
"""
import sys, re, json, os, UnityPy, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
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
        if (re.search(r'LOD[123]',p) if LOD == 0 else not re.search(f'LOD{LOD}',p)) or 'collision' in p.lower() or not p.startswith('ls-'): continue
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

# FrameBender.cs constants
INNER, GAP, OUTER_GAP, CRANK_GAP, IN_BLEND = 0.15, 0.03, 0.012, 0.006, 0.10
RZ, RY, ABOVE, BODY_ABOVE, DISC_MARGIN, EPS = 0.35, 0.20, 0.15, 0.50, 0.03, 1e-5
SAND_RAIL, SAND_FULL, SAND_TOP, SAND_REACH = 0.20, 0.25, 0.55, 0.40  # FrameBender.Sand*: sand pipes' feet go in with the rail
BODY_SHARE = 0.25  # share of a piece's vertices above the bar that makes it body (FrameBender.BodyShare)
TRUCK_ABOVE, TRUCK_RZ, TRUCK_RY, TRUCK_JOIN = 0.05, 0.25, 0.15, 0.60  # FrameBender.TuckTrucks
MIN_FRAME_SPACE, SLAB_SLACK_OUT = 0.14, 0.03   # WheelsetNarrower.cs
LOD = 0
BRAKES = r'/(Brake Rig[^/]*|[^/]*Brakes)/'

def islands(W, F):
    n = len(W); key = np.round(W * 1e4).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    r = np.r_[F[:, 0], F[:, 1], np.arange(n)]; c = np.r_[F[:, 1], F[:, 2], n + inv]
    M = coo_matrix((np.ones(len(r)), (r, c)), shape=(n + inv.max() + 1,) * 2)
    return connected_components(M, directed=False)[1][:n]

def setup(pack):
    d = json.load(open(AP + pack + "/Definitions.json", encoding='utf-8-sig'))['objects'][0]['definition']
    dia = d['wheelsets'][d['mainDriverIndex']]['diameter']
    meshes = load(pack)
    drv = [m for m in meshes if wheelish(m[1], dia)]
    axles = []; ti = 9; to = 0
    for p, W, F, par in drv:
        lo, hi = W.min(0), W.max(0); ay, az = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2; r = (hi[1] - lo[1]) / 2
        rad = np.hypot(W[:, 1] - ay, W[:, 2] - az); ax = np.abs(W[:, 0]); tyre = ax[rad > 0.95 * r]
        ti = min(ti, tyre.min()); to = max(to, tyre[tyre < tyre.min() + 0.3].max())
        axles.append((ay, az, r))
    axles = sorted(set((round(a, 2), round(b, 2), round(c, 3)) for a, b, c in axles))
    face = to + SLAB_SLACK_OUT - DELTA
    other = [w['diameter'] for i, w in enumerate(d['wheelsets']) if i != d['mainDriverIndex']]
    for s in d.get('engineSets') or []: other += [w['diameter'] for i, w in enumerate(s['wheelsets']) if i != s.get('driverWheelsetIndex', 0)]
    z = dict(other=other, meshes=meshes, wheelpar={m[3] for m in drv}, axles=axles, dia=dia, ti=ti, to=to,
             z0=min(a[1] - a[2] for a in axles), z1=max(a[1] + a[2] for a in axles),
             wtop=max(a[0] + a[2] for a in axles), face=face, hub=face + MIN_FRAME_SPACE)
    z['ytop'] = z['wtop'] + ABOVE; z['inT'] = ti - DELTA - GAP
    z['prof'] = wheel_profile(z); reach = max(hi[hi > 0].max() for lo, hi in z['prof'].values())
    z['out0'] = max(face, reach) + OUTER_GAP; z['out1'] = z['hub'] - CRANK_GAP; z['outEnd'] = max(ti + 0.10, z['out1'] + 0.06)
    # The cut: emptiest 5 mm of |x| in [ti-0.29, ti-0.21], nearest ti-0.25 on a tie.
    xs = [np.abs(W[weight(W, z) > 0, 0]) for p, W, F, par in frame_meshes(z)]
    lo = ti - 0.29; h = np.zeros(16, int)
    for x in xs:
        b = np.floor((x - lo) / 0.005).astype(int); b = b[(b >= 0) & (b < 16)]; np.add.at(h, b, 1)
    best = min(range(16), key=lambda i: (h[i], abs(lo + (i + 0.5) * 0.005 - (ti - 0.25))))
    z['cut'] = lo + (best + 0.5) * 0.005
    trucks(z, d)
    return z

def truck_wheel(W, z):
    return not wheelish(W, z['dia']) and any(wheelish(W, d) for d in z['other'])

def trucks(z, d):
    """Pony and trailing trucks (FrameBender.TuckTrucks): a squeeze-in zone per truck, and their wheels' swept shapes."""
    axles = {}
    for p, W, F, par in z['meshes']:
        if not truck_wheel(W, z): continue
        c = (W.min(0) + W.max(0)) / 2; R = (W[:, 1].max() - W[:, 1].min()) / 2; ax = np.abs(W[:, 0]); r = np.hypot(W[:, 1] - c[1], W[:, 2] - c[2])
        ti = ax[(r > 0.9 * R) & (ax > 0.3)].min(); k = next((q for q in axles if abs(q - c[2]) < 0.05), c[2])
        lo, hi = np.full(100, 9.0), np.zeros(100); P, _ = sample(W, F, 0.01); a = np.abs(P[:, 0]); m = a > ti - 0.02
        b = (np.hypot(P[:, 1] - c[1], P[:, 2] - c[2]) * 100).astype(int).clip(0, 99); m &= b >= 12
        np.minimum.at(lo, b[m], a[m] - DELTA); np.maximum.at(hi, b[m], a[m] - DELTA)
        if k in axles: o = axles[k]; axles[k] = (c[1], max(R, o[1]), min(ti, o[2]), np.minimum(lo, o[3]), np.maximum(hi, o[4]))
        else: axles[k] = (c[1], R, ti, lo, hi)
    z['trucks'] = []; z['truckprof'] = {(a[0], k, a[1]): (a[3], a[4]) for k, a in axles.items()}
    for k in sorted(axles):
        y, R, ti = axles[k][:3]; t = z['trucks'][-1] if z['trucks'] else None
        if t and k - R - t['z1'] < TRUCK_JOIN and not (t['z1'] < z['z1'] and k > z['z0']):
            t.update(z1=k + R, wtop=max(t['wtop'], y + R), ti=min(t['ti'], ti)); t['axles'].append((y, k, R))
        else: z['trucks'].append(dict(z0=k - R, z1=k + R, wtop=y + R, ti=ti, axles=[(y, k, R)]))
    for t in z['trucks']:
        room = t['z0'] - z['z1'] if t['z0'] >= z['z1'] else z['z0'] - t['z1'] if t['z1'] <= z['z0'] else 0
        t.update(ytop=t['wtop'] + TRUCK_ABOVE, inT=t['ti'] - DELTA - GAP, cut=t['ti'], rz=min(max(room, 0.02), TRUCK_RZ), ry=TRUCK_RY, inonly=True, out0=0, out1=1, outEnd=t['ti'] + IN_BLEND)

def wheel_profile(z):
    """Per axle, the |x| range the moved wheel (tyre, spokes, hub: WheelsetNarrower's Kind.Moves) sweeps, by 1 cm of radius."""
    ti, so = z['ti'], z['to'] + SLAB_SLACK_OUT
    prof = {a: (np.full(100, 9.0), np.zeros(100)) for a in z['axles']}
    for p, W, F, par in z['meshes']:
        if not (par in z['wheelpar'] or wheelish(W, z['dia'])): continue
        mid = (W[:, 2].min() + W[:, 2].max()) / 2; a = min(z['axles'], key=lambda q: abs(q[1] - mid))
        lab = islands(W, F); ax = np.abs(W[:, 0]); r = np.hypot(W[:, 1] - a[0], W[:, 2] - a[1])
        sector = ((np.degrees(np.arctan2(W[:, 2] - a[1], W[:, 1] - a[0])) + 180) / 10).astype(int).clip(0, 35)
        for i in range(lab.max() + 1):
            m = lab == i
            if W[m, 0].min() < -0.1 and W[m, 0].max() > 0.1 or ax[m].min() < ti - 0.02: continue
            whole = len(set(sector[m])) >= 34 and r[m].max() >= 0.5 * a[2] and ax[m].max() <= so + 0.06
            if ax[m].max() > so and not whole: continue  # crank, counterweight: stays outboard
            P, _ = sample(W, F[m[F].all(1)], 0.01); b = (np.hypot(P[:, 1] - a[0], P[:, 2] - a[1]) * 100).astype(int).clip(0, 99)
            np.minimum.at(prof[a][0], b, np.abs(P[:, 0]) - DELTA); np.maximum.at(prof[a][1], b, np.abs(P[:, 0]) - DELTA)
    return prof

def frame_meshes(z):
    return [m for m in z['meshes'] if not (m[3] in z['wheelpar'] or wheelish(m[1], z['dia']) or truck_wheel(m[1], z) or re.search(BRAKES, m[0]))]

def weight(P, z):
    RZ, RY = z.get('rz', globals()['RZ']), z.get('ry', globals()['RY'])
    wz = np.where(P[:, 2] < z['z0'], 1 - (z['z0'] - P[:, 2]) / RZ, np.where(P[:, 2] > z['z1'], 1 - (P[:, 2] - z['z1']) / RZ, 1))
    wy = np.where(P[:, 1] > z['ytop'], 1 - (P[:, 1] - z['ytop']) / RY, 1)
    return np.clip(wz, 0, 1) * np.clip(wy, 0, 1)

def map_in(ax, z):
    ti = z['ti']; return np.interp(ax, [0, INNER, ti, ti + IN_BLEND, 9], [0, INNER, z['inT'], ti + IN_BLEND, 9])
def map_inner(ax, z):
    return np.interp(ax, [0, INNER, z['cut'], 9], [0, INNER, z['inT'], z['inT']])
def map_outer(ax, z):
    return np.interp(ax, [0, z['cut'], z['ti'], z['outEnd'], 9], [z['out0'], z['out0'], z['out1'], z['outEnd'], 9])

def split(V, F, s, isl, oncut, cutplane, near):
    V = list(V); s = list(s); isl = list(isl); oncut = list(oncut); out = []; cache = {}
    def cut(i, j):
        a, b = min(i, j), max(i, j)
        if (a, b) in cache: return cache[(a, b)]
        t = s[a] / (s[a] - s[b]); V.append(V[a] + (V[b] - V[a]) * t); s.append(0.0); isl.append(isl[a]); oncut.append(cutplane)
        cache[(a, b)] = len(V) - 1; return len(V) - 1
    for k, tri in enumerate(F):
        c = [0 if (not near[k] or abs(s[v]) <= EPS) else (1 if s[v] > 0 else -1) for v in tri]
        if not (1 in c and -1 in c): out.append(tuple(tri)); continue
        if 0 in c:
            q = c.index(0); a, b, cc = tri[q], tri[(q + 1) % 3], tri[(q + 2) % 3]; m = cut(b, cc); out += [(a, b, m), (a, m, cc)]
        else:
            r = next(r for r in range(3) if c[r] != c[(r + 1) % 3] and c[r] != c[(r + 2) % 3])
            a, b, cc = tri[r], tri[(r + 1) % 3], tri[(r + 2) % 3]; p = cut(a, b); q = cut(cc, a)
            out += [(a, p, q), (p, b, cc), (p, cc, q)]
    return np.array(V), np.array(out, dtype=np.int64), np.array(isl), np.array(oncut)

def bend(W, F, z):
    RZ, RY = z.get('rz', globals()['RZ']), z.get('ry', globals()['RY'])
    lab = islands(W, F); n = lab.max() + 1
    top = np.full(n, -9.0); np.maximum.at(top, lab, W[:, 1])
    hi_n = np.bincount(lab, weights=(W[:, 1] >= z['wtop'] + BODY_ABOVE).astype(float), minlength=n); cnt = np.bincount(lab, minlength=n)
    xmin = np.full(n, 9.0); np.minimum.at(xmin, lab, W[:, 0]); xmax = np.full(n, -9.0); np.maximum.at(xmax, lab, W[:, 0])
    one = (xmin > 0) | (xmax < 0); amin = np.where(one, np.minimum(np.abs(xmin), np.abs(xmax)), 0); amax = np.maximum(np.abs(xmin), np.abs(xmax))
    goes_out = (hi_n < BODY_SHARE * cnt) | (one & (amin >= z['cut'] - 0.005) & (amax <= z['ti'] + IN_BLEND))
    if z.get('inonly'): goes_out[:] = False
    V, isl, oncut = W.copy(), lab, np.zeros(len(W), bool)
    sand = np.zeros(n, bool) if z.get('inonly') else sand_pipes(W, lab, n, z)
    planes = [(2, a[1] + sg * a[2], 1) for a in z['axles'] for sg in (-1, 1)] + [(2, p, 1) for p in (z['z0'] - RZ, z['z0'], z['z1'], z['z1'] + RZ)]
    planes += [(1, z['ytop'], 1), (1, z['ytop'] + RY, 1), (0, z['cut'], 1), (0, z['cut'], -1)]
    for axis, val, sg in planes:
        T = V[F]; near = (T[:, :, 2].max(1) >= z['z0'] - RZ - 0.01) & (T[:, :, 2].min(1) <= z['z1'] + RZ + 0.01) & (T[:, :, 1].min(1) <= z['ytop'] + RY + 0.01)
        V, F, isl, oncut = split(V, F, sg * V[:, axis] - val, isl, oncut, axis == 0, near)
    w = weight(V, z)
    if not z.get('inonly'):  # pieces wholly outside the drivers that reach a truck wheel belong to the truck
        zlo = np.full(n, 99.0); np.minimum.at(zlo, lab, W[:, 2]); zhi = np.full(n, -99.0); np.maximum.at(zhi, lab, W[:, 2])
        own = np.zeros(n, bool)
        for ay, az, r in z['truckprof']: own |= (zlo < az + r) & (zhi > az - r)
        w = np.where((own & ((zlo > z['z1']) | (zhi < z['z0'])))[isl], 0, w)
    forcein = np.zeros(len(V), bool); dup = {}; extra = []
    F = F.copy()
    for t in np.where(oncut[F].any(1))[0]:
        tri = F[t]; T = V[tri]
        if abs(T[:, 0].mean()) >= z['cut'] or w[tri].min() < 1: continue
        hit = False
        for ay, az, r in z['axles']:
            dy = max(T[:, 1].min() - ay, 0, ay - T[:, 1].max()); dz = max(T[:, 2].min() - az, 0, az - T[:, 2].max())
            hit |= dy * dy + dz * dz < (r + DISC_MARGIN) ** 2
        if not hit: continue
        for k in range(3):
            v = tri[k]
            if oncut[v]:
                if v not in dup: dup[v] = len(V) + len(extra); extra.append(v)
                F[t, k] = dup[v]
    if extra:
        e = np.array(extra); V = np.vstack([V, V[e]]); w = np.r_[w, w[e]]; isl = np.r_[isl, isl[e]]
        oncut = np.r_[oncut, oncut[e]]; forcein = np.r_[forcein, np.ones(len(e), bool)]
    ax = np.abs(V[:, 0]); out = goes_out[isl]
    hi = ~forcein & (oncut | (ax >= z['cut']))
    nx = np.where(out, np.where(hi, map_outer(ax, z), map_inner(ax, z)), map_in(ax, z))
    V = V.copy(); nx = ax + (nx - ax) * w
    sv = sand[isl] & (V[:, 1] < SAND_TOP)
    if sv.any():
        t = np.clip((SAND_TOP - V[sv, 1]) / (SAND_TOP - SAND_FULL), 0, 1); t = t * t * (3 - 2 * t)
        nx[sv] = nx[sv] + (ax[sv] - DELTA - nx[sv]) * t
    V[:, 0] = np.sign(V[:, 0]) * nx
    return V, F

def sand_pipes(W, lab, n, z):
    """Islands that come down from well above the frame to rail level near the old rail, ending clear of the treads."""
    out = np.zeros(n, bool)
    for i in range(n):
        m = lab == i
        if not m.any(): continue
        Wi = W[m]; k = Wi[:, 1].argmin(); b = Wi[k]
        if b[1] > SAND_RAIL or Wi[:, 1].max() < z['ytop']: continue
        if min(abs(b[2] - az) - r for ay, az, r in z['axles']) > SAND_REACH: continue
        if not (z['ti'] - 0.03 <= abs(b[0]) <= z['ti'] + 0.25): continue
        clear = all(np.hypot(b[1] - ay, b[2] - az) > r + DISC_MARGIN for ay, az, r in z['axles'])
        out[i] = clear
    return out

def wheel_map(ax, z):
    ti, so = z['ti'], z['to'] + SLAB_SLACK_OUT
    return np.interp(ax, [0, ti - 0.02, ti - 0.02 + 1e-4, so, so + 1e-4, so + 0.15, 9],
                     [0, (ti - 0.02) * (ti - DELTA) / ti, ti - 0.02 - DELTA, z['face'], z['hub'], so + 0.15, 9])

def apply(z, old=False):
    res = []
    for p, W, F, par in z['meshes']:
        V = W.copy(); ax = np.abs(V[:, 0]); kind = 'other'
        if par in z['wheelpar'] or wheelish(W, z['dia']): V[:, 0] = np.sign(V[:, 0]) * wheel_map(ax, z); kind = 'wheel'
        elif truck_wheel(W, z): V[:, 0] = np.sign(V[:, 0]) * np.where(ax > z['ti'] - 0.03, ax - DELTA, ax * (z['ti'] - DELTA) / z['ti']); kind = 'wheel'
        elif re.search(BRAKES, p):
            m = (ax > z['ti'] - 0.04) & (ax < z['to'] + 0.05); V[m, 0] -= np.sign(V[m, 0]) * DELTA; kind = 'brake'
        elif (weight(W, z) > 0).any():
            kind = 'frame'
            if old: w = weight(W, z); V[:, 0] = np.sign(V[:, 0]) * (ax + (map_in(ax, z) - ax) * w)
            else: V, F = bend(W, F, z)
        if kind in ('frame', 'other') and not old:
            for t in z['trucks']:
                if (weight(V, t) > 0).any(): V, F = bend(V, F, t); kind = 'frame'
        res.append((p, V, F, kind))
    return res

def clipping(z, res):
    tot = 0; worst = {}
    for p, V, F, kind in res:
        if kind != 'frame' or 'collision' in p.lower(): continue
        P, A = sample(V, F); ax = np.abs(P[:, 0]); h = np.zeros(len(P), bool)
        for (ay, az, r), (lo, hi) in {**z['prof'], **z['truckprof']}.items():
            d = np.hypot(P[:, 1] - ay, P[:, 2] - az); b = (d * 100).astype(int).clip(0, 99)
            h |= (d < r - 0.01) & (ax > lo[b] + 0.002) & (ax < hi[b] - 0.002)
        a = A[h].sum(); tot += a
        if a > 0.001: worst[p.split('/')[-1]] = round(a * 1e4)
    return tot, worst

COLOURS = {'wheel': (0.55, 0.55, 0.58), 'brake': (0.6, 0.45, 0.3), 'frame': (0.75, 0.25, 0.2), 'other': (0.35, 0.4, 0.35)}
def render_views(z, res, prefix):
    import numba
    from PIL import Image
    @numba.njit(cache=True)
    def raster(P2, Z, F, col, W, H):
        zb = np.full((H, W), 1e9); img = np.zeros((H, W, 3)) + np.array([0.75, 0.82, 0.9])
        for t in range(F.shape[0]):
            a, b, c = F[t, 0], F[t, 1], F[t, 2]
            x0, y0, x1, y1, x2, y2 = P2[a, 0], P2[a, 1], P2[b, 0], P2[b, 1], P2[c, 0], P2[c, 1]
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(d) < 1e-12: continue
            for py in range(max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1) + 1):
                for px in range(max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1) + 1):
                    l0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
                    l1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
                    l2 = 1 - l0 - l1
                    if l0 < 0 or l1 < 0 or l2 < 0: continue
                    zz = l0 * Z[a] + l1 * Z[b] + l2 * Z[c]
                    if zz < zb[py, px]:
                        zb[py, px] = zz
                        for k in range(3): img[py, px, k] = col[t, k]
        return img
    def shot(sel, eye, target, fov, W, H, name):
        Vs, Fs, Cs, o = [], [], [], 0
        for p, V, F, kind in res:
            m = sel(V[F].mean(1))
            if not m.any(): continue
            Vs.append(V); Fs.append(F[m] + o); Cs.append(np.tile(COLOURS[kind], (m.sum(), 1))); o += len(V)
        V, F, C = np.vstack(Vs), np.vstack(Fs), np.vstack(Cs)
        eye, target = np.array(eye, float), np.array(target, float)
        f = target - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
        Q = V - eye; zc = Q @ f; s = (W / 2) / np.tan(np.radians(fov / 2))
        P2 = np.c_[W / 2 + s * (Q @ r) / np.maximum(zc, 1e-3), H / 2 - s * (Q @ u) / np.maximum(zc, 1e-3)]
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        L = np.array([0.5, 0.8, 0.35]); L /= np.linalg.norm(L)
        keep = zc[F].min(1) > 0.05
        img = raster(P2, zc, F[keep], (C * (0.35 + 0.65 * np.abs(n @ L))[:, None])[keep], W, H)
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(f'{prefix}_{name}.png')
    ax = z['axles']; y = ax[0][0]; r = ax[0][2]; zc = np.mean([a[1] for a in ax]); z1 = ax[1][1]
    shot(lambda c: (c[:, 0] > 0) & (np.abs(c[:, 0]) < 0.8) & (c[:, 1] < y + r + 0.8), (14, y + 0.6, zc + 3), (0, y + 0.2, zc), 26, 1400, 600, 'side')
    shot(lambda c: (c[:, 0] < 0) & (np.abs(c[:, 0]) < 0.8) & (c[:, 1] < y + r + 0.8), (-14, y + 0.6, zc + 3), (0, y + 0.2, zc), 26, 1400, 600, 'side_other')
    shot(lambda c: c[:, 1] < 3.0, (3.2, y + 0.6, z1 + 2.4), (0.5, y + 0.2, z1), 40, 1100, 750, 'quarter')
    for i, zs in enumerate([z1, (ax[0][1] + z1) / 2]):
        shot(lambda c: (np.abs(c[:, 2] - zs) < 0.12) & (c[:, 1] < y + r + 0.6), (0, y + 0.2, zs + 25), (0, y + 0.2, zs), 6, 1100, 700, ['section_axle', 'section_between'][i])

if __name__ == '__main__':
    args = sys.argv[1:]; old = '--old' in args; outdir = None
    if '--render' in args: i = args.index('--render'); outdir = args[i + 1]; del args[i:i + 2]
    if '--lod' in args: i = args.index('--lod'); LOD = int(args[i + 1]); del args[i:i + 2]
    if '--gauge' in args: i = args.index('--gauge'); DELTA = (1.435 - float(args[i + 1])) / 2; del args[i:i + 2]
    args = [a for a in args if a != '--old']
    np.random.seed(1)
    for pack in args:
        z = setup(pack)
        print(f"{pack}: old wheel back {z['ti']:.3f}, moved wheel {z['ti'] - DELTA:.3f}..{z['face']:.3f}, cut {z['cut']:.3f}; "
              f"inside -> [{INNER},{z['inT']:.3f}], frame -> [{z['out0']:.3f},{z['out1']:.3f}]")
        for label, o in ([('old squeeze', True)] if old else []) + [('bend', False)]:
            res = apply(z, o); t, w = clipping(z, res)
            print(f"  {label}: {t * 1e4:.0f} cm2 inside the wheels {dict(sorted(w.items(), key=lambda kv: -kv[1])[:5])}")
            if outdir and not o:
                os.makedirs(outdir, exist_ok=True); render_views(z, res, os.path.join(outdir, pack))
