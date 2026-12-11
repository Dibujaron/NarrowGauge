using System;
using System.Reflection;
using HarmonyLib;
using Railroader.Modding;

namespace NarrowGauge
{
    public class Loader : IModEntryPoint
    {
        internal static IModContext Context { get; private set; }
        internal static Harmony Harmony { get; private set; }

        public void OnModLoad(IModContext modContext)
        {
            Context = modContext;
            Harmony = new Harmony(modContext.ModIdentifier);
            try
            {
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
                HomeFleetInspector.Register();
                // Definitions may have loaded before this DLL: read their gauge tags on first use.
                CarGauges.MarkDirty(Model.Database.AssetPackManager.Shared);
                Log("Loaded");
            }
            catch (Exception ex)
            {
                modContext.Log.Error(ex, $"Failed to load {modContext.ModIdentifier}");
            }
        }

        public void OnModUnload()
        {
            Harmony?.UnpatchAll(Context?.ModIdentifier);
        }

        internal static void Log(string message) => Context?.Log.Info($"[NarrowGauge] {message}");
        internal static void LogError(string message) => Context?.Log.Error($"[NarrowGauge] {message}");
    }
}
