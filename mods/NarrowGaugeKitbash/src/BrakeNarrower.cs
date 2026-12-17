using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Moves brake shoes (and the beams between them) in with the wheels. Only meshes under a brake transform
    /// are touched: "Brake Rig..." on most models, "... Brakes" on the L-27 ("Rear Brakes", "Front Brakes"). Per island, in body space:
    ///   entirely within the old wheel slab        -> move in by Delta
    ///   spans both sides, stays within the slab   -> continuous map (like the axle)
    ///   starts in the slab, reaches outboard      -> move in by Delta (K-35 hangers at |x| 0.83-0.89 stood loose
    ///                                                outside the generated frame, in the counterweights' path)
    ///   anything else (rigging inboard, levers)   -> untouched
    internal static class BrakeNarrower
    {
        private const float Slack = 0.02f;
        private static readonly Dictionary<(Mesh, float), Mesh> Cache = new Dictionary<(Mesh, float), Mesh>();

        internal static bool IsBrakeNode(string name) =>
            name.StartsWith("Brake Rig", StringComparison.OrdinalIgnoreCase) || name.EndsWith("Brakes", StringComparison.OrdinalIgnoreCase);

        public static void Apply(Transform body, float tyreInner, float slabOuter)
        {
            int replaced = 0;
            foreach (Transform t in body.GetComponentsInChildren<Transform>(includeInactive: true))
            {
                if (!IsBrakeNode(t.name)) continue;
                foreach (MeshFilter mf in t.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                {
                    Mesh src = mf.sharedMesh;
                    if (src == null || src.vertexCount == 0) continue;
                    if (!Cache.TryGetValue((src, WheelsetNarrower.Delta), out Mesh narrowed))
                    {
                        narrowed = Narrow(src, WheelsetNarrower.BodyFromMesh(body, mf), tyreInner, slabOuter);
                        Cache[(src, WheelsetNarrower.Delta)] = narrowed;
                    }
                    if (narrowed == null) continue;
                    mf.sharedMesh = narrowed;
                    replaced++;
                }
            }
            Loader.Log($"Brakes: narrowed {replaced} meshes (slab |x| [{tyreInner:F3},{slabOuter:F3}])");
        }

        private static Mesh Narrow(Mesh src, Matrix4x4 bodyFromMesh, float ti, float so)
        {
            try
            {
                RawMesh raw = RawMesh.Read(src);
                int n = raw.VertexCount;
                var local = new Vector3[n]; var pos = new Vector3[n];
                for (int i = 0; i < n; i++) { local[i] = raw.GetPosition(i); pos[i] = bodyFromMesh.MultiplyPoint3x4(local[i]); }
                int[] island = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                var lo = new Dictionary<int, float>(); var hi = new Dictionary<int, float>(); var both = new Dictionary<int, (bool neg, bool pos)>();
                for (int i = 0; i < n; i++)
                {
                    int k = island[i]; float ax = Mathf.Abs(pos[i].x);
                    lo[k] = lo.TryGetValue(k, out float a) ? Mathf.Min(a, ax) : ax;
                    hi[k] = hi.TryGetValue(k, out float b) ? Mathf.Max(b, ax) : ax;
                    both.TryGetValue(k, out var s);
                    both[k] = (s.neg || pos[i].x < -0.1f, s.pos || pos[i].x > 0.1f);
                }
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                int moved = 0, mapped = 0;
                for (int i = 0; i < n; i++)
                {
                    int k = island[i];
                    bool spans = both[k].neg && both[k].pos;
                    if (hi[k] > so + Slack && (spans || lo[k] < ti - Slack || lo[k] > so + Slack)) continue;
                    float ax = Mathf.Abs(pos[i].x), newAx;
                    if (spans) { newAx = WheelsetNarrower.VertexMap(ax, ti, so); mapped++; }
                    else if (lo[k] >= ti - Slack) { newAx = ax - WheelsetNarrower.Delta; moved++; }
                    else continue;
                    raw.SetPosition(i, local[i] + meshFromBody.MultiplyVector(new Vector3(Mathf.Sign(pos[i].x) * (newAx - ax), 0f, 0f)));
                }
                if (moved + mapped == 0) return null;
                Loader.Log($"  {src.name}: {n} verts, moved {moved}, mapped {mapped}");
                return raw.ToMesh(src.name + "_narrow");
            }
            catch (Exception ex)
            {
                Loader.LogError($"{src.name}: could not narrow brake: {ex}");
                return null;
            }
        }
    }
}
