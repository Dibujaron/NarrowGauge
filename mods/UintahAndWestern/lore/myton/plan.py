"""Myton track plan on the in-game terrain.
usage (from the mod folder): python lore/myton/plan.py
Writes lore/myton/plan.json (track polylines) and plan-overview.jpg / plan-yard.jpg."""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, turnout_to_offset, ladder_track, connect, yard_tracks, ladder
# Branch starts, pinned: the branch routes (lore/terrain-survey/branches/) begin exactly here, on these bearings
# (compass; the survey gives them as math angles 148, 54, 95). The leads end on them whatever the yard does.
PIN_RIVER, PIN_VERNAL, PIN_MTNHOME = (-2668.2, -323.0, 302.0), (1280.2, 2985.4, 36.0), (-2933.4, 2332.8, 355.0)

# the located main line (n3t, final 2026-12-10), densified to 5 m; it ends at the Myton end node (11.0, 4.4)
appr = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'reloc', 'n3t.json')))
_x, _z = np.array(appr['x']), np.array(appr['z']); _s = np.r_[0, np.cumsum(np.hypot(np.diff(_x), np.diff(_z)))]
_q = np.arange(0, _s[-1], 5.0); _q[-1:] = _s[-1]; _q = np.unique(np.r_[_q, _s[-1]])
AX, AZ = np.interp(_q, _s, _x), np.interp(_q, _s, _z)
# The main line (terrain session) stops at the yard limit, km 133.55, on n3t's straight into Myton; from its end node on,
# everything is the yard's (agreed 2026-12-10). The end node's yaw is the straight's bearing.
END_NODE, B_MAIN = (-721.105, -1943.293), 20.602
i = int(np.argmin(np.hypot(AX - END_NODE[0], AZ - END_NODE[1])))
tracks, features = [], []
def T(p): tracks.append(p); return p

# ---- main line --------------------------------------------------------------------------------
south = Path(float(AX[0]), float(AZ[0]), 0, "Main line (from Wellington)", 'main')
south.pts = [(float(x), float(z)) for x, z in zip(AX[AZ >= -2600][:], AZ[AZ >= -2600][:])][:]  # approach inside the map
south.pts = [p for p in south.pts if p[1] <= END_NODE[1]] + [END_NODE]
T(south)
M = T(Path(*END_NODE, B_MAIN, 'Main line', 'main'))
sO = -END_NODE[0] * math.sin(math.radians(B_MAIN)) - END_NODE[1] * math.cos(math.radians(B_MAIN))   # the map origin's chainage on M
M.straight(sO + 120).mark('North yard limit').curve(300, -32)
# find where this heading meets the river, and put the Bridge across it
river = np.array([p['position'] for p in json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))['objects']['duchesne-river']['params']['points'].values()])
probe = Path(*M.end, M.b).straight(800, step=2).array()
dmin = np.min(np.hypot(probe[:, None, 0] - river[None, :, 0], probe[:, None, 1] - river[None, :, 2]), axis=1)
d_cross = float(np.argmin(dmin) * 2)
M.straight(d_cross - 55).mark('Bridge S').straight(110).mark('Bridge N').straight(200)
# North of the Bridge there is one line: the Vernal Subdivision, north-northeast to Roosevelt, then east to Fort Duchesne
# and Vernal (author, 2026-12-07; the Roosevelt-Whiterocks branch and the old North Junction are gone).
V = T(Path(*M.end, M.b, 'Vernal Subdivision (to Roosevelt, Fort Duchesne, Vernal)', 'main'))
connect(V, *PIN_VERNAL, 320)
# Mountain Home Branch: leaves the Vernal Subdivision a few hundred metres past the Bridge at Lake Fork Jct, then swings
# west-northwest to the Lake Fork River, which it follows up to Upalco and Mountain Home. Plain junction, no wye:
# its trains run into Myton (author, 2026-12-07).
TB = T(Path(*point_on(V, 320), name='Mountain Home Branch (up the Lake Fork: Upalco, Altamont, Mountain Home, Moon Lake)', kind='branch'))
connect(TB, *PIN_MTNHOME, 350)          # off the Vernal line's straight straight onto its broad curve (author, 2026-12-10)
features.append(('Lake Fork Jct', *point_on(V, 320), 0, 0))

# ---- yard (west of the main) -------------------------------------------------------------------
s_south, s_north = sO - 970, sO - 380          # 4 tracks of ~250 m (author, 2026-12-10: was 6 of ~600, 'pretty huge')
# The passing / arrival-departure track follows the main 4.5 m to the west, from the north end of the yard south past
# both wye legs, so trains can turn on the wye without standing on the main (author, 2026-12-09). Its south end is
# placed after the wye is solved, below; MM is the main as one path (south approach + M) for chainage.
MM, sS = M, 0.0                                           # chainage on the yard's main (from the end node)
def parallel(path, s0, s1, off, taper=60, name='', kind='pass'):
    """Track beside `path` from s0 to s1 at `off` m (positive = right), easing on and off over `taper` m."""
    P = path.pts; c = [0.0]
    for a, b in zip(P, P[1:]): c.append(c[-1] + math.dist(a, b))
    out = []
    for s in np.arange(s0, s1 + 0.1, 2.5):
        x, z, b = point_on(path, s); r = math.radians(b)
        t = min(1.0, (s - s0) / taper, (s1 - s) / taper); t = t * t * (3 - 2 * t)
        out.append((x + off * t * math.cos(r), z - off * t * math.sin(r)))
    q = Path(*out[0], 0, name, kind); q.pts = out; return q
def chain_of(path, x, z):
    P = np.array(path.pts); k = int(np.argmin(np.hypot(P[:, 0] - x, P[:, 1] - z)))
    return sum(math.dist(a, b) for a, b in zip(path.pts[:k], path.pts[1:k + 1]))
J1 = sO - 1040                                            # River Jct, where the River Branch leaves the A-D track
# A-D track: double-ended off the main, 4.5 m west, from below River Jct to the north end of the yard.
AD = T(ladder_track(M, sS + J1 - 110, sS + s_north, -4.5, R=150, frog=9.5, name='Passing track / arrival-departure', kind='pass'))
def ad_s(s_main): return chain_of(AD, *point_on(MM, sS + s_main)[:2])
# The yard: six tracks off the A-D track on No. 6 ladders at both ends (one lead each, a switch every ~27 m).
YW, YE, YT = yard_tracks(AD, ad_s(s_south + 30), ad_s(s_north - 90), [-4.5 * (k + 1) for k in range(4)], R=120, frog=9.5,
                         names=[f'Yard {k+1}' for k in range(4)])
YW.name, YE.name = 'Yard ladder (south)', 'Yard ladder (north)'
for p_ in (YW, YE, *YT): T(p_)

# ---- town end: the town lies west of the main around the depot; industries face it across the tracks ----
def beside(path, s, off):
    x, z, b = point_on(path, s); r = math.radians(b)
    return x + off * math.cos(r), z - off * math.sin(r), b
# industry spur off the yard lead, curving west along the south edge of town: flour mill, then the stockyard at the far end
# The industry spur is also the yard lead: it leaves the A-D track just past the north yard ladder (author, 2026-12-11:
# the separate yard lead off the main ran out at a diagonal into town; was N-yd-my-c526-0329)
_s = AD.length() - 53
IS = T(Path(*point_on(AD, _s)[:2], point_on(AD, _s)[2], 'Industry spur and yard lead (flour mill, stockyard)', 'spur'))
IS.to_bearing(B_MAIN - 90, 110).straight(260)
features.append(('Flour mill and elevator', *beside(IS, IS.length() - 150, -20), 45, 22))   # west of 100 West's line (town, 2026-12-11)
features.append(('Stockyard', *beside(IS, IS.length() - 40, -24), 70, 30))
u = (math.sin(math.radians(B_MAIN)), math.cos(math.radians(B_MAIN)))
s_edge = M.pts[0][0] * 0 + max((p[0] - M.pts[0][0]) * u[0] + (p[1] - M.pts[0][1]) * u[1] for p in IS.pts[-60:]) + 25  # town starts north of the spur
s_top = sO + 160
features.append(('Town of Myton', *beside(M, (s_edge + s_top) / 2, -190), s_top - s_edge, 320))
T(ladder_track(M, sO - 200, sO - 20, -5, name='Station track (passenger train)', kind='pass'))
x, z, b = beside(M, sO - 62, -14.5); features.append(('Depot', x, z, b, 32, 11))   # the town's reserved HQ depot site (town/town.py)
# east side, south to north: stock pens (edge of town, downwind), flour mill, house track, lumber and coal
T(ladder_track(M, sO - 165, sO + 110, 8, name='House track (freight house, team track, lumber and coal; double-ended)', kind='spur'))
features.append(('Lumber and coal', *beside(M, sO + 84, 22), 60, 20))   # north of Main Street (town, 2026-12-11)
x, z, b = beside(M, sO - 122, 17.5); features.append(('Freight house', x, z, b, 45, 12))   # on the house track (it starts at sO - 168)
x, z, b = beside(M, sO - 60, 16); features.append(('Team track', x, z, b, 55, 6))

# ---- A-D track, River Jct wye ------------------------------------------------------------------
# The passing / arrival-departure track is double-ended, from just south of River Jct to the north end of the yard, 4.5 m
# west of the main, with a pair of crossovers to the main in the middle (author, 2026-12-09). The River Branch leaves the
# A-D track, so trains between the wye and the yard never use the main.
s_mid = (J1 + s_north) / 2
T(turnout_to_offset(M, s_mid - 60, -4.5, 0, R=150, name='Crossover 1 (main to A-D, mid-yard)', kind='pass'))
T(turnout_to_offset(M, s_mid + 60, -4.5, 0, R=150, name='Crossover 2 (main to A-D, mid-yard)', kind='pass', reverse=True))
features.append(('Crossovers', *point_on(M, s_mid), 0, 0))
# The branch curves away right at its switch on the A-D track: no S-bend onto a parallel 6 m out first (author,
# 2026-12-11: the diagonal S-yd-my-eae5-0289 between the switch and the start of the big curve)
_x, _z, _b = point_on(AD, ad_s(J1))
D = T(Path(_x, _z, (_b + 180) % 360, 'Tabiona Branch (to Bridgeland, Theodore, Tabiona, Hanna)', 'branch'))
B_RIVER, s_curve_end = connect(D, *PIN_RIVER, 180)   # the branch tangent's bearing (302 +- a hair)
# The Wellington leg, from the main south of River Jct onto the branch tangent, lets a train from the branch head for
# Wellington; with the tail, the wye is Myton's turning facility (author, 2026-12-09). Solve for where the leg must leave
# the main so it lands on the branch with an 8-degree turnout. It joins the main on the climb out of town (3%).
dx, dz = point_on(D, s_curve_end)[:2]; ub = (math.sin(math.radians(B_RIVER)), math.cos(math.radians(B_RIVER)))
def leg_from(s, R=150, frog=8):
    x, z, b = point_on(MM, s); turn = (B_RIVER - b) % 360 - 360        # a left turn from the main's bearing to the branch's
    return Path(x, z, b, 'River Jct wye, Wellington leg', 'branch').curve(R, turn + frog)
# The leg's curve runs right into the branch at the frog angle: no short straight between the end of the sweep and
# the switch (author, 2026-12-11: "the big sweep should just intersect the other leg", not join it "in a sad little
# diagonal"). The main is straight here, so the curve keeps its shape as s moves: find where its end lands on the
# branch tangent, 30 m or more past the branch's curve. At R 150 it lands on the branch's curve; the smallest radius
# that reaches the tangent (~R 280) is taken.
best = None
for R_leg in np.arange(150.0, 500.0, 5.0):
    for s_ in np.arange(max(30.0, sS + J1 - 900), sS + J1 - 50, 0.25):
        p_ = leg_from(s_, R=R_leg); x, z = p_.end
        off = abs((x - dx) * ub[1] - (z - dz) * ub[0]); al = (x - dx) * ub[0] + (z - dz) * ub[1]
        if al > 30 and off < 0.3 and (best is None or off < best[2]): best = (s_, al, off)
    if best: break
s_leg, al_J2, off = best
W = T(leg_from(s_leg, R=R_leg))
print(f'Wellington leg: R {R_leg:.0f}, lands on the branch {al_J2:.0f} m past its curve ({off:.2f} m off)')
s_J2 = s_curve_end + al_J2
features.append(('River Jct', *point_on(AD, ad_s(J1)), 0, 0))
features.append(('River Jct wye: Wellington leg', *point_on(MM, s_leg), 0, 0))
# Tail track: a long stub beside the branch just past the wye, so a whole passenger train can be turned without
# standing on the branch (author, 2026-12-09). Turning a train: off the A-D track onto the branch leg, into the tail,
# back down the Wellington leg onto the main, then north on the main into the A-D track.
TAIL = T(turnout_to_offset(D, s_J2 + 25, 5, 320, R=150, frog=8, name='River Jct wye tail (320 m: turns a whole train)', kind='spur'))
features.append(('Wye tail', *TAIL.end, 0, 0, 0))

# ---- engine terminal and shops: one compact group by the wye ----------------------------------------
# Modelled on small narrow-gauge terminals like the EBT at Rockhill Furnace and the D&RGW at Chama: the engine facilities
# and shops sit together off one lead at the yard throat, not strung along a long track. Here the throat is the south
# end, next to the wye. The engine lead leaves the A-D track just north of River Jct and swings out to run 38 m west of it
# (author, 2026-12-13: was 90 m, an empty wedge from the yard). Off it: the inbound service track (ash pit, coal, water, sand) and the ready track, both into a 24 m
# turntable with a 3-stall roundhouse (author, 2026-12-09); west of them, a short ladder to the back shop and car shop.
EL = T(turnout_to_offset(AD, ad_s(J1) + 40, -38, 100, R=100, frog=30, name='Engine lead (off the A-D track at River Jct)', kind='engine'))
(x0e, z0e), be = EL.end, EL.b          # EL.b, not point_on: the last chord of a curve is off by half a step
# The service track runs straight at the turntable's centre and ends on its rim: in the game a turntable's tracks are
# radial, each ending on one of its stop nodes. The ready track is a double-ended track beside it (outbound engines
# wait there), so both feed the one approach. 24 m table, 36 stops (10 deg); stalls 30 and 10 deg left, 10 deg right
# of straight through (author, 2026-12-09: 24 m, 3 stalls).
# The game has one turntable model, built for a 15 m pit radius (Track.Turntable.ModelRadius; any other radius
# "will not line up with the pit rim"): at 12 m the stall tracks ran 3 m into the pit (author, 2026-12-11). So a
# 30 m table, centred where the 24 m one was: the service track 3 m shorter, the stalls 3 m shorter from the rim.
L_SVC, tt_r, TT_STOPS = 142.0 - 15.0, 15.0, 36
svc = T(Path(x0e, z0e, be, 'Engine service track (inbound: ash pit, coal, water, sand)', 'engine')); svc.straight(L_SVC)
features.append(('Ash pit', *beside(svc, 25, 0)[:2], 0, 0, 0))
features.append(('Coal, water, sand', *beside(svc, 55, -7)[:2], 0, 0, 0))   # west side: the ready track is east
# ready track: as long as the service track allows (author, 2026-12-11: 25-105 left one engine's room between its
# switches), from just past the shop lead's switch to just short of the table
rdy = T(ladder_track(svc, 20, L_SVC - 5, 6, R=60, frog=15, name='Ready track (outbound)', kind='engine'))   # east side: the shop lead is west
xt, zt = svc.end[0] + tt_r * math.sin(math.radians(be)), svc.end[1] + tt_r * math.cos(math.radians(be))
features.append(('Turntable (30 m)', xt, zt, 0, 2 * tt_r, 2 * tt_r))
# the game's stop i is at bearing yaw + i * 360 / stops; yaw = be, so straight through is stop 0, the approach stop 18
turntables = [dict(name='Myton turntable', x=xt, z=zt, yaw=be % 360, radius=tt_r, subdivisions=TT_STOPS, default=TT_STOPS // 2)]
for k, ang in enumerate((-30, -10, 10)):
    a = math.radians(be + ang)
    T(Path(xt + tt_r * math.sin(a), zt + tt_r * math.cos(a), be + ang, f'Roundhouse stall {k+1}', 'engine').straight(40 - tt_r))
features.append(('Roundhouse (3 stalls)', xt + 30 * math.sin(math.radians(be - 10)), zt + 30 * math.cos(math.radians(be - 10)), be, 30, 14))
# shop ladder: off the service track just past the engine lead, out to the west, then stubs into the buildings
SL = T(turnout_to_offset(svc, 3, -40, 12, R=60, frog=25, name='Shop lead', kind='engine'))
BS = T(Path(*SL.end, SL.b, 'Back shop track', 'engine').straight(70))
features.append(('Back shop', *beside(Path(*SL.end, SL.b).straight(70), 45, 0)[:2], SL.b, 40, 12))
# car shop and maintenance-of-way tracks: a small ladder off the back shop track (frog 15 deg, R 60), switches ~20 m apart;
# two car shop tracks, then two MoW stubs of about 5 cars each at the west end (author, 2026-12-09)
SLL, SLT = ladder(BS, 4, [-9, -14, -20, -25], R=60, frog=15)
SLL.name = 'Shop ladder'; T(SLL)
for p_, nm, L in zip(SLT, ['Car shop track 1', 'Car shop track 2', 'MoW track 1 (about 5 cars)', 'MoW track 2 (about 5 cars)'], (55, 55, 60, 60)):
    p_.name, p_.kind = nm, ('engine' if 'Car' in nm else 'spur'); p_.straight(L); T(p_)
cs = [t for t in tracks if t.name == 'Car shop track 2'][0]
features.append(('Car shop (2 tracks)', *beside(cs, cs.length() - 28, 2.5)[:2], SL.b, 50, 14))
mw = [t for t in tracks if t.name.startswith('MoW track 2')][0]
features.append(('MoW tracks (2 x 5 cars)', *mw.end, 0, 0, 0))

# Elevator track (author, 2026-12-13: the mill on the spur blocked the stockyard beyond it): 4.5 m south of the spur
# (the mill's side) through the mill section, so cars at the mill stand clear of the spur and the stock pens past it.
# Single-ended, its switch facing the yard (author, 2026-12-13: switches are expensive and the rear one would never be
# used). Last in the plan so the ids of everything before it stay put (the spur's own split aside).
_ev = turnout_to_offset(IS, 195.0, -4.5, 0, R=120, frog=9.5)
T(turnout_to_offset(IS, 195.0, -4.5, 368.0 - 195.0 - _ev.length(), R=120, frog=9.5, name='Elevator track (flour mill and elevator)', kind='spur'))

# Coal track (author, 2026-12-17: "Myton needs a spur behind the coaling tower where the coal hoppers unload"; they
# unloaded on the service track itself, in the engines' way): single-ended, off the shop lead's diagonal (east side),
# turning back parallel to the service track 11 m west of it, behind the tower (west of the service track, its chute over
# it). As Dutch's and Vernal's coal tracks (10 m off). The branch point: where the shop lead is 11 - R(1 - cos 25) off the
# service track, so the one curve back lands at 11 m. Hoppers stand on it from about service-track metre 50 to its end at 68.
_R_CT, _OFF_CT = 50.0, 11.0
_sl_d = 25.4 + (_OFF_CT - _R_CT * (1 - math.cos(math.radians(25))) - 60.0 * (1 - math.cos(math.radians(25)))) / math.sin(math.radians(25))
_cx, _cz, _cb = point_on(SL, _sl_d)
T(Path(_cx, _cz, _cb, 'Coal track (hoppers unload behind the coaling tower)', 'spur').curve(_R_CT, 25).straight(29.0))   # ends ~79 m, short of the water tower (85): tank cars unload at 66-78, behind the
# diesel stand (72), past the coal hoppers (author, 2026-12-29; it ended at ~68 m)

# Playthrough 2 (author, 2026-12-21, item 12: "some shorter tracks at wellington and myton would be nice. for runarounds.
# Also random storage tracks are handy"). East of the main, where nothing stood between the wye and the house track:
# a short run-around (150 m switch to switch: an engine and six or seven cars), and past it a single-ended storage track
# (switch at its south end, the yard's side; the dock tracks' R 100 turnout at Wellington), ending well short of the
# house track's switch (sO - 165). Last in the plan, so every id before them stays put.
T(ladder_track(M, sO - 610, sO - 460, 4.5, R=150, frog=9.5, name='Short run-around (east of the main; double-ended)', kind='pass'))
_st = turnout_to_offset(M, sO - 430, 4.5, 0, R=100, frog=12)
T(turnout_to_offset(M, sO - 430, 4.5, 170.0 - _st.length(), R=100, frog=12, name='Storage track (east of the main; single-ended)', kind='spur'))

# Coach tracks (author, 2026-12-21, playthrough 2: "Add two to Myton; ideally we'd be able to repair/stable at least six
# coaches there"). Two single-ended tracks on a small No. 6 ladder off Yard 4 just past the south yard ladder, 4.5 and
# 9 m west of it, between the yard and the engine terminal's ready track (5 m clear of coach track 2's centre), running
# north beside the ready track and stopping well short of the turntable. A train off the main or the A-D track runs
# straight in from the south ladder, beside the shops. Last in the plan, so every id before them stays put (Yard 4's own
# split aside).
Y4 = [t for t in tracks if t.name == 'Yard 4'][0]
_c0 = 25.0                                                # coach ladder's switch on Yard 4 (its straight starts at ~20)
_c_end = chain_of(Y4, *point_on(svc, 105.0)[:2])          # abreast of service track m 105: 37 m short of the table's centre
CL, CS = ladder(Y4, _c0, [-4.5, -9.0], R=120, frog=9.5)
CL.name, CL.kind = 'Coach ladder (off Yard 4)', 'yard'; T(CL)
for k, p_ in enumerate(CS):
    p_.name, p_.kind = f'Coach track {k + 1} (coach layover and repair; single-ended)', 'yard'
    p_.straight(_c_end - chain_of(Y4, *p_.end)); T(p_)
features.append(('Coach tracks', *beside(Y4, _c_end - 30, -7)[:2], 0, 0, 0))

for label, (x, z), b in M.marks: features.append((label, x, z, b, 0, 0))

json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None} for p in tracks],
           'turntables': [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in t_.items()} for t_ in turntables],
           'features': [{'name': f[0], 'x': round(f[1], 1), 'z': round(f[2], 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks)/1000:.1f} km of track; main bearing {B_MAIN:.1f} deg')
