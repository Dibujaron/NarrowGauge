using System.Collections.Generic;
using System.Reflection.Emit;
using HarmonyLib;
using Track;

namespace NarrowGauge.Patches
{
    // Ballast is the terrain "Track" mask laid by RoadbedBuilder.BuildStructureMasks. Each mask builder sets
    // the ballast level of what it builds (Ballast.Current), and BallastMask scales the mask by it. See Ballast.cs.

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSegmentMasks))]
    internal static class SegmentMasksScope
    {
        static void Prefix(SegmentProxy proxy, out BallastLevel __state) => __state = Ballast.SetCurrent(Ballast.Of(proxy.Segment));
        static void Finalizer(BallastLevel __state) => Ballast.RestoreCurrent(__state);
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSwitchMasks))]
    internal static class SwitchMasksScope
    {
        static void Prefix(TrackNode node, out BallastLevel __state) => __state = Ballast.SetCurrent(Ballast.OfNode(node));
        static void Finalizer(BallastLevel __state) => Ballast.RestoreCurrent(__state);
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateBumperMasks))]
    internal static class BumperMasksScope
    {
        static void Prefix(TrackNode node, out BallastLevel __state) => __state = Ballast.SetCurrent(Ballast.OfNode(node));
        static void Finalizer(BallastLevel __state) => Ballast.RestoreCurrent(__state);
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateDiamondMasks))]
    internal static class DiamondMasksScope
    {
        static void Prefix(DiamondGeometry geometry, out BallastLevel __state)
        {
            Gauge g;
            lock (DiamondCalculateScope.ByCentre)
                if (!DiamondCalculateScope.ByCentre.TryGetValue(geometry.center, out g)) g = Gauge.Standard;
            __state = Ballast.SetCurrent(Ballast.ForGauge(g));
        }
        static void Finalizer(BallastLevel __state) => Ballast.RestoreCurrent(__state);
    }

    [HarmonyPatch(typeof(RoadbedBuilder), nameof(RoadbedBuilder.BuildStructureMasks))]
    internal static class BallastMask
    {
        /// <summary>
        /// "none": build the masks as the game does for track that still needs ballasting, which skips only the
        /// Track mask (the roadbed cut and fill are unchanged).
        /// </summary>
        static void Prefix(ref TrackConstructionState constructionState)
        {
            if (Ballast.Current.None) constructionState |= TrackConstructionState.NeedsBallast;
        }

        /// <summary>
        /// The Track mask is <c>new MaskModifier(MaskName.Track, 1f, new CurveMaskDescriptor(curve, 0.25f, 6f, 0f, 0f))</c>.
        /// Pass its strength, radius and falloff through Ballast.
        /// </summary>
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var list = new List<CodeInstruction>(instructions);
            int radius = -1;
            for (int i = 0; i + 1 < list.Count; i++)
            {
                if (IsFloat(list[i], 0.25f) && IsFloat(list[i + 1], 6f)) { radius = i; break; }
            }
            int strength = -1;
            for (int i = radius - 1; i >= 0 && i >= radius - 4; i--)
            {
                if (IsFloat(list[i], 1f)) { strength = i; break; }
            }
            if (radius < 0 || strength < 0)
            {
                Loader.LogError("BallastMask: Track mask constants not found in RoadbedBuilder.BuildStructureMasks; ballast setting has no effect");
                return list;
            }
            // Insert from the back so earlier indices stay valid.
            list.Insert(radius + 2, new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(Ballast), nameof(Ballast.MaskFalloff))));
            list.Insert(radius + 1, new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(Ballast), nameof(Ballast.MaskRadius))));
            list.Insert(strength + 1, new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(Ballast), nameof(Ballast.MaskStrength))));
            return list;
        }

        private static bool IsFloat(CodeInstruction ci, float value) =>
            ci.opcode == OpCodes.Ldc_R4 && ci.operand is float f && f == value;
    }
}
