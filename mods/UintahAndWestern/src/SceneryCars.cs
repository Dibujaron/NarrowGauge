using System;
using System.Collections.Generic;
using System.Linq;
using Game.Messages;
using KeyValue.Runtime;
using Model;
using Model.Database;
using Model.Ops;
using Model.Ops.Definition;
using Track;

namespace UintahAndWestern
{
    /// <summary>
    /// Foreign cars set out at new game for the look of the place, not the player's: no "owned" property, so they are
    /// off the roster and out of the player's car counts. On the Rio Grande's smelter siding at Wellington (author,
    /// 2026-12-13): "four hoppers at the end, at least half labeled for RGW, and then a couple of boxcars in front of the
    /// structure there" (the copper house). Each car goes back where the author spotted it in their save (the save's
    /// track location of that car: segment, distance, end); the Rio Grande Western was the line through Wellington until
    /// the D&amp;RG absorbed it in 1908, so its cars still mix with the parent road's.
    ///
    /// Also (punchlist, author 2026-12-13: "D&amp;RG rolling stock at the interchange", the simple way): Rio Grande cars on
    /// the standard-gauge stubs of the Wellington transfer docks (lore/wellington/plan.py DOCKS), spotted back from each
    /// stub's bumper: three boxcars at the general transfer dock, two tank cars at the liquid transfer, four hoppers at
    /// the coal transload. The livestock transfer's stub stays empty (no base-game stock car). They never move; the
    /// docks' standard-gauge side is scenery until the Home Fleet docks are built. Spots computed from Data/Map.json
    /// (segment, metres from its B end); a yard re-run of --site we renumbers S-yd-we-*: recompute them.
    /// </summary>
    internal static class SceneryCars
    {
        private const string Hopper = "rr/hm-hopper02", Boxcar = "rr/xm-boxcar05", Tank = "rr/tm-tankcar02";
        // Paint: the browns and reds of the day, one car to the next (each road its own, and each car its own age).
        private const string MineralRed = "rr/style-mineral-red", Tuscan = "rr/style-tuscan", OxideRed = "rr/style-oxide-red",
            DarkBrown = "rr/style-dark-brown", BrownRed = "rr/style-oxide-brown-red", Muddy = "rr/style-muddy-brown",
            NearBlack = "rr/style-near-black", TankBlack = "rr/style-tank-black";

        // Roads (author, 2026-12-14: not all Rio Grande; some interchanged from nearby roads). The D&RG is the connection,
        // so most cars are its own, some still lettered RGW (merged 1908); the rest came on through Salt Lake City or Carbon
        // County: Union Pacific and its Oregon Short Line, the Southern Pacific, the Western Pacific (1910), the Utah Railway
        // (1914, Carbon County coal), and the tank lines (tank cars were private: UTLX, GATX).
        private static readonly (string def, string mark, string style, string segment, float distance, bool endIsA)[] Cars =
        {
            (Hopper, "D&RG", MineralRed, "S-yd-sm-52ce-0072", 19.270f, false),   // smelter siding: coal in, matte out
            (Hopper, "UTAH", NearBlack, "S-yd-sm-52ce-0072", 8.098f, false),
            (Hopper, "RGW", BrownRed, "S-yd-sm-5946-0073", 18.237f, false),
            (Hopper, "D&RG", Muddy, "S-yd-sm-5946-0073", 7.065f, false),
            (Boxcar, "UP", OxideRed, "S-yd-sm-ad70-0069", 6.358f, false),
            (Boxcar, "D&RG", Tuscan, "S-yd-sm-1341-0070", 15.054f, false),
            // Wellington transfer docks, standard-gauge stubs (from the bumper back)
            (Boxcar, "D&RG", MineralRed, "S-yd-we-35ce-0338", 8f, false),      // general transfer dock
            (Boxcar, "OSL", DarkBrown, "S-yd-we-35ce-0338", 22f, false),
            (Boxcar, "SP", BrownRed, "S-yd-we-3e0e-0337", 2.666f, false),
            (Tank, "UTLX", TankBlack, "S-yd-we-7f4a-0348", 8f, false),        // liquid transfer
            (Tank, "GATX", TankBlack, "S-yd-we-7f4a-0348", 21f, false),
            (Hopper, "D&RG", MineralRed, "S-yd-we-1e22-0360", 7f, false),    // coal transload
            (Hopper, "UTAH", NearBlack, "S-yd-we-1e22-0360", 18f, false),
            (Hopper, "D&RG", Muddy, "S-yd-we-1e22-0360", 29f, false),
        };

        internal static void Place()
        {
            var tc = TrainController.Shared;
            int placed = 0;
            foreach (var c in Cars)
            {
                TrackSegment segment = Graph.Shared.GetSegment(c.segment);
                var info = tc.ContentLibrary.CarDefinitionInfoForIdentifier(c.def);
                if (segment == null || info == null)
                {
                    Loader.LogError($"Scenery car {c.mark} {c.def}: {(segment == null ? "segment " + c.segment : "definition")} not found");
                    continue;
                }
                var properties = new Dictionary<string, Value>();
                if (c.style != null)
                    properties["style"] = Value.Dictionary(new Dictionary<string, Value> { ["id"] = Value.String(c.style) });
                var descriptor = new CarDescriptor(info, new CarIdent(c.mark, null), properties: properties);
                var loc = new Location(segment, c.distance, c.endIsA ? TrackSegment.End.A : TrackSegment.End.B);
                // The spots are measured from the bumper end with each car lying away from it; the game lays a cut
                // backwards from its location, so place it flipped. The other way only if that doesn't fit, and one car
                // that fits neither way must not stop the rest (2026-12-14: the last smelter hopper did, and the
                // docks' cars were never placed).
                bool done = false;
                foreach (Location at in new[] { loc.Flipped(), loc })
                {
                    try
                    {
                        tc.PlaceTrain(at, new List<CarDescriptor> { descriptor }, null, 1f, PlaceTrainHandbrakes.Automatic);
                        done = true;
                        break;
                    }
                    catch (Exception) { /* not enough track this way */ }
                }
                if (!done)
                {
                    Loader.LogError($"Scenery car {c.mark} {c.def} at {c.segment} {c.distance:0.0} m: not enough track either way");
                    continue;
                }
                foreach (Car car in tc.LastPlacedTrain ?? new List<Car>()) car.SetHandbrake(true);
                placed++;
            }
            Loader.Log($"Scenery cars: {placed} of {Cars.Length} on the Rio Grande's smelter siding and the docks' standard-gauge stubs, not the player's");
            foreach (var t in Trains) PlaceTrain(t);
        }

        /// <summary>
        /// Staged trains, not the player's (no "owned"), standing for the look of the place:
        /// - The 2 ft lines worked (author, 2026-12-14, punchlist 22): Industrial Railways Porters and mine cars on the Dyer
        ///   mine line (copper ore) and on a slag bank tipping track (coal standing in for slag: the game has no slag load).
        ///   Industrial Railways is optional: without it these are skipped with one log line.
        /// - A Rio Grande passenger train on the union depot's standard-gauge track at Wellington (punchlist 34): a base-game
        ///   4-6-0 (there is no base-game 4-4-0) and three wooden coaches, the engine at the depot's west end.
        /// The first car stands at the marker and the cut trails behind it, toward the far segments listed; a marker is
        /// (segment, metres from the end named). Track ids from Data/Map.json (lore/dyer/mineline.py, the smelter's
        /// plan.py, lore/wellington/plan.py).
        /// </summary>
        private static readonly (string name, string mark, (string def, string style, string load)[] cars, string segment, float distance, bool fromA, string[] far)[] Trains =
        {
            // Mount Royal Copper Co. owns both 2 ft lines (MRC). Dyer mine line (S-yd-dm-*): from the head house door (segment 0000's A end) to the portal. The dinky on the
            // contour 2 m past the R 25 curve's head-house side, five loaded cars trailing toward the portal.
            ("Dyer mine line", "MRC", new[]
                {
                    ("dibujaron/ir-porter-2ft", (string)null, (string)null),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-oxide", "rr/copper-ore"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-weathered", "rr/copper-ore"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-faded", "rr/copper-ore"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-oxide", "rr/copper-ore"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-weathered", "rr/copper-ore"),
                },
                "S-yd-dm-4ab7-0002", 2f, true, new[] { "S-yd-dm-4ab7-0002", "S-yd-dm-7f5c-0003" }),
            // Wellington slag bank (S-yd-sm-*, noroadbed.json): the 60 m tipping track 0085, from the fan switch (A) to the
            // bank's edge (B). Four loaded slag cars at the edge, the 0-4-2T behind them.
            ("slag bank", "MRC", new[]
                {
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-weathered", "rr/coal"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-faded", "rr/coal"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-weathered", "rr/coal"),
                    ("dibujaron/ir-minecar-2ft", "dibujaron/ir-minecar-style-oiled", "rr/coal"),
                    ("dibujaron/ir-porter042-2ft", (string)null, (string)null),
                },
                "S-yd-sm-377b-0085", 4f, false, new[] { "S-yd-sm-377b-0085" }),
            // Wellington union depot, Rio Grande depot track (S-yd-we-0393..0405, s 390 on): the depot's centre is near 250 m
            // along it, its porch and the plank crossing toward 268. The engine faces west at ~190 m, the coaches trail east.
            ("D&RG passenger train", "D&RG", new[]
                {
                    ("rr/ls-460-t17", (string)null, (string)null),
                    ("rr/pb-pullman-lw-wood-19xx", "rr/style-tuscan", (string)null),
                    ("rr/pb-pullman-lw-wood-19xx", "rr/style-tuscan", (string)null),
                    ("rr/pb-pullman-lw-wood-19xx", "rr/style-tuscan", (string)null),
                },
                "S-yd-we-e13a-0398", 7.6f, true, new[] { "S-yd-we-4999-0399", "S-yd-we-02fb-0400" }),
        };

        private static void PlaceTrain((string name, string mark, (string def, string style, string load)[] cars, string segment, float distance, bool fromA, string[] far) t)
        {
            try
            {
                var tc = TrainController.Shared;
                var library = tc.ContentLibrary;
                var missing = t.cars.Select(c => c.def).Where(d => library.CarDefinitionInfoForIdentifier(d) == null).Distinct().ToList();
                if (missing.Count > 0) { Loader.Log($"Scenery train ({t.name}): skipped, not installed: {string.Join(", ", missing)}"); return; }
                TrackSegment segment = Graph.Shared.GetSegment(t.segment);
                if (segment == null) { Loader.LogError($"Scenery train ({t.name}): segment {t.segment} not found"); return; }

                var descriptors = new List<CarDescriptor>();
                foreach (var c in t.cars)
                {
                    var info = library.CarDefinitionInfoForIdentifier(c.def);
                    var properties = new Dictionary<string, Value>();
                    if (c.style != null) properties["style"] = Value.Dictionary(new Dictionary<string, Value> { ["id"] = Value.String(c.style) });
                    if (c.load != null && CarLoadLibrary.TryGetLoad(c.load, out Load load) && info.Definition.TryGetLoadSlotIndex(load, out int slot))
                    {
                        float max = info.Definition.LoadSlots[slot].CalculateMaximumCapacity(load, info.Definition);
                        var (key, value) = CarOpsExtensions.KeyValueForLoadInfo(slot, new CarLoadInfo(load.id, max));
                        properties[key] = value;
                    }
                    else if (c.load != null) Loader.LogError($"Scenery train ({t.name}): {c.def} takes no {c.load}; placed empty");
                    CarSpawning.AddCarSmart(descriptors, new CarDescriptor(info, new CarIdent(t.mark, null), properties: properties), library,
                        tender => new CarDescriptor(tender, new CarIdent(t.mark, null), properties: new Dictionary<string, Value>()));
                }
                float length = descriptors.Sum(d => d.DefinitionInfo.Definition.Length + 1f);

                var loc = new Location(segment, t.distance, t.fromA ? TrackSegment.End.A : TrackSegment.End.B);
                Location? chosen = null;
                foreach (Location candidate in new[] { loc, loc.Flipped() })
                {
                    try
                    {
                        Location farEnd = Graph.Shared.LocationByMoving(candidate, -length);
                        if (farEnd.IsValid && farEnd.segment != null && t.far.Contains(farEnd.segment.id)) { chosen = candidate; break; }
                    }
                    catch (Exception) { /* ran off the end of the track */ }
                }
                if (chosen == null) { Loader.LogError($"Scenery train ({t.name}): {length:0} m doesn't fit at {t.segment} {t.distance:0.0} m"); return; }
                tc.PlaceTrain(chosen.Value, descriptors, null, 1f, PlaceTrainHandbrakes.Automatic);
                foreach (Car car in tc.LastPlacedTrain ?? new List<Car>()) car.SetHandbrake(true);
                Loader.Log($"Scenery train ({t.name}): {descriptors.Count} cars, {length:0} m, not the player's");
            }
            catch (Exception ex) { Loader.LogError($"Scenery train ({t.name}) failed: {ex.Message}"); }
        }
    }
}
