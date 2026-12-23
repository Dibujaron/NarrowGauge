"""Take track segments under a metre out of Data/Map.json: the game misreads their curvature.

The game samples a segment's curvature at fifths of its length (Track.Graph.SampleCurvature) from 32-bit coordinates,
which resolve only 4 to 8 mm at Wellington, 90 km from the map's origin. Over the 12 cm between the samples of a 0.6 m
piece that noise reads as a 180 degree curve: 5 mph, and a car over 11 mph that is checked on it derails (author,
2026-12-22: No. 10's tender on the coal transload siding, in the reverse curve's 0.6 m of tangent). Even near the origin a
small kink over such a length reads as a sharp curve. yard_to_map.py makes these pieces where a reverse curve's halves
almost meet, so run this after it.

Each such segment goes, and its two nodes become one: at the switch if one of them is a switch, else half way. The
segments either side keep their ids (saves, spans and track groups key on them) and change length by half the piece.

usage: python tools/short_segments.py [--under 1.0] [--write]
"""
import argparse, collections, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import mapio
ap = argparse.ArgumentParser(); ap.add_argument('--under', type=float, default=1.0); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
mp = os.path.join(os.path.dirname(__file__), '..', 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8')); N, S = M['graph']['nodes'], M['graph']['segments']
used = {loc.split('|')[0] for ar in M['ops']['areas'].values() for i in ar.get('industries', {}).values() for sp in (i.get('trackSpans') or {}).values() for loc in sp}
rest = json.dumps({k: v for k, v in M['graph'].items() if k not in ('nodes', 'segments')})   # turntables name nodes
bad = 0
for k in [k for k, s in S.items() if math.dist(N[s['a']]['position'], N[s['b']]['position']) < a.under]:
    na, nb = S[k]['a'], S[k]['b']; L = math.dist(N[na]['position'], N[nb]['position'])
    deg = {n: sum(n in (s['a'], s['b']) for s in S.values()) for n in (na, nb)}
    if k in used or na in rest or nb in rest or (deg[na] > 2 and deg[nb] > 2) or 1 in deg.values():
        print(f'{k} {L:.2f} m: left alone (a span, a turntable, two switches or a track end on it)'); bad += 1; continue
    keep, go = (nb, na) if deg[nb] > 2 else (na, nb)
    if deg[keep] <= 2:
        p, q = N[na], N[nb]; dy = (q['rotation'][1] - p['rotation'][1] + 90) % 180 - 90
        flip = -1 if abs((q['rotation'][1] - p['rotation'][1] + 180) % 360 - 180) > 90 else 1
        N[keep]['position'] = [round((x + y) / 2, 3) for x, y in zip(p['position'], q['position'])]
        N[keep]['rotation'] = [round((p['rotation'][0] + flip * q['rotation'][0]) / 2, 3), round((p['rotation'][1] + dy / 2) % 360, 3), 0.0]
    del S[k], N[go]
    for s in S.values():
        for e in 'ab':
            if s[e] == go: s[e] = keep
    for v in M['narrowGauge'].values():
        if isinstance(v, dict): v.pop(k, None); [x.pop(k, None) for x in v.values() if isinstance(x, dict)]
    print(f'{k} {L:.2f} m: out, {go} into {keep}')
if a.write: mapio.dump(M, mp); print('written')
sys.exit(1 if bad else 0)
