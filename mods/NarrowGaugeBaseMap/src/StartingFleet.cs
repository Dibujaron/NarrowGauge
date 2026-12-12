using System;
using System.Collections.Generic;
using System.Linq;
using Game;
using Game.Progression;
using Game.State;
using HarmonyLib;
using Model;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;
using Model.Ops;
using Model.Ops.Definition;
using NarrowGauge;
using UnityEngine;

namespace NarrowGaugeBaseMap
{
    /// <summary>
    /// A Company game on the Base Map with starting equipment at the map's gauge (issue #8).
    ///
    /// The Base Map layers over the stock map, so a Company game gets the stock new-game setup (ewh-steam) and its
    /// standard-gauge engines and cars, which can't run on the narrow track. Before the setup places them, each car
    /// that doesn't fit the track at its cut's marker is swapped for the closest installed car of that gauge: the
    /// member of its gauge family if it has one, else a car of the same type (steam engine, gondola, coach...), then
    /// of the same kind, nearest in length, empty weight and, for engines, tractive effort. Nothing here names a
    /// car, so equipment from any mod that registers its gauge takes part. A car with nothing to swap in is left
    /// out and its price (an engine's with its tender) goes into the opening balance, for the player to buy their own.
    ///
    /// Cuts keep their marker, condition, oil, load and handbrakes: only the car identifiers change, and the game
    /// places them as it would have. Style overrides follow their car. The setup object is restored afterwards, as
    /// it lives on for another new game.
    ///
    /// Only on the Base Map's own maps: a map made for narrow gauge sets up its own start (U&amp;W does).
    /// </summary>
    internal static class StartingFleet
    {
        private const string MapIdPrefix = "dibujaron/narrow-gauge-base-map";

        internal static bool Active =>
            ActiveMapDefinition.Identifier != null && ActiveMapDefinition.Identifier.StartsWith(MapIdPrefix, StringComparison.Ordinal);

        /// <summary>What <see cref="Apply"/> changed, to undo once the setup has run.</summary>
        internal sealed class Undo
        {
            internal SetupDescriptor Setup;
            internal SetupDescriptor.CarPlacement[] Placements;
            internal int InitialMoney;
            internal string Message;
        }

        internal static Undo Apply(SetupDescriptor setup)
        {
            if (!Active || setup?.placements == null) return null;
            IContentLibrary library = TrainController.Shared?.ContentLibrary;
            if (library == null) return null;

            var chosen = new Dictionary<(string, float), string>(); // one choice per car and gauge, for the whole setup
            var swaps = new List<string>();
            var paidOut = new List<string>();
            int credit = 0;
            var placements = new List<SetupDescriptor.CarPlacement>();
            bool changed = false;

            foreach (SetupDescriptor.CarPlacement placement in setup.placements)
            {
                if (placement?.carIdentifier == null || placement.marker == null || !placement.marker.Location.HasValue)
                {
                    placements.Add(placement);
                    continue;
                }
                float gauge = TrackGauge.At(placement.marker.Location.Value);
                if (placement.carIdentifier.All(id => Fits(id, gauge)))
                {
                    placements.Add(placement);
                    continue;
                }
                changed = true;
                Load load = placement.loadPercent > 0f ? placement.load : null;
                var ids = new List<string>();
                var renamed = new Dictionary<string, string>(StringComparer.Ordinal);
                foreach (string id in placement.carIdentifier)
                {
                    if (Fits(id, gauge)) { ids.Add(id); continue; }
                    if (!chosen.TryGetValue((id, gauge), out string swap))
                    {
                        swap = Substitute(library, id, gauge, load);
                        chosen[(id, gauge)] = swap;
                        if (swap != null) swaps.Add($"{id} -> {swap}");
                    }
                    if (swap != null)
                    {
                        ids.Add(swap);
                        renamed[id] = swap;
                        continue;
                    }
                    int price = PriceWithTender(id);
                    credit += price;
                    paidOut.Add($"{id} (${price:N0})");
                }
                if (ids.Count == 0) continue; // the whole cut became money
                placements.Add(Copy(placement, ids.ToArray(), renamed));
            }
            if (!changed) return null;

            var undo = new Undo { Setup = setup, Placements = setup.placements, InitialMoney = setup.initialMoney };
            setup.placements = placements.ToArray();
            setup.initialMoney += credit;

            string label = TrackGauge.Label(TrackGauge.MapDefault);
            Loader.Log($"Starting fleet for {label} track: {swaps.Count} swap(s): {string.Join(", ", swaps)}" +
                       (paidOut.Count > 0 ? $"; paid out ${credit:N0} for {string.Join(", ", paidOut)}" : ""));
            string buy = $"so their price, ${credit:N0}, is added to the opening balance. Buy {label} equipment in the Company window.";
            if (swaps.Count == 0)
                undo.Message = $"Base Map: no {label} equipment is installed to stand in for the standard-gauge starting equipment, {buy}";
            else if (paidOut.Count > 0)
                undo.Message = $"Base Map: the standard-gauge starting equipment was swapped for {label} equipment where there is any. " +
                               $"{paidOut.Count} car(s) have no {label} counterpart installed, {buy}";
            return undo;
        }

        internal static void Restore(Undo undo)
        {
            if (undo?.Setup == null) return;
            undo.Setup.placements = undo.Placements;
            undo.Setup.initialMoney = undo.InitialMoney;
        }

        private static bool Fits(string id, float gauge) => TrackGauge.Same(TrackGauge.OfCarDefinition(id), gauge);

        /// <summary>The installed car of <paramref name="gauge"/> closest to <paramref name="id"/>, or null.</summary>
        private static string Substitute(IContentLibrary library, string id, float gauge, Load load)
        {
            string member = TrackGauge.FamilyMemberFor(id, gauge);
            if (member != null && library.CarDefinitionInfoForIdentifier(member) != null) return member;

            CarDefinition source = library.CarDefinitionInfoForIdentifier(id)?.Definition;
            if (source == null) return null;
            string type = source.CarType.ToString();
            string kind = Kind(source);
            var sameKind = new List<TypedContainerItem<CarDefinition>>();
            foreach (TypedContainerItem<CarDefinition> info in library.AllCarDefinitionInfos)
            {
                if (info?.Definition == null || info.Identifier == null) continue;
                if (Fits(info.Identifier, gauge) && Kind(info.Definition) == kind) sameKind.Add(info);
            }
            if (sameKind.Count == 0) return null;

            // Narrow down: the same car type if any, then (for a loaded cut) cars that take the load.
            IEnumerable<TypedContainerItem<CarDefinition>> pool = sameKind;
            var sameType = sameKind.Where(i => i.Definition.CarType.ToString() == type).ToList();
            if (sameType.Count > 0) pool = sameType;
            if (load != null && source.TryGetLoadSlotIndex(load, out _))
            {
                var takesLoad = pool.Where(i => i.Definition.TryGetLoadSlotIndex(load, out _)).ToList();
                if (takesLoad.Count > 0) pool = takesLoad;
            }
            return pool.OrderBy(i => Distance(source, i.Definition)).ThenBy(i => i.Identifier, StringComparer.Ordinal).First().Identifier;
        }

        /// <summary>
        /// The kind a substitute must share: steam engine, diesel engine, tender, or the car type's first letter
        /// (the AAR class: G gondola, X box, H hopper, F flat, T tank, P coach, N caboose, M maintenance of way...).
        /// </summary>
        private static string Kind(CarDefinition definition)
        {
            if (definition is SteamLocomotiveDefinition) return "steam";
            if (definition is DieselLocomotiveDefinition) return "diesel";
            CarType type = definition.CarType;
            if (type.IsTender) return "tender";
            if (type.IsLocomotive) return "loco";
            string s = type.ToString();
            return s.Length == 0 ? "" : s.Substring(0, 1);
        }

        /// <summary>How far apart two cars are in size: the sum of log ratios of length, empty weight and tractive effort.</summary>
        private static float Distance(CarDefinition a, CarDefinition b) =>
            LogRatio(a.Length, b.Length) + LogRatio(a.WeightEmpty, b.WeightEmpty) + LogRatio(TractiveEffort(a), TractiveEffort(b));

        private static float TractiveEffort(CarDefinition definition) =>
            definition is SteamLocomotiveDefinition steam ? steam.PublishedTractiveEffort
            : definition is DieselLocomotiveDefinition diesel ? diesel.StartingTractiveEffort
            : 0f;

        private static float LogRatio(float a, float b) => a > 0f && b > 0f ? Mathf.Abs(Mathf.Log(a / b)) : 0f;

        /// <summary>What the car costs to buy, with the tender the game would place behind an engine.</summary>
        private static int PriceWithTender(string id)
        {
            try
            {
                return StateManager.DescriptorsForIdentifiers(new[] { id })
                    .Sum(d => EquipmentPricing.PriceFor(d.DefinitionInfo.Definition));
            }
            catch (Exception ex)
            {
                Loader.LogError($"Starting fleet: can't price {id}: {ex.Message}");
                return 0;
            }
        }

        private static SetupDescriptor.CarPlacement Copy(SetupDescriptor.CarPlacement p, string[] ids, Dictionary<string, string> renamed) =>
            new SetupDescriptor.CarPlacement
            {
                carIdentifier = ids,
                marker = p.marker,
                wreck = p.wreck,
                oiled = p.oiled,
                loadPercent = p.loadPercent,
                loadId = p.loadId,
                styleOverrides = (p.styleOverrides ?? Array.Empty<SetupDescriptor.StyleOverride>())
                    .Where(o => string.IsNullOrEmpty(o.carIdentifier) || ids.Contains(o.carIdentifier) || renamed.ContainsKey(o.carIdentifier))
                    .Select(o => new SetupDescriptor.StyleOverride
                    {
                        carIdentifier = o.carIdentifier != null && renamed.TryGetValue(o.carIdentifier, out string to) ? to : o.carIdentifier,
                        selector = o.selector,
                        property = o.property,
                        value = o.value,
                    })
                    .ToArray(),
            };
    }

    [HarmonyPatch(typeof(CompanyModeSetup), nameof(CompanyModeSetup.Setup))]
    internal static class StartingFleetPatch
    {
        private static void Prefix(SetupDescriptor setupDescriptor, out StartingFleet.Undo __state)
        {
            __state = null;
            try { __state = StartingFleet.Apply(setupDescriptor); }
            catch (Exception ex) { Loader.LogError($"Starting fleet: swapping to the map's gauge failed: {ex}"); }
        }

        private static void Finalizer(StartingFleet.Undo __state)
        {
            if (__state == null) return;
            StartingFleet.Restore(__state);
            if (__state.Message != null) global::Console.Log(__state.Message);
        }
    }
}
