using System;
using System.Collections.Generic;

namespace NarrowGaugeKitbash
{
    /// Every definition Scripts/Data.rl adds, with its gauge, the stock definition it copies and its gauge family,
    /// and their registration with the base mod (dibujaron/narrow-gauge). Unregistered cars count as standard gauge
    /// and derail on narrow track, so a new definition in Data.rl must be listed here, tenders included.
    ///
    /// Everything comes in 3 ft, metre and 3 ft 6 in. The 3 ft versions keep the ids
    /// 0.1.x shipped with (saves name them), metre adds "-metre" and 3 ft 6 in "-3ft6in". Families (one list entry, see the base mod's README):
    ///   freight and cabooses  the stock car is the main, so one entry offers standard, 3 ft 6 in, metre and 3 ft
    ///   shortened Pullmans    the 3 ft version is the main; they are different cars from the stock coach
    ///   ore gondola           likewise (a lightened stock gondola with its own car type)
    ///   standard gauge        the A-17 (the T-17 as a 4-4-0) and the shortened Pullmans, "-standard", are members too. They
    ///                         are all that is made when Narrow Gauge isn't installed (NarrowGaugeLink)
    ///   locos and tenders     likewise; the placer swaps an engine and its tender separately, so both are in families
    internal static class GaugeRegistration
    {
        internal const float ThreeFoot = 0.9144f, Metre = 1.000f, Cape = 1.0668f, Standard = 1.435f;

        internal sealed class Entry
        {
            public string Id, StockId, Family;
            public float Gauge;
            public bool IsSteamLoco;
            public bool IsStandard => Gauge == Standard;
        }

        private static readonly Dictionary<string, Entry> ById = new Dictionary<string, Entry>(StringComparer.Ordinal);

        /// Kitbash locos: stock loco, stock tender, kitbash loco, kitbash tender (3 ft ids; the 3 ft 6 in
        /// ones add "-3ft6in"). At 2 ft the standard-width
        /// bodies look wrong (tried 2026-12-11). Keep in step with Scripts/Data.rl.
        private static readonly (string stock, string stockTender, string loco, string tender)[] Locos =
        {
            ("rr/ls-262-g16", "rr/lt-262-g16", "dibujaron/ls-262-gn16", "dibujaron/lt-262-gn16"),
            ("rr/ls-260-g24", "rr/lt-260-g24", "dibujaron/ls-260-gn24", "dibujaron/lt-260-gn24"),
            ("rr/ls-460-t17", "rr/lt-460-t17", "dibujaron/ls-440-an17", "dibujaron/lt-460-an17"),
            ("rr/ls-280-c25", "rr/lt-280-c25", "dibujaron/ls-280-cn25", "dibujaron/lt-280-cn25"),
            ("rr/ls-282-k35", "rr/lt-282-k35", "dibujaron/ls-282-kn35", "dibujaron/lt-282-kn35"),
            ("rr/ls-462-p18", "rr/lt-462-p18", "dibujaron/ls-462-pn18", "dibujaron/lt-462-pn18"),
            ("rr/ls-2442-l27", "rr/lt-2442-l27", "dibujaron/ls-2442-ln27", "dibujaron/lt-2442-ln27"),
            ("rr/ls-2100-d46", "rr/lt-2100-d46", "dibujaron/ls-2100-dn46", "dibujaron/lt-2100-dn46"),
            ("rr/ls-060-s23", "rr/lt-060-s23", "dibujaron/ls-060-sn23", "dibujaron/lt-060-sn23"),
            ("rr/ls-440-a23", "rr/lt-440-a23", "dibujaron/ls-440-an23", "dibujaron/lt-440-an23"),
            ("rr/ls-442-a26", "rr/lt-442-a26", "dibujaron/ls-442-an26", "dibujaron/lt-442-an26"),
            ("rr/ls-282-k28t", null, "dibujaron/ls-282-kn28t", null),  // tank engine
        };

        /// Freight cars and cabooses on narrowed trucks: rr/<name> -> dibujaron/<name>-n3, -metre and -3ft6in.
        private static readonly string[] Cars =
        {
            "hma-hopper-u18", "hm-hopper02", "hmr-hopper03", "tm-tankcar02", "tm-utccicc104", "fm-flatcar03",
            "gb-gondola3", "gs-gondola06", "xm-boxcar05", "xm-sou-class-su-36ft", "fl-skeleton01", "ne-caboose01", "ne-caboose03",
        };

        /// Shortened Pullmans: stock, 3 ft id, other gauges' ids are "dibujaron/<stock name>-<windows>w-<suffix>".
        private static readonly (string stock, string threeFoot, string windows)[] Pullmans =
        {
            ("rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-16w-n3", "16w"),
            ("rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-n3", "12w"),
            ("rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-16w-n3", "16w"),
            ("rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-n3", "12w"),
        };

        /// Kitbash-only freight cars (own definitions, not the stock car at another gauge): stock, 3 ft id (the family
        /// main), id stem for the other gauges ("<stem>-3ft6in", "<stem>-metre"). The ore gondola: the 35 ft wooden
        /// gondola with drop doors, car type GBO (author, 2026-12-20, playthrough 1), and the late wooden caboose shortened to
        /// 31 ft (own ids since 0.8.0, so saves with the 34 ft one keep their trains).
        private static readonly (string stock, string threeFoot, string stem)[] OwnCars =
        {
            ("rr/gb-gondola3", "dibujaron/gb-gondola3-ore-n3", "dibujaron/gb-gondola3-ore"),
            ("rr/ne-caboose03", "dibujaron/ne-caboose03-31ft-n3", "dibujaron/ne-caboose03-31ft"),  // the 31 ft caboose
            ("rr/xm-sou-class-su-36ft", "dibujaron/sm-stockcar-36ft-n3", "dibujaron/sm-stockcar-36ft"),  // the stock car (StockCarParts)
        };

        /// Gauges besides 3 ft: id suffix and gauge.
        private static readonly (string suffix, float gauge)[] OtherGauges = { ("-3ft6in", Cape), ("-metre", Metre) };

        static GaugeRegistration()
        {
            foreach (var l in Locos)
            {
                AddLoco(l.loco, l.stock, true);
                if (l.tender != null) AddLoco(l.tender, l.stockTender, false);
            }
            Add("dibujaron/ls-440-an17-standard", "rr/ls-460-t17", Standard, "dibujaron/ls-440-an17", true);
            Add("dibujaron/lt-460-an17-standard", "rr/lt-460-t17", Standard, "dibujaron/lt-460-an17", false);
            foreach (string c in Cars)
            {
                Add("dibujaron/" + c + "-n3", "rr/" + c, ThreeFoot, "rr/" + c, false);
                foreach (var g in OtherGauges)
                    Add("dibujaron/" + c + g.suffix, "rr/" + c, g.gauge, "rr/" + c, false);
            }
            foreach (var o in OwnCars)
            {
                Add(o.threeFoot, o.stock, ThreeFoot, null, false);
                foreach (var g in OtherGauges)
                    Add(o.stem + g.suffix, o.stock, g.gauge, o.threeFoot, false);
            }
            foreach (var p in Pullmans)
            {
                Add(p.threeFoot, p.stock, ThreeFoot, null, false);
                foreach (var g in OtherGauges)
                    Add("dibujaron/" + p.stock.Substring(3) + "-" + p.windows + g.suffix, p.stock, g.gauge, p.threeFoot, false);
                Add("dibujaron/" + p.stock.Substring(3) + "-" + p.windows + "-standard", p.stock, Standard, p.threeFoot, false);
            }
        }

        private static void AddLoco(string id, string stock, bool steam)
        {
            Add(id, stock, ThreeFoot, null, steam);
            foreach (var g in OtherGauges) Add(id + g.suffix, stock, g.gauge, id, steam);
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

        internal static bool IsStandard(string id) => TryGet(id, out Entry e) && e.IsStandard;

        internal static IEnumerable<Entry> All => ById.Values;
    }
}
