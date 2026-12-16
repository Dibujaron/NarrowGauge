using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Track;

namespace NarrowGauge
{
    /// <summary>
    /// The gauge of every segment on the loaded map: a map-wide default plus per-segment overrides.
    ///
    /// Stored as a top-level section of the map's Map.json, which the game keeps intact through loading,
    /// layer composition and the map editor's save (MapDTO has [JsonExtensionData]):
    ///
    ///   "narrowGauge": {
    ///     "default": "3ft",
    ///     "segments": { "S1a2b3c": "standard" },
    ///     "deliveryOnly": [ "industry.interchange" ],  (see DeliveryPoints)
    ///     "homeFleet": [ "industry.interchange" ],     (see HomeFleet)
    ///     "ballast": "light",                          (see Ballast)
    ///     "ballastSegments": { "S1a2b3c": "minimal" },
    ///     "tieSpacing": 0.7,                           (see TieSpacing)
    ///     "tieSpacingSegments": { "S1a2b3c": 0.85 },
    ///     "tieWidth": 0.23,                            (see TieWidth)
    ///     "tieWidthSegments": { "S1a2b3c": 0.2 },
    ///     "switchStandInset": 0.3,                     (see SwitchStands)
    ///     "switchStandInsetNodes": { "N1a2b3c": 0.15 }
    ///   }
    ///
    /// Track only changes in the map editor, so this is map data: every multiplayer client loads the same
    /// file, and nothing needs to go into saves or over the network.
    /// </summary>
    internal static class GaugeMap
    {
        internal const string SectionName = "narrowGauge";

        private static readonly object Lock = new object();
        private static float _defaultInside = Track.Gauge.Standard.Inside;
        private static readonly Dictionary<string, float> Overrides = new Dictionary<string, float>(StringComparer.Ordinal);

        internal static float DefaultInside
        {
            get { lock (Lock) return _defaultInside; }
        }

        /// <summary>True once any non-standard gauge is in play, so standard-only maps skip all lookups.</summary>
        internal static bool AnyNonStandard { get; private set; }

        /// <summary>Raised after the map's gauges change: a map load or an editor edit (including undo).</summary>
        internal static event Action Changed;

        private static void RaiseChanged()
        {
            try { Changed?.Invoke(); }
            catch (Exception e) { Loader.LogError($"Gauge change listener failed: {e}"); }
        }

        internal static float InsideOf(TrackSegment segment)
        {
            if (segment == null) return Track.Gauge.Standard.Inside;
            lock (Lock)
            {
                return Overrides.TryGetValue(segment.id, out float inside) ? inside : _defaultInside;
            }
        }

        internal static Gauge Of(TrackSegment segment)
        {
            if (!AnyNonStandard) return Track.Gauge.Standard;
            return Gauges.WithInside(InsideOf(segment));
        }

        /// <summary>The gauge at a node: that of its first connected segment.</summary>
        internal static Gauge OfNode(TrackNode node)
        {
            if (!AnyNonStandard || node == null) return Track.Gauge.Standard;
            Graph graph = Graph.Shared;
            if (graph == null) return Gauges.WithInside(DefaultInside);
            IReadOnlyList<TrackSegment> segments = graph.SegmentsConnectedTo(node);
            return segments != null && segments.Count > 0 ? Of(segments[0]) : Gauges.WithInside(DefaultInside);
        }

        internal static bool HasOverride(string segmentId)
        {
            lock (Lock) return Overrides.ContainsKey(segmentId);
        }

        /// <summary>Sets a segment's gauge. Null, or the map default, removes its override.</summary>
        internal static void Set(string segmentId, float? inside)
        {
            lock (Lock)
            {
                if (inside == null || Math.Abs(inside.Value - _defaultInside) < 0.0005f)
                    Overrides.Remove(segmentId);
                else
                    Overrides[segmentId] = inside.Value;
                RecomputeAnyNonStandard();
            }
            RaiseChanged();
        }

        /// <summary>The override for a segment, if it has one.</summary>
        internal static float? GetOverride(string segmentId)
        {
            lock (Lock) return Overrides.TryGetValue(segmentId, out float v) ? v : (float?)null;
        }

        /// <summary>
        /// Changes the map default. Every segment without an override follows it; overrides equal to the new
        /// default are dropped.
        /// </summary>
        internal static void SetDefault(float inside)
        {
            lock (Lock)
            {
                _defaultInside = inside;
                foreach (string id in Overrides.Where(kv => Math.Abs(kv.Value - inside) < 0.0005f).Select(kv => kv.Key).ToList())
                    Overrides.Remove(id);
                RecomputeAnyNonStandard();
            }
            RaiseChanged();
        }

        /// <summary>Like <see cref="SetDefault"/> but leaves overrides alone; used by undo.</summary>
        internal static void RestoreDefault(float inside, Dictionary<string, float> overrides)
        {
            lock (Lock)
            {
                _defaultInside = inside;
                Overrides.Clear();
                foreach (var kv in overrides) Overrides[kv.Key] = kv.Value;
                RecomputeAnyNonStandard();
            }
            RaiseChanged();
        }

        internal static Dictionary<string, float> SnapshotOverrides()
        {
            lock (Lock) return new Dictionary<string, float>(Overrides, StringComparer.Ordinal);
        }

        private static void RecomputeAnyNonStandard()
        {
            AnyNonStandard = !Gauges.IsStandard(_defaultInside) || Overrides.Values.Any(v => !Gauges.IsStandard(v));
        }

        // ---- Map.json ----

        internal static void LoadFrom(JToken section)
        {
            lock (Lock)
            {
                _defaultInside = Track.Gauge.Standard.Inside;
                Overrides.Clear();
                int bad = 0;
                if (section is JObject obj)
                {
                    string def = obj.Value<string>("default");
                    if (def != null)
                    {
                        if (Gauges.TryParse(def, out float d)) _defaultInside = d;
                        else Loader.LogError($"Map.json {SectionName}.default: unknown gauge '{def}'; using standard");
                    }
                    if (obj["segments"] is JObject segs)
                    {
                        foreach (JProperty p in segs.Properties())
                        {
                            if (p.Value.Type == JTokenType.Null) continue;
                            if (Gauges.TryParse(p.Value.ToString(), out float g))
                            {
                                if (Math.Abs(g - _defaultInside) >= 0.0005f) Overrides[p.Name] = g;
                            }
                            else bad++;
                        }
                    }
                }
                DeliveryPoints.LoadFrom((section as JObject)?[DeliveryPoints.Key]);
                HomeFleet.Interchanges.LoadFrom((section as JObject)?[HomeFleet.Interchanges.Key]);
                Ballast.LoadFrom(section as JObject);
                TieSpacing.LoadFrom(section as JObject);
                TieWidth.LoadFrom(section as JObject);
                SwitchStands.LoadFrom(section as JObject);
                RecomputeAnyNonStandard();
                Loader.Log($"Map gauge: default {Gauges.Label(_defaultInside)}, {Overrides.Count} segment override(s)" +
                           (bad > 0 ? $", {bad} unreadable" : ""));
            }
            RaiseChanged();
        }

        /// <summary>
        /// The section to write back into Map.json, or null if the map is all standard gauge with no overrides
        /// (so maps that never use this mod stay byte-identical). Overrides for segments that no longer exist
        /// are dropped.
        /// </summary>
        /// <summary>A turntable's bridge segment is derived at load; keep its override even if it isn't built yet.</summary>
        private static bool IsTurntableBridge(Graph graph, string segmentId) =>
            graph.Turntables.Any(t => segmentId == t.id + "-Bridge");

        internal static JObject ToJson(Graph graph)
        {
            lock (Lock)
            {
                var segs = new JObject();
                foreach (var kv in Overrides.OrderBy(kv => kv.Key, StringComparer.Ordinal))
                {
                    if (graph != null && graph.GetSegment(kv.Key) == null && !IsTurntableBridge(graph, kv.Key)) continue;
                    segs[kv.Key] = Gauges.Format(kv.Value);
                }
                JArray deliveryOnly = DeliveryPoints.ToJson();
                JArray homeFleet = HomeFleet.Interchanges.ToJson();
                JToken ballast = Ballast.DefaultToJson();
                JObject ballastSegs = Ballast.SegmentsToJson(graph);
                JToken ties = TieSpacing.DefaultToJson();
                JObject tieSegs = TieSpacing.SegmentsToJson(graph);
                JToken widths = TieWidth.DefaultToJson();
                JObject widthSegs = TieWidth.SegmentsToJson(graph);
                JToken stands = SwitchStands.DefaultToJson();
                JObject standNodes = SwitchStands.NodesToJson(graph);
                if (Gauges.IsStandard(_defaultInside) && segs.Count == 0 && deliveryOnly == null && homeFleet == null &&
                    ballast == null && ballastSegs == null && ties == null && tieSegs == null &&
                    widths == null && widthSegs == null && stands == null && standNodes == null) return null;
                var obj = new JObject { ["default"] = Gauges.Format(_defaultInside) };
                if (segs.Count > 0) obj["segments"] = segs;
                if (deliveryOnly != null) obj[DeliveryPoints.Key] = deliveryOnly;
                if (homeFleet != null) obj[HomeFleet.Interchanges.Key] = homeFleet;
                if (ballast != null) obj[Ballast.Key] = ballast;
                if (ballastSegs != null) obj[Ballast.SegmentsKey] = ballastSegs;
                if (ties != null) obj[TieSpacing.Key] = ties;
                if (tieSegs != null) obj[TieSpacing.SegmentsKey] = tieSegs;
                if (widths != null) obj[TieWidth.Key] = widths;
                if (widthSegs != null) obj[TieWidth.SegmentsKey] = widthSegs;
                if (stands != null) obj[SwitchStands.Key] = stands;
                if (standNodes != null) obj[SwitchStands.NodesKey] = standNodes;
                return obj;
            }
        }
    }
}
