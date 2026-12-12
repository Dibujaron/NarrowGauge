using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Newtonsoft.Json.Linq;
using Track;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// Distance between tie centres on plain track. The game lays every plain segment at 0.55 m
    /// (<c>TrackObjectBuilder.TieSpacingFor</c>; 0.33 m on bridges). Real narrow gauge was tied about as closely
    /// (its ties were smaller, which GaugeScope.TieWidthScale draws); the lighter the gauge, the lighter the line,
    /// so narrow-gauge track defaults to a spacing by gauge (<see cref="ByGauge"/>). A map can set one spacing for
    /// all its narrow-gauge track instead, and any segment its own. Switches and diamonds take the closest spacing
    /// of the track they join, for their timbers and leg ties alike. Bridges keep the game's 0.33 m (open-deck
    /// bridges were close-tied anyway).
    ///
    /// Map.json, in the narrowGauge section, metres centre to centre:
    ///   "tieSpacing": 0.7,                              narrow-gauge track without an override (default: by gauge)
    ///   "tieSpacingSegments": { "S1a2b3c": 0.85 }       per segment, any gauge
    /// Standard-gauge track without an override keeps the game's 0.55 m.
    /// </summary>
    internal static class TieSpacing
    {
        internal const string Key = "tieSpacing";
        internal const string SegmentsKey = "tieSpacingSegments";

        /// <summary>The game's plain-track spacing (TrackObjectBuilder.TieSpacing).</summary>
        internal const float Game = 0.55f;
        internal const float Min = 0.3f;
        internal const float Max = 1.5f;

        /// <summary>The editor's choices, closest first. Anything else can be typed into Map.json.</summary>
        internal static readonly float[] Presets = { Game, 0.6f, 0.65f, 0.75f, 0.9f };

        private static readonly object Lock = new object();
        /// <summary>The map's narrow-gauge spacing, or null for <see cref="ByGauge"/>.</summary>
        private static float? _default;
        private static readonly Dictionary<string, float> Overrides = new Dictionary<string, float>(StringComparer.Ordinal);

        internal static bool Same(float a, float b) => Mathf.Abs(a - b) < 0.001f;

        internal static float Clamp(float metres) => Mathf.Clamp(metres, Min, Max);

        internal static string Label(float metres) =>
            metres.ToString("0.0#", CultureInfo.InvariantCulture) + " m" + (Same(metres, Game) ? " (game)" : "");

        internal const string ByGaugeLabel = "By gauge";

        internal static string Label(float? metres) => metres == null ? ByGaugeLabel : Label(metres.Value);

        /// <summary>For the editor's segmented choice: short, since every segment is as wide as the widest label.</summary>
        internal static string ShortLabel(float? metres) =>
            metres == null ? "Gauge" : metres.Value.ToString("0.0#", CultureInfo.InvariantCulture) + " m";

        /// <summary>
        /// The default for narrow gauge: Cape and wider 0.55 m (the game's), 3 ft 0.6 m, 2 ft and narrower 0.65 m,
        /// linear in between. These are also three of the Base Map's maps.
        /// </summary>
        internal static float ByGauge(float inside)
        {
            const float cape = 1.067f, threeFoot = 0.914f, twoFoot = 0.610f;
            if (inside >= cape) return Game;
            if (inside >= threeFoot) return Mathf.Lerp(0.6f, Game, (inside - threeFoot) / (cape - threeFoot));
            if (inside >= twoFoot) return Mathf.Lerp(0.65f, 0.6f, (inside - twoFoot) / (threeFoot - twoFoot));
            return 0.65f;
        }

        /// <summary>The map's narrow-gauge spacing, or null when it goes by gauge.</summary>
        internal static float? MapDefault
        {
            get { lock (Lock) return _default; }
        }

        /// <summary>The spacing a segment gets: its override, else the map default for narrow gauge, else the game's.</summary>
        internal static float Of(TrackSegment segment)
        {
            if (segment == null) return Game;
            lock (Lock)
            {
                if (Overrides.TryGetValue(segment.id, out float s)) return s;
            }
            return DefaultFor(segment);
        }

        /// <summary>What a segment would get with no override.</summary>
        internal static float DefaultFor(TrackSegment segment)
        {
            if (segment == null) return Game;
            float inside = GaugeMap.InsideOf(segment);
            if (Gauges.IsStandard(inside)) return Game;
            return MapDefault ?? ByGauge(inside);
        }

        internal static bool HasOverride(string segmentId)
        {
            lock (Lock) return Overrides.ContainsKey(segmentId);
        }

        internal static float? GetOverride(string segmentId)
        {
            lock (Lock) return Overrides.TryGetValue(segmentId, out float s) ? s : (float?)null;
        }

        /// <summary>Sets a segment's override; null removes it.</summary>
        internal static void Set(string segmentId, float? metres)
        {
            lock (Lock)
            {
                if (metres == null) Overrides.Remove(segmentId);
                else Overrides[segmentId] = Clamp(metres.Value);
            }
        }

        /// <summary>Sets the map's narrow-gauge spacing; null goes by gauge.</summary>
        internal static void SetDefault(float? metres)
        {
            lock (Lock) _default = metres == null ? (float?)null : Clamp(metres.Value);
        }

        /// <summary>
        /// Called by the CreateSegmentModel transpiler with what <c>TieSpacingFor</c> returned. Bridges keep theirs.
        /// </summary>
        public static float SpacingFor(float game, SegmentProxy proxy)
        {
            TrackSegment segment = proxy.Segment;
            if (segment == null || !Same(game, Game)) return game;
            return Of(segment);
        }

        /// <summary>A switch takes the closest spacing of the track meeting at it.</summary>
        internal static float OfNode(TrackNode node)
        {
            Graph graph = Graph.Shared;
            if (node == null || graph == null) return Game;
            IReadOnlyList<TrackSegment> segments = graph.SegmentsConnectedTo(node);
            if (segments == null || segments.Count == 0) return Game;
            return segments.Min(Of);
        }

        /// <summary>A diamond takes the closest spacing of its two tracks.</summary>
        internal static float OfSegments(IEnumerable<SegmentProxy> segments)
        {
            float min = float.MaxValue;
            if (segments != null)
                foreach (SegmentProxy p in segments)
                    if (p.Segment != null) min = Mathf.Min(min, Of(p.Segment));
            return min < float.MaxValue ? min : Game;
        }

        /// <summary>Replaces the game's plain spacing for a switch at a node; bridges keep theirs.</summary>
        public static float ForNode(float game, TrackNode node) => Same(game, Game) ? OfNode(node) : game;

        /// <summary>
        /// The spacing of the switch or diamond being built (set by the CreateSwitchObject and CreateDiamondObject
        /// scopes), for CreateJunctionTies' leg ties. It must match what the geometry was laid out with.
        /// </summary>
        [ThreadStatic] private static float _junction;

        internal static float SetJunction(float metres)
        {
            float old = _junction;
            _junction = metres;
            return old;
        }

        internal static void RestoreJunction(float old) => _junction = old;

        /// <summary>Called by the CreateJunctionTies transpiler with what <c>TieSpacingFor</c> returned.</summary>
        public static float ForJunction(float game) => _junction > 0f && Same(game, Game) ? _junction : game;

        // ---- Map.json ----

        private static bool TryParse(JToken token, out float metres)
        {
            metres = 0f;
            if (token == null || (token.Type != JTokenType.Float && token.Type != JTokenType.Integer)) return false;
            float v = token.Value<float>();
            if (float.IsNaN(v) || v <= 0f) return false;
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
                    if (TryParse(def, out float m)) _default = m;
                    else Loader.LogError($"Map.json {GaugeMap.SectionName}.{Key}: '{def}' is not a spacing in metres (e.g. 0.7)");
                }
                int bad = 0;
                if (section?[SegmentsKey] is JObject segs)
                {
                    foreach (JProperty p in segs.Properties())
                    {
                        if (TryParse(p.Value, out float m)) Overrides[p.Name] = m;
                        else bad++;
                    }
                }
                if (_default != null || Overrides.Count > 0 || bad > 0)
                    Loader.Log($"Tie spacing: narrow gauge {Label(_default)}, {Overrides.Count} segment override(s)" +
                               (bad > 0 ? $", {bad} unreadable" : ""));
            }
        }

        internal static JToken DefaultToJson()
        {
            lock (Lock) return _default == null ? null : new JValue(Math.Round(_default.Value, 3));
        }

        internal static JObject SegmentsToJson(Graph graph)
        {
            lock (Lock)
            {
                var segs = new JObject();
                foreach (var kv in Overrides.OrderBy(kv => kv.Key, StringComparer.Ordinal))
                {
                    if (graph != null && graph.GetSegment(kv.Key) == null) continue;
                    segs[kv.Key] = Math.Round(kv.Value, 3);
                }
                return segs.Count > 0 ? segs : null;
            }
        }
    }
}
