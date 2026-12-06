using System;
using System.Collections.Generic;
using UnityEngine;

namespace WheelNarrowing
{
    /// Outside-frame conversion of driver wheelsets (see docs/kitbash-anatomy.md):
    /// tyre and wheel centre move inward to 3 ft gauge; counterweight and crank pin stay outboard
    /// (compressed only where they intrude on frame space); the axle is shortened.
    internal static class WheelsetNarrower
    {
        private const float StandardGauge = 1.435f;
        private const float NarrowGauge = 0.914f;
        private const float Delta = (StandardGauge - NarrowGauge) / 2f; // ~0.26 m per side
        private const float MinFrameSpace = 0.10f; // room between the moved wheel and the outboard parts

        // Wheelset meshes on the G-24 (all LODs). Prototype-specific.
        private static readonly string[] WheelsetPrefixes = { "Driversnstuff_03_", "Driversnstuff_04_", "Driversnstuff_05_" };

        private static readonly Dictionary<Mesh, NarrowResult> Cache = new Dictionary<Mesh, NarrowResult>();

        public static void Apply(Transform body, string carIdentifier)
        {
            int replaced = 0;
            var lod0 = new List<(MeshFilter, NarrowResult)>();
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || !IsWheelset(src.name)) continue;
                if (!Cache.TryGetValue(src, out NarrowResult res))
                {
                    res = Narrow(src);
                    Cache[src] = res;
                }
                if (res == null) continue;
                mf.sharedMesh = res.Mesh;
                replaced++;
                if (src.name.EndsWith("_LOD0", StringComparison.Ordinal)) lod0.Add((mf, res));
            }
            Loader.Log($"{carIdentifier}: replaced {replaced} wheelset meshes");
            OutsideFrameBuilder.Build(body, lod0);
        }

        private static bool IsWheelset(string name)
        {
            foreach (string p in WheelsetPrefixes)
                if (name.StartsWith(p, StringComparison.Ordinal)) return true;
            return false;
        }

        private static NarrowResult Narrow(Mesh src)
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
                    s.Add(pos[i], r[i]);
                    stats[island[i]] = s;
                }

                // Wheel zone: the tyre islands (reach the rim). Its inner face (|x|) bounds the zone.
                float wheelInner = float.MaxValue;
                foreach (IslandStats s in stats.Values)
                    if (!s.SpansBothSides && s.RMax >= 0.95f * rMax) wheelInner = Mathf.Min(wheelInner, s.AbsXMin);
                if (wheelInner == float.MaxValue) throw new InvalidOperationException("no tyre island found");
                float zoneInner = wheelInner - 0.02f;

                // Classify:
                //   Axle     spans both sides                                  -> shorten
                //   Moves    in the wheel zone and goes all the way round      -> tyre, wheel centre: move in by Delta
                //   Outboard in the wheel zone, partial circle                  -> counterweight, crank pin: stay
                //   Fixed    inboard of the wheel zone (eccentrics etc.)        -> untouched
                var kind = new Dictionary<int, Kind>();
                float newOuterFace = 0f;
                foreach (var kv in stats)
                {
                    IslandStats s = kv.Value;
                    Kind k;
                    if (s.SpansBothSides) k = Kind.Axle;
                    else if (s.AbsXMin < zoneInner) k = Kind.Fixed;
                    else if (s.FullCircle) k = Kind.Moves;
                    else k = Kind.Outboard;
                    kind[kv.Key] = k;
                    if (k == Kind.Moves) newOuterFace = Mathf.Max(newOuterFace, s.AbsXMax - Delta);
                }
                // Outboard parts must clear the moved wheel plus room for the outside frame.
                float outboardLimit = newOuterFace + MinFrameSpace;

                int moved = 0, outboard = 0, axle = 0, fixedCount = 0;
                for (int i = 0; i < n; i++)
                {
                    float x = pos[i].x, sign = Mathf.Sign(x), ax = Mathf.Abs(x);
                    IslandStats s = stats[island[i]];
                    switch (kind[island[i]])
                    {
                        case Kind.Moves:
                            raw.SetX(i, x - sign * Delta); moved++; break;
                        case Kind.Outboard:
                            // Keep shape; only compress the island's inboard end if it intrudes on the frame space.
                            if (s.AbsXMin < outboardLimit)
                            {
                                float t = (ax - s.AbsXMin) / Mathf.Max(1e-5f, s.AbsXMax - s.AbsXMin);
                                raw.SetX(i, sign * Mathf.Lerp(outboardLimit, s.AbsXMax, t));
                            }
                            outboard++; break;
                        case Kind.Axle:
                            float half = Mathf.Max(-s.XMin, s.XMax);
                            raw.SetX(i, x * (1f - Delta / half)); axle++; break;
                        default:
                            fixedCount++; break;
                    }
                }

                Loader.Log($"{src.name}: {n} verts, {stats.Count} islands, moved {moved}, outboard {outboard}, axle {axle}, fixed {fixedCount}; wheel inner {wheelInner:F3}, new outer face {newOuterFace:F3}, outboard limit {outboardLimit:F3}");
                // Data for the generated outside frame and cranks.
                var res = new NarrowResult
                {
                    Mesh = raw.ToMesh(src.name + "_narrow"),
                    NewOuterFace = newOuterFace,
                    OutboardLimit = outboardLimit,
                    RMax = rMax,
                };
                // Crank pin: the outboard island reaching furthest out. Counterweight: the other outboard island with the largest radius.
                int pin = -1, cw = -1, axleIsland = -1;
                foreach (var kv in stats)
                {
                    Kind k = kind[kv.Key];
                    if (k == Kind.Axle && axleIsland < 0) axleIsland = kv.Key;
                    if (k != Kind.Outboard || kv.Value.XMax < 0) continue; // right side only
                    if (pin < 0 || kv.Value.AbsXMax > stats[pin].AbsXMax) pin = kv.Key;
                }
                foreach (var kv in stats)
                    if (kind[kv.Key] == Kind.Outboard && kv.Value.XMax > 0 && kv.Key != pin && (cw < 0 || kv.Value.RMax > stats[cw].RMax)) cw = kv.Key;
                res.CrankRadius = pin >= 0 ? stats[pin].RMax + 0.03f : 0.4f * rMax;
                res.CounterweightOuter = cw >= 0 ? stats[cw].AbsXMax : outboardLimit + 0.2f;
                res.CounterweightInnerR = cw >= 0 ? stats[cw].RMin : 0.35f * rMax;
                if (pin >= 0)
                {
                    // Pin centre: mean (y, z) of the pin island's vertices; boss radius from its radial extent.
                    Vector2 sum = Vector2.zero; int cnt = 0;
                    for (int i = 0; i < n; i++) if (island[i] == pin) { sum += new Vector2(pos[i].y, pos[i].z); cnt++; }
                    res.PinCentre = sum / cnt;
                    res.PinBossRadius = (stats[pin].RMax - stats[pin].RMin) / 2f + 0.025f;
                }
                else { res.PinCentre = new Vector2(0.5f * rMax, 0f); res.PinBossRadius = 0.08f; }
                int paintVert = FirstVertexOf(island, cw >= 0 ? cw : pin);
                int steelVert = FirstVertexOf(island, axleIsland);
                if (paintVert >= 0) { res.PaintUV = raw.GetUV0(paintVert); res.PaintSub = raw.SubMeshOfVertex(paintVert); }
                if (steelVert >= 0) { res.SteelUV = raw.GetUV0(steelVert); res.SteelSub = raw.SubMeshOfVertex(steelVert); }
                else { res.SteelUV = res.PaintUV; res.SteelSub = res.PaintSub; }
                Loader.Log($"{src.name}: crank radius {res.CrankRadius:F3}, counterweight outer {res.CounterweightOuter:F3}, pin {res.PinCentre} boss {res.PinBossRadius:F3}, cw inner r {res.CounterweightInnerR:F3}, paint uv {res.PaintUV} sub {res.PaintSub}, steel uv {res.SteelUV} sub {res.SteelSub}");
                return res;
            }
            catch (Exception ex)
            {
                Loader.LogError($"{src.name}: could not narrow: {ex}");
                return null;
            }
        }

        private static int FirstVertexOf(int[] island, int root)
        {
            if (root < 0) return -1;
            for (int i = 0; i < island.Length; i++) if (island[i] == root) return i;
            return -1;
        }

        private enum Kind { Moves, Outboard, Axle, Fixed }

        private const int AngleBins = 36;

        private struct IslandStats
        {
            public float XMin, XMax, RMin, RMax;
            public ulong AngleMask; // which 10-degree sectors around the axle the island covers

            public static IslandStats Empty => new IslandStats { XMin = float.MaxValue, XMax = float.MinValue, RMin = float.MaxValue, RMax = float.MinValue };

            public void Add(Vector3 p, float r)
            {
                XMin = Mathf.Min(XMin, p.x); XMax = Mathf.Max(XMax, p.x);
                RMin = Mathf.Min(RMin, r); RMax = Mathf.Max(RMax, r);
                if (r > 1e-3f)
                {
                    float a = Mathf.Atan2(p.z, p.y) * Mathf.Rad2Deg + 180f;
                    AngleMask |= 1UL << Mathf.Clamp((int)(a / (360f / AngleBins)), 0, AngleBins - 1);
                }
            }

            public bool SpansBothSides => XMin < -0.1f && XMax > 0.1f;
            public float AbsXMin => XMax < 0 ? -XMax : XMin;
            public float AbsXMax => XMax < 0 ? -XMin : XMax;

            public bool FullCircle
            {
                get
                {
                    int bits = 0;
                    for (ulong m = AngleMask; m != 0; m &= m - 1) bits++;
                    return bits >= AngleBins - 2;
                }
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
