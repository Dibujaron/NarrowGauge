using System;
using System.Collections.Generic;

namespace NarrowGauge
{
    /// <summary>
    /// How a car's couplers look. The game draws an AAR knuckle on every car; a car tagged
    /// <c>"coupler:linkpin"</c> (or registered with TrackGauge.SetCarCouplerStyle) shows a link-and-pin drawhead
    /// instead (Patches.LinkPinCouplers). Only the look changes: every car still couples to every other, as
    /// railways mixed both kinds for years. Between two link-and-pin cars a link joins the drawheads; between a
    /// link-and-pin car and a knuckle car the link goes into the knuckle's throat. Each car keeps its own
    /// coupler height and the link tilts to bridge a difference, as the "crooked links" of the period did.
    /// </summary>
    internal static class CouplerStyles
    {
        internal const string TagPrefix = "coupler:";
        internal const string LinkPin = "linkpin";

        private static readonly Dictionary<string, string> ByCode = new Dictionary<string, string>(StringComparer.Ordinal);
        private static Dictionary<string, string> _byTag = new Dictionary<string, string>(StringComparer.Ordinal);
        private static readonly object Lock = new object();

        /// <summary>Known styles: "knuckle" (the game's) and "linkpin".</summary>
        internal static bool IsKnown(string style) => style == LinkPin || style == "knuckle";

        internal static void Set(string definitionIdentifier, string style)
        {
            if (string.IsNullOrEmpty(definitionIdentifier)) throw new ArgumentException("definition identifier required");
            style = style?.Trim().ToLowerInvariant();
            if (!string.IsNullOrEmpty(style) && !IsKnown(style)) throw new ArgumentException($"unknown coupler style \"{style}\"");
            lock (Lock)
            {
                if (string.IsNullOrEmpty(style) || style == "knuckle") ByCode.Remove(definitionIdentifier);
                else ByCode[definitionIdentifier] = style;
            }
        }

        /// <summary>The style of a car definition: "linkpin", or null for the game's knuckle.</summary>
        internal static string Of(string definitionIdentifier)
        {
            if (definitionIdentifier == null) return null;
            CarGauges.EnsureScanned();
            lock (Lock)
            {
                if (ByCode.TryGetValue(definitionIdentifier, out string s)) return s;
                if (_byTag.TryGetValue(definitionIdentifier, out s)) return s;
            }
            return null;
        }

        internal static bool IsLinkPin(Model.Car car) => car != null && Of(car.DefinitionInfo?.Identifier) == LinkPin;

        internal static int TagCount { get { lock (Lock) return _byTag.Count; } }

        /// <summary>Called from CarGauges.ScanTags with the coupler tags it read.</summary>
        internal static void SetTags(Dictionary<string, string> found)
        {
            lock (Lock) _byTag = found;
        }

        /// <summary>Reads one tag; true if it was a coupler tag (valid or not).</summary>
        internal static bool TryReadTag(string identifier, string tag, Dictionary<string, string> into)
        {
            if (tag == null || !tag.StartsWith(TagPrefix, StringComparison.OrdinalIgnoreCase)) return false;
            string style = tag.Substring(TagPrefix.Length).Trim().ToLowerInvariant();
            if (!IsKnown(style))
            {
                Loader.LogError($"{identifier}: unknown coupler style in tag \"{tag}\" (knuckle or linkpin)");
                return true;
            }
            if (style != "knuckle") into[identifier] = style;
            return true;
        }
    }
}
