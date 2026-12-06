using System;
using System.Collections.Generic;
using UnityEngine;

namespace WheelNarrowing
{
    /// Turns a 4-6-0 into a 4-4-0 (visual only): hides the front driving axle, trims the side rods just
    /// ahead of the next pin, and drops brake gear forward of the gap.
    internal static class FrontDriverRemover
    {
        private static readonly Dictionary<Mesh, Mesh> Cache = new Dictionary<Mesh, Mesh>();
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

            Loader.Log($"Front driver removed: hid {hidden} meshes at z {front.z:F2}, trimmed {rods} side rods, {brakes} brake meshes, cleared {gapMeshes} meshes in the gap");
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

        private static readonly Dictionary<Mesh, Mesh> ZoneCache = new Dictionary<Mesh, Mesh>();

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
            if (!ZoneCache.TryGetValue(src, out Mesh result))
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
                        if (inside) a++; else if (pipe) bCount++; else if (spring) c++; else continue;
                        remove.Add(kv.Key);
                    }
                    int removed = remove.Count == 0 ? 0 : raw.RemoveTriangles(v => remove.Contains(island[v]));
                    if (removed > 0)
                    {
                        result = raw.IndexCount == 0 ? Empty : raw.ToMesh(src.name + "_gap");
                        Loader.Log($"  {src.name}: removed {remove.Count} islands ({a} inside, {bCount} pipes, {c} spring gear), {removed} triangles");
                    }
                }
                catch (Exception ex) { Loader.LogError($"{src.name}: could not clear gap: {ex}"); }
                ZoneCache[src] = result;
            }
            if (result == null) return false;
            mf.sharedMesh = result;
            return true;
        }

        /// Removes triangles with any vertex forward of body z = cut. Returns true if anything was removed.
        private static bool TrimForward(Transform body, MeshFilter mf, float cut)
        {
            Mesh src = mf.sharedMesh;
            if (!Cache.TryGetValue(src, out Mesh trimmed))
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
                Cache[src] = trimmed;
            }
            if (trimmed == null) return false;
            mf.sharedMesh = trimmed;
            return true;
        }
    }
}
