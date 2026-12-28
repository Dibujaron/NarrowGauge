using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// What the drop-bottom gondola has over the plain 35 ft one (author, 2026-12-28: "I keep getting confused"): two more
    /// planks on the sides, bulkheads at the ends, and the door-winding gear under the side sills. Geometry only, in body
    /// space (x across, y up from the rail, z along the car), measured on the stock model rr/gb-gondola3; OreGondolaParts
    /// hangs it on the car. Uses no engine calls, so it can be run and drawn outside the game.
    ///
    /// Stock car: side planks |x| 1.26..1.31, top at y 2.01, z +-5.13; stakes out to 1.395, 0.078 wide, every 1.31 m; side sill
    /// down to y 0.89, stake pockets to 0.94. The brake wheel stands over the end wall, z -5.39..-4.99 up to y 2.16, so the
    /// bulkheads are inside the end walls, clear of it.
    internal sealed class OreGondolaShape
    {
        internal const float Top = 2.43f;
        private const float StockTop = 2.01f, SideIn = 1.26f, SideOut = 1.31f, StakeOut = 1.395f, HalfLength = 5.13f;
        private const float Bulkhead = 4.93f, BulkheadThick = 0.05f, BulkheadFoot = 1.60f;
        private const float ShaftX = 1.36f, ShaftY = 0.78f, ShaftEnd = 2.42f;

        public readonly List<Vector3> Vertices = new List<Vector3>();
        public readonly List<Vector3> Normals = new List<Vector3>();
        public readonly List<Vector2> Uvs = new List<Vector2>();
        /// 0: painted wood (the car's Colorable material). 1: dark iron (its Frame material).
        public readonly List<int>[] Triangles = { new List<int>(), new List<int>() };

        /// A dark plate in the stock frame texture.
        private static readonly Vector2 IronUv = new Vector2(0.20f, 0.613f);

        public static OreGondolaShape Build()
        {
            var s = new OreGondolaShape();
            foreach (float side in new[] { -1f, 1f })
            {
                s.Boards(side);
                s.WindingGear(side);
            }
            foreach (float end in new[] { -1f, 1f }) s.EndBulkhead(end);
            return s;
        }

        private void Boards(float side)
        {
            const float Gap = 0.008f;
            float h = (Top - StockTop) / 2f;
            for (int i = 0; i < 2; i++)
                Box(side * (SideIn + SideOut) / 2f, StockTop + (i + 0.5f) * h + Gap / 2f, 0f, SideOut - SideIn, h - Gap, 2f * HalfLength, 0);
            // The stakes go on up, from just inside the stock ones' tops.
            for (int i = -3; i <= 3; i++)
                Box(side * (SideOut + StakeOut) / 2f, (StockTop - 0.03f + Top - 0.03f) / 2f, i * 1.31f, StakeOut - SideOut, Top - StockTop, 0.076f, 0);
            foreach (float end in new[] { -1f, 1f })
                Box(side * (SideOut + StakeOut) / 2f, (StockTop - 0.03f + Top - 0.03f) / 2f, end * 5.02f, StakeOut - SideOut, Top - StockTop, 0.076f, 0);
        }

        private void EndBulkhead(float end)
        {
            const float Gap = 0.008f;
            const int Planks = 4;
            float h = (Top - BulkheadFoot) / Planks, z = end * (Bulkhead - BulkheadThick / 2f);
            for (int i = 0; i < Planks; i++)
                Box(0f, BulkheadFoot + (i + 0.5f) * h, z, 2f * SideIn, h - Gap, BulkheadThick, 0);
            // Posts on the outer face, in the gap to the end wall.
            foreach (float x in new[] { -1.0f, 0f, 1.0f })
                Box(x, (BulkheadFoot + Top - 0.03f) / 2f, end * (Bulkhead + 0.025f), 0.09f, Top - 0.03f - BulkheadFoot, 0.05f, 0);
        }

        /// A shaft along each side sill that winds in the door chains, on brackets under the stakes, with a ratchet and pawl
        /// and a square end for the bar. Between the trucks, no further out than the stakes.
        private void WindingGear(float side)
        {
            float x = side * ShaftX;
            CylinderZ(x, ShaftY, -ShaftEnd, ShaftEnd, 0.028f, 12);
            foreach (float z in new[] { -2.10f, -1.31f, 0f, 1.31f, 2.10f })
                Box(x, 0.83f, z, 0.075f, 0.18f, 0.04f, 1);
            foreach (float z in new[] { -1.80f, -0.65f, 0.65f, 1.80f })
            {
                CylinderZ(x, ShaftY, z - 0.09f, z + 0.09f, 0.048f, 12);
                Chain(new Vector3(x - side * 0.02f, ShaftY - 0.045f, z), new Vector3(side * 0.95f, 0.87f, z), 9);
            }
            Ratchet(x, ShaftY, 2.26f, 2.30f);
            Box(x, 0.872f, 2.28f, 0.03f, 0.05f, 0.06f, 1);          // pawl
            Box(x, ShaftY, ShaftEnd + 0.03f, 0.04f, 0.04f, 0.08f, 1);
        }

        private void Chain(Vector3 a, Vector3 b, int links)
        {
            Vector3 along = (b - a) / links, dir = along.normalized;
            Vector3 up = Vector3.Cross(dir, Vector3.forward).normalized;
            for (int i = 0; i < links; i++)
            {
                bool flat = i % 2 == 0;
                Block(a + along * (i + 0.5f), up * (flat ? 0.007f : 0.017f), dir * (along.magnitude * 0.62f), Vector3.forward * (flat ? 0.017f : 0.007f), 1);
            }
        }

        private void Ratchet(float x, float y, float z0, float z1)
        {
            const int Teeth = 12;
            const float Tip = 0.082f, Root = 0.064f;
            for (int i = 0; i < Teeth; i++)
            {
                float a0 = 2f * Mathf.PI * i / Teeth, a1 = 2f * Mathf.PI * (i + 1) / Teeth;
                Vector3 c = new Vector3(x, y, 0f);
                Vector3 p = c + new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f) * Tip, r = c + new Vector3(Mathf.Cos(a1), Mathf.Sin(a1), 0f) * Root;
                Vector3 q = c + new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f) * Root;
                Vector3 f = Vector3.forward * z0, g = Vector3.forward * z1;
                Triangle(c + f, p + f, r + f, Vector3.back, 1);
                Triangle(c + g, p + g, r + g, Vector3.forward, 1);
                Quad(p + f, r + f, r + g, p + g, (p + r) / 2f - c, 1);
                Quad(q + f, p + f, p + g, q + g, new Vector3(Mathf.Sin(a0), -Mathf.Cos(a0), 0f), 1);
            }
        }

        private void CylinderZ(float x, float y, float z0, float z1, float radius, int segments)
        {
            Vector3 c0 = new Vector3(x, y, z0), c1 = new Vector3(x, y, z1);
            for (int i = 0; i < segments; i++)
            {
                float a0 = 2f * Mathf.PI * i / segments, a1 = 2f * Mathf.PI * (i + 1) / segments;
                Vector3 d0 = new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f), d1 = new Vector3(Mathf.Cos(a1), Mathf.Sin(a1), 0f);
                int first = Vertices.Count;
                Quad(c0 + d0 * radius, c0 + d1 * radius, c1 + d1 * radius, c1 + d0 * radius, d0 + d1, 1);
                for (int v = first; v < Vertices.Count; v++) // round, not faceted
                    Normals[v] = new Vector3(Vertices[v].x - x, Vertices[v].y - y, 0f).normalized;
                Triangle(c0, c0 + d0 * radius, c0 + d1 * radius, Vector3.back, 1);
                Triangle(c1, c1 + d0 * radius, c1 + d1 * radius, Vector3.forward, 1);
            }
        }

        private void Box(float x, float y, float z, float dx, float dy, float dz, int sub) =>
            Block(new Vector3(x, y, z), Vector3.right * (dx / 2f), Vector3.up * (dy / 2f), Vector3.forward * (dz / 2f), sub);

        /// Box by its centre and three half axes.
        private void Block(Vector3 c, Vector3 ex, Vector3 ey, Vector3 ez, int sub)
        {
            var e = new[] { ex, ey, ez };
            for (int i = 0; i < 3; i++)
                foreach (float s in new[] { -1f, 1f })
                {
                    Vector3 n = e[i] * s, u = e[(i + 1) % 3], v = e[(i + 2) % 3];
                    Quad(c + n - u - v, c + n + u - v, c + n + u + v, c + n - u + v, n, sub);
                }
        }

        private void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 normal, int sub)
        {
            int i = Corner(a, normal, sub), j = Corner(b, normal, sub), k = Corner(c, normal, sub), l = Corner(d, normal, sub);
            if (sub == 0) Grain(i);
            Face(i, j, k, normal, sub);
            Face(i, k, l, normal, sub);
        }

        private void Triangle(Vector3 a, Vector3 b, Vector3 c, Vector3 normal, int sub) =>
            Face(Corner(a, normal, sub), Corner(b, normal, sub), Corner(c, normal, sub), normal, sub);

        private int Corner(Vector3 p, Vector3 normal, int sub)
        {
            Vertices.Add(p); Normals.Add(normal.normalized); Uvs.Add(IronUv);
            return Vertices.Count - 1;
        }

        /// Clockwise seen from outside, as Unity draws front faces: cross(b - a, c - a) points along the normal.
        private void Face(int a, int b, int c, Vector3 normal, int sub)
        {
            bool swap = Vector3.Dot(Vector3.Cross(Vertices[b] - Vertices[a], Vertices[c] - Vertices[a]), normal) < 0f;
            Triangles[sub].Add(a); Triangles[sub].Add(swap ? c : b); Triangles[sub].Add(swap ? b : c);
        }

        /// Wood grain for the painted quad whose four corners start at `first`: laid in the stock top side plank's strip of
        /// the texture (u 0.003..0.905 for the car's length, v 0.298..0.319 for the plank's 0.24 m), along the longer edge
        /// at the stock scale and centred, so grain, knots and shading match the planks below.
        private void Grain(int first)
        {
            const float PerMetre = 0.902f / 10.26f, U = 0.454f, V = 0.3085f, HalfV = 0.0100f;
            Vector3 centre = (Vertices[first] + Vertices[first + 2]) / 2f;
            Vector3 e1 = Vertices[first + 1] - Vertices[first], e2 = Vertices[first + 3] - Vertices[first];
            if (e2.magnitude > e1.magnitude) { Vector3 t = e1; e1 = e2; e2 = t; }
            Vector3 along = e1.normalized, across = e2.normalized;
            for (int i = first; i < first + 4; i++)
            {
                Vector3 d = Vertices[i] - centre;
                Uvs[i] = new Vector2(U + Vector3.Dot(d, along) * PerMetre, V + Mathf.Clamp(Vector3.Dot(d, across) * PerMetre, -HalfV, HalfV));
            }
        }
    }
}
