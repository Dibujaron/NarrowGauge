using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Where the railroad stands on fill (fills.bin, tools/fills.py), for the "fill" field: patches of several ground
    /// colours running on down a bank make it look older than the track (author, 2027-01-01). desert.json paints fills
    /// as plain dirt where the country round them is patchy.
    /// </summary>
    internal static class Fills
    {
        private static Dictionary<Vector2Int, byte[]> _tiles;
        private static int _n;

        private static void Load()
        {
            _tiles = new Dictionary<Vector2Int, byte[]>();
            try
            {
                using (var gz = new GZipStream(File.OpenRead(Path.Combine(Loader.Context.ModDirectory, "fills.bin")), CompressionMode.Decompress))
                using (var r = new BinaryReader(new BufferedStream(gz, 1 << 16)))
                {
                    if (new string(r.ReadChars(4)) != "UWFL" || r.ReadInt32() != 1) throw new InvalidDataException("not a version 1 file");
                    int count = r.ReadInt32(); _n = r.ReadInt32();
                    for (int i = 0; i < count; i++)
                    {
                        var at = new Vector2Int(r.ReadInt32(), r.ReadInt32());
                        var px = r.ReadBytes(_n * _n);
                        if (px.Length != _n * _n) throw new EndOfStreamException();
                        _tiles[at] = px;
                    }
                }
                Loader.Log($"Fills: {_tiles.Count} tiles");
            }
            catch (Exception ex) { _tiles.Clear(); Loader.LogError("No fills.bin (fills are painted like the land round them): " + ex.Message); }
        }

        /// <summary>A tile's fills, n x n from the south-west with a rim of one cell, or null if it has none.</summary>
        internal static byte[] Tile(Vector2 origin, float size, out int n)
        {
            if (_tiles == null) Load();
            n = _n;
            return _tiles.TryGetValue(new Vector2Int(Mathf.RoundToInt(origin.x / size), Mathf.RoundToInt(origin.y / size)), out var px) ? px : null;
        }
    }
}
