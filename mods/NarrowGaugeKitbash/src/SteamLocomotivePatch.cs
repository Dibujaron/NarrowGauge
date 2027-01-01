using System;
using System.Collections.Generic;
using HarmonyLib;
using Model;
using Model.Definition.Data;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// After a kitbash loco's model is instantiated, narrow its driver wheelsets and build the outside frame.
    /// The kitbash locos are variants of stock ones, defined in Scripts/Data.rl; stock locos are left alone.
    ///
    /// Articulated locos (L-27): ArticulatedSteamLocomotive.DidLoadModels resolves the engine-set bodies, then
    /// calls this method, so they are available here. Each engine set is its own child of the model root (not
    /// under BodyTransform), so each is narrowed separately in its own space, with its own frame.
    [HarmonyPatch(typeof(SteamLocomotive), "DidLoadModels")]
    internal static class SteamLocomotivePatch
    {
        internal const string An17 = "dibujaron/ls-440-an17";

        private static readonly AccessTools.FieldRef<Car, Renderer[]> BodyRenderers = AccessTools.FieldRefAccess<Car, Renderer[]>("_bodyRenderers");

        private static void Postfix(SteamLocomotive __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (!GaugeRegistration.TryGet(id, out GaugeRegistration.Entry entry) || !entry.IsSteamLoco) return;
                if (!(__instance.Definition is SteamLocomotiveDefinition def)) return;
                WheelsetNarrower.UseGauge(entry.Gauge);
                WheelsetNarrower.Inside = FrameChoice.IsInside(__instance);
                FrameChoice.Watch(__instance);
                // The T-17 reads as too long in the wheelbase for narrow gauge; as a 4-4-0 it looks right.
                // Its definition declares two drivers (Data.rl); the model still has three, and the front one is hidden.
                bool dropFrontDriver = GaugeRegistration.ModelBase(id) == An17;
                if (GaugeRegistration.ModelBase(id) == FourthDriver.Cn28)
                {
                    // The game turns exactly these off when the engine is far away.
                    var renderers = new List<Renderer>(BodyRenderers(__instance));
                    renderers.AddRange(FourthDriver.Apply(__instance.BodyTransform));
                    BodyRenderers(__instance) = renderers.ToArray();
                }
                if (GaugeRegistration.ModelBase(id) == "dibujaron/ls-260-gn24") FourthDriver.PaintTyres(__instance.BodyTransform);
                Narrow(__instance.BodyTransform, id, def.Wheelsets, def.MainDriverIndex, dropFrontDriver);

                if (__instance is ArticulatedSteamLocomotive art && def is ArticulatedSteamLocomotiveDefinition adef)
                {
                    foreach (SteamEngineSetDefinition set in adef.EngineSets)
                    {
                        Transform setBody = art.GetEngineSetBody(set.Identifier);
                        if (setBody == null) { Loader.LogError($"{id}: engine set '{set.Identifier}' has no body; not narrowed"); continue; }
                        Narrow(setBody, id + "#" + set.Identifier, set.Wheelsets, set.DriverWheelsetIndex, false);
                    }
                }
                FrameGrime.Watch(__instance);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Narrowing failed: {ex}");
            }
        }

        private static void Narrow(Transform body, string label, List<WheelsetDefinition> wheelsets, int driverIndex, bool dropFrontDriver)
        {
            float dia = wheelsets[driverIndex].Diameter;
            var others = new List<float>();
            for (int i = 0; i < wheelsets.Count; i++)
                if (i != driverIndex) others.Add(wheelsets[i].Diameter);
            WheelsetNarrower.Apply(body, label, dia, others.ToArray(), dropFrontDriver);
        }
    }
}
