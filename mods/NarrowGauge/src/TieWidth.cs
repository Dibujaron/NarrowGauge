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
    /// Width of a tie along the track (the face you see between ties), in metres. The game's tie is 0.23 m (9 in)
    /// wide. Narrow gauge defaults to a width by gauge (<see cref="ByGauge"/>, the length's ratio to standard: Cape
    /// 0.195 m, 3 ft 0.18 m, 2 ft 0.15 m), but plenty of lines used bigger ties than that. A map can set one width
    /// for all its narrow-gauge track, and any segment its own. Switch and diamond timbers and the switch stand's
    /// headblock ties take the widest of the track they join. Thickness and length are left alone.
    ///
    /// Map.json, in the narrowGauge section, metres:
    ///   "tieWidth": 0.23,                            narrow-gauge track without an override (default: by gauge)
    ///   "tieWidthSegments": { "S1a2b3c": 0.2 }       per segment, any gauge
    /// Standard-gauge track without an override keeps the game's 0.23 m.
    /// </summary>
    internal static class TieWidth
    {
        internal const string Key = "tieWidth";
        internal const string SegmentsKey = "tieWidthSegments";

        /// <summary>The game's tie width (9 in).</summary>
        internal const float Game = 0.23f;
        internal const float Min = 0.1f;
        internal const float Max = 0.4f;

        /// <summary>The editor's choices: 6, 7, 8, 9 (the game's), 10 and 12 in. Anything else can be typed into Map.json.</summary>
        internal static readonly float[] Presets = { 0.15f, 0.18f, 0.2f, Game, 0.25f, 0.3f };

        private static readonly object Lock = new object();
        private static float? _default;
        private static readonly Dictionary<string, float> Overrides = new Dictionary<string, float>(StringComparer.Ordinal);

        internal static bool Same(float a, float b) => Mathf.Abs(a - b) < 0.001f;

        internal static float Clamp(float metres) => Mathf.Clamp(metres, Min, Max);

        private static string Inches(float metres) =>
            Math.Round(metres / 0.0254f).ToString(CultureInfo.InvariantCulture) + " in";

        internal static string Label(float metres) =>
            metres.ToString("0.0##", CultureInfo.InvariantCulture) + " m (" + Inches(metres) + ")" + (Same(metres, Game) ? " (game)" : "");

        internal static string Label(float? metres) => metres == null ? "By gauge" : Label(metres.Value);

        /// <summary>For the editor's segmented choice: ties are thought of in inches.</summary>
        internal static string ShortLabel(float? metres) => metres == null ? "Gauge" : Inches(metres.Value);

        /// <summary>The default for narrow gauge: the game's width scaled like the tie's length (gauge + 1 m).</summary>
        internal static float ByGauge(float inside)
        {
            if (Gauges.IsStandard(inside)) return Game;
            return Game * (inside + 1f) / (Gauge.Standard.Inside + 1f);
        }

        internal static float? MapDefault
        {
            get { lock (Lock) return _default; }
        }

        internal static float Of(TrackSegment segment)
        {
            if (segment == null) return Game;
            lock (Lock)
            {
                if (Overrides.TryGetValue(segment.id, out float w)) return w;
            }
            return DefaultFor(segment);
        }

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
            lock (Lock) return Overrides.TryGetValue(segmentId, out float w) ? w : (float?)null;
        }

        internal static void Set(string segmentId, float? metres)
        {
            lock (Lock)
            {
                if (metres == null) Overrides.Remove(segmentId);
                else Overrides[segmentId] = Clamp(metres.Value);
            }
        }

        internal static void SetDefault(float? metres)
        {
            lock (Lock) _default = metres == null ? (float?)null : Clamp(metres.Value);
        }

        /// <summary>A switch or bumper takes the widest ties of the track meeting at it.</summary>
        internal static float OfNode(TrackNode node)
        {
            Graph graph = Graph.Shared;
            if (node == null || graph == null) return Game;
            IReadOnlyList<TrackSegment> segments = graph.SegmentsConnectedTo(node);
            if (segments == null || segments.Count == 0) return Game;
            return segments.Max(Of);
        }

        /// <summary>A diamond takes the widest ties of its two tracks.</summary>
        internal static float OfSegments(IEnumerable<SegmentProxy> segments)
        {
            float max = 0f;
            if (segments != null)
                foreach (SegmentProxy p in segments)
                    if (p.Segment != null) max = Mathf.Max(max, Of(p.Segment));
            return max > 0f ? max : Game;
        }

        // ---- The width of what is being built (set by the entry-point scopes in TieWidthPatches) ----

        [ThreadStatic] private static float _current;

        /// <summary>The width of the ties being built, or 0 when no scope has set one (then: by the current gauge).</summary>
        internal static float Current => _current;

        internal static float Enter(float metres)
        {
            float old = _current;
            _current = metres;
            return old;
        }

        internal static void Exit(float old) => _current = old;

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
                    else Loader.LogError($"Map.json {GaugeMap.SectionName}.{Key}: '{def}' is not a tie width in metres (e.g. 0.23)");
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
                    Loader.Log($"Tie width: narrow gauge {Label(_default)}, {Overrides.Count} segment override(s)" +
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
