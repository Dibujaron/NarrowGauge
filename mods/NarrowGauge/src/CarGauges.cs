using System;
using System.Collections.Generic;
using Model;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;

namespace NarrowGauge
{
    /// <summary>
    /// The gauge each car definition runs on. Two sources: mods with a DLL register cars in code
    /// (TrackGauge.SetCarGauge), and data-only mods tag the definition: <c>"metadata": { "tags": ["gauge:3ft"] }</c>
    /// (any name or number TrackGauge.TryParse accepts). Code registration wins over a tag. Anything else is
    /// standard gauge.
    ///
    /// A tagged narrow car is shown in the placer and the equipment window even if its definition says
    /// <c>"visibleInPlacer": false</c>. That lets a mod ship its narrow-gauge version hidden, so players without
    /// this mod only see the standard-gauge one, and the mod needs no dependency on this one. ScanTags also reads
    /// family tags (CarFamilies), which group the gauges of one car under a single list entry.
    /// </summary>
    internal static class CarGauges
    {
        internal const string TagPrefix = "gauge:";

        private static readonly Dictionary<string, float> ByCode = new Dictionary<string, float>(StringComparer.Ordinal);
        private static readonly Dictionary<string, float> ByTag = new Dictionary<string, float>(StringComparer.Ordinal);
        private static readonly object Lock = new object();

        private static bool _anyRegistered;
        private static IContentLibrary _dirtyLibrary;

        internal static bool AnyRegistered
        {
            get { EnsureScanned(); return _anyRegistered; }
        }

        /// <summary>The game's definitions changed (once per definition while packs load): rescan tags lazily.</summary>
        internal static void MarkDirty(IContentLibrary library)
        {
            _dirtyLibrary = library;
            CarFamilies.Invalidate();
        }

        /// <summary>Scan now if definitions changed since the last scan. Cheap when nothing changed.</summary>
        internal static void EnsureScanned()
        {
            IContentLibrary library = _dirtyLibrary;
            if (library == null) return;
            _dirtyLibrary = null;
            ScanTags(library);
        }

        internal static void Set(string definitionIdentifier, float gauge)
        {
            if (string.IsNullOrEmpty(definitionIdentifier)) throw new ArgumentException("definition identifier required");
            lock (Lock)
            {
                if (Gauges.IsStandard(gauge)) ByCode.Remove(definitionIdentifier);
                else ByCode[definitionIdentifier] = gauge;
                UpdateAny();
            }
            CarFamilies.Invalidate();
            // Prices of narrow-gauge freight cars depend on their gauge (Patches.NarrowFreightPrice).
            EquipmentPricing.Invalidate();
        }

        internal static float Of(string definitionIdentifier)
        {
            if (definitionIdentifier == null) return Gauges.Standard.Inside;
            EnsureScanned();
            lock (Lock)
            {
                if (ByCode.TryGetValue(definitionIdentifier, out float g)) return g;
                if (ByTag.TryGetValue(definitionIdentifier, out g)) return g;
            }
            return Gauges.Standard.Inside;
        }

        internal static float Of(TypedContainerItem<CarDefinition> info) => Of(info?.Identifier);

        internal static float Of(Car car) => car == null ? Gauges.Standard.Inside : Of(car.DefinitionInfo);

        /// <summary>
        /// Reads the gauge tags of every car definition the game has loaded, and shows tagged narrow cars in
        /// the placer. Runs lazily after the game's definitions change (Patches.DefinitionGaugeTags).
        /// </summary>
        internal static void ScanTags(IContentLibrary library)
        {
            if (library == null) return;
            var found = new Dictionary<string, float>(StringComparer.Ordinal);
            var families = new Dictionary<string, string>(StringComparer.Ordinal);
            var halfWidths = new Dictionary<string, float>(StringComparer.Ordinal);
            int shown = 0;
            foreach (TypedContainerItem<CarDefinition> info in library.AllCarDefinitionInfos)
            {
                if (info?.Definition == null || info.Metadata?.Tags == null) continue;
                foreach (string tag in info.Metadata.Tags)
                {
                    if (tag != null && tag.StartsWith(CarFamilies.TagPrefix, StringComparison.OrdinalIgnoreCase))
                    {
                        string family = tag.Substring(CarFamilies.TagPrefix.Length).Trim();
                        if (family.Length > 0 && family != info.Identifier) families[info.Identifier] = family;
                    }
                    if (tag != null && tag.StartsWith(CarWidths.TagPrefix, StringComparison.OrdinalIgnoreCase))
                    {
                        if (CarWidths.TryParse(tag.Substring(CarWidths.TagPrefix.Length), out float width)) halfWidths[info.Identifier] = width / 2f;
                        else Loader.LogError($"{info.Identifier}: can't read width tag \"{tag}\" (metres, 0.5 to 3)");
                    }
                }
                foreach (string tag in info.Metadata.Tags)
                {
                    if (tag == null || !tag.StartsWith(TagPrefix, StringComparison.OrdinalIgnoreCase)) continue;
                    string text = tag.Substring(TagPrefix.Length).Trim();
                    if (!Gauges.TryParse(text, out float gauge))
                    {
                        Loader.LogError($"{info.Identifier}: can't read gauge tag \"{tag}\"");
                        break;
                    }
                    if (Gauges.IsStandard(gauge)) break;
                    found[info.Identifier] = gauge;
                    if (!info.Definition.VisibleInPlacer)
                    {
                        info.Definition.VisibleInPlacer = true;
                        shown++;
                    }
                    break;
                }
            }
            CarFamilies.SetTags(families);
            CarWidths.SetTags(halfWidths);
            bool changed;
            lock (Lock)
            {
                changed = !SameEntries(ByTag, found);
                ByTag.Clear();
                foreach (var kv in found) ByTag[kv.Key] = kv.Value;
                UpdateAny();
            }
            if (changed || shown > 0)
            {
                Loader.Log($"Gauge tags: {found.Count} narrow car definitions, {shown} made visible");
                EquipmentPricing.Invalidate();
            }
        }

        private static void UpdateAny() => _anyRegistered = ByCode.Count > 0 || ByTag.Count > 0;

        private static bool SameEntries(Dictionary<string, float> a, Dictionary<string, float> b)
        {
            if (a.Count != b.Count) return false;
            foreach (var kv in a)
                if (!b.TryGetValue(kv.Key, out float g) || !Gauges.Same(g, kv.Value)) return false;
            return true;
        }
    }
}
