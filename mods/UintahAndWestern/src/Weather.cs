using System;
using Game.Weather;
using HarmonyLib;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// High-desert weather for the Uinta Basin (beta punchlist, author 2026-12-12: "foggy rain isn't the vibe": mostly
    /// clear and dry, thunderstorms in summer, snow on the plateau in winter).
    ///
    /// What the game allows (decompile, 2026-12-12): WeatherSystem drifts a noise field over the map with the wind and
    /// maps it to Enviro presets through its WeatherProfile (a ScriptableObject): severity anchors (noise -> preset id,
    /// blended between), a morning fog window, and a pressure field that pushes the noise toward the extremes. Preset ids
    /// (TimeWeather.WeatherIdLookup): 0 clear, 1-3 cloudy, 7-8 overcast, 4 fog, 5 rain, 9-12 rain light/medium/spray/storm.
    /// There are no seasons and no snow preset (snow is only an Enviro blend value), so winter snow is out of reach.
    ///
    /// So on U&amp;W the WeatherSystem gets a copy of its profile with: no fog; the anchors moved up the noise range, so
    /// clear and light cloud cover most of it; and rain only as the storm preset at the top end: short, local storms
    /// drifting through rather than days of drizzle. The original profile comes back on any other map.
    /// </summary>
    internal static class UwWeather
    {
        // noise -> preset id. The base game's: 0.125 clear, 0.325 cloudy1, 0.5 cloudy2, 0.7 overcast1, 0.9 rain.
        private static readonly (float noise, int id)[] Anchors =
        {
            (0.45f, 0),   // clear up to here
            (0.70f, 1),   // cloudy1
            (0.85f, 2),   // cloudy2: afternoon build-up
            (0.94f, 7),   // overcast1
            (0.995f, 12), // rain-storm: a thunderstorm cell
        };

        // The pressure field stretches the noise by up to 1 + this: below mid pressure noise * stretch, so low pressure
        // pushes it up to 1.0 (the storm anchor) over a large share of the map. The base game's 0.5 gave storms ~17% of
        // the time with the first anchors (2026-12-13, author: thunderstorming in game; simulated with the game's noise
        // and pressure curve). 0.1 with the anchors above: ~60% clear, ~24% cloudy1, ~8% cloudy2, ~3% overcast, ~5% storm.
        private const float PressureAmplitude = 0.1f;

        private static WeatherProfile _original, _desert;
        private static readonly AccessTools.FieldRef<WeatherSystem, WeatherProfile> ProfileRef =
            AccessTools.FieldRefAccess<WeatherSystem, WeatherProfile>("profile");

        internal static bool IsDesert(WeatherProfile p) => p != null && p == _desert;

        internal static void Apply(WeatherSystem system)
        {
            try
            {
                WeatherProfile current = ProfileRef(system);
                if (current == null) return;
                if (!Desert.Active)
                {
                    if (current == _desert && _original != null) ProfileRef(system) = _original;   // back to the game's
                    return;
                }
                if (current == _desert) return;
                _original = current;
                _desert = UnityEngine.Object.Instantiate(current);
                _desert.name = current.name + " (U&W high desert)";
                _desert.fogMaxWeight = 0f;                    // no morning valley fog
                var anchors = new WeatherAnchor[Anchors.Length];
                for (int i = 0; i < Anchors.Length; i++) anchors[i] = new WeatherAnchor { noise = Anchors[i].noise, weatherId = Anchors[i].id };
                _desert.severityAnchors = anchors;
                _desert.pressureAmplitude = PressureAmplitude;   // fewer pressure-driven storms
                _desert.windDirectionDegrees = 240f;          // prevailing west-south-westerly, as the base game's SW
                ProfileRef(system) = _desert;
                Loader.Log("Weather: high-desert profile (no fog, mostly clear, storms at the top end)");
            }
            catch (Exception ex) { Loader.LogError($"Weather profile failed: {ex}"); }
        }
    }

    /// <summary>
    /// The profile's own NoiseToWeatherId (the target id: forecast, and whatever reads the current weather) has the base
    /// game's thresholds built in (rain from 0.8). On our profile, use the nearest of our anchors instead.
    /// </summary>
    [HarmonyPatch(typeof(WeatherProfile), nameof(WeatherProfile.NoiseToWeatherId))]
    internal static class WeatherIdPatch
    {
        private static void Postfix(WeatherProfile __instance, float noise, ref int __result)
        {
            if (UwWeather.IsDesert(__instance)) __result = __instance.NearestAnchorId(noise);
        }
    }

    [HarmonyPatch(typeof(WeatherSystem), "Awake")]
    internal static class WeatherAwakePatch
    {
        private static void Prefix(WeatherSystem __instance) => UwWeather.Apply(__instance);
    }
}
