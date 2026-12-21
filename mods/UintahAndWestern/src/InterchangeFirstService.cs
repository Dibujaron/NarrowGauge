using System;
using Game;
using Game.State;
using HarmonyLib;
using Model.Ops;

namespace UintahAndWestern
{
    /// <summary>
    /// A new game's first interchange service comes at once, not at the next 6:00 (author, 2026-12-20, playthrough 1:
    /// "Dyer: what about mining supplies? There's a track for them but I don't think they get ordered"). Industries
    /// order cars only at an interchange's service (OpsController.RequestIndustriesOrderCars), and the Narrow Gauge home
    /// fleet hands out its orders there too. A new game starts on day 1 at 7:00, an hour after the daily 6:00 service,
    /// so on the whole first day nothing on the line ordered anything: not Dyer's mining supplies, not the towns'
    /// freight. When the Wellington interchange has never been served, its first service is scheduled five game minutes on, as the
    /// game's own "extra service": the industries order and the free cars get their first orders on day 1.
    /// </summary>
    [HarmonyPatch(typeof(OpsController), "CheckServiceInterchanges")]
    internal static class InterchangeFirstService
    {
        private const string InterchangeId = "uw-wellington-interchange.interchange";
        private static OpsController _checked;                              // one check per loaded game

        private static void Prefix(OpsController __instance)
        {
            if (__instance == _checked || !StateManager.IsHost) return;
            try
            {
                if (!Desert.Active) return;
                foreach (Interchange ic in __instance.AllInterchanges)
                {
                    if (ic.Identifier != InterchangeId) continue;
                    _checked = __instance;
                    IndustryStorageHelper storage = ic.Industry.Storage;
                    if (storage.InterchangeLastServiced.HasValue || storage.InterchangeExtraScheduled.HasValue) return;
                    GameDateTime at = TimeWeather.Now.AddingDays(5f / 1440f);   // a few minutes on: the new game's cars are placed by then
                    ic.ScheduleExtra(at);
                    Loader.Log($"{InterchangeId}: never served; first service at {at}");
                    return;
                }
            }
            catch (Exception ex)
            {
                _checked = __instance;
                Loader.LogError("first interchange service: " + ex.Message);
            }
        }
    }
}
