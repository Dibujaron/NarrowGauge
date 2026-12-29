using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Game.Progression;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using TMPro;
using UI.Map;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Place names on the in-game map (beta punchlist, author 2026-12-12: towns, stations, summits, canyons, sidings).
    ///
    /// In the base game they are scene objects: a world-space Canvas with a <see cref="MapLabel"/> and a TMP text child,
    /// on the Map layer. MapBuilder collects every MapLabel when it is enabled and scales each with the map's zoom
    /// (canvas scale = 4 x IconScale, 0.8 at the closest zoom to 32 at the widest). A custom map has none, so we build
    /// them from labels.json (mod folder; tools/map_labels.py writes it) when the MapBuilder is first enabled. They hang
    /// under the MapBuilder at game coordinates, the frame its own track container uses.
    /// A label with a "feature" (a map feature id) shows only while that feature is unlocked: a milestone yard's name
    /// comes onto the map when the yard is built.
    /// Sizes and colours are in labels.json, read once per game load, so they can be tuned without a rebuild.
    /// </summary>
    internal static class UwMapLabels
    {
        private static Transform _root;
        private static readonly List<(string feature, GameObject label)> _gated = new List<(string, GameObject)>();

        internal static void Ensure(MapBuilder builder)
        {
            if (!Desert.Active || builder == null) return;
            if (_root != null && _root.parent == builder.transform) return;
            try
            {
                string path = Path.Combine(Loader.Context.ModDirectory, "labels.json");
                if (!File.Exists(path)) { Loader.Log("labels.json not found: no map labels"); return; }
                JObject cfg = JObject.Parse(File.ReadAllText(path));
                var styles = new Dictionary<string, (float size, Color color)>();
                foreach (var p in (JObject)cfg["styles"])
                {
                    ColorUtility.TryParseHtmlString((string)p.Value["color"] ?? "#FFFFFF", out Color c);
                    styles[p.Key] = ((float?)p.Value["size"] ?? 10f, c);
                }
                TMP_FontAsset font = TMP_Settings.defaultFontAsset ?? Resources.FindObjectsOfTypeAll<TMP_FontAsset>().FirstOrDefault();
                int layer = LayerMask.NameToLayer("Map");
                float lift = (float?)cfg["lift"] ?? 30f;

                _gated.Clear();
                _root = new GameObject("U&W Map Labels").transform;
                _root.SetParent(builder.transform, false);
                int n = 0;
                foreach (JObject l in (JArray)cfg["labels"])
                {
                    string text = (string)l["text"];
                    var (size, color) = styles.TryGetValue((string)l["style"] ?? "", out var st) ? st : (10f, Color.white);
                    var go = new GameObject("Label " + text);
                    go.SetActive(false);                            // MapLabel.OnEnable registers it: finish it first
                    go.layer = layer;
                    go.transform.SetParent(_root, false);
                    go.transform.localPosition = new Vector3((float)l["x"], (float)l["y"] + lift, (float)l["z"]);
                    var canvas = go.AddComponent<Canvas>();
                    canvas.renderMode = RenderMode.WorldSpace;
                    ((RectTransform)go.transform).sizeDelta = new Vector2(size * 30f, size * 2f);

                    var tgo = new GameObject("Text");
                    tgo.layer = layer;
                    tgo.transform.SetParent(go.transform, false);
                    var tmp = tgo.AddComponent<TextMeshProUGUI>();
                    if (font != null) tmp.font = font;
                    tmp.text = text;
                    tmp.fontSize = size;
                    tmp.color = color;
                    tmp.alignment = TextAlignmentOptions.Center;
                    tmp.textWrappingMode = TextWrappingModes.NoWrap;
                    tmp.fontStyle = (string)l["style"] == "town" ? FontStyles.Bold : ((string)l["style"] == "feature" ? FontStyles.Italic : FontStyles.Normal);
                    var rt = (RectTransform)tgo.transform;
                    rt.sizeDelta = new Vector2(size * 30f, size * 2f);

                    var label = go.AddComponent<MapLabel>();
                    label.text = text;
                    label.alignYUp = true;                          // face up, to the map's top-down camera
                    string feature = (string)l["feature"];
                    if (string.IsNullOrEmpty(feature)) go.SetActive(true);
                    else _gated.Add((feature, go));                 // hidden until LinkFeatures finds it unlocked
                    n++;
                }
                LinkFeatures();
                Loader.Log($"Map labels: {n} added (font {(font != null ? font.name : "none")}, layer {layer})");
            }
            catch (Exception ex) { Loader.LogError($"Adding map labels failed: {ex}"); }
        }

        /// <summary>Hand the gated labels to their map features, which show and hide them from then on, and set them to
        /// the present state. Called when the labels are made and when the features are, whichever comes last.</summary>
        internal static void LinkFeatures()
        {
            foreach (var (id, label) in _gated)
            {
                if (label == null) continue;
                MapFeature f = UwProgression.FindFeature(id);
                if (f == null) continue;
                if (!f.gameObjectsEnableOnUnlock.Contains(label))
                    f.gameObjectsEnableOnUnlock = f.gameObjectsEnableOnUnlock.Where(o => o != null).Append(label).ToArray();
                label.SetActive(f.Unlocked);
            }
        }
    }

    [HarmonyPatch(typeof(MapBuilder), "OnEnable")]
    internal static class MapBuilderEnablePatch
    {
        private static void Prefix(MapBuilder __instance) => UwMapLabels.Ensure(__instance);
    }
}
