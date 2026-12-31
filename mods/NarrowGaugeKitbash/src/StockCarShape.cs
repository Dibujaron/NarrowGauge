using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// The slatted sides of the 36 ft stock car (author, 2026-12-30): horizontal boards with gaps, posts, flat diagonal
    /// braces and a letter board, in place of the boxcar's siding. Geometry only, in body space (x across, y up from the
    /// rail, z along the car), measured on the stock model rr/xm-sou-class-su-36ft; StockCarParts puts it on the car. Uses no
    /// engine calls, so it can be run and drawn outside the game (tools/shape_dump).
    ///
    /// Stock car: siding |x| 1.394..1.414, y 0.991..3.795, z +-5.445; inner wall at 1.297; door opening z +-0.914,
    /// y 1.167..3.562, the door outside it (panel 1.414..1.452) sliding towards +z on the +x side. The other side is the same
    /// turned half round, so everything is laid out for +x and turned. What the stock car bolts to its siding keeps
    /// something behind it: the grab irons (z 4.95 and 5.47) and door stops get posts, the brackets blocks.
    internal sealed class StockCarShape
    {
        private const float Out = 1.414f, SillTop = 1.167f, PlateFoot = 3.56f, PlateTop = 3.795f, SideFoot = 0.991f;
        private const float SlatOut = 1.366f, SlatIn = 1.336f, BraceOut = 1.392f, PostIn = 1.31f;

        public readonly List<Vector3> Vertices = new List<Vector3>();
        public readonly List<Vector3> Normals = new List<Vector3>();
        public readonly List<Vector2> Uvs = new List<Vector2>();
        /// 0: painted wood (the car's Body Colorable material). 1: bare wood inside (its Interior material).
        public readonly List<int>[] Triangles = { new List<int>(), new List<int>() };

        private float _side = 1f;
        private int _boards;

        /// Post centres on the +x side, and their half widths. The car's own fittings set them (see above).
        private static readonly (float z, float half)[] Posts =
        {
            (-5.40f, 0.045f), (-4.955f, 0.05f), (-2.95f, 0.05f), (-0.964f, 0.05f), (0.964f, 0.05f), (2.95f, 0.05f), (4.955f, 0.05f), (5.40f, 0.045f),
        };

        /// Both sides without the doors.
        public static StockCarShape Sides()
        {
            var s = new StockCarShape();
            foreach (float side in new[] { 1f, -1f })
            {
                s._side = side;
                s.Side();
            }
            return s;
        }

        /// One door's boards, between the stock door's rails and stiles. side: 1 for +x, -1 for -x.
        public static StockCarShape Door(float side)
        {
            var s = new StockCarShape { _side = side, _boards = 40 };
            const float Half = 0.965f;
            foreach (var (y0, y1) in Slats())
                s.Board(1.420f, 1.445f, y0, y1, -Half, Half);
            s.Brace(1.445f, 1.458f, 0.10f, -0.90f, 1.27f, 0.90f, 3.34f);
            return s;
        }

        /// Close boards for calves and sheep at the bottom, wider gaps above.
        private static IEnumerable<(float y0, float y1)> Slats()
        {
            const float Low = 0.18f, LowBoard = 0.150f;
            const int LowCount = 3, HighCount = 8;
            float y = SillTop;
            for (int i = 0; i < LowCount; i++, y += Low) yield return (y + 0.012f, y + 0.012f + LowBoard);
            float pitch = (PlateFoot - y) / HighCount;
            for (int i = 0; i < HighCount; i++, y += pitch) yield return (y + 0.045f, y + 0.045f + pitch - 0.090f);
        }

        private void Side()
        {
            for (int i = 0; i + 1 < Posts.Length; i++)
            {
                float a = Posts[i].z, b = Posts[i + 1].z;
                float z0 = i == 0 ? -5.445f : a, z1 = i + 2 == Posts.Length ? 5.445f : b;
                Board(1.30f, Out, SideFoot, SillTop, z0, z1);    // side sill
                Board(1.30f, Out, PlateFoot, PlateTop, z0, z1);  // side plate, behind the door track
                bool doorway = a < 0f && b > 0f;
                if (doorway) continue;
                foreach (var (y0, y1) in Slats()) Board(SlatIn, SlatOut, y0, y1, a, b);
                if (b - a < 1f)
                {
                    Board(PostIn, Out - 0.002f, 2.37f, 2.67f, a, b); // behind the corner brace brackets
                    continue;
                }
                // Flat braces rising towards the door.
                float l = a, r = b;  // their ends are behind the posts
                if (a < 0f) Brace(SlatOut, BraceOut, 0.11f, l, SillTop + 0.08f, r, PlateFoot - 0.08f);
                else Brace(SlatOut, BraceOut, 0.11f, r, SillTop + 0.08f, l, PlateFoot - 0.08f);
            }
            foreach (var (z, half) in Posts) Board(PostIn, Out - 0.001f, SillTop, PlateFoot, z - half, z + half);
            // Blocks behind the brackets of the door's guide and stop.
            Board(BraceOut, Out - 0.002f, 2.30f, 2.48f, -1.22f, -1.0f);
            Board(BraceOut, Out - 0.002f, 2.30f, 2.48f, 2.98f, 3.14f);
            // Letter boards: reporting marks in the bay by the hand-brake end, data along the bottom of both outer bays.
            Letters(-4.905f, -3.0f, 2.02f, 2.40f);
            Letters(-4.905f, -3.0f, SillTop, 1.50f);
            Letters(3.0f, 4.905f, SillTop, 1.50f);
        }

        private void Letters(float z0, float z1, float y0, float y1)
        {
            float h = (y1 - y0) / 2f;
            for (int i = 0; i < 2; i++) Board(BraceOut, Out, y0 + i * h + 0.003f, y0 + (i + 1) * h - 0.003f, z0, z1);
        }

        private void Board(float x0, float x1, float y0, float y1, float z0, float z1) =>
            Block(new Vector3((x0 + x1) / 2f, (y0 + y1) / 2f, (z0 + z1) / 2f), Vector3.right * ((x1 - x0) / 2f), Vector3.up * ((y1 - y0) / 2f), Vector3.forward * ((z1 - z0) / 2f));

        /// A flat brace from (za, ya) to (zb, yb).
        private void Brace(float x0, float x1, float width, float za, float ya, float zb, float yb)
        {
            Vector3 along = new Vector3(0f, yb - ya, zb - za), across = Vector3.Cross(along, Vector3.right).normalized;
            Block(new Vector3((x0 + x1) / 2f, (ya + yb) / 2f, (za + zb) / 2f), Vector3.right * ((x1 - x0) / 2f), across * (width / 2f), along / 2f);
        }

        /// Box by its centre and three half axes, laid out for +x; the first axis is across the car.
        private void Block(Vector3 c, Vector3 ex, Vector3 ey, Vector3 ez)
        {
            int board = _boards++;
            var e = new[] { ex, ey, ez };
            for (int i = 0; i < 3; i++)
                foreach (float s in new[] { -1f, 1f })
                {
                    Vector3 n = e[i] * s, u = e[(i + 1) % 3], v = e[(i + 2) % 3];
                    Quad(c + n - u - v, c + n + u - v, c + n + u + v, c + n - u + v, n, i == 0 && s < 0f ? 1 : 0, board);
                }
        }

        private void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 normal, int sub, int board)
        {
            int first = Vertices.Count;
            foreach (Vector3 p in new[] { a, b, c, d })
            {
                Vertices.Add(Turn(p));
                Normals.Add(Turn(normal).normalized);
                Uvs.Add(Vector2.zero);
            }
            if (sub == 0) Grain(first, board); else Inside(first);
            Face(first, first + 1, first + 2, sub);
            Face(first, first + 2, first + 3, sub);
        }

        private Vector3 Turn(Vector3 p) => new Vector3(p.x * _side, p.y, p.z * _side);

        /// Clockwise seen from outside, as Unity draws front faces: cross(b - a, c - a) points along the normal.
        private void Face(int a, int b, int c, int sub)
        {
            bool swap = Vector3.Dot(Vector3.Cross(Vertices[b] - Vertices[a], Vertices[c] - Vertices[a]), Normals[a]) < 0f;
            Triangles[sub].Add(a); Triangles[sub].Add(swap ? c : b); Triangles[sub].Add(swap ? b : c);
        }

        /// Strips of the stock siding's texture with grain along u and no baked shadow of its bolts and grooves: left edge and
        /// top row in pixels of 1024, each 84 wide (2.7 m at the stock scale) and 7 high.
        private static readonly (int x, int y)[] Strips =
        {
            (3, 233), (450, 237), (539, 237), (3, 240), (93, 240), (182, 244), (450, 244), (271, 248), (539, 253), (629, 253), (271, 255),
            (450, 256), (93, 257), (271, 262), (450, 263), (93, 264), (360, 264), (629, 283), (4, 301), (93, 301), (272, 301), (548, 304),
        };

        private void Grain(int first, int board)
        {
            const float PixelsPerMetre = 31f, HalfWidth = 40f, HalfHeight = 2.8f;
            var (sx, sy) = Strips[board * 7 % Strips.Length];
            Vector3 centre = (Vertices[first] + Vertices[first + 2]) / 2f;
            Vector3 e1 = Vertices[first + 1] - Vertices[first], e2 = Vertices[first + 3] - Vertices[first];
            if (e2.magnitude > e1.magnitude) { Vector3 t = e1; e1 = e2; e2 = t; }
            Vector3 along = e1.normalized, across = e2.normalized;
            for (int i = first; i < first + 4; i++)
            {
                Vector3 d = Vertices[i] - centre;
                float px = sx + 42f + Mathf.Clamp(Vector3.Dot(d, along) * PixelsPerMetre, -HalfWidth, HalfWidth);
                float py = sy + 3.5f - Mathf.Clamp(Vector3.Dot(d, across) * PixelsPerMetre, -HalfHeight, HalfHeight);
                Uvs[i] = new Vector2(px / 1024f, 1f - py / 1024f);
            }
        }

        /// Inside faces take the stock inner wall's own place in the Interior texture.
        private void Inside(int first)
        {
            for (int i = first; i < first + 4; i++)
                Uvs[i] = new Vector2(0.169f + Vertices[i].z * 0.0303f, 0.269f + (Mathf.Clamp(Vertices[i].y, 1.2f, 3.55f) - 1.167f) * 0.0303f);
        }
    }
}
