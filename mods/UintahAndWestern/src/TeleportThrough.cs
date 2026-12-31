using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Game;
using Game.State;
using HarmonyLib;
using Model;
using Model.Ops;
using Model.Ops.Definition;
using Newtonsoft.Json.Linq;
using Track;
using Track.Search;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Unloading through a building (author, 2026-12-13, the Mount Royal smelter's track-hopper house: "cars to unload
    /// should be spotted at the upper end of the spur and then teleport through to the lower end"). The game has the
    /// other way round only (<see cref="TeleportLoadingIndustry"/>: empties spotted on one span come out loaded on
    /// another). This leaves the game's own <see cref="IndustryUnloader"/> to unload the cars on its span, and after
    /// each of its services moves the span's lead car (the one nearest the span's lower end, inside the building), once
    /// it is empty and standing, to the first open space from the lower end (the bumper) of a second span of the same
    /// industry, coupled to the empties already there: the cars drop through the house one by one, as they did, and
    /// stand on the tail track until they are pulled. As the game's loader does: the route between must be clear of other
    /// cars, at most one car moves per period, the cut left behind gets handbrakes.
    ///
    /// The Wellington bulk transload works the same way since playthrough 3 (author, 2026-12-21: "one half should be
    /// drop-offs, the other half pickups"): its loader and sellers fill cars on the drop-off half and a filled car moves to the
    /// pickup half. Empties to be filled and loads to be emptied share that half, so a car only moves once this
    /// component has done its own work on it: a loader's or seller's when full of the load it put there (the load's
    /// origin), an unloader's, with "shared", when it was seen loaded here first (a car property, so a save keeps it).
    ///
    /// The game releases an emptied car (its next waybill: the auto destination, or the interchange) on the unloader's
    /// next service, and only on the unloader's own span, which the car has left by then. So this releases it on the
    /// second span (author, 2026-12-24: the smelter's empties kept their waybill to the smelter).
    ///
    /// The game's unloader works on the lightest load first, and loads differ by a few percent, so it could empty a car
    /// in the middle of the cut, which then stood there until the cars ahead were done (author, 2026-12-30: "middle car
    /// is empty but not teleported"). While one of these unloaders is serviced it sees only one loaded car, the first
    /// from the building (<see cref="LeadFirst"/>), so the cars empty in the order they go through.
    ///
    /// Configured in teleports.json beside the mod's DLL, by component ("industry.component"):
    ///   { "uw-wellington-smelter.ore": { "to": "tail", "period": 90 } }
    /// "to" is a span of the same industry (its key in the industry's trackSpans), "period" game seconds between moves.
    /// </summary>
    internal static class TeleportThrough
    {
        internal sealed class Rule
        {
            public string To;
            public float Period = 90f;
            public bool Shared;
        }

        private const string KeyUnloading = "uw.unloading";   // on a car: the shared unloader working on it

        private static Dictionary<string, Rule> _rules = new Dictionary<string, Rule>();
        private static DateTime _stamp = DateTime.MinValue;
        private static readonly Dictionary<string, GameDateTime> _lastMove = new Dictionary<string, GameDateTime>();
        private static readonly List<Vector3> _route = new List<Vector3>();
        private static readonly List<Car> _cars = new List<Car>();

        internal static Dictionary<string, Rule> Rules
        {
            get
            {
                string path = Path.Combine(Loader.Context.ModDirectory, "teleports.json");
                try
                {
                    DateTime stamp = File.Exists(path) ? File.GetLastWriteTimeUtc(path) : DateTime.MinValue;
                    if (stamp != _stamp)
                    {
                        _stamp = stamp;
                        var rules = new Dictionary<string, Rule>();
                        if (stamp != DateTime.MinValue)
                        {
                            foreach (var p in JObject.Parse(File.ReadAllText(path)).Properties())
                            {
                                if (p.Name.StartsWith("_") || !(p.Value is JObject o)) continue;
                                rules[p.Name] = new Rule { To = (string)o["to"], Period = (float?)o["period"] ?? 90f, Shared = (bool?)o["shared"] ?? false };
                            }
                        }
                        _rules = rules;
                        Loader.Log($"Read teleports.json: {rules.Count} components teleport through");
                    }
                }
                catch (Exception ex)
                {
                    Loader.LogError("teleports.json unreadable, keeping previous rules: " + ex.Message);
                }
                return _rules;
            }
        }

        /// <summary>The unloader being serviced, if its cars teleport through; null otherwise.</summary>
        internal static IndustryUnloader Serving;

        /// <summary>
        /// The cars as the game lists them (from the span's lower end, at the building), without the loaded ones behind
        /// the first loaded one. Empties stay in: the service releases them.
        /// </summary>
        internal static IEnumerable<IOpsCar> LeadFirst(IEnumerable<IOpsCar> cars, Load load)
        {
            bool found = false;
            foreach (IOpsCar car in cars)
            {
                if (car.QuantityOfLoad(load).quantity >= load.ZeroThreshold)
                {
                    if (found) continue;
                    found = true;
                }
                yield return car;
            }
        }

        internal static void AfterService(IndustryComponent unloader, string loadId, bool fills, IIndustryContext ctx)
        {
            if (!Desert.Active) return;
            if (!Rules.TryGetValue(unloader.Identifier, out Rule rule) || string.IsNullOrEmpty(rule.To)) return;
            TrainController tc = TrainController.Shared;
            if (tc == null) return;
            Graph graph = tc.Graph;
            TrackSpan output = graph.SpanForId(unloader.Industry.identifier + "." + rule.To);
            if (output == null || !output.IsValid) return;
            if (unloader is IndustryUnloader emptier) ReleaseEmptied(tc, emptier, output, ctx);
            GameDateTime now = ctx.Now;
            if (_lastMove.TryGetValue(unloader.Identifier, out GameDateTime last) && now - last < rule.Period && now - last >= 0) return;
            if (!CarLoadLibrary.TryGetLoad(loadId, out Load load)) return;
            foreach (TrackSpan input in unloader.trackSpans)
            {
                _cars.Clear();
                tc.GetCarsOnSpan(input, _cars, 1);
                if (_cars.Count == 0) continue;
                Car car = _cars[0];
                if (Mathf.Abs(car.velocity) > 0.05f || !unloader.carTypeFilter.Matches(car.CarType)) continue;
                if (!car.Definition.TryGetLoadSlotIndex(load, out int slot)) continue;
                CarLoadInfo? info = car.GetLoadInfo(slot);
                bool holds = info.HasValue && info.Value.LoadId == load.id && info.Value.Quantity >= load.ZeroThreshold;
                if (fills)
                {
                    if (!holds || info.Value.OriginId != unloader.Identifier || !new OpsCarAdapter(car, OpsController.Shared).IsFull(load)) continue;
                }
                else if (holds)                                                   // still unloading
                {
                    if (rule.Shared && car.KeyValueObject[KeyUnloading].StringValueOrDefault(null) != unloader.Identifier
                        && car.GetWaybill(OpsController.Shared)?.Destination.Identifier == unloader.Identifier)
                        car.KeyValueObject[KeyUnloading] = KeyValue.Runtime.Value.String(unloader.Identifier);
                    continue;
                }
                else if (rule.Shared && car.KeyValueObject[KeyUnloading].StringValueOrDefault(null) != unloader.Identifier) continue;
                float len = car.carLength > 1f ? car.carLength : 15f;
                if (!tc.FindOpenSpaceFromLower(output, len, _ => true, c => Mathf.Abs(c.velocity) < 0.01f, out Location loc, out Car adjacent)) continue;
                Location start = car.LocationFor(car.ClosestLogicalEndTo(loc, graph.Current));
                if (!RouteClear(tc, graph, start, loc, car, adjacent, unloader.name)) continue;
                using (StateManager.TransactionScope())
                {
                    Car.LogicalEnd fromEnd = car.CoupledTo(Car.LogicalEnd.A) == null ? Car.LogicalEnd.B : Car.LogicalEnd.A;
                    Handbrakes(car.EnumerateCoupled(fromEnd).Where(c => c != car), moved: false);
                    car.SetHandbrake(apply: false);
                    if (adjacent != null) tc.MoveCarCoupleTo(car, loc, adjacent);
                    else tc.MoveCar(car, loc);
                    Handbrakes(car.EnumerateCoupled(Car.End.F), moved: true);
                }
                if (rule.Shared && !fills) car.KeyValueObject[KeyUnloading] = KeyValue.Runtime.Value.Null();
                _lastMove[unloader.Identifier] = now;
                Loader.Log($"{unloader.Identifier}: {car.DisplayName} through to {rule.To}");
                return;                                    // one car per period
            }
        }

        /// <summary>
        /// Releases the emptied cars on the second span as IndustryUnloader.Service does on its own: those still billed
        /// to the unloader, with the waybill completed. Also frees cars left that way in an older save.
        /// </summary>
        private static void ReleaseEmptied(TrainController tc, IndustryUnloader unloader, TrackSpan output, IIndustryContext ctx)
        {
            var cars = new List<Car>();
            tc.GetCarsOnSpan(output, cars);
            foreach (Car car in cars)
            {
                Waybill? waybill = car.Waybill;
                if (!waybill.HasValue || !waybill.Value.Completed || waybill.Value.Destination.Identifier != unloader.Identifier) continue;
                if (!car.IsLoadEmpty()) continue;
                var opsCar = new OpsCarAdapter(car, OpsController.Shared);
                if (unloader.orderAwayEmpties) ctx.OrderAwayEmpty(opsCar);
                else opsCar.SetWaybill(null, unloader, "Empty completed");
                Loader.Log($"{unloader.Identifier}: {car.DisplayName} released empty, now for {car.Waybill?.Destination.Identifier ?? "nowhere"}");
            }
        }

        private static bool RouteClear(TrainController tc, Graph graph, Location start, Location end, Car car, Car adjacent, string name)
        {
            try
            {
                graph.Current.FindPoints(start, end, 10f, name, _route);
                foreach (Vector3 p in _route)
                {
                    Car c = tc.CheckForCarAtPoint(p);
                    if (c != null && c != car && c != adjacent) return false;
                }
                return true;
            }
            catch (Exception ex)
            {
                Loader.LogError("teleport route check failed: " + ex.Message);
                return false;
            }
        }

        // as TeleportLoadingIndustry.ApplyHandbrakesToCut: three handbrakes on a cut; a moved cut gets its air
        // connected and bled
        private static void Handbrakes(IEnumerable<Car> cut, bool moved)
        {
            List<Car> list = cut.ToList();
            int set = list.Count(c => c.air.handbrakeApplied);
            foreach (Car c in list.Where(c => !c.air.handbrakeApplied).Take(Mathf.Max(0, 3 - set))) c.SetHandbrake(apply: true);
            if (!moved) return;
            TrainController.ConnectCars(list, endAnglecocksOpen: true);
            foreach (Car c in list)
                if (c.SupportsBleed() && c.air.BrakeCylinder.Pressure > 0.1f) c.SetBleed();
        }
    }

    /// <summary>
    /// Dyer's bins are a TeleportLoadingIndustry again (author, 2026-12-20, playthrough 1). The game stacks each new
    /// load against the last one on the loads span only if that car's waybill comes from the bins
    /// (IsAcceptableAdjacentCutMember: origin == the loader). Under Narrow Gauge's home fleet a released load is not
    /// waybilled to the interchange: it takes its auto destination (the smelter), whose waybill has no origin, so the
    /// second load would find no room and the bins would stop after one car. On this map a standing car of the
    /// loader's car types that carries the loader's load, loaded here (its load's origin), counts as one of its loads.
    /// </summary>
    [HarmonyPatch(typeof(TeleportLoadingIndustry), "IsAcceptableAdjacentCutMember")]
    internal static class TeleportLoadsStack
    {
        private static void Postfix(TeleportLoadingIndustry __instance, Car car, ref bool __result)
        {
            if (__result || car == null || !Desert.Active) return;
            try
            {
                Load load = __instance.load;
                if (load == null || Mathf.Abs(car.velocity) >= 0.01f || !__instance.carTypeFilter.Matches(car.CarType)) return;
                if (!car.Definition.TryGetLoadSlotIndex(load, out int slot)) return;
                CarLoadInfo? info = car.GetLoadInfo(slot);
                __result = info.HasValue && info.Value.LoadId == load.id && info.Value.Quantity >= load.ZeroThreshold
                           && info.Value.OriginId == __instance.Identifier;
            }
            catch (Exception ex)
            {
                Loader.LogError("teleport loads stack: " + ex.Message);
            }
        }
    }

    [HarmonyPatch(typeof(IndustryComponent), "EnumerateCars")]
    internal static class TeleportThroughOrderPatch
    {
        private static void Postfix(IndustryComponent __instance, ref IEnumerable<IOpsCar> __result)
        {
            IndustryUnloader serving = TeleportThrough.Serving;
            if (serving == null || !ReferenceEquals(serving, __instance) || serving.load == null) return;
            __result = TeleportThrough.LeadFirst(__result, serving.load);
        }
    }

    [HarmonyPatch(typeof(IndustryUnloader), nameof(IndustryUnloader.Service))]
    internal static class TeleportThroughPatch
    {
        private static void Prefix(IndustryUnloader __instance)
        {
            TeleportThrough.Serving = Desert.Active && TeleportThrough.Rules.ContainsKey(__instance.Identifier) ? __instance : null;
        }

        private static void Finalizer() => TeleportThrough.Serving = null;

        private static void Postfix(IndustryUnloader __instance, IIndustryContext ctx)
        {
            try { TeleportThrough.AfterService(__instance, __instance.load?.id, false, ctx); }
            catch (Exception ex) { Loader.LogError("teleport through: " + ex); }
        }
    }

    [HarmonyPatch(typeof(IndustryLoader), nameof(IndustryLoader.Service))]
    internal static class TeleportThroughLoaderPatch
    {
        private static void Postfix(IndustryLoader __instance, IIndustryContext ctx)
        {
            try { TeleportThrough.AfterService(__instance, __instance.load?.id, true, ctx); }
            catch (Exception ex) { Loader.LogError("teleport through: " + ex); }
        }
    }

    [HarmonyPatch(typeof(IndustrySeller), nameof(IndustrySeller.Service))]
    internal static class TeleportThroughSellerPatch
    {
        private static void Postfix(IndustrySeller __instance, IIndustryContext ctx)
        {
            try { TeleportThrough.AfterService(__instance, __instance.loadId, true, ctx); }
            catch (Exception ex) { Loader.LogError("teleport through: " + ex); }
        }
    }
}
