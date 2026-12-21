using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using Model.Ops;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Passenger fares on a long map (author, 2026-12-20, playthrough 1: "didn't really get paid for pax? first run to
    /// wellington, had a number of pax, but little pay").
    ///
    /// The game prices a fare by the track distance between the two stops (PassengerStop.QueuePayment): $1 at 2 miles up
    /// to $8 at 50 miles, nothing more past 50. The distance comes from GraphRouteSearchExtension.TryFindDistance, an A*
    /// route search with the default limit of 5000 iterations. Our main line has about 3000 nodes from Wellington to Myton
    /// alone, so the search ran out on the long trips and those passengers paid nothing at all (Player.log 2026-12-20:
    /// "No route between" Myton and Wellington, Gilsonite and Vernal, Dutch and Vernal). The same search prices freight
    /// waybills (OpsController.TryDistanceInMiles), so long-haul freight was unpriced too.
    ///
    /// The zero-pay part is fixed by <see cref="RouteSearchBudget"/> (waypoints workstream, 2026-12-20), which scales the
    /// search budget with distance on our map; TryFindDistance goes through the RouteSearch.FindRoute it patches.
    ///
    /// This patch: on our map the fare keeps the base game's per-mile rate past 50 miles ($7 per 48 miles, about 15
    /// cents a mile) instead of stopping at $8. Myton to Wellington (84 mi) pays $13 a head, Wellington to Vernal $19.
    /// It only prices a distance the route search found; below 50 miles fares are the base game's.
    /// </summary>
    [HarmonyPatch(typeof(PassengerStop), "QueuePayment")]
    internal static class LongFarePatch
    {
        private static readonly MethodInfo InverseLerp = AccessTools.Method(typeof(Mathf), nameof(Mathf.InverseLerp));
        private static readonly MethodInfo Lerp = AccessTools.Method(typeof(Mathf), nameof(Mathf.Lerp));

        /// <summary>The fare curve's position: as the game's below 50 miles, past 1 beyond it on our map.</summary>
        public static float FareT(float a, float b, float miles)
            => Desert.Active ? Mathf.Max(0f, (miles - a) / (b - a)) : Mathf.InverseLerp(a, b, miles);

        private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            int n = 0;
            foreach (CodeInstruction ci in instructions)
            {
                if (ci.opcode == OpCodes.Call && ci.operand is MethodInfo m)
                {
                    if (m == InverseLerp) { ci.operand = AccessTools.Method(typeof(LongFarePatch), nameof(FareT)); n++; }
                    else if (m == Lerp) { ci.operand = AccessTools.Method(typeof(Mathf), nameof(Mathf.LerpUnclamped)); n++; }
                }
                yield return ci;
            }
            if (n != 2) Loader.LogError($"LongFarePatch: expected Mathf.InverseLerp and Mathf.Lerp in QueuePayment, patched {n}");
        }
    }
}
