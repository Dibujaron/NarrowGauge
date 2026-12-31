using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace NarrowGaugeKitbash
{
    /// Builds simple generated geometry (boxes, bevelled boxes, prisms, cylinders along X) into one mesh with
    /// two submeshes. Submesh 1 (steel) gives every vertex the same UV, a single colour from the source material's
    /// texture atlas. Submesh 0 does the same unless Mapped: then its UVs come from FrameTextures.Uv, worked out in
    /// ToMesh once every part is in place, for the generated crank material.
    internal sealed class PartBuilder
    {
        private readonly List<Vector3> _v = new List<Vector3>();
        private readonly List<Vector3> _n = new List<Vector3>();
        private readonly List<Vector2> _uv = new List<Vector2>();
        private readonly List<int>[] _tris = { new List<int>(), new List<int>() };
        private readonly Vector2[] _subUv;
        private readonly bool _mapped;
        private readonly float _wheelRadius;
        private readonly List<FrameTextures.Surface> _surface = new List<FrameTextures.Surface>();
        private bool _edge;   // vertices being added belong to a chamfer


        public PartBuilder(Vector2 uv0, Vector2 uv1, bool mapped = false, float wheelRadius = 0f)
        {
            _subUv = new[] { uv0, uv1 }; _mapped = mapped; _wheelRadius = wheelRadius;
        }

        private int Vert(Vector3 p, Vector3 n, int sub)
        {
            _v.Add(p); _n.Add(n);
            _uv.Add(_subUv[sub]);
            _surface.Add(_edge ? FrameTextures.Surface.Edge : FrameTextures.Surface.Face);
            return _v.Count - 1;
        }

        private void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 n, int sub)
        {
            // a-b-c-d must be clockwise when viewed from the side n points to (Unity front faces are clockwise)
            int i = Vert(a, n, sub), j = Vert(b, n, sub), k = Vert(c, n, sub), l = Vert(d, n, sub);
            var t = _tris[sub];
            t.Add(i); t.Add(j); t.Add(k);
            t.Add(i); t.Add(k); t.Add(l);
        }

        /// Quad with winding chosen from the outward normal n (front faces are clockwise in Unity:
        /// cross(b - a, c - a) points along n).
        private void QuadAuto(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 n, int sub)
        {
            if (Vector3.Dot(Vector3.Cross(b - a, c - a), n) < 0) Quad(a, d, c, b, n, sub);
            else Quad(a, b, c, d, n, sub);
        }

        /// A skin over existing faces (three corners each). Lift it off them with ToMesh's `lift`.
        public void AddSkin(List<Vector3> corners, int sub)
        {
            for (int i = 0; i + 2 < corners.Count; i += 3)
            {
                Vector3 a = corners[i], b = corners[i + 1], c = corners[i + 2];
                Vector3 n = Vector3.Cross(b - a, c - a);
                if (n.sqrMagnitude < 1e-14f) continue;
                n.Normalize();
                TriAuto(a, b, c, n, sub);
            }
        }

        private void TriAuto(Vector3 a, Vector3 b, Vector3 c, Vector3 n, int sub)
        {
            if (Vector3.Dot(Vector3.Cross(b - a, c - a), n) < 0) { Vector3 t = b; b = c; c = t; }
            int i = Vert(a, n, sub), j = Vert(b, n, sub), k = Vert(c, n, sub);
            _tris[sub].Add(i); _tris[sub].Add(j); _tris[sub].Add(k);
        }

        /// Annular sector plate along X from x0 to x1: radii rIn..rOut around the axis through the origin,
        /// angles centreDeg ± halfDeg (measured about X from +Y towards +Z).
        public void AddSectorX(float x0, float x1, float rIn, float rOut, float centreDeg, float halfDeg, int sub, int segments = 16)
        {
            Vector3 Dir(float deg) { float a = deg * Mathf.Deg2Rad; return new Vector3(0f, Mathf.Cos(a), Mathf.Sin(a)); }
            Vector3 X0 = Vector3.right * x0, X1 = Vector3.right * x1;
            float start = centreDeg - halfDeg, step = 2f * halfDeg / segments;
            for (int i = 0; i < segments; i++)
            {
                Vector3 d0 = Dir(start + i * step), d1 = Dir(start + (i + 1) * step);
                Vector3 o0 = d0 * rOut, o1 = d1 * rOut, i0 = d0 * rIn, i1 = d1 * rIn;
                Vector3 mid = (Dir(start + (i + 0.5f) * step));
                QuadAuto(X0 + o0, X0 + o1, X0 + i1, X0 + i0, Vector3.left, sub);   // inner face (towards the wheel)
                QuadAuto(X1 + o0, X1 + o1, X1 + i1, X1 + i0, Vector3.right, sub);  // outer face
                QuadAuto(X0 + o0, X0 + o1, X1 + o1, X1 + o0, mid, sub);            // rim
                if (rIn > 1e-4f) QuadAuto(X0 + i0, X0 + i1, X1 + i1, X1 + i0, -mid, sub);
            }
            Vector3 ds = Dir(start), de = Dir(start + 2f * halfDeg);
            Vector3 ns = new Vector3(0f, ds.z, -ds.y), ne = new Vector3(0f, -de.z, de.y); // face away from the sector
            QuadAuto(X0 + ds * rIn, X0 + ds * rOut, X1 + ds * rOut, X1 + ds * rIn, ns, sub);
            QuadAuto(X0 + de * rIn, X0 + de * rOut, X1 + de * rOut, X1 + de * rIn, ne, sub);
        }

        public void AddBox(Vector3 min, Vector3 max, int sub)
        {
            Vector3 p000 = new Vector3(min.x, min.y, min.z), p100 = new Vector3(max.x, min.y, min.z),
                    p010 = new Vector3(min.x, max.y, min.z), p110 = new Vector3(max.x, max.y, min.z),
                    p001 = new Vector3(min.x, min.y, max.z), p101 = new Vector3(max.x, min.y, max.z),
                    p011 = new Vector3(min.x, max.y, max.z), p111 = new Vector3(max.x, max.y, max.z);
            Quad(p000, p010, p110, p100, Vector3.back, sub);
            Quad(p101, p111, p011, p001, Vector3.forward, sub);
            Quad(p001, p011, p010, p000, Vector3.left, sub);
            Quad(p100, p110, p111, p101, Vector3.right, sub);
            Quad(p010, p011, p111, p110, Vector3.up, sub);
            Quad(p001, p000, p100, p101, Vector3.down, sub);
        }

        /// Box with its 12 edges chamfered by `bevel` (capped at a third of the smallest side), so the edges
        /// catch the light. Chamfers and corners take the Edge surface (worn paint).
        public void AddBevelBox(Vector3 min, Vector3 max, float bevel, int sub)
        {
            Vector3 size = max - min;
            float b = Mathf.Min(bevel, Mathf.Min(size.x, Mathf.Min(size.y, size.z)) / 3f);
            if (b <= 1e-4f) { AddBox(min, max, sub); return; }
            Vector3 c = (min + max) * 0.5f, e = size * 0.5f;
            // Corner (sx, sy, sz) as seen from the face on `axis`: pulled in by b along the other two axes.
            Vector3 Q(int sx, int sy, int sz, int axis)
            {
                var s = new Vector3(sx, sy, sz);
                Vector3 p = c + Vector3.Scale(s, e);
                for (int k = 0; k < 3; k++) if (k != axis) p[k] -= s[k] * b;
                return p;
            }
            int[] sg = { -1, 1 };
            // Faces.
            for (int axis = 0; axis < 3; axis++)
                foreach (int s in sg)
                {
                    int a1 = (axis + 1) % 3, a2 = (axis + 2) % 3;
                    var pts = new Vector3[4];
                    int[,] order = { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } };
                    for (int i = 0; i < 4; i++)
                    {
                        var sv = new int[3]; sv[axis] = s; sv[a1] = order[i, 0]; sv[a2] = order[i, 1];
                        pts[i] = Q(sv[0], sv[1], sv[2], axis);
                    }
                    Vector3 n = Vector3.zero; n[axis] = s;
                    QuadAuto(pts[0], pts[1], pts[2], pts[3], n, sub);
                }
            _edge = true;
            // Edges: along axis a3, between the faces on a1 and a2.
            for (int a3 = 0; a3 < 3; a3++)
            {
                int a1 = (a3 + 1) % 3, a2 = (a3 + 2) % 3;
                foreach (int s1 in sg)
                    foreach (int s2 in sg)
                    {
                        var lo = new int[3]; lo[a1] = s1; lo[a2] = s2; lo[a3] = -1;
                        var hi = new int[3]; hi[a1] = s1; hi[a2] = s2; hi[a3] = 1;
                        Vector3 n = Vector3.zero; n[a1] = s1; n[a2] = s2; n.Normalize();
                        QuadAuto(Q(lo[0], lo[1], lo[2], a1), Q(hi[0], hi[1], hi[2], a1), Q(hi[0], hi[1], hi[2], a2), Q(lo[0], lo[1], lo[2], a2), n, sub);
                    }
            }
            // Corners.
            foreach (int sx in sg) foreach (int sy in sg) foreach (int sz in sg)
                TriAuto(Q(sx, sy, sz, 0), Q(sx, sy, sz, 1), Q(sx, sy, sz, 2), new Vector3(sx, sy, sz).normalized, sub);
            _edge = false;
        }

        /// Box given in a local frame, then rotated about the X axis (through the origin) by `angleDeg`.
        public void AddBoxRotatedX(Vector3 min, Vector3 max, float angleDeg, int sub, float bevel = 0f)
        {
            int start = _v.Count;
            if (bevel > 0f) AddBevelBox(min, max, bevel, sub); else AddBox(min, max, sub);
            RotateFrom(start, angleDeg);
        }

        private void RotateFrom(int start, float angleDeg)
        {
            Quaternion q = Quaternion.AngleAxis(angleDeg, Vector3.right);
            for (int i = start; i < _v.Count; i++) { _v[i] = q * _v[i]; _n[i] = q * _n[i]; }
        }

        /// Convex polygon in the (z, y) plane, extruded along X from x0 to x1.
        public void AddPrismX(float x0, float x1, IList<Vector2> zy, int sub)
        {
            int n = zy.Count;
            Vector2 cen = Vector2.zero;
            foreach (Vector2 p in zy) cen += p / n;
            Vector3 P(Vector2 q, float x) => new Vector3(x, q.y, q.x);
            for (int i = 1; i < n - 1; i++)
            {
                TriAuto(P(zy[0], x0), P(zy[i], x0), P(zy[i + 1], x0), Vector3.left, sub);
                TriAuto(P(zy[0], x1), P(zy[i], x1), P(zy[i + 1], x1), Vector3.right, sub);
            }
            for (int i = 0; i < n; i++)
            {
                Vector2 a = zy[i], b = zy[(i + 1) % n];
                Vector2 d = b - a, out2 = new Vector2(d.y, -d.x);
                if (Vector2.Dot(out2, (a + b) * 0.5f - cen) < 0) out2 = -out2;
                Vector3 nrm = new Vector3(0f, out2.y, out2.x).normalized;
                QuadAuto(P(a, x0), P(b, x0), P(b, x1), P(a, x1), nrm, sub);
            }
        }

        /// Plate across the engine, from z0 to z1: a level foot at y0 and an outline of (x, y) points along its top, left to
        /// right (two points may share an x, for a step).
        public void AddPlateZ(float z0, float z1, float y0, IList<Vector2> top, int sub)
        {
            Vector3 P(Vector2 q, float z) => new Vector3(q.x, q.y, z);
            Vector3 F(Vector2 q, float z) => new Vector3(q.x, y0, z);
            for (int i = 0; i + 1 < top.Count; i++)
            {
                Vector2 a = top[i], b = top[i + 1];
                Vector2 d = b - a;
                if (d.sqrMagnitude < 1e-10f) continue;
                if (d.x > 1e-5f)
                {
                    QuadAuto(F(a, z0), P(a, z0), P(b, z0), F(b, z0), Vector3.back, sub);
                    QuadAuto(F(a, z1), P(a, z1), P(b, z1), F(b, z1), Vector3.forward, sub);
                }
                QuadAuto(P(a, z0), P(b, z0), P(b, z1), P(a, z1), new Vector3(-d.y, d.x, 0f).normalized, sub);
            }
            Vector2 l = top[0], r = top[top.Count - 1];
            QuadAuto(F(l, z0), P(l, z0), P(l, z1), F(l, z1), Vector3.left, sub);
            QuadAuto(F(r, z0), P(r, z0), P(r, z1), F(r, z1), Vector3.right, sub);
            QuadAuto(F(l, z0), F(r, z0), F(r, z1), F(l, z1), Vector3.down, sub);
        }

        /// Cylinder along X from x0 to x1, axis through (y, z), with end caps. Six segments make a hex nut or
        /// bolt head; `phaseDeg` turns it about its axis.
        public void AddCylinderX(float x0, float x1, float y, float z, float radius, int sub, int segments = 32, float phaseDeg = 0f)
        {
            var t = _tris[sub];
            bool facetted = segments <= 8; // nuts: flat sides
            float ph = phaseDeg * Mathf.Deg2Rad;
            for (int s = 0; s < segments; s++)
            {
                float a0 = ph + 2 * Mathf.PI * s / segments, a1 = ph + 2 * Mathf.PI * (s + 1) / segments, am = (a0 + a1) * 0.5f;
                Vector3 d0 = new Vector3(0, Mathf.Cos(a0), Mathf.Sin(a0)), d1 = new Vector3(0, Mathf.Cos(a1), Mathf.Sin(a1));
                Vector3 dm = new Vector3(0, Mathf.Cos(am), Mathf.Sin(am));
                Vector3 c = new Vector3(0, y, z);
                Vector3 a = c + d0 * radius + Vector3.right * x0, b = c + d1 * radius + Vector3.right * x0;
                Vector3 e = c + d1 * radius + Vector3.right * x1, f = c + d0 * radius + Vector3.right * x1;
                // side
                int i0 = Vert(a, facetted ? dm : d0, sub), i1 = Vert(b, facetted ? dm : d1, sub), i2 = Vert(e, facetted ? dm : d1, sub), i3 = Vert(f, facetted ? dm : d0, sub);
                t.Add(i0); t.Add(i1); t.Add(i2);
                t.Add(i0); t.Add(i2); t.Add(i3);
                // caps
                int c0 = Vert(c + Vector3.right * x0, Vector3.left, sub), ca = Vert(a, Vector3.left, sub), cb = Vert(b, Vector3.left, sub);
                t.Add(c0); t.Add(cb); t.Add(ca);
                int c1 = Vert(c + Vector3.right * x1, Vector3.right, sub), cf = Vert(f, Vector3.right, sub), ce = Vert(e, Vector3.right, sub);
                t.Add(c1); t.Add(cf); t.Add(ce);
            }
        }

        /// Lays a narrow strip of the edge texture along every sharp edge of the submesh 0 parts, on the faces either
        /// side of it, `lift` off them. The strip fades into the face's paint on its inner side.
        private void AddEdgeStrips(float lift)
        {
            List<int> t = _tris[0];
            int count = t.Count;
            var ids = new Dictionary<(int, int, int), int>();
            var weld = new int[_v.Count];
            for (int i = 0; i < weld.Length; i++)
            {
                var key = (Mathf.RoundToInt(_v[i].x * 5000f), Mathf.RoundToInt(_v[i].y * 5000f), Mathf.RoundToInt(_v[i].z * 5000f));
                if (!ids.TryGetValue(key, out int id)) ids[key] = id = ids.Count;
                weld[i] = id;
            }
            // Triangles at each edge, and the edges that are sharp (or open).
            var at = new Dictionary<(int, int), List<int>>();
            var normal = new Vector3[count / 3];
            for (int f = 0; f < count; f += 3)
            {
                normal[f / 3] = Vector3.Cross(_v[t[f + 1]] - _v[t[f]], _v[t[f + 2]] - _v[t[f]]).normalized;
                if (normal[f / 3] == Vector3.zero) continue;   // no area (a sector's point)
                for (int c = 0; c < 3; c++)
                {
                    int a = weld[t[f + c]], b = weld[t[f + (c + 1) % 3]];
                    if (a == b) continue;
                    var key = a < b ? (a, b) : (b, a);
                    if (!at.TryGetValue(key, out List<int> l)) at[key] = l = new List<int>();
                    l.Add(f + c);
                }
            }
            var sharp = new List<(int, int)>();
            var next = new Dictionary<int, List<int>>();
            foreach (var kv in at)
            {
                bool flat = kv.Value.Count > 1;
                for (int i = 1; i < kv.Value.Count; i++) flat &= Vector3.Dot(normal[kv.Value[0] / 3], normal[kv.Value[i] / 3]) > 0.8f;
                if (flat) continue;
                sharp.Add(kv.Key);
                foreach (var (a, b) in new[] { kv.Key, (kv.Key.Item2, kv.Key.Item1) })
                {
                    if (!next.TryGetValue(a, out List<int> l)) next[a] = l = new List<int>();
                    l.Add(b);
                }
            }
            // Distance along the edges, so the texture runs on round a curve.
            var where = new Vector3[ids.Count];
            for (int i = 0; i < weld.Length; i++) where[weld[i]] = _v[i];
            var along = new Dictionary<int, float>();
            var stack = new Stack<int>();
            foreach (int start in next.Keys)
            {
                if (along.ContainsKey(start)) continue;
                along[start] = 0.37f * along.Count;
                stack.Push(start);
                while (stack.Count > 0)
                {
                    int a = stack.Pop();
                    foreach (int b in next[a])
                        if (!along.ContainsKey(b)) { along[b] = along[a] + (where[a] - where[b]).magnitude; stack.Push(b); }
                }
            }
            foreach (var key in sharp)
                foreach (int corner in at[key])
                {
                    int f = corner / 3 * 3, c = corner % 3;
                    int ia = t[f + c], ib = t[f + (c + 1) % 3];
                    if (_surface[ia] == FrameTextures.Surface.Edge) continue;   // chamfers are edge already
                    Vector3 a = _v[ia], b = _v[ib], n = normal[f / 3], dir = b - a;
                    float len = dir.magnitude;
                    if (len < 1e-4f) continue;
                    dir /= len;
                    Vector3 to = _v[t[f + (c + 2) % 3]] - a, inward = to - Vector3.Dot(to, dir) * dir;
                    float depth = inward.magnitude;
                    if (depth < 1e-4f) continue;
                    float width = Mathf.Min(FrameTextureData.EdgeWidth, 0.45f * depth);
                    inward *= width / depth;
                    float ua = along[weld[ia]], ub = along[weld[ib]];
                    if (Mathf.Abs(Mathf.Abs(ub - ua) - len) > 0.3f * len) ub = ua + len;
                    int first = _v.Count;
                    foreach (var (p, u, v) in new[] { (a, ua, 0f), (b, ub, 0f), (b + inward, ub, 1f), (a + inward, ua, 1f) })
                    {
                        _v.Add(p + n * lift); _n.Add(n); _surface.Add(FrameTextures.Surface.Edge);
                        _uv.Add(new Vector2(u / FrameTextureData.Tile, FrameTextureData.EdgeV(v)));
                    }
                    t.Add(first); t.Add(first + 1); t.Add(first + 2);
                    t.Add(first); t.Add(first + 2); t.Add(first + 3);
                }
        }

        /// lift: moves every face out along its normal, after the edges are found (the faces come apart at the corners).
        public Mesh ToMesh(string name, float lift = 0f)
        {
            if (_mapped)
            {
                foreach (int i in new HashSet<int>(_tris[0])) _uv[i] = FrameTextures.Uv(_v[i], _n[i], _surface[i], _wheelRadius);
                AddEdgeStrips(0.0008f);
            }
            if (lift != 0f) for (int i = 0; i < _v.Count; i++) _v[i] += _n[i] * lift;
            var m = new Mesh { name = name, indexFormat = _v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.SetVertices(_v);
            m.SetNormals(_n);
            m.SetUVs(0, _uv);
            m.subMeshCount = 2;
            m.SetTriangles(_tris[0], 0);
            m.SetTriangles(_tris[1], 1);
            m.RecalculateBounds();
            m.RecalculateTangents();
            return m;
        }
    }
}
