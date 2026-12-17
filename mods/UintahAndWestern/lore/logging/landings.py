"""Props at the low-yield landings (punchlist 66): a gin-pole jammer and two cold decks beside each landing stub, on
the side away from its parent line, keyed lt-<key>-* so src/Progression.cs shows them with the landing's milestone.

usage (from the mod folder): python lore/logging/landings.py [--write]
The jammer's mast stands 4 m from the stub's centre with its boom (+z) over the track, a third of the way along the
stub's clear track; the decks' track-side foot 2.6 m from the centre (as the mill's log decks), past it. Heights: the
stub's formation (rail - 0.45 m), so the props' foundations cut a bench level with the track (punchlist 78b, author
2026-12-17: on the ground's median a hillside landing stood its decks on a raised pad above the rails).
"""
import argparse, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt

LANDINGS = {  # key: (landing siding name, parent line tag)
    'lgmesa': ('lgh-mesa', 'lgh3'), 'lgpoint': ('lgh-point', 'lgh4'),
    'lgupmor': ('lgm-upmor', 'lgm3'), 'lgrend': ('lgm-ridgend', 'lgm4'),
    # punchlist 78d (author, 2026-12-17: "2-3x as much logging track ... about 1.5x as many camps total, spread out")
    'lgpine': ('lgh-pine', 'lgh5'), 'lgwolf': ('lgh-wolf', 'lgh6'),
    'lgbduck': ('lgm-brownduck', 'lgm5'), 'lgyell': ('lgm-yellowstone', 'lgm6'),
}
ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
TER = rt.Terrain(os.path.join(ROOT, 'Terrain'))
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); O = M['objects']
def ground(xz, yaw, x0, x1, z0, z1):
    fz = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))]); fx = np.array([fz[1], -fz[0]])
    return float(np.median([TER.height(*(xz + fx * x + fz * z)) for x in np.linspace(x0, x1, 4) for z in np.linspace(z0, z1, 4)]))
def prop(ident, xz, yaw, y):
    return {'kind': 'Prop', 'identifier': ident, 'position': [round(float(xz[0]), 3), round(y, 3), round(float(xz[1]), 3)],
            'rotation': [0.0, round(yaw % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': 'Flt-logging'}
out = {}
for key, (sd, line) in LANDINGS.items():
    r3 = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', f'rail-sd-{sd}-00.npy')); r = r3[:, :2]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]
    def bench(s): return float(np.interp(s, L, r3[:, 2])) - 0.45  # the stub's formation
    par = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', f'rail-{line}.npy'))[:, :2]
    def at(s):
        p = np.array([np.interp(s, L, r[:, 0]), np.interp(s, L, r[:, 1])])
        d = np.array([np.interp(s + 2, L, r[:, 0]), np.interp(s + 2, L, r[:, 1])]) - np.array([np.interp(s - 2, L, r[:, 0]), np.interp(s - 2, L, r[:, 1])])
        d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        q = par[int(np.argmin(np.hypot(*(par - p).T)))]
        if n @ (q - p) > 0: n = -n                       # n: away from the parent line
        return p, d, n
    # the clear track: past the turnout (the last ~80 m)
    s_j = L[-1] - 80 + 80 / 3; p, d, n = at(s_j)
    yaw = math.degrees(math.atan2(-n[0], -n[1]))         # +z (the boom, the deck's track-side foot) toward the track
    xz = p + n * 4.0; out[f'lt-{key}-jammer'] = prop('dibujaron/ws-logging-jammer', xz, yaw, bench(s_j))
    for i, s_d in enumerate((s_j + 16, s_j + 30)):
        s_d = min(s_d, L[-1] - 6); p, d, n = at(s_d); yaw = math.degrees(math.atan2(-n[0], -n[1]))
        xz = p + n * 2.6; out[f'lt-{key}-deck-{i + 1}'] = prop('dibujaron/ws-logging-deck', xz, yaw, bench(s_d))
    print(f'{key}: stub {L[-1]:.0f} m, jammer at {s_j:.0f} m, decks at {s_j + 16:.0f}, {s_j + 30:.0f} m, side away from {line}')
old = [k for k in O if any(k.startswith(f'lt-{key}-') for key in LANDINGS)]
print(f'{len(out)} objects ({len(old)} old replaced)')
if a.write:
    for k in old: del O[k]
    O.update(out); M.setdefault('folders', {}).setdefault('Flt-logging', {'name': 'Logging landings'})
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
