"""Fremont rock art and granaries in Nine Mile Canyon, where the train passes them (punchlist 52, author 2026-12-16).

usage (from the mod folder): python tools/rockart_to_map.py [--km 32,65] [--panels 12] [--plot out.png] [--write]

Panels (`ws-fremont-panel-1..3`) go on cliff feet that face the line: ground steeper than 55 degrees with at least 5 m
of wall above, gentler ground just below, 20-150 m from the main, the face turned toward the track, and in plain view
from a cab (3.5 m over the rail) with nothing in between. The panel's foot is set 0.3 m into the ground and 0.3 m into
the cliff, leaning back with the wall (at most 35 degrees). The best spots go first, keeping 1.5 km apart along the
line. Granaries (`ws-fremont-granary`) on ledges near half the panels: level ground over a drop of 5 m or more toward
the line, 8-50 m above the rail, in view, door toward the track. Keys 'ra-NNN' and 'ra-g-NNN'; only those are replaced.
"""
import argparse, json, math, os, re, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenery import Track, Ground, ROOT, CATALOG, brg

ap = argparse.ArgumentParser(); ap.add_argument('--km', default='32,65'); ap.add_argument('--panels', type=int, default=12)
ap.add_argument('--plot'); ap.add_argument('--write', action='store_true')
a = ap.parse_args()
k0, k1 = (float(x) * 1000 for x in a.km.split(','))
MP = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(MP, encoding='utf-8')); O = M['objects']
MINE = re.compile(r'^ra-(g-)?\d{3}$')
N = M['graph']['nodes']
ml = np.array([n['position'] for k, n in N.items() if k.startswith('N-ml-') and k0 - 2000 <= int(k.rsplit('-', 1)[1]) <= k1 + 2000])
track = Track(M, (ml[:, 0].min() - 400, ml[:, 2].min() - 400, ml[:, 0].max() + 400, ml[:, 2].max() + 400))
ch = np.array([int(s.rsplit('-', 1)[1]) if s.startswith('S-ml-') else -1 for s in track.sid])
on = (ch >= k0) & (ch <= k1)
RP = track.P[on]; RC = ch[on]; RT = cKDTree(RP[:, [0, 2]]); TT = cKDTree(track.P[:, [0, 2]])
g = Ground()
def H(x, z):
    try: return g.h(x, z)
    except FileNotFoundError: return None

import glob
C = [np.load(f) for f in glob.glob(os.path.join(ROOT, 'lore', 'terrain-survey', 'creeks*', '*.npy'))]
C = np.vstack([np.c_[q[:, 0], q[:, 2], (q[:, 3] - 10) / 2 + 6] for q in C if q.ndim == 2 and q.shape[1] >= 4]); CT = cKDTree(C[:, :2])
roads = []
for k, v in O.items():
    if v.get('builtinId') == 'road':
        base = np.array(v['position'])
        for q in v['params']['points'].values(): roads.append((base[0] + q['position'][0], base[2] + q['position'][2], q['width'] / 2 + 8))
roads = np.array(roads) if roads else np.zeros((0, 3)); RDT = cKDTree(roads[:, :2]) if len(roads) else None
props = np.array([(v['position'][0], v['position'][2]) for k, v in O.items() if v.get('kind') == 'Prop' and not MINE.match(k)
                  and not k.startswith('tg-')])
PT = cKDTree(props)


def grad(x, z, d=1.5):
    hs = [H(x + d, z), H(x - d, z), H(x, z + d), H(x, z - d)]
    if None in hs: return None
    return np.array(((hs[0] - hs[1]) / (2 * d), (hs[2] - hs[3]) / (2 * d)))


def clear_spot(p, r=6.0):
    if TT.query(p)[0] < r: return False
    d, i = CT.query(p)
    if d - C[i, 2] < 2.0: return False
    if RDT is not None:
        d, i = RDT.query(p)
        if d < roads[i, 2]: return False
    return PT.query(p)[0] > 15.0


def in_view(eye, tgt):
    L = np.hypot(*(tgt[[0, 2]] - eye[[0, 2]]))
    for t in np.linspace(0.05, 0.95, max(int(L / 3), 4)):
        q = eye + t * (tgt - eye); h = H(q[0], q[2])
        if h is None or h > q[1] - 0.5: return False
    return True


# ---- panels -------------------------------------------------------------------------------------------------------
cands = []
for i in range(0, len(RP), 25):
    r0 = RP[i]
    j = RT.query_ball_point(r0[[0, 2]], 8.0); u = RP[max(j)][[0, 2]] - RP[min(j)][[0, 2]]
    if np.hypot(*u) < 1: continue
    u /= np.hypot(*u); nrm = np.array((u[1], -u[0]))
    for sd in (-1, 1):
        for off in np.arange(20, 151, 4.0):
            p = r0[[0, 2]] + nrm * sd * off
            G = grad(*p)
            if G is None: continue
            s = math.degrees(math.atan(np.hypot(*G)))
            if s < 55: continue
            face = -G / np.hypot(*G)                                     # downhill, the way the face looks
            to_rail = r0[[0, 2]] - p; to_rail /= np.hypot(*to_rail)
            if np.dot(face, to_rail) < 0.6: break
            below = p + face * 3.0; Gb = grad(*below)
            if Gb is None or math.degrees(math.atan(np.hypot(*Gb))) > 35: break   # not the foot of the wall
            h = H(*p); top = H(*(p - face * 6.0))
            if top is None or top - h < 5.0: break
            if not clear_spot(p): break
            eye = np.array((r0[0], r0[1] + 3.5, r0[2])); tgt = np.array((p[0], h + 1.5, p[1]))
            if not in_view(eye, tgt + np.array((face[0], 0, face[1])) * 1.0): break
            cands.append((abs(off - 55) / 30 + (65 - s) / 30, float(RC[i]), p, h, face, s, off))
            break                                                        # the first wall out from the track
cands.sort(key=lambda c: c[0])
chosen = []
for c in cands:
    if all(abs(c[1] - q[1]) > 1500 for q in chosen): chosen.append(c)
    if len(chosen) >= a.panels: break
chosen.sort(key=lambda c: c[1])

objs = {}
for n, (score, chn, p, h, face, s, off) in enumerate(chosen):
    pos = p - face * 0.3
    lean = min(90 - s, 35)
    objs[f'ra-{n:03d}'] = {'kind': 'Prop', 'identifier': f'dibujaron/ws-fremont-panel-{n % 3 + 1}',
                           'position': [round(pos[0], 3), round(h - 0.3, 3), round(pos[1], 3)],
                           'rotation': [round(-lean, 2), round(brg(*face), 2), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fra'}
    print(f'panel ra-{n:03d}: km {chn / 1000:.2f}, {off:.0f} m from the main, wall {s:.0f} deg, leans {lean:.0f} deg')

# ---- granaries: on ledges near every other panel --------------------------------------------------------------------
ng = 0
for n, (score, chn, p, h, face, s, off) in enumerate(chosen):
    if n % 2: continue
    best = None
    r0 = RP[RT.query(p)[1]]
    for dx in np.arange(-150, 151, 6.0):
        for dz in np.arange(-150, 151, 6.0):
            q = p + (dx, dz); hq = H(*q)
            if hq is None or not (r0[1] + 8 <= hq <= r0[1] + 50): continue
            G = grad(*q, 1.0)
            if G is None or np.hypot(*G) > math.tan(math.radians(15)): continue
            to_rail = r0[[0, 2]] - q; dist = np.hypot(*to_rail)
            if dist > 220 or dist < 25: continue
            to_rail /= dist
            hd = H(*(q + to_rail * 8.0))
            if hd is None or hq - hd < 5.0: continue
            if not clear_spot(q, 10.0): continue
            if not in_view(np.array((r0[0], r0[1] + 3.5, r0[2])), np.array((q[0], hq + 0.8, q[1]))): continue
            sc = dist / 100 + abs(hq - r0[1] - 20) / 30
            if best is None or sc < best[0]: best = (sc, q, hq, to_rail)
    if best:
        _, q, hq, tr = best
        objs[f'ra-g-{ng:03d}'] = {'kind': 'Prop', 'identifier': 'dibujaron/ws-fremont-granary',
                                  'position': [round(q[0], 3), round(hq - 0.1, 3), round(q[1], 3)],
                                  'rotation': [0.0, round(brg(*tr), 2), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fra'}
        print(f'granary ra-g-{ng:03d}: near km {chn / 1000:.2f}, {hq - r0[1]:.0f} m above the rail')
        ng += 1
print(f'{len(cands)} wall spots found; {len(chosen)} panels, {ng} granaries')

if a.plot:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 12)); ax.plot(RP[::4, 0], RP[::4, 2], ',', color='0.5')
    cc = np.array([c[2] for c in cands]); ax.plot(cc[:, 0], cc[:, 1], '.', ms=2, color='0.8')
    for k, v in objs.items(): ax.plot(v['position'][0], v['position'][2], 'o' if '-g-' not in k else 's', color='r' if '-g-' not in k else 'b', ms=5)
    ax.set_aspect('equal'); fig.savefig(a.plot, dpi=90, bbox_inches='tight')

if a.write:
    Mw = json.load(open(MP, encoding='utf-8')); Ow = Mw['objects']
    gone = [k for k in Ow if MINE.match(k)]
    for k in gone: del Ow[k]
    Ow.update(objs); Mw.setdefault('folders', {})['Fra'] = {'name': 'Fremont rock art'}
    tmp = MP + '.tmp'; json.dump(Mw, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, MP)
    print(f'{MP}: removed {len(gone)}, wrote {len(objs)}')
