using System;
using System.Collections.Generic;
using NarrowGauge;

namespace NarrowGaugeKitbash
{
    /// Every definition Scripts/Data.rl adds, with its gauge, the stock definition it copies and its gauge family,
    /// and their registration with the base mod (dibujaron/narrow-gauge). Unregistered cars count as standard gauge
    /// and derail on narrow track, so a new definition in Data.rl must be listed here, tenders included.
    ///
    /// Locos and tenders are 3 ft only. Rolling stock also comes in 3 ft 6 in: the 3 ft versions keep the ids 0.1.x
    /// shipped with (saves name them), and 3 ft 6 in adds "-3ft6in". Families (one list entry, see the base mod's README):
    ///   freight and cabooses  the stock car is the main, so one entry offers standard, 3 ft 6 in and 3 ft
    ///   shortened Pullmans    the 3 ft version is the main; they are different cars from the stock coach
    internal static class GaugeRegistration
    {
        internal const float ThreeFoot = 0.9144f, Cape = 1.0668f;

        internal sealed class Entry
        {
            public string Id, StockId, Family;
            public float Gauge;
            public bool IsSteamLoco;
        }

        private static readonly Dictionary<string, Entry> ById = new Dictionary<string, Entry>(StringComparer.Ordinal);

        /// Kitbash locos (3 ft only): stock loco, stock tender, kitbash loco, kitbash tender. At 3 ft 6 in the narrowed
        /// drivers land in the stock frame plates, and at 2 ft the standard-width bodies look wrong (tried 2026-12-11).
        /// Keep in step with Scripts/Data.rl.
        private static readonly (string stock, string stockTender, string loco, string tender)[] Locos =
        {
            ("rr/ls-262-g16", "rr/lt-262-g16", "dibujaron/ls-262-gn16", "dibujaron/lt-262-gn16"),
            ("rr/ls-260-g24", "rr/lt-260-g24", "dibujaron/ls-260-gn24", "dibujaron/lt-260-gn24"),
            ("rr/ls-460-t17", "rr/lt-460-t17", "dibujaron/ls-440-an17", "dibujaron/lt-460-an17"),
            ("rr/ls-280-c25", "rr/lt-280-c25", "dibujaron/ls-280-cn25", "dibujaron/lt-280-cn25"),
            ("rr/ls-282-k35", "rr/lt-282-k35", "dibujaron/ls-282-kn35", "dibujaron/lt-282-kn35"),
            ("rr/ls-462-p18", "rr/lt-462-p18", "dibujaron/ls-462-pn18", "dibujaron/lt-462-pn18"),
            ("rr/ls-2442-l27", "rr/lt-2442-l27", "dibujaron/ls-2442-ln27", "dibujaron/lt-2442-ln27"),
        };

        /// Freight cars and cabooses on narrowed trucks: rr/<name> -> dibujaron/<name>-n3 and -3ft6in.
        private static readonly string[] Cars =
        {
            "hma-hopper-u18", "hm-hopper02", "hmr-hopper03", "tm-tankcar02", "tm-utccicc104", "fm-flatcar03",
            "gb-gondola3", "gs-gondola06", "xm-boxcar05", "xm-sou-class-su-36ft", "fl-skeleton01", "ne-caboose01", "ne-caboose03",
        };

        /// Shortened Pullmans: stock, 3 ft id, 3 ft 6 in id.
        private static readonly (string stock, string threeFoot, string cape)[] Pullmans =
        {
            ("rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-16w-n3", "dibujaron/pb-pullman-lw-wood-19xx-16w-3ft6in"),
            ("rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-n3", "dibujaron/pb-pullman-lw-wood-19xx-12w-3ft6in"),
            ("rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-16w-n3", "dibujaron/mwx-pullman-lw-wood-19xx-16w-3ft6in"),
            ("rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-n3", "dibujaron/mwx-pullman-lw-wood-19xx-12w-3ft6in"),
        };

        static GaugeRegistration()
        {
            foreach (var l in Locos)
            {
                Add(l.loco, l.stock, ThreeFoot, null, true);
                Add(l.tender, l.stockTender, ThreeFoot, null, false);
            }
            foreach (string c in Cars)
            {
                Add("dibujaron/" + c + "-n3", "rr/" + c, ThreeFoot, "rr/" + c, false);
                Add("dibujaron/" + c + "-3ft6in", "rr/" + c, Cape, "rr/" + c, false);
            }
            foreach (var p in Pullmans)
            {
                Add(p.threeFoot, p.stock, ThreeFoot, null, false);
                Add(p.cape, p.stock, Cape, p.threeFoot, false);
            }
        }
        private static void Add(string id, string stock, float gauge, string family, bool steam) =>
            ById[id] = new Entry { Id = id, StockId = stock, Gauge = gauge, Family = family, IsSteamLoco = steam };

        internal static bool TryGet(string id, out Entry entry)
        {
            entry = null;
            return id != null && ById.TryGetValue(id, out entry);
        }

        /// The definition whose model fixes (shortening spec, An-17 front driver) apply: the family main for
        /// kitbash-only families, else the id itself.
        internal static string ModelBase(string id) =>
            TryGet(id, out Entry e) && e.Family != null && ById.ContainsKey(e.Family) ? e.Family : id;

        /// The kitbash copies of a stock definition, all gauges.
        internal static IEnumerable<string> CopiesOf(string stockId)
        {
            if (stockId == null) yield break;
            foreach (Entry e in ById.Values)
                if (e.StockId == stockId) yield return e.Id;
        }

        public static void Register()
        {
            foreach (Entry e in ById.Values)
            {
                TrackGauge.SetCarGauge(e.Id, e.Gauge);
                if (e.Family != null) TrackGauge.SetCarFamily(e.Id, e.Family);
            }
            Loader.Log($"Registered {ById.Count} cars with dibujaron/narrow-gauge");
        }
    }
}
