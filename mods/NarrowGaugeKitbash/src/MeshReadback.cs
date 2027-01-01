using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace NarrowGaugeKitbash
{
    /// Copies a mesh, including non-readable (Read/Write disabled) asset bundle meshes, by reading its
    /// vertex and index buffers back from the GPU. Returns raw buffers so callers can edit positions
    /// in place without decoding the other vertex attributes.
    internal sealed class RawMesh
    {
        public Mesh Source;
        public VertexAttributeDescriptor[] Attributes;
        public byte[][] VertexStreams;   // one byte array per vertex stream
        public int[] Strides;
        public byte[] IndexBytes;
        public IndexFormat IndexFormat;
        public int IndexCount;
        public SubMeshDescriptor[] SubMeshes;
        public int VertexCount;

        public int PositionStream, PositionOffset;

        public static RawMesh Read(Mesh src)
        {
            var raw = new RawMesh
            {
                Source = src,
                Attributes = src.GetVertexAttributes(),
                VertexCount = src.vertexCount,
                IndexFormat = src.indexFormat,
            };

            if (src.GetVertexAttributeFormat(VertexAttribute.Position) != VertexAttributeFormat.Float32
                || src.GetVertexAttributeDimension(VertexAttribute.Position) != 3)
                throw new NotSupportedException($"{src.name}: position is {src.GetVertexAttributeFormat(VertexAttribute.Position)}x{src.GetVertexAttributeDimension(VertexAttribute.Position)}, expected Float32x3");
            raw.PositionStream = src.GetVertexAttributeStream(VertexAttribute.Position);
            raw.PositionOffset = src.GetVertexAttributeOffset(VertexAttribute.Position);

            int streams = src.vertexBufferCount;
            raw.VertexStreams = new byte[streams][];
            raw.Strides = new int[streams];
            for (int s = 0; s < streams; s++)
            {
                using (GraphicsBuffer gb = src.GetVertexBuffer(s))
                {
                    raw.Strides[s] = gb.stride;
                    var data = new byte[gb.count * gb.stride];
                    gb.GetData(data);
                    raw.VertexStreams[s] = data;
                }
            }

            using (GraphicsBuffer ib = src.GetIndexBuffer())
            {
                raw.IndexCount = ib.count;
                raw.IndexBytes = new byte[ib.count * ib.stride];
                ib.GetData(raw.IndexBytes);
            }

            raw.SubMeshes = new SubMeshDescriptor[src.subMeshCount];
            for (int i = 0; i < raw.SubMeshes.Length; i++) raw.SubMeshes[i] = src.GetSubMesh(i);
            return raw;
        }

        public Vector3 GetPosition(int v)
        {
            byte[] b = VertexStreams[PositionStream];
            int o = v * Strides[PositionStream] + PositionOffset;
            return new Vector3(BitConverter.ToSingle(b, o), BitConverter.ToSingle(b, o + 4), BitConverter.ToSingle(b, o + 8));
        }

        public void SetPosition(int v, Vector3 p)
        {
            byte[] b = VertexStreams[PositionStream];
            int o = v * Strides[PositionStream] + PositionOffset;
            Buffer.BlockCopy(BitConverter.GetBytes(p.x), 0, b, o, 4);
            Buffer.BlockCopy(BitConverter.GetBytes(p.y), 0, b, o + 4, 4);
            Buffer.BlockCopy(BitConverter.GetBytes(p.z), 0, b, o + 8, 4);
        }

        public void SetX(int v, float x)
        {
            byte[] b = VertexStreams[PositionStream];
            int o = v * Strides[PositionStream] + PositionOffset;
            byte[] xb = BitConverter.GetBytes(x);
            Buffer.BlockCopy(xb, 0, b, o, 4);
        }

        public Vector2 GetUV0(int v)
        {
            if (!Source.HasVertexAttribute(VertexAttribute.TexCoord0)) return Vector2.zero;
            int stream = Source.GetVertexAttributeStream(VertexAttribute.TexCoord0);
            int o = v * Strides[stream] + Source.GetVertexAttributeOffset(VertexAttribute.TexCoord0);
            byte[] b = VertexStreams[stream];
            switch (Source.GetVertexAttributeFormat(VertexAttribute.TexCoord0))
            {
                case VertexAttributeFormat.Float32:
                    return new Vector2(BitConverter.ToSingle(b, o), BitConverter.ToSingle(b, o + 4));
                case VertexAttributeFormat.Float16:
                    return new Vector2(Mathf.HalfToFloat(BitConverter.ToUInt16(b, o)), Mathf.HalfToFloat(BitConverter.ToUInt16(b, o + 2)));
                case VertexAttributeFormat.UNorm16:
                    return new Vector2(BitConverter.ToUInt16(b, o) / 65535f, BitConverter.ToUInt16(b, o + 2) / 65535f);
                default:
                    throw new NotSupportedException($"{Source.name}: UV0 format {Source.GetVertexAttributeFormat(VertexAttribute.TexCoord0)}");
            }
        }

        /// Index of the first submesh whose vertex range contains v (-1 if none).
        /// For 32 and 16 bit float coordinates, as the models have them.
        public void SetUV0(int v, Vector2 uv)
        {
            int stream = Source.GetVertexAttributeStream(VertexAttribute.TexCoord0);
            int o = v * Strides[stream] + Source.GetVertexAttributeOffset(VertexAttribute.TexCoord0);
            switch (Source.GetVertexAttributeFormat(VertexAttribute.TexCoord0))
            {
                case VertexAttributeFormat.Float32:
                    Buffer.BlockCopy(BitConverter.GetBytes(uv.x), 0, VertexStreams[stream], o, 4);
                    Buffer.BlockCopy(BitConverter.GetBytes(uv.y), 0, VertexStreams[stream], o + 4, 4);
                    break;
                case VertexAttributeFormat.Float16:
                    Buffer.BlockCopy(BitConverter.GetBytes(Mathf.FloatToHalf(uv.x)), 0, VertexStreams[stream], o, 2);
                    Buffer.BlockCopy(BitConverter.GetBytes(Mathf.FloatToHalf(uv.y)), 0, VertexStreams[stream], o + 2, 2);
                    break;
                default:
                    throw new NotSupportedException($"{Source.name}: UV0 format {Source.GetVertexAttributeFormat(VertexAttribute.TexCoord0)}");
            }
        }

        public int SubMeshOfVertex(int v)
        {
            for (int i = 0; i < SubMeshes.Length; i++)
                if (v >= SubMeshes[i].firstVertex && v < SubMeshes[i].firstVertex + SubMeshes[i].vertexCount) return i;
            return -1;
        }

        /// Triangle vertex indices (absolute, base vertex applied) for all triangle submeshes.
        public int[] GetTriangles()
        {
            var tris = new System.Collections.Generic.List<int>(IndexCount);
            bool wide = IndexFormat == IndexFormat.UInt32;
            foreach (SubMeshDescriptor sm in SubMeshes)
            {
                if (sm.topology != MeshTopology.Triangles) continue;
                for (int i = sm.indexStart; i < sm.indexStart + sm.indexCount; i++)
                {
                    int idx = wide ? (int)BitConverter.ToUInt32(IndexBytes, i * 4) : BitConverter.ToUInt16(IndexBytes, i * 2);
                    tris.Add(idx + sm.baseVertex);
                }
            }
            return tris.ToArray();
        }

        /// Drops every triangle that has a vertex for which `drop` is true. Vertices stay (unreferenced).
        /// Returns the number of triangles removed.
        public int RemoveTriangles(Func<int, bool> drop)
        {
            bool wide = IndexFormat == IndexFormat.UInt32;
            int size = wide ? 4 : 2;
            var outBytes = new byte[IndexBytes.Length];
            int written = 0, removed = 0;
            for (int si = 0; si < SubMeshes.Length; si++)
            {
                SubMeshDescriptor sm = SubMeshes[si];
                int newStart = written;
                if (sm.topology != MeshTopology.Triangles)
                {
                    Buffer.BlockCopy(IndexBytes, sm.indexStart * size, outBytes, written * size, sm.indexCount * size);
                    written += sm.indexCount;
                }
                else
                {
                    for (int i = sm.indexStart; i + 2 < sm.indexStart + sm.indexCount; i += 3)
                    {
                        bool gone = false;
                        for (int j = 0; j < 3 && !gone; j++)
                        {
                            int idx = wide ? (int)BitConverter.ToUInt32(IndexBytes, (i + j) * 4) : BitConverter.ToUInt16(IndexBytes, (i + j) * 2);
                            gone = drop(idx + sm.baseVertex);
                        }
                        if (gone) { removed++; continue; }
                        Buffer.BlockCopy(IndexBytes, i * size, outBytes, written * size, 3 * size);
                        written += 3;
                    }
                }
                sm.indexStart = newStart;
                sm.indexCount = written - newStart;
                SubMeshes[si] = sm;
            }
            IndexCount = written;
            IndexBytes = new byte[written * size];
            Buffer.BlockCopy(outBytes, 0, IndexBytes, 0, IndexBytes.Length);
            return removed;
        }

        /// Triangle vertex indices (absolute) per submesh; null for a submesh that is not triangles.
        public System.Collections.Generic.List<int>[] GetSubMeshTriangles()
        {
            bool wide = IndexFormat == IndexFormat.UInt32;
            var result = new System.Collections.Generic.List<int>[SubMeshes.Length];
            for (int si = 0; si < SubMeshes.Length; si++)
            {
                SubMeshDescriptor sm = SubMeshes[si];
                if (sm.topology != MeshTopology.Triangles) continue;
                var list = new System.Collections.Generic.List<int>(sm.indexCount);
                for (int i = sm.indexStart; i < sm.indexStart + sm.indexCount; i++)
                    list.Add((wide ? (int)BitConverter.ToUInt32(IndexBytes, i * 4) : BitConverter.ToUInt16(IndexBytes, i * 2)) + sm.baseVertex);
                result[si] = list;
            }
            return result;
        }

        /// Appends vertices, each interpolated between two existing ones (a + (b - a) * t) in every attribute.
        /// Recipes may name vertices appended earlier in the same list. Float and normalized formats are
        /// interpolated; integer formats (bone indices and the like) are copied from the nearer end.
        public void AppendVertices(System.Collections.Generic.List<(int a, int b, float t)> recipes)
        {
            if (recipes.Count == 0) return;
            int n = VertexCount + recipes.Count;
            var streams = new byte[VertexStreams.Length][];
            for (int s = 0; s < streams.Length; s++)
            {
                streams[s] = new byte[n * Strides[s]];
                Buffer.BlockCopy(VertexStreams[s], 0, streams[s], 0, Math.Min(VertexStreams[s].Length, VertexCount * Strides[s]));
            }
            var offsets = new int[Attributes.Length];
            for (int k = 0; k < Attributes.Length; k++) offsets[k] = Source.GetVertexAttributeOffset(Attributes[k].attribute);
            for (int r = 0; r < recipes.Count; r++)
            {
                var (a, b, t) = recipes[r];
                int v = VertexCount + r;
                for (int k = 0; k < Attributes.Length; k++)
                {
                    VertexAttributeDescriptor d = Attributes[k];
                    int stride = Strides[d.stream];
                    byte[] buf = streams[d.stream];
                    int size = FormatSize(d.format);
                    for (int c = 0; c < d.dimension; c++)
                    {
                        int oa = a * stride + offsets[k] + c * size, ob = b * stride + offsets[k] + c * size, ov = v * stride + offsets[k] + c * size;
                        if (!Lerp(d.format, buf, oa, ob, ov, t))
                            Buffer.BlockCopy(buf, t < 0.5f ? oa : ob, buf, ov, size);
                    }
                }
            }
            VertexStreams = streams;
            VertexCount = n;
        }

        private static int FormatSize(VertexAttributeFormat f)
        {
            switch (f)
            {
                case VertexAttributeFormat.Float32: case VertexAttributeFormat.UInt32: case VertexAttributeFormat.SInt32: return 4;
                case VertexAttributeFormat.Float16: case VertexAttributeFormat.UNorm16: case VertexAttributeFormat.SNorm16:
                case VertexAttributeFormat.UInt16: case VertexAttributeFormat.SInt16: return 2;
                default: return 1;
            }
        }

        private static bool Lerp(VertexAttributeFormat f, byte[] b, int oa, int ob, int ov, float t)
        {
            switch (f)
            {
                case VertexAttributeFormat.Float32:
                {
                    float x = Mathf.LerpUnclamped(BitConverter.ToSingle(b, oa), BitConverter.ToSingle(b, ob), t);
                    Buffer.BlockCopy(BitConverter.GetBytes(x), 0, b, ov, 4);
                    return true;
                }
                case VertexAttributeFormat.Float16:
                {
                    float x = Mathf.LerpUnclamped(Mathf.HalfToFloat(BitConverter.ToUInt16(b, oa)), Mathf.HalfToFloat(BitConverter.ToUInt16(b, ob)), t);
                    Buffer.BlockCopy(BitConverter.GetBytes(Mathf.FloatToHalf(x)), 0, b, ov, 2);
                    return true;
                }
                case VertexAttributeFormat.UNorm16:
                {
                    float x = Mathf.LerpUnclamped(BitConverter.ToUInt16(b, oa), BitConverter.ToUInt16(b, ob), t);
                    Buffer.BlockCopy(BitConverter.GetBytes((ushort)Mathf.Clamp(Mathf.RoundToInt(x), 0, 65535)), 0, b, ov, 2);
                    return true;
                }
                case VertexAttributeFormat.SNorm16:
                {
                    float x = Mathf.LerpUnclamped(BitConverter.ToInt16(b, oa), BitConverter.ToInt16(b, ob), t);
                    Buffer.BlockCopy(BitConverter.GetBytes((short)Mathf.Clamp(Mathf.RoundToInt(x), -32768, 32767)), 0, b, ov, 2);
                    return true;
                }
                case VertexAttributeFormat.UNorm8:
                    b[ov] = (byte)Mathf.Clamp(Mathf.RoundToInt(Mathf.LerpUnclamped(b[oa], b[ob], t)), 0, 255);
                    return true;
                case VertexAttributeFormat.SNorm8:
                    b[ov] = (byte)(sbyte)Mathf.Clamp(Mathf.RoundToInt(Mathf.LerpUnclamped((sbyte)b[oa], (sbyte)b[ob], t)), -128, 127);
                    return true;
                default:
                    return false;
            }
        }

        /// Replaces the index buffer: one absolute triangle list per submesh (null keeps a non-triangle
        /// submesh's indices as they were). Switches to 32-bit indices when the vertex count needs it.
        public void SetSubMeshTriangles(System.Collections.Generic.List<int>[] perSubMesh)
        {
            bool oldWide = IndexFormat == IndexFormat.UInt32;
            if (VertexCount > 65535) IndexFormat = IndexFormat.UInt32;
            bool wide = IndexFormat == IndexFormat.UInt32;
            int size = wide ? 4 : 2;
            int total = 0;
            for (int si = 0; si < SubMeshes.Length; si++) total += perSubMesh[si]?.Count ?? SubMeshes[si].indexCount;
            var outBytes = new byte[total * size];
            int written = 0;
            for (int si = 0; si < SubMeshes.Length; si++)
            {
                SubMeshDescriptor sm = SubMeshes[si];
                var list = perSubMesh[si];
                int start = written;
                if (list == null)
                {
                    for (int i = sm.indexStart; i < sm.indexStart + sm.indexCount; i++)
                    {
                        int idx = (oldWide ? (int)BitConverter.ToUInt32(IndexBytes, i * 4) : BitConverter.ToUInt16(IndexBytes, i * 2)) + sm.baseVertex;
                        WriteIndex(outBytes, written++, idx, wide);
                    }
                }
                else
                    foreach (int idx in list) WriteIndex(outBytes, written++, idx, wide);
                sm.indexStart = start;
                sm.indexCount = written - start;
                sm.baseVertex = 0;
                sm.firstVertex = 0;
                sm.vertexCount = VertexCount;
                SubMeshes[si] = sm;
            }
            IndexBytes = outBytes;
            IndexCount = written;
        }

        private static void WriteIndex(byte[] b, int i, int idx, bool wide)
        {
            if (wide) Buffer.BlockCopy(BitConverter.GetBytes((uint)idx), 0, b, i * 4, 4);
            else Buffer.BlockCopy(BitConverter.GetBytes((ushort)idx), 0, b, i * 2, 2);
        }

        /// keepReadable: leave a CPU copy (MeshCollider needs one). bounds: when the vertices moved past the source's.
        public Mesh ToMesh(string name, bool keepReadable = false, Bounds? bounds = null)
        {
            const MeshUpdateFlags flags = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontNotifyMeshUsers;
            var m = new Mesh { name = name };
            m.SetVertexBufferParams(VertexCount, Attributes);
            for (int s = 0; s < VertexStreams.Length; s++)
                m.SetVertexBufferData(VertexStreams[s], 0, 0, VertexStreams[s].Length, s, flags);
            m.SetIndexBufferParams(IndexCount, IndexFormat);
            m.SetIndexBufferData(IndexBytes, 0, 0, IndexBytes.Length, flags);
            m.subMeshCount = SubMeshes.Length;
            for (int i = 0; i < SubMeshes.Length; i++) m.SetSubMesh(i, SubMeshes[i], flags);
            m.bounds = bounds ?? Source.bounds;
            m.UploadMeshData(markNoLongerReadable: !keepReadable);
            return m;
        }
    }
}
