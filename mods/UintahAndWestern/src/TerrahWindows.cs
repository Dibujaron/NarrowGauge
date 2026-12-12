using System;
using System.Collections.Generic;
using HarmonyLib;
using Helpers;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Glass for Terrah's City Structures (RTM Asset Pack, rtm.mow.terrahs-city-structures/*). Their "window" material
    /// has its spec/gloss map (2Material.005_SpecGlossMap, solid white) in the base-colour slot as well as the
    /// metallic one, so the opaque glass renders flat white (found 2026-12-11 in the pack's Bundle with UnityPy).
    ///
    /// After a prop's model loads, any material named window* on a Terrah prop whose base map is a *SpecGlossMap
    /// texture gets dark glass instead: a dark base map and colour, and a metallic/gloss map that says non-metallic and
    /// smooth. Only materials with that fault are touched, so a fixed release of the pack is left alone. The fix is a
    /// repair of a broken asset, not a U&W look, so it applies on every map while the mod is enabled.
    ///
    /// Never change a keyword here. The pack's materials use URP Complex Lit, and the game build has only the variants
    /// they ship with: the first version turned _METALLICSPECGLOSSMAP off, Unity found no such variant and no fallback
    /// ("fallback shader 'Hidden/Universal Render Pipeline/FallbackError' not found"), and every Terrah wall on that
    /// shader went invisible (2026-12-11). Textures and colours only. As a guard, a Terrah material whose shader the
    /// build cannot run is moved to URP Lit, whose property names Complex Lit shares.
    /// </summary>
    [HarmonyPatch(typeof(PropInstance), "DidLoadModel")]
    internal static class TerrahWindowsPatch
    {
        private const string Prefix = "rtm.mow.terrahs-city-structures/";
        private static readonly Color Glass = new Color(0.10f, 0.12f, 0.15f, 1f);
        private static readonly HashSet<Material> Done = new HashSet<Material>();
        private static bool _logged, _loggedShader;
        private static Texture2D _gloss, _dark;
        private static Texture2D Solid(Color c)
        {
            var t = new Texture2D(1, 1, TextureFormat.RGBA32, false, true) { name = "U&W glass" };
            t.SetPixel(0, 0, c); t.Apply(false, true); return t;
        }

        private static void Postfix(PropInstance __instance)
        {
            try
            {
                if (__instance == null || __instance.identifier == null || !__instance.identifier.StartsWith(Prefix, StringComparison.Ordinal)) return;
                foreach (var r in __instance.GetComponentsInChildren<Renderer>(true))
                    foreach (var m in r.sharedMaterials)
                        if (m && !Done.Contains(m)) { Guard(m); Fix(m); Done.Add(m); }
            }
            catch (Exception ex) { Loader.LogError($"Terrah windows: {ex.Message}"); }
        }

        private static void Guard(Material m)
        {
            if (m.shader != null && m.shader.isSupported) return;
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) return;
            string was = m.shader != null ? m.shader.name : "(none)";
            m.shader = lit;
            if (!_loggedShader) { _loggedShader = true; Loader.Log($"Terrah: '{m.name}' moved from unsupported shader '{was}' to URP Lit"); }
        }

        private static bool Fix(Material m)
        {
            if (!m.name.StartsWith("window", StringComparison.OrdinalIgnoreCase)) return false;
            string baseProp = m.HasProperty("_BaseMap") ? "_BaseMap" : m.HasProperty("_MainTex") ? "_MainTex" : null;
            Texture t = baseProp != null ? m.GetTexture(baseProp) : null;
            if (t == null || t.name.IndexOf("SpecGlossMap", StringComparison.OrdinalIgnoreCase) < 0) return false;
            if (_dark == null) _dark = Solid(Color.white);                   // the colour comes from _BaseColor
            if (_gloss == null) _gloss = Solid(new Color(0f, 0f, 0f, 0.85f));   // R metallic 0, A smoothness 0.85
            m.SetTexture(baseProp, _dark);
            if (m.HasProperty("_MainTex")) m.SetTexture("_MainTex", _dark);
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", Glass);
            if (m.HasProperty("_Color")) m.SetColor("_Color", Glass);
            if (m.HasProperty("_MetallicGlossMap")) m.SetTexture("_MetallicGlossMap", _gloss);
            if (m.HasProperty("_SpecGlossMap")) m.SetTexture("_SpecGlossMap", _gloss);
            if (m.HasProperty("_Metallic")) m.SetFloat("_Metallic", 0f);
            if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", 0.85f);
            if (!_logged) { _logged = true; Loader.Log($"Terrah windows: dark glass for '{m.name}' (was base map '{t.name}')"); }
            return true;
        }
    }
}
