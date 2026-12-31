using System.Globalization;
using System.IO;

namespace NarrowGaugeKitbash
{
    internal static class Program
    {
        private static void Main(string[] args)
        {
            CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
            Dump(StockCarShape.Sides(), Path.Combine(args[0], "sides.txt"));
            Dump(StockCarShape.Door(1f), Path.Combine(args[0], "door_l.txt"));
            Dump(StockCarShape.Door(-1f), Path.Combine(args[0], "door_r.txt"));
        }

        private static void Dump(StockCarShape s, string path)
        {
            using (var w = new StreamWriter(path))
            {
                for (int i = 0; i < s.Vertices.Count; i++)
                    w.WriteLine($"v {s.Vertices[i].x} {s.Vertices[i].y} {s.Vertices[i].z} {s.Uvs[i].x} {s.Uvs[i].y}");
                for (int k = 0; k < s.Triangles.Length; k++)
                    for (int i = 0; i < s.Triangles[k].Count; i += 3)
                        w.WriteLine($"f {k} {s.Triangles[k][i]} {s.Triangles[k][i + 1]} {s.Triangles[k][i + 2]}");
            }
        }
    }
}
