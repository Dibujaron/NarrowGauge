"""The line towns and lineside camps: depots, section houses, stores, houses, ranches, stock pens, hay meadows.
usage (from the mod folder): python lore/linetowns/towns.py [--only mm,ha,...] [--write]
Checks each layout against the track and creeks, draws lore/linetowns/<code>.jpg, and with --write puts them into
Data/Map.json in one write, as objects 'lt-<code>-*' (one editor folder per place). Only those keys are replaced.

Places (author, 2026-12-13: "populate the lineside towns and scenery objects, not Myton or Wellington"):
- Nine Mile Subdivision: Minnie Maud (ranch station, stock pens), Harper (the old stage stop: inn, stage barn, store),
  Dutch (canyon-bottom helper point at the foot of Gate Canyon), Gilsonite (station and section house on the desert).
  Wells Draw (sheep shearing pens and a wool house on the Gate plateau, no station).
- Vernal Subdivision: Roosevelt (the 1905 farm town, on its grid), Fort Duchesne (the agency and the old army post).
- Camps at the water stops without a town (two summits, the foot of Soldier Creek, the Vernal Subdivision's tanks):
  a section house and a tool house each, the summits a snow crew's bunkhouse too.
Vernal (lore/vernal/town/) and the farmland (farms.py) have their own scripts.

Buildings: Western Structures (depots, section houses, stores, hotels, brick blocks, barns and sheds) and base-game
houses and barns. Depots face the outermost track on their side (their track side is +x).
"""
import sys, os, json, math, argparse, random, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); ap.add_argument('--only', default='')
a = ap.parse_args()
M = load_map()
ONLY = set(a.only.split(',')) if a.only else None
SV = {k[len('uw-svc-'):]: np.array(o['position']) for k, o in M['objects'].items() if k.startswith('uw-svc-')}

def outer_off(S, F, s, side, reach=16.0):
    """Offset (m, positive) of the farthest track within `reach` of the main on one side at s."""
    best = 0.0
    for off in np.arange(1.0, reach, 0.5):
        if S.track.dist([F.P(s, side * off)])[0][0] < 0.6: best = off
    return best

DEPOT_GAP = {WS + 'depot-small': 3.4, WS + 'depot-medium': 1.9, WS + 'depot-large': 1.9}
def depot(S, F, s, side, ident, label):
    off = outer_off(S, F, s, side) + DEPOT_GAP[ident]
    C = F.P(s, side * off); n = F.toward_track(side, s)
    # level at the platform: about the rails' height (node height is the railhead)
    p = S.facing(ident, C, n, label=label, folder='Depot', clear=1.2 if DEPOT_GAP[ident] < 3 else 2.4, y=F.rail(s) + 0.05)
    p['street_ok'] = True
    return p, off

def lane_to_depot(S, dp, key='lane', margin=4.0):
    """A depot lane meets the depot at the pad's height (punchlist 109, Gilsonite 2026-12-17: the pad stood 3 m above the
    town, its fall-off a gravel mound where the lane ended, a truck parked half on it): the lane's end at the depot is
    held at the pad's height and eased in over the lane's whole length, and the pad reaches back to take in the lane's
    end, a level yard behind the depot."""
    st = S.streets[key]; P = st['P']; c = np.array((dp['x'], dp['z']))
    end = 0 if np.hypot(*(P[0] - c)) < np.hypot(*(P[-1] - c)) else -1
    st['hold_start' if end == 0 else 'hold_end'] = dp['y'] - 0.05; st['hold_ease'] = max(15.0, float(st['s'][-1]))
    y = math.radians(dp['yaw']); dx, dz = P[end] - c
    lx, lz = dx * math.cos(y) - dz * math.sin(y), dx * math.sin(y) + dz * math.cos(y)   # world -> the prop's local frame
    lo, hi = dp['lo'], dp['hi']
    dp['pad_lo'] = (min(lo[0], lx - margin), min(lo[1], lz - margin))
    dp['pad_hi'] = (max(hi[0], lx + margin), max(hi[1], lz + margin))

def frame_lines(F, key, s0, s1, off, step=25.0):
    """Polyline points parallel to the main, off metres to its right, from s0 to s1."""
    ss = np.r_[np.arange(s0, s1, step), s1] if s1 > s0 else np.r_[np.arange(s0, s1, -step), s1]
    return [tuple(F.P(s, off)) for s in ss]

def local(F, x, z):
    """(s, off) of a world point in the frame."""
    d = np.hypot(*(F.xz - (x, z)).T); i = int(np.argmin(d))
    return float(F.ss[i]), float(np.dot((x - F.xz[i, 0], z - F.xz[i, 1]), F.right(F.ss[i])))

def meadow(S, F, s_rng, off_rng, biome=71, label='Hay meadow', margin=6.0):
    """Land cover over the frame window, clear of track, streets, props and creek beds (fill in 6 m cells).
    Biome 71 (farms.py ALFALFA, 2026-12-16; was 30 Grass): dense plants need ground of their colour under them, or the
    meadow reads as desert once the plants LoD away (author); 71 is Crops with the green lawn ground (desert.json
    cropGround), an irrigated hay meadow."""
    corners = [F.P(s, o) for s in s_rng for o in off_rng] + [F.P(sum(s_rng) / 2, o) for o in off_rng]
    xs, zs = zip(*corners); box = (min(xs) - 10, min(zs) - 10, max(xs) + 10, max(zs) + 10)
    SP = [(*S.at(k, v)[0], st['width'] / 2) for k, st in S.streets.items() for v in np.arange(0, st['s'][-1], 2.0)]
    SP = np.array(SP) if SP else np.zeros((0, 3))
    from matplotlib.path import Path
    polys = [Path(q['poly']) for q in S.props]
    def ok(x, z):
        s, o = local(F, x, z)
        if not (s_rng[0] <= s <= s_rng[1] and min(off_rng) <= o <= max(off_rng)): return False
        if S.track.dist([(x, z)])[0][0] < margin + 2: return False
        g = S.creek_gap([(x, z)])[0]
        if g < 2.0: return False
        # thinned 2026-12-16 (author, flying Dutch: "the ground here is covered in plants, but they LoD away... probably
        # don't need that many plants"): a hay strip along the creek, not the whole flat, and in irregular patches
        if g > 35.0: return False
        if math.sin(x * 0.045) + math.sin(z * 0.05 + 1.3) + 0.6 * math.sin((x + z) * 0.11) < -0.3: return False
        if len(SP) and (np.hypot(SP[:, 0] - x, SP[:, 1] - z) - SP[:, 2]).min() < 2.0: return False
        return not any(pth.contains_point((x, z), radius=-4.0) or pth.contains_point((x, z), radius=4.0) for pth in polys)
    return S.fill(box, ok, cell=6.0, biome=biome, label=label, folder='Meadows')

def ks(S, F, key, s_frame):
    """Street distance along `key` abreast of frame distance s_frame on the main."""
    return s_near(S, key, F.P(s_frame))

SCENES = {}
def place(code, name, box):
    S = Scene(f'lt-{code}', box, M=M); S.prefix_name = name; SCENES[code] = S; return S

def want(code): return ONLY is None or code in ONLY

def frame_at(S, key, toward):
    c, y, line = station(M, key); return Frame(S, c, line, toward=toward), c

def box_around(c, r): return (c[0] - r, c[1] - r, c[0] + r, c[1] + r)


# ===================================================================================================================
# Minnie Maud: ranch country at the forks of Minnie Maud and Nine Mile creeks. Depot on the south (valley) side east
# of Minnie Maud Creek, the Nine Mile Road along the flat between the track and Nine Mile Creek, a store and post
# office, the school, a few houses, ranches up and down the canyon, and the stock pens beside the siding.
if want('mm'):
    c = np.array([-38014.95, -46543.24])                  # pinned (2026-12-21): station() averages the platform segments' ends, and the main's segments there were re-cut since the town was laid out, which would shift all of it 60 m
    S = place('mm', 'Minnie Maud', box_around(c, 450)); F = Frame(S, c, 'ml', toward=82)
    rng = random.Random(3801)
    dp, doff = depot(S, F, 45, +1, WS + 'depot-small', 'Minnie Maud depot')
    # stock pens on the town side, on their own house track off the main (S-sd-mm-pens, open from the start; author
    # 2026-12-13: a passing siding is not an industry track, and the pens are not a milestone). The loading pens have
    # a loading ramp at each end of their long axis (local x), as at Myton: one ramp's end goes to the track, 1.7 m off
    # its centre, and the pens run 40 m away from it (author, 2026-12-21, playthrough 3: they stood 90 degrees off, the
    # ramps nowhere near the track). The road swings out from 40 to 54 m round their back fence.
    pr = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-sd-mm-pens-00.npy'))[:, :2]
    seg = np.cumsum(np.r_[0, np.hypot(*np.diff(pr, axis=0).T)]); m = seg[-1] - 22.0       # 22 m short of the stub end
    pc = np.array([np.interp(m, seg, pr[:, 0]), np.interp(m, seg, pr[:, 1])])
    pt = pr[np.searchsorted(seg, m + 5)] - pr[np.searchsorted(seg, m - 5)]; pt = pt / np.hypot(*pt)
    pn = np.array([-pt[1], pt[0]]); pn = pn if abs(local(F, *(pc + pn))[1]) > abs(local(F, *pc)[1]) else -pn   # away from the main
    s_pens = local(F, *pc)[0]
    def road_off(s):                                       # 54 m within 22 m of the pens' middle, eased over 45 m
        w = np.clip((67.0 - abs(s - s_pens)) / 45.0, 0.0, 1.0); return 40.0 + 14.0 * w * w * (3 - 2 * w)
    S.street('road', 'Nine Mile Road', [tuple(F.P(s, road_off(s))) for s in np.r_[np.arange(8, 360, 10.0), 360]], 8.0, ends=(6.0, 6.0))
    S.street('lane', 'Depot lane', [tuple(F.P(45, doff + 8.5)), tuple(F.P(45, 36.0))], 6.0, ends=(1.0, 0.0))
    lane_to_depot(S, dp)
    k = lambda sf: ks(S, F, 'road', sf)
    lots(S, rng, 'road', 'R', k(14), 1, lot=34.0)
    s = row_g(S, 'road', 'R', k(52), [{'id': WS + 'store-white', 'label': 'Minnie Maud store and post office', 'setback': 9.0}, 6.0,
                                      {'id': WS + 'meetinghouse', 'label': 'Minnie Maud school', 'setback': 12.0}], 0.0)
    lots(S, rng, 'road', 'R', s + 6, 4, lot=34.0)
    lots(S, rng, 'road', 'L', k(110), 3, lot=34.0, back=False, setback=(9.0, 11.0))
    n = F.toward_track(1, 85)                              # section house and tool house by the depot, facing the track
    place_free(S, WS + 'section-house', F.P(85, 16), n, label='Section house', folder='Railroad', rng=rng)
    place_free(S, 'rr/utility-shed', F.P(70, 14), n, label='Tool house', folder='Railroad', rng=rng)
    S.prop(WS + 'pens-loading', *(float(v) for v in pc + (20.19 + 1.7) * pn), (brg(*-pn) - 90.0) % 360, label='Minnie Maud stock pens', folder='Stock pens', clear=1.6)
    ranch(S, F.P(-175, -62), F.toward_track(-1, -175), rng, label='Olsen ranch')        # up Minnie Maud Creek, on the bench
    ranch(S, F.P(330, 66), F.toward_track(1, 330), rng, label='Lower ranch')            # down the canyon, facing the road
    meadow(S, F, (110, 400), (52, 95))
    meadow(S, F, (-330, -95), (-28, -110))


# ===================================================================================================================
# Harper: the old stage stop at the mouth of Argyle Canyon (real: Lee Station, an inn and a big barn for the stage
# teams, a school and a post office). In our world the railroad keeps it alive: the stage barn is the freight house,
# the inn feeds train crews and the canyon ranches. The track runs along the foot of the cliff on a bench above the
# valley floor; the town is on the floor below, along the Nine Mile Road; a ramp climbs to the depot.
if want('ha'):
    c, _, _ = station(M, 'harper'); S = place('ha', 'Harper', box_around(c, 450)); F = Frame(S, c, 'ml', toward=137)
    rng = random.Random(1886)
    dp, doff = depot(S, F, 75, +1, WS + 'depot-small', 'Harper depot')
    S.street('road', 'Nine Mile Road', frame_lines(F, 'road', -235, 330, 44.0), 8.0, ends=(6.0, 6.0))
    S.street('ramp', 'Depot road', [tuple(F.P(10, 40.0)), tuple(F.P(45, 30.0)), tuple(F.P(75, doff + 9.5))], 6.0, ends=(0.0, 1.0))
    k = lambda sf: ks(S, F, 'road', sf)
    s = row_g(S, 'road', 'R', k(-40), [{'id': 'rr/barn', 'label': 'Old stage barn', 'setback': 12.0}, 8.0,
                                       {'id': WS + 'town-hotel-1', 'label': 'Harper Inn', 'setback': 10.0}, 6.0,
                                       {'id': WS + 'store-red', 'label': "Lee's store and post office", 'setback': 9.0}, 4.0,
                                       {'id': WS + 'wagon-shop', 'label': 'Blacksmith', 'setback': 9.0}, 8.0,
                                       {'id': WS + 'schoolhouse', 'label': 'Harper school', 'setback': 14.0}], 0.0)
    lots(S, rng, 'road', 'R', s + 8, 4, lot=32.0)
    lots(S, rng, 'road', 'R', k(-150), 3, lot=34.0)
    # the freight house (the stage company's second barn) and the section house, between the road and the bench by the ramp
    row_g(S, 'road', 'L', k(105), [{'id': WS + 'toolhouse', 'label': 'Freight house (the old stage barn)', 'setback': 7.0}, 10.0,
                                   {'id': WS + 'section-house', 'label': 'Section house', 'setback': 7.5}], 0.0)
    # 33 m nearer the road than first laid: at 95 m the barns behind the house stood across the creek on an 8 m bluff,
    # no way to them (author, 2026-12-13, screenshot); a bridge there would hang 8 m over the house side
    ranch(S, F.P(250, 62), F.toward_track(1, 250), rng, label='Taylor ranch', barns=2)
    meadow(S, F, (-230, 330), (62, 150))


# ===================================================================================================================
# Dutch: the canyon-bottom station at the foot of Gate Canyon, where trains double the hill; the helper point's crew
# lives here. Depot on the flat (northeast) side, the siding against the hill opposite; the coal chute and tank are
# up the line. Crew bunkhouse, section house, a store and a saloon on the road, a few houses, meadows to the creek.
if want('du'):
    c, _, _ = station(M, 'dutch'); S = place('du', 'Dutch', box_around(c, 450)); F = Frame(S, c, 'ml', toward=136)
    rng = random.Random(1761)
    dp, doff = depot(S, F, 0, -1, WS + 'depot-small', 'Dutch depot')
    S.street('road', 'Nine Mile Road', frame_lines(F, 'road', -320, 250, -46.0), 8.0, ends=(6.0, 6.0))
    S.street('lane', 'Depot lane', [tuple(F.P(-10, -46.0)), tuple(F.P(-10, -doff - 9.0))], 6.0, ends=(0.0, 1.0))
    lane_to_depot(S, dp)
    k = lambda sf: ks(S, F, 'road', sf)
    n = F.toward_track(-1, -120)
    place_free(S, WS + 'bunkhouse', F.P(-135, -15), n, label='Crew bunkhouse', folder='Railroad', rng=rng)
    place_free(S, WS + 'section-house', F.P(-95, -15), n, label='Section house', folder='Railroad', rng=rng)
    place_free(S, 'rr/utility-shed', F.P(-70, -13), n, label='Tool house', folder='Railroad', rng=rng)
    s = row_g(S, 'road', 'L', k(-60), [store_ff('Dutch store', v=2), 3.0, store_ff('Saloon', v=3, floor='mow21-terrah-first-floor-offset-door'), 6.0,
                                       {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}], 9.0)
    lots(S, rng, 'road', 'L', s + 8, 3, lot=32.0)
    lots(S, rng, 'road', 'L', k(-250), 4, lot=34.0)
    lots(S, rng, 'road', 'R', k(40), 4, lot=32.0, back=False, setback=(9.0, 11.0))
    meadow(S, F, (-320, 250), (-62, -140))


# ===================================================================================================================
# Gilsonite: a station and section house at the head of the desert straight, named for the draw. A couple of houses,
# the agent's and the foreman's, and a road to the stage road.
if want('gl'):
    c, _, _ = station(M, 'gilsonite'); S = place('gl', 'Gilsonite', box_around(c, 400)); F = Frame(S, c, 'ml', toward=350)
    rng = random.Random(1888)
    sp = spot(S, F, (-110, -20), (-14, -14), want=None, clear=4.0, size=16)
    s_d = sp[0] if sp else -60.0
    dp, doff = depot(S, F, s_d, -1, WS + 'depot-small', 'Gilsonite depot')
    S.street('road', 'Gilsonite road', frame_lines(F, 'road', s_d - 120, s_d + 120, -38.0), 7.0, ends=(8.0, 8.0))
    S.street('lane', 'Depot lane', [tuple(F.P(s_d, -38.0)), tuple(F.P(s_d, -doff - 9.0))], 6.0, ends=(0.0, 1.0))
    lane_to_depot(S, dp)
    n = F.toward_track(-1, s_d)
    place_free(S, WS + 'section-house', F.P(s_d + 40, -16), n, label='Section house', folder='Railroad', rng=rng)
    place_free(S, 'rr/utility-shed', F.P(s_d + 58, -13), n, label='Tool house', folder='Railroad', rng=rng)
    place_free(S, WS + 'coalbin', F.P(s_d - 22, -12), n, folder='Railroad', rng=rng)
    lots(S, rng, 'road', 'L', ks(S, F, 'road', s_d + 30), 2, lot=36.0, max_relief=3.0)


# ===================================================================================================================
# Wells Draw: sheep shearing pens and a wool siding on the Gate plateau, the emptiest stretch (lore/nine-mile-route.md).
# On the house track (siding_to_map.py --name wells-draw; industry lore/wellsdraw/industries.json): the pens and the
# shearing shed beside the track, the wool house past the shed where the sacks are loaded, a herder's house and a
# sheep wagon road back from the track. No station.
if want('wd'):
    r = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-sd-wells-draw-00.npy'))[:, :2]
    c = r[len(r) // 2]; S = place('wd', 'Wells Draw', box_around(c, 350)); F = Frame(S, c, 'ml')
    rng = random.Random(1899)
    sd = 1 if local(F, *c)[1] >= 0 else -1                 # the house track's side
    so = outer_off(S, F, 0, sd, 20); n = F.toward_track(sd, 0)
    place_free(S, WS + 'pens-shearing', F.P(-25, sd * (so + 24)), n, label='Wells Draw shearing pens', folder='Shearing pens', rng=rng, clear=6.0, max_relief=4.0)
    place_free(S, 'rr/barn', F.P(25, sd * (so + 14)), n, label='Shearing shed', folder='Shearing pens', rng=rng, clear=5.0, max_relief=3.5)
    # the wool house at the house track's level (punchlist 37, 2026-12-14: it stood 4.5 m downhill of the track, the
    # bales to be trucked up to the cars). The ground falls away on that side the whole length of the track (no bench
    # within 2.4 m of the rail), so its foundation pad is built up to the rail instead, as a freight house's fill.
    rw = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-sd-wells-draw-00.npy'))
    C_ = F.P(75, sd * (so + 10)); y_ = float(rw[int(np.argmin(np.hypot(rw[:, 0] - C_[0], rw[:, 1] - C_[1]))), 2]) - 0.6
    print(f'   wool house pad at {y_:.1f} m, {y_ - S.ground.h(*C_):+.1f} m above the ground')
    place_free(S, 'rr/freight-house-general', C_, n, label='Wool house', folder='Shearing pens', rng=rng, clear=4.0, max_relief=5.0, y=y_)
    S.street('road', 'Wells Draw road', frame_lines(F, 'road', -150, 140, sd * (so + 85)), 6.0, ends=(6.0, 6.0))
    place_free(S, 'rr/rural-house-01', F.P(25, sd * (so + 102)), n, label="Herder's house", folder='Shearing pens', rng=rng, clear=5.0, max_relief=3.0)
    place_free(S, 'rr/utility-shed', F.P(45, sd * (so + 104)), n, label='Shed', folder='Shearing pens', rng=rng, clear=4.0, max_relief=3.0)


# ===================================================================================================================
# Buildings for the industries on the 2026-12-13 house tracks (siding_to_map.py; lore/<place>/industries.json), as
# scenes of their own (lt-gli, lt-roi, lt-fdi), so the towns' own lots stay as they were. Each building stands beside
# the house track on the side away from the main, at metres along the track's rail file (its industry's span).
def bench(S, F, r3, d, sd, m0, m1, name, near=2.5, far=9.0, slope=18.0, step=20.0):
    """Level ground beside a track at its formation's height (0.5 m under the rail), from near to far m out, for stacks
    loaded from it, with a graded slope of `slope` m up to the hillside behind. Short rectangles, so it follows the
    track's curve and grade."""
    n = max(1, round((m1 - m0) / step)); L = (m1 - m0) / n
    S.benches = getattr(S, 'benches', [])
    for k in range(n):
        m = m0 + (k + 0.5) * L; x, z, y = (float(np.interp(m, d, r3[:, i])) for i in range(3))
        s, o = local(F, x, z); c = F.P(s, o + sd * (near + far) / 2); t = F.toward_track(sd, s)
        S.benches.append(dict(x=float(c[0]), z=float(c[1]), y=y - 0.5, yaw=brg(-t[1], t[0]), width=far - near, length=L + 1.0, slope=slope, folder=name))

def beside_house(code, name, rail, line, items, seed, level=None):
    """level: (m0, m1) metres along the house track with a bench; the stacks on it stand at the track's height."""
    r3 = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', f'rail-sd-{rail}-00.npy')); r = r3[:, :2]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]
    c = r[len(r) // 2]; S = place(code, name, box_around(c, 350)); F = Frame(S, c, line)
    rng = random.Random(seed)
    sd = 1 if local(F, *c)[1] >= 0 else -1
    if level: bench(S, F, r3, d, sd, *level, name)
    for m, back, ident, label in items:                    # m: metres along the house track; back: metres out from it
        x, z = np.interp(m, d, r[:, 0]), np.interp(m, d, r[:, 1]); s, o = local(F, x, z)
        # the log decks and loader at the landing track's formation, their foundations cutting a bench to it (punchlist
        # 78b, author 2026-12-17: "some of the logs are on top of the track"; on the ground's height a hillside landing
        # stood its decks on a raised pad above the rails)
        kw = dict(y=float(np.interp(m, d, r3[:, 2])) - 0.45, max_relief=99.0) if 'ws-logging' in ident or (level and back < 9) else dict(max_relief=3.5)
        place_free(S, ident, F.P(s, o + sd * back), F.toward_track(sd, s), label=label, folder=name, rng=rng, clear=4.0, **kw)

# ===================================================================================================================
# Branch towns (2026-12-13), shown only once their branch stage is built (src/Progression.cs lists each town's
# lt-<code>-* objects in the stage's works feature). No passenger stations yet: those come with the stages too.
# Theodore (the real Duchesne; county seat from 1914): on the Duchesne River at the Tabiona Branch's first stage end.
# Depot and freight house on the house track's side; Main Street runs out from the depot, a business block on it, the
# county courthouse (a schoolhouse stands in), a church and the school, house lots on a cross street.
def house_side(F, rail):
    r = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', f'rail-sd-{rail}-00.npy'))[:, :2]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]
    ss = [local(F, *q)[0] for q in (r[0], r[-1])]
    return r, d, (1 if local(F, *r[len(r) // 2])[1] >= 0 else -1), min(ss), max(ss)

if want('th'):
    c = np.array([-28954.0, -3456.0]); S = place('th', 'Theodore', box_around(c, 450)); F = Frame(S, c, 'rv')
    rng = random.Random(1906)
    r, d, sd, h0, h1 = house_side(F, 'theodore-house')
    s_d = h1 + 45
    dp, doff = depot(S, F, s_d, sd, WS + 'depot-medium', 'Theodore depot')
    for m, ident, label in ((82, 'rr/freight-house-general', 'Theodore freight house'), (165, 'rr/barn', 'Duchesne Valley Mill & Elevator')):
        x, z = np.interp(m, d, r[:, 0]), np.interp(m, d, r[:, 1]); s, o = local(F, x, z)
        place_free(S, ident, F.P(s, o + sd * 11), F.toward_track(sd, s), label=label, folder='Railroad', rng=rng, clear=4.0, max_relief=3.5)
    S.street('main', 'Main Street', [tuple(F.P(s_d + 30, sd * (doff + 10))), tuple(F.P(s_d + 30, sd * 330))], 10.0, ends=(1.0, 4.0))
    S.street('center', 'Center Street', frame_lines(F, 'center', s_d - 170, s_d + 230, sd * 160.0), 8.0, ends=(3.0, 3.0))
    k = lambda key, sf: s_near(S, key, F.P(sf, sd * 160.0)) if key == 'center' else sf
    side_a, side_b = ('L', 'R') if sd > 0 else ('R', 'L')
    s = row_g(S, 'main', side_a, 40.0, [{'id': WS + 'store-white', 'label': 'Theodore Mercantile', 'setback': 8.0}, 3.0,
                                        {'id': 'rr/frontier-store-front-01', 'label': 'Bank of Duchesne', 'setback': 7.0}, 3.0,
                                        {'id': 'rr/frontier-store-front-02', 'label': 'Drug store', 'setback': 7.0}, 3.0,
                                        {'id': WS + 'town-hotel-2', 'label': 'Theodore Hotel', 'setback': 9.0}], 0.0)
    row_g(S, 'main', side_b, 40.0, [{'id': WS + 'post-office', 'label': 'Post office', 'setback': 7.0}, 4.0,
                                    {'id': WS + 'blacksmith', 'label': 'Blacksmith', 'setback': 9.0}, 6.0,
                                    {'id': 'rr/school-01', 'label': 'Duchesne County Courthouse', 'setback': 14.0}], 0.0)
    row_g(S, 'main', side_b, 210.0, [{'id': WS + 'meetinghouse', 'label': 'Theodore Ward meetinghouse', 'setback': 12.0}, 10.0,
                                     {'id': WS + 'schoolhouse', 'label': 'Theodore school', 'setback': 14.0}], 0.0)
    sc = s_near(S, 'center', F.P(s_d + 30, sd * 160.0))
    for sid in ('L', 'R'):
        lots(S, rng, 'center', sid, sc + 20, 5, lot=34.0)
        lots(S, rng, 'center', sid, sc - 20, 5, lot=34.0, direction=-1)
    lots(S, rng, 'main', side_a, 200.0, 3, lot=34.0)

# The smaller branch towns: a farm or mill station each. Depot on the side with room near the station point, a road
# along the track, the store and post office and the school on it, a few house lots, the section house. Bridgeland on
# the Duchesne bottoms (rv km 15.7); Tabiona and Hanna up the river (second stage); Upalco, Altamont and Mountain Home
# on the Lake Fork (Mountain Home Branch, first stage). Hanna's and Mountain Home's sawmills are item 3, not here.
def small_town(code, name, c, line, seed, store, lots_n=(3, 2), school=True, road=(-160, 160), first=-1, radius=400):
    c = np.asarray(c, float); S = place(code, name, box_around(c, radius)); F = Frame(S, c, line)
    rng = random.Random(seed)
    sd, sp = first, spot(S, F, (-60, 60), (first * 14, first * 14), want=None, clear=4.0, size=16)
    if not sp: sd, sp = -first, spot(S, F, (-60, 60), (-first * 14, -first * 14), want=None, clear=4.0, size=16)
    s_d = sp[0] if sp else 0.0
    dp, doff = depot(S, F, s_d, sd, WS + 'depot-small', f'{name} depot')
    S.street('road', f'{name} road', frame_lines(F, 'road', s_d + road[0], s_d + road[1], sd * 40.0), 7.0, ends=(6.0, 6.0))
    S.street('lane', 'Depot lane', [tuple(F.P(s_d, sd * 40.0)), tuple(F.P(s_d, sd * (doff + 9.0)))], 6.0, ends=(0.0, 1.0))
    lane_to_depot(S, dp)
    side_out = 'R' if sd > 0 else 'L'
    kb = lambda sf: ks(S, F, 'road', sf)
    items = [{'id': WS + store, 'label': f'{name} store and post office', 'setback': 9.0}]
    if school: items += [8.0, {'id': WS + 'schoolhouse', 'label': f'{name} school', 'setback': 13.0}]
    s = row_g(S, 'road', side_out, kb(s_d - 30), items, 0.0)
    lots(S, rng, 'road', side_out, s + 8, lots_n[0], lot=34.0)
    lots(S, rng, 'road', side_out, kb(s_d - 60), lots_n[1], lot=34.0, direction=-1)
    n = F.toward_track(sd, s_d + 50)
    place_free(S, WS + 'section-house', F.P(s_d + 50, sd * 16), n, label='Section house', folder='Railroad', rng=rng)
    place_free(S, 'rr/utility-shed', F.P(s_d + 66, sd * 13), n, label='Tool house', folder='Railroad', rng=rng)
    return S, F

def mill_buildings(S, F, rail, name, seed):
    """A sawmill beside its house track (lore/sawmills): mill shed, lumber sheds, burner stand-in, office. Placed in the
    town's scene (clear of its buildings) but keyed lt-<town>m-* (lt-hnm-, lt-mthm-), so it shows with the first logging
    milestone that opens the mill, not with the town (author, 2026-12-14: no mill service until the logging is built)."""
    r = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', f'rail-sd-{rail}-00.npy'))[:, :2]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]
    sd = 1 if local(F, *r[len(r) // 2])[1] >= 0 else -1; rng = random.Random(seed)
    for m, back, ident, label in ((90, 14, WS + 'toolhouse', f'{name} mill'), (140, 12, 'rr/coal-dealer-shed', 'Lumber shed'),
                                  (175, 12, 'rr/coal-dealer-shed', 'Lumber shed'), (60, 40, 'rr/utility-shed', 'Mill office'),
                                  (115, 45, WS + 'shed', 'Planing shed')):
        x, z = np.interp(m, d, r[:, 0]), np.interp(m, d, r[:, 1]); s_, o = local(F, x, z)
        q = place_free(S, ident, F.P(s_, o + sd * back), F.toward_track(sd, s_), label=label, folder='Sawmill', rng=rng, clear=4.0, max_relief=3.5)
        if q is not None: q['kp'] = S.prefix + 'm'
    S.extra_prefixes = getattr(S, 'extra_prefixes', []) + [S.prefix + 'm']

if want('bl'): small_town('bl', 'Bridgeland', (-17528.8, -2719.4), 'rv', 1907, 'store-red')
if want('tbn'): small_town('tbn', 'Tabiona', (-55022, 17782), 'rv', 1909, 'store-white', (4, 3))
if want('hn'):
    S, F = small_town('hn', 'Hanna', (-59453, 23103), 'rv', 1910, 'store-red', (2, 2), road=(-120, 120), radius=950)   # 300 m short of the line's end
    # (the Hanna Lumber Co.'s mill is lore/sawmills/scenery.py's now, on its own yard: 2026-12-16)
if want('up'): small_town('up', 'Upalco', (-13276, 9291), 'mh', 1911, 'store-red', (3, 2), first=1, road=(-200, 30))   # stops short of the creek east of the depot
if want('al'): small_town('al', 'Altamont', (-19052, 18333), 'mh', 1912, 'store-white', (4, 3))
if want('mth'):
    S, F = small_town('mth', 'Mountain Home', (-27728, 22747), 'mh', 1913, 'store-red', (3, 2), radius=950)
    # (the Mountain Home Lumber Co.'s mill is lore/sawmills/scenery.py's now, up the Moon Lake line at mu 15.5-16: 2026-12-16)

# Moon Lake: the dam builders' camp at the end of the Mountain Home Branch (second stage), by the dam's west end
# where the track stops. Was 7 buildings inside 40 m with no depot (author, 2026-12-13). Now: the depot at the station's
# platform (rail -> station 'moon-lake', S-mu km 23.70-23.84), a camp road along the track on the depot's side, and the
# camp strung out along it, each building on the best ground in its own 30 m window: the engineer's office and the
# commissary toward the end of track, the cook house and bunkhouses back along the road, cabins beyond, the powder house
# well off past them (a powder magazine keeps its distance).
if want('ml'):
    c, _, _ = station(M, 'moon-lake'); S = place('ml', 'Moon Lake dam camp', box_around(c, 450)); F = Frame(S, c, 'mu')
    rng = random.Random(1935)
    end = local(F, -36533.5, 40762.9)[0]; dn = 1 if end > 0 else -1    # dn: toward the end of track
    sd, sp = 1, spot(S, F, (-40, 40), (14, 14), want=None, clear=4.0, size=16)
    if not sp: sd, sp = -1, spot(S, F, (-40, 40), (-14, -14), want=None, clear=4.0, size=16)
    s_d = sp[0] if sp else 0.0
    dp, doff = depot(S, F, s_d, sd, WS + 'depot-small', 'Moon Lake depot')
    road = (s_d - dn * 250, end - dn * 3)                  # back toward Mountain Home past the camp; stops at the end of track
    S.street('road', 'Moon Lake camp road', frame_lines(F, 'road', road[0], road[1], sd * 32.0), 6.0, ends=(6.0, 6.0))
    S.street('lane', 'Depot lane', [tuple(F.P(s_d, sd * 32.0)), tuple(F.P(s_d, sd * (doff + 9.0)))], 6.0, ends=(0.0, 1.0))
    lane_to_depot(S, dp)
    # the end of track is only ~110 m past the depot, so the camp strings out back along the road from the depot
    camp = [(WS + 'shed', "Engineer's office", 45), (WS + 'section-house', 'Cook house', -40),
            (WS + 'bunkhouse', 'Bunkhouse', -80), (WS + 'bunkhouse', 'Bunkhouse', -120),
            ('rr/utility-shed', 'Commissary', 85), ('rr/rural-house-01', 'Cabin', -160), ('rr/1860s-farm-house', 'Cabin', -190),
            ('rr/rural-house-01', 'Cabin', -215)]
    for ident, label, m in camp:                           # m: metres from the depot toward the end of track
        s0 = s_d + dn * m; sp_ = None
        for o_rng in ((sd * 42, sd * 60), (sd * 12, sd * 22), (-sd * 16, -sd * 40)):    # beyond the road, between road and track, across the track
            sp_ = spot(S, F, (s0 - 15, s0 + 15), tuple(sorted(o_rng)), clear=6.0, size=14, step=4.0)
            if sp_ and place_free(S, ident, F.P(*sp_), F.toward_track(int(np.sign(sp_[1])), sp_[0]), label=label, folder='Camp',
                                  rng=rng, clear=6.0, max_relief=3.5): break
            sp_ = None
        if not sp_: S.notes.append(f'Moon Lake: no room for the {label.lower()} near {m} m')
    sp_ = spot(S, F, (s_d - dn * 340, s_d - dn * 280), tuple(sorted((sd * 40, sd * 90))), clear=10.0, size=10, step=5.0)   # past the camp
    if sp_: place_free(S, 'rr/utility-shed', F.P(*sp_), F.toward_track(sd, sp_[0]), label='Powder house', folder='Camp', rng=rng, clear=8.0, max_relief=3.5)

# The Nutter cattle outfit's headquarters (Preston Nutter ran cattle in this country; where his headquarters stood is
# not checked): the best flat bench beside the main in Nine Mile Canyon between Minnie Maud and Harper, a ranch
# headquarters with its shipping pens toward the track. Scenery only; the shipping is Minnie Maud's pens.
def line_point(M, line, km):
    import re
    L = sorted((int(k.rsplit('-', 1)[1]), v['position']) for k, v in M['graph']['nodes'].items() if re.match(rf'N-{line}-[0-9a-f]{{4}}-\d+$', k))
    st = np.array([a for a, _ in L]); return np.array(L[int(np.argmin(abs(st - km * 1000)))][1])[[0, 2]]

if want('nu'):
    c = line_point(M, 'ml', 52.0); S = place('nu', 'Nutter ranch', box_around(c, 900)); F = Frame(S, c, 'ml')
    rng = random.Random(1893)
    best = None
    for sd in (1, -1):
        sp = spot(S, F, (-700, 700), (sd * 45, sd * 90), clear=8.0, creek=8.0, size=44, step=10.0)
        if sp and best is None: best = sp
    if best:
        s0, o0 = best[0], best[1]; sd = int(np.sign(o0))
        place_free(S, WS + 'pens-loading', F.P(s0, o0), F.toward_track(sd, s0), label='Nutter shipping pens', folder='Ranch', rng=rng, clear=6.0, max_relief=4.0)
        pens = F.P(s0, o0); hq = None
        for sp in [spot(S, F, (s0 + a_, s0 + a_ + 40), sorted((o0 + sd * 20, o0 + sd * 90)), clear=10.0, creek=8.0, size=30, step=6.0) for a_ in (40, -80)]:
            if sp and hq is None: hq = sp
        if hq: ranch(S, F.P(hq[0], hq[1]), F.toward_track(sd, hq[0]), rng, label='Nutter ranch', folder='Ranch', barns=2)
    else: S.problems.append('Nutter ranch: no bench found')

if want('gli'):                                          # Gilsonite Draw Mine (punchlist 39, 2026-12-14: "doesn't look like a mine")
    # Gilsonite lies in near-vertical veins: shafts sunk along one vein, each with its headframe and hoist shed, the
    # waste trammed out onto a dump beside it; the ore sacked by the track and hauled down by wagon. A road along the
    # vein from the sacking house to the shafts. (WS blender/gilsonite.py)
    WSG = 'dibujaron/ws-gilsonite-'
    r = np.load(os.path.join(ROOT, 'lore', 'terrain-survey', 'rail-sd-gilsonite-house-00.npy'))[:, :2]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]
    c = r[len(r) // 2]; S = place('gli', 'Gilsonite Draw Mine', box_around(c, 350)); F = Frame(S, c, 'ml')
    rng = random.Random(1903); sd = 1 if local(F, *c)[1] >= 0 else -1
    def at(m, back):
        x, z = np.interp(m, d, r[:, 0]), np.interp(m, d, r[:, 1]); s, o = local(F, x, z); return s, o + sd * back
    for m, back, ident, label, relief in [
            (95, 10, 'rr/freight-house-general', 'Sacking house', 3.5),
            (122, 9, WSG + 'wagon', 'Ore wagon', 2.0),
            (125, 32, WS + 'shed', 'Mine shed', 3.5),
            (60, 30, 'rr/utility-shed', 'Mine office', 3.5),
            (10, 60, WSG + 'headframe', 'No. 1 shaft', 3.0), (27, 58, WSG + 'dump', 'No. 1 dump', 4.0),
            (75, 64, WSG + 'headframe', 'No. 2 shaft', 3.0), (92, 62, WSG + 'dump', 'No. 2 dump', 4.0),
            (140, 68, WSG + 'headframe', 'No. 3 shaft', 3.0), (157, 66, WSG + 'dump', 'No. 3 dump', 4.0)]:
        s, o = at(m, back)
        place_free(S, ident, F.P(s, o), F.toward_track(sd, s), label=label, folder='Gilsonite Draw Mine', rng=rng, clear=4.0, max_relief=relief)
    (s0, o0), (s1, o1) = at(-10, 46), at(150, 50)
    S.street('road', 'Mine road', [tuple(F.P(s0 + (s1 - s0) * f, o0 + (o1 - o0) * f)) for f in np.linspace(0, 1, 7)], 5.0, ends=(6.0, 6.0))
if want('veo'):                                            # Vernal: Continental Oil Co.'s bulk plant (oil dealer, 2026-12-15)
    beside_house('veo', 'Continental Oil Co.', 'vernal-house', 'vs', [(113, 2.2, 'dibujaron/ws-oilplant', 'Continental Oil Co. bulk plant')], 1912)
if want('roi'):                                            # Roosevelt: freight house and the wool warehouse east of the main
    beside_house('roi', 'Roosevelt freight and wool', 'roosevelt-house', 'vs', [
        (100, 12, 'rr/freight-house-general', 'Roosevelt freight house'),
        (172, 12, 'rr/barn', 'Uinta Basin Wool & Hide warehouse'),
        (190, 30, 'rr/utility-shed', 'Hide shed')], 1906)
if want('fdi'):                                            # Fort Duchesne: the quartermaster's storehouse and coal shed
    beside_house('fdi', 'Fort Duchesne Quartermaster', 'fort-duchesne-house', 'vs', [
        (100, 10, 'rr/freight-house-general', 'Quartermaster storehouse'),
        (165, 10, 'rr/coal-dealer-shed', 'Quartermaster coal shed')], 1886)
if want('gfi'):                                            # Grasshopper Flat tie camp (author, 2026-12-13: "bare"): tie stacks
    LP = 'dibujaron/ws-lumber-stack'     # and a lumber pile on the house track, the tie mill, the camp
    beside_house('gfi', 'Grasshopper Flat Tie Camp', 'gf-tiecamp', 'vu', [   # behind; spans: ties 40-90 m, lumber 95-140 m
        # on a bench at the track's height since 2026-12-30 (author: "There's a big sandy cliff by the track"; each stack stood on
        # a pad of its own at the hillside's height, 3 m above the rail and 6 m from it)
        (48, 4.5, WS + 'tie-stack', 'Tie stack'), (60, 4.5, WS + 'tie-stack', 'Tie stack'), (72, 4.5, WS + 'tie-stack', 'Tie stack'), (84, 4.5, WS + 'tie-stack', 'Tie stack'),
        (104, 4.5, LP, 'Lumber pile'), (118, 4.5, LP, 'Lumber pile'), (132, 4.5, LP, 'Lumber pile'),
        (70, 28, WS + 'toolhouse', 'Tie mill'),
        (115, 30, WS + 'shed', 'Lumber shed'),
        (40, 55, WS + 'bunkhouse', 'Bunkhouse'),
        (85, 60, WS + 'section-house', 'Cook shack'),
        (130, 58, 'rr/utility-shed', 'Camp office'),
        (150, 40, 'rr/utility-shed', 'Saw filer\'s shed')], 1908, level=(42.0, 140.0))

# Logging landings (lore/logging/, punchlist 3 and 41; 2026-12-14): log decks along each landing stub, a gin-pole
# loader over it (Western Structures), and at the lower landing the camp: bunkhouses, cook house, filer's shed, office,
# horse barn, powder house. Hidden with their logging stage (src/Progression.cs, lt-<code>-*).
DECK, JAM = 'dibujaron/ws-logging-deck', 'dibujaron/ws-logging-jammer'
if want('lgml'):                                           # Moraine Spur Landing, the woods camp (stub lgm-lower off lgm1)
    beside_house('lgml', 'Moraine Spur Landing', 'lgm-lower', 'lgm1', [
        (30, 7, DECK, 'Log deck'), (50, 4.2, JAM, 'Gin-pole loader'), (72, 7, DECK, 'Log deck'), (88, 7, DECK, 'Log deck'),
        (25, 36, WS + 'bunkhouse', 'Bunkhouse'), (55, 40, WS + 'bunkhouse', 'Bunkhouse'),
        (85, 38, WS + 'section-house', 'Cook house'), (110, 30, WS + 'shed', 'Camp office'),
        (5, 30, 'rr/utility-shed', "Saw filer's shed"), (120, 55, 'dibujaron/ws-farmbarn', 'Horse barn'),
        (140, 75, 'rr/utility-shed', 'Powder house')], 1910)
if want('lgmu'):                                           # Ridge Landing (stub lgm-upper off lgm2)
    beside_house('lgmu', 'Ridge Landing', 'lgm-upper', 'lgm2', [
        (30, 7, DECK, 'Log deck'), (48, 4.2, JAM, 'Gin-pole loader'), (68, 7, DECK, 'Log deck'), (86, 7, DECK, 'Log deck'),
        (60, 30, 'rr/utility-shed', 'Landing shanty')], 1912)

if want('lghl'):                                           # Hanna Draw Landing (stub lgh-lower off lgh1)
    beside_house('lghl', 'Hanna Draw Landing', 'lgh-lower', 'lgh1', [
        (30, 7, DECK, 'Log deck'), (50, 4.2, JAM, 'Gin-pole loader'), (72, 7, DECK, 'Log deck'),
        (60, 30, 'rr/utility-shed', 'Landing shanty')], 1909)
if want('lghu'):                                           # North Fork Landing and the Hanna woods camp (stub lgh-upper off lgh2)
    beside_house('lghu', 'North Fork Landing', 'lgh-upper', 'lgh2', [
        (30, 7, DECK, 'Log deck'), (50, 4.2, JAM, 'Gin-pole loader'), (72, 7, DECK, 'Log deck'), (88, 7, DECK, 'Log deck'),
        (25, 36, WS + 'bunkhouse', 'Bunkhouse'), (60, 38, WS + 'section-house', 'Cook house'),
        (95, 32, WS + 'shed', 'Camp office'), (5, 30, 'rr/utility-shed', "Saw filer's shed"),
        (120, 50, 'dibujaron/ws-farmbarn', 'Horse barn'), (140, 70, 'rr/utility-shed', 'Powder house')], 1911)


# ===================================================================================================================
# Roosevelt: the farm town of the 1905 opening, on a cardinal grid (Mormon-size blocks, Main Street east-west). The
# railroad came through on the diagonal, so its station grounds cut the grid; the depot faces Main Street's crossing.
# Business blocks on Main west of the tracks, the houses' grid around them, a school, the ward meetinghouse, a livery.
if want('ro'):
    c, _, _ = station(M, 'roosevelt'); S = place('ro', 'Roosevelt', box_around(c, 520)); F = Frame(S, c, 'vs', toward=24)
    rng = random.Random(1905)
    ZM = c[1] - 40.0                                       # Main Street: 40 m south of the station's middle
    XC = c[0] - 190.0                                      # Center Street, west of the tracks
    BLK = 132.0
    def xing(z):                                           # the track's x at a z (the main, near town)
        i = int(np.argmin(abs(F.xz[:, 1] - z))); return float(F.xz[i, 0])
    S.street('main', 'Main Street', [(XC - 2 * BLK, ZM), (XC + 3 * BLK, ZM)], 12.0, ends=(4.0, 4.0))
    for k, nm, dz in (('100n', '100 North', BLK), ('200n', '200 North', 2 * BLK), ('100s', '100 South', -BLK)):
        x1 = xing(ZM + dz) - 14 if dz > 0 else XC + 2 * BLK
        S.street(k, nm, [(XC - 2 * BLK, ZM + dz), (x1, ZM + dz)], 8.0, ends=(3.0, 3.0))
    for k, nm, dx in (('100w', '100 West', -BLK), ('center', 'Center Street', 0.0)):
        S.street(k, nm, [(XC + dx, ZM - BLK - 40), (XC + dx, ZM + 2 * BLK)], 8.0, ends=(3.0, 3.0))
    # 100 East: north of Main on its grid line; from 100 South to Main the railroad came down the line of the street, so
    # the rails run in it (street running, author 2026-12-13: "where tracks conflict with real town streets, street
    # running is always a cool solution"): the street follows the main, its surface held at the rails' height
    S.street('100e', '100 East', [(XC + BLK, ZM + 14), (XC + BLK, ZM + 2 * BLK)], 8.0, ends=(0.0, 3.0))
    run = F.xz[(F.xz[:, 1] > ZM - BLK - 30) & (F.xz[:, 1] < ZM)][::5]
    run = run[np.argsort(run[:, 1])]
    S.street('100e-s', '100 East', [tuple(q) for q in run] + [(F.xz[np.argmin(abs(F.xz[:, 1] - ZM)), 0], ZM)], 10.0, ends=(3.0, 0.0), running=True)
    # depot: west of the main, north of the Main Street crossing, facing the track
    s_m = local(F, xing(ZM), ZM)[0]
    dp, doff = depot(S, F, s_m + 75, -1, WS + 'depot-large', 'Roosevelt depot')
    S.street('depot', 'Depot Street', [tuple(F.P(s_m + 35, -30.0)), tuple(F.P(s_m + 120, -30.0)), (XC + BLK, F.P(s_m + 120, -30.0)[1])], 8.0)
    def sx(key, x): return S.s_of(key, x=x)
    def sz(key, z): return S.s_of(key, z=z)
    row_g(S, 'main', 'L', sx('main', XC + 5.5), [{'id': WS + 'block-2-red-corner-left', 'label': 'Roosevelt State Bank'},
          WS + 'block-1-buff', 1.0, store_ff('Drug store', v=2), 0.4, store_ff('Hardware', v=1), 2.0,
          {'id': WS + 'store-white', 'label': 'Roosevelt Mercantile'}, 3.0, store_ff('Saloon', v=3, floor='mow21-terrah-first-floor-offset-door'),
          3.0, {'id': WS + 'town-hotel-2', 'label': 'Roosevelt Hotel'}], 9.0)
    row_g(S, 'main', 'R', sx('main', XC + 5.5), [{'id': WS + 'block-1-brown-corner', 'label': 'Cafe'}, 1.0,
          store_ff('Meat market', v=2), 0.4, store_ff('Barber', v=1, floor='mow21-terrah-first-floor-offset-door'), 3.0,
          {'id': WS + 'post-office', 'label': 'Post office'}, 3.0, store_ff('Land office', v=3), 4.0,
          {'id': 'rr/frontier-store-front-01', 'label': 'Furniture and undertaking'}], 9.0)
    row_g(S, 'main', 'L', sx('main', XC - 5.5), [{'id': WS + 'block-2-brown-corner', 'label': 'Uintah Basin Co-op'}, 2.0,
          store_ff('Millinery', v=2), 3.0, {'id': 'rr/frontier-store-front-02', 'label': 'Boarding house'}], 9.0, direction=-1)
    row_g(S, 'main', 'R', sx('main', XC - 5.5), [{'id': 'rr/barn', 'label': 'Livery stable', 'setback': 11.0}, 4.0,
          {'id': WS + 'blacksmith', 'label': 'Blacksmith'}, 3.0, store_ff('Harness shop', v=1)], 9.0, direction=-1)
    row_g(S, '100n', 'L', sx('100n', XC + BLK / 2 - 20), [{'id': WS + 'tabernacle', 'label': 'Roosevelt Ward meetinghouse', 'setback': 18.0}], 0.0)
    row_g(S, '200n', 'L', sx('200n', XC - BLK + 10), [{'id': 'rr/school-01', 'label': 'Roosevelt school', 'setback': 18.0}], 0.0)
    for key, side, x0, x1 in (('100n', 'L', XC - 2 * BLK + 6, XC - 6), ('100n', 'R', XC - 2 * BLK + 6, XC - 6), ('100n', 'R', XC + 6, XC + BLK - 6),
                              ('200n', 'R', XC - 2 * BLK + 6, XC - 6), ('200n', 'R', XC + 6, XC + BLK - 6), ('200n', 'L', XC - BLK + 6, XC + BLK - 6),
                              ('100s', 'L', XC - 2 * BLK + 6, XC - 6), ('100s', 'L', XC + 6, XC + BLK - 6), ('100s', 'R', XC + 6, XC + 2 * BLK - 6)):
        nlot = max(1, int((x1 - x0) // 32)); lots(S, rng, key, side, sx(key, x0), nlot, lot=(x1 - x0) / nlot)
    for key, side, z0, z1 in (('100w', 'L', ZM + 22, ZM + BLK - 6), ('100w', 'R', ZM + 22, ZM + BLK - 6), ('100e', 'L', ZM + 22, ZM + BLK - 6),
                              ('100w', 'L', ZM - 22, ZM - BLK + 6), ('center', 'R', ZM + BLK + 6, ZM + 2 * BLK - 6)):
        d_ = 1 if z1 > z0 else -1; nlot = max(1, int(abs(z1 - z0) // 32)); lots(S, rng, key, side, sz(key, z0), nlot, lot=abs(z1 - z0) / nlot, direction=d_)
    # east of the tracks: the elevator men's and section men's houses, the section house
    n = F.toward_track(1, s_m + 60)
    place_free(S, WS + 'section-house', F.P(s_m + 60, 22), n, label='Section house', folder='Railroad', rng=rng)
    place_free(S, 'rr/utility-shed', F.P(s_m + 80, 20), n, label='Tool house', folder='Railroad', rng=rng)
    for key in ('main', '100n', '100w', 'center', '100e', '200n'):
        for side in ('L', 'R'): S.street_trees(key, side, 0.0, S.streets[key]['s'][-1])
    # green yards on the house blocks (irrigated lots), not on Main Street's business frontage or the station grounds
    def yard(x, z):
        if not (XC - 2 * BLK - 25 < x < XC + BLK + 30 and ZM - BLK - 40 < z < ZM + 2 * BLK + 40): return False
        if abs(z - ZM) < 32 and XC - BLK < x < XC + BLK: return False
        if S.track.dist([(x, z)])[0][0] < 12: return False
        for st in S.streets.values():
            Q = st['P']
            for a_, b_ in zip(Q[:-1], Q[1:]):
                v = b_ - a_; t_ = np.clip(np.dot((x - a_[0], z - a_[1]), v) / max(np.dot(v, v), 1e-9), 0, 1)
                if np.hypot(*((x, z) - (a_ + t_ * v))) < st['width'] / 2 + 2.5: return False
        return True
    S.fill((XC - 2 * BLK - 25, ZM - BLK - 40, XC + BLK + 30, ZM + 2 * BLK + 40), yard, cell=6.0, label='Yards')


# ===================================================================================================================
# Fort Duchesne: the Uintah agency and the army post (to 1912). Depot south of the main; a road south-west to the
# post: officers' row and barracks round a parade ground ringed with poplars, the agency office, a trading post.
if want('fd'):
    c, _, _ = station(M, 'fort-duchesne'); S = place('fd', 'Fort Duchesne', (c[0] - 650, c[1] - 650, c[0] + 350, c[1] + 300))
    F = Frame(S, c, 'vs', toward=83); rng = random.Random(1886)
    dp, doff = depot(S, F, 0, +1, WS + 'depot-small', 'Fort Duchesne depot')
    PG = np.array([c[0] - 420.0, c[1] - 430.0])            # the parade ground's middle (the real post lies about here)
    S.street('road', 'Agency Road', [tuple(F.P(-30, doff + 10)), tuple(F.P(-60, 40.0)), (PG[0] + 140, PG[1] + 130), (PG[0] + 75, PG[1] + 75)], 8.0, ends=(1.0, 0.0))
    S.street('pn', 'Officers Row', [(PG[0] - 80, PG[1] + 75), (PG[0] + 75, PG[1] + 75)], 8.0, ends=(3.0, 0.0))
    S.street('pe', 'Post road east', [(PG[0] + 75, PG[1] + 75), (PG[0] + 75, PG[1] - 80)], 8.0, ends=(0.0, 3.0))
    S.street('ps', 'Barracks Row', [(PG[0] + 75, PG[1] - 80), (PG[0] - 80, PG[1] - 80)], 8.0, ends=(0.0, 3.0))
    row_g(S, 'pn', 'L', 12.0, [{'id': WS + 'house-buff', 'label': "Commanding officer's quarters"}, 10.0, WS + 'house-green', 10.0,
                            WS + 'house-red', 10.0, WS + 'house-buff'], 12.0)
    row_g(S, 'ps', 'L', 15.0, [{'id': WS + 'bunkhouse', 'label': 'Barracks'}, 8.0, {'id': WS + 'bunkhouse', 'label': 'Barracks'},
                            8.0, {'id': 'rr/freight-house-general', 'label': 'Quartermaster and commissary', 'setback': 10.0}], 10.0)
    row_g(S, 'pe', 'L', 30.0, [{'id': 'rr/telegraph-office', 'label': 'Agency office'}, 12.0, {'id': WS + 'meetinghouse', 'label': 'Agency school'}], 10.0)
    row_g(S, 'road', 'R', 140.0, [{'id': WS + 'store-red', 'label': 'Uintah trading post', 'setback': 9.0}, 10.0,
                               {'id': 'rr/barn', 'label': 'Agency stables', 'setback': 12.0}], 0.0)
    ring = [(PG[0] - 62, PG[1] - 62), (PG[0] + 62, PG[1] - 62), (PG[0] + 62, PG[1] + 62), (PG[0] - 62, PG[1] + 62), (PG[0] - 62, PG[1] - 52)]
    S.trees(ring, 4.0, 'Parade ground poplars', folder='Post', clear=6.0)
    S.trees([(PG[0], PG[1] - 55), (PG[0], PG[1] + 55)], 104.0, 'Parade ground', folder='Post', clear=4.0, biome=30)
    n = F.toward_track(1, 50)
    place_free(S, WS + 'section-house', F.P(55, 15), n, label='Section house', folder='Railroad', rng=rng)
    place_free(S, 'rr/utility-shed', F.P(73, 13), n, label='Tool house', folder='Railroad', rng=rng)


# ===================================================================================================================
# Dyer: Mount Royal Copper's camp ("Camp Misery") below the mine, on a ~33% side hill at the top of the Vernal Sub.
# The concentrator, ore bins, supply house and tram terminal are industry buildings for Western Structures (open,
# lore/dyer/README.md); this is the camp: the mine office, the superintendent's house, the depot's section house,
# cabins scattered where a bench can be dug. Steep ground: up to
# 3.5 m of relief under a building is allowed (they stand on cribbed fronts).
if want('dy'):
    c = np.array([41853.3, 60264.6]); S = place('dy', 'Dyer', box_around(c, 380))
    F = Frame(S, np.array([41925.0, 60150.0]), 'vu', toward=-35.8, half=600); rng = random.Random(1904)
    # No boarding house, bunkhouse or company store (2026-12-21, playthrough 2, author: "an awkward row of false-fronts
    # ... unrealistic"): the three stood shoulder to shoulder facing the track, a main street in a mining camp.
    camp = [('rr/telegraph-office', 'Mine office'),
            (WS + 'house-green', "Superintendent's house"), (WS + 'section-house', 'Section house'),
            ('rr/utility-shed', 'Powder house'), (WS + 'coalbin', 'Coal bin')]
    for k, (ident, label) in enumerate(camp, start=3):    # from 3: the three dropped kept their slots, the rest keep theirs
        for side in (1, -1):                               # the downhill side first (runaround's side), then above
            sp = spot(S, F, (-60 + 30 * k - 40, -60 + 30 * k + 40), (side * 16, side * 40), clear=6.0, size=12, step=4.0)
            if sp and place_free(S, ident, F.P(*sp), F.toward_track(int(np.sign(sp[1])), sp[0]), label=label, folder='Camp',
                                 rng=rng, clear=6.0, max_relief=3.5): break
    for k in range(8):                                     # miners' cabins
        sp = spot(S, F, (-200 + 50 * k, -150 + 50 * k), (-70, -25) if k % 2 else (25, 70), clear=4.0, size=8, step=4.0)
        if sp: place_free(S, rng.choice(['rr/rural-house-01', 'rr/1860s-farm-house', 'rr/utility-shed']), F.P(*sp), F.toward_track(int(np.sign(sp[1])), sp[0]), label="Miner's cabin",
                          folder='Camp', rng=rng, clear=4.0, max_relief=3.5)


# ===================================================================================================================
# What fills each tank (punchlist 50, author 2026-12-16): with a creek within 450 m, a pump house on its bank (the pipe up to the tank is buried), door
# toward the tank; on a dry bench, a windmill over a well near the tank, its wheel to the west wind.
def pump_for_tank(S, t, rng):
    def score(pts, size):
        q = [p + np.array((a, b)) for p in pts for a in (-size / 2, size / 2) for b in (-size / 2, size / 2)]
        return np.ptp([S.ground.h(*c) for c in q])
    grid = [t + np.array((dx, dz)) for dx in np.arange(-450, 451, 5.0) for dz in np.arange(-450, 451, 5.0)
            if 12.0 <= math.hypot(dx, dz) <= 450.0]
    grid = np.array(grid)
    gap = S.creek_gap(grid); trk = S.track.dist(grid)[0]
    bank = grid[(gap >= 4.0) & (gap <= 14.0) & (trk >= 14.0)]
    if len(bank):
        cands = sorted(bank, key=lambda c: np.hypot(*(c - t)))[:40]
        best = min(cands, key=lambda c: score([c], 7.0) + 0.01 * np.hypot(*(c - t)))
        n = (t - best) / max(np.hypot(*(t - best)), 1e-6)
        p = place_free(S, WS + 'waterstop-pumphouse', best, n, label='Pump house', folder='Railroad', rng=rng, clear=12.0, max_relief=2.5)
        if p: S.notes.append(f'pump house {np.hypot(*(best - t)):.0f} m from the tank, on the creek'); return p
    near = grid[(np.hypot(*(grid - t).T) <= 45.0) & (trk >= 12.0) & (gap >= 6.0)]
    if not len(near): S.notes.append('no room for a pump by the tank'); return None
    best = min(near, key=lambda c: score([c], 4.5) + 0.02 * np.hypot(*(c - t)))
    p = place_free(S, WS + 'waterstop-windmill', best, np.array((-1.0, 0.0)), label='Windmill', folder='Railroad', rng=rng, clear=10.0, max_relief=2.0)
    if p: S.notes.append(f'windmill {np.hypot(*(best - t)):.0f} m from the tank (no creek within 450 m)')
    return p


# ===================================================================================================================
# Camps at the water stops without a town: a section house and a tool house beside the tank, facing the track; at
# the summits a bunkhouse for the snow crew too. Placed on the best level ground within 120 m of the tank.
CAMPS = {'sc-foot': ('Foot of Soldier Creek', False), 'sc-summit': ('Soldier Summit', True), 'gc-summit': ('Gate Summit', True),
         'asphalt': ('Asphalt Ridge', False), 'ashley': ('Ashley', False), 'dry-fork': ('Dry Fork', False), 'gompers': ('Gompers Canyon', False),
         'taylor-mountain': ('Taylor Mountain', True), 'grasshopper': ('Grasshopper Flat', False)}
# Camps whose water tank was removed (punchlist 110, 2026-12-17): the section camp stays where the tank stood, no pump.
# Also, 2026-12-20 (author, playthrough 1: "maybe four water towers total on the mainline"): the two summits, Asphalt Ridge, Gompers.
NO_TANK = {'sc-foot': (-51732.3, -59407.8), 'ashley': (40066.8, 18979.1), 'dry-fork': (46113.3, 39877.4), 'taylor-mountain': (40789.2, 48553.9),
           'sc-summit': (-42731.7, -50693.1), 'gc-summit': (-13634.2, -35447.1), 'asphalt': (32402.9, 10628.4), 'gompers': (44289.2, 46542.7)}
for code, (name, summit) in CAMPS.items():
    if not want('c-' + code) and not want('camps'): continue
    tank = f'{code}-water' in SV
    t = SV[f'{code}-water'][[0, 2]] if tank else np.array(NO_TANK[code])
    S = place('c-' + code, f'{name} section camp', box_around(t, 460)); line = line_of(M, t); F = Frame(S, t, line)
    rng = random.Random(zlib.crc32(code.encode()))
    side = 1 if local(F, *t)[1] >= 0 else -1                # the tank's side
    best = None
    for sd in (side, -side):
        sp = spot(S, F, (-110, 110), (sd * 20, sd * 20), want=F.rail(0) - 0.5, clear=6.0, size=14, step=6.0)
        if sp:
            q = [S.ground.h(*F.P(sp[0] + da, sp[1] + db)) for da in (-8, 0, 8) for db in (-8, 0, 8)]
            cost = np.ptp(q) + 0.3 * abs(np.median(q) - F.rail(sp[0])) + (0 if sd == side else 1.0)
            if best is None or cost < best[0]: best = (cost, sp)
    if not best: print(f'{name}: no level ground for a camp'); continue
    s0, o0 = best[1]; sd = int(np.sign(o0)); n = F.toward_track(sd, s0)
    place_free(S, WS + 'section-house', F.P(s0, o0 + sd * 2), n, label='Section house', folder='Railroad', rng=rng, clear=7.0)
    place_free(S, 'rr/utility-shed', F.P(s0 + 16, o0), n, label='Tool house', folder='Railroad', rng=rng, clear=6.0)
    if summit:
        place_free(S, WS + 'bunkhouse', F.P(s0 - 20, o0 + sd * 3), n, label='Snow crew bunkhouse', folder='Railroad', rng=rng, clear=7.0)
    cb = place_free(S, WS + 'coalbin', F.P(s0 + 6, o0 + sd * 10), n, folder='Railroad', rng=rng, clear=8.0)
    if cb is not None and not summit:
        # only the summit camps, with a snow crew to keep warm, keep a coal bin (author, 2026-12-20, playthrough 1: "we
        # overuse the coal-bunker prop"); placed and dropped, so the generator's draws and the rest of the camp stay put
        S.props.remove(cb)
    if tank: pump_for_tank(S, t, rng)


# ===================================================================================================================
bad = 0
for code, S in SCENES.items():
    S.props = [p for p in S.props if p is not None]
    probs = S.check()
    print(f"== {S.prefix_name} (lt-{code}): {len(S.streets)} streets, {len(S.props)} props, {len(S.trees_)} land-cover bands")
    for k, st in S.streets.items():
        if st['crossings']: print(f"   {st['name']}: level crossings at " + ', '.join(f'{(x + y) / 2:.0f} m' for x, y, _ in st['crossings']))
    for nn in S.notes: print('   note:', nn)
    for p in probs: print('   PROBLEM:', p)
    bad += len(probs)
    xs = [p['x'] for p in S.props] + [q[0] for st in S.streets.values() for q in st['P']]
    zs = [p['z'] for p in S.props] + [q[1] for st in S.streets.values() for q in st['P']]
    if xs:
        cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2; r = max(max(xs) - min(xs), max(zs) - min(zs)) / 2 + 60
        draw(S, os.path.join(HERE, f'{code}.jpg'), f'{S.prefix_name}: red Western Structures, green base game; tan dirt roads; '
             'light green meadow, dark green poplars', box=(cx - r, cz - r, cx + r, cz + r))
print(f'{bad} problems')

if a.write:
    if bad: sys.exit('not written: fix the problems first')
    mp = os.path.join(ROOT, 'Data', 'Map.json'); Mw = json.load(open(mp, encoding='utf-8'))      # fresh: other sessions write it too
    O = Mw['objects']; Fo = Mw.setdefault('folders', {}); n = 0
    for code, S in SCENES.items():
        objs, folders = S.objects(); pre = S.prefix + '-'
        pres = tuple([pre] + [x + '-' for x in getattr(S, 'extra_prefixes', [])])
        keep = [(k, v) for k, v in O.items() if not k.startswith(pres) or owned_elsewhere(v)]   # station agents stay
        O = dict(keep + list(objs.items())); n += len(objs)
        for k in [k for k in Fo if k == f'F{S.prefix}' or k.startswith(f'F{S.prefix}-')]: del Fo[k]
        Fo.update(folders)
    Mw['objects'] = O
    import mapio; mapio.dump(Mw, mp)
    print(f'{mp}: wrote {n} objects for {len(SCENES)} places')
