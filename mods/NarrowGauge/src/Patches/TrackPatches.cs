using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Game.MapEditor;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Track;
using Track.Data;
using Track.Serialization;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>Rewrites Gauge.Standard reads in the track builders to GaugeScope.Current.</summary>
    [HarmonyPatch]
    internal static class StandardGaugeTranspiler
    {
        private static readonly FieldInfo Standard = AccessTools.Field(typeof(Gauge), nameof(Gauge.Standard));

        static IEnumerable<MethodBase> TargetMethods()
        {
            var types = new[] { typeof(TrackObjectBuilder), typeof(SwitchGeometry), typeof(DiamondGeometry) };
            foreach (var t in types)
            foreach (var m in AccessTools.GetDeclaredMethods(t))
            {
                // Junction tie scale is relative to the standard tie prefab; leave it standard.
                if (m.Name == "CreateJunctionTies" || m.IsAbstract || m.GetMethodBody() == null) continue;
                bool uses;
                try { uses = PatchProcessor.GetOriginalInstructions(m).Any(ci => Equals(ci.operand, Standard)); }
                catch { continue; }
                if (uses) yield return m;
            }
        }

        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions, MethodBase original)
        {
            // In CreateTies the first Vector3.one is the tie instance scale, the second the tie plates'.
            int scalesLeft = original.Name == "CreateTies" ? 2 : 0;
            var one = AccessTools.PropertyGetter(typeof(Vector3), nameof(Vector3.one));
            foreach (var ci in instructions)
            {
                if (Equals(ci.operand, Standard))
                {
                    if (ci.opcode == OpCodes.Ldsfld) { ci.opcode = OpCodes.Call; ci.operand = AccessTools.Method(typeof(GaugeScope), nameof(GaugeScope.Current)); }
                    else if (ci.opcode == OpCodes.Ldsflda) { ci.opcode = OpCodes.Call; ci.operand = AccessTools.Method(typeof(GaugeScope), nameof(GaugeScope.CurrentRef)); }
                }
                else if (scalesLeft > 0 && ci.Calls(one))
                {
                    ci.operand = AccessTools.Method(typeof(GaugeScope), scalesLeft == 2 ? nameof(GaugeScope.TieScale) : nameof(GaugeScope.PlateScale));
                    scalesLeft--;
                }
                yield return ci;
            }
            if (scalesLeft != 0) Loader.LogError($"StandardGaugeTranspiler: tie or plate scale not found in CreateTies ({scalesLeft} left)");
        }
    }

    /// <summary>
    /// Switch and diamond timbers: CreateJunctionTies sizes each from the standard tie by TieTransformValues
    /// (scale (1, length, 1)). Their length already follows the narrow geometry; narrow their width too.
    /// </summary>
    [HarmonyPatch(typeof(TrackObjectBuilder), "TieTransformValues")]
    internal static class JunctionTieWidth
    {
        static void Postfix(ref Vector3 scale) => scale.x *= GaugeScope.TieWidthScale();
    }

    /// <summary>Switch and diamond tie plates: narrow them along the rail with the timbers.</summary>
    [HarmonyPatch(typeof(TrackObjectBuilder), "CreateTiePlates")]
    internal static class JunctionPlateWidth
    {
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var rotate = AccessTools.Method(typeof(Matrix4x4), nameof(Matrix4x4.Rotate), new[] { typeof(Quaternion) });   // typed: newer Unity has more than one Rotate
            int replaced = 0;
            foreach (var ci in instructions)
            {
                yield return ci;
                if (ci.Calls(rotate))
                {
                    yield return new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(GaugeScope), nameof(GaugeScope.ScalePlate)));
                    replaced++;
                }
            }
            if (replaced != 1) Loader.LogError($"JunctionPlateWidth: expected 1 Matrix4x4.Rotate in CreateTiePlates, found {replaced}");
        }
    }

    /// <summary>
    /// Far-LOD ties: the ribbon draws plain-track tie runs with a hardcoded half-length of 1.295 m (the standard
    /// tie, TieImpostor.HalfLength), used for both the ribbon width and the tie length the shader draws.
    /// Scale it by the current gauge, as the near ties are. (Switch long ties go through AddTieCells, which already
    /// sizes them from the narrow geometry.)
    /// </summary>
    [HarmonyPatch]
    internal static class LodTieRunLength
    {
        static MethodBase TargetMethod() => AccessTools.Method("Track.Lod.TrackLodRibbonBuilder:AddTieRun");

        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var scale = AccessTools.Method(typeof(GaugeScope), nameof(GaugeScope.TieHalfLength));
            int replaced = 0;
            foreach (var ci in instructions)
            {
                yield return ci;
                if (ci.opcode == OpCodes.Ldc_R4 && ci.operand is float f && System.Math.Abs(f - Track.Lod.TieImpostor.HalfLength) < 1e-4f)
                {
                    yield return new CodeInstruction(OpCodes.Call, scale);
                    replaced++;
                }
            }
            if (replaced != 2) Loader.LogError($"LodTieRunLength: expected 2 tie half-lengths in AddTieRun, found {replaced}");
        }
    }

    // ---- Entry points: push the gauge of what is being built ----

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSegmentObject))]
    internal static class SegmentObjectScope
    {
        static void Prefix(SegmentProxy proxy) => GaugeScope.Push(GaugeMap.Of(proxy.Segment));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.RefreshSegmentModel))]
    internal static class SegmentRefreshScope
    {
        static void Prefix(SegmentProxy proxy) => GaugeScope.Push(GaugeMap.Of(proxy.Segment));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateSwitchObject))]
    internal static class SwitchObjectScope
    {
        static void Prefix(TrackNode node) => GaugeScope.Push(GaugeMap.OfNode(node));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateBumperObject))]
    internal static class BumperObjectScope
    {
        static void Prefix(TrackNode node) => GaugeScope.Push(GaugeMap.OfNode(node));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch(typeof(SwitchGeometry), nameof(SwitchGeometry.Calculate))]
    internal static class SwitchCalculateScope
    {
        static void Prefix(SegmentProxy a) => GaugeScope.Push(GaugeMap.Of(a.Segment));
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch]
    internal static class SwitchMeasureScope
    {
        static IEnumerable<MethodBase> TargetMethods() => new MethodBase[]
        {
            AccessTools.Method(typeof(SwitchGeometry), nameof(SwitchGeometry.MeasureLegZones)),
            AccessTools.Method(typeof(SwitchGeometry), nameof(SwitchGeometry.MeasureRailApproach)),
            AccessTools.Method(typeof(SwitchGeometry), nameof(SwitchGeometry.Validate)),
        };
        static void Prefix(object[] __args) =>
            GaugeScope.Push(GaugeMap.Of(__args.OfType<TrackSegment>().FirstOrDefault()));
        static void Finalizer() => GaugeScope.Pop();
    }

    /// <summary>Diamonds: same-gauge only. The geometry is a struct, so remember its gauge by centre.</summary>
    [HarmonyPatch(typeof(DiamondGeometry), nameof(DiamondGeometry.Calculate))]
    internal static class DiamondCalculateScope
    {
        internal static readonly Dictionary<Vector3, Gauge> ByCentre = new Dictionary<Vector3, Gauge>();
        static void Prefix(List<SegmentProxy> trackASegments) =>
            GaugeScope.Push(GaugeMap.Of(trackASegments.Count > 0 ? trackASegments[0].Segment : null));
        static void Postfix(DiamondGeometry __result) { lock (ByCentre) ByCentre[__result.center] = GaugeScope.Current(); }
        static void Finalizer() => GaugeScope.Pop();
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), nameof(TrackObjectBuilder.CreateDiamondObject))]
    internal static class DiamondObjectScope
    {
        static void Prefix(DiamondGeometry geometry)
        {
            Gauge g;
            lock (DiamondCalculateScope.ByCentre)
                if (!DiamondCalculateScope.ByCentre.TryGetValue(geometry.center, out g)) g = Gauge.Standard;
            GaugeScope.Push(g);
        }
        static void Finalizer() => GaugeScope.Pop();
    }

    // ---- Map.json ----

    [HarmonyPatch(typeof(MapSerializer), nameof(MapSerializer.Deserialize))]
    internal static class LoadGaugeSection
    {
        internal static readonly AccessTools.FieldRef<MapDTO, IDictionary<string, JToken>> Extra =
            AccessTools.FieldRefAccess<MapDTO, IDictionary<string, JToken>>("_extraSections");

        static void Prefix(MapDTO mapData)
        {
            JToken section = null;
            Extra(mapData)?.TryGetValue(GaugeMap.SectionName, out section);
            GaugeMap.LoadFrom(section);
        }
    }

    [HarmonyPatch(typeof(MapEditor), nameof(MapEditor.Save))]
    internal static class SaveGaugeSection
    {
        static void Prefix(MapEditor __instance)
        {
            MapDTO dto = __instance.BaseMapData;
            var extra = LoadGaugeSection.Extra(dto);
            if (extra == null) LoadGaugeSection.Extra(dto) = extra = new Dictionary<string, JToken>();
            JObject json = GaugeMap.ToJson(__instance.GraphEditor.Graph);
            if (json == null) extra.Remove(GaugeMap.SectionName);
            else extra[GaugeMap.SectionName] = json;
        }
    }
}
