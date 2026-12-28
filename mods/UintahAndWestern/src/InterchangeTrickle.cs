using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Model.Definition.Data;
using System.Reflection;
using Game;
using HarmonyLib;
using KeyValue.Runtime;
using Model;
using Model.Ops;
using Model.Ops.Definition;
using Network;
using TMPro;
using UI.Builder;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Interchange loads come in on the Rio Grande's trains, into the dock's warehouse. The author, 2026-12-20,
    /// playthrough 1, in turn: "the interchange tracks should 'trickle-load' but only after a delay. First the load has to
    /// be delivered on the other side, *then* they can load"; "could use interchange schedule; D&amp;RG drops off loads at
    /// certain times like an interchange, and only after that can you pickup"; "more loads than can fit at the loading
    /// dock should be deliverable by the D&amp;RG. We need to be able to move more than ~6 loads per day. So the D&amp;RG
    /// needs to be able to unload to a warehouse, and then we pick up from the warehouse as cars and slots are
    /// available"; "loads waiting for transfer need to be visible somehow; probably a UI similar to a MoW yard's UI";
    /// and the cutoff "needs to be some amount of time before the next scheduled interchange ... You can't order within
    /// 2.5hr say; that's the min time in the future you can schedule additional service".
    ///
    /// The Wellington General Transfer Dock's loaders (the "in-*" IndustryLoaders of uw-wellington-general-dock:
    /// merchandise, parts, building and farming supplies, machinery, mining supplies) make nothing themselves
    /// (productionRate 0 in lore/wellington/industries.json). Their storage is the warehouse, and only the D&amp;RGW fills it:
    /// - Ordering. Every 15 game minutes (and at each service), what the line's customers have on order at the
    ///   Wellington interchange (its open load orders, which the industries renew at every service; Narrow Gauge's home
    ///   fleet keeps them open between services) less loads already standing in free cars, the warehouse and what is
    ///   already on order from the D&amp;RGW, is ordered from the D&amp;RGW, stamped with the game time. The orders are kept
    ///   per load in the dock industry's key-value store (saved with the game): "uw-drgw-due-&lt;load id&gt;", entries
    ///   "hours:pounds" separated by ";".
    /// - Delivery. At every service of the Wellington interchange, the daily one or an extra one the player schedules,
    ///   each order placed early enough for it is delivered into the warehouse. Early enough is the game's own lead time
    ///   for scheduling an extra service: an order placed at time t can come on a service at time s when
    ///   Interchange.NextAvailableServiceTime(t) &lt;= s, that is t + 2.5 h rounded to 5 minutes (Model.Ops.Interchange,
    ///   NextAvailableServiceTime). So an order made at a service waits for the next one, and the player can bring it
    ///   sooner by scheduling an extra service. At the very first service of a new game, everything on order is
    ///   delivered at once: stock on hand when the line reopens.
    /// - Ready signal. At the service a console message naming each load and its weight (author, 2026-12-22, playthrough 4:
    ///   "it's the RGW right now", and "1 load" was ambiguous). The dock's industry panel has a "D&amp;RGW Warehouse" table, as the MoW
    ///   yard's "Storage" table (StorageUnloader.BuildPanel): each load, what is in the warehouse ready to load, and what
    ///   is on order for the next train and for the one after.
    /// - Loading. The loaders fill empties spotted on the dock from the warehouse at their loading rate, all day, as cars
    ///   and spots are free; they order empties by the stock (IndustryLoaderBase.OrderCars: with no production it counts
    ///   what is in storage). A loaded car still goes where it is wanted: Narrow Gauge's home fleet gives a car the dock
    ///   releases the oldest open order for its load (HomeFleet.TryAssignReleased).
    ///
    /// The Bulk Transload's coal and the Liquid Transfer's oil keep their own stock and load at once. Purchases (sellers)
    /// load in place and are paid when loading starts (Narrow Gauge 0.9.6).
    ///
    /// A strict "not before 24 h after ordering" rule: replace the NextAvailableServiceTime test in <see cref="Eligible"/>
    /// with t + 24 h &lt;= s.
    /// </summary>
    internal static class InterchangeTrickle
    {
        internal const string Dock = "uw-wellington-general-dock";
        internal const string InterchangeId = "uw-wellington-interchange.interchange";
        private const string KeyStarted = "uw-drgw-started", KeyDue = "uw-drgw-due-";
        private const float TickHours = 0.25f;
        private static readonly PropertyInfo KeyValueProp = AccessTools.Property(typeof(Industry), "KeyValueObject");
        private static readonly Dictionary<string, float> LastTick = new Dictionary<string, float>();

        internal static bool Applies(IndustryComponent c) =>
            c is IndustryLoader && c.Industry != null && c.Industry.identifier == Dock && c.subIdentifier != null && c.subIdentifier.StartsWith("in-");

        internal static IKeyValueObject Kv(Industry industry) => (IKeyValueObject)KeyValueProp.GetValue(industry);

        internal static Interchange Wellington() =>
            OpsController.Shared?.AllInterchanges.FirstOrDefault(i => i.Identifier == InterchangeId);

        /// <summary>Whether an order placed at <paramref name="ordered"/> comes on a service at <paramref name="service"/>.</summary>
        internal static bool Eligible(float ordered, GameDateTime service) =>
            Interchange.NextAvailableServiceTime(At(ordered)) <= service;

        private static GameDateTime At(float hours) => new GameDateTime { TotalSeconds = hours * 3600.0 };

        internal static List<(float hours, float amount)> Due(IKeyValueObject kv, string loadId)
        {
            var list = new List<(float, float)>();
            string s = kv[KeyDue + loadId].StringValueOrDefault(null);
            if (string.IsNullOrEmpty(s)) return list;
            foreach (string part in s.Split(';'))
            {
                string[] p = part.Split(':');
                if (p.Length == 2 && float.TryParse(p[0], NumberStyles.Float, CultureInfo.InvariantCulture, out float h)
                    && float.TryParse(p[1], NumberStyles.Float, CultureInfo.InvariantCulture, out float a) && a > 0f)
                    list.Add((h, a));
            }
            return list;
        }

        private static void SetDue(IKeyValueObject kv, string loadId, List<(float hours, float amount)> due)
        {
            kv[KeyDue + loadId] = due.Count == 0 ? Value.Null() : Value.String(string.Join(";",
                due.Select(d => d.hours.ToString("F3", CultureInfo.InvariantCulture) + ":" + d.amount.ToString("F0", CultureInfo.InvariantCulture))));
        }

        /// <summary>What the line wants of this load and nothing yet answers, in its units.</summary>
        private static float Shortfall(Interchange interchange, IndustryLoader loader, IndustryContext ctx, List<(float hours, float amount)> due)
        {
            Load load = loader.load;
            float capacity = CarLoad(loader);
            float wanted = 0f;
            foreach (Order o in interchange.Orders.OfType<Order>())
            {
                if (o.Criteria.IsEmpty || o.Criteria.Load?.id != load.id || o.Quantity.IsZero()) continue;
                if (o.Destination.Identifier != null && o.Destination.Identifier.StartsWith(Dock + ".")) continue;
                wanted += capacity * (o.Quantity.QuantityType == OrderQuantityType.CarCount ? o.Quantity.Count : Mathf.CeilToInt(o.Quantity.Amount / capacity));
            }
            if (wanted <= 0f) return 0f;
            foreach (Car car in TrainController.Shared.Cars)             // loads already in free cars answer orders first
            {
                if (!car.IsOwnedByPlayer || !car.CarType.IsFreight) continue;
                CarLoadInfo? info = car.GetLoadInfo(load.id, out _);
                if (!info.HasValue || info.Value.Quantity <= 0.001f) continue;
                if (!car.Waybill.HasValue) wanted -= capacity;
                else if (car.Waybill.Value.Destination.Identifier == loader.Identifier) wanted -= info.Value.Quantity; // part loaded at the dock
            }
            return wanted - ctx.QuantityInStorage(load) - due.Sum(d => d.amount);
        }

        /// <summary>
        /// A carload: what the largest owned car the loader takes can hold. Whole carloads come in, one or more for each
        /// order, since the dock releases a car only when it is full and a customer on a small contract orders a few tons
        /// (author, 2026-12-22, playthrough 4: a car at the dock would have waited days for the rest).
        /// </summary>
        private static float CarLoad(IndustryLoader loader)
        {
            Load load = loader.load;
            float most = 0f;
            foreach (Car car in TrainController.Shared.Cars)
                if (car.IsOwnedByPlayer && loader.carTypeFilter.Matches(car.CarType) && car.Definition.TryGetLoadSlotIndex(load, out int slot))
                    most = Mathf.Max(most, car.Definition.LoadSlots[slot].CalculateMaximumCapacity(load, car.Definition));
            return Mathf.Max(1f, most > 0f ? most : CarCapacityHelper.EstimateNominalCarCapacity(loader.carTypeFilter, load));
        }

        private static IEnumerable<(IndustryLoader loader, IndustryContext ctx)> Loaders(Industry dock) =>
            dock.EnumerateComponentContexts(0f).Where(p => Applies(p.Item1)).Select(p => ((IndustryLoader)p.Item1, p.Item2))
                .GroupBy(p => p.Item1.loadId).Select(g => g.First());

        /// <summary>Orders from the D&amp;RGW what the line now wants and nothing yet answers.</summary>
        internal static void Order(Industry dock, IndustryLoader loader, IndustryContext ctx, float now)
        {
            Interchange interchange = Wellington();
            if (interchange == null || loader.load == null) return;
            IKeyValueObject kv = Kv(dock);
            var due = Due(kv, loader.load.id);
            float more = Shortfall(interchange, loader, ctx, due);
            if (more < 0.5f) return;
            due.Add((now, more));
            SetDue(kv, loader.load.id, due);
        }

        /// <summary>A loader's own tick: order every 15 game minutes.</summary>
        internal static void Tick(IndustryLoader loader, IIndustryContext ctx)
        {
            float now = ctx.Now.TotalHours;
            if (LastTick.TryGetValue(loader.loadId, out float last) && now - last < TickHours && now >= last) return;
            LastTick[loader.loadId] = now;
            Industry dock = loader.Industry;
            foreach (var (l, c) in Loaders(dock))
                if (l.loadId == loader.loadId) { Order(dock, l, c, now); return; }
        }

        /// <summary>At a service of the Wellington interchange: deliver what was ordered in time for it.</summary>
        internal static void Serve()
        {
            OpsController ops = OpsController.Shared;
            Industry dock = ops?.IndustryForId(Dock);
            Interchange interchange = Wellington();
            if (dock == null || interchange == null || TrainController.Shared == null) return;
            IKeyValueObject kv = Kv(dock);
            bool first = !kv[KeyStarted].BoolValue;
            GameDateTime now = TimeWeather.Now;
            var lines = new List<string>(); var later = new List<string>(); GameDateTime comes = now;
            foreach (var (loader, ctx) in Loaders(dock))
            {
                Load load = loader.load;
                if (load == null) continue;
                Order(dock, loader, ctx, now.TotalHours);                 // the orders the industries just made
                var due = Due(kv, load.id);
                float bring = due.Where(d => first || Eligible(d.hours, now)).Sum(d => d.amount);
                due.RemoveAll(d => first || Eligible(d.hours, now));
                SetDue(kv, load.id, due);
                if (due.Count > 0)
                {
                    later.Add(load.QuantityString(due.Sum(d => d.amount)));
                    GameDateTime service = interchange.GetServiceTimeAtOrAfter(Interchange.NextAvailableServiceTime(At(due.Max(d => d.hours))));
                    if (comes < service) comes = service;
                }
                if (bring < 0.5f) continue;
                float stock = ctx.QuantityInStorage(load);
                ctx.AddToStorage(load, bring, Mathf.Max(loader.maxStorage, stock + bring));
                lines.Add($"{load.QuantityString(bring)}");
                loader.OrderCars(ctx);                                    // the empties for it, at this same service
            }
            kv[KeyStarted] = Value.Bool(true);
            if (lines.Count == 0 && later.Count == 0) return;
            string link = Hyperlink.To(dock).ToString();
            // What is still to come, and when (author, 2026-12-28: "more on order for a later train" left both unsaid).
            string text = lines.Count > 0
                ? $"The RGW train brought {string.Join(", ", lines)} to the {link} warehouse"
                : $"The RGW train had nothing for the {link} warehouse this time";
            if (later.Count > 0) text += $". Still on order: {string.Join(", ", later)}, due {comes}";
            Multiplayer.Broadcast(text + ".");
        }

        /// <summary>The "D&amp;RGW Warehouse" table, as the MoW yard's "Storage" table (StorageUnloader.BuildTable).</summary>
        internal static void BuildTable(UIPanelBuilder builder, Industry dock)
        {
            IKeyValueObject kv = Kv(dock);
            Interchange interchange = Wellington();
            GameDateTime now = TimeWeather.Now;
            GameDateTime next = interchange != null ? interchange.GetNextServiceTime(now, out _) : now;
            float width = 540f;
            var widths = new List<float> { width * 0.4f, width * 0.2f, width * 0.2f, width * 0.2f };
            var rows = new List<TableRow>
            {
                new TableRow(new List<TableCellEntry>
                {
                    new TableCellEntry("Load", 1, 13),
                    new TableCellEntry("Ready", 1, 7, highlighted: false, null, TableCellAlign.Right),
                    new TableCellEntry("Next train " + next.TimeString(), 1, 7, highlighted: false, null, TableCellAlign.Right),
                    new TableCellEntry("Later", 1, 7, highlighted: false, null, TableCellAlign.Right),
                }, 24f)
            };
            foreach (var (loader, ctx) in Loaders(dock))
            {
                Load load = loader.load;
                if (load == null) continue;
                float ready = ctx.QuantityInStorage(load);
                var due = Due(kv, load.id);
                float soon = due.Where(d => Eligible(d.hours, next)).Sum(d => d.amount);
                float after = due.Sum(d => d.amount) - soon;
                string Q(float q) => q < load.ZeroThreshold ? "-" : load.units.QuantityString(q);
                rows.Add(new TableRow(new List<TableCellEntry>
                {
                    new TableCellEntry(load.description, 1, 13),
                    new TableCellEntry(Q(ready), 1, 7, highlighted: false, null, TableCellAlign.Right),
                    new TableCellEntry(Q(soon), 1, 7, highlighted: false, null, TableCellAlign.Right),
                    new TableCellEntry(Q(after), 1, 7, highlighted: false, null, TableCellAlign.Right),
                }, 24f));
            }
            var config = new TableBuilderConfig
            {
                TextOverflowMode = TextOverflowModes.Ellipsis,
                TextWrappingMode = TextWrappingModes.NoWrap,
                TextMargin = new Vector4(8f, 0f, 8f, 0f),
                BorderOpacity = 0.5f,
                LeadingInset = 0f
            };
            builder.AddTable(rows, widths, config);
        }
    }

    /// <summary>A dock loader orders from the D&amp;RGW as the line's orders come in.</summary>
    [HarmonyPatch(typeof(IndustryLoader), nameof(IndustryLoader.Service))]
    internal static class InterchangeTrickleTick
    {
        private static void Postfix(IndustryLoader __instance, IIndustryContext ctx)
        {
            try
            {
                if (Desert.Active && InterchangeTrickle.Applies(__instance)) InterchangeTrickle.Tick(__instance, ctx);
            }
            catch (Exception ex)
            {
                Loader.LogError("D&RGW order: " + ex.Message);
            }
        }
    }

    /// <summary>At the start of the Wellington interchange's service, once the industries have ordered and before Narrow
    /// Gauge's home fleet assigns cars (its own prefix, normal priority, takes the orders off the list), the D&amp;RGW's train
    /// fills the dock's warehouse and the dock orders empties for it. It came after the cars were assigned until
    /// 2026-12-22 (playthrough 4), so the empties were a day late.</summary>
    [HarmonyPatch(typeof(Interchange), nameof(Interchange.ServeInterchange))]
    internal static class InterchangeTrickleService
    {
        [HarmonyPriority(Priority.High)]
        private static void Prefix(Interchange __instance)
        {
            try
            {
                if (Desert.Active && __instance.Identifier == InterchangeTrickle.InterchangeId) InterchangeTrickle.Serve();
            }
            catch (Exception ex)
            {
                Loader.LogError("D&RGW warehouse: " + ex);
            }
        }
    }

    /// <summary>The dock's panel: one "D&amp;RGW Warehouse" section, built by the first of its dock loaders.</summary>
    [HarmonyPatch(typeof(IndustryComponent), nameof(IndustryComponent.BuildPanel))]
    internal static class InterchangeTricklePanel
    {
        private static void Postfix(IndustryComponent __instance, UIPanelBuilder builder)
        {
            try
            {
                if (!Desert.Active || !InterchangeTrickle.Applies(__instance)) return;
                Industry dock = __instance.Industry;
                if (dock.Components.FirstOrDefault(InterchangeTrickle.Applies) != __instance) return;
                builder.AddSection("RGW Warehouse", b => InterchangeTrickle.BuildTable(b, dock));
            }
            catch (Exception ex)
            {
                Loader.LogError("D&RGW warehouse panel: " + ex.Message);
            }
        }
    }
}
