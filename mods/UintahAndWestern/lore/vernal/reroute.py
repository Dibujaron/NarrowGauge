"""Vernal reroute (author, 2026-12-13): after the freight house siding the line turns north and follows the town grid,
instead of running on north-east to the old station point at Main and Vernal Avenue and looping back north-north-west
(the "big weird U"). Replaces the Vernal Sub's track beyond N-vs-a635-071150 (the house track's north switch) and the
Uinta line's first 1,150 m with:

    a 120 m radius left curve (43.7 -> 0 deg), a straight due north up Vernal Avenue (street running through town),
    a 300 m radius left curve (0 -> 346.4 deg) and a straight onto the old line at N-vu-5218-001150.

Ids continue the Vernal Sub's chainage from 71,150 m (N-vs-<hash>-<metres>, as tools/mainline_to_map.py makes them);
the Uinta line keeps its own ids beyond the join. The rail curve (x, z, rail, flag every metre) is spliced into
lore/terrain-survey/rail-vs.npy and rail-vu.npy for tools/roadbed.py; the rail follows the ground smoothed over ~160 m
plus the 0.6 m roadbed lift, tilted onto both end nodes.

Also moves the station into town (author: the old depot at the passing siding was "way outside of town"): the depot
industry, the uw-tp-vernal area, the /tp spawn and node, and the passenger platform span (west side of the north
straight, just south of Main Street, beside the freight house).

RE-APPLY after any tools/mainline_to_map.py run of the Vernal Sub or the Uinta line (--tag vs / vu): they are laid from
the optimizer's lines (branches/vernal-lo.json, vernal-hi.json), which still end in the U.

usage (from the mod folder): python lore/vernal/reroute.py [--write]
"""
import os, sys, json, math, hashlib, argparse
import numpy as np
from scipy.ndimage import gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8'))
G = M['graph']; N = G['nodes']; S = G['segments']
A_ID, B_ID = 'N-vs-a635-071150', 'N-vu-5218-001150'
A = np.array(N[A_ID]['position']); B = np.array(N[B_ID]['position'])
yawA = N[A_ID]['rotation'][1]; yawB = N[B_ID]['rotation'][1]
CH0 = 71150.0

# ---- the alignment, every metre -----------------------------------------------------------------------------------
R1, R2 = 120.0, 300.0
def arc(p, yaw, R, dyaw, step=1.0):
    """Points along a circular arc from p (x, z) heading yaw (deg), turning dyaw deg (negative: left)."""
    n = max(2, int(round(abs(math.radians(dyaw)) * R / step)) + 1); out = []
    for t in np.linspace(0, 1, n):
        th = math.radians(yaw + dyaw * t); th0 = math.radians(yaw)
        sgn = 1 if dyaw > 0 else -1
        out.append((p[0] + sgn * R * (math.cos(th0) - math.cos(th)), p[1] + sgn * R * (math.sin(th) - math.sin(th0))))
    return np.array(out)
c1 = arc((A[0], A[2]), yawA, R1, -yawA)                  # to due north
xN = c1[-1, 0]
d2 = math.radians(yawB); uB = np.array([math.sin(d2), math.cos(d2)])
t = (xN - B[0]) / uB[0]; PI = np.array([B[0], B[2]]) + t * uB          # where the north straight meets the old line's tangent
T2 = R2 * math.tan(math.radians((360 - yawB) / 2))
s1 = np.c_[np.full(2, xN), [c1[-1, 1], PI[1] - T2]]
c2 = arc((xN, PI[1] - T2), 0.0, R2, yawB - 360)
s2 = np.array([c2[-1], [B[0], B[2]]])
def dense(P, step=1.0):
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, L[-1], max(2, int(round(L[-1] / step)) + 1))
    return np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]
P = np.vstack([c1, dense(s1)[1:], c2[1:], dense(s2)[1:]])
L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
print(f'new line {L[-1]:.0f} m: curve R{R1:.0f} to x {xN:.1f}, north to z {PI[1] - T2:.0f}, curve R{R2:.0f}, straight {np.hypot(*(s2[1] - s2[0])):.0f} m to {B_ID}')
miss = np.hypot(*(c2[-1] - s2[0])); assert miss < 0.5

# ---- the rail: ground smoothed, lifted, eased onto the end nodes ---------------------------------------------------
T = rrterrain.Terrain(os.path.join(ROOT, 'Terrain'))
g = np.array([T.height(x, z) for x, z in P])
y = gaussian_filter1d(g, 80.0, mode='nearest') + 0.6
y += (A[1] - y[0]) * (1 - L / L[-1]) + (B[1] - y[-1]) * L / L[-1]      # onto both end nodes, spread over the whole line
grade = np.diff(y) / np.diff(L)
print(f'rail {y.min():.1f}-{y.max():.1f} m, steepest {100 * np.abs(gaussian_filter1d(grade, 10)).max():.2f}%, ground miss {np.abs(y - 0.6 - g).max():.1f} m')

# ---- nodes and segments --------------------------------------------------------------------------------------------
def nid(tag, v): return f"N-{tag}-{hashlib.md5(('N' + str(int(round(v)))).encode()).hexdigest()[:4]}-{int(round(v)):06d}"
def sid(tag, v): return f"S-{tag}-{hashlib.md5(str(int(round(v))).encode()).hexdigest()[:4]}-{int(round(v)):06d}"
def ch(i): return int(i.rsplit('-', 1)[1])
old_n = [k for k in N if (k.startswith('N-vs-') and ch(k) > CH0) or (k.startswith('N-vu-') and ch(k) < 1150)]
old_s = [k for k, v in S.items() if v['a'] in old_n or v['b'] in old_n]
foreign = [k for k in old_s if not k.startswith(('S-vs-', 'S-vu-'))]
assert not foreign, f'other track joins the old line: {foreign}'
# stations every ~25 m on the curves, ~50 m on the straights
curv = np.r_[0, np.abs(np.diff(np.unwrap(np.arctan2(*np.gradient(P, axis=0).T))))]
st = [0]
for i in range(1, len(P) - 1):
    gap = L[i] - L[st[-1]]
    if gap >= (25 if curv[max(0, i - 3):i + 4].max() > 1e-4 else 50): st.append(i)
if L[-1] - L[st[-1]] < 15: st.pop()
st.append(len(P) - 1)
ids = [A_ID] + [nid('vs', CH0 + L[i]) for i in st[1:-1]] + [B_ID]
newN = {}
for k, i in zip(ids[1:-1], st[1:-1]):
    j0, j1 = max(0, i - 2), min(len(P) - 1, i + 2)
    yaw = math.degrees(math.atan2(P[j1, 0] - P[j0, 0], P[j1, 1] - P[j0, 1])) % 360
    pitch = -math.degrees(math.atan((y[j1] - y[j0]) / (L[j1] - L[j0])))
    newN[k] = {'position': [round(P[i, 0], 3), round(y[i], 3), round(P[i, 1], 3)], 'rotation': [round(pitch, 3), round(yaw, 3), 0.0]}
newS = {sid('vs', CH0 + L[st[k]]): {'a': ids[k], 'b': ids[k + 1]} for k in range(len(ids) - 1)}
print(f'removes {len(old_n)} nodes and {len(old_s)} segments; adds {len(newN)} nodes and {len(newS)} segments')

# ---- the station in town ------------------------------------------------------------------------------------------
# platform: the north straight from 30 m past the curve to 100 m on (the depot's west side, south of Main Street)
s_c1 = R1 * math.radians(yawA)
plat0, plat1 = s_c1 + 8.0, s_c1 + 78.0
def loc(sv, end):
    """A span end on the new segments: 'S-id|a|metres from a' (as stations_to_map writes them)."""
    for k in range(len(ids) - 1):
        la, lb = L[st[k]], L[st[k + 1]]
        if la <= sv <= lb: return f'{sid("vs", CH0 + la)}|{end}|{(sv - la if end == "a" else lb - sv):.3f}'
DEPOT = np.array([xN - 14.0, np.interp(s_c1 + 43.0, L, P[:, 1])])     # the depot's middle, west of the platform
print(f'depot at ({DEPOT[0]:.0f}, {DEPOT[1]:.0f}); platform {plat0:.0f}-{plat1:.0f} m along the new line')
y_dep = float(np.interp(s_c1 + 43.0, L, y))

if a.write:
    M = json.load(open(mp, encoding='utf-8')); G = M['graph']; N = G['nodes']; S = G['segments']   # fresh
    for k in old_s: S.pop(k, None)
    for k in old_n: N.pop(k, None)
    N.update(newN); S.update(newS)
    st_ = M['ops']['stations']['vernal']['passengerStop']
    st_['trackSpans'] = {'vernal-platform': [loc(plat0, 'a'), loc(plat1, 'b')]}
    ar = M['ops']['areas']['uw-tp-vernal']; ar['position'] = [round(DEPOT[0], 2), round(y_dep - 1.0, 2), round(DEPOT[1], 2)]
    ar['industries']['uw-vernal-depot']['position'] = [round(DEPOT[0], 2), round(y_dep, 2), round(DEPOT[1], 2)]
    sp = [round(xN - 6.0, 2), round(y_dep + 1.0, 2), round(DEPOT[1], 2)]
    M['spawns']['vernal'] = {'position': sp, 'rotation': [0.0, 0.0, 0.0]}
    N['vernal'] = {'position': sp, 'rotation': [0.0, 0.0, 0.0]}
    tmp = mp + '.tmp'; json.dump(M, open(tmp, 'w', encoding='utf-8', newline='\n'), indent=2); os.replace(tmp, mp)
    # the rail curves for roadbed.py
    rv = os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-vs.npy'); Rv = np.load(rv)
    k = int(np.hypot(Rv[:, 0] - A[0], Rv[:, 1] - A[2]).argmin())
    Rv = np.vstack([Rv[:k], np.c_[P, y, np.zeros(len(P))].astype(Rv.dtype)]); np.save(rv, Rv)
    ru = os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-vu.npy'); Ru = np.load(ru)
    k = int(np.hypot(Ru[:, 0] - B[0], Ru[:, 1] - B[2]).argmin()); np.save(ru, Ru[k + 1:])
    print(f'{mp}: written; rail-vs.npy and rail-vu.npy spliced')
