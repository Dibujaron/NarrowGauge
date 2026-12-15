using System;
using System.Collections.Generic;
using Game.Messages;
using KeyValue.Runtime;
using Model;
using Model.Database;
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
            (Hopper, "UTAH", NearBlack, "S-yd-we-1e22-0360", 40f, false),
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
        }
    }
}
