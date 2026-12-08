using System;
using System.Collections.Generic;
using Model;
using Model.Definition;
using Model.Definition.Data;

namespace NarrowGauge
{
    /// <summary>
    /// The gauge each car definition runs on. Mods register their narrow cars (TrackGauge.SetCarGauge);
    /// anything unregistered is standard gauge.
    /// </summary>
    internal static class CarGauges
    {
        private static readonly Dictionary<string, float> ByDefinition = new Dictionary<string, float>(StringComparer.Ordinal);

        internal static bool AnyRegistered { get; private set; }

        internal static void Set(string definitionIdentifier, float gauge)
        {
            if (string.IsNullOrEmpty(definitionIdentifier)) throw new ArgumentException("definition identifier required");
            lock (ByDefinition)
            {
                if (Gauges.IsStandard(gauge)) ByDefinition.Remove(definitionIdentifier);
                else ByDefinition[definitionIdentifier] = gauge;
                AnyRegistered = ByDefinition.Count > 0;
            }
            // Prices of narrow-gauge freight cars depend on their gauge (Patches.NarrowFreightPrice).
            EquipmentPricing.Invalidate();
        }

        internal static float Of(string definitionIdentifier)
        {
            if (definitionIdentifier == null) return Gauges.Standard.Inside;
            lock (ByDefinition)
                return ByDefinition.TryGetValue(definitionIdentifier, out float g) ? g : Gauges.Standard.Inside;
        }

        internal static float Of(TypedContainerItem<CarDefinition> info) => Of(info?.Identifier);

        internal static float Of(Car car) => car == null ? Gauges.Standard.Inside : Of(car.DefinitionInfo);
    }
}
