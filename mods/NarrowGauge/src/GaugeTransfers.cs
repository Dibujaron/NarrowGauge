using System;
using System.Collections.Generic;
using System.Linq;
using Model.Ops;
using Model.Ops.Data;
using Track;
using Track.Search;

namespace NarrowGauge
{
    /// <summary>
    /// Passenger lines of different gauges that meet at a station. The tracks never connect: the station is one
    /// passenger stop with a platform span on each gauge, and passengers change trains there (the game's
    /// timetable already plans one change). See README "Passenger lines of different gauges".
    ///
    /// The game's own rules get in the way in three places, patched in PassengerPatches:
    /// - every branch must join the main line, so a narrow-gauge line off a branch is refused (<see cref="FindJoins"/>);
    /// - a line's stops are checked for connecting track by each stop's first span only (<see cref="Connected"/>);
    /// - a fare needs a rail route between the two stops' first spans, else the ride is free (<see cref="TransferFares"/>).
    /// </summary>
    internal static class GaugeTransfers
    {
        /// <summary>A branch that joins another branch at a station with platforms on both gauges.</summary>
        internal struct Join
        {
            internal string Line;
            internal string Parent;
            internal string Station;
        }

        /// <summary>
        /// The branches that don't join the main but do join another line at a gauge transfer, by the rules the
        /// game has for the main: the branch starts or ends there, shares no other station with that line and
        /// none with the main, and a junction serves one branch. The line joined must itself lead to the main,
        /// so no ring of lines passes.
        /// </summary>
        internal static List<Join> FindJoins(IReadOnlyDictionary<string, StationDTO> stations,
            IReadOnlyDictionary<string, LineDTO> lines, Func<string, bool> isTransfer)
        {
            var joins = new List<Join>();
            List<(string key, LineDTO line)> all = StationLines.InOrder(lines);
            if (all.Count < 3 || stations == null) return joins;

            LineDTO main = all[0].line;
            HashSet<string> onMain = StationsOf(main);
            // Lines that lead to the main, each with the station where it joins (null for the main itself).
            var joined = new List<(string key, LineDTO line, string junction)> { (all[0].key, main, null) };
            var junctions = new HashSet<string>(StringComparer.Ordinal);
            var open = new List<(string key, LineDTO line)>();
            foreach ((string key, LineDTO line) in all.Skip(1))
            {
                if (StationLines.TryFindJunction(stations, main, line, out string at, out _))
                {
                    joined.Add((key, line, at));
                    junctions.Add(at);
                }
                else if (!StationsOf(line).Overlaps(onMain)) open.Add((key, line));
            }

            for (bool found = true; found;)
            {
                found = false;
                foreach ((string key, LineDTO line) in open.ToList())
                {
                    foreach ((string parentKey, LineDTO parent, string parentJunction) in joined.Skip(1).ToList())
                    {
                        if (!StationLines.TryFindJunction(stations, parent, line, out string at, out _)) continue;
                        if (at == parentJunction || junctions.Contains(at) || !isTransfer(at)) continue;
                        if (StationsOf(line).Count(StationsOf(parent).Contains) != 1) continue;
                        joins.Add(new Join { Line = key, Parent = parentKey, Station = at });
                        joined.Add((key, line, at));
                        junctions.Add(at);
                        open.Remove((key, line));
                        found = true;
                        break;
                    }
                }
            }
            return joins;
        }

        private static HashSet<string> StationsOf(LineDTO line) =>
            new HashSet<string>(StationLines.Entries(line).Select(e => e.station).Where(s => s != null), StringComparer.Ordinal);

        // ---- Map data (stations as DTOs, before and while the map is built) ----

        /// <summary>The first location of a station's platforms on each gauge.</summary>
        internal static List<(float gauge, Location location)> Platforms(StationDTO station, Graph graph)
        {
            var found = new List<(float, Location)>();
            if (station?.passengerStop?.trackSpans == null || graph == null) return found;
            foreach (TrackSpanDTO span in station.passengerStop.trackSpans.Values)
                if (span != null && graph.TryResolveLocation(span.lower, out Location location)) Add(found, location);
            return found;
        }

        internal static bool IsTransfer(IReadOnlyDictionary<string, StationDTO> stations, string key, Graph graph) =>
            key != null && stations != null && stations.TryGetValue(key, out StationDTO station) &&
            Platforms(station, graph).Count > 1;

        /// <summary>The one gauge that every stop on a line has a platform on, or null.</summary>
        internal static float? GaugeOf(OpsDTO ops, LineDTO line, Graph graph)
        {
            List<float> shared = null;
            foreach (LineEntryDTO entry in StationLines.Entries(line))
            {
                if (entry.station == null || ops.stations == null || !ops.stations.TryGetValue(entry.station, out StationDTO station)) continue;
                List<float> gauges = Platforms(station, graph).Select(p => p.gauge).ToList();
                if (gauges.Count == 0) continue;
                shared = shared == null ? gauges : shared.Where(g => gauges.Any(x => Gauges.Same(x, g))).ToList();
            }
            return shared != null && shared.Count == 1 ? shared[0] : (float?)null;
        }

        /// <summary>Whether track of one gauge connects two stations, by the platforms each has on that gauge.</summary>
        internal static bool Connected(StationDTO a, StationDTO b, Graph graph)
        {
            foreach ((float gauge, Location from) in Platforms(a, graph))
                foreach ((float other, Location to) in Platforms(b, graph))
                    if (Gauges.Same(gauge, other) && graph.FindRoute(from, to, HeuristicCosts.Zero).Count > 0) return true;
            return false;
        }

        // ---- The running game ----

        /// <summary>The first location of a stop's platforms on each gauge.</summary>
        internal static List<(float gauge, Location location)> Platforms(PassengerStop stop)
        {
            var found = new List<(float, Location)>();
            foreach (TrackSpan span in stop?.Spans ?? Array.Empty<TrackSpan>())
                if (span != null && span.lower.HasValue) Add(found, span.lower.Value);
            return found;
        }

        private static void Add(List<(float gauge, Location location)> found, Location location)
        {
            if (location.segment == null) return;
            float gauge = GaugeMap.InsideOf(location.segment);
            if (!found.Any(p => Gauges.Same(p.gauge, gauge))) found.Add((gauge, location));
        }
    }

    /// <summary>
    /// The distance a fare is paid for, when the ride may take a change of gauge: along the track of each gauge,
    /// changing at stops with platforms on both. Kept until the game clears its own distances.
    /// </summary>
    internal static class TransferFares
    {
        private static readonly Dictionary<string, float?> Miles = new Dictionary<string, float?>(StringComparer.Ordinal);
        private static readonly Dictionary<string, float?> Legs = new Dictionary<string, float?>(StringComparer.Ordinal);
        private static Dictionary<string, List<(float gauge, Location location)>> _platforms;
        private static List<string> _transfers;

        internal static void Clear()
        {
            Miles.Clear();
            Legs.Clear();
            _platforms = null;
            _transfers = null;
        }

        /// <summary>False if the map has no gauge transfer, or doesn't know a stop: the game's own answer stands.</summary>
        internal static bool TryGet(string from, string to, out float? miles)
        {
            miles = null;
            if (!GaugeMap.AnyNonStandard) return false;
            if (_platforms == null || _platforms.Count == 0)
            {
                _platforms = new Dictionary<string, List<(float, Location)>>(StringComparer.Ordinal);
                foreach (PassengerStop stop in PassengerStop.FindAll()) _platforms[stop.identifier] = GaugeTransfers.Platforms(stop);
                _transfers = _platforms.Where(p => p.Value.Count > 1).Select(p => p.Key).ToList();
            }
            if (_transfers.Count == 0 || !_platforms.ContainsKey(from) || !_platforms.ContainsKey(to)) return false;

            string key = Key(from, to);
            if (!Miles.TryGetValue(key, out miles))
            {
                miles = Shortest(from, to, _transfers, Leg);
                Miles[key] = miles;
                if (miles == null) Loader.LogError($"No track and no change of gauge connects stops {from} and {to}; the ride pays no fare");
            }
            return true;
        }

        /// <summary>The shortest way from one stop to another by direct legs, changing only at transfers. Null if there is none.</summary>
        internal static float? Shortest(string from, string to, IEnumerable<string> transfers, Func<string, string, float?> leg)
        {
            var distance = new Dictionary<string, float>(StringComparer.Ordinal) { [from] = 0f };
            var open = new HashSet<string>(transfers, StringComparer.Ordinal) { from, to };
            while (true)
            {
                string at = open.Where(distance.ContainsKey).OrderBy(s => distance[s]).FirstOrDefault();
                if (at == null) return null;
                if (at == to) return distance[at];
                open.Remove(at);
                foreach (string next in open)
                {
                    float? length = leg(at, next);
                    if (length == null) continue;
                    float total = distance[at] + length.Value;
                    if (!distance.TryGetValue(next, out float known) || total < known) distance[next] = total;
                }
            }
        }

        /// <summary>Miles between two stops along track of a gauge both have a platform on.</summary>
        private static float? Leg(string a, string b)
        {
            string key = Key(a, b);
            if (Legs.TryGetValue(key, out float? miles)) return miles;
            foreach ((float gauge, Location from) in _platforms[a])
            {
                foreach ((float other, Location to) in _platforms[b])
                {
                    if (!Gauges.Same(gauge, other)) continue;
                    try
                    {
                        if (TrainController.Shared.Graph.Current.TryFindDistance(from, to, out float metres) &&
                            (miles == null || metres * MilesPerMetre < miles)) miles = metres * MilesPerMetre;
                    }
                    catch (Exception e)
                    {
                        Loader.LogError($"Distance between stops {a} and {b}: {e.Message}");
                    }
                }
            }
            Legs[key] = miles;
            return miles;
        }

        private const float MilesPerMetre = 0.0006213712f; // the game's figure

        private static string Key(string a, string b) =>
            string.CompareOrdinal(a, b) <= 0 ? a + "--" + b : b + "--" + a;
    }
}
