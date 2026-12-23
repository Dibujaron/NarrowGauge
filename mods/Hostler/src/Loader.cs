using System;
using Railroader.Modding;
using UnityEngine;

namespace Hostler
{
    /// <summary>
    /// Entry point. Hostler stays idle unless the game was started with <c>-hostler</c> (or
    /// <c>-hostler=PORT</c>), so leaving it enabled costs a player nothing.
    /// </summary>
    public class Loader : IModEntryPoint
    {
        public const int DefaultPort = 47250;

        internal static IModContext Context { get; private set; }

        private GameObject _host;

        public void OnModLoad(IModContext context)
        {
            Context = context;
            int? port = PortFromArgs(Environment.GetCommandLineArgs());
            if (port == null)
            {
                Log("Idle (start the game with -hostler to enable)");
                return;
            }
            try
            {
                // The game must keep ticking while another window has focus, or every request waits forever.
                Application.runInBackground = true;
                _host = new GameObject("Hostler");
                UnityEngine.Object.DontDestroyOnLoad(_host);
                _host.AddComponent<Host>().Begin(port.Value);
            }
            catch (Exception ex)
            {
                context.Log.Error($"[Hostler] Failed to start: {ex}");
            }
        }

        public void OnModUnload()
        {
            if (_host != null) UnityEngine.Object.Destroy(_host);
            _host = null;
        }

        internal static int? PortFromArgs(string[] args)
        {
            foreach (string arg in args)
            {
                if (string.Equals(arg, "-hostler", StringComparison.OrdinalIgnoreCase)) return DefaultPort;
                if (arg.StartsWith("-hostler=", StringComparison.OrdinalIgnoreCase)
                    && int.TryParse(arg.Substring("-hostler=".Length), out int p) && p > 0 && p < 65536)
                    return p;
            }
            return null;
        }

        internal static void Log(string message) => Context?.Log.Info($"[Hostler] {message}");
        internal static void LogError(string message) => Context?.Log.Error($"[Hostler] {message}");
    }
}
