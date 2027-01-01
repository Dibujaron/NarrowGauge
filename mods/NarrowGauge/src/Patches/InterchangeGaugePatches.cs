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
    internal static class InterchangeOfSameGauge
    {
        private static MethodBase ReachableFrom(System.Type from) => // an internal class, with one overload for a place and one for a car
            AccessTools.Method(AccessTools.TypeByName("Model.Ops.InterchangeReachability"), "ReachableFrom",
                new[] { from, typeof(IReadOnlyList<Interchange>) });

        [HarmonyPatch]
        internal static class ForPlace
        {
            static MethodBase TargetMethod() => ReachableFrom(typeof(OpsCarPosition));

            static void Postfix(OpsCarPosition position, ref List<Interchange> __result)
            {
                if (Applies(__result)) __result = OfGauge(__result, GaugesOf(position.Spans));
            }
        }

        [HarmonyPatch]
        internal static class ForCar
        {
            static MethodBase TargetMethod() => ReachableFrom(typeof(Location));

            static void Postfix(Location location, ref List<Interchange> __result)
            {
                if (Applies(__result) && location.segment != null)
                    __result = OfGauge(__result, new List<float> { GaugeMap.InsideOf(location.segment) });
            }
        }

        private static bool Applies(List<Interchange> found) => found != null && found.Count > 1 && GaugeMap.AnyNonStandard;

        private static List<Interchange> OfGauge(List<Interchange> found, List<float> gauges)
        {
            List<Interchange> same = found
                .Where(i => GaugesOf(i.TrackSpans).Any(a => gauges.Any(b => Gauges.Same(a, b)))).ToList();
            return same.Count > 0 ? same : found;
        }

        /// <summary>The gauge of each span that has track: a place can have spans on more than one gauge.</summary>
        private static List<float> GaugesOf(IEnumerable<TrackSpan> spans) => (spans ?? Enumerable.Empty<TrackSpan>())
            .Select(s => (s?.lower ?? s?.upper)?.segment).Where(s => s != null).Select(GaugeMap.InsideOf).ToList();
    }
}
