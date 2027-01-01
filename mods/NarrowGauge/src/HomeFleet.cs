using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Core;
using Game;
using Game.State;
using HarmonyLib;
using KeyValue.Runtime;
using Model;
using Model.Ops;
using Model.Ops.AutoDestinations;
using Model.Ops.Definition;
using Network;
using Track;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// Home fleet: on an interchange marked for it, industry orders are filled by cars the player owns,
    /// not by cars spawned at the interchange. See README "Home fleet".
    ///
    /// The interchange keeps the game's order list: industries still order through it, and the game's own
    /// accounting (QuantityOnOrder, AvailableCapacityInCars) still sees the orders. What changes:
    /// - The interchange's orders are filled from free owned cars as soon as there is an order and a car for it (author,
    ///   2026-12-30: "if we know we're going to need it why isn't it just assigned?"; at its services only, before that).
    ///   The industries still order at its services, and unfilled orders stay open instead of being dropped.
    /// - A car the player owns that an industry releases (an empty after unloading, a load after loading)
    ///   is not waybilled to the interchange. It goes to the oldest open order it can fill, or stays free.
    /// - A customer's order comes before a transfer dock's standing order, whichever is older (InTurn).
    ///
    /// A free car is one the player owns, with no waybill and no standing auto destination, outside bardo.
    ///
    /// Stored in Map.json as interchange identifiers: "narrowGauge": { "homeFleet": [ "wellington.desk" ] }
    /// </summary>
    internal static class HomeFleet
    {
        internal static readonly InterchangeSet Interchanges = new InterchangeSet("homeFleet", "Home-fleet interchanges");

        internal static bool Any => Interchanges.Any;

        internal static bool Is(Interchange interchange) => interchange != null && Interchanges.Contains(interchange.Identifier);

        private static OpsController Ops => OpsController.Shared;

        private static readonly MethodInfo TryGetInterchangeForPositionMethod =
            AccessTools.Method(typeof(OpsController), "TryGetInterchangeForPosition");

        /// <summary>The interchange the game would use for an order or a car at <paramref name="position"/>.</summary>
        internal static Interchange InterchangeFor(OpsCarPosition position, OpsCarPosition? origin)
        {
            if (Ops == null || TryGetInterchangeForPositionMethod == null) return null;
            object[] args = { position, origin, null };
            bool ok = (bool)TryGetInterchangeForPositionMethod.Invoke(Ops, args);
            return ok ? args[2] as Interchange : null;
        }

        internal static IEnumerable<Interchange> All =>
            Ops == null ? Enumerable.Empty<Interchange>() : Ops.AllInterchanges.Where(Is);

        // ---- Free cars ----

        internal static bool IsFree(Car car)
        {
            if (car == null || !car.IsOwnedByPlayer || car.IsInBardo) return false;
            // Freight cars only: a tender has a coal slot too, and its coal counted as a load ready to deliver, so no
            // hopper was ever sent for coal (2026-12-22, U&W playthrough 4).
            if (!car.CarType.IsFreight || car.CarType.IsMaintenanceOfWay || IsHeld(car)) return false;
            if (car.Waybill.HasValue) return false;
            if (car.HasAutoDestination(AutoDestinationType.Empty) || car.HasAutoDestination(AutoDestinationType.Load)) return false;
            return car.Definition.LoadSlots.Count > 0;
        }

        internal static bool IsEmpty(Car car)
        {
            int n = car.Definition.LoadSlots.Count;
            for (int i = 0; i < n; i++)
            {
                CarLoadInfo? info = car.GetLoadInfo(i);
                if (info.HasValue && info.Value.Quantity > 0.001f) return false;
            }
            return true;
        }

        internal static bool Fits(Car car, Order order)
        {
            OrderCriteria c = order.Criteria;
            if (c.CarTypeFilter != null && !c.CarTypeFilter.Matches(car.Definition.CarType)) return false;
            if (c.Load != null && !car.Definition.TryGetLoadSlotIndex(c.Load, out _)) return false;
            if (c.IsEmpty)
            {
                if (!IsEmpty(car)) return false;
            }
            else
            {
                if (c.Load == null) return false;
                CarLoadInfo? info = car.GetLoadInfo(c.Load.id, out _);
                if (!info.HasValue || info.Value.Quantity <= 0.001f) return false;
                if (!ShipsOn(info.Value.OriginId, order.Destination)) return false;
            }
            return Ops.CanWaybillTo(car, order.Destination);
        }

        private static readonly MethodInfo ComponentForIdentifierMethod =
            AccessTools.Method(typeof(OpsController), "IndustryComponentForIdentifier");

        private static IndustryComponent ComponentFor(string identifier) =>
            string.IsNullOrEmpty(identifier) ? null : ComponentForIdentifierMethod?.Invoke(Ops, new object[] { identifier }) as IndustryComponent;

        /// <summary>
        /// Whether a load may fill an order for it at <paramref name="destination"/>, by where it was loaded:
        /// - not a load the company bought for itself (an interchange purchase or an industry seller: coal for
        ///   the coaling towers, ballast and ties for the milestones), which waits, unbilled, for the player;
        /// - not back into the industry that loaded it (a transfer dock with a loader and an unloader for the same
        ///   load, coal in from the standard gauge and the line's own coal out, would ship a car to itself).
        /// </summary>
        internal static bool ShipsOn(string originId, OpsCarPosition destination)
        {
            IndustryComponent origin = ComponentFor(originId);
            if (origin == null) return true;
            if (origin is InterchangedIndustryLoader || origin is IndustrySeller) return false;
            IndustryComponent to = ComponentFor(destination.Identifier);
            return to == null || origin.Industry == null || to.Industry != origin.Industry;
        }

        /// <summary>How much of the order one car fills: its load (or capacity) for an amount, else one car.</summary>
        internal static OrderQuantity Share(Car car, Order order)
        {
            if (order.Quantity.QuantityType == OrderQuantityType.CarCount) return OrderQuantity.CarCount(1);
            Load load = order.Criteria.Load;
            if (load == null) return OrderQuantity.LoadAmount(order.Quantity.Amount);
            (float quantity, float capacity) q = new OpsCarAdapter(car, Ops).QuantityOfLoad(load);
            return OrderQuantity.LoadAmount(order.Criteria.IsEmpty ? q.capacity : q.quantity);
        }

        private static Vector3? PointOf(OpsCarPosition position)
        {
            TrackSpan[] spans = position.Spans;
            if (spans == null || spans.Length == 0 || !spans[0].lower.HasValue) return null;
            try
            {
                return spans[0].GetCenterPoint();
            }
            catch (Exception)
            {
                return null;
            }
        }

        private static readonly MethodInfo IndustryIdForPositionMethod =
            AccessTools.Method(typeof(OpsController), "IndustryIdForPosition");

        private static string IndustryIdFor(OpsCarPosition? position) =>
            IndustryIdForPositionMethod?.Invoke(Ops, new object[] { position }) as string;

        // ---- Filling orders ----

        /// <summary>
        /// Fills the interchange's orders from free cars, customers before transfer docks (InTurn), oldest order first,
        /// nearest car first. Orders that are left stay in the list.
        /// </summary>
        internal static int FillOrders(Interchange interchange, List<Order> orders, out int unfilled, Car except = null, bool atService = false)
        {
            List<Car> free = TrainController.Shared.Cars.Where(c => c != except && IsFree(c)).ToList();
            int assigned = 0;
            foreach (int i in InTurn(orders))
            {
                Order order = orders[i];
                while (!order.Quantity.IsZero() && free.Count > 0)
                {
                    Car car = Nearest(MostSpecialized(free.Where(c => Fits(c, order) && (atService || !Declined(c, order)))), order.Destination);
                    if (car == null) break;
                    if (!Wanted(order, car, orders)) break;
                    free.Remove(car);
                    Assign(car, order, interchange, null);
                    assigned++;
                    order.Quantity = order.Quantity.Subtracting(Share(car, order)).ClampAbove0();
                }
                orders[i] = order;
            }
            orders.RemoveAll(o => o.Quantity.IsZero());
            unfilled = orders.Count;
            return assigned;
        }

        /// <summary>Between services: gives the interchange's open orders to the cars that are free now.</summary>
        internal static void FillOpen(Interchange interchange)
        {
            if (Ops == null || !StateManager.IsHost || !Is(interchange) || interchange.Disabled) return;
            List<Order> orders = interchange.Orders.OfType<Order>().ToList();
            if (orders.Count == 0 || !TrainController.Shared.Cars.Any(IsFree)) return;
            interchange.Orders.RemoveAll(o => o is Order); // Wanted counts the list it is given and the interchange's
            try { FillOrders(interchange, orders, out _); }
            finally { foreach (Order order in orders) interchange.Orders.Add(order); }
        }

        /// <summary>The player took this car off an order to the same place since the last service (Release).</summary>
        private static bool Declined(Car car, Order order) =>
            car.KeyValueObject[KeyDeclined].StringValueOrDefault(null) == order.Destination.Identifier;

        /// <summary>
        /// The orders' places in the list, in the order they are filled: customers' orders, oldest first, then the
        /// transfer docks' standing orders. A dock always has one open, often the oldest there is, and would take loads
        /// that a customer on the line is waiting for (author, 2026-12-28).
        /// </summary>
        private static List<int> InTurn(IReadOnlyList<Order> orders) => Enumerable.Range(0, orders.Count)
            .OrderBy(i => IsStanding(orders[i]) ? 1 : 0).ToList(); // a stable sort

        /// <summary>
        /// An empty is sent to a loader only while someone wants what it loads (2026-12-14, the first service in
        /// game: a transfer dock's loaders order empties on their own production, and took every free boxcar for
        /// freight nobody on the line had ordered). Under the base game an inbound load exists only because a
        /// consignee ordered it; here the demand is the open load orders for the loader's load, at any home-fleet
        /// interchange and not into the loader's own industry, counted in cars of this one's capacity, less what
        /// already answers them: free cars loaded with it, and empties claimed for (or being loaded at) a loader
        /// of it. Empty orders at anything but an IndustryLoader (an unloader's empties) are not gated.
        /// A transfer dock's standing order only calls for the loader's surplus (see Surplus), and a transfer dock's
        /// loader is only sent what the line's own shippers can't supply (see LineCanSupply).
        /// </summary>
        internal static bool Wanted(Order order, Car car, IEnumerable<Order> pending)
        {
            if (!order.Criteria.IsEmpty || order.Criteria.Load == null) return true;
            if (!(ComponentFor(order.Destination.Identifier) is IndustryLoader loader)) return true;
            return Unanswered(order, loader, new OpsCarAdapter(car, Ops).QuantityOfLoad(order.Criteria.Load).capacity, pending) > 0;
        }

        /// <summary>How many more cars the loader's load is wanted in: the open orders for it, less what already answers them.</summary>
        private static int Unanswered(Order order, IndustryLoader loader, float carCapacity, IEnumerable<Order> pending)
        {
            Load load = order.Criteria.Load;
            float capacity = Mathf.Max(1f, carCapacity);
            IEnumerable<Order> open = All.SelectMany(i => i.Orders.OfType<Order>()).Concat(pending ?? Enumerable.Empty<Order>());
            int demand = 0, standing = 0;
            foreach (Order o in open)
            {
                if (o.Criteria.IsEmpty || o.Criteria.Load?.id != load.id || o.Quantity.IsZero()) continue;
                IndustryComponent to = ComponentFor(o.Destination.Identifier);
                if (to != null && loader.Industry != null && to.Industry == loader.Industry) continue;
                int cars = o.Quantity.QuantityType == OrderQuantityType.CarCount
                    ? o.Quantity.Count
                    : Mathf.CeilToInt(o.Quantity.Amount / capacity);
                if (IsStanding(o)) standing += cars;
                else demand += cars;
            }
            if (standing > 0) demand += Math.Min(standing, Surplus(loader, load, capacity));
            if (demand > 0 && loader.Industry != null && !loader.Industry.usesContract)
                demand -= LineCanSupply(load, capacity, open);
            if (demand <= 0) return 0;
            int supply = 0;
            foreach (Car c in TrainController.Shared.Cars)
            {
                if (!c.IsOwnedByPlayer) continue;
                Value claim = c.KeyValueObject[KeyClaim];
                if (!claim.IsNull && claim["load"].StringValue == load.id && c.Waybill.HasValue
                    && c.Waybill.Value.Destination.Identifier == claim["destination"].StringValue)
                {
                    supply++; // on its way empty, or being loaded
                    continue;
                }
                if (!IsFree(c)) continue;
                CarLoadInfo? info = c.GetLoadInfo(load.id, out _);
                if (info.HasValue && info.Value.Quantity > 0.001f && ShipsOn(info.Value.OriginId, order.Destination)) supply++;
            }
            return Math.Max(0, demand - supply);
        }

        /// <summary>
        /// How much of its load a shipper keeps on hand before any goes off the line: one day's output at its current
        /// contract, at most half its storage. A mine on a small contract would take a week to half fill (2026-12-28).
        /// </summary>
        private static float Reserve(IndustryLoader loader) =>
            Mathf.Min(loader.maxStorage * 0.5f, loader.productionRate * loader.Industry.GetContractMultiplier());

        private static float InStorage(IndustryLoader loader, Load load) =>
            loader.Industry.Storage.QuantityInStorage(load, StoragePrefixGetter?.Invoke(loader, null) as string);

        /// <summary>
        /// More cars the line's own shippers (under contract, with an open order for empties) can fill within a day, from
        /// stock and output, less the room in cars already sent to them. A transfer dock brings in only the rest: with a
        /// coal mine on the line, a hopper standing at the mine was sent to the dock for coal (2026-12-28).
        /// </summary>
        private static int LineCanSupply(Load load, float carCapacity, IEnumerable<Order> open)
        {
            int cars = 0;
            var seen = new HashSet<IndustryLoader>();
            foreach (Order o in open)
            {
                if (!o.Criteria.IsEmpty || o.Criteria.Load?.id != load.id || o.Quantity.IsZero()) continue;
                if (!(ComponentFor(o.Destination.Identifier) is IndustryLoader shipper) || shipper.Industry == null
                    || !shipper.Industry.usesContract || !seen.Add(shipper)) continue;
                float amount = InStorage(shipper, load) + shipper.productionRate * shipper.Industry.GetContractMultiplier();
                foreach (Car c in TrainController.Shared.Cars)
                {
                    Value claim = c.KeyValueObject[KeyClaim];
                    if (claim.IsNull || !c.IsOwnedByPlayer || !c.Waybill.HasValue || claim["load"].StringValue != load.id
                        || claim["destination"].StringValue != o.Destination.Identifier
                        || c.Waybill.Value.Destination.Identifier != o.Destination.Identifier) continue;
                    (float quantity, float capacity) q = new OpsCarAdapter(c, Ops).QuantityOfLoad(load);
                    amount -= q.capacity - q.quantity;
                }
                cars += Mathf.Max(0, Mathf.FloorToInt(amount / carCapacity));
            }
            return cars;
        }

        /// <summary>
        /// Cars of its load a loader can spare for a transfer dock (author, 2026-12-28: "if the storage is sufficiently
        /// full, then loaded cars are ordered to wellington"). A load that a customer on the line also buys, such as coal,
        /// goes off the line only once the shipper has its reserve on hand, and only until it is back to about that, so there
        /// is stock for the customers and the company's own cars. A load with no buyer on the line has nothing to wait for.
        /// </summary>
        private static int Surplus(IndustryLoader loader, Load load, float carCapacity)
        {
            if (loader.Industry == null || !BoughtOnLine(load, loader.Industry)) return int.MaxValue;
            float over = InStorage(loader, load) - Reserve(loader);
            return over < 0f ? 0 : Mathf.FloorToInt(over / carCapacity) + 1;
        }

        private static readonly MethodInfo StoragePrefixGetter =
            AccessTools.PropertyGetter(typeof(IndustryComponent), "StoragePrefix");

        /// <summary>Whether an industry open for business, other than the seller, orders this load for its own use.</summary>
        private static bool BoughtOnLine(Load load, Industry seller) => Ops.AllIndustries.Any(industry =>
            industry != seller && industry.usesContract && industry.IsEnabledReachable
            && industry.Components.OfType<IndustryUnloader>().Any(u => u.orderLoads && u.loadId == load.id && u.IsProgressionEnabled));

        /// <summary>
        /// A car an industry has just released: give it the oldest open order it can fill, on any home-fleet
        /// interchange, customers before transfer docks. Returns false if none fits; the car stays free until the next
        /// service.
        /// </summary>
        internal static bool TryAssignReleased(Car car, OpsCarPosition? releasedAt)
        {
            foreach (bool standing in new[] { false, true })
            foreach (Interchange interchange in All)
            {
                List<IOrder> orders = interchange.Orders;
                for (int i = 0; i < orders.Count; i++)
                {
                    if (!(orders[i] is Order order) || IsStanding(order) != standing || order.Quantity.IsZero() || !Fits(car, order) || !Wanted(order, car, null)) continue;
                    Assign(car, order, interchange, releasedAt);
                    order.Quantity = order.Quantity.Subtracting(Share(car, order)).ClampAbove0();
                    if (order.Quantity.IsZero()) orders.RemoveAt(i);
                    else orders[i] = order;
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// A car the player has just made available (unheld, or its last standing destination cleared) takes an open order
        /// at once, as one an industry releases does, not at the next service (author, 2026-12-30: "that's far away. I have
        /// to see the demand come in to know what to free up"). Only on the host, which has the orders.
        /// </summary>
        internal static void OnFreed(Car car)
        {
            if (!Any || Ops == null || !StateManager.IsHost || !IsFree(car)) return;
            TryAssignReleased(car, null);
        }

        /// <summary>
        /// The fitting cars that can carry the fewest kinds of load (author, 2026-12-14): a hopper or a tank car
        /// before a boxcar, which can take almost anything and is wanted for that. The nearest of these is chosen.
        /// </summary>
        private static IEnumerable<Car> MostSpecialized(IEnumerable<Car> cars)
        {
            List<Car> list = cars.ToList();
            if (list.Count < 2) return list;
            int least = list.Min(Versatility);
            return list.Where(c => Versatility(c) == least);
        }

        private static readonly Dictionary<string, int> VersatilityCache = new Dictionary<string, int>();

        /// <summary>
        /// How many of the game's loads a car carries: its load slot takes them and the load's own car types name it (cached per
        /// definition). By the slot alone every plain freight car took the same loads, a stock car as many as a boxcar.
        /// </summary>
        private static int Versatility(Car car)
        {
            string id = car.DefinitionInfo.Identifier;
            if (VersatilityCache.TryGetValue(id, out int n)) return n;
            n = CarLoadLibrary.AllLoads.Count(l => l != null && car.Definition.TryGetLoadSlotIndex(l, out _) &&
                (l.carTypeFilter == null || l.carTypeFilter.IsEmpty || l.carTypeFilter.Matches(car.Definition.CarType)));
            VersatilityCache[id] = n;
            return n;
        }

        private static Car Nearest(IEnumerable<Car> cars, OpsCarPosition destination)
        {
            Vector3? target = PointOf(destination);
            if (target == null) return cars.FirstOrDefault();
            Car best = null;
            float bestDist = float.MaxValue;
            foreach (Car car in cars)
            {
                float d = (car.GetCenterPosition() - target.Value).sqrMagnitude;
                if (d < bestDist)
                {
                    best = car;
                    bestDist = d;
                }
            }
            return best;
        }

        /// <summary>
        /// Waybills the car to the order's destination. It pays on arrival, loaded or empty, as a car from a base-game
        /// interchange does: see LoadPayment and EmptyPayment.
        /// </summary>
        private static void Assign(Car car, Order order, Interchange interchange, OpsCarPosition? from)
        {
            OpsCarPosition origin = from ?? interchange;
            int payment = order.NoPayment ? 0
                : order.Criteria.IsEmpty ? EmptyPayment(car, origin, order.Destination) : LoadPayment(car, order);
            int graceDays = Ops.CalculateGraceDays(origin, order.Destination);
            var waybill = new Waybill(TimeWeather.Now, origin, order.Destination, payment, completed: false, order.Tag, graceDays);
            car.SetWaybill(waybill);
            car.KeyValueObject[KeyClaim] = order.Criteria.IsEmpty ? ClaimValue(order, interchange) : Value.Null();
            car.KeyValueObject[KeyDeclined] = Value.Null();
            car.KeyValueObject[KeyLoadPay] = !order.Criteria.IsEmpty && payment > 0
                ? Value.String(LoadDue + order.Destination.Identifier) : Value.Null();
            StateManager.Shared.OpsHistory.RecordWaybillCreated(car.id, waybill,
                IndustryIdFor(waybill.Origin), IndustryIdFor(waybill.Destination));
            Loader.Log($"Home fleet: {car.DisplayName} -> {order.Destination.Identifier} ({order.Criteria})");
        }

        /// <summary>
        /// What an empty pays on arrival: the game's rate for the move, as for an empty it spawns at an interchange (author,
        /// 2026-12-31: "I should get paid for delivering empties"; from 2026-12-14 until then it paid nothing). It isn't paid
        /// twice: an unloader that releases its empties to the interchange pays for the loaded leg only
        /// (IndustryUnloader.PaysBothLegs), and on the U&amp;W those that pay both legs don't order cars. As in the base game, a worn car
        /// loses part of the payment (Waybill.ConditionFineForCarCondition). With no route to price, the car still goes, unpaid.
        /// </summary>
        private static int EmptyPayment(Car car, OpsCarPosition origin, OpsCarPosition destination) =>
            Ops.TryPaymentForMove(origin, destination, new OpsCarAdapter(car, Ops).WeightInTons, out int payment) ? payment : 0;

        /// <summary>
        /// What a load pays on arrival: what the unloader would pay for it at midnight, from where it was loaded, for as much
        /// of a full car as it holds (author, 2026-12-31: cars should pay when they are dropped, loaded or empty). The unloader
        /// then pays nothing for it (LoadPaidOnArrival). Cars on standing destinations are still paid at midnight, as in the
        /// base game; so is a load to an unloader that pays for both legs.
        /// </summary>
        private static int LoadPayment(Car car, Order order)
        {
            Load load = order.Criteria.Load;
            IndustryComponent loadedAt = ComponentFor(car.GetLoadInfo(load.id, out _)?.OriginId);
            if (loadedAt == null || loadedAt.SuppliesFromOffMap) return 0; // the unloader pays nothing for these either
            if (ComponentFor(order.Destination.Identifier) is IndustryUnloader unloader && unloader.PaysBothLegs) return 0;
            var adapter = new OpsCarAdapter(car, Ops);
            (float quantity, float capacity) q = adapter.QuantityOfLoad(load);
            if (q.capacity <= 0f) return 0;
            int tons = Mathf.CeilToInt(adapter.TareTons + load.Pounds(q.capacity) / 2000f);
            return Ops.TryPaymentForMove(loadedAt, order.Destination, tons, out int payment)
                ? Mathf.RoundToInt(payment * Mathf.Clamp01(q.quantity / q.capacity)) : 0;
        }

        /// <summary>
        /// A load that pays on arrival: "due:" and its destination from the order, "paid:" and the destination once its
        /// waybill has paid. These stop the unloader's payment (IsLoadPaid). A car whose waybill was changed on the way, or
        /// was assigned by an older version, has neither for that unloader and is still paid at midnight.
        /// </summary>
        internal const string KeyLoadPay = "ng.loadpay";
        private const string LoadDue = "due:", LoadPaid = "paid:";

        internal static void OnWaybillPaid(Car car, Waybill waybill)
        {
            string destination = waybill.Destination.Identifier;
            if (waybill.PaymentOnArrival > 0 && car.KeyValueObject[KeyLoadPay].StringValueOrDefault(null) == LoadDue + destination)
                car.KeyValueObject[KeyLoadPay] = Value.String(LoadPaid + destination);
        }

        /// <summary>
        /// Paid, or about to be: the game pays arrivals every 3 seconds and unloads every 15, on separate timers, so a car can
        /// start unloading just before its waybill pays.
        /// </summary>
        internal static bool IsLoadPaid(Car car, IndustryComponent unloader)
        {
            string pay = car.KeyValueObject[KeyLoadPay].StringValueOrDefault(null);
            if (pay == LoadPaid + unloader.Identifier) return true;
            return pay == LoadDue + unloader.Identifier && car.Waybill.HasValue && car.Waybill.Value.PaymentOnArrival > 0
                && car.Waybill.Value.Destination.Identifier == unloader.Identifier;
        }

        // ---- Hold and release ----

        /// <summary>A held car is never given a home-fleet order: cars in work service, or set aside.</summary>
        internal const string KeyHold = "ng.hold";

        /// <summary>The empty order a car was given, so it can be put back if the car is released.</summary>
        internal const string KeyClaim = "ng.claim";

        /// <summary>Where the car was going when the player released it. It isn't sent there again before the next service.</summary>
        internal const string KeyDeclined = "ng.declined";

        internal static bool IsHeld(Car car) => car.KeyValueObject[KeyHold].BoolValue;

        private static Value ClaimValue(Order order, Interchange interchange) =>
            Value.Dictionary(new Dictionary<string, Value>
            {
                ["interchange"] = Value.String(interchange.Identifier),
                ["destination"] = Value.String(order.Destination.Identifier),
                ["filter"] = Value.String(order.Criteria.CarTypeFilter?.queryString ?? ""),
                ["load"] = Value.String(order.Criteria.Load?.id ?? ""),
                ["tag"] = Value.String(order.Tag ?? ""),
                ["noPayment"] = Value.Bool(order.NoPayment),
                ["byCount"] = Value.Bool(order.Quantity.QuantityType == OrderQuantityType.CarCount),
            });

        /// <summary>
        /// A car on its way, empty, to an order the home fleet gave it. Releasing it puts the order back.
        /// Once it has been loaded, or its waybill has changed, the claim no longer counts.
        /// </summary>
        internal static bool IsClaimedEmpty(Car car)
        {
            Value claim = car.KeyValueObject[KeyClaim];
            if (claim.IsNull || !car.Waybill.HasValue || !IsEmpty(car)) return false;
            return car.Waybill.Value.Destination.Identifier == claim["destination"].StringValue;
        }

        /// <summary>
        /// Takes the car off its home-fleet order and gives the order to another free car if one fits, or puts
        /// it back as an open order. The released car is not given the same order again before the next service.
        /// </summary>
        internal static void Release(Car car)
        {
            if (!IsClaimedEmpty(car)) return;
            Value claim = car.KeyValueObject[KeyClaim];
            OpsCarPosition destination = car.Waybill.Value.Destination;
            car.KeyValueObject[KeyClaim] = Value.Null();
            car.KeyValueObject[KeyDeclined] = Value.String(destination.Identifier);
            car.SetWaybill(null);
            Loader.Log($"Home fleet: {car.DisplayName} released from {destination.Identifier}");

            Interchange interchange = All.FirstOrDefault(i => i.Identifier == claim["interchange"].StringValue);
            if (interchange == null || !StateManager.IsHost) return;
            string filter = claim["filter"].StringValue;
            string loadId = claim["load"].StringValue;
            Load load = string.IsNullOrEmpty(loadId) ? null : CarLoadLibrary.GetLoad(loadId);
            var criteria = new OrderCriteria(string.IsNullOrEmpty(filter) ? null : new CarTypeFilter(filter), load, empty: true);
            string tag = claim["tag"].StringValue;
            var order = new Order(criteria, OrderQuantity.CarCount(1), destination, string.IsNullOrEmpty(tag) ? null : tag,
                claim["noPayment"].BoolValue);
            if (!claim["byCount"].BoolValue && load != null)
                order.Quantity = OrderQuantity.LoadAmount(new OpsCarAdapter(car, Ops).QuantityOfLoad(load).capacity);
            var list = new List<Order> { order };
            FillOrders(interchange, list, out _, except: car);
            foreach (Order left in list) interchange.AddOrder(left);
        }

        /// <summary>Holds or unholds the car. Holding a car on its way empty to an order releases it; an unheld one can take an order at once.</summary>
        internal static void SetHold(Car car, bool hold)
        {
            bool was = IsHeld(car);
            car.KeyValueObject[KeyHold] = hold ? Value.Bool(true) : Value.Null();
            if (hold) Release(car);
            else if (was) OnFreed(car);
        }

        // ---- Waiting orders ----

        /// <summary>
        /// A standing order: a transfer dock takes whatever the line has to ship out, all the time (an unloader that
        /// uses up its own stock, on an industry with no contract). It is never filled for good, so it isn't waiting.
        /// </summary>
        internal static bool IsStanding(Order order) =>
            !order.Criteria.IsEmpty && ComponentFor(order.Destination.Identifier) is IndustryUnloader unloader
            && unloader.Industry != null && !unloader.Industry.usesContract && unloader.storageConsumptionRate > 0.001f;

        /// <summary>
        /// Cars an open order for empties would be sent, if there were any. A loader asks for far more than anyone wants
        /// of its load (see Wanted), so its share is what is wanted, less <paramref name="alreadyCounted"/>: cars counted
        /// for other loaders of the same load.
        /// </summary>
        private static int EmptiesWanted(Order order, int alreadyCounted)
        {
            Load load = order.Criteria.Load;
            if (load == null) return order.Quantity.QuantityType == OrderQuantityType.CarCount ? order.Quantity.Count : 1;
            CarTypeFilter filter = order.Criteria.CarTypeFilter ?? ComponentFor(order.Destination.Identifier)?.carTypeFilter;
            float capacity = filter == null ? load.NominalQuantityPerCarLoad : CarCapacityHelper.EstimateNominalCarCapacity(filter, load);
            int asked = order.Quantity.QuantityType == OrderQuantityType.CarCount
                ? order.Quantity.Count
                : Mathf.CeilToInt(order.Quantity.Amount / Mathf.Max(1f, capacity));
            return ComponentFor(order.Destination.Identifier) is IndustryLoader loader
                ? Mathf.Clamp(Unanswered(order, loader, capacity, null) - alreadyCounted, 0, asked)
                : asked;
        }

        /// <summary>An open order for empties: how many cars the next service has for it, and how many the fleet lacks.</summary>
        internal readonly struct EmptyNeed
        {
            internal readonly Order Order;
            internal readonly int Covered;
            internal readonly int Short;

            internal EmptyNeed(Order order, int covered, int @short)
            {
                Order = order;
                Covered = covered;
                Short = @short;
            }
        }

        /// <summary>
        /// Whether the player has enough cars: the open orders for empties that anyone wants filled, given the free cars in
        /// the order FillOrders would give them. A free car counts once, however many orders it fits.
        /// </summary>
        internal static List<EmptyNeed> EmptyNeeds(Interchange interchange)
        {
            var needs = new List<EmptyNeed>();
            var counted = new Dictionary<string, int>();
            List<Car> free = FreeCars();
            foreach (Order order in interchange.Orders.OfType<Order>().Where(o => o.Criteria.IsEmpty && !o.Quantity.IsZero()))
            {
                string load = order.Criteria.Load?.id ?? "";
                counted.TryGetValue(load, out int already);
                int wanted = EmptiesWanted(order, already), covered = 0;
                if (wanted <= 0) continue;
                counted[load] = already + wanted;
                while (covered < wanted)
                {
                    Car car = Nearest(MostSpecialized(free.Where(c => Fits(c, order))), order.Destination);
                    if (car == null) break;
                    free.Remove(car);
                    covered++;
                }
                needs.Add(new EmptyNeed(order, covered, wanted - covered));
            }
            return needs;
        }

        internal static List<Car> FreeCars() => TrainController.Shared.Cars.Where(IsFree).ToList();

        /// <summary>
        /// Empty cars standing idle that look spare but are never given an order, because they are held or have a
        /// standing destination.
        /// </summary>
        internal static List<Car> SetAside() => TrainController.Shared.Cars.Where(c =>
            c != null && c.IsOwnedByPlayer && !c.IsInBardo && c.CarType.IsFreight && !c.CarType.IsMaintenanceOfWay
            && !c.Waybill.HasValue && c.Definition.LoadSlots.Count > 0 && IsEmpty(c) && !IsFree(c)).ToList();

        /// <summary>An order for a load that no car has been found for yet.</summary>
        internal static bool IsWaitingForLoad(Order order) =>
            !order.Quantity.IsZero() && !order.Criteria.IsEmpty && !IsStanding(order);

        /// <summary>Cars on their way to be loaded with this, or being loaded.</summary>
        internal static List<Car> CarsLoading(Load load) => TrainController.Shared.Cars.Where(c =>
        {
            if (load == null || !c.IsOwnedByPlayer || !c.Waybill.HasValue) return false;
            Value claim = c.KeyValueObject[KeyClaim];
            return !claim.IsNull && claim["load"].StringValue == load.id
                && c.Waybill.Value.Destination.Identifier == claim["destination"].StringValue;
        }).ToList();

        /// <summary>How full of the load the car is, 0 to 1.</summary>
        internal static float Fill(Car car, Load load)
        {
            (float quantity, float capacity) q = new OpsCarAdapter(car, Ops).QuantityOfLoad(load);
            return q.capacity <= 0f ? 0f : Mathf.Clamp01(q.quantity / q.capacity);
        }

        internal static string CustomerName(Order order) =>
            ComponentFor(order.Destination.Identifier)?.Industry?.DisplayName ?? order.Destination.DisplayName;

        /// <summary>
        /// The game keeps orders in memory only, so a loaded game had none until the next daily service: a car released
        /// before that found no order. Ask the industries again, as a service does, without assigning any cars.
        /// </summary>
        internal static void RestoreOrders()
        {
            if (!Any || Ops == null || !StateManager.IsHost) return;
            if (All.Any(i => i.Orders.OfType<Order>().Any())) return; // a service has just run
            foreach (Industry industry in Ops.AllIndustries.Where(i => i.IsEnabledReachable))
            {
                foreach (var (component, ctx) in industry.EnumerateComponentContexts(0f))
                {
                    if (!(component is IndustryLoaderBase || component is IndustryUnloader) || component is InterchangedIndustryLoader) continue;
                    if (!component.IsProgressionEnabled || !component.IsTrackReachable) continue;
                    if (!Is(InterchangeFor(component, null))) continue;
                    component.OrderCars(ctx);
                }
            }
            Loader.Log($"Home fleet: {All.Sum(i => i.Orders.OfType<Order>().Count())} open orders after loading the game");
        }

        /// <summary>After the unfilled orders are back on the interchange's list. Says whether the player needs more cars.</summary>
        internal static void Announce(Interchange interchange, int assigned)
        {
            List<EmptyNeed> needs = EmptyNeeds(interchange);
            string more = HomeFleetOrdersPanel.CarsToAdd(needs);
            if (assigned == 0 && more.Length == 0) return;
            string sent = assigned == 0 ? "No cars" : assigned == 1 ? "1 car" : $"{assigned} cars";
            string text = $"{Hyperlink.To(interchange.Industry)}: {sent} assigned to orders. "
                + (more.Length > 0 ? $"Still short {more}" : "No orders are short of cars");
            Multiplayer.Broadcast(text + ".");
        }
    }
}
