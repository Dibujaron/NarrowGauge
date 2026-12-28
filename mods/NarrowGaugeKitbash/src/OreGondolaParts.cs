using System;
using HarmonyLib;
using Model;
using UnityEngine;
using UnityEngine.Rendering;

namespace NarrowGaugeKitbash
{
    /// Hangs OreGondolaShape on every drop-bottom gondola (all gauges) when its model loads.
    ///
    /// By SetupTrucks the game has given the car its own copies of its materials (ComponentHost.AdoptModel) but has not yet
    /// built its paint component, so parts that share the painted planks' material take the car's paint, wear and any later
    /// repaint with them.
    [HarmonyPatch(typeof(Car), "SetupTrucks")]
    internal static class OreGondolaParts
    {
        private const string OreGondola = "dibujaron/gb-gondola3-ore-n3";

        private static readonly AccessTools.FieldRef<Car, Renderer[]> BodyRenderers = AccessTools.FieldRefAccess<Car, Renderer[]>("_bodyRenderers");
        private static Mesh _mesh;

        private static void Prefix(Car __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (GaugeRegistration.ModelBase(id) != OreGondola) return;
                Attach(__instance, id);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Drop-bottom gondola parts failed: {ex}");
            }
        }

        private static void Attach(Car car, string id)
        {
            Renderer[] body = BodyRenderers(car);
            Renderer planks = Array.Find(body, r => r != null && r.name.StartsWith("Colorable", StringComparison.Ordinal));
            Renderer frame = Array.Find(body, r => r != null && r.name.StartsWith("Gondola03_Frame", StringComparison.Ordinal));
            if (planks == null || frame == null)
            {
                Loader.LogError($"{id}: stock gondola's planks or frame not found, so it gets no raised sides");
                return;
            }

            var go = new GameObject("NarrowGauge_DropBottom") { layer = planks.gameObject.layer };
            go.transform.SetParent(car.BodyTransform, worldPositionStays: false);
            go.AddComponent<MeshFilter>().sharedMesh = SharedMesh();
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterials = new[] { planks.sharedMaterial, frame.sharedMaterial };
            mr.shadowCastingMode = planks.shadowCastingMode;
            mr.receiveShadows = planks.receiveShadows;
            mr.renderingLayerMask = planks.renderingLayerMask;
            mr.lightProbeUsage = planks.lightProbeUsage;
            mr.reflectionProbeUsage = planks.reflectionProbeUsage;

            // Car.SetVisible turns exactly these off when the car is far away; left out, the boards would stay behind in mid-air.
            var all = new Renderer[body.Length + 1];
            body.CopyTo(all, 0);
            all[body.Length] = mr;
            BodyRenderers(car) = all;
        }

        private static Mesh SharedMesh()
        {
            if (_mesh != null) return _mesh;
            OreGondolaShape s = OreGondolaShape.Build();
            _mesh = new Mesh { name = "NarrowGauge_DropBottom", indexFormat = IndexFormat.UInt16, hideFlags = HideFlags.DontUnloadUnusedAsset };
            _mesh.SetVertices(s.Vertices);
            _mesh.SetNormals(s.Normals);
            _mesh.SetUVs(0, s.Uvs);
            _mesh.subMeshCount = s.Triangles.Length;
            for (int i = 0; i < s.Triangles.Length; i++) _mesh.SetTriangles(s.Triangles[i], i);
            _mesh.RecalculateBounds();
            _mesh.RecalculateTangents();
            Loader.Log($"Drop-bottom gondola: raised sides and winding gear built, {s.Vertices.Count} vertices");
            return _mesh;
        }
    }
}
