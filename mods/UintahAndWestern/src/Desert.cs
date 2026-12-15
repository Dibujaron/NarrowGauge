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
            public List<DetailRule> Computed;       // computed layers by name: "band" only (e.g. crop_field)
            public List<(int code, int slice, int donor)> Crops = new List<(int, int, int)>();   // crop ground layers
            public Dictionary<int, Color> TintMul = new Dictionary<int, Color>();               // multiplies the stock tint
            public bool StockVegetation;            // "vegetation": "stock" turns off all vegetation changes
        }

        internal sealed class DetailRule
        {
            public string Match;                    // substring of the prefab name
            public Color? Tint;                     // multiplies the material base colour
            public float Scale = 1f;                // multiplies min/max width and height
            public float? Width;                    // trees: width multiplier (default: Scale)
            public int? Band;                       // altitude band (1-6) to use on our map instead of the plant's own
            public float[] Alt;                     // [from, to] m world height: a smoothstep from 0 at 'from' to 1 at 'to', in place of the band
            internal int? EffectiveBand => Alt != null && Alt.Length == 2 ? AltRamp.Code(Alt[0], Alt[1]) : Band;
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
            if (o["computed"] is JArray cs) c.Computed = ParseRules(cs);
            if (o["cropGround"] is JArray cg)
                foreach (var k in cg.OfType<JObject>())
                    c.Crops.Add(((int?)k["code"] ?? 70, (int?)k["slice"] ?? -1, (int?)k["donor"] ?? -1));
            if (o["tintMul"] is JObject tm)
                foreach (var p in tm.Properties()) c.TintMul[int.Parse(p.Name)] = ToColor(p.Value);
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
                Alt = d["alt"] is JArray al ? al.Select(x => (float)x).ToArray() : null,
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
            string tints = string.Join(";", cfg.Tints.OrderBy(k => k.Key).Select(k => $"{k.Key}={k.Value}"))
                + "|" + string.Join(";", cfg.TintMul.OrderBy(k => k.Key).Select(k => $"{k.Key}*{k.Value}"));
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

        private static bool _stockTintsLogged;

        private static Texture2D BuildProps(Texture2D src, Color[] px, Config cfg)
        {
            int w = src.width, h = src.height;
            var outPx = (Color[])px.Clone();
            for (int y = 0; y < h; y++)
                for (int s = 0; s < cfg.SliceMap.Length && s < w; s++)
                    outPx[y * w + s] = px[y * w + cfg.SliceMap[s]];
            if (!_stockTintsLogged)
            {
                _stockTintsLogged = true;
                Loader.Log("Stock ground tints (row 1): " + string.Join("; ", Enumerable.Range(0, Math.Min(8, w)).Select(i => $"{i}={px[w + i]}")));
            }
            foreach (var kv in cfg.TintMul)
                if (kv.Key >= 0 && kv.Key < w)
                {
                    Color c = outPx[w + kv.Key];      // the remapped stock tint, scaled
                    outPx[w + kv.Key] = new Color(c.r * kv.Value.r, c.g * kv.Value.g, c.b * kv.Value.b, c.a);
                }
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
        private static void Prefix(MapManager __instance, ref Material material)
        {
            if (Desert.Active) material = Desert.For(material);
            DesertVegetationPatch.RebandComputed(__instance.profile);
            CropGround.Apply(__instance);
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

        /// <summary>
        /// Computed layers (crop_field, shrub_zone...) are evaluated per tile before the vegetation
        /// hook runs, so this is applied at terrain setup as well. crop_field carries an Altitude
        /// Band of 3 (lowland) and is zero at our altitude, which kept every crop plant off the fields.
        /// </summary>
        internal static void RebandComputed(MapProfile profile)
        {
            try
            {
                if (profile == null) return;
                var cfg = Desert.Settings;
                bool active = Desert.Active && !cfg.StockVegetation;
                int n = 0;
                foreach (var c in profile.computedLayers)
                {
                    var rule = active && cfg.Computed != null
                        ? cfg.Computed.FirstOrDefault(r => r.Match != null && string.Equals(r.Match, c.name, StringComparison.OrdinalIgnoreCase))
                        : null;
                    n += Reband(c.graph, rule?.EffectiveBand);
                }
                if (n > 0 && !_computedLogged) { _computedLogged = true; Loader.Log($"Altitude band overridden on {n} computed layer graph(s)"); }
            }
            catch (Exception ex) { Loader.LogError("Computed layer band failed. " + ex.Message); }
        }

        private static bool _computedLogged;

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
                RebandComputed(__instance);
                int rebanded = 0;
                for (int i = 0; i < __instance.trees.Count; i++)
                    rebanded += Reband(__instance.trees[i].densityGraph, active && cfg.Trees != null ? Desert.RuleFor(__instance.trees[i].prefab, cfg.Trees)?.EffectiveBand : null);
                for (int i = 0; i < __instance.details.Count; i++)
                    rebanded += Reband(__instance.details[i].densityGraph, active ? Desert.RuleFor(__instance.details[i].prefab, cfg.Details)?.EffectiveBand : null);
                if (Desert.Active && !_graphsLogged && rebanded > 0) Loader.Log($"Altitude band overridden on {rebanded} plant graph(s)");
                if (Desert.Active && !_graphsLogged)
                {
                    _graphsLogged = true;
                    Loader.Log($"Vegetation: {keptTrees}/{__instance.trees.Count} trees, {keptDetails}/{__instance.details.Count} ground cover enabled");
                    foreach (var t in __instance.trees)
                        Loader.Log($"  tree {(t.prefab ? t.prefab.name : "null")}: {Inputs(t.densityGraph)}");
                    foreach (var d in __instance.details)
                        Loader.Log($"  detail {(d.prefab ? d.prefab.name : "null")} density={d.density} maxPerCell={d.maxPerCell}: {Inputs(d.densityGraph)}");
                    foreach (var c in __instance.computedLayers)
                        Loader.Log($"  computed {c.name} ({c.resolution}): {Inputs(c.graph)}");
                    Loader.Log($"  splat: {Inputs(__instance.splatGraph)}");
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

    /// <summary>
    /// Crops land cover gets a ground layer of its own. The game's splat graph (8 layer weights,
    /// one program per layer) never samples Crops, so fields paint like any grass and our sage
    /// tint makes them read as sagebrush from a distance. On our map the graph is rewired:
    /// layer `slice` = Crops weight; the layer's own painting moves to `donor` (Max), and every
    /// other layer is scaled by (1 - Crops). desert.json then gives `slice` a green texture and
    /// tint. Restored on other maps. Layers 4 and 5 show the same dirt on our map, so 5 is free.
    /// </summary>
    internal static class CropGround
    {
        private static DensityGraph _graph;
        private static List<DensityNode> _origNodes;
        private static List<DensityEdge> _origEdges;
        private static string _applied = "";
        private static bool _described;

        internal static void Apply(MapManager mm)
        {
            try
            {
                var g = mm?.profile?.splatGraph;
                if (g == null) return;
                var cfg = Desert.Settings;
                var crops = cfg.Crops.Where(k => k.slice >= 0 && k.slice < 8).ToList();
                bool on = Desert.Active && !cfg.StockVegetation && crops.Count > 0;
                string want = on ? string.Join(";", crops.Select(k => $"{k.code}:{k.slice}<{k.donor}")) : "";
                if (g == _graph && want == _applied) return;

                if (_graph != null) { _graph.nodes = new List<DensityNode>(_origNodes); _graph.edges = new List<DensityEdge>(_origEdges); }
                if (g != _graph) { _origNodes = new List<DensityNode>(g.nodes); _origEdges = new List<DensityEdge>(g.edges); _graph = g; }
                if (!_described && Desert.Active) { _described = true; Describe(g); }

                if (on) Rewire(g, crops);
                _applied = want;
                var tb = Traverse.Create(mm).Property("TerrainBuilder").GetValue();
                tb?.GetType().GetMethod("ClearGraphCaches")?.Invoke(tb, null);
                Loader.Log(on ? "Crop ground: " + string.Join("; ", crops.Select(k => $"layer {k.slice} = biome {k.code}, its own painting moved to layer {k.donor}"))
                              : "Crop ground: stock splat graph");
            }
            catch (Exception ex) { Loader.LogError("Crop ground failed; stock ground. " + ex); }
        }

        private static void Rewire(DensityGraph g, List<(int code, int slice, int donor)> crops)
        {
            var output = g.FindSplatOutputNode();
            if (output == null) throw new InvalidOperationException("no splat output");
            var src = new (string node, int port, float def)[8];
            for (int i = 0; i < 8; i++)
            {
                var e = g.FindEdgeToInput(output.id, i);
                src[i] = e != null ? (e.outputNodeId, e.outputPortIndex, 0f) : (null, 0, output.GetInputDefault(i));
            }
            void Feed((string node, int port, float def) s, DensityNode n, int port)
            {
                if (s.node != null) g.Connect(s.node, s.port, n.id, port); else n.SetInputDefault(port, s.def);
            }
            // any crop: the max of the crop weights; every other layer gives way under it
            DensityNode any = null;
            var slices = new HashSet<int>();
            foreach (var k in crops)
            {
                var w = g.AddNode<SampleBiomeWeightNode>(); w.code = k.code;
                g.Connect(w.id, 0, output.id, k.slice);
                slices.Add(k.slice);
                if (any == null) any = w;
                else { var m = g.AddNode<MaxNode>(); g.Connect(any.id, 0, m.id, 0); g.Connect(w.id, 0, m.id, 1); any = m; }
            }
            var inv = g.AddNode<InvertNode>(); g.Connect(any.id, 0, inv.id, 0);
            for (int i = 0; i < 8; i++)
            {
                if (slices.Contains(i)) continue;
                var given = crops.Where(k => k.donor == i).Select(k => src[k.slice]).ToList();
                DensityNode value = null;
                foreach (var gs in given)
                {
                    var max = g.AddNode<MaxNode>();
                    if (value == null) Feed(src[i], max, 0); else g.Connect(value.id, 0, max.id, 0);
                    Feed(gs, max, 1);
                    value = max;
                }
                if (value == null && src[i].node == null && src[i].def == 0f) continue;
                var mul = g.AddNode<MultiplyNode>();
                if (value != null) g.Connect(value.id, 0, mul.id, 0); else Feed(src[i], mul, 0);
                g.Connect(inv.id, 0, mul.id, 1);
                g.Connect(mul.id, 0, output.id, i);
            }
        }

        /// <summary>Logs each splat layer's expression once (diagnostic).</summary>
        private static void Describe(DensityGraph g)
        {
            var output = g.FindSplatOutputNode();
            if (output == null) return;
            string Expr(string id, int depth)
            {
                var n = g.FindNode(id);
                if (n == null) return "?";
                string title = n is SubgraphNode sg && sg.arguments.Count > 0
                    ? $"{n.Title}({string.Join(" ", sg.arguments.Select(a => $"{a.name}={a.value}"))})" : n.Title;
                if (n.InputCount == 0 || depth > 12) return title;
                var parts = new List<string>();
                for (int i = 0; i < n.InputCount; i++)
                {
                    var e = g.FindEdgeToInput(n.id, i);
                    parts.Add(e != null ? Expr(e.outputNodeId, depth + 1) : n.GetInputDefault(i).ToString("0.###"));
                }
                return $"{title}({string.Join(", ", parts)})";
            }
            for (int i = 0; i < 8; i++)
            {
                var e = g.FindEdgeToInput(output.id, i);
                Loader.Log($"  splat layer {i} {output.GetInputName(i)}: {(e != null ? Expr(e.outputNodeId, 0) : output.GetInputDefault(i).ToString("0.###"))}");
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


namespace UintahAndWestern
{
    /// Altitude ranges for plants on our map (desert.json rule "alt": [from, to], logging session 2026-12-14). The game's
    /// Altitude Band is a smoothstep of world height over fixed Smokies bands (540-940 m); all of our map lies above
    /// 940 m, so no band can tell the valleys from the montane forest. A rule's range is registered here under a band code
    /// of 100 and up, which Reband writes into the plant's Altitude Band subgraph; the patch on
    /// DensitySubgraphLibrary.EmitAltBand compiles that code as smoothstep(from, to) of world height (from < to: grows
    /// above, from > to: grows below), keeping the subgraph's 'floor'. Other codes compile as the game's.
    internal static class AltRamp
    {
        internal const int First = 100;
        private static readonly List<(float from, float to)> _ranges = new List<(float, float)>();

        internal static int Code(float from, float to)
        {
            int i = _ranges.IndexOf((from, to));
            if (i < 0) { _ranges.Add((from, to)); i = _ranges.Count - 1; }
            return First + i;
        }

        internal static bool TryGet(int code, out (float from, float to) r)
        {
            int i = code - First;
            if (i >= 0 && i < _ranges.Count) { r = _ranges[i]; return true; }
            r = default; return false;
        }
    }

    [HarmonyPatch(typeof(Map.Runtime.Density.DensitySubgraphLibrary), "EmitAltBand")]
    internal static class AltRampPatch
    {
        private static bool Prefix(Map.Runtime.Density.DensityProgram p, in Map.Runtime.Density.SubgraphArgs args)
        {
            int code = UnityEngine.Mathf.RoundToInt(args.GetFloat("band", 0f));
            if (code < AltRamp.First || !AltRamp.TryGet(code, out var r)) return true;
            p.Emit(Map.Runtime.Density.DensityInstruction.SampleHeight());
            p.Emit(Map.Runtime.Density.DensityInstruction.Smoothstep(r.from, r.to));
            float floor = args.GetFloat("floor", 0f);
            if (floor > 0f)
            {
                p.Emit(Map.Runtime.Density.DensityInstruction.PushConst(floor));
                p.Emit(Map.Runtime.Density.DensityInstruction.Max());
            }
            return false;
        }
    }
}
