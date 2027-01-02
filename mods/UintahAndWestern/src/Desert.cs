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
            public List<GroundLayer> Crops = new List<GroundLayer>();   // ground layers by land cover ("cropGround" + "groundLayers")
            public List<ClearArea> Clear = new List<ClearArea>();      // no ground cover here ("clearCover")
            public Dictionary<int, Color> TintMul = new Dictionary<int, Color>();               // multiplies the stock tint
            public bool StockVegetation;            // "vegetation": "stock" turns off all vegetation changes
            public float[] ForestGaps;              // [scale m, edge]: shared openings in the forest (rules with "forest": true)
            public float[] ForestThin;              // [scale m, edge, floor]: thick and thin woods (rules with "forest": true)
            public Dictionary<int, Regions.Where> LayerScale = new Dictionary<int, Regions.Where>();   // "layerScale": a stock layer's share by region
            public Dictionary<string, string> OwnTrees = new Dictionary<string, string>();   // "ownTrees": stock prefab to ours (src/OwnTrees.cs)
            public Cliffs.Settings Cliffs;          // "cliffs" (src/Cliffs.cs); absent: none
            public float[] WindStunt;               // [from, to, factor]: trees shorter by wind exposure
            public float[] TreeJitter;              // [min, max]: per-tree size factor, so no two stands are one height
            public List<YoungTrees> Young = new List<YoungTrees>();   // "youngTrees": towns whose planted trees are still small
        }

        /// <summary>Ground kept free of ground cover: within 'half' m of the line a-b (a platform's deck).</summary>
        internal sealed class ClearArea
        {
            public string Name;
            public Vector2 A, B;
            public float Half;
        }

        /// <summary>A splat layer painted by land cover: a biome code (crops) or a channel ramp (forest floor).</summary>
        internal sealed class GroundLayer
        {
            public int Code = 70;
            public int Slice = -1, Donor = -1;
            public Map.Runtime.Biome.BiomeWeightChannel? Channel;   // weight from a channel (Trees) instead of one code
            public float[] Ramp;                    // [lo, hi]: smoothstep on the weight
            public string Flow = "draws";          // the land pattern a patch follows: draws (downhill, hollows) or ledges (contours, crests)
            public float[] Patch;                   // [scale m, share, floor]: thinned to 'floor' over about 'share' of the ground (noise)
            public Regions.Where Where;             // only where: region fields, moisture, wind (src/Regions.cs)
            public float[] Slope;                   // [from, to] smoothstep on the slope
            public float[][] Bands;                 // [[from m, to m], ...]: beds of rock, level bands by world height
            public float BedWander = 14f;           // m the beds' level wanders up and down
            public float Weight = 1f;
            public bool Gate = true;                // false: the other layers don't give way; its weight has to win (cheaper for long programs)
            public int[] Under = new int[0];        // layers that stay on top of this one (ballast, rock): they don't give way
            public int[] Over = new int[0];         // our own layers this one breaks up: they give way under it (sage and bare patches in a meadow)
            internal string Key => $"{(Channel.HasValue ? Channel.Value.ToString() : Code.ToString())}:{Slice}<{Donor}"
                + (Ramp != null ? $"~{string.Join("/", Ramp)}" : "") + (Patch != null ? $"%{string.Join("/", Patch)}{Flow}" : "") + (Under.Length > 0 ? $"^{string.Join("/", Under)}" : "")
                + (Over.Length > 0 ? $"v{string.Join("/", Over)}" : "") + (Where != null ? "@" + Where.Key : "") + (Slope != null ? $"/{string.Join("/", Slope)}" : "") + $"x{Weight}{Gate}" + (Bands != null ? "=" + string.Join(",", Bands.Select(b => $"{b[0]}-{b[1]}")) : "");
        }

        /// <summary>Woodland on shrub land: extra density for a tree where the land cover is Shrub, not Trees
        /// (pinyon-juniper country below the montane forest, where desertify.py turned the fetched Trees into Shrub).</summary>
        internal sealed class WoodlandRule
        {
            public Map.Runtime.Biome.BiomeWeightChannel On = Map.Runtime.Biome.BiomeWeightChannel.Shrub;   // the land it stands on ("on": Grass)
            public Regions.Where Where;
            public float[] Alt;                     // [from, to] m: smoothstep of world height
            public float[] Shrub = { 0.3f, 0.7f };  // smoothstep on the Shrub channel
            public float Density = 0.1f;            // the woodland's density (a forest is about 1)
            public float[] Patch;                   // [scale m, edge]: the groves it stands in
        }

        internal sealed class YoungTrees { public float[] Box; public float Height, Width; }

        internal sealed class DetailRule
        {
            public string Match;                    // substring of the prefab name
            public Color? Tint;                     // multiplies the material base colour
            public float Scale = 1f;                // multiplies min/max width and height
            public float? Width;                    // trees: width multiplier (default: Scale)
            public int? Band;                       // altitude band (1-6) to use on our map instead of the plant's own
            public float[] Alt;                     // [from, to] m world height: a smoothstep from 0 at 'from' to 1 at 'to', in place of the band;
                                                    // [a, b, c, d]: in from a to b, out from c to d
            public float[] Patch;                   // [scale m, edge, floor, hardRim]: the stands this species grows in (noise patch, at least 'floor')
            public float Weight = 1f;               // multiplies the density (species share in a mixed forest)
            public bool Forest;                     // the shared forest openings and thick/thin woods apply (Config.ForestGaps/ForestThin)
            public float? Water;                    // factor for what the plant's own graph grows on Water land cover
            public WoodlandRule Woodland;           // trees: also grow sparse on Shrub land in this altitude range
            public Regions.Where Where;             // share by region fields, moisture and wind
            public float[] Stunt;                   // trees: [from, to, factor]: size times 'factor' at 'from' m, full size from 'to' m
            internal AltRamp.Recipe Recipe;         // built in Parse when any of Alt, Patch, Weight, Forest is set
            internal int? EffectiveBand => Recipe != null ? AltRamp.Code(Recipe) : Band;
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
            Regions.Parse(o, c.SliceMap);
            c.WindStunt = Floats(o["windStunt"]);
            if (o["cliffs"] is JObject cl)
            {
                c.Cliffs = new Cliffs.Settings(); var sl = Floats(cl["slope"]);
                if (sl != null && sl.Length == 2) { c.Cliffs.From = sl[0]; c.Cliffs.To = sl[1]; }
                c.Cliffs.Out = (float?)cl["out"] ?? c.Cliffs.Out; c.Cliffs.Relief = (float?)cl["relief"] ?? c.Cliffs.Relief;
                c.Cliffs.Repeat = Mathf.Max(0.5f, (float?)cl["repeat"] ?? c.Cliffs.Repeat); c.Cliffs.Color = (float?)cl["color"] ?? 1f; c.Cliffs.Tall = Mathf.Max(0.2f, (float?)cl["tall"] ?? c.Cliffs.Tall);
            }
            if (o["ownTrees"] is JObject ot) foreach (var p in ot.Properties()) c.OwnTrees[p.Name] = (string)p.Value;
            if (o["layerScale"] is JObject ls)
                foreach (var p in ls.Properties().Where(p => p.Value is JObject)) c.LayerScale[int.Parse(p.Name)] = Regions.ParseWhere((JObject)p.Value);
            foreach (var key in new[] { "cropGround", "groundLayers", "regionGround" })
                if (o[key] is JArray cg)
                    foreach (var k in cg.OfType<JObject>())
                    {
                        var gl = new GroundLayer
                        {
                            Code = (int?)k["code"] ?? 70,
                            Slice = (int?)k["slice"] ?? -1,
                            Donor = (int?)k["donor"] ?? -1,
                            Ramp = Floats(k["ramp"]),
                            Flow = (string)k["flow"] ?? "draws",
                            Patch = Floats(k["patch"]),
                            Where = Regions.ParseWhere(k),
                            Slope = Floats(k["slope"]),
                            Bands = (k["bands"] as JArray)?.Select(Floats).ToArray(),
                            Weight = (float?)k["weight"] ?? 1f,
                            BedWander = (float?)k["bedWander"] ?? 14f,
                            Gate = (bool?)k["gate"] ?? true,
                            Under = k["under"] is JArray u ? u.Select(x => (int)x).ToArray() : new int[0],
                            Over = k["over"] is JArray v ? v.Select(x => (int)x).ToArray() : new int[0],
                        };
                        if ((string)k["channel"] is string ch && Enum.TryParse(ch, true, out Map.Runtime.Biome.BiomeWeightChannel chv)) gl.Channel = chv;
                        c.Crops.Add(gl);
                    }
            if (o["tintMul"] is JObject tm)
                foreach (var p in tm.Properties()) c.TintMul[int.Parse(p.Name)] = ToColor(p.Value);
            if (o["clearCover"] is JArray cc)
                foreach (var k in cc.OfType<JObject>())
                    c.Clear.Add(new ClearArea
                    {
                        Name = (string)k["name"], Half = (float)k["half"],
                        A = new Vector2((float)k["line"][0][0], (float)k["line"][0][1]),
                        B = new Vector2((float)k["line"][1][0], (float)k["line"][1][1]),
                    });
            c.StockVegetation = string.Equals((string)o["vegetation"], "stock", StringComparison.OrdinalIgnoreCase);
            c.ForestGaps = Floats(o["forestGaps"]);
            c.ForestThin = Floats(o["forestThin"]);
            c.TreeJitter = Floats(o["treeJitter"]);
            if (o["youngTrees"] is JArray yt)
                foreach (var y in yt.OfType<JObject>())
                {
                    var box = Floats(y["box"]);
                    if (box == null || box.Length != 4) { Loader.LogError($"desert.json youngTrees {y["name"]}: box wants [x0, z0, x1, z1]"); continue; }
                    c.Young.Add(new YoungTrees { Box = box, Height = (float?)y["height"] ?? 1f, Width = (float?)y["width"] ?? 1f });
                }
            foreach (var rules in new[] { c.Trees, c.Details })
                if (rules != null)
                    foreach (var r in rules)
                        if (r.Alt != null || r.Patch != null || r.Weight != 1f || r.Forest || r.Where != null)
                            r.Recipe = new AltRamp.Recipe
                            {
                                Alt = r.Alt,
                                Patch = r.Patch,
                                // each species its own stands: noise offsets from its name
                                PatchOffset = r.Match == null ? 0f : (r.Match.Aggregate(17, (h, ch) => unchecked(h * 31 + ch)) & 0x3ff),
                                Weight = r.Weight,
                                Where = r.Where,
                                Gaps = r.Forest ? c.ForestGaps : null,
                                Thin = r.Forest ? c.ForestThin : null,
                            };
            return c;
        }

        private static float[] Floats(JToken t) => t is JArray a ? a.Select(x => (float)x).ToArray() : null;

        private static List<DetailRule> ParseRules(JArray rules) =>
            rules.OfType<JObject>().Select(d => new DetailRule
            {
                Match = (string)d["match"],
                Tint = d["tint"] is JArray t ? ToColor(t) : (Color?)null,
                Scale = (float?)d["scale"] ?? 1f,
                Band = (int?)d["band"],
                Alt = Floats(d["alt"]),
                Width = (float?)d["width"],
                Patch = Floats(d["patch"]),
                Weight = (float?)d["weight"] ?? 1f,
                Forest = (bool?)d["forest"] ?? false,
                Stunt = Floats(d["stunt"]),
                Where = Regions.ParseWhere(d),
                Water = (float?)d["water"],
                Woodland = d["woodland"] is JObject w ? new WoodlandRule
                {
                    Alt = Floats(w["alt"]),
                    Shrub = Floats(w["shrub"]) ?? new[] { 0.3f, 0.7f },
                    Density = (float?)w["density"] ?? 0.1f,
                    Patch = Floats(w["patch"]),
                    Where = Regions.ParseWhere(w),
                    On = Enum.TryParse((string)w["on"] ?? "Shrub", true, out Map.Runtime.Biome.BiomeWeightChannel on) ? on : Map.Runtime.Biome.BiomeWeightChannel.Shrub,
                } : null,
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

        internal static Material Base(Material source)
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

        private static readonly Dictionary<string, Material> _tileMaterials = new Dictionary<string, Material>();
        private static Material _tileMaterialsOf;
        private static string _tileMaterialsTints;

        /// <summary>The ground material for one tile: the map's, with the tints of the region it lies in (src/Regions.cs).</summary>
        internal static Material For(Material source, Vector2Int tile, float size)
        {
            Material m = Base(source);
            if (m == source || _failed || !Regions.On || !(source.GetTexture("_PerTexProps") is Texture2D props)) return m;
            try
            {
                if (_tileMaterialsOf != m || _tileMaterialsTints != _builtTints)
                {
                    _tileMaterials.Clear();             // the old ones may still be on a live tile: left to the next scene change
                    _tileMaterialsOf = m; _tileMaterialsTints = _builtTints;
                }
                Config cfg = Settings;
                Color Own(int layer)
                {
                    if (cfg.Tints.TryGetValue(layer, out var t)) return t;
                    Color c = _sourceProps[props.width + cfg.SliceMap[layer]];
                    return cfg.TintMul.TryGetValue(layer, out var k) ? new Color(c.r * k.r, c.g * k.g, c.b * k.b) : c;
                }
                var tints = Regions.TintsAt((new Vector2(tile.x, tile.y) + 0.5f * Vector2.one) * size, Own);
                string key = string.Join(";", tints.OrderBy(t => t.Key).Select(t => $"{t.Key}:{t.Value.r:0.00},{t.Value.g:0.00},{t.Value.b:0.00}"));
                if (_tileMaterials.TryGetValue(key, out var have) && have) return have;
                var tm = new Material(m) { name = m.name + " " + tile };
                tm.SetTexture("_PerTexProps", BuildProps(props, _sourceProps, cfg, tints));
                return _tileMaterials[key] = tm;
            }
            catch (Exception ex) { Loader.LogError("Region ground colours failed; the map's own. " + ex); _failed = true; return m; }
        }

        /// <summary>The rock layer's tint on a tile, as its ground material has it.</summary>
        internal static Color RockTint(Vector2Int tile, float size)
        {
            Color own = Settings.Tints.TryGetValue(3, out var t) ? t : Color.white;      // the game's own rock tint is 1, 1, 1
            return Regions.On && Regions.TintsAt((new Vector2(tile.x, tile.y) + 0.5f * Vector2.one) * size, _ => own).TryGetValue(3, out var r) ? r : own;
        }

        private static bool _stockTintsLogged;

        private static Texture2D BuildProps(Texture2D src, Color[] px, Config cfg, Dictionary<int, Color> region = null)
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
            if (region != null)
                foreach (var kv in region)
                    if (kv.Key >= 0 && kv.Key < w) outPx[w + kv.Key] = new Color(kv.Value.r, kv.Value.g, kv.Value.b, outPx[w + kv.Key].a);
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
        private static void Prefix(MapManager __instance, TileData tileData, ref Material material)
        {
            if (Desert.Active) material = Desert.For(material, tileData.TilePosition, __instance.tileDimension);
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
                OwnTrees.Apply(__instance, Desert.Settings.OwnTrees, Desert.Active && !Desert.Settings.StockVegetation);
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
                Woodland.Restore();                 // before Reband: the woodland's own Altitude Band node is not the plant's
                int rebanded = 0;
                for (int i = 0; i < __instance.trees.Count; i++)
                    rebanded += Reband(__instance.trees[i].densityGraph, active && cfg.Trees != null ? Desert.RuleFor(__instance.trees[i].prefab, cfg.Trees)?.EffectiveBand : null);
                for (int i = 0; i < __instance.details.Count; i++)
                {
                    var d = __instance.details[i];
                    var rule = active ? Desert.RuleFor(d.prefab, cfg.Details) : null;
                    int n = Reband(d.densityGraph, rule?.EffectiveBand);
                    if (n == 0 && rule?.Recipe != null && d.biomeMask != 0 && Woodland.AddRecipe(d.densityGraph, rule)) n = 1;
                    rebanded += n;
                    if (rule?.Water != null && d.biomeMask != 0) Woodland.OnWater(d.densityGraph, rule.Water.Value);
                }
                if (active)
                    Woodland.Apply((cfg.Trees == null ? new (DensityGraph, Desert.DetailRule)[0] : __instance.trees.Where(t => t.biomeMask != 0).Select(t => (t.densityGraph, Desert.RuleFor(t.prefab, cfg.Trees))))
                        .Concat(__instance.details.Where(d => d.biomeMask != 0).Select(d => (d.densityGraph, Desert.RuleFor(d.prefab, cfg.Details)))).ToList());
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
                var crops = cfg.Crops.Where(k => k.Slice >= 0 && k.Slice < 8).ToList();
                bool on = Desert.Active && !cfg.StockVegetation && crops.Count > 0;
                string want = on ? string.Join(";", crops.Select(k => k.Key)) + "#" + string.Join(";", cfg.LayerScale.Select(k => k.Key + ":" + k.Value?.Key)) : "";
                if (g == _graph && want == _applied) return;

                if (_graph != null) { _graph.nodes = new List<DensityNode>(_origNodes); _graph.edges = new List<DensityEdge>(_origEdges); }
                if (g != _graph) { _origNodes = new List<DensityNode>(g.nodes); _origEdges = new List<DensityEdge>(g.edges); _graph = g; }
                if (!_described && Desert.Active) { _described = true; Describe(g); }

                if (on) Rewire(g, crops, cfg.LayerScale);
                _applied = want;
                var tb = Traverse.Create(mm).Property("TerrainBuilder").GetValue();
                tb?.GetType().GetMethod("ClearGraphCaches")?.Invoke(tb, null);
                Loader.Log(on ? "Ground layers: " + string.Join("; ", crops.Select(k =>
                                    $"layer {k.Slice} = {(k.Channel.HasValue ? k.Channel + " channel" : k.Where != null ? "regions" : "biome " + k.Code)}"
                                    + (k.Ramp != null ? $" ramped {string.Join("-", k.Ramp)}" : "")
                                    + (k.Under.Length > 0 ? $" under layers {string.Join(",", k.Under)}" : "")
                                    + (k.Donor >= 0 ? $", its own painting moved to layer {k.Donor}" : "")))
                              : "Ground layers: stock splat graph");
            }
            catch (Exception ex) { Loader.LogError("Crop ground failed; stock ground. " + ex); }
        }

        private static void Rewire(DensityGraph g, List<Desert.GroundLayer> crops, Dictionary<int, Regions.Where> scale)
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
            // each ground layer's weight: a biome code (crops) or a channel ramp (forest floor), held off the layers it
            // lies under (ballast, rock: forest litter must not cover the track or a cliff)
            var weight = new Dictionary<Desert.GroundLayer, DensityNode>();
            var slices = new HashSet<int>();
            foreach (var k in crops)
            {
                DensityNode w;
                if (k.Where != null && !k.Channel.HasValue) w = Regions.Node(g, k.Where);
                else if (k.Channel.HasValue) { var ch = g.AddNode<SampleBiomeChannelNode>(); ch.channel = k.Channel.Value; w = ch; }
                else { var bw = g.AddNode<SampleBiomeWeightNode>(); bw.code = k.Code; w = bw; }
                if (k.Ramp != null && k.Ramp.Length == 2)
                {
                    var ss = g.AddNode<SmoothstepNode>(); ss.edge0 = k.Ramp[0]; ss.edge1 = k.Ramp[1];
                    g.Connect(w.id, 0, ss.id, 0); w = ss;
                }
                if (k.Patch != null && k.Patch.Length == 3)
                {
                    // part the land's own pattern, in many sizes, part the game's noise at the rule's size, moved for each rule
                    int nth = crops.IndexOf(k);
                    var no = g.AddNode<SampleNoiseNode>(); no.scale = Mathf.Max(1f, k.Patch[0]); no.offsetX = 311f + 97f * nth; no.offsetY = 127f + 61f * nth;
                    var even = Regions.Ramp(g, no, new[] { DensitySubgraphLibrary.NoiseQuantile(0.03f), DensitySubgraphLibrary.NoiseQuantile(0.97f) });
                    DensityNode mix = Regions.Two<AddNode>(g, Regions.Two<MultiplyNode>(g, Regions.Field(g, k.Flow), Regions.Const(g, Landforms.Land)),
                                                              Regions.Two<MultiplyNode>(g, even, Regions.Const(g, 1f - Landforms.Land)));
                    var ps = Regions.Ramp(g, mix, new[] { Landforms.Quantile(Mathf.Clamp(k.Patch[1] - 0.12f, 0.01f, 0.98f)), Landforms.Quantile(Mathf.Clamp(k.Patch[1] + 0.12f, 0.02f, 0.99f)) });
                    var fl = g.AddNode<MaxNode>(); g.Connect(ps.id, 0, fl.id, 0); fl.SetInputDefault(1, k.Patch[2]);
                    var pm = g.AddNode<MultiplyNode>(); g.Connect(w.id, 0, pm.id, 0); g.Connect(fl.id, 0, pm.id, 1); w = pm;
                }
                if (k.Where != null && k.Channel.HasValue) w = Regions.Two<MultiplyNode>(g, w, Regions.Node(g, k.Where));
                if (k.Slope != null) w = Regions.Two<MultiplyNode>(g, w, Regions.Ramp(g, g.AddNode<SampleSlopeNode>(), k.Slope));
                if (k.Bands != null)
                {
                    // beds as weathered rock shows them: the level wanders with two scales of noise, the edges fade over
                    // most of the bed, and talus hides stretches of it (author 2026-12-31: "banding was too sharp")
                    DensityNode Noise(float scale, float ox, float oy)
                    {
                        var n = g.AddNode<SampleNoiseNode>(); n.scale = scale; n.offsetX = ox; n.offsetY = oy; return n;
                    }
                    DensityNode level = g.AddNode<SampleHeightNode>();
                    level = Regions.Two<AddNode>(g, level, Regions.Two<MultiplyNode>(g, Noise(310f, 130f, 470f), Regions.Const(g, k.BedWander)));
                    level = Regions.Two<AddNode>(g, level, Regions.Two<MultiplyNode>(g, Noise(45f, 610f, 90f), Regions.Const(g, 0.35f * k.BedWander)));
                    DensityNode beds = null;
                    foreach (var b in k.Bands)
                    {
                        float mid = 0.5f * (b[0] + b[1]) + 0.675f * k.BedWander, half = b[1] - b[0];
                        var bed = Regions.Two<MultiplyNode>(g, Regions.Ramp(g, level, new[] { mid - half, mid }), Regions.Ramp(g, level, new[] { mid + half, mid }));
                        beds = beds == null ? bed : Regions.Two<MaxNode>(g, beds, bed);
                    }
                    if (beds != null) beds = Regions.Two<MultiplyNode>(g, beds, Regions.Ramp(g, Noise(170f, 820f, 260f), new[] { 0.3f, 0.65f }));
                    if (beds != null) w = Regions.Two<MultiplyNode>(g, w, beds);
                }
                if (k.Weight != 1f) w = Regions.Two<MultiplyNode>(g, w, Regions.Const(g, k.Weight));
                foreach (int u in k.Under)
                {
                    if (u < 0 || u >= 8 || (src[u].node == null && src[u].def == 0f)) continue;
                    var iv = g.AddNode<InvertNode>(); Feed(src[u], iv, 0);
                    var mu = g.AddNode<MultiplyNode>(); g.Connect(w.id, 0, mu.id, 0); g.Connect(iv.id, 0, mu.id, 1); w = mu;
                }
                if (k.Donor >= 0) slices.Add(k.Slice);   // the layer is ours alone; without a donor its own painting stays in it
                weight[k] = w;
            }
            DensityNode Ours(int layer)                  // several of ours can share a layer (alfalfa and wet meadow are both green)
            {
                DensityNode any = null;
                foreach (var k in crops.Where(k => k.Slice == layer)) any = any == null ? weight[k] : Regions.Two<MaxNode>(g, any, weight[k]);
                return any;
            }
            foreach (int s in slices)
            {
                DensityNode mine = Ours(s);
                foreach (var k in crops.Where(k => k.Slice != s && k.Over.Contains(s)))
                {
                    var iv = g.AddNode<InvertNode>(); g.Connect(weight[k].id, 0, iv.id, 0);
                    mine = Regions.Two<MultiplyNode>(g, mine, iv);
                }
                g.Connect(mine.id, 0, output.id, s);
            }
            // every other layer gives way under the ground layers (the max of their weights), except under those it lies over
            var gate = new Dictionary<string, DensityNode>();
            DensityNode GateFor(int layer)
            {
                var over = crops.Where(k => k.Gate && k.Slice != layer && !k.Under.Contains(layer)).ToList();
                if (over.Count == 0) return null;
                string key = string.Join(",", over.Select(k => crops.IndexOf(k)));
                if (gate.TryGetValue(key, out var have)) return have;
                DensityNode any = null;
                foreach (var k in over)
                {
                    if (any == null) { any = weight[k]; continue; }
                    var m = g.AddNode<MaxNode>(); g.Connect(any.id, 0, m.id, 0); g.Connect(weight[k].id, 0, m.id, 1); any = m;
                }
                var inv = g.AddNode<InvertNode>(); g.Connect(any.id, 0, inv.id, 0);
                return gate[key] = inv;
            }
            for (int i = 0; i < 8; i++)
            {
                if (slices.Contains(i)) continue;
                var inv = GateFor(i);
                var given = crops.Where(k => k.Donor == i).Select(k => src[k.Slice]).ToList();
                DensityNode value = null;
                foreach (var gs in given)
                {
                    var max = g.AddNode<MaxNode>();
                    if (value == null) Feed(src[i], max, 0); else g.Connect(value.id, 0, max.id, 0);
                    Feed(gs, max, 1);
                    value = max;
                }
                var ours = Ours(i);
                scale.TryGetValue(i, out var sc);
                if (ours != null || sc != null)
                {
                    if (value == null) { value = g.AddNode<MaxNode>(); Feed(src[i], value, 0); value.SetInputDefault(1, 0f); }
                    if (sc != null) value = Regions.Two<MultiplyNode>(g, value, Regions.Node(g, sc));
                    if (inv != null) value = Regions.Two<MultiplyNode>(g, value, inv);
                    if (ours != null) value = Regions.Two<MaxNode>(g, value, ours);
                    g.Connect(value.id, 0, output.id, i);
                    continue;
                }
                if (value == null && src[i].node == null && src[i].def == 0f) continue;
                if (inv == null)
                {
                    if (value != null) g.Connect(value.id, 0, output.id, i);
                    continue;
                }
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
            if (Desert.Active) ClearCover(__instance);
            if (!Desert.Active || _logged >= 200) return;
            _logged++;
            var trees = Traverse.Create(__instance).Field("TreeInstances").GetValue<TreeInstance[]>();
            var details = Traverse.Create(__instance).Field("DetailSource").GetValue();
            Loader.Log($"Tile {__instance.TilePosition}: {trees?.Length ?? -1} trees planted, ground cover {(details != null ? "generated" : "none")}");
        }

        private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<RenderTexture[], object> _cleared =
            new System.Runtime.CompilerServices.ConditionalWeakTable<RenderTexture[], object>();

        /// <summary>desert.json "clearCover": zeroes the tile's ground-cover density maps (one per species, row = z,
        /// column = x) over those areas, and logs what grew there. Land cover alone didn't keep the weeds off Wellington's
        /// platform (punchlist 87).</summary>
        private static void ClearCover(MapTerrain tile)
        {
            try
            {
                var areas = Desert.Settings.Clear;
                var td = tile.GetComponent<Terrain>()?.terrainData;
                var src = Traverse.Create(tile).Field("DetailSource").GetValue();
                if (areas.Count == 0 || td == null || src == null) return;
                var maps = Traverse.Create(src).Field("_densities").GetValue<RenderTexture[]>();
                var protoOf = Traverse.Create(src).Field("_prototypeIndexForLayer").GetValue<int[]>();
                if (maps == null || _cleared.TryGetValue(maps, out _)) return;
                _cleared.Add(maps, null);
                float size = td.size.x;
                var origin = new Vector2(tile.TilePosition.x * size, tile.TilePosition.y * size);
                var protos = td.detailPrototypes;
                foreach (var area in areas)
                {
                    Vector2 a = area.A - origin, b = area.B - origin, d = (b - a).normalized;
                    float len = (b - a).magnitude;
                    for (int i = 0; i < maps.Length; i++)
                    {
                        var map = maps[i];
                        if (map == null) continue;
                        float cell = size / map.width;
                        int z0 = Mathf.Max(0, Mathf.FloorToInt((Mathf.Min(a.y, b.y) - area.Half) / cell));
                        int z1 = Mathf.Min(map.height - 1, Mathf.FloorToInt((Mathf.Max(a.y, b.y) + area.Half) / cell));
                        int x0 = Mathf.Max(0, Mathf.FloorToInt((Mathf.Min(a.x, b.x) - area.Half) / cell));
                        int x1 = Mathf.Min(map.width - 1, Mathf.FloorToInt((Mathf.Max(a.x, b.x) + area.Half) / cell));
                        if (z0 > z1 || x0 > x1) continue;
                        bool In(int x, int z)
                        {
                            var q = new Vector2((x + 0.5f) * cell, (z + 0.5f) * cell) - a;
                            return Vector2.Dot(q, d) >= 0f && Vector2.Dot(q, d) <= len && Mathf.Abs(q.x * d.y - q.y * d.x) <= area.Half;
                        }
                        var desc = map.descriptor; desc.useMipMap = false;
                        var blank = RenderTexture.GetTemporary(desc);
                        var was = RenderTexture.active; RenderTexture.active = blank; GL.Clear(false, true, Color.clear); RenderTexture.active = was;
                        int n = 0;
                        for (int z = z0; z <= z1; z++)
                        {
                            int from = -1, to = -1;
                            for (int x = x0; x <= x1; x++) if (In(x, z)) { if (from < 0) from = x; to = x; }
                            if (from < 0) continue;
                            Graphics.CopyTexture(blank, 0, 0, from, z, to - from + 1, 1, map, 0, 0, from, z);
                            n += to - from + 1;
                        }
                        RenderTexture.ReleaseTemporary(blank);
                        if (n > 0)
                        {
                            int p = i < protoOf.Length ? protoOf[i] : -1;
                            Loader.Log($"Ground cover cleared at {area.Name}: tile {tile.TilePosition}, {(p >= 0 && p < protos.Length && protos[p].prototype ? protos[p].prototype.name : "layer " + i)}, {n} cells");
                        }
                    }
                }
            }
            catch (Exception ex) { Loader.LogError("Clearing ground cover failed: " + ex.Message); }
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
                var terrain = tile.GetComponent<Terrain>();
                var td = terrain?.terrainData;
                var protos = td?.treePrototypes;
                if (protos == null) return;
                var rules = protos.Select(p => Desert.RuleFor(p.prefab, cfg.Trees)).ToArray();
                Vector3 origin = terrain.GetPosition(), size = td.size;
                var jit = cfg.TreeJitter != null && cfg.TreeJitter.Length == 2 ? cfg.TreeJitter : null;
                for (int i = 0; i < trees.Length; i++)
                {
                    int k = trees[i].prototypeIndex;
                    var r = k >= 0 && k < rules.Length ? rules[k] : null;
                    float h = 1f, w = 1f;
                    if (r != null) { h = r.Scale; w = r.Width ?? r.Scale; }
                    // smaller toward the lower limit of the trees' range: the pinyon woodland and the forest's dry edge
                    // stand short (playthrough 1: "trees too uniform in the high-altitude forests", author 2026-12-20)
                    if (r?.Stunt != null && r.Stunt.Length == 3)
                    {
                        Vector3 p = trees[i].position;
                        float y = origin.y + p.y * size.y;
                        float f = Mathf.Lerp(r.Stunt[2], 1f, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(r.Stunt[0], r.Stunt[1], y)));
                        h *= f; w *= Mathf.Lerp(f, 1f, 0.4f);   // stunted trees keep more of their spread
                    }
                    if (r != null && cfg.WindStunt != null && cfg.WindStunt.Length == 3)
                    {
                        Vector3 p = trees[i].position;
                        float wind = Regions.WindAt((tile.TilePosition.x + p.x) * size.x, (tile.TilePosition.y + p.z) * size.z);
                        float f = Mathf.Lerp(1f, cfg.WindStunt[2], Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(cfg.WindStunt[0], cfg.WindStunt[1], wind)));
                        h *= f; w *= Mathf.Lerp(f, 1f, 0.6f);
                    }
                    if (r != null && cfg.Young.Count > 0)
                    {
                        Vector3 p = trees[i].position;
                        float x = (tile.TilePosition.x + p.x) * size.x, z = (tile.TilePosition.y + p.z) * size.z;
                        foreach (var y in cfg.Young)
                            if (x >= y.Box[0] && z >= y.Box[1] && x <= y.Box[2] && z <= y.Box[3]) { h *= y.Height; w *= y.Width; break; }
                    }
                    if (jit != null)
                    {
                        // a steady per-tree number from its place, so a tile rebuilds alike
                        Vector3 p = trees[i].position;
                        float u = Mathf.Repeat(Mathf.Sin(p.x * 12.9898f * 1000f + p.z * 78.233f * 1000f) * 43758.547f, 1f);
                        float s = Mathf.Lerp(jit[0], jit[1], u);
                        h *= s; w *= Mathf.Lerp(s, 1f, 0.5f);
                    }
                    if (h == 1f && w == 1f) continue;
                    trees[i].heightScale *= h;
                    trees[i].widthScale *= w;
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
    ///
    /// Biomes (playthrough 1, author 2026-12-20: "the trees are too uniform in the high-altitude forests"): the band term
    /// also carries the rest of a species' recipe, because it is the one node every stock plant graph multiplies in.
    /// [a, b, c, d] fades in from a to b and out from c to d (a species' belt on the mountain); 'patch' multiplies in a
    /// noise patch of the species' own (the stands it grows in, at least 'floor'); 'forest' multiplies in the shared
    /// openings (forestGaps) and thick/thin woods (forestThin); 'weight' sets its share against the other species. The
    /// game normalises tree densities only where their sum is over 1, so these thin the forest as well as mix it.
    internal static class AltRamp
    {
        internal const int First = 100;

        internal sealed class Recipe
        {
            public float[] Alt;                 // null: no altitude term (1)
            public float[] Patch;               // [scale, edge, floor, hardRim]
            public float PatchOffset;
            public float Weight = 1f;
            public float[] Gaps;                // [scale, edge]
            public float[] Thin;                // [scale, edge, floor]
            public Regions.Where Where;         // region fields, moisture, wind
            internal string Key => string.Join("|", new[] { Alt, Patch, Gaps, Thin }.Select(a => a == null ? "-" : string.Join(",", a)))
                + $"|{PatchOffset}|{Weight}|{Where?.Key}";
        }

        private static readonly List<Recipe> _recipes = new List<Recipe>();
        private static readonly Dictionary<string, int> _index = new Dictionary<string, int>();

        internal static int Code(float from, float to) => Code(new Recipe { Alt = new[] { from, to } });

        internal static int Code(Recipe r)
        {
            string key = r.Key;
            if (!_index.TryGetValue(key, out int i)) { _recipes.Add(r); i = _recipes.Count - 1; _index[key] = i; }
            return First + i;
        }

        internal static bool TryGet(int code, out Recipe r)
        {
            int i = code - First;
            if (i >= 0 && i < _recipes.Count) { r = _recipes[i]; return true; }
            r = null; return false;
        }
    }

    [HarmonyPatch(typeof(Map.Runtime.Density.DensitySubgraphLibrary), "EmitAltBand")]
    internal static class AltRampPatch
    {
        private static bool Prefix(Map.Runtime.Density.DensityProgram p, in Map.Runtime.Density.SubgraphContext ctx, in Map.Runtime.Density.SubgraphArgs args)
        {
            int code = UnityEngine.Mathf.RoundToInt(args.GetFloat("band", 0f));
            if (code < AltRamp.First || !AltRamp.TryGet(code, out var r)) return true;
            var alt = r.Alt;
            if (alt != null && alt.Length >= 2)
            {
                p.Emit(DensityInstruction.SampleHeight());
                p.Emit(DensityInstruction.Smoothstep(alt[0], alt[1]));
                if (alt.Length >= 4)
                {
                    p.Emit(DensityInstruction.SampleHeight());
                    p.Emit(DensityInstruction.Smoothstep(alt[3], alt[2]));
                    p.Emit(DensityInstruction.Mul());
                }
            }
            else p.Emit(DensityInstruction.PushConst(1f));
            float floor = args.GetFloat("floor", 0f);
            if (floor > 0f)
            {
                p.Emit(DensityInstruction.PushConst(floor));
                p.Emit(DensityInstruction.Max());
            }
            if (r.Patch != null && r.Patch.Length >= 2)
            {
                EmitPatch(p, r.Patch[0], 211f + r.PatchOffset, 587f + r.PatchOffset * 1.7f, r.Patch[1], r.Patch.Length >= 4 && r.Patch[3] != 0f);
                if (r.Patch.Length >= 3 && r.Patch[2] > 0f) { p.Emit(DensityInstruction.PushConst(r.Patch[2])); p.Emit(DensityInstruction.Max()); }
                p.Emit(DensityInstruction.Mul());
            }
            if (r.Gaps != null && r.Gaps.Length >= 2)
            {
                EmitPatch(p, r.Gaps[0], 911f, 377f, r.Gaps[1], false);      // shared by every forest species: real openings
                p.Emit(DensityInstruction.Mul());
            }
            if (r.Thin != null && r.Thin.Length >= 2)
            {
                EmitPatch(p, r.Thin[0], 463f, 129f, r.Thin[1], false);
                if (r.Thin.Length >= 3 && r.Thin[2] > 0f) { p.Emit(DensityInstruction.PushConst(r.Thin[2])); p.Emit(DensityInstruction.Max()); }
                p.Emit(DensityInstruction.Mul());
            }
            if (r.Where != null)
            {
                Regions.Emit(p, in ctx, r.Where);
                p.Emit(DensityInstruction.Mul());
            }
            if (r.Weight != 1f)
            {
                p.Emit(DensityInstruction.PushConst(r.Weight));
                p.Emit(DensityInstruction.Mul());
            }
            return false;
        }

        /// <summary>DensitySubgraphLibrary.EmitNoisePatch (private there): noise at 'scale' m, 0 where the 'edge' share of
        /// the ground is, ramping to 1 a tenth further on. One value pushed.</summary>
        private static void EmitPatch(DensityProgram p, float scale, float ox, float oy, float edge, bool hardRim)
        {
            float e = Mathf.Clamp01(edge + 0.1f);
            float step = DensitySubgraphLibrary.NoiseQuantile(e), lo = DensitySubgraphLibrary.NoiseQuantile(e - 0.1f);
            void Ramp()
            {
                p.Emit(DensityInstruction.SampleNoise(Mathf.Max(1f, scale), ox, oy));
                p.Emit(DensityInstruction.Clamp01());
                p.Emit(DensityInstruction.Smoothstep(lo, step + (step - lo)));
            }
            Ramp();
            if (hardRim)
            {
                Ramp();
                p.Emit(DensityInstruction.Step(step));
                p.Emit(DensityInstruction.Mul());
            }
        }
    }

    /// <summary>
    /// Woodland on shrub land (biomes, playthrough 1, 2026-12-20). Below the montane forest desertify.py turned the
    /// fetched Trees into Shrub (pinyon-juniper reads as the dwarf-pine junipers), so the forest ended at a line. A tree
    /// rule's "woodland" adds a sparse stand there: the tree's density graph output becomes
    /// max(stock, Smoothstep(shrub)(Shrub channel) × alt band × patch × Exclude Vegetation × Cut Trees × density). Graphs are
    /// ScriptableObjects shared by every map: their node and edge lists are restored before each pass and on other maps.
    /// </summary>
    internal static class Woodland
    {
        private static readonly Dictionary<DensityGraph, (List<DensityNode> nodes, List<DensityEdge> edges)> _orig =
            new Dictionary<DensityGraph, (List<DensityNode>, List<DensityEdge>)>();
        private static bool _logged;

        internal static void Restore()
        {
            foreach (var kv in _orig)
                if (kv.Key) { kv.Key.nodes = new List<DensityNode>(kv.Value.nodes); kv.Key.edges = new List<DensityEdge>(kv.Value.edges); }
            _orig.Clear();
        }

        /// <summary>A rule's alt, patch and weight on a plant whose stock graph has no Altitude Band to carry them (the
        /// second mossy boulder): the output is multiplied by a band node of our own. Undone by Restore.</summary>
        internal static bool AddRecipe(DensityGraph g, Desert.DetailRule rule)
        {
            if (g == null || _orig.ContainsKey(g)) return false;
            var output = g.FindOutputNode();
            var e = output != null ? g.FindEdgeToInput(output.id, 0) : null;
            if (e == null) return false;
            _orig[g] = (new List<DensityNode>(g.nodes), new List<DensityEdge>(g.edges));
            string stockNode = e.outputNodeId; int stockPort = e.outputPortIndex;
            var band = g.AddNode<SubgraphNode>(); band.subgraphId = "alt_band";
            band.SetArgument("band", AltRamp.Code(rule.Recipe));
            var m = g.AddNode<MultiplyNode>();
            g.Connect(stockNode, stockPort, m.id, 0);
            g.Connect(band.id, 0, m.id, 1);
            g.Connect(m.id, 0, output.id, 0);
            return true;
        }

        /// <summary>A rule's "water": the game strews its mossy boulders thickly over Water land cover, which on our map
        /// takes in dry river flats (Duchesne, Myton). Every use of that channel in the graph is multiplied. Undone by Restore.</summary>
        internal static void OnWater(DensityGraph g, float factor)
        {
            if (g == null) return;
            foreach (var ch in g.nodes.OfType<SampleBiomeChannelNode>().Where(c => c.channel == Map.Runtime.Biome.BiomeWeightChannel.Water).ToList())
            {
                if (!_orig.ContainsKey(g)) _orig[g] = (new List<DensityNode>(g.nodes), new List<DensityEdge>(g.edges));
                var to = g.edges.Where(e => e.outputNodeId == ch.id).Select(e => (e.inputNodeId, e.inputPortIndex)).ToList();
                var k = g.AddNode<ConstantNode>(); k.value = factor;
                var m = g.AddNode<MultiplyNode>(); g.Connect(ch.id, 0, m.id, 0); g.Connect(k.id, 0, m.id, 1);
                foreach (var (node, port) in to) g.Connect(m.id, 0, node, port);
            }
        }

        internal static void Apply(IEnumerable<(DensityGraph graph, Desert.DetailRule rule)> trees)
        {
            int n = 0; var done = new HashSet<DensityGraph>();
            foreach (var (g, rule) in trees)
            {
                var w = rule?.Woodland;
                if (g == null || w == null || !done.Add(g)) continue;
                try
                {
                    var output = g.FindOutputNode();
                    var e = output != null ? g.FindEdgeToInput(output.id, 0) : null;
                    if (e == null) continue;
                    if (!_orig.ContainsKey(g)) _orig[g] = (new List<DensityNode>(g.nodes), new List<DensityEdge>(g.edges));
                    string stockNode = e.outputNodeId; int stockPort = e.outputPortIndex;

                    var ch = g.AddNode<SampleBiomeChannelNode>(); ch.channel = w.On;
                    var ss = g.AddNode<SmoothstepNode>(); ss.edge0 = w.Shrub[0]; ss.edge1 = w.Shrub.Length > 1 ? w.Shrub[1] : 1f;
                    g.Connect(ch.id, 0, ss.id, 0);
                    DensityNode acc = ss;
                    void Times(DensityNode b) { var m = g.AddNode<MultiplyNode>(); g.Connect(acc.id, 0, m.id, 0); g.Connect(b.id, 0, m.id, 1); acc = m; }

                    var band = g.AddNode<SubgraphNode>(); band.subgraphId = "alt_band";
                    band.SetArgument("band", AltRamp.Code(new AltRamp.Recipe
                    {
                        Alt = w.Alt,
                        Patch = w.Patch,
                        Where = w.Where,
                        PatchOffset = (rule.Match ?? "").Aggregate(29, (h, c) => unchecked(h * 31 + c)) & 0x3ff,
                    }));
                    Times(band);
                    var gates = g.AddNode<SubgraphNode>(); gates.subgraphId = "exclude_vegetation";
                    Times(gates);
                    // Exclude Vegetation leaves out the map's "cut trees" mask (only Exclude Trees and Exclude Bushes have it), so
                    // these trees stood on the pads under depots and houses (2027-01-01).
                    var cut = g.AddNode<SampleMaskNode>(); cut.mask = DensityMaskIndex.CutTrees;
                    Times(cut);
                    var k = g.AddNode<ConstantNode>(); k.value = w.Density;
                    Times(k);

                    var max = g.AddNode<MaxNode>();
                    g.Connect(stockNode, stockPort, max.id, 0);
                    g.Connect(acc.id, 0, max.id, 1);
                    g.Connect(max.id, 0, output.id, 0);
                    n++;
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Woodland for {rule.Match} failed; stock graph. " + ex.Message);
                    if (_orig.TryGetValue(g, out var o)) { g.nodes = new List<DensityNode>(o.nodes); g.edges = new List<DensityEdge>(o.edges); _orig.Remove(g); }
                }
            }
            if (!_logged && n > 0) { _logged = true; Loader.Log($"Woodland on shrub land: {n} plant graph(s)"); }
        }
    }
}
