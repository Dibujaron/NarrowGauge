using System;
using System.Collections.Generic;
using System.Linq;
using Game.Mow;
using Game.Progression;
using Game.State;
using HarmonyLib;
using Track;

namespace UintahAndWestern
{
    /// <summary>
    /// Deferred maintenance at a new game (author, 2026-12-20, playthrough 1: "some track should be in bad condition. Not a
    /// ton, but indicating deferred maintenance in trouble spots (bad bridge or three)"). A few spots start worn below the
    /// road's class 3, so the game posts a slow order there and paints the ties, and a MoW work car can bring them back up.
    /// Mild on purpose: slow orders, not derailments. Exceeding a posted class only damages cars and derails them at more
    /// than 6 mph over the posted speed (Car.ApplyCurvatureToModel, TrainMath.DerailmentForSpeedOnCurve).
    ///
    /// How the game does it (decompile, 2026-12-20, MoW update): a SetupDescriptor's initialTrackConditions are applied once
    /// by CompanyModeSetup.Setup through TrackConditionController.SetCondition(segment, condition, 0). A condition maps to
    /// a class (TrackConditionModel.GetEffectiveClassForCondition: up to 0.2 class 1, 10 mph; up to 0.4 class 2, 25 mph;
    /// up to 0.6 class 3, 40 mph), and the descriptor's own note says to pick mid-band. The game throws on a segment id it
    /// can't find, which would end the rest of the setup (the starting industry stock), so this doesn't go through the
    /// descriptor: a postfix on the same Setup sets each spot itself and skips what's missing. New game only; the save
    /// keeps the conditions after that.
    ///
    /// Spots are line tag and station range (node ids N-&lt;line&gt;-&lt;hash&gt;-&lt;metres&gt;, kept across mainline_to_map
    /// re-runs), every segment with both ends inside the range. Open lines only (track a milestone builds comes new).
    /// Kept off the Nine Mile trestle by Dutch (ml km 70.76) that the author reported as messed up (playthrough 1).
    /// </summary>
    internal static class TrackCondition
    {
        private sealed class Spot
        {
            public string Line, Name; public int From, To; public float Condition;
            public Spot(string line, int from, int to, float condition, string name) { Line = line; From = from; To = to; Condition = condition; Name = name; }
        }

        private static readonly Spot[] Spots =
        {
            // The long Gate Canyon trestle on the climb to the summit (114 m): 10 mph.
            new Spot("ml", 78608, 78722, 0.10f, "Gate Canyon trestle"),
            // The Uinta River bridge at Fort Duchesne (100 m, three spans) on the old Vernal Sub: 10 mph.
            new Spot("vs", 27150, 27250, 0.10f, "Fort Duchesne bridge"),
            // A Soldier Creek trestle just below the summit (63 m): 25 mph.
            new Spot("ml", 36568, 36631, 0.30f, "Soldier Creek trestle below the summit"),
            // Nine Mile Canyon below Minnie Maud, a straight reach where trains could otherwise run faster (750 m): 25 mph.
            new Spot("ml", 53976, 54726, 0.30f, "Nine Mile Canyon below Minnie Maud"),
        };

        private static int? Station(TrackNode n)
        {
            string id = n?.id; if (id == null) return null;
            string t = id.Substring(id.LastIndexOf('-') + 1);
            int x = t.IndexOf('x'); if (x >= 0) t = t.Substring(0, x);          // split_curves.py's '<station>x<i>' nodes
            return int.TryParse(t, out int s) ? s : (int?)null;
        }

        internal static void Apply()
        {
            var tcc = TrackConditionController.Shared;
            if (tcc == null) { Loader.LogError("Track condition: no TrackConditionController"); return; }
            var all = Graph.Shared.AllSegments.ToList();
            foreach (var spot in Spots)
            {
                string prefix = $"S-{spot.Line}-";
                var segs = all.Where(s => s.id.StartsWith(prefix, StringComparison.Ordinal)).Where(s =>
                {
                    int? a = Station(s.a), b = Station(s.b);
                    return a.HasValue && b.HasValue && a >= spot.From && a <= spot.To && b >= spot.From && b <= spot.To;
                }).ToList();
                if (segs.Count == 0) { Loader.LogError($"Track condition: {spot.Name}: no segments on {spot.Line} {spot.From}-{spot.To}"); continue; }
                foreach (var s in segs) tcc.SetCondition(s, spot.Condition, 0f);
                Loader.Log($"Track condition: {spot.Name}, {segs.Count} segment(s), {segs.Sum(s => s.GetLength()):0} m at {spot.Condition:0.00}");
            }
        }
    }

    [HarmonyPatch(typeof(CompanyModeSetup), nameof(CompanyModeSetup.Setup))]
    internal static class TrackConditionSetupPatch
    {
        private static void Postfix(SetupDescriptor setupDescriptor)
        {
            try
            {
                if (setupDescriptor == null || setupDescriptor.identifier != UwProgression.SetupId) return;
                if (!Desert.Active || Game.ActiveMapDefinition.IsEditTarget) return;
                TrackCondition.Apply();
            }
            catch (Exception ex) { Loader.LogError($"Track condition at new game failed: {ex}"); }
        }
    }
}
