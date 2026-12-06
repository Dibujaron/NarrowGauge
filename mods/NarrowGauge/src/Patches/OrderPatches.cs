using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Core.Random;
using HarmonyLib;
using Helpers;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;
using Model.Ops;
using Model.Ops.Definition;
using Track;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Industries order cars of the gauge of their own track. While an industry builds a car for an order,
    /// the gauge of the order's destination track is in scope, and the game's random pick of a car
    /// definition (PrefabStoreExtensions.Random) only considers cars of that gauge. If none of the right type
    /// exists, the order fails with the game's own "could not order cars" message, rather than delivering a
    /// car that can't run there.
    /// </summary>
    [HarmonyPatch(typeof(IndustryContext), "TryCreateCarDescriptorForOrder")]
    internal static class OrderGaugeScope
    {
        [ThreadStatic] internal static float? Required;

        private static readonly FieldInfo IndustryComponentField = AccessTools.Field(typeof(IndustryContext), "_industryComponent");

        static void Prefix(IndustryContext __instance, Order order, out float? __state)
        {
            __state = Required;
            if (!GaugeMap.AnyNonStandard && !CarGauges.AnyRegistered) return;
            IEnumerable<TrackSpan> spans = order.Destination.Spans;
            if (spans == null || !spans.Any())
                spans = (IndustryComponentField.GetValue(__instance) as IndustryComponent)?.TrackSpans;
            Required = GaugeOf(spans);
        }

        static void Finalizer(float? __state) => Required = __state;

        /// <summary>The gauge of the first span with track; standard if there is none.</summary>
        internal static float GaugeOf(IEnumerable<TrackSpan> spans)
        {
            foreach (TrackSpan span in spans ?? Enumerable.Empty<TrackSpan>())
            {
                TrackSegment seg = (span?.lower ?? span?.upper)?.segment;
                if (seg != null) return GaugeMap.InsideOf(seg);
            }
            return Gauges.Standard.Inside;
        }
    }

    [HarmonyPatch(typeof(PrefabStoreExtensions), nameof(PrefabStoreExtensions.Random))]
    internal static class RandomCarOfGauge
    {
        /// <summary>The game's pick, with cars of other gauges left out. Same ordering and distribution.</summary>
        static bool Prefix(IContentLibrary library, CarTypeFilter carTypeFilter, Load load,
            IndustryContext.CarSizePreference sizePreference, IRandom rnd, ref TypedContainerItem<CarDefinition> __result)
        {
            float? gauge = OrderGaugeScope.Required;
            if (gauge == null) return true;
            List<TypedContainerItem<CarDefinition>> list = library.AllCarDefinitionInfos
                .Where(p => carTypeFilter.Matches(p.Definition.CarType)
                            && (load == null || p.Definition.TryGetLoadSlotIndex(load, out _))
                            && Gauges.Same(CarGauges.Of(p), gauge.Value))
                .OrderBy(p => p.Definition.WeightEmpty)
                .ToList();
            if (list.Count == 0)
                throw new ArgumentException($"No {Gauges.Label(gauge.Value)} gauge car for {carTypeFilter}" +
                                            (load == null ? "" : $" with a load slot for {load.id}"), nameof(carTypeFilter));
            float centre;
            switch (sizePreference)
            {
                case IndustryContext.CarSizePreference.Small: centre = 0.2f; break;
                case IndustryContext.CarSizePreference.Medium: centre = 0.4f; break;
                case IndustryContext.CarSizePreference.Large: centre = 0.6f; break;
                case IndustryContext.CarSizePreference.ExtraLarge: centre = 0.8f; break;
                default: centre = 0.5f; break;
            }
            __result = list.RandomElementUsingNormalDistribution(centre, rnd);
            return false;
        }
    }
}

namespace NarrowGauge.Patches
{
    using Model;
    using Model.Ops.AutoDestinations;

    internal static class DestinationGauge
    {
        internal static bool Active => GaugeMap.AnyNonStandard || CarGauges.AnyRegistered;

        internal static bool Fits(float carGauge, IEnumerable<TrackSpan> spans) =>
            spans == null || !spans.Any() || Gauges.Same(carGauge, OrderGaugeScope.GaugeOf(spans));

        internal static float GaugeOf(IOpsCar car)
        {
            if (car is Car c) return CarGauges.Of(c);
            return TrainController.Shared != null && TrainController.Shared.TryGetCarForId(car.Id, out Car found)
                ? CarGauges.Of(found) : Gauges.Standard.Inside;
        }
    }

    /// <summary>A car can only be waybilled to track of its own gauge.</summary>
    [HarmonyPatch(typeof(OpsController), nameof(OpsController.CanWaybillTo))]
    internal static class WaybillChecksGauge
    {
        static void Postfix(Car car, OpsCarPosition destination, ref bool __result)
        {
            if (!__result || !DestinationGauge.Active) return;
            if (!DestinationGauge.Fits(CarGauges.Of(car), destination.Spans)) __result = false;
        }
    }

    /// <summary>The auto-destination picker leaves out industries on track of another gauge.</summary>
    [HarmonyPatch(typeof(AutoDestinationOptionSet), nameof(AutoDestinationOptionSet.Build))]
    internal static class AutoDestinationChecksGauge
    {
        static void Postfix(IOpsCar car, ref AutoDestinationOptionSet __result)
        {
            if (__result == null || !DestinationGauge.Active) return;
            float gauge = DestinationGauge.GaugeOf(car);
            var available = __result.Available.Where(o => DestinationGauge.Fits(gauge, o.Component?.TrackSpans)).ToList();
            var unavailable = __result.Unavailable.Where(u => DestinationGauge.Fits(gauge, u.Option.Component?.TrackSpans)).ToList();
            if (available.Count == __result.Available.Count && unavailable.Count == __result.Unavailable.Count) return;
            __result = new AutoDestinationOptionSet(available, unavailable, __result.WorkCars);
        }
    }
}
