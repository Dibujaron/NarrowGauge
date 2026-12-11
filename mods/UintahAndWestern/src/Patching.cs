using System;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;
using Railroader.Modding;

namespace UintahAndWestern
{
    /// <summary>Applies and removes the Harmony patches. Kept apart from <see cref="Loader"/>; see there.</summary>
    internal static class Patching
    {
        internal static Harmony Harmony { get; private set; }

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void Apply(IModContext modContext)
        {
            Harmony = new Harmony(modContext.ModIdentifier);
            foreach (Type type in AccessTools.GetTypesFromAssembly(Assembly.GetExecutingAssembly()))
            {
                if (type.GetCustomAttributes(typeof(HarmonyPatch), false).Length == 0) continue;
                try { Harmony.CreateClassProcessor(type).Patch(); }
                catch (Exception ex) { modContext.Log.Error(ex, $"[U&W] Failed to apply {type.Name}"); }
            }
            LoadTrace.Install(Harmony, modContext.ModDirectory);
        }

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void Remove(string id)
        {
            if (Harmony != null && id != null) Harmony.UnpatchAll(id);
        }
    }
}
