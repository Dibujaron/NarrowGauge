using System.Collections.Generic;
using HarmonyLib;
using Map.Runtime.MaskComponents;
using UnityEngine;

namespace UintahAndWestern
{
    /// Still water on lakes (punchlist "The lake ripples sideways", 2026-12-14). The game has no lake builtin, so a lake is
    /// drawn with wide 'river' builtins (tools/lake_to_map.py: lake-NAME-*, flat at the water level). Their water is
    /// NatureManufacture RAM splines, which write a flow vector into each vertex (mesh uv4, RamSpline.GenerateMesh:
    /// flowFlat across the width), and the water shader scrolls along it, so the lake streamed along each ribbon. On the
    /// lake tool's pieces (map ids lake-*: MapObjectSpawner names each object's GameObject by its id; flat creeks look
    /// the same by shape, so the id decides) the flow is zeroed after the mesh is built: the water stands still.
    ///
    /// Streaks (punchlist 63, author 2026-12-16 "lake looks... eh"): RAM's main UVs (mesh.uv, GenerateMesh) run along
    /// the spline in units of uvScale (3) x the ribbon's width, and across it 0..1/uvScale. A 20 m creek's texture tile is
    /// so ~60 m; a lake ribbon up to 466 m wide gets a 1.4 km tile, and its waves stretch into long streaks along the
    /// ribbon. On the lake pieces the main UVs are planar instead, x and z over TileMetres, a creek's scale.
    [HarmonyPatch(typeof(RamSpline), "GenerateMesh")]
    internal static class LakeWaterPatch
    {
        private const string Prefix_ = "lake-";
        private static readonly Dictionary<int, bool> _isLake = new Dictionary<int, bool>();
        private static bool _logged;
        private const float TileMetres = 60f;

        private static bool IsLake(RiverPath path)
        {
            int id = path.GetInstanceID();
            if (_isLake.TryGetValue(id, out bool lake)) return lake;
            lake = false;
            for (var t = path.transform; t != null; t = t.parent)
                if (t.name.StartsWith(Prefix_)) { lake = true; break; }
            _isLake[id] = lake;
            return lake;
        }

        private static void Postfix(RamSpline __instance, ref Mesh mesh)
        {
            try
            {
                if (mesh == null) return;
                var path = __instance.GetComponentInParent<RiverPath>();
                if (path == null || !IsLake(path)) return;
                mesh.uv4 = new Vector2[mesh.vertexCount];
                var v = mesh.vertices; var uv = new Vector2[v.Length];
                var tr = __instance.transform;
                for (int i = 0; i < v.Length; i++) { var w = tr.TransformPoint(v[i]); uv[i] = new Vector2(w.x / TileMetres, w.z / TileMetres); }
                mesh.uv = uv;   // planar, so ribbons of any width tile alike and meet without a seam
                if (!_logged) { _logged = true; Loader.Log($"Lake water: flow zeroed, planar {TileMetres} m UVs on {path.name} (map ids {Prefix_}*)"); }
            }
            catch (System.Exception ex) { Loader.LogError("Lake water failed. " + ex.Message); }
        }
    }
}
