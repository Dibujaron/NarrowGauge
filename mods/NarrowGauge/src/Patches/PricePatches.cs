using System.Collections.Generic;
using HarmonyLib;
using Model;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// A narrow-gauge freight car with no price gets one, so it can be bought. A home fleet has to buy every
    /// car it runs, and narrow-gauge copies of stock cars inherit the stock price, which is 0 for some types
    /// (flatcars, the ore hopper). The fallback scales with empty weight, near what stock freight cars cost
    /// (a 35 ft wooden boxcar, 32,500 lb, is $600). Standard-gauge cars, and any car with a price of its own,
    /// are left alone. The price also sets trade-in value and repair cost, as for any car.
    /// </summary>
    [HarmonyPatch(typeof(EquipmentPricing), nameof(EquipmentPricing.PriceFor))]
    internal static class NarrowFreightPrice
    {
        private const float DollarsPerPound = 0.022f;
        private const int Minimum = 300;

        private static Dictionary<CarDefinition, string> _ids;

        static void Postfix(CarDefinition definition, ref int __result)
        {
            if (__result > 0 || definition == null || definition.AuthoredBasePrice > 0) return;
            if (!CarGauges.AnyRegistered || !definition.CarType.IsFreight || !definition.VisibleInPlacer) return;
            string id = IdFor(definition);
            if (id == null || Gauges.IsStandard(CarGauges.Of(id))) return;
            __result = Mathf.Max(Minimum, Mathf.RoundToInt(definition.WeightEmpty * DollarsPerPound / 10f) * 10);
        }

        private static string IdFor(CarDefinition definition)
        {
            if (_ids == null || !_ids.ContainsKey(definition))
            {
                var ids = new Dictionary<CarDefinition, string>();
                IContentLibrary library = AssetPackManager.Shared;
                if (library == null) return null;
                foreach (TypedContainerItem<CarDefinition> info in library.AllCarDefinitionInfos)
                    if (info?.Definition != null) ids[info.Definition] = info.Identifier;
                _ids = ids;
            }
            return _ids.TryGetValue(definition, out string id) ? id : null;
        }
    }
}
