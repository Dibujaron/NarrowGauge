using System;
using System.Linq;
using HarmonyLib;
using Map.Runtime;
using Map.Runtime.Model;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

namespace UintahAndWestern
{
    /// <summary>
    /// High-desert look for the U&W map only. The base map is never touched: everything is applied
    /// to clones, and only while the active map is ours.
    ///
    /// Ground: the "Railroader Terrain" MicroSplat material samples 8 ground textures from
    /// Texture2DArrays (_Diffuse, _NormalSAO) with per-texture settings in _PerTexProps (32x32
    /// RGBAFloat, column = texture slice, row = property; row 1 = tint). We clone the material and
    /// rebuild those three with some slices replaced, GPU-side, by other slices of the game's own
    /// textures, so green grass becomes the game's buff gravel and tan sandy dirt.
    ///
    /// Trees: the game's trees are eastern conifers and hardwoods; none on our map for now.
    /// </summary>
    internal static class Desert
    {
        internal const string MapId = "dibujaron/uintah-and-western";

        internal static bool Active => Game.ActiveMapDefinition.Identifier == MapId;

        // Game slices (MicroSplatConfig_diff_tarray, 2026-12): 0 leaf litter, 1 ballast, 2 lawn grass,
        // 3 rock, 4 buff gravelly dirt, 5 same, 6 tan sandy dirt, 7 meadow grass.
        // SliceMap[dst] = src.
        private static readonly int[] SliceMap = { 6, 1, 4, 3, 4, 5, 6, 6 };

        private static Material _source;
        private static Material _desert;
        private static bool _failed;

        internal static Material For(Material source)
        {
            if (source == null || source.shader == null || source.shader.name != "Railroader Terrain") return source;
            if (source == _source) return _failed ? source : _desert;
            _source = source;
            _failed = false;
            try
            {
                _desert = Build(source);
                Loader.Log($"Desert terrain material built (slice map {string.Join(",", SliceMap)})");
                return _desert;
            }
            catch (Exception ex)
            {
                _failed = true;
                Loader.LogError("Could not build the desert terrain material; using the stock one. " + ex);
                return source;
            }
        }

        private static Material Build(Material source)
        {
            var mat = new Material(source) { name = source.name + " (U&W desert)" };
            mat.SetTexture("_Diffuse", RemapArray(source.GetTexture("_Diffuse") as Texture2DArray));
            mat.SetTexture("_NormalSAO", RemapArray(source.GetTexture("_NormalSAO") as Texture2DArray));
            if (source.GetTexture("_PerTexProps") is Texture2D props)
                mat.SetTexture("_PerTexProps", RemapProps(props));
            return mat;
        }

        private static Texture2DArray RemapArray(Texture2DArray src)
        {
            if (src == null) throw new InvalidOperationException("terrain material has no texture array");
            if (src.depth < SliceMap.Length) throw new InvalidOperationException($"{src.name} has {src.depth} slices, expected {SliceMap.Length}");
            var dst = new Texture2DArray(src.width, src.height, src.depth, src.graphicsFormat, TextureCreationFlags.MipChain, src.mipmapCount)
            {
                name = src.name + " (U&W)",
                filterMode = src.filterMode,
                wrapMode = src.wrapMode,
                anisoLevel = src.anisoLevel,
                mipMapBias = src.mipMapBias,
            };
            for (int s = 0; s < src.depth; s++)
                Graphics.CopyTexture(src, s < SliceMap.Length ? SliceMap[s] : s, dst, s);
            return dst;
        }

        private static Texture2D RemapProps(Texture2D src)
        {
            int w = src.width, h = src.height;
            Color[] px = ReadFloatPixels(src);
            var outPx = (Color[])px.Clone();
            for (int y = 0; y < h; y++)
                for (int s = 0; s < SliceMap.Length && s < w; s++)
                    outPx[y * w + s] = px[y * w + SliceMap[s]];
            var dst = new Texture2D(w, h, TextureFormat.RGBAFloat, false, true)
            {
                name = src.name + " (U&W)",
                filterMode = src.filterMode,
                wrapMode = src.wrapMode,
            };
            dst.SetPixels(outPx);
            dst.Apply(false, false);
            Loader.Log($"PerTexProps check: row0 col1 = {px[1].r} (expect 500), row1 col2 = {px[w + 2]} (expect ~0.90,0.84,0.63)");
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
            var px = tmp.GetPixels();
            UnityEngine.Object.Destroy(tmp);
            return px;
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

    [HarmonyPatch(typeof(MapProfile), nameof(MapProfile.ApplyTreeDetailPrototypes))]
    internal static class DesertVegetationPatch
    {
        private static bool _logged;

        private static void Prefix(MapProfile __instance, ref bool includeTrees)
        {
            if (!_logged)
            {
                _logged = true;
                Loader.Log("Profile trees: " + string.Join("; ", __instance.trees.Select(t => $"{(t.prefab ? t.prefab.name : "null")} band={t.prominenceBand} mask={t.biomeMask:X}")));
                Loader.Log("Profile details: " + string.Join("; ", __instance.details.Select(d => $"{(d.prefab ? d.prefab.name : "null")} band={d.prominenceBand} mask={d.biomeMask:X}")));
            }
            if (Desert.Active) includeTrees = false;
        }
    }
}
