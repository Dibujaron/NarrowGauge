using System;
using System.Threading.Tasks;

namespace NarrowGaugeKitbash
{
    /// Pixel data for the generated cranks' textures (no Unity types, so tools can run it outside the game).
    ///
    /// Black-painted, oily cast iron at true scale both ways, in two parts along v:
    ///   Face: the side of a wheel, mapped straight on once (Tile metres across, no repeat within a wheel), so the
    ///         pattern has no direction and no seams. Repeats in u, clamped in v.
    ///   Edge: a strip EdgeWidth wide laid along the parts' real edges (PartBuilder.AddEdgeStrips), row 0 at the
    ///         edge itself, fading into the face's paint at the other side.
    /// Wear (0..1) ages both for Years of Service (FrameGrime): a dull brown-grey film, the oil drying out, rust
    /// starting at the edges and in a few patches on the faces. 0 is the look without that mod.
    /// Maps: albedo (sRGB), specular (rgb) + smoothness (a), occlusion (all channels), tangent-space normal
    /// (R = x, G = y, B = z, A = 255: unpacks right whether the shader reads RGB or AG).
    internal static class FrameTextureData
    {
        public const int W = 1024, H = 1024;
        public const float Tile = 1.4f;              // metres across the texture, both ways
        public const int FaceRows = 928, EdgeRow0 = 944, EdgeRow1 = 1016;
        public const float EdgeWidth = 0.016f;
        /// Half the height the face part covers, metres.
        public const float FaceHalf = 0.5f * FaceRows / H * Tile - 0.005f;
        public static float FaceV(float y) => (0.5f * FaceRows) / H + y / Tile;
        /// v for a point t (0..1) of the strip's width in from the edge.
        public static float EdgeV(float t) => (EdgeRow0 + 2f + t * (EdgeRow1 - EdgeRow0 - 4f)) / H;

        public sealed class Maps
        {
            public byte[] Albedo = new byte[W * H * 4], Spec = new byte[W * H * 4], Occlusion = new byte[W * H * 4], Normal = new byte[W * H * 4];
        }

        public static Maps Generate(float wear = 0f, int seed = 1907)
        {
            var m = new Maps();
            var height = new float[W * H]; // bump height in pixels, for the normal map
            Parallel.For(0, H, row =>
            {
                for (int x = 0; x < W; x++)
                {
                    float u = (x + 0.5f) / W, r, g, b, smooth, ao, bump;
                    if (row < (FaceRows + EdgeRow0) / 2) Face(seed, wear, u, (row + 0.5f) / H, out r, out g, out b, out smooth, out ao, out bump);
                    else Edge(seed, wear, u, Clamp01((row - EdgeRow0) / (float)(EdgeRow1 - EdgeRow0)), out r, out g, out b, out smooth, out ao, out bump);
                    int i = (row * W + x) * 4;
                    Put(m.Albedo, i, ToSrgb(r), ToSrgb(g), ToSrgb(b), 1f);
                    // Specular as stored bytes, like the stock frames' maps (~55 of 255). Not gamma-encoded: 0.2 through
                    // ToSrgb gave 124, about twice the specular, and turned the black paint shiny grey in game (2026-12-17).
                    float spec = 55f / 255f;
                    Put(m.Spec, i, spec, spec, spec, smooth);
                    Put(m.Occlusion, i, ao, ao, ao, 1f);
                    height[row * W + x] = bump;
                }
            });
            // Normal from the bump height: u wraps, v clamps.
            Parallel.For(0, H, row =>
            {
                for (int x = 0; x < W; x++)
                {
                    float hl = height[row * W + (x + W - 1) % W], hr = height[row * W + (x + 1) % W];
                    float hd = height[Math.Max(0, row - 1) * W + x], hu = height[Math.Min(H - 1, row + 1) * W + x];
                    float nx = -(hr - hl) * 0.5f, ny = -(hu - hd) * 0.5f, nz = 1f;
                    float len = (float)Math.Sqrt(nx * nx + ny * ny + nz * nz);
                    int i = (row * W + x) * 4;
                    Put(m.Normal, i, nx / len * 0.5f + 0.5f, ny / len * 0.5f + 0.5f, nz / len * 0.5f + 0.5f, 1f);
                }
            });
            return m;
        }

        // ---- the two parts -----------------------------------------------------------------------------------
        // Noise cells are per Tile, so 28 cells = 5 cm features, 280 = 5 mm.

        private static void Face(int seed, float wear, float u, float v, out float r, out float g, out float b, out float smooth, out float ao, out float bump)
        {
            float mottle = Fbm(seed, u, v, 14, 4);
            float grain = Fbm(seed + 11, u, v, 260, 2);        // sand-cast skin
            float oil = Smooth(0.44f, 0.66f, Fbm(seed + 71, u, v, 20, 4));
            float dust = Clamp01((mottle - 0.35f) * 1.4f) * (1f - 0.7f * oil) * 0.018f;
            Paint(mottle, dust, out r, out g, out b);
            smooth = Lerp(0.46f, 0.74f, oil) * (0.85f + 0.3f * grain);
            ao = 0.86f + 0.12f * mottle;
            bump = (grain - 0.5f) * 0.9f * (1f - 0.4f * oil);
            if (wear <= 0f) return;

            Film(seed, wear, u, v, ref r, ref g, ref b, ref smooth);
            float t = 0.80f - 0.12f * wear;
            float n = 0.8f * Fbm(seed + 173, u, v, 16, 5) + 0.2f * grain + 0.05f;
            float rust = Smooth(t, t + 0.09f, n) * Math.Min(1f, 0.35f + wear);
            Rust(rust, Fbm(seed + 163, u, v, 120, 3), ref r, ref g, ref b, ref smooth);
            bump += rust * grain * 0.8f;
        }

        /// t: 0 at the edge, 1 where the strip meets the face.
        private static void Edge(int seed, float wear, float u, float t, out float r, out float g, out float b, out float smooth, out float ao, out float bump)
        {
            float v = 3f + t * EdgeWidth / Tile;
            float grain = Fbm(seed + 11, u, v, 260, 2);
            float ragged = Fbm(seed + 51, u, v, 90, 4);
            Paint(0.5f, 0.004f, out r, out g, out b);
            smooth = 0.5f * (0.85f + 0.3f * grain);
            ao = 0.92f;
            bump = (grain - 0.5f) * 0.6f;
            // Paint rubbed through to dull metal in places, right at the edge.
            float bare = Smooth(0.50f, 0.66f, ragged - 0.45f * t) * (1f - 0.6f * wear);
            r = Lerp(r, 0.075f, bare); g = Lerp(g, 0.070f, bare); b = Lerp(b, 0.066f, bare);
            smooth = Lerp(smooth, 0.6f, bare);
            if (wear <= 0f) return;

            Film(seed, wear, u, v, ref r, ref g, ref b, ref smooth);
            float coarse = Fbm(seed + 173, u, v, 22, 3);
            float rust = Smooth(0.46f, 0.60f, 0.5f * ragged + 0.5f * coarse + 0.14f * wear - 0.42f * t) * Smooth(1f, 0.7f, t) * Math.Min(1f, 0.35f + wear);
            Rust(rust, Fbm(seed + 163, u, v, 120, 3), ref r, ref g, ref b, ref smooth);
            bump += rust * grain * 0.8f;
        }

        /// Near black, slightly warm, faintly mottled (the stock frames' albedo is 0..10 of 255), with a little road dust.
        private static void Paint(float mottle, float dust, out float r, out float g, out float b)
        {
            float k = 0.8f + 0.4f * mottle;
            r = Lerp(0.0055f * k, 0.16f, dust); g = Lerp(0.0050f * k, 0.13f, dust); b = Lerp(0.0045f * k, 0.10f, dust);
        }

        /// Soot and road dust dried on, uneven.
        private static void Film(int seed, float wear, float u, float v, ref float r, ref float g, ref float b, ref float smooth)
        {
            float film = Clamp01(wear * (0.6f + 0.5f * Fbm(seed + 151, u, v, 9, 4)));
            r = Lerp(r, 0.019f, film); g = Lerp(g, 0.017f, film); b = Lerp(b, 0.0165f, film);
            smooth *= 1f - 0.72f * wear;
        }

        private static void Rust(float rust, float tone, ref float r, ref float g, ref float b, ref float smooth)
        {
            float k = 0.35f + 0.9f * tone;
            r = Lerp(r, 0.080f * k, rust); g = Lerp(g, 0.029f * k, rust); b = Lerp(b, 0.011f * k, rust);
            smooth = Lerp(smooth, 0.08f, rust);
        }

        // ---- noise: value noise, periodic in u ---------------------------------------------------------------

        private static float Fbm(int seed, float u, float v, int cells, int octaves)
        {
            float sum = 0f, amp = 0.5f, norm = 0f;
            for (int o = 0; o < octaves; o++)
            {
                sum += amp * Value(seed + o * 131, u * cells, v * cells, cells);
                norm += amp; amp *= 0.5f; cells *= 2;
            }
            return sum / norm;
        }

        private static float Value(int seed, float x, float y, int period)
        {
            int x0 = (int)Math.Floor(x), y0 = (int)Math.Floor(y);
            float fx = x - x0, fy = y - y0;
            fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
            float a = Hash(seed, Mod(x0, period), y0), b = Hash(seed, Mod(x0 + 1, period), y0);
            float c = Hash(seed, Mod(x0, period), y0 + 1), d = Hash(seed, Mod(x0 + 1, period), y0 + 1);
            return Lerp(Lerp(a, b, fx), Lerp(c, d, fx), fy);
        }

        private static int Mod(int a, int n) => ((a % n) + n) % n;

        private static float Hash(int seed, int x, int y)
        {
            unchecked
            {
                uint h = (uint)seed * 0x9E3779B1u ^ (uint)x * 0x85EBCA77u ^ (uint)y * 0xC2B2AE3Du;
                h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
                return (h & 0xFFFFFF) / (float)0xFFFFFF;
            }
        }

        // ---- helpers -----------------------------------------------------------------------------------------

        private static float Lerp(float a, float b, float t) => a + (b - a) * t;
        private static float Clamp01(float x) => x < 0f ? 0f : x > 1f ? 1f : x;
        private static float Smooth(float e0, float e1, float x) { float t = Clamp01((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t); }
        private static float ToSrgb(float c) => c <= 0.0031308f ? 12.92f * c : 1.055f * (float)Math.Pow(c, 1 / 2.4) - 0.055f;

        private static void Put(byte[] a, int i, float r, float g, float b, float al)
        {
            a[i] = Byte(r); a[i + 1] = Byte(g); a[i + 2] = Byte(b); a[i + 3] = Byte(al);
        }

        private static byte Byte(float x) => (byte)(Clamp01(x) * 255f + 0.5f);
    }
}
