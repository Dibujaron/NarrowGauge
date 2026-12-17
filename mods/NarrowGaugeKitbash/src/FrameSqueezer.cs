using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Pulls the stock inside frame in behind the moved drivers.
    ///
    /// The narrowed wheels move in by Delta, but the stock frame plates, spring hangers and equalizers sat
    /// just inside the standard-gauge wheel backs, so on most models they ended up outboard of the moved
    /// wheels and showed in front of them (An-17, Cn-25, Pn-20, Dn-46; found 2026-12-16). Per vertex, in body
    /// space, inside the driver zone:
    ///   |x| in [InnerX, tyreInner]          -> compressed into [InnerX, tyreInner - Delta - Gap]
    ///   |x| in [tyreInner, tyreInner+Blend] -> blends back to untouched, so pieces reaching past stay joined
    ///   whole islands inside the old wheel slab [tyreInner, slabOuter] -> moved in by Delta, like the wheels
    ///     (things that sat between the wheels, e.g. the C-25's sand pipe, which the blend left in front of the
    ///     generated frame, in the counterweights' path)
    /// The zone is the drivers' span (first axle - radius to last axle + radius) below the wheel tops, with
    /// ramps in z and y where the map fades out, so frame plates bend in rather than tear at the ends.
    /// Skipped: the wheelsets and their parts (already narrowed), brake meshes ("Brake Rig", "... Brakes") (BrakeNarrower moves the
    /// shoes with the wheels), our generated parts, and skinned meshes.
    internal static class FrameSqueezer
    {
        private const float InnerX = 0.15f;   // nearer the centreline than this nothing moves
        private const float Gap = 0.03f;      // clearance between the squeezed frame and the wheel back
        private const float Blend = 0.10f;    // |x| beyond the old wheel back over which the map fades
        private const float RampZ = 0.35f;
        private const float RampY = 0.20f;
        private const float IslandSlack = 0.02f;
        private const float AboveWheel = 0.15f; // full squeeze this far above the wheel tops (hanger and equalizer posts)

        /// The stock frame's paint, for the generated outside frame: a texel from the frame plate beside the axles.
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
        private static readonly Dictionary<string, Sample> Samples = new Dictionary<string, Sample>();

        private static readonly Dictionary<string, Mesh> Cache = new Dictionary<string, Mesh>();

        internal struct Zone
        {
            public float Z0, Z1, YTop, TyreInner, SlabOuter, Target, AxleY;
        }

        public static FramePaint Apply(Transform body, string label, List<(MeshFilter mf, NarrowResult res)> drivers, HashSet<Mesh> skip)
        {
            if (drivers.Count == 0) return null;
            float z0 = float.MaxValue, z1 = float.MinValue, yTop = float.MinValue, ti = float.MaxValue, so = float.MaxValue, axleY = 0f;
            foreach (var (mf, res) in drivers)
            {
                Vector3 axle = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal));
                z0 = Mathf.Min(z0, axle.z - res.RMax); z1 = Mathf.Max(z1, axle.z + res.RMax);
                yTop = Mathf.Max(yTop, axle.y + res.RMax + AboveWheel);
                axleY += axle.y / drivers.Count;
                ti = Mathf.Min(ti, res.TyreInner);
                so = Mathf.Min(so, res.SlabOuter);
            }
            var zone = new Zone { Z0 = z0, Z1 = z1, YTop = yTop, TyreInner = ti, SlabOuter = so, Target = ti - WheelsetNarrower.Delta - Gap, AxleY = axleY };
            if (zone.Target <= InnerX + 0.05f) { Loader.LogError($"{label}: no room to squeeze the frame (target |x| {zone.Target:F3})"); return null; }
            FramePaint paint = null;
            int bestCount = 0;

            int squeezed = 0, considered = 0;
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || skip.Contains(src) || src.name.StartsWith("NarrowGauge", StringComparison.Ordinal)) continue;
                if (mf.name.StartsWith("NarrowGauge", StringComparison.Ordinal) || UnderBrakeRig(mf.transform, body)) continue;
                Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                if (!Overlaps(src, m, zone)) continue;
                considered++;
                string key = src.GetInstanceID() + ":" + WheelsetNarrower.Delta.ToString("F4") + ":" + Key(m) + ":" + Key(zone);
                if (!Cache.TryGetValue(key, out Mesh res))
                {
                    res = Squeeze(src, m, zone, out Sample sample);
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
                squeezed++;
            }
            Loader.Log($"{label}: frame squeeze z [{z0:F2},{z1:F2}] y < {yTop:F2}, |x| [{InnerX:F2},{ti:F3}] -> [{InnerX:F2},{zone.Target:F3}]: {squeezed} of {considered} meshes changed; frame paint from {paint?.Source ?? "none"} ({bestCount} samples)");
            return paint;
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
            if (hi.z < z.Z0 - RampZ || lo.z > z.Z1 + RampZ || lo.y > z.YTop + RampY) return false;
            float maxAbs = Mathf.Max(Mathf.Abs(lo.x), Mathf.Abs(hi.x));
            float minAbs = lo.x <= 0f && hi.x >= 0f ? 0f : Mathf.Min(Mathf.Abs(lo.x), Mathf.Abs(hi.x));
            return maxAbs > InnerX && minAbs < Mathf.Max(z.TyreInner + Blend, z.SlabOuter + IslandSlack);
        }

        /// The squeezed |x| at full weight.
        private static float MapX(float ax, Zone z)
        {
            if (ax <= InnerX) return ax;
            if (ax <= z.TyreInner) return InnerX + (ax - InnerX) * (z.Target - InnerX) / (z.TyreInner - InnerX);
            float edge = z.TyreInner + Blend;
            if (ax >= edge) return ax;
            return z.Target + (ax - z.TyreInner) * (edge - z.Target) / Blend;
        }

        private static float Weight(Vector3 p, Zone z)
        {
            float wz = p.z < z.Z0 ? 1f - (z.Z0 - p.z) / RampZ : p.z > z.Z1 ? 1f - (p.z - z.Z1) / RampZ : 1f;
            float wy = p.y > z.YTop ? 1f - (p.y - z.YTop) / RampY : 1f;
            return Mathf.Clamp01(wz) * Mathf.Clamp01(wy);
        }

        private static Mesh Squeeze(Mesh src, Matrix4x4 bodyFromMesh, Zone z, out Sample sample)
        {
            sample = null;
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                int n = raw.VertexCount;
                var locals = new Vector3[n];
                for (int v = 0; v < n; v++) locals[v] = raw.GetPosition(v);
                int[] island = WheelsetNarrower.FindIslands(locals, raw.GetTriangles());
                var lo = new Dictionary<int, float>(); var hi = new Dictionary<int, float>();
                for (int v = 0; v < n; v++)
                {
                    float a = Mathf.Abs(bodyFromMesh.MultiplyPoint3x4(locals[v]).x);
                    int k = island[v];
                    lo[k] = lo.TryGetValue(k, out float l) ? Mathf.Min(l, a) : a;
                    hi[k] = hi.TryGetValue(k, out float h) ? Mathf.Max(h, a) : a;
                }
                int moved = 0, shifted = 0;
                for (int v = 0; v < raw.VertexCount; v++)
                {
                    Vector3 local = raw.GetPosition(v);
                    Vector3 p = bodyFromMesh.MultiplyPoint3x4(local);
                    float w = Weight(p, z);
                    if (w <= 0f) continue;
                    float ax = Mathf.Abs(p.x);
                    // Frame plate beside the axles: just inside the old wheel back, at axle height.
                    if (w >= 1f && ax > z.TyreInner - 0.12f && ax < z.TyreInner - 0.005f && Mathf.Abs(p.y - z.AxleY) < 0.2f)
                    {
                        if (sample == null) sample = new Sample { UV = raw.GetUV0(v), Sub = Math.Max(0, raw.SubMeshOfVertex(v)) };
                        sample.Count++;
                    }
                    int isl = island[v];
                    bool inSlab = lo[isl] >= z.TyreInner - IslandSlack && hi[isl] <= z.SlabOuter + IslandSlack;
                    if (inSlab) shifted++;
                    float nx = Mathf.Lerp(ax, inSlab ? ax - WheelsetNarrower.Delta : MapX(ax, z), w);
                    if (Mathf.Abs(nx - ax) < 1e-5f) continue;
                    raw.SetPosition(v, local + meshFromBody.MultiplyVector(new Vector3(Mathf.Sign(p.x) * (nx - ax), 0f, 0f)));
                    moved++;
                }
                if (moved == 0) return null;
                Loader.Log($"  frame {src.name}: {moved} of {raw.VertexCount} verts squeezed ({shifted} in islands inside the old wheel slab, moved with the wheels)");
                return raw.ToMesh(src.name + "_frame");
            }
            catch (Exception ex)
            {
                Loader.LogError($"Frame mesh {src.name}: {ex.Message}");
                return null;
            }
        }

        private static string Key(Matrix4x4 m)
        {
            var parts = new string[12];
            for (int i = 0; i < 12; i++) parts[i] = Mathf.Round(m[i % 3, i / 3] * 1000f).ToString();
            return string.Join(",", parts);
        }

        private static string Key(Zone z) => $"{z.Z0:F2},{z.Z1:F2},{z.YTop:F2},{z.TyreInner:F3},{z.SlabOuter:F3}";
    }
}
