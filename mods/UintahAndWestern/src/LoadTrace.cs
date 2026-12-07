using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using HarmonyLib;
using UnityEngine;

namespace UintahAndWestern
{
    /// <summary>
    /// Debugging aid for native crashes while loading the map (the game dies in ntdll with nothing
    /// in Player.log). Off unless the mod folder holds trace.txt: one full type name per line
    /// (# comments allowed; empty file = the default list below). Every method of those types,
    /// including nested coroutine and async state machines, logs its first calls on entry and exit
    /// to trace.log in the mod folder. A line "!Type.Method" instead logs every call of that method
    /// with its arguments and the process's private memory. Each line is flushed at once, so the last line written
    /// before a crash is the last thing the game did. Unity's own log is mirrored in, for order.
    /// </summary>
    internal static class LoadTrace
    {
        private static readonly string[] DefaultTypes =
        {
            "Track.MapDataLoader", "Track.Graph", "Track.TrackObjectManager", "Track.TrackObjectBuilder",
            "Track.TrackRebuilder", "Track.TrackMeshBuilder", "Track.TrackCurveMeshBuilder",
            "Track.TrackDescriptorBuilder", "Track.RoadbedBuilder", "Track.PrefabInstancer",
            "Game.MapObjectManager", "Map.Runtime.MapManager", "Map.Runtime.MapTerrain",
            "Map.Runtime.MapStore", "Map.Runtime.TerrainBuilder", "Map.Runtime.HeightmapTextureSDFBuilder",
        };
        private const int CallsLogged = 6;

        private static StreamWriter _out;
        private static readonly object Lock = new object();
        private static readonly Dictionary<MethodBase, int> Calls = new Dictionary<MethodBase, int>();
        private static readonly Stopwatch Clock = Stopwatch.StartNew();

        internal static void Install(Harmony harmony, string modDir)
        {
            string list = Path.Combine(modDir, "trace.txt");
            if (!File.Exists(list)) return;
            try
            {
                _out = new StreamWriter(new FileStream(Path.Combine(modDir, "trace.log"), FileMode.Create, FileAccess.Write, FileShare.ReadWrite)) { AutoFlush = true };
                Application.logMessageReceivedThreaded += (msg, stack, type) => Write("unity " + type + ": " + msg);
                string[] names = File.ReadAllLines(list).Select(l => l.Split('#')[0].Trim()).Where(l => l.Length > 0).ToArray();
                string[] every = names.Where(n => n.StartsWith("!")).Select(n => n.Substring(1)).ToArray();
                names = names.Where(n => !n.StartsWith("!")).ToArray();
                if (names.Length == 0) names = DefaultTypes;
                var each = new HarmonyMethod(typeof(LoadTrace).GetMethod(nameof(EveryCall), BindingFlags.Static | BindingFlags.NonPublic));
                foreach (string full in every)
                {
                    int dot = full.LastIndexOf('.');
                    Type et = dot > 0 ? AccessTools.TypeByName(full.Substring(0, dot)) : null;
                    var ms = et == null ? new List<MethodBase>() : Methods(et).Where(m => m.Name == full.Substring(dot + 1) && m.DeclaringType == et).ToList();
                    if (ms.Count == 0) Write("method not found: " + full);
                    foreach (var m in ms) { harmony.Patch(m, prefix: each); Write("every call: " + full); }
                }
                var pre = new HarmonyMethod(typeof(LoadTrace).GetMethod(nameof(Enter), BindingFlags.Static | BindingFlags.NonPublic));
                var post = new HarmonyMethod(typeof(LoadTrace).GetMethod(nameof(Exit), BindingFlags.Static | BindingFlags.NonPublic));
                int patched = 0, failed = 0;
                foreach (string name in names)
                {
                    Type t = AccessTools.TypeByName(name);
                    if (t == null) { Write("type not found: " + name); continue; }
                    foreach (MethodBase m in Methods(t))
                    {
                        try { harmony.Patch(m, prefix: pre, postfix: post); patched++; }
                        catch (Exception ex) { failed++; Write($"not traced: {t.Name}.{m.Name}: {ex.GetType().Name}"); }
                    }
                }
                Write($"tracing {patched} methods in {names.Length} types ({failed} could not be patched)");
                Loader.Log($"Load trace on: {patched} methods, writing trace.log");
            }
            catch (Exception ex) { Loader.LogError("Load trace failed: " + ex.Message); }
        }

        private static IEnumerable<MethodBase> Methods(Type t)
        {
            const BindingFlags all = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;
            foreach (MethodBase m in t.GetMethods(all).Cast<MethodBase>().Concat(t.GetConstructors(all)))
            {
                if (m.IsAbstract || m.ContainsGenericParameters || m.GetMethodBody() == null) continue;
                yield return m;
            }
            foreach (Type n in t.GetNestedTypes(BindingFlags.Public | BindingFlags.NonPublic))
                if (!n.ContainsGenericParameters)
                    foreach (MethodBase m in Methods(n)) yield return m;
        }

        private static string Name(MethodBase m) => (m.DeclaringType?.DeclaringType != null ? m.DeclaringType.DeclaringType.Name + "+" : "") + m.DeclaringType?.Name + "." + m.Name;

        private static void Enter(MethodBase __originalMethod)
        {
            int n;
            lock (Lock) { Calls.TryGetValue(__originalMethod, out n); Calls[__originalMethod] = ++n; }
            if (n <= CallsLogged || (n & (n - 1)) == 0) Write($"> {Name(__originalMethod)} #{n}");
        }

        private static int _every;

        private static void EveryCall(MethodBase __originalMethod, object[] __args)
        {
            long priv = 0;
            try { using (var p = Process.GetCurrentProcess()) priv = p.PrivateMemorySize64 / 1048576; } catch { }
            string args = string.Join(", ", (__args ?? new object[0]).Select(a => a == null ? "null" : Describe(a)));
            Write($"! {Name(__originalMethod)} #{++_every} private={priv}MB gc={GC.GetTotalMemory(false) / 1048576}MB ({args})");
        }

        private static string Describe(object a)
        {
            var id = a.GetType().GetField("id")?.GetValue(a) ?? a.GetType().GetProperty("id")?.GetValue(a);
            return id != null ? $"{a.GetType().Name} {id}" : a.ToString();
        }

        private static void Exit(MethodBase __originalMethod)
        {
            int n;
            lock (Lock) Calls.TryGetValue(__originalMethod, out n);
            if (n <= CallsLogged) Write($"< {Name(__originalMethod)}");
        }

        private static void Write(string line)
        {
            if (_out == null) return;
            lock (Lock)
            {
                try { _out.WriteLine($"{Clock.ElapsedMilliseconds,8} t{Thread.CurrentThread.ManagedThreadId,-3} {Environment.WorkingSet / 1048576,6}MB {line}"); }
                catch { }
            }
        }
    }
}
