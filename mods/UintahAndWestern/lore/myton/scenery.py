"""Myton, the railroad's buildings: headquarters depot, freight house, lumber and coal, flour mill and elevator,
stock pens, and the engine terminal and shops (roundhouse, back shop, car shop, sand house, MoW tool house).
usage (from the mod folder): python lore/myton/scenery.py [--write]
Checks against the track (plan.json's polylines, own tracks excepted), the town's streets and props (town/town.json)
and the engine-service builtins, draws scenery.jpg, and with --write puts the objects into Data/Map.json as
'my-bldg-*' (editor folder Myton buildings). A rerun replaces only those. The town itself is town/town.py.

Models: our own Western Structures (dibujaron/ws-*: depot-hq, roundhouse-3, flourmill, backshop-1, carshop-2, railroad-hotel),
RTM (stock pens, coal bins, lumber stacks, sheds) and the base game (freight house, coal dealer's shed, sheds).
Each building is placed off the track it serves: a point at arclength s along a plan.json track, an offset square
to it, and a yaw from the track's bearing there. Spans served (industries.json): mill supplies 250-275 and grain
280-318 on the industry spur; freight house 36-130, coal 198-222, lumber 225-245 on the house track.
"""
import sys, os, json, math, argparse
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Scene, unit, rot, brg, CATALOG

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
S = Scene('my-bldg', box=(-560, -760, 140, 160))
plan = json.load(open(os.path.join(HERE, 'plan.json')))
TR = {t['name']: np.array(t['points'], float) for t in plan['tracks']}
FEAT = {f['name']: f for f in plan['features']}
WS, N_, A_ = 'dibujaron/ws-', 'rtm.mow.nick-building-pack/', 'rtm.mow.aggregate-lumber-pack/'


class Line:
    """A plan.json track as a polyline with arclength."""
    def __init__(self, name):
        self.name = name; self.P = TR[name]
        d = np.linalg.norm(np.diff(self.P, axis=0), axis=1); self.s = np.r_[0, np.cumsum(d)]; self.L = self.s[-1]
    def at(self, s):
        i = int(np.clip(np.searchsorted(self.s, s) - 1, 0, len(self.P) - 2))
        t = (s - self.s[i]) / (self.s[i + 1] - self.s[i]); d = self.P[i + 1] - self.P[i]
        return self.P[i] + t * d, d / np.linalg.norm(d)
    def proj(self, q):
        best = (1e18, 0.0)
        for i in range(len(self.P) - 1):
            d = self.P[i + 1] - self.P[i]; L = np.linalg.norm(d); t = np.clip((q - self.P[i]) @ d / L ** 2, 0, 1)
            e = np.linalg.norm(self.P[i] + t * d - q)
            if e < best[0]: best = (e, self.s[i] + t * L)
        return best[1]
    def frame(self, s):
        """(point, along, right) at s; right = the track's right-hand side, heading toward increasing s."""
        p, u = self.at(s); return p, u, np.array([u[1], -u[0]])

def rail(p): return float(S.track.dist([p])[1][0][1])
def put(ident, p, yaw, label, y=None, own=(), clear=2.0, group=None, **kw):
    q = S.prop(ident, float(p[0]), float(p[1]), yaw % 360, label=label, folder='Myton buildings', clear=-1.0, y=y, **kw)
    q['own'] = set(own); q['want'] = clear
    if group: q['group'] = group
    return q

# ---- the headquarters depot: the site town.py reserved (station track's straight, axis 14.5 m west of the main) ----
O = np.array([9.0, 0.0]); U = unit(20.6); RT = np.array([U[1], -U[0]])
S_DEP, OFF_DEP = -62.0, -14.5
put(WS + 'depot-hq', O + S_DEP * U + OFF_DEP * RT, 200.6, 'Myton depot and general offices', clear=2.2)   # track side (local -x) east

# ---- house track: freight house, lumber and coal ---------------------------------------------------------------
HT = Line('House track (freight house, team track, lumber and coal; double-ended)')
def side_of(line, q):
    s = line.proj(np.array(q)); p, u, r = line.frame(s); return 1.0 if (np.array(q) - p) @ r > 0 else -1.0
sd = side_of(HT, (FEAT['Freight house']['x'], FEAT['Freight house']['z']))        # +1: right of the track
s_fh = HT.proj(np.array([FEAT['Freight house']['x'], FEAT['Freight house']['z']]))
p, u, r = HT.frame(s_fh); bh = brg(*u)
c = CATALOG['rr/freight-house-general']; zc = (c['min'][1] + c['max'][1]) / 2
# its back (local -x) to the track: local +x points away from the track
yaw_fh = (brg(*(r * sd)) - 90.0) % 360
o = p + r * sd * (2.0 - c['min'][0]) - unit(yaw_fh) * zc
put('rr/freight-house-general', o, yaw_fh, 'Freight house', own=[HT.name], clear=1.9)

sdl = side_of(HT, (FEAT['Lumber and coal']['x'], FEAT['Lumber and coal']['z']))
away = lambda s_: HT.frame(s_)[2] * sdl                                             # noqa: E731
for i, s_ in enumerate((207.0, 213.0, 219.0, 225.0)):
    p, u, r = HT.frame(s_)
    put(N_ + 'wp-y-carcross-coal-bin', p + away(s_) * 4.2, (brg(*away(s_)) + 0.0) % 360, f'Coal bin {i + 1}', own=[HT.name], clear=2.1, group='coal')
p, u, r = HT.frame(216.0)
put('rr/coal-dealer-shed', p + away(216.0) * 10.5, brg(*away(216.0)), 'Myton Lumber & Coal office and scale', own=[HT.name])
# oil (2026-12-15): the coal dealer is also the oil agent (as the base game's Andrews Coal & Oil); its bulk plant at the
# coal spot, set back behind the coal bins and office (the only room clear of Main Street and the main), piped to the car.
s_oil = 215.0; p, u, r = HT.frame(s_oil); yaw_o = brg(*(-away(s_oil)))    # behind the coal dealer's yard, piped from a riser at the track
put(WS + 'oilplant', p + away(s_oil) * 17.0, yaw_o, 'Myton oil bulk plant', y=rail(p) - 0.6, own=[HT.name], clear=1.5)
for i, s_ in enumerate((231.0, 238.0)):
    p, u, r = HT.frame(s_)
    put(A_ + 'lumber-planks', p + away(s_) * 4.2, brg(*u), f'Lumber stack {i + 1}', own=[HT.name], clear=2.4, group='lumber')
p, u, r = HT.frame(241.0)
put(N_ + 'wp-y-carcross-maintenance-shed', p + away(241.0) * 10.5, (brg(*away(241.0)) + 90.0) % 360, 'Lumber shed', own=[HT.name], group='lumber')

# ---- industry spur: flour mill and elevator, stock pens -----------------------------------------------------------
SP = Line('Industry spur and yard lead (flour mill, stockyard)')
EV = Line('Elevator track (flour mill and elevator)')   # the mill's own track, south of the spur (2026-12-13)
s_mill = 84.0                                    # spout (local z -17) at 101 in the grain span, dock (z 7..22) at 62-77
p, u, r = EV.frame(s_mill)
yaw_m = (brg(*u) + 180.0) % 360                  # local +z toward decreasing s; local +x (the buildings) to the right of -u
put(WS + 'flourmill', p, yaw_m, 'Myton Flour Mill & Elevator', y=rail(p), own=[EV.name, SP.name], clear=1.5)
mill_side = rot(1.0, 0.0, yaw_m)                 # where the buildings stand (should be south, toward Mill Street)
s_sy = SP.proj(np.array([FEAT['Stockyard']['x'], FEAT['Stockyard']['z']]))
p, u, r = SP.frame(s_sy)
# RTM's pens have a loading ramp at each end of their long axis (local x = +-20.19, at z 0): one ramp's end goes to
# the spur, 1.7 m off its centre (a car's side is ~1.35 m out), the pens running away from it toward Mill Street
# (author, 2026-12-13: they were turned 90 degrees, the ramps nowhere near the track)
to_track = -mill_side / np.linalg.norm(mill_side)
yaw_s = (brg(*to_track) - 90.0) % 360            # local +x toward the track
put(N_ + 'stockyard-2', p - to_track * (20.19 + 1.7), yaw_s, 'Stock pens', own=[SP.name], clear=1.6)

# ---- engine terminal and shops -----------------------------------------------------------------------------------
TT = plan['turntables'][0]; TC = np.array([TT['x'], TT['z']])
st2 = Line('Roundhouse stall 2'); b_mid = brg(*(st2.P[-1] - TC))
put(WS + 'roundhouse-3', TC, (b_mid + 180.0) % 360, 'Roundhouse', y=rail(st2.at(10.0)[0]),
    own=['Roundhouse stall 1', 'Roundhouse stall 2', 'Roundhouse stall 3'])
def poly_of(ident, o, yaw):
    c = CATALOG[ident]; lo, hi = c['min'], c['max']
    return np.array([rot(x_, z_, yaw) for x_, z_ in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]) + o
def gap_to(poly, names):
    E = np.vstack([poly[i] + (poly[(i + 1) % 4] - poly[i]) * np.linspace(0, 1, 60)[:, None] for i in range(4)])
    return min(float(np.min(np.linalg.norm(E[:, None, :] - TR[n][None, :, :], axis=2))) if len(TR[n]) > 400 else
               float(cKDTree(np.vstack([TR[n][i] + (TR[n][i + 1] - TR[n][i]) * np.linspace(0, 1, 40)[:, None] for i in range(len(TR[n]) - 1)])).query(E)[0].min())
               for n in names)
# back shop: 32 m, its track off-centre at local x +2 (the machine bay on the side away from the ladder); the door as
# far back along the track as the shop ladder and car shop track 1 allow (2 m clear), the track's end inside
BS = Line('Back shop track'); TX_BS = 2.0
for s_d in np.arange(BS.L - 32.5, BS.L - 24.0, 0.5):
    p, u, r = BS.frame(s_d); yaw_b = (brg(*u) + 180.0) % 360; o_b = p - rot(TX_BS, 0.0, yaw_b)
    if gap_to(poly_of(WS + 'backshop-1', o_b, yaw_b), ['Shop ladder', 'Car shop track 1']) >= 2.0: break
put(WS + 'backshop-1', o_b, yaw_b, 'Back shop', y=rail(p), own=[BS.name])
BS_DOOR = s_d
# car shop: 40 m over both tracks; the door as far back as the ladder and MoW track 1 allow, track 2's end inside
C1, C2 = Line('Car shop track 1'), Line('Car shop track 2')
e2, u2, r2 = C2.frame(C2.L)
q1 = C1.P[-1]; lat = (q1 - e2) @ r2                                   # track 1's side and spacing
yaw_c = (brg(*u2) + 180.0) % 360
for dd in np.arange(39.5, 28.0, -0.5):
    door = e2 - u2 * dd + r2 * (lat / 2)
    if gap_to(poly_of(WS + 'carshop-2', door, yaw_c), ['Shop ladder', 'MoW track 1 (about 5 cars)', 'Back shop track']) >= 2.0: break
put(WS + 'carshop-2', door, yaw_c, 'Car shop', y=rail(e2 - u2 * dd), own=[C1.name, C2.name])
CS_DD = dd
CAR_SPACING = abs(lat)
# sand house: beside the service track south of the coaling tower, on the side the coaling tower uses
SV = Line('Engine service track (inbound: ash pit, coal, water, sand)')
# from the plan, not the builtin (service_to_map.py places it after the yard moves): metre 55, the side the plan's
# 'Coal, water, sand' feature is on
coal = np.array([FEAT['Coal, water, sand']['x'], FEAT['Coal, water, sand']['z']])
s_c = 55.0; pc, uc, rc_ = SV.frame(s_c); cs = 1.0 if (coal - pc) @ rc_ > 0 else -1.0
p, u, r = SV.frame(s_c - 13.0)
put(N_ + 'wp-y-carcross-shed', p + r * cs * 4.2, (brg(*(-r * cs)) - 90.0) % 360, 'Sand house', own=[SV.name], clear=2.2)
# MoW: tool house beside MoW track 2's far end, on its outer side
M2 = Line('MoW track 2 (about 5 cars)'); M1 = Line('MoW track 1 (about 5 cars)')
p, u, r = M2.frame(M2.L - 14.0)
out = r if (p - M1.at(M1.L - 14.0)[0]) @ r > 0 else -r
put(N_ + 'wp-y-carcross-maintenance-shed', p + out * 5.6, (brg(*(-out)) - 90.0) % 360, 'MoW tool house', own=[M2.name])

# ---- the shop yard: along Shop Road's east side, between it and the shop ladder (town/town.py: Shop Road) -------
town = json.load(open(os.path.join(HERE, 'town', 'town.json')))
RA, RB = (np.array(q_, float) for q_ in town['streets']['shoprd']['points'][:2])
ur = (RB - RA) / np.linalg.norm(RB - RA); east = np.array([-ur[1], ur[0]])   # left of the road heading south: east
if east[0] < 0: east = -east
def by_road(z, back=1.0): return RA + ur * (z - RA[1]) / ur[1] + east * (4.0 + back)
for ident, z, lab in (('rr/junction-section-house', -548.0, "Master mechanic's office"),
                      (N_ + 'wp-y-carcross-maintenance-shed', -578.0, 'Shop storehouse'),
                      ('rr/utility-shed', -603.0, 'Oil house')):
    q = S.facing(ident, by_road(z), -east, label=lab, folder='Myton buildings', clear=-1.0)
    q['own'] = set(); q['want'] = 2.0
for i, z in enumerate((-500.0, -509.0)):
    put(A_ + 'lumber-planks', by_road(z, 2.6), brg(*ur), f'Car shop lumber {i + 1}', clear=2.0, group='shoplumber')
# a lane off Shop Road across the shop lead to the coal, water and sand (level crossing)
LZ = -650.0
S.street('lane', 'Coal Lane', [RA + ur * (LZ - RA[1]) / ur[1], np.array([-294.0, LZ + 3.0])], 6.0, folder='Myton buildings')
# shop grounds: Built land cover (cinders and dirt, no grass) from Shop Road to 5 m short of the yard, the length of
# the terminal (author, 2026-12-13: less grass around the site)
def grounds(x, z):
    if not (-745.0 < z < -405.0): return False
    if x < RA[0] + ur[0] * (z - RA[1]) / ur[1] + 4.5: return False         # west of Shop Road's east edge
    off_ = (np.array([x, z]) - O) @ RT
    return off_ < -27.5                                                    # yard 4 is 22.5 m west of the main
n_dirt = S.fill((-360.0, -748.0, -200.0, -400.0), grounds, cell=4.0, biome=80, label='Shop grounds', folder='Myton buildings')

# ---- the railroad hotel (2026-12-21): where the Railroad Hotel mod's passengers stay overnight and through trains
# stop for a meal. Our own ws-railroad-hotel, on the depot park south of the depot, in line with it: its veranda faces
# the station track (front wall 12.5 m west of the main, the steps 4.2 m from the station track's centre), the street
# door to Front Street behind, the kitchen wing toward 100 South. Last in the list, so the other buildings keep their
# keys (the station agent is keyed off the depot's). Town.py's park poplars along Front Street stand behind it.
S_HOT, OFF_HOT = -94.5, -12.5                    # main block s -106.5..-82.5 (the depot ends at -78.5), wing to -114
put(WS + 'railroad-hotel', O + S_HOT * U + OFF_HOT * RT, (brg(*RT) - 90.0) % 360, 'Railroad hotel', clear=2.5)

# ---- checks -----------------------------------------------------------------------------------------------------
probs = S.check()                               # props clear of each other and of creeks; y set where None
# track clearance against plan.json's polylines, each building's own tracks excepted
TP, TN = [], []
for nm, P in TR.items():
    for i in range(len(P) - 1):
        n = max(2, int(np.linalg.norm(P[i + 1] - P[i]) / 0.5) + 1)
        for t in np.linspace(0, 1, n): TP.append(P[i] + t * (P[i + 1] - P[i])); TN.append(nm)
TP = np.array(TP); TN = np.array(TN); TK = cKDTree(TP)
def edge_pts(poly, step=0.5):
    out = []
    for i in range(4):
        a_, b_ = poly[i], poly[(i + 1) % 4]; n = max(2, int(np.hypot(*(b_ - a_)) / step) + 1)
        out.append(a_ + (b_ - a_) * np.linspace(0, 1, n)[:, None])
    return np.vstack(out)
def wedge(q):
    c_ = np.array([q['x'], q['z']]); out = []
    for ang in np.linspace(-30, 30, 25): out.append(c_ + 41.6 * unit(q['yaw'] + 180.0 + ang))
    for r_ in np.linspace(41.6, 18.3, 12): out += [c_ + r_ * unit(q['yaw'] + 150.0), c_ + r_ * unit(q['yaw'] + 210.0)]
    for ang in np.linspace(-30, 30, 13): out.append(c_ + 18.3 * unit(q['yaw'] + 180.0 + ang))
    return np.array(out)
for q in S.props:
    E = wedge(q) if q['id'].endswith('roundhouse-3') else edge_pts(q['poly'])
    for nm in set(TN):
        if nm in q['own']: continue
        m = TN == nm
        d = cKDTree(TP[m]).query(E)[0].min()
        if d < q['want']: probs.append(f"{q['label']}: {d:.1f} m from {nm} (wants {q['want']})")
    for nm in q['own']:                          # own track: report the gap, for the record
        m = TN == nm; q.setdefault('gaps', {})[nm] = round(float(cKDTree(TP[m]).query(E)[0].min()), 2)
# the town: streets and props (town/town.json)
SPs = []
for k, st in town['streets'].items():
    P = np.array(st['points'])
    for i in range(len(P) - 1):
        n = max(2, int(np.linalg.norm(P[i + 1] - P[i])) + 1)
        for t in np.linspace(0, 1, n): SPs.append((*(P[i] + t * (P[i + 1] - P[i])), st['width'] / 2, st['name']))
SPa = np.array([s_[:3] for s_ in SPs], float); SPn = [s_[3] for s_ in SPs]; SK = cKDTree(SPa[:, :2])
def sat(p1, p2, tol=0.05):
    for poly in (p1, p2):
        for i in range(2):
            e = poly[(i + 1) % 4] - poly[i]; ax_ = np.array([-e[1], e[0]]) / np.hypot(*e)
            x1, x2 = p1 @ ax_, p2 @ ax_
            if x1.max() - tol <= x2.min() or x2.max() - tol <= x1.min(): return False
    return True
TPROPS = []
for t in town['props']:
    c = CATALOG[t['id']]; lo, hi = c['min'], c['max']
    TPROPS.append((t['label'] or t['id'], np.array([rot(x_, z_, t['yaw']) for x_, z_ in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]) + [t['x'], t['z']]))
for q in S.props:
    E = edge_pts(q['poly']); d, j = SK.query(E); gap = d - SPa[j, 2]
    if gap.min() < 1.0: probs.append(f"{q['label']}: {gap.min():.1f} m from {SPn[j[np.argmin(gap)]]}")
    for nm, poly in TPROPS:
        if np.linalg.norm(poly.mean(0) - [q['x'], q['z']]) < 90 and sat(q['poly'], poly):
            probs.append(f"{q['label']} overlaps the town's {nm}")
for k in ('uw-svc-myton-coal', 'uw-svc-myton-water'):
    b = np.array(S.M['objects'][k]['position'])[[0, 2]]
    for q in S.props:
        if np.min(np.linalg.norm(edge_pts(q['poly']) - b, axis=1)) < 6.0 : probs.append(f"{q['label']}: within 6 m of {k}")

print(f'mill buildings toward bearing {brg(*mill_side):.0f} (Mill Street is ~200); car shop tracks {CAR_SPACING:.2f} m apart; back shop door at {BS_DOOR:.1f} of {BS.L:.1f} m; car shop door {CS_DD:.1f} m short of track 2 end')
for q in S.props:
    print(f"  {q['label']:40s} ({q['x']:7.1f}, {q['z']:7.1f}) yaw {q['yaw']:5.1f} y {q['y']:.2f} relief {q.get('relief', 0):.1f}"
          + (f"  own-track gaps {q['gaps']}" if q.get('gaps') else ''))
for n in S.notes: print('  note:', n)
print(f'{n_dirt} shop-ground rectangles'); print(f'{len(probs)} problems' + ''.join('\n  ' + p_ for p_ in probs))

# ---- draw ------------------------------------------------------------------------------------------------------
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
def draw(xl, zl, fn, fs):
    fig, ax = plt.subplots(figsize=(14, 14 * (zl[1] - zl[0]) / (xl[1] - xl[0]) + 1))
    for k, st in town['streets'].items():
        P = np.array(st['points']); ax.plot(P[:, 0], P[:, 1], '-', color='#e3d2ad', lw=3, zorder=1)
    for nm, P in TR.items(): ax.plot(P[:, 0], P[:, 1], '-', color='#333', lw=0.8, zorder=2)
    for nm, poly in TPROPS: ax.add_patch(Polygon(poly, closed=True, fc='#bbb', ec='#888', lw=0.3, zorder=3))
    for q in S.props:
        col = '#c0392b' if q['id'].startswith('dibujaron') else '#2e86c1' if q['id'].startswith('rtm') else '#27ae60'
        ax.add_patch(Polygon(q['poly'], closed=True, fc=col, ec='k', lw=0.4, alpha=0.8, zorder=4))
        ax.text(q['x'], q['z'], q['label'], fontsize=fs, zorder=6, clip_on=True)
    ax.set_xlim(*xl); ax.set_ylim(*zl); ax.set_aspect('equal'); ax.grid(alpha=0.25)
    ax.set_title("Myton's railroad buildings (red: Western Structures, blue: RTM, green: base game); grey: the town's props; "
                 'tan: streets', fontsize=9)
    fig.savefig(os.path.join(HERE, fn), dpi=100, bbox_inches='tight'); plt.close(fig)
draw((-480, 120), (-300, 140), 'scenery-town.jpg', 7)
draw((-440, -240), (-720, -380), 'scenery-shops.jpg', 7)

if a.write:
    if probs: sys.exit('not written: fix the problems first')
    mp, n = S.write('Myton buildings'); print(f'{mp}: wrote {n} objects')
