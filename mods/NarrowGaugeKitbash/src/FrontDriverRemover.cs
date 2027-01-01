using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Turns a 4-6-0 into a 4-4-0 (visual only): hides the front driving axle, trims the side rods just
    /// ahead of the next pin, drops brake gear forward of the gap, and cuts the axle's section out of the bar frame.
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

            // The bar frame's section for the missing axle (lower rail, posts, open jaw) goes too.
            int frames = 0;
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (mf.sharedMesh == null || mf.sharedMesh.vertexCount == 0 || (gear != null && mf.transform.IsChildOf(gear))) continue;
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 lo, out Vector3 hi);
                if (lo.x < -0.75f || hi.x > 0.75f || lo.z > front.z + 0.5f || hi.z < front.z + 0.8f || hi.y > 1.3f) continue;
                if (CutFrame(body, mf)) frames++;
            }

            // The eccentric rods bow around the missing axle: straighten them.
            int straight = 0;
            if (gear != null)
                foreach (MeshFilter mf in gear.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                {
                    if (mf.sharedMesh == null || mf.sharedMesh.vertexCount == 0 || allDrivers.Exists(d => d.mf == mf)) continue;
                    WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 lo, out Vector3 hi);
                    float a0 = Mathf.Min(Mathf.Abs(lo.x), Mathf.Abs(hi.x)), a1 = Mathf.Max(Mathf.Abs(lo.x), Mathf.Abs(hi.x));
                    if (lo.x * hi.x <= 0f || a0 < 0.18f || a1 > 0.40f || hi.z - lo.z < 2.4f || lo.z > next.z || hi.z < front.z + 0.5f) continue;
                    if (StraightenRod(body, mf)) straight++;
                }

            Loader.Log($"Front driver removed: hid {hidden} meshes at z {front.z:F2}, trimmed {rods} side rods, {brakes} brake meshes, cleared {gapMeshes} meshes in the gap, cut {frames} frame meshes, straightened {straight} eccentric rods");
            DriverSlide.Apply(body);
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

        // The T-17's bar frame, body space (metres), measured from the stock model (Plane.002: the main frame;
        // Plane.004: the front rail, spliced on behind the guide yoke). What stays forward of the remaining front
        // driver's pedestal is the top rail, down to where it lands on the front rail, as on a 4-4-0.
        private const float PostZ = 0.862f;        // front face of that pedestal
        private const float RailBottom = 1.016f;   // just above the underside of the top rail
        private const float RailDepthTo = 0.94f;   // the rail is thickened down to here: about 0.15 m deep, twice the stock rail
        private const float RailEndZ = 2.533f;     // from here the frame slopes down onto the front rail
        private const float FrontRailTop = 0.879f, FrontRailBottom = 0.764f;
        private const float SpliceZ0 = 2.42f, SpliceZ1 = 2.51f; // the front rail's end pad

        // The span that leaves is 1.18 driver diameters from the tyre to the guide yoke, where a real 4-4-0 has about 0.4
        // (the cylinders are still where a 4-6-0 needs them), so a bar of the right depth looked spindly on its own
        // (author, 2026-12-31). A lower rail rises from the pedestal's foot to the top rail, as the T-17's own does ahead of
        // its front driver; the notch at the splice is filled; and a waist sheet ties the frame to the boiler.
        private const float BraceInset = 0.008f;   // the rising rail is this much thinner than the bar, each side
        private static readonly Vector2[] Brace =  // (z, y)
        {
            new Vector2(PostZ - 0.012f, 0.470f), new Vector2(PostZ + 0.14f, 0.470f), new Vector2(2.30f, 0.945f),
            new Vector2(1.86f, 0.945f), new Vector2(PostZ + 0.10f, 0.585f), new Vector2(PostZ - 0.012f, 0.585f)
        };
        private static readonly Vector2[] SpliceFill =
        {
            new Vector2(2.50f, 0.800f), new Vector2(2.50f, 1.030f), new Vector2(2.64f, 1.030f), new Vector2(2.80f, 0.900f), new Vector2(2.80f, 0.800f)
        };
        private const float SheetZ = 2.07f, SheetHalf = 0.010f; // clear of the reach rod, pipes and running board brackets
        private const float RailTop = 1.086f;
        private const float BoilerY = 2.175f, BoilerR = 0.732f; // the boiler's underside there: a circle about (0, BoilerY)
        private const float SheetNeck = 0.53f;     // half width where it meets the boiler: pipes run outside |x| 0.557
        private static readonly List<(GameObject caps, Vector2 uv)> Pending = new List<(GameObject, Vector2)>();

        private static readonly Dictionary<(Mesh, float), (Mesh cut, Mesh caps, int sub, Vector2 uv, bool main)> FrameCache = new Dictionary<(Mesh, float), (Mesh, Mesh, int, Vector2, bool)>();

        /// Cuts the missing axle's section out of a frame mesh and closes the cut faces. Only long one-sided bars in
        /// the frame band are touched: the main frame (reaching back past the pedestal) and the front rail.
        private static bool CutFrame(Transform body, MeshFilter mf)
        {
            Mesh src = mf.sharedMesh;
            var key = (src, WheelsetNarrower.Delta);
            if (!FrameCache.TryGetValue(key, out var found))
            {
                try { found = CutFrame(src, WheelsetNarrower.BodyFromMesh(body, mf)); }
                catch (Exception ex) { Loader.LogError($"{src.name}: could not cut the frame: {ex}"); }
                FrameCache[key] = found;
            }
            if (found.cut == null) return false;
            mf.sharedMesh = found.cut;

            // Not named NarrowGauge...: FrameBender skips those, and the caps must bend out with the frame.
            var go = new GameObject("Kitbash_FrameCaps");
            go.layer = mf.gameObject.layer;
            go.transform.SetParent(body, worldPositionStays: false);
            go.AddComponent<MeshFilter>().sharedMesh = found.caps;
            var mr = go.AddComponent<MeshRenderer>();
            var from = mf.GetComponent<MeshRenderer>();
            if (from != null)
            {
                Material mat = from.sharedMaterials[Mathf.Clamp(found.sub, 0, from.sharedMaterials.Length - 1)];
                mr.sharedMaterials = new[] { mat, mat };
                mr.shadowCastingMode = from.shadowCastingMode; mr.receiveShadows = from.receiveShadows;
                mr.renderingLayerMask = from.renderingLayerMask; mr.lightProbeUsage = from.lightProbeUsage; mr.reflectionProbeUsage = from.reflectionProbeUsage;
            }
            if (found.main) Pending.Add((go, found.uv));
            return true;
        }

        /// The waist sheet: a plate across the engine from the top rails up to the boiler, on an angle along its foot. Built
        /// after the frame has moved (out, in or not at all) and as wide as it then is; the bend would tear it at the
        /// missing wheel.
        public static void AddWaistSheet(Transform body)
        {
            foreach (var (caps, uv) in Pending)
            {
                if (caps == null || !caps.transform.IsChildOf(body)) continue;
                float outer = caps.GetComponent<MeshFilter>().sharedMesh.bounds.max.x;
                float neck = Mathf.Min(SheetNeck, outer - 0.02f);
                // Columns across: x, and the plate's top there. Outside the neck the edge slopes down to the rail.
                var top = new List<Vector2> { new Vector2(-outer, RailTop + 0.12f), new Vector2(-neck, RailTop + 0.32f) };
                const int steps = 16;
                for (int i = 0; i <= steps; i++)
                {
                    float x = Mathf.Lerp(-neck, neck, i / (float)steps);
                    top.Add(new Vector2(x, BoilerY - Mathf.Sqrt(BoilerR * BoilerR - x * x) + 0.02f));
                }
                top.Add(new Vector2(neck, RailTop + 0.32f)); top.Add(new Vector2(outer, RailTop + 0.12f));
                var pb = new PartBuilder(uv, uv);
                float sheetZ = SheetZ + DriverSlide.Shift(SheetZ);
                pb.AddPlateZ(sheetZ - SheetHalf, sheetZ + SheetHalf, RailTop - 0.002f, top, 0);
                pb.AddBevelBox(new Vector3(-outer, RailTop - 0.002f, sheetZ + SheetHalf), new Vector3(outer, RailTop + 0.018f, sheetZ + 0.09f), 0.004f, 0); // the angle: flat leg
                pb.AddBevelBox(new Vector3(-outer, RailTop, sheetZ + SheetHalf), new Vector3(outer, RailTop + 0.09f, sheetZ + SheetHalf + 0.018f), 0.004f, 0);  // and standing leg
                var go = new GameObject("NarrowGauge_WaistSheet");
                go.layer = caps.layer;
                go.transform.SetParent(body, worldPositionStays: false);
                go.AddComponent<MeshFilter>().sharedMesh = pb.ToMesh("NarrowGauge_WaistSheet");
                var from = caps.GetComponent<MeshRenderer>();
                var mr = go.AddComponent<MeshRenderer>();
                mr.sharedMaterials = from.sharedMaterials;
                mr.shadowCastingMode = from.shadowCastingMode; mr.receiveShadows = from.receiveShadows;
                mr.renderingLayerMask = from.renderingLayerMask; mr.lightProbeUsage = from.lightProbeUsage; mr.reflectionProbeUsage = from.reflectionProbeUsage;
                Loader.Log($"  waist sheet at z {sheetZ:F2}, half width {outer:F3}");
            }
            Pending.Clear();
        }

        private static (Mesh, Mesh, int, Vector2, bool) CutFrame(Mesh src, Matrix4x4 m)
        {
            RawMesh raw = RawMesh.Read(src);
            int n = raw.VertexCount;
            var local = new Vector3[n];
            var p = new List<Vector3>(n);
            for (int i = 0; i < n; i++) { local[i] = raw.GetPosition(i); p.Add(m.MultiplyPoint3x4(local[i])); }
            int[] island = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
            var box = new Dictionary<int, (Vector3 lo, Vector3 hi)>();
            for (int i = 0; i < n; i++)
                box[island[i]] = box.TryGetValue(island[i], out var b) ? (Vector3.Min(b.lo, p[i]), Vector3.Max(b.hi, p[i])) : (p[i], p[i]);
            var main = new HashSet<int>(); var rail = new HashSet<int>();
            foreach (var kv in box)
            {
                Vector3 l = kv.Value.lo, h = kv.Value.hi;
                float a0 = Mathf.Min(Mathf.Abs(l.x), Mathf.Abs(h.x)), a1 = Mathf.Max(Mathf.Abs(l.x), Mathf.Abs(h.x));
                if (l.x * h.x <= 0f || a0 < 0.45f || a1 > 0.65f || h.z < RailEndZ + 0.3f || h.z - l.z < 3f) continue;
                if (l.z < PostZ - 0.5f) main.Add(kv.Key);
                else if (l.z > SpliceZ0 - 0.05f && l.z < SpliceZ1) rail.Add(kv.Key);
            }
            if (main.Count + rail.Count == 0) return default;

            var recipes = new List<(int a, int b, float t)>();
            List<int>[] tris = raw.GetSubMeshTriangles();
            int before = 0, after = 0, sub = 0;
            for (int s = 0; s < tris.Length; s++)
            {
                if (tris[s] == null) continue;
                var keep = new List<int>(); var m1 = new List<int>(); var r1 = new List<int>();
                for (int i = 0; i + 2 < tris[s].Count; i += 3)
                {
                    int k = island[tris[s][i]];
                    (main.Contains(k) ? m1 : rail.Contains(k) ? r1 : keep).AddRange(tris[s].GetRange(i, 3));
                }
                if (m1.Count + r1.Count > 0) sub = s;
                before += tris[s].Count;
                m1 = Slice(Slice(Slice(Slice(m1, p, recipes, 2, PostZ), p, recipes, 2, RailEndZ), p, recipes, 1, RailBottom), p, recipes, 1, FrontRailTop);
                r1 = Slice(Slice(r1, p, recipes, 2, SpliceZ1), p, recipes, 1, FrontRailBottom);
                AddKept(keep, m1, p, c => c.z < PostZ || c.y > (c.z < RailEndZ ? RailBottom : FrontRailTop));
                AddKept(keep, r1, p, c => c.z > SpliceZ1 || c.y > FrontRailBottom);
                tris[s] = keep;
                after += keep.Count;
            }

            // Caps: thin boxes a hair inside the bar's sides, their outer faces closing the cuts.
            // Coloured from the bar itself: the vertex nearest the middle of the top rail (or of the front rail's pad).
            int uvVert = -1; float nearest = float.MaxValue;
            for (int i = 0; i < n; i++)
            {
                if (!main.Contains(island[i]) && !rail.Contains(island[i])) continue;
                float d = Mathf.Abs(p[i].z - 0.5f * (PostZ + RailEndZ)) + Mathf.Abs(p[i].y - RailBottom);
                if (d < nearest) { nearest = d; uvVert = i; }
            }
            Vector2 uv = raw.GetUV0(uvVert);
            var pb = new PartBuilder(uv, uv);
            void Cap((Vector3 lo, Vector3 hi) b, float y0, float y1, float z0, float z1) =>
                pb.AddBox(new Vector3(b.lo.x + 0.001f, y0, z0), new Vector3(b.hi.x - 0.001f, y1, z1), 0);
            foreach (int k in main)
            {
                Cap(box[k], 0.470f, RailBottom + 0.014f, PostZ - 0.012f, PostZ);                   // pedestal front
                Cap(box[k], RailDepthTo - 0.0005f, RailDepthTo + 0.005f, PostZ - 0.012f, RailEndZ - 0.02f); // top rail underside
                pb.AddPrismX(box[k].lo.x + BraceInset, box[k].hi.x - BraceInset, Brace, 0);
                pb.AddPrismX(box[k].lo.x + BraceInset, box[k].hi.x - BraceInset, SpliceFill, 0);
            }
            foreach (int k in rail)
            {
                Cap(box[k], FrontRailBottom - 0.002f, FrontRailBottom + 0.016f, SpliceZ0, SpliceZ1); // pad underside
                Cap(box[k], 0.990f, RailBottom + 0.014f, SpliceZ0, 2.50f);                           // pad up to the top rail
            }

            raw.AppendVertices(recipes);
            raw.SetSubMeshTriangles(tris);
            // Thicken the top rail: its cut lower edge goes down, stretching the bar's own sides (and their paint).
            Matrix4x4 inv = m.inverse;
            for (int v = n; v < p.Count; v++)
                if (Mathf.Abs(p[v].y - RailBottom) < 1e-4f && p[v].z > PostZ - 1e-4f && p[v].z < RailEndZ)
                    raw.SetPosition(v, inv.MultiplyPoint3x4(new Vector3(p[v].x, RailDepthTo, p[v].z)));
            Loader.Log($"  {src.name}: front frame section cut out ({main.Count} main frame bars, {rail.Count} front rails), {before / 3} -> {after / 3} triangles");
            return (raw.ToMesh(src.name + "_cut"), pb.ToMesh("Kitbash_FrameCaps"), sub, uv, main.Count > 0);
        }

        // Eccentric rod, distances back from its front tip: the bar runs between these, fork ahead, strap behind.
        private const float RodFront = 0.07f, RodBack = 2.08f;
        private static readonly Dictionary<Mesh, Mesh> RodCache = new Dictionary<Mesh, Mesh>();

        /// Moves each cross-section of the bar onto the straight line between its two ends, with an even taper from one
        /// end's depth to the other's (the bow is drawn deeper where it slopes, which showed as a wobble). The rod only
        /// turns about x, so whatever pose it is in now, the shape (and the cached mesh) comes out the same.
        private static bool StraightenRod(Transform body, MeshFilter mf)
        {
            Mesh src = mf.sharedMesh;
            if (!RodCache.TryGetValue(src, out Mesh result))
            {
                try
                {
                    RawMesh raw = RawMesh.Read(src);
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf), inv = m.inverse;
                    int n = raw.VertexCount;
                    var p = new Vector3[n];
                    float tip = float.MinValue;
                    for (int i = 0; i < n; i++) { p[i] = m.MultiplyPoint3x4(raw.GetPosition(i)); tip = Mathf.Max(tip, p[i].z); }
                    int[] tris = raw.GetTriangles();
                    // Middle and half depth of the bar's cross-section at z.
                    (float mid, float half) Section(float z)
                    {
                        float lo = float.MaxValue, hi = float.MinValue;
                        for (int t = 0; t < tris.Length; t++)
                        {
                            Vector3 a = p[tris[t]], b = p[tris[t % 3 == 2 ? t - 2 : t + 1]];
                            if ((a.z - z) * (b.z - z) > 0f) continue;
                            float y0 = a.y, y1 = b.y;
                            if (Mathf.Abs(b.z - a.z) > 1e-6f) y0 = y1 = a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z);
                            lo = Mathf.Min(lo, Mathf.Min(y0, y1)); hi = Mathf.Max(hi, Mathf.Max(y0, y1));
                        }
                        return ((lo + hi) / 2f, (hi - lo) / 2f);
                    }
                    float zf = tip - RodFront, zb = tip - RodBack, most = 0f;
                    var (yf, hf) = Section(zf); var (yb, hb) = Section(zb);
                    var moved = new bool[n];
                    for (int i = 0; i < n; i++)
                    {
                        if (p[i].z >= zf || p[i].z <= zb) continue;
                        float along = (p[i].z - zb) / (zf - zb);
                        var (mid, half) = Section(p[i].z);
                        float dy = Mathf.Lerp(yb, yf, along) + (p[i].y - mid) / half * Mathf.Lerp(hb, hf, along) - p[i].y;
                        raw.SetPosition(i, raw.GetPosition(i) + inv.MultiplyVector(new Vector3(0f, dy, 0f)));
                        moved[i] = true; most = Mathf.Max(most, Mathf.Abs(dy));
                    }
                    result = raw.ToMesh(src.name + "_straight", keepReadable: true);
                    // The bow's shading goes with it; the rest keeps the stock normals.
                    Vector3[] stock = result.normals;
                    result.RecalculateNormals();
                    Vector3[] fresh = result.normals;
                    for (int i = 0; i < n; i++) if (moved[i]) stock[i] = fresh[i];
                    result.normals = stock;
                    result.UploadMeshData(markNoLongerReadable: true);
                    Loader.Log($"  {src.name}: rod straightened, bow of {most:F3} m taken out");
                }
                catch (Exception ex) { Loader.LogError($"{src.name}: could not straighten the rod: {ex}"); }
                RodCache[src] = result;
            }
            if (result == null) return false;
            mf.sharedMesh = result;
            return true;
        }

        private static void AddKept(List<int> keep, List<int> tris, List<Vector3> p, Func<Vector3, bool> stays)
        {
            for (int i = 0; i + 2 < tris.Count; i += 3)
                if (stays((p[tris[i]] + p[tris[i + 1]] + p[tris[i + 2]]) / 3f)) keep.AddRange(tris.GetRange(i, 3));
        }

        /// Splits the triangles crossing the plane p[axis] = at. New vertices go on p and, as interpolations, on recipes.
        private static List<int> Slice(List<int> tris, List<Vector3> p, List<(int a, int b, float t)> recipes, int axis, float at)
        {
            var output = new List<int>(tris.Count + 48);
            var edges = new Dictionary<(int, int), int>();
            int Side(int v) { float d = p[v][axis] - at; return d > 1e-5f ? 1 : d < -1e-5f ? -1 : 0; }
            int Cross(int i, int j)
            {
                int a = Math.Min(i, j), b = Math.Max(i, j);
                if (edges.TryGetValue((a, b), out int v)) return v;
                float t = (at - p[a][axis]) / (p[b][axis] - p[a][axis]);
                v = p.Count;
                p.Add(Vector3.LerpUnclamped(p[a], p[b], t));
                recipes.Add((a, b, t));
                edges[(a, b)] = v;
                return v;
            }
            for (int i = 0; i + 2 < tris.Count; i += 3)
            {
                int[] v = { tris[i], tris[i + 1], tris[i + 2] };
                int[] d = { Side(v[0]), Side(v[1]), Side(v[2]) };
                if (Mathf.Max(d) <= 0 || Mathf.Min(d) >= 0) { output.AddRange(v); continue; }
                int r = Array.IndexOf(d, 0);
                if (r >= 0)
                {
                    int a = v[r], b = v[(r + 1) % 3], c = v[(r + 2) % 3], x = Cross(b, c);
                    output.AddRange(new[] { a, b, x, a, x, c });
                }
                else
                {
                    r = d[0] == d[1] ? 2 : d[0] == d[2] ? 1 : 0; // the corner alone on its side
                    int a = v[r], b = v[(r + 1) % 3], c = v[(r + 2) % 3], x = Cross(a, b), y = Cross(c, a);
                    output.AddRange(new[] { a, x, y, x, b, c, x, c, y });
                }
            }
            return output;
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
