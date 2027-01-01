using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Bends the stock frame out past the narrowed drivers, so it becomes the outside frame.
    ///
    /// The stock frame (plates, pedestals, journal boxes, springs, hangers, equalizers) sits at |x| ~0.44-0.68,
    /// just inside the standard-gauge wheel backs. The narrowed wheels land at ~0.42-0.59, inside that band, so
    /// the frame plates are nearly an outside frame already. Until 0.5.0 they were squeezed in behind the wheels
    /// and a generated outside frame added, which made the engines double-framed (author 2026-12-17). Now, in
    /// body space, inside the drivers' span (the zone, with ramps in z and y as before):
    ///   pieces (connected islands) that stay below 0.5 m above the wheel tops, or lie on one side within the
    ///   frame band:  the frame and what hangs on it
    ///     |x| < cut          -> [InnerX, new wheel back - Gap] (cross ties and what lies between the plates)
    ///     |x| in [cut, ti]   -> [new wheel face + OuterGap, crank hub - CrankGap]   (the outside frame)
    ///     |x| beyond ti      -> blends back to untouched
    ///   pieces reaching higher (firebox, boiler, cab): squeezed in as before.
    /// The cut is the emptiest 5 mm of |x| near the plates' inner face (searched per model). Meshes are sliced
    /// before mapping, along the cut and at the zone's and the wheels' ends in z and y, so long faces bend where
    /// the map changes instead of twisting through the wheels. Faces crossing the cut tear apart where they
    /// overlap a wheel disc (stretchers end behind the wheel) and stretch elsewhere (ties stay joined to the
    /// plates between the wheels).
    /// Skipped: the wheelsets and their parts, brake meshes (BrakeNarrower moves them in with the wheels), our
    /// generated parts, and skinned meshes. tools/frame_sim.py simulates this offline.
    internal static partial class FrameBender
    {
        private const float InnerX = 0.15f;     // nearer the centreline than this nothing moves
        private const float Gap = 0.03f;        // inboard pieces end this far inside the moved wheel back
        private const float OuterGap = 0.012f;  // frame clear of the moved wheel's furthest part (tyre, hub or spokes)
        private const float CrankGap = 0.006f;  // frame clear of the crank hubs (OutboardLimit)
        private const float InBlend = 0.10f;    // squeeze-in: |x| beyond the old wheel back over which the map fades
        private const float RampZ = 0.35f;
        private const float RampY = 0.20f;
        private const float AboveWheel = 0.15f; // full effect this far above the wheel tops (hanger and equalizer posts)
        private const float BodyAbove = 0.50f;  // height above the wheel tops that marks body (firebox, boiler, cab)
        private const float BodyShare = 0.25f;  // a piece with this share of its vertices above that height is body: squeezed in
        private const float DiscMargin = 0.03f;
        // Sand pipes come down from the sand dome to the old rail just ahead of or behind a tread. Their feet go in with
        // the rail (by the narrowing), easing in below SandTop, fully in below SandFull, so the pipe turns in under the
        // frame as on a real outside-frame engine. A sand pipe: one piece rising above the frame band whose lowest point
        // is at rail level (below SandRail), near the old rail, outside every wheel disc and within SandReach of a tread.
        private const float SandRail = 0.20f, SandFull = 0.25f, SandTop = 0.55f, SandReach = 0.40f;
        private const float CutBin = 0.005f;
        private const float Eps = 1e-5f;

        /// The stock frame's paint, for the generated cranks: a texel from the frame plate beside the axles.
        internal sealed class FramePaint
        {
            public Material Material;
            public Vector2 UV;
            public string Source;
        }

        private sealed class Sample
        {
            public int Count, Sub;
            public Vector2 UV;
        }

        internal sealed class Zone
        {
            public float Z0, Z1, YTop, WheelTop, TyreInner, InTarget, Cut, Out0, Out1, OutEnd;
            public float RampZ = FrameBender.RampZ, RampY = FrameBender.RampY;
            public List<Vector2> Trucks = new List<Vector2>(); // z spans of the pony and trailing wheels
            public bool InOnly; // a pony or trailing truck: everything is squeezed in behind the wheels
            public List<Vector3> Discs = new List<Vector3>(); // (axle y, axle z, radius)
            public string Key => $"{Z0:F3},{Z1:F3},{YTop:F3},{TyreInner:F3},{Cut:F4},{Out0:F3},{Out1:F3},{RampZ:F3},{InOnly}";
        }

        private static readonly Dictionary<string, Mesh> Cache = new Dictionary<string, Mesh>();
        private static readonly Dictionary<string, Sample> Samples = new Dictionary<string, Sample>();
        private static readonly Dictionary<string, float> Cuts = new Dictionary<string, float>();

        public static FramePaint Apply(Transform body, string label, List<(MeshFilter mf, NarrowResult res)> drivers, List<(MeshFilter mf, NarrowResult res)> truckWheels, HashSet<Mesh> skip)
        {
            if (drivers.Count == 0) return null;
            var zone = new Zone { Z0 = float.MaxValue, Z1 = float.MinValue, WheelTop = float.MinValue, TyreInner = float.MaxValue };
            float faceMax = float.MinValue, hubMin = float.MaxValue;
            foreach (var (mf, res) in drivers)
            {
                Vector3 axle = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal));
                zone.Z0 = Mathf.Min(zone.Z0, axle.z - res.RMax); zone.Z1 = Mathf.Max(zone.Z1, axle.z + res.RMax);
                zone.WheelTop = Mathf.Max(zone.WheelTop, axle.y + res.RMax);
                zone.TyreInner = Mathf.Min(zone.TyreInner, res.TyreInner);
                faceMax = Mathf.Max(faceMax, Mathf.Max(res.NewOuterFace, res.WheelReach)); // hubs stand up to 35 mm proud of the tyre (K-35, D-46)
                hubMin = Mathf.Min(hubMin, res.OutboardLimit);
                if (!zone.Discs.Exists(d => Mathf.Abs(d.y - axle.z) < 0.05f)) zone.Discs.Add(new Vector3(axle.y, axle.z, res.RMax));
            }
            foreach (var (mf, res) in truckWheels)
            {
                float z = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal)).z;
                zone.Trucks.Add(new Vector2(z - res.RMax, z + res.RMax));
            }
            zone.YTop = zone.WheelTop + AboveWheel;
            zone.InTarget = zone.TyreInner - WheelsetNarrower.Delta - Gap;
            zone.Out0 = faceMax + OuterGap;
            zone.Out1 = hubMin - CrankGap;
            zone.OutEnd = Mathf.Max(zone.TyreInner + 0.10f, zone.Out1 + 0.06f);
            if (zone.InTarget <= InnerX + 0.05f || zone.Out1 < zone.Out0 + 0.04f)
            {
                Loader.LogError($"{label}: no room to bend the frame (inner {zone.InTarget:F3}, outer [{zone.Out0:F3},{zone.Out1:F3}])");
                return null;
            }

            var candidates = new List<(MeshFilter mf, Matrix4x4 m)>();
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || skip.Contains(src) || src.name.StartsWith("NarrowGauge", StringComparison.Ordinal)) continue;
                if (mf.name.StartsWith("NarrowGauge", StringComparison.Ordinal) || UnderBrakeRig(mf.transform, body)) continue;
                Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                if (Overlaps(src, m, zone)) candidates.Add((mf, m));
            }

            string cutKey = label + ":" + body.name + ":" + WheelsetNarrower.Delta.ToString("F4");
            if (!Cuts.TryGetValue(cutKey, out float cut)) Cuts[cutKey] = cut = FindCut(candidates, zone);
            zone.Cut = cut;

            FramePaint paint = null;
            int bestCount = 0, changed = 0;
            foreach (var (mf, m) in candidates)
            {
                Mesh src = mf.sharedMesh;
                string key = src.GetInstanceID() + ":" + WheelsetNarrower.Delta.ToString("F4") + ":" + Key(m) + ":" + zone.Key;
                if (!Cache.TryGetValue(key, out Mesh res))
                {
                    res = Bend(src, m, zone, out Sample sample);
                    Cache[key] = res;
                    Samples[key] = sample;
                }
                if (Samples.TryGetValue(key, out Sample smp) && smp != null && smp.Count > bestCount)
                {
                    var r = mf.GetComponent<MeshRenderer>();
                    Material[] mats = r == null ? new Material[0] : r.sharedMaterials;
                    if (mats.Length > 0)
                    {
                        bestCount = smp.Count;
                        paint = new FramePaint { Material = mats[Mathf.Clamp(smp.Sub, 0, mats.Length - 1)], UV = smp.UV, Source = src.name };
                    }
                }
                if (res == null) continue;
                mf.sharedMesh = res;
                changed++;
            }
            Loader.Log($"{label}: frame bend z [{zone.Z0:F2},{zone.Z1:F2}] y < {zone.YTop:F2}, {zone.Discs.Count} axles; cut |x| {zone.Cut:F3} (old wheel back {zone.TyreInner:F3}); " +
                       $"inside -> [{InnerX:F2},{zone.InTarget:F3}], frame -> [{zone.Out0:F3},{zone.Out1:F3}]: {changed} of {candidates.Count} meshes changed; frame paint from {paint?.Source ?? "none"} ({bestCount} samples)");
            return paint;
        }

        private const float TruckAbove = 0.05f, TruckRampZ = 0.25f, TruckRampY = 0.15f, TruckJoin = 0.60f;

        /// Pony and trailing trucks. Their frames, axle boxes and springs sit inside the wheels, at |x| up to ~0.65, just
        /// where the narrowed wheels land, so within a truck's wheels everything is squeezed in behind them (author,
        /// 2026-12-30: until then the wheels went in and the truck frame stayed, cutting through them). Runs after Apply;
        /// the ramp stops short of the drivers, whose frame has gone out.
        public static void TuckTrucks(Transform body, string label, List<(MeshFilter mf, NarrowResult res)> drivers, List<(MeshFilter mf, NarrowResult res)> wheels, HashSet<Mesh> skip)
        {
            float d0 = float.MaxValue, d1 = float.MinValue;
            foreach (var (mf, res) in drivers)
            {
                float z = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal)).z;
                d0 = Mathf.Min(d0, z - res.RMax); d1 = Mathf.Max(d1, z + res.RMax);
            }
            var axles = new List<(Vector3 disc, float tyreInner)>();
            foreach (var (mf, res) in wheels)
            {
                Vector3 a = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal));
                int same = axles.FindIndex(x => Mathf.Abs(x.disc.y - a.z) < 0.05f);
                if (same < 0) axles.Add((new Vector3(a.y, a.z, res.RMax), res.TyreInner));
                else axles[same] = (new Vector3(axles[same].disc.x, axles[same].disc.y, Mathf.Max(axles[same].disc.z, res.RMax)), Mathf.Min(axles[same].tyreInner, res.TyreInner));
            }
            axles.Sort((a, b) => a.disc.y.CompareTo(b.disc.y));
            for (int i = 0; i < axles.Count;)
            {
                var zone = new Zone { InOnly = true, Z0 = float.MaxValue, Z1 = float.MinValue, WheelTop = float.MinValue, TyreInner = float.MaxValue, RampY = TruckRampY };
                do
                {
                    Vector3 d = axles[i].disc;
                    zone.Discs.Add(d);
                    zone.Z0 = Mathf.Min(zone.Z0, d.y - d.z); zone.Z1 = Mathf.Max(zone.Z1, d.y + d.z);
                    zone.WheelTop = Mathf.Max(zone.WheelTop, d.x + d.z);
                    zone.TyreInner = Mathf.Min(zone.TyreInner, axles[i].tyreInner);
                    i++;
                } while (i < axles.Count && axles[i].disc.y - axles[i].disc.z - zone.Z1 < TruckJoin && !(zone.Z1 < d1 && axles[i].disc.y > d0));
                float room = zone.Z0 >= d1 ? zone.Z0 - d1 : zone.Z1 <= d0 ? d0 - zone.Z1 : 0f;
                zone.RampZ = drivers.Count == 0 ? TruckRampZ : Mathf.Clamp(room, 0.02f, TruckRampZ);
                zone.YTop = zone.WheelTop + TruckAbove;
                zone.InTarget = zone.TyreInner - WheelsetNarrower.Delta - Gap;
                zone.Cut = zone.TyreInner; // where the map turns, so faces are split there
                zone.OutEnd = zone.TyreInner + InBlend;
                int seen = 0, changed = 0;
                foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                {
                    Mesh src = mf.sharedMesh;
                    if (src == null || skip.Contains(src) || src.name.StartsWith("NarrowGauge", StringComparison.Ordinal)) continue;
                    if (mf.name.StartsWith("NarrowGauge", StringComparison.Ordinal) || UnderBrakeRig(mf.transform, body)) continue;
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                    if (!Overlaps(src, m, zone)) continue;
                    seen++;
                    string key = src.GetInstanceID() + ":" + WheelsetNarrower.Delta.ToString("F4") + ":" + Key(m) + ":" + zone.Key;
                    if (!Cache.TryGetValue(key, out Mesh res)) Cache[key] = res = Bend(src, m, zone, out _);
                    if (res == null) continue;
                    mf.sharedMesh = res;
                    changed++;
                }
                Loader.Log($"{label}: truck tuck z [{zone.Z0:F2},{zone.Z1:F2}] ramp {zone.RampZ:F2}, {zone.Discs.Count} axles; |x| < {zone.TyreInner:F3} -> < {zone.InTarget:F3}: {changed} of {seen} meshes changed");
            }
        }

        /// The emptiest 5 mm of |x| (fewest vertices in the zone) between 0.29 and 0.21 m inside the old wheel
        /// back, nearest 0.25 m on a tie: the gap between the plates' inner face and what lies between them.
        private static float FindCut(List<(MeshFilter mf, Matrix4x4 m)> candidates, Zone z)
        {
            float lo = z.TyreInner - 0.29f;
            int bins = Mathf.RoundToInt(0.08f / CutBin);
            var count = new int[bins];
            var seen = new HashSet<string>();
            foreach (var (mf, m) in candidates)
            {
                if (!seen.Add(mf.sharedMesh.GetInstanceID() + ":" + Key(m))) continue;
                try
                {
                    RawMesh raw = RawMesh.Read(mf.sharedMesh);
                    for (int v = 0; v < raw.VertexCount; v++)
                    {
                        Vector3 p = m.MultiplyPoint3x4(raw.GetPosition(v));
                        if (Weight(p, z) <= 0f) continue;
                        int b = Mathf.FloorToInt((Mathf.Abs(p.x) - lo) / CutBin);
                        if (b >= 0 && b < bins) count[b]++;
                    }
                }
                catch (Exception ex) { Loader.LogError($"Frame mesh {mf.sharedMesh.name}: {ex.Message}"); }
            }
            int best = 0;
            float prefer = z.TyreInner - 0.25f;
            for (int b = 1; b < bins; b++)
            {
                float cb = lo + (b + 0.5f) * CutBin, cBest = lo + (best + 0.5f) * CutBin;
                if (count[b] < count[best] || (count[b] == count[best] && Mathf.Abs(cb - prefer) < Mathf.Abs(cBest - prefer))) best = b;
            }
            return lo + (best + 0.5f) * CutBin;
        }

        private static bool UnderBrakeRig(Transform t, Transform body)
        {
            for (; t != null && t != body; t = t.parent)
                if (BrakeNarrower.IsBrakeNode(t.name)) return true;
            return false;
        }

        private static bool Overlaps(Mesh mesh, Matrix4x4 m, Zone z)
        {
            Bounds b = mesh.bounds;
            Vector3 lo = Vector3.positiveInfinity, hi = Vector3.negativeInfinity;
            for (int i = 0; i < 8; i++)
            {
                Vector3 c = b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                Vector3 p = m.MultiplyPoint3x4(c);
                lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p);
            }
            if (hi.z < z.Z0 - z.RampZ || lo.z > z.Z1 + z.RampZ || lo.y > z.YTop + z.RampY) return false;
            float maxAbs = Mathf.Max(Mathf.Abs(lo.x), Mathf.Abs(hi.x));
            float minAbs = lo.x <= 0f && hi.x >= 0f ? 0f : Mathf.Min(Mathf.Abs(lo.x), Mathf.Abs(hi.x));
            return maxAbs > InnerX && minAbs < Mathf.Max(z.TyreInner + InBlend, z.OutEnd);
        }

        private static float Weight(Vector3 p, Zone z)
        {
            float wz = p.z < z.Z0 ? 1f - (z.Z0 - p.z) / z.RampZ : p.z > z.Z1 ? 1f - (p.z - z.Z1) / z.RampZ : 1f;
            float wy = p.y > z.YTop ? 1f - (p.y - z.YTop) / z.RampY : 1f;
            return Mathf.Clamp01(wz) * Mathf.Clamp01(wy);
        }

        /// Squeezed in (pieces reaching above the wheel tops): as before 0.5.0's bend.
        private static float MapIn(float ax, Zone z)
        {
            if (ax <= InnerX) return ax;
            if (ax <= z.TyreInner) return InnerX + (ax - InnerX) * (z.InTarget - InnerX) / (z.TyreInner - InnerX);
            float edge = z.TyreInner + InBlend;
            if (ax >= edge) return ax;
            return z.InTarget + (ax - z.TyreInner) * (edge - z.InTarget) / InBlend;
        }

        /// Inside the cut: between the plates.
        private static float MapInner(float ax, Zone z)
        {
            if (ax <= InnerX) return ax;
            return InnerX + (Mathf.Min(ax, z.Cut) - InnerX) * (z.InTarget - InnerX) / (z.Cut - InnerX);
        }

        /// From the cut out: the frame band, then back to untouched.
        private static float MapOuter(float ax, Zone z)
        {
            ax = Mathf.Max(ax, z.Cut);
            if (ax <= z.TyreInner) return z.Out0 + (ax - z.Cut) * (z.Out1 - z.Out0) / (z.TyreInner - z.Cut);
            if (ax >= z.OutEnd) return ax;
            return z.Out1 + (ax - z.TyreInner) * (z.OutEnd - z.Out1) / (z.OutEnd - z.TyreInner);
        }

        private static Mesh Bend(Mesh src, Matrix4x4 bodyFromMesh, Zone z, out Sample sample)
        {
            sample = null;
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                int n0 = raw.VertexCount;
                var local = new Vector3[n0];
                var pos = new List<Vector3>(n0 + n0 / 4);
                for (int v = 0; v < n0; v++) { local[v] = raw.GetPosition(v); pos.Add(bodyFromMesh.MultiplyPoint3x4(local[v])); }

                // Paint sample: the frame plate beside the axles, just inside the old wheel back, at axle height.
                float axleY = 0f;
                foreach (Vector3 d in z.Discs) axleY += d.x / z.Discs.Count;
                for (int v = 0; v < n0; v++)
                {
                    Vector3 p = pos[v];
                    float ax = Mathf.Abs(p.x);
                    if (Weight(p, z) >= 1f && ax > z.TyreInner - 0.12f && ax < z.TyreInner - 0.005f && Mathf.Abs(p.y - axleY) < 0.2f)
                    {
                        if (sample == null) sample = new Sample { UV = raw.GetUV0(v), Sub = Math.Max(0, raw.SubMeshOfVertex(v)) };
                        sample.Count++;
                    }
                }

                // Islands on the stock mesh. A piece bends out unless a quarter or more of it lies well above the
                // wheel tops (firebox, boiler, cab: squeezed in) and it is not a one-sided piece within the frame band.
                // The bar is not the wheel tops themselves: the G-24's left frame plate is welded into a structure
                // spanning both sides up to 0.28 m above them, and its springs and hangers rise above them too. And it
                // is a share, not the top: the D-46's frame plates are welded to cross members and firebox supports
                // that reach 0.67 m above the wheel tops, and squeezing that whole piece in left it in the wheels.
                int[] isl = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                float bar = z.WheelTop + BodyAbove;
                var stats = new Dictionary<int, (int n, int high, float xMin, float xMax)>();
                for (int v = 0; v < n0; v++)
                {
                    Vector3 p = pos[v];
                    int h = p.y >= bar ? 1 : 0;
                    stats[isl[v]] = stats.TryGetValue(isl[v], out var st) ? (st.n + 1, st.high + h, Mathf.Min(st.xMin, p.x), Mathf.Max(st.xMax, p.x)) : (1, h, p.x, p.x);
                }
                var low = new Dictionary<int, Vector3>();
                var top = new Dictionary<int, float>();
                for (int v = 0; v < n0; v++)
                {
                    Vector3 p = pos[v];
                    if (!low.TryGetValue(isl[v], out Vector3 lp) || p.y < lp.y) low[isl[v]] = p;
                    if (!top.TryGetValue(isl[v], out float tp) || p.y > tp) top[isl[v]] = p.y;
                }
                var sand = new HashSet<int>();
                foreach (var kv in low)
                {
                    Vector3 b = kv.Value;
                    float ab = Mathf.Abs(b.x);
                    if (z.InOnly || b.y > SandRail || top[kv.Key] < z.YTop || ab < z.TyreInner - 0.03f || ab > z.TyreInner + 0.25f) continue;
                    bool clear = true; float reach = float.MaxValue;
                    foreach (Vector3 d in z.Discs)
                    {
                        float dy = b.y - d.x, dz = b.z - d.y;
                        if (dy * dy + dz * dz <= (d.z + DiscMargin) * (d.z + DiscMargin)) clear = false;
                        reach = Mathf.Min(reach, Mathf.Abs(dz) - d.z);
                    }
                    if (clear && reach <= SandReach) sand.Add(kv.Key);
                }
                var bendsOut = new Dictionary<int, bool>();
                foreach (var kv in stats)
                {
                    var (n, high, xMin, xMax) = kv.Value;
                    bool oneSide = xMin > 0f || xMax < 0f;
                    float aMin = oneSide ? Mathf.Min(Mathf.Abs(xMin), Mathf.Abs(xMax)) : 0f, aMax = Mathf.Max(Mathf.Abs(xMin), Mathf.Abs(xMax));
                    bendsOut[kv.Key] = !z.InOnly && (high < BodyShare * n || (oneSide && aMin >= z.Cut - 0.005f && aMax <= z.TyreInner + InBlend));
                }
                var island = new List<int>(isl);
                var onCut = new List<bool>(new bool[n0]);
                var recipes = new List<(int a, int b, float t)>();

                List<int>[] tris = raw.GetSubMeshTriangles();
                foreach (Vector3 d in z.Discs)
                {
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.z - (d.y - d.z), false);
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.z - (d.y + d.z), false);
                }
                foreach (float zp in new[] { z.Z0 - z.RampZ, z.Z0, z.Z1, z.Z1 + z.RampZ })
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.z - zp, false);
                foreach (float yp in new[] { z.YTop, z.YTop + z.RampY })
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.y - yp, false);
                Split(tris, pos, island, onCut, recipes, n0, z, p => p.x - z.Cut, true);
                Split(tris, pos, island, onCut, recipes, n0, z, p => -p.x - z.Cut, true);

                // Tear: an inner face (centroid inside the cut) touching the cut and overlapping a wheel disc gets its
                // own copies of the cut vertices, which stay inside; the outer faces keep the originals, which go out.
                var weight = new List<float>(pos.Count);
                // A piece wholly outside the drivers that reaches a pony or trailing wheel is the truck's, not the frame's
                // (the P-18's pony truck is within the ramp): bent out, it would land in that wheel. TuckTrucks moves it.
                var zSpan = new Dictionary<int, Vector2>();
                for (int v = 0; v < n0; v++)
                    zSpan[isl[v]] = zSpan.TryGetValue(isl[v], out Vector2 s) ? new Vector2(Mathf.Min(s.x, pos[v].z), Mathf.Max(s.y, pos[v].z)) : new Vector2(pos[v].z, pos[v].z);
                var ofTruck = new HashSet<int>();
                foreach (var kv in zSpan)
                    if ((kv.Value.x > z.Z1 || kv.Value.y < z.Z0) && z.Trucks.Exists(t => kv.Value.x < t.y && kv.Value.y > t.x)) ofTruck.Add(kv.Key);
                for (int v = 0; v < pos.Count; v++) weight.Add(ofTruck.Contains(island[v]) ? 0f : Weight(pos[v], z));
                var forceIn = new List<bool>(new bool[pos.Count]);
                var dup = new Dictionary<int, int>();
                int torn = 0;
                foreach (List<int> list in tris)
                {
                    if (list == null) continue;
                    for (int i = 0; i + 2 < list.Count; i += 3)
                    {
                        int a = list[i], b = list[i + 1], c = list[i + 2];
                        if (!onCut[a] && !onCut[b] && !onCut[c]) continue;
                        Vector3 pa = pos[a], pb = pos[b], pc = pos[c];
                        if (Mathf.Abs((pa.x + pb.x + pc.x) / 3f) >= z.Cut) continue;
                        if (Mathf.Min(weight[a], Mathf.Min(weight[b], weight[c])) < 1f || !OverlapsDisc(pa, pb, pc, z)) continue;
                        torn++;
                        for (int k = 0; k < 3; k++)
                        {
                            int v = list[i + k];
                            if (!onCut[v]) continue;
                            if (!dup.TryGetValue(v, out int copy))
                            {
                                copy = pos.Count;
                                dup[v] = copy;
                                recipes.Add((v, v, 0f));
                                pos.Add(pos[v]); island.Add(island[v]); onCut.Add(true); weight.Add(weight[v]); forceIn.Add(true);
                            }
                            list[i + k] = copy;
                        }
                    }
                }

                raw.AppendVertices(recipes);
                Vector3 lo = Vector3.positiveInfinity, hi = Vector3.negativeInfinity;
                int moved = 0;
                for (int v = 0; v < pos.Count; v++)
                {
                    Vector3 p = pos[v];
                    float ax = Mathf.Abs(p.x), w = weight[v], nx = ax;
                    if (w > 0f)
                    {
                        bool bendOut = bendsOut[island[v]];
                        float target = !bendOut ? MapIn(ax, z) : (!forceIn[v] && (onCut[v] || ax >= z.Cut)) ? MapOuter(ax, z) : MapInner(ax, z);
                        nx = Mathf.Lerp(ax, target, w);
                    }
                    if (p.y < SandTop && sand.Contains(island[v]))
                    {
                        float t = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((SandTop - p.y) / (SandTop - SandFull)));
                        nx = Mathf.Lerp(nx, ax - WheelsetNarrower.Delta, t);
                    }
                    Vector3 l = v < n0 ? local[v] : meshFromBody.MultiplyPoint3x4(p);
                    if (Mathf.Abs(nx - ax) >= 1e-5f)
                    {
                        l += meshFromBody.MultiplyVector(new Vector3(Mathf.Sign(p.x) * (nx - ax), 0f, 0f));
                        moved++;
                    }
                    if (v >= n0 || Mathf.Abs(nx - ax) >= 1e-5f) raw.SetPosition(v, l);
                    lo = Vector3.Min(lo, l); hi = Vector3.Max(hi, l);
                }
                if (moved == 0 && recipes.Count == 0) return null;
                raw.SetSubMeshTriangles(tris);
                var bounds = new Bounds((lo + hi) / 2f, hi - lo);
                Loader.Log($"  frame {src.name}: {moved} of {pos.Count} verts moved ({pos.Count - n0} added by slicing, {torn} faces torn at wheels" + (sand.Count > 0 ? $", {sand.Count} sand pipes" : "") + ")");
                return raw.ToMesh(src.name + "_frame", bounds: bounds);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Frame mesh {src.name}: {ex}");
                return null;
            }
        }

        private static bool OverlapsDisc(Vector3 a, Vector3 b, Vector3 c, Zone z)
        {
            float y0 = Mathf.Min(a.y, Mathf.Min(b.y, c.y)), y1 = Mathf.Max(a.y, Mathf.Max(b.y, c.y));
            float z0 = Mathf.Min(a.z, Mathf.Min(b.z, c.z)), z1 = Mathf.Max(a.z, Mathf.Max(b.z, c.z));
            foreach (Vector3 d in z.Discs)
            {
                float dy = Mathf.Max(0f, Mathf.Max(y0 - d.x, d.x - y1)), dz = Mathf.Max(0f, Mathf.Max(z0 - d.y, d.y - z1));
                float r = d.z + DiscMargin;
                if (dy * dy + dz * dz < r * r) return true;
            }
            return false;
        }

        /// Splits every triangle near the zone that crosses the plane dist(p) = 0. New vertices on an edge are
        /// shared by the triangles on both sides (cached per edge), so the mesh stays joined.
        internal static void Split(List<int>[] tris, List<Vector3> pos, List<int> island, List<bool> onCut, List<(int a, int b, float t)> recipes,
                                  int n0, Zone z, Func<Vector3, float> dist, bool cutPlane)
        {
            var cache = new Dictionary<long, int>();
            var d = new Dictionary<int, float>();
            float D(int v) { if (!d.TryGetValue(v, out float x)) d[v] = x = dist(pos[v]); return x; }
            int S(float x) => x > Eps ? 1 : x < -Eps ? -1 : 0;
            int Cut(int i, int j)
            {
                int a = Math.Min(i, j), b = Math.Max(i, j);
                long key = ((long)a << 32) | (uint)b;
                if (cache.TryGetValue(key, out int v)) return v;
                float da = D(a), db = D(b);
                float t = da / (da - db);
                v = pos.Count;
                pos.Add(Vector3.LerpUnclamped(pos[a], pos[b], t));
                island.Add(island[a]);
                onCut.Add(cutPlane);
                recipes.Add((a, b, t));
                d[v] = 0f;
                cache[key] = v;
                return v;
            }
            float zLo = z.Z0 - z.RampZ - 0.01f, zHi = z.Z1 + z.RampZ + 0.01f, yHi = z.YTop + z.RampY + 0.01f;
            for (int s = 0; s < tris.Length; s++)
            {
                List<int> list = tris[s];
                if (list == null) continue;
                var output = new List<int>(list.Count + 64);
                for (int i = 0; i + 2 < list.Count; i += 3)
                {
                    int a = list[i], b = list[i + 1], c = list[i + 2];
                    Vector3 pa = pos[a], pb = pos[b], pc = pos[c];
                    bool near = Mathf.Max(pa.z, Mathf.Max(pb.z, pc.z)) >= zLo && Mathf.Min(pa.z, Mathf.Min(pb.z, pc.z)) <= zHi
                                && Mathf.Min(pa.y, Mathf.Min(pb.y, pc.y)) <= yHi;
                    int sa = near ? S(D(a)) : 0, sb = near ? S(D(b)) : 0, sc = near ? S(D(c)) : 0;
                    bool pos1 = sa > 0 || sb > 0 || sc > 0, neg1 = sa < 0 || sb < 0 || sc < 0;
                    if (!(pos1 && neg1)) { output.Add(a); output.Add(b); output.Add(c); continue; }
                    int[] v3 = { a, b, c };
                    int[] s3 = { sa, sb, sc };
                    int zero = Array.IndexOf(s3, 0);
                    if (zero >= 0)
                    {
                        int v0 = v3[zero], v1 = v3[(zero + 1) % 3], v2 = v3[(zero + 2) % 3];
                        int m = Cut(v1, v2);
                        output.Add(v0); output.Add(v1); output.Add(m);
                        output.Add(v0); output.Add(m); output.Add(v2);
                    }
                    else
                    {
                        int r = 0;
                        for (; r < 3; r++) if (s3[r] != s3[(r + 1) % 3] && s3[r] != s3[(r + 2) % 3]) break;
                        int v0 = v3[r], v1 = v3[(r + 1) % 3], v2 = v3[(r + 2) % 3];
                        int p = Cut(v0, v1), q = Cut(v2, v0);
                        output.Add(v0); output.Add(p); output.Add(q);
                        output.Add(p); output.Add(v1); output.Add(v2);
                        output.Add(p); output.Add(v2); output.Add(q);
                    }
                }
                tris[s] = output;
            }
        }

        private static string Key(Matrix4x4 m)
        {
            var parts = new string[12];
            for (int i = 0; i < 12; i++) parts[i] = Mathf.Round(m[i % 3, i / 3] * 1000f).ToString();
            return string.Join(",", parts);
        }
    }
}
