using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Model;
using Model.Ops;
using UI.Builder;
using UI.CompanyWindow;
using UI.SwitchList;
using UI.TabView;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Every car on the railroad with an undelivered waybill, in one list (author, 2026-12-30: "is there any way I can
    /// see what cars are awaiting delivery, with the ingame UI? There's many miles of scattered sidings"). The game
    /// shows this only area by area, at each station's agent. The company window's Waybills tab (author, same day: "can you
    /// make it a tab on the company window instead?").
    ///
    /// Cars are grouped by where they stand, in the map's order of areas; those coupled to an engine come last, on
    /// their own. Columns and jumps are the station agent's (<see cref="UI.StationWindow.StationWindow"/>).
    /// </summary>
    internal static class WaybillsTab
    {
        private const string InTrains = "Coupled to an engine";
        private const float MetersPerMile = 1609.344f;
        private const float CarWidth = 100f;
        private const float TypeWidth = 210f;
        private const float LocationWidth = 250f;

        private static readonly UIScrollViewState _scroll = new UIScrollViewState();

        private struct Row
        {
            public Car Car;
            public OpsCarList.Entry Entry;
            public string Group;
            public string Place;
        }

        private static List<Row> Collect()
        {
            var rows = new List<Row>();
            OpsController ops = OpsController.Shared;
            TrainController trains = TrainController.Shared;
            if (ops == null || trains == null) return rows;
            var list = new OpsCarList();
            list.Rebuild(trains.Cars.Where(c => !c.IsInBardo && c.Waybill.HasValue && !c.Waybill.Value.Completed)
                               .Select(c => c.id).ToList());
            List<string> areas = ops.Areas.Select(a => a.name).ToList();
            foreach (OpsCarList.Entry entry in list.Entries)
            {
                Car car = trains.CarForId(entry.CarId);
                if (car == null) continue;
                bool spotted = entry.Current.IsConcrete;              // on an industry's or a yard's own track
                string place = entry.Current.Title;
                if (!spotted)
                {
                    Area area = ops.ClosestArea(car);                 // the area the entry is named for
                    float miles = area == null ? 0f : Vector3.Distance(area.Position, car.GetCenterPosition()) / MetersPerMile;
                    if (miles >= 0.5f) place = $"{miles:F1} mi from {place}";
                }
                rows.Add(new Row
                {
                    Car = car,
                    Entry = entry,
                    Group = car.EnumerateCoupled().Any(c => c.IsLocomotive) ? InTrains : (spotted ? entry.Current.Subtitle : entry.Current.Title) ?? "",
                    Place = place
                });
            }
            int Order(string group)
            {
                if (group == InTrains) return int.MaxValue;
                int i = areas.IndexOf(group);
                return i < 0 ? int.MaxValue - 1 : i;
            }
            return rows.OrderBy(r => Order(r.Group)).ThenBy(r => r.Group, StringComparer.Ordinal)
                       .ThenBy(r => r.Place, StringComparer.Ordinal)
                       .ThenBy(r => r.Entry.Destination.Title, StringComparer.Ordinal)
                       .ThenBy(r => r.Entry.CarSortName, StringComparer.Ordinal).ToList();
        }

        internal static void Build(UIPanelBuilder builder)
        {
            List<Row> rows = Collect();
            int inTrains = rows.Count(r => r.Group == InTrains);
            builder.HStack(b =>
            {
                b.AddLabel($"{Cars(rows.Count - inTrains)} standing with an undelivered waybill, {Cars(inTrains)} coupled to an engine.").FlexibleWidth(1f);
                b.AddButtonCompact("Refresh", builder.Rebuild);
            });
            builder.Spacer(8f);
            if (rows.Count == 0) { builder.AddExpandingVerticalSpacer(); return; }
            builder.HStack(b =>
            {
                b.ConfigureLayout(8f);
                b.AddLabel("<b>Car</b>").Width(CarWidth);
                b.AddLabel("<b>Type</b>").Width(TypeWidth);
                b.AddLabel("<b>Location</b>").Width(LocationWidth);
                b.AddLabel("<b>Destination</b>").FlexibleWidth(1f);
            });
            builder.VScrollView(b =>
            {
                b.ConfigureLayout(null, new RectOffset(0, 4, 0, 0));
                foreach (IGrouping<string, Row> group in rows.GroupBy(r => r.Group))
                    b.AddSection($"{group.Key} ({group.Count()})", s =>
                    {
                        foreach (Row row in group) s.HStack(h => BuildRow(h, row));
                    });
            }, _scroll);
        }

        private static void BuildRow(UIPanelBuilder builder, Row row)
        {
            Car car = row.Car;
            builder.ConfigureLayout(8f);
            void OneLine(TMPro.TMP_Text t)
            {
                t.textWrappingMode = TMPro.TextWrappingModes.NoWrap;
                t.overflowMode = TMPro.TextOverflowModes.Ellipsis;
            }
            // the name, as on the Equipment tab: the AAR code the game's other lists show ("GBO") says little (author)
            string type = car.DefinitionInfo?.Metadata?.Name;
            if (string.IsNullOrEmpty(type)) type = car.CarType;
            builder.AddLabel(car.DisplayName, OneLine).Width(CarWidth);
            builder.AddLabel(type, OneLine).Tooltip(type, $"AAR type {car.CarType}").Width(TypeWidth);
            void ToCar() { if (car != null) CameraSelector.shared.FollowCar(car); }
            if (row.Entry.Current.IsConcrete)
                builder.AddLocationField(row.Place, new OpsCarListEntryDisplayable(row.Entry.Current), ToCar).Width(LocationWidth);
            else
                builder.AddLocationFieldFallback($"<i>{row.Place}</i>", ToCar).Width(LocationWidth);
            var destination = new OpsCarListEntryDisplayable(row.Entry.Destination);
            builder.AddLocationField(row.Entry.Destination.Title, destination, () => CameraSelector.shared.JumpTo(destination)).FlexibleWidth(1f);
        }

        private static string Cars(int n) => n == 1 ? "1 car" : $"{n} cars";
    }

    /// <summary>Adds the tab after the company window's Equipment, on this map only.</summary>
    [HarmonyPatch(typeof(TabView), nameof(TabView.AddTab))]
    internal static class WaybillsTabPatch
    {
        private static void Postfix(TabView __instance, string tabId)
        {
            if (tabId != "equipment" || !Desert.Active) return;
            try
            {
                if (__instance.GetComponentInParent<CompanyWindow>(true) != null) __instance.AddTab("Waybills", "uw-waybills", WaybillsTab.Build);
            }
            catch (Exception ex) { Loader.LogError("waybills tab: " + ex); }
        }
    }

    /// <summary>
    /// A station agent lists the cars of its own area and of those that report to it (Map.json, "reportStation"). Where
    /// two of them overlap, the game would list a car once for each.
    /// </summary>
    [HarmonyPatch(typeof(StationAgent), "FreightCarsForArea")]
    internal static class StationAgentListsCarOnce
    {
        private static void Postfix(ref IEnumerable<IOpsCar> __result)
        {
            if (__result != null && Desert.Active) __result = __result.GroupBy(c => c.Id).Select(g => g.First());
        }
    }
}
