using NarrowGauge;

namespace NarrowGaugeKitbash
{
    /// Tells the base mod (dibujaron/narrow-gauge) which of our cars run on 3 ft track. Unregistered cars count
    /// as standard gauge and derail on 3 ft track, so every definition Scripts/Data.rl adds must be listed here,
    /// tenders included.
    internal static class GaugeRegistration
    {
        private static readonly string[] ThreeFoot =
        {
            // Locos and their tenders.
            "dibujaron/ls-262-gn16", "dibujaron/lt-262-gn16",
            "dibujaron/ls-260-gn24", "dibujaron/lt-260-gn24",
            "dibujaron/ls-440-an17", "dibujaron/lt-460-an17",
            "dibujaron/ls-280-cn25", "dibujaron/lt-280-cn25",
            "dibujaron/ls-282-kn35", "dibujaron/lt-282-kn35",
            "dibujaron/ls-462-pn18", "dibujaron/lt-462-pn18",
            "dibujaron/ls-2442-ln27", "dibujaron/lt-2442-ln27",
            // Freight cars and cabooses on narrowed trucks.
            "dibujaron/hma-hopper-u18-n3", "dibujaron/hm-hopper02-n3", "dibujaron/hmr-hopper03-n3",
            "dibujaron/tm-tankcar02-n3", "dibujaron/tm-utccicc104-n3", "dibujaron/fm-flatcar03-n3",
            "dibujaron/gb-gondola3-n3", "dibujaron/gs-gondola06-n3", "dibujaron/xm-boxcar05-n3",
            "dibujaron/xm-sou-class-su-36ft-n3", "dibujaron/fl-skeleton01-n3", "dibujaron/ne-caboose01-n3", "dibujaron/ne-caboose03-n3",
            // Shortened Pullman coaches and work cars.
            "dibujaron/pb-pullman-lw-wood-19xx-16w-n3", "dibujaron/pb-pullman-lw-wood-19xx-n3",
            "dibujaron/mwx-pullman-lw-wood-19xx-16w-n3", "dibujaron/mwx-pullman-lw-wood-19xx-n3",
        };

        public static void Register()
        {
            // The base mod's own 3 ft value, so the gauges compare equal.
            if (!TrackGauge.TryParse("3ft", out float gauge)) gauge = 0.9144f;
            foreach (string id in ThreeFoot) TrackGauge.SetCarGauge(id, gauge);
            Loader.Log($"Registered {ThreeFoot.Length} cars as {TrackGauge.Label(gauge)} with dibujaron/narrow-gauge");
        }
    }
}
