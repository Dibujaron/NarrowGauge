using System;
using System.Collections.Generic;
using BezierCurveMesh;
using HarmonyLib;
using Track;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Road crossings in the base game's world are "Crossing Pad" objects: a <see cref="TrackCurveMeshBuilder"/>
    /// on a track marker that bends a short plank-deck mesh along the track (<see cref="CurveMeshGenerator"/>), so a
    /// pad follows curves. The deck has flangeway gaps cut for standard gauge, so on narrow-gauge track the rails
    /// run across the planks. While a pad is generated, note its track's gauge; when the generator is handed the
    /// pad mesh, give it a copy with the gaps moved in to that gauge's rails (<see cref="CrossingPadMesh"/>).
    /// </summary>
    [HarmonyPatch(typeof(CurveMeshBuilderBase), nameof(CurveMeshBuilderBase.Generate), new Type[0])]
    internal static class CrossingPadGauge
    {
        internal const string ProfileName = "Crossing Pad";

        [ThreadStatic] internal static Gauge? Current;

        private static readonly AccessTools.FieldRef<CurveMeshBuilderBase, CurveMeshProfile> MeshProfile =
            AccessTools.FieldRefAccess<CurveMeshBuilderBase, CurveMeshProfile>("meshProfile");
        private static readonly AccessTools.FieldRef<CurveMeshBuilderBase, Renderer[]> Renderers =
            AccessTools.FieldRefAccess<CurveMeshBuilderBase, Renderer[]>("_renderers");

        static void Prefix(CurveMeshBuilderBase __instance)
        {
            Current = null;
            if (!GaugeMap.AnyNonStandard || !(__instance is TrackCurveMeshBuilder)) return;
            CurveMeshProfile profile = MeshProfile(__instance);
            if (profile == null || profile.name != ProfileName) return;
            Location? location = __instance.GetComponent<TrackMarker>()?.Location;
            if (location?.segment == null) return;
            Gauge gauge = GaugeMap.Of(location.Value.segment);
            if (!Gauges.IsStandard(gauge.Inside)) Current = gauge;
        }

        static void Finalizer() => Current = null;

        /// <summary>Rebuild the crossing pads already built when the map's gauges change (map load, editor).</summary>
        internal static void OnGaugesChanged()
        {
            foreach (TrackCurveMeshBuilder b in UnityEngine.Object.FindObjectsByType<TrackCurveMeshBuilder>(FindObjectsSortMode.None))
            {
                if (Renderers(b) == null) continue; // not built yet: culling builds it when it comes into view
                try { b.Generate(); }
                catch (Exception e) { Loader.LogError($"Crossing pad {b.name}: rebuild failed: {e}"); }
            }
        }
    }

    [HarmonyPatch(typeof(CurveMeshGenerator), nameof(CurveMeshGenerator.GenerateMeshAlongCurves))]
    internal static class CrossingPadMeshSwap
    {
        static void Prefix(ref Mesh segmentMesh, Vector3 vertexScale)
        {
            Gauge? gauge = CrossingPadGauge.Current;
            if (gauge == null || segmentMesh == null) return;
            Mesh regauged = CrossingPadMesh.For(segmentMesh, vertexScale, gauge.Value.Inside);
            if (regauged != null) segmentMesh = regauged;
        }
    }

    /// <summary>
    /// The pad mesh, regauged. Its cross-section (X across, metres after the profile's vertex scale): a centre plank
    /// to +-0.654, a flangeway gap from 0.669 to 0.80 with its floor 8.7 cm down, an outer plank from 0.816 to the
    /// edge at 1.31. Across the track, the centre plank narrows, the gaps move in by half the gauge difference, and
    /// the outer planks widen to keep the pad's edges where the road expects them.
    /// </summary>
    internal static class CrossingPadMesh
    {
        private const float CentreEnd = 0.60f;  // between the centre plank's seam (0.456) and its edge (0.654)
        private const float GapEnd = 0.90f;     // between the outer plank's inner edge (0.816) and its seam (1.076)
        private const float HalfWidth = 1.31f;

        private static readonly Dictionary<(int, int), Mesh> Cache = new Dictionary<(int, int), Mesh>();
        private static bool _warned;

        internal static Mesh For(Mesh source, Vector3 vertexScale, float inside)
        {
            var key = (source.GetInstanceID(), Mathf.RoundToInt(inside * 1000f));
            if (Cache.TryGetValue(key, out Mesh cached) && cached != null) return cached;

            float scale = vertexScale.x;
            float halfWidth = source.bounds.extents.x * scale;
            if (!source.isReadable || scale <= 0f || Mathf.Abs(halfWidth - HalfWidth) > 0.05f)
            {
                if (!_warned)
                    Loader.LogError($"Crossing pad mesh {source.name} is not the expected shape (half width {halfWidth:0.###} m); crossings keep standard-gauge flangeways");
                _warned = true;
                return null;
            }

            float shift = (Gauge.Standard.Inside - inside) / 2f;
            if (shift <= 0f || CentreEnd - shift < 0.05f) return null;

            Vector3[] vertices = source.vertices;
            for (int i = 0; i < vertices.Length; i++)
            {
                float x = vertices[i].x * scale;
                vertices[i].x = Mathf.Sign(x) * Across(Mathf.Abs(x), shift) / scale;
            }

            var mesh = new Mesh { name = source.name + " " + inside.ToString("0.###"), hideFlags = HideFlags.DontSave };
            if (source.indexFormat == UnityEngine.Rendering.IndexFormat.UInt32)
                mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.vertices = vertices;
            mesh.normals = source.normals;
            mesh.uv = source.uv;
            mesh.subMeshCount = source.subMeshCount;
            for (int s = 0; s < source.subMeshCount; s++) mesh.SetTriangles(source.GetTriangles(s), s);
            mesh.RecalculateBounds();
            Cache[key] = mesh;
            return mesh;
        }

        /// <summary>Distance from the centreline, standard-gauge pad to regauged pad: continuous, piecewise linear.</summary>
        private static float Across(float x, float shift)
        {
            if (x <= CentreEnd) return x * (CentreEnd - shift) / CentreEnd;
            if (x <= GapEnd) return x - shift;
            float from = GapEnd - shift;
            return from + (x - GapEnd) * (HalfWidth - from) / (HalfWidth - GapEnd);
        }
    }
}
