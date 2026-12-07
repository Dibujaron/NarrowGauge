"""Write the located main line (lore/terrain-survey/mainline.json) into Data/Map.json as track.

The survey works in the game's own frame (x east, z north, metres about the Terrain.json
origin), so positions copy straight across. The game draws each segment as a cubic Bezier
from its two nodes' positions and headings (Track.TrackSegment.ComputeBezierHandles), so a
node every --step metres with the alignment's heading and grade reproduces the curves.

- Node rotation: [pitch, yaw, 0] degrees; yaw is the bearing clockwise from north, pitch is
  negative going uphill (Unity's x rotation tips the forward vector down).
- Segments whose fill is over --trestle metres get the Bridge flag (2): the game's
  AutoTrestle builds a timber trestle under them. Bridges are all timber (author, 2026-12-06).
- Fits the grade line to the game's own terrain where its tiles are fetched (the survey used
  30 m data), and lifts it --lift m onto a roadbed.
- Sets "narrowGauge": {"default": "3ft"} (the NarrowGauge base mod).
- Only writes track where the terrain tiles are fetched (--anywhere to override): the
  game crashed loading 117 km of track with no ground under most of it.
- Node and segment ids carry a hash: N-ml-<4 hex>-<index>. The game collects segments by
  walking the nodes in id order (TrackDescriptorBuilder.Build), and
  puts each one's masks into an AABB tree (Core.AABBTree) that never rebalances and inserts
  recursively; loaded in order along the line, the tree went ~2,300 deep and the game died of
  a native stack overflow at segment 930 (2026-12-06; hashing only the segment ids did not
  help). Hashed node ids load in effectively random order: depth 22 in simulation.
- Replaces any earlier main-line nodes and segments (ids starting N-ml / S-ml); keeps the rest
  of Map.json (the river, anything placed in the editor).

usage: python tools/mainline_to_map.py [--step 50] [--trestle 10] [--km 0 117] [--root .]
"""
import argparse, hashlib, json, math, os
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.join(os.path.dirname(__file__), '..'))
ap.add_argument('--step', type=float, default=50, help='node spacing (m)')
ap.add_argument('--trestle', type=float, default=10, help='fill height (m) above which a segment is a bridge')
ap.add_argument('--km', type=float, nargs=2, default=(0, 1e9), help='only this stretch (km from Wellington)')
ap.add_argument('--lift', type=float, default=0.6, help='roadbed: raise the rail this far above the surveyed grade line (m)')
ap.add_argument('--anywhere', action='store_true', help='also write track where no terrain tile is fetched (the game crashed on that, 2026-12-06)')
a = ap.parse_args()

m = json.load(open(os.path.join(a.root, 'lore', 'terrain-survey', 'mainline.json')))
x, z, e, g, K = (np.array(m[k], float) for k in ('x', 'z', 'rail', 'ground', 'km'))
L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
sel = (K >= a.km[0]) & (K <= a.km[1]); i0, i1 = np.argmax(sel), len(sel) - np.argmax(sel[::-1]) - 1
q = np.r_[np.arange(L[i0], L[i1], a.step), L[i1]]
if len(q) > 2 and q[-1] - q[-2] < a.step / 2: q = np.delete(q, -2)
X, Z, E, G = (np.interp(q, L, v) for v in (x, z, e, g))
# heading and grade from the dense line around each node (central difference over +-10 m)
d = 10.0
xa, za, ea = (np.interp(np.clip(q - d, L[0], L[-1]), L, v) for v in (x, z, e))
xb, zb, eb = (np.interp(np.clip(q + d, L[0], L[-1]), L, v) for v in (x, z, e))
yaw = np.degrees(np.arctan2(xb - xa, zb - za)) % 360
pitch = -np.degrees(np.arctan2(eb - ea, np.hypot(xb - xa, zb - za)))

mp = os.path.join(a.root, 'Data', 'Map.json')
M = json.load(open(mp, encoding='utf-8'))
gr = M.setdefault('graph', {})
for k in ('groups', 'nodes', 'segments', 'turntables'): gr.setdefault(k, {})
gr['nodes'] = {k: v for k, v in gr['nodes'].items() if not k.startswith('N-ml')}
gr['segments'] = {k: v for k, v in gr['segments'].items() if not k.startswith('S-ml')}
tiles = {(t['x'], t['y']) for t in json.load(open(os.path.join(a.root, 'Terrain', 'Terrain.json')))['tiles']}
def on_terrain(px, pz, pad=100):   # the node and the ground around it are fetched
    return all((int((px + dx) // 500), int((pz + dz) // 500)) in tiles for dx in (-pad, pad) for dz in (-pad, pad))
ok = np.array([a.anywhere or on_terrain(X[j], Z[j]) for j in range(len(q))])
# The survey's ground is 30 m Copernicus; the game's is finer lidar, a few metres different.
# Shift the grade line by the smoothed difference (over about 300 m, so the grade stays even)
# where the game's tiles exist, then lift it onto a roadbed.
import sys; sys.path.insert(0, os.path.dirname(__file__)); import rrterrain as rt
from scipy.ndimage import gaussian_filter1d
T = rt.Terrain(os.path.join(a.root, 'Terrain'))
dg = np.array([T.height(X[j], Z[j]) - G[j] if on_terrain(X[j], Z[j], 0) else np.nan for j in range(len(q))])
have = ~np.isnan(dg)
if have.any():
    dg = np.interp(np.arange(len(q)), np.flatnonzero(have), dg[have])
    E = E + gaussian_filter1d(dg, 300 / a.step / 2, mode='nearest'); G = G + dg
E = E + a.lift
pitch = -np.degrees(np.arctan(np.gradient(E, q)))
ids = []
for j in range(len(q)):
    nid = f"N-ml-{hashlib.md5(('N' + str(j)).encode()).hexdigest()[:4]}-{j:05d}"; ids.append(nid)
    if not ok[j]: continue
    gr['nodes'][nid] = {'position': [round(X[j], 3), round(E[j], 3), round(Z[j], 3)],
                        'rotation': [round(pitch[j], 3), round(yaw[j], 3), 0.0]}
nb = 0
for j in range(len(q) - 1):
    if not (ok[j] and ok[j + 1]): continue
    mid = (q[j] + q[j + 1]) / 2
    fill = max(np.interp(mid, L, e) - np.interp(mid, L, g), E[j] - G[j], E[j + 1] - G[j + 1])
    seg = {'a': ids[j], 'b': ids[j + 1]}
    if fill > a.trestle: seg['flags'] = 2; nb += 1
    gr['segments'][f"S-ml-{hashlib.md5(str(j).encode()).hexdigest()[:4]}-{j:05d}"] = seg
M.setdefault('narrowGauge', {})['default'] = '3ft'
json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2)
nseg = int(np.sum(ok[:-1] & ok[1:]))
if have.any(): d = (E - G)[have]; print(f'rail above game ground at the nodes: min {d.min():.1f}, median {np.median(d):.1f}, max {d.max():.1f} m')
print(f'{mp}: {ok.sum()} nodes, {nseg} segments ({nseg * a.step / 1000:.1f} km of {(q[-1] - q[0]) / 1000:.1f} km on fetched terrain), {nb} bridge segments')
