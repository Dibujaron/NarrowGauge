using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using Game.MapEditor;
using HarmonyLib;
using Model;
using Model.Ops;
using Model.Ops.Data;
using UI.Builder;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Industries never pick a delivery point: not to order cars from (AddOrderForInboundCar), not to ship cars
    /// to (outbound waybills), and not to reroute a car whose destination has gone away. Both of the game's
    /// interchange pickers start from OpsController.EnabledInterchanges; the delivery points are taken out there.
    /// </summary>
    [HarmonyPatch]
    internal static class FreightSkipsDeliveryPoints
    {
        private static readonly MethodInfo EnabledInterchanges =
            AccessTools.PropertyGetter(typeof(OpsController), nameof(OpsController.EnabledInterchanges));

        static IEnumerable<MethodBase> TargetMethods()
        {
            yield return AccessTools.Method(typeof(OpsController), "TryGetInterchangeForPosition");
            yield return AccessTools.Method(typeof(OpsController), "TryGetInterchangeForCar");
        }

        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions, MethodBase original)
        {
            bool found = false;
            foreach (CodeInstruction ins in instructions)
            {
                yield return ins;
                if (ins.Calls(EnabledInterchanges))
                {
                    yield return CodeInstruction.Call(typeof(DeliveryPoints), nameof(DeliveryPoints.WithoutDeliveryOnly));
                    found = true;
                }
            }
            if (!found) Loader.LogError($"{original.Name}: interchange list not found; delivery points may get freight");
        }
    }

    /// <summary>
    /// A car can't be waybilled to a delivery point, except your own equipment (to be sold there). Another
    /// road's car waybilled there would be taken off the map as if shipped.
    /// </summary>
    [HarmonyPatch(typeof(OpsController), nameof(OpsController.CanWaybillTo))]
    internal static class WaybillSkipsDeliveryPoints
    {
        static void Postfix(Car car, OpsCarPosition destination, ref bool __result)
        {
            if (!__result || !DeliveryPoints.Any || car == null || car.IsOwnedByPlayer) return;
            if (DeliveryPoints.IsDeliveryOnly(destination.Identifier)) __result = false;
        }
    }

    // ---- Map editor ----

    /// <summary>A "Use" field on an Interchange component: Freight, Home Fleet, or Equipment Only (a delivery point).</summary>
    [HarmonyPatch(typeof(OpsInspector), "BuildComponentInspector")]
    internal static class DeliveryPointField
    {
        private enum Use { Freight, HomeFleet, EquipmentOnly }

        private const string Tooltip =
            "Freight: the game's interchange; cars from other roads arrive and leave here.\n" +
            "Home Fleet: orders placed here are filled by cars you own, and nothing spawns. Your released " +
            "cars go to the oldest open order they can fill. For a narrow-gauge line with its own fleet.\n" +
            "Equipment Only: an interchange that only receives equipment you buy, such as the track where a " +
            "standard-gauge train sets out narrow-gauge stock on flatcars. Industries don't order cars from it " +
            "or ship cars to it. You can still sell your own equipment there.";

        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, IIndustryChildDTO component)
        {
            if (!(component is InterchangeDTO) || context.MapEditor == null) return;
            if (!OpsInspectorModel.TryLocateComponent(context.MapEditor.OpsEditor.Ops, component, out _, out string industryId, out string key))
                return;
            string id = industryId + "." + key;
            Use current = Get(id);
            InspectorField.AddChoiceField(builder, "Use", Tooltip, false, strip =>
            {
                foreach (Use choice in new[] { Use.Freight, Use.HomeFleet, Use.EquipmentOnly })
                {
                    Use value = choice;
                    InspectorField.AddChoiceSegment(strip, Label(value), current == value, () =>
                    {
                        if (current == value) return;
                        MapEditor editor = context.MapEditor;
                        editor.PerformUndoable("Make Interchange " + Label(value), () => Set(editor, id, value));
                        context.Rebuild();
                    });
                }
            });
        }

        private static string Label(Use use) =>
            use == Use.HomeFleet ? "Home Fleet" : use == Use.EquipmentOnly ? "Equipment Only" : "Freight";

        private static Use Get(string id) =>
            DeliveryPoints.IsDeliveryOnly(id) ? Use.EquipmentOnly : HomeFleet.Interchanges.Contains(id) ? Use.HomeFleet : Use.Freight;

        private static void Set(MapEditor editor, string id, Use value)
        {
            Use old = Get(id);
            editor.UndoManager.RegisterUndo(() => Set(editor, id, old), "Change Interchange Use " + id);
            DeliveryPoints.Set(id, value == Use.EquipmentOnly);
            HomeFleet.Interchanges.Set(id, value == Use.HomeFleet);
        }
    }

    /// <summary>
    /// A delivery point's section in the Company window's industry panel reads "Equipment Delivery", not "Interchange"
    /// (U&amp;W author, 2026-12-17: Ewing Locomotive Works showed as an interchange, so nothing said it is delivery
    /// only). Interchange.BuildPanel names the section with a literal; the title goes through Title.
    /// </summary>
    [HarmonyPatch(typeof(Interchange), nameof(Interchange.BuildPanel))]
    internal static class DeliveryPointPanelTitle
    {
        internal static string Title(string title, Interchange interchange) =>
            DeliveryPoints.IsDeliveryOnly(interchange.Identifier) ? "Equipment Delivery" : title;

        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            bool found = false;
            foreach (CodeInstruction ins in instructions)
            {
                yield return ins;
                if (!found && ins.opcode == OpCodes.Ldstr && (ins.operand as string) == "Interchange")
                {
                    yield return new CodeInstruction(OpCodes.Ldarg_0);
                    yield return CodeInstruction.Call(typeof(DeliveryPointPanelTitle), nameof(Title));
                    found = true;
                }
            }
            if (!found) Loader.LogError("Interchange.BuildPanel: section title not found; delivery points show as Interchange");
        }
    }

    /// <summary>Renaming a component or its industry in the editor carries the flag along.</summary>
    [HarmonyPatch(typeof(OpsEditor), nameof(OpsEditor.RenameComponent))]
    internal static class DeliveryPointFollowsComponentRename
    {
        static void Postfix(string industryId, string oldKey, string newKey)
        {
            DeliveryPoints.Rename(industryId + "." + oldKey, industryId + "." + newKey, wholeId: true);
            HomeFleet.Interchanges.Rename(industryId + "." + oldKey, industryId + "." + newKey, wholeId: true);
        }
    }

    [HarmonyPatch(typeof(OpsEditor), nameof(OpsEditor.RenameIndustry))]
    internal static class DeliveryPointFollowsIndustryRename
    {
        static void Postfix(string oldId, string newId)
        {
            DeliveryPoints.Rename(oldId, newId, wholeId: false);
            HomeFleet.Interchanges.Rename(oldId, newId, wholeId: false);
        }
    }
}
