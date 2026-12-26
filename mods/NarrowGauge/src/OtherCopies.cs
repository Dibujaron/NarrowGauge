using System;
using System.IO;
using System.Reflection;
using Game.Diagnostics;
using Model.Database;
using Railroader.Modding;
using UnityEngine;

namespace NarrowGauge
{
    /// <summary>
    /// Other mods may carry their own copy of NarrowGauge.dll. The game runs only the first copy it comes to and
    /// refuses the rest, so two copies do no harm, but the one running can be the older. If a newer one is
    /// installed, say so in the game's message log. Looks where the game looks for mods, one folder deep.
    /// </summary>
    internal static class OtherCopies
    {
        internal static void Check(IModContext context)
        {
            try
            {
                Assembly own = typeof(OtherCopies).Assembly;
                string ownPath = Path.GetFullPath(own.Location);
                Version ownVersion = own.GetName().Version, newest = ownVersion;
                string newestPath = null;
                foreach (string root in new[]
                {
                    Path.Combine(Application.streamingAssetsPath, "AssetPacks"),
                    FilesystemAssetPackSource.GetModsPath(),
                    FilesystemAssetPackSource.GetModDevPath(),
                })
                {
                    if (!Directory.Exists(root)) continue;
                    foreach (string dir in Directory.GetDirectories(root))
                    {
                        string path = Path.GetFullPath(Path.Combine(dir, Path.GetFileName(ownPath)));
                        if (!File.Exists(path) || string.Equals(path, ownPath, StringComparison.OrdinalIgnoreCase)) continue;
                        Version version;
                        try { version = AssemblyName.GetAssemblyName(path).Version; }
                        catch (Exception ex) { Loader.Log($"Can't read {path}: {ex.Message}"); continue; }
                        Loader.Log($"Another copy, version {version.ToString(3)}, is in {dir}");
                        if (version <= newest) continue;
                        newest = version;
                        newestPath = dir;
                    }
                }
                if (newestPath != null)
                    MessageLog.Warning(context.ModIdentifier,
                        $"Narrow Gauge {ownVersion.ToString(3)} is running from \"{Path.GetDirectoryName(ownPath)}\", but a newer version, " +
                        $"{newest.ToString(3)}, is in \"{newestPath}\". To use it, close the game and copy its NarrowGauge.dll over the older one.",
                        "NarrowGauge");
            }
            catch (Exception ex)
            {
                context.Log.Error(ex, "[NarrowGauge] looking for other copies");
            }
        }
    }
}
