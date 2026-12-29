using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using Model;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Ages the generated outside frames and cranks along with the rest of the engine when Years of Service is
    /// installed (casper/years-of-service; optional, nothing here runs a frame without it).
    ///
    /// That mod repaints a car's materials from a wear map made for the stock model. The generated parts are not on
    /// the stock model and have their own texture, so it leaves them clean, and a pack can't add to its maps for a
    /// base-game model (a second map replaces the first). So the frame's texture is aged here instead, in the
    /// same six steps, following the step the mod is showing on this engine (its condition, or whatever the player
    /// chose under "Paint looks like").
    internal sealed class FrameGrime : MonoBehaviour
    {
        internal const int Steps = 6;
        internal const string SkinName = "NarrowGauge_CounterweightGrime";

        internal static bool Wanted => FrameTextures.Enabled && YearsOfService.Present;

        private Car _car;
        private float _next;
        private readonly List<Renderer> _parts = new List<Renderer>();
        private int _logged = -1;

        private static readonly int MainTex = Shader.PropertyToID("_MainTex"), BaseMap = Shader.PropertyToID("_BaseMap"),
            SpecMap = Shader.PropertyToID("_SpecGlossMap"), Wear = Shader.PropertyToID("_Wear"),
            WearThreshold = Shader.PropertyToID("_WearSampleThreshold");

        public static void Watch(Car car)
        {
            if (!Wanted) return;
            FrameGrime g = car.gameObject.GetComponent<FrameGrime>() ?? car.gameObject.AddComponent<FrameGrime>();
            g._car = car;
            g._parts.Clear();
            g._next = 0f;
        }

        private void Update()
        {
            if (Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 0.5f;
            if (_car == null) return;
            try { Follow(); }
            catch (Exception ex)
            {
                Loader.LogError($"Frame grime failed, frames stay clean: {ex}");
                enabled = false;
            }
        }

        private void Follow()
        {
            _parts.RemoveAll(r => r == null);
            if (_parts.Count == 0)
            {
                foreach (Renderer r in _car.GetComponentsInChildren<Renderer>(includeInactive: true))
                    foreach (Material m in r.sharedMaterials)
                        if (IsFrame(m)) { _parts.Add(r); break; }
                if (_parts.Count == 0) return;   // model not loaded
            }
            int step = YearsOfService.ShownStep(_car);
            if (!FrameTextures.TryGetAged(step, out Texture2D albedo, out Texture2D spec)) return;
            int aged = 0;
            foreach (Renderer r in _parts)
            {
                // The skin over a stock counterweight belongs to the wear only.
                if (r.name == SkinName && r.enabled != step > 0) r.enabled = step > 0;
                foreach (Material m in r.sharedMaterials)
                {
                    // Only this engine's: the frame material is cloned from the car's own copy of the stock one, whose
                    // name carries the car's id. One cloned from a shared material would age every engine at once.
                    if (!IsFrame(m) || !(m.name.Contains("(" + _car.id + ")") || _car.OwnedMaterials.Owns(m))) continue;
                    aged++;
                    if (m.GetTexture(MainTex) != albedo)
                    {
                        m.SetTexture(MainTex, albedo);
                        if (m.HasProperty(BaseMap)) m.SetTexture(BaseMap, albedo);
                        if (m.HasProperty(SpecMap)) m.SetTexture(SpecMap, spec);
                    }
                    if (!m.HasProperty(Wear)) continue;
                    if (step >= 0)
                    {
                        // The game's own condition wear would come on top (the mod turns it off on the rest too).
                        m.SetFloat(Wear, 0f);
                        m.DisableKeyword("_WEARSAMPLEENABLE");
                    }
                    else if (_logged >= 0)
                    {
                        // Turned off in the mod's settings: the game's wear comes back.
                        float wear = Mathf.InverseLerp(1f, 0.25f, _car.Condition);
                        m.SetFloat(Wear, wear);
                        if (wear > (m.HasProperty(WearThreshold) ? m.GetFloat(WearThreshold) : 0f)) m.EnableKeyword("_WEARSAMPLEENABLE");
                    }
                }
            }
            if (_logged != step) { _logged = step; Loader.Log($"{_car.DefinitionInfo.Identifier}: outside frame at wear step {step} of {Steps} ({aged} parts)"); }
        }

        private static bool IsFrame(Material m) => m != null && m.name.Contains(FrameTextures.MaterialSuffix);

        /// Reads the step from the mod by reflection, so there is no reference to it. If its insides change, the
        /// step is worked out from the car's condition instead (fully worn at 25%, as the mod has it).
        private static class YearsOfService
        {
            private static bool _looked;
            private static PropertyInfo _shared;
            private static FieldInfo _cars, _shown;

            public static bool Present { get { Look(); return _assembly != null; } }
            private static Assembly _assembly;

            private static void Look()
            {
                if (_looked) return;
                foreach (Assembly a in AppDomain.CurrentDomain.GetAssemblies())
                    if (a.GetType("YearsOfService.Mod.Fleet", throwOnError: false) != null) { _assembly = a; break; }
                _looked = true;
                if (_assembly == null) return;
                const BindingFlags Any = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                _shared = _assembly.GetType("YearsOfService.Mod.Fleet").GetProperty("Shared", Any);
                _cars = _assembly.GetType("YearsOfService.Mod.Fleet").GetField("_cars", Any);
                _shown = _assembly.GetType("YearsOfService.Mod.CarRecord", throwOnError: false)?.GetField("Shown", Any);
                bool ok = _shared != null && _cars != null && _shown != null && _shown.FieldType == typeof(int);
                if (!ok) _shown = null;
                Loader.Log("Years of Service found: outside frames wear with the engine" + (ok ? "" : " (by condition; its wear step could not be read)"));
            }

            /// 0..Steps, or -1 while the mod is not painting this car (not yet, or turned off for locomotives).
            public static int ShownStep(Car car)
            {
                if (_shown == null)
                    return Mathf.Clamp(Mathf.RoundToInt((1f - car.Condition) / 0.75f * Steps), 0, Steps);
                object fleet = _shared.GetValue(null);
                if (fleet as UnityEngine.Object == null) return -1;
                object record = (_cars.GetValue(fleet) as IDictionary)?[car];
                return record == null ? -1 : Mathf.Clamp((int)_shown.GetValue(record), -1, Steps);
            }
        }
    }
}
