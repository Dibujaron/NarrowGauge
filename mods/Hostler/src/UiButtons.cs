using System;
using System.Collections.Generic;
using System.Linq;
using TMPro;
using UI.Windows;
using UnityEngine;
using UnityEngine.UI;

namespace Hostler
{
    /// <summary>
    /// What's on screen as UI: the game's windows (UI.Windows.Window, with a title and a close button) and
    /// the uGUI buttons of dialogs. World-space canvases (map and signal labels) are left out. Buttons are
    /// clicked by label, invoking their onClick as a click would.
    /// </summary>
    internal static class UiButtons
    {
        public static List<(Button button, string label)> Visible()
        {
            var result = new List<(Button, string)>();
            foreach (Button b in UnityEngine.Object.FindObjectsByType<Button>(FindObjectsSortMode.None))
            {
                if (b == null || !b.isActiveAndEnabled || !b.interactable || InWorldSpace(b)) continue;
                string label = Label(b);
                if (label.Length > 0) result.Add((b, label));
            }
            return result;
        }

        public static string Label(Component c) =>
            string.Join(" ", c.GetComponentsInChildren<TMP_Text>(false).Select(t => Clean(t.text)).Where(s => s.Length > 0));

        public static List<Window> OpenWindows() =>
            UnityEngine.Object.FindObjectsByType<Window>(FindObjectsSortMode.None).Where(w => w != null && w.IsShown).ToList();

        public static string Title(Window w)
        {
            try { return Clean(w.Title); } catch { return w.name; }
        }

        /// <summary>Open windows with what they say and their buttons, and dialog buttons outside any window.</summary>
        public static object Snapshot()
        {
            var windows = OpenWindows();
            return new
            {
                windows = windows.Select(w => new
                {
                    title = Title(w),
                    texts = w.GetComponentsInChildren<TMP_Text>(false)
                        .Where(t => t.GetComponentInParent<Button>() == null)
                        .Select(t => Clean(t.text)).Where(s => s.Length > 0 && s != Title(w)).Take(30).ToList(),
                    buttons = w.GetComponentsInChildren<Button>(false).Select(Label).Where(s => s.Length > 0).ToList(),
                }).ToList(),
                buttons = Visible().Where(b => b.button.GetComponentInParent<Window>() == null).Select(b => b.label).ToList(),
            };
        }

        /// <summary>Clicks the first visible button whose label matches; returns its label or null.</summary>
        public static string Click(Func<string, bool> match)
        {
            foreach (var (button, label) in Visible())
            {
                if (!match(label)) continue;
                button.onClick.Invoke();
                return label;
            }
            return null;
        }

        public static bool Is(string label, string wanted) => string.Equals(label, wanted, StringComparison.OrdinalIgnoreCase);

        private static bool InWorldSpace(Component c)
        {
            Canvas canvas = c.GetComponentInParent<Canvas>();
            return canvas != null && canvas.rootCanvas.renderMode == RenderMode.WorldSpace;
        }

        /// <summary>Strips TextMeshPro rich-text tags and folds whitespace.</summary>
        private static string Clean(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            s = System.Text.RegularExpressions.Regex.Replace(s, "<[^>]*>", "");
            return System.Text.RegularExpressions.Regex.Replace(s, "\\s+", " ").Trim();
        }
    }
}
