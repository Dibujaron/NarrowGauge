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
    [HarmonyPatch(typeof(RamSpline), "GenerateMesh")]
    internal static class LakeWaterPatch
    {
        private const string Prefix_ = "lake-";
        private static readonly Dictionary<int, bool> _isLake = new Dictionary<int, bool>();
        private static bool _logged;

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
                if (!_logged) { _logged = true; Loader.Log($"Lake water: flow zeroed on {path.name} (map ids {Prefix_}*)"); }
            }
            catch (System.Exception ex) { Loader.LogError("Lake water failed. " + ex.Message); }
        }
    }
}
