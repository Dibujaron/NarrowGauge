using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Track;
using Track.Search;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// "Waypoints struggle on a map this big; maybe 50 mile limit?" (author, 2026-12-20, playthrough 1).
    ///
    /// Every route search in the game is an A* over track nodes (<see cref="Searcher"/>) with a budget of node expansions:
    /// 5,000 for a plain waypoint and for every distance lookup (RouteSearch.FindRoute's default), 10,000 for a posed one
    /// (AutoEngineerPlanner.TryPlanRoute). There is no distance cap; the budget is the cap. Line track here is 50 m pieces,
    /// the heuristic is straight-line distance and the line winds, so a search runs out somewhere past 50-80 track miles:
    /// Player.log, 2026-12-20, "search budget exhausted for UWR 7 after 5000 iterations" from the Myton yard to the Vernal
    /// Subdivision (69 km in a straight line), and "No route between" Myton yard and Wellington yard from
    /// GraphRouteSearchExtension.TryFindDistance, which is what prices freight (OpsController: "Freight from here cannot be
    /// priced") and passenger fares (PassengerStop) between stations.
    ///
    /// On this map only, the budget grows with the straight-line distance from the start to the nearest goal: the game's
    /// budget per <see cref="KmPerBudget"/> km, never less than the game's own, at most <see cref="MaxBudget"/>. A search that
    /// succeeds stops at its goal whatever the budget, so a bigger one costs nothing there; it costs only where a far
    /// search fails (no route at all), and a near search keeps the game's budget. Small budgets (RouteSearchPoints' 200) are
    /// left alone. A rough model of the search over Map.json (scratchpad wp/astar.py, 2026-12-20) needed about 10,000
    /// expansions from Wellington to the end of track beyond Dyer (165 km straight, 286 km of track); this allows 55,000.
    /// Searches slower than <see cref="SlowMs"/> are logged with their budget, to tune these if the picker stutters.
    /// </summary>
    internal static class RouteSearchBudget
    {
        internal const float KmPerBudget = 15f;
        internal const int MinScaled = 1000;      // budgets below this are special-purpose searches: leave them
        internal const int MaxBudget = 80000;
        internal const double SlowMs = 150;

        private static float _lastLog;

        internal static int Scale(int budget, IGraphView graphView, Location start, Vector3? goal)
        {
            if (budget < MinScaled || !goal.HasValue || graphView == null) return budget;
            float km = Vector3.Distance(graphView.GetPosition(start), goal.Value) / 1000f;
            float scaled = budget * km / KmPerBudget;
            if (scaled <= budget) return budget;
            return (int)Mathf.Min(scaled, Mathf.Max(MaxBudget, budget));
        }

        internal static Vector3? NearestGoal(IGraphView graphView, Location start, IReadOnlyList<WaypointGoal> goals)
        {
            if (goals == null || goals.Count == 0) return null;
            Vector3 from = graphView.GetPosition(start);
            Vector3? best = null;
            float bestDistance = float.PositiveInfinity;
            for (int i = 0; i < goals.Count; i++)
            {
                Vector3 p = graphView.GetPosition(goals[i].Target);
                float d = Vector3.Distance(from, p);
                if (d < bestDistance) { bestDistance = d; best = p; }
            }
            return best;
        }

        internal static void Report(long started, int original, int budget, bool found, int iterations, Location start)
        {
            if (started == 0) return;
            double ms = (Stopwatch.GetTimestamp() - started) * 1000.0 / Stopwatch.Frequency;
            if (ms < SlowMs || Time.unscaledTime - _lastLog < 1f) return;
            _lastLog = Time.unscaledTime;
            Loader.Log($"Route search from {start} took {ms:F0} ms: {(found ? "found" : "no route")} after {iterations} " +
                       $"expansions, budget {budget} (game's {original})");
        }

        private static bool IsBoolFindRoute(MethodInfo m, string goalParam) =>
            m.Name == "FindRoute" && m.ReturnType == typeof(bool) && m.GetParameters().Any(p => p.Name == goalParam) &&
            m.GetParameters().Any(p => p.Name == "maxIterations");

        /// <summary>FindRoute(graphView, start, Location end, ..., out Metrics, ..., int maxIterations, ...).</summary>
        [HarmonyPatch]
        internal static class ToLocation
        {
            private static MethodBase TargetMethod() =>
                typeof(RouteSearch).GetMethods(BindingFlags.Public | BindingFlags.Static).First(m => IsBoolFindRoute(m, "end"));

            private static void Prefix(IGraphView graphView, Location start, Location end, ref int maxIterations, out (long, int, int) __state)
            {
                __state = (0, maxIterations, maxIterations);
                if (!Desert.Active) return;
                try
                {
                    int budget = Scale(maxIterations, graphView, start, graphView?.GetPosition(end));
                    __state = (Stopwatch.GetTimestamp(), maxIterations, budget);
                    maxIterations = budget;
                }
                catch (Exception ex) { Loader.LogError($"Route search budget: {ex.Message}"); }
            }

            private static void Postfix(bool __result, Location start, ref RouteSearch.Metrics metrics, (long, int, int) __state) =>
                Report(__state.Item1, __state.Item2, __state.Item3, __result, metrics.Iterations, start);
        }

        /// <summary>FindRoute(graphView, start, IReadOnlyList&lt;WaypointGoal&gt; goals, ...): posed waypoints.</summary>
        [HarmonyPatch]
        internal static class ToGoals
        {
            private static MethodBase TargetMethod() =>
                typeof(RouteSearch).GetMethods(BindingFlags.Public | BindingFlags.Static).First(m => IsBoolFindRoute(m, "goals"));

            private static void Prefix(IGraphView graphView, Location start, IReadOnlyList<WaypointGoal> goals, ref int maxIterations, out (long, int, int) __state)
            {
                __state = (0, maxIterations, maxIterations);
                if (!Desert.Active) return;
                try
                {
                    int budget = Scale(maxIterations, graphView, start, graphView == null ? null : NearestGoal(graphView, start, goals));
                    __state = (Stopwatch.GetTimestamp(), maxIterations, budget);
                    maxIterations = budget;
                }
                catch (Exception ex) { Loader.LogError($"Route search budget: {ex.Message}"); }
            }

            private static void Postfix(bool __result, Location start, ref RouteSearch.Metrics metrics, (long, int, int) __state) =>
                Report(__state.Item1, __state.Item2, __state.Item3, __result, metrics.Iterations, start);
        }
    }
}
