using HarmonyLib;
using Model.Database;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Gauge tags in car definitions (CarGauges). The game calls DefinitionsDidChange once per definition while
    /// packs load, so it only marks the tags stale. They are read the next time anything lists the car
    /// definitions (the placer, the equipment window, car orders) or asks a car's gauge, so a tagged car hidden
    /// with "visibleInPlacer": false is visible before any list shows it.
    /// </summary>
    [HarmonyPatch(typeof(AssetPackManager), "DefinitionsDidChange")]
    internal static class DefinitionGaugeTags
    {
        static void Postfix(AssetPackManager __instance) => CarGauges.MarkDirty(__instance);
    }

    [HarmonyPatch(typeof(AssetPackManager), nameof(AssetPackManager.AllCarDefinitionInfos), MethodType.Getter)]
    internal static class DefinitionListGaugeTags
    {
        static void Prefix() => CarGauges.EnsureScanned();
    }
}
