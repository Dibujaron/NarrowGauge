using System.Collections.Generic;
using System.Linq;
using Game.MapEditor;
using HarmonyLib;
using Track;
using UI.Builder;

namespace NarrowGauge.Patches
{
    /// <summary>Undoable ballast edits, the same shape as GaugeEdits.</summary>
    internal static class BallastEdits
    {
        internal static void SetSegment(GraphEditor editor, TrackSegment segment, BallastLevel level)
        {
            BallastLevel old = Ballast.GetOverride(segment.id);
            editor.UndoManager.RegisterUndo(() => SetSegment(editor, segment, old), "Change Segment Ballast " + segment.id);
            Ballast.Set(segment.id, level);
            GaugeEdits.Touch(editor.Graph, segment);
        }

        internal static void SetDefault(GraphEditor editor, BallastLevel level)
        {
            BallastLevel old = Ballast.MapDefault;
            editor.UndoManager.RegisterUndo(() => SetDefault(editor, old), "Change Map Ballast");
            Ballast.SetDefault(level);
            Graph graph = editor.Graph;
            foreach (TrackNode node in graph.Nodes.ToList()) graph.OnNodeDidChange(node);
        }
    }

    internal static class BallastChoices
    {
        private const string SegmentTooltip =
            "How much ballast the track shows. Full is the game's; Light, Minimal and None suit a cheaply laid line " +
            "or a logging branch. Narrow-gauge track follows the map's narrow-gauge ballast unless set otherwise.";

        private const string MapTooltip =
            "Ballast for narrow-gauge track not set otherwise. Standard-gauge track keeps the game's ballast. " +
            "Custom levels can be typed into Map.json (narrowGauge.ballast) as { \"strength\", \"width\" }.";

        private static List<BallastLevel> Choices(BallastLevel current)
        {
            var list = BallastLevel.Presets.ToList();
            if (current != null && !list.Any(l => l.Same(current))) list.Add(current);
            return list;
        }

        internal static void AddSegmentField(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments)
        {
            if (segments == null || segments.Count == 0) return;
            List<BallastLevel> levels = segments.Select(Ballast.Of).ToList();
            bool mixed = levels.Any(l => !l.Same(levels[0]));
            BallastLevel shared = mixed ? null : levels[0];
            bool anyOverride = segments.Any(s => Ballast.HasOverride(s.id));
            string label = anyOverride ? "Ballast" : "Ballast (map)";

            InspectorField.AddChoiceField(builder, label, SegmentTooltip, mixed, strip =>
            {
                foreach (BallastLevel l in Choices(shared))
                {
                    BallastLevel choice = l;
                    InspectorField.AddChoiceSegment(strip, choice.Label, shared != null && shared.Same(choice), () =>
                    {
                        string action = $"Set Ballast: {choice.Label}" + (segments.Count > 1 ? $" ({segments.Count} segments)" : "");
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable(action, () =>
                        {
                            // Choosing what the segment would get anyway clears its override.
                            foreach (TrackSegment s in segments)
                                BallastEdits.SetSegment(editor, s, choice.Same(Ballast.DefaultFor(s)) ? null : choice);
                        });
                        context.Rebuild();
                    });
                }
            });
        }

        internal static void AddMapField(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            BallastLevel current = Ballast.MapDefault;
            InspectorField.AddChoiceField(builder, "Narrow Gauge Ballast", MapTooltip, false, strip =>
            {
                foreach (BallastLevel l in Choices(current))
                {
                    BallastLevel choice = l;
                    InspectorField.AddChoiceSegment(strip, choice.Label, current.Same(choice), () =>
                    {
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable($"Set Narrow Gauge Ballast: {choice.Label}",
                            () => BallastEdits.SetDefault(editor, choice));
                        context.Rebuild();
                    });
                }
            });
        }
    }

    /// <summary>Ballast field in the segment inspector, under Gauge.</summary>
    [HarmonyPatch(typeof(TrackInspector), "BuildStructureFields")]
    internal static class SegmentBallastField
    {
        [HarmonyPriority(Priority.Low)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments) =>
            BallastChoices.AddSegmentField(builder, context, segments);
    }

    /// <summary>Map ballast in the Track mode panel, under Map Gauge.</summary>
    [HarmonyPatch(typeof(TrackInspector), nameof(TrackInspector.BuildTrackModePanel))]
    internal static class MapBallastField
    {
        [HarmonyPriority(Priority.Low)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            if (context.MapEditor == null) return;
            BallastChoices.AddMapField(builder, context);
        }
    }

    // ---- New track keeps the ballast of the track it comes from ----

    [HarmonyPatch]
    internal static class CreateSegmentInheritsBallast
    {
        static IEnumerable<System.Reflection.MethodBase> TargetMethods() =>
            AccessTools.GetDeclaredMethods(typeof(GraphEditor)).Where(m => m.Name == nameof(GraphEditor.CreateSegment));

        static void Postfix(GraphEditor __instance, TrackSegment __result)
        {
            if (__result == null || Ballast.HasOverride(__result.id)) return;
            foreach (TrackNode end in new[] { __result.a, __result.b })
            {
                TrackSegment neighbour = __instance.Graph.SegmentsConnectedTo(end).FirstOrDefault(s => s != __result);
                if (neighbour == null) continue;
                BallastLevel level = Ballast.GetOverride(neighbour.id);
                if (level != null) { Ballast.Set(__result.id, level); GaugeEdits.Touch(__instance.Graph, __result); }
                return;
            }
        }
    }

    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.SubdivideSegment))]
    internal static class SubdivideInheritsBallast
    {
        static void Prefix(TrackSegment segment, out BallastLevel __state) => __state = Ballast.GetOverride(segment.id);

        static void Postfix(GraphEditor __instance, TrackNode __result, BallastLevel __state)
        {
            if (__result == null || __state == null) return;
            foreach (TrackSegment s in __instance.Graph.SegmentsConnectedTo(__result).ToList())
            {
                Ballast.Set(s.id, __state);
                GaugeEdits.Touch(__instance.Graph, s);
            }
        }
    }

    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.DissolveNode))]
    internal static class DissolveInheritsBallast
    {
        static void Prefix(GraphEditor __instance, TrackNode node, out BallastLevel __state)
        {
            var segs = __instance.Graph.SegmentsConnectedTo(node);
            __state = segs.Count == 2 ? Ballast.GetOverride(segs[0].id) : null;
        }

        static void Postfix(GraphEditor __instance, TrackSegment __result, BallastLevel __state)
        {
            if (__result == null || __state == null) return;
            Ballast.Set(__result.id, __state);
            GaugeEdits.Touch(__instance.Graph, __result);
        }
    }
}
