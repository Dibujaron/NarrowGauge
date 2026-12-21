"""Wellington track plan on the in-game terrain.
usage (from the mod folder): python lore/wellington/plan.py
Writes lore/wellington/plan.json (track polylines and features); render.py draws it.

Frame: the Rio Grande runs straight through town at bearing ~109 deg (OSM, osm-site.json). Most of the terminal is laid
out from that tangent: s = metres along it from its west end, off = metres to its right (negative = north, the town side).
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, turnout_to_offset, ladder_track, yard_tracks, ladder, join

tracks, features = [], []
def T(p): tracks.append(p); return p
def F(name, x, z, b=0.0, w=0, l=0): features.append((name, x, z, b, w, l))

# ---- the Rio Grande ------------------------------------------------------------------------------------------------
osm = json.load(open(os.path.join(HERE, 'osm-site.json')))
# Its tangent through town: a least-squares line through the OSM main's nodes between the curve west of town (it ends
# about x -57750) and the curve east of it (x -55169). A is on that line, level with the start of the west curve.
_w = next(np.array(w['points']) for w in osm['ways'] if w['osm_way'] == 195767397)
_t = _w[(_w[:, 0] > -57760) & (_w[:, 0] <= -55169)]
_c = _t.mean(axis=0); _v = np.linalg.svd(_t - _c)[2][0]; _v = _v if _v[0] > 0 else -_v
BRG = math.degrees(math.atan2(*_v))                                         # ~109
U = np.array([math.sin(math.radians(BRG)), math.cos(math.radians(BRG))]); RT = np.array([U[1], -U[0]])
A = _c + U * ((np.array([-58081.0, -72157.0]) - _c) @ U)                    # s = 0 near the old frame's origin
def P(s, off=0.0): return tuple(A + s * U + off * RT)
def so(x, z): d = np.array([x, z]) - A; return float(d @ U), float(d @ RT)
def along(s0, s1, off, name, kind):
    """Straight track parallel to the Rio Grande tangent, from s0 to s1 at offset off."""
    return Path(*P(s0, off), BRG, name, kind).straight(s1 - s0)

# Its main line, as it is today (OSM ways of the UP Green River Subdivision, joined end to end), runs clear through the
# scene with room to extend off it at both ends: someday the Rio Grande may run trains of its own (author, 2026-12-09).
segs = [np.array(w['points']) for w in osm['ways'] if w['kind'] == 'rail' and 'Green River' in w['name']]
rg = segs.pop(0)
while segs:
    for k, q in enumerate(segs):
        if np.hypot(*(q[0] - rg[-1])) < 1: rg = np.vstack([rg, q[1:]]); segs.pop(k); break
        if np.hypot(*(q[-1] - rg[0])) < 1: rg = np.vstack([q[:-1], rg]); segs.pop(k); break
        if np.hypot(*(q[-1] - rg[-1])) < 1: rg = np.vstack([rg, q[::-1][1:]]); segs.pop(k); break
        if np.hypot(*(q[0] - rg[0])) < 1: rg = np.vstack([q[::-1][:-1], rg]); segs.pop(k); break
    else: break
if rg[0, 0] > rg[-1, 0]: rg = rg[::-1]
rg = rg[(rg[:, 0] > -59500) & (rg[:, 0] < -53800)]
# Through the strip, the exact tangent (s 350-2650): the siding and every standard-gauge track come off it, and OSM's
# line wanders up to a metre either side of its own best fit.
_s = (rg - A) @ U
rg = np.vstack([rg[_s < 340], [P(s_) for s_ in np.arange(350, 2651, 5.0)], rg[_s > 2660]])
# ...but no further than the terrain: the trim drops tiles away from our own lines, and the OSM line ran 0.7 km past the
# west edge and 2.3 km past the east one (author, 2026-12-11: "way past the end of the world"). Keep the run whose
# ground within 150 m is all in Terrain.json; past that, it can be extended again with tiles fetched for it.
_d = np.r_[0, np.cumsum(np.hypot(*np.diff(rg, axis=0).T))]; _q = np.arange(0, _d[-1], 5.0)
_rd = np.c_[np.interp(_q, _d, rg[:, 0]), np.interp(_q, _d, rg[:, 1])]
_man = {(t['x'], t['y']) for t in json.load(open(os.path.join(ROOT, 'Terrain', 'Terrain.json')))['tiles']}
_ok = np.array([all((math.floor((x + dx) / 500), math.floor((z + dz) / 500)) in _man for dx in (-150, 0, 150) for dz in (-150, 0, 150)) for x, z in _rd])
_i = np.flatnonzero(_ok); _runs = np.split(_i, np.flatnonzero(np.diff(_i) > 1) + 1); _r = max(_runs, key=len)
_keep = (_d >= _q[_r[0]]) & (_d <= _q[_r[-1]])
rg = np.vstack([_rd[_r[0]], rg[_keep], _rd[_r[-1]]])
rg = rg[np.r_[True, np.hypot(*np.diff(rg, axis=0).T) > 0.5]]
RGM = Path(*rg[0], 0, 'Rio Grande main line (to Price and Salt Lake; to Green River and Grand Junction)', 'sg'); RGM.pts = [tuple(p) for p in rg]
T(RGM)
# The passing siding on the north side, where the real one is (OSM: x -57674 to -55746).
T(ladder_track(along(0, 3100, 0, '', 'sg'), 440, 2490, -5, R=190, frog=8, name='Rio Grande passing siding', kind='sg'))
SID = along(0, 3100, -5, '', 'sg')                                         # the siding, as a path for turnouts

def tangent(R, defl): return R * math.tan(math.radians(abs(defl)) / 2)
def chain(path, x, z):
    p = path.array(); k = int(np.argmin(np.hypot(p[:, 0] - x, p[:, 1] - z)))
    return float(np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))][k])

# ---- the 3 ft main line: as located (terrain-survey/reloc/n3t.json), down the west valley into town ------------------
# The located line is kept down to km 0.325 on its valley straight (n3t km 0.135-1.059), where the main line's end node
# N-ml-34d4-000325 is (agreed with the terrain session, 2026-12-10). Everything below it is the terminal's: the main
# carries on down the same straight, then curves east onto the strip along the Rio Grande, 46.5 m north of it.
old = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'reloc', 'opth5.json')))   # only for the smelter, below
n3t = json.load(open(os.path.join(ROOT, 'lore', 'terrain-survey', 'reloc', 'n3t.json')))
END_NODE, END_Y, B_V = np.array([-57196.028, -72141.091]), 1654.206, 172.728   # N-ml-a537-000326; B_V: bearing toward town
tv = np.array([math.sin(math.radians(B_V)), math.cos(math.radians(B_V))]); PI2 = END_NODE
ox, oz, ok_ = np.array(n3t['x']), np.array(n3t['z']), np.array(n3t['km'])
keep = (ok_ >= 0.325) & (ok_ < 6.5)
NORTH = Path(float(ox[keep][0]), float(oz[keep][0]), 0, 'Main line, as located (n3t; to Soldier Creek and Myton)', 'main')
NORTH.pts = [tuple(END_NODE)] + [(float(a), float(b)) for a, b in zip(ox[keep], oz[keep])][1:]
T(NORTH)
OFF_MAIN, R_THROAT = -46.5, 150.0
t_pi = (OFF_MAIN - so(*PI2)[1]) / (tv @ RT); q = PI2 + t_pi * tv             # PI: the valley tangent meets the strip
s_q = so(*q)[0]; d_th = -((B_V - BRG) % 360)                               # the throat turns left, onto the strip eastward
t_th = tangent(R_THROAT, d_th); s_pt = s_q + t_th
x0 = END_NODE                                                              # the main line's end node
M = Path(*x0, B_V, 'Main line (new end: onto the strip)', 'main')
M.straight(np.hypot(*(q - x0)) - t_th).mark('Throat PC').curve(R_THROAT, d_th)
# East along the strip past the yard and the docks to its end in Ewing's shop.
S_YE, S_EWE = 2050.0, 2432.0                                               # east yard throat; the main's end, in Ewing's shop
# (2026-12-16: 2330 -> 2432, so the 3 ft and standard-gauge tracks run parallel through the whole shop)
# (2026-12-10: 400 m further east than the first sketch: real No. 6 ladders take ~110 m at each end of the yard,
# and the docks are 60 m apart so each stub's turnout clears the next stub)
M.straight(2330.0 - s_pt).straight(S_EWE - 2330.0).mark('Ewing works (bumper)')   # split at the old end (s 2330): its node ids stay
T(M)
MR = along(0, 3100, OFF_MAIN, '', 'main')                                  # the main on the strip, as a frame (eastward)
s_thpc = chain(M, *dict((l, p) for l, p, b in M.marks)['Throat PC'])

# ---- the wye: the west leg off the valley tangent, the base and the tail west along the strip ---------------------------
# Mirror of River Jct: the throat curves left (east) onto the strip, the west leg right (west) onto the same line, and
# the tail runs on west along the Rio Grande, 320 m past the west leg, to turn whole passenger trains (author).
R_LEG = 150.0; d_leg = (BRG + 180 - B_V) % 360                             # a right turn of ~109 deg
def leg_from(d):
    x, z, b = point_on(M, s_thpc - d); return Path(x, z, b, f'Wye west leg (R {R_LEG:.0f} m)', 'branch').curve(R_LEG, d_leg)
lo, hi = 0.0, 600.0
for _ in range(60):                                                        # how far above the throat PC the leg leaves
    d = (lo + hi) / 2
    if so(*leg_from(d).end)[1] < OFF_MAIN: hi = d
    else: lo = d
LEG = T(leg_from(d)); s_wl = so(*LEG.end)[0]
F('Wellington Jct (wye: west leg)', *point_on(M, s_thpc - d)[:2])
L_TAIL = 320.0
BASE = T(along(s_wl - L_TAIL - 20, s_pt, OFF_MAIN, 'Wye base and tail (320 m past the west leg)', 'spur'))
F('Tail end', *P(s_wl - L_TAIL - 20, OFF_MAIN))

# ---- the station, the yard and the transfer row (offsets north of the Rio Grande) ---------------------------------------
#   0 Rio Grande main | -5 RG siding | -10 RG dock tracks | (docks) | -24 3 ft dock tracks | -28.5 dock lead
#   -33, -37.5, -42 yard | -46.5 main | -51 A-D track | -60, -64.5 engine tracks
# The ground falls ~0.9% west to east (1,651 m at s 700, 1,643 m at s 1700): grade the yard flatter, as at Myton.
S_W, S_E = s_pt + 80, S_YE - 10                                            # A-D track's ends, yard throats inside them
def cm(s_): return M.length() - (S_EWE - s_)                               # chainage on M of strip position s
# The engine ladder (punchlist, playthrough 2, item 10, 2026-12-21: the way into the enginehouse was "awkwardly sinuous",
# three reverse curves in a row: off the main onto the A-D track, off that onto the service track, off that onto
# enginehouse track 2). Now one No. 6 lead leaves the main north at the A-D track's old switch, and the A-D track, the
# service track, enginehouse track 2 and the coach track each leave it on their own switch and curve once back parallel,
# as the yard ladder does on the south side. The service track and track 2 end where they did (the enginehouse, the
# coaling tower and the repair spans stand on their straights).
EL_, EST = ladder(M, cm(s_pt + 40), [-4.5, -13.5, -18.0, -22.5], R=120, frog=9.5)
EL_.name, EL_.kind = 'Engine ladder', 'engine'
T(EL_)
ADp = T(join(EST[0], turnout_to_offset(M, cm(S_E), -4.5, 0, R=150, frog=9.5, reverse=True), 'A-D track (double-ended; the run-around)', 'pass'))
# Three yard tracks of ~200 m (author, 2026-12-10: "modest"). The dock lead is the west ladder's outermost track; the
# docks need ~600 m of it, so it runs on east past the yard and returns to the main on its own switch.
L_YARD = 200.0
YW, starts = ladder(M, cm(S_W), [4.5, 9.0, 13.5, 18.0], R=120, frog=9.5)
S_YE_Y = S_W + 110 + L_YARD + 85                                           # the yard's east ladder (3 tracks)
YE, ends = ladder(M, cm(S_YE_Y), [4.5, 9.0, 13.5], R=120, frog=9.5, reverse=True)
YT = [join(starts[k], ends[k], f'Yard {k + 1}') for k in range(3)]
DE = turnout_to_offset(M, cm(S_E - 40), 18.0, 0, R=120, frog=9.5, reverse=True)   # 40 m inside the A-D track's switch
DLp = join(starts[3], DE, 'Dock lead (double-ended)')
YW.name, YE.name = 'Yard ladder (west)', 'Yard ladder (east)'
for p_ in (YW, YE, *YT, DLp): T(p_)
# The docks, west to east: general merchandise, liquids, coal, and livestock at the east end (downwind of town). Each is
# a 3 ft stub off the dock lead and a standard-gauge stub off the Rio Grande siding, with the dock between them.
s0d = S_W + 102                                                            # past the west ladder (2026-12-16: 130 -> 102, so the livestock 3 ft switch clears the dock lead's curve and no switch lands within 10 m of a straight's split node: yard_to_map --max-straight 50)
DOCKS = [('General transfer dock (platform between the gauges)', 90, 9), ('Liquid transfer (pump house; tank cars only)', 50, 6),
         ('Coal transload (standard-gauge hopper pit, conveyor, bin over the 3 ft track)', 110, 7),
         ('Livestock transfer (pens and chutes, both gauges)', 90, 22)]
# Both tracks are straight the whole length of the dock and M_DOCK beyond each end (2026-12-16: the turnouts were 25 m
# out, but their reverse curves take 42 m (3 ft, R 100 No. 12 frog... 12 deg) and 55 m (standard gauge), so each track
# was still curving under one end of its dock). Each turnout's run is measured, and the switch put that far out.
M_DOCK = 5.0
def run_(p): return float((np.array(p.end) - np.array(p.pts[0])) @ U) * (1 if p.b % 360 < 180 else -1)
for name, L, w in DOCKS:
    s0, s1 = s0d, s0d + L; s0d = s1 + 60
    short = name.split(' (')[0]
    r3 = abs(run_(turnout_to_offset(DLp, chain(DLp, *P(s1, -28.5)), 4.5, 0, R=100, frog=12, reverse=True)))
    rs = abs(run_(turnout_to_offset(SID, s0, -5.0, 0, R=150, frog=10)))
    T(turnout_to_offset(DLp, chain(DLp, *P(s1 + M_DOCK + r3, -28.5)), 4.5, 0, R=100, frog=12, name=f'{short}: 3 ft track', kind='spur', reverse=True).straight(L + 2 * M_DOCK))
    T(turnout_to_offset(SID, s0 - M_DOCK - rs, -5.0, 0, R=150, frog=10, name=f'{short}: standard-gauge track', kind='sg').straight(L + 2 * M_DOCK))
    F(name, *P((s0 + s1) / 2, -17), BRG, L, w)

# ---- engine servicing: north of the A-D track, at the west end by the wye --------------------------------------------
# Myton has the shops; Wellington lays engines over, and fuels the Soldier Creek helpers if they come (author,
# 2026-12-09). A service track (ash pit, coal, water, sand) and a 2-stall enginehouse, with room for two more stalls.
# Off the engine ladder (above; until 2026-12-21 the service track left the A-D track and track 2 the service track).
# Both end where they always did (s 1399.46 and 1400.64): the enginehouse stands over their ends.
def to_s(p, s_end):
    p.straight(s_end - so(*p.end)[0]); return p
EST[1].name, EST[1].kind = 'Engine service track (ash pit, coal, water, sand)', 'engine'; ES = T(to_s(EST[1], 1399.462))
EST[2].name, EST[2].kind = 'Enginehouse track 2', 'engine'; T(to_s(EST[2], 1400.637))
# Coach track (punchlist, playthrough 2, item 11: "Wellington may need a coach repair track if pax trains layover
# overnight"): the ladder's last track, single-ended, 4.5 m north of track 2, ending 10 m short of the enginehouse's
# doors (s 1376); room for three coaches on its straight. A repair track for passenger cars (industries.json).
EST[3].name, EST[3].kind = 'Coach track (coach repair; single-ended)', 'engine'; T(to_s(EST[3], 1366.0))
F('Ash pit', *P(s_pt + 150, -60)); F('Coal, water, sand', *P(s_pt + 190, -67))
F('Enginehouse (2 stalls; room for 2 more)', *P(s_pt + 245, -63), BRG, 40, 12)

# ---- the smelter: in the draw between the bench fingers ----------------------------------------------------------------
# Ore arrives at the top of the plant, from above. A plain spur leaves the main up on the fan (Smelter Jct, ~1,680 m,
# where the located line's tangent toward Soldier Creek passes the head of the draw), and drops down the draw (~1.4%)
# onto the ore trestle, which ends at a bumper. A loaded train runs down onto the trestle engine first; the engine runs
# around on the run-around track above it, and pulls the empties back up the spur onto the main and away north. Ore
# trains never come into Wellington itself. The plant steps down the draw below the bins (roasters, furnaces,
# converters) to the Rio Grande's spur at its foot: coke in, matte and blister copper out.
T0, T1 = np.array(old['pi'][4][:2]), np.array(old['pi'][5][:2])            # the located line's tangent (bearing ~30)
tu = (T1 - T0) / np.hypot(*(T1 - T0)); B_UP = math.degrees(math.atan2(*tu))
X_ORE, Z_TN, L_TR, R_SP = -56200.0, -71450.0, 300.0, 200.0                 # ore track line; trestle north end; length
def spur(u):
    J = T0 + tu * u
    p = Path(*J, B_UP + 180, 'Smelter spur (from the main down the draw to the ore trestle)', 'ore')
    return p.straight(30).curve(R_SP, 180 - (B_UP + 180))
lo, hi = 300.0, 1500.0
for _ in range(60):                                                        # where Smelter Jct must be on the tangent
    u = (lo + hi) / 2
    if spur(u).end[0] < X_ORE: lo = u
    else: hi = u
SP = spur(u); J_SM = T0 + tu * u
x, z = SP.end; SP.straight(z - Z_TN).mark('Trestle north end').straight(L_TR).mark('Trestle end (bumper)')
T(SP)
F('Smelter Jct', *J_SM)
# run-around above the trestle, on the fan where the draw is still wide (west side)
s_ra1 = chain(SP, X_ORE, Z_TN - 0) - 80; s_ra0 = s_ra1 - 320
T(ladder_track(SP, s_ra0, s_ra1, 4.5, R=150, frog=10, name='Smelter run-around', kind='ore'))
F('Ore trestle and bins (300 m)', X_ORE + 9, Z_TN - L_TR / 2, 0, L_TR, 10)
X_SG, Z_FOOT = -56030.0, -72000.0                                         # the Rio Grande spur's line; the plant's foot
F('Mount Royal smelter: roasters, furnaces, converters (stepping down the draw)', (X_ORE + X_SG) / 2 + 12, (Z_TN + Z_FOOT) / 2 - 20, 0, 470, 120)
F('Slag dump (below the plant, east side)', X_SG + 45, Z_FOOT - 120)
# The Rio Grande's smelter spur: off the siding east of the 3 ft terminal, west and then north to the plant's foot.
R_SG = 150.0; d_sg = (0 - (BRG + 180)) % 360                               # a right turn from westward onto north
lo, hi = 1800.0, 3000.0
for _ in range(60):
    s_sg = (lo + hi) / 2
    if Path(*P(s_sg, -5), BRG + 180).curve(R_SG, d_sg).end[0] > X_SG: hi = s_sg
    else: lo = s_sg
SG = Path(*P(s_sg, -5), BRG + 180, 'Rio Grande smelter spur (coke in, copper out)', 'sg').curve(R_SG, d_sg)
x, z = SG.end; SG.straight(Z_FOOT - z)
T(SG)
F('Coke bins; copper loading', X_SG + 6, Z_FOOT + 20)

# ---- the joint depot: by the wye, at the west edge of town -----------------------------------------------------------
# Near where the real Wellington depot stood (OSM, x ~ -57690), not out past the yard (author, 2026-12-09). A union depot
# between the gauges: the Rio Grande siding on its south side, the 3 ft station track on its north, a platform each side.
# The station track is double-ended beside the tail, so it is also the passenger run-around. A train from the north
# takes the west leg and runs straight in; to leave, the engine runs around and the train goes back up the west leg.
# (Or it turns on the wye: east along the base, back up the throat curve, down the west leg.)
OFF_STA, S_STA0, S_STA1 = -37.0, s_wl - L_TAIL + 20, s_wl - 25
T(ladder_track(BASE, chain(BASE, *P(S_STA0, OFF_MAIN)), chain(BASE, *P(S_STA1, OFF_MAIN)), OFF_STA - OFF_MAIN, R=120, frog=10,
               name='Station track (double-ended, beside the tail)', kind='pass'))
# The depot is Western Structures' ws-depot-union (2026-12-09): body 31 m with a clock tower and porch on the east end,
# 38.5 m in all, 8 m wide, awnings to 6.6 m either side of its axis. It stands toward the east end of the platform with
# the tower facing town. The street reaches it from the west end of Main Street: a depot square north of the tail, a
# plank crossing over the tail and the station track just east of the porch, clear of a train standing at the platform
# (the engine is at the west end), and a drive along the island to the porch.
# The station track is straight at full offset only from about s 544 to 681 (its ladders take the rest), so the
# platforms, the depot and the crossing all go on that straight.
S_DEP = S_STA1 - 101                                      # middle of the depot body; tower and porch to S_DEP + 23.4
# Both trains stand close under the awnings (author, 2026-12-09): each track 9.5 m from the depot's axis, about 3 m
# outside the awning edges. The 3 ft station track stays at -37, so the depot's axis is at -27.5, and the Rio Grande gets
# its own depot track off the siding at -18 (the siding itself stays where the real one is). The island between the two
# tracks is one platform, with the depot standing on it.
OFF_DEP, OFF_RGD = -27.5, -18.0
# It leaves the Rio Grande main itself at s 390, west of the siding's own switch (s 440): SID is the siding's straight
# line, which the real siding reaches only at s 517, so a switch on SID further west would hang in the air (it did, at
# s 448, 2026-12-11). It rejoins the siding well east, so the straight at -18 runs about 270 m: a long Rio Grande
# passenger train stands clear of both switches (author, 2026-12-11: "surely D&RG pass trains were lengthy").
RGM = along(0, 3100, 0.0, '', 'sg')                                         # the Rio Grande main, as a path
def ladder2(main_a, s0, off_a, main_b, s1, off_b, R, frog, name, kind):
    """ladder_track, but leaving one line and rejoining another (both parallel to the frame)."""
    a_ = turnout_to_offset(main_a, s0, off_a, 0, R, frog); b_ = turnout_to_offset(main_b, s1, off_b, 0, R, frog, reverse=True)
    A_ = a_.array(); B_ = b_.array()[::-1]
    gap = float(np.hypot(*(B_[0] - A_[-1]))); n = max(1, int(gap / 5.0))
    p_ = Path(*A_[0], 0, name, kind)
    p_.pts = [tuple(q) for q in A_] + [tuple(A_[-1] + (B_[0] - A_[-1]) * i / n) for i in range(1, n)] + [tuple(q) for q in B_]
    p_.verts = list(a_.verts) + [(vx, vz, (vb + 180) % 360) for vx, vz, vb in b_.verts[::-1]]
    return p_
S_RGD0, S_RGD1 = 390.0, S_DEP + 270
T(ladder2(RGM, S_RGD0, OFF_RGD, SID, S_RGD1, OFF_RGD - (-5), R=190, frog=10, name='Rio Grande depot track', kind='sg'))
F('Island platform (between the Rio Grande depot track and the 3 ft station track)', *P(S_DEP - 23.7, (OFF_RGD + OFF_STA) / 2), BRG, 114, 15.8)
F('Joint depot (tower and porch on the street end)', *P(S_DEP + 3.6, OFF_DEP), BRG, 38.5, 8.0)
F('Street crossing (tail and station track)', *P(S_DEP + 33, -40), BRG, 8, 22)
F('Depot square: west end of Main Street', *P(S_DEP + 40, -66), BRG, 50, 30)

# ---- Ewing Locomotive Works: at the east end of the strip, past the docks ---------------------------------------------
# In line with the docks (author, 2026-12-09). Standard-gauge engines and cars come in off the Rio Grande siding on their
# own wheels and leave on 3 ft trucks out along the main: two separate tracks into the erecting shop, a crane between
# them (no dual-gauge track, author 2026-12-09). The main's east end is Ewing's 3 ft track: the equipment delivery point.
# The standard-gauge track leaves the siding at s 2175 and runs parallel at offset -30 from s 2300 to its end at s 2435
# (as laid 2026-12-10; its arguments are fixed here so its node ids stay put). The 3 ft main (offset -46.5) runs on to
# s 2432 (2026-12-16; it stopped at s 2330, so only ~30 m of shop had both tracks). The shop spans both tracks where
# they are parallel, 16.5 m apart: the 3 ft track 4.75 m inside the north wall, the standard gauge 5 m inside the south.
T(turnout_to_offset(SID, 2175.0, -25.0, 135.0, R=100, frog=14,
                    name='Ewing works: standard-gauge track in', kind='sg'))
S_EW0, S_EW1 = 2318.0, 2440.0                                              # the shop's west (door) and east walls
OFF_EW_N, OFF_EW_S = OFF_MAIN - 4.75, -30.0 + 5.0                          # its north and south walls
F('Ewing Locomotive Works: erecting shop, car shop', *P((S_EW0 + S_EW1) / 2, (OFF_EW_N + OFF_EW_S) / 2), BRG,
  S_EW1 - S_EW0, OFF_EW_S - OFF_EW_N)

# ---- playthrough 2 (author, 2026-12-21): a crossover, a short run-around and a storage track ---------------------------
# Item 13, "a midway crossover from the industry track at wellington to the yard tracks": No. 6, from the dock lead
# (s 1375, 40 m west of the general dock's switch) back west onto Yard 3 (s 1328), midway along the yard (from s 1360
# or 1350 the frog's rails stood 5 cm apart in height; the game allows ~3). A cut pulled off the docks heads straight
# into the yard without running round by the west ladder.
DLF = along(0, 3100, -28.5, '', '')
T(turnout_to_offset(DLF, 1375.0, -4.5, 0, R=120, frog=9.5, name='Crossover (dock lead to Yard 3, midway)', kind='yard', reverse=True))
# Item 12, "some shorter tracks ... for runarounds": a pair of No. 6 crossovers between the main and the A-D track, so
# a short train runs around on the main between s 1400 and 1527 (127 m switch to switch: an engine and about six cars)
# instead of over the A-D track's 900 m, as at Myton's mid-yard pair. East of the engine terminal: at s 1210-1342 the
# A-D track's switches stood 10-25 m from the coaling tower, water column and diesel stand (service_to_map keeps 30 m);
# from s 1395 the main's switch failed switch_check (frog rails 2 cm apart in height).
T(turnout_to_offset(M, cm(1400.0), -4.5, 0, R=120, frog=9.5, name='Crossover 1 (main to A-D track: short run-around)', kind='pass'))
T(turnout_to_offset(M, cm(1527.0), -4.5, 0, R=120, frog=9.5, name='Crossover 2 (main to A-D track: short run-around)', kind='pass', reverse=True))
# ...and "random storage tracks are handy": a single-ended storage track off the A-D track north of it, east of the
# enginehouse and the run-around (switch at s 1560, the dock tracks' R 100 turnout), parallel from about s 1605 to its
# stub at s 1760.
ST_ = turnout_to_offset(along(0, 3100, -51.0, '', ''), 1560.0, -4.5, 0, R=100, frog=12, name='Storage track (north of the A-D track; single-ended)', kind='spur')
T(to_s(ST_, 1760.0))

for path in (M, SP):
    for label, (x, z), b in path.marks:
        if label in ('Throat PC', 'Ewing works (bumper)'): continue
        F(label, x, z, b)
F('Town of Wellington', -56900, -72150, 0, 500, 1000)

json.dump({'frame': {'A': A.tolist(), 'bearing': BRG},
           'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None} for p in tracks if p.name],
           'features': [{'name': f[0], 'x': round(float(f[1]), 1), 'z': round(float(f[2]), 1), 'bearing': round(float(f[3]), 1), 'w': f[4], 'l': f[5]} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'yard parallel s {S_W + 110:.0f}-{S_W + 110 + L_YARD:.0f}; dock lead parallel to s {S_E - 150:.0f}; {len(tracks)} tracks; strip bearing {BRG:.1f}; throat PI s {s_q:.0f} (PT {s_pt:.0f}); west leg leaves {d:.0f} m above the '
      f'throat PC, lands s {s_wl:.0f}; tail to s {s_wl - L_TAIL - 20:.0f}; station s {S_STA0:.0f}-{S_STA1:.0f}; docks to s {s0d - 30:.0f}; '
      f'Smelter Jct {u:.0f} m up the tangent at {J_SM.round(0)}; Ewing s {S_EW0:.0f}-{S_EW1:.0f}; RG smelter spur from s {s_sg:.0f}')
