using System;
using System.Collections.Generic;
using Track;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// The gauge the track builder is currently working in. The game's track code reads
    /// <c>Gauge.Standard</c> directly; <see cref="Patches.StandardGaugeTranspiler"/> rewrites those reads to
    /// <see cref="Current"/>/<see cref="CurrentRef"/>, and the entry-point patches push the gauge of the segment,
    /// switch or crossing being built. Thread-static, in case track geometry is ever built off the main thread.
    /// </summary>
    public static class GaugeScope
    {
        [ThreadStatic] private static Gauge _current;
        [ThreadStatic] private static bool _initialised;
        [ThreadStatic] private static Stack<Gauge> _stack;

        private static void EnsureInit()
        {
            if (_initialised) return;
            _current = Gauge.Standard;
            _stack = new Stack<Gauge>();
            _initialised = true;
        }

        /// <summary>Replacement for <c>ldsfld Gauge.Standard</c>.</summary>
        public static Gauge Current()
        {
            EnsureInit();
            return _current;
        }

        /// <summary>Replacement for <c>ldsflda Gauge.Standard</c> (member access on the readonly struct).</summary>
        public static ref Gauge CurrentRef()
        {
            EnsureInit();
            return ref _current;
        }

        internal static void Push(Gauge gauge)
        {
            EnsureInit();
            _stack.Push(_current);
            _current = gauge;
        }

        internal static void Pop()
        {
            EnsureInit();
            _current = _stack.Count > 0 ? _stack.Pop() : Gauge.Standard;
        }

        /// <summary>Tie length relative to standard, by the game's own rule: tie length = gauge + 1 m.</summary>
        internal static float TieLengthScale()
        {
            Gauge g = Current();
            return (g.Inside + 1f) / (Gauge.Standard.Inside + 1f);
        }

        /// <summary>
        /// Tie width along the track relative to standard (0.23 m, 9 in). Narrow gauge used smaller ties: NZR
        /// sleepers were 8 in wide, Maine two-footers 5-6 in. Scaling the width like the length gives Cape 7.7 in,
        /// 3 ft 7 in, 2 ft 6 in. Thickness is left alone: it sets where the tie top sits under the rail.
        /// </summary>
        internal static float TieWidthScale() => TieLengthScale();

        /// <summary>
        /// Replacement for the <c>Vector3.one</c> scale of plain-track tie instances. The tie mesh's local x runs
        /// along the track (width), y across it (length), z up (thickness).
        /// </summary>
        public static Vector3 TieScale() => new Vector3(TieWidthScale(), TieLengthScale(), 1f);

        /// <summary>
        /// Replacement for the <c>Vector3.one</c> scale of plain-track tie plates. Their local y runs along the
        /// track; narrow them with the tie so they don't hang over its edges.
        /// </summary>
        public static Vector3 PlateScale() => new Vector3(1f, TieWidthScale(), 1f);

        /// <summary>Applies <see cref="PlateScale"/> to a switch or diamond plate's local rotation.</summary>
        public static Matrix4x4 ScalePlate(Matrix4x4 local) => local * Matrix4x4.Scale(PlateScale());

        /// <summary>Replacement for the far-LOD tie half-length constant (1.295 m).</summary>
        public static float TieHalfLength(float standardHalfLength) => standardHalfLength * TieLengthScale();

        /// <summary>Scales a standard-gauge width across the track (e.g. the selection highlight) with the ties.</summary>
        public static float ScaleByTie(float standardWidth) => standardWidth * TieLengthScale();
    }
}
