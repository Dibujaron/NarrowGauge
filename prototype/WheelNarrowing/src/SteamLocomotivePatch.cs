using System;
using HarmonyLib;
using Model;

namespace WheelNarrowing
{
    /// After a steam loco's model is instantiated, narrow its driver wheelsets (prototype: G-24 only).
    [HarmonyPatch(typeof(SteamLocomotive), "DidLoadModels")]
    internal static class SteamLocomotivePatch
    {
        private const string TargetIdentifier = "ls-260-g24";

        private static void Postfix(SteamLocomotive __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (!id.EndsWith(TargetIdentifier, StringComparison.Ordinal)) return;
                WheelsetNarrower.Apply(__instance.BodyTransform, id);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Narrowing failed: {ex}");
            }
        }
    }
}
