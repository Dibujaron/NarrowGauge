using System.Collections.Generic;
using System.Reflection;
using Game.State;
using HarmonyLib;
using Model;
using Track;
using UI.Common;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// A car on track of another gauge derails as soon as it moves. Runs where the game checks each car's
    /// curve speed (host only, throttled to 5 Hz per car), looking at both ends of the car's wheelbase.
    /// </summary>
    [HarmonyPatch(typeof(Car), "UpdateCurvatureForLocation")]
    internal static class WrongGaugeDerails
    {
        private const float MinSpeed = 0.1f; // m/s: settling at rest doesn't count

        static void Postfix(Car __instance)
        {
            if (!GaugeMap.AnyNonStandard && !CarGauges.AnyRegistered) return;
            if (!StateManager.IsHost || __instance.IsDerailed || System.Math.Abs(__instance.velocity) < MinSpeed) return;
            float car = CarGauges.Of(__instance);
            float track;
            if (!Mismatch(car, __instance.LocationF.segment, out track) && !Mismatch(car, __instance.LocationR.segment, out track)) return;
            __instance.ApplyDerailmentDelta(1f, "Wrong gauge: {0} car on {1} track", Gauges.Label(car), Gauges.Label(track));
        }

        private static bool Mismatch(float car, TrackSegment segment, out float track)
        {
            track = GaugeMap.InsideOf(segment);
            return segment != null && !Gauges.Same(car, track);
        }
    }

    /// <summary>The car placer refuses track of another gauge, the way it refuses occupied track.</summary>
    [HarmonyPatch(typeof(ConsistPlacer), "PlaceAt")]
    internal static class PlacerChecksGauge
    {
        private static readonly AccessTools.FieldRef<ConsistPlacer, List<CarDescriptor>> Descriptors =
            AccessTools.FieldRefAccess<ConsistPlacer, List<CarDescriptor>>("_descriptors");
        private static readonly AccessTools.FieldRef<ConsistPlacer, float> CutLength =
            AccessTools.FieldRefAccess<ConsistPlacer, float>("_cutLength");
        private static readonly FieldInfo LastLocation = AccessTools.Field(typeof(ConsistPlacer), "_lastLocation");
        private static readonly MethodInfo FinishPlacing = AccessTools.Method(typeof(ConsistPlacer), "FinishPlacing");

        static bool Prefix(ConsistPlacer __instance, Location loc)
        {
            if (!GaugeMap.AnyNonStandard && !CarGauges.AnyRegistered) return true;
            List<CarDescriptor> cars = Descriptors(__instance);
            if (cars == null || cars.Count == 0) return true;

            // The cut extends back from the clicked point; sample the track under it.
            var trackGauges = new List<float>();
            float length = CutLength(__instance);
            IGraphView graph = Graph.Shared.Current;
            for (float d = 0f; ; d += 5f)
            {
                float step = System.Math.Min(d, length);
                try
                {
                    float g = GaugeMap.InsideOf(graph.LocationByMoving(loc, -step).segment);
                    if (!trackGauges.Exists(x => Gauges.Same(x, g))) trackGauges.Add(g);
                }
                catch { /* off the end of the track: the game's own check reports that */ }
                if (step >= length) break;
            }

            foreach (CarDescriptor car in cars)
            {
                float carGauge = CarGauges.Of(car.DefinitionInfo);
                foreach (float t in trackGauges)
                {
                    if (Gauges.Same(carGauge, t)) continue;
                    Toast.Present($"{car.DefinitionInfo?.Metadata?.Name ?? "This car"} is {Gauges.Label(carGauge)} gauge; this track is {Gauges.Label(t)}.");
                    LastLocation.SetValue(__instance, null);
                    FinishPlacing.Invoke(__instance, new object[] { false });
                    return false;
                }
            }
            return true;
        }
    }
}
