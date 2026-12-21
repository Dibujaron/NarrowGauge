using System;
using System.Collections.Generic;
using System.Linq;
using Character;
using Game;
using Game.Messages;
using Game.Progression;
using Game.State;
using HarmonyLib;
using Helpers;
using KeyValue.Runtime;
using Model;
using Model.Database;
using Model.Ops;
using Model.Ops.AutoDestinations;
using Track;
using Track.Data;
using Track.Serialization;
using UI.Builder;
using UI.CompanyWindow;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// U&amp;W's Company-mode start and milestones, built at load time (lore/progression.md, "How the game does it").
    ///
    /// In the base game, progressions, milestones, map features and the new-game setup are scene objects. A custom
    /// map has none: a Company game on U&amp;W logs "Couldn't find progression ewh" and "Failed to find setup:
    /// ewh-steam" and runs without them. The New Game menu always asks for those two ids, so we build objects
    /// under exactly those ids and the game takes them as they are.
    ///
    /// So far (2026-12-12): the branches as milestones, two stages each, and the starting fleet at Myton and
    /// Wellington, worn but on the rails. Since playthrough 1 (author, 2026-12-20): the road was "suddenly brought back
    /// into service this week. Long-term problems still problems, but short term we have stuff": cars oiled, engines
    /// fuelled, the first loads waybilled, and only the old-days equipment worn (see <see cref="Wear"/>).
    /// </summary>
    internal static class UwProgression
    {
        internal const string ProgressionId = "ewh";   // NewGameMenu's only option, on every map
        internal const string SetupId = "ewh-steam";   // what NewGameMenu pairs with it

        // Track groups. The graph in Map.json has none; we add them while it is deserialized. Line track is
        // picked by tag and station: mainline_to_map.py names segments S-<tag>-<hash>-<station m>, the station
        // counted from the line's start (Myton for every branch), and keeps those ids across re-runs.
        private const int MoonLakeFrom = 16100;
        private static readonly (string group, string tag, int from, int to)[] LineGroups =
        {
            // Tabiona Branch (S-rv), in two stages (lore/branches.md): to Theodore ~1906, on to Hanna later.
            // Theodore's town tangent is centred near station 28,000; the split is the first node past it.
            ("uw-tabiona-1", "rv", 0, 28439),
            ("uw-tabiona-2", "rv", 28439, int.MaxValue),
            // Mountain Home Branch: S-mh runs Lake Fork Jct - Mountain Home, S-mu on to Moon Lake. The second stage ends at
            // the Lake Fork Mill (100 m past its highest switch, the engine track's at station 16,000); the last 8 km at up
            // to 4% are the Moon Lake Resort milestone (author, 2026-12-17: the line ends at the mill until the resort is built).
            ("uw-mtnhome-1", "mh", 0, int.MaxValue),
            ("uw-mtnhome-2", "mu", 0, MoonLakeFrom),
            ("uw-moonlake", "mu", MoonLakeFrom, int.MaxValue),
        };

        // Branch wyes (lore/wyes/plan.py, punchlist 48): the turning facility at a branch's end comes with the stage that
        // reaches it (tools/yard_to_map.py sites hw, mw).
        private static readonly (string group, string prefix)[] BranchWyes =
        {
            ("uw-tabiona-2", "S-yd-hw-"),   // Hanna
            ("uw-mtnhome-1", "S-yd-mw-"),   // Mountain Home: the passenger end (author, 2026-12-17: Moon Lake's 4% makes it a poor one)
            ("uw-moonlake", "S-yd-ml-"),    // Moon Lake: a turntable off the end of track and a runaround below the depot (punchlist 67)
            // (the Vernal wye, S-yd-vw-, is on the main line: open from the start)
        };

        // Each branch's yard lead: from the branch's first node back to the first switch (AddTrackGroups).
        private static readonly (string group, string start, string linePrefix)[] Leads =
        {
            ("uw-tabiona-1", "N-rv-6b59-000000", "S-rv-"),
            ("uw-mtnhome-1", "N-mh-6b59-000000", "S-mh-"),
        };

        // Milestone sidings (tools/siding_to_map.py): every segment S-sd-<name>-<hash>-<n> of a siding listed here is
        // its group uw-sd-<name>. The starting sidings (sc-foot, sc-summit, dutch, gc-summit) are not listed: open
        // from the start. An extension (<name>-x) leaves its siding at the last node before the old end turnout,
        // which then stays as a crossover; until it is built the siding looks complete (author, 2026-12-12).
        private static readonly (string name, string title, string description)[] Sidings =
        {
            ("bitter-creek", "Bitter Creek Siding", "Nine Mile Subdivision, km 21: a passing siding on the Soldier Creek climb."),
            ("upper-soldier", "Upper Soldier Creek Siding", "Nine Mile Subdivision, km 29: a passing siding on a breather of the Soldier Creek climb, the mid-climb meet."),
            ("sc-summit-x", "Soldier Summit Siding Extension", "Nine Mile Subdivision, km 38: lengthen the summit siding downhill toward Wellington, so a longer train can double the hill. The old turnout stays as a crossover."),
            ("sc-foot-x", "Soldier Creek Siding Extension", "Nine Mile Subdivision, km 15: lengthen the siding at the foot of the Soldier Creek climb toward the summit. The old turnout stays as a crossover."),
            ("minnie-maud", "Minnie Maud Siding", "Nine Mile Subdivision, km 45: a passing siding at Minnie Maud, the first stop in the canyon."),
            ("sheep-canyon", "Sheep Canyon Siding", "Nine Mile Subdivision, km 56: a passing siding in Nine Mile Canyon."),
            ("harper", "Harper Siding", "Nine Mile Subdivision, km 61: a passing siding at Harper, the old stage stop."),
            ("dutch-x", "Dutch Siding Extension", "Nine Mile Subdivision, km 69: lengthen the siding at Dutch, at the foot of Gate Canyon, toward Myton. The old turnout stays as a crossover."),
            ("upper-gate", "Gate Canyon Siding", "Nine Mile Subdivision, km 78: a passing siding halfway up the Gate Canyon climb."),
            ("fivemile", "Fivemile Canyon Siding", "Nine Mile Subdivision, km 94: a passing siding on the way down from Gate Summit."),
            ("gilsonite", "Gilsonite Siding", "Nine Mile Subdivision, km 110: a passing siding at Gilsonite, where the desert straight begins."),
            ("myton-bench", "Shannon Siding", "Nine Mile Subdivision, km 121: a passing siding on the bench above Myton, named for the road's first chief dispatcher, who ran the line by telegraph from the Myton office."),
            ("roosevelt", "Roosevelt Siding", "Vernal Subdivision, km 13: a passing siding at Roosevelt."),
            ("fort-duchesne", "Fort Duchesne Siding", "Vernal Subdivision, km 27: a passing siding at Fort Duchesne, the army post and the agency."),
            ("asphalt", "Asphalt Siding", "Vernal Subdivision, km 42: a passing siding between Fort Duchesne and Asphalt Ridge."),
            ("ashley", "Ashley Siding", "Vernal Subdivision, km 57: a passing siding on the way over Asphalt Ridge to the Ashley Valley."),
            ("vernal", "Vernal Siding", "Vernal Subdivision, km 70: a passing siding at Vernal."),
            ("dry-fork", "Dry Fork Siding", "Vernal Subdivision, Vernal + 12 km: a passing siding in the foothills toward Dry Fork, below the Uinta front."),
            ("gompers", "Gompers Canyon Siding", "Vernal Subdivision, Vernal + 29 km: a passing siding at Gompers Canyon, on the climb up the Uinta front."),
            ("taylor-mountain", "Taylor Mountain Siding", "Vernal Subdivision, Vernal + 48 km: a passing siding at the top of the Uinta front, on the Taylor Mountain plateau."),
            ("grasshopper", "Grasshopper Flat Siding", "Vernal Subdivision, Vernal + 58 km: a passing siding at Grasshopper Flat, in the pines on the plateau below Dyer."),
        };
        // Industries on a milestone siding's track: a "<siding>-works" feature, unlocked when the siding is complete,
        // carries them (as IndustrySpurs' works), so they stay out of the Company window until then.
        private static readonly Dictionary<string, string[]> SidingIndustries = new Dictionary<string, string[]>
        {
            // (Minnie Maud stock pens moved 2026-12-13 to their own house track off the main, open from the start)
        };

        // House tracks along a branch (siding_to_map, S-sd-<name>-*): built with the branch stage they stand on (their
        // segments join its track group), and their industries come on when that stage completes (a "<stage>-works"
        // feature), so nothing of a branch shows before it's built (author, 2026-12-12).
        private static readonly (string name, string stage, string[] industries)[] BranchHouseTracks =
        {
            ("theodore-house", "uw-tabiona-1", new[] { "uw-theodore-freight", "uw-theodore-mill" }),   // Theodore, rv km 27.8-28.05
            // The sawmills run like Whittier, on their landings' captive logs (author, 2026-12-14), so they come with the
            // first logging milestone, not the branch stage: the mill track joins its track group, the mill its -works.
            ("hanna-mill", "uw-log-hanna", new[] { "uw-hanna-mill" }),                    // sawmill near the end of the line
            ("mountain-home-mill", "uw-log-moraine", new[] { "uw-mountain-home-mill" }),  // sawmill near Mountain Home
        };

        // Branch towns (props and streets, by map-object key prefix): hidden until their branch stage is complete, shown by
        // the stage's "<stage>-works" feature (as its house-track industries). Map objects only exist once the map loads,
        // after the features are made, so the keys are collected as the MapObjectManager is built (MapObjectsPatch).
        // (declared before BranchTowns: static initializers run in text order, and after it this was still null there,
        // so "Branch towns failed: ArgumentNullException" and nothing from Moon Lake on was gated; found 2026-12-16)
        private static readonly string[] MoonLakeDepot = { "lt-ml-000-moon-lake-depot" }; // the depot, its -pad and -agent
        private static readonly (string stage, string[] prefixes)[] BranchTowns =
        {
            ("uw-tabiona-1", new[] { "lt-th-", "lt-bl-" }),     // Theodore, Bridgeland
            ("uw-tabiona-2", new[] { "lt-tbn-", "lt-hn-", "uw-svc-hanna-water" }),   // Tabiona, Hanna (not lt-tb-: farms are lt-farm-tb-), Hanna's water tower on the main
            ("uw-mtnhome-1", new[] { "lt-up-", "lt-al-", "lt-mth-", "uw-svc-mountain-home-water",   // Upalco, Altamont, Mountain Home (and its water: the branch's only water until the mill, so with the branch, not the engine milestone)
                LakeForkJctAgent }),   // Lake Fork Jct's station agent (LakeForkJct below; author, 2026-12-20)
            // Moon Lake: only the depot, its pad and its station agent wait for the resort (author, 2026-12-14: the dam camp
            // was there before the railroad and works by wagon road until the rails come; the rest of lt-ml-* shows always).
            ("uw-moonlake", MoonLakeDepot),
            ("uw-mtnhome-2", new[] { "uw-svc-mountain-home-mill-water" }),   // the water tower beside the line at the mill (mu 15.82)
            ("uw-moonlake", new[] { "lt-mlr-" }),   // the Moon Lake resort: hotel, cabins, boathouse, its road (lore/moonlake/resort.py, punchlist 64)
            ("uw-log-hanna", new[] { "lt-hnm-", "lake-hanna-pond-" }),   // the Hanna sawmill's buildings and log pond
            ("uw-log-moraine", new[] { "lt-mthm-", "lake-mountain-home-pond-" }),   // the Mountain Home sawmill's buildings and log pond
        };
        // Branch towns' ops areas (uw-tp-<town>: depot, and any mill or freight house in it): on at the stage's completion.
        // A passenger stop is gated only through its area (MapFeatureManager: includeIndustryIds sets the industry, not its
        // PassengerStop), so without this the branch depots would draw passengers before their track exists.
        private static readonly (string stage, string[] areas)[] BranchAreas =
        {
            ("uw-tabiona-1", new[] { "uw-tp-theodore" }),                                   // Bridgeland has no station
            ("uw-tabiona-2", new[] { "uw-tp-tabiona", "uw-tp-hanna" }),
            ("uw-mtnhome-1", new[] { "uw-tp-upalco", "uw-tp-altamont", "uw-tp-mountain-home" }),
            ("uw-moonlake", new[] { "uw-tp-moon-lake" }),
        };

        // Lake Fork Jct (author, 2026-12-20, playthrough 1: "If possible, Lake Fork Jct shouldn't exist until the junction
        // does"): the flag stop on the Vernal Sub just past the Mountain Home Branch switch (lore/stations.json). The game
        // allows one branch per junction station, so it stays in the lines (main, and the branch's first station), but it
        // shares Myton's area, so it can't be gated as the branch towns are (by area). Instead: its depot industry goes in
        // the first stage's -works feature (includeIndustryIds), its station agent object with the stage's towns, and its
        // PassengerStop is switched with the feature by LakeForkJctPatch. A disabled stop also blocks passenger routing
        // through it (PassengerStop._FindPath only walks IsEnabledReachable neighbours), which would cut Myton off from
        // Roosevelt and Vernal, so while it is hidden the stops beside it are joined to each other directly.
        internal const string LakeForkJctIndustry = "uw-lake-fork-jct-depot";
        private const string LakeForkJctAgent = "agent-lake-fork-jct";
        internal const string LakeForkJctStage = "uw-mtnhome-1";
        // Logging milestones make their own -works feature (with their mills' industries), so they're left out here.
        private static IEnumerable<string> WorksStages =>
            BranchHouseTracks.Select(h => h.stage).Concat(BranchTowns.Select(t => t.stage)).Concat(BranchAreas.Select(a => a.stage)).Distinct()
                .Where(st => !LoggingSpurs.Any(l => l.id == st));

        internal static void AddBranchTownObjects(IEnumerable<string> keys)
        {
            if (!Active || keys == null) return;
            var manager = MapFeatureManager.Shared;
            if (manager == null || _featureRoot == null) { Loader.LogError("Branch towns: map features not ready"); return; }
            var byObject = (Dictionary<string, List<MapFeature>>)AccessTools.Field(typeof(MapFeatureManager), "_featuresByMapObject").GetValue(manager);
            var all = keys.ToList();
            foreach (var (stage, prefixes) in BranchTowns.Select(t => (t.stage, t.prefixes)).Concat(LoggingSpurs.Select(l => (l.id, l.objectPrefixes))))
            {
                var works = FindFeature(stage + "-works");
                if (works == null) { Loader.LogError($"Branch towns: no feature {stage}-works"); continue; }
                var mine = all.Where(k => prefixes.Any(k.StartsWith)).ToList();
                works.mapObjectsEnableOnUnlock = (works.mapObjectsEnableOnUnlock ?? Array.Empty<string>()).Union(mine).ToArray();
                foreach (string key in mine)
                {
                    if (!byObject.TryGetValue(key, out var list)) byObject[key] = list = new List<MapFeature>();
                    if (!list.Contains(works)) list.Add(works);
                }
                Loader.Log($"Branch towns: {mine.Count} objects ({string.Join(", ", prefixes)}) shown when {stage} is complete");
            }
        }

        private const int SidingCost = 250; // the base game's storage tracks, wyes and spur extensions

        // Industry spurs as milestones: every segment whose id starts with the prefix (a yard_to_map site, S-yd-<site>-*)
        // is the group, unlocked when the milestone is bought so MoW crews can build it. A second feature, <id>-works,
        // unlocked when the milestone completes, carries the industries and the scenery (Map.json object keys): until
        // then the industries are disabled (a feature not unlocked disables its includeIndustryIds at load), so they stay
        // out of the Company window and order nothing, and the objects stay hidden.
        private static readonly (string id, string prefix, string[] industries, string[] mapObjects, string title, string description, int cost)[] IndustrySpurs =
        {
            // lore/coalmine: the road's own coal mine at the km 29 horseshoe. Priced as the base game's Rock Products spur.
            // Objects: lore/coalmine/scenery.py.
            ("uw-coal-mine", "S-yd-cm-", new[] { "uw-soldier-mine" }, new[] { "cm-tipple", "cm-mine-head", "cm-supply-house", "cm-office", "cm-powder-house" }, "Tavaputs No. 2 Mine",
                "Nine Mile Subdivision, km 29: open the road's own coal mine where the seams cross the line at the Soldier Creek horseshoe. A short spur up the draw to a two-track tipple. Coal for the basin, loaded on the narrow gauge.",
                750),
            // lore/ninemile: the gravel pit in the Sheep Canyon fan, a milestone like the coal mine (author, 2026-12-14). Until
            // it's built the company buys ballast from Price River Gravel Co. at the Wellington Bulk Transload, so the pit
            // pays for itself in cheaper ballast near the line, and an outbound load. The dug pit is ground (the tiles), so
            // it shows from the start, as a gravel bank before the railroad; the track, the equipment and the industry wait.
            // Objects: lore/ninemile/scenery.py.
            ("uw-gravel-pit", "S-yd-nm-", new[] { "uw-ninemile-pit" },   // not uw-ninemile-pit: that is the industry and its area
                new[] { "nm-conveyor-hole", "nm-conveyor-mid", "nm-loading-bin", "nm-pile-bench", "nm-pile-hole", "nm-pit-office", "nm-section-house",
                        "nm-tractor-upper", "nm-truck-hole-1", "nm-truck-hole-2", "nm-truck-mid", "nm-truck-ramp", "nm-truck-scale" },
                "Nine Mile Gravel Pit",
                "Nine Mile Subdivision, km 56: open a gravel pit in the Sheep Canyon fan, across from the Sheep Canyon siding. A lead, a run-around and four loading tracks on a bench beside the pit. Ballast and concrete for the road and for sale, without hauling it from Wellington.",
                750),
        };

        // Logging lines as milestones (the logging session's spec, 2026-12-14; lore/logging): like IndustrySpurs, but the track
        // group is every segment under any of several prefixes (the line's tags and its landing's siding), a prerequisite
        // milestone, and on completion the landing's industry, its camp (map objects by key prefix, as BranchTowns) and the
        // woods' ops area. Priced as the base game's Walker extension ($500); the first stage of each district also builds
        // its sawmill and the mill track (BranchHouseTracks), $750.
        private static readonly (string id, string title, string description, int cost, string prerequisite, string[] prefixes,
            string[] industries, string[] objectPrefixes, string[] areas)[] LoggingSpurs =
        {
            ("uw-log-moraine", "Moraine Spur",
                "Mountain Home Branch: a logging line up the moraines west of the Moon Lake line, 2.7 km at 4% to a switchback, with the Moraine Spur Landing and its camp, and the Rhoades Lumber Co. mill up the line in the timber, with its log deck, its yard and its log, lumber and chip tracks.",
                750, "uw-mtnhome-2", new[] { "S-lgm1-", "S-lgm1t-", "S-sd-lgm-lower-", "S-yd-mt-", "S-yd-me-" },   // S-yd-mt/me: the mill's yard and engine track (lore/sawmills)
                new[] { "uw-lgm-lower" }, new[] { "lt-lgml-" }, new[] { "uw-lake-fork-woods", "uw-lake-fork-mill" }),
            ("uw-log-ridge", "Ridge Switchback",
                "Mountain Home Branch: from the Moraine Spur's switchback, 1 km on up the ridge to the Ridge Landing.",
                500, "uw-log-moraine", new[] { "S-lgm2-", "S-sd-lgm-upper-" },
                new[] { "uw-lgm-upper" }, new[] { "lt-lgmu-" }, Array.Empty<string>()),
            ("uw-log-hanna", "Hanna Draw",
                "Tabiona Branch: a logging line on from the end of track at Hanna, 2.6 km at 4% up the draw into the timber, with the Hanna Draw Landing, and the Hanna sawmill by the creek with its log pond and millrace, its yard and its log, lumber and chip tracks.",
                750, "uw-tabiona-2", new[] { "S-lgh1-", "S-sd-lgh-lower-", "S-yd-ha-", "S-yd-he-" },   // S-yd-ha/he: the mill's yard and engine track (lore/sawmills)
                new[] { "uw-lgh-lower" }, new[] { "lt-lghl-" }, new[] { "uw-hanna-woods" }),
            ("uw-log-northfork", "North Fork",
                "Tabiona Branch: 2.2 km on up the north fork, past the old camp ground and on into the timber at its head, to the North Fork Landing and the Hanna woods camp.",
                500, "uw-log-hanna", new[] { "S-lgh2-", "S-sd-lgh-upper-" },
                new[] { "uw-lgh-upper" }, new[] { "lt-lghu-" }, Array.Empty<string>()),
            // The low-yield fan (punchlist 66; author, 2026-12-17: "a fan of low-yield timber routes. Ideally not just one
            // long stretch, but with some forks"): short spurs into the nearest timber, each half an early landing's logs,
            // $400 (a little under Walker's $500). Traced on the ground by lore/logging/trace.py.
            // (punchlist 73, author 2026-12-17: the first two were "in completely not-forested land and very close to the
            // mainline and each other") re-traced into the timber on opposite sides of the line, the Hanna woods kept
            // down to 2,040 m; the second keeps the id uw-log-mesapoint (stable ids) under its new name.
            ("uw-log-mesa", "Mesa Spur",
                "Tabiona Branch: a logging spur off the line below Hanna (km 72.3), 2.2 km east across the flat and on along the mesa's timbered foot to the Mesa Spur Landing.",
                400, "uw-log-hanna", new[] { "S-lgh3-", "S-sd-lgh-mesa-" },
                new[] { "uw-lgh-mesa" }, new[] { "lt-lgmesa-" }, Array.Empty<string>()),
            ("uw-log-mesapoint", "South Slope Spur",
                "Tabiona Branch: a logging spur off the line below Hanna (km 73.3), 1.7 km south-west across the creek and up onto the timbered bench under the south slope to the South Slope Landing.",
                400, "uw-log-hanna", new[] { "S-lgh4-", "S-sd-lgh-point-" },
                new[] { "uw-lgh-point" }, new[] { "lt-lgpoint-" }, Array.Empty<string>()),
            ("uw-log-upmoraine", "Upper Moraine",
                "Mountain Home Branch: on from the end of the Moraine Spur's switchback tail, 0.95 km up the trough to the Upper Moraine Landing.",
                400, "uw-log-moraine", new[] { "S-lgm3-", "S-sd-lgm-upmor-" },
                new[] { "uw-lgm-upmor" }, new[] { "lt-lgupmor-" }, Array.Empty<string>()),
            ("uw-log-ridgeend", "Ridge End",
                "Mountain Home Branch: 1.5 km on from the Ridge Switchback's end, down the trough south-east into the timber to the Ridge End Landing.",
                400, "uw-log-ridge", new[] { "S-lgm4-", "S-sd-lgm-ridgend-" },
                new[] { "uw-lgm-ridgend" }, new[] { "lt-lgrend-" }, Array.Empty<string>()),
            // Punchlist 78 (author, 2026-12-17: "I'd like 2-3x as much logging track as there is now, with about 1.5x as many
            // camps total, spread out"): six landings a district, each at its line's end, the lines given flowing curves
            // (lore/logging/smooth.py). Two more low-yield spurs per district.
            ("uw-log-pinebench", "Pine Bench",
                "Tabiona Branch: 1.9 km on from the South Slope Landing, south-east along the timbered bench to the Pine Bench Landing.",
                400, "uw-log-mesapoint", new[] { "S-lgh5-", "S-sd-lgh-pine-" },
                new[] { "uw-lgh-pine" }, new[] { "lt-lgpine-" }, Array.Empty<string>()),
            ("uw-log-wolfcreek", "Wolf Creek Spur",
                "Tabiona Branch: a logging spur off the Hanna Draw line above Hanna, 2.1 km east along the bench north of the town to the Wolf Creek Landing in the pines.",
                400, "uw-log-hanna", new[] { "S-lgh6-", "S-sd-lgh-wolf-" },
                new[] { "uw-lgh-wolf" }, new[] { "lt-lgwolf-" }, Array.Empty<string>()),
            ("uw-log-brownduck", "Brown Duck Spur",
                "Mountain Home Branch: a logging spur off the Moon Lake line (km 18.75), 1.3 km north into the timber to the Brown Duck Landing.",
                400, "uw-log-moraine", new[] { "S-lgm5-", "S-sd-lgm-brownduck-" },
                new[] { "uw-lgm-brownduck" }, new[] { "lt-lgbduck-" }, Array.Empty<string>()),
            ("uw-log-yellowstone", "Yellowstone Spur",
                "Mountain Home Branch: a logging spur off the Moon Lake line (km 17.25), 1 km north across a draw to the Yellowstone Landing.",
                400, "uw-log-moraine", new[] { "S-lgm6-", "S-sd-lgm-yellowstone-" },
                new[] { "uw-lgm-yellowstone" }, new[] { "lt-lgyell-" }, Array.Empty<string>()),
        };

        // Diesel stands as milestones (author, 2026-12-13), for the White Pass diesels or any 3 ft diesel. A
        // DeliveryMilestone, as the base game's engine service sites: the player delivers building supplies to the
        // stand's site (lore/engine-service.json: <stand>-site, an always-on ProgressionIndustryComponent on the service
        // track), and on completion a feature enables the stand (map object) and its fuel industry, which takes diesel
        // fuel bought at the Wellington interchange. Until then the industry is disabled and the stand hidden.
        private static readonly (string id, string industry, string mapObject, string title, string description, int cost)[] DieselStands =
        {
            ("uw-diesel-wellington", "uw-svc-wellington-diesel", "uw-svc-wellington-diesel", "Wellington Diesel Stand",
                "Wellington engine terminal: a fuel stand on the engine service track, for diesel locomotives. Fuel comes over the Rio Grande from Carbon County.",
                500),
            ("uw-diesel-myton", "uw-svc-myton-diesel", "uw-svc-myton-diesel", "Myton Diesel Stand",
                "Myton engine terminal: a fuel stand on the inbound engine service track, so diesels can work the basin end without running back to Wellington.",
                500),
        };
        // The sawmills' engine service (author, 2026-12-16: "milestones. Relatively cheap, relatively small", in proportion to
        // the base game's engine service milestones: McClain engine shed $2,500, Dillsboro up to $10,000). For the logging
        // engines: a coaling tower and a water tower on the wye's tail and an enginehouse over its end
        // (lore/engine-service.json, lore/wyes/enginehouse.py). Same kind as the diesel stands: deliveries to the site on the
        // tail, then a feature enables the objects and the coal industry.
        // Hanna (2026-12-16, punchlist 49/62): at the mill, on its own engine track (built with the mill, so the deliveries
        // have track to stand on): a coal conveyor and a one-stall house; its water is the tower beside the main (with the
        // branch). After the logging stage that builds the mill (prerequisite).
        private static readonly (string id, string town, string title, string description, int cost, string prerequisite, string[] objects)[] SawmillEngineService =
        {
            ("uw-engine-hanna", "hanna", "Hanna Engine Service",
                "Hanna, the Tabiona Branch's mill town: a one-stall enginehouse and a coal conveyor on the engine track at the sawmill, so the logging engines stay up the valley.",
                1000, "uw-log-hanna", new[] { "uw-svc-hanna-coal", "uw-svc-hanna-enginehouse" }),
            ("uw-engine-mountain-home", "mountain-home", "Mountain Home Engine Service",
                "Rhoades Lumber Co.: a one-stall enginehouse and a coal conveyor on the engine track at the mill up the Moon Lake line, for the Shays and rod engines of the logging spurs.",
                1000, "uw-log-moraine", new[] { "uw-svc-mountain-home-coal", "uw-svc-mountain-home-enginehouse" }),
        };
        private const string DieselStandLoad = "rr/building-supplies";
        private const int DieselStandCars = 2;

        private static bool Active => Desert.Active && !ActiveMapDefinition.IsEditTarget;

        // ---- Track groups ----

        internal static void AddTrackGroups(GraphDTO graph)
        {
            var counts = LineGroups.Select(g => g.group).Concat(Sidings.Select(sd => "uw-sd-" + sd.name))
                .Concat(IndustrySpurs.Select(sp => sp.id)).Concat(LoggingSpurs.Select(l => l.id)).ToDictionary(g => g, g => 0);
            var sidingNames = new HashSet<string>(Sidings.Select(sd => sd.name));
            foreach (string g in counts.Keys.ToList())
                if (!graph.groups.ContainsKey(g))
                    graph.groups[g] = new GraphDTO.GroupInfo { enabled = false, available = false };
            foreach (var pair in graph.segments)
            {
                string id = pair.Key;
                if (!id.StartsWith("S-")) continue;
                var log = LoggingSpurs.FirstOrDefault(l => l.prefixes.Any(id.StartsWith));
                if (log.id != null)
                {
                    pair.Value.groupId = log.id;
                    counts[log.id]++;
                    continue;
                }
                var wye = BranchWyes.FirstOrDefault(w => id.StartsWith(w.prefix));
                if (wye.group != null)
                {
                    pair.Value.groupId = wye.group;
                    counts[wye.group]++;
                    continue;
                }
                var spur = IndustrySpurs.FirstOrDefault(sp => id.StartsWith(sp.prefix));
                if (spur.id != null)
                {
                    pair.Value.groupId = spur.id;
                    counts[spur.id]++;
                    continue;
                }
                if (id.StartsWith("S-sd-"))
                {
                    // S-sd-<name>-<hash>-<n>: the name is everything between the prefix and the last two parts
                    string[] parts = id.Substring(5).Split('-');
                    if (parts.Length < 3) continue;
                    string name = string.Join("-", parts.Take(parts.Length - 2));
                    var house = BranchHouseTracks.FirstOrDefault(h => h.name == name);
                    if (house.name != null)
                    {
                        pair.Value.groupId = house.stage;
                        counts[house.stage]++;
                        continue;
                    }
                    if (!sidingNames.Contains(name)) continue;
                    pair.Value.groupId = "uw-sd-" + name;
                    counts["uw-sd-" + name]++;
                    continue;
                }
                int dash = id.IndexOf('-', 2);
                if (dash < 0) continue;
                string tag = id.Substring(2, dash - 2);
                // the station is the last part's digits: tools/split_curves.py names a curve's pieces <station>x<n>
                // (2026-12-17: 81 such pieces on the Tabiona and Mountain Home branches had no group and stood on the map
                // as stray stretches of track before the branch was built)
                string last = id.Substring(id.LastIndexOf('-') + 1);
                int x = last.IndexOf('x');
                if (!int.TryParse(x < 0 ? last : last.Substring(0, x), out int station)) continue;
                foreach (var g in LineGroups)
                {
                    if (g.tag != tag || station < g.from || station >= g.to) continue;
                    pair.Value.groupId = g.group;
                    counts[g.group]++;
                    break;
                }
            }
            // The yard's leads out to each branch's first node (tools/yard_to_map.py: S-yd-my-*, ids that change when
            // the yard is re-run) belong to the branch's first stage: walk back from the branch start to the first
            // switch. Mountain Home: to the Lake Fork Jct switch on the Vernal lead. Tabiona: to the switch on the River
            // Jct wye's tail (the wye and its tail stay open; author, 2026-12-12: nothing of a branch before it's built).
            var adj = new Dictionary<string, List<KeyValuePair<string, TrackSegmentDTO>>>();
            foreach (var pair in graph.segments)
                foreach (string n in new[] { pair.Value.a, pair.Value.b })
                {
                    if (!adj.TryGetValue(n, out var l)) adj[n] = l = new List<KeyValuePair<string, TrackSegmentDTO>>();
                    l.Add(pair);
                }
            foreach (var (group, start, linePrefix) in Leads)
            {
                string node = start;
                var seen = new HashSet<string>();
                while (adj.TryGetValue(node, out var here) && (node == start || here.Count == 2))
                {
                    var next = here.FirstOrDefault(p => !p.Key.StartsWith(linePrefix) && !seen.Contains(p.Key) && string.IsNullOrEmpty(p.Value.groupId));
                    if (next.Key == null) break;
                    seen.Add(next.Key);
                    next.Value.groupId = group;
                    counts[group]++;
                    node = next.Value.a == node ? next.Value.b : next.Value.a;
                }
                Loader.Log($"Track group {group}: lead from {start}, {seen.Count} segment(s), to {node}");
            }
            foreach (var c in counts)
            {
                if (c.Value == 0) Loader.LogError($"Track group {c.Key}: no segments in the map");
                else Loader.Log($"Track group {c.Key}: {c.Value} segment(s)");
            }
        }

        // ---- Map features ----

        private static Transform _featureRoot;

        internal static void EnsureFeatures(MapFeatureManager manager)
        {
            if (!Active || manager == null) return;
            if (_featureRoot != null && _featureRoot.parent == manager.transform) return;
            try
            {
                _featureRoot = new GameObject("U&W Map Features").transform;
                _featureRoot.SetParent(manager.transform, false);
                Feature("uw-tabiona-1", "Tabiona Branch: Myton - Theodore", new[] { "uw-tabiona-1" });
                Feature("uw-tabiona-2", "Tabiona Branch: Theodore - Hanna", new[] { "uw-tabiona-2" });
                Feature("uw-mtnhome-1", "Mountain Home Branch: Lake Fork Jct - Mountain Home", new[] { "uw-mtnhome-1" });
                Feature("uw-mtnhome-2", "Mountain Home Branch: Mountain Home - Lake Fork Mill", new[] { "uw-mtnhome-2" });
                Feature("uw-moonlake", "Mountain Home Branch: Moon Lake Resort", new[] { "uw-moonlake" });
                foreach (var sd in Sidings)
                {
                    Feature("uw-sd-" + sd.name, sd.title, new[] { "uw-sd-" + sd.name });
                    if (SidingIndustries.TryGetValue(sd.name, out var inds))
                        Feature("uw-sd-" + sd.name + "-works", sd.title + " (industries)", Array.Empty<string>()).includeIndustryIds = inds;
                }
                foreach (var sp in IndustrySpurs)
                {
                    Feature(sp.id, sp.title, new[] { sp.id });
                    var works = Feature(sp.id + "-works", sp.title + " (works)", Array.Empty<string>());
                    works.includeIndustryIds = sp.industries;
                    works.mapObjectsEnableOnUnlock = sp.mapObjects;
                }
                foreach (var l in LoggingSpurs)
                {
                    Feature(l.id, l.title, new[] { l.id });
                    var works = Feature(l.id + "-works", l.title + " (landing, camp, mill)", Array.Empty<string>());
                    works.includeIndustryIds = l.industries.Concat(BranchHouseTracks.Where(h => h.stage == l.id).SelectMany(h => h.industries)).ToArray();
                    works.areaIdsEnableOnUnlock = l.areas;   // its camp's objects: AddBranchTownObjects, by prefix
                }
                foreach (var stage in WorksStages)
                {
                    var works = Feature(stage + "-works", stage + " (industries, towns)", Array.Empty<string>());
                    works.includeIndustryIds = BranchHouseTracks.Where(h => h.stage == stage).SelectMany(h => h.industries)
                        .Concat(stage == LakeForkJctStage ? new[] { LakeForkJctIndustry } : Array.Empty<string>()).ToArray();
                    works.areaIdsEnableOnUnlock = BranchAreas.Where(a => a.stage == stage).SelectMany(a => a.areas).ToArray();
                }
                foreach (var es in SawmillEngineService)
                {
                    var f = Feature(es.id, es.title, Array.Empty<string>());
                    f.includeIndustryIds = new[] { "uw-svc-" + es.town + "-engine" };
                    f.mapObjectsEnableOnUnlock = es.objects;
                }
                foreach (var ds in DieselStands)
                {
                    var f = Feature(ds.id, ds.title, Array.Empty<string>());
                    f.includeIndustryIds = new[] { ds.industry };
                    f.mapObjectsEnableOnUnlock = new[] { ds.mapObject };
                }
                AccessTools.Field(typeof(MapFeatureManager), "_features").SetValue(manager, manager.GetComponentsInChildren<MapFeature>(true));
                // MapFeatureManager.Awake indexed map objects by feature before these existed (IsMapObjectUnlocked: an
                // object no feature lists is always shown), so index ours too.
                var byObject = (Dictionary<string, List<MapFeature>>)AccessTools.Field(typeof(MapFeatureManager), "_featuresByMapObject").GetValue(manager);
                foreach (var f in _featureRoot.GetComponentsInChildren<MapFeature>(true))
                    foreach (string key in f.mapObjectsEnableOnUnlock ?? Array.Empty<string>())
                    {
                        if (!byObject.TryGetValue(key, out var list)) byObject[key] = list = new List<MapFeature>();
                        if (!list.Contains(f)) list.Add(f);
                    }
                Loader.Log($"Map features added under {manager.name}");
            }
            catch (Exception ex) { Loader.LogError($"Adding map features failed: {ex}"); }
        }

        private static MapFeature Feature(string id, string name, string[] trackGroups)
        {
            var go = new GameObject("Feature " + id);
            go.transform.SetParent(_featureRoot, false);
            var f = go.AddComponent<MapFeature>();
            f.identifier = id;
            f.displayName = name;
            f.description = "";
            f.defaultEnableInSandbox = true; // sandbox shows everything
            f.prerequisites = Array.Empty<MapFeature>();
            f.trackGroupsEnableOnUnlock = trackGroups;
            f.trackGroupsAvailableOnUnlock = trackGroups;
            f.gameObjectsEnableOnUnlock = Array.Empty<GameObject>();
            return f;
        }

        private static MapFeature FindFeature(string id) =>
            _featureRoot == null ? null : _featureRoot.GetComponentsInChildren<MapFeature>(true).FirstOrDefault(f => f.identifier == id);

        // ---- Progression and milestones ----

        internal static void EnsureProgression(ProgressionManager manager)
        {
            if (!Active || manager == null) return;
            var field = AccessTools.Field(typeof(ProgressionManager), "_progressions");
            var existing = (Game.Progression.Progression[])field.GetValue(manager) ?? Array.Empty<Game.Progression.Progression>();
            if (existing.Any(p => p != null && p.identifier == ProgressionId)) return;
            try
            {
                EnsureFeatures(MapFeatureManager.Shared);
                var go = new GameObject("U&W Progression");
                go.transform.SetParent(manager.transform, false);
                var progression = go.AddComponent<Game.Progression.Progression>();
                progression.identifier = ProgressionId;
                progression.mapFeatureManager = MapFeatureManager.Shared;
                AccessTools.Field(typeof(Game.Progression.Progression), "enableFeaturesAtStart").SetValue(progression, Array.Empty<MapFeature>());

                // The branches (lore/progression.md, "Starting state"): none at the start, each built in two
                // stages, the second only after the first. Priced like the base game (a flat $750-1,500 for 4-13 miles of
                // line): the real cost is the ties, rail and ballast the MoW crews use.
                var tab1 = TrackMilestone(go.transform, "uw-tabiona-1", "Myton - Theodore",
                    "Tabiona Branch, first stage: up the Duchesne River from Myton through Bridgeland to Theodore, 28 km. Farm produce, stock and the county seat.",
                    1000, "uw-tabiona-1", null);
                TrackMilestone(go.transform, "uw-tabiona-2", "Theodore - Hanna",
                    "Tabiona Branch, second stage: on up the river past Utahn to Tabiona and Hanna, 47 km. Farm towns, and timber from the hills above Hanna.",
                    1500, "uw-tabiona-2", tab1);
                var mh1 = TrackMilestone(go.transform, "uw-mtnhome-1", "Lake Fork Jct - Mountain Home",
                    "Mountain Home Branch, first stage: up the Lake Fork farmland past Upalco and Altamont to Mountain Home, 42 km. The homesteads want lumber.",
                    1000, "uw-mtnhome-1", null);
                var mh2 = TrackMilestone(go.transform, "uw-mtnhome-2", "Mountain Home - Lake Fork Mill",
                    "Mountain Home Branch, second stage: the climb from Mountain Home over the Lake Fork flats into the timber, 16 km, to the end of track at the Lake Fork Mill site. Log landings beyond.",
                    1500, "uw-mtnhome-2", mh1);
                TrackMilestone(go.transform, "uw-moonlake", "Moon Lake Resort",
                    "Mountain Home Branch: the last 8 km up from the mill to Moon Lake, the steepest on the branch at 4%, with a turntable at the end of track and a runaround below the depot. Opens the resort hotel and cabins on the lake shore and the Moon Lake depot to summer passengers.",
                    1500, "uw-moonlake", mh2);

                // Branch stages' house-track industries: on when the stage completes.
                foreach (var stage in WorksStages)
                {
                    var m = go.GetComponentsInChildren<Milestone>(true).FirstOrDefault(x => x.Identifier == stage);
                    var works = FindFeature(stage + "-works");
                    if (m != null && works != null) m.enableFeaturesOnComplete.Add(works);
                    else Loader.LogError($"Branch stage {stage}: milestone or works feature not found");
                }

                // Sidings and siding extensions (lore/progression.md, "Short sidings first"), in any order the player likes.
                foreach (var sd in Sidings)
                {
                    var m = TrackMilestone(go.transform, "uw-sd-" + sd.name, sd.title, sd.description, SidingCost, "uw-sd-" + sd.name, null);
                    if (!SidingIndustries.ContainsKey(sd.name)) continue;
                    var works = FindFeature("uw-sd-" + sd.name + "-works");
                    if (works != null) m.enableFeaturesOnComplete.Add(works);
                    else Loader.LogError($"Milestone uw-sd-{sd.name}: its works feature not found");
                }

                // Industry spurs: MoW crews build the track; the industry and its buildings come with the works feature on completion.
                foreach (var sp in IndustrySpurs)
                {
                    var m = TrackMilestone(go.transform, sp.id, sp.title, sp.description, sp.cost, sp.id, null);
                    var works = FindFeature(sp.id + "-works");
                    if (works != null) m.enableFeaturesOnComplete.Add(works);
                    else Loader.LogError($"Milestone {sp.id}: feature {sp.id}-works not found");
                }

                // Logging lines: each after its prerequisite (a branch stage or the line below it); landing and camp on completion.
                foreach (var l in LoggingSpurs)
                {
                    var pre = go.GetComponentsInChildren<Milestone>(true).FirstOrDefault(x => x.Identifier == l.prerequisite);
                    if (pre == null) Loader.LogError($"Milestone {l.id}: prerequisite {l.prerequisite} not found");
                    var m = TrackMilestone(go.transform, l.id, l.title, l.description, l.cost, l.id, pre);
                    var works = FindFeature(l.id + "-works");
                    if (works != null) m.enableFeaturesOnComplete.Add(works);
                    else Loader.LogError($"Milestone {l.id}: feature {l.id}-works not found");
                }

                // The sawmills' engine service: deliveries to the site on the wye's tail, then the house, towers and coal come on.
                foreach (var es in SawmillEngineService)
                {
                    var m = DeliveryFor(go.transform, es.id, es.title, es.description, es.cost, "uw-svc-" + es.town + "-engine-site.site",
                        DieselStandLoad, DieselStandCars);
                    var f = FindFeature(es.id);
                    if (f != null) m.enableFeaturesOnComplete.Add(f);
                    else Loader.LogError($"Milestone {es.id}: feature not found");
                    if (es.prerequisite != null)
                    {
                        var pre = go.GetComponentsInChildren<Milestone>(true).FirstOrDefault(x => x.Identifier == es.prerequisite);
                        if (pre == null) Loader.LogError($"Milestone {es.id}: prerequisite {es.prerequisite} not found");
                        else AccessTools.Field(typeof(Milestone), "prerequisites").SetValue(m, new List<Milestone> { pre });
                    }
                }

                // Diesel stands: deliveries to the site, then the stand and its fuel industry come on.
                foreach (var ds in DieselStands)
                {
                    var m = DeliveryFor(go.transform, ds.id, ds.title, ds.description, ds.cost, ds.industry + "-site.site",
                        DieselStandLoad, DieselStandCars);
                    var f = FindFeature(ds.id);
                    if (f != null) m.enableFeaturesOnComplete.Add(f);
                    else Loader.LogError($"Milestone {ds.id}: feature not found");
                }

                field.SetValue(manager, manager.GetComponentsInChildren<Game.Progression.Progression>(true));
                Loader.Log($"Progression {ProgressionId} added: {go.GetComponentsInChildren<Milestone>(true).Length} milestone(s)");
            }
            catch (Exception ex) { Loader.LogError($"Adding the progression failed: {ex}"); }
        }

        /// <summary>A milestone that builds one track group, shown by the map feature of the same id.</summary>
        private static TrackConstructionMilestone TrackMilestone(Transform parent, string id, string title, string description, int cost,
            string group, Milestone prerequisite)
        {
            var m = TrackMilestone(parent, id, title, description, cost, new[] { group }, new[] { group });
            if (prerequisite != null) AccessTools.Field(typeof(Milestone), "prerequisites").SetValue(m, new List<Milestone> { prerequisite });
            if (m.enableFeaturesOnStart.Count == 0) Loader.LogError($"Milestone {id}: feature {group} not found");
            return m;
        }

        private static TrackConstructionMilestone TrackMilestone(Transform parent, string id, string title, string description, int cost,
            string[] trackGroups, string[] featuresOnStart)
        {
            var go = new GameObject("Milestone " + id);
            go.transform.SetParent(parent, false);
            var m = go.AddComponent<TrackConstructionMilestone>();
            var t = typeof(Milestone);
            AccessTools.Field(t, "identifier").SetValue(m, id);
            AccessTools.Field(t, "title").SetValue(m, title);
            AccessTools.Field(t, "description").SetValue(m, description);
            AccessTools.Field(t, "cost").SetValue(m, cost);
            AccessTools.Field(t, "prerequisites").SetValue(m, new List<Milestone>());
            m.enableFeaturesOnStart = featuresOnStart.Select(FindFeature).Where(f => f != null).ToList();
            m.enableFeaturesOnComplete = new List<MapFeature>();
            m.disableFeaturesOnComplete = new List<MapFeature>();
            m.constructTrackGroups = trackGroups.ToList();
            return m;
        }

        /// <summary>A milestone completed by delivering cars of one load to a ProgressionIndustryComponent (its
        /// "industry.component" id); nothing for MoW to build.</summary>
        private static DeliveryMilestone DeliveryFor(Transform parent, string id, string title, string description, int cost,
            string siteComponentId, string loadId, int count)
        {
            var go = new GameObject("Milestone " + id);
            go.transform.SetParent(parent, false);
            var m = go.AddComponent<DeliveryMilestone>();
            var t = typeof(Milestone);
            AccessTools.Field(t, "identifier").SetValue(m, id);
            AccessTools.Field(t, "title").SetValue(m, title);
            AccessTools.Field(t, "description").SetValue(m, description);
            AccessTools.Field(t, "cost").SetValue(m, cost);
            AccessTools.Field(t, "prerequisites").SetValue(m, new List<Milestone>());
            m.enableFeaturesOnStart = new List<MapFeature>();
            m.enableFeaturesOnComplete = new List<MapFeature>();
            m.disableFeaturesOnComplete = new List<MapFeature>();
            var delivery = new DeliveryMilestone.Delivery
            {
                loadId = loadId, count = count, direction = Game.Progression.DeliveryMilestone.Delivery.Direction.LoadToIndustry,
                carTypeFilter = new CarTypeFilter("") // empty: the load's own filter
            };
            AccessTools.Field(typeof(DeliveryMilestone), "deliveries").SetValue(m, new[] { delivery });
            AccessTools.Field(typeof(DeliveryMilestone), "industryComponentId").SetValue(m, siteComponentId);
            return m;
        }

        // ---- New-game setup ----

        // Starting fleet (lore/progression.md, "Starting fleet"): Kitbash engines, 3 ft ids. Each placement
        // lists the engine only; the game adds its tender (listing the tender too gave every engine two).
        // The tender ids are kept for the wear table.
        private static readonly string[] Gn16 = { "dibujaron/ls-262-gn16", "dibujaron/lt-262-gn16" };
        private static readonly string[] Gn24 = { "dibujaron/ls-260-gn24", "dibujaron/lt-260-gn24" };
        private static readonly string[] An17 = { "dibujaron/ls-440-an17", "dibujaron/lt-460-an17" };

        // Work train: the short (42 ft) work coach and four 3 ft gondolas for ties, rail and ballast.
        private const string WorkCoach = "dibujaron/mwx-pullman-lw-wood-19xx-n3";
        private const string Gondola = "dibujaron/gb-gondola3-n3";

        // Freight cars (author, 2026-12-14: the line runs a home fleet, Narrow Gauge "Home fleet"; nothing spawns at the
        // Wellington interchange, so the company starts with cars of its own): Kitbash 3 ft cars, in Wellington yard
        // beside the transfer docks. Boxcars for most of the line's freight and Myton's grain (no covered hoppers: they
        // are a 1930s car; author, 2026-12-14), flats for parts and lumber, hoppers for coal. The work train's gondolas are held (never given home-fleet orders).
        private const string Boxcar40 = "dibujaron/xm-boxcar05-n3", Boxcar36 = "dibujaron/xm-sou-class-su-36ft-n3";
        private const string Flatcar = "dibujaron/fm-flatcar03-n3", Hopper = "dibujaron/hm-hopper02-n3";
        // Two gondolas in the home fleet (author, 2026-12-17: "a couple of non-MoW specified gons to the starting fleet"), for
        // the tie camp's ties and the like: Kitbash's other 3 ft gondola, so they aren't taken for the held work gondolas
        // (those are known by their identifier).
        private const string FreeGondola = "dibujaron/gs-gondola06-n3";
        // Ore cars (author, 2026-12-14): Dyer is the road's reason to exist, so the first ore train can run on day one; the
        // rest are bought as the mine grows. Captive: WearFleet gives them auto destinations, empty to the Dyer bins and
        // loaded to the Wellington smelter, and so their first waybills (author, 2026-12-20, playthrough 1: "ore cars should
        // initially be waybilled for the smelter / mine").
        // Playthrough 1 (author, 2026-12-20: "Ore cars are too heavy and too big! Best solution: 35ft gondolas for early ore
        // cars"; a Gn-24 couldn't lift four loaded ore hoppers up the Grasshopper Flat reverse grade): was the 80-ton
        // hopper hma-hopper-u18-n3 (75,000 lb empty + 154,000 lb ore, 115 tons loaded). Now Kitbash's early ore car, the
        // 35 ft wooden gondola with a 20-ton ore rating (15,000 lb empty + 40,000 lb, 27.5 tons loaded; car type GBO).
        // Bought new for the mine's expansion (author's vibe, same day: "some equipment is here from the 'old days', but
        // some is newly bought for the mine's new expansion").
        private const string OreCar = "dibujaron/gb-gondola3-ore-n3";
        private const float OreCarLength = 10.7f;
        private const int OreTrainCars = 6;   // a Gn-24's ore train, with a caboose and margin on the loaded ruling grade, ~3.1% on the main (lore/progression.md)
        // The ore traffic's ends (industry.component ids, lore/dyer and lore/wellington industries.json).
        private const string DyerOreLoader = "uw-dyer-mine.ore", SmelterOre = "uw-wellington-smelter.ore";
        // Coaches for the An-17s' mixed and passenger trains (author, 2026-12-14): the short (42 ft, 12-window) Kitbash
        // Pullman. Kitbash has no 3 ft combine or baggage car yet.
        private const string Coach = "dibujaron/pb-pullman-lw-wood-19xx-n3";
        // Two cabooses at Myton (author, 2026-12-17: "a couple of cabooses at myton. They should look the same"), one order,
        // one paint: the Kitbash 3 ft version of the base game's late wooden caboose (author, later the same day: "late
        // wooden, not early wooden, my bad. painted brown"; was the early wooden).
        private const string Caboose = "dibujaron/ne-caboose03-n3";

        // Our own paint (author, 2026-12-14): uniform within a series, as a road's cars built at one time were. The 35 ft
        // boxcars and the flats are the first order (oxide red); the 36 ft boxcars a later one (tuscan); the hoppers and the
        // work gondolas, bought together for ore and ballast, a darker brown-red. The game would otherwise pick at random.
        // The ore gondolas take the gondolas' brown-red: the ore hoppers' Ore Burnt Red is an HMA-only style (car-styles
        // pack), and the ore gondola is a GBO.
        private static readonly Dictionary<string, string> Paint = new Dictionary<string, string>
        {
            [Boxcar40] = "rr/style-oxide-red", [Flatcar] = "rr/style-oxide-red", [Boxcar36] = "rr/style-tuscan",
            [Hopper] = "rr/style-oxide-brown-red", [Gondola] = "rr/style-oxide-brown-red", [FreeGondola] = "rr/style-oxide-brown-red", [OreCar] = "rr/style-oxide-brown-red",
            // the coaches, one order, in maroon (author, 2026-12-17: the two came in different colours; "make the coaches the maroon"): the game's passenger styles
            // (car-styles pack, filter P*) work on the Kitbash coach too
            [Coach] = "rr/style-passenger-maroon",
            [Caboose] = "rr/style-caboose-oxide",   // Caboose Oxide Red, the brown of the game's caboose paints
        };

        private static void SetPaint(Car car, string styleId)
        {
            Value old = car.KeyValueObject["style"];
            var style = old.Type == KeyValue.Runtime.ValueType.Dictionary ? old.DictionaryValue.ToDictionary(kv => kv.Key, kv => kv.Value) : new Dictionary<string, Value>();
            style["id"] = Value.String(styleId); // keeps any inline overrides (the lettering)
            car.KeyValueObject["style"] = Value.Dictionary(style);
        }

        /// <summary>
        /// Wear per car, in placement order for each identifier (an engine and its tender share a row; the last row
        /// repeats): condition, and overhaul intervals run since the last overhaul. Each full interval takes 10% off the
        /// repair cap: under 1 is not yet due, 1.x repairs to 90%, 2.x to 80%, 3.x to 70%.
        ///
        /// Playthrough 1 (author, 2026-12-20: "less equipment should be needing overhaul. Some should, but maybe 30% as
        /// much. Some should be close to needing overhaul. Vibe: some equipment is here from the 'old days', but some is
        /// newly bought for the mine's new expansion"). The fleet's story now: the old days' equipment (the An-17s, the
        /// Gn-16, the work train, the coaches and cabooses, the 35 ft boxcars and the flats) is worn, a few of each overdue
        /// and a few close; what came with the ore traffic (the Gn-24s, the 36 ft boxcars) is kept up; what was bought for
        /// the mine's expansion (the ore gondolas, the coal hoppers, the two free gondolas) is nearly new. 9 of the 46
        /// cars are due (was 29 of 42), 5 more within 0.15 of due. Conditions stay at 0.6 or more so a car holds its oil
        /// for a Wellington - Myton run (Config.oilUsePerMileForCondition: ~0.8%/mile at 0.6, ~0.5% at 0.9; a hotbox
        /// becomes possible below 50% oil, Config.hotboxChanceForOil).
        /// </summary>
        private static readonly Dictionary<string, (float condition, float intervals)[]> Wear = new Dictionary<string, (float, float)[]>
        {
            // Engines. Gn-24s 6 and 7 came with the ore traffic and are kept up; the author's "maybe one more of them is in
            // good repair" (both now on the Myton ready track). An-17 4 (Wellington, the passenger engine) close to due;
            // 5 (Myton stall 1) just overdue. The Gn-16, bought secondhand as the Wellington switcher, the most neglected.
            ["Gn-24"] = new[] { (0.88f, 0.55f), (0.84f, 0.85f) },
            ["An-17"] = new[] { (0.80f, 0.90f), (0.66f, 1.35f) },
            ["Gn-16"] = new[] { (0.62f, 2.10f) },
            // Old days
            ["Work coach"] = new[] { (0.64f, 1.20f) },
            ["Gondola"] = new[] { (0.74f, 0.60f), (0.64f, 1.25f), (0.70f, 0.90f), (0.76f, 0.50f) },   // the work gondolas
            ["Coach"] = new[] { (0.78f, 0.75f), (0.72f, 0.92f) },
            ["Caboose"] = new[] { (0.80f, 0.60f), (0.70f, 1.05f) },
            ["Boxcar35"] = new[] { (0.72f, 0.80f), (0.66f, 1.15f), (0.75f, 0.70f), (0.63f, 1.30f), (0.78f, 0.55f), (0.68f, 0.95f), (0.74f, 0.65f) },
            ["Flat"] = new[] { (0.72f, 0.75f), (0.64f, 1.10f), (0.76f, 0.60f) },
            // With the ore traffic
            ["Boxcar36"] = new[] { (0.82f, 0.45f), (0.78f, 0.60f), (0.74f, 1.05f), (0.84f, 0.35f), (0.80f, 0.50f) },
            // New for the mine's expansion (over 0.925 the game wears a car fast, Config.wearPerMileForCondition)
            ["Hopper"] = new[] { (0.95f, 0.10f), (0.93f, 0.15f), (0.94f, 0.12f) },
            ["Free gondola"] = new[] { (0.93f, 0.15f), (0.92f, 0.20f) },
            ["Ore car"] = new[] { (0.97f, 0.03f), (0.96f, 0.05f), (0.97f, 0.04f), (0.95f, 0.06f), (0.96f, 0.03f), (0.97f, 0.05f) },
        };

        private static readonly Dictionary<string, string> WearClass = new Dictionary<string, string>
        {
            [Gn24[0]] = "Gn-24", [Gn24[1]] = "Gn-24",
            [An17[0]] = "An-17", [An17[1]] = "An-17",
            [Gn16[0]] = "Gn-16", [Gn16[1]] = "Gn-16",
            [WorkCoach] = "Work coach",
            [Gondola] = "Gondola",
            [Coach] = "Coach", [Caboose] = "Caboose",
            [Boxcar40] = "Boxcar35", [Boxcar36] = "Boxcar36", [Flatcar] = "Flat", [Hopper] = "Hopper", [OreCar] = "Ore car",
            [FreeGondola] = "Free gondola",
        };

        internal static void EnsureSetup() => EnsureSetup(true);

        /// <param name="fleet">false when a saved game looks the setup up (StateManager.GetSetupDescriptor, only for
        /// showTutorial): the setup's object must exist, or the game logs "Failed to find setup: ewh-steam", but nothing
        /// is placed, so it gets no placements (no track lookups) and no fallback note.</param>
        internal static void EnsureSetup(bool fleet)
        {
            if (!Active) return;
            if (UnityEngine.Object.FindObjectsByType<SetupDescriptor>(FindObjectsSortMode.None).Any(s => s.identifier == SetupId)) return;
            try
            {
                Transform parent = UnityEngine.Object.FindAnyObjectByType<ProgressionManager>()?.transform;
                var go = new GameObject("U&W Setup");
                if (parent != null) go.transform.SetParent(parent, false);

                var spawnGo = new GameObject("U&W Spawn (Myton depot)");
                spawnGo.transform.SetParent(go.transform, false);
                // On the platform of the reserved headquarters depot (lore/myton/town/town.json), facing the station track.
                spawnGo.transform.position = WorldTransformer.GameToWorld(new Vector3(-20.30f, 1550.6f, -55.22f));
                spawnGo.transform.rotation = Quaternion.Euler(0f, 110.6f, 0f);
                var spawn = spawnGo.AddComponent<SpawnPoint>();

                var setup = go.AddComponent<SetupDescriptor>();
                setup.identifier = SetupId;
                // What the old management left in the bank. Was $38,640, which bought two Cn-25s, a Pn-20, two coaches and
                // four carloads on day one (author, 2026-12-20, playthrough 1: "too much starting cash - should have maybe
                // 10k, max 15k"). $11,850: one secondhand engine (a Gn-24 is ~$9,200) or a season of sidings ($250), a
                // branch stage ($1,000-1,500) and carloads of parts and coal, not both. The day's coal and repair parts
                // are already on the rails, waybilled (WearFleet), so the money is for growing, not for getting going.
                setup.initialMoney = 11850;
                setup.spawnPoint = spawn;
                setup.showTutorial = false;
                _fallback = null;
                int credit = 0;
                var missing = new List<string>();
                SetupDescriptor.CarPlacement Placement(Transform p, string location, string[] cars, string[] track, float length)
                {
                    string[] have = InstalledCars(cars, ref credit, missing);
                    return have.Length == 0 ? null : UwProgression.Placement(p, location, have, track, length);
                }
                if (!fleet)
                {
                    setup.placements = Array.Empty<SetupDescriptor.CarPlacement>();
                    Loader.Log($"Setup {SetupId} added for a saved game (no placements)");
                    return;
                }
                setup.placements = new[]
                {
                    // Myton ready track (103 m between switches; the turntable is off the far end): the two engines
                    // in good order, uncoupled, each pinned to a span at least 24 m from either switch (a cut reaching
                    // 11 m from the yard switch fouled it). The engine's front stands at the marker and the cut trails
                    // behind it, so a marker at the yard end of the span with the far end toward the turntable faces
                    // the engine out toward the yard, ready to leave. Engine 1: 24-45 m from the yard switch; engine 2: 58-79 m.
                    // Both Gn-24s (author, 2026-12-20, playthrough 1: "Maybe one more of them is in good repair?"; the
                    // second was in the back shop, two intervals overdue). Each takes a six-car ore train with margin over the loaded
                    // ruling grade, ~3.1% on the main since the Grasshopper Flat relocation (lore/progression.md), so one runs while the other loads.
                    Placement(go.transform, "S-yd-my-34ee-0359|a|1.0", new[] { Gn24[0] }, new[] { "S-yd-my-7a2b-0360" }, EngineLength),
                    Placement(go.transform, "S-yd-my-7a2b-0360|a|19.3", new[] { Gn24[0] }, new[] { "S-yd-my-ba9c-0361" }, EngineLength),
                    // The passenger train is Wellington-based (author, 2026-12-20, playthrough 1: from Myton "the pax from
                    // the second (vernal) run can't reach wellington (4h timeout)"): An-17 4 and the two coaches on the
                    // Wellington station track (278 m between its switches; the platform is 90-215 m from its west switch).
                    // The coaches on the platform, 171-199 m; the engine 226-247 m (31 m clear of the east switch, on one
                    // segment either way), its front toward the coaches. Listed first so it is An-17 No. 4 (RoadNumbers).
                    Placement(go.transform, "S-yd-we-7776-0391|a|2.0", new[] { An17[0] }, new[] { "S-yd-we-7776-0391" }, EngineLength),
                    Placement(go.transform, "S-yd-we-973c-0389|b|4.0", new[] { Coach, Coach }, new[] { "S-yd-we-973c-0389" }, 2 * 14f),
                    // The other An-17 in Myton roundhouse stall 1, for the Myton - Vernal mixed. The back shop is empty.
                    Placement(go.transform, "S-yd-my-0238-0364|b|1.0", new[] { An17[0] }, Stall1, EngineLength),
                    // Myton MoW track 2 (95 m, stub): the work train.
                    Placement(go.transform, "S-yd-my-65f0-0392|b|2.0", new[] { WorkCoach, Gondola, Gondola, Gondola, Gondola }, MowTrack2, 14f + 4 * 13f),
                    // Wellington, enginehouse track 2 (138 m stub; the engine service track was too short and fouled
                    // a switch): the Gn-16 nosing out of the enginehouse so a new player sees it (author, 2026-12-14): the cut
                    // runs from the marker toward the stub, 12-33 m; the doors are at 24 m, so the engine stands outside and
                    // the tender inside. Tender toward the bumper, facing out. (33.3 m segment: a marker past it would land on
                    // the next segment and the fit check would flip the cut.)
                    Placement(go.transform, "S-yd-we-127a-0383|b|33.0", new[] { Gn16[0] }, new[] { "S-yd-we-127a-0383" }, EngineLength),
                    // Wellington Yard 1 (301 m clear between its ladders): seven boxcars and two flats (the second, author 2026-12-17), mid-track (2026-12-14: from 2 m
                    // off the east ladder they fouled its switches), the cut's east end 73 m in.
                    Placement(go.transform, "S-yd-we-27d9-0290|b|30.0",
                        new[] { Boxcar40, Boxcar40, Boxcar36, Boxcar40, Boxcar36, Boxcar40, Boxcar36, Flatcar, Flatcar },
                        WellingtonYard1, 9 * 13f),
                    // Myton Yard 2 (358 m), mid-track (author, 2026-12-14: so the first train can leave Myton with cars): three
                    // boxcars and a flat, the cut's ends ~110 and ~155 m from the south ladder; and the two free gondolas (author,
                    // 2026-12-17), the nearest yard to the tie camp.
                    Placement(go.transform, "S-yd-my-ab40-0226|b|2.0", new[] { Boxcar40, Boxcar36, Boxcar40, Flatcar, FreeGondola, FreeGondola }, MytonYard2, 6 * 13f),
                    // (The two coaches stood on the Myton station track until 2026-12-20; now at Wellington, above.)
                    // Myton Yard 4 (251 m, empty at the start), its middle segment (42 m): the two cabooses (author, 2026-12-17).
                    Placement(go.transform, "S-yd-my-9e0c-0243|b|8.0", new[] { Caboose, Caboose }, new[] { "S-yd-my-9e0c-0243" }, 2 * 10f),
                    // Two ore trains (author, 2026-12-16: one loading at Dyer while the other is on the road), of six ore
                    // gondolas each since 2026-12-20 (four hoppers each before). Six in Myton Yard 3 (265 m clear), empty,
                    // for the first ore train; six on the mine's loading track at Dyer, loaded (author, 2026-12-17: "spotted
                    // on the loading track such that they're already loaded when I get there with the first empties train";
                    // WearFleet loads them). Dyer is a teleporting loader since 2026-12-20 (lore/dyer/industries.json; author,
                    // playthrough 1: "dyer initial ore cars not in the right place? Not under the loader", and he prefers it
                    // teleporting): empties are spotted under the concentrator's bins (143.5-176.5 m along the ore track) and
                    // loads come out on the loads span (35-138 m), the first next to the bins, the rest coupling on toward the
                    // switch. So the six loads stand where the loader would have put them, 73-137.6 m (they stood 96-136 m on
                    // the old loader's span, but not under the bins, which are 30 m long round 160 m). The cut runs from the
                    // marker toward the switch (DyerLoads: the far end must land there, not toward the bins).
                    Placement(go.transform, "S-yd-my-55e1-0236|b|2.0", Enumerable.Repeat(OreCar, OreTrainCars).ToArray(), MytonYard3, OreTrainCars * OreCarLength),
                    Placement(go.transform, "S-yd-dy-f891-0034|a|36.5", Enumerable.Repeat(OreCar, OreTrainCars).ToArray(), DyerLoads, OreTrainCars * OreCarLength),
                    // Wellington Yard 2 (287 m): two more boxcars and three hoppers (two loaded with coal, WearFleet).
                    Placement(go.transform, "S-yd-we-e443-0298|b|40.0", new[] { Boxcar40, Boxcar36, Hopper, Hopper, Hopper },
                        WellingtonYard2, 2 * 13f + 3 * 12f),
                }.Where(p => p != null).ToArray();
                // The MoW yard starts with some stock (author, 2026-12-17: "six carloads ballast, three carloads ties, two
                // carloads rails, one carload concrete, a bit of explosives, one carload wooden bridge timbers ... randomize it
                // plus or minus a bit so it's not round"): each within about 15% of that, a new draw each new game, in tenths
                // of a carload. The storage the yard's StorageUnloader ("store") fills and its StorageLoader issues from.
                var rng = new System.Random();
                setup.initialIndustryStorage = MowStock.Select(s => new SetupDescriptor.InitialIndustryStorage
                {
                    componentId = "uw-myton-mow.store", loadId = s.load,
                    carLoads = (float)Math.Round(s.carLoads * (0.85 + 0.3 * rng.NextDouble()), 1),
                }).ToArray();
                // The coaling towers open the game part full: 35-50% of each tower's storage (lore/engine-service.json
                // maxStorage), in carloads of the coal load's size. Was 75-90% (author, 2026-12-17: "it takes days for more
                // coal to arrive"); lowered 2026-12-20 (author, playthrough 1: with a hopper of coal waybilled to each tower
                // at the start, "the coaling towers can be less full"): each tower's 100,000 lb hopper adds about a third.
                if (Model.Ops.Definition.CarLoadLibrary.TryGetLoad("rr/coal", out var coal) && coal.NominalQuantityPerCarLoad > 0)
                    setup.initialIndustryStorage = setup.initialIndustryStorage.Concat(CoalTowers.Select(c => new SetupDescriptor.InitialIndustryStorage
                    {
                        componentId = c.component, loadId = "rr/coal",
                        carLoads = (float)Math.Round(c.maxLb * (0.35 + 0.15 * rng.NextDouble()) / coal.NominalQuantityPerCarLoad, 2),
                    })).ToArray();
                else Loader.LogError("Setup: no rr/coal load; the coaling towers start empty");
                Loader.Log("Setup: starting stock " + string.Join(", ", setup.initialIndustryStorage.Select(s => $"{s.componentId} {s.loadId} {s.carLoads:0.00}")));
                if (missing.Count > 0)
                {
                    setup.initialMoney += credit;
                    _fallback = $"U&W: {missing.Count} car(s) of the starting fleet aren't installed (Narrow Gauge Kitbash is recommended), " +
                        $"so their price, ${credit:N0}, is added to the opening balance. Buy 3 ft equipment in the Company window; " +
                        "it is delivered to the Wellington Interchange.";
                    Loader.Log($"Setup: not installed, paid out ${credit}: {string.Join(", ", missing)}");
                }
                Loader.Log($"Setup {SetupId} added: {setup.placements.Length} cut(s), ${setup.initialMoney}");
            }
            catch (Exception ex) { Loader.LogError($"Adding the setup failed: {ex}"); }
        }

        // Stock-engine fallback (beta punchlist): the fleet is Kitbash, which is recommended, not required. A car that
        // isn't installed would make the game throw ("No car for identifier") and drop the rest of the fleet. So we
        // leave it out and pay its price into the opening balance, at the price of the base-game car it was narrowed
        // from (engines with their tenders), so the player can buy whatever 3 ft equipment they have.
        private static readonly Dictionary<string, string[]> StockSource = new Dictionary<string, string[]>
        {
            [Gn16[0]] = new[] { "rr/ls-262-g16", "rr/lt-262-g16" },
            [Gn24[0]] = new[] { "rr/ls-260-g24", "rr/lt-260-g24" },
            [An17[0]] = new[] { "rr/ls-460-t17", "rr/lt-460-t17" },
            [WorkCoach] = new[] { "rr/mwx-pullman-lw-wood-19xx" }, [Coach] = new[] { "rr/pb-pullman-lw-wood-19xx" },
            [Caboose] = new[] { "rr/ne-caboose03" },
            [Gondola] = new[] { "rr/gb-gondola3" },
            [Boxcar40] = new[] { "rr/xm-boxcar05" }, [Boxcar36] = new[] { "rr/xm-sou-class-su-36ft" }, [Flatcar] = new[] { "rr/fm-flatcar03" },
            [Hopper] = new[] { "rr/hm-hopper02" }, [OreCar] = new[] { "rr/gb-gondola3" },   // the ore gondola's stock car ($750)
            [FreeGondola] = new[] { "rr/gb-gondola3" },   // its own stock car (gs-gondola06) has no price; was the $5,000 default
        };
        // The coaling towers open from the start (Hanna's and Mountain Home's are milestones), and their storage. Only
        // Wellington and Myton keep towers (author, 2026-12-20, playthrough 1: "We really only need Welli and Myton for
        // coal"); Vernal's went then, Dutch's earlier (punchlist 110).
        private const string MytonCoal = "uw-svc-myton-engine.myton-coal", WellingtonCoal = "uw-svc-wellington-engine.wellington-coal";
        private static readonly (string component, float maxLb)[] CoalTowers =
        {
            (WellingtonCoal, 300000f), (MytonCoal, 300000f),
        };
        // Repair parts (author, 2026-12-20, playthrough 1: "two boxcars waybilled repair parts to myton, and one to wellington
        // repair track"): the parts unloaders of the two repair industries (lore/myton and lore/wellington industries.json).
        private const string MytonParts = "uw-myton-shops.parts", WellingtonParts = "uw-wellington-enginehouse.parts";
        private static readonly (string load, float carLoads)[] MowStock =
        {
            ("rr/ballast", 6f), ("rr/ties", 3f), ("rr/rails", 2f), ("rr/concrete", 1f), ("rr/explosives", 0.5f), ("rr/bridge-parts-wood", 1f),
        };
        private const int UnknownCarCredit = 5000; // a car with no stock source on record

        private static string _fallback; // the console message for a fleet paid out, shown once the setup has run

        private static string[] InstalledCars(string[] cars, ref int credit, List<string> missing)
        {
            var library = TrainController.Shared.ContentLibrary;
            var have = new List<string>();
            foreach (string id in cars)
            {
                if (library.CarDefinitionInfoForIdentifier(id) != null) { have.Add(id); continue; }
                missing.Add(id);
                int price = 0;
                bool priced = false;
                if (StockSource.TryGetValue(id, out string[] stock))
                    foreach (string s in stock)
                    {
                        var info = library.CarDefinitionInfoForIdentifier(s);
                        if (info == null) continue;
                        price += info.Definition.BasePrice;
                        priced = true;
                    }
                credit += priced ? price : UnknownCarCredit;
            }
            return have.ToArray();
        }

        internal static void ReportFallback()
        {
            if (_fallback == null) return;
            global::Console.Log(_fallback); // kept: the setup object (and its money) lives on for a second new game
        }

        // Where a cut's far end may land (segment ids): the whole track for stubs, one segment to pin a span.
        private const float EngineLength = 21f; // engine and tender, with slack
        private static readonly string[] Stall1 = { "S-yd-my-0238-0364" };
        private static readonly string[] WellingtonYard1 = { "S-yd-we-48f1-0285", "S-yd-we-71d8-0286", "S-yd-we-815f-0287", "S-yd-we-ea04-0288", "S-yd-we-0b76-0289", "S-yd-we-27d9-0290", "S-yd-we-d97a-0291" };
        private static readonly string[] WellingtonYard2 = { "S-yd-we-41fc-0294", "S-yd-we-1ef2-0295", "S-yd-we-a0fe-0296", "S-yd-we-738f-0297", "S-yd-we-e443-0298" };
        // Dyer, the mine's ore track (lore/dyer/plan.json): from its switch, segments f4c4 (0-19.9 m), 8035 (to 60.5),
        // d959 (to 101.1), f891 (to 141.7), 6b04 (to 182.3) and 361f (to the stub end, 222.9). The loads span is 35-138 m,
        // the bins 143.5-176.5 m. A cut's far end toward the switch lands on 8035 or d959.
        private static readonly string[] DyerLoads = { "S-yd-dy-8035-0032", "S-yd-dy-d959-0033" };
        private static readonly string[] MytonYard3 = { "S-yd-my-f966-0233", "S-yd-my-37d5-0234", "S-yd-my-2932-0235", "S-yd-my-55e1-0236", "S-yd-my-ab6a-0237", "S-yd-my-216d-0238" };
        private static readonly string[] MytonYard2 = { "S-yd-my-455b-0225", "S-yd-my-ab40-0226", "S-yd-my-bd5e-0227" };
        private static readonly string[] MowTrack2 = { "S-yd-my-afbe-0380", "S-yd-my-3303-0390", "S-yd-my-7c40-0391", "S-yd-my-65f0-0392" };

        private static SetupDescriptor.CarPlacement Placement(Transform parent, string location, string[] cars, string[] track, float length)
        {
            if (!Graph.Shared.TryResolveLocation(location, out Location loc))
            {
                Loader.LogError($"Setup: location {location} not found");
                return null;
            }
            // The game lays a cut backwards from its marker (TrainController.HandleCreateCarsAsTrain), and which way
            // that is depends on the end the location is written from. Keep the orientation whose far end stays on
            // the intended track.
            Location? chosen = null;
            foreach (Location candidate in new[] { loc, loc.Flipped() })
            {
                try
                {
                    Location far = Graph.Shared.LocationByMoving(candidate, -length);
                    if (far.IsValid && far.segment != null && track.Contains(far.segment.id)) { chosen = candidate; break; }
                }
                catch (Exception) { /* ran off the end of the track */ }
            }
            if (chosen == null) Loader.LogError($"Setup: a {length:0} m cut at {location} doesn't fit on its track either way; placing it anyway");
            else loc = chosen.Value;
            // Inactive until the location is set: TrackMarker.OnEnable warns about a marker with no location.
            var go = new GameObject("Marker " + location);
            go.SetActive(false);
            go.transform.SetParent(parent, false);
            var marker = go.AddComponent<TrackMarker>();
            marker.id = "uw-setup-" + location;
            marker.Location = loc;
            go.SetActive(true);
            return new SetupDescriptor.CarPlacement
            {
                carIdentifier = cars,
                marker = marker,
                wreck = false,
                // Oiled this week (author, 2026-12-20, playthrough 1: "should not immediately get hotbox; oil the cars"). Was
                // 0.6: a hotbox becomes possible below 0.5 (Config.hotboxChanceForOil), ~10-20 miles on. Full, a car in fair
                // condition runs Wellington - Myton before it needs oil again.
                oiled = 1f,
                loadPercent = 0.4f, // engines: coal and water low
                loadId = null,
                styleOverrides = Array.Empty<SetupDescriptor.StyleOverride>(),
            };
        }

        /// <summary>
        /// Worn, not wrecked, each car to its own degree (<see cref="Wear"/>). The overhaul state is the service
        /// odometer run since the last overhaul (RepairTrack.RepairCapForKilometersSinceOverhaul), set relative
        /// to the player's overhaul interval.
        /// </summary>
        /// <summary>
        /// Road numbers (author, 2026-12-14): neighbouring numbers within a class, with gaps for what the road owned and
        /// lost before. Nos. 1-3 were the construction engines, long gone; the An-17s (4, 5) came first for the mixed, the
        /// Gn-24s (6, 7) with the ore traffic, the Gn-16 (10) later and secondhand as the Wellington switcher. Cars in
        /// blocks by type. The tender takes the engine's number + "T" (TrainController.TrySetIdent). Renumbering releases
        /// the old number and reserves the new one, so later purchases (owned cars count up from their series' start) skip
        /// these; they may fill the gaps (1-3, 8, 9).
        /// </summary>
        private static readonly Dictionary<string, string[]> RoadNumbers = new Dictionary<string, string[]>
        {
            ["An-17"] = new[] { "4", "5" },
            ["Gn-24"] = new[] { "6", "7" },
            ["Gn-16"] = new[] { "10" },
            ["Work coach"] = new[] { "W1" },
            ["Gondola"] = new[] { "401", "402", "403", "404" },
            ["Coach"] = new[] { "20", "21" },
        };
        // Freight by type, numbered in placement order per identifier: 35 ft boxcars 101-, 36 ft boxcars 151-, flats 301-,
        // gondolas 451- (the work gondolas are 401-404), coal hoppers 501-, ore cars 601-.
        private static readonly Dictionary<string, int> FreightBlock = new Dictionary<string, int>
        {
            [Boxcar40] = 101, [Boxcar36] = 151, [Flatcar] = 301, [FreeGondola] = 451, [Hopper] = 501, [OreCar] = 601,
        };

        // First loads, waybilled (author, 2026-12-20, playthrough 1: "to help the player out, might want to start one hopper
        // waybilled for myton coal, one for wellington coal, two boxcars waybilled repair parts to myton, and one to
        // wellington repair track"): by identifier and placement index, the load and its destination (an industry
        // component). All in the Wellington yards, as if they came over the transfer docks this week. Free waybills (no
        // payment, no origin), as the game's own auto waybills; once unloaded the cars go back to the home fleet.
        private static readonly (string car, int index, string load, string destination)[] FirstLoads =
        {
            (Hopper, 0, "rr/coal", MytonCoal),             // Wellington Yard 2
            (Hopper, 1, "rr/coal", WellingtonCoal),
            (Boxcar40, 0, "rr/repair-parts", MytonParts),  // Wellington Yard 1
            (Boxcar40, 1, "rr/repair-parts", MytonParts),
            (Boxcar40, 2, "rr/repair-parts", WellingtonParts),
        };
        private const int FirstLoadGraceDays = 3;

        // The work train starts part loaded (author, 2026-12-14), one row per gondola in placement order: load, share full.
        private static readonly (string load, float share)[] WorkLoads =
        {
            (null, 0f), ("rr/ballast", 0.55f), ("rr/rails", 0.40f), ("rr/ties", 0.65f),
        };

        /// <summary>
        /// The ore cars' auto destinations (empty to the Dyer bins, loaded to the smelter), which also waybill each car for
        /// where it is going (CarOpsExtensions.SetAutoDestinationAndWaybill); then the first coal and repair-parts loads,
        /// loaded and waybilled to their unloaders.
        /// </summary>
        private static void WaybillFirstLoads(List<Car> oreCars, List<(Car car, string load, string destination)> firstLoads)
        {
            var ops = OpsController.Shared;
            if (ops == null) { Loader.LogError("Setup: no OpsController; no waybills"); return; }
            OpsCarPosition? Resolve(string id)
            {
                try { return ops.ResolveOpsCarPosition(id); }
                catch (Exception) { Loader.LogError($"Setup: no industry component {id} to waybill to"); return null; }
            }
            var dyer = Resolve(DyerOreLoader);
            var smelter = Resolve(SmelterOre);
            int ore = 0;
            foreach (Car car in oreCars)
            {
                bool ok = true;
                foreach (var (type, pos) in new[] { (AutoDestinationType.Empty, dyer), (AutoDestinationType.Load, smelter) })
                {
                    if (pos == null) { ok = false; continue; }
                    if (car.SetAutoDestinationAndWaybill(type, pos, null, ops)) continue;
                    // CanWaybillTo refused: the component's car type filter doesn't take the ore car (GBO; lore/dyer and
                    // lore/wellington industries.json must name it). Set the destination anyway, so the car knows its run
                    // once the filter is fixed, and say so.
                    car.KeyValueObject[type == AutoDestinationType.Load ? "ops.autodest.ld" : "ops.autodest.mt"] =
                        new CarAutoDestination(pos.Value.Identifier, null).ToValue();
                    Loader.LogError($"Setup: {car.DisplayName} ({car.CarType}) is not accepted by {pos.Value.Identifier}'s car type filter");
                    ok = false;
                }
                if (!ok) car.SetWaybillAuto(null, ops);
                // The Dyer loads: waybilled from the mine, as the teleporting loader's own loads are. Its next load couples
                // on only to cars whose waybill comes from it (TeleportLoadingIndustry.IsAcceptableAdjacentCutMember).
                if (!car.IsLoadEmpty() && dyer != null && smelter != null)
                    car.SetWaybill(new Waybill(TimeWeather.Now, dyer, smelter.Value, 0, completed: false, null, FirstLoadGraceDays));
                if (car.Waybill.HasValue) ore++;
            }
            int other = 0;
            foreach (var (car, loadId, destination) in firstLoads)
            {
                var pos = Resolve(destination);
                if (pos == null) continue;
                LoadWorkCar(car, (loadId, 1f));
                if (car.IsLoadEmpty()) continue; // LoadWorkCar logged why
                car.SetWaybill(new Waybill(TimeWeather.Now, null, pos.Value, 0, completed: false, null, FirstLoadGraceDays));
                other++;
            }
            Loader.Log($"Setup: {ore} of {oreCars.Count} ore car(s) waybilled ({DyerOreLoader} empty, {SmelterOre} loaded); {other} of {firstLoads.Count} first load(s) waybilled");
        }

        private static void Renumber(Car car, string number)
        {
            if (!TrainController.Shared.TrySetIdent(car.id, new CarIdent(car.Ident.ReportingMark, number), out string error))
                Loader.LogError($"Setup: couldn't number {car.DisplayName} {number}: {error}");
        }

        private static void LoadWorkCar(Car car, (string load, float share) w, string origin = null)
        {
            if (w.load == null) return;
            if (!Model.Ops.Definition.CarLoadLibrary.TryGetLoad(w.load, out var load)) { Loader.LogError($"Setup: no load {w.load}"); return; }
            var def = car.Definition;
            if (!def.TryGetLoadSlotIndex(load, out int slot)) { Loader.LogError($"Setup: {car.DisplayName} takes no {w.load}"); return; }
            float max = def.LoadSlots[slot].CalculateMaximumCapacity(load, def);
            car.SetLoadInfo(slot, new CarLoadInfo(load.id, max * w.share, origin));   // origin: who pays by distance (the smelter, CyclePaymentForCar)
        }

        internal static void WearFleet()
        {
            if (!Active) return;
            string conditionKey = PropertyChange.KeyForControl(PropertyChange.Control.Condition);
            float intervalKm = Mathf.Max(1, Car.OverhaulMiles) * 1.609344f;
            var seen = new Dictionary<string, int>(); // per identifier, so an engine and its tender share a row
            var log = new List<string>();
            var numbering = new List<(Car car, string number)>();
            var oreCars = new List<Car>();
            var firstLoads = new List<(Car car, string load, string destination)>();
            foreach (Car car in TrainController.Shared.Cars)
            {
                string id = car.DefinitionInfo.Identifier;
                if (!WearClass.TryGetValue(id, out string cls)) continue;
                seen.TryGetValue(id, out int i);
                seen[id] = i + 1;
                if (FreightBlock.TryGetValue(id, out int block)) numbering.Add((car, (block + i).ToString()));
                var rows = Wear[cls];
                var (condition, intervals) = rows[Math.Min(i, rows.Length - 1)];
                car.KeyValueObject[conditionKey] = Value.Float(condition);
                car.KeyValueObject["_lastOverhaul"] = Value.Float(0f);
                car.KeyValueObject["_odosvc"] = Value.Float(intervalKm * intervals);
                // CompanyModeSetup places cuts with no handbrakes and the yards are not dead level, so every car is held: the
                // cars by their handbrakes, the engines by the independent brake (author, 2026-12-17: "Locomotives should start
                // with their independent brake set, not the handbrake"; it holds the tender too). Earlier the same day every
                // car, engines and tenders too, had its handbrake on ("they're on a grade").
                if (car is BaseLocomotive engine) engine.locomotiveControl.LocomotiveBrakeSetting = 1f;
                else if (!car.Definition.CarType.IsTender) car.SetHandbrake(true);
                // Engines and tenders start fueled and watered (author, 2026-12-17: "Assume the guy the night before did good"):
                // every slot that takes a set load (coal or oil, water, diesel) full. Cars' slots take any load and stay as set.
                if (car is BaseLocomotive || car.Definition.CarType.IsTender)
                    for (int s = 0; s < car.Definition.LoadSlots.Count; s++)
                    {
                        var slot = car.Definition.LoadSlots[s];
                        if (!string.IsNullOrEmpty(slot.RequiredLoadIdentifier))
                            car.SetLoadInfo(s, new CarLoadInfo(slot.RequiredLoadIdentifier, slot.MaximumCapacity));
                    }
                if (id == Caboose) { if (i < 2) numbering.Add((car, (51 + i).ToString())); }
                else if (!car.Definition.CarType.IsTender && RoadNumbers.TryGetValue(cls, out string[] numbers) && i < numbers.Length)
                    numbering.Add((car, numbers[i]));
                if (cls == "Gondola" && i < WorkLoads.Length) LoadWorkCar(car, WorkLoads[i]);
                if (id == OreCar)
                {
                    if (car.LocationA.segment != null && car.LocationA.segment.id.StartsWith("S-yd-dy-"))
                        LoadWorkCar(car, ("rr/copper-ore", 1f), DyerOreLoader);   // the Dyer six: loaded, as if by the mine
                    oreCars.Add(car);
                }
                foreach (var first in FirstLoads)
                    if (first.car == id && first.index == i) firstLoads.Add((car, first.load, first.destination));
                if (Paint.TryGetValue(id, out string paint)) SetPaint(car, paint);
                if (cls == "Gondola") car.KeyValueObject["ng.hold"] = Value.Bool(true); // work train: no home-fleet orders (Narrow Gauge HomeFleet.KeyHold)
                log.Add($"{cls} #{i + 1} {condition:0.00}/{intervals:0.0}");
            }
            // Numbers in two passes: the game numbered the fleet in placement order (UW 1, 2, ...), so a car's new number
            // can still be another's (2026-12-17 log: "couldn't number UW 4 5: Already in use"); each first takes a
            // number nobody has: plain digits, high in the 90000s (the game parses road numbers; "z<id>" was refused, "Road
            // number format not supported", 2026-12-17 log).
            int temp = 97001;
            foreach (var (car, number) in numbering) if (car.Ident.RoadNumber != number) Renumber(car, (temp++).ToString());
            foreach (var (car, number) in numbering) if (car.Ident.RoadNumber != number) Renumber(car, number);
            Loader.Log($"Starting fleet worn (overhaul interval {Car.OverhaulMiles} mi): {string.Join(", ", log)}");
            WaybillFirstLoads(oreCars, firstLoads);
            // The smelter's ore contract starts at level 1 (author, 2026-12-17: "we should start with an L1 smelter contract";
            // the consumer holds the contract and the mine at Dyer is free, as the base game's mill and its landings). The
            // setup has no contract field, so it is set here, once.
            var smelter = OpsController.Shared.IndustryForId("uw-wellington-smelter");
            if (smelter == null) Loader.LogError("Setup: no industry uw-wellington-smelter for the starting contract");
            else if (smelter.Contract == null) { smelter.SetContract(new Contract(1)); Loader.Log("Setup: uw-wellington-smelter contract at level 1"); }
        }
    }

    [HarmonyPatch(typeof(GraphSerializer), nameof(GraphSerializer.Deserialize))]
    internal static class GraphGroupsPatch
    {
        private static void Prefix(GraphDTO graphDTO)
        {
            try { if (Desert.Active && !ActiveMapDefinition.IsEditTarget && graphDTO != null) UwProgression.AddTrackGroups(graphDTO); }
            catch (Exception ex) { Loader.LogError($"Adding track groups failed: {ex}"); }
        }
    }

    [HarmonyPatch(typeof(MapFeatureManager), "Awake")]
    internal static class MapFeatureAwakePatch
    {
        private static void Postfix(MapFeatureManager __instance) => UwProgression.EnsureFeatures(__instance);
    }

    // Branch towns: register their objects with the stage features just before the map's objects spawn (each spawned
    // object asks MapFeatureManager.IsMapObjectUnlocked once, at spawn).
    [HarmonyPatch(typeof(MapObjectManager), MethodType.Constructor,
        new[] { typeof(UnityEngine.SceneManagement.Scene), typeof(IReadOnlyDictionary<string, Track.Data.MapObjectDTO>), typeof(MapFolders.Resolution) })]
    internal static class MapObjectsPatch
    {
        private static void Prefix(IReadOnlyDictionary<string, Track.Data.MapObjectDTO> objects)
        {
            try { UwProgression.AddBranchTownObjects(objects?.Keys); }
            catch (Exception ex) { Loader.LogError($"Branch towns failed: {ex}"); }
        }
    }

    /// <summary>
    /// Lake Fork Jct's passenger stop follows the Mountain Home Branch's first stage (UwProgression.LakeForkJctIndustry).
    /// MapFeatureManager switches a feature's industries but not their PassengerStops (only an area's), so this switches
    /// the stop with the stage's -works feature, in the initial pass at load (locked: off) and when the stage completes.
    /// While it is off, the stops beside it on the lines (Myton, Roosevelt; Upalco, itself off until then) are joined
    /// directly, since passenger routing doesn't pass through a disabled stop; switched on, their own lists come back.
    /// </summary>
    [HarmonyPatch(typeof(MapFeatureManager), "UpdateFeatureForUnlocked")]
    internal static class LakeForkJctPatch
    {
        private static PassengerStop _stop;   // the stop the saved lists belong to (a new one each map load)
        private static Dictionary<PassengerStop, PassengerStop[]> _saved;

        private static void Postfix(MapFeature feature, bool unlocked, ref bool areaIndustryChanged)
        {
            try
            {
                if (!Desert.Active || feature == null || feature.identifier != UwProgression.LakeForkJctStage + "-works") return;
                var stop = OpsController.Shared?.IndustryForId(UwProgression.LakeForkJctIndustry)?.PassengerStop;
                if (stop == null) { Loader.LogError($"Lake Fork Jct: no passenger stop on {UwProgression.LakeForkJctIndustry}"); return; }
                if (_stop != stop) { _stop = stop; _saved = null; }
                if (stop.IsProgressionEnabled != unlocked) areaIndustryChanged = true;
                stop.IsProgressionEnabled = unlocked;
                if (!unlocked && _saved == null)
                {
                    var beside = (stop.neighbors ?? Array.Empty<PassengerStop>()).Where(n => n != null && n != stop).ToList();
                    _saved = beside.ToDictionary(n => n, n => n.neighbors);
                    foreach (var n in beside)
                    {
                        var own = n.neighbors ?? Array.Empty<PassengerStop>();
                        n.neighbors = own.Where(x => x != stop).Concat(beside.Where(o => o != n && !own.Contains(o))).ToArray();
                    }
                    Loader.Log($"Lake Fork Jct hidden until {UwProgression.LakeForkJctStage} is complete; joined {string.Join(", ", beside.Select(b => b.identifier))}");
                }
                else if (unlocked && _saved != null)
                {
                    foreach (var pair in _saved) pair.Key.neighbors = pair.Value;
                    _saved = null;
                    Loader.Log("Lake Fork Jct open: its neighbours restored");
                }
            }
            catch (Exception ex) { Loader.LogError($"Lake Fork Jct: {ex}"); }
        }
    }

    [HarmonyPatch(typeof(MapFeatureManager), nameof(MapFeatureManager.HandleSnapshotProperties))]
    internal static class MapFeatureRestorePatch
    {
        private static void Prefix(MapFeatureManager __instance) => UwProgression.EnsureFeatures(__instance);
    }

    [HarmonyPatch(typeof(ProgressionManager), "OnEnableWithProperties")]
    internal static class ProgressionEnablePatch
    {
        private static void Prefix(ProgressionManager __instance) => UwProgression.EnsureProgression(__instance);
    }

    /// <summary>
    /// The milestones panel has no categories: it lists milestones as a tree, each under its prerequisite
    /// (GoalsPanelBuilder.BuildOutlineItems). Our 21 siding milestones go under one collapsible header so they don't
    /// bury the rest (author, 2026-12-12). The header has no milestone behind it: selected, the panel shows its
    /// "Select a milestone" placeholder.
    /// </summary>
    [HarmonyPatch(typeof(GoalsPanelBuilder), "BuildOutlineItems")]
    internal static class GoalsOutlinePatch
    {
        internal const string HeaderId = "uw-hdr-mainline";

        private static void Postfix(ref List<UIOutlineItem> __result)
        {
            try
            {
                if (!Desert.Active || __result == null) return;
                var sidings = __result.Where(i => i.Identifier != null && i.Identifier.StartsWith("uw-sd-")).ToList();
                if (sidings.Count == 0) return;
                int at = __result.IndexOf(sidings[0]);
                var header = new UIOutlineItem(HeaderId, $"Mainline Improvements ({sidings.Count(i => !(i.Value is Milestone m) || !m.IsCompleted)})");
                foreach (var item in sidings) { __result.Remove(item); header.AddChild(item); }
                __result.Insert(Math.Min(at, __result.Count), header);
            }
            catch (Exception ex) { Loader.LogError($"Grouping the milestones failed: {ex}"); }
        }
    }

    // Loading a U&W save: the game looks its setup up by id (for showTutorial) and logged "Failed to find setup" twice.
    [HarmonyPatch(typeof(StateManager), "GetSetupDescriptor")]
    internal static class SetupLookupPatch
    {
        private static void Prefix() => UwProgression.EnsureSetup(false);
    }

    [HarmonyPatch(typeof(StateManager), nameof(StateManager.ApplyNewGameSetup))]
    internal static class NewGameSetupPatch
    {
        private static void Prefix() => UwProgression.EnsureSetup();
    }

    [HarmonyPatch(typeof(CompanyModeSetup), nameof(CompanyModeSetup.Setup))]
    internal static class CompanySetupPatch
    {
        private static void Postfix(SetupDescriptor setupDescriptor)
        {
            try
            {
                if (setupDescriptor == null || setupDescriptor.identifier != UwProgression.SetupId) return;
                UwProgression.WearFleet();
                UwProgression.ReportFallback();
                SceneryCars.Place();
            }
            catch (Exception ex) { Loader.LogError($"Wearing the starting fleet failed: {ex}"); }
        }
    }
}

namespace UintahAndWestern
{
    // A passenger stop finds its platform's midpoint on Graph.Current, which leaves out track not yet built (hidden
    // groups). The branch stations stand on unbuilt branch track, so that threw EndOfTrack and every stop after it went
    // uninitialised (then a NullReferenceException in LoadState on restore). The midpoint is geometry only: let
    // Initialize see the whole graph (Graph._all) while it runs. The stop still waits for passengers through its area.
    [HarmonyLib.HarmonyPatch(typeof(Model.Ops.PassengerStop), nameof(Model.Ops.PassengerStop.Initialize))]
    internal static class PassengerStopFullGraphPatch
    {
        private static readonly System.Reflection.FieldInfo Current = HarmonyLib.AccessTools.Field(typeof(Track.Graph), "_current");
        private static readonly System.Reflection.FieldInfo All = HarmonyLib.AccessTools.Field(typeof(Track.Graph), "_all");

        private static void Prefix(out object __state)
        {
            __state = null;
            var g = Track.Graph.Shared;
            if (g == null || Current == null || All == null) return;
            __state = Current.GetValue(g);
            Current.SetValue(g, All.GetValue(g));
        }

        // If a stop still can't place its platform, name it in the log and let the rest of the stops initialise (an
        // exception here used to leave every later stop without its state object). This stop gets no named location.
        private static System.Exception Finalizer(System.Exception __exception, object __state, Model.Ops.PassengerStop __instance)
        {
            var g = Track.Graph.Shared;
            if (g != null && __state != null) Current.SetValue(g, __state);
            if (__exception == null) return null;
            Loader.LogError($"Passenger stop {__instance?.identifier}: platform not placed ({__exception.GetType().Name}); check its trackSpans in ops.stations");
            return null;
        }
    }
}
