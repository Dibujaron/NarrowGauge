"""Write Data/Map.json so that a re-run of a tool that changes nothing leaves the file byte for byte as it was.

Most tools replace their own entries by deleting and re-adding them, which moves those keys to the end of their dict
(graph.nodes, graph.segments, objects, ops.areas, spawns, folders). The map loads the same either way (the game sorts
track by id), but the file then differs from the one in git by thousands of lines, and a real change is hard to see.
dump() puts every key back where it stands in the file on disk; keys that are new go at the end, in the tool's order.

usage: import mapio; mapio.dump(M, path)
"""
import json, os


def _order(new, old, depth):
    if depth <= 0 or not isinstance(new, dict) or not isinstance(old, dict): return new
    out = {k: _order(new[k], old[k], depth - 1) for k in old if k in new}
    for k, v in new.items():
        if k not in out: out[k] = v
    return out


def dump(M, path, depth=3):
    """Write M to path (indent 2, as every map tool does), keys in the order of the file already at path."""
    if os.path.exists(path):
        try: M = _order(M, json.load(open(path, encoding='utf-8')), depth)
        except ValueError: pass
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(M, f, indent=2)
    os.replace(tmp, path)
    return M
