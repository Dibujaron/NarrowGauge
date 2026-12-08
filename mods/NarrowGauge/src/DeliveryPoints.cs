using System.Collections.Generic;
using System.Linq;
using Model.Ops;
using Newtonsoft.Json.Linq;

namespace NarrowGauge
{
    /// <summary>
    /// Interchanges that only receive bought equipment: the track where a standard-gauge train sets out the
    /// flatcar with your narrow-gauge stock on it, for a narrow-gauge system with no narrow-gauge connection.
    /// Industries don't order cars from them or ship cars to them; you can still buy equipment for delivery
    /// there and sell your own equipment from there.
    ///
    /// Stored in Map.json as interchange identifiers ("industry.component"):
    ///
    ///   "narrowGauge": { "deliveryOnly": [ "tolland-yard.transfer" ] }
    /// </summary>
    internal static class DeliveryPoints
    {
        internal static readonly InterchangeSet Set_ = new InterchangeSet("deliveryOnly", "Delivery-only interchanges");

        internal static string Key => Set_.Key;

        internal static bool Any => Set_.Any;

        internal static bool IsDeliveryOnly(string identifier) => Set_.Contains(identifier);

        internal static bool IsDeliveryOnly(IndustryComponent component) => component is Interchange && IsDeliveryOnly(component.Identifier);

        internal static void Set(string identifier, bool deliveryOnly) => Set_.Set(identifier, deliveryOnly);

        /// <summary>Interchanges that take freight: all of them but the delivery points.</summary>
        internal static IEnumerable<Interchange> WithoutDeliveryOnly(IEnumerable<Interchange> interchanges) =>
            Any ? interchanges.Where(i => !IsDeliveryOnly(i.Identifier)) : interchanges;

        internal static void Rename(string oldPrefix, string newPrefix, bool wholeId) => Set_.Rename(oldPrefix, newPrefix, wholeId);

        internal static void LoadFrom(JToken token) => Set_.LoadFrom(token);

        internal static JArray ToJson() => Set_.ToJson();
    }
}
