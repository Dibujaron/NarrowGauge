"""Parked wagons, buggies and 1920s motor vehicles in the towns and on the farms (punchlist 56, author 2026-12-16:
"civic signs of life"; parked and unhitched, no people or animals).

usage (from the mod folder): python tools/vehicles_to_map.py [--only we,my,lt-mm,...] [--write]

Generic: reads what Map.json already holds, so it covers every town and farm district and any added later.
- Streets: each building of a busy kind (store, false front, hotel, post office, depot, freight house, mill,
  blacksmith, church, school) within 22 m of a road builtin may get a vehicle parked at the road's edge abreast of it,
  along the road; depots and freight houses more often and more freight, houses seldom. A vehicle sits on the road's
  own height (the road builtin sets the ground there).
- Farms: one barn in three, at most one per farmstead (barns within 40 m), gets a farm or hay wagon beside it on the
  ground, where the ground under it is level within 0.6 m.
Every spot keeps 0.6 m from any other prop's footprint (tools/props.json; 10 x 10 m for one not in it), 4.5 m from
track and off creek beds.

Keys: 'veh-<group>-NNN', where the group is the anchor building's key prefix (we, my, lt-mm, lt-farm-av ...). A
vehicle by a building that src/Progression.cs hides until a milestone (BranchTowns, logging prefixes) takes that
prefix instead ('lt-th-veh-NNN'), so it appears with the town. Those are wiped by the town's own `towns.py --write`:
rerun this after a town script. Only keys this tool made are replaced.
"""
import argparse, json, math, os, random, re, sys, zlib
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenery import Track, Ground, ROOT, CATALOG

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); ap.add_argument('--only', default='')
a = ap.parse_args()
MP = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(MP, encoding='utf-8')); O = M['objects']
V = 'dibujaron/ws-vehicle-'

HIDDEN = sorted(set(re.findall(r'"(lt-[a-z]+-)"', open(os.path.join(ROOT, 'src', 'Progression.cs'), encoding='utf-8').read())), key=len, reverse=True)
MINE = re.compile(r'^(veh-.*|lt-[a-z]+-veh-\d+)$')

BUSY = re.compile(r'store|hotel|post-office|false-front|first-floor|urban-shop|blacksmith|church|school|telegraph|airways-office|flourmill|bank')
DEPOT = re.compile(r'station|depot|freight-house|transload-dock|oilplant')
HOUSE = re.compile(r'house|cottage|bungalow')
BARN = re.compile(r'rr/barn$|rex-am-barn$')
MIX = {'busy': [('buggy', 25), ('modelt', 30), ('farmwagon', 20), ('modeltt', 15), ('freightwagon', 10)],
       'depot': [('freightwagon', 30), ('modeltt', 30), ('farmwagon', 25), ('modelt', 15)],
       'house': [('modelt', 45), ('buggy', 45), ('farmwagon', 10)],
       'barn': [('farmwagon', 50), ('haywagon', 40), ('modeltt', 10)]}
CHANCE = {'busy': 0.55, 'depot': 0.9, 'house': 0.1, 'barn': 0.35}


def pick(rng, kind):
    tot = sum(w for _, w in MIX[kind]); r = rng.uniform(0, tot)
    for k, w in MIX[kind]:
        r -= w
        if r <= 0: return k
    return MIX[kind][-1][0]


def group_of(key):
    for p in HIDDEN:
        if key.startswith(p): return p[:-1], True
    m = re.match(r'(lt-farm-[a-z]+|lt-[a-z]+|[a-z]+)', key)
    return (m.group(1) if m else 'x'), False


def footprint(ident, pos, yaw, pad=0.0):
    """World corners (4 x 2) of a prop's footprint rectangle."""
    c = CATALOG.get(ident)
    lo, hi = (c['min'], c['max']) if c else ((-5, -5), (5, 5))
    y = math.radians(yaw); cy, sy = math.cos(y), math.sin(y)
    pts = [(lo[0] - pad, lo[1] - pad), (hi[0] + pad, lo[1] - pad), (hi[0] + pad, hi[1] + pad), (lo[0] - pad, hi[1] + pad)]
    return np.array([(pos[0] + lx * cy + lz * sy, pos[1] - lx * sy + lz * cy) for lx, lz in pts])


def overlap(A, B):
    """Separating-axis test for two convex quads."""
    for P in (A, B):
        for i in range(4):
            e = P[(i + 1) % 4] - P[i]; n = np.array((-e[1], e[0]))
            pa, pb = A @ n, B @ n
            if pa.max() < pb.min() or pb.max() < pa.min(): return False
    return True


def yaw_facing(d):
    """Yaw that turns the vehicle's front (local -x) to world direction d."""
    return math.degrees(math.atan2(d[1], -d[0])) % 360


# ---- what's on the map ----------------------------------------------------------------------------------------------
props = [(k, v['identifier'], np.array((v['position'][0], v['position'][2])), v['rotation'][1], v['position'][1])
         for k, v in O.items() if v.get('kind') == 'Prop' and not MINE.match(k)]
PT = cKDTree([p[2] for p in props])
roads = []
for k, v in O.items():
    if v.get('builtinId') != 'road': continue
    base = np.array(v['position']); pts = sorted(v['params']['points'].items())
    P = np.array([base + np.array(q['position']) for _, q in pts]); W = np.array([q['width'] for _, q in pts])
    if len(P) < 2: continue
    roads.append((k, P, W, v['params'].get('yOffset', 0.0)))
# road samples every 1 m: x, z, y, width, direction, road index
S = []
for ri, (k, P, W, yo) in enumerate(roads):
    for i in range(len(P) - 1):
        d = P[i + 1] - P[i]; L = math.hypot(d[0], d[2])
        if L < 1e-6: continue
        u = np.array((d[0], d[2])) / L
        for t in np.arange(0, L, 1.0):
            f = t / L; q = P[i] + f * d
            S.append((q[0], q[2], q[1] + yo, W[i] + f * (W[i + 1] - W[i]), u[0], u[1], ri))
S = np.array(S); ST = cKDTree(S[:, :2])

pts_all = np.array([p[2] for p in props])
box = (pts_all[:, 0].min() - 300, pts_all[:, 1].min() - 300, pts_all[:, 0].max() + 300, pts_all[:, 1].max() + 300)
track = Track(M, box); ground = Ground()
creek = []
import glob
for f in glob.glob(os.path.join(ROOT, 'lore', 'terrain-survey', 'creeks*', '*.npy')):
    q = np.load(f)
    if q.ndim == 2 and q.shape[1] >= 4: creek.append(np.c_[q[:, 0], q[:, 2], (q[:, 3] - 10) / 2 + 6])
creek = np.vstack(creek); CT = cKDTree(creek[:, :2])

ONLY = set(a.only.split(',')) if a.only else None
placed = []          # (key, ident, x, y, z, yaw, corners)
counter = {}


def clear(C, ident_pos_near):
    if track.dist(C)[0].min() < 4.5: return False
    d, i = CT.query(C)
    if (d - creek[i, 2]).min() < 1.0: return False
    for idx in PT.query_ball_point(C.mean(0), 40.0):
        k, ident, pos, yaw, _ = props[idx]
        if overlap(C, footprint(ident, pos, yaw, 0.6)): return False
    return not any(overlap(C, q[-1]) for q in placed if np.hypot(*(q[-1].mean(0) - C.mean(0))) < 20)


def put(group, hidden, ident, x, y, z, yaw, C):
    n = counter.get(group, 0); counter[group] = n + 1
    key = f'{group}-veh-{n:03d}' if hidden else f'veh-{group}-{n:03d}'
    placed.append((key, ident, x, y, z, yaw, C))


# ---- streets ---------------------------------------------------------------------------------------------------------
farm_done = []
for k, ident, pos, yaw, py in sorted(props, key=lambda p: p[0]):
    group, hidden = group_of(k)
    if ONLY and group not in ONLY: continue
    kind = 'depot' if DEPOT.search(ident) else 'busy' if BUSY.search(ident) else 'barn' if BARN.search(ident) else \
        'house' if HOUSE.search(ident) and 'section-house' not in ident else None
    if not kind: continue
    rng = random.Random(zlib.crc32(k.encode()))
    if rng.random() > CHANCE[kind]: continue
    if kind == 'barn':
        if any(np.hypot(*(pos - q)) < 40 for q in farm_done): continue
        c = CATALOG.get(ident); lo, hi = (c['min'], c['max']) if c else ((-5, -5), (5, 5))
        for tries in range(8):
            side = rng.choice((-1, 1)); along = rng.uniform(lo[1], hi[1])
            lx = (hi[0] + 4.0) if side > 0 else (lo[0] - 4.0)
            yv = math.radians(yaw); x = pos[0] + lx * math.cos(yv) + along * math.sin(yv); z = pos[1] - lx * math.sin(yv) + along * math.cos(yv)
            vy = (yaw + rng.choice((0, 180)) + rng.uniform(-25, 25)) % 360
            vid = V + pick(rng, 'barn'); C = footprint(vid, (x, z), vy)
            h = [ground.h(*p) for p in C]
            if np.ptp(h) > 0.6 or not clear(C, None): continue
            put(group, hidden, vid, x, min(h) + 0.02, z, vy, C); farm_done.append(pos); break
        continue
    # nearest road sample to the building, within 22 m of its centreline
    d, i = ST.query(pos)
    if d > 22.0: continue
    n = 2 if kind == 'depot' and rng.random() < 0.5 else 1
    for j in range(n):
        for tries in range(6):
            sh = rng.uniform(-6, 6) + j * 9.0
            _, ii = ST.query(S[i, :2] + S[i, 4:6] * sh)
            x0, z0, y0, w, ux, uz, ri = S[ii]
            u = np.array((ux, uz)); r = np.array((uz, -ux))
            side = 1 if np.dot(pos - (x0, z0), r) > 0 else -1          # the building's side of the road
            xz = np.array((x0, z0)) + r * side * (w / 2 - 1.3)
            vid = V + pick(rng, kind)
            vy = yaw_facing(u * rng.choice((-1, 1))) + rng.uniform(-4, 4)
            C = footprint(vid, xz, vy)
            dd, jj = ST.query(C)                                          # all of it on this road, inside its edge
            if (dd > S[jj, 3] / 2 - 0.2).any(): continue
            if not clear(C, None): continue
            put(group, hidden, vid, xz[0], y0, xz[1], vy, C); break

# ---- report and write ------------------------------------------------------------------------------------------------
from collections import Counter
byg = Counter(k.split('-veh-')[0] if not k.startswith('veh-') else k.rsplit('-', 1)[0][4:] for k, *_ in placed)
byk = Counter(i.split('-')[-1] for _, i, *_ in placed)
print(f'{len(placed)} vehicles: ' + ', '.join(f'{k} {n}' for k, n in byk.most_common()))
print('by place: ' + ', '.join(f'{k} {n}' for k, n in sorted(byg.items())))
if a.write:
    Mw = json.load(open(MP, encoding='utf-8')); Ow = Mw['objects']; Fo = Mw.setdefault('folders', {})
    gone = [k for k in Ow if MINE.match(k) and (ONLY is None or any(k.startswith(f'veh-{g}-') or k.startswith(f'{g}-veh-') for g in ONLY))]
    for k in gone: del Ow[k]
    Fo['Fveh'] = {'name': 'Parked vehicles'}
    for key, ident, x, y, z, yaw, C in placed:
        hid = not key.startswith('veh-')
        Ow[key] = {'kind': 'Prop', 'identifier': ident, 'position': [round(x, 3), round(y, 3), round(z, 3)],
                   'rotation': [0.0, round(yaw, 2), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fveh'}
    tmp = MP + '.tmp'; json.dump(Mw, open(tmp, 'w', encoding='utf-8'), indent=2); os.replace(tmp, MP)
    print(f'{MP}: removed {len(gone)}, wrote {len(placed)} vehicles')

if os.environ.get('VEH_PLOT'):                                    # VEH_PLOT=group,out.png: a plan of one place
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    g, out = os.environ['VEH_PLOT'].split(',')
    mine = [q for q in placed if q[0].startswith(f'veh-{g}-') or q[0].startswith(f'{g}-veh-')]
    c = np.mean([q[-1].mean(0) for q in mine], axis=0); R = max(np.abs(np.array([q[-1].mean(0) for q in mine]) - c).max() + 40, 80)
    fig, ax = plt.subplots(figsize=(12, 12))
    for ri, (k, P, W, yo) in enumerate(roads):
        if np.hypot(P[:, 0] - c[0], P[:, 2] - c[1]).min() < 2 * R: ax.plot(P[:, 0], P[:, 2], color='tan', lw=W.mean() * 72 / (2 * R) * 6, solid_capstyle='butt', zorder=0)
    for idx in PT.query_ball_point(c, R * 1.5):
        k, ident, pos, yaw, _ = props[idx]; F = footprint(ident, pos, yaw); ax.fill(F[:, 0], F[:, 1], color='0.6', zorder=1)
    for key, ident, x, y, z, yaw, C in mine:
        ax.fill(C[:, 0], C[:, 1], color='red' if 'wagon' in ident else 'blue' if 'buggy' in ident else 'black', zorder=2)
    tp = track.P[(np.abs(track.P[:, 0] - c[0]) < R * 1.5) & (np.abs(track.P[:, 2] - c[1]) < R * 1.5)] if track.P.shape[1] == 3 else []
    if len(tp): ax.plot(tp[:, 0], tp[:, 2], ',', color='k')
    ax.set_xlim(c[0] - R, c[0] + R); ax.set_ylim(c[1] - R, c[1] + R); ax.set_aspect('equal'); ax.set_title(f'{g}: red wagons, blue buggies, black motors')
    fig.savefig(out, dpi=80, bbox_inches='tight')
