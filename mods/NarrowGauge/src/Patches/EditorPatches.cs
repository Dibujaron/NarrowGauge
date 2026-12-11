using System.Collections.Generic;
using System.Linq;
using Game.MapEditor;
using HarmonyLib;
using Track;
using UI.Builder;

namespace NarrowGauge.Patches
{
    internal static class GaugeChoices
    {
        private const string SegmentTooltip =
            "Distance between the rails. Segments follow the map gauge unless set otherwise. " +
            "New track takes the gauge of the track it joins.";

        private const string MapTooltip =
            "The gauge of every segment not set otherwise. Any other width can be typed into Map.json " +
            "(narrowGauge section) in metres.";

        internal const string BreakTooltip =
            "Track of different gauges meets here, so the rails don't line up, and cars derail running " +
            "through. Set both sides to one gauge unless the break is meant.";

        private const string MixedEntry = "(Mixed)";

        /// <summary>
        /// A dropdown of every named gauge, as the game shows its own long choice lists. <paramref name="current"/>
        /// is selected; if it has no name (typed into Map.json in metres) it is listed too, and if it is null
        /// (a mixed selection) a "(Mixed)" entry stands first.
        /// </summary>
        internal static void AddGaugeDropdown(UIPanelBuilder builder, string label, string tooltip, float? current,
            System.Action<float> choose)
        {
            var values = Gauges.All.Select(n => n.Inside).ToList();
            var names = Gauges.All.Select(Gauges.MenuLabel).ToList();
            if (current.HasValue && !values.Any(g => Gauges.Same(g, current.Value)))
            {
                values.Add(current.Value);
                names.Add(Gauges.Label(current.Value));
            }
            if (!current.HasValue)
            {
                values.Insert(0, float.NaN);
                names.Insert(0, MixedEntry);
            }
            int selected = current.HasValue ? values.FindIndex(g => Gauges.Same(g, current.Value)) : 0;

            System.Action<UIPanelBuilder> control = row =>
            {
                row.AddDropdown(names, selected, index =>
                {
                    if (index == selected || index < 0 || index >= values.Count || float.IsNaN(values[index])) return;
                    choose(values[index]);
                }).FlexibleWidth(1f);
            };
            if (StackedField != null)
                StackedField.Invoke(null, new object[] { builder, label, tooltip, control, null });
            else
                builder.HStack(control).Tooltip(label, tooltip);   // plain fallback if the game renames it
        }

        /// <summary>The game's own label-above-control layout for inspector fields (internal, so by reflection).</summary>
        private static readonly System.Reflection.MethodInfo StackedField =
            AccessTools.Method("Game.MapEditor.DtoInspectorPanel:AddStackedField");

        internal static void AddSegmentField(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments)
        {
            if (segments == null || segments.Count == 0) return;
            List<float> gauges = segments.Select(GaugeMap.InsideOf).ToList();
            bool mixed = gauges.Any(g => !Gauges.Same(g, gauges[0]));
            float? shared = mixed ? (float?)null : gauges[0];
            AddGaugeDropdown(builder, "Gauge", SegmentTooltip, shared, choice =>
            {
                string action = $"Set Gauge: {Gauges.Label(choice)}" +
                                (segments.Count > 1 ? $" ({segments.Count} segments)" : "");
                GraphEditor editor = context.MapEditor.GraphEditor;
                context.MapEditor.PerformUndoable(action, () =>
                {
                    foreach (TrackSegment s in segments) GaugeEdits.SetSegment(editor, s, choice);
                });
                context.Rebuild();
            });
        }

        private const string TurntableTooltip =
            "Distance between the bridge rails. Follows the map gauge unless set otherwise.";

        internal static void AddTurntableField(UIPanelBuilder builder, MapEditorInspectorContext context, Turntable turntable)
        {
            TrackSegment bridge = turntable.BridgeSegment;
            if (bridge == null) return;
            AddGaugeDropdown(builder, "Gauge", TurntableTooltip, GaugeMap.InsideOf(bridge), choice =>
            {
                GraphEditor editor = context.MapEditor.GraphEditor;
                context.MapEditor.PerformUndoable($"Set Turntable Gauge: {Gauges.Label(choice)}",
                    () => GaugeEdits.SetSegment(editor, bridge, choice));
                context.Rebuild();
            });
        }

        internal static void AddMapField(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            AddGaugeDropdown(builder, "Map Gauge", MapTooltip, GaugeMap.DefaultInside, choice =>
            {
                GraphEditor editor = context.MapEditor.GraphEditor;
                context.MapEditor.PerformUndoable($"Set Map Gauge: {Gauges.Label(choice)}",
                    () => GaugeEdits.SetDefault(editor, choice));
                context.Rebuild();
            });
        }
    }

    /// <summary>Gauge field in the segment inspector, under Structure / Yard Track.</summary>
    [HarmonyPatch(typeof(TrackInspector), "BuildStructureFields")]
    internal static class SegmentGaugeField
    {
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments) =>
            GaugeChoices.AddSegmentField(builder, context, segments);
    }

    /// <summary>Gauge of a turntable's bridge, stored as an override on its bridge segment.</summary>
    [HarmonyPatch(typeof(TurntableInspector), nameof(TurntableInspector.BuildTurntableInspector))]
    internal static class TurntableGaugeField
    {
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<Turntable> turntables)
        {
            if (context.MapEditor == null || turntables == null || turntables.Count != 1) return;
            builder.AddHRule();
            GaugeChoices.AddTurntableField(builder, context, turntables[0]);
        }
    }

    /// <summary>Renaming a turntable rebuilds its bridge segment under a new id: carry the gauge across.</summary>
    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.SetTurntableId))]
    internal static class TurntableRenameKeepsGauge
    {
        static void Prefix(Turntable turntable, out (string id, float? gauge) __state)
        {
            string id = turntable.BridgeSegment?.id;
            __state = (id, id == null ? null : GaugeMap.GetOverride(id));
        }

        static void Postfix(Turntable turntable, bool __result, (string id, float? gauge) __state)
        {
            string newId = turntable.BridgeSegment?.id;
            if (!__result || __state.gauge == null || newId == null || newId == __state.id) return;
            GaugeMap.Set(__state.id, null);
            GaugeMap.Set(newId, __state.gauge);
        }
    }

    /// <summary>Map gauge in the Track mode panel (nothing selected).</summary>
    [HarmonyPatch(typeof(TrackInspector), nameof(TrackInspector.BuildTrackModePanel))]
    internal static class MapGaugeField
    {
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            if (context.MapEditor == null) return;
            builder.Spacer(8f);
            GaugeChoices.AddMapField(builder, context);

            List<TrackNode> breaks = GaugeBreaks.All(Graph.Shared);
            if (breaks.Count == 0) return;
            builder.AddField("Gauge Breaks", breaks.Count.ToString());
            builder.HStack(row =>
            {
                row.AddButtonCompact("Select Gauge Breaks", () =>
                {
                    context.MapEditor.Selection.SetItems(breaks.Select(SelectableItem.FromNode).ToList());
                    context.Rebuild();
                }).Tooltip("Gauge Breaks", GaugeChoices.BreakTooltip);
            });
        }
    }

    /// <summary>Warns on a selected node where track of different gauges meets.</summary>
    [HarmonyPatch(typeof(TrackInspector), nameof(TrackInspector.BuildSelectionPanel))]
    internal static class NodeGaugeBreak
    {
        static void Postfix(UIPanelBuilder builder, MapEditorSelection selection)
        {
            List<TrackNode> nodes = selection.SelectedNodes.ToList();
            List<TrackNode> breaks = nodes.Where(GaugeBreaks.IsBreak).ToList();
            if (breaks.Count == 0) return;
            string text = nodes.Count == 1
                ? $"Gauge break: {GaugeBreaks.Describe(GaugeBreaks.GaugesAt(breaks[0]))}"
                : $"{breaks.Count} of the selected nodes are gauge breaks";
            builder.AddLabel($"<color=#FF6B6B>{text}</color>");
            builder.AddLabel($"<style=Footnote>{GaugeChoices.BreakTooltip}</style>");
        }
    }

    // ---- New track takes the gauge of the track it joins ----

    /// <summary>
    /// Create Segment, Extrude, and restoring a deleted base-map segment. A segment that already has an
    /// override (a restored one) keeps it. No undo is needed: undoing the creation removes the segment, and
    /// overrides for missing segments are dropped on save.
    /// </summary>
    [HarmonyPatch]
    internal static class CreateSegmentInherits
    {
        static IEnumerable<System.Reflection.MethodBase> TargetMethods() =>
            AccessTools.GetDeclaredMethods(typeof(GraphEditor)).Where(m => m.Name == nameof(GraphEditor.CreateSegment));

        static void Postfix(GraphEditor __instance, TrackSegment __result)
        {
            if (__result == null || GaugeMap.HasOverride(__result.id)) return;
            float? inherited = GaugeEdits.InheritedAt(__instance.Graph, __result);
            if (inherited == null || Gauges.Same(inherited.Value, GaugeMap.DefaultInside)) return;
            GaugeMap.Set(__result.id, inherited);
            GaugeEdits.Touch(__instance.Graph, __result);
        }
    }

    /// <summary>Both halves of a subdivided segment keep its gauge.</summary>
    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.SubdivideSegment))]
    internal static class SubdivideInherits
    {
        static void Prefix(TrackSegment segment, out float? __state) => __state = GaugeMap.GetOverride(segment.id);

        static void Postfix(GraphEditor __instance, TrackNode __result, float? __state)
        {
            if (__result == null || __state == null) return;
            foreach (TrackSegment s in __instance.Graph.SegmentsConnectedTo(__result).ToList())
            {
                GaugeMap.Set(s.id, __state);
                GaugeEdits.Touch(__instance.Graph, s);
            }
        }
    }

    /// <summary>Dissolving a node: the merged segment takes the first segment's gauge, as it takes its other settings.</summary>
    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.DissolveNode))]
    internal static class DissolveInherits
    {
        static void Prefix(GraphEditor __instance, TrackNode node, out float? __state)
        {
            var segs = __instance.Graph.SegmentsConnectedTo(node);
            __state = segs.Count == 2 ? GaugeMap.GetOverride(segs[0].id) : null;
        }

        static void Postfix(GraphEditor __instance, TrackSegment __result, float? __state)
        {
            if (__result == null || __state == null) return;
            GaugeMap.Set(__result.id, __state);
            GaugeEdits.Touch(__instance.Graph, __result);
        }
    }
}
