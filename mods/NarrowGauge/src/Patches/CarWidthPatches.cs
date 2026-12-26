using System;
using System.Collections.Generic;
using System.Reflection;
using HarmonyLib;
using Model;
using Model.AI;
using Model.Physics;
using Track;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Car bodies at their tagged width (CarWidths) where the game looks for a train in the way: the collision
    /// check, the auto engineer's look ahead and the route search. All three go through CarBody.Gap or
    /// TrainController.FindCarsOverlappingBodyAt, neither of which is told which train is asking, so the callers
    /// note it here first. With no tagged car loaded, or none involved, the game's own code runs.
    /// </summary>
    internal static class BodyWidth
    {
        /// <summary>Half the width of the train asking, or null when the game's applies.</summary>
        [ThreadStatic] private static float? _asking;

        internal static float Asking => _asking ?? CarWidths.GameHalfWidth;

        internal static void Ask(float half, out float? previous)
        {
            previous = _asking;
            _asking = half;
        }

        internal static void Done(float? previous) => _asking = previous;

        /// <summary>
        /// CarBody.Gap with a half width for each body: how far ahead of face, along direction, the other body
        /// first comes within the asking body's path. Null if it doesn't, or is more than 0.5 m behind.
        /// </summary>
        internal static float? Gap(Vector2 face, Vector2 direction, Vector2 centre, Vector2 axis, float length, float half, float otherHalf)
        {
            Vector2 c = Local(centre - face, direction);
            Vector2 along = Local(axis, direction) * (length / 2f);
            Vector2 across = new Vector2(-along.y, along.x).normalized * otherHalf;
            Vector2 p0 = c + along + across, p1 = c + along - across, p2 = c - along - across, p3 = c - along + across;
            float gap = float.PositiveInfinity;
            Edge(p0, p1, half, ref gap);
            Edge(p1, p2, half, ref gap);
            Edge(p2, p3, half, ref gap);
            Edge(p3, p0, half, ref gap);
            if (float.IsPositiveInfinity(gap) || gap < -CarBody.OverlapTolerance) return null;
            return gap;
        }

        private static void Edge(Vector2 a, Vector2 b, float half, ref float gap)
        {
            if (Mathf.Abs(a.y) <= half) gap = Mathf.Min(gap, a.x);
            Cross(a, b, -half, ref gap);
            Cross(a, b, half, ref gap);
        }

        private static void Cross(Vector2 a, Vector2 b, float y, ref float gap)
        {
            if ((a.y - y) * (b.y - y) < 0f) gap = Mathf.Min(gap, a.x + (y - a.y) / (b.y - a.y) * (b.x - a.x));
        }

        private static Vector2 Local(Vector2 v, Vector2 direction) =>
            new Vector2(Vector2.Dot(v, direction), direction.x * v.y - direction.y * v.x);

        internal static Vector2 Flat(Vector3 v) => new Vector2(v.x, v.z);
    }

    /// <summary>The collision check: the end car of the moving train asks.</summary>
    [HarmonyPatch(typeof(IntegrationSet), "FindEnemyBound")]
    internal static class CollisionWidth
    {
        static void Prefix(Car car, out float? __state) =>
            BodyWidth.Ask(CarWidths.Any ? CarWidths.HalfOf(car) : CarWidths.GameHalfWidth, out __state);

        static void Finalizer(float? __state) => BodyWidth.Done(__state);
    }

    /// <summary>The auto engineer's look ahead: the widest car of its train counts, since all of it has to pass.</summary>
    [HarmonyPatch(typeof(AutoEngineerPlanner), "NearestConsideredCarAt")]
    internal static class LookAheadWidth
    {
        static void Prefix(ICollection<Car> coupledCars, out float? __state) =>
            BodyWidth.Ask(CarWidths.Any ? CarWidths.WidestHalf(coupledCars) : CarWidths.GameHalfWidth, out __state);

        static void Finalizer(float? __state) => BodyWidth.Done(__state);
    }

    /// <summary>The route search: the cars it ignores are the train's own.</summary>
    [HarmonyPatch]
    internal static class RouteSearchWidth
    {
        // Searcher isn't public.
        static MethodBase TargetMethod() => AccessTools.Method("Track.Search.Searcher:EnemyCarAt");

        static void Prefix(HashSet<Car> ____checkForCarsIgnored, out float? __state) =>
            BodyWidth.Ask(CarWidths.Any ? CarWidths.WidestHalf(____checkForCarsIgnored) : CarWidths.GameHalfWidth, out __state);

        static void Finalizer(float? __state) => BodyWidth.Done(__state);
    }

    [HarmonyPatch(typeof(CarBody), nameof(CarBody.Gap), typeof(Vector2), typeof(Vector2), typeof(Car), typeof(IGraphView))]
    internal static class GapWidth
    {
        static bool Prefix(Vector2 face, Vector2 direction, Car other, IGraphView graph, ref float? __result)
        {
            if (!CarWidths.Any) return true;
            float half = BodyWidth.Asking, otherHalf = CarWidths.HalfOf(other);
            if (half >= CarWidths.GameHalfWidth && otherHalf >= CarWidths.GameHalfWidth) return true;
            Vector2 axis = BodyWidth.Flat(graph.GetPosition(other.WheelBoundsB) - graph.GetPosition(other.WheelBoundsA)).normalized;
            __result = BodyWidth.Gap(face, direction, BodyWidth.Flat(other.GetCenterPosition(graph)), axis, other.carLength, half, otherHalf);
            return false;
        }
    }

    /// <summary>
    /// The game finds cars whose centre line is within 3 m of the point (two half widths). Drops those further
    /// to the side than the two real half widths.
    /// </summary>
    [HarmonyPatch(typeof(TrainController), nameof(TrainController.FindCarsOverlappingBodyAt))]
    internal static class OverlapWidth
    {
        static void Postfix(Location location, HashSet<Car> foundCars)
        {
            if (foundCars.Count == 0 || !CarWidths.Any) return;
            float half = BodyWidth.Asking;
            IGraphView graph = Graph.Shared.Current;
            Vector2 point = BodyWidth.Flat(graph.GetPosition(location));
            foundCars.RemoveWhere(car =>
            {
                float limit = half + CarWidths.HalfOf(car);
                if (limit >= 2f * CarWidths.GameHalfWidth) return false;
                Vector2 axis = BodyWidth.Flat(graph.GetPosition(car.WheelBoundsB) - graph.GetPosition(car.WheelBoundsA)).normalized;
                Vector2 offset = point - BodyWidth.Flat(car.GetCenterPosition());
                return Mathf.Abs(axis.x * offset.y - axis.y * offset.x) >= limit;
            });
        }
    }
}
