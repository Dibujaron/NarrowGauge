using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Game.MapEditor;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Track;
using UI.Builder;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// Where switch stands stand. The stand prefab is modelled around the track centreline of standard gauge: its
    /// origin is the centreline (at rail-base height), the stand sits out on its local -x side, and its headblock
    /// ties run across both rails. On narrow gauge the near rail is closer in, so the stand stood as far out as on
    /// standard gauge, with a gap to the points (issue #11).
    ///
    /// The stand is moved in by half the difference in gauge, so it stands as far from its rail as on standard
    /// gauge, plus an inset: how much closer to its rail than on standard gauge. A line with a tight loading gauge
    /// and close track centres set its stands closer in. The inset is 0 unless the map sets one for its
    /// narrow-gauge switches or a switch its own.
    ///
    /// Map.json, in the narrowGauge section, metres (negative is further out):
    ///   "switchStandInset": 0.3,                        narrow-gauge switches without an override (default 0)
    ///   "switchStandInsetNodes": { "N1a2b3c": 0.15 }    per switch, any gauge
    /// </summary>
    internal static class SwitchStands
    {
        internal const string Key = "switchStandInset";
        internal const string NodesKey = "switchStandInsetNodes";

        internal const float Min = -0.5f;
        internal const float Max = 0.8f;

        /// <summary>The editor's choices. Anything else can be typed into Map.json.</summary>
        internal static readonly float[] Presets = { -0.2f, 0f, 0.15f, 0.3f, 0.45f, 0.6f };

        private static readonly object Lock = new object();
        private static float? _default;
        private static readonly Dictionary<string, float> Overrides = new Dictionary<string, float>(StringComparer.Ordinal);

        internal static bool Same(float a, float b) => Mathf.Abs(a - b) < 0.001f;

        internal static float Clamp(float metres) => Mathf.Clamp(metres, Min, Max);

        internal static string ShortLabel(float metres) =>
            Same(metres, 0f) ? "0" : metres.ToString("+0.0#;-0.0#", CultureInfo.InvariantCulture);

        internal static string Label(float metres) =>
            Same(metres, 0f) ? "as on standard gauge" : ShortLabel(metres) + " m";

        internal static float? MapDefault
        {
            get { lock (Lock) return _default; }
        }

        /// <summary>Half the difference in gauge: how far in a stand goes to stand as far from its rail as on standard gauge.</summary>
        internal static float GaugeInset(Gauge gauge) => (Gauge.Standard.Inside - gauge.Inside) / 2f;

        internal static float? GetOverride(string nodeId)
        {
            lock (Lock) return Overrides.TryGetValue(nodeId, out float m) ? m : (float?)null;
        }

        /// <summary>What a switch gets with no override: the map's inset on narrow gauge, else 0.</summary>
        internal static float DefaultFor(TrackNode node) =>
            Gauges.IsStandard(GaugeMap.OfNode(node).Inside) ? 0f : MapDefault ?? 0f;

        /// <summary>The extra inset of a switch: its override, else its default.</summary>
        internal static float InsetOf(TrackNode node)
        {
            if (node == null) return 0f;
            return GetOverride(node.id) ?? DefaultFor(node);
        }

        internal static void Set(string nodeId, float? metres)
        {
            lock (Lock)
            {
                if (metres == null) Overrides.Remove(nodeId);
                else Overrides[nodeId] = Clamp(metres.Value);
            }
        }

        internal static void SetDefault(float? metres)
        {
            lock (Lock) _default = metres == null || Same(metres.Value, 0f) ? (float?)null : Clamp(metres.Value);
        }

        // ---- Map.json ----

        private static bool TryParse(JToken token, out float metres)
        {
            metres = 0f;
            if (token == null || (token.Type != JTokenType.Float && token.Type != JTokenType.Integer)) return false;
            float v = token.Value<float>();
            if (float.IsNaN(v)) return false;
            metres = Clamp(v);
            return true;
        }

        internal static void LoadFrom(JObject section)
        {
            lock (Lock)
            {
                _default = null;
                Overrides.Clear();
                JToken def = section?[Key];
                if (def != null && def.Type != JTokenType.Null)
                {
                    if (TryParse(def, out float m)) _default = Same(m, 0f) ? (float?)null : m;
                    else Loader.LogError($"Map.json {GaugeMap.SectionName}.{Key}: '{def}' is not a distance in metres (e.g. 0.3)");
                }
                int bad = 0;
                if (section?[NodesKey] is JObject nodes)
                {
                    foreach (JProperty p in nodes.Properties())
                    {
                        if (TryParse(p.Value, out float m)) Overrides[p.Name] = m;
                        else bad++;
                    }
                }
                if (_default != null || Overrides.Count > 0 || bad > 0)
                    Loader.Log($"Switch stands: narrow gauge {Label(_default ?? 0f)}, {Overrides.Count} switch override(s)" +
                               (bad > 0 ? $", {bad} unreadable" : ""));
            }
        }

        internal static JToken DefaultToJson()
        {
            lock (Lock) return _default == null ? null : new JValue(Math.Round(_default.Value, 3));
        }

        internal static JObject NodesToJson(Graph graph)
        {
            lock (Lock)
            {
                var nodes = new JObject();
                foreach (var kv in Overrides.OrderBy(kv => kv.Key, StringComparer.Ordinal))
                {
                    if (graph != null && graph.GetNode(kv.Key) == null) continue;
                    nodes[kv.Key] = Math.Round(kv.Value, 3);
                }
                return nodes.Count > 0 ? nodes : null;
            }
        }
    }
}

namespace NarrowGauge.Patches
{
    /// <summary>Calculate runs in the switch's gauge scope (SwitchCalculateScope); postfixes run before its finalizer.</summary>
    [HarmonyPatch(typeof(SwitchGeometry), nameof(SwitchGeometry.Calculate))]
    internal static class SwitchStandPosition
    {
        static void Postfix(ref SwitchGeometry __result, TrackNode node)
        {
            float move = SwitchStands.GaugeInset(GaugeScope.Current()) + SwitchStands.InsetOf(node);
            if (Mathf.Abs(move) < 0.001f) return;
            // The stand's local +x points from the stand towards the track, whichever way the stand is flipped.
            __result.standPosition += __result.standRotation * (Vector3.right * move);
        }
    }

    /// <summary>
    /// The headblock ties came in with the stand. Keep their stand end there and bring their far end in by the
    /// whole difference in gauge, so they hang past the far rail as on standard gauge; give them the switch's tie width.
    /// </summary>
    [HarmonyPatch(typeof(TrackObjectBuilder), "CreateSwitchStand")]
    internal static class SwitchStandHeadblockTies
    {
        static void Postfix(SwitchStand __result, TrackNode node)
        {
            if (__result == null || __result.tieRenderers == null) return;
            float gaugeInset = SwitchStands.GaugeInset(GaugeScope.Current());
            float move = gaugeInset + SwitchStands.InsetOf(node);   // how far the stand came in
            float shorten = (move + gaugeInset) / 2f;                 // off each half of the tie
            float widthScale = GaugeScope.TieWidthScale();
            if (Mathf.Abs(shorten) < 0.001f && Mathf.Abs(widthScale - 1f) < 0.001f) return;

            Transform stand = __result.transform;
            Vector3 across = stand.right;
            Vector3 up = stand.up;
            foreach (Renderer renderer in __result.tieRenderers)
            {
                MeshFilter filter = renderer != null ? renderer.GetComponent<MeshFilter>() : null;
                if (filter == null || filter.sharedMesh == null) continue;
                Transform t = renderer.transform;
                Bounds bounds = filter.sharedMesh.bounds;

                // Which of the mesh's axes runs across the track (length), which up (thickness), which along (width).
                int lengthAxis = -1, upAxis = -1;
                float half = 0f, bestUp = 0f;
                for (int i = 0; i < 3; i++)
                {
                    Vector3 axis = Vector3.zero;
                    axis[i] = bounds.extents[i];
                    Vector3 world = t.TransformVector(axis);
                    float a = Mathf.Abs(Vector3.Dot(world, across));
                    if (a > half) { half = a; lengthAxis = i; }
                    float u = world.sqrMagnitude > 1e-8f ? Mathf.Abs(Vector3.Dot(world.normalized, up)) : 0f;
                    if (u > bestUp) { bestUp = u; upAxis = i; }
                }
                if (lengthAxis < 0 || upAxis < 0 || upAxis == lengthAxis) continue;
                if (half - shorten < 0.25f) continue; // not a tie across the track
                int widthAxis = 3 - lengthAxis - upAxis;

                Vector3 centreBefore = t.TransformPoint(bounds.center);
                Vector3 scale = t.localScale;
                scale[lengthAxis] *= (half - shorten) / half;
                scale[widthAxis] *= widthScale;
                t.localScale = scale;
                Vector3 centreAfter = t.TransformPoint(bounds.center);
                t.position += centreBefore - centreAfter - across * shorten;
            }
        }
    }

    // ---- Editor ----

    internal static class SwitchStandEdits
    {
        internal static void SetNode(GraphEditor editor, TrackNode node, float? metres)
        {
            float? old = SwitchStands.GetOverride(node.id);
            editor.UndoManager.RegisterUndo(() => SetNode(editor, node, old), "Change Switch Stand Inset " + node.id);
            SwitchStands.Set(node.id, metres);
            editor.Graph.OnNodeDidChange(node);
        }

        internal static void SetDefault(GraphEditor editor, float? metres)
        {
            float? old = SwitchStands.MapDefault;
            editor.UndoManager.RegisterUndo(() => SetDefault(editor, old), "Change Map Switch Stand Inset");
            SwitchStands.SetDefault(metres);
            Graph graph = editor.Graph;
            foreach (TrackNode node in graph.Nodes.ToList()) graph.OnNodeDidChange(node);
        }
    }

    internal static class SwitchStandChoices
    {
        private const string NodeTooltip =
            "How much closer to its rail the switch stand sits than on standard gauge, in metres (negative: further out). " +
            "On any gauge the stand already keeps its standard-gauge distance from its rail; bring it in further where " +
            "track centres are close. Follows the map's narrow-gauge setting unless set here.";

        private const string MapTooltip =
            "How much closer to their rail switch stands sit on narrow-gauge switches than on standard gauge, in metres, " +
            "unless a switch says otherwise. 0 keeps the standard-gauge distance from the rail. A line with a tight loading " +
            "gauge and close track centres sets its stands closer in. Other values can be typed into Map.json " +
            "(narrowGauge.switchStandInset).";

        private static List<float> Choices(float current)
        {
            var list = SwitchStands.Presets.ToList();
            if (!list.Any(m => SwitchStands.Same(m, current))) list.Add(current);
            list.Sort();
            return list;
        }

        internal static void AddNodeField(UIPanelBuilder builder, MapEditorInspectorContext context, TrackNode node)
        {
            float current = SwitchStands.InsetOf(node);
            InspectorField.AddChoiceField(builder, "Switch Stand Inset", NodeTooltip, false, strip =>
            {
                foreach (float m in Choices(current))
                {
                    float choice = m;
                    InspectorField.AddChoiceSegment(strip, SwitchStands.ShortLabel(choice), SwitchStands.Same(current, choice), () =>
                    {
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable($"Set Switch Stand Inset: {SwitchStands.Label(choice)}", () =>
                            // Choosing what the switch would get anyway clears its override.
                            SwitchStandEdits.SetNode(editor, node, SwitchStands.Same(choice, SwitchStands.DefaultFor(node)) ? (float?)null : choice));
                        context.Rebuild();
                    });
                }
            });
        }

        internal static void AddMapField(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            float current = SwitchStands.MapDefault ?? 0f;
            InspectorField.AddChoiceField(builder, "Narrow Gauge Switch Stand Inset", MapTooltip, false, strip =>
            {
                foreach (float m in Choices(current))
                {
                    float choice = m;
                    InspectorField.AddChoiceSegment(strip, SwitchStands.ShortLabel(choice), SwitchStands.Same(current, choice), () =>
                    {
                        GraphEditor editor = context.MapEditor.GraphEditor;
                        context.MapEditor.PerformUndoable($"Set Narrow Gauge Switch Stand Inset: {SwitchStands.Label(choice)}",
                            () => SwitchStandEdits.SetDefault(editor, choice));
                        context.Rebuild();
                    });
                }
            });
        }
    }

    /// <summary>Under the game's Switch Stand side choice in the node inspector.</summary>
    [HarmonyPatch(typeof(TrackInspector), "BuildSwitchStandSideField")]
    internal static class NodeSwitchStandField
    {
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context, TrackNode node) =>
            SwitchStandChoices.AddNodeField(builder, context, node);
    }

    /// <summary>Map switch stand inset in the Track mode panel, under Narrow Gauge Tie Width.</summary>
    [HarmonyPatch(typeof(TrackInspector), nameof(TrackInspector.BuildTrackModePanel))]
    internal static class MapSwitchStandField
    {
        [HarmonyPriority(Priority.Low - 3)]
        static void Postfix(UIPanelBuilder builder, MapEditorInspectorContext context)
        {
            if (context.MapEditor == null) return;
            SwitchStandChoices.AddMapField(builder, context);
        }
    }
}
