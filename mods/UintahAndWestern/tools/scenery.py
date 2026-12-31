"""Scenery for a site: dirt streets (the game's road builtin) and props placed to face them, checked against the track.

Used by a site's town script (lore/wellington/town/town.py and later others). A town script builds a Scene: streets
as centreline polylines, props placed in rows along them, then checks and writes them to Data/Map.json as objects
keyed '<prefix>-*' (only those are replaced on a rerun).

Game facts this relies on (decompiled 2026-12-11, Railroader.dll / Map.Runtime.dll):
- A road is Builtin 'road' (Game.Builtins.SplineLoftBuiltin -> Map.Runtime.MaskComponents.RiverPath, Road style). Its
  points are relative to the object's position; each point's rotation is [pitch, heading, 0] and sets the Bezier handle
  directions (a point's handle points along its heading; the next point's is turned 180). The ground is blended to the
  spline (+ yOffset) over the width with a 20 m falloff (HeightmapModifierKind.Roadbed, cut depth 0.5), painted Built
  over width + 3 and Dirt over the width. renderMesh false draws no road mesh, only the dirt: a dirt street.
- Level crossings: on the base map, road surfaces sit about 0.1 m below the track nodes' height (nc-bryson-terrain).
- A prop's own foundation (RectangleMapMask, enableSetHeight) flattens the ground at the prop's height. Props without
  one (most of Western Structures' town and farm buildings, the base game's barn) get a RectangleMask object with flattenHeightmap (HeightmapModifierKind.BlendHeight
  to the mask's height), biome Built and cutTrees.
- A mask's biomeClass stamps that land-cover class (Map.Runtime MaskTarget.Biome): 80 Built for pads, 50 Trees for
  street trees and parks (Trees grows only poplars under the code mod, as creek_trees.py notes).
- Creeks (tools/creeks_all.py traces, lore/terrain-survey/creeks*/*.npy: x, water y, z, width, area) are river
  builtins that carve a bed width - 10 m wide with a 6 m falloff, so they disturb the ground (width - 10) / 2 + 6 m
  either side of the centreline. A street there fills the bed in: streets stop at the banks and a bridge prop spans it.
- Unity yaw turns local +Z to world bearing yaw (x east, z north): local (lx, lz) -> (lx cos y + lz sin y, -lx sin y + lz cos y).
"""
import json, math, os, sys
import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import rrterrain as rt
import zlib


def owned_elsewhere(obj):
    """An object under a scene's prefix that another tool writes, so a scene's rewrite keeps it: the station agent
    (tools/stations_to_map.py keys it '<depot id>-agent' so it hides and shows with a branch town). A town re-run once
    dropped Vernal's agent this way (playthrough 1, 2026-12-20), and Myton's went the same way on a re-run of its
    buildings. Parked vehicles and local roads under a town's prefix are still replaced: re-run those tools after a town."""
    return obj.get('builtinId') == 'station-agent'

CATALOG = json.load(open(os.path.join(ROOT, 'tools', 'props.json')))['props']
FRONT_BRG = {'+z': 0.0, '+x': 90.0, '-z': 180.0, '-x': 270.0}

def variant(ident, x, z, label=''):
    """A catalog entry with `variants` (the farm sheds, barns and tool houses, which stand by the hundred) is a family:
    pick one of its models from the prop's position, so a rerun picks the same. A labelled building takes the first."""
    v = CATALOG[ident].get('variants')
    if not v: return ident
    return v[0] if label else v[zlib.crc32(f'{round(x, 3):.3f},{round(z, 3):.3f}'.encode()) % len(v)]

def brg(dx, dz): return math.degrees(math.atan2(dx, dz)) % 360
def unit(b): return np.array([math.sin(math.radians(b)), math.cos(math.radians(b))])
def rot(lx, lz, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.array([lx * c + lz * s, -lx * s + lz * c])


# ---- track --------------------------------------------------------------------------------------------------------
class Track:
    """The map's track near a box, as game curves sampled every ~1 m: (x, y, z) points, and the segment each is on."""
    def __init__(self, M, box, pad=200.0):
        x0, z0, x1, z1 = box
        N = M['graph']['nodes']; pts, sid = [], []
        def fwd(n):
            p, y = map(math.radians, n['rotation'][:2])
            return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
        def ang(u, v): return math.degrees(math.acos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
        for k, s in M['graph']['segments'].items():
            a, b = N.get(s['a']), N.get(s['b'])
            if not a or not b: continue
            A, B = np.array(a['position'], float), np.array(b['position'], float)
            if not (x0 - pad < min(A[0], B[0]) and max(A[0], B[0]) < x1 + pad and z0 - pad < min(A[2], B[2]) and max(A[2], B[2]) < z1 + pad):
                continue
            v = B - A; m = np.linalg.norm(v)
            if m < 1e-6: continue
            u = v / m; ta, tb = fwd(a), fwd(b)           # Track.TrackSegment.ComputeBezierHandles, as yard_to_map
            ta = ta if np.dot(ta, v) >= 0 else -ta; tb = tb if np.dot(tb, -v) >= 0 else -tb
            n1, n2 = ang(ta, u), ang(tb, -u); n3 = n1 + n2
            lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
            c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
            skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
            p1 = A + ta * m * (f + skew); p2 = B + tb * m * (f - skew)
            t = np.linspace(0, 1, max(2, int(m) + 1))[:, None]
            C = (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B
            pts.append(C); sid += [k] * len(C)
        # Turntable pits count as track: the game's pit model reaches 18.3 m from the centre (sharedassets5, Pit_LOD0),
        # so a prop's clearance from track keeps it out of the pit too (2026-12-14: a Dyer cabin landed in the moved pit).
        for k, t in (M['graph'].get('turntables') or {}).items():
            c = np.array(t['position'], float)
            if not (x0 - pad < c[0] < x1 + pad and z0 - pad < c[2] < z1 + pad): continue
            g = np.arange(-18.0, 18.01, 1.0)
            gx, gz = np.meshgrid(g, g); m = gx ** 2 + gz ** 2 <= 18.3 ** 2
            C = np.c_[c[0] + gx[m], np.full(m.sum(), c[1]), c[2] + gz[m]]
            pts.append(C); sid += [k] * len(C)
        self.P = np.vstack(pts); self.sid = np.array(sid)
        self.tree = cKDTree(self.P[:, [0, 2]])
    def dist(self, xz):
        d, i = self.tree.query(np.atleast_2d(xz)); return d, self.P[i]


# ---- ground -------------------------------------------------------------------------------------------------------
class Ground:
    def __init__(self, terrain_dir=None):
        self.T = rt.Terrain(terrain_dir or os.path.join(ROOT, 'Terrain'))
    def h(self, x, z): return float(self.T.height(float(x), float(z)))
    def hs(self, xz): return np.array([self.h(x, z) for x, z in xz])


# ---- the scene ----------------------------------------------------------------------------------------------------
class Scene:
    def __init__(self, prefix, box, M=None):
        self.prefix = prefix; self.box = box
        self.M = M or json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))
        self.track = Track(self.M, box); self.ground = Ground(); self._creeks(box)
        self.streets = {}; self.props = []; self.trees_ = []; self.problems = []; self.notes = []

    def _creeks(self, box, pad=100.0):
        import glob
        x0, z0, x1, z1 = box; pts = []
        for f in glob.glob(os.path.join(ROOT, 'lore', 'terrain-survey', 'creeks*', '*.npy')):
            q = np.load(f)
            if q.ndim != 2 or q.shape[1] < 4: continue
            m = (q[:, 0] > x0 - pad) & (q[:, 0] < x1 + pad) & (q[:, 2] > z0 - pad) & (q[:, 2] < z1 + pad)
            if not m.any(): continue
            q = q[m]                                              # densify to ~1 m
            L = np.r_[0, np.cumsum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])))]
            ss = np.arange(0, L[-1] + 0.01, 1.0) if L[-1] > 0 else np.array([0.0])
            pts.append(np.c_[np.interp(ss, L, q[:, 0]), np.interp(ss, L, q[:, 2]), (np.interp(ss, L, q[:, 3]) - 10) / 2 + 6])
        self.creek = np.vstack(pts) if pts else np.zeros((0, 3))
        self.creek_tree = cKDTree(self.creek[:, :2]) if len(self.creek) else None

    def creek_gap(self, xz):
        """Distance from each point to the edge of the nearest creek's disturbed band (negative: inside it)."""
        if self.creek_tree is None: return np.full(len(np.atleast_2d(xz)), np.inf)
        d, i = self.creek_tree.query(np.atleast_2d(xz)); return d - self.creek[i, 2]

    def creek_line(self, z0=None, z1=None, x0=None, x1=None):
        """The creek centreline points in a window, ordered along the creek."""
        c = self.creek; m = np.ones(len(c), bool)
        if z0 is not None: m &= (c[:, 1] >= min(z0, z1)) & (c[:, 1] <= max(z0, z1))
        if x0 is not None: m &= (c[:, 0] >= min(x0, x1)) & (c[:, 0] <= max(x0, x1))
        return c[m]

    def bridge(self, key_a, key_b, label='Bridge', ident='dibujaron/ws-road-bridge-14', deck=0.0, folder='Streets', cap=1.0):
        """A bridge between the end of street key_a and the start of street key_b (the same street, split at a
        creek): the prop spans the gap, level, and both street ends are held at its deck height."""
        A_, B_ = self.streets[key_a]['P'][-1], self.streets[key_b]['P'][0]
        mid = (A_ + B_) / 2; yaw = brg(*(B_ - A_))
        y = max(self.ground.h(*A_), self.ground.h(*B_))
        self.streets[key_a]['hold_end'] = y; self.streets[key_b]['hold_start'] = y
        # butt caps at the deck ends: a round road end blends 20 m out (roadbed falloff) and, applied after the river
        # builtin's Min cut (heightmap modifier order 1 over 0), fills the creek's channel under the bridge
        A = self.streets[key_a]; B = self.streets[key_b]
        A['ends'] = (A['ends'][0], cap); B['ends'] = (cap, B['ends'][1])
        p = self.prop(ident, float(mid[0]), float(mid[1]), yaw, label=label, folder=folder, clear=3.0, y=y - deck, pad=False, street_ok=True)
        p['water_ok'] = True; p['bridge_gap'] = float(np.hypot(*(B_ - A_)))
        return p

    # streets ---------------------------------------------------------------------------------------------------
    def street(self, key, name, pts, width, folder='Streets', ends=(0.0, 0.0), plaza=False, running=False, mesh=False):
        """A dirt street along a polyline (x, z). ends: butt-cap falloff (m) at the first / last point, for dead ends.
        running: the track runs down the street (street running): wherever the street is near track its surface follows
        the rails' height (rail - 0.1 m) point by point, and the track-clearance check is waived for it."""
        P = np.array(pts, float)
        seg = np.hypot(*np.diff(P, axis=0).T); s = np.r_[0, np.cumsum(seg)]
        self.streets[key] = dict(key=key, name=name, P=P, s=s, width=width, folder=folder, ends=ends, plaza=plaza,
                                 running=running, mesh=mesh)
        return self.streets[key]

    def at(self, key, s):
        """Point and unit direction at distance s along a street's polyline."""
        st = self.streets[key]; P, S = st['P'], st['s']
        i = int(np.clip(np.searchsorted(S, s) - 1, 0, len(P) - 2))
        t = (s - S[i]) / (S[i + 1] - S[i]); d = (P[i + 1] - P[i]) / (S[i + 1] - S[i])
        return P[i] + t * (P[i + 1] - P[i]), d

    def s_of(self, key, x=None, z=None):
        """Distance along a street to the point nearest a given x (or z)."""
        st = self.streets[key]; ss = np.arange(0, st['s'][-1], 0.25)
        q = np.array([self.at(key, v)[0] for v in ss])
        return float(ss[np.argmin(np.abs(q[:, 0] - x) if x is not None else np.abs(q[:, 1] - z))])

    def _road_object(self, st):
        P, S, w = st['P'], st['s'], st['width']
        L = S[-1]; ss = np.arange(0, L, 1.0); ss = np.r_[ss, L]
        Q = np.array([self.at(st['key'], v)[0] for v in ss])
        g = self.ground.hs(Q)
        k = max(1, int(15 / 1.0)); ker = np.ones(2 * k + 1) / (2 * k + 1)        # ~30 m running mean of the ground
        y = np.convolve(np.r_[[g[0]] * k, g, [g[-1]] * k], ker, mode='valid')
        # level crossings: road centre within half the width + 1 m of a rail: hold the crossing level at rail - 0.1
        d, R = self.track.dist(Q)
        near = d < w / 2 + 2.5
        cross = []
        if near.any():
            idx = np.flatnonzero(near); runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
            for r in runs:
                ry = float(np.mean(R[r, 1])) - 0.1; a, b = ss[r[0]], ss[r[-1]]
                cross.append((a, b, ry))
                if st.get('running'):                                            # follow the rails, smoothed over ~9 m
                    yr = R[r, 1] - 0.1; k9 = min(4, (len(yr) - 1) // 2)
                    if k9 > 0: yr = np.convolve(np.r_[[yr[0]] * k9, yr, [yr[-1]] * k9], np.ones(2 * k9 + 1) / (2 * k9 + 1), 'valid')
                    ya, yb = float(yr[0]), float(yr[-1])
                else: yr = None; ya = yb = ry
                for j, v in enumerate(ss):                                       # ramp 12 m either side
                    if a <= v <= b: y[j] = ry if yr is None else yr[j - r[0]]
                    elif a - 12 < v < a: f = (a - v) / 12; y[j] = ya * (1 - f) + y[j] * f
                    elif b < v < b + 12: f = (v - b) / 12; y[j] = yb * (1 - f) + y[j] * f
        for which, v0 in (('hold_start', 0.0), ('hold_end', L)):          # pinned at a bridge deck, eased over 15 m (hold_ease)
            if st.get(which) is None: continue
            for j, v in enumerate(ss):
                f = abs(v - v0) / st.get('hold_ease', 15.0)
                if f < 1: y[j] = st[which] * (1 - f) + y[j] * f
        st['crossings'] = cross; st['y'] = (ss, y)
        # spline points: polyline vertices, every <= 25 m, and the crossing ramps' ends
        keep = set(S.round(2)) | set(np.arange(0, L, 25.0).round(2)) | {round(L, 2)}
        for a, b, _ in cross:
            for v in (a - 12, a, (a + b) / 2, b, b + 12):
                if 0 < v < L: keep.add(round(v, 2))
        ks = sorted(keep); pts = {}
        x0 = np.r_[self.at(st['key'], 0)[0], np.interp(0, ss, y)]
        origin = [round(x0[0], 3), round(float(x0[2]), 3), round(x0[1], 3)]
        for j, v in enumerate(ks):
            p, dvec = self.at(st['key'], v)
            # heading: the mean of the directions either side of a vertex, so corners round off
            pa, da = self.at(st['key'], max(v - 3, 0)); pb, db = self.at(st['key'], min(v + 3, L))
            hd = brg(*(pb - pa))
            yy = float(np.interp(v, ss, y)); dy = (np.interp(min(v + 3, L), ss, y) - np.interp(max(v - 3, 0), ss, y)) / max(min(v + 3, L) - max(v - 3, 0), 1e-6)
            pitch = -math.degrees(math.atan(dy)) % 360
            pts[f'p{j:03d}'] = {'position': [round(p[0] - origin[0], 3), round(yy - origin[1], 3), round(p[1] - origin[2], 3)],
                                'rotation': [round(pitch, 3), round(hd, 3), 0.0], 'width': w}
        par = {'points': pts, 'yOffset': -0.05, 'renderMesh': bool(st.get('mesh'))}   # mesh: the game's own road surface
        if st['ends'][0]: par['capFalloffStart'] = st['ends'][0]
        if st['ends'][1]: par['capFalloffEnd'] = st['ends'][1]
        return {'kind': 'Builtin', 'builtinId': 'road', 'position': origin, 'rotation': [0.0, 0.0, 0.0],
                'scale': [1.0, 1.0, 1.0], 'params': par}

    # props ------------------------------------------------------------------------------------------------------
    def prop(self, ident, x, z, yaw, label='', folder='Town', clear=4.0, y=None, parts=None, pad=None, street_ok=None, pitch=0.0):
        """A prop with its origin at (x, z), turned yaw. parts: extra (ident, dy) stacked at the same origin."""
        ident = variant(ident, x, z, label)
        c = CATALOG[ident]; lo, hi = np.array(c['min']), np.array(c['max'])
        for pid, _ in (parts or []):
            lo = np.minimum(lo, CATALOG[pid]['min']); hi = np.maximum(hi, CATALOG[pid]['max'])
        corners = np.array([rot(a, b, yaw) for a, b in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]) + [x, z]
        p = dict(id=ident, x=x, z=z, yaw=yaw % 360, label=label, folder=folder, clear=clear, poly=corners, lo=lo, hi=hi,
                 y=y, parts=parts or [], pad=(not c['foundation']) if pad is None else pad, street_ok=street_ok, pitch=pitch)
        self.props.append(p); return p

    def facing(self, ident, C, n, inset=0.0, turn=0.0, **kw):
        """Place a prop so the middle of its front face is at C (x, z) and it faces direction n (unit, world),
        turned a further `turn` degrees about that point (buildings a little off square)."""
        c = CATALOG[ident]; lo, hi = c['min'], c['max']; f = c['front']
        yaw = brg(*n) - FRONT_BRG[f] + turn
        if f == '+x': L = (hi[0], (lo[1] + hi[1]) / 2)
        elif f == '-x': L = (lo[0], (lo[1] + hi[1]) / 2)
        elif f == '+z': L = ((lo[0] + hi[0]) / 2, hi[1])
        else: L = ((lo[0] + hi[0]) / 2, lo[1])
        o = np.array(C, float) - rot(*L, yaw) - np.array(n) * inset
        return self.prop(ident, float(o[0]), float(o[1]), yaw, **kw)

    @staticmethod
    def frontage(ident):
        c = CATALOG[ident]; lo, hi = c['min'], c['max']
        return (hi[1] - lo[1]) if c['front'] in ('+x', '-x') else (hi[0] - lo[0])

    @staticmethod
    def depth(ident):
        c = CATALOG[ident]; lo, hi = c['min'], c['max']
        return (hi[0] - lo[0]) if c['front'] in ('+x', '-x') else (hi[1] - lo[1])

    def row(self, key, side, s0, items, setback, folder='Town', direction=1):
        """Props in a row along a street, fronts facing it. side 'L' or 'R' of the street's direction of travel;
        items: prop ids, numbers (gaps, m), or dicts {id, label, setback, back: [(id, lateral, behind)], parts}.
        Walks from s0 in the street's direction (direction=1) or against it (-1). Returns the s reached."""
        s = s0
        for it in items:
            if isinstance(it, (int, float)): s += direction * it; continue
            it = {'id': it} if isinstance(it, str) else it
            ident = it['id']; wdt = self.frontage(ident); sm = s + direction * wdt / 2
            p, d = self.at(key, sm)
            left = np.array([-d[1], d[0]])
            n = -left if side == 'L' else left                     # toward the street
            sb = it.get('setback', setback)
            C = p - n * sb
            self.facing(ident, C, n, label=it.get('label', ''), folder=folder, parts=it.get('parts'), turn=it.get('turn', 0.0))
            for b_ in it.get('back', []):                          # outbuildings behind: (id, lateral, behind[, turn])
                bid, lat, behind = b_[:3]; bt = b_[3] if len(b_) > 3 else 0.0
                Cb = C + np.array([d[0], d[1]]) * lat * direction - n * (behind + self.depth(ident))
                r_ = math.hypot(self.frontage(bid), self.depth(bid)) / 2   # an outbuilding is optional: none in a creek's bed
                if self.creek_gap([Cb])[0] < r_ + 2.0:                     # (2026-12-13, a Wellington barn stood in the creek)
                    self.notes.append(f'{bid} behind {ident} at ({Cb[0]:.0f}, {Cb[1]:.0f}) left out: creek'); continue
                self.facing(bid, Cb, n, folder=folder, turn=bt)
            s += direction * wdt
        return s

    # trees ------------------------------------------------------------------------------------------------------
    def trees(self, pts, width=3.0, label='Trees', folder='Trees', clear=5.0, biome=50, order=None, falloff=1.0):
        """A band of land cover Trees (poplars) along a polyline (x, z), width m wide: a row of street trees, or the
        edge of a park. Written as one RectangleMask per polyline leg (biomeClass 50, no flattening). order: the mask's
        stamp priority, if not the default (a road stamps Dirt at 3, so a band meant to show under a street needs 4).
        falloff: the mask's soft edge (m); 1 m drew a hard line along a street (2026-12-13)."""
        P = np.array(pts, float)
        for a, b in zip(P[:-1], P[1:]):
            L = float(np.hypot(*(b - a)))
            if L < 1: continue
            yaw = brg(*(b - a)); u = (b - a) / L; n = np.array([u[1], -u[0]]) * width / 2
            poly = np.array([a - n, b - n, b + n, a + n])
            self.trees_.append(dict(a=a, b=b, L=L, yaw=yaw, width=width, label=label, folder=folder, clear=clear, poly=poly,
                                   biome=biome, order=order, falloff=falloff))

    def street_trees(self, key, side, s0, s1, off=None, width=2.5, label='Street trees', biome=50):
        """Trees along one side of a street from s0 to s1, off m out from the centreline (default: 1.5 m beyond the
        edge). Breaks the row wherever it would come within 3 m of another street, 6 m of track or 1 m of a prop,
        so place the props first."""
        st = self.streets[key]; off = st['width'] / 2 + 1.5 + width / 2 if off is None else off
        sg = 1 if side == 'L' else -1
        other = []
        for k2, s2 in self.streets.items():
            if k2 == key: continue
            for v in np.arange(0, s2['s'][-1], 1.0): other.append((*self.at(k2, v)[0], s2['width'] / 2))
        O = np.array(other); otree = cKDTree(O[:, :2])
        from matplotlib.path import Path
        polys = [(np.array([q['x'], q['z']]), Path(q['poly'])) for q in self.props]
        ss = np.arange(min(s0, s1), max(s0, s1), 2.0); pts = []; keep = []
        for v in ss:
            p, d = self.at(key, v); q = p + sg * np.array([-d[1], d[0]]) * off; pts.append(q)
            ok = True
            for j in otree.query_ball_point(q, 20.0):
                if np.hypot(*(q - O[j, :2])) < O[j, 2] + 3 + width / 2: ok = False; break
            if ok and self.track.dist([q])[0][0] < 6 + width / 2: ok = False
            if ok and self.creek_gap([q])[0] < width / 2: ok = False
            if ok:
                for c, pth in polys:
                    if np.hypot(*(q - c)) < 40 and pth.contains_point(q, radius=2 + width): ok = False; break
            keep.append(ok)
        pts = np.array(pts); keep = np.array(keep)
        if not keep.any(): return
        idx = np.flatnonzero(keep); runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
        for r in runs:
            if len(r) < 4: continue
            q = pts[r]; keepi = [0]                                   # thin to corners and every ~25 m
            for i in range(1, len(q) - 1):
                d1 = q[i] - q[keepi[-1]]; d2 = q[i + 1] - q[i]
                turn = abs((math.degrees(math.atan2(d2[0], d2[1]) - math.atan2(d1[0], d1[1])) + 180) % 360 - 180)
                if np.hypot(*d1) >= 25 or turn > 3: keepi.append(i)
            keepi.append(len(q) - 1)
            self.trees(q[keepi], width, label, biome=biome)

    def fill(self, box, ok, cell=4.0, biome=30, label='Yards', folder='Yards'):
        """Land cover over every cell of box (x0, z0, x1, z1) where ok(x, z) holds, as few rectangles as it can:
        runs along x per row, grown down while the next row has the same run. For green yards between the streets."""
        x0, z0, x1, z1 = box; xs = np.arange(x0, x1, cell); zs = np.arange(z0, z1, cell)
        G = np.array([[ok(x + cell / 2, z + cell / 2) for x in xs] for z in zs])
        open_ = {}; rects = []
        for i, row in enumerate(G):
            runs = []
            if row.any():
                idx = np.flatnonzero(row); sp = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
                runs = [(r[0], r[-1]) for r in sp if len(r) >= 2]
            nxt = {}
            for r in runs:
                if r in open_: nxt[r] = open_.pop(r)
                else: nxt[r] = i
            for r, i0 in open_.items(): rects.append((r, i0, i - 1))
            open_ = nxt
        for r, i0 in open_.items(): rects.append((r, i0, len(zs) - 1))
        for (a, b), i0, i1 in rects:
            xa, xb = xs[a], xs[b] + cell; za, zb = zs[i0], zs[i1] + cell
            self.trees([((xa + xb) / 2, za), ((xa + xb) / 2, zb)], xb - xa, label, folder=folder, clear=0.0, biome=biome)
            self.trees_[-1]['fill'] = True
        return len(rects)

    # checks -----------------------------------------------------------------------------------------------------
    def check(self):
        P = self.problems
        def edge_pts(poly, step=0.5):
            out = []
            for i in range(4):
                a, b = poly[i], poly[(i + 1) % 4]; n = max(2, int(np.hypot(*(b - a)) / step) + 1)
                out.append(a + (b - a) * np.linspace(0, 1, n)[:, None])
            g = np.vstack(out)
            # and the inside, coarsely
            u, v = poly[1] - poly[0], poly[3] - poly[0]
            ii = np.linspace(0, 1, 6)
            inner = np.array([poly[0] + a * u + b * v for a in ii for b in ii])
            return np.vstack([g, inner])
        # streets clear of the track (edge at least 3 m from a rail centreline), except at their level crossings:
        # a street that comes near a track must cross it, not run alongside
        for k, st in self.streets.items():
            self._road_object(st)
            if st.get('running'): continue
            for v in np.arange(0, st['s'][-1], 1.0):
                if any(a - 12 <= v <= b + 12 for a, b, _ in st['crossings']): continue
                q, _ = self.at(k, v); d = self.track.dist([q])[0][0]
                if d < st['width'] / 2 + 3:
                    P.append(f"street {st['name']} at {v:.0f} m ({q[0]:.0f}, {q[1]:.0f}): edge {d - st['width'] / 2:.1f} m from track"); break
        for k, st in self.streets.items():                           # streets stay out of the creeks' beds
            Q = np.array([self.at(k, v)[0] for v in np.arange(0, st['s'][-1], 1.0)])
            if len(Q) == 0: continue
            g = self.creek_gap(Q) - st['width'] / 2
            ends = np.zeros(len(Q), bool); ends[:8] |= st.get('hold_start') is not None; ends[-8:] |= st.get('hold_end') is not None   # a bridge's approaches
            g[ends] = np.inf
            if g.min() < 0.5:
                j = int(np.argmin(g)); P.append(f"street {st['name']} at ({Q[j][0]:.0f}, {Q[j][1]:.0f}): {g[j]:.1f} m into a creek's bed")
        def sat(p1, p2, tol=0.05):
            for poly in (p1, p2):
                for i in range(2):
                    e = poly[(i + 1) % 4] - poly[i]; ax = np.array([-e[1], e[0]]) / np.hypot(*e)
                    a = p1 @ ax; b = p2 @ ax
                    if a.max() - tol <= b.min() or b.max() - tol <= a.min(): return False
            return True
        # street samples, for clearance
        SP = []
        for k, st in self.streets.items():
            for v in np.arange(0, st['s'][-1], 1.0):
                p, _ = self.at(k, v); SP.append((p[0], p[1], st['width'] / 2, k))
        if not SP: SP = [(1e9, 1e9, 0.0, '-')]                      # a scene without streets: one far-off dummy sample
        SPa = np.array([q[:3] for q in SP]); SPk = [q[3] for q in SP]; stree = cKDTree(SPa[:, :2])
        for i, p in enumerate(self.props):
            E = edge_pts(p['poly'])
            d, R = self.track.dist(E)
            if d.min() < p['clear']:
                P.append(f"{p['label'] or p['id']} at ({p['x']:.0f}, {p['z']:.0f}): {d.min():.1f} m from track (wants {p['clear']})")
            dd, jj = stree.query(E)
            gap = dd - SPa[jj, 2]
            if p.get('street_ok') is None and gap.min() < 0.5:
                P.append(f"{p['label'] or p['id']} at ({p['x']:.0f}, {p['z']:.0f}): in street {SPk[jj[np.argmin(gap)]]} ({gap.min():.1f} m)")
            for q in self.props[:i]:
                if np.hypot(p['x'] - q['x'], p['z'] - q['z']) > 80: continue
                if p.get('group') and p.get('group') == q.get('group'): continue
                if sat(p['poly'], q['poly']):
                    P.append(f"{p['label'] or p['id']} at ({p['x']:.0f}, {p['z']:.0f}) overlaps {q['label'] or q['id']}")
            if not p.get('water_ok'):
                cg = self.creek_gap(E).min()
                if cg < 2.0: P.append(f"{p['label'] or p['id']} at ({p['x']:.0f}, {p['z']:.0f}): {cg:.1f} m from a creek's bed")
            hs = self.ground.hs(E)
            if not np.isfinite(hs).all(): P.append(f"{p['id']} at ({p['x']:.0f}, {p['z']:.0f}): off the terrain")
            if p['y'] is None: p['y'] = float(np.median(hs))
            p['relief'] = float(hs.max() - hs.min())
            if p['relief'] > 1.5: self.notes.append(f"{p['label'] or p['id']} at ({p['x']:.0f}, {p['z']:.0f}): ground varies {p['relief']:.1f} m under it")
        # tree bands: clear of track, streets and buildings
        for t in self.trees_:
            if t.get('fill'): continue                               # fills are checked cell by cell when made
            E = edge_pts(t['poly'], 1.0)
            d, _ = self.track.dist(E)
            if d.min() < t['clear']:
                P.append(f"{t['label']} at ({t['a'][0]:.0f}, {t['a'][1]:.0f}): {d.min():.1f} m from track (wants {t['clear']})")
            dd, jj = stree.query(E); gap = dd - SPa[jj, 2]
            if t.get('order') is None and gap.min() < 0.3:          # a band with its own order is ground under a street
                P.append(f"{t['label']} at ({t['a'][0]:.0f}, {t['a'][1]:.0f}): in street {SPk[jj[np.argmin(gap)]]} ({gap.min():.1f} m)")
            for q in self.props:
                if np.hypot(*(np.mean(t['poly'], axis=0) - [q['x'], q['z']])) > t['L'] / 2 + 40: continue
                if sat(t['poly'], q['poly']):
                    P.append(f"{t['label']} at ({t['a'][0]:.0f}, {t['a'][1]:.0f}) overlaps {q['label'] or q['id']}"); break
        return P

    # output -----------------------------------------------------------------------------------------------------
    def objects(self):
        objs = {}; folders = {}
        def folder(name):
            top = f'F{self.prefix}'; folders.setdefault(top, {'name': self.prefix_name})
            if not name: return top
            fid = f'F{self.prefix}-{name.lower()}'; folders.setdefault(fid, {'name': name, 'parent': top}); return fid
        for k, st in self.streets.items():
            o = self._road_object(st); o['folder'] = folder(st['folder']); objs[f'{self.prefix}-st-{k}'] = o
        for j, p in enumerate(self.props):
            slug = (p['label'] or p['id'].split('/')[-1]).lower().replace(' ', '-').replace("'", '')[:32]
            key = f"{p.get('kp') or self.prefix}-{j:03d}-{slug}"   # kp: a prop keyed apart from its scene (a mill shown by its own milestone)
            pos = [round(p['x'], 3), round(p['y'], 3), round(p['z'], 3)]
            objs[key] = {'kind': 'Prop', 'identifier': p['id'], 'position': pos, 'rotation': [round(p.get('pitch', 0.0) % 360, 4), round(p['yaw'], 3), 0.0],
                         'scale': [1.0, 1.0, 1.0], 'folder': folder(p['folder'])}
            for n_, (pid, dy) in enumerate(p['parts']):
                objs[f'{key}-{n_}'] = {'kind': 'Prop', 'identifier': pid, 'position': [pos[0], round(p['y'] + dy, 3), pos[2]],
                                       'rotation': [0.0, round(p['yaw'], 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': folder(p['folder'])}
            if p['pad']:                                            # a level, built-over pad for props without a foundation
                lo, hi = p.get('pad_lo', p['lo']), p.get('pad_hi', p['hi'])   # pad_lo/hi: a pad reaching past the footprint (a depot's yard)
                c = rot((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, p['yaw'])
                objs[f'{key}-pad'] = {'kind': 'RectangleMask', 'sizeX': round(hi[0] - lo[0] + 1.0, 2), 'sizeZ': round(hi[1] - lo[1] + 1.0, 2),
                                      'order': 1, 'radius': 0.5, 'falloff': 3.0, 'flattenHeightmap': True, 'biomeClass': 80,
                                      'maskTargets': {'cutTrees': 1.0},
                                      'position': [round(p['x'] + c[0], 3), round(p['y'] - 0.05, 3), round(p['z'] + c[1], 3)],
                                      'rotation': [0.0, round(p['yaw'], 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': folder(p['folder'])}
        for j, b in enumerate(getattr(self, 'benches', [])):         # level ground beside a track, cut into a hillside (towns.py bench)
            # order 0: under the props' own pads. The dirt stops at the edge of the level (biomeStampOffset), so the slope
            # behind keeps its own ground cover instead of reading as a sand cliff.
            objs[f'{self.prefix}-bench-{j:02d}'] = {'kind': 'RectangleMask', 'sizeX': round(b['width'], 2), 'sizeZ': round(b['length'], 2),
                                                    'order': 0, 'radius': 0.5, 'falloff': b['slope'], 'flattenHeightmap': True, 'biomeClass': 80,
                                                    'biomeStampOffset': 0.0, 'maskTargets': {'cutTrees': 1.0},
                                                    'position': [round(b['x'], 3), round(b['y'], 3), round(b['z'], 3)],
                                                    'rotation': [0.0, round(b['yaw'] % 360, 3), 0.0], 'scale': [1.0, 1.0, 1.0], 'folder': folder(b['folder'])}
        for j, t in enumerate(self.trees_):
            m = (t['a'] + t['b']) / 2
            objs[f'{self.prefix}-tr-{j:03d}'] = {'kind': 'RectangleMask', 'sizeX': round(t['width'], 2), 'sizeZ': round(t['L'], 2),
                                                'order': t['order'] if t.get('order') is not None else 0 if t.get('fill') else 2 if t['biome'] == 50 else 1, 'radius': 0.5, 'falloff': t.get('falloff', 1.0), 'flattenHeightmap': False,
                                                'biomeClass': t['biome'],
                                                'position': [round(m[0], 3), round(self.ground.h(*m), 3), round(m[1], 3)],
                                                'rotation': [0.0, round(t['yaw'], 3), 0.0], 'scale': [1.0, 1.0, 1.0],
                                                'folder': folder(t['folder'])}
        return objs, folders

    def write(self, name):
        self.prefix_name = name
        objs, folders = self.objects()
        mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8'))
        O = M['objects']                                    # mapio.dump puts kept and re-made objects back in their places
        M['objects'] = {**{k: v for k, v in O.items() if not k.startswith(self.prefix + '-') or owned_elsewhere(v)}, **objs}
        F = M.setdefault('folders', {})
        for k in [k for k in F if k == f'F{self.prefix}' or k.startswith(f'F{self.prefix}-')]: del F[k]
        F.update(folders)
        import mapio; mapio.dump(M, mp)
        return mp, len(objs)
