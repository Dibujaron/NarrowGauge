using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Game.MapEditor;
using HarmonyLib;
using Track;
using UI.Builder;
using UnityEngine;

namespace NarrowGauge.Patches
{
    // ---- Entry points: set the tie width of what is being built (GaugeScope.TieWidthScale reads it) ----

    [HarmonyPatch]
    internal static class SegmentTieWidthScope
    {
        static IEnumerable<MethodBase> TargetMethods() => new MethodBase[]
        {
            AccessTools.Method(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSegmentObject)),
            AccessTools.Method(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.RefreshSegmentModel)),
        };
        static void Prefix(SegmentProxy proxy, out float __state) => __state = TieWidth.Enter(TieWidth.Of(proxy.Segment));
        static void Finalizer(float __state) => TieWidth.Exit(__state);
    }

    [HarmonyPatch]
    internal static class NodeTieWidthScope
    {
        static IEnumerable<MethodBase> TargetMethods() => new MethodBase[]
        {
            AccessTools.Method(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSwitchObject)),
            AccessTools.Method(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateBumperObject)),
        };
        static void Prefix(TrackNode node, out float __state) => __state = TieWidth.Enter(TieWidth.OfNode(node));
        static void Finalizer(float __state) => TieWidth.Exit(__state);
    }

    /// <summary>Diamonds: the geometry is a struct; remember the width by centre, as for gauge and spacing.</summary>
    [HarmonyPatch(typeof(DiamondGeometry), nameof(DiamondGeometry.Calculate))]
    internal static class DiamondGeometryTieWidth
    {
        internal static readonly Dictionary<Vector3, float> ByCentre = new Dictionary<Vector3, float>();

        static void Postfix(DiamondGeometry __result, List<SegmentProxy> trackASegments, List<SegmentProxy> trackBSegments)
        {
            float w = TieWidth.OfSegments(trackASegments.Concat(trackBSegments));
            lock (ByCentre) ByCentre[__result.center] = w;
        }
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateDiamondObject))]
    internal static class DiamondTieWidthScope
    {
        static void Prefix(DiamondGeometry geometry, out float __state)
        {
            float w;
            lock (DiamondGeometryTieWidth.ByCentre)
                if (!DiamondGeometryTieWidth.ByCentre.TryGetValue(geometry.center, out w)) w = 0f;
            __state = TieWidth.Enter(w);
        }
        static void Finalizer(float __state) => TieWidth.Exit(__state);
    }

    // ---- Editor ----

    /// <summary>Undoable tie-width edits, the same shape as TieSpacingEdits.</summary>
    internal static class TieWidthEdits
    {
        internal static void SetSegment(GraphEditor editor, TrackSegment segment, float? metres)
        {
            float? old = TieWidth.GetOverride(segment.id);
            editor.UndoManager.RegisterUndo(() => SetSegment(editor, segment, old), "Change Segment Tie Width " + segment.id);
            TieWidth.Set(segment.id, metres);
            GaugeEdits.Touch(editor.Graph, segment);
        }

        internal static void SetDefault(GraphEditor editor, float? metres)
        {
            float? old = TieWidth.MapDefault;
            editor.UndoManager.RegisterUndo(() => SetDefault(editor, old), "Change Map Tie Width");
            TieWidth.SetDefault(metres);
            Graph graph = editor.Graph;
            foreach (TrackNode node in graph.Nodes.ToList()) graph.OnNodeDidChange(node);
        }
    }

    internal static class TieWidthChoices
    {
        private const string SegmentTooltip =
            "Width of each tie along the track. 9 in (0.23 m) is the game's and standard gauge's; narrow gauge mostly used " +
            "smaller ties (3 ft about 7 in, 2 ft about 6 in), but some lines laid big ones. Switch timbers take the widest " +
            "of the track they join. Narrow-gauge track follows the map's narrow-gauge tie width unless set otherwise.";

        private const string MapTooltip =
            "Tie width for narrow-gauge track not set otherwise. Gauge: by gauge, scaled like the tie's length (Cape about " +
            "7.7 in, 3 ft 7 in, 2 ft 6 in). Standard-gauge track keeps the game's 9 in. Other widths can be typed into " +
            "Map.json (narrowGauge.tieWidth), in metres.";

        private static List<float> Choices(float? current)
        {
            var list = TieWidth.Presets.ToList();
            if (current != null && !list.Any(w => TieWidth.Same(w, current.Value))) list.Add(current.Value);
            list.Sort();
            return list;
        }

        internal static void AddSegmentField(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments)
        {
            if (segments == null || segments.Count == 0) return;
            List<float> values = segments.Select(TieWidth.Of).ToList();
            bool mixed = values.Any(v => !TieWidth.Same(v, values[0]));
            float? shared = mixed ? (float?)null : values[0];
            InspectorField.AddChoiceField(builder, "Tie Width", SegmentTooltip, mixed, strip =>
            {
                foreach (float w in Choices(shared))
                {
                    float choice = w;
                    InspectorField.AddChoiceSegment(strip, TieWidth.ShortLabel(choice), shared != null && TieWidth.Same(shared.Value, choice), () =>
                    {
                        string action = $"Set Tie Width: {TieWidth.Label(choice)}" + (segments.Count > 1 ? $" ({segments.Count} segments)" : "");
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable(action, () =>
                        {
                            // Choosing what the segment would get anyway clears its override.
                            foreach (TrackSegment seg in segments)
                                TieWidthEdits.SetSegment(editor, seg, TieWidth.Same(choice, TieWidth.DefaultFor(seg)) ? (float?)null : choice);
                        });
                        context.Rebuild();
                    });
                }
            });
        }

        internal static void AddMapField(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            float? current = TieWidth.MapDefault;
            var choices = new List<float?> { null };
            choices.AddRange(Choices(current).Select(w => (float?)w));
            InspectorField.AddChoiceField(builder, "Narrow Gauge Tie Width", MapTooltip, false, strip =>
            {
                foreach (float? w in choices)
                {
                    float? choice = w;
                    bool selected = current == null ? choice == null : choice != null && TieWidth.Same(current.Value, choice.Value);
                    InspectorField.AddChoiceSegment(strip, TieWidth.ShortLabel(choice), selected, () =>
                    {
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable($"Set Narrow Gauge Tie Width: {TieWidth.Label(choice)}",
                            () => TieWidthEdits.SetDefault(editor, choice));
                        context.Rebuild();
                    });
                }
            });
        }
    }

    /// <summary>Tie width in the segment inspector, under Tie Spacing.</summary>
    [HarmonyPatch(typeof(TrackInspector), "BuildStructureFields")]
    internal static class SegmentTieWidthField
    {
        [HarmonyPriority(Priority.Low - 2)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments) =>
            TieWidthChoices.AddSegmentField(builder, context, segments);
    }

    /// <summary>Map tie width in the Track mode panel, under Narrow Gauge Tie Spacing.</summary>
    [HarmonyPatch(typeof(TrackInspector), nameof(TrackInspector.BuildTrackModePanel))]
    internal static class MapTieWidthField
    {
        [HarmonyPriority(Priority.Low - 2)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            if (context.MapEditor == null) return;
            TieWidthChoices.AddMapField(builder, context);
        }
    }

    // ---- New track keeps the tie width of the track it comes from ----

    [HarmonyPatch]
    internal static class CreateSegmentInheritsTieWidth
    {
        static IEnumerable<MethodBase> TargetMethods() =>
            AccessTools.GetDeclaredMethods(typeof(GraphEditor)).Where(m => m.Name == nameof(GraphEditor.CreateSegment));

        static void Postfix(GraphEditor __instance, TrackSegment __result)
        {
            if (__result == null || TieWidth.HasOverride(__result.id)) return;
            foreach (TrackNode end in new[] { __result.a, __result.b })
            {
                TrackSegment neighbour = __instance.Graph.SegmentsConnectedTo(end).FirstOrDefault(s => s != __result);
                if (neighbour == null) continue;
                float? width = TieWidth.GetOverride(neighbour.id);
                if (width != null) { TieWidth.Set(__result.id, width); GaugeEdits.Touch(__instance.Graph, __result); }
                return;
            }
        }
    }

    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.SubdivideSegment))]
    internal static class SubdivideInheritsTieWidth
    {
        static void Prefix(TrackSegment segment, out float? __state) => __state = TieWidth.GetOverride(segment.id);

        static void Postfix(GraphEditor __instance, TrackNode __result, float? __state)
        {
            if (__result == null || __state == null) return;
            foreach (TrackSegment s in __instance.Graph.SegmentsConnectedTo(__result).ToList())
            {
                TieWidth.Set(s.id, __state);
                GaugeEdits.Touch(__instance.Graph, s);
            }
        }
    }

    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.DissolveNode))]
    internal static class DissolveInheritsTieWidth
    {
        static void Prefix(GraphEditor __instance, TrackNode node, out float? __state)
        {
            var segs = __instance.Graph.SegmentsConnectedTo(node);
            __state = segs.Count == 2 ? TieWidth.GetOverride(segs[0].id) : null;
        }

        static void Postfix(GraphEditor __instance, TrackSegment __result, float? __state)
        {
            if (__result == null || __state == null) return;
            TieWidth.Set(__result.id, __state);
            GaugeEdits.Touch(__instance.Graph, __result);
        }
    }
}
