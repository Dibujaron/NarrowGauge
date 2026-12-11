using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Newtonsoft.Json.Linq;
using Track;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>A ballast level: how strong and how wide the game's ballast band is, relative to its own.</summary>
    internal sealed class BallastLevel
    {
        /// <summary>Preset name, or null for a custom { strength, width }.</summary>
        internal readonly string Name;
        internal readonly float Strength;
        internal readonly float Width;

        internal BallastLevel(string name, float strength, float width)
        {
            Name = name;
            Strength = Mathf.Clamp01(strength);
            Width = Mathf.Clamp(width, 0f, 2f);
        }

        internal bool None => Strength <= 0f || Width <= 0f;
        internal bool IsFull => Mathf.Approximately(Strength, 1f) && Mathf.Approximately(Width, 1f);

        internal bool Same(BallastLevel other) =>
            other != null && Mathf.Approximately(Strength, other.Strength) && Mathf.Approximately(Width, other.Width);

        internal string Label => Name != null
            ? char.ToUpperInvariant(Name[0]) + Name.Substring(1)
            : $"Custom ({Strength.ToString("0.##", CultureInfo.InvariantCulture)}, {Width.ToString("0.##", CultureInfo.InvariantCulture)})";

        internal JToken ToJson() => Name != null
            ? (JToken)Name
            : new JObject { ["strength"] = Strength, ["width"] = Width };

        internal static readonly BallastLevel Full = new BallastLevel("full", 1f, 1f);
        // Each step down is lighter in both values: narrower and thinner.
        internal static readonly BallastLevel Light = new BallastLevel("light", 1f, 0.7f);
        internal static readonly BallastLevel Minimal = new BallastLevel("minimal", 0.9f, 0.5f);
        internal static readonly BallastLevel NoBallast = new BallastLevel("none", 0f, 0f);

        /// <summary>Heaviest first: the order of the editor's choices.</summary>
        internal static readonly BallastLevel[] Presets = { Full, Light, Minimal, NoBallast };

        internal static bool TryParse(JToken token, out BallastLevel level)
        {
            level = null;
            if (token == null || token.Type == JTokenType.Null) return false;
            if (token.Type == JTokenType.String)
            {
                string name = token.Value<string>().Trim().ToLowerInvariant();
                level = Presets.FirstOrDefault(p => p.Name == name);
                return level != null;
            }
            if (token is JObject obj)
            {
                try
                {
                    var custom = new BallastLevel(null, obj.Value<float?>("strength") ?? 1f, obj.Value<float?>("width") ?? 1f);
                    level = Presets.FirstOrDefault(p => p.Same(custom)) ?? custom;
                    return true;
                }
                catch (Exception) { return false; }
            }
            return false;
        }
    }

    /// <summary>
    /// How much ballast the track shows. The game draws ballast as a terrain texture driven by a "Track" mask
    /// painted along every piece of track (<c>RoadbedBuilder.BuildStructureMasks</c>): strength 1, a 0.25 m core
    /// and 6 m of falloff. A cheap 1900s narrow gauge was often laid on the graded earth, or on a thin layer of
    /// cinders, so a map can ask for less: for all its narrow-gauge track, and per segment.
    ///
    /// Map.json, in the narrowGauge section:
    ///   "ballast": "light",                             narrow-gauge track without an override
    ///   "ballastSegments": { "S1a2b3c": "minimal" }    per segment, any gauge
    /// Levels: "full" (the game's), "light", "minimal", "none" (ties in the dirt), or { "strength", "width" }.
    /// Standard-gauge track without an override keeps the game's ballast.
    /// </summary>
    internal static class Ballast
    {
        internal const string Key = "ballast";
        internal const string SegmentsKey = "ballastSegments";

        private static readonly object Lock = new object();
        private static BallastLevel _default = BallastLevel.Full;
        private static readonly Dictionary<string, BallastLevel> Overrides = new Dictionary<string, BallastLevel>(StringComparer.Ordinal);

        /// <summary>The level the mask builders are working with right now (set by the scope patches).</summary>
        [ThreadStatic] private static BallastLevel _current;

        internal static BallastLevel Current => _current ?? BallastLevel.Full;

        internal static BallastLevel SetCurrent(BallastLevel level)
        {
            BallastLevel old = _current;
            _current = level;
            return old;
        }

        internal static void RestoreCurrent(BallastLevel old) => _current = old;

        internal static BallastLevel MapDefault
        {
            get { lock (Lock) return _default; }
        }

        /// <summary>The level a segment gets: its override, else the map default for narrow gauge, else full.</summary>
        internal static BallastLevel Of(TrackSegment segment)
        {
            if (segment == null) return BallastLevel.Full;
            lock (Lock)
            {
                if (Overrides.TryGetValue(segment.id, out BallastLevel level)) return level;
                if (_default.IsFull) return BallastLevel.Full;
            }
            return Gauges.IsStandard(GaugeMap.InsideOf(segment)) ? BallastLevel.Full : MapDefault;
        }

        /// <summary>What a segment would get with no override.</summary>
        internal static BallastLevel DefaultFor(TrackSegment segment) =>
            segment == null || Gauges.IsStandard(GaugeMap.InsideOf(segment)) ? BallastLevel.Full : MapDefault;

        /// <summary>A switch or bumper takes the heaviest ballast of the track meeting at it.</summary>
        internal static BallastLevel OfNode(TrackNode node)
        {
            Graph graph = Graph.Shared;
            if (node == null || graph == null) return BallastLevel.Full;
            IReadOnlyList<TrackSegment> segments = graph.SegmentsConnectedTo(node);
            if (segments == null || segments.Count == 0) return BallastLevel.Full;
            return segments.Select(Of).OrderByDescending(l => l.Strength * l.Width).First();
        }

        /// <summary>Diamonds: the map default for their gauge.</summary>
        internal static BallastLevel ForGauge(Gauge gauge) =>
            Gauges.IsStandard(gauge.Inside) ? BallastLevel.Full : MapDefault;

        internal static bool HasOverride(string segmentId)
        {
            lock (Lock) return Overrides.ContainsKey(segmentId);
        }

        internal static BallastLevel GetOverride(string segmentId)
        {
            lock (Lock) return Overrides.TryGetValue(segmentId, out BallastLevel l) ? l : null;
        }

        /// <summary>Sets a segment's override; null removes it.</summary>
        internal static void Set(string segmentId, BallastLevel level)
        {
            lock (Lock)
            {
                if (level == null) Overrides.Remove(segmentId);
                else Overrides[segmentId] = level;
            }
        }

        internal static void SetDefault(BallastLevel level)
        {
            lock (Lock) _default = level ?? BallastLevel.Full;
        }

        // ---- Map.json ----

        internal static void LoadFrom(JObject section)
        {
            lock (Lock)
            {
                _default = BallastLevel.Full;
                Overrides.Clear();
                JToken def = section?[Key];
                if (def != null && def.Type != JTokenType.Null)
                {
                    if (BallastLevel.TryParse(def, out BallastLevel level)) _default = level;
                    else Loader.LogError($"Map.json {GaugeMap.SectionName}.{Key}: unknown '{def}'; use full, light, minimal, none or {{ strength, width }}");
                }
                int bad = 0;
                if (section?[SegmentsKey] is JObject segs)
                {
                    foreach (JProperty p in segs.Properties())
                    {
                        if (BallastLevel.TryParse(p.Value, out BallastLevel level)) Overrides[p.Name] = level;
                        else bad++;
                    }
                }
                if (!_default.IsFull || Overrides.Count > 0 || bad > 0)
                    Loader.Log($"Ballast: narrow gauge {_default.Label}, {Overrides.Count} segment override(s)" +
                               (bad > 0 ? $", {bad} unreadable" : ""));
            }
        }

        internal static JToken DefaultToJson()
        {
            lock (Lock) return _default.IsFull ? null : _default.ToJson();
        }

        internal static JObject SegmentsToJson(Graph graph)
        {
            lock (Lock)
            {
                var segs = new JObject();
                foreach (var kv in Overrides.OrderBy(kv => kv.Key, StringComparer.Ordinal))
                {
                    if (graph != null && graph.GetSegment(kv.Key) == null) continue;
                    segs[kv.Key] = kv.Value.ToJson();
                }
                return segs.Count > 0 ? segs : null;
            }
        }

        // ---- Replacements for the Track-mask constants in RoadbedBuilder.BuildStructureMasks ----

        public static float MaskStrength(float standard) => standard * Current.Strength;

        public static float MaskRadius(float standard) => standard * Current.Width;

        public static float MaskFalloff(float standard) => standard * Current.Width;
    }
}
