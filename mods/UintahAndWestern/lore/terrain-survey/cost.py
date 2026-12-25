"""One price list for locating the U&W, the way its locating engineer would have priced a line.

The engineer's brief (see OPTIMIZER.md, "The engineer's view"): a cheap 3 ft road on borrowed
money, worked by small engines. Locate the line that costs least to build *plus* the capitalised
cost of running trains over it forever, within what the engines and the book allow. Everything
the author has said about the line is meant to come out of this one sum, not out of rules
written for each spot.

Build:
  cut         dig earth (top --earth m of the ground) or rock, out to where the face daylights
  fill        place and compact, plus the material: from a cut nearby, else a borrow pit
  mass haul   cut that goes into fill nearby saves a borrow pit; cut with nowhere to go is
              wasted; fill with no cut nearby is borrowed. A shadow price lam per ~1 km block (between
              -waste and +borrow) carries that: cut costs dig - lam, fill costs place + lam;
              optimize.py moves lam until each block's cut and fill balance as far as it pays.
  trestle     timber, per m by height, plus abutments per bridge; at most 45 m tall (AutoTrestle
              only finds the ground within 50 m)
  tunnel      per m, plus a pair of portals per bore; only under real cover
  track       rails, ties, ballast and grading per m of line
Run:
  length      per m (running time, maintenance)
  curvature   per degree turned (curve resistance, wear), and a fixed cost per curve (every
              curve is staked, superelevated, maintained and slows trains: a curve has to earn
              its keep, so wiggles and small S-bends don't pay)
  rise & fall per m of rail climbed in either direction (fuel and time; climbing back after
              a drop is paid twice, so adverse grade is priced, not forbidden)
  steep grade per m on (curve-compensated) grade above 2%, and heavily above the 3% ruling grade
  water       per m along a real stream's bottom (washouts)
Book limits (hard): no grade over 4%, compensated 0.035% per degree of curve; radius 60-300 m;
30 m of tangent between reverse curves; no loops; trestles <= 45 m.

Cross-section (also tools/roadbed.py's carve): cut floor 3.5 m, faces 1:1 in rock and 1.5:1 in
the earth above; fill top 4 m, sides 1.5:1. Unit: the price of digging 1 m3 of earth.
"""
import json, math, os, sys
import numpy as np
from scipy.ndimage import map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))

PRICE = dict(
    earth=1.0, rock=2.5,            # dig, per m3
    # fill placing; borrow-pit material (loose desert soil dug beside the bank); wasting surplus cut
    # (per m3). Cut moved into fill still has to be loaded and hauled, so it is worth less than the
    # borrow price: cut earth nets 0.4-1.3, fill 0.2-1.1, never free (a free cut let the grade line
    # dive into deep cuts whenever a block ran short of fill, 2026-12-08).
    place=0.5, borrow=0.6, waste=0.3,
    # Timber trestles were cheap to put up and dear to keep: renewed every 10-15 years, and a
    # fire risk. Price includes that renewal, capitalised (~3x first cost), so a fill pays up to
    # ~20 m on open ground, where its toe lands; on steep sidehill the fill's toe runs far down
    # the slope and the trestle wins sooner.
    # a bent spreads wider at its foot the taller it is, so its timber grows with height squared:
    # +25% at 15 m, +60% at 30 m (2026-12-09: a 30 m trestle leaping a side canyon between deep
    # cuts, where the engineer would have turned up the side canyon and crossed it shallow)
    trestle=300.0, trestle_h=30.0, trestle_h2=0.8,  # per m of bridge: 300 + 30 h + 0.8 h^2
    bridge=5000.0,                  # abutments and end bents, per bridge
    # where a trestle ends on a bank, per end: abut x (height over abut_h)^2. A low bank meets an
    # end bent; a high one needs a wall, or the trestle runs on until the bank is low. So a gulch
    # is filled, or trestled across, not a high fill with a short trestle in it (2026-12-09:
    # 28-35 m fills either side of a 25-50 m trestle in Gate Canyon; in the game an opening
    # stands in for a culvert, and a short trestle in a 35 m bank looked silly)
    abut=200.0, abut_h=6.0,
    trestle_max=45.0,
    # tunnel (2026-12-10): ~$65 per foot of small single-track bore in rock, ~$9,000 for both portals'
    # approach cuts and timbering; was 1500 / 40000, which put the cut/tunnel break near 30 m of
    # centre depth against Wellington's 15-20 m (author: "there'd probably be a couple more tunnels")
    tunnel=700.0, portals=30000.0, cover=12.0,  # per m; per bore (both portals); least cover over the rail (m)
    track=25.0,                     # per m of line, build and run
    curve_deg=4.0, curve=1200.0,    # per degree turned; per curve
    rise=150.0,                     # per m of rise or fall
    # Ruling grade (UW_RULING, env so the workers see it; 3% or 4%): it sets the tonnage of every
    # train, so outside a helper district a pitch over it is all but forbidden (ruling_c per m).
    # Inside one (the DP places them, priced by helper_prices()) it may go to the 4% limit.
    steep=((0.02, 40.0),),          # extra per m of line above each grade (compensated for curvature below)
    ruling=float(os.environ.get('UW_RULING', '0.03')), ruling_c=20000.0,
    # Directional ruling grades (2026-12-21, author: "should be able to treat one direction
    # differently"; loads may not climb what empties can): the steepest climb for trains going
    # up-chainage and for trains going down-chainage, both curve-compensated. None means the ruling
    # grade (the old rule, the same both ways); see rulings(). UW_RULING_UP / UW_RULING_DOWN (env).
    ruling_up=float(os.environ['UW_RULING_UP']) if os.environ.get('UW_RULING_UP') else None,
    ruling_down=float(os.environ['UW_RULING_DOWN']) if os.environ.get('UW_RULING_DOWN') else None,
    # rise priced by the tons climbing it (UW_RISE_DIR=1): each m climbed up-chainage pays
    # rise * 2 * tons_up / (tons_up + tons_down), down-chainage the same with tons_down; off, the
    # old even price per m of rise or fall. See rise_dir().
    rise_by_tons=os.environ.get('UW_RISE_DIR', '0') == '1',
    stream=80.0, stream_area=2.0, flood_h=2.0,   # (3.0 until 2026-12-11: 4 m banks beside the Uinta at Fort Duchesne, author "weird fills") per m on a floodplain: within flood_h m of the level of a creek draining over stream_area km2 (x (1 + log10 A/stream_area))
    # the flood stands higher the bigger the creek (2026-12-11, author: banks around the towns on the flats;
    # at a flat 3 m for every channel over 2 km2, dry washes of 3-4 km2 put the rail 4 m up on a bank across
    # Fort Duchesne and Altamont): flood_h_min m at stream_area, rising with log area to flood_h at flood_A km2
    flood_h_min=0.5, flood_A=1000.0,
    offmap=1e5,                     # per m off the game's terrain tiles
    edge=5000.0, edge_reach=150.0,  # per m within edge_reach m of unfetched ground (see stations())
    trace_area=5.0, trace_reach=300.0,   # km2, m: D8 draws this big within this far of a traced creek are that creek (tools/creeks_all.py --area)
    wash_area=0.05,                 # km2: drainage this big crossing the line needs an opening (no culverts in the game)
    # A creek (drainage over stream_area) carries water: it is bridged, the deck this far above
    # the ground across the channel's width, 1.5 m + 0.75 m per tenfold of drainage over 0.05 km2
    # (2.5 m at 1 km2, 3.4 m at 15, 4.5 m at Nine Mile Creek); a dry wash below it may still be
    # crossed at grade (author, 2026-12-09: Nine Mile Creek crossed in a cut, "a perennial
    # watercourse, there will be water here").
    creek_clear=(1.5, 0.75),
    channel_depth=1.0,
    bed_reach=25.0,                 # m: a creek this close beside the line: no formation below its bed              # m: a watercourse needs an opening only where its bed is this far below the ground either side
    # trestle standing in a creek's channel, per m: x3, the renewal after floods. A square crossing
    # has only the channel's width of it; a skewed one, or a run along the channel, pays for every
    # extra metre (2026-12-09: a 150 m trestle along the Gate Canyon creek, "looks like it'd get
    # knocked down")
    channel_trestle=3.0,
    creek_bank=10.0, creek_edge=4.0,              # m beyond a traced creek's water, either side, in its opening (the game's 6 m bank falloff + 4)
    creek_short=20000.0,            # (2026-12-10: was 2,000; the water in the map now cuts a roadbed laid across it) per m of a creek's opening on the ground, on a deck short of clearance, or tunnelled under it
    # dry rubble retaining wall, per m3 of wall: hand-laid stone from the cut (~$1.50-2.50 a yard in
    # 1900 against ~$0.25 for earth dug)
    wall=6.0,
    # deep excavation: each m3 more than deep_h below the original ground costs deep_x more, as rock
    # (spoil lifted out of the cut, benches in the faces, drainage). With rock faces at 1/4:1 a
    # through cut in a fin was otherwise as cheap 50 m deep as 10 (2026-12-09), where the engineer
    # tunnels; Wellington puts the cut/tunnel break in rock at ~15-20 m of centre depth.
    # 2026-12-10: from 8 m, and rising with the square of the depth past it (e + e^2 / deep_q per m2 of
    # face, e the depth past deep_h): long cuts 15-19 m deep (km 39.15, 52.05) were cheaper than a bridge,
    # a tunnel or a move to the side
    deep_h=8.0, deep_x=1.0, deep_q=8.0,
    # a high fill: per m of line, fill_deep x (e + e^2 / 8), e the height past fill_deep_h (2026-12-10,
    # author at km 78.95: "HUGE fill ... defo should be a trestle"; a 22 m fill across a 4.6 km2 wash).
    # By volume alone a 20 m fill (~680 per m) undercut a 20 m trestle (~1,220); with this it is
    # ~1,280, while a 10 m fill pays only +12%.
    fill_deep_h=8.0, fill_deep=20.0,
)
# Working the traffic (Wellington): what each train and helper costs, and the line's traffic, for
# the helper-district prices and for wellington.py. Units as PRICE (1 m3 of earth dug, ~$0.30 in
# 1900): a 3 ft train-km ~$0.40 -> 1.3; a helper engine-km ~0.8; a helper engine and crew standing
# by ~30 a day; a helper station (siding, water, wye) ~30,000. Capitalised at 6% (borrowed money).
# Traffic in tons a day each way along the chainage; main line T5 design traffic
# (lore/progression.md): up-chainage = eastbound from Wellington (coal, merchandise, empties ~600),
# down = westbound loaded ore (~40 cars at ~33 t). UW_TONS="up,down" for another line (a branch).
WORK = dict(tons_up=600.0, tons_down=1300.0, te=35000.0, eng=130.0, train_km=1.3, helper_km=0.8,
            helper_day=30.0, helper_station=30000.0, cut_in_km=17.0, rate=0.06,
            v_line=56.0, v_rated=12.0, v_down=25.0, curve_eu=0.085, accel=0.1, train_len=150.0, train_hour=16.0,
            # top speeds (2026-12-10, author: 45 mph on straight level track, "surely the D&RG T-12s hit that"):
            # passenger 72 km/h (45 mph), freight 56 (35 mph: slack-action, 3 ft cars, hand brakes)
            # passenger and mixed trains: the fast ones, so they set how wide a curve in open country
            # should be (~R 280 for full speed); one each way a day (assumed, 2026-12-09), their
            # time dearer (passengers, mail)
            pass_per_day=1.0, pass_v_line=72.0, pass_v_rated=20.0, pass_len=60.0, pass_accel=0.15, pass_hour=30.0)
WORK['helper_play'] = float(os.environ.get('UW_HELPER_PLAY', '0'))
if os.environ.get('UW_TONS'):
    WORK['tons_up'], WORK['tons_down'] = (float(v) for v in os.environ['UW_TONS'].split(','))

def rulings(p=None):
    """(ruling grade climbing up-chainage, climbing down-chainage): PRICE ruling_up / ruling_down,
    each the ruling grade when unset."""
    p = PRICE if p is None else p
    ru, rd = p.get('ruling_up'), p.get('ruling_down')
    return (p['ruling'] if ru is None else ru, p['ruling'] if rd is None else rd)

def rise_dir(w=WORK):
    """Rise price per m climbed up-chainage and per m climbed down-chainage. With rise_by_tons the
    same total as the even price, split by the tons a day climbing each way; else rise both ways."""
    r = PRICE['rise']
    if not PRICE.get('rise_by_tons'): return r, r
    tu, td = w['tons_up'], w['tons_down']
    return r * 2 * tu / (tu + td), r * 2 * td / (tu + td)

def rating(g, w=WORK):
    """Trailing tons one engine takes up grade g: TE / (20 lb/ton per % + 5 rolling) - engine."""
    return w['te'] / (20.0 * g * 100 + 5.0) - w['eng']

def helper_prices(w=WORK, ruling=None):
    """(enter a district climbing up-chainage, enter one climbing down, per m climbing up, per m
    climbing down). Most of a helper's cost comes once per train per district, whatever its
    length: every train climbing stops twice to cut the helper in and out (~20 min each: ~17 km of
    train time at 25 km/h), and there is another engine and crew to dispatch; in the game the
    player runs every one of those moves. With the helper station and an engine standing by, that
    makes a district of ~15 km cost about as much to work as the line again (author, 2026-12-09:
    "a helper district is like, twice as costly as the same line without"). Per m only the
    helper's own engine-km, up and back light. All capitalised; the climbing trains are those of
    the ruling grade's tonnage. If helpers only just pay, they don't: the line holds the ruling
    grade."""
    gu, gd = rulings() if ruling is None else (ruling, ruling); cap = 365.0 / w['rate']
    n_up, n_dn = w['tons_up'] / rating(gu, w), w['tons_down'] / rating(gd, w)
    # helper_play: the player runs every helper move by hand, so each district is a workload on top of
    # its money (author, 2026-12-09: "two helper operations is a lot to handle"; one is attractive)
    fixed = w['helper_day'] * cap + w['helper_station'] + w['helper_play']
    enter = lambda n: fixed + n * w['cut_in_km'] * w['train_km'] * cap
    per_m = lambda n: n * 2 * w['helper_km'] / 1000.0 * cap
    ok = os.environ.get('UW_HELPERS', 'both')   # directions that may have helper districts: up, down, both, none
    up, dn = ok in ('up', 'both'), ok in ('down', 'both')
    return (enter(n_up) if up else 1e12, enter(n_dn) if dn else 1e12, per_m(n_up), per_m(n_dn))

# gmax: the steepest grade anywhere (in a helper district); UW_GMAX (env, so the workers see it) for a line whose
# helper districts stop short of 4% (2026-12-09: lines at 3%, 3% + 3.5% helpers, 3% + 4% helpers)
LIMIT = dict(gmax=float(os.environ.get('UW_GMAX', '0.04')), over_soft=0.01, over_c=2e5, comp=0.035, rmin=60.0, rmax=600.0, reverse_tangent=30.0, clear=40.0, clear_back=800.0,
             # largest radius by how far the curve turns (2026-12-10, author: R 600 over 89 deg at km 122.8
             # "unrealistically wide", R 332 at km 108 "not sure they'd be good enough to survey that, in
             # this era"; hand fixes are "a general rule"): rbase (~52 km/h, 32 mph, on the curve), more
             # only so a gentle bend gets min_arc of arc, never over rmax
             rbase=250.0, min_arc=60.0)

def defl(P):
    """Deflection (rad, unsigned) at each PI of the polyline P; 0 at the ends."""
    u = np.diff(np.asarray(P, float), axis=0); u /= np.maximum(np.linalg.norm(u, axis=1)[:, None], 1e-9)
    d = np.arccos(np.clip(np.sum(u[:-1] * u[1:], axis=1), -1, 1))
    return np.r_[0.0, d, 0.0]

def rmax_of(D):
    """Largest radius for curves turning D (rad): LIMIT rbase, or enough for min_arc of arc, up to rmax."""
    D = np.abs(np.asarray(D, float))
    return np.minimum(LIMIT['rmax'], np.maximum(LIMIT['rbase'], LIMIT['min_arc'] / np.maximum(D, 1e-6)))

def rmin_of(D):
    """Smallest radius for curves turning D (rad): LIMIT rmin, or enough for min_arc of arc (author,
    2026-12-10, km 117.12: 6.9 deg on 24 m of arc "still quite sharp", a kink), up to rmax_of(D).
    Where the tangents leave no room for it fit_radii shrinks the curve anyway (a short arc, not no line)."""
    D = np.abs(np.asarray(D, float))
    return np.minimum(rmax_of(D), np.maximum(LIMIT['rmin'], LIMIT['min_arc'] / np.maximum(D, 1e-6)))
# Rock faces at 1/4:1 (Vose, Handbook of Railroad Construction, 1857, para. 105-106: "slopes one quarter to
# one"; para. 125: rock is "sometimes cut quite perpendicularly"). They were 1:1 here until 2026-12-09, which
# made a bench on ground over 45 deg impossible (the face never met the ground) and one on 35-40 deg
# dear, so the line kept off every cliff: the cut-and-fill of the lowlands priced on a canyon wall.
# Soil thins on steep ground: earth m on ground up to earth_flat deg across the line, earth_min by
# earth_steep, rock below. On ground too steep for a fill's toe to land, the low side is held by a dry
# rubble wall (stone from the cut) at the edge of the formation, up to wall_max m: the half-bench of
# mountain sidehill work. Its cross-section hw x (wall_top + wall_batter x hw) per m.
# Rock faces by the ground (2026-12-10, author: cuts "quite steep and rocky even for the ones that probably
# should be cuts"): the ground is steep where the rock is hard, so 1/4:1 only where the ground across the line
# is over earth_steep deg; on gentle ground the rock is soft shale, cut at rock_soft (1:1), between the two in between.
TEMPLATE = dict(cut_half=1.75, fill_half=2.0, rock_slope=4.0, rock_soft=1.0, earth_slope=1 / 1.5, fill_slope=1 / 1.5, earth=2.0,
                earth_min=0.3, earth_flat=20.0, earth_steep=45.0, wall_max=8.0, wall_top=0.6, wall_batter=0.2,
                reach=80.0, du=2.5)

# ---- ground: the game's own tiles (pre-carve copy), 2.5 m, kept as one stack on disk -----------
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRECARVE = _tp.PRECARVE
CACHE = _tp.GROUND_CACHE   # v4: all 5,553 tiles (2026-12-10, n3e corridor)
TILE = 500.0; K = 200; RES = TILE / K
# 30 m whole-basin drainage box (x0, z0, x1, z1); the branches have their own (UW_DRAIN_BOX)
DRAIN_BOX = tuple(float(v) for v in os.environ.get('UW_DRAIN_BOX', '-80000,-90000,30000,15000').split(','))
CREEKS = os.environ.get('UW_CREEKS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'creeks'))

def build_cache():
    import rrterrain
    meta = json.load(open(os.path.join(PRECARVE, 'Terrain.json'))); n = meta['heightmapResolution']
    import glob, re
    tiles = sorted({tuple(int(v) for v in re.match(r'tile_(-?\d+)_(-?\d+)\.riff', os.path.basename(p)).groups())
                    for p in glob.glob(os.path.join(PRECARVE, 'tile_*.riff'))})   # Terrain.json there lists only the first fetch
    if os.environ.get('UW_TILES'):                    # a cache of its own for part of the map (the branches: UW_TILES = json list)
        want = {tuple(v) for v in json.load(open(os.environ['UW_TILES']))['tiles']}; tiles = [t for t in tiles if t in want]
    os.makedirs(CACHE, exist_ok=True)
    S = np.lib.format.open_memmap(os.path.join(CACHE, 'stack.npy'), 'w+', np.float32, (len(tiles), K + 1, K + 1))
    q = np.arange(K + 1) * (n - 1) / K
    rr, cc = np.meshgrid(q, q, indexing='ij')
    keep = []
    for i, (tx, ty) in enumerate(tiles):
        p = os.path.join(PRECARVE, 'tile_%s_%s.riff' % (rrterrain.fmt(tx), rrterrain.fmt(ty)))
        if not os.path.exists(p): S[i] = np.nan; continue
        h = rrterrain.read_tile(p)['height']
        S[i] = map_coordinates(h, [rr, cc], order=1); keep.append(i)
        if i % 500 == 0: print(f'  ground cache {i}/{len(tiles)}', flush=True)
    S.flush(); np.save(os.path.join(CACHE, 'tiles.npy'), np.array(tiles, np.int32))
    print(f'ground cache: {len(keep)} tiles at {RES} m -> {CACHE}')

class Ground:
    """Bilinear height of the game's ground (pre-carve) at world x, z; NaN off the tiles."""
    def __init__(self):
        if not os.path.exists(os.path.join(CACHE, 'tiles.npy')): build_cache()
        self.S = np.load(os.path.join(CACHE, 'stack.npy'), mmap_mode='r')
        t = np.load(os.path.join(CACHE, 'tiles.npy'))
        self.tx0, self.ty0 = t[:, 0].min(), t[:, 1].min()
        self.lut = np.full((t[:, 1].max() - self.ty0 + 1, t[:, 0].max() - self.tx0 + 1), -1, np.int32)
        self.lut[t[:, 1] - self.ty0, t[:, 0] - self.tx0] = np.arange(len(t))
        self.flat = np.asarray(self.S).reshape(len(t), -1)

    def __call__(self, X, Z):
        X = np.asarray(X, float); Z = np.asarray(Z, float)
        tx = np.floor(X / TILE).astype(int); ty = np.floor(Z / TILE).astype(int)
        r_, c_ = ty - self.ty0, tx - self.tx0
        ok = (r_ >= 0) & (r_ < self.lut.shape[0]) & (c_ >= 0) & (c_ < self.lut.shape[1])
        idx = np.full(X.shape, -1); idx[ok] = self.lut[r_[ok], c_[ok]]
        fx = (X - tx * TILE) / RES; fz = (Z - ty * TILE) / RES
        c0 = np.clip(fx.astype(int), 0, K - 1); r0 = np.clip(fz.astype(int), 0, K - 1)
        ax = fx - c0; az = fz - r0
        ii = np.maximum(idx, 0); W = K + 1
        f = self.flat
        h = (f[ii, r0 * W + c0] * (1 - ax) * (1 - az) + f[ii, r0 * W + c0 + 1] * ax * (1 - az)
             + f[ii, (r0 + 1) * W + c0] * (1 - ax) * az + f[ii, (r0 + 1) * W + c0 + 1] * ax * az)
        return np.where(idx >= 0, h, np.nan)

# ---- water: drainage area from the pit-filled DEM (drainage.py) ----------------------------
class Water:
    def __init__(self):
        from drainage import Drainage
        self.D = Drainage(*DRAIN_BOX, fill=True, down=2)
    def __call__(self, X, Z): return self.D.area(X, Z)

# ---- washes: drainage on the game's own ground, 10 m -----------------------------------------
# The game has no culverts, so wherever the line crosses real drainage on a fill, the bank needs an
# opening: a short pile trestle, sized to the channel (author 2026-12-06: "washes get short pile
# trestles"; 2026-12-08: "there should be trestles elsewhere besides Gate Canyon, at least because of
# wash crossings"). The 30 m DEM can't tell a wash from a swale beside a river, so drainage is worked
# out on the game ground itself: priority-flood (pits filled), D8, accumulated area.
import numba as nb

@nb.njit(cache=True)
def _flood_d8(Z, cell):
    h, w = Z.shape; n = h * w
    F = Z.copy(); closed = np.zeros(n, np.uint8)
    heapv = np.empty(n, np.float64); heapi = np.empty(n, np.int64); hn = 0
    di = np.array([-1, -1, -1, 0, 0, 1, 1, 1]); dj = np.array([-1, 0, 1, -1, 1, -1, 0, 1])
    for r in range(h):
        for c in range(w):
            if not (F[r, c] == F[r, c]): closed[r * w + c] = 1; continue
            edge = r == 0 or c == 0 or r == h - 1 or c == w - 1
            if not edge:
                for k in range(8):
                    v = F[r + di[k], c + dj[k]]
                    if not (v == v): edge = True; break
            if edge:
                closed[r * w + c] = 1
                # push
                i = hn; hn += 1; heapv[i] = F[r, c]; heapi[i] = r * w + c
                while i > 0:
                    p = (i - 1) // 2
                    if heapv[p] <= heapv[i]: break
                    heapv[p], heapv[i] = heapv[i], heapv[p]; heapi[p], heapi[i] = heapi[i], heapi[p]; i = p
    order = np.empty(n, np.int64); no = 0
    while hn > 0:
        zc = heapv[0]; ic = heapi[0]
        hn -= 1; heapv[0] = heapv[hn]; heapi[0] = heapi[hn]; i = 0
        while True:
            l = 2 * i + 1; rr = l + 1; m = i
            if l < hn and heapv[l] < heapv[m]: m = l
            if rr < hn and heapv[rr] < heapv[m]: m = rr
            if m == i: break
            heapv[m], heapv[i] = heapv[i], heapv[m]; heapi[m], heapi[i] = heapi[i], heapi[m]; i = m
        order[no] = ic; no += 1
        r = ic // w; c = ic % w
        for k in range(8):
            r2 = r + di[k]; c2 = c + dj[k]
            if r2 < 0 or c2 < 0 or r2 >= h or c2 >= w: continue
            j = r2 * w + c2
            if closed[j]: continue
            closed[j] = 1
            if F[r2, c2] <= zc + 1e-3: F[r2, c2] = zc + 1e-3
            i = hn; hn += 1; heapv[i] = F[r2, c2]; heapi[i] = j
            while i > 0:
                p = (i - 1) // 2
                if heapv[p] <= heapv[i]: break
                heapv[p], heapv[i] = heapv[i], heapv[p]; heapi[p], heapi[i] = heapi[i], heapi[p]; i = p
    # D8 on the filled surface, accumulated from the highest cell down (reverse flood order)
    A = np.zeros(n, np.float32)
    for q in range(no):
        ic = order[q]; A[ic] = 1.0
    for q in range(no - 1, -1, -1):
        ic = order[q]; r = ic // w; c = ic % w; best = 0.0; bj = -1
        for k in range(8):
            r2 = r + di[k]; c2 = c + dj[k]
            if r2 < 0 or c2 < 0 or r2 >= h or c2 >= w: continue
            v = F[r2, c2]
            if not (v == v): continue
            s = (F[r, c] - v) / (1.4142 if (di[k] != 0 and dj[k] != 0) else 1.0)
            if s > best: best = s; bj = r2 * w + c2
        if bj >= 0: A[bj] += A[ic]
    return A.reshape(h, w) * (cell * cell / 1e6)

def Drainage_coarse():
    from drainage import Drainage
    return Drainage(*DRAIN_BOX, fill=True, down=2)

class Washes:
    """Drainage area (km2) on the game ground at 10 m, over the fetched tiles."""
    CELL = 10.0
    CHANNEL = 0.5          # km2: a channel for HAND (a creek or a big wash)
    def __init__(self, G=None):
        p = os.path.join(CACHE, 'drain10')
        if os.path.exists(os.path.join(p, 'dch.npy')):          # memory-mapped: the workers share one copy
            ld = lambda k: np.load(os.path.join(p, k + '.npy'), mmap_mode='r')
            self.A, self.hand, self.ach, self.dch = ld('A'), ld('hand'), ld('ach'), ld('dch')
            self.x0, self.z0 = (float(v) for v in np.load(os.path.join(p, 'origin.npy'))); return
        G = G or Ground(); t = np.load(os.path.join(CACHE, 'tiles.npy')); k = int(TILE / self.CELL)
        tx0, ty0 = t[:, 0].min(), t[:, 1].min(); W_ = (t[:, 0].max() - tx0 + 1) * k; H_ = (t[:, 1].max() - ty0 + 1) * k
        Z = np.full((H_, W_), np.nan, np.float64); step = int(self.CELL / RES)
        for i, (tx, ty) in enumerate(t):
            blk = np.asarray(G.S[i])[:K:step, :K:step]
            Z[(ty - ty0) * k:(ty - ty0 + 1) * k, (tx - tx0) * k:(tx - tx0 + 1) * k] = blk
        print(f'washes: drainage on {np.isfinite(Z).sum() / 1e6:.1f} M cells at {self.CELL:.0f} m ...', flush=True)
        self.A = _flood_d8(Z, self.CELL).astype(np.float32); self.x0, self.z0 = tx0 * TILE, ty0 * TILE
        # Floodplain: height above the nearest real channel (HAND) and that channel's size. The
        # corridor's tiles don't hold the big creeks' whole basins, so a channel's area is the
        # larger of this and the 30 m DEM's (pit-filled, whole basin) where it is a creek already.
        from scipy.ndimage import distance_transform_edt
        ch = self.A >= self.CHANNEL
        D = Drainage_coarse()
        rr, cc = np.nonzero(ch); xc = self.x0 + (cc + 0.5) * self.CELL; zc = self.z0 + (rr + 0.5) * self.CELL
        Ach = self.A[ch].copy(); big = Ach >= 1.0
        Ach[big] = np.maximum(Ach[big], D.area(xc[big], zc[big]))
        Afull = np.zeros(self.A.shape, np.float32); Afull[ch] = Ach
        dist, (ir, ic) = distance_transform_edt(~ch, return_indices=True)
        self.hand = np.where(np.isfinite(Z), Z - Z[ir, ic], np.nan).astype(np.float16)
        self.ach = Afull[ir, ic].astype(np.float32); self.dch = np.minimum(dist * self.CELL, 6e4).astype(np.float16)
        del dist, ir, ic
        os.makedirs(p, exist_ok=True)
        for k_, v in (('A', self.A), ('hand', self.hand), ('ach', self.ach), ('origin', np.array([self.x0, self.z0])), ('dch', self.dch)):
            np.save(os.path.join(p, k_ + '.npy'), v)
    def flood(self, X, Z):
        """Height above the nearest channel (m), that channel's drainage (km2), distance to it (m)."""
        c = np.clip(np.floor((np.asarray(X) - self.x0) / self.CELL).astype(int), 0, self.A.shape[1] - 1)
        r = np.clip(np.floor((np.asarray(Z) - self.z0) / self.CELL).astype(int), 0, self.A.shape[0] - 1)
        return self.hand[r, c].astype(float), self.ach[r, c].astype(float), self.dch[r, c].astype(float)
    def __call__(self, X, Z):
        c = np.floor((np.asarray(X) - self.x0) / self.CELL).astype(int); r = np.floor((np.asarray(Z) - self.z0) / self.CELL).astype(int)
        ok = (r >= 0) & (c >= 0) & (r < self.A.shape[0]) & (c < self.A.shape[1])
        out = np.zeros(np.shape(c), np.float32)
        # a channel is one cell wide: take the most within a cell either way
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr = np.clip(r + dr, 0, self.A.shape[0] - 1); cc = np.clip(c + dc, 0, self.A.shape[1] - 1)
                out = np.maximum(out, np.where(ok, self.A[rr, cc], 0))
        return out

# ---- geometry: tangents and circular curves from PIs ---------------------------------------
class Layout:
    """PIs P (n, 2) and radii R (n,) -> tangents and arcs. ok is False if a curve doesn't fit or
    a reverse pair has under LIMIT['reverse_tangent'] of tangent between."""
    def __init__(self, P, R):
        P = np.asarray(P, float); R = np.asarray(R, float); n = len(P); self.P, self.R, self.n = P, R, n
        d = np.diff(P, axis=0); Ls = np.hypot(d[:, 0], d[:, 1]); self.ok = bool((Ls > 1e-6).all())
        u = d / np.maximum(Ls, 1e-9)[:, None]
        D = np.zeros(n)
        D[1:-1] = np.arctan2(u[:-1, 0] * u[1:, 1] - u[:-1, 1] * u[1:, 0], np.einsum('ij,ij->i', u[:-1], u[1:]))
        T = R * np.tan(np.abs(D) / 2); T[0] = T[-1] = 0
        tl = Ls - T[:-1] - T[1:]
        rev = np.zeros(n - 1, bool); rev[1:-1] = np.sign(D[1:-2]) * np.sign(D[2:-1]) < 0
        need = np.where(rev, LIMIT['reverse_tangent'], 0.0)
        self.slack = tl - need; self.ok &= bool((self.slack >= -1e-6).all())
        self.D, self.T, self.u, self.tl = D, T, u, tl
        # elements: line i (after PI i), then arc at PI i+1
        s = 0.0; el = []; self.BC = np.zeros(n); self.EC = np.zeros(n)
        for i in range(n - 1):
            p0 = P[i] + u[i] * T[i]
            el.append((0, s, max(tl[i], 0.0), p0[0], p0[1], u[i, 0], u[i, 1], 0, 0)); s += max(tl[i], 0.0)
            j = i + 1
            self.BC[j] = s
            if j < n - 1 and abs(D[j]) > 1e-9:
                pc = P[j] - u[i] * T[j]; sg = np.sign(D[j])
                O = pc + np.array([-u[i, 1], u[i, 0]]) * sg * R[j]
                a0 = math.atan2(pc[1] - O[1], pc[0] - O[0]); L = abs(D[j]) * R[j]
                el.append((1, s, L, O[0], O[1], a0, sg, R[j], 0)); s += L
            self.EC[j] = s
        self.BC[0] = self.EC[0] = 0.0; self.length = s
        self.el = np.array(el)

    def at(self, s):
        """x, z, heading (unit vector), curvature (1/m, unsigned) at chainages s."""
        s = np.asarray(s, float); E = self.el
        k = np.clip(np.searchsorted(E[:, 1], s, side='right') - 1, 0, len(E) - 1)
        e = E[k]; ds = s - e[:, 1]
        line = e[:, 0] == 0
        x = np.where(line, e[:, 3] + e[:, 5] * ds, 0.0); z = np.where(line, e[:, 4] + e[:, 6] * ds, 0.0)
        hx = np.where(line, e[:, 5], 0.0); hz = np.where(line, e[:, 6], 0.0); kap = np.zeros(len(s))
        a = ~line
        if a.any():
            R = e[a, 7]; sg = e[a, 6]; ang = e[a, 5] + sg * ds[a] / R
            x[a] = e[a, 3] + R * np.cos(ang); z[a] = e[a, 4] + R * np.sin(ang)
            hx[a] = -sg * np.sin(ang); hz[a] = sg * np.cos(ang); kap[a] = 1 / R
        return x, z, np.c_[hx, hz], kap

# ---- cross-sections -------------------------------------------------------------------------
HL = np.arange(-50.0, 46.0, 1.0)     # formation minus centre-line ground (m)

def soil(xs, t=TEMPLATE):
    """Earth depth (m) and rock face (rise per m) on ground sloping xs deg across the line."""
    f = np.clip((np.asarray(xs, float) - t['earth_flat']) / (t['earth_steep'] - t['earth_flat']), 0, 1)
    return t['earth'] + (t['earth_min'] - t['earth']) * f, t['rock_soft'] + (t['rock_slope'] - t['rock_soft']) * f

def sections(G, x, z, hd, along=12.5):
    """Per station: centre ground g0 (S,), and over HL: cut earth, cut rock, fill (m2), each
    (S, H), with NaN where the face or toe doesn't reach the ground within TEMPLATE['reach'].
    Each side is walked outward from the centre: a side whose ground at the formation edge is
    above the formation is in cut (counted until the face daylights), else in fill (until the toe)."""
    t = TEMPLATE; du = t['du']; J = int(t['reach'] / du) + 1; uo = np.arange(J) * du
    nx, nz = -hd[:, 1], hd[:, 0]
    # Each station stands for the line +-along m either way: average the ground over five slices of
    # it, so a thin fin or gully counts by how much of the station it fills (25 m single sections
    # made the whole line's cost swing 3% with where the stations fell, all of it in rough country).
    ts = np.linspace(-along, along, 5) * 0.8 if along > 0 else np.zeros(1)
    Gs = np.mean([np.stack([G(x[:, None] + t * hd[:, 0:1] + sg * nx[:, None] * uo, z[:, None] + t * hd[:, 1:2] + sg * nz[:, None] * uo)
                            for sg in (1, -1)], 1) for t in ts], axis=0)
    g0 = Gs[:, 0, 0].copy()
    if np.isnan(g0).all(): g0[:] = 1600.0
    elif np.isnan(g0).any():                                 # off the tiles: carry the ground across (plan cost keeps the line off)
        ok = ~np.isnan(g0); g0 = np.interp(np.arange(len(g0)), np.flatnonzero(ok), g0[ok])
    Gs = np.where(np.isnan(Gs), g0[:, None, None], Gs)       # unknown ground beside the line: level with the centre
    # soil depth from the ground's slope across the line, 20 m either side
    j20 = min(J - 1, int(round(20.0 / du)))
    xs = np.degrees(np.arctan(np.abs(Gs[:, 0, j20] - Gs[:, 1, j20]) / (2 * j20 * du)))
    ea, rsa = soil(xs)
    p = PRICE
    tp = np.array([t['cut_half'], t['fill_half'], t['rock_slope'], t['earth_slope'], t['fill_slope'], 0.0, du,
                   t['wall_max'], t['wall_top'], t['wall_batter'], p['place'] + p['borrow'], p['wall']])
    tp = np.r_[tp, p['deep_h'], p['deep_q']]
    ce, cr, fl, wl, dq, ws = _sections(np.ascontiguousarray(Gs), g0, HL, tp, ea, rsa)
    return g0, ce, cr, fl, wl, dq, ws

import numba as nb
@nb.njit(cache=True)
def _sections(Gs, g0, HL, tp, eas, rss):
    """cut earth, cut rock, fill, wall (m2) over HL, and which sides are walled (bit 0 left, bit 1 right)."""
    ch, fh, rs, es, fs, du = tp[0], tp[1], tp[2], tp[3], tp[4], tp[6]
    wmax, wtop, wbat, pfill, pwall, dh, dq_ = tp[7], tp[8], tp[9], tp[10], tp[11], tp[12], tp[13]
    S, _, J = Gs.shape; H = len(HL)
    ce = np.zeros((S, H)); cr = np.zeros((S, H)); fl = np.zeros((S, H)); wl = np.zeros((S, H)); dq = np.zeros((S, H)); ws = np.zeros((S, H), np.int8)
    je = int(np.ceil(fh / du))                                # first sample at or past the fill's edge: the wall's foot
    for i in range(S):
        ea = eas[i]; rs = rss[i]
        for k in range(H):
            f = g0[i] + HL[k]; c0 = max(g0[i] - f, 0.0); f0 = max(f - g0[i], 0.0); e0 = min(c0, ea)
            a_e = 0.0; a_r = 0.0; a_f = 0.0; a_w = 0.0; a_d = 0.0; bits = 0; bad = False
            for sd in range(2):
                a_e += du * 0.5 * e0; a_r += du * 0.5 * (c0 - e0); a_f += du * 0.5 * f0; ex = max(c0 - dh, 0.0); a_d += du * 0.5 * (ex + ex * ex / dq_)
                if Gs[i, sd, 1] > f:                          # cut side
                    done = False; first = -1.0
                    for j in range(1, J):
                        u = j * du; D = Gs[i, sd, j] - (f + max(u - ch, 0.0) * rs)
                        if D <= 0: done = True; break
                        if first < 0: first = D
                        de = min(D, ea); a_e += du * de; a_r += du * (D - de); ex = max(D - dh, 0.0); a_d += du * (ex + ex * ex / dq_)
                    if not done: bad = True
                    if first > 0:                             # earth top of the face at 1.5:1, not 1:1: a thin wedge
                        de = min(first, ea); a_e += 0.5 * de * de * (1.0 / es - 1.0 / rs)
                else:                                         # fill side: sloped bank to its toe, or a wall at the edge
                    done = False; a_p = 0.0; a_in = 0.0; jt = 0
                    for j in range(1, J):
                        u = j * du; D = (f - max(u - fh, 0.0) * fs) - Gs[i, sd, j]
                        if D <= 0: done = True; jt = j; break
                        a_p += du * D
                    # a toe landing at the lip of a drop (over 50 deg for the next 10 m) doesn't hold:
                    # the bank would run on down the cliff (2026-12-10: 45 deg sandy fills ending on a
                    # sheer rock wall, km 71.4, 73.2, 73.3). A wall, or no section.
                    if done and jt + 4 < J and Gs[i, sd, jt] - Gs[i, sd, jt + 4] > 4 * du * 1.19: done = False
                    for j in range(1, je + 1):
                        u = min(j * du, fh); D = f - Gs[i, sd, j]
                        if D > 0: a_in += (du if j * du <= fh else fh - (j - 1) * du) * D
                    hw = f - Gs[i, sd, je] if je < J else 0.0
                    wa = hw * (wtop + wbat * hw) if hw > 0 else 0.0
                    walled = hw > 0.5 and hw <= wmax and (not done or pfill * a_in + pwall * wa < pfill * a_p)
                    if walled: a_f += a_in; a_w += wa; bits |= 1 << sd
                    elif done: a_f += a_p
                    else: bad = True
            if bad: ce[i, k] = np.nan; cr[i, k] = np.nan; fl[i, k] = np.nan; wl[i, k] = np.nan; dq[i, k] = np.nan
            else: ce[i, k] = a_e; cr[i, k] = a_r; fl[i, k] = a_f; wl[i, k] = a_w; dq[i, k] = a_d; ws[i, k] = bits
    return ce, cr, fl, wl, dq, ws

# ---- grade line by dynamic programming ------------------------------------------------------
BIN = 0.1
PIN, PIN_PRICE = 5, 2e4          # ends pinned within PIN bins, at PIN_PRICE per m off the pin
NB = int(round((HL[-1] - HL[0]) / BIN))     # bins per station: its band of HL around its own ground
import numba as nb

@nb.njit(cache=True)
def _dp(g0, ce, cr, fl, wl, dq, lam, wt, w, ds, e_a, e_b, pr, steep_t, steep_c, rul_t, rul_c, hp, op, cp, m_a, m_b, clr, bed, fwl, frt, fh, cen, band, nm):
    """Grade line DP. Station i carries bins j = 0..NB over rail heights base[i] + j*BIN, base[i] =
    g0[i] + HL[0] snapped to the global lattice. State s = 3 * structure + helper mode: structure
    0 ground, 1 trestle, 2 tunnel; mode 0 none, 1 helper district climbing up-chainage, 2 climbing
    down-chainage. Grade over the ruling grade rul_t (climbing up-chainage, climbing down) pays rul_c per m, except climbing in the
    direction of the district it lies in. hp: entering a district climbing up, climbing down;
    per m in a district climbing up, climbing down. m_a, m_b: helper mode pinned at the first and
    last station (a window inside the line: the whole line's mode there, entered free), or -1 (free;
    entering pays).
    pr: earth, rock, place, trestle, trestle_h, bridge, trestle_max, tunnel, portals, cover, rise, ...;
    22, 23: rise per m climbed up-chainage, down-chainage (rise_dir())."""
    n = len(g0); INF = 1e18; H0 = -50.0; nb_ = int(round(95.0 / 0.1)) + 1
    lo = np.empty(n, np.int64)
    for i in range(n): lo[i] = int(np.floor((g0[i] + H0) / 0.1))
    cur = np.full((9, nb_), INF); nxt = np.full((9, nb_), INF)
    pre = np.full((9, nb_), INF); pmp = np.zeros((9, nb_), np.int8)
    bd = np.zeros((n, 9, nb_), np.int8); bs = np.zeros((n, 9, nb_), np.int8)
    def_cost = np.empty(3); best = np.empty(9); bdd = np.zeros(9, np.int64); bmp = np.zeros(9, np.int64)
    hm = np.array([0.0, hp[2], hp[3]])
    for i in range(n):
        if i > 0:
            # mode changes between stations: leave a district free, enter one at hp[0]
            for sp in range(3):
                for jp in range(nb_):
                    v0 = cur[sp * 3, jp]; v1 = cur[sp * 3 + 1, jp]; v2 = cur[sp * 3 + 2, jp]
                    m = v0; k = 0
                    if v1 < m: m = v1; k = 1
                    if v2 < m: m = v2; k = 2
                    pre[sp * 3, jp] = m; pmp[sp * 3, jp] = k
                    if v1 <= v0 + hp[0]: pre[sp * 3 + 1, jp] = v1; pmp[sp * 3 + 1, jp] = 1
                    else: pre[sp * 3 + 1, jp] = v0 + hp[0]; pmp[sp * 3 + 1, jp] = 0
                    if v2 <= v0 + hp[1]: pre[sp * 3 + 2, jp] = v2; pmp[sp * 3 + 2, jp] = 2
                    else: pre[sp * 3 + 2, jp] = v0 + hp[1]; pmp[sp * 3 + 2, jp] = 0
        # only rail heights within band of cen (the current grade line); band <= 0: all of them
        jlo = 0; jhi = nb_ - 1
        if band > 0:
            jlo = max(0, int(np.ceil((cen[i] - band) / 0.1)) - lo[i]); jhi = min(nb_ - 1, int(np.floor((cen[i] + band) / 0.1)) - lo[i])
        for s_ in range(9):
            for jl in range(nb_): nxt[s_, jl] = INF
        for jl in range(jlo, jhi + 1):
            e = (lo[i] + jl) * 0.1; h = e - g0[i]
            x = h - H0; k = int(np.floor(x))
            if k < 0: k = 0
            if k > ce.shape[1] - 2: k = ce.shape[1] - 2
            f = x - k
            a = ce[i, k] * (1 - f) + ce[i, k + 1] * f; b = cr[i, k] * (1 - f) + cr[i, k + 1] * f; c = fl[i, k] * (1 - f) + fl[i, k + 1] * f
            cg = a * (pr[0] - lam[i]) + b * (pr[1] - lam[i]) + c * (pr[2] + lam[i]) + (wl[i, k] * (1 - f) + wl[i, k + 1] * f) * pr[16] + (dq[i, k] * (1 - f) + dq[i, k + 1] * f) * pr[17]
            if not (cg == cg): cg = INF            # NaN: no section there
            if op[i] and h > 1.0: cg = INF          # a wash: no bank across it
            if h > pr[20]: cg += pr[21] * ((h - pr[20]) + (h - pr[20]) ** 2 / 8.0)   # a high fill (see PRICE['fill_deep'])
            if clr[i] > 0: cg += pr[12]             # a creek: bridged with clearance; short of it (on the ground, or a low deck) all but forbidden
            if bed[i] == bed[i] and e < bed[i] + 0.5: cg += pr[12]   # on the ground below a creek's bed beside the line: the cut takes the creek
            if fwl[i] == fwl[i]:                    # on the floodplain: washouts and scour, less the higher the rail stands over the water
                fr = 1.0 - (e - fwl[i]) / (fh[i] * 4.0 / 3.0)   # free a third of the flood height over it (1 m on a big river)
                if fr > 0: cg += frt[i] * min(fr, 1.0)
            cb = pr[3] + pr[4] * h + pr[11] * h * h if (h >= 1.0 and h <= pr[6]) else INF
            if clr[i] > 0 and h < clr[i]: cb += pr[12]
            if clr[i] > 0: cb *= pr[13]            # bents in a creek's channel: floods and drift knock them down
            ct = pr[7] + (pr[12] if clr[i] > 0 else 0.0) if -h >= pr[9] else INF   # under a creek bed: as short of clearance
            def_cost[0] = cg * wt[i]; def_cost[1] = cb * wt[i]; def_cost[2] = ct * wt[i]
            if i == 0:
                off = abs(e - e_a)
                for s_ in range(9): nxt[s_, jl] = INF
                if off <= PIN * 0.1 + 1e-9:
                    pin = PIN_PRICE * off
                    nxt[0, jl] = def_cost[0] + pin; nxt[3, jl] = def_cost[1] + pr[5] + pin; nxt[6, jl] = def_cost[2] + pr[8] + pin
                    if m_a > 0:                       # a window starting inside a district: already in it, no entry
                        for st_ in range(3):
                            nxt[st_ * 3 + m_a, jl] = nxt[st_ * 3, jl]; nxt[st_ * 3, jl] = INF
                    elif m_a < 0:
                        for m_ in range(1, 3):
                            nxt[m_, jl] = nxt[0, jl] + hp[m_ - 1]; nxt[3 + m_, jl] = nxt[3, jl] + hp[m_ - 1]; nxt[6 + m_, jl] = nxt[6, jl] + hp[m_ - 1]
                continue
            ww = w[i - 1]; d = ds[i - 1]
            for s_ in range(9): best[s_] = INF
            for dd in range(-ww, ww + 1):
                jp = lo[i] + jl - dd - lo[i - 1]
                if jp < 0 or jp >= nb_: continue
                ad = abs(dd); gr = ad * 0.1 / d + cp[i - 1]       # compensated grade
                pen = (pr[22] if dd > 0 else pr[23]) * ad * 0.1    # rise: rise_dir(), by direction climbed
                for q in range(len(steep_t)):
                    if gr > steep_t[q]: pen += steep_c[q] * d
                # rulings(): climbing up-chainage, down-chainage; a level curve is climbed (its compensation) both ways
                over = gr > (rul_t[0] if dd > 0 else (rul_t[1] if dd < 0 else min(rul_t[0], rul_t[1])))
                if gr > pr[19] + 1e-6: pen += pr[18] * d          # past the book limit (soft, see stations())
                for mt in range(nm):
                    # a helper district is one climb, foot to summit: no descending inside it (2026-12-09:
                    # districts ran on over a summit and down the far side to take in the next climb, km 24-88)
                    if (mt == 1 and dd < 0) or (mt == 2 and dd > 0): continue
                    pm = pen + hm[mt] * d
                    if over and not ((mt == 1 and dd > 0) or (mt == 2 and dd < 0)): pm += rul_c * d
                    for sp in range(3):
                        v = pre[sp * 3 + mt, jp] + pm
                        if v < best[sp * 3 + mt]: best[sp * 3 + mt] = v; bdd[sp * 3 + mt] = dd; bmp[sp * 3 + mt] = pmp[sp * 3 + mt, jp]
            # structure: entering a trestle or tunnel pays; leaving is free. Either end of a trestle
            # meets the bank at its height there: an abutment, dear past a few metres
            ab = pr[14] * max(0.0, h - pr[15]) ** 2
            for mt in range(nm):
                b0 = best[mt]; b1 = best[3 + mt]; b2 = best[6 + mt]
                m0 = b0; f0 = 0
                if b1 + ab < m0: m0 = b1 + ab; f0 = 1
                if b2 < m0: m0 = b2; f0 = 2
                m1 = b1; f1 = 1
                if b0 + pr[5] + ab < m1: m1 = b0 + pr[5] + ab; f1 = 0
                m2 = b2; f2 = 2
                if b0 + pr[8] < m2: m2 = b0 + pr[8]; f2 = 0
                nxt[mt, jl] = m0 + def_cost[0]; nxt[3 + mt, jl] = m1 + def_cost[1]; nxt[6 + mt, jl] = m2 + def_cost[2]
                for st_, fp in ((0, f0), (1, f1), (2, f2)):
                    q = fp * 3 + mt
                    bs[i, st_ * 3 + mt, jl] = fp * 3 + bmp[q]; bd[i, st_ * 3 + mt, jl] = bdd[q]
        for s_ in range(9):
            for jl in range(nb_): cur[s_, jl] = nxt[s_, jl]
    # end pin
    tot = INF; sb = 0; jb = 0
    for jl in range(nb_):
        e = (lo[n - 1] + jl) * 0.1; off = abs(e - e_b)
        if off > PIN * 0.1 + 1e-9: continue
        for s_ in range(9):
            if m_b >= 0 and s_ % 3 != m_b: continue
            v = cur[s_, jl] + PIN_PRICE * off
            if v < tot: tot = v; sb = s_; jb = jl
    prof = np.empty(n); state = np.empty(n, np.int64)
    if tot >= INF / 10: return INF, prof, state
    s_ = sb; jl = jb
    for i in range(n - 1, -1, -1):
        prof[i] = (lo[i] + jl) * 0.1; state[i] = s_
        if i == 0: break
        sp = bs[i, s_, jl]; dd = bd[i, s_, jl]
        jl = lo[i] + jl - dd - lo[i - 1]; s_ = sp
    return tot, prof, state

def flood_height(A):
    """How high a creek of A km2 floods over its level (m): see PRICE flood_h, flood_h_min, flood_A."""
    p = PRICE
    f = np.log10(np.maximum(np.asarray(A, float), p['stream_area']) / p['stream_area']) / math.log10(p['flood_A'] / p['stream_area'])
    return p['flood_h_min'] + (p['flood_h'] - p['flood_h_min']) * np.clip(f, 0.0, 1.0)

BAND = 8.0       # m: the DP first searches rail heights this close to the current grade line (cen)

def grade_line(st, e_a, e_b, lam, want=False, modes=(-1, -1), cen=None):
    """Best grade line for stations st (from stations()), rail pinned near e_a and e_b at the
    ends, mass-haul shadow price lam per station. Returns the cost, and if want the profile:
    rail, state (0 ground, 1 trestle, 2 tunnel), helper (0 none, 1 district climbing
    up-chainage, 2 down) and volumes per station."""
    p = PRICE
    pr = np.array([p['earth'], p['rock'], p['place'], p['trestle'], p['trestle_h'], p['bridge'], p['trestle_max'],
                   p['tunnel'], p['portals'], p['cover'], p['rise'], p['trestle_h2'], p['creek_short'], p['channel_trestle'], p['abut'], p['abut_h'], p['wall'], p['rock'] * p['deep_x'], LIMIT['over_c'], LIMIT['gmax'], p['fill_deep_h'], p['fill_deep'], *rise_dir()])
    stt = np.array([t for t, c in p['steep']]); stc = np.array([c for t, c in p['steep']])
    hp = np.array(helper_prices())
    # no helper districts possible here: one mode, not three (a third of the work)
    nm = 1 if (hp[0] >= 1e11 and hp[1] >= 1e11 and modes[0] <= 0 and modes[1] <= 0) else 3
    args = (st['g0'], st['cut_e'], st['cut_r'], st['fill'], st['wall'], st['deep'], np.asarray(lam, float), st['wt'],
            st['w'].astype(np.int64), st['ds'], float(e_a), float(e_b), pr, stt, stc,
            np.array(rulings(), float), float(p['ruling_c']), hp, st['open'].astype(np.uint8), st['comp'], int(modes[0]), int(modes[1]), st['clear'], st['bed'], st['fwl'], st['frt'], st['ffh'])
    tot = math.inf
    if cen is not None:
        # first within BAND of the current grade line (~6x less work); if that finds nothing or the
        # answer runs along the band's edge, the full range of heights
        cen = np.asarray(cen, float)
        tot, prof, s9 = _dp(*args, cen, BAND, nm)
        if tot >= 1e17 or np.max(np.abs(prof - cen)) > BAND - 0.3: tot = math.inf
    if not tot < 1e17:
        tot, prof, s9 = _dp(*args, np.zeros(len(st['g0'])), 0.0, nm)
    if tot >= 1e17: return (math.inf, None) if want else math.inf
    if not want: return tot
    state, helper = s9 // 3, s9 % 3
    n = len(prof); hh = prof - st['g0']
    vol = {k: np.array([np.interp(hh[i], HL, st[k][i]) for i in range(n)]) for k in ('cut_e', 'cut_r', 'fill', 'wall', 'deep')}
    for k in vol: vol[k] = np.where(state == 0, np.nan_to_num(vol[k]), 0.0) * st['wt']
    kk = np.clip(np.rint(hh - HL[0]).astype(int), 0, len(HL) - 1)
    wside = np.where(state == 0, st['wside'][np.arange(n), kk], 0)      # walled sides: bit 0 left, bit 1 right of the line
    return tot, dict(rail=prof, state=state, helper=helper, wside=wside, **vol)

def anchored(s0, s1, a, b, step):
    """Chainages from s0 to s1, exactly step m apart except where pieces join: going back from a,
    on from a to b, and on from b (a = b = None: from s0). Two trial lines that differ only between
    a and b are then sampled at the very same ground points outside it, and every grade step but a
    join or two is the full station: otherwise sampling noise, picked out by the search, passed
    for gains, and stations a few mm short of 25 m made the ruling grade 3.6% (2026-12-08)."""
    def run(x0, x1):                                   # x0, x0 + step, ..., x1 (last piece merged if short)
        if x1 - x0 < 1e-9: return np.array([x0])
        v = x0 + np.arange(0, x1 - x0 + 1e-9, step)
        if x1 - v[-1] > 1e-9:
            if x1 - v[-1] < step / 2 and len(v) > 1: v[-1] = x1
            else: v = np.r_[v, x1]
        return v
    if a is None: return run(s0, s1)
    if np.ndim(a):
        # joins (optimize.Line.joins): runs forward from s0 and from each join. The whole line keeps
        # its stations through a move that changes its length: before the move's stretch they stay put,
        # after it they shift with the line (2026-12-10: re-sampled at a new phase, the whole line's
        # price moved +-0.25 M with the line unchanged, and the optimizer's rounds were noise)
        cuts = [float(j) for j in np.sort(np.asarray(a, float)) if s0 + 1.0 < j < s1 - 1.0]
        ends = [s0] + cuts + [s1]
        return np.r_[np.concatenate([run(ends[k], ends[k + 1])[:-1] for k in range(len(ends) - 1)]), s1]
    pre = a - run(0.0, a - s0)[::-1]
    return np.r_[pre[:-1], run(a, b)[:-1], run(b, s1)]

def span(s, lo, hi):
    """Stations of an opening lo..hi: round(length / spacing) of them, at least one, centred on it.
    By position alone (s within lo..hi) a 25 m opening took one station or two as the stations fell,
    its trestle 25 m or 50 m, and the search picked the phases that dropped one (2026-12-10: the same
    line priced 12.06-12.92 M by station phase alone, most of it trestles)."""
    m = np.zeros(len(s), bool)
    if hi < s[0] - 25.0 or lo > s[-1] + 25.0: return m
    dsm = float(np.median(np.diff(s))) if len(s) > 1 else 25.0
    n = max(1, int(round((hi - lo) / dsm)))
    c = 0.5 * (lo + hi); i0 = int(np.argmin(np.abs(s - c)))
    a_ = i0 - (n - 1) // 2 if s[i0] >= c else i0 - n // 2
    m[max(0, a_):max(0, a_ + n)] = True
    return m

def stations(G, W, lay, s0, s1, ds=20.0, WF=None, anchors=(None, None)):
    """Stations about every ds m from s0 to s1 along a Layout (anchored, see anchored()), with
    their sections, grade limits and the horizontal (plan) cost of the stretch."""
    s = anchored(s0, s1, anchors[0], anchors[1], ds); n = len(s); d = np.diff(s)
    x, z, hd, kap = lay.at(s)
    g0, ce, cr, fl, wl, dq, wsd = sections(G, x, z, hd)
    Dc = 1746.4 * kap                                                # degree of curve (100 ft chord) ~ 1746.4 / R
    comp = LIMIT['comp'] / 100 * np.maximum(Dc[:-1], Dc[1:])       # curve compensation: a curve counts as this much grade
    # the DP may go to gmax + over_soft, at over_c per m past gmax: a seed or a trial a little over the
    # book limit is priced out instead of having no grade line at all (2026-12-09: fitted route seeds
    # 1-5% short of their route's length died at round 0)
    gm = LIMIT['gmax'] + LIMIT['over_soft'] - comp
    w = np.floor(gm * d / BIN + 0.05).astype(int)            # (+0.05 bin: 0.04 * 25 / 0.1 is 9.999... in floating point, which made the ruling grade 3.6%)
    wt = np.r_[d / 2, 0] + np.r_[0, d / 2]
    p = PRICE
    if WF is not None:
        # floodplain: ground within p['flood_h'] m of a creek's level, beside it. Running on it, or
        # across it on a bank, is paid per m by the creek's size (washouts, scour, a long bank to
        # keep up); the bench above is free. "One avoids crossing rivers if the side you're on is
        # perfectly good" (author, 2026-12-08).
        hand, A, dch = WF.flood(x, z)
        # a creek beside the line (2026-12-09): the formation may not be below its bed within
        # bed_reach m of its channel, or the cut becomes the creek (the 3% line ran 3 km in a trench
        # 4-22 m below a 12 km2 creek's bed in the side canyon west of Gate Canyon)
        bedc = np.where((A >= p['stream_area']) & (dch <= p['bed_reach']), g0 - hand, np.nan)
        ffh = flood_height(A)
        inpl = (hand <= ffh) & (A >= p['stream_area']) & (dch <= 400)
        # priced in the grade line by the RAIL's height above the water (2026-12-10, author: the River
        # Branch "doesn't seem to follow the river at all": by the ground's height, the whole flat floor
        # of a big river's valley paid ~330 per m whatever the track stood on, so the line climbed 50-60 m
        # onto the benches; a bank above the flood line is safe, and the DP pays its fill instead)
        fwl = np.where(inpl, g0 - hand, np.nan)                      # the creek's level beside the station
        frt = np.where(inpl, p['stream'] * (1 + np.log10(np.maximum(A, 1e-9) / p['stream_area'])), 0.0)
        stream = np.zeros(len(g0))
    else:
        A = W(x, z)
        stream = np.where(A > p['stream_area'], p['stream'] * (1 + np.log10(np.maximum(A, 1e-9) / p['stream_area'])), 0.0)
    if WF is None: bedc = np.full(len(g0), np.nan); fwl = np.full(len(g0), np.nan); frt = np.zeros(len(g0)); ffh = np.full(len(g0), PRICE['flood_h'])
    off = np.isnan(g0)
    # near the edge of the fetched ground: the map export leaves out track within ~100 m of an unfetched
    # tile, and the line drifted there unseen (2026-12-10: 1.25 km missing at km 122.8-124.05). A
    # station with no ground somewhere within edge_reach m pays edge per m.
    ang = np.arange(8) * np.pi / 4
    near = np.isnan(G(x[:, None] + p['edge_reach'] * np.cos(ang), z[:, None] + p['edge_reach'] * np.sin(ang))).any(axis=1)
    plan = float(np.sum(wt * (p['track'] + stream + off * p['offmap'] + (near & ~off) * p['edge'])))
    # wash crossings: peaks of drainage area along the line (every 5 m) that fall away on both sides
    # (a crossing, not a run along the channel); stations within the channel's width stay open
    op = np.zeros(n, bool); washes = []; clear = np.zeros(n)
    if WF is not None:
        s5 = anchored(s0, s1, anchors[0], anchors[1], 5.0)
        # look 200 m past both ends: a window that stopped at its ends saw a draw at its edge with one
        # bank only (no far bank to check) and opened it, where the whole line had none; every move's
        # before-price was off by up to ~1 M (2026-12-10). Only stations s0..s1 are opened.
        pad = 5.0 * np.arange(40, 0, -1)
        s5 = np.r_[s5[0] - pad, s5, s5[-1] + pad[::-1]]; s5 = s5[(s5 >= 0) & (s5 <= lay.length)]
        x5, z5, _, _ = lay.at(s5)
        # the largest drainage within 7 m of each sample (2026-12-10): read at the point, a 10 m D8 channel
        # was caught or missed by where the 5 m samples fell, and the optimizer learned to miss them
        A5 = np.max([WF(x5 + ox, z5 + oz) for ox in (-7.0, 0.0, 7.0) for oz in (-7.0, 0.0, 7.0)], axis=0)
        _, Ach5, _ = WF.flood(x5, z5); g5 = G(x5, z5)
        # the traced creeks (tools/creeks_all.py: the water in the map): where the line crosses one, at
        # the angle it crosses it. The opening is the water's width plus its banks over sin(angle), so
        # a skewed crossing is longer, and dearer. Wash detections on a traced creek give way to it
        # (2026-12-09: the line's creek crossings were up to 300 m off the real channel, and 10 of 14
        # crossings of the traced Nine Mile Creek were on fill)
        CK = creeks(); xc = []
        if CK is not None:
            for sc, a_, w_, sn, cid in creek_crossings(CK, s5, x5, z5):
                half = (w_ / 2 + p['creek_bank']) / max(sn, 0.25)
                a0 = sc
                if xc and xc[-1][2] == cid and sc - xc[-1][0] < 150: a0 = xc[-1][0]   # along the channel: one opening
                xc.append((sc, a_, cid)); washes.append((sc, float(a_)))
                wide = span(s, a0 - half, sc + half)
                c0, c1 = p['creek_clear']; cl = c0 + c1 * math.log10(max(a_, p['wash_area']) / p['wash_area'])
                # only where the water can reach: ground no higher than the lowest in the opening plus the
                # creek's clearance and 1 m. Sized by angle alone, a skewed crossing at the foot of a canyon
                # wall ran its opening up the hillside, and each station there, in a 10-18 m cut, paid
                # creek_short as a creek crossed on the ground: 500k a station, so moving the line toward
                # the wall priced +0.5 to +1 M a step (2026-12-10, author at km 31.35: a long fill beside a
                # wall it could hug; "there's probably a generalizable bug here")
                if wide.any():
                    wlev = np.nanmin(g0[wide]) if np.isfinite(g0[wide]).any() else np.nan
                    if wlev == wlev: wide &= ~(g0 > wlev + cl + 1.0)
                op |= wide
                clear = np.where(wide, np.maximum(clear, cl), clear)
            from scipy.spatial import cKDTree
            near_tr = CK['tree'].query(np.c_[x5, z5], distance_upper_bound=100.0)
            near_far = CK['tree'].query(np.c_[x5, z5], distance_upper_bound=p['trace_reach'])[0]
            # alongside the water without crossing it: a station within creek_edge m of a creek's water
            # edge is held like a crossing (on trestle with clearance, or the line keeps off), or its
            # bank buries the water and dams the creek (2026-12-10, author at km 52.6)
            de, ie = CK['dtree'].query(np.c_[x, z], distance_upper_bound=60.0)
            alng = np.isfinite(de) & (de - CK['dhalf'][np.minimum(ie, len(CK['dhalf']) - 1)] < p['creek_edge'])
            op |= alng; clear = np.where(alng, np.maximum(clear, p['creek_clear'][0]), clear)
        dw = []                                       # the draws (D8 detections), in order
        for i in range(len(s5)):
            a_ = A5[i]
            if a_ < p['wash_area'] or a_ < A5[max(0, i - 5):i + 6].max(): continue
            # the traced creek itself (its trace within 40 m, its area within 3x of this draw's own): it was
            # opened above. (Was: any trace within 100 m with 30% of the *combined* channel's area, so a
            # 2.67 km2 draw 73 m above its 14 km2 creek was taken for it and filled 20 m deep, km 41.5)
            if CK is not None and near_tr[0][i] <= 40.0 and a_ / 3.0 <= CK['area'][near_tr[1][i]] <= 3.0 * a_: continue
            # creek-sized drainage near a trace: the traces are the water (tools/creeks_all.py traces every
            # channel over trace_area), so their crossings stand for it. Beside a big creek the 10 m D8
            # channel turns up at some sample phases and not others, 40-100 m off the trace; taken as a
            # crossing, it opened 100 m of phantom trestle in one trial and not the next (2026-12-10: a
            # 237 km2 "draw" beside Minnie Maud Creek, km 52.3, made one move's price 1.8 M wrong)
            if CK is not None and a_ >= p['trace_area'] and np.isfinite(near_far[i]): continue
            if A5[max(0, i - 8):i + 9].min() > 0.5 * a_: continue
            # only where the ground shows a channel: the bed at least channel_depth below the ground
            # on both sides within 80 m along the line. On a flat, drainage routed across it finds
            # channels that aren't there (2026-12-09: a "5 km2 creek" bridged on the open floor
            # by Myton, 0.6 m of dip over 75 m, approached on 3 m fills)
            bed = np.nanmin(g5[max(0, i - 3):i + 4])
            lb = np.nanmax(g5[max(0, i - 16):max(1, i - 3)]) if i > 3 else np.nan
            rb = np.nanmax(g5[i + 4:i + 17]) if i + 4 < len(g5) else np.nan
            if not (min(lb, rb) - bed >= p['channel_depth']): continue
            # against the draws found so far and every traced crossing, by distance. (Was washes[-1], with
            # the creek crossings added first: in a long stretch every draw before its last creek
            # crossing was dropped, so the whole-line regrade that writes the line filled them all;
            # 2026-12-10, author at km 99.7 and 85.05: an 8 m fill across a 0.43 km2 draw.)
            if (dw and s5[i] - dw[-1][0] < 30) or any(abs(s5[i] - c_[0]) < 30 for c_ in xc): continue
            # the draw's whole width at this drainage (D8 cells hold it over a run of samples) and its bed
            j0 = i
            while j0 > 0 and A5[j0 - 1] >= 0.9 * a_: j0 -= 1
            j1 = i
            while j1 + 1 < len(A5) and A5[j1 + 1] >= 0.9 * a_: j1 += 1
            gb = g5[max(0, j0 - 2):j1 + 3]
            if not np.isfinite(gb).any(): continue       # no ground under the draw (off the ground data): nothing to read
            jb = max(0, j0 - 2) + int(np.nanargmin(gb))
            a_ = max(a_, Ach5[i]) if a_ >= 1.0 else a_        # a creek: its whole basin
            half = 8.0 + 3.0 * math.sqrt(a_)            # 2026-12-10: was 12.5 + (long openings, long low trestles)
            # the same creek again within 150 m: the line runs along its channel, so one opening
            # (one bridge) from the first crossing to this one, not several
            a0 = min(s5[j0], s5[jb])
            if dw and a_ >= p['stream_area'] and s5[i] - dw[-1][0] < 150 and abs(dw[-1][1] - a_) < 0.25 * a_:
                a0 = dw[-1][0]
            dw.append((s5[jb], float(a_))); washes.append((s5[jb], float(a_)))
            wide = span(s, a0 - half, max(s5[j1], s5[jb]) + half)
            cl = 0.0
            if a_ >= p['stream_area']: c0, c1 = p['creek_clear']; cl = c0 + c1 * math.log10(a_ / p['wash_area'])
            # only where the water can reach (as the traced crossings above): at km 31.0 a 40 km2 draw's
            # opening ran up the canyon wall, stations in a 12-18 m cut paying creek_short
            if wide.any() and np.isfinite(g0[wide]).any(): wide &= ~(g0 > np.nanmin(g0[wide]) + max(cl, 1.5) + 1.0)
            op |= wide
            if cl > 0:                                       # a creek: bridged with clearance across its channel
                clear = np.where(wide, np.maximum(clear, cl), clear)
    washes = [w_ for w_ in washes if s0 <= w_[0] <= s1]
    return dict(s=s, x=x, z=z, hd=hd, kap=kap, g0=g0, cut_e=ce, cut_r=cr, fill=fl, wall=wl, deep=dq, wside=wsd, w=w, ds=d, wt=wt, plan=plan, A=A, open=op, washes=washes, comp=comp, clear=clear, bed=bedc, fwl=fwl, frt=frt, ffh=ffh)

_CK = False
def creeks():
    """The traced creeks (creeks/creek-*.npy: x, water y, z, width, area km2 per point) as segments,
    and a tree of their points; None if there are none."""
    global _CK
    if _CK is False:
        import glob
        from scipy.spatial import cKDTree
        # UW_CREEKS may list several folders (os.pathsep): the branches see the main line's creeks too
        # (2026-12-10, author at River Branch km 5.0: "should be a bridge here"; the branch runs read
        # creeks-branches only, and missed 4 crossings of main-line creeks near Myton)
        fs = sorted(f for d_ in CREEKS.split(os.pathsep) if d_ for f in glob.glob(os.path.join(d_, '*.npy')))
        if not fs: _CK = None; return None
        seg = []; pts = []; area = []
        for k, f in enumerate(fs):
            q = np.load(f)
            if q.shape[1] < 5: continue
            seg.append(np.c_[q[:-1, 0], q[:-1, 2], q[1:, 0], q[1:, 2], (q[:-1, 3] + q[1:, 3]) / 2, np.maximum(q[:-1, 4], q[1:, 4]), np.full(len(q) - 1, k)])
            pts.append(q[:, [0, 2]]); area.append(q[:, 4])
        seg = np.vstack(seg); mid = (seg[:, :2] + seg[:, 2:4]) / 2
        # every 3 m along each creek, with its water's half-width: how close the line comes to the water
        dl = []
        for sg in seg:
            n_ = max(int(np.hypot(sg[2] - sg[0], sg[3] - sg[1]) / 3.0), 1); t_ = (np.arange(n_) + 0.5) / n_
            dl.append(np.c_[sg[0] + (sg[2] - sg[0]) * t_, sg[1] + (sg[3] - sg[1]) * t_, np.full(n_, sg[4] / 2)])
        dl = np.vstack(dl)
        _CK = dict(seg=seg, mtree=cKDTree(mid), half=float(np.max(np.hypot(seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1]))) / 2,
                   tree=cKDTree(np.vstack(pts)), area=np.concatenate(area), dtree=cKDTree(dl[:, :2]), dhalf=dl[:, 2])
    return _CK

def creek_crossings(CK, s, x, z):
    """Where the polyline (s, x, z) crosses a traced creek: (chainage, area, width, sin of the
    crossing angle, creek id), in chainage order."""
    P = np.c_[x, z]; out = []
    cr = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    for q0 in range(0, len(P) - 1, 400):                       # in blocks: the whole line against every creek is too big at once
        Pb = P[q0:q0 + 401]
        near = CK['mtree'].query_ball_point(Pb, CK['half'] + 10.0)
        cand = sorted({j for l in near for j in l})
        if not cand or len(Pb) < 2: continue
        S = CK['seg'][cand]
        a0, a1 = Pb[:-1], Pb[1:]; da = a1 - a0
        b0, b1 = S[:, 0:2], S[:, 2:4]; db = b1 - b0
        den = cr(da[:, None, :], db[None, :, :])
        w0 = b0[None, :, :] - a0[:, None, :]
        with np.errstate(divide='ignore', invalid='ignore'):
            t = cr(w0, db[None, :, :]) / den; u = cr(w0, da[:, None, :]) / den
        hit = (np.abs(den) > 1e-9) & (t >= 0) & (t < 1) & (u >= 0) & (u < 1)
        for i, j in zip(*np.nonzero(hit)):
            ua = da[i] / max(np.linalg.norm(da[i]), 1e-9); ub = db[j] / max(np.linalg.norm(db[j]), 1e-9); k = q0 + i
            out.append((float(s[k] + t[i, j] * (s[k + 1] - s[k])), float(S[j, 5]), float(S[j, 4]), abs(float(cr(ua, ub))), int(S[j, 6])))
    return sorted(out)

def run_speed(g, w=WORK, ruling=None, v_line=None, v_rated=None):
    """Speed (km/h) a train holds on grade g (fraction; > 0 climbing, < 0 descending) away from
    curves. Climbing it is power-bound: a train of the ruling grade's tonnage makes ~v_rated on
    the ruling grade, faster as resistance (20 lb/ton per % + 5) falls, up to the line speed; in a
    helper district the helper keeps it near v_rated. Descending over ~1.5% it is held on the
    brakes, down to v_down from ~3%."""
    g = np.asarray(g, float); rg = PRICE['ruling'] if ruling is None else ruling
    vl = w['v_line'] if v_line is None else v_line; vr = w['v_rated'] if v_rated is None else v_rated
    up = vr * (20 * rg * 100 + 5) / (20 * np.clip(g, 0, None) * 100 + 5)
    up = np.where(g > rg, vr, up)                                  # steeper than ruling: a helper district
    dn = vl - (vl - w['v_down']) * np.clip((-g - 0.015) / 0.015, 0, 1)
    return np.minimum(np.where(g >= 0, up, dn), vl)

def curve_slowing(D, R, grade=None, w=WORK, ruling=None, gap=None):
    """Capitalised cost of the trains slowing for curves of deflection D (rad) and radius R (m),
    in chainage order, grade the line's grade at each curve (fraction, + rising along the chainage),
    gap the distance from each curve's end to the next one's start (m). A curve costs time only
    where its safe speed is below what trains would run there anyway (author, 2026-12-09: on open
    ground "no reason for trains to slow here just for a tighter curve"; and on the Gate Canyon
    climb a wide sweep is "optimizing for speed that nobody will be actually using here on the
    steep"). Safe speed sqrt(127 R (e + u)) km/h, e + u ~ 0.085 (~3.3 sqrt(R): 25 km/h at R 60,
    40 km/h at R 150, 72 km/h at R 480). What a train would run there: its speed on that grade
    (run_speed, up to the line speed), but no faster than it can have gained since the curve
    before (2026-12-10, author: 45 mph "only where the train would be going that fast anyway ...
    when the big straight flat areas would let it get up to speed"; so a run of curves on a climb
    or in a canyon costs little, a sharp curve after a long fast straight a lot). Each train brakes,
    runs its length plus the curve at the curve's speed and accelerates again; each direction's
    trains in their own order along the line, at its ruling grade's tonnage (rulings())."""
    D = np.abs(np.asarray(D, float)); R = np.asarray(R, float); n = len(D)
    grade = np.zeros(n) if grade is None else np.asarray(grade, float)
    gap = np.full(max(n - 1, 0), 1e9) if gap is None else np.asarray(gap, float)
    gu, gd = rulings() if ruling is None else (ruling, ruling); cap = 365.0 / w['rate']
    vc = np.sqrt(127.0 * np.maximum(R, 1.0) * w['curve_eu']) / 3.6
    real = D > math.radians(0.5)
    tot = np.zeros(n)
    kinds = [(w['tons_up'] / rating(gu, w), 1.0, None, None, w['train_len'], w['accel'], w['train_hour']),
             (w['tons_down'] / rating(gd, w), -1.0, None, None, w['train_len'], w['accel'], w['train_hour'])]
    for sg in (1.0, -1.0):                                         # passenger and mixed, each way
        kinds.append((w['pass_per_day'], sg, w['pass_v_line'], w['pass_v_rated'], w['pass_len'], w['pass_accel'], w['pass_hour']))
    for n_day, sg, vl, vr, ln, acc, hr in kinds:
        V0 = run_speed(sg * grade, w, gu if sg > 0 else gd, vl, vr) / 3.6
        V = V0.copy(); order = range(n) if sg > 0 else range(n - 1, -1, -1)
        vprev = None; dist = 0.0
        for j in order:
            if vprev is not None: V[j] = min(V0[j], math.sqrt(vprev * vprev + 2 * acc * dist))
            if real[j]: vprev = min(vc[j], V[j]); dist = 0.0
            if vprev is not None:                                  # on to the next curve
                k = j + 1 if sg > 0 else j - 1
                if 0 <= k < n: dist += gap[min(j, k)] + (0.0 if real[k] else D[k] * R[k])
        v = np.minimum(vc, V)
        t = (D * R + ln) * (1 / v - 1 / V) + (V - v) ** 2 / (acc * V)
        tot += t / 3600.0 * hr * n_day * cap
    return np.where(real, tot, 0.0)

def curve_cost(lay, i0=1, i1=None, grade_fn=None, lead=6):
    """Curvature, per-curve and slowing cost of PIs i0..i1 (inclusive); grade_fn(s): the line's
    grade at chainage s (none: level). The lead curves either side set the speeds trains bring
    in (curve_slowing) but aren't counted."""
    i1 = lay.n - 2 if i1 is None else i1
    D = np.abs(lay.D[i0:i1 + 1]); p = PRICE
    if i1 < i0: return 0.0
    j0, j1 = max(1, i0 - lead), min(lay.n - 2, i1 + lead)
    Dx = np.abs(lay.D[j0:j1 + 1]); mid = (lay.BC[j0:j1 + 1] + lay.EC[j0:j1 + 1]) / 2
    gr = None if grade_fn is None else grade_fn(mid)
    gap = np.maximum(lay.BC[j0 + 1:j1 + 1] - lay.EC[j0:j1], 0.0)
    sl = curve_slowing(Dx, lay.R[j0:j1 + 1], gr, gap=gap)[i0 - j0:i1 - j0 + 1]
    return float(p['curve_deg'] * np.degrees(D).sum() + p['curve'] * np.sum(D > math.radians(0.5)) + sl.sum())

def grade_of(s, e, half=100.0):
    """grade_fn for curve_cost from a rail profile e at chainages s: the grade over +-half m."""
    return lambda q: (np.interp(np.asarray(q) + half, s, e) - np.interp(np.asarray(q) - half, s, e)) / (2 * half)
