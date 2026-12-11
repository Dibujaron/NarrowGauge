using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Core;
using HarmonyLib;
using Helpers;
using Track;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// The turntable bridge is a prefab whose rails are baked into its mesh at standard gauge: the last submesh of
    /// each LOD, drawn with the "Track" material (rails and their plates). The mesh is not CPU-readable, so it
    /// can't be reshaped. On a bridge of another gauge, stop drawing that submesh (a renderer with fewer
    /// materials than submeshes skips the extra ones) and lay new rails with the game's rail extruder, as
    /// children of the LOD0 object so they turn with the bridge. The deck has open slots where the standard rails
    /// sat, showing a solid bed of ties; plank those over (<see cref="BridgeDeck"/>) and set the new rails on
    /// plates on the deck.
    /// </summary>
    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateTurntableObject))]
    internal static class TurntableBridgeRails
    {
        private const string RailMaterialName = "Track";
        // Rail ends in the bridge mesh: its local Y runs along the bridge (+-14.9 m), Z is up with the rail tops at 0.
        private const float HalfLength = 14.9f;

        static void Postfix(Turntable turntable, GameObject __result)
        {
            if (__result == null || !GaugeMap.AnyNonStandard) return;
            Gauge gauge = turntable.BridgeSegment != null
                ? GaugeMap.Of(turntable.BridgeSegment)
                : Gauges.WithInside(GaugeMap.DefaultInside);
            if (Gauges.Same(gauge.Inside, Gauge.Standard.Inside)) return;

            Material railMaterial = null, deckMaterial = null;
            Transform railParent = null;
            foreach (MeshRenderer r in __result.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material[] mats = r.sharedMaterials;
                int n = mats.Length;
                if (n < 2 || mats[n - 1] == null || mats[n - 1].name != RailMaterialName) continue;
                if (railMaterial == null || r.name.EndsWith("LOD0"))
                {
                    railMaterial = mats[n - 1];
                    deckMaterial = mats[0];
                    railParent = r.transform;
                }
                r.sharedMaterials = mats.Take(n - 1).ToArray();
            }
            if (railParent == null)
            {
                Loader.LogError($"Turntable {turntable.id}: no rail submesh found on the bridge model; its rails stay standard gauge");
                return;
            }

            // Build along +Z with Y up, then turn that frame into the mesh's (Y along, Z up).
            var a = new Vector3(0f, 0f, -HalfLength);
            var b = new Vector3(0f, 0f, HalfLength);
            var curve = new BezierCurve(new[] { a, Vector3.Lerp(a, b, 1f / 3f), Vector3.Lerp(a, b, 2f / 3f), b }, Vector3.up, Vector3.up);
            SwitchGeometry.RailLineCurves rails = SwitchGeometry.MakeTrackLineSegments(curve, gauge, 0f);
            object scale = ProfileScaleStatic.Invoke(null, new object[] { 1f });

            var root = new GameObject("NarrowGauge Bridge Rails") { hideFlags = HideFlags.DontSave, layer = railParent.gameObject.layer };
            root.transform.SetParent(railParent, false);
            root.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            AddRail(root, "L", BuildRail(rails.left, gauge, scale), railMaterial);
            AddRail(root, "R", BuildRail(rails.right, gauge, scale), railMaterial);

            // Deck patches and plates are built straight in the mesh's frame.
            var deck = new GameObject("NarrowGauge Bridge Deck") { hideFlags = HideFlags.DontSave, layer = railParent.gameObject.layer };
            deck.transform.SetParent(railParent, false);
            AddRail(deck, "Planks", BridgeDeck.Planks(), deckMaterial);
            AddRail(deck, "Plates", BridgeDeck.Plates(gauge.Inside / 2f + gauge.HeadWidth / 2f), railMaterial);
        }

        // TrackMeshBuilder is internal to the game.
        private static readonly Type MeshBuilder = AccessTools.TypeByName("Track.TrackMeshBuilder");
        private static readonly MethodInfo BuildStockRailMesh = AccessTools.Method(MeshBuilder, "BuildStockRailMesh");
        private static readonly MethodInfo ProfileScaleStatic =
            AccessTools.Method(AccessTools.Inner(MeshBuilder, "ProfileScale"), "Static");

        private static Mesh BuildRail(LineCurve rail, Gauge gauge, object scale) =>
            (Mesh)BuildStockRailMesh.Invoke(null, new object[] { rail, Vector3.zero, gauge, scale, 0f });

        private static void AddRail(GameObject root, string name, Mesh mesh, Material material)
        {
            var go = new GameObject(name) { hideFlags = HideFlags.DontSave, layer = root.layer };
            go.transform.SetParent(root.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = material;
            go.AddComponent<MeshDestroyer>().mesh = mesh;
        }

        /// <summary>Rebuild turntable models when the map's gauges change (map editor), so the rails follow.</summary>
        internal static void OnGaugesChanged()
        {
            Graph graph = Graph.Shared;
            if (graph == null) return;
            foreach (Turntable t in graph.Turntables.ToList()) t.InvalidateModel();
        }
    }

    /// <summary>
    /// Geometry for a narrow-gauge turntable bridge, in the bridge mesh's frame (X across, Y along, Z up, rail
    /// tops at 0). Dimensions and texture coordinates are taken from the game's 30 m bridge model: deck planks
    /// 0.15 m wide with 1 cm gaps, tops at -0.15 m, running +-14.93 m; the standard rails' slots run from 0.475 m
    /// to 1.07 m off the centreline.
    /// </summary>
    internal static class BridgeDeck
    {
        private const float DeckTop = -0.15f;
        private const float PlankBottom = -0.2f;
        private const float DeckHalfLength = 14.93f;
        private const float PlankWidth = 0.15f;
        private const float SlotInner = 0.485f, SlotOuter = 1.06f;

        // Each plank in the atlas is a strip: u runs along it from the bridge centre (0.0012 + 0.0625/m), and a
        // band of v 0.0094 tall runs across it. These are the bands of the model's own deck planks.
        private static readonly float[] PlankBands = { 0.0568f, 0.0675f, 0.0783f, 0.0890f, 0.0997f, 0.1105f, 0.1213f, 0.1321f, 0.1428f, 0.1535f };
        private const float BandHeight = 0.0094f;

        internal static Mesh Planks()
        {
            var m = new MeshParts();
            int band = 0;
            foreach (float side in new[] { -1f, 1f })
            for (float x0 = SlotInner; x0 < SlotOuter - 0.02f; x0 += PlankWidth + 0.01f)
            {
                float x1 = Mathf.Min(x0 + PlankWidth, SlotOuter);
                float xa = side * x0, xb = side * x1;
                foreach (float half in new[] { -1f, 1f })
                {
                    float v0 = PlankBands[band++ % PlankBands.Length];
                    float v1 = v0 + BandHeight * (x1 - x0) / PlankWidth;
                    float uEnd = 0.0012f + 0.0625f * DeckHalfLength;
                    float yEnd = half * DeckHalfLength;
                    var centre = new Vector3((xa + xb) / 2f, yEnd / 2f, (DeckTop + PlankBottom) / 2f);
                    // Top.
                    m.Quad(centre,
                        new Vector3(xa, 0f, DeckTop), new Vector2(0.0012f, v0),
                        new Vector3(xb, 0f, DeckTop), new Vector2(0.0012f, v1),
                        new Vector3(xb, yEnd, DeckTop), new Vector2(uEnd, v1),
                        new Vector3(xa, yEnd, DeckTop), new Vector2(uEnd, v0));
                    // End grain at the bridge end, and the two long sides (seen through the gaps).
                    m.Quad(centre,
                        new Vector3(xa, yEnd, DeckTop), new Vector2(uEnd, v0),
                        new Vector3(xb, yEnd, DeckTop), new Vector2(uEnd, v1),
                        new Vector3(xb, yEnd, PlankBottom), new Vector2(uEnd - 0.003f, v1),
                        new Vector3(xa, yEnd, PlankBottom), new Vector2(uEnd - 0.003f, v0));
                    foreach (float x in new[] { xa, xb })
                        m.Quad(centre,
                            new Vector3(x, 0f, DeckTop), new Vector2(0.0012f, v0),
                            new Vector3(x, yEnd, DeckTop), new Vector2(uEnd, v0),
                            new Vector3(x, yEnd, PlankBottom), new Vector2(uEnd, v0 + 0.002f),
                            new Vector3(x, 0f, PlankBottom), new Vector2(0.0012f, v0 + 0.002f));
                }
            }
            return m.Build("NarrowGauge Bridge Planks");
        }

        // Plate cross-section (offset from the rail centre, height): a low ridge resting on the deck, like the
        // model's own plates but sized for the narrower rail spacing. v is the matching band of the plate texture.
        private static readonly Vector2[] PlateSection =
        {
            new Vector2(-0.17f, DeckTop - 0.005f), new Vector2(-0.17f, DeckTop), new Vector2(-0.09f, DeckTop + 0.012f),
            new Vector2(0.09f, DeckTop + 0.012f), new Vector2(0.17f, DeckTop), new Vector2(0.17f, DeckTop - 0.005f),
        };
        private static readonly float[] PlateSectionV = { 0.6903f, 0.687f, 0.5806f, 0.4618f, 0.3553f, 0.352f };
        private const float PlateLength = 0.16f, PlateFirst = -14.882f, PlateLast = 14.722f;
        private const int PlateCount = 90;

        internal static Mesh Plates(float railCentre)
        {
            var m = new MeshParts();
            float pitch = (PlateLast - PlateFirst) / (PlateCount - 1);
            foreach (float side in new[] { -1f, 1f })
            for (int i = 0; i < PlateCount; i++)
            {
                float xc = side * railCentre, y0 = PlateFirst + i * pitch, y1 = y0 + PlateLength;
                var centre = new Vector3(xc, (y0 + y1) / 2f, DeckTop - 0.005f);
                for (int k = 0; k + 1 < PlateSection.Length; k++)
                {
                    Vector2 p = PlateSection[k], q = PlateSection[k + 1];
                    m.Quad(centre,
                        new Vector3(xc + p.x, y0, p.y), new Vector2(0.1216f, PlateSectionV[k]),
                        new Vector3(xc + q.x, y0, q.y), new Vector2(0.1216f, PlateSectionV[k + 1]),
                        new Vector3(xc + q.x, y1, q.y), new Vector2(0.2272f, PlateSectionV[k + 1]),
                        new Vector3(xc + p.x, y1, p.y), new Vector2(0.2272f, PlateSectionV[k]));
                }
                foreach (float y in new[] { y0, y1 })
                {
                    var pts = PlateSection.Select(p => new Vector3(xc + p.x, y, p.y)).ToArray();
                    var uvs = PlateSection.Select(p => new Vector2(
                        0.1665f + (p.y - (DeckTop - 0.005f)) / 0.017f * 0.0279f,
                        0.0253f + (p.x + 0.17f) / 0.34f * 0.5573f)).ToArray();
                    for (int k = 1; k + 1 < pts.Length; k++)
                        m.Tri(centre, pts[0], uvs[0], pts[k], uvs[k], pts[k + 1], uvs[k + 1]);
                }
            }
            return m.Build("NarrowGauge Bridge Plates");
        }

        /// <summary>Flat-shaded triangles, each wound to face away from a point inside its solid.</summary>
        private sealed class MeshParts
        {
            private readonly List<Vector3> _v = new List<Vector3>();
            private readonly List<Vector2> _uv = new List<Vector2>();
            private readonly List<int> _t = new List<int>();

            internal void Tri(Vector3 inside, Vector3 a, Vector2 ua, Vector3 b, Vector2 ub, Vector3 c, Vector2 uc)
            {
                // The model's own faces wind so that cross(b - a, c - a) points out.
                if (Vector3.Dot(Vector3.Cross(b - a, c - a), (a + b + c) / 3f - inside) < 0f)
                {
                    (b, c) = (c, b);
                    (ub, uc) = (uc, ub);
                }
                int i = _v.Count;
                _v.Add(a); _v.Add(b); _v.Add(c);
                _uv.Add(ua); _uv.Add(ub); _uv.Add(uc);
                _t.Add(i); _t.Add(i + 1); _t.Add(i + 2);
            }

            internal void Quad(Vector3 inside, Vector3 a, Vector2 ua, Vector3 b, Vector2 ub, Vector3 c, Vector2 uc, Vector3 d, Vector2 ud)
            {
                Tri(inside, a, ua, b, ub, c, uc);
                Tri(inside, a, ua, c, uc, d, ud);
            }

            internal Mesh Build(string name)
            {
                var mesh = new Mesh { name = name };
                if (_v.Count > 65000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
                mesh.SetVertices(_v);
                mesh.SetUVs(0, _uv);
                mesh.SetTriangles(_t, 0);
                mesh.RecalculateNormals();
                mesh.RecalculateTangents();
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}
