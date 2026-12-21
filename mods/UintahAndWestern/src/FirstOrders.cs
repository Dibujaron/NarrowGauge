using System;
using Game;
using HarmonyLib;
using KeyValue.Runtime;
using Model;
using Model.Ops;

namespace UintahAndWestern
{
    /// <summary>
    /// The new game's first orders (UwProgression.FirstLoads; author, 2026-12-21, playthrough 2: "I meant for some cars to
    /// start out waybilled but empty (waybilled to be loaded)"): a coal hopper or a boxcar starts empty, billed to the seller
    /// at the Wellington docks that fills it, and carries where its load goes in a car property, "uw.first-order",
    /// "&lt;load id&gt;|&lt;industry component&gt;". A seller that has filled a car clears its waybill (IndustrySeller and
    /// Narrow Gauge's SellerPaysFirst: SetWaybill(null, seller, "Full"), which calls CarOpsExtensions.SetWaybillAuto with
    /// no waybill). Here, when that happens to a car with the property and the load is in it, the car is billed on to
    /// the destination, as a free waybill like the game's auto destinations, and the property is cleared, so it is used
    /// once. A one-off, unlike an auto destination, which would hold the car out of the home fleet for good.
    /// </summary>
    [HarmonyPatch(typeof(CarOpsExtensions), nameof(CarOpsExtensions.SetWaybillAuto))]
    internal static class FirstOrders
    {
        internal const string Key = "uw.first-order";
        private const int GraceDays = 3;

        internal static void Set(Car car, string loadId, string destination) =>
            car.KeyValueObject[Key] = Value.String(loadId + "|" + destination);

        private static void Postfix(Car car, Waybill? waybill)
        {
            try
            {
                if (waybill.HasValue || car == null) return;
                string order = car.KeyValueObject[Key].StringValueOrDefault(null);
                if (string.IsNullOrEmpty(order)) return;
                int bar = order.IndexOf('|');
                if (bar <= 0) { car.KeyValueObject[Key] = Value.Null(); return; }
                string loadId = order.Substring(0, bar), destination = order.Substring(bar + 1);
                if (!Carries(car, loadId)) return;   // not filled yet (or emptied for another reason): keep waiting
                var ops = OpsController.Shared;
                if (ops == null) return;
                OpsCarPosition pos;
                try { pos = ops.ResolveOpsCarPosition(destination); }
                catch (Exception) { Loader.LogError($"First order: {car.DisplayName}: no industry component {destination}"); car.KeyValueObject[Key] = Value.Null(); return; }
                car.KeyValueObject[Key] = Value.Null();
                car.SetWaybill(new Waybill(TimeWeather.Now, null, pos, 0, completed: false, null, GraceDays));
                Loader.Log($"First order: {car.DisplayName} filled with {loadId}, billed on to {destination}");
            }
            catch (Exception ex) { Loader.LogError($"First order: {ex}"); }
        }

        private static bool Carries(Car car, string loadId)
        {
            for (int i = 0; i < car.Definition.LoadSlots.Count; i++)
            {
                var info = car.GetLoadInfo(i);
                if (info.HasValue && info.Value.LoadId == loadId && info.Value.Quantity > 0f) return true;
            }
            return false;
        }
    }
}
