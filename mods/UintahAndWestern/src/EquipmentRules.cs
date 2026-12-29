using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Game.State;
using Model.Ops;
using UI.CompanyWindow;
using UI.Equipment;

namespace UintahAndWestern
{
    /// <summary>
    /// Equipment is sold only at Ewing (author, 2026-12-21, playthrough 2: "Wellington Interchange shouldn't be a sell
    /// destination, only ewing"). The game offers every interchange whose car type filter takes the car
    /// (BuilderExtensions.AddSellDestination, through EquipmentDestinationMenu.SellMenu and SellField). The Wellington
    /// interchange keeps its "*" filter, which the home fleet's order desk and deliveries rely on, and is only taken out
    /// of the sell menu. A car already billed there to be sold (an older save) is still sold at the next service.
    /// </summary>
    [HarmonyPatch]
    internal static class SellOnlyAtEwing
    {
        static IEnumerable<MethodBase> TargetMethods()
        {
            yield return AccessTools.Method(typeof(EquipmentDestinationMenu), nameof(EquipmentDestinationMenu.SellMenu));
            yield return AccessTools.Method(typeof(EquipmentDestinationMenu), nameof(EquipmentDestinationMenu.SellField));
        }

        private static void Prefix(ref IReadOnlyList<Interchange> interchanges)
        {
            try
            {
                if (!Desert.Active || interchanges == null || !interchanges.Any(IsWellington)) return;
                interchanges = interchanges.Where(i => !IsWellington(i)).ToList();
            }
            catch (Exception ex) { Loader.LogError($"Sell destinations: {ex}"); }
        }

        internal static bool IsWellington(Interchange i) => i != null && i.Identifier == InterchangeTrickle.InterchangeId;
    }

    /// <summary>
    /// Equipment is delivered only to Ewing (author, 2026-12-29), so there is nothing to buy until the Ewing Locomotive
    /// Works milestone is complete (UwProgression.EwingId); until then the equipment window shows the game's "No
    /// interchange is available to receive deliveries." The window and the host's purchase handler both list
    /// OpsController.EnabledInterchanges, and so do Narrow Gauge's patches of the two (its gauge families and its
    /// fallback destination), so the Wellington interchange is left out of that list while either one runs and stays in
    /// it for everything else (the home fleet's orders). Equipment already on order there still arrives.
    /// </summary>
    [HarmonyPatch]
    internal static class DeliverOnlyToEwing
    {
        private static int _buying;

        static IEnumerable<MethodBase> TargetMethods()
        {
            yield return AccessTools.Method(typeof(EquipmentWindow), "BuildPurchaseDetail");
            yield return AccessTools.Method(typeof(EquipmentPurchase), nameof(EquipmentPurchase.HandleRequest));
        }

        // First, so that Narrow Gauge's prefixes on the same methods see the shorter list too.
        [HarmonyPriority(Priority.First)]
        private static void Prefix(out bool __state) { _buying++; __state = true; }

        // A finalizer, so an exception can't leave Wellington out of the list for good.
        private static void Finalizer(bool __state) { if (__state) _buying--; }

        [HarmonyPatch(typeof(OpsController), nameof(OpsController.EnabledInterchanges), MethodType.Getter)]
        internal static class Interchanges
        {
            private static void Postfix(ref IEnumerable<Interchange> __result)
            {
                if (_buying <= 0 || !Desert.Active || __result == null) return;
                __result = __result.Where(i => !SellOnlyAtEwing.IsWellington(i)).ToList();
            }
        }
    }
}
