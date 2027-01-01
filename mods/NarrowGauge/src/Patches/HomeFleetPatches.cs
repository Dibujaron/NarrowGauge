using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Model;
using Model.Ops;
using Model.Ops.AutoDestinations;
using UI.Builder;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// At a home-fleet interchange's service, its orders are filled from the player's free cars instead of
    /// spawned. The game still serves everything else there: bought equipment and loads bought off-map
    /// (bardo returns), and selling. Unfilled orders stay in the interchange's list until the next service,
    /// so a car released in the meantime can take one (see ReleasedCarsStayHome).
    /// </summary>
    [HarmonyPatch(typeof(Interchange), nameof(Interchange.ServeInterchange))]
    internal static class HomeFleetServe
    {
        static void Prefix(Interchange __instance, out List<Order> __state)
        {
            __state = null;
            if (!HomeFleet.Is(__instance)) return;
            __state = __instance.Orders.OfType<Order>().ToList();
            __instance.Orders.RemoveAll(o => o is Order);
        }

        static void Postfix(Interchange __instance, List<Order> __state)
        {
            if (__state == null) return;
            int assigned = HomeFleet.FillOrders(__instance, __state, out _, atService: true);
            foreach (Order order in __state) __instance.Orders.Add(order);
            HomeFleet.Announce(__instance, assigned);
        }
    }

    /// <summary>
    /// Between services too, a car goes to an order as soon as both are there: on the industries' own tick (every 15
    /// seconds, Industry.DoService). The game's Interchange.Service does nothing.
    /// </summary>
    [HarmonyPatch(typeof(Interchange), nameof(Interchange.Service))]
    internal static class HomeFleetFillsBetweenServices
    {
        static void Postfix(Interchange __instance)
        {
            try { HomeFleet.FillOpen(__instance); }
            catch (Exception ex) { Loader.Context?.Log.Error(ex, "[NarrowGauge] filling orders between services"); }
        }
    }

    /// <summary>A loaded game gets its open orders back (the game doesn't save them).</summary>
    [HarmonyPatch(typeof(OpsController), nameof(OpsController.PostRestoreProperties))]
    internal static class HomeFleetOrdersAfterLoad
    {
        static void Postfix()
        {
            try { HomeFleet.RestoreOrders(); }
            catch (Exception ex) { Loader.Context?.Log.Error(ex, "[NarrowGauge] orders after load"); }
        }
    }

    /// <summary>
    /// A home-fleet interchange's panel lists what is waiting (HomeFleetOrdersPanel), above the stocks of its sellers,
    /// which can be a long list.
    /// </summary>
    [HarmonyPatch]
    internal static class HomeFleetOrdersPanelPatch
    {
        static System.Reflection.MethodBase TargetMethod() => // a private nested class
            AccessTools.Method(AccessTools.Inner(typeof(UI.CompanyWindow.LocationsPanelBuilder), "IndustryDetailBuilder"), "AddAdvisoriesSection");

        static void Prefix(Industry ____industry, UIPanelBuilder builder)
        {
            try
            {
                foreach (Interchange interchange in ____industry.Components.OfType<Interchange>())
                    if (HomeFleet.Is(interchange)) HomeFleetOrdersPanel.Build(builder, interchange);
            }
            catch (Exception ex) { Loader.Context?.Log.Error(ex, "[NarrowGauge] waiting orders panel"); }
        }
    }

    /// <summary>
    /// A car the player owns that an industry releases (OrderAwayEmpty, OrderAwayLoaded) is not waybilled to
    /// a home-fleet interchange. It follows its standing auto destination if it has one (the game's captive
    /// service); otherwise it takes the oldest open order it can fill, or stays free.
    /// </summary>
    [HarmonyPatch(typeof(OpsController), "WaybillCarToInterchange")]
    internal static class ReleasedCarsStayHome
    {
        static bool Prefix(OpsController __instance, IOpsCar car, OpsCarPosition carPosition)
        {
            if (!HomeFleet.Any || car == null || !car.IsOwnedByPlayer) return true;
            if (!HomeFleet.Is(HomeFleet.InterchangeFor(carPosition, car.Waybill?.Origin))) return true;
            if (!TrainController.Shared.TryGetCarForId(car.Id, out Car model)) return true;
            model.KeyValueObject[HomeFleet.KeyClaim] = KeyValue.Runtime.Value.Null();
            model.KeyValueObject[HomeFleet.KeyLoadPay] = KeyValue.Runtime.Value.Null();
            model.SetWaybillAuto(null, __instance);
            if (!model.Waybill.HasValue && !HomeFleet.TryAssignReleased(model, carPosition))
                Loader.Log($"Home fleet: {model.DisplayName} released at {carPosition.Identifier}, no open order");
            return false;
        }
    }

    /// <summary>A home-fleet load is paid when it arrives (HomeFleet.LoadPayment); remember that it was.</summary>
    [HarmonyPatch(typeof(IndustryContext), nameof(IndustryContext.PayWaybill))]
    internal static class LoadPaidOnArrival
    {
        static void Postfix(IOpsCar car, Waybill waybill)
        {
            if (HomeFleet.Any && car.IsOwnedByPlayer && TrainController.Shared.TryGetCarForId(car.Id, out Car model))
                HomeFleet.OnWaybillPaid(model, waybill);
        }
    }

    /// <summary>The unloader adds nothing to its midnight payment for a load that was paid when it arrived.</summary>
    [HarmonyPatch(typeof(IndustryUnloader), "CyclePaymentForCar")]
    internal static class LoadNotPaidTwice
    {
        static bool Prefix(IndustryUnloader __instance, IOpsCar car, ref float __result)
        {
            if (!HomeFleet.Any || !car.IsOwnedByPlayer || !TrainController.Shared.TryGetCarForId(car.Id, out Car model)
                || !HomeFleet.IsLoadPaid(model, __instance)) return true;
            __result = 0f;
            return false;
        }
    }

    /// <summary>
    /// Clearing a car's When Empty and When Loaded in the inspector makes it available: it takes an open order at once
    /// (HomeFleet.OnFreed). Done after the whole change, since Copy to Coupled sets the two one after the other.
    /// </summary>
    [HarmonyPatch]
    internal static class ClearedDestinationFreesCar
    {
        static IEnumerable<System.Reflection.MethodBase> TargetMethods()
        {
            yield return AccessTools.Method(typeof(UI.CarInspector.CarInspector), "SetAutoDestination");
            yield return AccessTools.Method(typeof(UI.CarInspector.CarInspector), "CopyAutoDestinationToCoupled");
        }

        static void Prefix(Car ____car, out List<Car> __state)
        {
            __state = !HomeFleet.Any || ____car == null ? null
                : ____car.EnumerateCoupled().Where(c => c.HasAutoDestination(AutoDestinationType.Empty) || c.HasAutoDestination(AutoDestinationType.Load)).ToList();
        }

        static void Postfix(List<Car> __state)
        {
            if (__state == null) return;
            try { foreach (Car car in __state) HomeFleet.OnFreed(car); }
            catch (Exception ex) { Loader.Context?.Log.Error(ex, "[NarrowGauge] car freed in the inspector"); }
        }
    }

    /// <summary>
    /// The game only orders loads that can be imported. On a home-fleet interchange a load comes from the
    /// player's own cars, so any load can be ordered: a transfer dock that ships grain off the line orders
    /// grain like any other customer.
    /// </summary>
    [HarmonyPatch(typeof(OpsController), nameof(OpsController.AddOrderForInboundCar))]
    internal static class HomeFleetOrdersAnyLoad
    {
        static bool Prefix(OrderCriteria criteria, OrderQuantity quantity, OpsCarPosition position, string orderTag,
            bool noPayment, ref bool __result)
        {
            if (!HomeFleet.Any || criteria.IsEmpty || criteria.Load == null || criteria.Load.importable) return true;
            Interchange interchange = HomeFleet.InterchangeFor(position, null);
            if (!HomeFleet.Is(interchange)) return true;
            interchange.AddOrder(new Order(criteria, quantity, position, orderTag, noPayment));
            __result = true;
            return false;
        }
    }
}
