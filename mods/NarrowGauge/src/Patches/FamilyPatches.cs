using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Game.Messages;
using Game.State;
using HarmonyLib;
using Model;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;
using Model.Ops;
using Track;
using UI.Builder;
using UI.Equipment;
using UI.Placer;

namespace NarrowGauge.Patches
{
    /// <summary>The placer window lists a gauge family once, under its main definition (CarFamilies).</summary>
    [HarmonyPatch(typeof(PlacerWindow), "FiltersAllow")]
    internal static class PlacerListsFamiliesOnce
    {
        static void Postfix(TypedContainerItem<CarDefinition> defInfo, ref bool __result)
        {
            if (__result && CarFamilies.IsHiddenMember(defInfo?.Identifier)) __result = false;
        }
    }

    /// <summary>
    /// Placer rows show the gauges a car runs on after its weight ("124T Engine + Tender (Std, 3ft, Cape)"): the placer can't
    /// tell which track it will be used on, so the player has to. A family shows every member's gauge.
    /// Shown once any gauge other than standard is in play.
    /// </summary>
    [HarmonyPatch(typeof(PlacerWindow), "ConfigureRow")]
    internal static class PlacerRowShowsGauges
    {
        static void Postfix(LibraryRow row, TypedContainerItem<CarDefinition> definitionInfo)
        {
            try
            {
                if (row?.subtitleLabel == null || definitionInfo == null) return;
                if (!GaugeMap.AnyNonStandard && !CarGauges.AnyRegistered) return;
                string id = definitionInfo.Identifier;
                string family = CarFamilies.FamilyOf(id);
                IEnumerable<string> ids = family != null ? CarFamilies.MembersOf(family) : new[] { id };
                List<float> gauges = new List<float>();
                foreach (float g in ids.Select(CarGauges.Of).OrderByDescending(g => g))
                    if (!gauges.Exists(x => Gauges.Same(x, g))) gauges.Add(g);
                row.subtitleLabel.text += " (" + string.Join(", ", gauges.Select(Gauges.ShortLabel)) + ")";
            }
            catch (Exception ex)
            {
                Loader.LogError($"Placer: showing gauges failed: {ex}");
            }
        }
    }

    /// <summary>
    /// The equipment window lists a gauge family once, under its main definition. The main is listed even if
    /// it isn't for sale itself (some stock cars have no price), as long as another gauge of it is.
    /// It lists only what can be delivered: a car (or every gauge of a family) that no enabled interchange has
    /// track for is left out, so a 3 ft map doesn't offer standard-gauge locos. With no interchange enabled
    /// at all, nothing is left out, and the game's own "no interchange" line shows.
    /// </summary>
    [HarmonyPatch(typeof(EquipmentWindow), "ShouldShow")]
    internal static class EquipmentListsFamiliesOnce
    {
        static void Postfix(TypedContainerItem<CarDefinition> info, ref bool __result)
        {
            string id = info?.Identifier;
            if (CarFamilies.IsHiddenMember(id)) { __result = false; return; }
            bool family = CarFamilies.FamilyOf(id) == id;
            if (!__result && family) __result = EquipmentFamilyGauge.ForSale(id).Count > 0;
            if (!__result || !DeliveryGauge.Active) return;
            try
            {
                List<Interchange> enabled = OpsController.Shared?.EnabledInterchanges?.ToList();
                if (enabled == null || enabled.Count == 0) return;
                IContentLibrary library = TrainController.Shared?.ContentLibrary;
                IEnumerable<string> units = family ? EquipmentFamilyGauge.ForSale(id) : new[] { id };
                __result = units.Any(u =>
                {
                    List<float> needed = DeliveryGauge.GaugesOf(new List<string> { u }, library);
                    return enabled.Any(i => DeliveryGauge.Fits(i, needed));
                });
            }
            catch (Exception ex)
            {
                Loader.LogError($"Equipment window: checking {id} against the interchanges failed: {ex}");
            }
        }
    }

    /// <summary>
    /// The car placer puts down the member of each car's gauge family that runs on the track under the cursor,
    /// both for the ghost and when placing. Cars with no member for that gauge stay as they are, and
    /// PlacerChecksGauge refuses the track. Moving cars that are already placed never swaps them.
    /// </summary>
    internal static class PlacerFamilySwap
    {
        private static readonly AccessTools.FieldRef<ConsistPlacer, List<CarDescriptor>> Descriptors =
            AccessTools.FieldRefAccess<ConsistPlacer, List<CarDescriptor>>("_descriptors");
        private static readonly AccessTools.FieldRef<ConsistPlacer, List<string>> Ids =
            AccessTools.FieldRefAccess<ConsistPlacer, List<string>>("_ids");
        private static readonly MethodInfo CleanupGhostTrain = AccessTools.Method(typeof(ConsistPlacer), "CleanupGhostTrain");

        /// <summary>Swaps the descriptors for the gauge at loc. True if any changed.</summary>
        internal static bool Swap(ConsistPlacer placer, Location loc)
        {
            List<string> ids = Ids(placer);
            if (ids != null && ids.Count > 0) return false;
            List<CarDescriptor> cars = Descriptors(placer);
            IContentLibrary library = TrainController.Shared?.ContentLibrary;
            if (cars == null || library == null || loc.segment == null) return false;
            float gauge = GaugeMap.InsideOf(loc.segment);
            bool changed = false;
            for (int i = 0; i < cars.Count; i++)
            {
                CarDescriptor d = cars[i];
                string id = d.DefinitionInfo?.Identifier;
                if (CarFamilies.FamilyOf(id) == null) continue;
                string member = CarFamilies.MemberFor(id, gauge);
                if (member == null || member == id) continue;
                if (!library.TryGetDefinitionInfo(member, out TypedContainerItem<CarDefinition> info)) continue;
                cars[i] = new CarDescriptor(info, d.Ident, d.Bardo, d.TrainCrewId, d.Flipped, d.Properties);
                changed = true;
            }
            return changed;
        }

        [HarmonyPatch(typeof(ConsistPlacer), "PlaceGhost")]
        private static class Ghost
        {
            static void Prefix(ConsistPlacer __instance, Location loc)
            {
                try
                {
                    if (Swap(__instance, loc)) CleanupGhostTrain.Invoke(__instance, null);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Placer: picking the family member for the ghost failed: {ex}");
                }
            }
        }

        /// <summary>Runs before PlacerChecksGauge, so the check sees the swapped cars.</summary>
        [HarmonyPatch(typeof(ConsistPlacer), "PlaceAt")]
        [HarmonyPriority(Priority.High)]
        private static class Place
        {
            static void Prefix(ConsistPlacer __instance, Location loc)
            {
                try
                {
                    Swap(__instance, loc);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Placer: picking the family member failed: {ex}");
                }
            }
        }
    }

    /// <summary>
    /// The equipment window shows a gauge family under its main definition. The gauge follows the interchange:
    /// Deliver to lists every interchange with track of a gauge the family is sold in, and the detail (stats,
    /// price, tender) and the purchase are for the member of that interchange's gauge. Only an interchange with
    /// track of several of the family's gauges gets a Gauge dropdown; elsewhere the gauge is a plain field.
    /// Cars outside a family show their gauge as a plain field once any gauge other than standard is in play.
    /// </summary>
    internal static class EquipmentFamilyGauge
    {
        /// <summary>Family -> gauge picked at a mixed-gauge interchange, kept while the game runs.</summary>
        private static readonly Dictionary<string, float> Chosen = new Dictionary<string, float>(StringComparer.Ordinal);

        private static readonly Type CatalogEntryType = AccessTools.Inner(typeof(EquipmentWindow), "CatalogEntry");
        private static readonly FieldInfo EntryDefinition = AccessTools.Field(CatalogEntryType, "CarDefinitionInfo");
        private static readonly FieldInfo EntryOnOrder = AccessTools.Field(CatalogEntryType, "IsOnOrder");
        private static readonly AccessTools.FieldRef<EquipmentWindow, string> ShownId =
            AccessTools.FieldRefAccess<EquipmentWindow, string>("_quantityId");
        private static readonly AccessTools.FieldRef<EquipmentWindow, string> TenderId =
            AccessTools.FieldRefAccess<EquipmentWindow, string>("_selectedTenderId");
        private static readonly AccessTools.FieldRef<EquipmentWindow, string> Destination =
            AccessTools.FieldRefAccess<EquipmentWindow, string>("_destinationInterchangeId");
        private static readonly FieldInfo SelectedItem = AccessTools.Field(typeof(EquipmentWindow), "_selectedItem");
        private static readonly MethodInfo RebuildPanel = AccessTools.Method(typeof(EquipmentWindow), "RebuildPanel");

        /// <summary>The members of a family that are for sale, widest gauge first.</summary>
        internal static List<string> ForSale(string family)
        {
            IContentLibrary library = TrainController.Shared?.ContentLibrary;
            if (library == null) return new List<string>();
            return CarFamilies.MembersOf(family)
                .Where(m => library.TryGetDefinitionInfo(m, out TypedContainerItem<CarDefinition> info)
                            && EquipmentPurchase.IsOfferedForSale(info.Definition))
                .OrderByDescending(CarGauges.Of)
                .ToList();
        }

        /// <summary>The members for sale that an interchange can receive (all of them if it has no track).</summary>
        private static List<string> Receivable(List<string> forSale, Interchange interchange)
        {
            List<float> has = DeliveryGauge.GaugesOf(interchange);
            return forSale.Where(m => has.Count == 0 || has.Exists(g => Gauges.Same(g, CarGauges.Of(m)))).ToList();
        }

        /// <summary>The family whose main the window shows, or null.</summary>
        private static string ShownFamily(EquipmentWindow window) => CarFamilies.FamilyOf(ShownId(window));

        /// <summary>
        /// Deliver to, for a family: the interchanges that can receive any gauge of it. Returns false for a car
        /// outside a family, which keeps the usual filter.
        /// </summary>
        internal static bool TryFilter(EquipmentWindow window, IEnumerable<Interchange> interchanges, out List<Interchange> result)
        {
            result = null;
            string family = ShownFamily(window);
            if (family == null) return false;
            List<string> forSale = ForSale(family);
            if (forSale.Count == 0) return false;
            result = interchanges.Where(i => Receivable(forSale, i).Count > 0).ToList();
            return true;
        }

        /// <summary>
        /// The member to show for a family's main: one the destination can receive. Of several, the one picked
        /// there before, else the map's gauge, else the main, else the widest. With no destination, the same
        /// order over every member for sale. Moves the destination to the first one that fits if it can't
        /// receive any member, as the game would right after.
        /// </summary>
        private static string MemberToShow(EquipmentWindow window, string main, out List<string> choices)
        {
            List<string> forSale = ForSale(main);
            choices = forSale;
            if (forSale.Count == 0) return main;
            OpsController ops = OpsController.Shared;
            if (ops != null)
            {
                List<Interchange> eligible = ops.EnabledInterchanges.OrderBy(i => i.DisplayName)
                    .Where(i => Receivable(forSale, i).Count > 0).ToList();
                if (eligible.Count > 0)
                {
                    Interchange dest = eligible.FirstOrDefault(i => i.Identifier == Destination(window)) ?? eligible[0];
                    Destination(window) = dest.Identifier;
                    choices = Receivable(forSale, dest);
                }
            }
            List<string> c = choices;
            string Pick(float gauge) => c.FirstOrDefault(m => Gauges.Same(CarGauges.Of(m), gauge));
            if (Chosen.TryGetValue(main, out float g) && Pick(g) is string chosen) return chosen;
            return Pick(GaugeMap.DefaultInside) ?? (c.Contains(main) ? main : c[0]);
        }

        private static string MainOf(object entry)
        {
            if (entry == null || (bool)EntryOnOrder.GetValue(entry)) return null;
            string main = (EntryDefinition.GetValue(entry) as TypedContainerItem<CarDefinition>)?.Identifier;
            return main != null && CarFamilies.FamilyOf(main) == main ? main : null;
        }

        /// <summary>
        /// The detail is built for the member: the entry points at it while the game builds the detail, and
        /// back at the main afterwards, so the list keeps its entry.
        /// </summary>
        [HarmonyPatch(typeof(EquipmentWindow), "BuildPurchaseDetail")]
        private static class Detail
        {
            static void Prefix(EquipmentWindow __instance, object entry, out object __state)
            {
                __state = null;
                try
                {
                    string main = MainOf(entry);
                    if (main == null) return;
                    string member = MemberToShow(__instance, main, out _);
                    IContentLibrary library = TrainController.Shared?.ContentLibrary;
                    if (member == main || library == null || !library.TryGetDefinitionInfo(member, out TypedContainerItem<CarDefinition> info)) return;
                    __state = EntryDefinition.GetValue(entry);
                    EntryDefinition.SetValue(entry, info);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Equipment window: showing the interchange's gauge failed: {ex}");
                }
            }

            static void Finalizer(object entry, object __state)
            {
                if (__state != null) EntryDefinition.SetValue(entry, __state);
            }
        }

        /// <summary>The Gauge field, in the detail's stats ahead of the tender section.</summary>
        [HarmonyPatch(typeof(EquipmentWindow), "BuildTypeSpecificSections")]
        private static class Field
        {
            static void Prefix(EquipmentWindow __instance, UIPanelBuilder builder)
            {
                try
                {
                    string shown = ShownId(__instance);
                    string family = CarFamilies.FamilyOf(shown);
                    if (family == null)
                    {
                        if (shown != null && DeliveryGauge.Active)
                            builder.AddField("Gauge", Gauges.Label(CarGauges.Of(shown)));
                        return;
                    }
                    MemberToShow(__instance, family, out List<string> choices);
                    if (choices.Count < 2)
                    {
                        builder.AddField("Gauge", Gauges.Label(CarGauges.Of(shown)));
                        return;
                    }
                    List<string> labels = choices.Select(m => Gauges.Label(CarGauges.Of(m))).ToList();
                    int current = Math.Max(0, choices.IndexOf(shown));
                    builder.AddField("Gauge", builder.AddDropdown(labels, current, chosen =>
                    {
                        if (chosen < 0 || chosen >= choices.Count || choices[chosen] == shown) return;
                        Chosen[family] = CarGauges.Of(choices[chosen]);
                        RebuildPanel.Invoke(__instance, null);
                    }));
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Equipment window: gauge field failed: {ex}");
                }
            }
        }

        /// <summary>
        /// Picking another interchange in Deliver to rebuilds the detail, so the gauge, stats and price follow.
        /// The game's own handler (a lambda in BuildPurchaseDetail) only stores the choice.
        /// </summary>
        [HarmonyPatch]
        private static class DeliverToChanged
        {
            private static readonly FieldInfo DestinationField = AccessTools.Field(typeof(EquipmentWindow), "_destinationInterchangeId");

            static IEnumerable<MethodBase> TargetMethods()
            {
                foreach (Type nested in typeof(EquipmentWindow).GetNestedTypes(AccessTools.all))
                {
                    if (AccessTools.Field(nested, "<>4__this") == null) continue;
                    foreach (MethodInfo m in nested.GetMethods(AccessTools.all))
                    {
                        if (m.IsAbstract || m.GetParameters().Length != 1 || m.GetParameters()[0].ParameterType != typeof(int)) continue;
                        bool stores;
                        try
                        {
                            stores = PatchProcessor.ReadMethodBody(m).Any(op => op.Key == System.Reflection.Emit.OpCodes.Stfld && Equals(op.Value, DestinationField));
                        }
                        catch { stores = false; }
                        if (stores) yield return m;
                    }
                }
            }

            static void Postfix(object __instance)
            {
                try
                {
                    if (!(AccessTools.Field(__instance.GetType(), "<>4__this")?.GetValue(__instance) is EquipmentWindow window)) return;
                    if (ShownFamily(window) != null) RebuildPanel.Invoke(window, null);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Equipment window: following the new interchange failed: {ex}");
                }
            }
        }

        /// <summary>Buys the member shown. Same request the game sends, with the member's identifier.</summary>
        [HarmonyPatch(typeof(EquipmentWindow), "Purchase")]
        private static class Buy
        {
            static bool Prefix(EquipmentWindow __instance, object selectedEntry, int quantity)
            {
                string main, member;
                try
                {
                    main = MainOf(selectedEntry);
                    member = ShownId(__instance);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Equipment window: buying the interchange's gauge failed: {ex}");
                    return true;
                }
                if (main == null || member == null || member == main || CarFamilies.FamilyOf(member) != main) return true;
                string tender = TenderId(__instance);
                var ids = new List<string>();
                for (int i = 0; i < quantity; i++)
                {
                    ids.Add(member);
                    if (tender != null) ids.Add(tender);
                }
                StateManager.ApplyLocal(new RequestPurchaseEquipment(ids, Destination(__instance)));
                object selected = SelectedItem.GetValue(__instance);
                AccessTools.Property(selected.GetType(), "Value").SetValue(selected, "__on_order__");
                RebuildPanel.Invoke(__instance, null);
                return false;
            }
        }
    }
}
