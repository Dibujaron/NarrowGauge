using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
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

        /// How far each wheel moves in: half the difference from standard gauge (3 ft ~0.26 m, 3 ft 6 in ~0.18 m,
        /// 2 ft ~0.41 m). Set for the car being narrowed (UseGauge) before any narrower runs; models load on the
        /// main thread, one at a time. Mesh caches key on it, as the same stock mesh is narrowed per gauge.
        internal static float Delta { get; private set; } = (StandardGauge - GaugeRegistration.ThreeFoot) / 2f;

        internal static void UseGauge(float gauge) => Delta = (StandardGauge - gauge) / 2f;

        /// Inside frames (FrameBender.PullIn): the wheelset goes in whole, crank pins and counterweights with it, as the
        /// rods and cylinders follow. Set with the gauge, before narrowing.
        internal static bool Inside { get; set; }
        private const float MinFrameSpace = 0.14f;  // room between the moved wheel and the outboard parts: the stock frame bends out into it
        private const float SlabSlackIn = 0.02f;
        private const float SlabSlackOut = 0.03f;   // hub bosses sit slightly proud of the tyre
        private const float Blend = 0.05f;          // stretch zone for welded pieces beyond the slab

        // Keyed by mesh and body: an articulated loco's engines can share a driver mesh
        // while sitting differently in their own bodies (body "body" vs engine set "front").
        private static readonly Dictionary<(Mesh, string, float, bool), NarrowResult> Cache = new Dictionary<(Mesh, string, float, bool), NarrowResult>();

        /// Narrows driver wheelsets (with the stock frame bent out and generated cranks) and other wheelsets
        /// (pony/trailing trucks: wheels only).
        public static void Apply(Transform body, string carIdentifier, float driverDiameter, float[] otherDiameters, bool dropFrontDriver)
        {
            int drivers = 0, others = 0, companions = 0;
            var lod0 = new List<(MeshFilter, NarrowResult)>();
            var allDrivers = new List<(MeshFilter mf, NarrowResult res)>();
            var truckWheels = new List<(MeshFilter mf, NarrowResult res)>();
            var filters = body.GetComponentsInChildren<MeshFilter>(includeInactive: true);
            var all = new float[otherDiameters.Length + 1];
            all[0] = driverDiameter; Array.Copy(otherDiameters, 0, all, 1, otherDiameters.Length);
            var tyres = new Dictionary<string, (float ti, float so)>(); // by wheel, for its coarser LODs
            foreach (MeshFilter mf in filters)
            {
                Mesh src = mf.sharedMesh;
                if (src == null) continue;
                int lodAt = src.name.IndexOf("_LOD", StringComparison.Ordinal);
                string wheel = lodAt > 0 ? src.name.Substring(0, lodAt) : src.name;
                bool isDriver = LooksLikeWheelset(body, mf, src, driverDiameter);
                float dia = isDriver ? driverDiameter : Array.Find(otherDiameters, d => LooksLikeWheelset(body, mf, src, d));
                if (!isDriver && dia == 0f) continue;
                // Other meshes turning with this wheelset (G-16: wheel centres and counterweights are separate).
                List<MeshFilter> parts = FindCompanions(body, mf, dia, all);
                var key = (src, body.name, Delta, Inside);
                if (!Cache.TryGetValue(key, out NarrowResult res))
                {
                    var input = new List<(Mesh, Matrix4x4)> { (src, BodyFromMesh(body, mf)) };
                    foreach (MeshFilter c in parts) input.Add((c.sharedMesh, BodyFromMesh(body, c)));
                    res = Narrow(input, tyres.TryGetValue(wheel, out var tyre) ? tyre : ((float, float)?)null);
                    Cache[key] = res;
                }
                if (res == null) continue;
                if (!tyres.ContainsKey(wheel)) tyres[wheel] = (res.TyreInner, res.SlabOuter);
                mf.sharedMesh = res.Mesh;
                foreach (MeshFilter c in parts)
                    if (c.sharedMesh != null && res.Parts.TryGetValue(c.sharedMesh, out Mesh narrowed)) { c.sharedMesh = narrowed; companions++; }
                if (isDriver)
                {
                    drivers++;
                    allDrivers.Add((mf, res));
                    if (!IsLowerLod(src.name)) lod0.Add((mf, res));
                }
                else { others++; truckWheels.Add((mf, res)); }
            }
            Loader.Log($"{carIdentifier}: driver dia {driverDiameter:F3}: narrowed {drivers} driver meshes ({lod0.Count} full-detail), {others} pony/trailing meshes, {companions} companion meshes");
            if (dropFrontDriver) FrontDriverRemover.Apply(body, allDrivers, lod0);
            // Everything the wheelset narrowing made (wheels and their parts, "_narrow") stays out of the frame bend.
            var wheelMeshes = new HashSet<Mesh>();
            foreach (MeshFilter mf in filters)
                if (mf != null && mf.sharedMesh != null && mf.sharedMesh.name.EndsWith("_narrow", StringComparison.Ordinal)) wheelMeshes.Add(mf.sharedMesh);
            if (Delta < 0.001f) { FrontDriverRemover.AddWaistSheet(body); return; } // standard gauge (A-17): the wheels were only measured, for the front driver's removal
            if (Inside)
            {
                FrameBender.PullIn(body, carIdentifier, allDrivers, truckWheels, wheelMeshes);
                FrontDriverRemover.AddWaistSheet(body);
                if (lod0.Count > 0) BrakeNarrower.Apply(body, lod0[0].Item2.TyreInner, lod0[0].Item2.SlabOuter);
                return;
            }
            FrameBender.FramePaint framePaint = FrameBender.Apply(body, carIdentifier, allDrivers, truckWheels, wheelMeshes);
            FrameBender.TuckTrucks(body, carIdentifier, allDrivers, truckWheels, wheelMeshes);
            FrontDriverRemover.AddWaistSheet(body);
            OutsideFrameBuilder.Build(body, lod0, framePaint);
            if (lod0.Count > 0) BrakeNarrower.Apply(body, lod0[0].Item2.TyreInner, lod0[0].Item2.SlabOuter);
        }

        private static int LodLevel(string name)
        {
            int i = name.IndexOf("_LOD", StringComparison.Ordinal);
            return i >= 0 && i + 4 < name.Length && char.IsDigit(name[i + 4]) ? name[i + 4] - '0' : 0;
        }

        /// Meshes under the same rotating transform as the wheelset, centred on its axle and within its
        /// diameter, reaching the wheel zone, at the same LOD level.
        private static List<MeshFilter> FindCompanions(Transform body, MeshFilter master, float dia, float[] allDiameters)
        {
            var result = new List<MeshFilter>();
            Transform parent = master.transform.parent;
            if (parent == null || parent == body) return result;
            GetBodyBounds(body, master, out Vector3 mlo, out Vector3 mhi);
            Vector3 mc = (mlo + mhi) / 2f;
            int lod = LodLevel(master.sharedMesh.name);
            foreach (MeshFilter c in parent.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (c == master || c.sharedMesh == null || LodLevel(c.sharedMesh.name) != lod) continue;
                if (Array.Exists(allDiameters, d => LooksLikeWheelset(body, c, c.sharedMesh, d))) continue;
                GetBodyBounds(body, c, out Vector3 lo, out Vector3 hi);
                Vector3 ctr = (lo + hi) / 2f, size = hi - lo;
                if (Mathf.Abs(ctr.y - mc.y) > 0.12f || Mathf.Abs(ctr.z - mc.z) > 0.12f) continue;
                if (size.y > 1.12f * dia || size.z > 1.12f * dia) continue;
                if (Mathf.Max(-lo.x, hi.x) < 0.6f) continue;
                result.Add(c);
            }
            return result;
        }

        internal static void GetBodyBounds(Transform body, MeshFilter mf, out Vector3 lo, out Vector3 hi)
        {
            Bounds b = mf.sharedMesh.bounds;
            Matrix4x4 m = BodyFromMesh(body, mf);
            lo = Vector3.positiveInfinity; hi = Vector3.negativeInfinity;
            for (int i = 0; i < 8; i++)
            {
                Vector3 c = b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                Vector3 p = m.MultiplyPoint3x4(c);
                lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p);
            }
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

        /// Narrows a wheelset: the first mesh is the main one (defines the axle); the rest are companions
        /// turning with it. All are analysed together in axle space.
        private static NarrowResult Narrow(List<(Mesh mesh, Matrix4x4 bodyFromMesh)> input, (float ti, float so)? detailed)
        {
            Mesh src = input[0].mesh;
            try
            {
                int partCount = input.Count;
                var raws = new RawMesh[partCount];
                var offset = new int[partCount + 1];
                for (int p = 0; p < partCount; p++) { raws[p] = RawMesh.Read(input[p].mesh); offset[p + 1] = offset[p] + raws[p].VertexCount; }
                int n = offset[partCount];
                var part = new int[n];
                var local = new Vector3[n];
                var pos = new Vector3[n]; // axle space
                for (int p = 0; p < partCount; p++)
                    for (int i = 0; i < raws[p].VertexCount; i++)
                    {
                        int g = offset[p] + i;
                        part[g] = p; local[g] = raws[p].GetPosition(i); pos[g] = input[p].bodyFromMesh.MultiplyPoint3x4(local[g]);
                    }

                // Axle centre (body space): middle of the main mesh's y/z extents.
                float yMin = float.MaxValue, yMax = float.MinValue, zMin = float.MaxValue, zMax = float.MinValue;
                for (int g = 0; g < offset[1]; g++) { Vector3 p = pos[g]; yMin = Mathf.Min(yMin, p.y); yMax = Mathf.Max(yMax, p.y); zMin = Mathf.Min(zMin, p.z); zMax = Mathf.Max(zMax, p.z); }
                var axleBody = new Vector3(0f, (yMin + yMax) / 2f, (zMin + zMax) / 2f);
                for (int g = 0; g < n; g++) pos[g] -= axleBody;

                var island = new int[n];
                for (int p = 0; p < partCount; p++)
                {
                    var pl = new Vector3[raws[p].VertexCount];
                    Array.Copy(local, offset[p], pl, 0, pl.Length);
                    int[] isl = FindIslands(pl, raws[p].GetTriangles());
                    for (int i = 0; i < isl.Length; i++) island[offset[p] + i] = isl[i] + offset[p];
                }
                RawMesh raw = raws[0];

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
                {
                    // The A-26's LOD3 drivers have too few vertices to tell: the same wheel's detailed mesh does.
                    if (detailed == null) throw new InvalidOperationException("no tyre found");
                    ti = detailed.Value.ti; to = detailed.Value.so - SlabSlackOut;
                }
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
                    else if (s.Sectors >= 34 && s.RMax >= 0.5f * rMax && s.AbsXMax <= slabOuter + 0.06f) k = Kind.Moves; // whole wheel centre
                    else k = Kind.Outboard;
                    kind[kv.Key] = k;
                }

                // Crank pin and counterweight, per side (the sides are quartered, so they differ).
                var sides = new CrankSide[2];
                var cwIsland = new int[] { -1, -1 };
                var pinIsland = new int[] { -1, -1 };
                for (int side = 0; side < 2; side++)
                {
                    var cs = sides[side] = new CrankSide();
                    // Pin: a compact outboard island, the one whose centre is furthest from the axle.
                    int pin = -1;
                    foreach (var kv in stats)
                    {
                        IslandStats st = kv.Value;
                        if (st.SpansBothSides || st.Side != side || kind[kv.Key] != Kind.Outboard || st.Extent > 0.3f * rMax || st.Count < 8) continue;
                        if (pin < 0) { pin = kv.Key; continue; }
                        float d = Mathf.Round(st.Centroid.magnitude * 50f), dp = Mathf.Round(stats[pin].Centroid.magnitude * 50f);
                        if (d > dp || (d == dp && st.AbsXMax > stats[pin].AbsXMax)) pin = kv.Key;
                    }
                    pinIsland[side] = pin;
                    // Counterweight: a crescent (>= 80 degrees, not a spoke) at the rim side, opposite the pin.
                    // It may be a separate outboard piece or cast into the wheel centre (then classified Moves).
                    int cw = -1;
                    foreach (var kv in stats)
                    {
                        IslandStats st = kv.Value;
                        Kind k = kind[kv.Key];
                        if (st.SpansBothSides || st.Side != side || (k != Kind.Outboard && k != Kind.Moves) || kv.Key == pin) continue;
                        if (st.RMax < 0.6f * rMax || st.RMin < 0.15f * rMax || st.Sectors < 8 || st.Sectors > 24 || st.Extent < 0.3f * rMax) continue;
                        if (pin >= 0 && Vector2.Dot(st.Centroid, stats[pin].Centroid) >= 0) continue;
                        if (cw < 0 || st.Count > stats[cw].Count) cw = kv.Key;
                    }
                    cwIsland[side] = cw;
                    if (pin >= 0)
                    {
                        cs.HasPin = true;
                        cs.PinCentre = stats[pin].Centroid;
                        cs.PinBossRadius = Mathf.Clamp((stats[pin].RMax - stats[pin].RMin) / 2f + 0.025f, 0.05f, 0.14f);
                    }
                    if (cw >= 0)
                    {
                        IslandStats st = stats[cw];
                        cs.HasCounterweight = true;
                        cs.CwInnerR = st.RMin; cs.CwOuterR = st.RMax;
                        cs.CwAngle = Mathf.Atan2(st.Centroid.y, st.Centroid.x) * Mathf.Rad2Deg;
                        cs.CwHalfAngle = Mathf.Clamp(st.Sectors * 5f, 30f, 75f);
                        if (!cs.HasPin)
                        {
                            cs.HasPin = true;
                            cs.PinCentre = -st.Centroid.normalized * 0.52f * rMax;
                        }
                        // Keep a cast-in counterweight outboard on the crank instead of moving it in with the wheel.
                        kind[cw] = Kind.Outboard;
                    }
                    cs.CrankOuter = cw >= 0 ? Mathf.Min(stats[cw].AbsXMax, slabOuter + 0.06f) : slabOuter;
                }

                var meshFromBodyPart = new Matrix4x4[partCount];
                for (int p = 0; p < partCount; p++) meshFromBodyPart[p] = input[p].bodyFromMesh.inverse;
                Matrix4x4 meshFromBody = meshFromBodyPart[0];
                var counts = new int[4];
                var moved = (Vector3[])pos.Clone();
                float wheelReach = 0f;
                for (int i = 0; i < n; i++)
                {
                    float x = pos[i].x, sign = Mathf.Sign(x), ax = Mathf.Abs(x);
                    IslandStats s = stats[island[i]];
                    Kind k = kind[island[i]];
                    counts[(int)k]++;
                    float newAx = ax;
                    switch (k)
                    {
                        case Kind.Moves: newAx = ax - Delta; wheelReach = Mathf.Max(wheelReach, newAx); break;
                        case Kind.Welded: newAx = VertexMap(ax, ti, slabOuter); break;
                        case Kind.Outboard:
                            if (s.AbsXMin < outboardLimit)
                            {
                                float t = (ax - s.AbsXMin) / Mathf.Max(1e-5f, s.AbsXMax - s.AbsXMin);
                                newAx = Mathf.Lerp(outboardLimit, s.AbsXMax, t);
                            }
                            break;
                    }
                    if (Inside) newAx = ax < ti - SlabSlackIn ? ax * (ti - SlabSlackIn - Delta) / (ti - SlabSlackIn) : ax - Delta;
                    moved[i].x = sign * newAx;
                    if (newAx != ax)
                        raws[part[i]].SetPosition(i - offset[part[i]], local[i] + meshFromBodyPart[part[i]].MultiplyVector(new Vector3(sign * (newAx - ax), 0f, 0f)));
                }

                var res = new NarrowResult
                {
                    Mesh = raw.ToMesh(src.name + "_narrow"),
                    NewOuterFace = newOuterFace,
                    WheelReach = wheelReach,
                    OutboardLimit = outboardLimit,
                    RMax = rMax,
                    AxleLocal = meshFromBody.MultiplyPoint3x4(axleBody),
                    MeshFromAxle = meshFromBody * Matrix4x4.Translate(axleBody),
                    TyreInner = ti,
                    SlabOuter = slabOuter,
                };

                for (int p = 1; p < partCount; p++) res.Parts[input[p].mesh] = raws[p].ToMesh(input[p].mesh.name + "_narrow");
                res.Sides = sides;
                for (int p = 0; p < partCount; p++)
                {
                    int[] tris = raws[p].GetTriangles();
                    for (int t = 0; t + 2 < tris.Length; t += 3)
                        for (int side = 0; side < 2; side++)
                            if (cwIsland[side] >= 0 && island[tris[t] + offset[p]] == cwIsland[side])
                                for (int c = 0; c < 3; c++) sides[side].CwTriangles.Add(moved[tris[t + c] + offset[p]]);
                }
                for (int side = 0; side < 2; side++)
                    if (sides[side].HasPin) sides[side].PinLocal = res.MeshFromAxle.MultiplyPoint3x4(new Vector3(side == 0 ? -1f : 1f, sides[side].PinCentre.x, sides[side].PinCentre.y));
                int steelIsland = -1;
                foreach (var kv in stats) if (kind[kv.Key] == Kind.Welded && kv.Value.SpansBothSides) { steelIsland = kv.Key; break; }
                int paintSrc = cwIsland[1] >= 0 ? cwIsland[1] : cwIsland[0] >= 0 ? cwIsland[0] : pinIsland[1];
                // Generated parts use the main mesh's materials, so sample UVs only from it.
                int paintVert = FirstVertexOf(island, paintSrc);
                if (paintVert >= offset[1]) paintVert = FirstVertexOf(island, pinIsland[1]);
                if (paintVert >= offset[1]) paintVert = -1;
                int steelVert = FirstVertexOf(island, steelIsland);
                if (steelVert >= offset[1]) steelVert = -1;
                if (paintVert >= 0) { res.PaintUV = raw.GetUV0(paintVert); res.PaintSub = raw.SubMeshOfVertex(paintVert); }
                if (steelVert >= 0) { res.SteelUV = raw.GetUV0(steelVert); res.SteelSub = raw.SubMeshOfVertex(steelVert); }
                else { res.SteelUV = res.PaintUV; res.SteelSub = res.PaintSub; }

                Loader.Log($"{src.name} (+{partCount - 1} parts): {n} verts, {stats.Count} islands, moves {counts[(int)Kind.Moves]}, outboard {counts[(int)Kind.Outboard]}, welded {counts[(int)Kind.Welded]}, fixed {counts[(int)Kind.Fixed]}; " +
                           $"R {rMax:F3}, tyre |x| [{ti:F3},{to:F3}], new outer {newOuterFace:F3}, reach {wheelReach:F3}, limit {outboardLimit:F3}");
                for (int side = 0; side < 2; side++)
                {
                    CrankSide cs = sides[side];
                    Loader.Log($"  {(side == 0 ? "L" : "R")}: pin {(cs.HasPin ? cs.PinCentre.ToString("F2") : "none")} boss {cs.PinBossRadius:F3}; counterweight " +
                               (cs.HasCounterweight ? $"r [{cs.CwInnerR:F2},{cs.CwOuterR:F2}] at {cs.CwAngle:F0}±{cs.CwHalfAngle:F0} deg" : "none (generated)") + $"; crank outer {cs.CrankOuter:F3}");
                }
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
            public float XMin, XMax, RMin, RMax, YMin, YMax, ZMin, ZMax;
            public double SumY, SumZ;
            public int Count;
            public ulong AngleMask; // 10-degree sectors around the axle

            public static IslandStats Empty => new IslandStats
            {
                XMin = float.MaxValue, XMax = float.MinValue, RMin = float.MaxValue, RMax = float.MinValue,
                YMin = float.MaxValue, YMax = float.MinValue, ZMin = float.MaxValue, ZMax = float.MinValue,
            };

            public void Add(Vector3 p, float r)
            {
                XMin = Mathf.Min(XMin, p.x); XMax = Mathf.Max(XMax, p.x);
                RMin = Mathf.Min(RMin, r); RMax = Mathf.Max(RMax, r);
                YMin = Mathf.Min(YMin, p.y); YMax = Mathf.Max(YMax, p.y);
                ZMin = Mathf.Min(ZMin, p.z); ZMax = Mathf.Max(ZMax, p.z);
                SumY += p.y; SumZ += p.z; Count++;
                if (r > 1e-3f)
                {
                    float a = Mathf.Atan2(p.z, p.y) * Mathf.Rad2Deg + 180f;
                    AngleMask |= 1UL << Mathf.Clamp((int)(a / 10f), 0, 35);
                }
            }

            public bool SpansBothSides => XMin < -0.1f && XMax > 0.1f;
            public int Side => XMax > 0 ? 1 : 0;
            public float AbsXMin => SpansBothSides ? 0f : (XMax < 0 ? -XMax : XMin);
            public float AbsXMax => XMax < 0 ? -XMin : Mathf.Max(XMax, -XMin);
            public Vector2 Centroid => new Vector2((float)(SumY / Count), (float)(SumZ / Count));
            public float Extent => Mathf.Max(YMax - YMin, ZMax - ZMin);
            public int Sectors { get { int b = 0; for (ulong m = AngleMask; m != 0; m &= m - 1) b++; return b; } }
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
