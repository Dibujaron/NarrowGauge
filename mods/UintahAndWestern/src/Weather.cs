using System;
using System.Collections;
using System.Reflection;
using System.Text;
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
    /// (mostly clear or partly cloudy); rain gated on low pressure, with a pressure field so large and slow that it
    /// makes dry spells of a week or two and wet spells of two or three days (see <see cref="RainGate"/>); and the rain
    /// presets' fog pulled back toward the overcast preset's, so rain doesn't shut the view in (see
    /// <see cref="RainFogRelief"/>). The original profile comes back on any other map.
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
        //
        // Still too wet in game (author, 2026-12-20, playthrough 1: "still a surprising amount of rain"). Re-simulated with
        // a port of the game's noise (Unity.Mathematics cnoise, checked against the old seed's storm at Myton): the raw
        // noise saturates at 1.0 over about 4.5% of the field, so the top anchor held a storm 4.5-5% of the time whatever
        // its noise value, and the overcast-to-rain blend put some rain on screen another 9%: wet about 14% of the time,
        // on every game day. Now rain needs low pressure too (RainGate) and the rain band is narrower. Simulated over a
        // game year at four points on the map: clear 38%, partly cloudy 24%, mostly cloudy 17%, overcast 19%, light
        // rain 0.9%, thunderstorm 0.7%; rain on about one day in five, in wet spells of two or three days with one to
        // three hours of showers a day (cells of about ten minutes); a week or two dry between. A new game at Myton is
        // dry for its first twelve days. Not modelled: the basin's winter inversions; fog is off (author).
        private static readonly (float noise, int id)[] Anchors =
        {
            (0.27f, 0),   // clear
            (0.52f, 1),   // cloudy1: partly cloudy
            (0.67f, 2),   // cloudy2: mostly cloudy, afternoon build-up
            (0.82f, 7),   // overcast1: the most fair weather can reach (RainGate)
            (0.95f, 9),   // light rain
            (1.0f, 12),   // rain-storm: a thunderstorm cell, only where the noise saturates under deep low pressure
        };

        // The pressure field stretches the noise by up to 1 + this: below mid pressure noise * stretch, which pushes it to
        // 1.0 (the storm anchor) over a large share of the map. The base game's 0.5 gave storms ~17% of the time with our
        // first anchors (author, 2026-12-13: thunderstorming in game). Kept small; RainGate does the work now.
        private const float PressureAmplitude = 0.05f;

        // Scale of the pressure noise. The base game's 4e-5 gives cells a few tens of km across that pass a point in an
        // hour or two, so a pressure gate alone still let rain fall on nearly every game day. At 5e-7 the cells are
        // continental: with the 8 m/s drift the pressure at a point changes over days, and the whole map shares a spell.
        private const float PressureNoiseScale = 5e-7f;

        /// <summary>
        /// Rain only in low pressure (2026-12-20): the effective noise is capped at the overcast anchor while the curved
        /// pressure is above <see cref="GateOpen"/>, and the cap rises to 1.0 as it falls to <see cref="GateFull"/>.
        /// High fair-weather overcast stays dry (virga, in the basin), and showers come in spells.
        /// </summary>
        internal static class RainGate
        {
            internal const float FairCap = 0.82f;    // the overcast anchor
            internal const float GateOpen = 0.05f;   // curved pressure where rain becomes possible
            internal const float GateFull = 0.005f;  // and where a full storm can form

            internal static float Cap(float curvedPressure)
            {
                float t = Mathf.InverseLerp(GateOpen, GateFull, curvedPressure);
                return Mathf.Lerp(FairCap, 1f, t * t * (3f - 2f * t));
            }
        }

        /// <summary>
        /// The rain presets carry heavy fog: rain read as mist, "hard to see" (author, 2026-12-20, playthrough 1). While a
        /// rain preset shows, its fog is pulled this far toward the overcast preset's fog (an overlay with the game's own
        /// WeatherBlend.ApplyFogOverlay, weighted by the rain's share of the blend). Rain particles, clouds, light and sound
        /// are untouched. 0 is the game's rain fog, 1 is overcast fog with rain falling through it.
        /// </summary>
        internal const float RainFogRelief = 0.8f;
        internal const int FogReliefPresetId = 7;   // overcast1

        internal static bool IsRainId(int id) => id == 5 || (id >= 9 && id <= 12);

        // Every new game started in a thunderstorm (author, 2026-12-13). The field is deterministic: the noise is sampled
        // at the camera's game position plus the wind's drift since day 0, and a new game always starts at day 0, 07:00
        // (WorldStore.CreateEmptyWorld) with the camera at our Myton spawn (about 0, 0). With the game's seeds (asset
        // values: seedX 1000, seedY 2000, noiseScale 1e-4, wind 240 deg at 8 m/s) the noise there and then is 1.0, the storm
        // anchor. A different seed only shifts the field, so the year's mix is unchanged. At seedX 1049.5 a new game at
        // Myton is clear to 08:30, partly to mostly cloudy after. With the rain gate (2026-12-20) it stays the same: the
        // pressure at Myton is high then, so the first rain there comes on day 13.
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
                _desert.pressureNoiseScale = PressureNoiseScale; // slow, map-wide wet and dry spells (RainGate)
                _desert.windDirectionDegrees = 240f;          // prevailing west-south-westerly, as the base game's SW
                _desert.seedX = SeedX;                        // a clear start at Myton (see SeedX)
                ProfileRef(system) = _desert;
                Loader.Log("Weather: high-desert profile (no fog, mostly clear, rain in low-pressure spells, lighter rain fog)");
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

    /// <summary>
    /// The rain gate (<see cref="UwWeather.RainGate"/>) on the effective noise. ApplyPressure feeds everything that reads
    /// the weather (the blend, the reported id, the forecast, the debug widget), so they all agree.
    /// </summary>
    [HarmonyPatch(typeof(WeatherProfile), nameof(WeatherProfile.ApplyPressure))]
    internal static class WeatherRainGatePatch
    {
        private static void Postfix(WeatherProfile __instance, ref float curvedPressure, ref float __result)
        {
            if (UwWeather.IsDesert(__instance)) __result = Mathf.Min(__result, UwWeather.RainGate.Cap(curvedPressure));
        }
    }

    /// <summary>
    /// Lighter fog in the rain (<see cref="UwWeather.RainFogRelief"/>). Runs after the game's blend (and any /weather
    /// override) each frame. Enviro's types aren't referenced by this project, so they are reached by reflection.
    /// </summary>
    [HarmonyPatch(typeof(WeatherSystem), "ApplyBlend")]
    internal static class WeatherRainFogPatch
    {
        private static readonly MethodInfo FogOverlay = AccessTools.Method(typeof(WeatherBlend), nameof(WeatherBlend.ApplyFogOverlay));
        private static object _enviro, _relief;
        private static bool _loggedError, _loggedFog;

        private static void Postfix(WeatherSystem __instance, object enviro)
        {
            try
            {
                if (enviro == null || FogOverlay == null || !UwWeather.IsDesert(__instance.Profile)) return;
                WeatherSystem.BlendDebugState b = __instance.BlendDebug;
                float share = (UwWeather.IsRainId(b.LowId) ? 1f - b.T : 0f) + (UwWeather.IsRainId(b.HighId) ? b.T : 0f);
                if (b.OverrideWeight > 0f && b.OverrideId >= 0)
                    share = Mathf.Lerp(share, UwWeather.IsRainId(b.OverrideId) ? 1f : 0f, b.OverrideWeight);
                if (share <= 0f) return;
                if (!ReferenceEquals(enviro, _enviro)) { _enviro = enviro; _relief = Preset(enviro, UwWeather.FogReliefPresetId); }
                if (_relief == null) return;
                FogOverlay.Invoke(null, new object[] { enviro, _relief, share * UwWeather.RainFogRelief });
            }
            catch (Exception ex)
            {
                if (!_loggedError) { _loggedError = true; Loader.LogError($"Weather rain fog failed: {ex}"); }
            }
        }

        private static object Member(object o, string name)
        {
            if (o == null) return null;
            Traverse t = Traverse.Create(o);
            Traverse f = t.Field(name);
            return f.FieldExists() ? f.GetValue() : t.Property(name).GetValue();
        }

        // enviro.Weather.Settings.weatherTypes[id]; logs the presets' fog once, for tuning.
        private static object Preset(object enviro, int id)
        {
            if (!(Member(Member(Member(enviro, "Weather"), "Settings"), "weatherTypes") is IList types) || id >= types.Count) return null;
            if (!_loggedFog)
            {
                _loggedFog = true;
                var sb = new StringBuilder("Weather: preset fog (density, density2, unity density, unity end, extinction):");
                foreach (int i in new[] { 0, 2, 7, 9, 10, 12 })
                {
                    if (i >= types.Count) continue;
                    object fog = Member(types[i], "fogOverride");
                    sb.Append($" {i} {Member(fog, "fogDensity")}/{Member(fog, "fogDensity2")}/{Member(fog, "unityFogDensity")}/{Member(fog, "unityFogEndDistance")}/{Member(fog, "extinction")};");
                }
                Loader.Log(sb.ToString());
            }
            return types[id];
        }
    }

    [HarmonyPatch(typeof(WeatherSystem), "Awake")]
    internal static class WeatherAwakePatch
    {
        private static void Prefix(WeatherSystem __instance) => UwWeather.Apply(__instance);
    }
}
