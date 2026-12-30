using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Inside frames: the engine keeps its stock arrangement, only narrower. The stock frame is squeezed in behind the
    /// moved wheels, and everything outboard of them (rods, crossheads, guides, valve gear, cylinders, steam chests) moves
    /// in by the same Delta as the wheels, so the crank pins stay in their rods. No outside frame and no generated cranks.
    ///
    /// One continuous map in body space:
    ///   |x| below the old wheel back   squeezed to [.., new wheel back - Gap], along the drivers and the truck wheels
    ///   |x| beyond it                  in by Delta, from the rearmost driver to the front of the cylinders
    /// Both fade out above the valve gear (YTop to YTop + RampY), so running boards, boiler and cab stay as they are, and
    /// past their ends in z. The outboard shift stops at the cylinders so the pilot deck and beam keep their width.
    internal static partial class FrameBender
    {
        private const float PullRampZ = 0.25f, PullEndZ = 0.12f, PullBlend = 0.10f;
        private static readonly Dictionary<string, float> CylinderFronts = new Dictionary<string, float>();

        public static void PullIn(Transform body, string label, List<(MeshFilter mf, NarrowResult res)> drivers, List<(MeshFilter mf, NarrowResult res)> truckWheels, HashSet<Mesh> skip)
        {
            if (drivers.Count == 0) return;
            float d0 = float.MaxValue, d1 = float.MinValue, front = float.MinValue, wheelTop = float.MinValue, ti = float.MaxValue;
            foreach (var (mf, res) in drivers)
            {
                Vector3 a = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal));
                d0 = Mathf.Min(d0, a.z - res.RMax); d1 = Mathf.Max(d1, a.z + res.RMax);
                front = Mathf.Max(front, a.z);
                wheelTop = Mathf.Max(wheelTop, a.y + res.RMax);
                ti = Mathf.Min(ti, res.TyreInner);
            }
            var meshes = new List<(MeshFilter mf, Matrix4x4 m)>();
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || src.vertexCount == 0 || skip.Contains(src) || UnderBrakeRig(mf.transform, body)) continue;
                meshes.Add((mf, WheelsetNarrower.BodyFromMesh(body, mf)));
            }
            float yTop = wheelTop + AboveWheel;
            string key = label + ":" + body.name;
            if (!CylinderFronts.TryGetValue(key, out float cyl)) CylinderFronts[key] = cyl = Mathf.Max(d1, CylinderFront(body, meshes, front, d1, yTop));

            // Zone: Z0..Z1 is the frame squeeze (drivers and trucks); the slicer works within it and its ramps.
            var zone = new Zone { Z0 = d0, Z1 = cyl, YTop = yTop, WheelTop = wheelTop, TyreInner = ti, RampZ = PullRampZ, OutEnd = 9f };
            foreach (var (mf, res) in truckWheels)
            {
                float z = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal)).z;
                zone.Z0 = Mathf.Min(zone.Z0, z - res.RMax); zone.Z1 = Mathf.Max(zone.Z1, z + res.RMax);
            }
            int seen = 0, changed = 0;
            foreach (var (mf, m) in meshes)
            {
                Mesh src = mf.sharedMesh;
                if (!Overlaps(src, m, zone)) continue;
                seen++;
                string k = "in:" + src.GetInstanceID() + ":" + WheelsetNarrower.Delta.ToString("F4") + ":" + Key(m) + $":{zone.Z0:F3},{zone.Z1:F3},{d0:F3},{cyl:F3},{yTop:F3},{ti:F3}";
                if (!Cache.TryGetValue(k, out Mesh res)) Cache[k] = res = Pull(src, m, zone, d0, cyl);
                if (res == null) continue;
                mf.sharedMesh = res;
                changed++;
            }
            Loader.Log($"{label}: inside frame: squeeze z [{zone.Z0:F2},{zone.Z1:F2}] |x| < {ti:F3} -> < {ti - WheelsetNarrower.Delta - Gap:F3}; rods and cylinders in by {WheelsetNarrower.Delta:F3}, z [{d0:F2},{cyl:F2}], y < {yTop:F2}: {changed} of {seen} meshes changed");
        }

        /// The front of the cylinders: the furthest-forward one-sided piece of cylinder size outboard of the wheels, below
        /// the running board and starting around the front driver.
        private static float CylinderFront(Transform body, List<(MeshFilter mf, Matrix4x4 m)> meshes, float frontAxle, float driversFront, float yTop)
        {
            float best = float.MinValue;
            foreach (var (mf, m) in meshes)
            {
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 blo, out Vector3 bhi);
                if (Mathf.Max(-blo.x, bhi.x) < 1.1f || bhi.z < frontAxle || blo.y > yTop) continue;
                try
                {
                    RawMesh raw = RawMesh.Read(mf.sharedMesh);
                    int n = raw.VertexCount;
                    var local = new Vector3[n];
                    for (int v = 0; v < n; v++) local[v] = raw.GetPosition(v);
                    int[] isl = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                    var span = new Dictionary<int, (Vector3 lo, Vector3 hi)>();
                    for (int v = 0; v < n; v++)
                    {
                        Vector3 p = m.MultiplyPoint3x4(local[v]);
                        span[isl[v]] = span.TryGetValue(isl[v], out var s) ? (Vector3.Min(s.lo, p), Vector3.Max(s.hi, p)) : (p, p);
                    }
                    foreach (var (lo, hi) in span.Values)
                    {
                        if (lo.x < 0f && hi.x > 0f) continue;
                        float near = Mathf.Min(Mathf.Abs(lo.x), Mathf.Abs(hi.x)), far = Mathf.Max(Mathf.Abs(lo.x), Mathf.Abs(hi.x)), length = hi.z - lo.z;
                        if (near > 0.55f && far > 1.1f && lo.z > frontAxle && lo.z < driversFront + 0.6f && hi.y < yTop && hi.y - lo.y > 0.4f && length > 0.5f && length < 2f)
                            best = Mathf.Max(best, hi.z);
                    }
                }
                catch (Exception ex) { Loader.LogError($"Looking for cylinders in {mf.sharedMesh.name}: {ex}"); }
            }
            return best;
        }

        private static float Ramp(float v, float a, float b, float r) => Mathf.Clamp01(v < a ? 1f - (a - v) / r : v > b ? 1f - (v - b) / r : 1f);

        private static float Pulled(Vector3 p, Zone z, float d0, float cyl)
        {
            float ax = Mathf.Abs(p.x), ti = z.TyreInner, delta = WheelsetNarrower.Delta;
            float to;
            if (ax <= InnerX) return ax;
            if (ax <= ti) to = InnerX + (ax - InnerX) * (ti - delta - Gap - InnerX) / (ti - InnerX);
            else if (ax < ti + Gap) to = ti - delta - Gap + 2f * (ax - ti);
            else to = ax - delta;
            float up = Mathf.Clamp01(1f - (p.y - z.YTop) / z.RampY);
            float w = Mathf.Lerp(Ramp(p.z, z.Z0, z.Z1, PullRampZ), Ramp(p.z, d0, cyl, PullEndZ), (ax - ti) / PullBlend) * up;
            return Mathf.Lerp(ax, to, w);
        }

        private static Mesh Pull(Mesh src, Matrix4x4 bodyFromMesh, Zone z, float d0, float cyl)
        {
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                int n0 = raw.VertexCount;
                var pos = new List<Vector3>(n0 + n0 / 4);
                for (int v = 0; v < n0; v++) pos.Add(bodyFromMesh.MultiplyPoint3x4(raw.GetPosition(v)));
                var island = new List<int>(new int[n0]);
                var onCut = new List<bool>(new bool[n0]);
                var recipes = new List<(int a, int b, float t)>();
                List<int>[] tris = raw.GetSubMeshTriangles();
                // Faces are split wherever the map turns, so long ones bend there instead of cutting the corner.
                foreach (float x in new[] { InnerX, z.TyreInner, z.TyreInner + PullBlend })
                {
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.x - x, false);
                    Split(tris, pos, island, onCut, recipes, n0, z, p => -p.x - x, false);
                }
                foreach (float zp in new[] { z.Z0 - PullRampZ, z.Z0, z.Z1, z.Z1 + PullRampZ, d0 - PullEndZ, d0, cyl, cyl + PullEndZ })
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.z - zp, false);
                foreach (float yp in new[] { z.YTop, z.YTop + z.RampY })
                    Split(tris, pos, island, onCut, recipes, n0, z, p => p.y - yp, false);

                raw.AppendVertices(recipes);
                Vector3 lo = Vector3.positiveInfinity, hi = Vector3.negativeInfinity;
                int moved = 0;
                for (int v = 0; v < pos.Count; v++)
                {
                    Vector3 p = pos[v];
                    float by = Pulled(p, z, d0, cyl) - Mathf.Abs(p.x);
                    Vector3 l = v < n0 ? raw.GetPosition(v) : meshFromBody.MultiplyPoint3x4(p);
                    if (Mathf.Abs(by) >= 1e-5f) { l += meshFromBody.MultiplyVector(new Vector3(Mathf.Sign(p.x) * by, 0f, 0f)); moved++; }
                    if (v >= n0 || Mathf.Abs(by) >= 1e-5f) raw.SetPosition(v, l);
                    lo = Vector3.Min(lo, l); hi = Vector3.Max(hi, l);
                }
                if (moved == 0) return null;
                raw.SetSubMeshTriangles(tris);
                return raw.ToMesh(src.name + "_inside", bounds: new Bounds((lo + hi) / 2f, hi - lo));
            }
            catch (Exception ex)
            {
                Loader.LogError($"Inside frame mesh {src.name}: {ex}");
                return null;
            }
        }
    }
}
