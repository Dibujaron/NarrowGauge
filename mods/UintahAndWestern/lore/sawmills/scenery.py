"""The sawmill terminals' buildings and log pond (lore/sawmills/plan.py lays the tracks; punchlist 61).

usage (from the mod folder): python lore/sawmills/scenery.py SITE [--write]

Map objects, keyed so src/Progression.cs gates them:
- lt-<pfx>-* (the mill, the lumber sheds, the chip bin, the wigwam burner, the log decks): WS props, with the logging
  stage that builds the mill;
- lake-<town>-pond-*: the log pond, and at a creekside mill its millrace from the creek and the tailrace back, still
  'river' builtins (Map.Runtime: lake-* has no flow), same stage;
- uw-svc-<town>-enginehouse: the one-stall house over the engine track's end, with the engine-service milestone.
Old objects under those keys are replaced.

Frame as plan.py: s along the line from the down ladder's switch, offsets to the mill's side. The mill stands across the
strip with its jack ladder (prop +X) running up the line into the pond and its green chain (prop -Z) away from the
tracks; the sheds along SO2 with their platforms (prop +X) toward it; the burner past the green chain, its conveyor
(prop +Z) toward the mill. Heights from the game ground (Terrain/), each building on the median under its footprint.
"""
import argparse, hashlib, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt

SITES = {'ha': dict(dir='hanna', town='hanna', pfx='hnm', yard='ha', eng='he', mill='dibujaron/ws-sawmill-mill-small'),
         'mt': dict(dir='mountainhome', town='mountain-home', pfx='mthm', yard='mt', eng='me', mill='dibujaron/ws-sawmill-mill-large')}
ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--write', action='store_true')
ap.add_argument('--inside', type=float, default=20.0, help='m from the engine track\'s bumper back to the house doors')
a = ap.parse_args(); C = SITES[a.site]
TER = rt.Terrain(os.path.join(ROOT, 'Terrain'))
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']
plan = json.load(open(os.path.join(HERE, C['dir'], 'plan.json')))
feat = {f['name'].split(': ', 1)[1]: f for f in plan['features']}
B = feat['mill']['bearing']; U = np.array([math.sin(math.radians(B)), math.cos(math.radians(B))]); RT = np.array([U[1], -U[0]])
P0 = np.array([t for t in plan['tracks'] if t['name'].endswith('ladder (down)')][0]['points'][0])   # the down ladder's switch: s 0
def s_off(p): q = np.array(p) - P0; return float(q @ U), float(q @ RT)
def at(s, off): return P0 + U * s + RT * off
def ground(xz, half=(0, 0), yaw=0.0):
    fz = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))]); fx = np.array([fz[1], -fz[0]])
    pts = [xz + fx * x + fz * z for x in np.linspace(-half[0], half[0], 5) for z in np.linspace(-half[1], half[1], 5)]
    return float(np.median([TER.height(p[0], p[1]) for p in pts])), float(min(TER.height(p[0], p[1]) for p in pts)), float(max(TER.height(p[0], p[1]) for p in pts))
def prop(ident, xz, yaw, y):
    return {'kind': 'Prop', 'identifier': ident, 'position': [round(float(xz[0]), 3), round(y, 3), round(float(xz[1]), 3)],
            'rotation': [0.0, round(yaw % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Fuw-sawmill'}
out = {}
pf = f"lt-{C['pfx']}-"
# ---- the mill: local +X up the line (yaw B - 90), body across the strip ----
m_s, m_off = s_off((feat['mill']['x'], feat['mill']['z']))
mill_xz = at(m_s, m_off); yaw_mill = B - 90
# the body's centre is the prop's origin; its body spans local Z -18..18 (across the strip), local X -7..7 (along it)
h, lo, hi = ground(mill_xz, (7, feat['mill']['l'] / 2), yaw_mill)
out[pf + 'mill'] = prop(C['mill'], mill_xz, yaw_mill, h); print(f'mill   s {m_s:.0f} off {m_off:.0f}  ground {lo:.1f}..{hi:.1f}, at {h:.2f}')
# ---- lumber sheds along SO2: platform (+X) toward the track (-RT), yaw B - 180 ----
# the platform's edge (local +X 6.4) 2.0 m from SO2's centreline: at 1.5 m the U&W cars (near standard-width bodies on
# 3 ft trucks) clipped it (author, 2026-12-17, screenshot 094542, punchlist 71a)
SHED_OFF = 6.4 + 2.0
so1 = [t for t in plan['tracks'] if t['name'].endswith('lumber track SO1')][0]
so_off = s_off(so1['points'][-1])[1]
for i, (fn, fe) in enumerate(sorted((k, v) for k, v in feat.items() if k.startswith('lumber shed '))):
    s_c = s_off((fe['x'], fe['z']))[0]
    xz = at(s_c, so_off + SHED_OFF); h, lo, hi = ground(xz, (6, 15), B - 180)
    out[pf + f'lumber-shed-{i + 1}'] = prop('dibujaron/ws-sawmill-shed', xz, B - 180, h); print(f'shed {i + 1} s {s_c:.0f} off {so_off + SHED_OFF:.1f}  ground {lo:.1f}..{hi:.1f}')
# ---- the chip bin straddling C1 beside the mill's end wall, its blower pipe (prop -X) to the mill: yaw B + 180 ----
cb = feat['chip bin']; xz = np.array([cb['x'], cb['z']])
k_c = min((k for k in N if k.startswith(f"N-yd-{C['yard']}-")), key=lambda k: math.hypot(N[k]['position'][0] - xz[0], N[k]['position'][2] - xz[1]))
out[pf + 'chip-bin'] = prop('dibujaron/ws-sawmill-chipbin', xz, B + 180, float(N[k_c]['position'][1]))
print(f'chip bin on C1 at rail {N[k_c]["position"][1]:.2f} ({k_c})')
# ---- the burner: past the green chain, conveyor (+Z) toward the mill (-RT): yaw B - 90 ----
bu = feat['burner']; xz = np.array([bu['x'], bu['z']]); h, _, _ = ground(xz, (5, 5))
out[pf + 'burner'] = prop('dibujaron/ws-sawmill-burner', xz, B - 90, h)
r1 = [t for t in plan['tracks'] if t['name'].endswith('R1')][0]   # the chip and log track
r1_rail = min(N[k]['position'][1] for k in N if k.startswith(f"N-yd-{C['yard']}-") and
              min(np.hypot(N[k]['position'][0] - x, N[k]['position'][2] - z) for x, z in r1['points']) < 1.0) - 0.6
def still(key, pts, ys, width, yoff=-1.8):
    out[key] = {'kind': 'Builtin', 'builtinId': 'river', 'position': [0.0, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0],
                'params': {'points': {f'p{i:03d}': {'position': [round(float(p[0]), 2), round(float(y), 2), round(float(p[1]), 2)],
                                                    'rotation': [0.0, round(math.degrees(math.atan2(*(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]))) % 360, 3), 0.0],
                                                    'width': float(np.atleast_1d(width)[min(i, np.size(width) - 1)])} for i, (p, y) in enumerate(zip(pts, ys))},
                           'yOffset': yoff, 'extendStart': False, 'extendEnd': False}}
pkey = f"lake-{C['town']}-pond-" + hashlib.md5(f'{a.site}'.encode()).hexdigest()[:10]
if 'log pond' in feat:
    # ---- the log pond: from the jack ladder's foot (local x 29 = s + 29) up the strip to short of R1's lead ----
    pond = feat['log pond']; p_s, p_off = s_off((pond['x'], pond['z'])); L = pond['w']; W = pond['l']
    s0, s1 = m_s + 22.0, p_s + L / 2
    pts = [at(s, p_off) for s in np.linspace(s0, s1, 4)]
    core = [TER.height(*(at(s, p_off + o))) for s in np.linspace(s0, s1, 12) for o in np.linspace(-(W - 10) / 2, (W - 10) / 2, 7)]
    level = min(float(np.percentile(core, 20)), r1_rail - 0.4)
    print(f'pond   s {s0:.0f}..{s1:.0f} off {p_off:.0f}  W {W}  core ground {min(core):.1f}..{max(core):.1f}  R1 ground {r1_rail:.1f}  water {level:.2f}')
    # (punchlist 72b, author 2026-12-17: "still square") the river builtin cuts its own bed in game, (width - 10) / 2 m
    # each side of its line and a 6 m falloff (lake_to_map.py): one straight ribbon is a straight-sided trench. The pond
    # is a wandering line, points every 10 m, its width varying and narrowing to the rounded ends, its edge never
    # nearer R1 than the old rectangle's.
    r1_off = s_off(r1['points'][len(r1['points']) // 2])[1]; tsd = 1.0 if r1_off > p_off else -1.0   # R1's side of the pond
    rng = np.random.default_rng(71); ss = np.arange(s0, s1 + 0.1, (s1 - s0) / max(4, round((s1 - s0) / 10)))
    u = (ss - s0) / (s1 - s0); ph = rng.uniform(0, 2 * np.pi, 3)
    wig = 3.5 * np.sin(2 * np.pi * u * 1.3 + ph[0]) + 1.5 * np.sin(2 * np.pi * u * 3.1 + ph[1])
    wid = W + 2.0 + 5.0 * np.sin(2 * np.pi * u * 2.2 + ph[2])
    wid = np.minimum(wid, 14.0 + (W - 12.0) * np.sqrt(np.clip(np.minimum(u, 1 - u) / 0.18, 0, 1)))   # rounded ends
    off_c = p_off + wig
    edge_lim = (p_off + tsd * W / 2) - tsd * off_c                       # room from the line to the old edge on R1's side
    wid = np.minimum(wid, 2 * np.abs(edge_lim))
    pts = [at(s_, o_) for s_, o_ in zip(ss, off_c)]
    still(pkey, pts, [level] * len(pts), [round(float(w_), 1) for w_ in wid])
    print(f'pond outline: {len(pts)} points, width {wid.min():.0f}..{wid.max():.0f} m, line off {off_c.min() - p_off:+.1f}..{off_c.max() - p_off:+.1f}')
    # ---- a creekside mill's water (punchlist 71b): a millrace from the creek upstream into the pond's far side, and a
    # tailrace from its down end back to the creek. Routed on a 4 m grid over the ground: never where the water would
    # stand above the ground, nor near track, the mill's buildings or the pond; the race's water steps down from the
    # creek's level to the pond's, never above the ground under it.
    import glob
    from scipy.sparse import csgraph, coo_matrix
    from scipy.spatial import cKDTree
    CK = []
    for k_, o_ in M['objects'].items():
        if o_.get('builtinId') == 'river' and not k_.startswith('lake-'):
            b_ = np.array(o_['position']); q_ = list(o_['params']['points'].values())
            for i_, w_ in enumerate(q_):
                CK.append([b_[0] + w_['position'][0], b_[2] + w_['position'][2], b_[1] + w_['position'][1], w_.get('width', 4.0)])
    CK = np.array(CK); near_ = np.hypot(CK[:, 0] - pond['x'], CK[:, 1] - pond['z']) < 900; CK = CK[near_]
    ck_s = np.array([s_off(c[:2])[0] for c in CK]); ck_o = np.array([s_off(c[:2])[1] for c in CK])
    # intake: upstream (the creek falls with s here), the nearest creek point at least 0.5 m over the pond
    up = (CK[:, 2] >= level + 0.5) & (ck_o > 0)
    tl = (CK[:, 2] <= level - 1.5) & (ck_o > 0) & (ck_s > s1)
    assert up.any() and tl.any(), 'no creek above / below the pond on the mill side'
    pond_far = at(p_s, p_off + W / 2 - 2); pond_end = at(s1 - 2, p_off)
    i_in = int(np.argmin(np.where(up, np.hypot(CK[:, 0] - pond_far[0], CK[:, 1] - pond_far[1]), np.inf)))
    i_tl = int(np.argmin(np.where(tl, np.hypot(CK[:, 0] - pond_end[0], CK[:, 1] - pond_end[1]), np.inf)))
    pin = CK[i_in, :2] + (pond_far - CK[i_in, :2]) / np.linalg.norm(pond_far - CK[i_in, :2]) * (CK[i_in, 3] / 2)   # at the creek's bank
    ptl = CK[i_tl, :2] + (pond_end - CK[i_tl, :2]) / np.linalg.norm(pond_end - CK[i_tl, :2]) * (CK[i_tl, 3] / 2)
    lo_ = np.minimum.reduce([pin, ptl, pond_far, pond_end]) - 120; hi_ = np.maximum.reduce([pin, ptl, pond_far, pond_end]) + 120
    G = 4.0; gx = np.arange(lo_[0], hi_[0], G); gz = np.arange(lo_[1], hi_[1], G); nx, nz = len(gx), len(gz)
    XX, ZZ = np.meshgrid(gx, gz); XY = np.c_[XX.ravel(), ZZ.ravel()]
    GH = np.array([TER.height(x, z) for x, z in XY])
    trk = np.array([[n['position'][0], n['position'][2]] for n in N.values() if lo_[0] - 50 < n['position'][0] < hi_[0] + 50 and lo_[1] - 50 < n['position'][2] < hi_[1] + 50])
    for v_ in S.values():                                       # and along every segment there, every 2 m
        A_, B_ = N.get(v_['a']), N.get(v_['b'])
        if not A_ or not B_: continue
        A_, B_ = np.array(A_['position'])[[0, 2]], np.array(B_['position'])[[0, 2]]
        if not (lo_[0] - 50 < A_[0] < hi_[0] + 50 and lo_[1] - 50 < A_[1] < hi_[1] + 50): continue
        k2 = max(2, int(np.hypot(*(B_ - A_)) / 2)); trk = np.vstack([trk, A_ + np.outer(np.linspace(0, 1, k2), B_ - A_)])
    dtr = cKDTree(trk).query(XY)[0] if len(trk) else np.full(len(XY), 1e9)
    blocked = dtr < 12.0                                        # the race's cut and falloff reach 7 m from its line
    for k_, o_ in out.items():                                  # the mill's own buildings (placed above), 8 m round
        if o_.get('kind') == 'Prop': blocked |= np.hypot(XY[:, 0] - o_['position'][0], XY[:, 1] - o_['position'][2]) < 30.0
    ps_, po_ = ((XY - P0) @ U), ((XY - P0) @ RT)
    in_pond = (ps_ > s0 + 4) & (ps_ < s1 - 6) & (np.abs(po_ - p_off) < W / 2 - 5)     # its edges open: the races end there
    def route(src, dst, floor_y, ramp=None):
        # cost per metre: 1, + 40 per metre the ground lies under the water's floor, + 0.4 per metre of cut over 2.5 m
        under = np.maximum(0.0, floor_y - GH); cut = np.maximum(0.0, GH - floor_y - 2.5)
        w = 1.0 + 40.0 * under + 0.4 * cut; w[blocked | in_pond] = np.inf
        si = int(cKDTree(XY).query(src)[1]); di = int(cKDTree(XY).query(dst)[1]); w[si] = w[di] = 1.0
        rows, cols, vals = [], [], []
        idx = np.arange(nx * nz).reshape(nz, nx)
        for dz_, dx_ in ((0, 1), (1, 0), (1, 1), (1, -1)):
            xa_, xb_ = (slice(0, nx - dx_), slice(dx_, nx)) if dx_ >= 0 else (slice(-dx_, nx), slice(0, nx + dx_))
            a_ = idx[0:nz - dz_, xa_].ravel(); b2 = idx[dz_:nz, xb_].ravel()
            d_ = G * math.hypot(dz_, dx_); c_ = d_ * (w[a_] + w[b2]) / 2; ok_ = np.isfinite(c_)
            rows += [a_[ok_], b2[ok_]]; cols += [b2[ok_], a_[ok_]]; vals += [c_[ok_], c_[ok_]]
        A_ = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nx * nz, nx * nz)).tocsr()
        dist_, pred = csgraph.dijkstra(A_, indices=si, return_predecessors=True)
        if not np.isfinite(dist_[di]): return None
        path = [di]
        while path[-1] != si: path.append(pred[path[-1]])
        Q_ = XY[path[::-1]]; Q_[0] = src; Q_[-1] = dst
        for _ in range(3):                                      # round the grid steps
            if len(Q_) < 3: break
            Q_ = np.vstack([Q_[0], *[q for a2, b3 in zip(Q_[:-1], Q_[1:]) for q in (0.75 * a2 + 0.25 * b3, 0.25 * a2 + 0.75 * b3)], Q_[-1]])
        return Q_
    def thin(Q_, step=8.0):
        L_ = np.r_[0, np.cumsum(np.hypot(*np.diff(Q_, axis=0).T))]; ss = np.r_[np.arange(0, L_[-1], step), L_[-1]]
        return np.c_[np.interp(ss, L_, Q_[:, 0]), np.interp(ss, L_, Q_[:, 1])], L_[-1]
    y_in = float(CK[i_in, 2]); y_tl = float(CK[i_tl, 2])
    race = route(pin, pond_far, level + 0.1)
    tail = route(pond_end, ptl, y_tl + 0.3)
    for nm_, Q_, y0_, y1_, wd in (('race', race, min(y_in, level + 0.6), level, 3.0), ('tail', tail, level, y_tl, 2.5)):
        if Q_ is None: print(f'{nm_}: no route'); continue
        Q_, Ln = thin(Q_); g_ = np.array([TER.height(*q) for q in Q_])
        ys = y0_ + (y1_ - y0_) * np.r_[0, np.cumsum(np.hypot(*np.diff(Q_, axis=0).T))] / Ln
        ys = np.minimum(ys, g_ - 0.25); ys = np.minimum.accumulate(ys)          # under the ground, stepping down only
        # the builtin cuts (width - 10) / 2 m each side, so a 3 m ribbon cut nothing and its water lay under the ground
        # (punchlist 72b, "no inlet and outlet"): 12 m wide, cutting 1 m each side 0.6 m under the water, the 6 m falloff
        # the banks; the water shows some 5-7 m wide
        still(f"lake-{C['town']}-pond-{nm_}", Q_, ys, 12.0, yoff=-0.6)
        print(f'{nm_:5s} {Ln:4.0f} m, water {ys[0]:.2f} -> {ys[-1]:.2f}, ground over the water {np.min(g_ - ys):.2f}..{np.max(g_ - ys):.2f} m')
else:
    # ---- a dry log deck along R1 (punchlist 70: no creek within 1 km): decks every 25 m, their foot 2.6 m from R1 ----
    dk = feat['log deck']; d_s, d_off = s_off((dk['x'], dk['z'])); L = dk['w']
    for i, s_c in enumerate(np.arange(d_s - L / 2 + 6, d_s + L / 2 - 5, 25.0)):   # every 25 m (author 2026-12-17: half as dense)
        xz = at(s_c, d_off); h, lo, hi = ground(at(s_c, d_off + 3.4), (5.7, 3.4), B - 90)
        out[pf + f'log-deck-{i + 1}'] = prop('dibujaron/ws-logging-deck', xz, B - 90, h)
    print(f'log deck: {i + 1} piles along R1, s {d_s - L / 2:.0f}..{d_s + L / 2:.0f}')
# ---- the enginehouse over the engine track's end: single stall on its centre line (local X 0), doors at local Z 0 ----
eng = [t for t in json.load(open(os.path.join(HERE, C['dir'], 'engine.json')))['tracks'] if 'enginehouse' in t['name']][0]
deg = {}
for v in S.values():
    for k in (v['a'], v['b']): deg[k] = deg.get(k, 0) + 1
EP = np.array(eng['points'])
k_end = min((k for k in N if k.startswith(f"N-yd-{C['eng']}-") and deg.get(k) == 1),
            key=lambda k: math.hypot(N[k]['position'][0] - EP[-1, 0], N[k]['position'][2] - EP[-1, 1]))
q = np.array(N[k_end]['position']); d = EP[-1] - EP[-4]; d = d / np.linalg.norm(d)
yaw_e = math.degrees(math.atan2(-d[0], -d[1])) % 360   # local +Z (out of the doors) back along the track
door = np.array([q[0], q[2]]) - d * a.inside
out[f"uw-svc-{C['town']}-enginehouse"] = {**prop('dibujaron/ws-enginehouse-1', door, yaw_e, float(q[1])), 'folder': 'Fuw-service'}
print(f'house  doors {a.inside:.0f} m back from {k_end}, yaw {yaw_e:.1f}')
old = [k for k in M['objects'] if k.startswith(pf) or k.startswith(f"lake-{C['town']}-pond-") or k == f"uw-svc-{C['town']}-enginehouse"]
print(f'{len(out)} objects ({len(old)} old replaced)')
if a.write:
    for k in old: del M['objects'][k]
    M['objects'].update(out)
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
