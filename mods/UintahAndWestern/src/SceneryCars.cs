using System;
using HarmonyLib;
using System.Collections.Generic;
using System.Linq;
using UI.EngineRoster;
using System.Reflection;
using Game.Messages;
using KeyValue.Runtime;
using Model;
using Model.Database;
using Model.Definition.Data;
using Model.Definition.Components;
using Model.Definition;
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
    /// (segment, metres from its B end); a yard re-run of --site we renumbers S-yd-we-*: recompute them. Recomputed
    /// 2026-12-17 (the log: "segment ... not found" for all eight): the docks' standard-gauge stubs had been lengthened
    /// (60-120 m now), so each car keeps its old spot, now part way along its stub (within 2 m of where it stood).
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
        };

        // Wellington transfer docks (author, 2026-12-17: the cars fouled a switch, stood at the wrong docks and weren't coupled;
        // the docks' standard-gauge tracks had been re-laid): one coupled cut per dock on its standard-gauge track (7 m right
        // of the dock's structure, lore/wellington/transloads.py), centred on the structure, the bumper end east. The marker
        // is the cut's east end; the cut trails west onto the far segments listed.
        private static readonly (string name, (string def, string mark, string style, string load)[] cars, string segment, float distance, bool fromA, string[] far)[] DockCuts =
        {
            ("general transfer dock", new[] { (Boxcar, "D&RG", MineralRed, (string)null), (Boxcar, "OSL", DarkBrown, (string)null), (Boxcar, "SP", BrownRed, (string)null) },
                "S-yd-we-01cd-0454", 20.5f, true, new[] { "S-yd-we-5f53-0453", "S-yd-we-01cd-0454" }),
            ("liquid transfer", new[] { (Tank, "UTLX", TankBlack, (string)null), (Tank, "GATX", TankBlack, (string)null) },
                "S-yd-we-3282-0464", 12.5f, true, new[] { "S-yd-we-08f7-0463", "S-yd-we-3282-0464" }),
            ("coal transload", new[] { (Hopper, "D&RG", MineralRed, (string)null), (Hopper, "UTAH", NearBlack, (string)null), (Hopper, "D&RG", Muddy, (string)null) },
                "S-yd-we-e9a9-0475", 37.5f, true, new[] { "S-yd-we-e9a9-0475", "S-yd-we-d9f9-0474" }),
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
                foreach (Car car in tc.LastPlacedTrain ?? new List<Car>()) NotOurs(car);
                placed++;
            }
            Loader.Log($"Scenery cars: {placed} of {Cars.Length} on the Rio Grande's smelter siding and the docks' standard-gauge stubs, not the player's");
            foreach (var t in Trains) PlaceCut(t.name, t.cars.Select(c => (c.def, t.mark, c.style, c.load)).ToArray(), t.segment, t.distance, t.fromA, t.far);
            foreach (var d in DockCuts) PlaceCut(d.name, d.cars, d.segment, d.distance, d.fromA, d.far);
        }

        /// <summary>
        /// Staged trains, not the player's (no "owned"), standing for the look of the place:
        /// - The 2 ft lines worked (author, 2026-12-14, punchlist 22): Industrial Railways Porters and mine cars on the Dyer
        ///   mine line (copper ore) and on a slag bank tipping track (coal standing in for slag: the game has no slag load).
        ///   Industrial Railways is optional: without it these are skipped with one log line.
        /// - A Rio Grande passenger train on the union depot's standard-gauge track at Wellington (punchlist 34): a base-game
        ///   4-6-0, the big T-21 (there is no base-game 4-4-0) and three wooden coaches, the engine at the depot's west end.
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
            // Lettered Rio Grande Western (author, 2026-12-17, "I've been told that it and its train should be lettered Rio
            // Grande Western"), with a T-22 ten-wheeler ("more realistic after looking at some photos"; a T-21 before it):
            // the Rio Grande's standard-gauge power outclasses the U&W's An-17s.
            ("RGW passenger train", "RGW", new[]
                {
                    ("rr/ls-460-t22", (string)null, (string)null),
                    ("rr/pb-pullman-lw-wood-19xx", "rr/style-tuscan", (string)null),
                    ("rr/pb-pullman-lw-wood-19xx", "rr/style-tuscan", (string)null),
                    ("rr/pb-pullman-lw-wood-19xx", "rr/style-tuscan", (string)null),
                },
                "S-yd-we-e13a-0398", 7.6f, true, new[] { "S-yd-we-4999-0399", "S-yd-we-02fb-0400" }),
        };

        // Braked, and explicitly not the player's (author, 2026-12-17: the D&RG passenger train came out owned, "D&RG #1
        // should not be owned by my railroad"; its descriptors carry no "owned", so set it false outright).
        private static void NotOurs(Car car)
        {
            car.SetHandbrake(true);
            car.KeyValueObject[Car.KeyOwned] = Value.Bool(false);
            car.KeyValueObject[KeyScenery] = Value.Bool(true);
            SceneryOffMapPatch.Update(car);     // the engine's map icon was set up before the tag
        }

        internal const string KeyScenery = "uw.scenery";

        /// <summary>A scenery car: tagged at placement, or (saves from before the tag, 2026-12-17) a car of one of the
        /// scenery roads that the player doesn't own.</summary>
        internal static bool IsScenery(Car car) =>
            car != null && (car.KeyValueObject[KeyScenery].BoolValue ||
                            (!car.IsOwnedByPlayer && car.Ident.ReportingMark != null && Lettering.ContainsKey(car.Ident.ReportingMark)));

        // The name painted on a car whose lettering is the railroad's name (decal content "RailroadName"): the game paints
        // the player's company name there unless the car's style sets the text (DecalComponentBuilder.GetStyleText), so
        // the D&RG's engine and coaches came out lettered Uintah & Western (author, 2026-12-17). The base game's cars
        // give that decal the class railroadName; the Industrial Railways Porters only "lettering" (shared with the road
        // number), so theirs are set by decal id.
        private static readonly Dictionary<string, string> Lettering = new Dictionary<string, string>
        {
            ["D&RG"] = "Denver & Rio Grande",
            ["RGW"] = "Rio Grande Western",
            ["MRC"] = "M. R. C. Co.",
        };

        private static Value Style(string mark, string styleId, CarDefinition definition)
        {
            var style = new Dictionary<string, Value>();
            if (styleId != null) style["id"] = Value.String(styleId);
            if (Lettering.TryGetValue(mark, out string name))
            {
                // Only selectors that match a decal on this car (the game warns about each one that matches nothing,
                // 2026-12-17: the mine cars have no name decal, the D&RG's cars no decal ids of the Porters')
                var text = Value.Dictionary(new Dictionary<string, Value> { ["text"] = Value.String(name) });
                var styles = new Dictionary<string, Value>();
                if (definition.Components != null)
                foreach (var entry in definition.Components)
                {
                    if (!(entry.Value is DecalComponent decal) || decal.Content.Value != "RailroadName") continue;
                    bool byClass = (decal.ComputedStyleClass ?? "").Split(new[] { ',', ' ' }, StringSplitOptions.RemoveEmptyEntries).Contains("railroadName");
                    styles[byClass ? "Decal.railroadName" : "Decal#" + entry.Key] = text;
                }
                if (styles.Count > 0) style["styles"] = Value.Dictionary(styles);
            }
            return style.Count > 0 ? Value.Dictionary(style) : Value.Null();
        }

        private static void PlaceCut(string name, (string def, string mark, string style, string load)[] cars, string segmentId, float distance, bool fromA, string[] far)
        {
            try
            {
                var tc = TrainController.Shared;
                var library = tc.ContentLibrary;
                var missing = cars.Select(c => c.def).Where(d => library.CarDefinitionInfoForIdentifier(d) == null).Distinct().ToList();
                if (missing.Count > 0) { Loader.Log($"Scenery train ({name}): skipped, not installed: {string.Join(", ", missing)}"); return; }
                TrackSegment segment = Graph.Shared.GetSegment(segmentId);
                if (segment == null) { Loader.LogError($"Scenery train ({name}): segment {segmentId} not found"); return; }

                var descriptors = new List<CarDescriptor>();
                foreach (var c in cars)
                {
                    var info = library.CarDefinitionInfoForIdentifier(c.def);
                    var properties = new Dictionary<string, Value>();
                    Value style = Style(c.mark, c.style, info.Definition);
                    if (style.Type != KeyValue.Runtime.ValueType.Null) properties["style"] = style;
                    if (c.load != null && CarLoadLibrary.TryGetLoad(c.load, out Load load) && info.Definition.TryGetLoadSlotIndex(load, out int slot))
                    {
                        float max = info.Definition.LoadSlots[slot].CalculateMaximumCapacity(load, info.Definition);
                        var (key, value) = CarOpsExtensions.KeyValueForLoadInfo(slot, new CarLoadInfo(load.id, max));
                        properties[key] = value;
                    }
                    else if (c.load != null) Loader.LogError($"Scenery train ({name}): {c.def} takes no {c.load}; placed empty");
                    CarSpawning.AddCarSmart(descriptors, new CarDescriptor(info, new CarIdent(c.mark, null), properties: properties), library,
                        tender => new CarDescriptor(tender, new CarIdent(c.mark, null), properties: new Dictionary<string, Value>()));
                }
                float length = descriptors.Sum(d => d.DefinitionInfo.Definition.Length + 1f);

                var loc = new Location(segment, distance, fromA ? TrackSegment.End.A : TrackSegment.End.B);
                Location? chosen = null;
                foreach (Location candidate in new[] { loc, loc.Flipped() })
                {
                    try
                    {
                        Location farEnd = Graph.Shared.LocationByMoving(candidate, -length);
                        if (farEnd.IsValid && farEnd.segment != null && far.Contains(farEnd.segment.id)) { chosen = candidate; break; }
                    }
                    catch (Exception) { /* ran off the end of the track */ }
                }
                if (chosen == null) { Loader.LogError($"Scenery train ({name}): {length:0} m doesn't fit at {segmentId} {distance:0.0} m"); return; }
                tc.PlaceTrain(chosen.Value, descriptors, null, 1f, PlaceTrainHandbrakes.Automatic);
                foreach (Car car in tc.LastPlacedTrain ?? new List<Car>()) NotOurs(car);
                Loader.Log($"Scenery train ({name}): {descriptors.Count} cars, {length:0} m, not the player's");
            }
            catch (Exception ex) { Loader.LogError($"Scenery train ({name}) failed: {ex.Message}"); }
        }
    }

    // Scenery engines stand for the look of the place, the D&RG's train and Mount Royal Copper's Porters: the player
    // can't take control of one (author, 2026-12-17: "it's still controllable by me"). The game has no ownership gate
    // on engine control (every engine was the player's until now), so a scenery engine can't become the selected car.
    [HarmonyPatch(typeof(TrainController), nameof(TrainController.SelectedCar), MethodType.Setter)]
    internal static class SceneryNotSelectablePatch
    {
        private static bool Prefix(Car value) => !(value is BaseLocomotive && SceneryCars.IsScenery(value));
    }

    [HarmonyPatch(typeof(TrainController), nameof(TrainController.SelectedLocomotive), MethodType.Getter)]
    internal static class SceneryNotSelectedPatch
    {
        private static void Postfix(ref BaseLocomotive __result)
        {
            if (__result != null && SceneryCars.IsScenery(__result)) __result = null;
        }
    }

    // ... nor see one in the Engine Roster (author, 2026-12-17: "That's what bothers me most"). The roster lists every
    // engine on the map (EngineRosterPanel.Rebuild: TrainController.Cars, locomotives not in bardo), so the car list it
    // reads is filtered.
    [HarmonyPatch(typeof(EngineRosterPanel), "Rebuild")]
    internal static class SceneryNotInRosterPatch
    {
        private static readonly MethodInfo Cars = AccessTools.PropertyGetter(typeof(TrainController), nameof(TrainController.Cars));

        internal static IReadOnlyCollection<Car> WithoutScenery(IReadOnlyCollection<Car> cars) =>
            cars.Where(c => !(c is BaseLocomotive) || !SceneryCars.IsScenery(c)).ToList();

        private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            bool found = false;
            foreach (CodeInstruction ins in instructions)
            {
                yield return ins;
                if (ins.Calls(Cars))
                {
                    yield return CodeInstruction.Call(typeof(SceneryNotInRosterPatch), nameof(WithoutScenery));
                    found = true;
                }
            }
            if (!found) Loader.LogError("Engine Roster: car list not found; scenery engines will show in it");
        }
    }

    // ... nor on the map as an engine icon (author, 2026-12-17). Car.UpdateMapIconActive shows the icon of any engine not
    // in bardo; a scenery engine's is hidden.
    [HarmonyPatch(typeof(Car), "UpdateMapIconActive")]
    internal static class SceneryOffMapPatch
    {
        private static readonly AccessTools.FieldRef<Car, UI.Map.MapIcon> Icon = AccessTools.FieldRefAccess<Car, UI.Map.MapIcon>("MapIcon");
        private static readonly MethodInfo UpdateActive = AccessTools.Method(typeof(Car), "UpdateMapIconActive");

        internal static void Update(Car car) => UpdateActive.Invoke(car, null);

        private static void Postfix(Car __instance)
        {
            var icon = Icon(__instance);
            if (icon != null && SceneryCars.IsScenery(__instance)) icon.gameObject.SetActive(false);
        }
    }
}
