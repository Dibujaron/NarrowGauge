using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Narrows a car's trucks (TruckDefinition prefabs: tender and freight-car trucks) to 3 ft.
    ///
    /// A truck has no cranks or counterweights, so one per-vertex map in truck space (x across track,
    /// origin on the centreline) does it:
    ///   |x| >= Split  wheels, side frames, journal boxes, brake shoes  -> move in by Delta (rigid)
    ///   |x| <  Split  axles, bolster, spring plank, brake beams         -> compressed to fit
    /// Split sits just inside the wheel backs (standard back-to-back is 1.346 m), so wheels stay rigid.
    /// The wheels spin about x, so animation does not disturb the map.
    internal static class TruckNarrower
    {
        private const float Split = 0.64f;

        private static readonly Dictionary<string, Mesh> Cache = new Dictionary<string, Mesh>();

        internal static float MapX(float x)
        {
            float a = Mathf.Abs(x);
            float m = a >= Split ? a - WheelsetNarrower.Delta : a * (Split - WheelsetNarrower.Delta) / Split;
            return Mathf.Sign(x) * m;
        }

        public static void Apply(Transform truck, string carIdentifier)
        {
            int narrowed = 0, skipped = 0;
            foreach (MeshFilter mf in truck.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null) continue;
                Matrix4x4 truckFromMesh = truck.worldToLocalMatrix * mf.transform.localToWorldMatrix;
                // The same mesh can sit at different places (mirrored side frames, both axles), so the
                // cache key includes the placement.
                string key = src.GetInstanceID() + ":" + WheelsetNarrower.Delta.ToString("F4") + ":" + MatrixKey(truckFromMesh);
                if (!Cache.TryGetValue(key, out Mesh res))
                {
                    res = Narrow(src, truckFromMesh);
                    Cache[key] = res;
                }
                if (res == null) { skipped++; continue; }
                mf.sharedMesh = res;
                narrowed++;
            }
            int skinned = truck.GetComponentsInChildren<SkinnedMeshRenderer>(includeInactive: true).Length;
            if (Cache.Count <= 64 || skipped > 0 || skinned > 0)
                Loader.Log($"{carIdentifier}: {truck.name}: narrowed {narrowed} truck meshes, {skipped} failed, {skinned} skinned (not handled)");
        }

        private static Mesh Narrow(Mesh src, Matrix4x4 truckFromMesh)
        {
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromTruck = truckFromMesh.inverse;
                float lo = float.MaxValue, hi = float.MinValue;
                for (int v = 0; v < raw.VertexCount; v++)
                {
                    Vector3 p = truckFromMesh.MultiplyPoint3x4(raw.GetPosition(v));
                    lo = Mathf.Min(lo, p.x); hi = Mathf.Max(hi, p.x);
                    p.x = MapX(p.x);
                    raw.SetPosition(v, meshFromTruck.MultiplyPoint3x4(p));
                }
                Loader.Log($"  truck mesh {src.name}: x {lo:F3}..{hi:F3} -> {MapX(lo):F3}..{MapX(hi):F3}");
                return raw.ToMesh(src.name + "_n3");
            }
            catch (Exception ex)
            {
                Loader.LogError($"Truck mesh {src.name}: {ex.Message}");
                return null;
            }
        }

        private static string MatrixKey(Matrix4x4 m)
        {
            var parts = new string[12];
            for (int i = 0; i < 12; i++) parts[i] = Mathf.Round(m[i % 3, i / 3] * 1000f).ToString();
            return string.Join(",", parts);
        }
    }
}
