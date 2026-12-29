using System;
using System.Collections.Generic;
using HarmonyLib;
using Model;
using RollingStock;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Shortens a car body by cutting a band out of its middle (see docs/kitbash-anatomy.md, "Shortening cars").
    ///
    /// Body space: x across, y up, z along the car, origin at the car centre.
    ///   Above Floor: the band (Centre - HalfCut, Centre + HalfCut) is removed. Outside it everything moves in
    ///                rigidly by HalfCut (so the car stays centred on z = 0); inside it collapses onto z = Centre.
    ///                On the Pullmans Centre is 0 and HalfCut sits on a window post centre, so the two half-posts
    ///                either side of the band join into one whole post. With Slice, faces above Floor that cross the
    ///                band's planes are split there first, so a long face (a plain wall drawn as a few big triangles,
    ///                as on the late wooden caboose) keeps its texture scale instead of being squeezed unevenly.
    ///   Below Floor: the underframe (truss rods, queenposts, brake gear) is squeezed evenly between
    ///                +-SqueezeEnd and moves rigidly outboard of it, so bolsters and steps keep their shape.
    ///                Both maps agree outboard of SqueezeEnd, so ends and platforms stay in one piece.
    /// Transforms whose whole subtree lies beyond the band on one side and carry no mesh of their own (the
    /// animated doors, gates and handbrake) are moved rigidly instead, so they keep their hinges.
    /// The definition side (length, truckSeparation, seats, ladders) is done in Scripts/Data.rl.
    internal sealed class ShortenSpec
    {
        public float HalfCut, Floor, SqueezeEnd;
        public float Centre;   // band centre along the car (0 on the Pullmans)
        public bool Slice;     // split faces at the band's planes before remapping
        // A connected piece reaching this high is body all the way down, so siding that runs below Floor is cut
        // like the wall above it instead of being squeezed (0 = off).
        public float BodyIslandTop;
        // Click collider only: vertices below ColliderSkirt, at least SkirtX out and within SkirtZ of the centre (stock
        // coordinates), are raised to it (0 = off).
        public float ColliderSkirt, SkirtX, SkirtZ;
    }

    [HarmonyPatch(typeof(Car), "SetupTrucks")]
    internal static class CarShortenerPatch
    {
        /// Runs before the trucks, couplers and cut levers are added, so only the car's own model is under the body.
        /// Keep HalfCut in step with Scripts/Data.rl.
        internal static readonly Dictionary<string, ShortenSpec> Specs = new Dictionary<string, ShortenSpec>
        {
            // 20 windows -> 12: posts at 0, 0.886, 1.769, 2.632, 3.495, 4.357 m.
            // Slice and BodyIslandTop as on the caboose below: the panels under the windows are long faces that reach down to
            // y 1.06, past Floor. Without them the texture there was squeezed unevenly, which plain siding hid but peeling
            // paint (Years of Service) showed as chevrons towards the middle of the car (author, 2026-12-29).
            ["dibujaron/pb-pullman-lw-wood-19xx-16w-n3"] = new ShortenSpec { HalfCut = 1.769f, Floor = 1.15f, SqueezeEnd = 6.4f, Slice = true, BodyIslandTop = 2.0f },  // 16 windows, 53 ft
            ["dibujaron/pb-pullman-lw-wood-19xx-n3"] = new ShortenSpec { HalfCut = 3.4945f, Floor = 1.15f, SqueezeEnd = 6.4f, Slice = true, BodyIslandTop = 2.0f },     // 12 windows, 42 ft
            ["dibujaron/mwx-pullman-lw-wood-19xx-16w-n3"] = new ShortenSpec { HalfCut = 1.769f, Floor = 1.15f, SqueezeEnd = 6.4f, Slice = true, BodyIslandTop = 2.0f }, // MoW work car, 53 ft
            ["dibujaron/mwx-pullman-lw-wood-19xx-n3"] = new ShortenSpec { HalfCut = 3.4945f, Floor = 1.15f, SqueezeEnd = 6.4f, Slice = true, BodyIslandTop = 2.0f },    // MoW work car, 42 ft
            // Late wooden caboose, 34 ft -> 31 ft over the platforms, body 27 ft -> 24 ft (author, 2026-12-20, playthrough 1:
            // "late wooden is better, but it's long"). The stock body (z -4.15..4.15) has two windows at each end and a
            // plain pier between them under the cupola (z 0.09..1.67, off centre) and the stovepipe (z ~-1.25). The band
            // -0.95..-0.05 lies in that pier between the two, so the cupola and stove move rigidly and the windows end up
            // symmetric about the middle. Floor 1.18 is the level fewest faces cross (the sill quads, which stretch the
            // whole body, just shorten); the underframe squeezes inside the trucks (bolsters at +-3.08). The wall's lowest
            // plank course is one quad from y 0.95 to 1.24, the full length of the body, so it straddled that floor and
            // was only shortened, its planks out of line with the wall's (author, 2026-12-21). BodyIslandTop 2.0 makes
            // the whole wall shell (one piece, y 0.95..3.39) body, so that quad is sliced too; no face is left half
            // body inside the squeeze zone (checked on the mesh), so nothing tears.
            // Own ids (the old ne-caboose03-n3 etc. stay 34 ft for saves; see Data.rl's lateCaboose).
            ["dibujaron/ne-caboose03-31ft-n3"] = Caboose03,
            ["dibujaron/ne-caboose03-31ft-3ft6in"] = Caboose03,
            ["dibujaron/ne-caboose03-31ft-metre"] = Caboose03,
        };

        private static ShortenSpec Caboose03 => new ShortenSpec { Centre = -0.5f, HalfCut = 0.45f, Floor = 1.18f, SqueezeEnd = 2.6f, Slice = true, BodyIslandTop = 2.0f,
            // The stock collider's side walls (x +-1.48) run down to 0.04 m the whole length of the body, in front of both
            // trucks, so every click at a bearing (oil boxes at x 0.9..1.1) hit the body (author, playthrough 3,
            // 2026-12-21; the stock car has it too). They now stop at the sill, clear of the 0.84 m wheels.
            ColliderSkirt = 0.95f, SkirtX = 1.3f, SkirtZ = 4.2f };

        private static void Prefix(Car __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                // Other gauges of a shortened coach are cut the same way (their family's main is the 3 ft one).
                if (!Specs.TryGetValue(GaugeRegistration.ModelBase(id), out ShortenSpec spec)) return;
                CarShortener.Apply(__instance.BodyTransform, id, spec);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Shortening failed: {ex}");
            }
        }
    }

    internal static class CarShortener
    {
        private static readonly Dictionary<string, Mesh> Cache = new Dictionary<string, Mesh>();

        public static void Apply(Transform body, string carIdentifier, ShortenSpec spec)
        {
            int meshes = 0, moved = 0, failed = 0;
            foreach (Transform child in body)
                Process(body, child, spec, ref meshes, ref moved, ref failed);
            Loader.Log($"{carIdentifier}: shortened by {2f * spec.HalfCut:F2} m: {meshes} meshes remapped, {moved} groups moved, {failed} failed");
        }

        private static float BodyZ(float z, ShortenSpec s) =>
            z - s.Centre >= s.HalfCut ? z - s.HalfCut : z - s.Centre <= -s.HalfCut ? z + s.HalfCut : s.Centre;

        private static float UnderZ(float z, ShortenSpec s) =>
            Mathf.Abs(z) >= s.SqueezeEnd ? z - Mathf.Sign(z) * s.HalfCut : z * (s.SqueezeEnd - s.HalfCut) / s.SqueezeEnd;

        private static void Process(Transform body, Transform t, ShortenSpec spec, ref int meshes, ref int moved, ref int failed)
        {
            if (t.GetComponent<Wheelset>() != null) return;
            if (t.GetComponent<MeshFilter>() == null && t.childCount > 0 && SubtreeRange(body, t, out float lo, out float hi, out float yLo, out float yHi))
            {
                // Above the floor: beyond the band on one side moves by HalfCut. Wholly below it (brake rigging):
                // moves with the squeezed underframe at its middle, so it stays on its mountings.
                // Outboard of SqueezeEnd both maps are the same rigid shift, so a group out there moves whole even if it
                // reaches below the floor: the brake wheels on their long staffs. Remapping their mesh instead left the
                // hinge at the stock place, and setting the brake swung the wheel round it (author, 2026-12-21).
                float? shift = null;
                bool outboard = lo >= spec.SqueezeEnd || hi <= -spec.SqueezeEnd;
                if ((yLo >= spec.Floor || outboard) && (lo >= spec.Centre + spec.HalfCut || hi <= spec.Centre - spec.HalfCut))
                    shift = lo >= spec.Centre + spec.HalfCut ? -spec.HalfCut : spec.HalfCut;
                else if (yHi < spec.Floor)
                    shift = UnderZ((lo + hi) / 2f, spec) - (lo + hi) / 2f;
                if (shift != null)
                {
                    t.position += body.TransformVector(new Vector3(0f, 0f, shift.Value));
                    moved++;
                    return;
                }
            }
            MeshFilter mf = t.GetComponent<MeshFilter>();
            if (mf != null && mf.sharedMesh != null)
            {
                Mesh src = mf.sharedMesh;
                Mesh res = Remap(body, mf, spec, readable: false);
                if (res != null) { mf.sharedMesh = res; meshes++; } else failed++;
                MeshCollider mc = t.GetComponent<MeshCollider>();
                if (mc != null && mc.sharedMesh == src)
                {
                    Mesh col = Remap(body, mf, spec, readable: true, srcOverride: src);
                    if (col != null) mc.sharedMesh = col;
                }
            }
            foreach (Transform child in t)
                Process(body, child, spec, ref meshes, ref moved, ref failed);
        }

        private static bool SubtreeRange(Transform body, Transform t, out float lo, out float hi, out float yLo, out float yHi)
        {
            lo = float.MaxValue; hi = float.MinValue; yLo = float.MaxValue; yHi = float.MinValue;
            foreach (MeshFilter mf in t.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (mf.sharedMesh == null) continue;
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 a, out Vector3 b);
                lo = Mathf.Min(lo, a.z); hi = Mathf.Max(hi, b.z);
                yLo = Mathf.Min(yLo, a.y); yHi = Mathf.Max(yHi, b.y);
            }
            return lo <= hi;
        }

        private static Mesh Remap(Transform body, MeshFilter mf, ShortenSpec spec, bool readable, Mesh srcOverride = null)
        {
            Mesh src = srcOverride ?? mf.sharedMesh;
            Matrix4x4 bodyFromMesh = WheelsetNarrower.BodyFromMesh(body, mf);
            string key = src.GetInstanceID() + ":" + readable + ":" + spec.HalfCut + ":" + spec.Centre + ":" + spec.Slice + ":" + spec.BodyIslandTop + ":" + spec.ColliderSkirt + ":" + bodyFromMesh;
            if (Cache.TryGetValue(key, out Mesh cached)) return cached;
            Mesh res = null;
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                var pos = new List<Vector3>(raw.VertexCount);
                for (int v = 0; v < raw.VertexCount; v++) pos.Add(bodyFromMesh.MultiplyPoint3x4(raw.GetPosition(v)));
                var isBody = new List<bool>(raw.VertexCount);
                bool[] tall = null;
                if (spec.BodyIslandTop > 0f)
                {
                    int[] isl = WheelsetNarrower.FindIslands(pos.ToArray(), raw.GetTriangles());
                    var top = new Dictionary<int, float>();
                    for (int v = 0; v < isl.Length; v++)
                        top[isl[v]] = top.TryGetValue(isl[v], out float t) ? Mathf.Max(t, pos[v].y) : pos[v].y;
                    tall = new bool[isl.Length];
                    for (int v = 0; v < isl.Length; v++) tall[v] = top[isl[v]] >= spec.BodyIslandTop;
                }
                for (int v = 0; v < raw.VertexCount; v++) isBody.Add(pos[v].y >= spec.Floor || (tall != null && tall[v]));
                int added = 0;
                if (spec.Slice)
                {
                    List<int>[] tris = raw.GetSubMeshTriangles();
                    var recipes = new List<(int a, int b, float t)>();
                    SliceAt(tris, pos, isBody, recipes, spec.Centre - spec.HalfCut);
                    SliceAt(tris, pos, isBody, recipes, spec.Centre + spec.HalfCut);
                    if (recipes.Count > 0)
                    {
                        raw.AppendVertices(recipes);
                        raw.SetSubMeshTriangles(tris);
                        added = recipes.Count;
                    }
                }
                for (int v = 0; v < raw.VertexCount; v++)
                {
                    Vector3 p = pos[v];
                    if (readable && p.y < spec.ColliderSkirt && Mathf.Abs(p.x) >= spec.SkirtX && Mathf.Abs(p.z) <= spec.SkirtZ) p.y = spec.ColliderSkirt;
                    p.z = isBody[v] ? BodyZ(p.z, spec) : UnderZ(p.z, spec);
                    raw.SetPosition(v, meshFromBody.MultiplyPoint3x4(p));
                }
                if (added > 0) Loader.Log($"  shorten {src.name}: {added} vertices added by slicing");
                res = raw.ToMesh(src.name + "_short", readable);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Shorten mesh {src.name}: {ex.Message}");
            }
            Cache[key] = res;
            return res;
        }

        /// Splits the triangles lying wholly in the body (body[v]) that cross the plane z = zc (body space). New vertices
        /// on an edge are shared by the triangles on both sides, so the mesh stays joined. Like FrameBender.Split.
        private static void SliceAt(List<int>[] tris, List<Vector3> pos, List<bool> body, List<(int a, int b, float t)> recipes, float zc)
        {
            const float Eps = 1e-5f;
            var cache = new Dictionary<long, int>();
            int S(int v) { float d = pos[v].z - zc; return d > Eps ? 1 : d < -Eps ? -1 : 0; }
            int Cut(int i, int j)
            {
                int a = Math.Min(i, j), b = Math.Max(i, j);
                long key = ((long)a << 32) | (uint)b;
                if (cache.TryGetValue(key, out int v)) return v;
                float da = pos[a].z - zc, db = pos[b].z - zc;
                float t = da / (da - db);
                v = pos.Count;
                Vector3 p = Vector3.LerpUnclamped(pos[a], pos[b], t);
                p.z = zc;
                pos.Add(p);
                body.Add(true);
                recipes.Add((a, b, t));
                cache[key] = v;
                return v;
            }
            for (int s = 0; s < tris.Length; s++)
            {
                List<int> list = tris[s];
                if (list == null) continue;
                var output = new List<int>(list.Count + 64);
                for (int i = 0; i + 2 < list.Count; i += 3)
                {
                    int a = list[i], b = list[i + 1], c = list[i + 2];
                    bool above = body[a] && body[b] && body[c];
                    int sa = above ? S(a) : 0, sb = above ? S(b) : 0, sc = above ? S(c) : 0;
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
    }
}
