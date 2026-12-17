using System;

namespace NarrowGaugeKitbash
{
    /// Pixel data for the generated outside frame's textures (no Unity types, so tools can run it outside the game).
    ///
    /// One atlas, tiling in u (TileMetres of frame per repeat), in bands along v:
    ///   Paint: black paint by height above the rail (v = height / PaintHeight): road dust and splash at the bottom,
    ///          fading out by about 0.6 m, faint vertical wash streaks, a few rust freckles, cleaner and glossier above.
    ///   Edge:  worn paint on the bevelled edges (steel showing through in places).
    ///   Oily:  journal boxes, cranks, nuts: black with glossy oil runs down the face.
    /// Maps: albedo (sRGB), specular (rgb) + smoothness (a), occlusion (all channels), tangent-space normal
    /// (R = x, G = y, B = z, A = 255: unpacks right whether the shader reads RGB or AG).
    internal static class FrameTextureData
    {
        public const int W = 256, H = 512;
        public const float TileMetres = 1.0f;
        public const float PaintHeight = 1.5f;
        // Bands, in rows (row 0 is v = 0).
        public const int PaintRow0 = 0, PaintRow1 = 384;
        public const int EdgeRow0 = 400, EdgeRow1 = 416;
        public const int OilRow0 = 432, OilRow1 = 512;
        public static float PaintV0 => (PaintRow0 + 0.5f) / H;
        public static float PaintV1 => (PaintRow1 - 0.5f) / H;
        public static float EdgeV => (EdgeRow0 + EdgeRow1) * 0.5f / H;
        public static float OilV0 => (OilRow0 + 4f) / H;  // keep a few rows off the band edges (mip bleed)
        public static float OilV1 => (OilRow1 - 4f) / H;

        public sealed class Maps
        {
            public byte[] Albedo = new byte[W * H * 4], Spec = new byte[W * H * 4], Occlusion = new byte[W * H * 4], Normal = new byte[W * H * 4];
        }

        public static Maps Generate(int seed = 1907)
        {
            var m = new Maps();
            var height = new float[W * H]; // bump height in pixels, for the normal map
            for (int row = 0; row < H; row++)
                for (int x = 0; x < W; x++)
                {
                    float u = (x + 0.5f) / W;
                    float r, g, b, smooth, ao, bump;
                    if (row < PaintRow1 + 8) Paint(seed, u, row, out r, out g, out b, out smooth, out ao, out bump);
                    else if (row < EdgeRow1 + 8) Edge(seed, u, row, out r, out g, out b, out smooth, out ao, out bump);
                    else Oil(seed, u, row, out r, out g, out b, out smooth, out ao, out bump);
                    int i = (row * W + x) * 4;
                    Put(m.Albedo, i, ToSrgb(r), ToSrgb(g), ToSrgb(b), 1f);
                    // Specular as stored bytes, like the stock frames' maps (~55 of 255). Not gamma-encoded: 0.2 through
                    // ToSrgb gave 124, about twice the specular, and turned the black paint shiny grey in game (2026-12-17).
                    float spec = 55f / 255f;
                    Put(m.Spec, i, spec, spec, spec, smooth);
                    Put(m.Occlusion, i, ao, ao, ao, 1f);
                    height[row * W + x] = bump;
                }
            // Normal from the bump height: u wraps, v clamps.
            for (int row = 0; row < H; row++)
                for (int x = 0; x < W; x++)
                {
                    float hl = height[row * W + (x + W - 1) % W], hr = height[row * W + (x + 1) % W];
                    float hd = height[Math.Max(0, row - 1) * W + x], hu = height[Math.Min(H - 1, row + 1) * W + x];
                    float nx = -(hr - hl) * 0.5f, ny = -(hu - hd) * 0.5f, nz = 1f;
                    float len = (float)Math.Sqrt(nx * nx + ny * ny + nz * nz);
                    int i = (row * W + x) * 4;
                    Put(m.Normal, i, nx / len * 0.5f + 0.5f, ny / len * 0.5f + 0.5f, nz / len * 0.5f + 0.5f, 1f);
                }
            return m;
        }

        // ---- bands -------------------------------------------------------------------------------------------

        private static void Paint(int seed, float u, int row, out float r, out float g, out float b, out float smooth, out float ao, out float bump)
        {
            float t = Clamp01((row - PaintRow0 + 0.5f) / (PaintRow1 - PaintRow0));
            float h = t * PaintHeight;                         // metres above the rail
            float v = row / (float)W;                          // same scale as u (1 unit = TileMetres)
            float mottle = Fbm(seed, u, v, 8, 4);              // broad blotches
            float fine = Fbm(seed + 11, u, v, 64, 3);          // grain
            float wash = Fbm(seed + 23, u, v * 0.12f, 48, 3);  // vertical streaks (stretched in v)

            // Dust: thick at the bottom, fading out by ~0.6 m, patchy; streaks reach higher.
            float dust = Smooth(0.62f, 0.02f, h) * (0.35f + 0.75f * mottle);
            dust += Smooth(1.3f, 0.1f, h) * Math.Max(0f, wash - 0.52f) * 1.6f;
            dust = Clamp01(dust * (0.85f + 0.3f * fine));

            // Paint: near black, slightly warm, faintly mottled (the stock frames' albedo is 0..10 of 255).
            float pr = 0.006f, pg = 0.0055f, pb = 0.005f;
            float pm = 0.8f + 0.4f * mottle;
            pr *= pm; pg *= pm; pb *= pm;
            // Road dust colour (linear): Uinta Basin tan-grey.
            float dr = 0.16f, dg = 0.13f, db = 0.10f;
            float k = dust * 0.32f;
            r = Lerp(pr, dr, k); g = Lerp(pg, dg, k); b = Lerp(pb, db, k);

            // Rust freckles: sparse, small, brown.
            float rust = Smooth(0.74f, 0.84f, Fbm(seed + 37, u, v, 32, 3)) * (0.5f + 0.5f * fine);
            r = Lerp(r, 0.07f, rust * 0.45f); g = Lerp(g, 0.035f, rust * 0.45f); b = Lerp(b, 0.018f, rust * 0.45f);

            smooth = Lerp(0.55f, 0.18f, Clamp01(dust * 1.2f + rust * 0.5f)) * (0.9f + 0.2f * fine);
            ao = 0.86f + 0.14f * mottle;
            bump = (fine - 0.5f) * 0.3f + rust * 0.5f; // orange peel, rust blisters
        }

        private static void Edge(int seed, float u, int row, out float r, out float g, out float b, out float smooth, out float ao, out float bump)
        {
            float v = row / (float)W;
            float wear = Smooth(0.35f, 0.65f, Fbm(seed + 51, u, v, 24, 3));
            // Worn to dull steel in places, paint elsewhere.
            r = Lerp(0.015f, 0.11f, wear); g = Lerp(0.014f, 0.105f, wear); b = Lerp(0.013f, 0.10f, wear);
            smooth = Lerp(0.5f, 0.68f, wear);
            ao = 1f;
            bump = 0f;
        }

        private static void Oil(int seed, float u, int row, out float r, out float g, out float b, out float smooth, out float ao, out float bump)
        {
            float v = row / (float)W;
            float runs = Fbm(seed + 71, u, v * 0.08f, 40, 3);   // drips, long in v
            float fine = Fbm(seed + 83, u, v, 64, 2);
            float oil = Smooth(0.42f, 0.7f, runs);
            float grime = Fbm(seed + 97, u, v, 12, 3);
            r = Lerp(0.010f, 0.016f, oil * grime); g = Lerp(0.009f, 0.013f, oil * grime); b = Lerp(0.008f, 0.010f, oil * grime);
            smooth = Lerp(0.42f, 0.86f, oil) * (0.92f + 0.16f * fine);
            ao = 0.82f + 0.12f * grime;
            bump = oil * 0.35f + (fine - 0.5f) * 0.2f;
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
            a[i] = (byte)Math.Round(Clamp01(r) * 255); a[i + 1] = (byte)Math.Round(Clamp01(g) * 255);
            a[i + 2] = (byte)Math.Round(Clamp01(b) * 255); a[i + 3] = (byte)Math.Round(Clamp01(al) * 255);
        }
    }
}
