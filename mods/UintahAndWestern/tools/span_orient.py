"""Track spans written the way the game reads them (Model.Ops TrackSpan.OrientInward, IndustryDataLoader):
each endpoint is a location measured from the segment end OUTSIDE the span, so it points inward. Spans written
the other way load with a warning per span ("had an endpoint pointing out of the span ... re-save the map").
Also clamps a location's distance to the segment's length (the game's Bezier, TrackSegment.CreateBezier), which
a tool measuring along its own curve can overshoot by millimetres ("ResolveLocationString: distance exceeds").

orient(M) fixes every span under ops (industries and passenger stops) in place and returns how many changed;
industry_to_map.py and stations_to_map.py call it before writing. CLI: python tools/span_orient.py [--write]
"""
import json, os, sys
from collections import deque
import numpy as np

def _fwd(r):
    x, y = np.radians(r[0]), np.radians(r[1])
    return np.array([np.sin(y) * np.cos(x), -np.sin(x), np.cos(y) * np.cos(x)])

def _ang(u, v):
    return np.degrees(np.arccos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))

def seg_length(N, s):
    """The game's segment length: arc length of TrackSegment.CreateBezier's curve."""
    a, b = N[s['a']], N[s['b']]
    pa, pb = np.array(a['position'], float), np.array(b['position'], float)
    v = pb - pa; m = np.linalg.norm(v)
    if m < 1e-6: return 0.0
    v4 = v / m
    t2 = _fwd(a['rotation']); t2 = t2 if np.dot(t2, v) >= 0 else -t2
    t3 = _fwd(b['rotation']); t3 = t3 if np.dot(t3, -v) >= 0 else -t3
    n, n2 = _ang(t2, v4), _ang(t3, -v4); n3 = n + n2
    n4 = 0.35 + 0.06 * np.clip((n3 - 45) / 45, 0, 1); n5 = np.cos(np.radians(n3 * 0.25)); n7 = max(n4, 1 / (3 * n5 * n5))
    n8 = 0.1 * (n - n2) / n3 if n3 > 3 else 0
    P = np.array([pa, pa + t2 * m * (n7 + n8), pb + t3 * m * (n7 - n8), pb])
    t = np.linspace(0, 1, 257)[:, None]
    C = (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]
    return float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum())

def _parse(loc):
    sid, end, d = loc.split('|'); return sid, end, float(d)

def _fmt(sid, end, d):
    return f'{sid}|{end}|{d:.3f}'

def orient(M):
    N, S = M['graph']['nodes'], M['graph']['segments']
    at = {}
    for sid, s in S.items():
        at.setdefault(s['a'], []).append(sid); at.setdefault(s['b'], []).append(sid)
    L = {}
    def length(sid):
        if sid not in L: L[sid] = seg_length(N, S[sid])
        return L[sid]
    def flip(sid, end, d): return sid, ('b' if end == 'a' else 'a'), max(0.0, length(sid) - d)
    def path(s0, s1):                                    # segments from s0 to s1, through shared nodes
        prev = {s0: None}; q = deque([s0])
        while q:
            s = q.popleft()
            if s == s1: break
            for n in (S[s]['a'], S[s]['b']):
                for t in at[n]:
                    if t not in prev: prev[t] = s; q.append(t)
        if s1 not in prev: return None
        out = [s1]
        while prev[out[-1]] is not None: out.append(prev[out[-1]])
        return out[::-1]
    changed = 0
    def fix(pair):
        nonlocal changed
        (ls, le, ld), (us, ue, ud) = _parse(pair[0]), _parse(pair[1])
        if ls not in S or us not in S: return pair
        ld, ud = min(ld, length(ls) - 0.01), min(ud, length(us) - 0.01)   # our length runs ~2 mm over the game's
        if ls == us:                                     # one segment: lower from A, upper from B (OrientInward)
            if le != 'a': ls, le, ld = flip(ls, le, ld)
            if ue != 'a': us, ue, ud = flip(us, ue, ud)
            if ud > ld: us, ue, ud = flip(us, ue, ud)
            else: ls, le, ld = flip(ls, le, ld)
        else:
            p = path(ls, us)
            if p is None or len(p) < 2: return pair
            nxt, prv = S[p[1]], S[p[-2]]
            if S[ls][le] in (nxt['a'], nxt['b']): ls, le, ld = flip(ls, le, ld)   # measured from the inner end
            if S[us][ue] in (prv['a'], prv['b']): us, ue, ud = flip(us, ue, ud)
        new = [_fmt(ls, le, ld), _fmt(us, ue, ud)]
        if [_parse(x) for x in new] != [_parse(x) for x in pair] and any(abs(_parse(a)[2] - _parse(b)[2]) > 5e-4 or _parse(a)[1] != _parse(b)[1] for a, b in zip(new, pair)):
            changed += 1; return new
        return pair
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == 'trackSpans' and isinstance(v, dict):
                    for name, pair in v.items():
                        if isinstance(pair, list) and len(pair) == 2: v[name] = fix(pair)
                else: walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(M.get('ops', {}))
    return changed

if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); mp = os.path.join(root, 'Data', 'Map.json')
    M = json.load(open(mp, encoding='utf-8'))
    n = orient(M); print(f'{n} spans reoriented')
    if '--write' in sys.argv and n:
        json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print('wrote', mp)
