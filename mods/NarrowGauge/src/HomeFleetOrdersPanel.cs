using System.Collections.Generic;
using System.Linq;
using Model.Definition.Data;
using Model.Ops;
using Model.Ops.Definition;
using TMPro;
using UI.Builder;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// "Waiting Orders" on a home-fleet interchange's panel (author, 2026-12-22, U&W playthrough 4: "How can I see what's
    /// waiting and unassigned?"): each customer's open order and what it waits for, a load or an empty car. The transfer
    /// docks' standing orders for the line's own freight are named in one line below.
    /// </summary>
    internal static class HomeFleetOrdersPanel
    {
        private const float Width = 540f;

        /// <summary>At the top of the industry's panel, above the list of what its sellers have.</summary>
        internal static void Build(UIPanelBuilder builder, Interchange interchange)
        {
            builder.AddSection("Waiting Orders", section =>
            {
                section.RebuildOnInterval(5f);
                List<Order> orders = interchange.Orders.OfType<Order>().Where(o => !o.Quantity.IsZero()).ToList();
                List<Order> waiting = orders.Where(HomeFleet.IsWaiting)
                    .OrderBy(o => o.Criteria.IsEmpty).ThenBy(HomeFleet.CustomerName).ThenBy(o => o.Criteria.Load?.description).ToList();
                if (waiting.Count == 0) section.AddLabel("No orders are waiting for cars or loads.");
                else section.AddTable(Rows(waiting), new List<float> { Width * 0.34f, Width * 0.24f, Width * 0.16f, Width * 0.26f }, Config);
                string standing = string.Join(", ", orders.Where(HomeFleet.IsStanding)
                    .Select(o => o.Criteria.Load.description).Distinct().OrderBy(s => s));
                if (standing.Length > 0) section.AddLabel("The transfer docks also take, whenever you have it to ship out: " + standing + ".");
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

        private static List<TableRow> Rows(List<Order> orders)
        {
            var rows = new List<TableRow> { Row("Customer", "Load", "Amount", "Waiting For") };
            foreach (Order o in orders)
            {
                Load load = o.Criteria.Load;
                string name = load?.description ?? "Any";
                if (o.Criteria.IsEmpty)
                {
                    int cars = HomeFleet.EmptiesShort(o);
                    rows.Add(Row(HomeFleet.CustomerName(o), name, cars == 1 ? "1 car" : cars + " cars", "Empty " + CarNames(o)));
                }
                else
                    rows.Add(Row(HomeFleet.CustomerName(o), name, Amount(o),
                        load != null && HomeFleet.IsBeingLoaded(load) ? "Car sent to load" : "A loaded car"));
            }
            return rows;
        }

        private static string Amount(Order o) => o.Quantity.QuantityType == OrderQuantityType.CarCount
            ? (o.Quantity.Count == 1 ? "1 car" : o.Quantity.Count + " cars")
            : o.Criteria.Load.units.QuantityString(o.Quantity.Amount);

        private static TableRow Row(string customer, string load, string amount, string waiting) =>
            new TableRow(new List<TableCellEntry>
            {
                new TableCellEntry(customer, 1, 13),
                new TableCellEntry(load, 1, 13),
                new TableCellEntry(amount, 1, 7, highlighted: false, null, TableCellAlign.Right),
                new TableCellEntry(waiting, 1, 13),
            }, 24f);

        /// <summary>"boxcar or flatcar", from the order's car type filter ("XM*,FM*").</summary>
        private static string CarNames(Order order)
        {
            string query = order.Criteria.CarTypeFilter?.queryString ?? "";
            var names = query.Split(',').Select(t => t.Trim()).Where(t => t.Length > 0).Select(t =>
                t[0] == 'X' ? "boxcar" : t[0] == 'H' ? "hopper" : t[0] == 'T' ? "tank car" :
                t[0] == 'F' ? "flatcar" : t[0] == 'G' ? "gondola" : "car").Distinct().ToList();
            return names.Count == 0 || names.Contains("car") ? "car" : string.Join(" or ", names);
        }
    }
}
