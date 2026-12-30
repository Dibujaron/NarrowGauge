using System;
using System.Collections.Generic;
using KeyValue.Runtime;
using Model;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// The "Frame" setting in the customize window (Scripts/Main.rl): outside (unset, the default) or inside. It is a
    /// property of the engine, so it is saved with it; changing it reloads the model, which is narrowed as it loads.
    internal sealed class FrameChoice : MonoBehaviour
    {
        internal const string Key = "customize.narrowGaugeFrame";
        private const string InsideValue = "Inside";

        /// Engines that offer it, by 3 ft id (author's pick, 2026-12-30). In step with Scripts/Main.rl.
        private static readonly HashSet<string> Engines = new HashSet<string>
        {
            "dibujaron/ls-440-an17", "dibujaron/ls-260-gn24", "dibujaron/ls-282-kn35", "dibujaron/ls-280-cn25",
        };

        /// Inside frames only, no setting: tall drivers, too high-stepping for an outside frame.
        private static readonly HashSet<string> InsideOnly = new HashSet<string> { "dibujaron/ls-440-an23", "dibujaron/ls-442-an26" };

        private static bool Offered(string id) => Engines.Contains(GaugeRegistration.ModelBase(id)) && !GaugeRegistration.IsStandard(id);

        private Car _car;
        private bool _shown;
        private IDisposable _observer;

        internal static bool IsInside(Car car) =>
            GaugeRegistration.IsStandard(car.DefinitionInfo.Identifier) || InsideOnly.Contains(GaugeRegistration.ModelBase(car.DefinitionInfo.Identifier)) || Offered(car.DefinitionInfo.Identifier) && car.KeyValueObject[Key].StringValue == InsideValue;

        internal static void Watch(Car car)
        {
            if (!Offered(car.DefinitionInfo.Identifier)) return;
            FrameChoice c = car.gameObject.GetComponent<FrameChoice>() ?? car.gameObject.AddComponent<FrameChoice>();
            c._car = car;
            c._shown = IsInside(car);
            if (c._observer == null) c._observer = car.KeyValueObject.Observe(Key, _ => c.Changed(), false);
        }

        private void Changed()
        {
            if (_car == null || _car.BodyTransform == null || IsInside(_car) == _shown) return;
            _shown = !_shown;
            _car.ReloadModel();
        }

        private void OnDestroy()
        {
            _observer?.Dispose();
            _observer = null;
        }
    }
}
