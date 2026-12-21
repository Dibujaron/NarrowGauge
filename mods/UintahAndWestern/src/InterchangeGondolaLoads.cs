using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Model.Ops;
using Model.Ops.AutoDestinations;
using Model.Ops.Definition;

namespace UintahAndWestern
{
    /// <summary>
    /// The 35 ft ore gondola (car type GBO, Kitbash dibujaron/gb-gondola3-ore-n3) carries any ore or bulk mineral, coal
    /// included (author, 2026-12-20, playthrough 1). Its load slot is open to any load, and every U&amp;W component that
    /// loads or unloads coal, ore or ballast names GBO (or GB*) in its own carTypeFilter, which is what the game checks
    /// when it services cars (IndustryComponent.EnumerateCars, CarFilter.CarTypeMatches). The MoW yard's StorageLoader
    /// and StorageUnloader also check each load's own filter when they offer themselves as a car's auto destination
    /// (Model.Ops/StorageUnloader.cs l.40 and StorageLoader.cs l.48: load.carTypeFilter.Matches(car.CarType)), and the
    /// base loads leave GBO out (rr/coal "HM,HT", rr/ballast and rr/gravel "HM,HT,GB,GS", rr/copper-ore "HM*", all
    /// exact or prefix entries that GBO does not match). So on this map those two also offer a bulk load to a GBO car
    /// when their own filter takes it.
    /// </summary>
    internal static class InterchangeGondolaLoads
    {
        internal static readonly HashSet<string> Bulk = new HashSet<string> { "rr/coal", "rr/copper-ore", "rr/ballast", "rr/gravel", "rr/limestone" };

        internal static IEnumerable<AutoDestinationOption> Add(IEnumerable<AutoDestinationOption> result, IndustryComponent component,
            IEnumerable<Load> loads, IOpsCar car, AutoDestinationTerms terms, bool loadIdAsTag)
        {
            if (!Desert.Active || car == null || car.CarType != "GBO" || !component.carTypeFilter.Matches(car.CarType)) return result;
            var list = result.ToList();
            foreach (Load load in loads)
            {
                if (load == null || !Bulk.Contains(load.id) || load.carTypeFilter.Matches(car.CarType)) continue;
                list.Add(new AutoDestinationOption(component, loadIdAsTag ? load.id : null, terms, load));
            }
            return list;
        }
    }

    [HarmonyPatch(typeof(StorageUnloader), nameof(StorageUnloader.EnumerateAutoDestinations))]
    internal static class GondolaStorageUnloader
    {
        private static void Postfix(StorageUnloader __instance, AutoDestinationType autoDestinationType, IOpsCar car,
            ref IEnumerable<AutoDestinationOption> __result)
        {
            try
            {
                if (autoDestinationType != AutoDestinationType.Load) return;
                __result = InterchangeGondolaLoads.Add(__result, __instance, __instance.loads.Select(e => e.load), car,
                    AutoDestinationTerms.UnloadToStorage, false);
            }
            catch (Exception ex)
            {
                Loader.LogError("Gondola storage unloader: " + ex.Message);
            }
        }
    }

    [HarmonyPatch(typeof(StorageLoader), nameof(StorageLoader.EnumerateAutoDestinations))]
    internal static class GondolaStorageLoader
    {
        private static void Postfix(StorageLoader __instance, AutoDestinationType autoDestinationType, IOpsCar car,
            ref IEnumerable<AutoDestinationOption> __result)
        {
            try
            {
                if (autoDestinationType != AutoDestinationType.Empty) return;
                __result = InterchangeGondolaLoads.Add(__result, __instance, __instance.loads.Select(e => e.load), car,
                    AutoDestinationTerms.Stock, true);
            }
            catch (Exception ex)
            {
                Loader.LogError("Gondola storage loader: " + ex.Message);
            }
        }
    }
}
