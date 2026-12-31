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
    /// fuelled, the first loads waybilled; the fleet still worn (see <see cref="Wear"/>).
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
        // its group uw-sd-<name>. The starting sidings (sc-foot, sc-summit, dutch, gc-summit; since 2026-12-22, playthrough
        // 4, also minnie-maud, the foot of the steepest 7 km for loads to Wellington, and vernal) are not listed: open
        // from the start. An extension (<name>-x) leaves its siding at the last node before the old end turnout,
        // which then stays as a crossover; until it is built the siding looks complete (author, 2026-12-12).
        private static readonly (string name, string title, string description)[] Sidings =
        {
            ("bitter-creek", "Bitter Creek Siding", "Add a passing siding on the lower part of the 14-mile climb up Soldier Creek."),
            ("upper-soldier", "Upper Soldier Creek Siding", "Add a passing siding near the middle of the climb up Soldier Creek, where the grade eases for a short way."),
            ("sc-summit-x", "Soldier Summit Siding Extension", "Extend the siding at Soldier Summit toward Wellington, to nearly twice its length, so longer trains can double the hill. The old switch stays in as a crossover."),
            ("sc-foot-x", "Soldier Creek Siding Extension", "Extend the siding at the foot of the Soldier Creek climb to nearly twice its length. The old switch stays in as a crossover."),
            ("sheep-canyon", "Sheep Canyon Siding", "Add a passing siding in Nine Mile Canyon, about halfway between Minnie Maud and Dutch."),
            ("harper", "Harper Siding", "Add a passing siding at Harper, a stop on the old stage road through Nine Mile Canyon."),
            ("dutch-x", "Dutch Siding Extension", "Extend the siding at Dutch, at the foot of Gate Canyon, to nearly twice its length. The old switch stays in as a crossover."),
            ("upper-gate", "Gate Canyon Siding", "Add a passing siding halfway up the 11-mile climb from Dutch to Gate Summit."),
            ("fivemile", "Fivemile Canyon Siding", "Add a passing siding in Fivemile Canyon, where loaded ore trains climb toward Gate Summit."),
            ("gilsonite", "Gilsonite Siding", "Add a passing siding at Gilsonite, where the line comes out of the hills and starts across the desert to Myton."),
            ("myton-bench", "Shannon Siding", "Add a passing siding on the bench above Myton. It's named for our first chief dispatcher, who ran the line by telegraph from the Myton office."),
            ("roosevelt", "Roosevelt Siding", "Add a passing siding at Roosevelt, eight miles east of Myton."),
            ("fort-duchesne", "Fort Duchesne Siding", "Add a passing siding at Fort Duchesne, by the Army post."),
            ("asphalt", "Asphalt Siding", "Add a passing siding between Fort Duchesne and Asphalt Ridge."),
            ("ashley", "Ashley Siding", "Add a passing siding on the way over Asphalt Ridge to the Ashley Valley, nine miles short of Vernal."),
            ("dry-fork", "Dry Fork Siding", "Add a passing siding in the foothills near Dry Fork, before the steep part of the climb to Dyer."),
            ("gompers", "Gompers Canyon Siding", "Add a passing siding at Gompers Canyon, on the climb up the Uinta front. This is the steepest track on the railroad."),
            ("taylor-mountain", "Taylor Mountain Siding", "Add a passing siding on the Taylor Mountain plateau, at the top of the Uinta front."),
            ("grasshopper", "Grasshopper Flat Siding", "Add a passing siding in the pines at Grasshopper Flat, 10 miles from the mine at Dyer."),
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
            ("theodore-house", "uw-tabiona-1", new[] { "uw-theodore-freight", "uw-theodore-mill", "uw-theodore-rip" }),   // Theodore, rv km 27.8-28.05
            // Each branch has a car inspector about half way, with its first stage (author, 2026-12-22, playthrough 4: "The two
            // milestone branches should have car inspectors along them as part of the milestone"). Theodore's is on the freight
            // house track, as Vernal's; Mountain Home's has a short track of its own, mh km 40.66.
            ("mountain-home-rip", "uw-mtnhome-1", new[] { "uw-mountain-home-rip" }),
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
            ("uw-tabiona-1", new[] { "lt-th-", "lt-bl-", "uw-rip-theodore-" }),     // Theodore, Bridgeland; the car inspector's shed
            ("uw-tabiona-2", new[] { "lt-tbn-", "lt-hn-", "uw-svc-hanna-water" }),   // Tabiona, Hanna (not lt-tb-: farms are lt-farm-tb-), Hanna's water tower on the main
            ("uw-mtnhome-1", new[] { "lt-up-", "lt-al-", "lt-mth-", "uw-rip-mountain-home-", "uw-svc-mountain-home-water",   // Upalco, Altamont, Mountain Home (and its water: the branch's only water until the mill, so with the branch, not the engine milestone)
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
                "There's a good coal seam in the Book Cliffs, right where the main line rounds the horseshoe on Soldier Creek, and the Tavaputs Fuel Co. would like to open a mine there. Build a spur and tipple for it. The mine will supply customers in the basin and ship what's left over through Wellington, and we can buy its coal for our own engines.",
                750),
            // lore/ninemile: the gravel pit in the Sheep Canyon fan, a milestone like the coal mine (author, 2026-12-14). Until
            // it's built the company buys ballast from Price River Gravel Co. at the Wellington Bulk Transload, so the pit
            // pays for itself in cheaper ballast near the line, and an outbound load. The dug pit is ground (the tiles), so
            // it shows from the start, as a gravel bank before the railroad; the track, the equipment and the industry wait.
            // Objects: lore/ninemile/scenery.py.
            ("uw-gravel-pit", "S-yd-nm-", new[] { "uw-ninemile-pit" },   // not uw-ninemile-pit: that is the industry and its area
                new[] { "nm-conveyor-hole", "nm-conveyor-mid", "nm-loading-bin", "nm-pile-bench", "nm-pile-hole", "nm-pit-office", "nm-section-house",
                        "nm-truck-upper", "nm-truck-hole-1", "nm-truck-hole-2", "nm-truck-mid", "nm-truck-ramp", "nm-truck-scale" },
                "Nine Mile Gravel Pit",
                "Open a gravel pit in Nine Mile Canyon, across from Sheep Canyon. It ships ballast and concrete, and sells them to us closer to where we use them.",
                750),
            // lore/dyer (playthrough 2, 2026-12-21): the ore track's tail, ~85 m on past its stub end along the hill
            // (yard_to_map site dt, lore/dyer/tail.json). The mine's empties span holds eight ore gondolas; with the tail,
            // sixteen (its own span, empties-x, in the bins' inputSpans). Id uw-sd-: listed under Mainline Improvements.
            ("uw-sd-dyer-tail", "S-yd-dt-", Array.Empty<string>(), Array.Empty<string>(), "Dyer Ore Track Extension",
                "Extend the ore track at Dyer about 280 feet along the hillside, so it can hold sixteen empty ore cars instead of eight.",
                SidingCost),
            // lore/ninemile-yard (punchlist 25): two double-ended storage tracks between Harper and Dutch (yard_to_map site
            // ny). Objects: lore/ninemile-yard/scenery.py; the ranch across the main (nyr-*) is there from the start. Priced as the base game's small yards. Id uw-sd-: listed under Mainline Improvements.
            ("uw-sd-ninemile-yard", "S-yd-ny-", Array.Empty<string>(),
                new[] { "ny-st-road", "ny-000-section-house", "ny-000-section-house-pad", "ny-001-tool-shed", "ny-002-tie-stack",
                        "ny-003-tie-stack-2", "ny-004-ws-vehicle-freightwagon" }, "Nine Mile Yard",
                "Build a small yard in Nine Mile Canyon, with two tracks open at both ends. Trains can leave cars here for the next train going the other way.",
                500),
            // lore/helpers (punchlist 34; author, 2026-12-29: "similar to the sawmill engine service; a small wye or turntable,
            // enginehouse, coal and water"): the helper base at the foot of the climb to Soldier Summit that loads for
            // Wellington face (yard_to_map site hm). Unlike the sawmills', no track stands here before it, so MoW builds it
            // and nothing is delivered. $1,000 as the sawmills' engine service, $500 for the wye and tracks.
            ("uw-sd-minnie-maud-helper", "S-yd-hm-", new[] { "uw-svc-minnie-maud-engine" },
                new[] { "uw-svc-minnie-maud-coal", "uw-svc-minnie-maud-water", "uw-svc-minnie-maud-enginehouse" }, "Minnie Maud Engine Service",
                "Build a one-stall enginehouse, a coal conveyor, a water tower and a wye at Minnie Maud, near the foot of the climb to Soldier Summit. An engine based here can help heavier trains over the summit toward Wellington.",
                1500),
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
                "Build a sawmill in the timber above Mountain Home for the Rhoades Lumber Co., along with 1.7 miles of logging line to the first landing and its camp.",
                750, "uw-mtnhome-2", new[] { "S-lgm1-", "S-lgm1t-", "S-sd-lgm-lower-", "S-yd-mt-", "S-yd-me-" },   // S-yd-mt/me: the mill's yard and engine track (lore/sawmills)
                new[] { "uw-lgm-lower" }, new[] { "lt-lgml-" }, new[] { "uw-lake-fork-woods", "uw-lake-fork-mill" }),
            ("uw-log-ridge", "Ridge Switchback",
                "Continue the Moraine Spur from its switchback up onto the ridge, a little over half a mile to a second landing.",
                500, "uw-log-moraine", new[] { "S-lgm2-", "S-sd-lgm-upper-" },
                new[] { "uw-lgm-upper" }, new[] { "lt-lgmu-" }, Array.Empty<string>()),
            ("uw-log-hanna", "Hanna Draw",
                "Build a sawmill and log pond beside the creek for the Hanna Lumber Co., along with 1.6 miles of logging line up Hanna Draw to the first landing.",
                750, "uw-tabiona-2", new[] { "S-lgh1-", "S-sd-lgh-lower-", "S-yd-ha-", "S-yd-he-" },   // S-yd-ha/he: the mill's yard and engine track (lore/sawmills)
                new[] { "uw-lgh-lower" }, new[] { "lt-lghl-" }, new[] { "uw-hanna-woods" }),
            ("uw-log-northfork", "North Fork",
                "Continue the Hanna Draw line 1.3 miles up the north fork, to a landing and a camp for the woods crews.",
                500, "uw-log-hanna", new[] { "S-lgh2-", "S-sd-lgh-upper-" },
                new[] { "uw-lgh-upper" }, new[] { "lt-lghu-" }, Array.Empty<string>()),
            // The low-yield fan (punchlist 66; author, 2026-12-17: "a fan of low-yield timber routes. Ideally not just one
            // long stretch, but with some forks"): short spurs into the nearest timber, each half an early landing's logs,
            // $400 (a little under Walker's $500). Traced on the ground by lore/logging/trace.py.
            // (punchlist 73, author 2026-12-17: the first two were "in completely not-forested land and very close to the
            // mainline and each other") re-traced into the timber on opposite sides of the line, the Hanna woods kept
            // down to 2,040 m; the second keeps the id uw-log-mesapoint (stable ids) under its new name.
            ("uw-log-mesa", "Mesa Spur",
                "Build a 1.4-mile spur along the foot of the mesa below Hanna, to a small landing.",
                400, "uw-log-hanna", new[] { "S-lgh3-", "S-sd-lgh-mesa-" },
                new[] { "uw-lgh-mesa" }, new[] { "lt-lgmesa-" }, Array.Empty<string>()),
            ("uw-log-mesapoint", "South Slope Spur",
                "Build a 1.1-mile spur across the creek below Hanna and up to a small landing under the south slope.",
                400, "uw-log-hanna", new[] { "S-lgh4-", "S-sd-lgh-point-" },
                new[] { "uw-lgh-point" }, new[] { "lt-lgpoint-" }, Array.Empty<string>()),
            ("uw-log-upmoraine", "Upper Moraine",
                "Continue the Moraine Spur straight on past its switchback, a little over half a mile to a small landing.",
                400, "uw-log-moraine", new[] { "S-lgm3-", "S-sd-lgm-upmor-" },
                new[] { "uw-lgm-upmor" }, new[] { "lt-lgupmor-" }, Array.Empty<string>()),
            ("uw-log-ridgeend", "Ridge End",
                "Continue the Ridge Switchback line for just under a mile, to a small landing at the end of the ridge.",
                400, "uw-log-ridge", new[] { "S-lgm4-", "S-sd-lgm-ridgend-" },
                new[] { "uw-lgm-ridgend" }, new[] { "lt-lgrend-" }, Array.Empty<string>()),
            // Punchlist 78 (author, 2026-12-17: "I'd like 2-3x as much logging track as there is now, with about 1.5x as many
            // camps total, spread out"): six landings a district, each at its line's end, the lines given flowing curves
            // (lore/logging/smooth.py). Two more low-yield spurs per district.
            ("uw-log-pinebench", "Pine Bench",
                "Continue the South Slope Spur 1.2 miles along the bench, to a small landing in the pines.",
                400, "uw-log-mesapoint", new[] { "S-lgh5-", "S-sd-lgh-pine-" },
                new[] { "uw-lgh-pine" }, new[] { "lt-lgpine-" }, Array.Empty<string>()),
            ("uw-log-wolfcreek", "Wolf Creek Spur",
                "Build a 1.3-mile spur off the Hanna Draw line, along the bench north of town to a small landing at Wolf Creek.",
                400, "uw-log-hanna", new[] { "S-lgh6-", "S-sd-lgh-wolf-" },
                new[] { "uw-lgh-wolf" }, new[] { "lt-lgwolf-" }, Array.Empty<string>()),
            ("uw-log-brownduck", "Brown Duck Spur",
                "Build a spur off the Moon Lake line above the sawmill, just under a mile north to a small landing in the timber.",
                400, "uw-log-moraine", new[] { "S-lgm5-", "S-sd-lgm-brownduck-" },
                new[] { "uw-lgm-brownduck" }, new[] { "lt-lgbduck-" }, Array.Empty<string>()),
            ("uw-log-yellowstone", "Yellowstone Spur",
                "Build a spur off the Moon Lake line above the sawmill, a little over half a mile across a draw to a small landing.",
                400, "uw-log-moraine", new[] { "S-lgm6-", "S-sd-lgm-yellowstone-" },
                new[] { "uw-lgm-yellowstone" }, new[] { "lt-lgyell-" }, Array.Empty<string>()),
        };

        // Logging spurs that leave the Moon Lake line past the mill (mu km 17.25 and 18.75; uw-moonlake's track starts at
        // MoonLakeFrom, 16.1), so they need that milestone too, or there is no track to build from (found 2026-12-28). They
        // still need the Moraine Spur: its -works feature turns on uw-lake-fork-woods, the area their landings are in.
        private static readonly string[] OffMoonLakeLine = { "uw-log-brownduck", "uw-log-yellowstone" };

        // Diesel stands as milestones (author, 2026-12-13), for the White Pass diesels or any 3 ft diesel. A
        // DeliveryMilestone, as the base game's engine service sites: the player delivers building supplies to the
        // stand's site (lore/engine-service.json: <stand>-site, an always-on ProgressionIndustryComponent on the service
        // track), and on completion a feature enables the stand (map object) and its fuel industry, which takes diesel
        // fuel bought at the Wellington interchange. Until then the industry is disabled and the stand hidden.
        private static readonly (string id, string industry, string mapObject, string title, string description, int cost)[] DieselStands =
        {
            ("uw-diesel-wellington", "uw-svc-wellington-diesel", "uw-svc-wellington-diesel", "Wellington Diesel Stand",
                "Build a fuel stand for diesel locomotives at the Wellington engine terminal.",
                500),
            ("uw-diesel-myton", "uw-svc-myton-diesel", "uw-svc-myton-diesel", "Myton Diesel Stand",
                "Build a fuel stand for diesel locomotives at the Myton engine terminal.",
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
                "Build a coal conveyor and a one-stall enginehouse at the Hanna sawmill, so engines can stay up the branch. The nearest coal is 47 miles away at Myton.",
                1000, "uw-log-hanna", new[] { "uw-svc-hanna-coal", "uw-svc-hanna-enginehouse" }),
            ("uw-engine-mountain-home", "mountain-home", "Mountain Home Engine Service",
                "Build a coal conveyor and a one-stall enginehouse at the Rhoades Lumber Co. sawmill, for the engines working the logging spurs.",
                1000, "uw-log-moraine", new[] { "uw-svc-mountain-home-coal", "uw-svc-mountain-home-enginehouse" }),
        };
        private const string DieselStandLoad = "rr/building-supplies";
        private const int DieselStandCars = 2;

        // Ewing Locomotive Works (author, 2026-12-29): putting the starting fleet in order should be the first big win and new
        // equipment the second, so nothing can be bought until Ewing's workshop is built. A DeliveryMilestone, so it needs no
        // work train (there's no power to spare for one early on). Four cars of building supplies, two at a time (the site's
        // span is 20 m, and the game counts every car that overlaps a span), 8 hours to unload a pair. Priced as the base
        // game's McClain engine shed, a little over the opening $2,000. The 3 ft main stops short at the site
        // (uw-ewing-works-site, lore/wellington/industries.json) until it completes; then the feature lays the rest of it and
        // the Rio Grande's spur, and shows the shops and the delivery point. Selling waits for it too (EquipmentRules.cs).
        internal const string EwingId = "uw-ewing-works";
        private const string EwingIndustry = "uw-ewing-works", EwingSite = "uw-ewing-works-site.site", EwingObject = "uw-ewing-works-shops";
        private const int EwingCars = 4, EwingCost = 2500;
        // Whole segments of lore/wellington/plan.py's tracks (tools/yard_to_map.py --renumber would change the ids).
        private static readonly HashSet<string> EwingTrack = new HashSet<string>
        {
            // the 3 ft main, from 142 m past its last switch (N-yd-we-46c2-0371) to its end in the shop
            "S-yd-we-ea39-0227", "S-yd-we-c5f9-0228", "S-yd-we-98f6-0229", "S-yd-we-ddba-0420", "S-yd-we-412b-0421", "S-yd-we-6311-0422",
            // the standard-gauge spur, from its switch on the Rio Grande siding (N-yd-we-aa37-0369) to its end in the shop
            "S-yd-we-5076-0406", "S-yd-we-d184-0407", "S-yd-we-f80f-0408", "S-yd-we-a054-0409", "S-yd-we-56c0-0410", "S-yd-we-3b9d-0411", "S-yd-we-8ed2-0412",
        };

        private static bool Active => Desert.Active && !ActiveMapDefinition.IsEditTarget;

        // ---- Track groups ----

        internal static void AddTrackGroups(GraphDTO graph)
        {
            var counts = LineGroups.Select(g => g.group).Concat(Sidings.Select(sd => "uw-sd-" + sd.name))
                .Concat(IndustrySpurs.Select(sp => sp.id)).Concat(LoggingSpurs.Select(l => l.id)).Append(EwingId).ToDictionary(g => g, g => 0);
            var sidingNames = new HashSet<string>(Sidings.Select(sd => sd.name));
            foreach (string g in counts.Keys.ToList())
                if (!graph.groups.ContainsKey(g))
                    graph.groups[g] = new GraphDTO.GroupInfo { enabled = false, available = false };
            foreach (var pair in graph.segments)
            {
                string id = pair.Key;
                if (!id.StartsWith("S-")) continue;
                if (EwingTrack.Contains(id))
                {
                    pair.Value.groupId = EwingId;
                    counts[EwingId]++;
                    continue;
                }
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
            if (counts[EwingId] != EwingTrack.Count)
                Loader.LogError($"Track group {EwingId}: {counts[EwingId]} of {EwingTrack.Count} segments in the map; was the Wellington yard renumbered?");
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
                var ewing = Feature(EwingId, "Ewing Locomotive Works", new[] { EwingId });
                ewing.includeIndustryIds = new[] { EwingIndustry };
                ewing.mapObjectsEnableOnUnlock = new[] { EwingObject };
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
                UwMapLabels.LinkFeatures();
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

        internal static MapFeature FindFeature(string id) =>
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

                // Ewing's workshop first: no new equipment until it's built.
                var ewing = DeliveryFor(go.transform, EwingId, "Ewing Locomotive Works",
                    "Samuel Ewing, a local engineer in Wellington, has offered to sell us narrow gauge equipment quickly, by converting standard gauge engines and cars to fit our rails. He needs us to build him a workshop before he can begin. The building site has room for two cars at a time. Once it's open, we can order new equipment and sell equipment we no longer need.",
                    EwingCost, EwingSite, "rr/building-supplies", EwingCars);
                var ewingFeature = FindFeature(EwingId);
                if (ewingFeature != null) ewing.enableFeaturesOnComplete.Add(ewingFeature);
                else Loader.LogError($"Milestone {EwingId}: feature not found");

                // The branches (lore/progression.md, "Starting state"): none at the start, each built in two
                // stages, the second only after the first. Priced like the base game (a flat $750-1,500 for 4-13 miles of
                // line): the real cost is the ties, rail and ballast the MoW crews use.
                var tab1 = TrackMilestone(go.transform, "uw-tabiona-1", "Myton - Theodore",
                    "Build 17 miles of track up the Duchesne River, from Myton through Bridgeland to the county seat at Theodore. Opens a depot, a freight house and Strawberry Mills.",
                    1000, "uw-tabiona-1", null);
                TrackMilestone(go.transform, "uw-tabiona-2", "Theodore - Hanna",
                    "Continue the branch 29 miles up the river to Tabiona and Hanna, with depots in both towns and a wye at Hanna. There's good timber in the hills beyond.",
                    1500, "uw-tabiona-2", tab1);
                var mh1 = TrackMilestone(go.transform, "uw-mtnhome-1", "Lake Fork Jct - Mountain Home",
                    "Build 26 miles of track from Lake Fork Jct through the homesteads at Upalco and Altamont to Mountain Home. Opens passenger service to all three towns.",
                    1000, "uw-mtnhome-1", null);
                var mh2 = TrackMilestone(go.transform, "uw-mtnhome-2", "Mountain Home - Lake Fork Mill",
                    "Continue the branch 10 miles from Mountain Home to the edge of the timber, where the Rhoades Lumber Co. has picked out a site for a sawmill.",
                    1500, "uw-mtnhome-2", mh1);
                var moonLake = TrackMilestone(go.transform, "uw-moonlake", "Moon Lake Resort",
                    "Build the last five miles up to Moon Lake, on a 4 percent grade, with a depot and a turntable at the end of the line. Opens a summer hotel and cabins on the lake shore.",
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
                    if (pre != null && OffMoonLakeLine.Contains(l.id))
                        AccessTools.Field(typeof(Milestone), "prerequisites").SetValue(m, new List<Milestone> { pre, moonLake });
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
                // Boxcars, as the General Transfer Dock loads building supplies into. Not empty: that means the load's own filter,
                // and rr/building-supplies has none, so the site took no cars and the milestone never ordered any (2026-12-29).
                carTypeFilter = new CarTypeFilter("XM*")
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
        private const string Boxcar40 = "dibujaron/xm-boxcar05-n3", Boxcar36 = "dibujaron/xm-sou-class-su-36ft-n3",
            StockCar = "dibujaron/sm-stockcar-36ft-n3"; // Kitbash 0.11.0: livestock only
        private const string Flatcar = "dibujaron/fm-flatcar03-n3", Hopper = "dibujaron/hm-hopper02-n3";
        // Two gondolas in the home fleet (author, 2026-12-17: "a couple of non-MoW specified gons to the starting fleet"), for
        // the tie camp's ties and the like: the same 35 ft car as the work train's since playthrough 4 (author, 2026-12-22:
        // "let's standardize on the 35ft model"; they were the G-50-9). The first four placed are the work train's.
        private const int WorkGondolas = 4, FreeGondolaBlock = 451;
        // Two tank cars for Corona's oil (author, 2026-12-22, playthrough 4: "probably two; one alone is odd"): the 8,000 gal
        // car, the older and lighter of Kitbash's two.
        private const string TankCar = "dibujaron/tm-tankcar02-n3";
        // Ore cars (author, 2026-12-14): Dyer is the road's reason to exist, so the first ore train can run on day one; the
        // rest are bought as the mine grows. Captive: WearFleet gives them auto destinations, empty to the Dyer bins and
        // loaded to the Wellington smelter, and so their first waybills (author, 2026-12-20, playthrough 1: "ore cars should
        // initially be waybilled for the smelter / mine").
        // Playthrough 1 (author, 2026-12-20: "Ore cars are too heavy and too big! Best solution: 35ft gondolas for early ore
        // cars"; a Gn-24 couldn't lift four loaded ore hoppers up the Grasshopper Flat reverse grade): was the 80-ton
        // hopper hma-hopper-u18-n3 (75,000 lb empty + 154,000 lb ore, 115 tons loaded). Now Kitbash's early ore car, the
        // 35 ft wooden gondola with a 20-ton ore rating (15,000 lb empty + 40,000 lb, 27.5 tons loaded; car type GBO).
        // Kitbash 0.8.0 (author, 2026-12-21) made it the "Drop-bottom Gondola, 35 ft", reweighted to the plain gondola's
        // gross: 40,000 lb empty + 78,500 lb, about 59 tons loaded. Same id.
        // Bought new for the mine's expansion (author's vibe, same day: "some equipment is here from the 'old days', but
        // some is newly bought for the mine's new expansion").
        private const string OreCar = "dibujaron/gb-gondola3-ore-n3";
        private const float OreCarLength = 10.7f;
        // A Gn-24's ore train over the loaded ruling grade, ~3.1% on the main (lore/progression.md): about 4.5 loads of 59 tons
        // at 5 mph, 4.3 in the starting condition, so four and a caboose (author, 2026-12-21: four-car trains, one Gn-24).
        // Was six of the 27.5-ton gondola.
        private const int OreTrainCars = 4;
        // The ore traffic's ends (industry.component ids, lore/dyer and lore/wellington industries.json).
        private const string DyerOreLoader = "uw-dyer-mine.ore", SmelterOre = "uw-wellington-smelter.ore";
        // Coaches for the An-17s' mixed and passenger trains (author, 2026-12-14): the short (42 ft, 12-window) Kitbash
        // Pullman. Kitbash has no 3 ft combine or baggage car yet.
        private const string Coach = "dibujaron/pb-pullman-lw-wood-19xx-n3";
        // Two cabooses at Myton (author, 2026-12-17: "a couple of cabooses at myton. They should look the same"), one order,
        // one paint: the Kitbash 3 ft version of the base game's late wooden caboose (author, later the same day: "late
        // wooden, not early wooden, my bad. painted brown"; was the early wooden). The 31 ft one since Kitbash 0.8.0
        // (2026-12-21), which gave it its own id; ne-caboose03-n3 went back to 34 ft so old saves keep their cuts.
        private const string Caboose = "dibujaron/ne-caboose03-31ft-n3";

        // Our own paint (author, 2026-12-14): uniform within a series, as a road's cars built at one time were. The 35 ft
        // boxcars and the flats are the first order (oxide red); the 36 ft boxcars a later one (tuscan); the hoppers and the
        // work gondolas, bought together for ore and ballast, a darker brown-red. The game would otherwise pick at random.
        // The ore gondolas are near black, so they aren't taken for the plain gondolas (author, 2026-12-28; they were the same
        // brown-red). The ore hoppers' own colours are HMA-only styles (car-styles pack), and the ore gondola is a GBO.
        private static readonly Dictionary<string, string> Paint = new Dictionary<string, string>
        {
            [Boxcar40] = "rr/style-oxide-red", [Flatcar] = "rr/style-oxide-red", [Boxcar36] = "rr/style-tuscan",
            [StockCar] = "rr/style-mineral-red",
            [Hopper] = "rr/style-oxide-brown-red", [Gondola] = "rr/style-oxide-brown-red", [OreCar] = "rr/style-near-black",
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
        /// The 2026-12-12 table. A lighter one (9 of 46 cars due, both Gn-24s good) was tried on 2026-12-20 after
        /// playthrough 1 and dropped the next day (author, 2026-12-21: "I like that many things require overhaul soon ...
        /// go back to what we had"; and since one Gn-24 takes the whole ore train to Wellington, only one is serviceable).
        /// </summary>
        private static readonly Dictionary<string, (float condition, float intervals)[]> Wear = new Dictionary<string, (float, float)[]>
        {
            ["Gn-24"] = new[] { (0.78f, 0.70f), (0.48f, 2.15f) }, // one kept up; one run hard and well overdue
            ["An-17"] = new[] { (0.86f, 1.05f), (0.58f, 1.50f) }, // the passenger engines: the good one just due
            ["Gn-16"] = new[] { (0.62f, 3.20f) },                 // the old Wellington switcher, long neglected
            ["Work coach"] = new[] { (0.55f, 1.20f) },
            ["Gondola"] = new[] { (0.70f, 0.90f), (0.52f, 1.40f), (0.45f, 2.30f), (0.64f, 1.10f), (0.74f, 0.80f), (0.60f, 1.30f) }, // four work, two free
            // In good order since playthrough 3 (2026-12-21): at 0.60 coach 21 used up a full oiling in about 185 km and
            // was under 50%, where hotboxes start, after about 92; a leg is 136. Overhaul intervals unchanged.
            ["Coach"] = new[] { (0.88f, 0.90f), (0.85f, 1.40f) },
            // Rolling stock that runs hard from the first day kept clear of the oil trap (playthrough 2, 2026-12-21: "caboose
            // got hotbox immediately; nothing should be unoiled!"). Every car starts fully oiled; Player.log shows the
            // caboose (then 0.72, a Coach row) ran 351 km to oil 0, and ore car 604 (then 0.49, a Freight row) burned 71% of
            // its oil in 85 km. Oil use per mile rises steeply as condition falls (Config.oilUsePerMileForCondition with
            // serviceDistanceConditionMultiplier): a car at 0.49 is below 50% oil, where hotboxes start, after about 40
            // miles; at 0.72 after about 80; at 0.85 or better after 95-100, which is one leg, Wellington - Myton or
            // Myton - Dyer, on one oiling. So the cabooses (kept up: the crews live in them) and the ore cars (bought new
            // for the mine's expansion) start in good order, and no freight car starts below 0.6 (60 miles). The
            // overhaul intervals, which make "many things require overhaul soon", are unchanged.
            ["Caboose"] = new[] { (0.88f, 0.45f), (0.85f, 0.60f) },
            ["Ore car"] = new[] { (0.93f, 0.15f), (0.91f, 0.20f), (0.92f, 0.10f), (0.90f, 0.25f) },
            ["Freight"] = new[] { (0.74f, 0.80f), (0.60f, 1.30f), (0.66f, 1.10f), (0.60f, 2.10f), (0.81f, 0.60f), (0.61f, 1.60f) },
        };

        private static readonly Dictionary<string, string> WearClass = new Dictionary<string, string>
        {
            [Gn24[0]] = "Gn-24", [Gn24[1]] = "Gn-24",
            [An17[0]] = "An-17", [An17[1]] = "An-17",
            [Gn16[0]] = "Gn-16", [Gn16[1]] = "Gn-16",
            [WorkCoach] = "Work coach",
            [Gondola] = "Gondola",
            [Coach] = "Coach", [Caboose] = "Caboose",
            [Boxcar40] = "Freight", [Boxcar36] = "Freight", [StockCar] = "Freight", [Flatcar] = "Freight", [Hopper] = "Freight", [OreCar] = "Ore car",
            [TankCar] = "Freight",
        };

        internal static void EnsureSetup() => EnsureSetup(true);

        /// <param name="fleet">false when a saved game looks the setup up (StateManager.GetSetupDescriptor, only for
        /// showTutorial): the setup's object must exist, or the game logs "Failed to find setup: ewh-steam", but nothing
        /// is placed, so it gets no placements (no track lookups).</param>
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
                // 10k, max 15k"), then $11,850 for a day. $2,000 since playthrough 2 (author, 2026-12-21: "Given the
                // possibility of loan, still too much starting cash. I should have to repair my existing equipment before
                // immediately buying the next upgrade. Start me with like, 2k"): enough for the first coal and parts and
                // the shop crews' wages, not for an engine; a new one means a loan.
                setup.initialMoney = 2000;
                setup.spawnPoint = spawn;
                setup.showTutorial = true;   // our tour, not the game's (Tutorial.cs)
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
                    // One Gn-24 in good order: it takes a four-car ore train over the loaded ruling grade, ~3.1% on the main
                    // (Grasshopper Flat regraded to 2.9% for loads, 2026-12-21), with room to spare (lore/progression.md). The second was made
                    // good on 2026-12-20 and sent back to the back shop the next day (author, 2026-12-21: "if one Gn-24 can do
                    // the whole job to Wellington, let's go back to only having one serviceable one").
                    Placement(go.transform, "S-yd-my-34ee-0359|a|1.0", new[] { Gn24[0] }, new[] { "S-yd-my-7a2b-0360" }, EngineLength),
                    // The worst-kept Gn-24 is in the back shop (66 m, stub).
                    Placement(go.transform, "S-yd-my-6f3b-0375|b|3.0", new[] { Gn24[0] }, BackShop, EngineLength),
                    // An-17 No. 4 on the ready track behind the Gn-24, 58-79 m from the yard switch, and the two coaches alone on
                    // the Myton station track at the depot, as in v1 (author, 2026-12-21, playthrough 3: "#4 should start on the
                    // ready track where it used to; only the pax cars should be at the depot as per v1"). The coaches stand on the
                    // platform (20 m along 0b25 to the end of e4b8). Listed before the other An-17 so it is No. 4 (RoadNumbers).
                    Placement(go.transform, "S-yd-my-7a2b-0360|a|19.3", new[] { An17[0] }, new[] { "S-yd-my-ba9c-0361" }, EngineLength),
                    Placement(go.transform, "S-yd-my-0b25-0261|a|25.0", new[] { Coach, Coach }, new[] { "S-yd-my-dfb1-0262" }, 2 * 16.5f),
                    // The other An-17 in Myton roundhouse stall 1, for the Myton - Vernal mixed.
                    Placement(go.transform, "S-yd-my-0238-0364|b|1.0", new[] { An17[0] }, Stall1, EngineLength),
                    // Myton MoW track 2 (95 m, stub): the work train.
                    Placement(go.transform, "S-yd-my-65f0-0392|b|2.0", new[] { WorkCoach, Gondola, Gondola, Gondola, Gondola }, MowTrack2, 14f + 4 * 13f),
                    // Wellington, enginehouse track 2 (156 m stub off the engine ladder since 2026-12-21; the engine service
                    // track was too short and fouled a switch): the Gn-16 nosing out of the enginehouse so a new player sees it
                    // (author, 2026-12-14): the cut runs from the marker toward the stub, 12-33 m; the doors are at 24 m, so the
                    // engine stands outside and the tender inside. Tender toward the bumper, facing out. (The last segment,
                    // 45.4 m since the engine ladder; was 127a-0383, 33.3 m: a marker past it would land on the next segment
                    // and the fit check would flip the cut.)
                    Placement(go.transform, "S-yd-we-2a87-0529|b|33.0", new[] { Gn16[0] }, new[] { "S-yd-we-2a87-0529" }, EngineLength),
                    // Wellington Yard 1 (301 m clear between its ladders): seven boxcars and two flats (the second, author 2026-12-17), mid-track (2026-12-14: from 2 m
                    // off the east ladder they fouled its switches), the cut's east end 73 m in. The cut trails west from the
                    // marker, so the first car listed is at the east (ladder) end: the three 35 ft boxcars billed to the dock
                    // for repair parts (FirstLoads) lead, so they can be pulled without digging (author, 2026-12-21,
                    // playthrough 2: the first loads were "in some cases buried").
                    Placement(go.transform, "S-yd-we-27d9-0290|b|30.0",
                        new[] { Boxcar40, Boxcar40, Boxcar40, Boxcar36, Boxcar40, Boxcar36, Boxcar36, Flatcar, Flatcar },
                        WellingtonYard1, 9 * 13f),
                    // Myton Yard 2 (358 m), mid-track (author, 2026-12-14: so the first train can leave Myton with cars): three
                    // boxcars and a flat, the cut's ends ~110 and ~155 m from the south ladder; and the two free gondolas (author,
                    // 2026-12-17), the nearest yard to the tie camp.
                    // Three more boxcars (author, 2026-12-30: "another spare 4-8 boxcars starting out"; three here, three at
                    // Wellington), and the cut starts a segment (45 m) further north for them: its ends 83 and 158 m from the ladders.
                    // Two of the three are stock cars (same day: "boxcars are boring ... diversify the starting kit"), as at Wellington.
                    Placement(go.transform, "S-yd-my-bd5e-0227|b|2.0", new[] { Boxcar40, Boxcar36, Boxcar40, Boxcar40, StockCar, StockCar, Flatcar, Gondola, Gondola }, MytonYard2, 9 * 13f),
                    // (The two coaches stood on the Myton station track until 2026-12-20; now at Wellington, above.)
                    // Myton Yard 4 (251 m, empty at the start), its middle segment (42 m): the two cabooses (author, 2026-12-17).
                    Placement(go.transform, "S-yd-my-9e0c-0243|b|8.0", new[] { Caboose, Caboose }, new[] { "S-yd-my-9e0c-0243" }, 2 * 10f),
                    // Two ore trains (author, 2026-12-16: one loading at Dyer while the other is on the road), of four ore
                    // gondolas each since 2026-12-21 (six lighter gondolas for a day, four hoppers before). Four in Myton
                    // Yard 3 (265 m clear), empty, for the first ore train; four on the mine's loading track at Dyer, loaded (author, 2026-12-17: "spotted
                    // on the loading track such that they're already loaded when I get there with the first empties train";
                    // WearFleet loads them). Dyer is a teleporting loader since 2026-12-20 (lore/dyer/industries.json; author,
                    // playthrough 1: "dyer initial ore cars not in the right place? Not under the loader", and he prefers it
                    // teleporting): empties are spotted under the concentrator's bins (143.5-176.5 m along the ore track) and
                    // loads come out on the loads span (35-138 m), the first at the switch end, the rest coupling on back to the
                    // bins. (Playthrough 3, 2026-12-21: the span ran the wrong way, so loads stacked from the bins outward and the
                    // third found its way blocked. Now as the base game's mines: from the far, switch end back toward the bins.)
                    // So the four loads stand where the loader would have put them, 36-79 m. The cut runs from the marker toward
                    // the switch (DyerLoads: the far end must land there, not toward the bins).
                    Placement(go.transform, "S-yd-my-55e1-0236|b|2.0", Enumerable.Repeat(OreCar, OreTrainCars).ToArray(), MytonYard3, OreTrainCars * OreCarLength),
                    Placement(go.transform, "S-yd-dy-d959-0033|a|18.5", Enumerable.Repeat(OreCar, OreTrainCars).ToArray(), DyerLoads, OreTrainCars * OreCarLength),
                    // Wellington Yard 2 (287 m): three hoppers and six more boxcars. The hoppers at the east (ladder) end,
                    // the first two billed empty to the coal dock (FirstLoads); they were behind the boxcars until 2026-12-21.
                    // Four more boxcars (2026-12-22, playthrough 4: author, "make sure we have enough cars"): at Tier 1 eight
                    // loaders on the line each keep one for the 3 to 7 days it takes to fill, and two start with repair
                    // parts, which left two of twelve for the five customers with a load coming in. The two tank cars last.
                    // Three more boxcars, 2026-12-30 (with three at Myton, above): shippers on a Tier 1 contract hold one for days.
                    // Two of the three are stock cars since the same evening: livestock is the commonest boxcar load on the line.
                    Placement(go.transform, "S-yd-we-e443-0298|b|40.0", new[] { Hopper, Hopper, Hopper, Boxcar40, Boxcar36, Boxcar40, Boxcar40, Boxcar40, Boxcar40, Boxcar40, StockCar, StockCar, TankCar, TankCar },
                        WellingtonYard2, 2 * 13f + 12 * 12f),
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
                // The copper mine's supply house starts full (author, 2026-12-21, playthrough 2: "!! Production stopped:
                // mining supplies immediately for copper mine"). Its formula (lore/dyer/industries.json) burns mining
                // supplies only while it makes ore, about 3,000 lb a car of ore, and stops the moment its storage is empty,
                // which at the start it was. 80,000 lb (the supply unloader's maxStorage, a boxcar) is about 26 cars of
                // ore, a week of the first contract, so the first boxcar of supplies has time to come up from Wellington.
                if (Model.Ops.Definition.CarLoadLibrary.TryGetLoad(MiningSupplies, out var supplies) && supplies.NominalQuantityPerCarLoad > 0)
                    setup.initialIndustryStorage = setup.initialIndustryStorage.Append(new SetupDescriptor.InitialIndustryStorage
                    {
                        componentId = DyerSupplies, loadId = MiningSupplies,
                        carLoads = (float)Math.Round(DyerSuppliesLb / supplies.NominalQuantityPerCarLoad, 3),
                    }).ToArray();
                else Loader.LogError($"Setup: no {MiningSupplies} load; the Dyer mine starts without supplies");
                // Some shippers have freight waiting (ShipperStock). A shipper without a contract makes nothing but keeps what
                // it has, so the stock is there whenever the player signs it.
                foreach (var (component, loadId, pounds) in ShipperStock)
                {
                    if (Model.Ops.Definition.CarLoadLibrary.TryGetLoad(loadId, out var stock) && stock.NominalQuantityPerCarLoad > 0)
                        setup.initialIndustryStorage = setup.initialIndustryStorage.Append(new SetupDescriptor.InitialIndustryStorage
                        {
                            componentId = component, loadId = loadId,
                            carLoads = (float)Math.Round(pounds * (0.9 + 0.2 * rng.NextDouble()) / stock.NominalQuantityPerCarLoad, 3),
                        }).ToArray();
                    else Loader.LogError($"Setup: no {loadId} load; {component} starts empty");
                }
                Loader.Log("Setup: starting stock " + string.Join(", ", setup.initialIndustryStorage.Select(s => $"{s.componentId} {s.loadId} {s.carLoads:0.00}")));
                Loader.Log($"Setup {SetupId} added: {setup.placements.Length} cut(s), ${setup.initialMoney}");
            }
            catch (Exception ex) { Loader.LogError($"Adding the setup failed: {ex}"); }
        }

        // The coaling towers open from the start (Hanna's and Mountain Home's are milestones), and their storage. Only
        // Wellington and Myton keep towers (author, 2026-12-20, playthrough 1: "We really only need Welli and Myton for
        // coal"); Vernal's went then, Dutch's earlier (punchlist 110).
        private const string MytonCoal = "uw-svc-myton-engine.myton-coal", WellingtonCoal = "uw-svc-wellington-engine.wellington-coal";
        private static readonly (string component, float maxLb)[] CoalTowers =
        {
            (WellingtonCoal, 300000f), (MytonCoal, 300000f),
        };
        // The Dyer mine's supply house (its "sup" unloader shares storage with the formula), filled to its maxStorage.
        private const string DyerSupplies = "uw-dyer-mine.sup", MiningSupplies = "rr/mining-supplies";
        private const float DyerSuppliesLb = 80000f;
        // Shippers with freight on hand in a new game (author, 2026-12-30: at Tier 1 a shipper takes about six days to fill a
        // boxcar, so the first days were all empties, for little pay: "Starting some shippers with goods to ship is good").
        // Pounds, give or take 10%: about a boxcar each, and two cars of ties, which take a flat or a gondola (those had no
        // work at the start). Only some of the shippers open from the start, so their loads don't all come due at once.
        private static readonly (string component, string load, float pounds)[] ShipperStock =
        {
            ("uw-myton-mill.grain", "rr/grain", 90000f),
            ("uw-minnie-maud-pens.livestock", "dibujaron/uw-livestock", 90000f),
            ("uw-gilsonite-mine.gilsonite", "dibujaron/uw-gilsonite", 90000f),
            ("uw-roosevelt-wool.wool", "dibujaron/uw-wool", 90000f),
            ("uw-grasshopper-tiecamp.ties", "rr/ties", 200000f),
        };
        // Repair parts (author, 2026-12-20, playthrough 1: "two boxcars waybilled repair parts to myton, and one to wellington
        // repair track"; Myton only since playthrough 3): the parts unloader of Myton Shops (lore/myton/industries.json).
        private const string MytonParts = "uw-myton-shops.parts";
        private static readonly (string load, float carLoads)[] MowStock =
        {
            ("rr/ballast", 6f), ("rr/ties", 3f), ("rr/rails", 2f), ("rr/concrete", 1f), ("rr/explosives", 0.5f), ("rr/bridge-parts-wood", 1f),
        };
        // Where a cut's far end may land (segment ids): the whole track for stubs, one segment to pin a span.
        private const float EngineLength = 21f; // engine and tender, with slack
        private static readonly string[] BackShop = { "S-yd-my-4abc-0374", "S-yd-my-6f3b-0375" };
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
        // Freight by type, numbered in placement order per identifier: 35 ft boxcars 101-, 36 ft boxcars 151-, stock cars 201-, flats 301-,
        // coal hoppers 501-, ore cars 601-, tank cars 701-. The gondolas: 401-404 the work train's, 451- the free ones.
        private static readonly Dictionary<string, int> FreightBlock = new Dictionary<string, int>
        {
            [Boxcar40] = 101, [Boxcar36] = 151, [StockCar] = 201, [Flatcar] = 301, [Hopper] = 501, [OreCar] = 601, [TankCar] = 701,
        };

        // First loads (author, 2026-12-20, playthrough 1: "to help the player out, might want to start one hopper waybilled
        // for myton coal, one for wellington coal, two boxcars waybilled repair parts to myton, and one to wellington repair
        // track"): by identifier and placement index, the load, the seller that fills it at the Wellington docks (an
        // IndustrySeller on the interchange's industry, lore/wellington/industries.json) and where it goes once full.
        // Since playthrough 2 (author, 2026-12-21: "I meant for some cars to start out waybilled but empty (waybilled to be
        // loaded). they started full instead ... too much starting cash, if they start loaded") each starts EMPTY at the
        // ladder end of its Wellington yard track, billed to its seller; the player spots it at the dock, pays for the
        // load as it fills (Narrow Gauge: sellers charge before loading).
        // Since playthrough 3 (author, 2026-12-21): one coal car and one parts car, both for Myton ("right now it's a lot of
        // forced-choice on the player"), and set as the game's own auto destinations, empty to the seller and loaded to
        // Myton, so they show on the car and the player can change or clear them ("the automatic waybills weren't set on the
        // cars! So I can't unset it"; the onward half was a hidden car property, FirstOrders.cs, now gone).
        private static readonly (string car, int index, string load, string seller, string destination)[] FirstLoads =
        {
            (Hopper, 0, "rr/coal", CoalSeller, MytonCoal),                 // Wellington Yard 2, east end
            (Boxcar40, 0, "rr/repair-parts", PartsSeller, MytonParts),     // Wellington Yard 1, east end
        };
        // Carbon County Fuel Co. at the bulk transload, Baldwin Locomotive Works at the general dock.
        private const string CoalSeller = "uw-wellington-interchange.coal", PartsSeller = "uw-wellington-interchange.repair-parts";
        private const int FirstLoadGraceDays = 3;

        // The work train starts part loaded (author, 2026-12-14), one row per gondola in placement order: load, share full.
        private static readonly (string load, float share)[] WorkLoads =
        {
            (null, 0f), ("rr/ballast", 0.55f), ("rr/rails", 0.40f), ("rr/ties", 0.65f),
        };

        /// <summary>
        /// The ore cars' auto destinations (empty to the Dyer bins, loaded to the smelter), which also waybill each car for
        /// where it is going (CarOpsExtensions.SetAutoDestinationAndWaybill); then the first coal and repair-parts orders,
        /// empty, by auto destinations to the sellers that fill them and on to Myton (FirstLoads).
        /// </summary>
        private static void WaybillFirstLoads(List<Car> oreCars, List<(Car car, string load, string seller, string destination)> firstLoads)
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
            foreach (var (car, loadId, seller, destination) in firstLoads)
            {
                var at = Resolve(seller);
                var to = Resolve(destination);
                if (at == null || to == null) continue;
                if (!ops.CanWaybillTo(car, at.Value)) { Loader.LogError($"Setup: {car.DisplayName} ({car.CarType}) can't be billed to {seller}"); continue; }
                // the Load one first: setting the Empty one then bills the (empty) car to its seller
                if (!car.SetAutoDestinationAndWaybill(AutoDestinationType.Load, to, null, ops) ||
                    !car.SetAutoDestinationAndWaybill(AutoDestinationType.Empty, at, null, ops))
                { Loader.LogError($"Setup: {car.DisplayName}: auto destinations {seller} / {destination} refused"); continue; }
                other++;
            }
            Loader.Log($"Setup: {ore} of {oreCars.Count} ore car(s) waybilled ({DyerOreLoader} empty, {SmelterOre} loaded); {other} of {firstLoads.Count} first order(s) billed empty to their sellers");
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
            var firstLoads = new List<(Car car, string load, string seller, string destination)>();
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
                    if (first.car == id && first.index == i) firstLoads.Add((car, first.load, first.seller, first.destination));
                if (Paint.TryGetValue(id, out string paint)) SetPaint(car, paint);
                if (id == Gondola && i >= WorkGondolas) numbering.Add((car, (FreeGondolaBlock + i - WorkGondolas).ToString()));
                if (id == Gondola && i < WorkGondolas) car.KeyValueObject["ng.hold"] = Value.Bool(true); // work train: no home-fleet orders (Narrow Gauge HomeFleet.KeyHold)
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
                SceneryCars.Place();
                UI.Tutorial.TutorialManager.Shared.Show();   // the tour, now that its cars exist (Tutorial.cs)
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
