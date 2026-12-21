using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Model.Ops;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// A captive consumer on a contract says how much it takes (author, 2026-12-20, playthrough 1: "it's not telling
    /// me how much copper it expects ... Whittier Sawmill does tell me how many logs it expects"). The game's
    /// IndustryUnloader shows "Consumes &lt;load&gt; @ n cars/day" only for a load that can't be imported: logs can't,
    /// rr/copper-ore can, so the Mount Royal smelter showed nothing. On this map, an unloader that orders no loads
    /// (captive: its cars come on their own auto destinations) on a contract industry gets the same field, worded and
    /// counted as the game's (cars per day from the average capacity of owned cars of its car types).
    /// </summary>
    [HarmonyPatch(typeof(IndustryUnloader), nameof(IndustryUnloader.PanelFields))]
    internal static class InterchangeContractPanel
    {
        private static void Postfix(IndustryUnloader __instance, ref IEnumerable<IndustryComponent.PanelField> __result)
        {
            try
            {
                if (!Desert.Active || __instance.orderLoads) return;
                Industry industry = __instance.Industry;
                var load = __instance.load;
                if (industry == null || !industry.usesContract || load == null || !load.importable) return;
                float multiplier = industry.GetContractMultiplier();
                if (multiplier < 0.001f || !__instance.TryGetDailyConsumption(multiplier, out float quantity)) return;
                float capacity = CarCapacityHelper.EstimateNominalCarCapacity(__instance.carTypeFilter, load);
                string cars = capacity > 1f ? $" @ {Mathf.CeilToInt(quantity / capacity)} cars/day" : "";
                var field = new IndustryComponent.PanelField("Consumes", load.description + cars,
                    load.QuantityString(quantity) + " per day under the current contract. Cars per day is based on the average capacity of owned cars that carry " + load.description + ".");
                __result = new[] { field }.Concat(__result.ToList());
            }
            catch (Exception ex)
            {
                Loader.LogError("contract panel: " + ex.Message);
            }
        }
    }
}
