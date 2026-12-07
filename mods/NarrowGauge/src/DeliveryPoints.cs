using System;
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
        internal const string Key = "deliveryOnly";

        private static readonly HashSet<string> Ids = new HashSet<string>(StringComparer.Ordinal);

        internal static bool Any
        {
            get { lock (Ids) return Ids.Count > 0; }
        }

        internal static bool IsDeliveryOnly(string identifier)
        {
            if (identifier == null) return false;
            lock (Ids) return Ids.Contains(identifier);
        }

        internal static bool IsDeliveryOnly(IndustryComponent component) => component is Interchange && IsDeliveryOnly(component.Identifier);

        internal static void Set(string identifier, bool deliveryOnly)
        {
            lock (Ids)
            {
                if (deliveryOnly) Ids.Add(identifier);
                else Ids.Remove(identifier);
            }
        }

        /// <summary>Interchanges that take freight: all of them but the delivery points.</summary>
        internal static IEnumerable<Interchange> WithoutDeliveryOnly(IEnumerable<Interchange> interchanges) =>
            Any ? interchanges.Where(i => !IsDeliveryOnly(i.Identifier)) : interchanges;

        /// <summary>Follows a rename in the map editor: every id starting with <paramref name="oldPrefix"/>.</summary>
        internal static void Rename(string oldPrefix, string newPrefix, bool wholeId)
        {
            lock (Ids)
            {
                foreach (string id in Ids.ToList())
                {
                    bool match = wholeId ? id == oldPrefix : id.StartsWith(oldPrefix + ".", StringComparison.Ordinal);
                    if (!match) continue;
                    Ids.Remove(id);
                    Ids.Add(newPrefix + id.Substring(oldPrefix.Length));
                }
            }
        }

        internal static void LoadFrom(JToken token)
        {
            lock (Ids)
            {
                Ids.Clear();
                if (token is JArray arr)
                    foreach (JToken t in arr)
                        if (t.Type == JTokenType.String && !string.IsNullOrEmpty((string)t)) Ids.Add((string)t);
                if (Ids.Count > 0) Loader.Log($"Delivery-only interchanges: {string.Join(", ", Ids)}");
            }
        }

        internal static JArray ToJson()
        {
            lock (Ids) return Ids.Count == 0 ? null : new JArray(Ids.OrderBy(i => i, StringComparer.Ordinal));
        }
    }
}
