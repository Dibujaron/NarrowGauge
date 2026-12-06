using System;
using System.Collections.Generic;
using UnityEngine;

namespace WheelNarrowing
{
    /// Outside-frame conversion of driver wheelsets (see docs/kitbash-anatomy.md):
    /// tyre and wheel centre move inward to 3 ft gauge; counterweight and crank pin stay outboard,
    /// clamped to the old wheel's outer face; the axle is shortened.
    internal static class WheelsetNarrower
    {
        private const float StandardGauge = 1.435f;
        private const float NarrowGauge = 0.914f;
        private const float Delta = (StandardGauge - NarrowGauge) / 2f; // ~0.26 m per side

        // Wheelset meshes on the G-24 (all LODs). Prototype-specific.
        private static readonly string[] WheelsetPrefixes = { "Driversnstuff_03_", "Driversnstuff_04_", "Driversnstuff_05_" };

        private static readonly Dictionary<Mesh, Mesh> Cache = new Dictionary<Mesh, Mesh>();

        public static void Apply(Transform body, string carIdentifier)
        {
            int replaced = 0;
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || !IsWheelset(src.name)) continue;
                if (!Cache.TryGetValue(src, out Mesh narrowed))
                {
                    narrowed = Narrow(src);
                    Cache[src] = narrowed;
                }
                if (narrowed != null)
                {
                    mf.sharedMesh = narrowed;
                    replaced++;
                }
            }
            Loader.Log($"{carIdentifier}: replaced {replaced} wheelset meshes");
        }

        private static bool IsWheelset(string name)
        {
            foreach (string p in WheelsetPrefixes)
                if (name.StartsWith(p, StringComparison.Ordinal)) return true;
            return false;
        }

        private static Mesh Narrow(Mesh src)
        {
            try
            {
                RawMesh raw = RawMesh.Read(src);
                int n = raw.VertexCount;
                var pos = new Vector3[n];
                for (int i = 0; i < n; i++) pos[i] = raw.GetPosition(i);

                int[] island = FindIslands(pos, raw.GetTriangles());

                // Axle is the local origin in Y/Z. Measure the wheel radius.
                float rMax = 0f;
                var r = new float[n];
                for (int i = 0; i < n; i++)
                {
                    r[i] = new Vector2(pos[i].y, pos[i].z).magnitude;
                    rMax = Mathf.Max(rMax, r[i]);
                }

                // Per-island stats.
                var stats = new Dictionary<int, IslandStats>();
                for (int i = 0; i < n; i++)
                {
                    if (!stats.TryGetValue(island[i], out IslandStats s)) s = IslandStats.Empty;
                    s.Add(pos[i].x, r[i]);
                    stats[island[i]] = s;
                }

                // Classify. Moving islands reach the rim (tyre) or the hub (wheel centre).
                var kind = new Dictionary<int, Kind>();
                float outerFaceL = 0f, outerFaceR = 0f; // old wheel outer face per side (|x|)
                foreach (var kv in stats)
                {
                    IslandStats s = kv.Value;
                    Kind k;
                    if (s.XMin < -0.1f && s.XMax > 0.1f) k = Kind.Axle;
                    else if (s.RMax >= 0.95f * rMax || s.RMin <= 0.1f * rMax) k = Kind.Moves;
                    else k = Kind.Stays;
                    kind[kv.Key] = k;
                    if (k == Kind.Moves)
                    {
                        if (s.XMax < 0) outerFaceL = Mathf.Max(outerFaceL, -s.XMin);
                        else outerFaceR = Mathf.Max(outerFaceR, s.XMax);
                    }
                }

                int moved = 0, stayed = 0, axle = 0;
                for (int i = 0; i < n; i++)
                {
                    float x = pos[i].x, sign = Mathf.Sign(x), ax = Mathf.Abs(x);
                    switch (kind[island[i]])
                    {
                        case Kind.Moves:
                            raw.SetX(i, x - sign * Delta); moved++; break;
                        case Kind.Stays:
                            float face = x < 0 ? outerFaceL : outerFaceR;
                            raw.SetX(i, sign * Mathf.Max(ax, face)); stayed++; break;
                        case Kind.Axle:
                            IslandStats s = stats[island[i]];
                            float half = Mathf.Max(-s.XMin, s.XMax);
                            raw.SetX(i, x * (1f - Delta / half)); axle++; break;
                    }
                }

                Loader.Log($"{src.name}: {n} verts, {stats.Count} islands, moved {moved}, stayed {stayed}, axle {axle}, outer faces {outerFaceL:F3}/{outerFaceR:F3}");
                return raw.ToMesh(src.name + "_narrow");
            }
            catch (Exception ex)
            {
                Loader.LogError($"{src.name}: could not narrow: {ex}");
                return null;
            }
        }

        private enum Kind { Moves, Stays, Axle }

        private struct IslandStats
        {
            public float XMin, XMax, RMin, RMax;
            public static IslandStats Empty => new IslandStats { XMin = float.MaxValue, XMax = float.MinValue, RMin = float.MaxValue, RMax = float.MinValue };
            public void Add(float x, float r)
            {
                XMin = Mathf.Min(XMin, x); XMax = Mathf.Max(XMax, x);
                RMin = Mathf.Min(RMin, r); RMax = Mathf.Max(RMax, r);
            }
        }

        /// Union-find over triangles, with vertices also welded by position (split normals/UVs).
        private static int[] FindIslands(Vector3[] pos, int[] tris)
        {
            int n = pos.Length;
            var parent = new int[n];
            for (int i = 0; i < n; i++) parent[i] = i;
            int Find(int a) { while (parent[a] != a) { parent[a] = parent[parent[a]]; a = parent[a]; } return a; }
            void Union(int a, int b) { a = Find(a); b = Find(b); if (a != b) parent[a] = b; }

            for (int t = 0; t + 2 < tris.Length; t += 3)
            {
                Union(tris[t], tris[t + 1]);
                Union(tris[t], tris[t + 2]);
            }
            var weld = new Dictionary<(int, int, int), int>();
            for (int i = 0; i < n; i++)
            {
                var key = (Mathf.RoundToInt(pos[i].x * 10000f), Mathf.RoundToInt(pos[i].y * 10000f), Mathf.RoundToInt(pos[i].z * 10000f));
                if (weld.TryGetValue(key, out int j)) Union(i, j); else weld[key] = i;
            }
            var result = new int[n];
            for (int i = 0; i < n; i++) result[i] = Find(i);
            return result;
        }
    }
}
