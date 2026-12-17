using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// The generated outside frame's own material: a clone of the stock frame paint material (same shader,
    /// lighting and tint) wearing the textures from FrameTextureData, and the UV mapping that goes with them.
    internal static class FrameTextures
    {
        internal enum Surface { Paint, Edge, Oily }

        /// Off: the old single-texel colouring from the stock material (safety switch if the textures misbehave).
        internal static bool Enabled = true;

        private static Texture2D _albedo, _spec, _occlusion, _normal;
        private static readonly Dictionary<Material, Material> Clones = new Dictionary<Material, Material>();

        public static Material MaterialFor(Material source)
        {
            if (!Enabled || source == null) return source;
            if (Clones.TryGetValue(source, out Material m) && m != null) return m;
            EnsureTextures();
            m = new Material(source) { name = source.name + "_NarrowGaugeFrame" };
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
            _albedo = Make("NarrowGauge_FrameAlbedo", maps.Albedo, linear: false);
            _spec = Make("NarrowGauge_FrameSpecular", maps.Spec, linear: false);
            _occlusion = Make("NarrowGauge_FrameOcclusion", maps.Occlusion, linear: true);
            _normal = Make("NarrowGauge_FrameNormal", maps.Normal, linear: true);
        }

        private static Texture2D Make(string name, byte[] data, bool linear)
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
            t.Apply(updateMipmaps: true, makeNoLongerReadable: true);
            Object.DontDestroyOnLoad(t);
            return t;
        }

        /// UV for a generated vertex. Faces facing along z run their texture along x, the rest along z; Paint
        /// takes v from the height above the rail (railY in the same space as p), Oily folds a local
        /// coordinate into its band, Edge runs along the edge.
        public static Vector2 Uv(Vector3 p, Vector3 n, Surface surface, float railY)
        {
            float ax = Mathf.Abs(n.x), ay = Mathf.Abs(n.y), az = Mathf.Abs(n.z);
            float s = az > ax && az > ay ? p.x : p.z;
            float tile = FrameTextureData.TileMetres;
            switch (surface)
            {
                case Surface.Edge:
                    return new Vector2((p.x + p.y + p.z) / tile, FrameTextureData.EdgeV);
                case Surface.Oily:
                {
                    // Vertical faces: down the face (runs drip down); horizontal faces: across.
                    float t = ay > 0.7f ? p.x + 0.37f * p.z : p.y;
                    float span = (FrameTextureData.OilV1 - FrameTextureData.OilV0) * FrameTextureData.H / FrameTextureData.W * tile;
                    float f = Mathf.PingPong(t / span, 1f);
                    return new Vector2(s / tile + 0.31f, Mathf.Lerp(FrameTextureData.OilV0, FrameTextureData.OilV1, f));
                }
                default:
                {
                    float h = Mathf.Clamp01((p.y - railY) / FrameTextureData.PaintHeight);
                    return new Vector2(s / tile, Mathf.Lerp(FrameTextureData.PaintV0, FrameTextureData.PaintV1, h));
                }
            }
        }
    }
}
