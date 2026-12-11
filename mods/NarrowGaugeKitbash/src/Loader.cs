using System;
using System.Linq;
using System.Reflection;
using Railroader.Modding;

namespace NarrowGaugeKitbash
{
    /// <summary>
    /// Entry point. No Harmony types appear here: the game reads this class (GetExportedTypes) before any of
    /// our code runs, so a Harmony reference it can't resolve would stop the mod loading with no chance to
    /// recover. Harmony lives in <see cref="Patching"/>, which is touched only after the resolver is in place.
    /// </summary>
    public class Loader : IModEntryPoint
    {
        internal static IModContext Context { get; private set; }

        public void OnModLoad(IModContext modContext)
        {
            Context = modContext;
            HarmonyResolver.Install();
            try
            {
                Patching.Apply(modContext);
                try
                {
                    GaugeRegistration.Register();
                }
                catch (Exception ex)
                {
                    modContext.Log.Error(ex, "Failed to register car gauges with dibujaron/narrow-gauge");
                }
                Log("Loaded");
            }
            catch (Exception ex)
            {
                modContext.Log.Error(ex, $"Failed to load {modContext.ModIdentifier}");
            }
        }

        public void OnModUnload() => Patching.Remove(Context?.ModIdentifier);

        internal static void Log(string message) => Context?.Log.Info($"[NarrowGaugeKitbash] {message}");
        internal static void LogError(string message) => Context?.Log.Error($"[NarrowGaugeKitbash] {message}");
    }

    /// <summary>
    /// The game ships 0Harmony in Railroader_Data/Managed, but other mods ship their own copy beside their
    /// DLL, and whichever loads first is the one every mod gets. We build against an old Harmony 2.x so any
    /// newer copy satisfies the reference; if the runtime still refuses (an older 2.x got there first), hand
    /// it whichever Harmony 2.x is already loaded.
    /// </summary>
    internal static class HarmonyResolver
    {
        private static bool installed;

        internal static void Install()
        {
            if (installed) return;
            installed = true;
            AppDomain.CurrentDomain.AssemblyResolve += Resolve;
        }

        private static Assembly Resolve(object sender, ResolveEventArgs args)
        {
            AssemblyName wanted;
            try { wanted = new AssemblyName(args.Name); }
            catch { return null; }
            if (wanted.Name != "0Harmony") return null;
            Assembly found = AppDomain.CurrentDomain.GetAssemblies()
                .Where(a => a.GetName().Name == "0Harmony" && a.GetName().Version.Major == 2)
                .OrderByDescending(a => a.GetName().Version)
                .FirstOrDefault();
            if (found != null)
                Loader.Log($"0Harmony {wanted.Version} requested; using the loaded {found.GetName().Version}");
            return found;
        }
    }
}
