using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Turns a 4-6-0 into a 4-4-0 (visual only): hides the front driving axle, trims the side rods just
    /// ahead of the next pin, and drops brake gear forward of the gap.
    internal static class FrontDriverRemover
    {
        // Caches key on the narrowing amount too: the zones follow the narrowed wheels.
        private static readonly Dictionary<(Mesh, float), Mesh> Cache = new Dictionary<(Mesh, float), Mesh>();
        internal static readonly Mesh Empty = new Mesh { name = "NarrowGauge_Removed" };

        public static void Apply(Transform body, List<(MeshFilter mf, NarrowResult res)> allDrivers, List<(MeshFilter mf, NarrowResult res)> lod0)
        {
            if (lod0.Count < 3) { Loader.Log("Front driver removal: fewer than 3 driving axles, skipped"); return; }
            Vector3 AxleBody(MeshFilter mf, NarrowResult r) => body.InverseTransformPoint(mf.transform.TransformPoint(r.AxleLocal));
            lod0.Sort((a, b) => AxleBody(b.mf, b.res).z.CompareTo(AxleBody(a.mf, a.res).z)); // front first
            Vector3 front = AxleBody(lod0[0].mf, lod0[0].res), next = AxleBody(lod0[1].mf, lod0[1].res);
            float rMax = lod0[0].res.RMax;

            // Hide every LOD of the front axle.
            int hidden = 0;
            foreach (var (mf, r) in allDrivers)
            {
                if (Mathf.Abs(AxleBody(mf, r).z - front.z) > 0.1f) continue;
                // Swap in an empty mesh: the game toggles renderer.enabled itself, so disabling doesn't stick.
                mf.sharedMesh = Empty;
                hidden++;
            }
            // ...and anything that turned with it (companion meshes).
            var frontParts = new HashSet<Mesh>();
            foreach (var (mf, r) in allDrivers)
                if (Mathf.Abs(AxleBody(mf, r).z - front.z) <= 0.1f) foreach (Mesh m in r.Parts.Values) frontParts.Add(m);
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                if (mf.sharedMesh != null && frontParts.Contains(mf.sharedMesh)) { mf.sharedMesh = Empty; hidden++; }
            lod0.RemoveAt(0);

            // Side rods: one-sided meshes in the rod plane, reaching the front pin but not far beyond it (the main
            // rod runs on to the crosshead). Cut just ahead of the next axle's pin.
            int rods = 0;
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || allDrivers.Exists(d => d.mf == mf)) continue;
                GetBodyBounds(body, mf, out Vector3 lo, out Vector3 hi);
                bool oneSide = lo.x > 0.75f || hi.x < -0.75f;
                if (!oneSide || lo.z > next.z || hi.z < front.z - 0.1f || hi.z > front.z + 0.7f) continue;
                if (hi.y > front.y + rMax || lo.y < front.y - rMax) continue;
                int side = hi.x > 0 ? 1 : 0;
                CrankSide cs = lod0[0].res.Sides[side];
                float pinZ = cs.HasPin ? body.InverseTransformPoint(lod0[0].mf.transform.TransformPoint(cs.PinLocal)).z : next.z;
                float cut = pinZ + cs.PinBossRadius + 0.06f;
                if (TrimForward(body, mf, cut)) rods++;
            }

            // Brake gear forward of the gap between the front and next axle.
            int brakes = 0;
            float brakeCut = (front.z + next.z) / 2f;
            foreach (Transform t in body.GetComponentsInChildren<Transform>(includeInactive: true))
            {
                if (!t.name.StartsWith("Brake Rig", StringComparison.OrdinalIgnoreCase)) continue;
                foreach (MeshFilter mf in t.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                    if (mf.sharedMesh != null && TrimForward(body, mf, brakeCut)) brakes++;
            }
            // Running gear left in the gap (axle boxes, spring hangers, shoes): remove every island lying
            // entirely inside it. Frame bars and pipes that pass through the gap extend beyond it and stay.
            var zoneLo = new Vector3(-1.0f, -0.2f, brakeCut);
            var zoneHi = new Vector3(1.0f, front.y + 1.05f * rMax, front.z + 0.75f * rMax); // up to the frame top: leaf springs and hangers sit on it
            // Skip the animated running gear (everything under the drivers' common ancestor): rods and valve
            // gear only pass through the gap.
            Transform gear = allDrivers[0].mf.transform;
            while (gear != null && gear != body && !allDrivers.TrueForAll(d => d.mf.transform.IsChildOf(gear))) gear = gear.parent;
            if (gear == body) gear = null;
            int gapMeshes = 0;
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (mf.sharedMesh == null || mf.sharedMesh.vertexCount == 0 || (gear != null && mf.transform.IsChildOf(gear))) continue;
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 lo, out Vector3 hi);
                if (lo.x < -1.05f || hi.x > 1.05f) continue;
                if (hi.z < next.z || lo.z > front.z + rMax + 0.3f || lo.y > zoneHi.y) continue;
                if (RemoveIslandsInZone(body, mf, zoneLo, zoneHi, next.z, front.y, front.z + rMax + 0.15f)) gapMeshes++;
            }

            // Inside bar frames have an open pedestal jaw for the missing axle: close it with a binder at
            // the bottom rail, so the stretch reads as an ordinary frame window.
            int jaws = 0;
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (mf.sharedMesh == null || mf.sharedMesh.vertexCount == 0 || (gear != null && mf.transform.IsChildOf(gear))) continue;
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 lo, out Vector3 hi);
                if (lo.z > front.z - 0.62f * rMax || hi.z < front.z + 0.62f * rMax || lo.x < -1.05f || hi.x > 1.05f) continue;
                jaws += CloseJaws(body, mf, front, rMax);
            }

            Loader.Log($"Front driver removed: hid {hidden} meshes at z {front.z:F2}, trimmed {rods} side rods, {brakes} brake meshes, cleared {gapMeshes} meshes in the gap, closed {jaws} frame jaws");
        }

        private static void GetBodyBounds(Transform body, MeshFilter mf, out Vector3 lo, out Vector3 hi)
        {
            Bounds b = mf.sharedMesh.bounds;
            Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
            lo = Vector3.positiveInfinity; hi = Vector3.negativeInfinity;
            for (int i = 0; i < 8; i++)
            {
                Vector3 c = b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                Vector3 p = m.MultiplyPoint3x4(c);
                lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p);
            }
        }

        private static readonly Dictionary<(Mesh, float), Mesh> ZoneCache = new Dictionary<(Mesh, float), Mesh>();

        private struct IslandBox
        {
            public Vector3 Min, Max, Lowest; public double SumZ; public int Count;
        }

        /// Removes islands that belong to the missing axle:
        ///   A. lying entirely inside the gap (axle boxes, small hangers);
        ///   B. pipes whose lowest point is at rail level in the gap (sand pipes);
        ///   C. spring gear centred in the gap, confined between the next axle and the front of the gap.
        private static bool RemoveIslandsInZone(Transform body, MeshFilter mf, Vector3 zlo, Vector3 zhi, float nextZ, float axleY, float pipeZMax)
        {
            Mesh src = mf.sharedMesh;
            if (!ZoneCache.TryGetValue((src, WheelsetNarrower.Delta), out Mesh result))
            {
                result = null;
                try
                {
                    RawMesh raw = RawMesh.Read(src);
                    int n = raw.VertexCount;
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                    var local = new Vector3[n];
                    for (int i = 0; i < n; i++) local[i] = raw.GetPosition(i);
                    int[] island = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                    var boxes = new Dictionary<int, IslandBox>();
                    for (int i = 0; i < n; i++)
                    {
                        Vector3 p = m.MultiplyPoint3x4(local[i]);
                        if (!boxes.TryGetValue(island[i], out IslandBox b))
                            b = new IslandBox { Min = p, Max = p, Lowest = p };
                        b.Min = Vector3.Min(b.Min, p); b.Max = Vector3.Max(b.Max, p);
                        if (p.y < b.Lowest.y) b.Lowest = p;
                        b.SumZ += p.z; b.Count++;
                        boxes[island[i]] = b;
                    }
                    var remove = new HashSet<int>();
                    int a = 0, bCount = 0, c = 0;
                    foreach (var kv in boxes)
                    {
                        IslandBox b = kv.Value;
                        if (b.Min.x < zlo.x || b.Max.x > zhi.x) continue;
                        float cz = (float)(b.SumZ / b.Count);
                        bool inside = b.Min.y >= zlo.y && b.Max.y <= zhi.y && b.Min.z >= zlo.z && b.Max.z <= zhi.z;
                        bool pipe = b.Lowest.y < 0.3f && b.Lowest.z >= zlo.z && b.Lowest.z <= pipeZMax && b.Max.z - b.Min.z < 2f; // sand pipes end just ahead of the wheel
                        bool spring = cz >= zlo.z + 0.15f && cz <= zhi.z && b.Min.z >= nextZ && b.Max.z <= zhi.z + 0.3f && b.Min.y < axleY + 0.2f && b.Max.y <= zhi.y;
                        // Equalizer beam from the next axle's spring towards the missing one, with its pivot stand.
                        bool equalizer = b.Min.y >= axleY + 0.35f && b.Min.z >= nextZ + 0.3f && b.Max.z > zlo.z && b.Max.z <= zhi.z + 0.3f && b.Max.y <= zhi.y;
                        if (inside) a++; else if (pipe) bCount++; else if (spring || equalizer) c++; else continue;
                        remove.Add(kv.Key);
                    }
                    int removed = remove.Count == 0 ? 0 : raw.RemoveTriangles(v => remove.Contains(island[v]));
                    if (removed > 0)
                    {
                        result = raw.IndexCount == 0 ? Empty : raw.ToMesh(src.name + "_gap");
                        Loader.Log($"  {src.name}: removed {remove.Count} islands ({a} inside, {bCount} pipes, {c} spring gear/equalizers), {removed} triangles");
                    }
                }
                catch (Exception ex) { Loader.LogError($"{src.name}: could not clear gap: {ex}"); }
                ZoneCache[(src, WheelsetNarrower.Delta)] = result;
            }
            if (result == null) return false;
            mf.sharedMesh = result;
            return true;
        }

        private struct Jaw { public float X0, X1, Y0, Y1, Z0, Z1; }
        private static readonly Dictionary<(Mesh, float), (List<Jaw> jaws, Vector2 uv, int sub)> JawCache = new Dictionary<(Mesh, float), (List<Jaw>, Vector2, int)>();

        /// Finds frame-bar islands (long, inside |x| 0.35..0.75, spanning the missing axle) and the open jaw in
        /// them: the widest gap along z between their lower vertices near the axle. Adds a binder bar there.
        private static int CloseJaws(Transform body, MeshFilter mf, Vector3 front, float rMax)
        {
            Mesh src = mf.sharedMesh;
            if (!JawCache.TryGetValue((src, WheelsetNarrower.Delta), out var found))
            {
                found = (new List<Jaw>(), Vector2.zero, 0);
                try
                {
                    RawMesh raw = RawMesh.Read(src);
                    int n = raw.VertexCount;
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                    var local = new Vector3[n]; var p = new Vector3[n];
                    for (int i = 0; i < n; i++) { local[i] = raw.GetPosition(i); p[i] = m.MultiplyPoint3x4(local[i]); }
                    int[] island = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                    var lo = new Dictionary<int, Vector3>(); var hi = new Dictionary<int, Vector3>();
                    for (int i = 0; i < n; i++)
                    {
                        int k = island[i];
                        lo[k] = lo.TryGetValue(k, out Vector3 a) ? Vector3.Min(a, p[i]) : p[i];
                        hi[k] = hi.TryGetValue(k, out Vector3 b) ? Vector3.Max(b, p[i]) : p[i];
                    }
                    float win = 0.62f * rMax;
                    foreach (int k in lo.Keys)
                    {
                        Vector3 l = lo[k], h = hi[k];
                        bool oneSide = l.x > 0.3f || h.x < -0.3f;
                        if (!oneSide || Mathf.Max(Mathf.Abs(l.x), Mathf.Abs(h.x)) > 0.75f || Mathf.Min(Mathf.Abs(l.x), Mathf.Abs(h.x)) < 0.35f) continue;
                        if (l.z > front.z - win || h.z < front.z + win || h.z - l.z < 3f * rMax) continue;
                        // Lower vertices of this bar around the missing axle.
                        var zs = new List<float>(); float yBottom = float.MaxValue, xa = float.MaxValue, xb = float.MinValue; int uvVert = -1;
                        for (int i = 0; i < n; i++)
                        {
                            if (island[i] != k || Mathf.Abs(p[i].z - front.z) > win || p[i].y > front.y) continue;
                            zs.Add(p[i].z); yBottom = Mathf.Min(yBottom, p[i].y);
                            xa = Mathf.Min(xa, Mathf.Abs(p[i].x)); xb = Mathf.Max(xb, Mathf.Abs(p[i].x));
                            if (uvVert < 0) uvVert = i;
                        }
                        if (zs.Count < 4) continue;
                        zs.Sort();
                        float gap = 0f, z0 = 0f, z1 = 0f;
                        for (int i = 1; i < zs.Count; i++) if (zs[i] - zs[i - 1] > gap) { gap = zs[i] - zs[i - 1]; z0 = zs[i - 1]; z1 = zs[i]; }
                        if (gap < 0.15f) continue;
                        float sign = h.x > 0 ? 1f : -1f;
                        found.jaws.Add(new Jaw { X0 = sign > 0 ? xa : -xb, X1 = sign > 0 ? xb : -xa, Y0 = yBottom, Y1 = yBottom + 0.15f, Z0 = z0 - 0.01f, Z1 = z1 + 0.01f });
                        found.uv = raw.GetUV0(uvVert); found.sub = Mathf.Max(0, raw.SubMeshOfVertex(uvVert));
                    }
                    foreach (Jaw j in found.jaws) Loader.Log($"  {src.name}: closing jaw x [{j.X0:F2},{j.X1:F2}] y [{j.Y0:F2},{j.Y1:F2}] z [{j.Z0:F2},{j.Z1:F2}]");
                }
                catch (Exception ex) { Loader.LogError($"{src.name}: could not close jaws: {ex}"); }
                JawCache[(src, WheelsetNarrower.Delta)] = found;
            }
            if (found.jaws.Count == 0) return 0;
            var pb = new PartBuilder(found.uv, found.uv);
            foreach (Jaw j in found.jaws) pb.AddBox(new Vector3(j.X0, j.Y0, j.Z0), new Vector3(j.X1, j.Y1, j.Z1), 0);
            var go = new GameObject("NarrowGauge_JawBinder");
            go.layer = mf.gameObject.layer;
            go.transform.SetParent(body, worldPositionStays: false);
            go.AddComponent<MeshFilter>().sharedMesh = pb.ToMesh("NarrowGauge_JawBinder");
            var mr = go.AddComponent<MeshRenderer>();
            var src2 = mf.GetComponent<MeshRenderer>();
            if (src2 != null)
            {
                Material mat = src2.sharedMaterials[Mathf.Clamp(found.sub, 0, src2.sharedMaterials.Length - 1)];
                mr.sharedMaterials = new[] { mat, mat };
                mr.shadowCastingMode = src2.shadowCastingMode; mr.receiveShadows = src2.receiveShadows;
                mr.renderingLayerMask = src2.renderingLayerMask; mr.lightProbeUsage = src2.lightProbeUsage; mr.reflectionProbeUsage = src2.reflectionProbeUsage;
            }
            return found.jaws.Count;
        }

        /// Removes triangles with any vertex forward of body z = cut. Returns true if anything was removed.
        private static bool TrimForward(Transform body, MeshFilter mf, float cut)
        {
            Mesh src = mf.sharedMesh;
            if (!Cache.TryGetValue((src, WheelsetNarrower.Delta), out Mesh trimmed))
            {
                try
                {
                    RawMesh raw = RawMesh.Read(src);
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                    int removed = raw.RemoveTriangles(v => m.MultiplyPoint3x4(raw.GetPosition(v)).z > cut);
                    trimmed = removed == 0 ? null : raw.IndexCount == 0 ? Empty : raw.ToMesh(src.name + "_trim");
                    if (removed > 0) Loader.Log($"  {src.name}: removed {removed} triangles forward of z {cut:F2}");
                }
                catch (Exception ex)
                {
                    Loader.LogError($"{src.name}: could not trim: {ex}");
                    trimmed = null;
                }
                Cache[(src, WheelsetNarrower.Delta)] = trimmed;
            }
            if (trimmed == null) return false;
            mf.sharedMesh = trimmed;
            return true;
        }
    }
}
