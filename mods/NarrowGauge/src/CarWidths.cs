using System;
using System.Collections.Generic;
using System.Globalization;
using Model;

namespace NarrowGauge
{
    /// <summary>
    /// How wide each car's body is, for collisions with trains on other tracks. The game takes every body as 3 m
    /// wide (Model.Physics.CarBody.HalfWidth), so trains on tracks 3 m apart or less collide however narrow their
    /// cars are. A definition gives its real width in a tag, "width:2.1" (metres; "2.1m" and "2100mm" also work).
    /// It can't be worked out from the gauge: plenty of narrow-gauge cars are as wide as standard-gauge ones.
    /// Untagged cars keep the game's 3 m. Read with the gauge tags (<see cref="CarGauges.ScanTags"/>).
    /// </summary>
    internal static class CarWidths
    {
        internal const string TagPrefix = "width:";
        internal const float GameHalfWidth = 1.5f;
        // Wider than the game's 3 m would need the game's own first pass (3 m between centre lines) widened too.
        private const float Min = 0.5f, Max = 2f * GameHalfWidth;

        private static Dictionary<string, float> _halfWidths = new Dictionary<string, float>(StringComparer.Ordinal);

        internal static bool Any
        {
            get { CarGauges.EnsureScanned(); return _halfWidths.Count > 0; }
        }

        internal static void SetTags(Dictionary<string, float> halfWidths) => _halfWidths = halfWidths;

        internal static float HalfOf(Car car)
        {
            string id = car == null ? null : car.DefinitionInfo?.Identifier;
            return id != null && _halfWidths.TryGetValue(id, out float half) ? half : GameHalfWidth;
        }

        /// <summary>Half the width of a train's widest car.</summary>
        internal static float WidestHalf(IEnumerable<Car> cars)
        {
            float widest = 0f;
            if (cars != null)
                foreach (Car car in cars)
                {
                    widest = Math.Max(widest, HalfOf(car));
                    if (widest >= GameHalfWidth) break;
                }
            return widest > 0f ? widest : GameHalfWidth;
        }

        /// <summary>Metres ("2.1", "2.1m") or millimetres ("2100mm"), 0.5 to 3 m.</summary>
        internal static bool TryParse(string text, out float width)
        {
            width = 0f;
            if (string.IsNullOrWhiteSpace(text)) return false;
            string t = text.Trim();
            float scale = 1f;
            if (t.EndsWith("mm", StringComparison.OrdinalIgnoreCase)) { scale = 0.001f; t = t.Substring(0, t.Length - 2); }
            else if (t.EndsWith("m", StringComparison.OrdinalIgnoreCase)) t = t.Substring(0, t.Length - 1);
            if (!float.TryParse(t.Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out float value)) return false;
            value *= scale;
            if (!(value >= Min && value <= Max + 0.0005f)) return false;
            width = value;
            return true;
        }
    }
}
