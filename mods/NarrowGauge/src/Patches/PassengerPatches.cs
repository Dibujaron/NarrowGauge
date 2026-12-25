using System;
using System.Collections.Generic;
using System.Linq;
using Core;
using HarmonyLib;
using Model.Ops;
using Model.Ops.Data;
using Model.Ops.Timetable;
using Track;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// These patches run while a map loads and while passengers get off, so a fault in them must never reach the
    /// game. Each only adds to an answer the game has already given; if it fails, that answer stands.
    /// </summary>
    internal static class PassengerGuard
    {
        private static readonly HashSet<string> Reported = new HashSet<string>();

        internal static void Run(string what, Action action)
        {
            try { action(); }
            catch (Exception e)
            {
                if (Reported.Add(what)) Loader.LogError($"{what} failed; the game's own result is used: {e}");
            }
        }
    }

    /// <summary>
    /// The game lets a branch join only the main. A branch may also join another branch at a gauge transfer
    /// (see GaugeTransfers), so its "must start or end at a station on the main" error is dropped. If a line of
    /// another gauge than the main still has that error, the error says how to join it.
    /// </summary>
    [HarmonyPatch(typeof(OpsDataChecks), nameof(OpsDataChecks.Check))]
    internal static class BranchJoinsAtTransfer
    {
        private const string Rule = "branch-join";

        static void Postfix(OpsDTO ops, List<OpsDataIssue> __result)
        {
            if (!GaugeMap.AnyNonStandard || ops?.lines == null || __result == null) return;
            PassengerGuard.Run("Branch check at gauge transfers", () =>
            {
                Graph graph = Graph.Shared;
                if (graph == null) return;
                var issues = new List<OpsDataIssue>(__result);
                Apply(ops, issues, key => GaugeTransfers.IsTransfer(ops.stations, key, graph),
                    line => GaugeTransfers.GaugeOf(ops, line, graph));
                __result.Clear();
                __result.AddRange(issues);
            });
        }

        internal static void Apply(OpsDTO ops, List<OpsDataIssue> issues, Func<string, bool> isTransfer, Func<LineDTO, float?> gaugeOf)
        {
            if (!issues.Any(IsJoinIssue)) return;
            var joined = new HashSet<string>(GaugeTransfers.FindJoins(ops.stations, ops.lines, isTransfer).Select(j => j.Line));
            issues.RemoveAll(i => IsJoinIssue(i) && joined.Contains(i.SubjectKey));

            float? main = gaugeOf(StationLines.InOrder(ops.lines)[0].line);
            for (int n = 0; n < issues.Count; n++)
            {
                OpsDataIssue issue = issues[n];
                if (!IsJoinIssue(issue) || !ops.lines.TryGetValue(issue.SubjectKey, out LineDTO line)) continue;
                float? gauge = gaugeOf(line);
                if (gauge == null || main == null || Gauges.Same(gauge.Value, main.Value)) continue;
                issues[n] = new OpsDataIssue(issue.Severity, issue.SubjectKind, issue.SubjectKey,
                    issue.Message + $" This line is {Gauges.Label(gauge.Value)} gauge, so it can also join another branch, at a " +
                    "station that is on both lines and has a track span on each gauge.", Rule);
            }
        }

        private static bool IsJoinIssue(OpsDataIssue issue) =>
            issue.SubjectKind == OpsDataSubjectKind.Line &&
            issue.DeduplicationKey == $"ops-check-{Rule}-{issue.SubjectKind}-{issue.SubjectKey}";
    }

    /// <summary>
    /// The timetable lists a junction station on both lines, and marks which row is the branch's copy so the
    /// editor offers it once. The game marks only junctions on the main; this marks the ones at gauge transfers.
    /// </summary>
    [HarmonyPatch(typeof(StationLines), nameof(StationLines.TimetableBranches))]
    internal static class TimetableMarksTransfers
    {
        static void Postfix(IReadOnlyDictionary<string, StationDTO> stations, IReadOnlyDictionary<string, LineDTO> lines,
            List<TimetableBranch> __result)
        {
            if (!GaugeMap.AnyNonStandard || __result == null) return;
            PassengerGuard.Run("Timetable at gauge transfers", () =>
            {
                Graph graph = Graph.Shared;
                if (graph == null) return;
                Mark(stations, lines, __result, key => GaugeTransfers.IsTransfer(stations, key, graph));
            });
        }

        internal static void Mark(IReadOnlyDictionary<string, StationDTO> stations, IReadOnlyDictionary<string, LineDTO> lines,
            List<TimetableBranch> branches, Func<string, bool> isTransfer)
        {
            List<string> keys = StationLines.InOrder(lines).Select(l => l.key).ToList();
            if (keys.Count != branches.Count) return;
            foreach (GaugeTransfers.Join join in GaugeTransfers.FindJoins(stations, lines, isTransfer))
            {
                string code = stations[join.Station].code;
                TimetableStation copy = branches[keys.IndexOf(join.Line)].stations.Find(s => s.code == code);
                TimetableStation original = branches[keys.IndexOf(join.Parent)].stations.Find(s => s.code == code);
                if (copy == null || original == null) continue; // no valid code: the game leaves the station out
                // The timetable editor throws if two branches have a copy with the same code.
                if (branches.Any(b => b.stations.Any(s => s.IsBranchJunctionDuplicate && s.code == code))) continue;
                copy.junctionType = TimetableStation.JunctionType.JunctionDuplicate;
                original.junctionType = TimetableStation.JunctionType.JunctionStation;
            }
        }
    }

    /// <summary>
    /// "No track connects" compares each stop's first span, which at a gauge transfer may be the other line's.
    /// The warning is dropped where platforms of the same gauge do connect.
    /// </summary>
    [HarmonyPatch(typeof(OpsDataChecks), nameof(OpsDataChecks.CheckTrackConnectivity))]
    internal static class ConnectivityByGauge
    {
        static void Postfix(OpsDTO ops, Graph graph, List<OpsDataIssue> __result)
        {
            if (!GaugeMap.AnyNonStandard || graph == null || __result == null || __result.Count == 0) return;
            PassengerGuard.Run("Track check by gauge", () => Drop(ops, graph, __result));
        }

        private static void Drop(OpsDTO ops, Graph graph, List<OpsDataIssue> issues)
        {
            foreach ((string key, LineDTO line) in StationLines.InOrder(ops.lines))
            {
                string previous = null;
                foreach (LineEntryDTO entry in StationLines.Entries(line))
                {
                    if (!StationLines.IsPassengerStop(ops, entry.station)) continue;
                    if (previous != null)
                    {
                        string warning = $"ops-check-unconnected-{previous}-{entry.station}-{OpsDataSubjectKind.Line}-{key}";
                        if (issues.Any(i => i.DeduplicationKey == warning) &&
                            GaugeTransfers.Connected(ops.stations[previous], ops.stations[entry.station], graph))
                            issues.RemoveAll(i => i.DeduplicationKey == warning);
                    }
                    previous = entry.station;
                }
            }
        }
    }

    /// <summary>
    /// Fares are paid by the rail distance between the stops' first spans, and a ride with no rail route pays
    /// nothing. For those rides only, the distance follows each gauge's own track through the gauge transfers. A
    /// fare the game can work out itself is left alone.
    /// </summary>
    [HarmonyPatch(typeof(PassengerStop), nameof(PassengerStop.TryCalculateMilesBetweenPassengerStops))]
    internal static class FareAcrossTransfer
    {
        static void Postfix(string idA, string idB, ref PassengerStop.DistanceInfo distanceInfo, ref bool __result)
        {
            if (__result || !GaugeMap.AnyNonStandard || idA == null || idB == null || idA == idB) return;
            float? miles = null;
            PassengerGuard.Run("Fare across a gauge transfer", () => TransferFares.TryGet(idA, idB, out miles));
            if (miles == null) return;
            distanceInfo = new PassengerStop.DistanceInfo(miles.Value, true);
            __result = true;
        }
    }

    [HarmonyPatch(typeof(PassengerStop), nameof(PassengerStop.ClearDistanceCache))]
    internal static class FareCacheCleared
    {
        static void Postfix() => TransferFares.Clear();
    }
}
