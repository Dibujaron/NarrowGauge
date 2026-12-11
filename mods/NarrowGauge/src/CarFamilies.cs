using System;
using System.Collections.Generic;
using System.Linq;
using Model.Database;
using Model.Definition;
using Model.Definition.Data;

namespace NarrowGauge
{
    /// <summary>
    /// Gauge families: one car built for several gauges, each gauge its own definition. The placer and the
    /// equipment window list a family once, under its main definition, and pick the member for a gauge: the
    /// placer by the track it places on, the equipment window from a Gauge dropdown. Everything else (orders,
    /// prices, derailment, delivery) still works per definition.
    ///
    /// A family is named by the identifier of its main definition, which needs no tag itself. Other members
    /// join with a tag, <c>"family:&lt;main identifier&gt;"</c>, or in code with TrackGauge.SetCarFamily.
    /// Code registration wins over a tag. A family whose main definition isn't loaded isn't grouped: its
    /// members are listed one by one, as before.
    /// </summary>
    internal static class CarFamilies
    {
        internal const string TagPrefix = "family:";

        private static readonly Dictionary<string, string> ByCode = new Dictionary<string, string>(StringComparer.Ordinal);
        private static readonly Dictionary<string, string> ByTag = new Dictionary<string, string>(StringComparer.Ordinal);
        private static readonly object Lock = new object();

        /// <summary>Main identifier -> members, the main first, then widest gauge first. Rebuilt lazily.</summary>
        private static Dictionary<string, List<string>> _members;

        internal static void Set(string definitionIdentifier, string family)
        {
            if (string.IsNullOrEmpty(definitionIdentifier)) throw new ArgumentException("definition identifier required");
            lock (Lock)
            {
                if (string.IsNullOrEmpty(family) || family == definitionIdentifier) ByCode.Remove(definitionIdentifier);
                else ByCode[definitionIdentifier] = family;
                _members = null;
            }
        }

        /// <summary>Called by CarGauges.ScanTags with every family tag it found.</summary>
        internal static void SetTags(Dictionary<string, string> found)
        {
            lock (Lock)
            {
                ByTag.Clear();
                foreach (var kv in found) ByTag[kv.Key] = kv.Value;
                _members = null;
            }
        }

        /// <summary>Gauges changed (a car registered or tags rescanned): the member order may have changed.</summary>
        internal static void Invalidate()
        {
            lock (Lock) _members = null;
        }

        /// <summary>The family a definition belongs to: its main identifier, or null if it is in none.</summary>
        internal static string FamilyOf(string identifier)
        {
            if (identifier == null) return null;
            Dictionary<string, List<string>> members = Members();
            if (members.ContainsKey(identifier)) return identifier;
            lock (Lock)
            {
                string family = ByCode.TryGetValue(identifier, out string f) ? f : ByTag.TryGetValue(identifier, out f) ? f : null;
                return family != null && members.ContainsKey(family) ? family : null;
            }
        }

        /// <summary>True for a member of a grouped family that isn't its main definition: lists leave it out.</summary>
        internal static bool IsHiddenMember(string identifier)
        {
            string family = FamilyOf(identifier);
            return family != null && family != identifier;
        }

        /// <summary>The members of a family, main first, then widest gauge first. Empty if it isn't grouped.</summary>
        internal static IReadOnlyList<string> MembersOf(string family)
        {
            if (family == null) return Array.Empty<string>();
            return Members().TryGetValue(family, out List<string> list) ? list : (IReadOnlyList<string>)Array.Empty<string>();
        }

        /// <summary>The member of identifier's family for a gauge: identifier itself if it fits, else null if none does.</summary>
        internal static string MemberFor(string identifier, float gauge)
        {
            if (identifier == null) return null;
            if (Gauges.Same(CarGauges.Of(identifier), gauge)) return identifier;
            foreach (string member in MembersOf(FamilyOf(identifier)))
                if (Gauges.Same(CarGauges.Of(member), gauge)) return member;
            return null;
        }

        private static Dictionary<string, List<string>> Members()
        {
            CarGauges.EnsureScanned();
            lock (Lock)
            {
                if (_members != null) return _members;
            }
            IContentLibrary library = AssetPackManager.Shared;
            var loaded = new HashSet<string>(StringComparer.Ordinal);
            if (library != null)
                foreach (TypedContainerItem<CarDefinition> info in library.AllCarDefinitionInfos)
                    if (info?.Identifier != null) loaded.Add(info.Identifier);

            var result = new Dictionary<string, List<string>>(StringComparer.Ordinal);
            lock (Lock)
            {
                var all = new Dictionary<string, string>(ByTag, StringComparer.Ordinal);
                foreach (var kv in ByCode) all[kv.Key] = kv.Value;
                foreach (var kv in all)
                {
                    if (!loaded.Contains(kv.Key) || !loaded.Contains(kv.Value)) continue;
                    if (!result.TryGetValue(kv.Value, out List<string> list))
                        result[kv.Value] = list = new List<string> { kv.Value };
                    list.Add(kv.Key);
                }
                foreach (List<string> list in result.Values)
                {
                    List<string> others = list.Skip(1).OrderByDescending(CarGauges.Of).ThenBy(id => id, StringComparer.Ordinal).ToList();
                    list.RemoveRange(1, list.Count - 1);
                    list.AddRange(others);
                }
                _members = result;
            }
            if (result.Count > 0)
                Loader.Log($"Gauge families: {result.Count}, {result.Values.Sum(l => l.Count - 1)} members listed under their main definition");
            return result;
        }
    }
}
