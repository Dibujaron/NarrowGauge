using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using Model.Ops;

namespace UintahAndWestern
{
    /// <summary>
    /// Passengers last longer on a long map (author, 2026-12-21, playthrough 2: 22 passengers expired on day 1's run,
    /// "we need to extend the pax length").
    ///
    /// The game drops a passenger 4 game hours after they started waiting at a stop or boarded a car
    /// (<c>PassengerExpiration.Tick</c>: <c>TimeWeather.Now.AddingHours(-4f)</c>, <c>ExpirationTimeInGameHours</c> = 4).
    /// On the base map that is a whole trip. Here the Wellington – Vernal train takes about 4.5 hours (Player.log
    /// 2026-12-21, An-17 No. 4 with two coaches), so passengers riding through from Wellington expired on board.
    /// In timetable mode the game also offers only destinations reached within 4 hours of departure
    /// (<c>PassengerStopTimetableLogic.GetTimetableDestinations</c>), to match.
    ///
    /// On this map both become <see cref="Hours"/>. Other maps keep the game's 4.
    /// </summary>
    internal static class PassengerExpiry
    {
        internal const float Hours = 8f;
        private const float GameHours = 4f;

        public static float Expiry() => Desert.Active ? Hours : GameHours;
        public static float NegExpiry() => -Expiry();

        /// <summary>Replaces the one <c>ldc.r4 <paramref name="value"/></c> with a call to <paramref name="with"/>.</summary>
        internal static IEnumerable<CodeInstruction> Swap(IEnumerable<CodeInstruction> instructions, float value,
                                                          string with, string where)
        {
            int n = 0;
            MethodInfo call = AccessTools.Method(typeof(PassengerExpiry), with);
            foreach (CodeInstruction ci in instructions)
            {
                if (ci.opcode == OpCodes.Ldc_R4 && ci.operand is float f && f == value)
                {
                    n++;
                    yield return new CodeInstruction(OpCodes.Call, call).MoveLabelsFrom(ci).MoveBlocksFrom(ci);
                    continue;
                }
                yield return ci;
            }
            if (n != 1) Loader.LogError($"PassengerExpiry: expected one {value}f in {where}, replaced {n}");
        }

        [HarmonyPatch(typeof(PassengerExpiration), "Tick")]
        internal static class TickPatch
        {
            private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
                => Swap(instructions, -GameHours, nameof(NegExpiry), "PassengerExpiration.Tick");
        }

        [HarmonyPatch(typeof(PassengerStopTimetableLogic), nameof(PassengerStopTimetableLogic.GetTimetableDestinations))]
        internal static class TimetablePatch
        {
            private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
                => Swap(instructions, GameHours, nameof(Expiry), "PassengerStopTimetableLogic.GetTimetableDestinations");
        }
    }
}
