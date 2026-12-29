using System.Collections.Generic;
using System.Linq;
using Model;
using Model.Definition.Data;
using Model.Ops;
using Model.Ops.Definition;
using TMPro;
using UI.Builder;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// "Fleet Status" and "Waiting Orders" on a home-fleet interchange's panel. The player opens it to see whether the fleet has enough cars
    /// (author, 2026-12-28), so it says that first, then each open order with what the player has to do about it, if
    /// anything. The transfer docks' standing orders for the line's own freight are named in one line below.
    /// </summary>
    internal static class HomeFleetOrdersPanel
    {
        private const float Width = 540f;

        /// <summary>At the top of the industry's panel, above the list of what its sellers have.</summary>
        internal static void Build(UIPanelBuilder builder, Interchange interchange)
        {
            builder.AddSection("Fleet Status", section =>
            {
                section.RebuildOnInterval(5f);
                section.AddField("Orders", Status(HomeFleet.EmptyNeeds(interchange)));
                string spare = Count(HomeFleet.FreeCars().Where(HomeFleet.IsEmpty));
                section.AddField("Spare Cars", spare.Length > 0 ? spare : "None");
                string aside = string.Join(", ", HomeFleet.SetAside().Select(c => c.DisplayName).OrderBy(s => s));
                if (aside.Length > 0) section.AddField("Not Available", aside + " (held, or has a When Empty or When Loaded destination)");
            });
            builder.AddSection("Waiting Orders", section =>
            {
                section.RebuildOnInterval(5f);
                List<Order> orders = interchange.Orders.OfType<Order>().Where(o => !o.Quantity.IsZero()).ToList();
                List<HomeFleet.EmptyNeed> needs = HomeFleet.EmptyNeeds(interchange)
                    .OrderByDescending(n => n.Short > 0).ThenBy(n => HomeFleet.CustomerName(n.Order)).ToList();
                List<Order> loads = orders.Where(HomeFleet.IsWaitingForLoad)
                    .OrderBy(HomeFleet.CustomerName).ThenBy(o => o.Criteria.Load?.description).ToList();
                if (needs.Count + loads.Count > 0)
                    section.AddTable(Rows(needs, loads, HomeFleet.FreeCars()), new List<float> { Width * 0.28f, Width * 0.22f, Width * 0.15f, Width * 0.35f }, Config);
                else
                    section.AddLabel("None");
                string standing = string.Join(", ", orders.Where(HomeFleet.IsStanding)
                    .Select(o => o.Criteria.Load.description).Distinct().OrderBy(s => s));
                if (standing.Length > 0) section.AddLabel("Always accepted at the transfer docks: " + standing);
            });
        }

        private static readonly TableBuilderConfig Config = new TableBuilderConfig
        {
            TextOverflowMode = TextOverflowModes.Ellipsis,
            TextWrappingMode = TextWrappingModes.NoWrap,
            TextMargin = new Vector4(8f, 0f, 8f, 0f),
            BorderOpacity = 0.5f,
            LeadingInset = 0f
        };

        /// <summary>Plain text when all is well; only a shortage is coloured (author, 2026-12-28).</summary>
        private static string Status(List<HomeFleet.EmptyNeed> needs)
        {
            string more = CarsToAdd(needs);
            if (more.Length > 0) return ("<sprite name=Warning> Short " + more).ColorOrange();
            return needs.Count > 0 ? "Spare cars cover all waiting orders" : "No orders are waiting for cars";
        }

        /// <summary>The cars the fleet lacks, "1 boxcar, 2 hoppers"; empty if it has enough.</summary>
        internal static string CarsToAdd(List<HomeFleet.EmptyNeed> needs) => string.Join(", ", needs.Where(n => n.Short > 0)
            .GroupBy(n => CarNames(n.Order, 1)).Select(g =>
            {
                int count = g.Sum(n => n.Short);
                return count + " " + CarNames(g.First().Order, count);
            }));

        private static List<TableRow> Rows(List<HomeFleet.EmptyNeed> needs, List<Order> loads, List<Car> free)
        {
            var rows = new List<TableRow> { Row("Customer", "Load", "Amount", "Status") };
            foreach (HomeFleet.EmptyNeed need in needs)
            {
                Order o = need.Order;
                int cars = need.Covered + need.Short;
                rows.Add(Row(HomeFleet.CustomerName(o), o.Criteria.Load?.description ?? "Any", cars == 1 ? "1 car" : cars + " cars",
                    need.Short > 0 ? "Short " + need.Short + " " + CarNames(o, need.Short) : "Filled at next service",
                    need.Short > 0));
            }
            var shown = new HashSet<Car>();
            foreach (Order o in loads)
                rows.Add(Row(HomeFleet.CustomerName(o), o.Criteria.Load?.description ?? "Any", Amount(o), LoadStatus(o, needs, free, shown)));
            return rows;
        }

        /// <summary>
        /// What an order for a load waits for. None of these mean the fleet is short; a missing car has its own row, at the
        /// shipper that wants it. Two orders for one load name different cars while there are cars to name.
        /// </summary>
        private static string LoadStatus(Order o, List<HomeFleet.EmptyNeed> needs, List<Car> free, HashSet<Car> shown)
        {
            Load load = o.Criteria.Load;
            if (free.Any(c => HomeFleet.Fits(c, o))) return "Filled at next service";
            Car car = HomeFleet.CarsLoading(load).OrderBy(shown.Contains).ThenByDescending(c => HomeFleet.Fill(c, load)).FirstOrDefault();
            if (car != null)
            {
                shown.Add(car);
                return car.Waybill.Value.Completed
                    ? car.DisplayName + " loading, " + Mathf.FloorToInt(HomeFleet.Fill(car, load) * 100f) + "%"
                    : "Take " + car.DisplayName + " to load";
            }
            return needs.Any(n => n.Order.Criteria.Load?.id == load?.id) ? "Waiting for a car" : "Waiting for supply";
        }

        /// <summary>"2 boxcars, 1 flatcar".</summary>
        private static string Count(IEnumerable<Car> cars) => string.Join(", ", cars.GroupBy(c => CarName(c.Definition.CarType))
            .OrderBy(g => g.Key).Select(g => g.Count() + " " + g.Key + (g.Count() == 1 ? "" : "s")));

        private static string Amount(Order o) => o.Quantity.QuantityType == OrderQuantityType.CarCount
            ? (o.Quantity.Count == 1 ? "1 car" : o.Quantity.Count + " cars")
            : o.Criteria.Load.units.QuantityString(o.Quantity.Amount);

        private static TableRow Row(string customer, string load, string amount, string status, bool highlighted = false) =>
            new TableRow(new List<TableCellEntry>
            {
                new TableCellEntry(customer, 1, 13),
                new TableCellEntry(load, 1, 13),
                new TableCellEntry(amount, 1, 7, highlighted: false, null, TableCellAlign.Right),
                new TableCellEntry(status, 1, 13, highlighted),
            }, 24f);

        /// <summary>"boxcar or flatcar", from the order's car type filter ("XM*,FM*").</summary>
        private static string CarNames(Order order, int count)
        {
            string query = order.Criteria.CarTypeFilter?.queryString ?? "";
            var names = query.Split(',').Select(t => t.Trim()).Where(t => t.Length > 0).Select(CarName).Distinct().ToList();
            if (names.Count == 0 || names.Contains("car")) names = new List<string> { "car" };
            return string.Join(" or ", names.Select(n => count == 1 ? n : n + "s"));
        }

        private static string CarName(string carType)
        {
            switch (string.IsNullOrEmpty(carType) ? ' ' : carType[0])
            {
                case 'X': return "boxcar";
                case 'H': return "hopper";
                case 'T': return "tank car";
                case 'F': return "flatcar";
                case 'G': return "gondola";
                default: return "car";
            }
        }
    }
}
