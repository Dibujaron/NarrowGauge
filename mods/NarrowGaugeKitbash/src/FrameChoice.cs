using System;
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

        /// Engines that offer it, by 3 ft id. In step with Scripts/Main.rl.
        private static bool Offered(string id) => GaugeRegistration.ModelBase(id) == "dibujaron/ls-280-cn25";

        private Car _car;
        private bool _shown;
        private IDisposable _observer;

        internal static bool IsInside(Car car) =>
            Offered(car.DefinitionInfo.Identifier) && car.KeyValueObject[Key].StringValue == InsideValue;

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
