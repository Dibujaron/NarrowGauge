using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UI.Builder;
using UI.Menu;

namespace UintahAndWestern
{
    /// <summary>
    /// The New Game menu on U&amp;W (punchlist item 9, author 2026-12-13): the game offers one Company start,
    /// "East Whittier Start" (progression id "ewh", hardwired in <c>NewGameMenu.GetMapOptions</c>), and the Company
    /// blurb tells of a flood, both the base map's. With U&amp;W picked as the map, the start is renamed and the blurb is
    /// ours. The id stays "ewh": <see cref="UwProgression"/> builds its progression and setup under exactly the ids the
    /// menu asks for. The map dropdown only sets the field, so it also rebuilds the panel here, or the start's label
    /// would keep the name of the map shown when the menu opened.
    /// </summary>
    internal static class UwNewGameMenu
    {
        // Placeholder names (author to settle; punchlist item 9).
        internal const string StartName = "Copper Boom Start";
        internal const string CompanyBlurb =
            "<style=p>Run the Rio Grande's narrow-gauge line into the Uinta Basin. Haul copper ore from Dyer down to the " +
            "smelter at Wellington, double the climbs, and build out sidings, branches and the road's own coal mine.</style>";

        private static readonly AccessTools.FieldRef<NewGameMenu, string> MapIdentifier =
            AccessTools.FieldRefAccess<NewGameMenu, string>("_mapIdentifier");

        internal static bool OursSelected(NewGameMenu menu) => menu != null && MapIdentifier(menu) == Desert.MapId;

        [HarmonyPatch(typeof(NewGameMenu), "GetMapOptions")]
        internal static class GetMapOptionsPatch
        {
            private static void Postfix(NewGameMenu __instance, object __result)
            {
                if (!OursSelected(__instance) || !(__result is IList list) || list.Count == 0) return;
                try
                {
                    var type = list[0].GetType();                                  // NewGameMenu.MapOption, private
                    for (int i = 0; i < list.Count; i++)
                    {
                        string id = (string)AccessTools.Field(type, "ProgressionId").GetValue(list[i]);
                        if (id == NewGameMenu.ProgressionIdEWH) list[i] = Activator.CreateInstance(type, StartName, id);
                    }
                }
                catch (Exception ex) { Loader.LogError($"Renaming the start failed: {ex}"); }
            }
        }

        [HarmonyPatch(typeof(NewGameMenu), "GameModeDescription", MethodType.Getter)]
        internal static class BlurbPatch
        {
            private static void Postfix(NewGameMenu __instance, ref string __result)
            {
                if (OursSelected(__instance) && Traverse.Create(__instance).Field("_gameMode").GetValue<Game.State.GameMode>() == Game.State.GameMode.Company)
                    __result = CompanyBlurb;
            }
        }

        /// <summary>The game's BuildMapSelector, with a rebuild when the map changes.</summary>
        [HarmonyPatch(typeof(NewGameMenu), "BuildMapSelector")]
        internal static class MapSelectorPatch
        {
            private static bool Prefix(NewGameMenu __instance, UIPanelBuilder builder)
            {
                try
                {
                    var options = (List<MapSelectionOption>)AccessTools.Method(typeof(NewGameMenu), "GetMapSelectionOptions").Invoke(__instance, null);
                    if (options.Count == 0) return true;                           // the game's own message
                    int num = Math.Max(0, options.FindIndex(o => o.Identifier == MapIdentifier(__instance)));
                    MapIdentifier(__instance) = options[num].Identifier;
                    if (options.Count != 1)
                    {
                        builder.Spacer(8f);
                        var values = options.Select(o => o.Label).ToList();
                        builder.AddField("Map", builder.AddDropdown(values, num, i =>
                        {
                            bool changed = MapIdentifier(__instance) != options[i].Identifier;
                            MapIdentifier(__instance) = options[i].Identifier;
                            if (changed) builder.Rebuild();
                        }));
                    }
                    return false;
                }
                catch (Exception ex) { Loader.LogError($"Map selector patch failed, using the game's: {ex}"); return true; }
            }
        }
    }
}
