using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Game;
using Game.State;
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

    /// <summary>
    /// New equipment takes longer to come (author, 2026-12-21, playthrough 2: "Overhaul takes longer than ordering new
    /// equipment, so it seems like the initial equipment mostly only exists to sell").
    ///
    /// The game's rules (decompile, EquipmentPurchase.HandleRequest and RepairTrack): a purchase arrives at the first service
    /// of its interchange at least one day after the order (PurchaseLeadDays, a constant). An overhaul is work, in repair
    /// units, done at the repair track's pay rate: 1 unit a day a car at 1X, up to 20X; the wages are $50 a unit whatever
    /// the rate, so a faster crew costs the same in all. A full overhaul is about 3 units for a Gn-24 or An-17 and 1.5 for
    /// a car (Config.workPerPercentForConditionSteam / workPerPercentForCondition and repairSpeedForNormalizedCost, read from
    /// the game's sharedassets4), plus the repair back up to the new cap: about 4.5 days at 1X for the worst Gn-24, 1.5
    /// at 3X. A new engine was there in a day or so.
    ///
    /// On U&amp;W new equipment now takes <see cref="LeadDays"/> days from the builder (a new engine was built to order
    /// and came across the country; even the base game's one day was quick for 1903). So an overhaul at 1X takes about as
    /// long as a new engine for the worst-kept engine, and less for everything else, and a faster crew beats it easily,
    /// at a fraction of the price. One constant; the game's own message ("will be delivered ... in about ...") and the
    /// On Order list read the new time.
    /// </summary>
    [HarmonyPatch(typeof(EquipmentPurchase), nameof(EquipmentPurchase.HandleRequest))]
    internal static class PurchaseLeadTime
    {
        internal const float LeadDays = 4f;

        private static readonly MethodInfo AddingDays = AccessTools.Method(typeof(GameDateTime), nameof(GameDateTime.AddingDays));

        private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var list = instructions.ToList();
            bool found = false;
            for (int i = 0; i + 1 < list.Count; i++)
            {
                if (list[i].opcode != System.Reflection.Emit.OpCodes.Ldc_R4 || !(list[i].operand is float f) || f != 1f) continue;
                if (!list[i + 1].Calls(AddingDays)) continue;
                list[i] = new CodeInstruction(System.Reflection.Emit.OpCodes.Call, AccessTools.Method(typeof(PurchaseLeadTime), nameof(Days)))
                {
                    labels = list[i].labels, blocks = list[i].blocks,
                };
                found = true;
            }
            if (!found) Loader.LogError("Purchase lead time: AddingDays(1) not found in EquipmentPurchase.HandleRequest; new equipment keeps the game's one day");
            return list;
        }

        private static float Days() => Desert.Active ? LeadDays : 1f;
    }
}
