using System.Linq;
using HarmonyLib;
using Model;
using Model.Ops;
using Model.Ops.AutoDestinations;
using UI.Builder;
using UI.Extensions;

namespace NarrowGauge
{
    /// <summary>
    /// A "Home Fleet" section in the car inspector's Operations tab, for freight cars you own on a map with a
    /// home-fleet interchange: hold a car (or every car coupled to it) so it is never given orders, and
    /// release a car from the empty order it is on its way to fill.
    /// </summary>
    internal static class HomeFleetInspector
    {
        private const string HoldTooltip =
            "A held car is never given a home-fleet order. Hold cars in work service (ballast gondolas, tie " +
            "flats) or set aside. Holding a car that is on its way, empty, to an order releases it, and the " +
            "order goes to another car.";

        // Ahead of other mods' sections (author, 2026-12-14: with General Waybilling's above it, it was below the fold;
        // the inspector sizes once to its content and the Operations tab scrolls). The registry orders by priority, lowest first.
        private const int Priority = -100;

        internal static void Register()
        {
            UIExtensionRegistry.RegisterExtension<Car>("carInspector.operations", "narrowgauge.homefleet", null, Priority, Build);
        }

        /// <summary>
        /// The game clears every UI extension when a map loads or unloads (GlobalGameManager.ClearModRegistries,
        /// StateManager on unload) and only re-runs the Main.rl scripts, so an extension registered once at mod load
        /// is gone in game (2026-12-14: no Home Fleet section in the first test). Register again after each clear;
        /// the registry replaces an entry with the same id.
        /// </summary>
        [HarmonyPatch(typeof(UIExtensionRegistry), nameof(UIExtensionRegistry.Clear))]
        private static class ReRegister
        {
            private static void Postfix() => Register();
        }

        // One row (author, 2026-12-14): the hold toggle, the game's copy-to-coupled button (as in its own Actions row),
        // and Release while the car is on its way to fill an order.
        private static void Build(UIPanelBuilder builder, Car car)
        {
            if (car == null || !HomeFleet.Any || !car.IsOwnedByPlayer || !car.CarType.IsFreight) return;
            builder.AddSection("Home Fleet", section =>
            {
                section.FieldLabelWidth = 100f;
                // Both destination menus can change this without rebuilding the whole tab.
                section.RebuildOnPropertyChange(car.KeyValueObject, "ops.autodest.mt");
                section.RebuildOnPropertyChange(car.KeyValueObject, "ops.autodest.ld");
                section.AddField("Hold", section.HStack(row =>
                {
                    row.AddToggle(() => HomeFleet.IsHeld(car), hold =>
                    {
                        HomeFleet.SetHold(car, hold);
                        section.Rebuild();
                    }).Tooltip("Hold", HoldTooltip);
                    row.Spacer(8f);
                    row.ButtonStrip(strip =>
                    {
                        strip.AddButton("<sprite name=Copy><sprite name=Coupled>", () => SetHoldCoupled(car, HomeFleet.IsHeld(car), section))
                            .Tooltip("Copy to Coupled", "Copy this car's hold to every freight car coupled to it.");
                        if (HomeFleet.IsClaimedEmpty(car))
                            strip.AddButton("Release", () =>
                            {
                                HomeFleet.Release(car);
                                section.Rebuild();
                            }).Tooltip("Release", "Take this car off the order it is on its way to fill. The order goes to another car if one is free.");
                    });
                    row.Spacer();
                }));
                // A car with either one is in captive service. With only When Loaded set it looks spare, but whatever load an
                // order gave it would go to that destination, so it is left alone too (author, 2026-12-28).
                if (car.HasAutoDestination(AutoDestinationType.Empty) || car.HasAutoDestination(AutoDestinationType.Load))
                    section.AddLabel("This car won't be given Home Fleet orders. To make it available, clear both When Empty and When Loaded.");
            });
        }

        private static void SetHoldCoupled(Car car, bool hold, UIPanelBuilder section)
        {
            foreach (Car c in car.EnumerateCoupled().Where(c => c.IsOwnedByPlayer && c.CarType.IsFreight).ToList())
                HomeFleet.SetHold(c, hold);
            section.Rebuild();
        }
    }
}
