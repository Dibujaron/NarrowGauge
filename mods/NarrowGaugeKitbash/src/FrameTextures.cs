using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// The generated cranks' own material: a clone of the stock frame paint material (same shader,
    /// lighting and tint) wearing the textures from FrameTextureData, and the UV mapping that goes with them.
    internal static class FrameTextures
    {
        internal enum Surface { Face, Edge }

        /// Off: the old single-texel colouring from the stock material (safety switch if the textures misbehave).
        internal static bool Enabled = true;

        internal const string MaterialSuffix = "_NarrowGaugeFrame";

        private static Texture2D _albedo, _spec, _occlusion, _normal;
        private static readonly Dictionary<Material, Material> Clones = new Dictionary<Material, Material>();

        public static Material MaterialFor(Material source)
        {
            if (!Enabled || source == null) return source;
            if (Clones.TryGetValue(source, out Material m) && m != null) return m;
            EnsureTextures();
            m = new Material(source) { name = source.name + MaterialSuffix };
            var set = new List<string>();
            void Tex(string prop, Texture2D t) { if (m.HasProperty(prop)) { m.SetTexture(prop, t); m.SetTextureScale(prop, Vector2.one); m.SetTextureOffset(prop, Vector2.zero); set.Add(prop); } }
            Tex("_MainTex", _albedo); Tex("_BaseMap", _albedo);
            Tex("_SpecGlossMap", _spec);
            Tex("_OcclusionMap", _occlusion);
            Tex("_BumpMap", _normal);
            if (m.HasProperty("_BumpScale")) m.SetFloat("_BumpScale", 1f);
            if (m.HasProperty("_OcclusionStrength")) m.SetFloat("_OcclusionStrength", 1f);
            foreach (string kw in new[] { "_NORMALMAP", "_SPECGLOSSMAP", "_OCCLUSIONMAP" }) m.EnableKeyword(kw);
            Clones[source] = m;
            Loader.Log($"Frame material from {source.name}: shader {source.shader?.name}, textures set {string.Join(",", set)}; all texture slots: {string.Join(",", m.GetTexturePropertyNames())}");
            return m;
        }

        private static void EnsureTextures()
        {
            if (_albedo != null) return;
            FrameTextureData.Maps maps = FrameTextureData.Generate();
            _albedo = Make("NarrowGauge_FrameAlbedo", maps.Albedo, linear: false, compress: false);
            _spec = Make("NarrowGauge_FrameSpecular", maps.Spec, linear: false);
            _occlusion = Make("NarrowGauge_FrameOcclusion", maps.Occlusion, linear: true);
            _normal = Make("NarrowGauge_FrameNormal", maps.Normal, linear: true, compress: false);
        }

        // The aged versions (FrameGrime), baked the first time a step is wanted, off the main thread.
        private static readonly Task<FrameTextureData.Maps>[] Baking = new Task<FrameTextureData.Maps>[FrameGrime.Steps + 1];
        private static readonly Texture2D[] AgedAlbedo = new Texture2D[FrameGrime.Steps + 1], AgedSpec = new Texture2D[FrameGrime.Steps + 1];

        /// The albedo and specular maps for a wear step (0 = as built); false while they are still being baked.
        public static bool TryGetAged(int step, out Texture2D albedo, out Texture2D spec)
        {
            EnsureTextures();
            albedo = _albedo; spec = _spec;
            if (step <= 0) return true;
            if (AgedAlbedo[step] == null)
            {
                Task<FrameTextureData.Maps> bake = Baking[step] ?? (Baking[step] = Task.Run(() => FrameTextureData.Generate(step / (float)FrameGrime.Steps)));
                if (!bake.IsCompleted) return false;
                AgedAlbedo[step] = Make("NarrowGauge_FrameAlbedo_" + step, bake.Result.Albedo, linear: false, compress: false);
                AgedSpec[step] = Make("NarrowGauge_FrameSpecular_" + step, bake.Result.Spec, linear: false);
                Baking[step] = null;
            }
            albedo = AgedAlbedo[step]; spec = AgedSpec[step];
            return true;
        }

        /// compress: not for the albedo, whose near-blacks come out green in DXT's 5-6-5 colours.
        private static Texture2D Make(string name, byte[] data, bool linear, bool compress = true)
        {
            var t = new Texture2D(FrameTextureData.W, FrameTextureData.H, TextureFormat.RGBA32, mipChain: true, linear: linear)
            {
                name = name,
                wrapModeU = TextureWrapMode.Repeat,
                wrapModeV = TextureWrapMode.Clamp,
                filterMode = FilterMode.Trilinear,
                anisoLevel = 4,
            };
            var px = new Color32[data.Length / 4];
            for (int i = 0; i < px.Length; i++) px[i] = new Color32(data[4 * i], data[4 * i + 1], data[4 * i + 2], data[4 * i + 3]);
            t.SetPixels32(px);
            t.Apply(updateMipmaps: true, makeNoLongerReadable: false);
            if (compress) t.Compress(highQuality: false);
            t.Apply(updateMipmaps: false, makeNoLongerReadable: true);
            Object.DontDestroyOnLoad(t);
            return t;
        }

        /// UV for a generated vertex, p in axle space. Faces take the wheel's side straight on (z across, y up), shrunk
        /// for a wheel bigger than the texture covers; parts running along x (rims, the axle) slide diagonally over
        /// it instead, so they don't smear. Chamfers take the edge strip near its worn side.
        public static Vector2 Uv(Vector3 p, Vector3 n, Surface surface, float wheelRadius)
        {
            float tile = FrameTextureData.Tile;
            if (surface == Surface.Edge) return new Vector2((p.x + p.y + p.z) / tile, FrameTextureData.EdgeV(0.2f));
            float k = Mathf.Min(1f, FrameTextureData.FaceHalf / Mathf.Max(0.1f, wheelRadius));
            float slide = 0.7f * p.x * (1f - Mathf.Abs(n.x));
            return new Vector2((p.z * k + slide) / tile + 0.5f, FrameTextureData.FaceV(Mathf.Clamp(p.y * k + slide, -FrameTextureData.FaceHalf, FrameTextureData.FaceHalf)));
        }
    }
}
