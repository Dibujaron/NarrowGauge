using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using Map.Runtime.Model;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// The map's own trees (author, 2026-12-31: "We may also want to find our own realistic trees"): juniper, pinyon, cottonwood,
    /// aspen and snags from trees.bin (tools/trees.py). On our map each takes the place of a tree the game has and the Basin
    /// hasn't (desert.json "ownTrees": stock prefab name to ours); a copy of that prefab gets our meshes and textures on the
    /// game's own tree shader, so wind, light and GPU instancing work as for any other. The profile's list keeps its length
    /// and order, and other maps get the stock prefabs back.
    /// </summary>
    internal static class OwnTrees
    {
        private sealed class Model { public Mesh[] Lods; public Texture2D Far; public Texture2D[] Atlas; public float Height; }

        private static Dictionary<string, Model> _models;
        private static readonly Dictionary<string, GameObject> _made = new Dictionary<string, GameObject>();
        private static readonly Dictionary<MapProfile.Tree, GameObject> _stock = new Dictionary<MapProfile.Tree, GameObject>();
        private static GameObject _shelf;
        private static bool _failed;

        internal static void Apply(MapProfile profile, Dictionary<string, string> names, bool on)
        {
            foreach (var t in profile.trees)
            {
                if (!_stock.TryGetValue(t, out var stock)) { if (!t.prefab) continue; _stock[t] = stock = t.prefab; }
                GameObject want = stock;
                if (on && !_failed && names.TryGetValue(stock.name, out string name))
                    try { want = Make(name, stock) ?? stock; }
                    catch (Exception ex) { _failed = true; Loader.LogError("Our own trees failed; the game's instead. " + ex); }
                if (t.prefab != want) t.prefab = want;
            }
        }

        /// <summary>The bark material of one of the game's trees, for the cliffs (src/Cliffs.cs).</summary>
        internal static Material Bark => _stock.Values.Where(p => p && p.name.StartsWith("prefab_beech_tree")).Select(p => p.GetComponent<LODGroup>().GetLODs()[0].renderers.First(r => r)
            .sharedMaterials.FirstOrDefault(m => m && m.shader.name.Contains("Standard"))).FirstOrDefault(m => m);

        private static GameObject Make(string name, GameObject stock)
        {
            if (_made.TryGetValue(name, out var have) && have) return have;
            if (_models == null) Load();
            if (!_models.TryGetValue(name, out var m)) { Loader.LogError($"trees.bin has no {name}"); return null; }
            var stockLods = stock.GetComponent<LODGroup>().GetLODs();
            var near = stockLods[0].renderers.First(r => r).sharedMaterials; var last = stockLods[stockLods.Length - 1].renderers.First(r => r).sharedMaterials;
            Material leaf = near.FirstOrDefault(x => x && x.shader.name.Contains("Subsurface")) ?? near.Last(x => x), cross = last.Last(x => x);
            if (!_shelf) { _shelf = new GameObject("U&W trees") { hideFlags = HideFlags.DontSave }; _shelf.SetActive(false); UnityEngine.Object.DontDestroyOnLoad(_shelf); }
            var go = UnityEngine.Object.Instantiate(stock, _shelf.transform); go.name = name;
            go.transform.localPosition = Vector3.zero; go.transform.localRotation = Quaternion.identity; go.transform.localScale = Vector3.one;
            foreach (Transform c in go.transform.Cast<Transform>().ToArray()) UnityEngine.Object.DestroyImmediate(c.gameObject);
            Material body = Skin(leaf, name, m.Atlas[0], m.Atlas[1], m.Atlas[2], 0f), flat = Skin(cross, name + " far", m.Far, null, null, 2f);
            var lods = new LOD[4];
            float[] until = { 16f + 0.5f * m.Height, 45f + m.Height, 110f + 2f * m.Height, 760f };
            for (int i = 0; i < 4; i++)
            {
                var g = new GameObject($"{name}_LOD{i}") { layer = stock.layer }; g.transform.SetParent(go.transform, false);
                g.AddComponent<MeshFilter>().sharedMesh = m.Lods[i];
                var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = i == 3 ? flat : body;
                lods[i] = new LOD(m.Height / (1.155f * until[i]), new Renderer[] { r });
            }
            var group = go.GetComponent<LODGroup>(); group.SetLODs(lods); group.localReferencePoint = new Vector3(0f, 0.5f * m.Height, 0f); group.size = m.Height;
            Loader.Log($"Own tree {name} ({m.Height:0.0} m) in place of {stock.name}; {string.Join("/", m.Lods.Select(x => x.triangles.Length / 3))} triangles, shader {body.shader.name}");
            return _made[name] = go;
        }

        private static Material Skin(Material from, string name, Texture2D albedo, Texture2D normal, Texture2D mask, float cull)
        {
            var m = new Material(from) { name = name, hideFlags = HideFlags.DontSave };
            void Tex(string p, Texture t) { if (m.HasProperty(p)) m.SetTexture(p, t); }
            void Num(string p, float v) { if (m.HasProperty(p)) m.SetFloat(p, v); }
            Tex("_MainAlbedoTex", albedo); Tex("_MetaAlbedoTex", albedo); Tex("_MainNormalTex", normal); Tex("_MainShaderTex", mask);
            Num("_MainAlphaClipValue", 0.4f); Num("_Cutoff", 0.4f); Num("_RenderCull", cull); Num("_MainNormalValue", normal ? 1f : 0f);
            if (m.HasProperty("_MainColor")) m.SetColor("_MainColor", new Color(0.92f, 0.92f, 0.92f, 1f));
            return m;
        }

        private static void Load()
        {
            var clock = System.Diagnostics.Stopwatch.StartNew(); var all = new Dictionary<string, Model>();
            using (var gz = new GZipStream(File.OpenRead(Path.Combine(Loader.Context.ModDirectory, "trees.bin")), CompressionMode.Decompress))
            using (var ms = new MemoryStream())
            {
                gz.CopyTo(ms); ms.Position = 0;
                using (var r = new BinaryReader(ms))
                {
                    if (Encoding.ASCII.GetString(r.ReadBytes(4)) != "UWTR" || r.ReadInt32() != 1) throw new InvalidDataException("trees.bin: not a version 1 file");
                    byte[] Blob() => r.ReadBytes(r.ReadInt32());
                    for (int s = r.ReadInt32(); s > 0; s--)
                    {
                        string kind = Encoding.UTF8.GetString(Blob());
                        var atlas = new[] { Picture(Blob(), kind, false), Picture(Blob(), kind + " normal", true), Picture(Blob(), kind + " mask", true) };
                        for (int v = r.ReadInt32(); v > 0; v--)
                        {
                            string name = Encoding.UTF8.GetString(Blob());
                            var m = new Model { Atlas = atlas, Far = Picture(Blob(), name + " far", false), Lods = new Mesh[4] };
                            for (int l = 0; l < 4; l++) m.Lods[l] = ReadMesh(r, $"{name} LOD{l}");
                            m.Height = m.Lods[0].bounds.max.y; all[name] = m;
                        }
                    }
                }
            }
            _models = all;
            Loader.Log($"trees.bin: {all.Count} trees, {clock.ElapsedMilliseconds} ms");
        }

        // ImageConversionModule is built against a newer netstandard than this project compiles with, so it is called by name.
        private static readonly Func<Texture2D, byte[], bool, bool> _load = (Func<Texture2D, byte[], bool, bool>)Delegate.CreateDelegate(
            typeof(Func<Texture2D, byte[], bool, bool>), Type.GetType("UnityEngine.ImageConversion, UnityEngine.ImageConversionModule", true)
                .GetMethod("LoadImage", new[] { typeof(Texture2D), typeof(byte[]), typeof(bool) }));
        private static bool LoadImage(Texture2D t, byte[] png) => _load(t, png, false);

        private static Texture2D Picture(byte[] png, string name, bool linear)
        {
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, linear) { name = "U&W " + name, anisoLevel = 4, hideFlags = HideFlags.DontSave };
            if (!LoadImage(t, png)) throw new InvalidDataException("trees.bin: picture " + name);
            t.Compress(true); t.Apply(false, true); return t;
        }

        private static Mesh ReadMesh(BinaryReader r, string name)
        {
            int n = r.ReadInt32(), k = r.ReadInt32();
            float[] F(int c) { var b = r.ReadBytes(4 * c); var f = new float[c]; Buffer.BlockCopy(b, 0, f, 0, b.Length); return f; }
            float[] p = F(3 * n), q = F(3 * n), t = F(4 * n); byte[] col = r.ReadBytes(4 * n); float[] uv = F(2 * n); var idx = new int[k]; Buffer.BlockCopy(r.ReadBytes(4 * k), 0, idx, 0, 4 * k);
            var V = new Vector3[n]; var N = new Vector3[n]; var T = new Vector4[n]; var C = new Color32[n]; var U = new Vector2[n];
            for (int i = 0; i < n; i++)
            {
                V[i] = new Vector3(p[3 * i], p[3 * i + 1], p[3 * i + 2]); N[i] = new Vector3(q[3 * i], q[3 * i + 1], q[3 * i + 2]);
                T[i] = new Vector4(t[4 * i], t[4 * i + 1], t[4 * i + 2], t[4 * i + 3]); C[i] = new Color32(col[4 * i], col[4 * i + 1], col[4 * i + 2], col[4 * i + 3]); U[i] = new Vector2(uv[2 * i], uv[2 * i + 1]);
            }
            var m = new Mesh { name = name, hideFlags = HideFlags.DontSave, vertices = V, normals = N, tangents = T, colors32 = C, uv = U, uv2 = U, uv3 = U };
            m.triangles = idx; m.RecalculateBounds(); return m;
        }
    }
}
