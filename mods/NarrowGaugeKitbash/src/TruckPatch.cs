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
        /// Cars (defined in Scripts/Data.rl) whose trucks are narrowed: the kitbash tenders, plus any
        /// dibujaron/*-n3 car (stock cars on narrowed trucks).
        private static readonly HashSet<string> Tenders = new HashSet<string>
        {
            "dibujaron/lt-262-gn16", "dibujaron/lt-260-gn24", "dibujaron/lt-460-an17",
            "dibujaron/lt-280-cn25", "dibujaron/lt-282-kn35", "dibujaron/lt-462-pn18", "dibujaron/lt-2442-ln27",
        };

        private static bool IsTarget(string id) =>
            Tenders.Contains(id) || (id.StartsWith("dibujaron/", StringComparison.Ordinal) && id.EndsWith("-n3", StringComparison.Ordinal));

        private static readonly AccessTools.FieldRef<Car, Wheelset> TruckA = AccessTools.FieldRefAccess<Car, Wheelset>("_truckA");
        private static readonly AccessTools.FieldRef<Car, Wheelset> TruckB = AccessTools.FieldRefAccess<Car, Wheelset>("_truckB");

        private static void Postfix(Car __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (!IsTarget(id)) return;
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
