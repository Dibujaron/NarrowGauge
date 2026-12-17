"""The Moon Lake resort (punchlist 64; author 2026-12-16: "maybe it could be [a passenger stop] again if modeled as a proper
summer resort? Yeah, I like that"): a hotel, cabins and a boathouse on the lake's west shore, north of the dam.

usage (from the mod folder): python lore/moonlake/resort.py [--write]

Placed by search, no hand coordinates: candidates on a 4 m grid on the shore bench (ground --above-min..--above-max m over
the water, --near..--far m from it, north of the dam), clear of track and of the map's other objects; each building on
the flattest spot left (ground range under its footprint, then nearness to the depot), its front to the nearest water.
The boathouse on the shoreline point nearest the hotel whose next 20 m out are all water and whose bank behind is dry.
Buildings stand on the median ground under them with a flattening pad (RectangleMask, as the line towns' pads); the
boathouse at the water's level. Keys lt-mlr-*: shown with the Moon Lake Resort milestone (src/Progression.cs
BranchTowns, uw-moonlake). The hotel is placed, not searched: beside the hotel track (69, 2026-12-17). Old lt-mlr-* objects are replaced.
"""
import argparse, json, math, os, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt
ap = argparse.ArgumentParser()
ap.add_argument('--above-min', type=float, default=3.0); ap.add_argument('--above-max', type=float, default=22.0)
ap.add_argument('--near', type=float, default=18.0); ap.add_argument('--far', type=float, default=130.0)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
TER = rt.Terrain(os.path.join(ROOT, 'Terrain'))
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; O = M['objects']
PR = json.load(open(os.path.join(ROOT, 'tools', 'props.json'), encoding='utf-8'))['props']
lakes = [k for k in O if k.startswith('lake-moon-')]          # the lake's ribbons (tools/lake_to_map.py)
RIB = [(np.array([p['position'] for p in O[k]['params']['points'].values()]), np.array([p['width'] for p in O[k]['params']['points'].values()])) for k in lakes]
LEVEL = float(np.median([r[0][0, 1] for r in RIB]))
depot = np.array(O['lt-ml-000-moon-lake-depot']['position'])[[0, 2]]
dam = np.array(O['uw-moonlake-dam']['position'])[[0, 2]] if 'uw-moonlake-dam' in O else None
# the ground around the lake's south-west, on a 4 m grid
x0, x1, z0, z1 = depot[0] - 150, depot[0] + 300, depot[1] + 100, depot[1] + 600
X, Z = np.meshgrid(np.arange(x0, x1, 4.0), np.arange(z0, z1, 4.0)); H = np.vectorize(TER.height)(X, Z)
# water: under the lake's own ribbon (within each piece's half-width) and low; not the ground below the dam, which is
# lower than the lake but dry
def in_ribbon(px, pz):
    q = np.c_[px.ravel(), pz.ravel()]; inside = np.zeros(len(q), bool)
    for (p0, w0), (p1, w1) in ((a_, b_) for LP, LW in RIB for a_, b_ in zip(zip(LP[:, [0, 2]], LW), zip(LP[1:, [0, 2]], LW[1:]))):
        d = p1 - p0; L2 = max(d @ d, 1e-9); t = np.clip(((q - p0) @ d) / L2, 0, 1)
        dist = np.hypot(*(q - (p0 + t[:, None] * d)).T); inside |= dist < (w0 + (w1 - w0) * t) / 2 - 5.0
    return inside.reshape(px.shape)
wet = (H < LEVEL + 0.3) & in_ribbon(X, Z)   # the DEM flat is the water + 0.05 (lake_to_map)
WT = cKDTree(np.c_[X[wet], Z[wet]])
dwater, iw = WT.query(np.c_[X.ravel(), Z.ravel()]); dwater = dwater.reshape(X.shape)
trk = np.array([[n['position'][0], n['position'][2]] for n in N.values() if abs(n['position'][0] - depot[0]) < 700 and abs(n['position'][2] - depot[1]) < 700])
TT = cKDTree(trk)
objs = np.array([o['position'][:3:2] for k, o in O.items() if 'position' in o and o.get('kind') in ('Prop', 'Builtin') and not k.startswith('lt-mlr-')
                 and o['position'][0] != 0 and abs(o['position'][0] - depot[0]) < 700 and abs(o['position'][2] - depot[1]) < 700])
OT = cKDTree(objs)
ok = (~wet) & (H > LEVEL + a.above_min) & (H < LEVEL + a.above_max) & (dwater > a.near) & (dwater < a.far)
ok &= TT.query(np.c_[X.ravel(), Z.ravel()])[0].reshape(X.shape) > 35
ok &= OT.query(np.c_[X.ravel(), Z.ravel()])[0].reshape(X.shape) > 30
# the dam, its spillway and outlet: lore/moonlake/dam.json's box, and 20 m round it, nothing of the resort
DB = np.array(json.load(open(os.path.join(HERE, 'dam.json')))['box']); DB = DB + np.array([[-20, -20], [20, 20]])
def off_dam(px, pz): return ~((px > DB[0, 0]) & (px < DB[1, 0]) & (pz > DB[0, 1]) & (pz < DB[1, 1]))
ok &= off_dam(X, Z)
# the spillway and its cut: nothing within SPILL_CLEAR m of its centreline, nor of the weir's approach (author,
# 2026-12-17: "the hotel may need to move a bit to not be in the spillway")
SP_ = json.load(open(os.path.join(HERE, 'dam.json')))['spillway']; SPL = np.array(SP_['line'], float); SPILL_CLEAR = 45.0
def off_spill(px, pz):
    q = np.c_[np.ravel(px), np.ravel(pz)]; dmin = np.full(len(q), 1e9)
    for p0, p1 in zip(SPL, SPL[1:]):
        d = p1 - p0; t = np.clip(((q - p0) @ d) / max(d @ d, 1e-9), 0, 1); dmin = np.minimum(dmin, np.hypot(*(q - (p0 + t[:, None] * d)).T))
    return (dmin > SPILL_CLEAR).reshape(np.shape(px))
ok &= off_spill(X, Z)
print(f'lake level {LEVEL:.2f}; {ok.sum()} candidate cells')
placed = []        # (corners xz array) of buildings placed
def footprint(ident, c, yaw, pad=1.0):
    p = PR[ident]; (ax, az), (bx, bz) = p['min'], p['max']
    fz = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))]); fx = np.array([fz[1], -fz[0]])
    pts = [c + fx * x + fz * z for x in np.linspace(ax - pad, bx + pad, 5) for z in np.linspace(az - pad, bz + pad, 5)]
    return np.array(pts), fx, fz, ((ax + bx) / 2, (az + bz) / 2), (bx - ax, bz - az)
FRONT = {'+z': 0.0, '-z': 180.0, '+x': -90.0, '-x': 90.0}   # yaw offset so the front faces the yaw's bearing
def face_water(ident, c):
    _, j = WT.query(c); w = WT.data[j]; b = math.degrees(math.atan2(w[0] - c[0], w[1] - c[1]))
    return (b + FRONT[PR[ident]['front']]) % 360   # the model's front (local axis) toward the water
def best_spot(ident, near_pt, spread, w_near):
    cand = np.c_[X[ok], Z[ok]]; best = None
    for c in cand:
        if np.hypot(*(c - near_pt)) > spread: continue
        yaw = face_water(ident, c); pts, *_ = footprint(ident, c, yaw)
        if any(np.min(np.hypot(*(q - pts[:, None, :]).T)) < 10.0 for q in placed): continue   # 10 m between buildings (with the 2 m margins)
        hs = np.array([TER.height(*p) for p in pts])
        if np.any(hs < LEVEL + 1.0): continue
        score = (hs.max() - hs.min()) + w_near * np.hypot(*(c - near_pt))
        if best is None or score < best[0]: best = (score, c, yaw, hs)
    return best
out = {}
def building(key, ident, label, near_pt, spread, w_near):
    b = best_spot(ident, near_pt, spread, w_near)
    if b is None: print(f'  {label}: no spot'); return None
    _, c, yaw, hs = b; y = float(np.median(hs)); pts, fx, fz, (mx, mz), (sx, sz) = footprint(ident, c, yaw, 0.0)
    placed.append(footprint(ident, c, yaw, 2.0)[0])
    out[key] = {'kind': 'Prop', 'identifier': ident, 'position': [round(float(c[0]), 3), round(y, 3), round(float(c[1]), 3)],
                'rotation': [0.0, round(yaw, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Flt-mlr-resort'}
    pc = c + fx * mx + fz * mz
    out[key + '-pad'] = {'kind': 'RectangleMask', 'sizeX': round(sx + 2.0, 2), 'sizeZ': round(sz + 2.0, 2), 'order': 1, 'radius': 0.5, 'falloff': 3.0,
                         'flattenHeightmap': True, 'biomeClass': 80, 'maskTargets': {'cutTrees': 1.0},
                         'position': [round(float(pc[0]), 3), round(y, 3), round(float(pc[1]), 3)], 'rotation': [0.0, round(yaw, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Flt-mlr-resort'}
    print(f'  {label:22s} at ({c[0]:.0f}, {c[1]:.0f}) ground {hs.min():.1f}..{hs.max():.1f} (+{y - LEVEL:.1f} over the lake), {np.hypot(*(c - depot)):.0f} m from the depot, {WT.query(c)[0]:.0f} m from the water')
    return c
# The hotel (punchlist 69a-c, author 2026-12-17: it needs a spur, it's too small, and it stood in the spillway): the WS
# resort hotel beside the hotel track (lore/moonlake/terminal.py: since punchlist 76b its own spur off the turntable
# lead, a curve then a straight), its service wing's loading dock on the track's straight and its veranda toward the
# lake; on a pad at the rail's formation height.
HOTEL_ID, HOTEL_BACK, DOCK_GAP = 'dibujaron/ws-resort-hotel', 28.0, 1.9   # along the hotel track (m); the dock roof's edge (4.9 m up) to the track centre: the deck's edge 2.2 m
TP = json.load(open(os.path.join(HERE, 'plan.json'))); ht = [t for t in TP['tracks'] if t['name'] == 'Moon Lake hotel track'][0]
hv = np.array(ht['points'], float); hd = np.r_[0, np.cumsum(np.hypot(*np.diff(hv, axis=0).T))]
HOTEL_AT = hd[-1] - HOTEL_BACK                                              # the dock's middle, this far back from the track's end
hp = np.array([np.interp(HOTEL_AT, hd, hv[:, 0]), np.interp(HOTEL_AT, hd, hv[:, 1])])
hb_ = math.degrees(math.atan2(*(hv[-1] - hv[-2]))) % 360                   # the straight's bearing
u_ = np.array([math.sin(math.radians(hb_)), math.cos(math.radians(hb_))])
nrm = np.array([u_[1], -u_[0]])                                            # right of the track going out: toward the lake
lake_c = np.array(WT.data).mean(axis=0)
if nrm @ (lake_c - hp) < 0: nrm = -nrm
yaw_h = math.degrees(math.atan2(-nrm[1], nrm[0])) % 360                   # local +X (the front) along nrm: (cos y, -sin y) = nrm
hotel = hp + nrm * (-PR[HOTEL_ID]['min'][0] + DOCK_GAP)
RAIL_Y = TP['tracks'][[t['name'] for t in TP['tracks']].index('Moon Lake hotel track')]['profile'][0][1]
pts_h, fx_h, fz_h, (mx_h, mz_h), (sx_h, sz_h) = footprint(HOTEL_ID, hotel, yaw_h, 0.0)
hs_h = np.array([TER.height(*p) for p in pts_h]); y_h = RAIL_Y - 0.45   # the formation under the hotel track: the pad must not rise over its ties
placed.append(footprint(HOTEL_ID, hotel, yaw_h, 2.0)[0])
out['lt-mlr-001-moon-lake-hotel'] = {'kind': 'Prop', 'identifier': HOTEL_ID, 'position': [round(float(hotel[0]), 3), round(y_h, 3), round(float(hotel[1]), 3)],
                                     'rotation': [0.0, round(yaw_h, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Flt-mlr-resort'}
pc_h = hotel + fx_h * mx_h + fz_h * mz_h
out['lt-mlr-001-moon-lake-hotel-pad'] = {'kind': 'RectangleMask', 'sizeX': round(sx_h + 4.0, 2), 'sizeZ': round(sz_h + 4.0, 2), 'order': 1, 'radius': 0.5, 'falloff': 6.0,
    'flattenHeightmap': True, 'biomeClass': 80, 'maskTargets': {'cutTrees': 1.0},
    'position': [round(float(pc_h[0]), 3), round(y_h, 3), round(float(pc_h[1]), 3)], 'rotation': [0.0, round(yaw_h, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Flt-mlr-resort'}
print(f'  Moon Lake Hotel        at ({hotel[0]:.0f}, {hotel[1]:.0f}) yaw {yaw_h:.0f}, pad {y_h:.1f} (ground {hs_h.min():.1f}..{hs_h.max():.1f}), {WT.query(hotel)[0]:.0f} m from the water')
CABINS_NEAR = np.array([-36350.0, 40950.0])                                # the shore bench north of the spillway head
if hotel is not None:
    for i, ident in enumerate(['rr/1860s-farm-house', 'rr/rural-house-01', 'rr/1860s-farm-house', 'rr/rural-house-01', 'rr/1860s-farm-house']):
        building(f'lt-mlr-{i + 2:03d}-cabin', ident, f'cabin {i + 1}', CABINS_NEAR, 160, 0.03)
    # the boathouse: shoreline cells (dry, a wet cell next) nearest the hotel, the next 20 m out all water, the bank dry
    shore = np.c_[X[(~wet) & (dwater <= 4.0)], Z[(~wet) & (dwater <= 4.0)]]
    shore = shore[np.argsort(np.hypot(*(shore - CABINS_NEAR).T))]
    shore = shore[off_dam(shore[:, 0], shore[:, 1])]
    for s in shore[:400]:
        _, j = WT.query(s); w = WT.data[j]; u = (w - s) / max(np.linalg.norm(w - s), 1e-6)
        out_ok = all(TER.height(*(s + u * d)) < LEVEL + 0.3 and in_ribbon(np.array([(s + u * d)[0]]), np.array([(s + u * d)[1]]))[0] for d in (4, 8, 12, 16, 20))
        bank_ok = all(TER.height(*(s - u * d)) > LEVEL + 0.3 for d in (1.5, 3.0))
        if out_ok and bank_ok:
            yaw = (math.degrees(math.atan2(u[0], u[1])) + 180) % 360     # local -Z (the house) out over the water
            out['lt-mlr-010-boathouse'] = {'kind': 'Prop', 'identifier': 'dibujaron/ws-boathouse', 'position': [round(float(s[0]), 3), round(LEVEL, 3), round(float(s[1]), 3)],
                                           'rotation': [0.0, round(yaw, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Flt-mlr-resort'}
            print(f'  boathouse              at ({s[0]:.0f}, {s[1]:.0f}), {np.hypot(*(s - hotel)):.0f} m from the hotel, facing {(yaw + 180) % 360:.0f} deg')
            break
    else: print('  boathouse: no shoreline spot')
# the road (69e: it ran over the spillway's cut): off the camp road's point nearest the hotel, along the hotel's front,
# then north-east round the spillway head (SPILL_CLEAR m off) to the cabins and on to the boathouse; a dirt road as the
# camp's (road builtin, no mesh), heights the ground's, smoothed and graded
if hotel is not None and 'lt-ml-st-road' in O:
    cr = O['lt-ml-st-road']; cb = np.array(cr['position']); CP = np.array([cb + np.array(p['position']) for p in cr['params']['points'].values()])
    weir = SPL[0]
    front_c = hotel + nrm * 9.0                                             # the lawn before the veranda steps
    start = CP[np.argmin(np.hypot(CP[:, 0] - front_c[0], CP[:, 2] - front_c[1]))][[0, 2]]
    cabs = np.array([np.array(out[k]['position'])[[0, 2]] for k in out if k.endswith('-cabin')]) if any(k.endswith('-cabin') for k in out) else CABINS_NEAR[None]
    bh = np.array(out['lt-mlr-010-boathouse']['position'])[[0, 2]] if 'lt-mlr-010-boathouse' in out else None
    via = [front_c - u_ * 12.0, front_c + u_ * 12.0]
    # round the head: a point SPILL_CLEAR + 10 m from the weir on the far side from the dam (the lake side)
    away = weir - np.array(json.load(open(os.path.join(HERE, 'dam.json')))['origin'])[[0, 2]]; away /= np.linalg.norm(away)
    via.append(weir + np.array([0.0, 1.0]) * (SPILL_CLEAR + 15.0) - np.array([25.0, 0.0]))
    via.append(cabs.mean(axis=0) - np.array([15.0, 0.0]))
    end = (bh - (bh - cabs.mean(axis=0)) / max(np.linalg.norm(bh - cabs.mean(axis=0)), 1) * 12.0) if bh is not None else cabs.mean(axis=0)
    ctrl = np.array([start] + via + [end])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(ctrl, axis=0).T))]; s_ = np.arange(0, d[-1], 12.0).tolist() + [d[-1]]
    pts = np.c_[np.interp(s_, d, ctrl[:, 0]), np.interp(s_, d, ctrl[:, 1])]
    for _ in range(3): pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4           # round the corners
    hs = np.array([TER.height(*p) for p in pts]); hs = np.convolve(np.r_[hs[0], hs, hs[-1]], [0.25, 0.5, 0.25], 'valid')
    ds = np.hypot(*np.diff(pts, axis=0).T); G = 0.08              # graded to 8% at most (the road cuts and fills the rest)
    for _ in range(50):
        f_ = hs.copy(); b_ = hs.copy()
        for i in range(1, len(hs)): f_[i] = np.clip(f_[i], f_[i - 1] - G * ds[i - 1], f_[i - 1] + G * ds[i - 1])
        for i in range(len(hs) - 2, -1, -1): b_[i] = np.clip(b_[i], b_[i + 1] - G * ds[i], b_[i + 1] + G * ds[i])
        hs = (f_ + b_) / 2
    hs[0] = TER.height(*pts[0])                                     # meets the camp road on its ground
    rb = np.r_[pts[0, 0], hs[0], pts[0, 1]]
    P_ = {}
    for i, (p, h) in enumerate(zip(pts, hs)):
        j = min(i + 1, len(pts) - 1); k_ = max(i - 1, 0); t = pts[j] - pts[k_]
        P_[f'p{i:03d}'] = {'position': [round(float(p[0] - rb[0]), 3), round(float(h - rb[1]), 3), round(float(p[1] - rb[2]), 3)],
                           'rotation': [0.0, round(math.degrees(math.atan2(t[0], t[1])) % 360, 3), 0.0], 'width': 5.0}
    out['lt-mlr-st-road'] = {'kind': 'Builtin', 'builtinId': 'road', 'position': [round(float(v), 3) for v in rb], 'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0],
                             'params': {'points': P_, 'yOffset': -0.05, 'renderMesh': False, 'capFalloffStart': 6.0, 'capFalloffEnd': 6.0}, 'folder': 'Flt-mlr-resort'}
    gr = np.abs(np.diff(hs)) / ds; cutfill = max(abs(h - TER.height(*p)) for p, h in zip(pts, hs))
    [print(f"     {p[0]:.0f},{p[1]:.0f} {h:.1f}") for p, h in zip(pts, hs)] if os.environ.get("ROADDBG") else None
    spill_min = np.min([np.min(np.hypot(*(pts - q).T)) for q in np.linspace(SPL[0], SPL[-1], 40)])
    print(f'  road                   {len(pts)} points, {d[-1]:.0f} m, steepest {gr.max() * 100:.1f}%, nearest the spillway {spill_min:.0f} m, cut/fill {cutfill:.1f} m at most')
old = [k for k in O if k.startswith('lt-mlr-')]
print(f'{len(out)} objects ({len(old)} old replaced)')
if a.write:
    for k in old: del O[k]
    O.update(out); json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
