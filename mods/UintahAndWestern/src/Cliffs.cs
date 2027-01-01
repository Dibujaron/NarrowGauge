using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using HarmonyLib;
using Map.Runtime;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;

namespace UintahAndWestern
{
    /// <summary>
    /// Rock on the steep faces (author, 2026-12-31: "this rocky pattern looks great(!) but it appears stretched"). The game's
    /// terrain shader lays every texture from straight above and has no side projection, so a cliff smears it. Here each tile
    /// gets a mesh over its steep, rock-painted ground, a little proud of it, with the same rock picture laid from the side.
    /// Toward its rim the mesh sinks below the terrain, so the edge follows the ground with no seam to hide.
    /// desert.json "cliffs": { slope: [from, to] degrees, out: m proud, relief: m of bulges, repeat: m the
    /// game's rock picture covers, tall: how much higher than wide it is drawn, color: multiplier }.
    /// </summary>
    internal static class Cliffs
    {
        internal sealed class Settings { public float From = 38f, To = 50f, Out = 0.12f, Relief = 1.4f, Repeat = 7.46f, Tall = 1.5f, Color = 1f; }

        private const int Step = 2;                     // height samples per mesh cell (about 2 m)
        private static Material _material;
        private static Texture _madeFrom;
        private static bool _failed;
        private static int _logged;

        internal static void Request(MapTerrain tile)
        {
            var old = tile.transform.Find("U&W cliffs");
            if (old) UnityEngine.Object.Destroy(old.gameObject);
            var set = Desert.Settings.Cliffs;
            if (_failed || set == null || !Desert.Active) return;
            var terrain = tile.terrain; var td = terrain ? terrain.terrainData : null;
            if (!td || td.alphamapTextureCount == 0) return;
            var at = tile.TilePosition; var splat = td.GetAlphamapTexture(0);
            AsyncGPUReadback.Request(splat, 0, TextureFormat.RGBA32, q =>
            {
                try
                {
                    if (q.hasError || !tile || tile.TilePosition != at || !td) return;
                    var px = q.GetData<Color32>(); int w = splat.width; var rock = new byte[px.Length]; bool any = false;
                    for (int i = 0; i < rock.Length; i++) { rock[i] = px[i].a; any |= rock[i] > 100; }
                    if (!any) return;
                    int n = td.heightmapResolution; var H = td.GetHeights(0, 0, n, n); Vector3 size = td.size;
                    // tunnel mouths are holes in the terrain: nothing of ours across them, and no bulges beside them
                    var holes = new List<Vector2>();
                    if (tile.HasHoles)
                    {
                        int hn = td.holesResolution; var open = td.GetHoles(0, 0, hn, hn); float per = size.x / hn;
                        for (int z = 0; z < hn; z++) for (int x = 0; x < hn; x++) if (!open[z, x]) holes.Add(new Vector2((x + 0.5f) * per, (z + 0.5f) * per));
                    }
                    var go = new GameObject("U&W cliffs") { layer = tile.gameObject.layer, hideFlags = HideFlags.DontSave };
                    go.transform.SetParent(tile.transform, false);
                    var skin = go.AddComponent<CliffSkin>(); skin.Owner = tile; skin.At = at;
                    skin.Work = Task.Run(() => Build(H, n, size, rock, w, new Vector2(at.x * size.x, at.y * size.z), holes, set));
                }
                catch (Exception ex) { Fail(ex); }
            });
        }

        internal static void Fail(Exception ex)
        {
            if (!_failed) Loader.LogError("Cliff rock failed; the terrain's own. " + ex);
            _failed = true;
        }

        internal sealed class Shape { public Vector3[] P, N; public Vector4[] T; public Vector2[] U; public Color32[] C; public int[] I; public long Ms; }

        private static float Ramp(float a, float b, float v) { v = Mathf.Clamp01((v - a) / (b - a)); return v * v * (3f - 2f * v); }

        private static Shape Build(float[,] H, int n, Vector3 size, byte[] rock, int rw, Vector2 origin, List<Vector2> holes, Settings s)
        {
            var clock = System.Diagnostics.Stopwatch.StartNew();
            int m = (n - 1) / Step + 1; float cell = size.x / (m - 1);
            float Y(int x, int z) => H[Mathf.Clamp(z, 0, m - 1) * Step, Mathf.Clamp(x, 0, m - 1) * Step] * size.y;
            var cover = new float[m * m]; var normal = new Vector3[m * m]; var broad = new Vector3[m * m];
            for (int z = 0; z < m; z++)
                for (int x = 0; x < m; x++)
                {
                    int x0 = Mathf.Max(x - 1, 0), x1 = Mathf.Min(x + 1, m - 1), z0 = Mathf.Max(z - 1, 0), z1 = Mathf.Min(z + 1, m - 1);
                    float gx = (Y(x1, z) - Y(x0, z)) / ((x1 - x0) * cell), gz = (Y(x, z1) - Y(x, z0)) / ((z1 - z0) * cell);
                    normal[z * m + x] = new Vector3(-gx, 1f, -gz).normalized;
                    float deg = Mathf.Atan(Mathf.Sqrt(gx * gx + gz * gz)) * Mathf.Rad2Deg;
                    int rx = Mathf.Clamp(x * (rw - 1) / (m - 1), 0, rw - 1), rz = Mathf.Clamp(z * (rw - 1) / (m - 1), 0, rw - 1);
                    cover[z * m + x] = Ramp(s.From, s.To, deg) * Ramp(0.25f, 0.6f, rock[rz * rw + rx] / 255f);
                }
            for (int z = 0; z < m; z++)
                for (int x = 0; x < m; x++)
                {
                    Vector3 sum = Vector3.zero;             // which way the face looks, over about 15 m, so the picture's side holds
                    for (int j = -4; j <= 4; j += 2) for (int i = -4; i <= 4; i += 2) sum += normal[Mathf.Clamp(z + j, 0, m - 1) * m + Mathf.Clamp(x + i, 0, m - 1)];
                    broad[z * m + x] = sum;
                }
            // how far inside a big face: a railway cut is a strip a few metres wide on the plan and stays flat, a cliff gets its ledges
            var big = new float[m * m];
            for (int z = 0; z < m; z++)
                for (int x = 0; x < m; x++)
                {
                    float sum = 0f;
                    for (int j = -6; j <= 6; j += 3) for (int i = -6; i <= 6; i += 3) sum += cover[Mathf.Clamp(z + j, 0, m - 1) * m + Mathf.Clamp(x + i, 0, m - 1)];
                    big[z * m + x] = Ramp(0.35f, 0.8f, sum / 25f);
                }
            var mouth = new bool[m * m];        // cells at a tunnel mouth
            foreach (var h in holes)
            {
                int hx = (int)(h.x / cell), hz = (int)(h.y / cell), reach = Mathf.CeilToInt(14f / cell);
                for (int z = Mathf.Max(0, hz - reach); z <= Mathf.Min(m - 1, hz + reach); z++)
                    for (int x = Mathf.Max(0, hx - reach); x <= Mathf.Min(m - 1, hx + reach); x++)
                    {
                        float away = new Vector2(x * cell - h.x, z * cell - h.y).magnitude;
                        big[z * m + x] = Mathf.Min(big[z * m + x], Ramp(5f, 14f, away));
                        cover[z * m + x] = Mathf.Min(cover[z * m + x], Ramp(5f, 9f, away));       // sinks under the ground before the cut
                        // 5 m clear of the opening: on a near-sheer face one cell reaches from the rails to far above the bore
                        if (new Vector2((x + 0.5f) * cell - h.x, (z + 0.5f) * cell - h.y).magnitude < 5f) mouth[z * m + x] = true;
                    }
            }
            float Noise(float a, float b) => Mathf.PerlinNoise(a + 1000f, b + 1000f);
            // the same beds all over the map: level, wandering a little; 0 soft and set back, 1 hard and standing out
            float Bed(float wx, float y, float wz)
            {
                float h = y + 7f * Noise(wx * 0.006f, wz * 0.006f) + 1.6f * Noise(wx * 0.05f, wz * 0.05f);
                return 0.6f * Noise(h * 0.13f, 3.7f) + 0.4f * Noise(h * 0.41f, 9.1f);
            }
            var outward = new float[m * m]; var light = new float[m * m];
            for (int z = 0; z < m; z++)
                for (int x = 0; x < m; x++)
                {
                    int k = z * m + x; if (cover[k] <= 0f) continue;
                    float wx = origin.x + x * cell, wz = origin.y + z * cell, y = Y(x, z); Vector3 b = broad[k].normalized;
                    float along = Mathf.Abs(b.x) > Mathf.Abs(b.z) ? wz : wx;
                    float bed = Ramp(0.35f, 0.65f, Bed(wx, y, wz)), rib = Ramp(0.3f, 0.7f, Noise(along * 0.085f, y * 0.012f)), lump = Noise(wx * 0.21f + y * 0.17f, wz * 0.21f - y * 0.11f);
                    outward[k] = s.Out + 0.18f * lump + s.Relief * big[k] * (0.45f * bed + 0.35f * rib + 0.2f * lump);
                    float stain = Ramp(0.5f, 0.75f, Noise(along * 0.16f + 40f, y * 0.018f)), patch = Noise(wx * 0.018f + y * 0.02f + 7f, wz * 0.018f + 19f);
                    light[k] = Mathf.Clamp01(0.22f + 0.5f * bed + 0.45f * (patch - 0.5f) + 0.22f * rib - 0.3f * stain + 0.12f * (lump - 0.5f));
                }
            var P = new List<Vector3>(); var C = new List<Color32>(); var N = new List<Vector3>(); var T = new List<Vector4>(); var U = new List<Vector2>(); var I = new List<int>();
            var index = new Dictionary<int, int>();
            int Vertex(int x, int z, int side)
            {
                int key = (z * m + x) * 2 + side;
                if (index.TryGetValue(key, out int have)) return have;
                float c = cover[z * m + x], wx = origin.x + x * cell, wz = origin.y + z * cell, y = Y(x, z); Vector3 nn = normal[z * m + x];
                P.Add(new Vector3(x * cell, y, z * cell) + nn * Mathf.Lerp(-0.9f, outward[z * m + x], c));
                C.Add(new Color32(0, (byte)(255f * light[z * m + x]), 0, 0));
                // side 0 looks along x (the picture runs along z), side 1 along z
                // it never turns round along a face (a gully would squeeze it into planks); only the light's hand does
                Vector3 tan = side == 0 ? new Vector3(0f, 0f, 1f) : new Vector3(1f, 0f, 0f); float hand = side == 0 ? (nn.x < 0f ? 1f : -1f) : (nn.z < 0f ? -1f : 1f);
                N.Add(nn); Vector3 t = (tan - nn * Vector3.Dot(tan, nn)).normalized; T.Add(new Vector4(t.x, t.y, t.z, hand));
                float along = side == 0 ? wz : wx, drift = 2.2f * Mathf.PerlinNoise(wx * 0.02f + 11f, wz * 0.02f + y * 0.03f + 71f);
                U.Add(new Vector2((along + drift) / (Blocks * s.Repeat), (y + drift) / (Blocks * s.Repeat * s.Tall)));
                return index[key] = P.Count - 1;
            }
            for (int z = 0; z < m - 1; z++)
                for (int x = 0; x < m - 1; x++)
                {
                    int a = z * m + x; if (mouth[a]) continue;
                    if (Mathf.Max(Mathf.Max(cover[a], cover[a + 1]), Mathf.Max(cover[a + m], cover[a + m + 1])) < 0.02f) continue;
                    Vector3 b = broad[a] + broad[a + 1] + broad[a + m] + broad[a + m + 1]; // the cell's own slope: its corners' normals take in the neighbours, and on a sheer edge point elsewhere
                    float h0 = Y(x, z), h1 = Y(x + 1, z), h2 = Y(x, z + 1), h3 = Y(x + 1, z + 1), ax = Mathf.Abs(h1 + h3 - h0 - h2), az = Mathf.Abs(h2 + h3 - h0 - h1); if (ax < 1.7f * az && az < 1.7f * ax) { ax = Mathf.Abs(b.x); az = Mathf.Abs(b.z); }     // near 45 degrees the wider face decides
                    int side = ax >= az ? 0 : 1;
                    int v0 = Vertex(x, z, side), v1 = Vertex(x + 1, z, side), v2 = Vertex(x, z + 1, side), v3 = Vertex(x + 1, z + 1, side);
                    I.Add(v0); I.Add(v2); I.Add(v1); I.Add(v1); I.Add(v2); I.Add(v3);
                }
            // light the ledges: normals of the finished shape, shared where a picture's side changes so no crease shows there
            var at = new Dictionary<int, Vector3>(); var keyOf = new int[P.Count]; foreach (var kv in index) keyOf[kv.Value] = kv.Key >> 1;
            for (int i = 0; i < I.Count; i += 3)
            {
                Vector3 f = Vector3.Cross(P[I[i + 1]] - P[I[i]], P[I[i + 2]] - P[I[i]]);
                for (int k = 0; k < 3; k++) { int q = keyOf[I[i + k]]; at.TryGetValue(q, out var sum); at[q] = sum + f; }
            }
            for (int i = 0; i < N.Count; i++) N[i] = Vector3.Slerp(N[i], at[keyOf[i]].normalized, 0.85f * cover[keyOf[i]]);
            return new Shape { C = C.ToArray(), P = P.ToArray(), N = N.ToArray(), T = T.ToArray(), U = U.ToArray(), I = I.ToArray(), Ms = clock.ElapsedMilliseconds };
        }

        internal static void Show(CliffSkin skin, Shape s)
        {
            if (s.I.Length == 0) return;
            var terrain = skin.Owner.terrain; var ground = terrain.materialTemplate;
            var mesh = new Mesh { name = "U&W cliffs " + skin.At, indexFormat = IndexFormat.UInt32, hideFlags = HideFlags.DontSave, vertices = s.P, normals = s.N, tangents = s.T, uv = s.U, uv2 = s.U, uv3 = s.U, colors32 = s.C };
            mesh.triangles = s.I; mesh.RecalculateBounds(); mesh.UploadMeshData(true); skin.Mesh = mesh;
            skin.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = skin.gameObject.AddComponent<MeshRenderer>(); r.sharedMaterial = Rock(ground); r.shadowCastingMode = ShadowCastingMode.Off;
            r.renderingLayerMask = terrain.renderingLayerMask;
            var tint = Desert.RockTint(skin.At, terrain.terrainData.size.x); float k = Desert.Settings.Cliffs?.Color ?? 1f;
            var block = new MaterialPropertyBlock(); block.SetColor("_MainColor", new Color(tint.r * k, tint.g * k, tint.b * k).gamma); r.SetPropertyBlock(block);
            if (_logged++ < 5) Loader.Log($"Cliffs on tile {skin.At}: {s.I.Length / 3} triangles, {s.Ms} ms beside the game");
        }

        /// <summary>The terrain's own rock, slice 3 of its picture arrays, on the game's tree-bark shader, which takes shade from the mesh.</summary>
        private static Material Rock(Material ground)
        {
            var albedo = ground.GetTexture("_Diffuse") as Texture2DArray; var packed = ground.GetTexture("_NormalSAO") as Texture2DArray;
            if (_material && _madeFrom == albedo) return _material;
            var bark = OwnTrees.Bark;
            if (!bark || !albedo || !packed) throw new InvalidOperationException($"bark material {(bark ? "found" : "missing")}, arrays {(albedo ? "found" : "missing")}/{(packed ? "found" : "missing")}");
            int slice = Desert.Settings.SliceMap.Length > 3 ? Desert.Settings.SliceMap[3] : 3;
            var clock = System.Diagnostics.Stopwatch.StartNew();
            var (a, normals) = Bake(Read(albedo, slice, true), Read(packed, slice, false));
            Loader.Log($"Cliff rock picture made in {clock.ElapsedMilliseconds} ms");
            var mask = new Texture2D(4, 4, TextureFormat.RGBA32, false, true) { name = "U&W cliff mask", hideFlags = HideFlags.DontSave };
            mask.SetPixels32(Enumerable.Repeat(new Color32(0, 255, 0, 30), 16).ToArray()); mask.Apply(false, true);
            var m = new Material(bark) { name = "U&W cliff rock", hideFlags = HideFlags.DontSave };
            void Num(string p, float v) { if (m.HasProperty(p)) m.SetFloat(p, v); }
            void Col(string p, Color v) { if (m.HasProperty(p)) m.SetColor(p, v); }
            m.SetTexture("_MainAlbedoTex", a); m.SetTexture("_MainNormalTex", normals); m.SetTexture("_MainShaderTex", mask); if (m.HasProperty("_MetaAlbedoTex")) m.SetTexture("_MetaAlbedoTex", a);
            Num("_MainNormalValue", 1.2f); Num("_SecondIntensityValue", 0f);
            foreach (var p in new[] { "_MotionIntensityValue", "_MotionBaseIntensityValue", "_MotionSmallIntensityValue", "_MotionTinyIntensityValue" }) Num(p, 0f);   // rock doesn't sway
            // the tree shader's shade colours, chosen by vertex green: beds, stains and weathering across the whole face
            Col("_OcclusionColorTwo", new Color(0.42f, 0.36f, 0.34f)); Col("_OcclusionColorOne", new Color(1f, 0.98f, 0.94f));
            _madeFrom = albedo; return _material = m;
        }

        private const int Source = 1024, Blocks = 4;    // the made picture is 4 x 4 of the game's, 30 m before it repeats

        private static Color32[] Read(Texture2DArray from, int slice, bool srgb)
        {
            var rt = RenderTexture.GetTemporary(new RenderTextureDescriptor(Source, Source, srgb ? GraphicsFormat.R8G8B8A8_SRGB : GraphicsFormat.R8G8B8A8_UNorm, 0)); var was = RenderTexture.active;
            try
            {
                Graphics.Blit(from, rt, Vector2.one, Vector2.zero, slice, 0);
                var q = AsyncGPUReadback.Request(rt, 0, srgb ? GraphicsFormat.R8G8B8A8_SRGB : GraphicsFormat.R8G8B8A8_UNorm); q.WaitForCompletion();
                if (q.hasError) throw new InvalidOperationException("rock picture read back failed");
                return q.GetData<Color32>().ToArray();
            }
            finally { RenderTexture.active = was; RenderTexture.ReleaseTemporary(rt); }
        }

        /// <summary>One picture repeated up a cliff reads as scales. So: pieces of it from random places, each fading into the
        /// next where the stones meet (the brighter pixel wins), with slow light and dark over it, all wrapping at the edges.
        /// The terrain packs smoothness and shade in with the normal (x in alpha, y in green); the lit shader wants red full.</summary>
        private static (Texture2D, Texture2D) Bake(Color32[] rock, Color32[] bumps)
        {
            const int N = Source * Blocks, G = 7; const float Piece = (float)N / G;
            var rng = new System.Random(1888); var ox = new int[G * G]; var oy = new int[G * G]; var shade = new float[G * G];
            for (int i = 0; i < G * G; i++) { ox[i] = rng.Next(Source); oy[i] = rng.Next(Source); shade[i] = 0.84f + 0.32f * (float)rng.NextDouble(); }
            double total = 0; foreach (var c in rock) total += c.r + c.g + c.b; float mean = (float)(total / rock.Length / 3.0);
            (float l, float x, float y) Wide(float x, float y)      // the same rock, magnified
            {
                int x0 = Mathf.FloorToInt(x), y0 = Mathf.FloorToInt(y); float u = x - x0, v = y - y0, l = 0f, nx = 0f, ny = 0f;
                for (int k = 0; k < 4; k++)
                {
                    int i = ((y0 + (k >> 1)) & (Source - 1)) * Source + ((x0 + (k & 1)) & (Source - 1)); float w = ((k & 1) == 0 ? 1f - u : u) * ((k >> 1) == 0 ? 1f - v : v);
                    l += w * (rock[i].r + rock[i].g + rock[i].b) / 3f; nx += w * bumps[i].a; ny += w * bumps[i].g;
                }
                return (l / mean, nx - 128f, ny - 128f);
            }
            var A = new Color32[N * N]; var B = new Color32[N * N];
            Parallel.For(0, N, y =>
            {
                for (int x = 0; x < N; x++)
                {
                    // the pieces' borders wander, so no grid shows
                    float fx = (x + 90f * Mathf.Sin(6.2831853f * (3f * y / N)) + 60f * Mathf.Sin(6.2831853f * (5f * y / N + 2f * x / N))) / Piece + G, fy = (y + 90f * Mathf.Sin(6.2831853f * (3f * x / N + 0.3f)) + 60f * Mathf.Sin(6.2831853f * (4f * x / N - 2f * y / N))) / Piece + G;
                    int cx = Mathf.FloorToInt(fx), cy = Mathf.FloorToInt(fy); float tx = fx - cx, ty = fy - cy, sum = 0f, r = 0f, g = 0f, b = 0f, nx = 0f, ny = 0f, l = 0f;
                    for (int k = 0; k < 4; k++)
                    {
                        int dx = k & 1, dy = k >> 1, c = (cy + dy) % G * G + (cx + dx) % G; float w = (dx == 0 ? 1f - tx : tx) * (dy == 0 ? 1f - ty : ty);
                        l += w * shade[c]; if (w < 0.02f) continue;
                        int at = ((y + oy[c]) & (Source - 1)) * Source + ((x + ox[c]) & (Source - 1)); Color32 p = rock[at], q = bumps[at];
                        w *= w; w *= w; w *= 0.15f + (p.r + p.g + p.b) / 765f;
                        sum += w; r += w * p.r; g += w * p.g; b += w * p.b; nx += w * q.a; ny += w * q.g;
                    }
                    var wide = Wide(x * 0.25f, y * 0.25f); var mid = Wide(y * 0.5f + 300f, x * 0.5f + 77f);      // both wrap with the picture
                    float block = Mathf.Lerp(1f, wide.l, 0.45f) * Mathf.Lerp(1f, mid.l, 0.2f), bright = (r + g + b) / (3f * sum * mean);
                    float m = l / sum * Mathf.Clamp(block, 0.5f, 1.4f) * Mathf.Pow(Mathf.Max(bright, 0.05f), -0.35f); int o = y * N + x;   // softer grain: the beds should carry the face
                    A[o] = new Color32((byte)Mathf.Min(255f, r * m), (byte)Mathf.Min(255f, g * m), (byte)Mathf.Min(255f, b * m), 255);
                    byte ng = (byte)Mathf.Clamp(128f + 0.75f * (ny / sum - 128f) + 0.9f * wide.y, 0f, 255f); B[o] = new Color32(255, ng, ng, (byte)Mathf.Clamp(128f + 0.75f * (nx / sum - 128f) + 0.9f * wide.x, 0f, 255f));
                }
            });
            Texture2D Make(Color32[] px, string name, bool linear)
            {
                var t = new Texture2D(N, N, TextureFormat.RGBA32, true, linear) { name = name, wrapMode = TextureWrapMode.Repeat, anisoLevel = 8, filterMode = FilterMode.Trilinear, hideFlags = HideFlags.DontSave };
                t.SetPixels32(px); t.Apply(true, false); t.Compress(false); t.Apply(false, true); return t;
            }
            return (Make(A, "U&W cliff rock", false), Make(B, "U&W cliff normals", true));
        }
    }

    /// <summary>One tile's cliffs: takes the finished shape from the worker thread, and goes when its tile becomes another.</summary>
    internal sealed class CliffSkin : MonoBehaviour
    {
        internal MapTerrain Owner; internal Vector2Int At; internal Task<Cliffs.Shape> Work; internal Mesh Mesh;

        private void Update()
        {
            if (!Owner || Owner.TilePosition != At) { Destroy(gameObject); return; }
            if (Work == null || !Work.IsCompleted) return;
            var done = Work; Work = null;
            try { Cliffs.Show(this, done.GetAwaiter().GetResult()); }
            catch (Exception ex) { Cliffs.Fail(ex); Destroy(gameObject); }
        }

        private void OnDestroy() { if (Mesh) Destroy(Mesh); }
    }

    [HarmonyPatch(typeof(MapTerrain), "ApplyVegetationToGPUI")]
    internal static class CliffsPatch
    {
        private static void Postfix(MapTerrain __instance)
        {
            try { Cliffs.Request(__instance); }
            catch (Exception ex) { Cliffs.Fail(ex); }
        }
    }
}
