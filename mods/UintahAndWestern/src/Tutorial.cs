using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Cameras;
using Game.Scripting;
using Game.Scripting.Interactive;
using Game.State;
using HarmonyLib;
using KeyValue.Runtime;
using Model;
using Model.Ops;
using Relay.Native;
using Relay.StandardLibrary;
using UI.Tutorial;
using UnityEngine;
using RelayValue = Relay.Value;

namespace UintahAndWestern
{
    /// <summary>
    /// A short tour of the railroad in the game's own tutorial window (author, 2026-12-28; punchlist 21): Myton and the
    /// starting equipment, Dyer, Vernal, Wellington and the home fleet, and three first jobs.
    ///
    /// The game's tutorial is a Relay script book in StreamingAssets/Tutorial, always opened from there
    /// (TutorialManager.Show). On U&amp;W, Show opens Tutorial/uw_tour.rl from this mod's folder instead. The book uses the
    /// game's own framework modules (book, bookrunner, pagecontext), found by adding the game's folder to the search path,
    /// so none of the game's files are copied here. The scripts can't aim the overhead camera or find out about signed
    /// contracts, so they also get a small native module, "uw".
    ///
    /// The Tutorial button shows because our setup has showTutorial. The tour opens by itself in a new game, once the
    /// fleet is placed (CompanySetupPatch), and on loading a game that has it part done. A game started before the tour
    /// existed only gets the button.
    /// </summary>
    internal static class UwTutorial
    {
        private const string Book = "uw_tour";
        private const string Smelter = "uw-wellington-smelter";
        private static readonly FieldInfo Props = AccessTools.Field(typeof(TutorialManager), "_keyValueObject");
        private static readonly FieldInfo Window = AccessTools.Field(typeof(TutorialManager), "_window");
        private static readonly FieldInfo Scripts = AccessTools.Field(typeof(RelayBookRunner), "_scriptManager");
        private static readonly FieldInfo BasePath = AccessTools.Field(typeof(RelayBookRunner), "_basePath");

        internal static bool Active => Desert.Active;

        private static string Folder => Path.Combine(Loader.Context.ModDirectory, "Tutorial");

        internal static bool Started(TutorialManager manager) => !((IKeyValueObject)Props.GetValue(manager))["chapter_id"].IsNull;

        internal static void Show(TutorialManager manager)
        {
            var props = (KeyValueObject)Props.GetValue(manager);
            InteractiveBookWindow window = InteractiveBookWindow.Shared;
            if (!window.IsShown)
            {
                props["complete"] = Value.Null();   // reopened after finishing: the window closes when this is set again
                window.OnPlayerClosed = () => props["closed"] = Value.Bool(true);
                window.Show(Folder, Book, props);
            }
            Window.SetValue(manager, window);
            props["closed"] = Value.Null();
        }

        /// <summary>Our book's script manager: our folder first, then the game's tutorial folder for its framework.</summary>
        internal static void PrepareScripts(RelayBookRunner runner)
        {
            if (Scripts.GetValue(runner) != null || (string)BasePath.GetValue(runner) != Folder) return;
            string game = Path.Combine(Application.streamingAssetsPath, "Tutorial");
            Scripts.SetValue(runner, new RelayScriptManager(new[] { Folder, game }, null, new[] { Module() }));
        }

        private static NativeModule Module() => new NativeModule("uw")
            // carPosition(roadNumber): the middle of one of our cars in game coordinates, or null
            .DefineFunction("carPosition", 1, args =>
            {
                Car car = CarNumbered(args[0].AsString());
                return car == null ? RelayValue.Null() : Vector3Module.CreateVector3Instance(car.GetCenterPosition());
            })
            // show(x, y, z, distance, tilt, heading): the overhead camera, aimed at a place
            .DefineFunction("show", 6, args =>
            {
                float[] a = args.Select(v => v.AsFloat()).ToArray();
                LookAt(new Vector3(a[0], a[1], a[2]), a[3], a[4], a[5]);
                return RelayValue.Null();
            })
            // contracts(): customers signed, now or from midnight, besides the smelter we start with
            .DefineFunction("contracts", 0, args => RelayValue.Integer(OpsController.Shared.AllIndustries.Count(i =>
                i.usesContract && i.identifier != Smelter && ((i.NextContract ?? i.Contract)?.Tier ?? 0) > 0)));

        private static Car CarNumbered(string number) => TrainController.Shared.Cars.FirstOrDefault(c =>
            c.IsOwnedByPlayer && !c.IsInBardo && c.Ident.RoadNumber == number);

        private static void LookAt(Vector3 place, float distance, float tilt, float heading)
        {
            CameraSelector selector = CameraSelector.shared;
            // Distance and tilt first: the jump keeps both, and only sets the place and heading once the ground has loaded.
            selector.strategyCamera.Restore(new StrategyCameraState(place, null, distance, tilt, heading));
            selector.JumpToPoint(place, Quaternion.Euler(0f, heading, 0f), CameraSelector.CameraIdentifier.Strategy);
        }
    }

    [HarmonyPatch(typeof(TutorialManager), nameof(TutorialManager.Show))]
    internal static class TutorialShowPatch
    {
        private static bool Prefix(TutorialManager __instance)
        {
            if (!UwTutorial.Active) return true;
            try { UwTutorial.Show(__instance); }
            catch (Exception ex) { Loader.LogError($"Opening the tour failed: {ex}"); }
            return false;   // never the game's own book: it is written for East Whittier
        }
    }

    [HarmonyPatch(typeof(TutorialManager), nameof(TutorialManager.ShowIfAppropriateForLaunch))]
    internal static class TutorialLaunchPatch
    {
        private static bool Prefix(TutorialManager __instance) => !UwTutorial.Active || UwTutorial.Started(__instance);
    }

    [HarmonyPatch(typeof(RelayBookRunner), "PrepareScriptManagerIfNeeded")]
    internal static class TutorialScriptsPatch
    {
        private static void Prefix(RelayBookRunner __instance)
        {
            try { if (UwTutorial.Active) UwTutorial.PrepareScripts(__instance); }
            catch (Exception ex) { Loader.LogError($"Preparing the tour's scripts failed: {ex}"); }
        }
    }
}
