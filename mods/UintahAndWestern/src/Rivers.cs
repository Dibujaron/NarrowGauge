using System;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// The river's edge as two fields for the plants and the ground (author, 2026-12-31: "the coastline of the river needs to
    /// look different. And near the river should be its own microbiome anyway"). Worked out per tile from the map's own rivers
    /// and creeks (Data/Map.json: points with widths), so they follow when a creek is moved:
    ///   shore      1 on the strip at the water's edge: wide on the inside of a bend (the gravel bar), narrow on the outside
    ///   riverside  1 beside the water, gone at about 12 m + 2.5 widths from it
    /// </summary>
    internal static class Rivers
    {
        private struct Seg { public Vector2 A, B; public float Wa, Wb, Turn; }   // Turn: + bends left going A to B, radians per m x width

        private static Dictionary<Vector2Int, List<Seg>> _bins;
        private const float Bin = 500f;
        private static float Reach(float width) => 12f + 2.5f * width;

        private static void Load()
        {
            _bins = new Dictionary<Vector2Int, List<Seg>>();
            JObject map;
            using (var r = new Newtonsoft.Json.JsonTextReader(new StreamReader(Path.Combine(Loader.Context.ModDirectory, "Data", "Map.json")))) map = JObject.Load(r);
            int rivers = 0, segs = 0;
            foreach (var p in ((JObject)map["objects"]).Properties())
            {
                if ((string)p.Value["builtinId"] != "river" || !(p.Value["params"]?["points"] is JObject pts)) continue;
                var q = new List<Vector3>(); Vector3 at = Vec(p.Value["position"]);
                foreach (var o in pts.Properties()) { var v = Vec(o.Value["position"]); q.Add(new Vector3(v.x + at.x, v.z + at.z, (float?)o.Value["width"] ?? 6f)); }
                rivers++;
                for (int i = 0; i + 1 < q.Count; i++)
                {
                    Vector2 a = q[i], b = q[i + 1], before = i > 0 ? (Vector2)q[i - 1] : a, after = i + 2 < q.Count ? (Vector2)q[i + 2] : b;
                    float turn = 0f, len = (b - a).magnitude;
                    if (len < 0.01f) continue;
                    if (i > 0) turn += Vector2.SignedAngle(a - before, b - a);
                    if (i + 2 < q.Count) turn += Vector2.SignedAngle(b - a, after - b);
                    var s = new Seg { A = a, B = b, Wa = q[i].z, Wb = q[i + 1].z, Turn = Mathf.Clamp(0.5f * turn * Mathf.Deg2Rad / len * Mathf.Max(q[i].z, 6f) * 2f, -1f, 1f) };
                    segs++;
                    float reach = Reach(Mathf.Max(s.Wa, s.Wb)) + Mathf.Max(s.Wa, s.Wb);
                    Vector2 lo = Vector2.Min(a, b) - Vector2.one * reach, hi = Vector2.Max(a, b) + Vector2.one * reach;
                    for (int x = Mathf.FloorToInt(lo.x / Bin); x <= Mathf.FloorToInt(hi.x / Bin); x++)
                        for (int y = Mathf.FloorToInt(lo.y / Bin); y <= Mathf.FloorToInt(hi.y / Bin); y++)
                        {
                            var k = new Vector2Int(x, y);
                            if (!_bins.TryGetValue(k, out var l)) _bins[k] = l = new List<Seg>();
                            l.Add(s);
                        }
                }
            }
            Loader.Log($"Rivers: {rivers} with {segs} stretches, shores on {_bins.Count} tiles");
        }

        private static Vector3 Vec(JToken t) => t is JArray a ? new Vector3((float)a[0], (float)a[1], (float)a[2]) : Vector3.zero;

        internal static void Forget() => _bins = null;

        /// <summary>The two fields over a square of n x n cells from its south-west corner; null where no water is near.</summary>
        internal static (byte[] shore, byte[] side)? Fields(Vector2 corner, float cell, int n)
        {
            if (_bins == null)
            {
                try { Load(); }
                catch (Exception ex) { _bins = new Dictionary<Vector2Int, List<Seg>>(); Loader.LogError("No river shores: " + ex.Message); }
            }
            var near = new HashSet<Seg>();
            float size = n * cell;
            for (int x = Mathf.FloorToInt(corner.x / Bin); x <= Mathf.FloorToInt((corner.x + size) / Bin); x++)
                for (int y = Mathf.FloorToInt(corner.y / Bin); y <= Mathf.FloorToInt((corner.y + size) / Bin); y++)
                    if (_bins.TryGetValue(new Vector2Int(x, y), out var l)) near.UnionWith(l);
            if (near.Count == 0) return null;
            var shore = new byte[n * n]; var side = new byte[n * n];
            foreach (var s in near)
            {
                float w = Mathf.Max(s.Wa, s.Wb), far = Reach(w) + 0.5f * w; Vector2 ab = s.B - s.A; float inv = 1f / ab.sqrMagnitude;
                int x0 = Mathf.Max(0, (int)((Mathf.Min(s.A.x, s.B.x) - far - corner.x) / cell)), x1 = Mathf.Min(n - 1, (int)((Mathf.Max(s.A.x, s.B.x) + far - corner.x) / cell));
                int y0 = Mathf.Max(0, (int)((Mathf.Min(s.A.y, s.B.y) - far - corner.y) / cell)), y1 = Mathf.Min(n - 1, (int)((Mathf.Max(s.A.y, s.B.y) + far - corner.y) / cell));
                for (int y = y0; y <= y1; y++)
                    for (int x = x0; x <= x1; x++)
                    {
                        var p = new Vector2(corner.x + (x + 0.5f) * cell, corner.y + (y + 0.5f) * cell); Vector2 ap = p - s.A;
                        float t = Mathf.Clamp01(Vector2.Dot(ap, ab) * inv), width = Mathf.Lerp(s.Wa, s.Wb, t), d = (ap - ab * t).magnitude - 0.5f * width;
                        if (d > far) continue;
                        float inner = (ab.x * ap.y - ab.y * ap.x > 0f ? 1f : -1f) * s.Turn;      // 1 inside a tight bend, -1 outside it
                        float wob = 0.65f + 0.7f * Mathf.PerlinNoise(p.x * 0.045f + 731f, p.y * 0.045f + 377f);
                        float bar = (1.6f + 0.16f * Mathf.Min(width, 40f)) * wob * (inner > 0f ? 1f + 2.2f * inner : 1f + 0.6f * inner);
                        float a = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.6f * bar, 1.4f * bar + 1f, d));
                        float b = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.35f, 1f, d / (Reach(width) * wob)));
                        int i = y * n + x; byte sa = (byte)(255f * a), sb = (byte)(255f * b);
                        if (sa > shore[i]) shore[i] = sa;
                        if (sb > side[i]) side[i] = sb;
                    }
            }
            return (shore, side);
        }
    }
}
