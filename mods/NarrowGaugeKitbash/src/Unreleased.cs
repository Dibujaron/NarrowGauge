using System;
using System.Collections.Generic;
using Game.Scripting.Modding;
using HarmonyLib;

namespace NarrowGaugeKitbash
{
    /// Equipment and settings that are built but held back from releases (author, 2027-01-01): the Frame setting on
    /// the Cn-25 and Kn-35 (FrameChoice.HeldBack), and the An-23 and An-26, which only have inside frames. Scripts/Data.rl still asks for the definitions and
    /// HiddenDefinitionsPatch leaves them out. To work on them: dotnet build -p:Unreleased=true
    /// (and ShowHeldBack in Scripts/Main.rl for the setting). Releasing them also takes the A-23 and A-26 packs in Info.json.
    internal static class Unreleased
    {
#if UNRELEASED
        internal static readonly bool Shown = true;
#else
        internal static readonly bool Shown = false;
#endif
        private static readonly HashSet<string> InsideFrameOnly = new HashSet<string>(StringComparer.Ordinal)
        {
            "dibujaron/ls-440-an23", "dibujaron/lt-440-an23", "dibujaron/ls-442-an26", "dibujaron/lt-442-an26",
        };

        internal static bool Hides(GaugeRegistration.Entry e) =>
            !Shown && (InsideFrameOnly.Contains(e.Id) || e.Family != null && InsideFrameOnly.Contains(e.Family));
    }

    [HarmonyPatch(typeof(DefineContext), nameof(DefineContext.ModifyAs))]
    internal static class HiddenDefinitionsPatch
    {
        private static bool Prefix(string newIdentifier) =>
            !GaugeRegistration.TryGet(newIdentifier, out GaugeRegistration.Entry e) || !Unreleased.Hides(e);
    }
}
