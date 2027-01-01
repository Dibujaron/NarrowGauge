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

        /// Engines that offer it, by 3 ft id (author's pick, 2027-01-01). In step with Scripts/Main.rl.
        private static readonly HashSet<string> Engines = new HashSet<string> { "dibujaron/ls-440-an17", "dibujaron/ls-260-gn24" };

        /// Engines it works on that don't offer it in releases (Unreleased).
        private static readonly HashSet<string> HeldBack = new HashSet<string> { "dibujaron/ls-280-cn25", "dibujaron/ls-282-kn35" };

        /// Engines that offer it with inside as the default (unset): the Cn-28 is the inside-frame Consolidation beside the
        /// outside-frame Cn-25 (author, 2027-01-01).
        private static readonly HashSet<string> InsideFirst = new HashSet<string> { FourthDriver.Cn28 };
        private const string OutsideValue = "Outside";

        /// Inside frames only, no setting: tall drivers, too high-stepping for an outside frame.
        private static readonly HashSet<string> InsideOnly = new HashSet<string> { "dibujaron/ls-440-an23", "dibujaron/ls-442-an26" };

        private static bool Offered(string id) => Engines.Contains(GaugeRegistration.ModelBase(id)) || InsideFirst.Contains(GaugeRegistration.ModelBase(id)) || Unreleased.Shown && HeldBack.Contains(GaugeRegistration.ModelBase(id));

        private Car _car;
        private bool _shown;
        private IDisposable _observer;

        internal static bool IsInside(Car car) =>
            InsideOnly.Contains(GaugeRegistration.ModelBase(car.DefinitionInfo.Identifier)) ||
            (InsideFirst.Contains(GaugeRegistration.ModelBase(car.DefinitionInfo.Identifier))
                ? car.KeyValueObject[Key].StringValue != OutsideValue
                : Offered(car.DefinitionInfo.Identifier) && car.KeyValueObject[Key].StringValue == InsideValue);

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
