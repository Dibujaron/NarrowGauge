using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Model.Ops;
using Track;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Industries order from, and ship to, an interchange on track of their own gauge. The game takes turns between all
    /// the interchanges the track connects to, whatever their gauge, so on a map whose gauges meet, a narrow-gauge
    /// industry's orders could go to a standard-gauge interchange, which spawned loaded cars there while the home
    /// fleet's cars stood waiting (a player's report, 2026-12-31). Both of the game's interchange pickers
    /// (TryGetInterchangeForPosition, TryGetInterchangeForCar) start from this list.
    ///
    /// With no interchange of the right gauge the list is left as it was, so a map with a single interchange works as before.
    /// </summary>
    [HarmonyPatch]
    internal static class InterchangeOfSameGauge
    {
        static IEnumerable<MethodBase> TargetMethods() => // an internal class: one overload for a place, one for a car
            AccessTools.GetDeclaredMethods(AccessTools.TypeByName("Model.Ops.InterchangeReachability"))
                .Where(m => m.Name == "ReachableFrom");

        static void Postfix(object __0, ref List<Interchange> __result)
        {
            if (__result == null || __result.Count < 2 || !GaugeMap.AnyNonStandard) return;
            List<float> gauges = __0 is OpsCarPosition position ? GaugesOf(position.Spans)
                : __0 is Location location && location.segment != null ? new List<float> { GaugeMap.InsideOf(location.segment) }
                : null;
            if (gauges == null || gauges.Count == 0) return;
            List<Interchange> same = __result
                .Where(i => GaugesOf(i.TrackSpans).Any(a => gauges.Any(b => Gauges.Same(a, b)))).ToList();
            if (same.Count > 0) __result = same;
        }

        /// <summary>The gauge of each span that has track: a place can have spans on more than one gauge.</summary>
        private static List<float> GaugesOf(IEnumerable<TrackSpan> spans) => (spans ?? Enumerable.Empty<TrackSpan>())
            .Select(s => (s?.lower ?? s?.upper)?.segment).Where(s => s != null).Select(GaugeMap.InsideOf).ToList();
    }
}
