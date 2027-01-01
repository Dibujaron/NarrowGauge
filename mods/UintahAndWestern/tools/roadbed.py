"""Cut and fill the terrain tiles under the main line.

The game's own roadbed (Track.RoadbedBuilder) only blends the ground toward the rail and cuts
at most 1 m, so where the line runs through a rise the track is buried (2026-12-06). This
carves the cuts and builds the fills into the tiles themselves:

- Roadbed surface --below m under the rail (the game's roadbed then dresses the last bit).
- Cuts: ground above the roadbed is cut down, flat for --cut-half m either side of the
  centre line (roadbed and ditches), then sloping up at --cut-slope (rise per metre; 2.0 is
  1/2:1, usual for sandstone and shale; 1:1 earth cuts read as sand, author 2026-12-06).
- Fills: ground below the roadbed is filled, flat for --fill-half m, then sloping down at
  --fill-slope (1/1.25: rock fill from the cuts). Under a trestle the fill only slopes down
  from its ends.
- Land cover on the cut and fill surfaces becomes Dirt (22, the compacted ground the game
  uses for roads and yards), so fills don't read as drifting sand.

Reads heights and land cover from the pre-carve set (tools/build_world_terrain.py --skip carve),
so reruns after the line changes don't compound. Rerun smooth.py / seam.py on the pre-carve
set, not the live tiles. Without that set it stops: the live tiles are carved.

Needs lore/terrain-survey/mainline-rail.npy from tools/mainline_to_map.py (the game's own
track curve). Updates the tile headers and Terrain.json min/max.

Only tiles near the line are written: after changing the pre-carve tiles elsewhere (green.py,
desertify.py), copy them all to Terrain/ first, then run this.

--only GLOB (2026-12-10): carve only the tiles near the rail files matching GLOB (e.g. 'rail-yd-*'), with every
line's rail as usual, and restore nothing else: a minute instead of half an hour after changing one area. Every rail
in those tiles is carved as usual, so the result there matches a full run; tiles elsewhere are left as they are.
Caveat: it skips the restore pass. After MOVING or REMOVING track (or shrinking a yard), tiles the track no longer
reaches keep their old cuts and fills: run a full carve, without --only.

usage: python tools/roadbed.py [--precarve C:/Users/dibuj/dev/uw-terrain-precarve] [--only 'rail-yd-*']
"""
import zlib, argparse, glob, json, os, shutil, struct, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from smooth import read_heights, write_heights, chunks

ROOT = os.path.join(os.path.dirname(__file__), '..')
# One cross-section for pricing and carving: lore/terrain-survey/cost.py TEMPLATE (2026-12-08: cut floor 3.5 m,
# fill top 4 m; earth 1.5:1, fill 1.5:1 in the soft Mancos shale and sandstone; 2026-12-09: rock faces 1/4:1, dry walls).
sys.path.insert(0, os.path.join(ROOT, 'lore', 'terrain-survey')); from cost import TEMPLATE as T_
import cost as _cost
ap = argparse.ArgumentParser()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ap.add_argument('--precarve', default=tp.PRECARVE)
ap.add_argument('--below', type=float, default=0.5)
ap.add_argument('--only', default='', help="carve only tiles near rail files matching this glob (e.g. 'rail-yd-*'); restore nothing else")
ap.add_argument('--cut-half', type=float, default=T_['cut_half'], help='half the cut floor (m): 3.5 m for 3 ft track (was 8, 6, 5; author: "they would not dig that much space on either side of track")')
ap.add_argument('--cut-slope', type=float, default=T_['rock_slope'], help='rock cut face (rise per metre)')
ap.add_argument('--earth', type=float, default=T_['earth'], help='the top this many metres of a cut is earth, at --earth-slope; rock below (author 2026-12-08: steep sides "should be rocky, not sandy, but they probably should not be that steep")')
ap.add_argument('--earth-slope', type=float, default=T_['earth_slope'], help='earth cut face (rise per metre)')
ap.add_argument('--bench-dirt', type=float, default=1.5, help='Dirt this far beyond the formation edge; slopes past it are grown over')
ap.add_argument('--slope-green', type=float, default=0.6, help='share of bare cut/fill slope that takes grass or shrub')
ap.add_argument('--fill-half', type=float, default=T_['fill_half'])
ap.add_argument('--fill-slope', type=float, default=T_['fill_slope'], help='rise per metre (1.5:1)')
ap.add_argument('--wall-slope', type=float, default=1 / T_['wall_batter'], help='face of a dry wall holding the low side of a fill on steep sidehill (rise per metre). Approved 2026-12-09/10; kept (author, 2026-12-16: "fix mistake, but don\'t change things that were approved before")')
ap.add_argument('--earth-fixed', action='store_true', help='--earth and --cut-slope everywhere (the old way), not from the ground slope')
ap.add_argument('--no-wall', default='', help='km ranges of the main line with no wall, comma separated (hand fixes)')
ap.add_argument('--wall-min', type=int, default=3, help='walled runs shorter than this many stations are drawn as fill (2026-12-10: was 2; two-station walls at km 78.93 and 85.96 read as odd-man-out, author)')
ap.add_argument('--wall-gap', type=int, default=4, help='stations (25 m) of fill between two walls on one side that are walled too')
ap.add_argument('--line', help="optimize.py line JSON with the walled sides (wside); default: the one mainline/A.json was split from")
ap.add_argument('--dirt-over', type=float, default=0.3, help='mark Dirt where the ground moved more than this (m)')
ap.add_argument('--tiles', default='', help='carve only these tiles, "tx,ty;tx,ty", and restore nothing (tests: set UW_TERRAIN to a scratch folder holding Terrain.json and those tiles)')
ap.add_argument('--wall-spill', type=float, default=28.0, help='a fill whose slope would run out further than this (m) before meeting the ground is held by a wall (0 = off). 2026-12-16: 12 walled ordinary high fills that land within 20 m too ("too steep now"); 28 keeps it to the long sidehill tongues')
ap.add_argument('--list-wall-tiles', action='store_true', help='print the tiles the walls by the ground touch, and stop')
ap.add_argument('--wall-all', default='', help='km ranges (comma separated) of the main line where every fill is held by a dry wall (author, 2026-12-16: the canyon above Dutch)')
ap.add_argument('--aa', type=float, default=0.67, help='anti-aliasing: supersample offsets, in grid cells (0 = off)')
a = ap.parse_args()

terrain = tp.LIVE
if not os.path.isdir(a.precarve):                            # Terrain/ is carved: taking it for the ground made old cuts permanent
    sys.exit(f'no pre-carve set at {a.precarve}: build it with tools/build_world_terrain.py --skip carve')

# every line's rail curve (2026-12-10: branches): mainline-rail.npy and rail-<tag>.npy from
# mainline_to_map.py, carved together (each run restores the rest from the pre-carve copy)
_rails = [os.path.join(ROOT, 'lore', 'terrain-survey', 'mainline-rail.npy')] + sorted(glob.glob(os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-*.npy')))
_Rs = [np.load(f).astype(np.float64) for f in _rails]
# Per-file roadbed depth (m under the rail), where the game draws no roadbed of its own (noroadbed.json, src/NoRoadbed.cs):
# the ground is then what the map's tiles say, so carve it just under the ties. The Dyer mine line (2 ft, no ballast;
# punchlist 43, 2026-12-14): under the game's roadbed (0.217 m under the rail head, ties ~3 cm proud of it, a few cm of
# ground noise) its ties were buried. Done by raising the file's rail by the difference from --below.
BELOW = {'rail-yd-dm-*': 0.30, 'rail-lg*': 0.30, 'rail-sd-lg*': 0.30}   # + the logging lines and their landings (noroadbed.json prefixes, punchlist 65)
import fnmatch as _fn
for _i, _f in enumerate(_rails):
    for _g, _b in BELOW.items():
        if _fn.fnmatch(os.path.basename(_f), _g): _Rs[_i][:, 2] += a.below - _b
R = np.vstack(_Rs); LID = np.concatenate([np.full(len(r_), i) for i, r_ in enumerate(_Rs)])
print(f'rail curves: {", ".join(os.path.basename(f) for f in _rails)}')
tree = cKDTree(R[:, :2])
# soil depth and rock face per rail point, as the optimizer priced them (cost.soil: from the ground's slope
# across the line 20 m either side): earth slopes where there's soil, 1/4:1 rock only on steep ground
class _FullGround(_cost.Ground):
    """cost.Ground, with the tiles its cache lacks read from the pre-carve set. The cache was built before the last tiles
    were fetched; on the missing ones every height was NaN, so no fill ever landed and each became a sheer wall
    (2026-12-31, author at the trestle at km 48.2 of the Vernal line: "very unrealistic")."""
    def __init__(self):
        super().__init__(); self.more = {}
    def _tile(self, k):
        if k not in self.more:
            p_ = os.path.join(a.precarve, 'tile_%s_%s.riff' % (_rt.fmt(k[0]), _rt.fmt(k[1]))); self.more[k] = None
            if os.path.exists(p_):
                h_ = _rt.read_tile(p_)['height']; q_ = np.arange(_cost.K + 1) * (h_.shape[0] - 1) / _cost.K
                self.more[k] = _mapc(h_, np.meshgrid(q_, q_, indexing='ij'), order=1)      # as cost.build_cache
        return self.more[k]
    def __call__(self, X, Z):
        X = np.asarray(X, float); Z = np.asarray(Z, float); h = np.array(super().__call__(X, Z)); bad = np.isnan(h)
        if bad.any():
            x_, z_ = X[bad], Z[bad]; tx_, tz_ = np.floor(x_ / 500).astype(int), np.floor(z_ / 500).astype(int); v = np.full(len(x_), np.nan)
            for k in set(zip(tx_.tolist(), tz_.tolist())):
                H_ = self._tile(k)
                if H_ is None: continue
                m_ = (tx_ == k[0]) & (tz_ == k[1])
                v[m_] = _mapc(H_, [(z_[m_] - k[1] * 500) / _cost.RES, (x_[m_] - k[0] * 500) / _cost.RES], order=1, mode='nearest')
            h[bad] = v
        return h
import rrterrain as _rt
from scipy.ndimage import map_coordinates as _mapc
_G = _FullGround(); _q = np.arange(len(R))
_lo = np.r_[0, np.cumsum([len(r_) for r_ in _Rs])][LID]; _hi = np.r_[np.cumsum([len(r_) for r_ in _Rs])][LID] - 1   # neighbours on the same line
_hd = R[np.minimum(_q + 10, _hi), :2] - R[np.maximum(_q - 10, _lo), :2]; _hd /= np.maximum(np.linalg.norm(_hd, axis=1), 1e-9)[:, None]
_n = np.c_[-_hd[:, 1], _hd[:, 0]]
_gl, _gr = _G(R[:, 0] + 20 * _n[:, 0], R[:, 1] + 20 * _n[:, 1]), _G(R[:, 0] - 20 * _n[:, 0], R[:, 1] - 20 * _n[:, 1])
EA, RS = _cost.soil(np.nan_to_num(np.degrees(np.arctan(np.abs(_gl - _gr) / 40.0))))
if a.earth_fixed: EA = np.full(len(R), a.earth); RS = np.full(len(R), a.cut_slope)
# Logging lines and their landings (author, 2026-12-17, Hanna spurs: "unrealistic walls"): earth only, no rock faces in
# their cuts and no dry walls on their fills; a logging railroad's grading was a few men and a team, not masonry.
EARTHONLY = ('rail-lg*', 'rail-sd-lg*')
LG = np.concatenate([np.full(len(r_), any(_fn.fnmatch(os.path.basename(f_), g_) for g_ in EARTHONLY)) for f_, r_ in zip(_rails, _Rs)])
EA = np.where(LG, 1e9, EA)                                       # all earth: the cut is an earth slope from the ditch up
R_fill = R[(R[:, 3] < 0.5) | (R[:, 3] > 1.5)]                 # track that stands on ground (not trestle)
LG_fill = LG[(R[:, 3] < 0.5) | (R[:, 3] > 1.5)]
tree_fill = cKDTree(R_fill[:, :2])
# Under a short trestle (under 30 m: the wash openings) the end banks spill only over its outer quarters:
# from 8 m up at the fill slope the two spills met mid-span and buried a 12 m opening (2026-12-10, author
# at km 31.6: "trestle too short, the walls on either side fill in around it")
open_mid = np.zeros(len(R), bool)
_tb = (R[:, 3] > 0.5) & (R[:, 3] < 1.5); _ed = np.flatnonzero(np.diff(np.r_[0, _tb.astype(int), 0]))
for _a, _b in zip(_ed[::2], _ed[1::2]):
    _s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[_a:_b, :2], axis=0), axis=1))]
    if _s[-1] < 30: open_mid[_a:_b] = np.minimum(_s, _s[-1] - _s) > 0.25 * _s[-1]
print(f'{int(open_mid.sum())} rail points under short trestles kept open')
# Dry rubble walls (cost.py TEMPLATE, 2026-12-09): on sidehill too steep for a fill's toe to land, the
# optimizer holds the low side with a wall at the formation's edge. wside per station: bit 0 the
# side along +n = (-hd_z, hd_x), bit 1 the other.
line = a.line
if not line:
    try: line = os.path.join(ROOT, 'lore', 'terrain-survey', json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'mainline', 'A.json')))['params']['from'])
    except Exception: line = None
W_tree = None
_nowall = []                                   # stations under a --no-wall hand fix
_wl = [line] + [json.load(open(f[:-4] + '.json')).get('line') for f in _rails[1:] if os.path.exists(f[:-4] + '.json')]
_W = []
for line in [l_ for l_ in _wl if l_ and os.path.exists(l_)]:
    Lj = json.load(open(line))
    if 'wside' in Lj:
        Wx = np.c_[Lj['x'], Lj['z']]; Whd = np.gradient(Wx, axis=0); Whd /= np.linalg.norm(Whd, axis=1)[:, None]
        Wn = np.c_[-Whd[:, 1], Whd[:, 0]]; Ws = np.array(Lj['wside'], int)
        # walls in runs (2026-12-10: fill flipping to wall and back station by station, "45 deg sandy fill
        # between two wall-cut sections"): a gap of up to --wall-gap stations on fill between two walled
        # stations on the same side is walled too
        if 'state' in Lj:
            onfill = (np.array(Lj['state']) == 0) & (np.array(Lj['rail']) - np.array(Lj['ground']) > 0.5)
            for bit in (1, 2):
                wi = np.flatnonzero(Ws & bit)
                for p_, q_ in zip(wi[:-1], wi[1:]):
                    if 1 < q_ - p_ <= a.wall_gap + 1 and onfill[p_ + 1:q_].all(): Ws[p_ + 1:q_] |= bit
            # and a wall shorter than --wall-min stations on its own is fill: one walled station between
            # two fills reads as a glitch (2026-12-10, author at km 84.1: "short wall section between two
            # fills for no clear reason")
            for bit in (1, 2):
                on = np.r_[0, (Ws & bit) > 0, 0].astype(int); st_, en_ = np.flatnonzero(np.diff(on) == 1), np.flatnonzero(np.diff(on) == -1)
                for p_, q_ in zip(st_, en_):
                    if q_ - p_ < a.wall_min: Ws[p_:q_] &= ~bit
        # hand fixes (author, 2026-12-10: "satisfied with hand-tweaks"): no wall over these km of this line
        # and walls everywhere on these km (2026-12-16, author above Dutch, km 69-88: sidehill fills on the canyon's
        # bluffs ran 10-20 m down the face as tongues ending sideways in cliffs; a canyon line holds them with walls)
        if a.wall_all and line == _wl[0]:
            kmw = np.array(Lj['km'])
            for r_ in a.wall_all.split(','):
                k0, k1 = (float(v) for v in r_.split('-')); Ws[(kmw >= k0) & (kmw <= k1)] = 3
        if a.no_wall and line == _wl[0]:
            kmw = np.array(Lj['km'])
            for r_ in a.no_wall.split(','):
                k0, k1 = (float(v) for v in r_.split('-')); Ws[(kmw >= k0) & (kmw <= k1)] = 0; _nowall.append(Wx[(kmw >= k0) & (kmw <= k1)])
        print(f'walls from {line}: {np.sum(Ws > 0)} stations')
        _W.append((Wx, Wn, Ws))
# Walls by the ground (2026-12-16, author: the Dutch fix must generalize): along every track on the ground, every 2 m, on a
# side where the fill's slope would still stand above the ground --wall-spill m out from the formation's edge (sidehill
# falling about as fast as the fill slope, the rim of a bluff, a gully's fall), the fill is held by a dry wall at the
# formation's edge. Drawn as fill those spilled 10-20 m down the face as tongues ending sideways in cliffs (above
# Dutch, km 69-75).
if a.wall_spill > 0:
    _k = np.flatnonzero(R[:, 3] < 0.5)[::2]
    _k = _k[(_k > _lo[_k]) & (_k < _hi[_k])]
    _hd = R[_k + 1, :2] - R[_k - 1, :2]; _hd /= np.maximum(np.linalg.norm(_hd, axis=1), 1e-9)[:, None]
    _n = np.c_[-_hd[:, 1], _hd[:, 0]]; _top = R[_k, 2] - a.below
    _bits = np.zeros(len(_k), int)
    for bit, sg in ((1, 1.0), (2, -1.0)):
        d_ = a.fill_half + a.wall_spill
        far = _G(R[_k, 0] + sg * _n[:, 0] * d_, R[_k, 1] + sg * _n[:, 1] * d_)
        _bits |= np.where(_top - a.wall_spill * a.fill_slope > far + 0.3, bit, 0)
    print(f'walls by the ground: {int((_bits > 0).sum())} points of track ({2 * int((_bits > 0).sum()) / 1000:.1f} km)')
    # every track point carries its walls (so a cell takes the walls of the track nearest it), with the optimizer's own
    # walls of the nearest station OR-ed in, and none under a --no-wall hand fix
    if _W:
        Wx0, Wn0, Ws0 = (np.concatenate([w_[i] for w_ in _W]) for i in range(3))
        d0_, i0_ = cKDTree(Wx0).query(R[_k, :2])
        side0 = np.where(((R[_k, 0] - Wx0[i0_, 0]) * 0 + _n[:, 0] * Wn0[i0_, 0] + _n[:, 1] * Wn0[i0_, 1]) >= 0, Ws0[i0_], ((Ws0[i0_] & 1) << 1) | ((Ws0[i0_] & 2) >> 1))
        _bits |= np.where(d0_ < 15.0, side0, 0)
    if _nowall:
        dn_, _ = cKDTree(np.vstack(_nowall)).query(R[_k, :2]); _bits[dn_ < 15.0] = 0
    _bits[LG[_k]] = 0                                             # no walls on the logging lines (EARTHONLY)
    _W = [(R[_k, :2], _n, _bits)]
    if a.list_wall_tiles:                                     # the tiles a wall touches, the optimizer's too (to carve only those)
        _wp = R[_k][_bits > 0]
        print('WALL_TILES ' + ';'.join(sorted({f'{int((x + dx) // 500)},{int((z + dz) // 500)}' for x, z in _wp[:, :2] for dx in (-70, 0, 70) for dz in (-70, 0, 70)})))
        sys.exit(0)
if _W:
    Wx, Wn, Ws = (np.concatenate([w_[i] for w_ in _W]) for i in range(3)); W_tree = cKDTree(Wx)
    # per side, the walled points alone: a fill beside a walled stretch ends along the line in a fill slope, not in the
    # wall's sideways face (2026-12-16, author above Dutch: "too steep now")
    W_side = [(cKDTree(Wx[(Ws & b_) > 0]), np.flatnonzero((Ws & b_) > 0), b_) for b_ in (1, 2) if ((Ws & b_) > 0).any()]
# Pads (2026-12-15, the Dyer portal house): a building standing in a cut at a track's end, its footprint a flat floor
# and the hill back at its back and sides. Without one the cut ran on past the building as a pit (the "crater" behind
# the old adit collar). lore/terrain-survey/pads.json, written by the scenery scripts: per pad the point (x, z) on the
# track's centreline at the building, the bearing into the hill, the floor height, the footprint along the bearing
# (back: metres into the hill, front: metres back down the line) and across (half), and face (rise per metre of the
# hill coming back from the footprint's edge). Inside: the floor. Beside and behind: the ground is put back up to the
# face where the line's cut took more (fading out over the front 4 m, so the cut runs out of the doors as cut).
_pp = os.path.join(ROOT, 'lore', 'terrain-survey', 'pads.json')
PADS = list(json.load(open(_pp)).values()) if os.path.exists(_pp) else []
def pad(pd, H, H0, X, Z, c):
    sb, cb = np.sin(np.radians(pd['bearing'])), np.cos(np.radians(pd['bearing']))
    dx, dz = X - pd['x'], Z - pd['z']
    m = (np.abs(dx) < pd['front'] + pd['back'] + 40) & (np.abs(dz) < pd['front'] + pd['back'] + 40)
    if not m.any(): return H
    H = H.copy(); acc = np.zeros(m.sum()); ins = np.zeros(m.sum())
    for ox, oz in [(i * 0.33 * c, j * 0.33 * c) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
        s_ = (dx[m] + ox) * sb + (dz[m] + oz) * cb; l_ = (dx[m] + ox) * cb - (dz[m] + oz) * sb
        ds = np.maximum(0, np.maximum(s_ - pd['back'], -pd['front'] - s_)); dl = np.maximum(0, np.abs(l_) - pd['half'])
        acc += pd['floor'] + pd['face'] * np.hypot(ds, dl); ins += (ds == 0) & (dl == 0)
    cone = acc / 9; s0 = dx[m] * sb + dz[m] * cb
    hm = H[m]; wgt = np.clip((s0 + pd['front']) / 4.0, 0, 1)
    hm = hm + wgt * (np.maximum(hm, np.minimum(H0[m], cone)) - hm)         # the hill back beside and behind
    hm = np.where(ins > 4, np.minimum(hm, cone), hm)                       # the floor (cone = floor inside)
    hm = np.where(ins > 4, cone, hm)
    H[m] = hm
    return H
reach = 70.0                                  # metres from the line that can change (a 66 m cut slope)
fmt = lambda v: ('-%03d' % -v) if v < 0 else '%03d' % v
man_path = os.path.join(terrain, 'Terrain.json'); man = json.load(open(man_path))
entry = {(t['x'], t['y']): t for t in man['tiles']}
tiles = {(int(x // 500), int(z // 500)) for x, z in R[::20, :2] for x, z in [(x + dx, z + dz) for dx in (-reach, 0, reach) for dz in (-reach, 0, reach)]}
if a.only:
    import fnmatch
    _sel = [i for i, f in enumerate(_rails) if any(fnmatch.fnmatch(os.path.basename(f), g_) for g_ in a.only.split(','))]   # comma-separated globs
    if not _sel: sys.exit(f'--only {a.only}: no rail file matches')
    _Ro = np.vstack([_Rs[i] for i in _sel])
    tiles &= {(int(x // 500), int(z // 500)) for x, z in _Ro[::5, :2] for x, z in [(x + dx, z + dz) for dx in (-reach, 0, reach) for dz in (-reach, 0, reach)]}
    print(f'--only {a.only}: {len(_sel)} rail files, {len(tiles)} tiles')
if a.tiles: tiles &= {tuple(int(v) for v in t_.split(',')) for t_ in a.tiles.split(';')}
cut_v = fill_v = 0.0; n_tiles = 0; carved = set()
for (tx, ty) in sorted(tiles):
    name = f'tile_{fmt(tx)}_{fmt(ty)}.riff'
    src = os.path.join(a.precarve, name)
    if (tx, ty) not in entry or not os.path.exists(src): continue
    H0 = read_heights(src); n = H0.shape[0]; c = 500.0 / (n - 1)
    zz, xx = np.mgrid[0:n, 0:n]                 # row 0 = south edge, col 0 = west edge
    X = tx * 500 + xx * c; Z = ty * 500 + zz * c
    d, idx = tree.query(np.c_[X.ravel(), Z.ravel()], distance_upper_bound=reach + 2 * c)
    near = np.isfinite(d)
    H = H0.ravel().copy()
    if near.any():
        # Supersampled (3x3 over +-aa cells, box-averaged): a 2:1 cut face rises ~2 m per grid
        # cell, and sampled once per vertex it rendered as a sawtooth wherever the line ran at a
        # slant to the grid (author, 2026-12-07). The surface is a function of position only, so
        # tiles still meet exactly at their shared edges.
        g = H[near]; xs, zs = X.ravel()[near], Z.ravel()[near]; acc = np.zeros(near.sum()); rock_acc = np.zeros(near.sum())
        offs = [(-a.aa * c, -a.aa * c), (0, -a.aa * c), (a.aa * c, -a.aa * c), (-a.aa * c, 0), (0, 0), (a.aa * c, 0),
                (-a.aa * c, a.aa * c), (0, a.aa * c), (a.aa * c, a.aa * c)]
        # Only ground reached from the track: walking out from the nearest track point, a fill goes on
        # while the ground stays below its slope, a cut while the ground stays above its face. Without
        # this a fill's slope plane passed under a rib beside a cut and came out again beyond it, over
        # a cliff, raising ground 15 m that no embankment touched and ending in a vertical face at
        # `reach` (2026-12-10, author at km 71.9: "awkward vertical cliffs", "weird fills").
        dn0, jn0 = tree_fill.query(np.c_[xs, zs]); d0, i0 = tree.query(np.c_[xs, zs])
        f_ok = np.ones(len(xs), bool); c_ok = np.ones(len(xs), bool)
        for fr in np.arange(0.1, 0.96, 0.1):
            m_ = dn0 * fr > a.fill_half + 1.0
            if m_.any():
                px_, pz_ = R_fill[jn0[m_], 0], R_fill[jn0[m_], 1]
                gg = _G(px_ + (xs[m_] - px_) * fr, pz_ + (zs[m_] - pz_) * fr)
                surf = R_fill[jn0[m_], 2] - a.below - (dn0[m_] * fr - a.fill_half) * a.fill_slope
                f_ok[m_] &= ~(gg > surf + 0.5)
            m_ = d0 * fr > a.cut_half + 1.0
            if m_.any():
                px_, pz_ = R[i0[m_], 0], R[i0[m_], 1]
                gg = _G(px_ + (xs[m_] - px_) * fr, pz_ + (zs[m_] - pz_) * fr)
                surf = R[i0[m_], 2] - a.below + (d0[m_] * fr - a.cut_half) * a.earth_slope
                c_ok[m_] &= ~(gg < surf - 0.5)
        # ...and a fill whose toe never lands within `reach` (the ground falls away faster than the fill
        # slope: a cliff lip, or a trestle's end-dumped bank fanning over a drop) is a dry wall from the
        # formation's edge instead. Drawn as fill it spread as a flat apron to `reach` and ended in a
        # 20 m vertical face (2026-12-10, author at km 73.04, 73.19, 75.0: "the classic fill that ends
        # in vertical cliff")
        top0 = R_fill[jn0, 2] - a.below
        need = (dn0 > a.fill_half + 1.0) & (top0 - (dn0 - a.fill_half) * a.fill_slope > g + 0.3) & f_ok
        landed = ~need
        if need.any():
            ix = np.flatnonzero(need); px_, pz_ = R_fill[jn0[ix], 0], R_fill[jn0[ix], 1]
            ux, uz = (xs[ix] - px_) / dn0[ix], (zs[ix] - pz_) / dn0[ix]; lnd = np.zeros(len(ix), bool)
            for sd in np.arange(0.0, reach + 0.1, 2.5):
                s_ = dn0[ix] + sd; m_ = ~lnd & (s_ <= reach)
                if not m_.any(): break
                gg = _G(px_[m_] + ux[m_] * s_[m_], pz_[m_] + uz[m_] * s_[m_])
                lnd[np.flatnonzero(m_)[gg >= top0[ix][m_] - (s_[m_] - a.fill_half) * a.fill_slope]] = True
            landed[ix] = lnd
        for ox, oz in offs:
            dd, ii = tree.query(np.c_[xs + ox, zs + oz])
            tn = R[ii, 3] > 1.5                                    # tunnel: no cut over it
            base = R[ii, 2] - a.below; w = np.maximum(0, dd - a.cut_half); top = g - EA[ii]   # rock surface below the earth
            w0 = np.maximum(0, top - base) / RS[ii]                                          # where the rock face meets it
            cut = np.where(top <= base, base + w * a.earth_slope,
                           np.where(w <= w0, base + w * RS[ii], top + (w - w0) * a.earth_slope))
            rock_acc += (w <= w0) & (top > base) & (base + w * RS[ii] < g - 0.3) & (RS[ii] > 2.0)   # soft-shale faces keep their cover
            cut = np.where(tn, np.inf, cut)
            # Fill from the nearest track that is not trestle: at a trestle's end the embankment
            # slopes down under the first bents at the fill slope, as end-dumped fill does,
            # instead of stopping in a vertical wall (author, 2026-12-07).
            dn, jn = tree_fill.query(np.c_[xs + ox, zs + oz])
            fill = R_fill[jn, 2] - a.below - np.maximum(0, dn - a.fill_half) * a.fill_slope
            if W_tree is not None:
                _, iw = W_tree.query(np.c_[xs + ox, zs + oz])
                side = np.where(((xs + ox - Wx[iw, 0]) * Wn[iw, 0] + (zs + oz - Wx[iw, 1]) * Wn[iw, 1]) >= 0, 1, 2)
                walled = ((Ws[iw] & side) > 0) & ~LG_fill[jn]
                wall = R_fill[jn, 2] - a.below - np.maximum(0, dn - a.fill_half) * a.wall_slope
                rock_acc += walled & (dn > a.fill_half) & (wall > g + 0.3)
                for t_, ix_, b_ in W_side:                     # taper: from the nearest wall on this side, along the line
                    dw_, j_ = t_.query(np.c_[xs + ox, zs + oz]); j_ = ix_[j_]
                    on_ = np.where(((xs + ox - Wx[j_, 0]) * Wn[j_, 0] + (zs + oz - Wx[j_, 1]) * Wn[j_, 1]) >= 0, 1, 2) == b_
                    along_ = np.sqrt(np.maximum(0, dw_ ** 2 - dn ** 2))
                    fill = np.where(~walled & on_, np.minimum(fill, wall + along_ * a.fill_slope), fill)
                fill = np.where(walled, wall, fill)
            wallc = R_fill[jn, 2] - a.below - np.maximum(0, dn - a.fill_half) * a.wall_slope
            rock_acc += ~landed & ~LG_fill[jn] & (dn > a.fill_half) & (wallc > g + 0.3)
            fill = np.where(landed | LG_fill[jn], fill, np.minimum(fill, wallc))
            fill = np.where(open_mid[ii], -np.inf, fill)            # a short trestle's middle stays open ground
            cut = np.where(c_ok, cut, np.inf); fill = np.where(f_ok, fill, -np.inf)
            acc += np.maximum(np.minimum(g, cut), fill)
        H[near] = acc / len(offs)
    rock = np.zeros(n * n, bool)
    if near.any(): rock[near] = rock_acc / len(offs) > 0.5
    H = H.reshape(n, n); rock = rock.reshape(n, n)
    for pd in PADS: H = pad(pd, H, H0.reshape(n, n), X, Z, c)
    delta = H - H0
    # Copy land cover from the pre-carve tile, marking moved ground as Dirt.
    sb = open(src, 'rb').read(); i, _ = chunks(sb)[b'RBIO']; bw, bh = struct.unpack('<II', sb[i+12:i+20])
    bio = np.frombuffer(sb[i+20:i+20+bw*bh], 'u1').reshape(bh, bw).copy()
    rows = np.minimum(((np.arange(bh) + .5) * (n - 1) / bh).round().astype(int), n - 1)
    cols = np.minimum(((np.arange(bw) + .5) * (n - 1) / bw).round().astype(int), n - 1)
    moved = np.abs(delta[np.ix_(rows, cols)]) > a.dirt_over
    # Dirt only on the formation (the bench under the track and its shoulders); cut and fill slopes are
    # grown over, as a line ~30 years old would be: they keep the ground's own cover, and bare ground on
    # them takes grass or shrub in patches (2026-12-10, author: "they all look like they were built
    # yesterday ... less stark"). Rock cut faces keep their own cover.
    bx = tx * 500 + (cols + 0.5 * 0) * c; bz = ty * 500 + (rows + 0.5 * 0) * c
    BX, BZ = np.meshgrid(bx, bz); dform, _ = tree.query(np.c_[BX.ravel(), BZ.ravel()]); dform = dform.reshape(bh, bw)
    bench = dform <= max(a.cut_half, a.fill_half) + a.bench_dirt
    rk = rock[np.ix_(rows, cols)]
    bio[moved & bench & (bio != 10) & ~rk] = 22
    slope = moved & ~bench & (bio != 10) & ~rk
    if slope.any():
        rng = np.random.default_rng(zlib.crc32(name.encode())); pz_ = rng.random((bh, bw))
        bare = slope & np.isin(bio, (20, 22))
        bio[bare & (pz_ < a.slope_green * 0.6)] = 30
        bio[bare & (pz_ >= a.slope_green * 0.6) & (pz_ < a.slope_green)] = 40
    dst = os.path.join(terrain, name)
    if np.abs(delta).max() == 0 and not moved.any():
        shutil.copy2(src, dst)                 # restore untouched tiles (the line may have moved off them)
        continue
    if not os.path.exists(dst): shutil.copy2(src, dst)   # a fresh Terrain/ (clean clone): start from the pre-carve tile
    write_heights(dst, H); carved.add((tx, ty))
    db = bytearray(open(dst, 'rb').read()); j, _ = chunks(db)[b'RBIO']
    db[j+20:j+20+bw*bh] = bio.tobytes(); open(dst + '.tmp', 'wb').write(db); os.replace(dst + '.tmp', dst)
    e = entry[(tx, ty)]; e['min'], e['max'] = int(np.floor(H.min())), int(np.ceil(H.max()))
    cut_v += -delta[delta < 0].sum() * c * c; fill_v += delta[delta > 0].sum() * c * c; n_tiles += 1
# Restore every other tile from the pre-carve copy: a tile the old line crossed but the new one
# doesn't kept its old cuts and fills (author, 2026-12-07: leftover embankment up the valley
# at km 62, where the old horseshoe ran).
pre_man = {(t['x'], t['y']): t for t in json.load(open(os.path.join(a.precarve, 'Terrain.json')))['tiles']}
restored = 0
for pth in ([] if a.only or a.tiles else glob.glob(os.path.join(a.precarve, 'tile_*.riff'))):
    name = os.path.basename(pth); tx, ty = (int(v) for v in name[5:-5].split('_'))
    if (tx, ty) in carved: continue
    dst = os.path.join(terrain, name)
    if os.path.exists(dst) and open(dst, 'rb').read() == open(pth, 'rb').read(): continue
    shutil.copy2(pth, dst); restored += 1
    if (tx, ty) in entry and (tx, ty) in pre_man: entry[(tx, ty)]['min'], entry[(tx, ty)]['max'] = pre_man[(tx, ty)]['min'], pre_man[(tx, ty)]['max']
json.dump(man, open(man_path, 'w'), separators=(',', ':'))
print(f'{restored} tiles restored from the pre-carve copy')
print(f'{n_tiles} tiles carved; cut {cut_v / 1e3:,.0f}k m3, fill {fill_v / 1e3:,.0f}k m3')
