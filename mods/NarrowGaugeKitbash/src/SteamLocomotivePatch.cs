using System;
using HarmonyLib;
using Model;

namespace NarrowGaugeKitbash
{
    /// After a steam loco's model is instantiated, narrow its driver wheelsets (prototype: the five kitbash picks).
    [HarmonyPatch(typeof(SteamLocomotive), "DidLoadModels")]
    internal static class SteamLocomotivePatch
    {
        private static readonly string[] Targets = { "ls-260-g24", "ls-460-t17", "ls-280-c25", "ls-262-g16", "ls-282-k35" };

        private static void Postfix(SteamLocomotive __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (Array.FindIndex(Targets, t => id.EndsWith(t, StringComparison.Ordinal)) < 0) return;
                if (!(__instance.Definition is Model.Definition.Data.SteamLocomotiveDefinition def)) return;
                float dia = def.Wheelsets[def.MainDriverIndex].Diameter;
                var others = new System.Collections.Generic.List<float>();
                for (int i = 0; i < def.Wheelsets.Count; i++)
                    if (i != def.MainDriverIndex) others.Add(def.Wheelsets[i].Diameter);
                // The T-17 reads as too long in the wheelbase for narrow gauge; as a 4-4-0 it looks right.
                bool dropFrontDriver = id.EndsWith("ls-460-t17", StringComparison.Ordinal);
                WheelsetNarrower.Apply(__instance.BodyTransform, id, dia, others.ToArray(), dropFrontDriver);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Narrowing failed: {ex}");
            }
        }
    }
}
