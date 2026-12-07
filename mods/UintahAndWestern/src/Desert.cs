using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using Map.Runtime;
using Map.Runtime.Density;
using Map.Runtime.Model;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

namespace UintahAndWestern
{
    /// <summary>
    /// High-desert look for the U&W map only. Nothing global is changed: the terrain material is a
    /// clone, vegetation is filtered per terrain, and ground-cover tints are restored on other maps.
    ///
    /// Ground: the "Railroader Terrain" MicroSplat material samples 8 ground textures from
    /// Texture2DArrays (_Diffuse, _NormalSAO) with per-texture settings in _PerTexProps (32x32
    /// RGBAFloat, column = texture slice, row = property; row 1 = tint). We clone the material,
    /// rebuild the arrays with slices remapped GPU-side to the game's own dirt and sand textures,
    /// remap the property columns to match, then override the tints.
    ///
    /// Settings come from desert.json in the mod folder and are re-read when the file changes.
    /// </summary>
    internal static class Desert
    {
        internal const string MapId = "dibujaron/uintah-and-western";

        internal static bool Active => Game.ActiveMapDefinition.Identifier == MapId;

        internal sealed class Config
        {
            public int[] SliceMap = { 6, 1, 4, 3, 4, 5, 6, 6 };
            public Dictionary<int, Color> Tints = new Dictionary<int, Color>();
            public List<DetailRule> Trees;          // null = no trees on our map; rules as for ground cover ("scale" = height, "width" = width)
            public List<DetailRule> Details;        // null = keep all ground cover unchanged
            public bool StockVegetation;            // "vegetation": "stock" turns off all vegetation changes
        }

        internal sealed class DetailRule
        {
            public string Match;                    // substring of the prefab name
            public Color? Tint;                     // multiplies the material base colour
            public float Scale = 1f;                // multiplies min/max width and height
            public float? Width;                    // trees: width multiplier (default: Scale)
            public int? Band;                       // altitude band (1-6) to use on our map instead of the plant's own
        }

        private static Config _config = new Config();
        private static DateTime _configStamp = DateTime.MinValue;

        internal static Config Settings
        {
            get
            {
                string path = Path.Combine(Loader.Context.ModDirectory, "desert.json");
                try
                {
                    DateTime stamp = File.Exists(path) ? File.GetLastWriteTimeUtc(path) : DateTime.MinValue;
                    if (stamp != _configStamp)
                    {
                        _configStamp = stamp;
                        _config = stamp == DateTime.MinValue ? new Config() : Parse(File.ReadAllText(path));
                        Loader.Log("Read desert.json");
                    }
                }
                catch (Exception ex)
                {
                    Loader.LogError("desert.json unreadable, keeping previous settings: " + ex.Message);
                }
                return _config;
            }
        }

        private static Config Parse(string json)
        {
            var o = JObject.Parse(json);
            var c = new Config();
            if (o["sliceMap"] is JArray sm) c.SliceMap = sm.Select(t => (int)t).ToArray();
            if (o["tints"] is JObject tints)
                foreach (var p in tints.Properties()) c.Tints[int.Parse(p.Name)] = ToColor(p.Value);
            c.Trees = o["trees"] is JArray ts ? ParseRules(ts) : null;
            if (o["details"] is JArray ds) c.Details = ParseRules(ds);
            c.StockVegetation = string.Equals((string)o["vegetation"], "stock", StringComparison.OrdinalIgnoreCase);
            return c;
        }

        private static List<DetailRule> ParseRules(JArray rules) =>
            rules.OfType<JObject>().Select(d => new DetailRule
            {
                Match = (string)d["match"],
                Tint = d["tint"] is JArray t ? ToColor(t) : (Color?)null,
                Scale = (float?)d["scale"] ?? 1f,
                Band = (int?)d["band"],
                Width = (float?)d["width"],
            }).ToList();

        private static Color ToColor(JToken t)
        {
            var a = (JArray)t;
            return new Color((float)a[0], (float)a[1], (float)a[2], a.Count > 3 ? (float)a[3] : 1f);
        }

        // ---------- ground ----------

        private static Material _source, _desert;
        private static string _builtSlices, _builtTints;
        private static Color[] _sourceProps;
        private static bool _failed;

        internal static Material For(Material source)
        {
            if (source == null || source.shader == null || source.shader.name != "Railroader Terrain") return source;
            Config cfg = Settings;
            string slices = string.Join(",", cfg.SliceMap);
            string tints = string.Join(";", cfg.Tints.OrderBy(k => k.Key).Select(k => $"{k.Key}={k.Value}"));
            if (source == _source && slices == _builtSlices && tints == _builtTints) return _failed ? source : _desert;
            try
            {
                if (source != _source || slices != _builtSlices || _desert == null)
                {
                    _desert = new Material(source) { name = source.name + " (U&W desert)" };
                    _desert.SetTexture("_Diffuse", RemapArray(source.GetTexture("_Diffuse") as Texture2DArray, cfg.SliceMap));
                    _desert.SetTexture("_NormalSAO", RemapArray(source.GetTexture("_NormalSAO") as Texture2DArray, cfg.SliceMap));
                    _sourceProps = source.GetTexture("_PerTexProps") is Texture2D p ? ReadFloatPixels(p) : null;
                }
                if (_sourceProps != null && source.GetTexture("_PerTexProps") is Texture2D props)
                    _desert.SetTexture("_PerTexProps", BuildProps(props, _sourceProps, cfg));
                _source = source; _builtSlices = slices; _builtTints = tints; _failed = false;
                Loader.Log($"Desert terrain material built: slices {slices}; tints {tints}");
                return _desert;
            }
            catch (Exception ex)
            {
                _source = source; _builtSlices = slices; _builtTints = tints; _failed = true;
                Loader.LogError("Could not build the desert terrain material; using the stock one. " + ex);
                return source;
            }
        }

        private static Texture2DArray RemapArray(Texture2DArray src, int[] map)
        {
            if (src == null) throw new InvalidOperationException("terrain material has no texture array");
            var dst = new Texture2DArray(src.width, src.height, src.depth, src.graphicsFormat, TextureCreationFlags.MipChain, src.mipmapCount)
            {
                name = src.name + " (U&W)",
                filterMode = src.filterMode,
                wrapMode = src.wrapMode,
                anisoLevel = src.anisoLevel,
                mipMapBias = src.mipMapBias,
            };
            for (int s = 0; s < src.depth; s++)
                Graphics.CopyTexture(src, s < map.Length ? map[s] : s, dst, s);
            return dst;
        }

        private static Texture2D BuildProps(Texture2D src, Color[] px, Config cfg)
        {
            int w = src.width, h = src.height;
            var outPx = (Color[])px.Clone();
            for (int y = 0; y < h; y++)
                for (int s = 0; s < cfg.SliceMap.Length && s < w; s++)
                    outPx[y * w + s] = px[y * w + cfg.SliceMap[s]];
            foreach (var kv in cfg.Tints)
                if (kv.Key >= 0 && kv.Key < w)
                {
                    Color c = outPx[w + kv.Key];      // row 1 = tint; keep its alpha
                    outPx[w + kv.Key] = new Color(kv.Value.r, kv.Value.g, kv.Value.b, c.a);
                }
            var dst = new Texture2D(w, h, TextureFormat.RGBAFloat, false, true)
            {
                name = src.name + " (U&W)",
                filterMode = src.filterMode,
                wrapMode = src.wrapMode,
            };
            dst.SetPixels(outPx);
            dst.Apply(false, false);
            return dst;
        }

        private static Color[] ReadFloatPixels(Texture2D src)
        {
            if (src.isReadable) return src.GetPixels();
            var rt = RenderTexture.GetTemporary(src.width, src.height, 0, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear);
            var prevFilter = src.filterMode;
            src.filterMode = FilterMode.Point;
            Graphics.Blit(src, rt);
            src.filterMode = prevFilter;
            var prev = RenderTexture.active;
            RenderTexture.active = rt;
            var tmp = new Texture2D(src.width, src.height, TextureFormat.RGBAFloat, false, true);
            tmp.ReadPixels(new Rect(0, 0, src.width, src.height), 0, 0);
            tmp.Apply(false, false);
            RenderTexture.active = prev;
            RenderTexture.ReleaseTemporary(rt);
            var result = tmp.GetPixels();
            UnityEngine.Object.Destroy(tmp);
            return result;
        }

        // ---------- ground cover ----------

        internal static readonly Dictionary<Material, (string prop, Color color)> TintedOriginals = new Dictionary<Material, (string, Color)>();

        internal static DetailRule RuleFor(GameObject prefab, List<DetailRule> rules)
        {
            if (rules == null) return new DetailRule();
            string name = prefab ? prefab.name : "";
            return rules.FirstOrDefault(r => r.Match != null && name.IndexOf(r.Match, StringComparison.OrdinalIgnoreCase) >= 0);
        }

        internal static void TintPrefab(GameObject prefab, Color tint)
        {
            if (!prefab) return;
            foreach (var r in prefab.GetComponentsInChildren<Renderer>(true))
                foreach (var m in r.sharedMaterials)
                {
                    if (!m || TintedOriginals.ContainsKey(m)) continue;
                    string prop = m.HasProperty("_BaseColor") ? "_BaseColor" : m.HasProperty("_Color") ? "_Color" : null;
                    if (prop == null) continue;
                    Color orig = m.GetColor(prop);
                    TintedOriginals[m] = (prop, orig);
                    m.SetColor(prop, new Color(orig.r * tint.r, orig.g * tint.g, orig.b * tint.b, orig.a));
                }
        }

        internal static void RestoreDetailTints()
        {
            foreach (var kv in TintedOriginals)
                if (kv.Key) kv.Key.SetColor(kv.Value.prop, kv.Value.color);
            TintedOriginals.Clear();
        }
    }

    [HarmonyPatch(typeof(MapManager), "PrepareTerrain")]
    internal static class DesertTerrainPatch
    {
        private static void Prefix(ref Material material)
        {
            if (Desert.Active) material = Desert.For(material);
        }
    }

    /// <summary>
    /// Vegetation on our map. Unwanted trees and ground cover are switched off by zeroing their
    /// biomeMask, which TerrainBuilder.AddTrees checks before planting; the prototype lists stay
    /// intact so they keep matching the shared GPU Instancer prototypes (removing entries from the
    /// per-terrain lists made all vegetation disappear). Masks are restored on other maps.
    /// </summary>
    [HarmonyPatch(typeof(MapProfile), nameof(MapProfile.ApplyTreeDetailPrototypes))]
    internal static class DesertVegetationPatch
    {
        private static bool _logged, _graphsLogged;
        private static uint[] _treeMasks, _detailMasks;

        private static string Inputs(DensityGraph g)
        {
            if (g == null) return "(no graph)";
            return g.name + " [" + string.Join(", ", g.nodes.Where(n => n is SampleBiomeWeightNode || n is SampleBiomeChannelNode || n is SubgraphNode
                || n is SampleSplatNode || n is SampleMaskNode || n is SampleComputedNode || n is SampleSlopeNode || n is SampleHeightNode)
                .Select(n => n is SubgraphNode sg && sg.arguments.Count > 0
                    ? $"{n.Title}({string.Join(" ", sg.arguments.Select(a => $"{a.name}={a.value}"))})"
                    : n.Title)) + "]";
        }

        // Every stock plant's density graph has an "Altitude Band" subgraph (argument "band", 1-6)
        // tuned for the Smokies; at our 1,530-1,610 m only band 4-6 plants grow. A rule's "band"
        // swaps the argument on our map (poplars as cottonwoods, willows along the river); the
        // original is restored on other maps. Graphs compile per tile after this hook
        // (TerrainBuilder.AddTrees), so the change takes effect on the next tile build.
        private static readonly Dictionary<SubgraphNode, float> _bandOriginals = new Dictionary<SubgraphNode, float>();

        private static int Reband(DensityGraph g, int? band)
        {
            if (g == null) return 0;
            int changed = 0;
            foreach (var sg in g.nodes.OfType<SubgraphNode>())
            {
                int k = sg.arguments.FindIndex(a => a.name == "band");
                if (k < 0 || !sg.Title.Contains("Altitude")) continue;
                var key = sg;
                if (!_bandOriginals.ContainsKey(key)) _bandOriginals[key] = sg.arguments[k].value;
                float want = band ?? _bandOriginals[key];
                if (sg.arguments[k].value != want)
                {
                    var arg = sg.arguments[k]; arg.value = want; sg.arguments[k] = arg;
                }
                if (band.HasValue) changed++;
            }
            return changed;
        }

        private static void Prefix(MapProfile __instance)
        {
            if (!_logged)
            {
                _logged = true;
                Loader.Log("Profile trees: " + string.Join("; ", __instance.trees.Select(t => $"{(t.prefab ? t.prefab.name : "null")} band={t.prominenceBand}")));
                Loader.Log("Profile details: " + string.Join("; ", __instance.details.Select(d => $"{(d.prefab ? d.prefab.name : "null")} band={d.prominenceBand}")));
            }
            try
            {
                if (_treeMasks == null)
                {
                    _treeMasks = __instance.trees.Select(t => t.biomeMask).ToArray();
                    _detailMasks = __instance.details.Select(d => d.biomeMask).ToArray();
                }
                var cfg = Desert.Settings;
                bool active = Desert.Active && !cfg.StockVegetation;
                int keptTrees = 0, keptDetails = 0;
                for (int i = 0; i < __instance.trees.Count && i < _treeMasks.Length; i++)
                {
                    bool keep = !active || (cfg.Trees != null && Desert.RuleFor(__instance.trees[i].prefab, cfg.Trees) != null);
                    __instance.trees[i].biomeMask = keep ? _treeMasks[i] : 0u;
                    if (keep) keptTrees++;
                }
                for (int i = 0; i < __instance.details.Count && i < _detailMasks.Length; i++)
                {
                    bool keep = !active || Desert.RuleFor(__instance.details[i].prefab, cfg.Details) != null;
                    __instance.details[i].biomeMask = keep ? _detailMasks[i] : 0u;
                    if (keep) keptDetails++;
                }
                int rebanded = 0;
                for (int i = 0; i < __instance.trees.Count; i++)
                    rebanded += Reband(__instance.trees[i].densityGraph, active && cfg.Trees != null ? Desert.RuleFor(__instance.trees[i].prefab, cfg.Trees)?.Band : null);
                for (int i = 0; i < __instance.details.Count; i++)
                    rebanded += Reband(__instance.details[i].densityGraph, active ? Desert.RuleFor(__instance.details[i].prefab, cfg.Details)?.Band : null);
                if (Desert.Active && !_graphsLogged && rebanded > 0) Loader.Log($"Altitude band overridden on {rebanded} plant graph(s)");
                if (Desert.Active && !_graphsLogged)
                {
                    _graphsLogged = true;
                    Loader.Log($"Vegetation: {keptTrees}/{__instance.trees.Count} trees, {keptDetails}/{__instance.details.Count} ground cover enabled");
                    foreach (var t in __instance.trees)
                        Loader.Log($"  tree {(t.prefab ? t.prefab.name : "null")}: {Inputs(t.densityGraph)}");
                    foreach (var d in __instance.details)
                        Loader.Log($"  detail {(d.prefab ? d.prefab.name : "null")} density={d.density} maxPerCell={d.maxPerCell}: {Inputs(d.densityGraph)}");
                }
            }
            catch (Exception ex)
            {
                Loader.LogError("Vegetation filter failed; leaving stock vegetation. " + ex.Message);
            }
        }

        private static void Postfix(MapProfile __instance, TerrainData terrainData, MapProfile.PrototypeMapping __result)
        {
            try
            {
                Desert.RestoreDetailTints();
                var cfg = Desert.Settings;
                if (!Desert.Active || cfg.StockVegetation) return;
                var protos = terrainData.detailPrototypes;
                for (int i = 0; i < __result.DetailIndices.Length && i < protos.Length; i++)
                {
                    var detail = __instance.details[__result.DetailIndices[i]];
                    var rule = Desert.RuleFor(detail.prefab, cfg.Details);
                    if (rule == null) continue;
                    protos[i].minWidth *= rule.Scale; protos[i].maxWidth *= rule.Scale;
                    protos[i].minHeight *= rule.Scale; protos[i].maxHeight *= rule.Scale;
                    if (rule.Tint.HasValue) Desert.TintPrefab(detail.prefab, rule.Tint.Value);
                }
                terrainData.detailPrototypes = protos;
                if (cfg.Trees != null)
                    for (int i = 0; i < __result.TreeIndices.Length; i++)
                    {
                        var tree = __instance.trees[__result.TreeIndices[i]];
                        var rule = Desert.RuleFor(tree.prefab, cfg.Trees);
                        if (rule?.Tint != null) Desert.TintPrefab(tree.prefab, rule.Tint.Value);
                    }
            }
            catch (Exception ex)
            {
                Loader.LogError("Vegetation size/tint failed. " + ex.Message);
            }
        }
    }

    /// <summary>Diagnostic: per-tile vegetation actually planted on our map.</summary>
    [HarmonyPatch(typeof(MapTerrain), "ApplyVegetationToGPUI")]
    internal static class VegetationStatsPatch
    {
        private static int _logged;

        // Arrays already resized: the game may hand the same array over more than once.
        private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<TreeInstance[], object> _sized =
            new System.Runtime.CompilerServices.ConditionalWeakTable<TreeInstance[], object>();

        private static void Prefix(MapTerrain __instance)
        {
            if (Desert.Active) SizeTrees(__instance);
            if (!Desert.Active || _logged >= 200) return;
            _logged++;
            var trees = Traverse.Create(__instance).Field("TreeInstances").GetValue<TreeInstance[]>();
            var details = Traverse.Create(__instance).Field("DetailSource").GetValue();
            Loader.Log($"Tile {__instance.TilePosition}: {trees?.Length ?? -1} trees planted, ground cover {(details != null ? "generated" : "none")}");
        }

        /// <summary>Tree rules' "scale" (height) and "width" applied to the planted instances.</summary>
        private static void SizeTrees(MapTerrain tile)
        {
            try
            {
                var cfg = Desert.Settings;
                if (cfg.Trees == null || cfg.StockVegetation) return;
                var trees = Traverse.Create(tile).Field("TreeInstances").GetValue<TreeInstance[]>();
                if (trees == null || trees.Length == 0 || _sized.TryGetValue(trees, out _)) return;
                _sized.Add(trees, null);
                var protos = tile.GetComponent<Terrain>()?.terrainData?.treePrototypes;
                if (protos == null) return;
                var rules = protos.Select(p => Desert.RuleFor(p.prefab, cfg.Trees)).ToArray();
                for (int i = 0; i < trees.Length; i++)
                {
                    int k = trees[i].prototypeIndex;
                    var r = k >= 0 && k < rules.Length ? rules[k] : null;
                    if (r == null || (r.Scale == 1f && r.Width == null)) continue;
                    trees[i].heightScale *= r.Scale;
                    trees[i].widthScale *= r.Width ?? r.Scale;
                }
            }
            catch (Exception ex) { Loader.LogError("Tree sizing failed: " + ex.Message); }
        }
    }
}
