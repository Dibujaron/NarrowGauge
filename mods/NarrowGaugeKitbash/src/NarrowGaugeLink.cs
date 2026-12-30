using System.Runtime.CompilerServices;
using Game.Scripting.Modding;
using HarmonyLib;
using NarrowGauge;

namespace NarrowGaugeKitbash
{
    /// Narrow Gauge (dibujaron/narrow-gauge) is optional: the standard gauge equipment works without it. Nothing else in
    /// this mod may name its types, and Register must only be called when it is loaded.
    internal static class NarrowGaugeLink
    {
        /// Asked each time: the player can change mods without restarting the game.
        internal static bool Loaded => Loader.Context != null && Loader.Context.CheckDependency("dibujaron/narrow-gauge >=0.8.0");

        // Its own method so NarrowGauge.dll is only looked for when it is there.
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void Register()
        {
            int count = 0;
            foreach (GaugeRegistration.Entry e in GaugeRegistration.All)
            {
                if (!e.IsStandard) TrackGauge.SetCarGauge(e.Id, e.Gauge); // unregistered cars are standard gauge
                if (e.Family != null) TrackGauge.SetCarFamily(e.Id, e.Family);
                count++;
            }
            Loader.Log($"Registered {count} cars with dibujaron/narrow-gauge");
        }
    }

    /// Without Narrow Gauge the narrow equipment isn't created (Scripts/Data.rl asks for all of it). Hiding it from the
    /// lists isn't enough: the game fills orders from every car definition, and would send 3 ft hoppers on standard track.
    [HarmonyPatch(typeof(DefineContext), nameof(DefineContext.ModifyAs))]
    internal static class NarrowDefinitionsPatch
    {
        private static bool Prefix(string newIdentifier) =>
            !GaugeRegistration.TryGet(newIdentifier, out GaugeRegistration.Entry e) || e.IsStandard || NarrowGaugeLink.Loaded;
    }
}
