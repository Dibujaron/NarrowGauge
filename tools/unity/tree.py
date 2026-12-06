import sys, UnityPy
env = UnityPy.load(sys.argv[1])
maxdepth = int(sys.argv[2]) if len(sys.argv) > 2 else 99
gos = {}
roots = []
for obj in env.objects:
    if obj.type.name == "Transform":
        t = obj.read()
        if not t.m_Father or t.m_Father.path_id == 0:
            roots.append(t)
def comps(go):
    out = []
    for c in go.m_Component:
        ptr = c.component if hasattr(c, "component") else c[1] if isinstance(c, tuple) else c
        try:
            o = ptr.deref()
            n = o.type.name
            if n == "MeshFilter":
                m = ptr.read().m_Mesh
                try: n += f"({m.read().m_Name})"
                except Exception: pass
            if n not in ("Transform",):
                out.append(n)
        except Exception:
            pass
    return out
def walk(t, d):
    go = t.m_GameObject.read()
    p = t.m_LocalPosition
    print("  " * d + f"{go.m_Name}  pos=({p.x:.2f},{p.y:.2f},{p.z:.2f})  {','.join(comps(go))}")
    if d >= maxdepth: return
    for ch in t.m_Children:
        walk(ch.read(), d + 1)
for r in roots:
    walk(r, 0)
