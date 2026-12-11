using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Game.Messages;
using Game.State;
using HarmonyLib;
using Model;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;
using Model.Ops;
using Network;
using Track;
using UI.Equipment;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Bought equipment is delivered to an interchange, so it can only go to one with track of its gauge.
    /// An interchange can have track of several gauges; equipment fits if its gauge is one of them.
    /// </summary>
    internal static class DeliveryGauge
    {
        internal static bool Active => GaugeMap.AnyNonStandard || CarGauges.AnyRegistered;

        /// <summary>The gauges of an interchange's track: every segment of every span.</summary>
        internal static List<float> GaugesOf(IndustryComponent component)
        {
            var gauges = new List<float>();
            foreach (TrackSpan span in component?.TrackSpans ?? Enumerable.Empty<TrackSpan>())
                foreach (float g in GaugesOf(span))
                    AddDistinct(gauges, g);
            return gauges;
        }

        internal static IEnumerable<float> GaugesOf(TrackSpan span)
        {
            IReadOnlyCollection<TrackSegment> segments = span == null ? null : span.GetSegments();
            if (segments != null && segments.Count > 0)
                return segments.Where(s => s != null).Select(GaugeMap.InsideOf);
            return new[] { OrderGaugeScope.GaugeOf(new[] { span }) };
        }

        /// <summary>The gauges a purchase needs: each unit, and the tender that comes with it.</summary>
        internal static List<float> GaugesOf(IReadOnlyList<string> prototypeIds, IDefinitionProvider definitions)
        {
            var gauges = new List<float>();
            if (prototypeIds == null) return gauges;
            for (int i = 0; i < prototypeIds.Count; i++)
                AddUnit(gauges, prototypeIds[i], i + 1 < prototypeIds.Count ? prototypeIds[i + 1] : null, definitions);
            return gauges;
        }

        internal static void AddUnit(List<float> gauges, string identifier, string tenderIdentifier, IDefinitionProvider definitions)
        {
            if (string.IsNullOrEmpty(identifier)) return;
            AddDistinct(gauges, CarGauges.Of(identifier));
            if (definitions != null && definitions.TryGetDefinitionInfo(identifier, out TypedContainerItem<CarDefinition> info)
                && CarSpawning.TryResolveTenderIdentifier(info.Definition, tenderIdentifier, out string tender))
                AddDistinct(gauges, CarGauges.Of(tender));
        }

        internal static bool Fits(Interchange interchange, List<float> needed)
        {
            List<float> has = GaugesOf(interchange);
            return has.Count == 0 || needed.All(n => has.Exists(h => Gauges.Same(h, n)));
        }

        internal static string Describe(List<float> gauges) =>
            string.Join(" and ", gauges.Select(Gauges.Label));

        private static void AddDistinct(List<float> list, float g)
        {
            if (!list.Exists(x => Gauges.Same(x, g))) list.Add(g);
        }
    }

    /// <summary>
    /// The equipment window's "Deliver to" list only offers interchanges with track of the equipment's gauge.
    /// If none has, the window says so in place of the game's "no interchange" line, and Purchase stays disabled.
    /// </summary>
    [HarmonyPatch(typeof(EquipmentWindow), "BuildPurchaseDetail")]
    internal static class DeliverToMatchesGauge
    {
        private const string NoInterchangeText = "<alpha=#88>No interchange is available to receive deliveries.";

        // BuildPurchaseDetail sets _quantityId to the shown entry's identifier before it lists interchanges.
        private static readonly AccessTools.FieldRef<EquipmentWindow, string> ShownId =
            AccessTools.FieldRefAccess<EquipmentWindow, string>("_quantityId");
        private static readonly AccessTools.FieldRef<EquipmentWindow, string> TenderId =
            AccessTools.FieldRefAccess<EquipmentWindow, string>("_selectedTenderId");

        private static readonly MethodInfo EnabledInterchanges =
            AccessTools.PropertyGetter(typeof(OpsController), nameof(OpsController.EnabledInterchanges));

        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            bool filtered = false, message = false;
            foreach (CodeInstruction ins in instructions)
            {
                if (ins.opcode == OpCodes.Ldstr && ins.operand as string == NoInterchangeText)
                {
                    yield return new CodeInstruction(OpCodes.Ldarg_0).MoveLabelsFrom(ins);
                    yield return CodeInstruction.Call(typeof(DeliverToMatchesGauge), nameof(EmptyText));
                    message = true;
                    continue;
                }
                yield return ins;
                if (!filtered && ins.Calls(EnabledInterchanges))
                {
                    yield return new CodeInstruction(OpCodes.Ldarg_0);
                    yield return CodeInstruction.Call(typeof(DeliverToMatchesGauge), nameof(Filter));
                    filtered = true;
                }
            }
            if (!filtered) Loader.LogError("Equipment window: interchange list not found; deliveries aren't filtered by gauge");
            if (!message) Loader.LogError("Equipment window: no-interchange text not found");
        }

        private static List<float> Needed(EquipmentWindow window) =>
            DeliveryGauge.GaugesOf(new[] { ShownId(window), TenderId(window) }.Where(id => id != null).ToList(),
                TrainController.Shared?.ContentLibrary);

        static IEnumerable<Interchange> Filter(IEnumerable<Interchange> interchanges, EquipmentWindow window)
        {
            if (!DeliveryGauge.Active) return interchanges;
            // A gauge family: any interchange that can receive one of its gauges (the gauge follows the choice).
            if (EquipmentFamilyGauge.TryFilter(window, interchanges, out List<Interchange> forFamily)) return forFamily;
            List<float> needed = Needed(window);
            return interchanges.Where(i => DeliveryGauge.Fits(i, needed)).ToList();
        }

        static string EmptyText(EquipmentWindow window)
        {
            if (!DeliveryGauge.Active || !OpsController.Shared.EnabledInterchanges.Any()) return NoInterchangeText;
            return $"<alpha=#88>No interchange has {DeliveryGauge.Describe(Needed(window))} gauge track to receive this equipment.";
        }
    }

    /// <summary>
    /// The host refuses a purchase for an interchange without track of the equipment's gauge. Where the game
    /// would fall back to the first interchange (none requested, or the requested one isn't available), it
    /// falls back to the first one that fits instead.
    /// </summary>
    [HarmonyPatch(typeof(EquipmentPurchase), nameof(EquipmentPurchase.HandleRequest))]
    internal static class PurchaseChecksGauge
    {
        static bool Prefix(ref RequestPurchaseEquipment request)
        {
            if (!DeliveryGauge.Active || OpsController.Shared == null || TrainController.Shared == null) return true;
            List<float> needed = DeliveryGauge.GaugesOf(request.PrototypeIds, TrainController.Shared.ContentLibrary);
            if (needed.Count == 0) return true;

            List<Interchange> enabled = OpsController.Shared.EnabledInterchanges.ToList();
            if (enabled.Count == 0) return true; // the game reports that itself
            string requestedId = request.DestinationInterchangeId;
            Interchange requested = string.IsNullOrEmpty(requestedId) ? null : enabled.FirstOrDefault(i => i.Identifier == requestedId);
            if (requested != null)
            {
                if (DeliveryGauge.Fits(requested, needed)) return true;
                Multiplayer.Broadcast($"{requested.DisplayName} has no {DeliveryGauge.Describe(needed)} gauge track; " +
                                      "that equipment can't be delivered there.");
                return false;
            }
            Interchange fallback = enabled.FirstOrDefault(i => DeliveryGauge.Fits(i, needed));
            if (fallback == null)
            {
                Multiplayer.Broadcast($"No interchange has {DeliveryGauge.Describe(needed)} gauge track to receive that equipment.");
                return false;
            }
            request.DestinationInterchangeId = fallback.Identifier;
            return true;
        }
    }

    /// <summary>
    /// Cars placed onto an industry's or interchange's spans (orders, deliveries) go only on spans of their
    /// gauge when there are any, so an interchange with track of several gauges puts each car on its own.
    /// </summary>
    [HarmonyPatch(typeof(TrainPlacementHelper), nameof(TrainPlacementHelper.PlaceTrain))]
    internal static class PlacementPicksGaugeSpans
    {
        static void Prefix(ref List<TrackSpan> spans, List<CarDescriptor> descriptors)
        {
            if (!DeliveryGauge.Active || spans == null || spans.Count < 2 || descriptors == null || descriptors.Count == 0) return;
            float gauge = CarGauges.Of(descriptors[0].DefinitionInfo);
            if (descriptors.Any(d => !Gauges.Same(CarGauges.Of(d.DefinitionInfo), gauge))) return;
            List<TrackSpan> fitting = spans.Where(s => DeliveryGauge.GaugesOf(s).All(g => Gauges.Same(g, gauge))).ToList();
            if (fitting.Count > 0 && fitting.Count < spans.Count) spans = fitting;
        }
    }
}
