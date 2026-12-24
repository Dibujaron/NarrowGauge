using System;
using System.Collections.Generic;
using System.Globalization;
using System.Reflection;
using HarmonyLib;
using Track;

namespace NarrowGauge
{
    /// <summary>
    /// Named track gauges, and construction of the game's <see cref="Gauge"/> struct (its constructor is private).
    /// Only the distance between the rails changes. Rail head width and rail height stay at the game's standard
    /// values: rail height sets how far below the graph line the ties sit, so changing it would float the cars.
    /// </summary>
    internal static class Gauges
    {
        internal readonly struct Named
        {
            public readonly string Key;     // stored in Map.json
            public readonly string Label;   // shown in the editor
            public readonly float Inside;   // metres between the rail heads

            public Named(string key, string label, float inside)
            {
                Key = key;
                Label = label;
                Inside = inside;
            }
        }

        /// <summary>Widest first, the order of the editor's dropdown. Any other width can be typed into Map.json in metres.</summary>
        internal static readonly Named[] All =
        {
            new Named("standard", "Standard", 1.435f),
            new Named("3ft6in", "3 ft 6 in", 1.0668f),   // Cape gauge: South Africa, Japan, Queensland, WAGR
            new Named("metre", "Metre", 1.000f),
            new Named("3ft", "3 ft", 0.9144f),
            new Named("800mm", "800 mm", 0.800f),        // Snowdon Mountain Railway
            new Named("2ft6in", "2 ft 6 in", 0.762f),     // Welshpool & Llanfair, much of India and Austria
            new Named("2ft3in", "2 ft 3 in", 0.6858f),    // Talyllyn, Corris
            new Named("2ft", "2 ft", 0.6096f),
            new Named("600mm", "600 mm", 0.600f),         // Ffestiniog and Welsh Highland (597 mm), Decauville
        };

        /// <summary>The editor's dropdown text: the name, plus millimetres unless the name already is.</summary>
        internal static string MenuLabel(Named n) =>
            n.Key.EndsWith("mm") ? n.Label : $"{n.Label} ({Math.Round(n.Inside * 1000f):0} mm)";

        private static readonly ConstructorInfo GaugeCtor =
            AccessTools.Constructor(typeof(Gauge), new[] { typeof(float), typeof(float), typeof(float) });

        private static readonly Dictionary<float, Gauge> Cache = new Dictionary<float, Gauge>();

        internal static Gauge Standard => Gauge.Standard;

        /// <summary>A game Gauge with the given distance between the rails. Cached, so equal widths give equal structs.</summary>
        internal static Gauge WithInside(float inside)
        {
            if (Math.Abs(inside - Gauge.Standard.Inside) < 0.0005f) return Gauge.Standard;
            lock (Cache)
            {
                if (Cache.TryGetValue(inside, out Gauge g)) return g;
                g = (Gauge)GaugeCtor.Invoke(new object[] { inside, Gauge.Standard.HeadWidth, Gauge.Standard.RailHeight });
                Cache[inside] = g;
                return g;
            }
        }

        internal static bool IsStandard(float inside) => Same(inside, Gauge.Standard.Inside);

        internal static bool Same(float a, float b) => Math.Abs(a - b) < 0.0005f;

        /// <summary>
        /// Parses a Map.json gauge value or a car's gauge tag: a key from <see cref="All"/> ("3ft"), a number in
        /// metres (0.914), or whole or decimal millimetres with the unit ("762mm", "1067 mm"). Millimetres within
        /// the tolerance of a named gauge give that gauge's exact width.
        /// </summary>
        internal static bool TryParse(string text, out float inside)
        {
            inside = 0f;
            if (string.IsNullOrWhiteSpace(text)) return false;
            string t = text.Trim();
            foreach (Named n in All)
            {
                if (string.Equals(n.Key, t, StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(n.Label, t, StringComparison.OrdinalIgnoreCase))
                {
                    inside = n.Inside;
                    return true;
                }
            }
            bool millimetres = t.EndsWith("mm", StringComparison.OrdinalIgnoreCase);
            if (millimetres) t = t.Substring(0, t.Length - 2).TrimEnd();
            if (!float.TryParse(t, NumberStyles.Float, CultureInfo.InvariantCulture, out float metres)) return false;
            if (millimetres)
            {
                metres /= 1000f;
                foreach (Named n in All)
                    if (Same(n.Inside, metres)) metres = n.Inside;
            }
            if (metres > 0.3f && metres < 2.5f)
            {
                inside = metres;
                return true;
            }
            return false;
        }

        /// <summary>The Map.json spelling of a gauge: its key if it has a name, otherwise metres.</summary>
        internal static string Format(float inside)
        {
            foreach (Named n in All)
            {
                if (Math.Abs(n.Inside - inside) < 0.0005f) return n.Key;
            }
            return inside.ToString("0.####", CultureInfo.InvariantCulture);
        }

        /// <summary>A compact name for tight spots (placer rows): Std, Cape, Metre, else the Map.json key ("3ft", "600mm").</summary>
        internal static string ShortLabel(float inside)
        {
            foreach (Named n in All)
            {
                if (Math.Abs(n.Inside - inside) >= 0.0005f) continue;
                switch (n.Key)
                {
                    case "standard": return "Std";
                    case "3ft6in": return "Cape";
                    case "metre": return "Metre";
                    default: return n.Key;
                }
            }
            return Label(inside);
        }

        internal static string Label(float inside)
        {
            foreach (Named n in All)
            {
                if (Math.Abs(n.Inside - inside) < 0.0005f) return n.Label;
            }
            return inside.ToString("0.###", CultureInfo.InvariantCulture) + " m";
        }
    }
}
