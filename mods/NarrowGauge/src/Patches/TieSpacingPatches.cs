using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Game.MapEditor;
using HarmonyLib;
using Track;
using UI.Builder;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Plain-track ties: CreateSegmentModel passes <c>TieSpacingFor(flags)</c> to CreateTrackObject, which lays the
    /// ties and the far-LOD tie run at that spacing. Pass it through TieSpacing.SpacingFor with the segment.
    /// (Patching TieSpacingFor itself is unsafe: it is small enough to be inlined, and switches use it too.)
    /// </summary>
    [HarmonyPatch(typeof(TrackObjectBuilder), "CreateSegmentModel")]
    internal static class SegmentTieSpacing
    {
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            MethodInfo spacingFor = AccessTools.Method(typeof(TrackObjectBuilder), "TieSpacingFor");
            MethodInfo ours = AccessTools.Method(typeof(TieSpacing), nameof(TieSpacing.SpacingFor));
            int replaced = 0;
            foreach (var ci in instructions)
            {
                yield return ci;
                if (ci.Calls(spacingFor))
                {
                    yield return new CodeInstruction(OpCodes.Ldarg_1); // SegmentProxy segment
                    yield return new CodeInstruction(OpCodes.Call, ours);
                    replaced++;
                }
            }
            if (replaced != 1) Loader.LogError($"SegmentTieSpacing: expected 1 TieSpacingFor call in CreateSegmentModel, found {replaced}");
        }
    }

    // ---- Switches and diamonds ----
    // The geometry lays the long timbers at the spacing it is given and works out where the leg ties start;
    // CreateJunctionTies then lays the leg ties from there at TieSpacingFor(flags). Both must get the same value.

    [HarmonyPatch(typeof(SwitchGeometry), nameof(SwitchGeometry.Calculate))]
    internal static class SwitchGeometryTieSpacing
    {
        static void Prefix(TrackNode node, ref float tieSpacing) => tieSpacing = TieSpacing.ForNode(tieSpacing, node);
    }

    /// <summary>MeasureLegZones lays the legs out again to measure them; give it the same spacing.</summary>
    [HarmonyPatch(typeof(SwitchGeometry), nameof(SwitchGeometry.MeasureLegZones))]
    internal static class SwitchMeasureTieSpacing
    {
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            MethodInfo spacingFor = AccessTools.Method(typeof(SwitchGeometry), "TieSpacingFor");
            MethodInfo ours = AccessTools.Method(typeof(TieSpacing), nameof(TieSpacing.ForNode));
            int replaced = 0;
            foreach (var ci in instructions)
            {
                yield return ci;
                if (ci.Calls(spacingFor))
                {
                    yield return new CodeInstruction(OpCodes.Ldarg_0); // TrackNode node
                    yield return new CodeInstruction(OpCodes.Call, ours);
                    replaced++;
                }
            }
            if (replaced != 1) Loader.LogError($"SwitchMeasureTieSpacing: expected 1 TieSpacingFor call in MeasureLegZones, found {replaced}");
        }
    }

    [HarmonyPatch(typeof(DiamondGeometry), nameof(DiamondGeometry.Calculate))]
    internal static class DiamondGeometryTieSpacing
    {
        internal static readonly Dictionary<Vector3, float> ByCentre = new Dictionary<Vector3, float>();

        static void Prefix(List<SegmentProxy> trackASegments, List<SegmentProxy> trackBSegments, ref float tieSpacing)
        {
            if (TieSpacing.Same(tieSpacing, TieSpacing.Game))
                tieSpacing = TieSpacing.OfSegments(trackASegments.Concat(trackBSegments));
        }

        static void Postfix(DiamondGeometry __result, float tieSpacing)
        {
            lock (ByCentre) ByCentre[__result.center] = tieSpacing;
        }
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSwitchObject))]
    internal static class SwitchObjectTieSpacing
    {
        static void Prefix(TrackNode node, out float __state) => __state = TieSpacing.SetJunction(TieSpacing.OfNode(node));
        static void Finalizer(float __state) => TieSpacing.RestoreJunction(__state);
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateDiamondObject))]
    internal static class DiamondObjectTieSpacing
    {
        static void Prefix(DiamondGeometry geometry, out float __state)
        {
            float spacing;
            lock (DiamondGeometryTieSpacing.ByCentre)
                if (!DiamondGeometryTieSpacing.ByCentre.TryGetValue(geometry.center, out spacing)) spacing = TieSpacing.Game;
            __state = TieSpacing.SetJunction(spacing);
        }
        static void Finalizer(float __state) => TieSpacing.RestoreJunction(__state);
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), "CreateJunctionTies")]
    internal static class JunctionTieSpacing
    {
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            MethodInfo spacingFor = AccessTools.Method(typeof(TrackObjectBuilder), "TieSpacingFor");
            MethodInfo ours = AccessTools.Method(typeof(TieSpacing), nameof(TieSpacing.ForJunction));
            int replaced = 0;
            foreach (var ci in instructions)
            {
                yield return ci;
                if (ci.Calls(spacingFor))
                {
                    yield return new CodeInstruction(OpCodes.Call, ours);
                    replaced++;
                }
            }
            if (replaced != 1) Loader.LogError($"JunctionTieSpacing: expected 1 TieSpacingFor call in CreateJunctionTies, found {replaced}");
        }
    }

    /// <summary>Undoable tie-spacing edits, the same shape as BallastEdits.</summary>
    internal static class TieSpacingEdits
    {
        internal static void SetSegment(GraphEditor editor, TrackSegment segment, float? metres)
        {
            float? old = TieSpacing.GetOverride(segment.id);
            editor.UndoManager.RegisterUndo(() => SetSegment(editor, segment, old), "Change Segment Tie Spacing " + segment.id);
            TieSpacing.Set(segment.id, metres);
            GaugeEdits.Touch(editor.Graph, segment);
        }

        internal static void SetDefault(GraphEditor editor, float? metres)
        {
            float? old = TieSpacing.MapDefault;
            editor.UndoManager.RegisterUndo(() => SetDefault(editor, old), "Change Map Tie Spacing");
            TieSpacing.SetDefault(metres);
            Graph graph = editor.Graph;
            foreach (TrackNode node in graph.Nodes.ToList()) graph.OnNodeDidChange(node);
        }
    }

    internal static class TieSpacingChoices
    {
        private const string SegmentTooltip =
            "Distance between tie centres, in metres. 0.55 m is the game's, and about what most real lines used; 0.6-0.65 m " +
            "suits a light line, 0.75-0.9 m a scrappy branch. Switches take the closest spacing of the track they join; bridges keep the game's. Narrow-gauge track follows the map's " +
            "narrow-gauge tie spacing unless set otherwise.";

        private const string MapTooltip =
            "Tie spacing for narrow-gauge track not set otherwise, in metres. Gauge: by gauge, Cape and wider 0.55 m, 3 ft 0.6 m, " +
            "2 ft 0.65 m. Standard-gauge track keeps the game's 0.55 m. Other spacings can be typed into Map.json " +
            "(narrowGauge.tieSpacing), in metres.";

        private static List<float> Choices(float? current)
        {
            var list = TieSpacing.Presets.ToList();
            if (current != null && !list.Any(s => TieSpacing.Same(s, current.Value))) list.Add(current.Value);
            return list;
        }

        internal static void AddSegmentField(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments)
        {
            if (segments == null || segments.Count == 0) return;
            List<float> values = segments.Select(TieSpacing.Of).ToList();
            bool mixed = values.Any(v => !TieSpacing.Same(v, values[0]));
            float? shared = mixed ? (float?)null : values[0];
            InspectorField.AddChoiceField(builder, "Tie Spacing", SegmentTooltip, mixed, strip =>
            {
                foreach (float s in Choices(shared))
                {
                    float choice = s;
                    InspectorField.AddChoiceSegment(strip, TieSpacing.ShortLabel(choice), shared != null && TieSpacing.Same(shared.Value, choice), () =>
                    {
                        string action = $"Set Tie Spacing: {TieSpacing.Label(choice)}" + (segments.Count > 1 ? $" ({segments.Count} segments)" : "");
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable(action, () =>
                        {
                            // Choosing what the segment would get anyway clears its override.
                            foreach (TrackSegment seg in segments)
                                TieSpacingEdits.SetSegment(editor, seg, TieSpacing.Same(choice, TieSpacing.DefaultFor(seg)) ? (float?)null : choice);
                        });
                        context.Rebuild();
                    });
                }
            });
        }

        internal static void AddMapField(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            float? current = TieSpacing.MapDefault;
            var choices = new List<float?> { null };
            choices.AddRange(Choices(current).Select(s => (float?)s));
            InspectorField.AddChoiceField(builder, "Narrow Gauge Tie Spacing", MapTooltip, false, strip =>
            {
                foreach (float? s in choices)
                {
                    float? choice = s;
                    bool selected = current == null ? choice == null : choice != null && TieSpacing.Same(current.Value, choice.Value);
                    InspectorField.AddChoiceSegment(strip, TieSpacing.ShortLabel(choice), selected, () =>
                    {
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable($"Set Narrow Gauge Tie Spacing: {TieSpacing.Label(choice)}",
                            () => TieSpacingEdits.SetDefault(editor, choice));
                        context.Rebuild();
                    });
                }
            });
        }
    }

    /// <summary>Tie spacing in the segment inspector, under Ballast.</summary>
    [HarmonyPatch(typeof(TrackInspector), "BuildStructureFields")]
    internal static class SegmentTieSpacingField
    {
        [HarmonyPriority(Priority.Low - 1)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, IReadOnlyList<TrackSegment> segments) =>
            TieSpacingChoices.AddSegmentField(builder, context, segments);
    }

    /// <summary>Map tie spacing in the Track mode panel, under Narrow Gauge Ballast.</summary>
    [HarmonyPatch(typeof(TrackInspector), nameof(TrackInspector.BuildTrackModePanel))]
    internal static class MapTieSpacingField
    {
        [HarmonyPriority(Priority.Low - 1)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            if (context.MapEditor == null) return;
            TieSpacingChoices.AddMapField(builder, context);
        }
    }

    // ---- New track keeps the tie spacing of the track it comes from ----

    [HarmonyPatch]
    internal static class CreateSegmentInheritsTieSpacing
    {
        static IEnumerable<MethodBase> TargetMethods() =>
            AccessTools.GetDeclaredMethods(typeof(GraphEditor)).Where(m => m.Name == nameof(GraphEditor.CreateSegment));

        static void Postfix(GraphEditor __instance, TrackSegment __result)
        {
            if (__result == null || TieSpacing.HasOverride(__result.id)) return;
            foreach (TrackNode end in new[] { __result.a, __result.b })
            {
                TrackSegment neighbour = __instance.Graph.SegmentsConnectedTo(end).FirstOrDefault(s => s != __result);
                if (neighbour == null) continue;
                float? spacing = TieSpacing.GetOverride(neighbour.id);
                if (spacing != null) { TieSpacing.Set(__result.id, spacing); GaugeEdits.Touch(__instance.Graph, __result); }
                return;
            }
        }
    }

    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.SubdivideSegment))]
    internal static class SubdivideInheritsTieSpacing
    {
        static void Prefix(TrackSegment segment, out float? __state) => __state = TieSpacing.GetOverride(segment.id);

        static void Postfix(GraphEditor __instance, TrackNode __result, float? __state)
        {
            if (__result == null || __state == null) return;
            foreach (TrackSegment s in __instance.Graph.SegmentsConnectedTo(__result).ToList())
            {
                TieSpacing.Set(s.id, __state);
                GaugeEdits.Touch(__instance.Graph, s);
            }
        }
    }

    [HarmonyPatch(typeof(GraphEditor), nameof(GraphEditor.DissolveNode))]
    internal static class DissolveInheritsTieSpacing
    {
        static void Prefix(GraphEditor __instance, TrackNode node, out float? __state)
        {
            var segs = __instance.Graph.SegmentsConnectedTo(node);
            __state = segs.Count == 2 ? TieSpacing.GetOverride(segs[0].id) : null;
        }

        static void Postfix(GraphEditor __instance, TrackSegment __result, float? __state)
        {
            if (__result == null || __state == null) return;
            TieSpacing.Set(__result.id, __state);
            GaugeEdits.Touch(__instance.Graph, __result);
        }
    }
}
