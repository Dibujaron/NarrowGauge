using System.Linq;
using Model;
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

        internal static void Register()
        {
            UIExtensionRegistry.RegisterExtension<Car>("carInspector.operations", "narrowgauge.homefleet", null, 100, Build);
        }

        private static void Build(UIPanelBuilder builder, Car car)
        {
            if (car == null || !HomeFleet.Any || !car.IsOwnedByPlayer || !car.CarType.IsFreight) return;
            builder.AddSection("Home Fleet", section =>
            {
                section.FieldLabelWidth = 100f;
                section.AddField("Hold", section.AddToggle(() => HomeFleet.IsHeld(car), hold =>
                {
                    HomeFleet.SetHold(car, hold);
                    section.Rebuild();
                })).Tooltip("Hold", HoldTooltip);
                section.AddField("Coupled", section.ButtonStrip(strip =>
                {
                    strip.AddButton("Hold All", () => SetHoldCoupled(car, true, section))
                        .Tooltip("Hold Coupled", "Hold this car and every freight car coupled to it.");
                    strip.AddButton("Unhold All", () => SetHoldCoupled(car, false, section))
                        .Tooltip("Unhold Coupled", "Let this car and every freight car coupled to it take orders again.");
                }));
                if (HomeFleet.IsClaimedEmpty(car))
                {
                    section.AddField("Order", section.ButtonStrip(strip =>
                    {
                        strip.AddButton("Release", () =>
                        {
                            HomeFleet.Release(car);
                            section.Rebuild();
                        }).Tooltip("Release", "Take this car off the order it is on its way to fill. The order goes to another car if one is free.");
                    }));
                }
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
