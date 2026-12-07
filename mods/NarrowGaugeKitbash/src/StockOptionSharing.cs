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
    /// Configurations panel: stack, headlight, pilot). As of 2026-12 that is the G-16, G-24 and L-27 and
    /// their tenders. Whenever such a registration names a stock identifier, it is repeated for the copies.
    internal static class StockOptionSharing
    {
        /// Stock identifier -> kitbash copies (Scripts/Data.rl).
        private static readonly Dictionary<string, string[]> Copies = new Dictionary<string, string[]>
        {
            { "rr/ls-262-g16", new[] { "dibujaron/ls-262-gn16" } },
            { "rr/lt-262-g16", new[] { "dibujaron/lt-262-gn16" } },
            { "rr/ls-260-g24", new[] { "dibujaron/ls-260-gn24" } },
            { "rr/lt-260-g24", new[] { "dibujaron/lt-260-gn24" } },
            { "rr/ls-460-t17", new[] { "dibujaron/ls-440-an17" } },
            { "rr/lt-460-t17", new[] { "dibujaron/lt-460-an17" } },
            { "rr/ls-280-c25", new[] { "dibujaron/ls-280-cn25" } },
            { "rr/lt-280-c25", new[] { "dibujaron/lt-280-cn25" } },
            { "rr/ls-282-k35", new[] { "dibujaron/ls-282-kn35" } },
            { "rr/lt-282-k35", new[] { "dibujaron/lt-282-kn35" } },
            { "rr/ls-462-p18", new[] { "dibujaron/ls-462-pn18" } },
            { "rr/lt-462-p18", new[] { "dibujaron/lt-462-pn18" } },
            { "rr/ls-2442-l27", new[] { "dibujaron/ls-2442-ln27" } },
            { "rr/lt-2442-l27", new[] { "dibujaron/lt-2442-ln27" } },
            { "rr/pb-pullman-lw-wood-19xx", new[] { "dibujaron/pb-pullman-lw-wood-19xx-16w-n3", "dibujaron/pb-pullman-lw-wood-19xx-n3" } },
            { "rr/mwx-pullman-lw-wood-19xx", new[] { "dibujaron/mwx-pullman-lw-wood-19xx-16w-n3", "dibujaron/mwx-pullman-lw-wood-19xx-n3" } },
        };

        /// Copies of a stock identifier: the explicit ones above, or dibujaron/<x>-n3 for a narrowed car rr/<x>
        /// (only those Data.rl defines; others are harmless, as nothing carries that identifier).
        internal static IEnumerable<string> CopiesOf(string stockId)
        {
            if (stockId == null) yield break;
            if (Copies.TryGetValue(stockId, out string[] ids))
            {
                foreach (string id in ids) yield return id;
                yield break;
            }
            if (stockId.StartsWith("rr/", StringComparison.Ordinal))
                yield return "dibujaron/" + stockId.Substring(3) + "-n3";
        }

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
