using HarmonyLib;
using Model.Ops;
using Model.Ops.Definition;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// A seller (IndustrySeller) on an interchange's industry sells from off the map: before each service its
    /// stock is topped up to two car loads, so it never runs dry. Cars billed to it fill where they stand and are
    /// charged as each one fills, instead of an interchange purchase (InterchangedIndustryLoader), which takes the
    /// cars off the map at the next service and returns them full about a day later. Opt-in by construction:
    /// the base game puts no sellers on interchanges.
    /// </summary>
    [HarmonyPatch(typeof(IndustrySeller), nameof(IndustrySeller.Service))]
    internal static class InterchangeSellersStocked
    {
        static void Prefix(IndustrySeller __instance, IIndustryContext ctx)
        {
            Industry industry = __instance.Industry;
            if (industry == null || industry.GetComponentInChildren<Interchange>() == null) return;
            if (!CarLoadLibrary.TryGetLoad(__instance.loadId, out Load load) || load == null) return;
            float stock = 2f * load.NominalQuantityPerCarLoad;
            float have = ctx.QuantityInStorage(load);
            if (have < stock) ctx.AddToStorage(load, stock - have, stock);
        }
    }
}
