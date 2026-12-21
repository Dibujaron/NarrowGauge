using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Model.AI.Waypoints;
using Track;
using UI.Waypoints;

namespace UintahAndWestern
{
    /// <summary>
    /// "Dutch siding: the track has changed since the waypoint was set" (author, 2026-12-20, playthrough 1).
    ///
    /// A posed waypoint (arriving end and body side chosen) records the junction turns the train's body would cross at the
    /// mark (<see cref="PosedWaypoint.Plan"/>, <see cref="Track.TrackPlacement.Walk"/>), and the auto engineer checks them
    /// again on its own view of the track, <c>Graph.Current</c>: complete track in enabled groups only. If the two walks
    /// count a different set of junctions the order is refused with PlacementOutcome.TurnStale, whose text is that message.
    ///
    /// The game's own picker records the turns on <c>Graph.Current</c> too. Waypoint Queue (WaypointQueueController,
    /// UI/WaypointPicker, UI/WaypointPreviewer) passes <c>Graph.Shared</c> instead, and a Graph used as an IGraphView is its
    /// "All" view: every segment, hidden track groups and unbuilt track included. On this map every milestone siding and
    /// extension (Progression.cs, uw-sd-*) is such hidden track, and its turnouts already split the line. At Dutch the
    /// hidden extension (S-sd-dutch-x-*) leaves the open siding at N-sd-dutch-e9ba-008 and joins the main at
    /// N-ml-1283-069426: both are switches in the All view and plain track in Current, so a train standing across either
    /// recorded a turn there that the planner never sees, and was refused. The same waits at every milestone siding's
    /// turnouts on the main and at the ends of unbuilt branches.
    ///
    /// The fix belongs in Waypoint Queue (use Graph.Shared.Current). Until then, on this map only, a Graph handed to the
    /// placement and route entry points is swapped for its Current view, which is what the planner checks against. The
    /// game's own callers already pass Current, so for them nothing changes.
    /// </summary>
    [HarmonyPatch]
    internal static class WaypointGraphView
    {
        private static IEnumerable<MethodBase> TargetMethods()
        {
            var names = new HashSet<string> { "Order", "CoupleOrder", "Plan", "PlanNaturalArrival" };
            foreach (MethodInfo m in typeof(PosedWaypoint).GetMethods(BindingFlags.Public | BindingFlags.Static))
                if (names.Contains(m.Name) && HasGraphView(m)) yield return m;
            foreach (MethodInfo m in typeof(WaypointPoseCycle).GetMethods(BindingFlags.Public | BindingFlags.Static))
                if (m.Name == "DerivePlacement" && HasGraphView(m)) yield return m;
        }

        private static bool HasGraphView(MethodInfo m) =>
            m.GetParameters().Any(p => p.Name == "graphView" && p.ParameterType == typeof(IGraphView));

        private static void Prefix(ref IGraphView graphView)
        {
            if (graphView is Graph graph && Desert.Active) graphView = graph.Current;
        }
    }
}
