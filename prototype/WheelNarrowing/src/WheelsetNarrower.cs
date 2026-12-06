using System;
using System.Collections.Generic;
using UnityEngine;

namespace WheelNarrowing
{
    /// Outside-frame conversion of driver wheelsets (see docs/kitbash-anatomy.md), v3 rules:
    ///
    /// Work happens in *axle space*: body axes (x across track, y up, z forward) with the origin on the
    /// axle. That makes it independent of how the mesh was authored (the K-35's drivers are ~3x scale
    /// with the axle along local Z).
    ///
    /// The tyre (islands reaching the rim) defines the wheel slab [tyre inner face, tyre outer face + slack].
    ///   Welded   spans both sides (axle, possibly wheel centres)   -> continuous per-vertex map
    ///   Fixed    starts inboard of the slab (inside eccentrics)     -> untouched
    ///   Moves    entirely within the slab (tyre, spokes, centre)    -> move in by Delta
    ///   Welded   tyre fused with crank parts                        -> continuous per-vertex map
    ///   Outboard crank pin, boss, proud counterweight               -> stay (compressed only where they
    ///                                                                 intrude on the frame space)
    internal static class WheelsetNarrower
    {
        private const float StandardGauge = 1.435f;
        private const float NarrowGauge = 0.914f;
        internal const float Delta = (StandardGauge - NarrowGauge) / 2f; // ~0.26 m per side
        private const float MinFrameSpace = 0.10f;  // room between the moved wheel and the outboard parts
        private const float SlabSlackIn = 0.02f;
        private const float SlabSlackOut = 0.03f;   // hub bosses sit slightly proud of the tyre
        private const float Blend = 0.05f;          // stretch zone for welded pieces beyond the slab

        private static readonly Dictionary<Mesh, NarrowResult> Cache = new Dictionary<Mesh, NarrowResult>();

        /// Narrows driver wheelsets (with generated outside frame and cranks) and other wheelsets
        /// (pony/trailing trucks: wheels only).
        public static void Apply(Transform body, string carIdentifier, float driverDiameter, float[] otherDiameters)
        {
            int drivers = 0, others = 0;
            var lod0 = new List<(MeshFilter, NarrowResult)>();
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null) continue;
                bool isDriver = LooksLikeWheelset(body, mf, src, driverDiameter);
                if (!isDriver && Array.FindIndex(otherDiameters, d => LooksLikeWheelset(body, mf, src, d)) < 0) continue;
                if (!Cache.TryGetValue(src, out NarrowResult res))
                {
                    res = Narrow(src, BodyFromMesh(body, mf));
                    Cache[src] = res;
                }
                if (res == null) continue;
                mf.sharedMesh = res.Mesh;
                if (isDriver)
                {
                    drivers++;
                    if (!IsLowerLod(src.name)) lod0.Add((mf, res));
                }
                else others++;
            }
            Loader.Log($"{carIdentifier}: driver dia {driverDiameter:F3}: narrowed {drivers} driver meshes ({lod0.Count} full-detail), {others} pony/trailing meshes");
            OutsideFrameBuilder.Build(body, lod0);
            if (lod0.Count > 0) BrakeNarrower.Apply(body, lod0[0].Item2.TyreInner, lod0[0].Item2.SlabOuter);
        }

        private static bool IsLowerLod(string name) =>
            name.Contains("_LOD1") || name.Contains("_LOD2") || name.Contains("_LOD3");

        internal static Matrix4x4 BodyFromMesh(Transform body, MeshFilter mf) => body.worldToLocalMatrix * mf.transform.localToWorldMatrix;

        /// About one driver diameter tall and long, spanning both sides, roughly centred, at axle height.
        private static bool LooksLikeWheelset(Transform body, MeshFilter mf, Mesh mesh, float dia)
        {
            Bounds b = mesh.bounds;
            Matrix4x4 m = BodyFromMesh(body, mf);
            Vector3 lo = Vector3.positiveInfinity, hi = Vector3.negativeInfinity;
            for (int i = 0; i < 8; i++)
            {
                Vector3 c = b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                Vector3 p = m.MultiplyPoint3x4(c);
                lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p);
            }
            Vector3 size = hi - lo, ctr = (lo + hi) / 2f;
            return Mathf.Abs(size.y - dia) < 0.12f * dia && Mathf.Abs(size.z - dia) < 0.12f * dia
                && lo.x < -0.6f && hi.x > 0.6f && Mathf.Abs(ctr.x) < 0.15f && Mathf.Abs(ctr.y - dia / 2f) < 0.15f;
        }

        private static NarrowResult Narrow(Mesh src, Matrix4x4 bodyFromMesh)
        {
            try
            {
                RawMesh raw = RawMesh.Read(src);
                int n = raw.VertexCount;
                var local = new Vector3[n];
                var pos = new Vector3[n]; // axle space
                for (int i = 0; i < n; i++) { local[i] = raw.GetPosition(i); pos[i] = bodyFromMesh.MultiplyPoint3x4(local[i]); }

                // Axle centre (body space): middle of the y/z extents.
                float yMin = float.MaxValue, yMax = float.MinValue, zMin = float.MaxValue, zMax = float.MinValue;
                foreach (Vector3 p in pos) { yMin = Mathf.Min(yMin, p.y); yMax = Mathf.Max(yMax, p.y); zMin = Mathf.Min(zMin, p.z); zMax = Mathf.Max(zMax, p.z); }
                var axleBody = new Vector3(0f, (yMin + yMax) / 2f, (zMin + zMax) / 2f);
                for (int i = 0; i < n; i++) pos[i] -= axleBody;

                int[] island = FindIslands(local, raw.GetTriangles());

                float rMax = 0f;
                var r = new float[n];
                for (int i = 0; i < n; i++) { r[i] = new Vector2(pos[i].y, pos[i].z).magnitude; rMax = Mathf.Max(rMax, r[i]); }

                var stats = new Dictionary<int, IslandStats>();
                for (int i = 0; i < n; i++)
                {
                    if (!stats.TryGetValue(island[i], out IslandStats s)) s = IslandStats.Empty;
                    s.Add(pos[i], r[i]);
                    stats[island[i]] = s;
                }

                // Tyre faces.
                float ti = float.MaxValue, to = float.MinValue;
                foreach (IslandStats s in stats.Values)
                    if (!s.SpansBothSides && s.RMax >= 0.95f * rMax) ti = Mathf.Min(ti, s.AbsXMin);
                if (ti != float.MaxValue)
                {
                    foreach (IslandStats s in stats.Values)
                        if (!s.SpansBothSides && s.RMax >= 0.95f * rMax && s.AbsXMax < ti + 0.3f) to = Mathf.Max(to, s.AbsXMax);
                    if (to == float.MinValue) to = ti + 0.14f;
                }
                else if (!TyreFacesFromRim(pos, r, rMax, out ti, out to))
                    throw new InvalidOperationException("no tyre found");
                float zoneInner = ti - SlabSlackIn, slabOuter = to + SlabSlackOut;
                float newOuterFace = slabOuter - Delta;
                float outboardLimit = newOuterFace + MinFrameSpace;

                var kind = new Dictionary<int, Kind>();
                foreach (var kv in stats)
                {
                    IslandStats s = kv.Value;
                    Kind k;
                    if (s.SpansBothSides) k = Kind.Welded;
                    else if (s.AbsXMin < zoneInner) k = Kind.Fixed;
                    else if (s.AbsXMax <= slabOuter) k = Kind.Moves;
                    else if (s.RMax >= 0.95f * rMax) k = Kind.Welded;
                    else k = Kind.Outboard;
                    kind[kv.Key] = k;
                }

                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                var counts = new int[4];
                for (int i = 0; i < n; i++)
                {
                    float x = pos[i].x, sign = Mathf.Sign(x), ax = Mathf.Abs(x);
                    IslandStats s = stats[island[i]];
                    Kind k = kind[island[i]];
                    counts[(int)k]++;
                    float newAx = ax;
                    switch (k)
                    {
                        case Kind.Moves: newAx = ax - Delta; break;
                        case Kind.Welded: newAx = VertexMap(ax, ti, slabOuter); break;
                        case Kind.Outboard:
                            if (s.AbsXMin < outboardLimit)
                            {
                                float t = (ax - s.AbsXMin) / Mathf.Max(1e-5f, s.AbsXMax - s.AbsXMin);
                                newAx = Mathf.Lerp(outboardLimit, s.AbsXMax, t);
                            }
                            break;
                    }
                    if (newAx != ax)
                        raw.SetPosition(i, local[i] + meshFromBody.MultiplyVector(new Vector3(sign * (newAx - ax), 0f, 0f)));
                }

                var res = new NarrowResult
                {
                    Mesh = raw.ToMesh(src.name + "_narrow"),
                    NewOuterFace = newOuterFace,
                    OutboardLimit = outboardLimit,
                    RMax = rMax,
                    AxleLocal = meshFromBody.MultiplyPoint3x4(axleBody),
                    TyreInner = ti,
                    SlabOuter = slabOuter,
                };

                // Crank pin: the outboard island reaching furthest out. Counterweight: the other outboard island with the largest radius.
                int pin = -1, cw = -1, steelIsland = -1;
                foreach (var kv in stats)
                {
                    if (kind[kv.Key] == Kind.Welded && kv.Value.SpansBothSides && steelIsland < 0) steelIsland = kv.Key;
                    if (kind[kv.Key] != Kind.Outboard || kv.Value.XMax < 0) continue; // right side only
                    if (pin < 0 || kv.Value.AbsXMax > stats[pin].AbsXMax) pin = kv.Key;
                }
                foreach (var kv in stats)
                    if (kind[kv.Key] == Kind.Outboard && kv.Value.XMax > 0 && kv.Key != pin && (cw < 0 || kv.Value.RMax > stats[cw].RMax)) cw = kv.Key;
                res.CounterweightOuter = cw >= 0 ? stats[cw].AbsXMax : Mathf.Max(outboardLimit + 0.15f, pin >= 0 ? stats[pin].AbsXMin + 0.15f : 0f);
                res.CounterweightInnerR = cw >= 0 ? stats[cw].RMin : 0.35f * rMax;
                if (pin >= 0)
                {
                    Vector2 sum = Vector2.zero; int cnt = 0;
                    for (int i = 0; i < n; i++) if (island[i] == pin) { sum += new Vector2(pos[i].y, pos[i].z); cnt++; }
                    res.PinCentre = sum / cnt;
                    res.PinBossRadius = Mathf.Clamp((stats[pin].RMax - stats[pin].RMin) / 2f + 0.025f, 0.05f, 0.14f);
                }
                else { res.PinCentre = new Vector2(0.5f * rMax, 0f); res.PinBossRadius = 0.08f; }

                int paintVert = FirstVertexOf(island, cw >= 0 ? cw : pin);
                int steelVert = FirstVertexOf(island, steelIsland);
                if (paintVert >= 0) { res.PaintUV = raw.GetUV0(paintVert); res.PaintSub = raw.SubMeshOfVertex(paintVert); }
                if (steelVert >= 0) { res.SteelUV = raw.GetUV0(steelVert); res.SteelSub = raw.SubMeshOfVertex(steelVert); }
                else { res.SteelUV = res.PaintUV; res.SteelSub = res.PaintSub; }

                Loader.Log($"{src.name}: {n} verts, {stats.Count} islands, moves {counts[(int)Kind.Moves]}, outboard {counts[(int)Kind.Outboard]}, welded {counts[(int)Kind.Welded]}, fixed {counts[(int)Kind.Fixed]}; " +
                           $"R {rMax:F3}, tyre |x| [{ti:F3},{to:F3}], new outer {newOuterFace:F3}, limit {outboardLimit:F3}; pin {res.PinCentre} boss {res.PinBossRadius:F3}, cw outer {res.CounterweightOuter:F3}");
                return res;
            }
            catch (Exception ex)
            {
                Loader.LogError($"{src.name}: could not narrow: {ex}");
                return null;
            }
        }

        /// Fallback for wheelsets welded into one piece: take the tyre faces from the rim vertices,
        /// provided they form a near-complete circle (so a wheel-sized non-wheel mesh is rejected).
        private static bool TyreFacesFromRim(Vector3[] pos, float[] r, float rMax, out float ti, out float to)
        {
            ti = float.MaxValue; to = float.MinValue;
            ulong mask = 0; int count = 0;
            for (int i = 0; i < pos.Length; i++)
            {
                float ax = Mathf.Abs(pos[i].x);
                if (r[i] < 0.9f * rMax || ax < 0.3f) continue;
                count++;
                ti = Mathf.Min(ti, ax); to = Mathf.Max(to, ax);
                float a = Mathf.Atan2(pos[i].z, pos[i].y) * Mathf.Rad2Deg + 180f;
                mask |= 1UL << Mathf.Clamp((int)(a / 10f), 0, 35);
            }
            int bins = 0;
            for (ulong m = mask; m != 0; m &= m - 1) bins++;
            return count >= 20 && bins >= 30;
        }

        /// Continuous |x| map for pieces welded across zones: the axle scales, the wheel slab shifts by Delta,
        /// a short blend zone stretches back to unchanged outboard.
        internal static float VertexMap(float ax, float tyreInner, float slabOuter)
        {
            if (ax < tyreInner) return ax * (tyreInner - Delta) / tyreInner;
            if (ax <= slabOuter) return ax - Delta;
            if (ax < slabOuter + Blend) return (slabOuter - Delta) + (ax - slabOuter) * (Blend + Delta) / Blend;
            return ax;
        }

        private static int FirstVertexOf(int[] island, int root)
        {
            if (root < 0) return -1;
            for (int i = 0; i < island.Length; i++) if (island[i] == root) return i;
            return -1;
        }

        private enum Kind { Moves = 0, Outboard = 1, Welded = 2, Fixed = 3 }

        private struct IslandStats
        {
            public float XMin, XMax, RMin, RMax;

            public static IslandStats Empty => new IslandStats { XMin = float.MaxValue, XMax = float.MinValue, RMin = float.MaxValue, RMax = float.MinValue };

            public void Add(Vector3 p, float r)
            {
                XMin = Mathf.Min(XMin, p.x); XMax = Mathf.Max(XMax, p.x);
                RMin = Mathf.Min(RMin, r); RMax = Mathf.Max(RMax, r);
            }

            public bool SpansBothSides => XMin < -0.1f && XMax > 0.1f;
            public float AbsXMin => SpansBothSides ? 0f : (XMax < 0 ? -XMax : XMin);
            public float AbsXMax => XMax < 0 ? -XMin : Mathf.Max(XMax, -XMin);
        }

        /// Union-find over triangles, with vertices also welded by position (split normals/UVs).
        internal static int[] FindIslands(Vector3[] pos, int[] tris)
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
