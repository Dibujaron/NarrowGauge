using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using Game.MapEditor;
using HarmonyLib;
using Map.Runtime;
using Newtonsoft.Json.Linq;
using UI.Builder;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Map editor: a "Fetch main-line corridor" button in the Fetch Terrain window.
    ///
    /// The stock window only fetches a square of up to 11 x 11 tiles around the camera. The U&W
    /// main line is 117 km long, so this fetches the tiles listed in corridor.json (mod folder,
    /// written by tools/corridor.py: the tiles along the line, in order outward from Myton). It
    /// runs the game's own fetch (TerrainFetchService.FetchTiles: Mapterhorn elevation, then
    /// WorldCover land cover) inside the window's own session, so the progress bar, Cancel and
    /// error reporting all work as for a normal fetch. Tiles already fetched are skipped, so it
    /// can be cancelled and resumed.
    /// </summary>
    [HarmonyPatch(typeof(TerrainFetchWindow), "BuildContent")]
    internal static class CorridorFetch
    {
        static void Postfix(TerrainFetchWindow __instance, UIPanelBuilder builder)
        {
            try
            {
                if (!Desert.Active) return;
                TerrainFetchSession session = __instance.Controller?.TerrainFetchSession;
                MapStore store = session?.Store;
                string basePath = TerrainAuthoring.WritableBasePath;
                if (session == null || store == null || basePath == null || session.IsRunning) return;
                string file = Path.Combine(Path.GetDirectoryName(basePath.TrimEnd('/', '\\')), "corridor.json");
                if (!File.Exists(file)) return;
                List<Vector2Int> tiles = ReadTiles(file);
                List<Vector2Int> missing = tiles.Where(t => !store.HasTileDataAt(t)).ToList();
                builder.AddHRule();
                builder.AddLabel($"U&W main-line corridor: {tiles.Count} tiles, {missing.Count} still to fetch.");
                if (missing.Count == 0) return;
                builder.AddButton($"Fetch main-line corridor ({missing.Count} tiles)", () => Start(session, store, missing));
                builder.AddLabel("<style=Footnote>Fetches outward from Myton along the located main line. Cancel any time; it resumes where it stopped.</style>");
            }
            catch (Exception ex) { Loader.LogError($"Corridor fetch panel: {ex}"); }
        }

        static List<Vector2Int> ReadTiles(string file)
        {
            JObject o = JObject.Parse(File.ReadAllText(file));
            return o["tiles"].Select(t => new Vector2Int((int)t[0], (int)t[1])).ToList();
        }

        static void Start(TerrainFetchSession session, MapStore store, List<Vector2Int> tiles)
        {
            MethodInfo begin = AccessTools.Method(typeof(TerrainFetchSession), "Begin");
            MethodInfo fetch = AccessTools.Method(typeof(TerrainFetchService), "FetchTiles");
            MethodInfo register = AccessTools.Method(typeof(TerrainFetchSession), "RegisterTileSet");
            MethodInfo notify = AccessTools.Method(typeof(TerrainFetchSession), "NotifyRunningMap");
            PropertyInfo lastResult = AccessTools.Property(typeof(TerrainFetchSession), "LastResult");
            if (begin == null || fetch == null || notify == null || lastResult == null)
            {
                Loader.LogError("Corridor fetch: the game's fetch internals have changed; use the normal Fetch button.");
                return;
            }
            Loader.Log($"Corridor fetch: {tiles.Count} tiles");
            Func<IProgress<TerrainFetchProgress>, CancellationToken, Task> body = async (progress, ct) =>
            {
                var task = (Task<TerrainFetchResult>)fetch.Invoke(null, new object[] { store, tiles, progress, ct });
                TerrainFetchResult result = await task;
                lastResult.SetValue(session, result);
                Loader.Log($"Corridor fetch done: {result.TotalTiles} tiles, {result.FailedTiles} failed");
                if (store.AllTilePositions.Any())
                {
                    register?.Invoke(session, new object[] { store.BasePath });
                    notify.Invoke(null, new object[] { store.BasePath });
                }
            };
            begin.Invoke(session, new object[] { "corridor fetch", body });
        }
    }
}
