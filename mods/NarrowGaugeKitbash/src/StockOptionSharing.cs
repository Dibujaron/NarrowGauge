using System;
using System.Collections.Generic;
using HarmonyLib;
using UI.Extensions;
using UI.Styles;

namespace NarrowGaugeKitbash
{
    /// Gives the kitbash copies the paint editors and customize panels of their stock originals.
    ///
    /// Paint schemes match on car type, which the copies keep, so they already apply. But some stock packs'
    /// Main.rl scripts bind options to the exact stock identifier: ui.registerStyleProperty("rr/ls-262-g16", ...)
    /// (the per-part colour editors) and ui.extend(...).matching({"identifier": "rr/ls-262-g16"}) (the
    /// Configurations panel: stack, headlight, pilot). As of 2026-12 that is the G-16, G-24, L-27 and D-46 and
    /// their tenders. Whenever such a registration names a stock identifier, it is repeated for the copies.
    internal static class StockOptionSharing
    {
        /// Copies of a stock identifier, every gauge (GaugeRegistration, in step with Scripts/Data.rl).
        internal static IEnumerable<string> CopiesOf(string stockId) => GaugeRegistration.CopiesOf(stockId);

        [HarmonyPatch(typeof(StylePropertyRegistry), nameof(StylePropertyRegistry.Register))]
        private static class RegisterStylePropertyPatch
        {
            private static bool _repeating;

            private static void Postfix(string carId, string selector, string property, string label, string editor, string assetPackId)
            {
                if (_repeating) return;
                _repeating = true;
                try
                {
                    foreach (string copy in CopiesOf(carId))
                        StylePropertyRegistry.Register(copy, selector, property, label, editor, assetPackId);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Sharing style property {property} of {carId} failed: {ex}");
                }
                finally
                {
                    _repeating = false;
                }
            }
        }

        [HarmonyPatch(typeof(UIExtensionBuilder), nameof(UIExtensionBuilder.Matching))]
        private static class MatchingPatch
        {
            private static readonly AccessTools.FieldRef<UIExtensionBuilder, List<Dictionary<string, string>>> Criteria =
                AccessTools.FieldRefAccess<UIExtensionBuilder, List<Dictionary<string, string>>>("_matchingCriteria");

            /// Criteria are alternatives (any one matching is enough), so add one per copy.
            private static void Postfix(UIExtensionBuilder __instance)
            {
                try
                {
                    List<Dictionary<string, string>> criteria = Criteria(__instance);
                    if (criteria == null || criteria.Count == 0) return;
                    Dictionary<string, string> added = criteria[criteria.Count - 1];
                    if (!added.TryGetValue("identifier", out string stockId)) return;
                    foreach (string copy in CopiesOf(stockId))
                        criteria.Add(new Dictionary<string, string>(added) { ["identifier"] = copy });
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Sharing a customize panel failed: {ex}");
                }
            }
        }
    }
}
