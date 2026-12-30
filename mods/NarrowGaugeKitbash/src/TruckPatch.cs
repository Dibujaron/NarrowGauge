using System;
using System.Collections.Generic;
using HarmonyLib;
using Model;
using RollingStock;

namespace NarrowGaugeKitbash
{
    /// After a kitbash car's trucks are instantiated (Car.SetupTrucks runs on every model load), narrow them.
    /// Tenders are kind Car, so this covers them; SteamLocomotive.DidLoadModels does not fire for tenders.
    [HarmonyPatch(typeof(Car), "SetupTrucks")]
    internal static class TruckPatch
    {
        /// Cars whose trucks are narrowed: every kitbash definition but the steam locos (GaugeRegistration),
        /// that is the tenders, the freight cars and cabooses, and the Pullmans.
        private static bool IsTarget(string id, out float gauge)
        {
            gauge = 0f;
            if (!GaugeRegistration.TryGet(id, out GaugeRegistration.Entry e) || e.IsSteamLoco || e.IsStandard) return false;
            gauge = e.Gauge;
            return true;
        }

        private static readonly AccessTools.FieldRef<Car, Wheelset> TruckA = AccessTools.FieldRefAccess<Car, Wheelset>("_truckA");
        private static readonly AccessTools.FieldRef<Car, Wheelset> TruckB = AccessTools.FieldRefAccess<Car, Wheelset>("_truckB");

        private static void Postfix(Car __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (!IsTarget(id, out float gauge)) return;
                WheelsetNarrower.UseGauge(gauge);
                foreach (Wheelset truck in new[] { TruckA(__instance), TruckB(__instance) })
                    if (truck != null) TruckNarrower.Apply(truck.transform, id);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Truck narrowing failed: {ex}");
            }
        }
    }
}
