using System;
using System.Collections.Generic;
using System.IO;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Track;

namespace UintahAndWestern
{
    /// <summary>
    /// Track laid on a dump, with no roadbed of the game's own under it (author, 2026-12-14, the Mount Royal smelter's
    /// slag bank at Wellington). The game raises the ground under all track to 0.217 m under the rail head and paints it
    /// with its track dirt (<see cref="RoadbedBuilder.BuildStructureMasks"/>); its ties stand only ~3 cm over that, and
    /// the ground has a few cm of noise. The bank's slag skin (a model) can't lie between the two: either the dirt shows
    /// through or the ties are buried. On the segments and switches listed here the game builds no roadbed masks at
    /// all, so the ground stays where the map's tiles put it (carved ~0.5 m under the rail) and the skin covers it with
    /// room to spare.
    ///
    /// Configured in noroadbed.json beside the mod's DLL, written by tools/bank_heights.py from the 2 ft track over the
    /// bank: { "segments": [ids], "nodes": [switch node ids] }. Read once, when the first masks are built.
    /// </summary>
    internal static class NoRoadbed
    {
        private static HashSet<string> _segments, _nodes;
        // whole lines by id prefix (2026-12-16, punchlist 65: the logging lines, "too well built ... should feel shoddy":
        // ties on the dirt, no ballast): "prefixes" for segments, "nodePrefixes" for their switches
        private static List<string> _segPrefixes = new List<string>(), _nodePrefixes = new List<string>();
        private static bool SegmentListed(string id) => _segments.Contains(id) || _segPrefixes.Exists(id.StartsWith);
        private static bool NodeListed(string id) => _nodes.Contains(id) || _nodePrefixes.Exists(id.StartsWith);
        [ThreadStatic] private static bool _skip;

        private static void Load()
        {
            if (_segments != null) return;
            _segments = new HashSet<string>(); _nodes = new HashSet<string>();
            string path = Path.Combine(Loader.Context.ModDirectory, "noroadbed.json");
            try
            {
                if (!File.Exists(path)) return;
                JObject o = JObject.Parse(File.ReadAllText(path));
                foreach (JToken t in (JArray)o["segments"] ?? new JArray()) _segments.Add((string)t);
                foreach (JToken t in (JArray)o["nodes"] ?? new JArray()) _nodes.Add((string)t);
                foreach (JToken t in (JArray)o["prefixes"] ?? new JArray()) _segPrefixes.Add((string)t);
                foreach (JToken t in (JArray)o["nodePrefixes"] ?? new JArray()) _nodePrefixes.Add((string)t);
                Loader.Log($"No game roadbed under {_segments.Count} segment(s) and {_nodes.Count} switch(es), and segments starting {string.Join(", ", _segPrefixes)} (noroadbed.json)");
            }
            catch (Exception ex) { Loader.LogError($"noroadbed.json: {ex.Message}"); }
        }

        [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSegmentMasks))]
        private static class SegmentMasks
        {
            private static void Prefix(SegmentProxy proxy) { Load(); _skip = proxy.Segment != null && SegmentListed(proxy.Segment.id); }
            private static void Postfix() => _skip = false;
        }

        [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSwitchMasks))]
        private static class SwitchMasks
        {
            private static void Prefix(TrackNode node) { Load(); _skip = node != null && NodeListed(node.id); }
            private static void Postfix() => _skip = false;
        }

        // the public static builder, not TrackObjectBuilder's one-line private wrapper (the JIT may inline that)
        [HarmonyPatch(typeof(RoadbedBuilder), nameof(RoadbedBuilder.BuildStructureMasks))]
        private static class Masks
        {
            private static bool Prefix() => !_skip;
        }
    }
}
