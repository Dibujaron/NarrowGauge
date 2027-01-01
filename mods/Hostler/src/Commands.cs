using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using Cameras;
using Game.Save;
using Game.State;
using Helpers;
using Model;
using Track;
using UI.Console;
using UI.Menu;
using UnityEngine;

namespace Hostler
{
    /// <summary>
    /// The endpoints. Each is a coroutine on the main thread: it may yield (frames, seconds, or another
    /// IEnumerator, which runs nested) and must set <see cref="Request.Result"/> before it ends.
    /// Positions on the wire are game coordinates (what /location and saves use), not Unity world
    /// coordinates, which shift with the floating origin.
    /// </summary>
    internal sealed class Commands
    {
        private static readonly string DefaultDir = Path.Combine(Path.GetTempPath(), "hostler");

        /// <summary>Named views around a car: azimuth from the car's front (deg, + toward its right), elevation (deg).</summary>
        private static readonly Dictionary<string, (float az, float el)> Views = new Dictionary<string, (float, float)>
        {
            ["front"] = (0, 4), ["front34"] = (35, 12), ["right"] = (90, 3), ["rear34"] = (145, 12),
            ["rear"] = (180, 4), ["rear34l"] = (215, 12), ["left"] = (270, 3), ["front34l"] = (325, 12),
            ["top"] = (90, 75), ["low"] = (60, -2),
        };

        private const string DefaultViews = "front34,right,rear34,left,top";

        private readonly MonoBehaviour _host;
        private readonly Dictionary<string, Func<Request, IEnumerator>> _routes;

        public Commands(MonoBehaviour host)
        {
            _host = host;
            _routes = new Dictionary<string, Func<Request, IEnumerator>>
            {
                ["/"] = Help,
                ["/help"] = Help,
                ["/status"] = Status,
                ["/saves"] = Saves,
                ["/load"] = Load,
                ["/new"] = New,
                ["/console"] = Console,
                ["/ui"] = Ui,
                ["/click"] = Click,
                ["/open"] = Open,
                ["/close"] = Close,
                ["/spawn"] = Spawn,
                ["/light"] = Light,
                ["/place"] = PlaceCars,
                ["/cuttrees"] = CutTrees,
                ["/defs"] = Defs,
                ["/cars"] = Cars,
                ["/car"] = CarDetail,
                ["/camera"] = Camera,
                ["/screenshot"] = Screenshot,
                ["/shoot"] = Shoot,
                ["/quit"] = Quit,
            };
        }

        public IEnumerator Dispatch(Request r)
        {
            if (_routes.TryGetValue(r.Path, out var route)) return route(r);
            r.Fail(404, $"Unknown endpoint {r.Path}; GET /help lists them");
            return null;
        }

        private IEnumerator Help(Request r)
        {
            r.Result = new
            {
                hostler = typeof(Commands).Assembly.GetName().Version.ToString(),
                endpoints = new Dictionary<string, string>
                {
                    ["/status"] = "Game version, session state, camera pose, log path.",
                    ["/saves"] = "Railroads and their saves.",
                    ["/load?railroad=&save=&wait=1&mods=keep"] = "Load a save (save defaults to the primary) and answer once the session is ready. Mod dialogs: keep = installed versions + current mods, save = the save's mods, ask = leave them to /click.",
                    ["/ui"] = "Visible buttons and texts (open dialogs).",
                    ["/click?label="] = "Click the visible button with this label.",
                    ["/close?window=TITLE | all=1"] = "Close an open game window (Lost & Found, ...).",
                    ["/spawn?def=ID[,ID...]&near=CARID | at=x,y,z | loc=LOCATION&flip=0&num=NUMBER[,NUMBER...]"] = "Place a cut by definition ids (locos get their default tender) on free track near a car, near a point, or at a location.",
                    ["/place?cars=ID[,ID...]&loc=LOCATION"] = "Move cars already on the railroad there as one cut, front to rear, keeping numbers, paint, wear and loads. ID can be a name (UW 601); -ID turns a car round.",
                    ["/cuttrees?at=x,z,radius[;x,z,radius...]"] = "Hide the trees in these circles (game coordinates) until the railroad is loaded again. Never saved. clear=1 brings them back.",
                    ["/console?cmd=/time 12"] = "Run a console command (or POST the line as the body); returns its output.",
                    ["/cars?q=&limit=50"] = "Cars on the railroad; q matches id, name or definition id.",
                    ["/car?id="] = "One car: position, length, renderers and materials.",
                    ["/camera?car=&view=front34 | az=&el=&dist=&height=&fov= | pos=x,y,z&look=x,y,z"] = "Put the fly camera somewhere.",
                    ["/screenshot?path=&ui=0&settle=1&scale=1&fill=0"] = "Save a PNG of the screen (UI hidden unless ui=1). fill=0.5 adds a shadowless light from the camera for the shot only.",
                    ["/defs?q=&limit=200"] = "Car definition ids (for /spawn); q matches the id or car type.",
                    ["/light?time=12:00&weather=NAME"] = "Set the time of day and fix the weather; no arguments lists the weathers.",
                    ["/shoot?car=&views=" + DefaultViews + "&dir=&side=sun"] = "Camera + screenshot for each view of one car. Views: " + string.Join(",", Views.Keys),
                    ["/quit"] = "Quit the game.",
                },
            };
            yield break;
        }

        // ---- state ---------------------------------------------------------------------------------

        private static bool InGame => StateManager.Shared != null && StateManager.Shared.IsSessionReady;

        private IEnumerator Status(Request r)
        {
            UnityEngine.Camera cam = UnityEngine.Camera.main;
            r.Result = new
            {
                gameVersion = Application.version,
                inGame = InGame,
                session = SafeGet(() => HTTP.GameSession.Current.ToPayload()),
                camera = cam == null ? null : (object)new
                {
                    position = Vec(cam.transform.position.WorldToGame()),
                    rotation = Vec(cam.transform.rotation.eulerAngles),
                    fov = cam.fieldOfView,
                    mode = CameraSelector.shared != null ? CameraSelector.shared.CurrentCameraIdentifier.ToString() : null,
                },
                screen = new { width = Screen.width, height = Screen.height },
                log = Application.consoleLogPath,
                frame = Time.frameCount,
            };
            yield break;
        }

        private IEnumerator Saves(Request r)
        {
            var store = new SaveStore(SaveStore.DefaultSavesRoot);
            r.Result = store.EnumerateRailroads().Select(a => new
            {
                railroad = SaveStore.RailroadNameFor(a.RailroadPath),
                saves = a.EnumerateSaves().Select(s => new
                {
                    slug = s.Slug, name = s.DisplayName, savedAt = s.SavedAt, kind = s.Kind.ToString(),
                }).ToList(),
            }).ToList();
            yield break;
        }

        /// <summary>
        /// Starts a new Company game, as the New Game screen does, from the main menu. The save gets a new file name if
        /// the railroad's is taken (SaveStore.CreateSave), so no existing railroad is touched.
        /// </summary>
        private IEnumerator New(Request r)
        {
            string map = r.Get("map"), name = r.Get("name", "Hostler Test");
            if (map == null) { r.Fail(400, "map= is required (a map definition's identifier)"); yield break; }
            var menu = UnityEngine.Object.FindAnyObjectByType<MenuManager>();
            if (InGame || menu == null) { r.Fail(409, "Only from the main menu"); yield break; }
            var setup = new NewGameSetup(name, r.Get("mark", "HST"), GameMode.Company, map, "ewh", "ewh-steam",
                Model.Database.AssetPackManager.Shared.GetLoadedModConfig());
            string path = new SaveStore(SaveStore.DefaultSavesRoot).CreateSave(name);
            typeof(MenuManager).GetMethod("StartGameSinglePlayer", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public)
                .Invoke(menu, new object[] { new GameSetup(path, setup) });
            float start = Time.realtimeSinceStartup;
            while (!InGame)
            {
                if (Time.realtimeSinceStartup - start > 600) { r.Fail(504, "The new game did not start in 10 minutes"); yield break; }
                yield return new WaitForSecondsRealtime(0.5f);
            }
            yield return new WaitForSecondsRealtime(r.GetFloat("settle", 3));
            r.Result = new { path, windows = WindowTitles(), seconds = Time.realtimeSinceStartup - start };
        }

        private IEnumerator Load(Request r)
        {
            string railroad = r.Get("railroad");
            if (railroad == null) { r.Fail(400, "railroad= is required (see /saves)"); yield break; }
            var store = new SaveStore(SaveStore.DefaultSavesRoot);
            if (!store.TryFindSave(railroad, r.Get("save"), out string path, out string slug, out string error))
            {
                r.Fail(404, error);
                yield break;
            }
            GlobalGameManager manager = Resources.FindObjectsOfTypeAll<GlobalGameManager>().FirstOrDefault();
            if (manager == null) { r.Fail(500, "GlobalGameManager not found"); yield break; }
            bool wasInGame = InGame;
            var refusal = manager.TryLoadSave(path, slug);
            if (refusal != GlobalGameManager.LoadSaveRefusal.None)
            {
                r.Fail(409, $"The game refused to load: {refusal}");
                yield break;
            }
            if (!r.GetBool("wait", true))
            {
                r.Result = new { railroad, save = slug, loading = true };
                yield break;
            }
            // The mod dialogs a save load can raise, answered as a modder iterating on mods would:
            // mods=keep (default) takes the installed versions and keeps the current mod set,
            // mods=save takes the save's mod set, mods=ask leaves every dialog to /click.
            string mods = r.Get("mods", "keep").ToLowerInvariant();
            Func<string, bool> answer = mods == "ask" ? (Func<string, bool>)(_ => false) : label =>
                UiButtons.Is(label, "Use Installed Versions")
                || (label.StartsWith("Use ", StringComparison.OrdinalIgnoreCase) && label.Length > 4 && char.IsDigit(label[4]))
                || UiButtons.Is(label, mods == "save" ? "Use This Save's Mods" : "Keep My Current Mods");
            var answered = new List<string>();
            float start = Time.realtimeSinceStartup;
            float dialogSince = -1;
            // Over a running game the old session first has to go away.
            while (wasInGame && InGame && Time.realtimeSinceStartup - start < 60) yield return null;
            while (!InGame)
            {
                if (Time.realtimeSinceStartup - start > 600) { r.Fail(504, "The save did not finish loading in 10 minutes"); yield break; }
                string clicked = UiButtons.Click(answer);
                if (clicked != null)
                {
                    answered.Add(clicked);
                    dialogSince = -1;
                }
                else if (UiButtons.Visible().Any(b => UiButtons.Is(b.label, "Cancel")))
                {
                    // A dialog this load can't answer: hand it back rather than wait out the timeout.
                    if (dialogSince < 0) dialogSince = Time.realtimeSinceStartup;
                    else if (Time.realtimeSinceStartup - dialogSince > 3)
                    {
                        r.Status = 409;
                        r.Result = new { error = "A dialog needs an answer: /click?label=...", answered, ui = UiSnapshot() };
                        yield break;
                    }
                }
                yield return new WaitForSecondsRealtime(0.5f);
            }
            yield return new WaitForSecondsRealtime(r.GetFloat("settle", 3));
            r.Result = new { railroad, save = slug, loaded = true, answered, windows = WindowTitles(), seconds = Time.realtimeSinceStartup - start };
        }

        // ---- UI ------------------------------------------------------------------------------------

        private static object UiSnapshot() => UiButtons.Snapshot();

        /// <summary>Titles of the open windows, so a shot with the UI hidden can't hide one.</summary>
        private static List<string> WindowTitles() => UiButtons.OpenWindows().Select(UiButtons.Title).ToList();

        private IEnumerator Close(Request r)
        {
            string wanted = r.Get("window");
            bool all = r.GetBool("all", false);
            if (wanted == null && !all) { r.Fail(400, "window=TITLE or all=1 is required (see /ui)"); yield break; }
            var closed = new List<string>();
            foreach (var w in UiButtons.OpenWindows())
            {
                string title = UiButtons.Title(w);
                if (!all && !UiButtons.Is(title, wanted)) continue;
                w.CloseWindow();
                closed.Add(title);
            }
            if (closed.Count == 0) { r.Status = 404; r.Result = new { error = $"No open window '{wanted}'", ui = UiSnapshot() }; yield break; }
            yield return null;
            r.Result = new { closed, ui = UiSnapshot() };
        }

        private IEnumerator Ui(Request r)
        {
            r.Result = UiSnapshot();
            yield break;
        }

        /// <summary>Follows one of the game's console links, e.g. industry:ID, which opens that industry's panel.</summary>
        private IEnumerator Open(Request r)
        {
            if (!RequireGame(r)) yield break;
            string link = r.Get("link");
            if (link == null) { r.Fail(400, "link= is required, e.g. industry:ID"); yield break; }
            LinkDispatcher.Open(link);
            yield return null;
            yield return null;
            r.Result = new { opened = link, ui = UiSnapshot() };
        }

        private IEnumerator Click(Request r)
        {
            string wanted = r.Get("label");
            if (wanted == null) { r.Fail(400, "label= is required (see /ui)"); yield break; }
            string clicked = UiButtons.Click(label => UiButtons.Is(label, wanted));
            if (clicked == null) { r.Status = 404; r.Result = new { error = $"No visible button '{wanted}'", ui = UiSnapshot() }; yield break; }
            yield return null;
            yield return null;
            r.Result = new { clicked, ui = UiSnapshot() };
        }

        private IEnumerator Defs(Request r)
        {
            if (!RequireGame(r)) yield break;
            string q = r.Get("q");
            r.Result = TrainController.Shared.ContentLibrary.AllCarDefinitionInfos
                .Select(d => new { id = d.Identifier, carType = SafeGet(() => d.Definition.CarType.ToString()), placer = SafeGet(() => d.Definition.VisibleInPlacer) })
                .Where(d => q == null || Contains(d.id, q) || Contains(d.carType, q))
                .OrderBy(d => d.id)
                .Take((int)r.GetFloat("limit", 200))
                .ToList();
        }

        private IEnumerator Light(Request r)
        {
            if (!RequireGame(r)) yield break;
            ConsoleCommandHandler handler = UnityEngine.Object.FindAnyObjectByType<ConsoleCommandHandler>();
            if (handler == null) { r.Fail(409, "No console"); yield break; }
            var said = new List<string>();
            if (r.Get("time") != null) said.Add(handler.RunCommand($"/time {r.Get("time")}"));
            if (r.Get("weather") != null) said.Add(handler.RunCommand($"/weather force {r.Get("weather")}"));
            for (int i = 0; i < 5; i++) yield return null;
            r.Result = new
            {
                time = handler.RunCommand("/time"),
                weathers = handler.RunCommand("/weather force"),
                output = said.Where(s => !string.IsNullOrEmpty(s)).ToList(),
            };
        }

        private IEnumerator Console(Request r)
        {
            string line = (r.Get("cmd") ?? r.Body ?? "").Trim();
            if (line.Length == 0) { r.Fail(400, "cmd= or a body is required"); yield break; }
            if (!line.StartsWith("/")) line = "/" + line;
            ConsoleCommandHandler handler = UnityEngine.Object.FindAnyObjectByType<ConsoleCommandHandler>();
            if (handler == null) { r.Fail(409, "No console (not in a game?)"); yield break; }
            r.Result = new { command = line, output = handler.RunCommand(line) };
        }

        // ---- cars ----------------------------------------------------------------------------------

        private IEnumerator Cars(Request r)
        {
            if (!RequireGame(r)) yield break;
            string q = r.Get("q");
            int limit = (int)r.GetFloat("limit", 200);
            IEnumerable<Car> cars = TrainController.Shared.CarsOnRailroad;
            if (q != null)
                cars = cars.Where(c => Contains(c.id, q) || Contains(c.DisplayName, q) || Contains(DefinitionId(c), q));
            r.Result = cars.Take(limit).Select(Summary).ToList();
        }

        private IEnumerator CarDetail(Request r)
        {
            if (!RequireGame(r)) yield break;
            Car car = FindCar(r, r.Get("id") ?? r.Get("car"));
            if (car == null) yield break;
            int limit = (int)r.GetFloat("limit", 300);
            // Renderer centres are given in the body's frame (metres from the car's centre); the car's own
            // transform isn't at the car. The model is only loaded near the camera: visible=false means
            // the list may be empty or stale, so /camera to the car first.
            Transform root = car.transform;
            Transform frame = car.BodyTransform != null ? car.BodyTransform : root;
            var renderers = root.GetComponentsInChildren<Renderer>(true).Take(limit).Select(rend => new
            {
                path = PathUnder(rend.transform, root),
                enabled = rend.enabled && rend.gameObject.activeInHierarchy,
                mesh = (rend as MeshRenderer)?.GetComponent<MeshFilter>()?.sharedMesh?.name
                       ?? (rend as SkinnedMeshRenderer)?.sharedMesh?.name,
                materials = rend.sharedMaterials.Select(m => m == null ? null : $"{m.name} ({m.shader?.name})").ToList(),
                center = Vec(frame.InverseTransformPoint(rend.bounds.center)),
                size = Vec(rend.bounds.size),
            }).ToList();
            r.Result = new
            {
                car = Summary(car),
                lodGroups = root.GetComponentsInChildren<LODGroup>(true).Length,
                renderers,
            };
        }

        private IEnumerator Spawn(Request r)
        {
            if (!RequireGame(r)) yield break;
            string defs = r.Get("def");
            if (defs == null) { r.Fail(400, "def=ID[,ID...] is required"); yield break; }
            List<Model.CarDescriptor> descriptors;
            try { descriptors = Spawner.Descriptors(defs.Split(','), r.GetBool("flip", false), r.Get("num")?.Split(',')); }
            catch (ArgumentException ex) { r.Fail(400, ex.Message); yield break; }
            float length = TrainController.ApproximateLength(descriptors);

            List<Car> cars;
            string reason;
            if (r.Get("near") != null)
            {
                Car near = FindCar(r, r.Get("near"));
                if (near == null) yield break;
                cars = Spawner.PlaceNearCar(near, descriptors, length, r.GetFloat("reach", 300), out reason);
            }
            else
            {
                Location location;
                bool found;
                if (TryVec(r.Get("at"), out Vector3 point))
                    found = Spawner.TryAtPoint(point, length, out location, out reason);
                else if (r.Get("loc") != null)
                    found = Spawner.TryAtLocationString(r.Get("loc"), length, out location, out reason);
                else { r.Fail(400, "Give near=CARID, at=x,y,z or loc=LOCATION"); yield break; }
                cars = null;
                if (found)
                {
                    try { cars = Spawner.Place(location, descriptors); }
                    catch (Exception ex) { reason = (ex.InnerException ?? ex).Message; }
                }
            }
            if (cars == null) { r.Fail(409, $"Can't place {length:0.0} m of cars: {reason}"); yield break; }
            // Let the new cars settle and load their models before anyone shoots them.
            for (int i = 0; i < 10; i++) yield return null;
            r.Result = new { length, cars = cars.Select(Summary).ToList(), windows = WindowTitles() };
        }

        private static readonly List<GameObject> _treeCuts = new List<GameObject>();

        /// <summary>The game's own tree mask, as a map's "cutTrees" circles, put down for this session only.</summary>
        private IEnumerator CutTrees(Request r)
        {
            if (!RequireGame(r)) yield break;
            _treeCuts.RemoveAll(g => !g);
            if (r.GetBool("clear", false))
            {
                foreach (GameObject g in _treeCuts) UnityEngine.Object.Destroy(g);
                _treeCuts.Clear();
            }
            var circles = new List<float[]>();
            foreach (string item in (r.Get("at") ?? "").Split(';').Where(x => x.Trim().Length > 0))
            {
                float[] v;
                try { v = item.Split(',').Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray(); }
                catch (FormatException) { v = new float[0]; }
                if (v.Length != 3 || v[2] <= 0) { r.Fail(400, $"Can't read '{item}': x,z,radius"); yield break; }
                circles.Add(v);
            }
            var cut = new List<Map.Runtime.MaskComponents.MaskTarget> { new Map.Runtime.MaskComponents.MaskTarget(Map.Runtime.MapModifiers.MaskName.CutTrees, 1f) };   // 1 = all cut: the game inverts it (TerrainBuilder, MaskBlendStyle.Min)
            foreach (float[] v in circles)
            {
                var go = new GameObject("Hostler tree cut");
                go.SetActive(false);   // the mask registers itself when enabled, so set it up first
                go.transform.position = new Vector3(v[0], 0f, v[1]).GameToWorld();
                Map.Runtime.MaskComponents.MapMaskFactory.AddCircle(go, 5, v[2], 1f, cut, false);
                go.SetActive(true);
                _treeCuts.Add(go);
            }
            for (int i = 0; i < 10; i++) yield return null;
            r.Result = new { circles = _treeCuts.Count };
        }

        private IEnumerator PlaceCars(Request r)
        {
            if (!RequireGame(r)) yield break;
            string list = r.Get("cars"), loc = r.Get("loc");
            if (list == null || loc == null) { r.Fail(400, "cars=ID[,ID...] and loc=LOCATION are required"); yield break; }
            var cars = new List<Car>();
            var flips = new List<bool>();
            foreach (string item in list.Split(',').Select(s => s.Trim()).Where(s => s.Length > 0))
            {
                bool flip = item.StartsWith("-");
                string name = flip ? item.Substring(1) : item;
                Car car = TrainController.Shared.CarForString(name);   // exact id or name: a wrong car in the train is worse than none
                if (car == null) { r.Fail(404, $"No car '{name}'"); yield break; }
                cars.Add(car);
                flips.Add(flip);
            }
            List<Car> placed = null;
            string reason;
            try { placed = Spawner.Move(loc, cars, flips, out reason); }
            catch (Exception ex) { reason = (ex.InnerException ?? ex).Message; }
            if (placed == null) { r.Fail(409, $"Can't place the cars: {reason}"); yield break; }
            for (int i = 0; i < 10; i++) yield return null;
            r.Result = new { cars = placed.Select(Summary).ToList(), windows = WindowTitles() };
        }

        private static object Summary(Car c) => new
        {
            id = c.id,
            name = c.DisplayName,
            definition = DefinitionId(c),
            length = c.carLength,
            position = SafeGet(() => (object)Vec(c.GetCenterPosition())),
            visible = c.IsVisible,
        };

        // ---- camera and screenshots ------------------------------------------------------------------

        private IEnumerator Camera(Request r)
        {
            if (!RequireGame(r)) yield break;
            if (!TryPose(r, out Func<(Vector3 pos, Quaternion rot)> pose, out float fov)) yield break;
            yield return Place(pose, fov);
            UnityEngine.Camera cam = UnityEngine.Camera.main;
            r.Result = new
            {
                position = Vec(cam.transform.position.WorldToGame()),
                rotation = Vec(cam.transform.rotation.eulerAngles),
                fov = cam.fieldOfView,
            };
        }

        private IEnumerator Screenshot(Request r)
        {
            string path = r.Get("path") ?? Path.Combine(r.Get("dir", DefaultDir), $"shot-{DateTime.Now:yyyyMMdd-HHmmss-fff}.png");
            yield return Capture(r, path);
        }

        private IEnumerator Shoot(Request r)
        {
            if (!RequireGame(r)) yield break;
            Car car = FindCar(r, r.Get("car") ?? r.Get("id"));
            if (car == null) yield break;
            string dir = r.Get("dir", DefaultDir);
            string prefix = r.Get("prefix") ?? Sanitize(car.DisplayName ?? car.id);
            var files = new List<object>();
            foreach (string view in r.Get("views", DefaultViews).Split(','))
            {
                string v = view.Trim().ToLowerInvariant();
                if (!Views.TryGetValue(v, out var angles)) { r.Fail(400, $"Unknown view '{v}'"); yield break; }
                float fov = r.GetFloat("fov", 40);
                float height = r.GetFloat("height", 1.6f);
                float dist = r.GetFloat("dist", AutoDistance(car, fov, angles.el));
                float az = r.Get("side") == "sun" ? SunSide(car, angles.az) : angles.az;
                yield return Place(() => OrbitPose(car, az, angles.el, dist, height), fov);
                string path = Path.Combine(dir, $"{prefix}-{v}.png");
                yield return Capture(r, path);
                if (r.Status != 200) yield break;
                files.Add(new { view = v, path });
            }
            r.Result = new { car = Summary(car), files, windows = WindowTitles() };
        }

        private IEnumerator Quit(Request r)
        {
            r.Result = new { quitting = true };
            _host.StartCoroutine(QuitSoon());
            yield break;
        }

        private static IEnumerator QuitSoon()
        {
            yield return new WaitForSecondsRealtime(0.5f);
            // By way of the main menu, as a player quits: closing straight from a big map takes the map manager down
            // before its masks, and each mask then searches the whole game for it (2.5 minutes on the U&W).
            GlobalGameManager manager = Resources.FindObjectsOfTypeAll<GlobalGameManager>().FirstOrDefault();
            if (InGame && manager != null)
            {
                manager.ReturnToMainMenu();
                float start = Time.realtimeSinceStartup;
                while (UnityEngine.Object.FindAnyObjectByType<MenuManager>() == null && Time.realtimeSinceStartup - start < 60)
                    yield return new WaitForSecondsRealtime(0.25f);
                yield return new WaitForSecondsRealtime(0.5f);
            }
            Application.Quit();
        }

        /// <summary>Reads car/view/az/el/dist/height or pos/look from the query into a pose, recomputed on each call.</summary>
        private bool TryPose(Request r, out Func<(Vector3, Quaternion)> pose, out float fov)
        {
            pose = null;
            fov = r.GetFloat("fov", 40);
            string carQuery = r.Get("car");
            if (carQuery != null)
            {
                Car car = FindCar(r, carQuery);
                if (car == null) return false;
                float az = r.GetFloat("az", 35), el = r.GetFloat("el", 12);
                string view = r.Get("view");
                if (view != null)
                {
                    if (!Views.TryGetValue(view.ToLowerInvariant(), out var a)) { r.Fail(400, $"Unknown view '{view}'"); return false; }
                    (az, el) = a;
                }
                float dist = r.GetFloat("dist", AutoDistance(car, fov, el));
                float height = r.GetFloat("height", 1.6f);
                if (r.Get("side") == "sun") az = SunSide(car, az);
                pose = () => OrbitPose(car, az, el, dist, height);
                return true;
            }
            if (TryVec(r.Get("pos"), out Vector3 pos))
            {
                Quaternion rot;
                if (TryVec(r.Get("look"), out Vector3 look)) rot = Quaternion.LookRotation(look - pos);
                else if (TryVec(r.Get("rot"), out Vector3 euler)) rot = Quaternion.Euler(euler);
                else { r.Fail(400, "pos= needs look=x,y,z or rot=pitch,yaw,roll"); return false; }
                pose = () => (pos, rot);
                return true;
            }
            r.Fail(400, "Give car= (with view= or az=/el=) or pos= with look= or rot=");
            return false;
        }

        /// <summary>A pose in game coordinates looking at the car's centre, from az/el relative to the car.</summary>
        private static (Vector3, Quaternion) OrbitPose(Car car, float az, float el, float dist, float height)
        {
            Vector3 center = car.GetCenterPosition();
            Quaternion rot = car.GetCenterRotation(Graph.Shared.Current);
            Vector3 forward = rot * Vector3.forward, right = rot * Vector3.right;
            float a = az * Mathf.Deg2Rad, e = el * Mathf.Deg2Rad;
            Vector3 dir = (forward * Mathf.Cos(a) + right * Mathf.Sin(a)) * Mathf.Cos(e) + Vector3.up * Mathf.Sin(e);
            Vector3 target = center + Vector3.up * height;
            Vector3 pos = target + dir.normalized * dist;
            return (pos, Quaternion.LookRotation(target - pos));
        }

        /// <summary>
        /// Mirrors a view to the car's other flank (az -> 360 - az) when the flank it would show faces away
        /// from the sun, so side views land on the lit side. End-on views (az 0 or 180) stay as they are.
        /// </summary>
        private static float SunSide(Car car, float az)
        {
            Light sun = RenderSettings.sun;
            if (sun == null)
                sun = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None)
                    .Where(l => l.type == LightType.Directional && l.isActiveAndEnabled)
                    .OrderByDescending(l => l.intensity).FirstOrDefault();
            if (sun == null) return az;
            Vector3 right = car.GetCenterRotation(Graph.Shared.Current) * Vector3.right;
            float flank = Mathf.Sin(az * Mathf.Deg2Rad);
            float lit = Vector3.Dot(right, -sun.transform.forward);
            return flank * lit < 0 ? (360f - az) % 360f : az;
        }

        /// <summary>Far enough that the car's length spans about 60% of the frame width, leaving room for the near end's perspective.</summary>
        private static float AutoDistance(Car car, float fov, float el)
        {
            float aspect = Screen.height > 0 ? (float)Screen.width / Screen.height : 16f / 9f;
            float halfH = Mathf.Atan(Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad) * aspect);
            float span = Mathf.Max(car.carLength, 4f) / 0.6f;
            return Mathf.Max(5f, span * 0.5f / Mathf.Tan(halfH));
        }

        private static MethodInfo _flyFrom;
        private static PropertyInfo _flyCamera;

        /// <summary>
        /// Selects the fly camera and puts it at the pose. The pose is applied again after a few frames:
        /// a big move can shift the floating origin, and the game coordinates must be converted afresh.
        /// </summary>
        private IEnumerator Place(Func<(Vector3 pos, Quaternion rot)> pose, float fov)
        {
            CameraSelector selector = CameraSelector.shared;
            if (selector == null) throw new InvalidOperationException("No camera selector (not in a game?)");
            _flyCamera ??= typeof(CameraSelector).GetProperty("flyCamera", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public)
                ?? throw new MissingMemberException("CameraSelector.flyCamera is gone: the game changed");
            var fly = _flyCamera.GetValue(selector) as FlyCameraController
                ?? throw new InvalidOperationException("CameraSelector has no fly camera yet");
            _flyFrom ??= typeof(FlyCameraController).GetMethod("FlyFrom", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public,
                null, new[] { typeof(Vector3), typeof(Quaternion), typeof(float) }, null)
                ?? throw new MissingMethodException("FlyCameraController.FlyFrom(Vector3, Quaternion, float) is gone: the game changed");
            if (selector.CurrentCameraIdentifier != CameraSelector.CameraIdentifier.Fly) selector.SelectFlyCamera();
            for (int pass = 0; pass < 2; pass++)
            {
                var (pos, rot) = pose();
                _flyFrom.Invoke(fly, new object[] { pos.GameToWorld(), rot, fov });
                for (int i = 0; i < 3; i++) yield return null;
            }
        }

        private IEnumerator Capture(Request r, string path)
        {
            bool ui = r.GetBool("ui", false);
            // scale > 1 renders larger (whole numbers, up to 4); scale < 1 shrinks the capture.
            float scale = Mathf.Clamp(r.GetFloat("scale", 1), 0.1f, 4f);
            // Let streaming, LODs and car models catch up with the camera.
            yield return new WaitForSecondsRealtime(r.GetFloat("settle", 1));

            var hidden = new List<Canvas>();
            if (!ui)
            {
                foreach (Canvas c in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None))
                    if (c.enabled && c.isRootCanvas && c.renderMode == RenderMode.ScreenSpaceOverlay) { c.enabled = false; hidden.Add(c); }
                yield return null;
            }
            Texture2D tex = null;
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));
            }
            catch (Exception ex)
            {
                Restore(hidden);
                r.Fail(400, $"Can't write {path}: {ex.Message}");
                yield break;
            }
            // Fill light: a shadowless directional light along the camera's view, for this shot only.
            GameObject fillLight = null;
            float fill = r.GetFloat("fill", 0);
            if (fill > 0 && UnityEngine.Camera.main != null)
            {
                fillLight = new GameObject("Hostler fill light");
                Light l = fillLight.AddComponent<Light>();
                l.type = LightType.Directional;
                l.shadows = LightShadows.None;
                l.intensity = Mathf.Min(fill, 3f);
                l.color = new Color(1f, 0.97f, 0.92f);
                // From above and to the left of the camera, not along its axis: on the axis, bright steel
                // mirrors the fill straight into the lens and blows out (rods and valve gear at fill 0.7).
                fillLight.transform.rotation = UnityEngine.Camera.main.transform.rotation * Quaternion.Euler(30f, 35f, 0f);
                yield return null;
            }
            yield return new WaitForEndOfFrame();
            try
            {
                tex = ScreenCapture.CaptureScreenshotAsTexture(Mathf.Max(1, Mathf.RoundToInt(scale)));
                if (scale < 1f) tex = Shrink(tex, scale);
                // Windows keeps an existing file's name (and its case) on overwrite: write a fresh file.
                if (File.Exists(path)) File.Delete(path);
                File.WriteAllBytes(path, tex.EncodeToPNG());
                r.Result = new { path = Path.GetFullPath(path), width = tex.width, height = tex.height, windows = WindowTitles() };
            }
            finally
            {
                if (tex != null) UnityEngine.Object.Destroy(tex);
                if (fillLight != null) UnityEngine.Object.Destroy(fillLight);
                Restore(hidden);
            }
        }

        private static Texture2D Shrink(Texture2D source, float scale)
        {
            int w = Mathf.Max(1, Mathf.RoundToInt(source.width * scale)), h = Mathf.Max(1, Mathf.RoundToInt(source.height * scale));
            RenderTexture rt = RenderTexture.GetTemporary(w, h, 0);
            RenderTexture previous = RenderTexture.active;
            try
            {
                Graphics.Blit(source, rt);
                RenderTexture.active = rt;
                var small = new Texture2D(w, h, TextureFormat.RGB24, false);
                small.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                small.Apply();
                UnityEngine.Object.Destroy(source);
                return small;
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(rt);
            }
        }

        private static void Restore(List<Canvas> hidden)
        {
            foreach (Canvas c in hidden) if (c != null) c.enabled = true;
        }

        // ---- helpers -------------------------------------------------------------------------------

        private static bool RequireGame(Request r)
        {
            if (InGame && TrainController.Shared != null) return true;
            r.Fail(409, "Not in a game: /load a save first");
            return false;
        }

        private static Car FindCar(Request r, string query)
        {
            if (string.IsNullOrEmpty(query)) { r.Fail(400, "car= (id or name) is required"); return null; }
            TrainController tc = TrainController.Shared;
            if (tc.TryGetCarForId(query, out Car car)) return car;
            car = SafeGet(() => tc.CarForString(query));
            if (car != null) return car;
            r.Fail(404, $"No car '{query}' (see /cars)");
            return null;
        }

        private static string DefinitionId(Car c) => SafeGet(() => c.DefinitionInfo?.Identifier);

        private static bool Contains(string s, string q) => s != null && s.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0;

        private static string PathUnder(Transform t, Transform root)
        {
            var parts = new List<string>();
            for (; t != null && t != root; t = t.parent) parts.Add(t.name);
            parts.Reverse();
            return string.Join("/", parts);
        }

        private static string Sanitize(string s) =>
            new string(s.Select(ch => char.IsLetterOrDigit(ch) || ch == '-' || ch == '_' ? ch : '_').ToArray());

        private static float[] Vec(Vector3 v) => new[] { Round(v.x), Round(v.y), Round(v.z) };

        private static float Round(float f) => (float)Math.Round(f, 3);

        private static bool TryVec(string s, out Vector3 v)
        {
            v = default;
            if (string.IsNullOrEmpty(s)) return false;
            string[] p = s.Split(',');
            if (p.Length != 3) return false;
            var inv = CultureInfo.InvariantCulture;
            if (!float.TryParse(p[0], NumberStyles.Float, inv, out float x) ||
                !float.TryParse(p[1], NumberStyles.Float, inv, out float y) ||
                !float.TryParse(p[2], NumberStyles.Float, inv, out float z)) return false;
            v = new Vector3(x, y, z);
            return true;
        }

        private static T SafeGet<T>(Func<T> f)
        {
            try { return f(); } catch { return default; }
        }
    }
}
