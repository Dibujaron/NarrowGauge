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
    /// texture gets dark glass instead: no base map, a dark blue-grey colour, no metallic map, smooth. Only materials
    /// with that fault are touched, so a fixed release of the pack is left alone. The fix is a repair of a broken asset,
    /// not a U&W look, so it applies on every map while the mod is enabled.
    /// </summary>
    [HarmonyPatch(typeof(PropInstance), "DidLoadModel")]
    internal static class TerrahWindowsPatch
    {
        private const string Prefix = "rtm.mow.terrahs-city-structures/";
        private static readonly Color Glass = new Color(0.10f, 0.12f, 0.15f, 1f);
        private static readonly HashSet<Material> Done = new HashSet<Material>();
        private static bool _logged;

        private static void Postfix(PropInstance __instance)
        {
            try
            {
                if (__instance == null || __instance.identifier == null || !__instance.identifier.StartsWith(Prefix, StringComparison.Ordinal)) return;
                foreach (var r in __instance.GetComponentsInChildren<Renderer>(true))
                    foreach (var m in r.sharedMaterials)
                        if (m && !Done.Contains(m) && Fix(m)) Done.Add(m);
            }
            catch (Exception ex) { Loader.LogError($"Terrah windows: {ex.Message}"); }
        }

        private static bool Fix(Material m)
        {
            if (!m.name.StartsWith("window", StringComparison.OrdinalIgnoreCase)) return false;
            string baseProp = m.HasProperty("_BaseMap") ? "_BaseMap" : m.HasProperty("_MainTex") ? "_MainTex" : null;
            Texture t = baseProp != null ? m.GetTexture(baseProp) : null;
            if (t == null || t.name.IndexOf("SpecGlossMap", StringComparison.OrdinalIgnoreCase) < 0) return false;
            m.SetTexture(baseProp, null);
            if (m.HasProperty("_MainTex")) m.SetTexture("_MainTex", null);
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", Glass);
            if (m.HasProperty("_Color")) m.SetColor("_Color", Glass);
            if (m.HasProperty("_MetallicGlossMap")) m.SetTexture("_MetallicGlossMap", null);
            if (m.HasProperty("_SpecGlossMap")) m.SetTexture("_SpecGlossMap", null);
            m.DisableKeyword("_METALLICSPECGLOSSMAP");
            if (m.HasProperty("_Metallic")) m.SetFloat("_Metallic", 0f);
            if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", 0.85f);
            if (!_logged) { _logged = true; Loader.Log($"Terrah windows: dark glass for '{m.name}' (was base map '{t.name}')"); }
            return true;
        }
    }
}
