using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Game.State;
using HarmonyLib;
using KeyValue.Runtime;
using Model.Ops;
using Model.Ops.Definition;
using Network;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Sellers (IndustrySeller), two changes to the game's Service:
    ///
    /// Stocked from off the map, on an interchange's industry: before each service its stock is topped up to two
    /// car loads, so it never runs dry. Cars billed to it fill where they stand, instead of an interchange purchase
    /// (InterchangedIndustryLoader), which takes the cars off the map at the next service and returns them full about
    /// a day later. Opt-in by construction: the base game puts no sellers on interchanges.
    ///
    /// Paid before loading (0.9.6; U&amp;W playthrough 1, 2026-12-20: "charges for repair parts when full, but fills
    /// before paying; could steal partial load?"). The game bills a car when it is full, and a car pulled away part
    /// filled was billed only if another car was loaded after it. Here a car is charged for what it takes to fill it
    /// when loading starts, and it is not loaded at all until that is paid; a car taken away part filled has been
    /// paid for in full. A balance still owed (the game's own, or from a save made mid-load under the old rule) is
    /// settled first, as the game does.
    /// </summary>
    [HarmonyPatch(typeof(IndustrySeller), nameof(IndustrySeller.Service))]
    internal static class SellerPaysFirst
    {
        private static readonly MethodInfo TrySettleBalance = AccessTools.Method(typeof(IndustrySeller), "TrySettleBalance");
        private static readonly MethodInfo AccrueBalance = AccessTools.Method(typeof(IndustrySeller), "AccrueBalance");
        private static readonly MethodInfo EnumerateCars = AccessTools.Method(typeof(IndustryComponent), "EnumerateCars");
        private static readonly PropertyInfo KeyValue = AccessTools.Property(typeof(Industry), "KeyValueObject");
        private static readonly Type CarFilterType = AccessTools.Inner(typeof(IndustryComponent), "CarFilter");
        private static object _filter;                                    // CarTypeMatches | WaybilledHere
        private static readonly MethodInfo RateToValue = AccessTools.Method(typeof(IndustryComponent), "RateToValue");

        static bool Prefix(IndustrySeller __instance, IIndustryContext ctx)
        {
            try
            {
                Run(__instance, ctx);
            }
            catch (Exception ex)
            {
                Loader.Context?.Log.Error(ex, "[NarrowGauge] seller service");
            }
            return false;
        }

        private static void Run(IndustrySeller seller, IIndustryContext ctx)
        {
            Industry industry = seller.Industry;
            if (industry == null || !CarLoadLibrary.TryGetLoad(seller.loadId, out Load load) || load == null) return;
            IKeyValueObject kv = (IKeyValueObject)KeyValue.GetValue(industry);
            StateManager state = StateManager.Shared;
            Hyperlink link = Hyperlink.To(industry, seller.name);

            if (industry.GetComponentInChildren<Interchange>() != null)
            {
                float stock = 2f * load.NominalQuantityPerCarLoad;
                float have = ctx.QuantityInStorage(load);
                if (have < stock) ctx.AddToStorage(load, stock - have, stock);
            }

            // a car part loaded under the game's rule (a save from before 0.9.6): what it took is owed
            string keyOldCar = "sell-car-" + seller.subIdentifier, keyOldQty = "sell-qty-" + seller.subIdentifier;
            float oldQty = kv[keyOldQty].FloatValue;
            if (oldQty > 0f)
            {
                int owed = InterchangePricing.CostForQuantity(load, oldQty);
                if (owed > 0) AccrueBalance.Invoke(seller, new object[] { owed });
                kv[keyOldQty] = Value.Null();
                kv[keyOldCar] = Value.Null();
            }
            if (!(bool)TrySettleBalance.Invoke(seller, new object[] { state })) return;

            if (_filter == null) _filter = Enum.ToObject(CarFilterType, 3);
            var cars = ((IEnumerable<IOpsCar>)EnumerateCars.Invoke(seller, new[] { ctx, _filter }))
                .Where(c => c.IsEmptyOrContains(load)).ToList();
            string keyPaid = "ng-sell-paid-" + seller.subIdentifier, keyRefused = "ng-sell-unpaid-" + seller.subIdentifier;
            string paid = kv[keyPaid].StringValueOrDefault(null);
            IOpsCar target = cars.FirstOrDefault(c => c.Id == paid)
                ?? cars.OrderByDescending(c => c.QuantityOfLoad(load).quantity).FirstOrDefault();
            if (target == null) return;

            if (target.Id != paid)
            {
                var (quantity, capacity) = target.QuantityOfLoad(load);
                int cost = InterchangePricing.CostForQuantity(load, Mathf.Max(0f, capacity - quantity));
                if (cost > 0 && !state.CanAfford(cost))
                {
                    if (kv[keyRefused].StringValueOrDefault(null) != target.Id)
                    {
                        kv[keyRefused] = Value.String(target.Id);
                        Multiplayer.Broadcast($"{link}: Can't load {load.description} until it is paid for ({cost:C0} a car).");
                    }
                    return;
                }
                if (cost > 0)
                {
                    industry.ApplyToBalance(-cost, seller.ledgerCategory, null, 1, quiet: true);
                    Multiplayer.Broadcast($"{link}: Sold a car of {load.description} for {cost:C0}.");
                }
                kv[keyPaid] = Value.String(target.Id);
                kv[keyRefused] = Value.Null();
            }

            float rate = (float)RateToValue.Invoke(null, new object[] { seller.carLoadRate, ctx.DeltaTime });
            float loaded = target.Load(load, Mathf.Min(rate, ctx.AvailableToDraw(load)), seller.Identifier);
            ctx.RemoveFromStorage(load, loaded);
            if (target.IsFull(load))
            {
                kv[keyPaid] = Value.Null();
                target.SetWaybill(null, seller, "Full");
            }
        }
    }
}
