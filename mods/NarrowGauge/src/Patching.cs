using System;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;
using Railroader.Modding;

namespace NarrowGauge
{
    /// <summary>Applies and removes the Harmony patches. Kept apart from <see cref="Loader"/>; see there.</summary>
    internal static class Patching
    {
        internal static Harmony Harmony { get; private set; }

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void Apply(IModContext modContext)
        {
            Harmony = new Harmony(modContext.ModIdentifier);
            // Patch each class on its own so one broken patch doesn't disable the rest.
            foreach (Type type in AccessTools.GetTypesFromAssembly(Assembly.GetExecutingAssembly()))
            {
                if (type.GetCustomAttributes(typeof(HarmonyPatch), false).Length == 0) continue;
                try
                {
                    Harmony.CreateClassProcessor(type).Patch();
                }
                catch (Exception ex)
                {
                    modContext.Log.Error(ex, $"Failed to apply {type.Name}");
                }
            }
            OtherCopies.Check(modContext);
            HomeFleetInspector.Register();
            GaugeMap.Changed += Patches.TurntableBridgeRails.OnGaugesChanged;
            GaugeMap.Changed += Patches.CrossingPadGauge.OnGaugesChanged;
            GaugeMap.Changed += TransferFares.Clear;
            // Definitions may have loaded before this DLL: read their gauge tags on first use.
            CarGauges.MarkDirty(Model.Database.AssetPackManager.Shared);
        }

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void Remove(string id)
        {
            if (Harmony != null && id != null) Harmony.UnpatchAll(id);
        }
    }
}
