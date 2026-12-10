using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using Track;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// The highlight drawn over selected track, spans and paths is a fixed 2.2 m wide (a little inside the
    /// standard tie ends). Narrow it with the ties. In BuildIndicatorMesh each profile point's x literal is the
    /// float loaded straight after the array index, so scale exactly those.
    /// </summary>
    [HarmonyPatch]
    internal static class IndicatorWidth
    {
        static MethodBase TargetMethod() => AccessTools.Method("Track.TrackMeshBuilder:BuildIndicatorMesh");

        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var scale = AccessTools.Method(typeof(GaugeScope), nameof(GaugeScope.ScaleByTie));
            var list = instructions.ToList();
            int replaced = 0;
            for (int i = 1; i < list.Count; i++)
            {
                // The profile ends where the extrude call's arguments begin (ProfileScale.Static(1f), then
                // CapMode and 1f, which look like a profile width).
                if (list[i].operand is MethodInfo m && m.DeclaringType?.Name == "ProfileScale") break;
                if (list[i].opcode != OpCodes.Ldc_R4 || !IsLdcI4(list[i - 1].opcode)) continue;
                list.Insert(i + 1, new CodeInstruction(OpCodes.Call, scale));
                replaced++;
            }
            if (replaced != 6) Loader.LogError($"IndicatorWidth: expected 6 profile widths in BuildIndicatorMesh, found {replaced}");
            return list;
        }

        private static bool IsLdcI4(OpCode op) =>
            op == OpCodes.Ldc_I4 || op == OpCodes.Ldc_I4_S || op == OpCodes.Ldc_I4_0 || op == OpCodes.Ldc_I4_1 ||
            op == OpCodes.Ldc_I4_2 || op == OpCodes.Ldc_I4_3 || op == OpCodes.Ldc_I4_4 || op == OpCodes.Ldc_I4_5 ||
            op == OpCodes.Ldc_I4_6 || op == OpCodes.Ldc_I4_7 || op == OpCodes.Ldc_I4_8;
    }

    [HarmonyPatch]
    internal static class SegmentIndicatorScope
    {
        static MethodBase TargetMethod() => AccessTools.Method("UI.SegmentIndicatorController:BuildSegmentIndicatorMesh");
        static void Prefix(TrackSegment segment) => GaugeScope.Push(GaugeMap.Of(segment));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch]
    internal static class PathIndicatorScope
    {
        static MethodBase TargetMethod() => AccessTools.Method("UI.SegmentIndicatorController:BuildPathIndicatorMesh");
        static void Prefix(IReadOnlyList<Location> path) =>
            GaugeScope.Push(GaugeMap.Of(path != null && path.Count > 0 ? path[0].segment : null));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch(typeof(TrackSpan), nameof(TrackSpan.BuildMesh))]
    internal static class SpanIndicatorScope
    {
        static void Prefix(TrackSpan __instance) =>
            GaugeScope.Push(GaugeMap.Of((__instance.lower ?? __instance.upper)?.segment));
        static void Finalizer() => GaugeScope.Pop();
    }
}
