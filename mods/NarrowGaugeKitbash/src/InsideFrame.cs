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
    /// past their ends in z. A piece outboard of the wheels that straddles the fade in height (valve links and chests, air
    /// tanks) would come out skewed, so it moves whole: in, if it is among the motion (ahead of the drivers' middle and
    /// centred below the fade), else not at all (tanks hung under the running boards). The outboard shift stops at the cylinders so the pilot deck and beam keep their width.
    internal static partial class FrameBender
    {
        private const float PullRampZ = 0.25f, PullEndZ = 0.12f, PullBlend = 0.10f;
        private const float StraddleTop = 0.35f, StraddleLength = 2f, StraddleNear = 0.5f;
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
            if (!CylinderFronts.TryGetValue(key, out float cyl)) CylinderFronts[key] = cyl = Mathf.Max(d1, CylinderFront(body, meshes, front, yTop));

            // Zone: Z0..Z1 is the frame squeeze (drivers and trucks); the slicer works within it and its ramps.
            var zone = new Zone { Z0 = d0, Z1 = cyl, YTop = yTop, WheelTop = wheelTop, TyreInner = ti, RampZ = PullRampZ, OutEnd = 9f };
            foreach (var (mf, res) in truckWheels)
            {
                float z = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal)).z;
                zone.Z0 = Mathf.Min(zone.Z0, z - res.RMax); zone.Z1 = Mathf.Max(zone.Z1, z + res.RMax);
            }
            // An outside-bearing trailing truck (A-26: side frames, springs and boxes outboard of its wheels) goes in with
            // its wheels over its whole length, though it is behind the drivers. The truck is the highest transform above
            // the wheel that holds no driver: the A-26's frame hangs a bone above its wheel.
            var trailing = new HashSet<Transform>();
            foreach (var (mf, res) in truckWheels)
            {
                if (body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal)).z >= d0) continue;
                Transform truck = null;
                for (Transform t = mf.transform.parent; t != null && t != body && !drivers.Exists(d => d.mf.transform.IsChildOf(t)); t = t.parent) truck = t;
                if (truck != null) trailing.Add(truck);
            }
            float squeezeEnd = zone.Z0, driversEnd = d0;
            int seen = 0, changed = 0, truckMeshes = 0;
            foreach (var (mf, m) in meshes)
            {
                Mesh src = mf.sharedMesh;
                zone.Z0 = squeezeEnd; d0 = driversEnd;
                if (trailing.Count > 0 && System.Linq.Enumerable.Any(trailing, t => mf.transform.IsChildOf(t)))
                {
                    truckMeshes++;
                    WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 tlo, out _);
                    zone.Z0 = Mathf.Min(zone.Z0, tlo.z); d0 = Mathf.Min(d0, tlo.z);
                }
                if (!Overlaps(src, m, zone)) continue;
                seen++;
                string k = "in:" + src.GetInstanceID() + ":" + WheelsetNarrower.Delta.ToString("F4") + ":" + Key(m) + $":{zone.Z0:F3},{zone.Z1:F3},{d0:F3},{cyl:F3},{yTop:F3},{ti:F3}";
                if (!Cache.TryGetValue(k, out Mesh res)) Cache[k] = res = Pull(src, m, zone, d0, d1, cyl);
                if (res == null) continue;
                mf.sharedMesh = res;
                changed++;
            }
            Loader.Log($"{label}: inside frame: squeeze z [{squeezeEnd:F2},{zone.Z1:F2}] |x| < {ti:F3} -> < {ti - WheelsetNarrower.Delta - Gap:F3}; rods and cylinders in by {WheelsetNarrower.Delta:F3}, z [{driversEnd:F2},{cyl:F2}], y < {yTop:F2}, {truckMeshes} trailing truck meshes: {changed} of {seen} meshes changed");
        }

        /// The front of the cylinders: the bulkiest one-sided piece of cylinder size outboard of the wheels, below the
        /// running board and ahead of the front driver's axle (up to 3.4 m ahead on the An-17, which lost its front driver).
        private static float CylinderFront(Transform body, List<(MeshFilter mf, Matrix4x4 m)> meshes, float frontAxle, float yTop)
        {
            float best = float.MinValue, bulk = 0f;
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
                        if (near > 0.55f && far > 1.1f && lo.z > frontAxle && lo.z < frontAxle + 4f && hi.y < yTop && hi.y - lo.y > 0.4f && length > 0.5f && length < 2f
                            && (far - near) * (hi.y - lo.y) * length > bulk)
                        {
                            bulk = (far - near) * (hi.y - lo.y) * length;
                            best = hi.z;
                        }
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

        /// Pieces that move whole: true in by Delta, false not at all.
        private static Dictionary<int, bool> Straddlers(List<Vector3> pos, int[] isl, Zone z, float d0, float d1, float cyl)
        {
            var box = new Dictionary<int, (Vector3 lo, Vector3 hi, float near)>();
            for (int v = 0; v < isl.Length; v++)
            {
                Vector3 p = pos[v];
                box[isl[v]] = box.TryGetValue(isl[v], out var b) ? (Vector3.Min(b.lo, p), Vector3.Max(b.hi, p), Mathf.Min(b.near, Mathf.Abs(p.x))) : (p, p, Mathf.Abs(p.x));
            }
            var whole = new Dictionary<int, bool>();
            foreach (var kv in box)
            {
                var (lo, hi, near) = kv.Value;
                if (near < StraddleNear || lo.y >= z.YTop || hi.y <= z.YTop || hi.y > z.YTop + StraddleTop || hi.z - lo.z > StraddleLength) continue;
                if (hi.z < d0 || lo.z > cyl) continue;
                whole[kv.Key] = (lo.y + hi.y) / 2f < z.YTop + 0.05f && (lo.z + hi.z) / 2f > (d0 + d1) / 2f;
            }
            return whole;
        }

        private static Mesh Pull(Mesh src, Matrix4x4 bodyFromMesh, Zone z, float d0, float d1, float cyl)
        {
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                int n0 = raw.VertexCount;
                var local = new Vector3[n0];
                var pos = new List<Vector3>(n0 + n0 / 4);
                for (int v = 0; v < n0; v++) { local[v] = raw.GetPosition(v); pos.Add(bodyFromMesh.MultiplyPoint3x4(local[v])); }
                int[] isl = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                Dictionary<int, bool> whole = Straddlers(pos, isl, z, d0, d1, cyl);
                var island = new List<int>(isl);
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
                    float by = whole.TryGetValue(island[v], out bool goesIn) ? (goesIn ? -WheelsetNarrower.Delta : 0f) : Pulled(p, z, d0, cyl) - Mathf.Abs(p.x);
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
