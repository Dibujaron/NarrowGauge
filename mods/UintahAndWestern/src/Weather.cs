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
    /// So on U&amp;W the WeatherSystem gets a copy of its profile with: no fog; anchors fitted to the basin's record
    /// (mostly clear or partly cloudy, a few per cent wet: light rain, then a thunderstorm preset at the very top); and
    /// a weak pressure stretch, so storms stay rare. The original profile comes back on any other map.
    /// </summary>
    internal static class UwWeather
    {
        // noise -> preset id. The base game's: 0.125 clear, 0.325 cloudy1, 0.5 cloudy2, 0.7 overcast1, 0.9 rain.
        //
        // Fitted (2026-12-13) to the Uinta Basin's record, year round since the game has no seasons. Sources: WeatherSpark,
        // Vernal Regional Airport (clear, mostly clear or partly cloudy 76% of the time in September, the clearest month;
        // overcast or mostly cloudy 49% in February, the cloudiest; wet days (0.04 in or more) 2.2-4.8 a month; rain the
        // usual precipitation 9.4 months of the year). Roosevelt: about 7.5 in a year, cold semi-arid (BSk). Thunderstorms:
        // the July-September monsoon, short afternoon cells; Salt Lake City has about 35 thunderstorm days a year.
        // Target, a year's average: about two thirds clear or partly cloudy, a third mostly cloudy or overcast, a few per
        // cent wet, split between light rain and storms. Simulated with the game's noise, pressure curve and these
        // anchors: clear 36%, cloudy1 27%, cloudy2 19%, overcast 11%, light rain 4%, storm 3%.
        // Not modelled: the basin's winter inversions (days to weeks of low cloud and ice fog); fog is off (author).
        private static readonly (float noise, int id)[] Anchors =
        {
            (0.27f, 0),   // clear
            (0.52f, 1),   // cloudy1: partly cloudy
            (0.67f, 2),   // cloudy2: mostly cloudy, afternoon build-up
            (0.82f, 7),   // overcast1
            (0.975f, 9),  // light rain
            (1.0f, 12),   // rain-storm: a thunderstorm cell, only where the noise saturates
        };

        // The pressure field stretches the noise by up to 1 + this: below mid pressure noise * stretch, which pushes it to
        // 1.0 (the storm anchor) over a large share of the map. The base game's 0.5 gave storms ~17% of the time with our
        // first anchors (author, 2026-12-13: thunderstorming in game). At 0.05 the noise saturates ~3% of the time.
        private const float PressureAmplitude = 0.05f;

        // Every new game started in a thunderstorm (author, 2026-12-13). The field is deterministic: the noise is sampled
        // at the camera's game position plus the wind's drift since day 0, and a new game always starts at day 0, 07:00
        // (WorldStore.CreateEmptyWorld) with the camera at our Myton spawn (about 0, 0). With the game's seeds (asset
        // values: seedX 1000, seedY 2000, noiseScale 1e-4, wind 240 deg at 8 m/s) the noise there and then is 1.0, the storm
        // anchor. A different seed only shifts the field, so the year's mix is unchanged (simulated: clear 37%, partly 25%,
        // mostly cloudy 18%, overcast 12%, light rain 4%, storm 5% either way). At seedX 1049.5 a new game at Myton is clear
        // to 08:30, partly to mostly cloudy after, and dry for the first three hours.
        private const float SeedX = 1049.5f;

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
                _desert.seedX = SeedX;                        // a clear start at Myton (see SeedX)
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
