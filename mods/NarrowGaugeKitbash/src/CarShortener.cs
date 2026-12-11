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
    ///   Above Floor: the band (-HalfCut, +HalfCut) is removed. Outside it everything moves in rigidly by
    ///                HalfCut; inside it collapses onto z = 0. HalfCut sits on a window post centre, so the
    ///                two half-posts either side of the band join into one whole post.
    ///   Below Floor: the underframe (truss rods, queenposts, brake gear) is squeezed evenly between
    ///                +-SqueezeEnd and moves rigidly outboard of it, so bolsters and steps keep their shape.
    ///                Both maps agree outboard of SqueezeEnd, so ends and platforms stay in one piece.
    /// Transforms whose whole subtree lies beyond the band on one side and carry no mesh of their own (the
    /// animated doors, gates and handbrake) are moved rigidly instead, so they keep their hinges.
    /// The definition side (length, truckSeparation, seats, ladders) is done in Scripts/Data.rl.
    internal sealed class ShortenSpec
    {
        public float HalfCut, Floor, SqueezeEnd;
    }

    [HarmonyPatch(typeof(Car), "SetupTrucks")]
    internal static class CarShortenerPatch
    {
        /// Runs before the trucks, couplers and cut levers are added, so only the car's own model is under the body.
        /// Keep HalfCut in step with Scripts/Data.rl.
        internal static readonly Dictionary<string, ShortenSpec> Specs = new Dictionary<string, ShortenSpec>
        {
            // 20 windows -> 12: posts at 0, 0.886, 1.769, 2.632, 3.495, 4.357 m.
            ["dibujaron/pb-pullman-lw-wood-19xx-16w-n3"] = new ShortenSpec { HalfCut = 1.769f, Floor = 1.15f, SqueezeEnd = 6.4f },  // 16 windows, 53 ft
            ["dibujaron/pb-pullman-lw-wood-19xx-n3"] = new ShortenSpec { HalfCut = 3.4945f, Floor = 1.15f, SqueezeEnd = 6.4f },     // 12 windows, 42 ft
            ["dibujaron/mwx-pullman-lw-wood-19xx-16w-n3"] = new ShortenSpec { HalfCut = 1.769f, Floor = 1.15f, SqueezeEnd = 6.4f }, // MoW work car, 53 ft
            ["dibujaron/mwx-pullman-lw-wood-19xx-n3"] = new ShortenSpec { HalfCut = 3.4945f, Floor = 1.15f, SqueezeEnd = 6.4f },    // MoW work car, 42 ft
        };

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
            Mathf.Abs(z) >= s.HalfCut ? z - Mathf.Sign(z) * s.HalfCut : 0f;

        private static float UnderZ(float z, ShortenSpec s) =>
            Mathf.Abs(z) >= s.SqueezeEnd ? z - Mathf.Sign(z) * s.HalfCut : z * (s.SqueezeEnd - s.HalfCut) / s.SqueezeEnd;

        private static void Process(Transform body, Transform t, ShortenSpec spec, ref int meshes, ref int moved, ref int failed)
        {
            if (t.GetComponent<Wheelset>() != null) return;
            if (t.GetComponent<MeshFilter>() == null && t.childCount > 0 && SubtreeZRange(body, t, out float lo, out float hi)
                && (lo >= spec.HalfCut || hi <= -spec.HalfCut))
            {
                float shift = lo >= spec.HalfCut ? -spec.HalfCut : spec.HalfCut;
                t.position += body.TransformVector(new Vector3(0f, 0f, shift));
                moved++;
                return;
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

        private static bool SubtreeZRange(Transform body, Transform t, out float lo, out float hi)
        {
            lo = float.MaxValue; hi = float.MinValue;
            foreach (MeshFilter mf in t.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (mf.sharedMesh == null) continue;
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 a, out Vector3 b);
                lo = Mathf.Min(lo, a.z); hi = Mathf.Max(hi, b.z);
            }
            return lo <= hi;
        }

        private static Mesh Remap(Transform body, MeshFilter mf, ShortenSpec spec, bool readable, Mesh srcOverride = null)
        {
            Mesh src = srcOverride ?? mf.sharedMesh;
            Matrix4x4 bodyFromMesh = WheelsetNarrower.BodyFromMesh(body, mf);
            string key = src.GetInstanceID() + ":" + readable + ":" + spec.HalfCut + ":" + bodyFromMesh;
            if (Cache.TryGetValue(key, out Mesh cached)) return cached;
            Mesh res = null;
            try
            {
                RawMesh raw = RawMesh.Read(src);
                Matrix4x4 meshFromBody = bodyFromMesh.inverse;
                for (int v = 0; v < raw.VertexCount; v++)
                {
                    Vector3 p = bodyFromMesh.MultiplyPoint3x4(raw.GetPosition(v));
                    p.z = p.y < spec.Floor ? UnderZ(p.z, spec) : BodyZ(p.z, spec);
                    raw.SetPosition(v, meshFromBody.MultiplyPoint3x4(p));
                }
                res = raw.ToMesh(src.name + "_short", readable);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Shorten mesh {src.name}: {ex.Message}");
            }
            Cache[key] = res;
            return res;
        }
    }
}
