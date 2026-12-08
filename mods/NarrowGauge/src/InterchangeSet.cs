using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace NarrowGauge
{
    /// <summary>
    /// A set of interchange identifiers ("industry.component") stored as a list in the map's narrowGauge section.
    /// Used for delivery points and home-fleet interchanges.
    /// </summary>
    internal sealed class InterchangeSet
    {
        internal readonly string Key;
        private readonly string _label;
        private readonly HashSet<string> _ids = new HashSet<string>(StringComparer.Ordinal);

        internal InterchangeSet(string key, string label)
        {
            Key = key;
            _label = label;
        }

        internal bool Any
        {
            get { lock (_ids) return _ids.Count > 0; }
        }

        internal bool Contains(string identifier)
        {
            if (identifier == null) return false;
            lock (_ids) return _ids.Contains(identifier);
        }

        internal void Set(string identifier, bool member)
        {
            lock (_ids)
            {
                if (member) _ids.Add(identifier);
                else _ids.Remove(identifier);
            }
        }

        /// <summary>Follows a rename in the map editor: every id starting with <paramref name="oldPrefix"/>.</summary>
        internal void Rename(string oldPrefix, string newPrefix, bool wholeId)
        {
            lock (_ids)
            {
                foreach (string id in _ids.ToList())
                {
                    bool match = wholeId ? id == oldPrefix : id.StartsWith(oldPrefix + ".", StringComparison.Ordinal);
                    if (!match) continue;
                    _ids.Remove(id);
                    _ids.Add(newPrefix + id.Substring(oldPrefix.Length));
                }
            }
        }

        internal void LoadFrom(JToken token)
        {
            lock (_ids)
            {
                _ids.Clear();
                if (token is JArray arr)
                    foreach (JToken t in arr)
                        if (t.Type == JTokenType.String && !string.IsNullOrEmpty((string)t)) _ids.Add((string)t);
                if (_ids.Count > 0) Loader.Log($"{_label}: {string.Join(", ", _ids)}");
            }
        }

        internal JArray ToJson()
        {
            lock (_ids) return _ids.Count == 0 ? null : new JArray(_ids.OrderBy(i => i, StringComparer.Ordinal));
        }
    }
}
