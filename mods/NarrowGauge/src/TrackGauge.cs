using System;
using System.Collections.Generic;
using System.Linq;
using Track;

namespace NarrowGauge
{
    /// <summary>
    /// Public API for other mods: the gauge of the track on the loaded map. Gauges are in metres between the
    /// rail heads (standard is 1.435). Reference NarrowGauge.dll and list dibujaron/narrow-gauge in your
    /// Info.json requires.
    /// </summary>
    public static class TrackGauge
    {
        /// <summary>Standard gauge, 1.435 m.</summary>
        public static float Standard => Gauge.Standard.Inside;

        /// <summary>The map's default gauge: what every segment has unless set otherwise.</summary>
        public static float MapDefault => GaugeMap.DefaultInside;

        /// <summary>True if any track on the map is other than standard gauge.</summary>
        public static bool AnyNonStandard => GaugeMap.AnyNonStandard;

        /// <summary>The gauge of a segment. Null gives standard.</summary>
        public static float Of(TrackSegment segment) => GaugeMap.InsideOf(segment);

        /// <summary>The gauge at a location on the track.</summary>
        public static float At(Location location) => GaugeMap.InsideOf(location.segment);

        /// <summary>Whether two gauges are the same (to half a millimetre).</summary>
        public static bool Same(float a, float b) => Gauges.Same(a, b);

        /// <summary>The gauges of the track meeting at a node, if they differ (a gauge break); empty otherwise.</summary>
        public static IReadOnlyList<float> BreakAt(TrackNode node) => GaugeBreaks.GaugesAt(node);

        /// <summary>A display name: "3 ft", "Standard", or metres.</summary>
        public static string Label(float gauge) => Gauges.Label(gauge);

        /// <summary>
        /// Parses a gauge as Map.json spells it: a name ("3ft", "metre", "standard") or metres ("0.914").
        /// </summary>
        public static bool TryParse(string text, out float gauge) => Gauges.TryParse(text, out gauge);

        /// <summary>
        /// Registers the gauge a car definition runs on (by its identifier, e.g. "dibujaron/ls-282-kn35").
        /// Unregistered cars are standard gauge. A car on track of another gauge derails when it moves, and
        /// the car placer won't put it there. Call this when your mod loads.
        /// </summary>
        public static void SetCarGauge(string definitionIdentifier, float gauge) => CarGauges.Set(definitionIdentifier, gauge);

        /// <summary>
        /// Sets how a car definition's couplers look: "linkpin" (a link-and-pin drawhead, joined to the next
        /// car by a link) or "knuckle" (the game's). Every car still couples to every other; only the look
        /// changes. Data-only mods can tag the definition instead: <c>"tags": ["coupler:linkpin"]</c>.
        /// </summary>
        public static void SetCarCouplerStyle(string definitionIdentifier, string style) => CouplerStyles.Set(definitionIdentifier, style);

        /// <summary>The gauge a car runs on: as registered, else standard.</summary>
        public static float OfCar(Model.Car car) => CarGauges.Of(car);

        /// <summary>The gauge a car definition runs on: as registered, else standard.</summary>
        public static float OfCarDefinition(string definitionIdentifier) => CarGauges.Of(definitionIdentifier);

        /// <summary>
        /// Puts a car definition in a gauge family: one car built for several gauges, each its own definition.
        /// The family is named by its main definition's identifier, which needs no registration itself. The
        /// placer and the equipment window list the family once, under the main definition; the placer puts down
        /// the member for the track's gauge, and the equipment window offers a Gauge dropdown. Pass null to
        /// leave a family. Data-only mods tag the definition instead: "family:&lt;main identifier&gt;".
        /// </summary>
        public static void SetCarFamily(string definitionIdentifier, string family) => CarFamilies.Set(definitionIdentifier, family);

        /// <summary>The family a car definition belongs to (its main definition's identifier), or null.</summary>
        public static string FamilyOfCarDefinition(string definitionIdentifier) => CarFamilies.FamilyOf(definitionIdentifier);

        /// <summary>The definition in identifier's family that runs on a gauge: identifier itself if it does, else null if none.</summary>
        public static string FamilyMemberFor(string definitionIdentifier, float gauge) => CarFamilies.MemberFor(definitionIdentifier, gauge);

        /// <summary>Raised on the main thread after the map's gauges change: map load, or an edit in the map editor.</summary>
        public static event Action Changed
        {
            add => GaugeMap.Changed += value;
            remove => GaugeMap.Changed -= value;
        }
    }

    internal static class GaugeBreaks
    {
        private static readonly float[] None = new float[0];

        /// <summary>The distinct gauges at a node, widest first, if there is more than one.</summary>
        internal static IReadOnlyList<float> GaugesAt(TrackNode node)
        {
            Graph graph = Graph.Shared;
            if (node == null || graph == null || !GaugeMap.AnyNonStandard) return None;
            var gauges = new List<float>();
            foreach (TrackSegment s in graph.SegmentsConnectedTo(node))
            {
                float g = GaugeMap.InsideOf(s);
                if (!gauges.Any(x => Gauges.Same(x, g))) gauges.Add(g);
            }
            if (gauges.Count < 2) return None;
            gauges.Sort((a, b) => b.CompareTo(a));
            return gauges;
        }

        internal static bool IsBreak(TrackNode node) => GaugesAt(node).Count > 1;

        internal static string Describe(IReadOnlyList<float> gauges) => string.Join(" / ", gauges.Select(Gauges.Label));

        internal static List<TrackNode> All(Graph graph) =>
            graph == null || !GaugeMap.AnyNonStandard ? new List<TrackNode>() : graph.Nodes.Where(IsBreak).ToList();
    }
}
