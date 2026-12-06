using System.Collections.Generic;
using System.Linq;
using Game.MapEditor;
using Track;

namespace NarrowGauge
{
    /// <summary>
    /// Undoable gauge edits for the map editor. Same shape as the game's own GraphEditor setters: each records
    /// an undo that calls itself with the old value (which in turn records the redo), then queues the affected
    /// track for rebuild. Registering an undo also marks the map dirty, so Save picks the change up.
    /// </summary>
    internal static class GaugeEdits
    {
        /// <summary>Sets a segment's gauge. Null, or the map default, clears its override.</summary>
        internal static void SetSegment(GraphEditor editor, TrackSegment segment, float? inside)
        {
            float? old = GaugeMap.GetOverride(segment.id);
            editor.UndoManager.RegisterUndo(() => SetSegment(editor, segment, old), "Change Segment Gauge " + segment.id);
            GaugeMap.Set(segment.id, inside);
            Touch(editor.Graph, segment);
        }

        /// <summary>Changes the map default; segments without an override follow it.</summary>
        internal static void SetDefault(GraphEditor editor, float inside)
        {
            var overrides = GaugeMap.SnapshotOverrides();
            foreach (string id in overrides.Where(kv => Gauges.Same(kv.Value, inside)).Select(kv => kv.Key).ToList())
                overrides.Remove(id);
            SetMapState(editor, inside, overrides);
        }

        private static void SetMapState(GraphEditor editor, float inside, Dictionary<string, float> overrides)
        {
            float oldDefault = GaugeMap.DefaultInside;
            var oldOverrides = GaugeMap.SnapshotOverrides();
            editor.UndoManager.RegisterUndo(() => SetMapState(editor, oldDefault, oldOverrides), "Change Map Gauge");
            GaugeMap.RestoreDefault(inside, overrides);
            Graph graph = editor.Graph;
            foreach (TrackNode node in graph.Nodes.ToList()) graph.OnNodeDidChange(node);
        }

        /// <summary>Queues a segment, and the switches and bumpers at its ends, for rebuild.</summary>
        internal static void Touch(Graph graph, TrackSegment segment)
        {
            if (graph == null || segment == null) return;
            graph.OnNodeDidChange(segment.a);
            graph.OnNodeDidChange(segment.b);
        }

        /// <summary>
        /// The gauge a new segment between two nodes should take: that of the track it joins, looking at
        /// end a first. Null if it joins nothing (it follows the map default).
        /// </summary>
        internal static float? InheritedAt(Graph graph, TrackSegment segment)
        {
            foreach (TrackNode end in new[] { segment.a, segment.b })
            {
                TrackSegment neighbour = graph.SegmentsConnectedTo(end).FirstOrDefault(s => s != segment);
                if (neighbour != null) return GaugeMap.InsideOf(neighbour);
            }
            return null;
        }
    }
}
