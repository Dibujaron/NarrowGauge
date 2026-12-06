using System;
using HarmonyLib;
using Model;

namespace NarrowGaugeKitbash
{
    /// After a kitbash loco's model is instantiated, narrow its driver wheelsets and build the outside frame.
    /// The kitbash locos are variants of stock ones, defined in Scripts/Data.rl; stock locos are left alone.
    [HarmonyPatch(typeof(SteamLocomotive), "DidLoadModels")]
    internal static class SteamLocomotivePatch
    {
        internal const string An17 = "dibujaron/ls-440-an17";

        private static readonly string[] Targets =
            { "dibujaron/ls-262-gn16", "dibujaron/ls-260-gn24", An17, "dibujaron/ls-280-cn25", "dibujaron/ls-282-kn35" };

        private static void Postfix(SteamLocomotive __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (Array.IndexOf(Targets, id) < 0) return;
                if (!(__instance.Definition is Model.Definition.Data.SteamLocomotiveDefinition def)) return;
                float dia = def.Wheelsets[def.MainDriverIndex].Diameter;
                var others = new System.Collections.Generic.List<float>();
                for (int i = 0; i < def.Wheelsets.Count; i++)
                    if (i != def.MainDriverIndex) others.Add(def.Wheelsets[i].Diameter);
                // The T-17 reads as too long in the wheelbase for narrow gauge; as a 4-4-0 it looks right.
                // Its definition declares two drivers (Data.rl); the model still has three, and the front one is hidden.
                bool dropFrontDriver = id == An17;
                WheelsetNarrower.Apply(__instance.BodyTransform, id, dia, others.ToArray(), dropFrontDriver);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Narrowing failed: {ex}");
            }
        }
    }
}
