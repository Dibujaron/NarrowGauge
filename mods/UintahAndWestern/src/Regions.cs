using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using HarmonyLib;
using Map.Runtime.Biome;
using Map.Runtime.Density;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace UintahAndWestern
{
    /// <summary>
    /// Every part of the map its own country, and a climate over all of it (author, 2026-12-31: "each region of the map would
    /// feel identifiable by its terrain"; "rain shadows and stuff. Valleys should be fertile, windswept places not so much").
    ///
    /// desert.json "regions": each has a 'line' through its country (world x, z), ground 'colors', and how much of each
    /// 'field' it has (badland, strata, pj, aspen, meadow...). A place belongs to the nearest lines, blending over
    /// "regionBlend" m. climate.bin (tools/climate.py) adds two more fields, moisture and wind, and fills.bin (tools/fills.py) the railroad's fills.
    ///
    /// The game's plant and ground programs can read land-cover weights, and nothing else of ours. So each field takes a
    /// land-cover code no tile ever holds (200 and up), and after the game has built a tile's weight slices we draw the field
    /// into that code's slice. Plants and ground then read it like any land cover, smooth within the tile, and the terrain
    /// tiles don't change. Ground colours can't vary inside a tile: each tile's material has its own tints, taken at the
    /// tile's middle, which over a blend several tiles wide makes steps too small to see.
    /// </summary>
    internal static class Regions
    {
        internal const int FirstCode = 200;
        private const float Cell = 250f;                // the region fields' grid

        internal sealed class Region
        {
            public string Name;
            public Vector2[] Line;
            public Dictionary<int, Color> Tints = new Dictionary<int, Color>();
            public Dictionary<string, float> Fields = new Dictionary<string, float>();
        }

        /// <summary>A share of the ground by fields: max(0, base + sum(factor x field)), times smoothsteps on moisture and wind.</summary>
        internal sealed class Where
        {
            public float Base;
            public (string field, float k)[] Terms = new (string, float)[0];
            public float[] Moist, Wind;                 // [from, to] smoothstep, from > to for "less of it above"; third value: a floor

            internal string Key => Base + ";" + string.Join(";", Terms.Select(t => t.field + "*" + t.k))
                + "|" + (Moist == null ? "" : string.Join(",", Moist)) + "|" + (Wind == null ? "" : string.Join(",", Wind));
        }

        internal static List<Region> All = new List<Region>();
        internal static float Blend = 900f, ColorBlend = 3500f;
        private static string[] _names = new string[0];         // field names; the code is FirstCode + index
        internal static bool On => All.Count > 0 && Desert.Active && !Desert.Settings.StockVegetation;

        // ---------- settings ----------

        internal static void Parse(JObject o, int[] sliceMap)
        {
            var list = new List<Region>();
            var means = (o["groundMeans"] as JArray)?.Select(m => new Color((float)m[0], (float)m[1], (float)m[2])).ToArray();
            foreach (var r in (o["regions"] as JArray ?? new JArray()).OfType<JObject>())
            {
                var reg = new Region { Name = (string)r["name"], Line = ((JArray)r["line"]).Select(p => new Vector2((float)p[0], (float)p[1])).ToArray() };
                if (r["fields"] is JObject f) foreach (var p in f.Properties()) reg.Fields[p.Name] = (float)p.Value;
                if (r["colors"] is JObject c && means != null)
                    foreach (var p in c.Properties())
                    {
                        int layer = int.Parse(p.Name);
                        if (!ColorUtility.TryParseHtmlString((string)p.Value, out var srgb)) throw new FormatException($"region {reg.Name}: color {p.Value}");
                        Color want = srgb.linear, mean = means[layer < sliceMap.Length ? sliceMap[layer] : layer];
                        reg.Tints[layer] = new Color(want.r / mean.r, want.g / mean.g, want.b / mean.b);
                    }
                list.Add(reg);
            }
            All = list;
            Blend = (float?)o["regionBlend"] ?? 900f;
            ColorBlend = (float?)o["colorBlend"] ?? 3500f;
            _shows = new Dictionary<int, Where>();
            if (o["colorShows"] is JObject cs) foreach (var p in cs.Properties()) _shows[int.Parse(p.Name)] = ParseWhere(new JObject { ["where"] = p.Value });
            _names = new[] { "moisture", "wind", "shore", "riverside", "fill", "draws", "ledges" }.Concat(list.SelectMany(r => r.Fields.Keys).Distinct().OrderBy(n => n, StringComparer.Ordinal)).ToArray();
            _stale = true;
        }

        internal static Where ParseWhere(JObject d)
        {
            if (d["where"] == null && d["moist"] == null && d["wind"] == null) return null;
            var w = new Where { Base = d["where"] == null ? 1f : 0f, Moist = Floats(d["moist"]), Wind = Floats(d["wind"]) };
            if (d["where"] is JObject t)
            {
                w.Base = (float?)t["base"] ?? 0f;
                w.Terms = t.Properties().Where(p => p.Name != "base").Select(p => (p.Name, (float)p.Value)).ToArray();
            }
            return w;
        }

        private static float[] Floats(JToken t) => t is JArray a ? a.Select(x => (float)x).ToArray() : null;

        internal static int CodeOf(string field)
        {
            if (field.StartsWith("cover") && byte.TryParse(field.Substring(5), out byte land)) return land;   // "cover70": the game's own land cover
            int i = Array.IndexOf(_names, field);
            return i < 0 ? -1 : FirstCode + i;
        }

        // ---------- a field in a density program or graph ----------

        /// <summary>Pushes the Where's value. While the game only collects slots the resolver answers -1; that is fine, the
        /// question itself is what reserves the slice.</summary>
        internal static void Emit(DensityProgram p, in SubgraphContext ctx, Where w)
        {
            var resolve = ctx.ResolveBiomeSlot;
            void Field(string name)
            {
                int code = CodeOf(name), slot = code < 0 || resolve == null ? -1 : resolve(code);
                p.Emit(slot >= 0 ? DensityInstruction.SampleBiomeWeight(slot) : DensityInstruction.PushConst(0f));
            }
            p.Emit(DensityInstruction.PushConst(w.Base));
            foreach (var (field, k) in w.Terms)
            {
                Field(field);
                p.Emit(DensityInstruction.PushConst(k)); p.Emit(DensityInstruction.Mul()); p.Emit(DensityInstruction.Add());
            }
            p.Emit(DensityInstruction.PushConst(0f)); p.Emit(DensityInstruction.Max());
            void Ramp(string name, float[] r)
            {
                if (r == null || r.Length < 2) return;
                Field(name); p.Emit(DensityInstruction.Smoothstep(r[0], r[1]));
                if (r.Length > 2) { p.Emit(DensityInstruction.PushConst(r[2])); p.Emit(DensityInstruction.Max()); }
                p.Emit(DensityInstruction.Mul());
            }
            Ramp("moisture", w.Moist);
            Ramp("wind", w.Wind);
        }

        /// <summary>The same as nodes, for the ground graph.</summary>
        internal static DensityNode Node(DensityGraph g, Where w)
        {
            DensityNode acc = Const(g, w.Base);
            foreach (var (field, k) in w.Terms)
                acc = Two<AddNode>(g, acc, Two<MultiplyNode>(g, Field(g, field), Const(g, k)));
            acc = Two<MaxNode>(g, acc, Const(g, 0f));
            if (w.Moist != null) acc = Two<MultiplyNode>(g, acc, Ramp(g, Field(g, "moisture"), w.Moist));
            if (w.Wind != null) acc = Two<MultiplyNode>(g, acc, Ramp(g, Field(g, "wind"), w.Wind));
            return acc;
        }

        internal static DensityNode Const(DensityGraph g, float v) { var n = g.AddNode<ConstantNode>(); n.value = v; return n; }

        internal static DensityNode Two<T>(DensityGraph g, DensityNode a, DensityNode b) where T : DensityNode, new()
        {
            var n = g.AddNode<T>(); g.Connect(a.id, 0, n.id, 0); g.Connect(b.id, 0, n.id, 1); return n;
        }

        internal static DensityNode Field(DensityGraph g, string name)
        {
            int code = CodeOf(name);
            if (code < 0) return Const(g, 0f);
            var n = g.AddNode<SampleBiomeWeightNode>(); n.code = code; return n;
        }

        internal static DensityNode Ramp(DensityGraph g, DensityNode of, float[] r)
        {
            var s = g.AddNode<SmoothstepNode>(); s.edge0 = r[0]; s.edge1 = r[1]; g.Connect(of.id, 0, s.id, 0);
            return r.Length > 2 ? Two<MaxNode>(g, s, Const(g, r[2])) : s;
        }

        // ---------- the fields as textures ----------

        private sealed class Field2D
        {
            public Texture2D Tex;
            public float X0, Z0, W, H;                  // world corner and size
        }

        private const int Shore = 2, Banks = 4, Lay = 5, Own = 7;   // fields 0-1 climate, 2-3 rivers 4 fills, 5-6 the land's patterns (drawn per tile), then the regions'
        private static bool _stale = true;
        private static Field2D[] _fields = new Field2D[0];
        private static bool _flip;
        private static byte[] _windLow; private static int _lowW, _lowH; private static float _lowCell, _lowX0, _lowZ0;
        private static (Texture2D moist, Texture2D wind, float x0, float z0, float w, float h)? _climate;

        private static Dictionary<int, Where> _shows = new Dictionary<int, Where>();   // how much of a ground layer a region shows, by its fields

        private static float[] Weights(Vector2 at, float blend = 0f, float least = 0.01f)
        {
            var d = new float[All.Count]; float min = float.MaxValue;
            for (int i = 0; i < d.Length; i++)
            {
                var L = All[i].Line; float best = float.MaxValue;
                for (int k = 0; k < Mathf.Max(1, L.Length - 1); k++)
                {
                    Vector2 a = L[k], b = L[Mathf.Min(k + 1, L.Length - 1)], ab = b - a;
                    float t = ab.sqrMagnitude > 0f ? Mathf.Clamp01(Vector2.Dot(at - a, ab) / ab.sqrMagnitude) : 0f;
                    best = Mathf.Min(best, (at - a - ab * t).magnitude);
                }
                d[i] = best; min = Mathf.Min(min, best);
            }
            float sum = 0f;
            for (int i = 0; i < d.Length; i++) { d[i] = Mathf.Exp(-(d[i] - min) / (blend > 0f ? blend : Blend)); if (d[i] < least) d[i] = 0f; sum += d[i]; }
            for (int i = 0; i < d.Length; i++) d[i] /= sum;
            return d;
        }

        /// <summary>
        /// Ground tints for a tile. A tile's material has one tint per layer, so the colour steps at every tile edge; the steps
        /// are kept under what the eye makes out (author, 2027-01-01: "the borders between eco-regions appear very stark") by
        /// blending over colorBlend m, much wider than the fields, and each layer only between the regions that show it
        /// (colorShows): the gilsonite country's red thins out in patches instead of turning tan on the way.
        /// A region without a colour for a layer has the map's own.
        /// </summary>
        internal static Dictionary<int, Color> TintsAt(Vector2 middle, Func<int, Color> own)
        {
            var w = Weights(middle, ColorBlend, 0.0005f); var tints = new Dictionary<int, Color>();
            foreach (int layer in All.SelectMany(r => r.Tints.Keys).Distinct())
            {
                _shows.TryGetValue(layer, out var shows);
                Color c = Color.clear; float sum = 0f;
                for (int i = 0; i < w.Length; i++)
                {
                    if (w[i] <= 0f) continue;
                    float v = w[i];
                    if (shows != null)
                        v *= Mathf.Max(0.02f, shows.Base + shows.Terms.Sum(t => All[i].Fields.TryGetValue(t.field, out float a) ? t.k * a : 0f));
                    c += v * (All[i].Tints.TryGetValue(layer, out var t2) ? t2 : own(layer)); sum += v;
                }
                tints[layer] = c / sum;
            }
            return tints;
        }

        private static Texture2D Gray(int w, int h, byte[] px, string name)
        {
            var t = new Texture2D(w, h, TextureFormat.R8, false, true) { name = name, filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
            t.LoadRawTextureData(px); t.Apply(false, true);
            return t;
        }

        private static void LoadClimate()
        {
            if (_climate.HasValue) return;
            string path = Path.Combine(Loader.Context.ModDirectory, "climate.bin");
            using (var gz = new GZipStream(File.OpenRead(path), CompressionMode.Decompress))
            using (var r = new BinaryReader(new BufferedStream(gz, 1 << 16)))
            {
                if (new string(r.ReadChars(4)) != "UWCL" || r.ReadInt32() != 1) throw new InvalidDataException("climate.bin: not a version 1 file");
                int w = r.ReadInt32(), h = r.ReadInt32(); float x0 = r.ReadSingle(), z0 = r.ReadSingle(), c = r.ReadSingle();
                byte[] m = new byte[w * h], v = new byte[w * h], row = new byte[w * 2];
                const int Low = 4;
                _lowW = w / Low; _lowH = h / Low; _lowCell = c * Low; _lowX0 = x0; _lowZ0 = z0; _windLow = new byte[_lowW * _lowH];
                for (int y = 0; y < h; y++)
                {
                    for (int got = 0, n; got < row.Length; got += n) if ((n = r.Read(row, got, row.Length - got)) <= 0) throw new EndOfStreamException("climate.bin");
                    for (int x = 0; x < w; x++) { m[y * w + x] = row[2 * x]; v[y * w + x] = row[2 * x + 1]; }
                    if (y % Low == Low / 2 && y / Low < _lowH) for (int x = 0; x < _lowW; x++) _windLow[y / Low * _lowW + x] = row[2 * (x * Low + Low / 2) + 1];
                }
                _climate = (Gray(w, h, m, "U&W moisture"), Gray(w, h, v, "U&W wind"), x0, z0, w * c, h * c);
            }
        }

        /// <summary>Wind exposure, 0 to 1, for sizing trees (120 m cells).</summary>
        internal static float WindAt(float x, float z)
        {
            if (_windLow == null) return 0f;
            int i = (int)((x - _lowX0) / _lowCell), j = (int)((z - _lowZ0) / _lowCell);
            return i < 0 || j < 0 || i >= _lowW || j >= _lowH ? 0f : _windLow[j * _lowW + i] / 255f;
        }

        private static void Prepare()
        {
            if (!_stale) return;
            _stale = false;
            var clock = System.Diagnostics.Stopwatch.StartNew();
            Rivers.Forget();
            foreach (var f in _fields.Skip(Own)) if (f?.Tex) UnityEngine.Object.Destroy(f.Tex);
            _fields = new Field2D[_names.Length];
            try { LoadClimate(); }
            catch (Exception ex) { Loader.LogError("No climate (moisture and wind read 0): " + ex.Message); }
            if (_climate is var (moist, wind, cx, cz, cw, ch))
            {
                _fields[0] = new Field2D { Tex = moist, X0 = cx, Z0 = cz, W = cw, H = ch };
                _fields[1] = new Field2D { Tex = wind, X0 = cx, Z0 = cz, W = cw, H = ch };
            }
            var all = All.SelectMany(r => r.Line).ToArray();
            float x0 = all.Min(p => p.x) - 8000f, z0 = all.Min(p => p.y) - 8000f;
            int w = Mathf.CeilToInt((all.Max(p => p.x) + 8000f - x0) / Cell), h = Mathf.CeilToInt((all.Max(p => p.y) + 8000f - z0) / Cell);
            var px = new byte[_names.Length][];
            for (int f = Own; f < px.Length; f++) px[f] = new byte[w * h];
            System.Threading.Tasks.Parallel.For(0, h, y =>
            {
                for (int x = 0; x < w; x++)
                {
                    var wt = Weights(new Vector2(x0 + (x + 0.5f) * Cell, z0 + (y + 0.5f) * Cell));
                    for (int f = Own; f < px.Length; f++)
                    {
                        float v = 0f;
                        for (int i = 0; i < wt.Length; i++) if (wt[i] > 0f && All[i].Fields.TryGetValue(_names[f], out float a)) v += wt[i] * a;
                        px[f][y * w + x] = (byte)Mathf.RoundToInt(255f * Mathf.Clamp01(v));
                    }
                }
            });
            for (int f = Own; f < px.Length; f++) _fields[f] = new Field2D { Tex = Gray(w, h, px[f], "U&W " + _names[f]), X0 = x0, Z0 = z0, W = w * Cell, H = h * Cell };
            _flip = BlitFlips();
            Loader.Log($"Regions: {All.Count}, fields {string.Join(", ", _names)}; {w} x {h} cells, {clock.ElapsedMilliseconds} ms{(_flip ? "; blits flip here" : "")}");
        }

        /// <summary>Whether this machine's blit turns a picture over: the game's programs count rows from the south.</summary>
        private static bool BlitFlips()
        {
            var t = Gray(1, 2, new byte[] { 0, 255 }, "U&W flip test");
            var rt = RenderTexture.GetTemporary(new RenderTextureDescriptor(8, 8, UnityEngine.Experimental.Rendering.GraphicsFormat.R8_UNorm, 0));
            try
            {
                Graphics.Blit(t, rt);
                var q = AsyncGPUReadback.Request(rt); q.WaitForCompletion();
                if (q.hasError) { Loader.LogError("Regions: blit test failed; assuming rows from the south"); return false; }
                var d = q.GetData<byte>(); return d[0] > d[63];
            }
            finally { RenderTexture.ReleaseTemporary(rt); UnityEngine.Object.Destroy(t); }
        }

        private static Vector2 _origin; private static float _size; private static bool _have;
        internal static void At(Vector2 origin, float size) { _origin = origin; _size = size; _have = true; }

        /// <summary>Draws every field a program asked for into its slice. The raster has a rim of 2 cells round the tile.</summary>
        internal static void Fill(RenderTexture slices, BiomeSlotTable table, int resolution)
        {
            if (!_have || !On) return;
            _have = false;
            Prepare();
            RenderTexture tmp = null; var was = RenderTexture.active;
            try
            {
                float step = _size / (resolution - 2 * BiomeStampCompositor.GutterTexels), edge = BiomeStampCompositor.GutterTexels * step;
                var river = Rivers.Fields(_origin - Vector2.one * edge, step, resolution);
                for (int i = 0; i < _names.Length; i++)
                {
                    var f = _fields[i];
                    if (i >= Shore && i < Banks && river.HasValue)
                        f = new Field2D { Tex = Gray(resolution, resolution, i == Shore ? river.Value.shore : river.Value.side, "U&W river"), X0 = _origin.x - edge, Z0 = _origin.y - edge, W = step * resolution, H = step * resolution };
                    if (i == Banks && Fills.Tile(_origin, _size, out int fn) is byte[] fills)
                    {
                        float fc = _size / (fn - 2);
                        f = new Field2D { Tex = Gray(fn, fn, fills, "U&W fills"), X0 = _origin.x - fc, Z0 = _origin.y - fc, W = fc * fn, H = fc * fn };
                    }
                    if (i >= Lay && i < Own && Landforms.Tile(i - Lay, _origin, _size, out int ln) is byte[] lay)
                    {
                        float lc = _size / (ln - 2);
                        f = new Field2D { Tex = Gray(ln, ln, lay, "U&W landforms"), X0 = _origin.x - lc, Z0 = _origin.y - lc, W = lc * ln, H = lc * ln };
                    }
                    if (!table.TryGetSlice(new BiomeCode((byte)(FirstCode + i)), out int slice) || f == null) continue;
                    if (tmp == null)
                    {
                        tmp = RenderTexture.GetTemporary(new RenderTextureDescriptor(resolution, resolution, slices.graphicsFormat, 0) { sRGB = false });
                        tmp.filterMode = FilterMode.Point;
                    }
                    float cell = _size / (resolution - 2 * BiomeStampCompositor.GutterTexels), rim = BiomeStampCompositor.GutterTexels * cell, span = cell * resolution;
                    Vector2 scale = new Vector2(span / f.W, span / f.H), offset = new Vector2((_origin.x - rim - f.X0) / f.W, (_origin.y - rim - f.Z0) / f.H);
                    if (_flip) { offset.y += scale.y; scale.y = -scale.y; }
                    Graphics.Blit(f.Tex, tmp, scale, offset);
                    Graphics.CopyTexture(tmp, 0, 0, slices, slice, 0);
                    if (i >= Shore && i < Own) UnityEngine.Object.Destroy(f.Tex);
                }
            }
            finally { RenderTexture.active = was; if (tmp != null) RenderTexture.ReleaseTemporary(tmp); }
        }
    }

    /// <summary>Called just before the weight slices are built, in the same step: says which tile they are for.</summary>
    [HarmonyPatch(typeof(BiomeStampCompositor), nameof(BiomeStampCompositor.Composite))]
    internal static class RegionTilePatch
    {
        private static void Prefix(Vector2 tileOriginMeters, float tileDimensionMeters) => Regions.At(tileOriginMeters, tileDimensionMeters);
    }

    [HarmonyPatch(typeof(BiomeWeightSliceBuilder), nameof(BiomeWeightSliceBuilder.Build))]
    internal static class RegionSlicesPatch
    {
        private static bool _failed;

        private static void Postfix(RenderTexture __result, BiomeSlotTable table, int resolution)
        {
            try { Regions.Fill(__result, table, resolution); }
            catch (Exception ex) { if (!_failed) { _failed = true; Loader.LogError("Region fields failed; they read 0. " + ex); } }
        }
    }
}
