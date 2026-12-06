"""Find driver wheelset meshes in a loco prefab and simulate the outside-frame conversion
(v3 rules: an early mirror of mods/NarrowGaugeKitbash/src/WheelsetNarrower.cs, which has since gained
companion meshes and per-side pin/counterweight detection).

Works in *axle space*: body-space axes (x across track, y up, z forward) with the origin on the axle,
so it handles meshes authored at any scale/rotation (e.g. the K-35's drivers have their axle along
local Z at ~3x scale).

Usage: python wheelsets.py <Bundle> <prefab> <driverDiameter> [plot.png]
"""
import sys, UnityPy
import numpy as np

DELTA = (1.435 - 0.914) / 2
MIN_FRAME_SPACE = 0.10
SLAB_SLACK_IN = 0.02    # tolerance inboard of the tyre's inner face
SLAB_SLACK_OUT = 0.03   # tolerance outboard of the tyre's outer face (hub bosses)
BLEND = 0.05            # per-vertex map: stretch zone beyond the slab for welded pieces


def q2m(q):
    x, y, z, w = q.x, q.y, q.z, q.w
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def mat(t):
    M = np.eye(4); s = t.m_LocalScale; p = t.m_LocalPosition
    M[:3, :3] = q2m(t.m_LocalRotation) @ np.diag([s.x, s.y, s.z]); M[:3, 3] = [p.x, p.y, p.z]; return M


def load_mesh(mesh):
    L = mesh.export().splitlines()
    V = np.array([[float(t) for t in l.split()[1:4]] for l in L if l.startswith("v ")]); V[:, 0] = -V[:, 0]
    F = [[int(t.split("/")[0]) - 1 for t in l.split()[1:]] for l in L if l.startswith("f ")]
    return V, F


def islands(V, F):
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
    return np.array([f(i) for i in range(len(V))])


def vertex_map(ax, ti, so):
    """Continuous |x| map for pieces welded across zones: axle scales, wheel slab shifts by DELTA,
    a short blend zone stretches back to 'stay' outboard."""
    out = np.where(ax < ti, ax * (ti - DELTA) / ti, ax - DELTA)
    blend = (ax > so) & (ax < so + BLEND)
    out = np.where(blend, (so - DELTA) + (ax - so) * (BLEND + DELTA) / BLEND, out)
    out = np.where(ax >= so + BLEND, ax, out)
    return out


def classify(A, F):
    """A: vertices in axle space. Returns dict with new x and per-island kinds."""
    roots = islands(A, F)
    r = np.hypot(A[:, 1], A[:, 2]); R = r.max()
    st = {}
    for k in set(roots):
        m = roots == k; x = A[m, 0]
        st[k] = dict(both=x.min() < -0.1 and x.max() > 0.1,
                     a0=np.abs(x).min() if not (x.min() < 0 < x.max()) else 0.0, a1=np.abs(x).max(),
                     rmin=r[m].min(), rmax=r[m].max(), n=int(m.sum()), right=x.max() > 0)
    tyres = [s for s in st.values() if not s["both"] and s["rmax"] >= 0.95 * R]
    if tyres:
        ti = min(s["a0"] for s in tyres)                   # tyre inner face |x|
    else:
        # Fallback: wheelset welded into one piece. Tyre faces from rim vertices, if they form a circle.
        rim = (r >= 0.9 * R) & (np.abs(A[:, 0]) > 0.3)
        bins = set(((np.degrees(np.arctan2(A[rim, 2], A[rim, 1])) + 180) // 10).astype(int))
        if rim.sum() < 20 or len(bins) < 30: return None
        ti = np.abs(A[rim, 0]).min()
        tyres = [dict(a0=ti, a1=np.abs(A[rim, 0]).max())]
    plain = [s["a1"] for s in tyres if s["a1"] < ti + 0.3]  # tyre outer face |x| (ignore tyres fused with crank parts)
    to = max(plain) if plain else ti + 0.14
    zi, so = ti - SLAB_SLACK_IN, to + SLAB_SLACK_OUT
    new_outer = so - DELTA
    lim = new_outer + MIN_FRAME_SPACE
    kind = {}
    for k, s in st.items():
        if s["both"]: kind[k] = "welded"                     # axle (+ maybe centres): per-vertex map
        elif s["a0"] < zi: kind[k] = "fixed"                 # inboard of wheel: eccentrics etc.
        elif s["a1"] <= so: kind[k] = "moves"                # entirely within the wheel slab
        elif s["rmax"] >= 0.95 * R: kind[k] = "welded"       # tyre fused with crank parts: per-vertex map
        else: kind[k] = "outboard"                           # crank pin, boss, proud counterweight
    W = A.copy(); sgn = np.sign(A[:, 0]); ax = np.abs(A[:, 0])
    for k, c in kind.items():
        m = roots == k; s = st[k]
        if c == "moves": W[m, 0] -= sgn[m] * DELTA
        elif c == "welded": W[m, 0] = sgn[m] * vertex_map(ax[m], ti, so)
        elif c == "outboard" and s["a0"] < lim:
            t = (ax[m] - s["a0"]) / max(1e-5, s["a1"] - s["a0"])
            W[m, 0] = sgn[m] * (lim + t * (s["a1"] - lim))
    counts = {c: sum(st[k]["n"] for k in kind if kind[k] == c) for c in ("moves", "outboard", "welded", "fixed")}
    return dict(R=R, ti=ti, to=to, so=so, new_outer=new_outer, limit=lim, counts=counts, roots=roots, kind=kind, A=A, W=W)


def main():
    env = UnityPy.load(sys.argv[1]); prefab = sys.argv[2]; dia = float(sys.argv[3])
    root = None
    for o in env.objects:
        if o.type.name == "Transform":
            t = o.read()
            if (not t.m_Father or t.m_Father.path_id == 0) and t.m_GameObject.read().m_Name == prefab: root = t
    found = []
    def walk(t, M, path):
        go = t.m_GameObject.read(); M = M @ mat(t); path = path + "/" + go.m_Name
        for c in go.m_Component:
            ptr = c.component if hasattr(c, "component") else c
            try:
                if ptr.deref().type.name != "MeshFilter": continue
                mesh = ptr.read().m_Mesh.read()
                a = mesh.m_LocalAABB; c0 = np.array([a.m_Center.x, a.m_Center.y, a.m_Center.z]); e = np.array([a.m_Extent.x, a.m_Extent.y, a.m_Extent.z])
                pts = np.array([[c0[0]+sx*e[0], c0[1]+sy*e[1], c0[2]+sz*e[2], 1] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
                w = (M @ pts.T).T[:, :3]
                lo, hi = w.min(0), w.max(0); ctr = (lo + hi) / 2; size = hi - lo
                if (abs(size[1] - dia) < 0.12 * dia and abs(size[2] - dia) < 0.12 * dia and lo[0] < -0.6 and hi[0] > 0.6
                        and abs(ctr[0]) < 0.15 and abs(ctr[1] - dia / 2) < 0.15):
                    found.append((path, mesh, M.copy(), ctr))
            except Exception:
                pass
        for ch in t.m_Children: walk(ch.read(), M, path)
    walk(root, np.eye(4), "")
    print(f"{prefab}: driver dia {dia}, {len(found)} candidate wheelset meshes")
    plots = []
    for path, mesh, M, ctr in sorted(found, key=lambda f: (f[1].m_Name[-4:], -f[3][2])):
        V, F = load_mesh(mesh)
        B = (M @ np.c_[V, np.ones(len(V))].T).T[:, :3]
        axle = np.array([0.0, (B[:, 1].min() + B[:, 1].max()) / 2, (B[:, 2].min() + B[:, 2].max()) / 2])
        res = classify(B - axle, F)
        if res is None:
            print(f"  {mesh.m_Name:26} NO TYRE"); continue
        print(f"  {mesh.m_Name:26} z={axle[2]:+.2f} y={axle[1]:.2f} R={res['R']:.3f} tyre |x| [{res['ti']:.3f},{res['to']:.3f}] slab out {res['so']:.3f} "
              f"new outer {res['new_outer']:.3f} limit {res['limit']:.3f} {res['counts']}")
        if "LOD1" not in mesh.m_Name and "LOD2" not in mesh.m_Name and "LOD3" not in mesh.m_Name: plots.append((mesh.m_Name, res))
    if len(sys.argv) > 4 and plots:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, axs = plt.subplots(len(plots), 2, figsize=(11, 3.6 * len(plots)), squeeze=False)
        col = {"moves": "tab:blue", "outboard": "tab:red", "welded": "tab:purple", "fixed": "tab:green"}
        for row, (name, res) in zip(axs, plots):
            c = [col[res["kind"][k]] for k in res["roots"]]
            for a, P, t in ((row[0], res["A"], "before"), (row[1], res["W"], "after")):
                a.scatter(P[:, 0], P[:, 1], s=0.2, c=c); a.set_aspect("equal"); a.set_title(f"{prefab} {name} {t}", fontsize=9)
            for x in (-0.457, 0.457): row[1].axvline(x, ls=":", c="k")
            for sgn in (-1, 1): row[1].axvspan(sorted([sgn*res["new_outer"], sgn*res["limit"]])[0], sorted([sgn*res["new_outer"], sgn*res["limit"]])[1], color="tan", alpha=.4)
        plt.tight_layout(); plt.savefig(sys.argv[4], dpi=50)


if __name__ == "__main__":
    main()
