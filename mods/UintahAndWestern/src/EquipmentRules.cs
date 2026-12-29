using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Model.Ops;
using UI.CompanyWindow;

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

        private static bool IsWellington(Interchange i) => i != null && i.Identifier == InterchangeTrickle.InterchangeId;
    }
}
