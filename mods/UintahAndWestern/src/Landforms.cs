using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Patterns that follow the land (landforms.bin, tools/landforms.py), for the "draws" and "ledges" fields: patches drawn
    /// out downhill and gathered in the hollows, and others along the contours and the crests, of many sizes (author,
    /// 2027-01-01). Every patch of ours is part one of these and part the game's own noise (CropGround, 'patch').
    /// </summary>
    internal static class Landforms
    {
        private static Dictionary<Vector2Int, byte[][]> _tiles;
        private static int _n;

        private static void Load()
        {
            _tiles = new Dictionary<Vector2Int, byte[][]>();
            try
            {
                using (var gz = new GZipStream(File.OpenRead(Path.Combine(Loader.Context.ModDirectory, "landforms.bin")), CompressionMode.Decompress))
                using (var r = new BinaryReader(new BufferedStream(gz, 1 << 20)))
                {
                    if (new string(r.ReadChars(4)) != "UWLF" || r.ReadInt32() != 1) throw new InvalidDataException("not a version 1 file");
                    int count = r.ReadInt32(); _n = r.ReadInt32();
                    for (int i = 0; i < count; i++)
                    {
                        var at = new Vector2Int(r.ReadInt32(), r.ReadInt32());
                        var two = new[] { r.ReadBytes(_n * _n), r.ReadBytes(_n * _n) };
                        if (two[1].Length != _n * _n) throw new EndOfStreamException();
                        _tiles[at] = two;
                    }
                }
                Loader.Log($"Landforms: {_tiles.Count} tiles");
            }
            catch (Exception ex) { _tiles.Clear(); Loader.LogError("No landforms.bin (patches keep to the game's noise): " + ex.Message); }
        }

        /// <summary>A tile's draws (0) or ledges (1), n x n from the south-west with a rim of one cell, or null.</summary>
        internal static byte[] Tile(int which, Vector2 origin, float size, out int n)
        {
            if (_tiles == null) Load();
            n = _n;
            return _tiles.TryGetValue(new Vector2Int(Mathf.RoundToInt(origin.x / size), Mathf.RoundToInt(origin.y / size)), out var two) ? two[which] : null;
        }

        // ---------- a patch: half the land's pattern, half the game's noise ----------

        internal const float Land = 0.6f;
        private static float[] _sorted;

        /// <summary>The value that this share of the mix lies under. Both parts are spread evenly over 0 to 1.</summary>
        internal static float Quantile(float share)
        {
            if (_sorted == null)
            {
                var rnd = new System.Random(7); _sorted = new float[20000];
                for (int i = 0; i < _sorted.Length; i++) _sorted[i] = Land * (float)rnd.NextDouble() + (1f - Land) * (float)rnd.NextDouble();
                Array.Sort(_sorted);
            }
            return _sorted[Mathf.Clamp(Mathf.RoundToInt(share * (_sorted.Length - 1)), 0, _sorted.Length - 1)];
        }
    }
}
