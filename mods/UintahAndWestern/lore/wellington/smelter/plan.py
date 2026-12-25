"""Mount Royal smelter track plan: the ore spur off the main line, its run-around and the ore trestle on the bluff above
the Rio Grande, at the west end of Wellington (site C of ../smelter_sites.py, chosen by the author 2026-12-12).
usage (from the mod folder): python lore/wellington/smelter/plan.py
Writes lore/wellington/smelter/plan.json (tracks for tools/yard_to_map.py --site sm) and prints the ground along each track.

A level spur (author, 2026-12-12): loaded ore trains never climb or shove uphill, and the run-around stands in the open.
- Junction: the main line's node N-ml-1f42-001976 (km 1.976, on the valley straight, 1670.9 m: a little above the
  trestle). The spur leaves it southbound with an S-curve west, so a loaded train coming down from Soldier Creek runs
  straight in. The main's node becomes a switch; the main line's tool keeps the node's id and position (station-based).
- The bench toe: ~90 m west of the main and parallel to it, on the contour at the foot of the west bench (site A's
  ground, almost no earthwork). The run-around is on this straight, on the main's side.
- The gap: the spur turns west through the saddle between the bench lobe and the knob (cut up to ~5 m), across the
  terrace and round onto the bluff edge.
- Ore trestle: along the bluff edge (the bench nose falls ~10 m in 40 m to the flat by the Rio Grande), ending at a
  bumper. The bins stand below it on the bluff face; the plant on the flat below, between the bluff and the Rio Grande.
- Rio Grande siding (author, 2026-12-12): standard gauge, beside the Rio Grande main below the plant, switch to switch
  on two of the main's own through nodes, ~5 m off it round its curve.
- Working it: a loaded train runs in engine first, runs around on the bench toe, and shoves the cars onto the trestle,
  all on the level. Empties come out engine first, facing north onto the main.

Heights: an explicit node-height profile (the frame mainline_to_map uses: rail + 0.6 m), not yard_to_map's smoothed
ground: the main's grade for the first 100 m (the frog is ~24 m out; the first node's pitch must match the main's), then an even ~0.1% fall to the trestle, level on it.
Route: waypoints picked by a small search (2026-12-12) against the pre-carve ground (least cut and fill).
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, ladder_track, connect, turnout_to_offset

M_ = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); NN = M_['graph']['nodes']
JCT_ID, NEXT_ID = 'N-ml-1f42-001976', 'N-ml-82d3-001926'  # the junction node and the main's next node south
_j = NN[JCT_ID]
JCT = (_j['position'][0], _j['position'][2]); Y_JCT = _j['position'][1]
B_SOUTH = (_j['rotation'][1] + 180) % 360                # the main southbound, toward Wellington
_n = NN[NEXT_ID]['position']
G_MAIN = (_n[1] - Y_JCT) / math.dist(JCT, (_n[0], _n[2]))  # the main's grade southbound from the junction

_ml = sorted([k for k in NN if k.startswith('N-ml-') and int(k.rsplit('-', 1)[1]) < 4000], key=lambda k: int(k.rsplit('-', 1)[1]))
_MS = np.array([int(k.rsplit('-', 1)[1]) / 1000 for k in _ml]); _MP = np.array([[NN[k]['position'][0], NN[k]['position'][2]] for k in _ml])
def on_main(km, off):
    """A point off km of the main, off m to the right of northbound (negative: west)."""
    p = np.array([np.interp(km, _MS, _MP[:, 0]), np.interp(km, _MS, _MP[:, 1])])
    q = np.array([np.interp(km + 0.01, _MS, _MP[:, 0]), np.interp(km + 0.01, _MS, _MP[:, 1])]); u = (q - p) / np.linalg.norm(q - p)
    return tuple(p + off * np.array([u[1], -u[0]]))
def brg(a, b): return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360

tracks, features = [], []
def T(p): tracks.append(p); return p

BENCH_A, BENCH_B = on_main(1.50, -90), on_main(1.10, -90)   # the bench-toe straight (its line)
PIS = [BENCH_B, (-57440.0, -71665.0), (-58040.0, -71950.0)]
RADII = [150.0, 150.0, 120.0]
TS = (-57905.0, -72170.0)                                  # the bumper, on the bluff edge

L = T(Path(*JCT, B_SOUTH, 'Smelter lead and ore trestle', 'main'))
connect(L, *BENCH_A, brg(BENCH_A, BENCH_B), 200.0)          # S-curve off the main onto the bench toe
s_bench = L.length()
for i, (pi, r) in enumerate(zip(PIS, RADII)):              # then through each waypoint, a curve of radius r at each
    nxt = PIS[i + 1] if i + 1 < len(PIS) else TS
    a_ = ((brg(pi, nxt) - L.b + 180) % 360) - 180; t_ = r * math.tan(math.radians(abs(a_)) / 2)
    run = math.dist(L.end, pi) - t_
    if run < -0.01: sys.exit(f'waypoint {i}: curve R {r} needs {t_:.0f} m, only {math.dist(L.end, pi):.0f} m there')
    L.straight(run)
    if i == 0: s_bench_end = L.length()
    L.curve(r, a_)
s_tr = L.length()
L.straight(math.dist(L.end, TS))                           # the trestle straight, to the bumper
s_end = L.length()
S0, S1 = s_bench, s_bench_end

# Run-around: switch to switch on the bench-toe straight, on the main's side (left of travel, southbound: east).
RA0, RA1 = S0 + 10, S1 - 10
T(ladder_track(L, RA0, RA1, -4.5, R=120, frog=9.5, name='Smelter run-around', kind='pass'))

# Profile: the main's grade for 100 m, then an even fall to the trestle; level on the trestle.
Y_TOP = 1668.5                                             # the trestle (node height): the bluff edge's 1668 m contour
S_MAIN = 100.0                                             # on the main's grade this far: the first node's pitch must match the main's at the frog
y40 = Y_JCT + G_MAIN * S_MAIN
s_top = s_tr - 60                                          # level from a little before the bins
profile = [[0.0, Y_JCT], [S_MAIN, y40], [s_top, Y_TOP], [s_end, Y_TOP]]
B_TR = brg(L.verts[-2][:2], TS)

# ---- the Rio Grande siding (author, 2026-12-12: at least one, under the smelter) -----------------------------------------
# Standard gauge, on the plant side (north-east) of the Rio Grande main, switch to switch. The switches are the main's
# own through nodes (ids from --site we; each gets a third segment). Coke and supplies in, matte and copper out.
RG_A, RG_B = 'N-yd-we-0131-0040', 'N-yd-we-5575-0051'
RG_POLY = [f'N-yd-we-{h}' for h in ('6a2c-0039', '0131-0040', '4ab0-0041', '0d5f-0042', '8da7-0043', '8a79-0044', 'c578-0045',
                                    'd225-0046', 'ab79-0047', '17ee-0048', 'e869-0049', 'e6d9-0050', '5575-0051', 'fb60-0052')]
SG_OFF = 5.0                                               # track centres, standard gauge
def _rg(nid):
    p, r = NN[nid]['position'], NN[nid]['rotation']; return p[0], p[2], r[1], p[1]
def _left(nid, off):
    x, z, b, _ = _rg(nid); r = math.radians(b); return x - off * math.cos(r), z + off * math.sin(r), b
xa, za, ba, ya = _rg(RG_A); xb, zb, bb, yb = _rg(RG_B)
G = T(Path(xa, za, ba, 'Rio Grande smelter siding', 'sg'))
# Turnouts: a 22 m curve at R 120 straight off each switch (one game segment), so the frog (rails 1.435 m apart, ~19 m out)
# falls inside both the siding's first segment and the Rio Grande's own (25 m segments here).
R_TO, L_TO = 120.0, 22.0; A_TO = math.degrees(L_TO / R_TO)
L_ST = (SG_OFF - 2 * R_TO * (1 - math.cos(math.radians(A_TO)))) / math.sin(math.radians(A_TO))   # straight between the curves
G.curve(R_TO, -A_TO); G.straight(L_ST); G.curve(R_TO, A_TO)                    # off the main, out to 5 m (plant side)
# The main's line here (node polyline) and its heading along it, for clearances and for the far turnout
_rgp = np.array([[NN[i]['position'][0], NN[i]['position'][2]] for i in RG_POLY]); _rgy = np.array([NN[i]['rotation'][1] for i in RG_POLY])
_rgd = np.r_[0, np.cumsum(np.hypot(*np.diff(_rgp, axis=0).T))]; _rgq = np.arange(0, _rgd[-1], 0.5)
_rgl = np.c_[np.interp(_rgq, _rgd, _rgp[:, 0]), np.interp(_rgq, _rgd, _rgp[:, 1])]
def rg_heading(x, z):
    i = int(np.argmin(np.hypot(_rgl[:, 0] - x, _rgl[:, 1] - z))); return float(np.interp(_rgq[i], _rgd, _rgy))
def clearance(x, z): return float(np.min(np.hypot(_rgl[:, 0] - x, _rgl[:, 1] - z)))
# The far turnout, built back from its switch. The main curves through it (3-4 deg in its 49 m), so its last curve is
# eased to end on the main's heading there; its straight is sized so the far end stands SG_OFF from the main.
R_TOB = 100.0; A_TOB = math.degrees(L_TO / R_TOB)          # tighter here: the main curves toward the siding at this switch
def _far(off, d_rg):
    e = Path(xb, zb, (bb + 180) % 360); e.curve(R_TOB, A_TOB)
    e.straight(max(0.0, (off - R_TOB * (1 - math.cos(math.radians(A_TOB))) - R_TO * (1 - math.cos(math.radians(A_TOB - d_rg)))) / math.sin(math.radians(A_TOB))))
    e.curve(R_TO, -(A_TOB - d_rg)); return e
_e = _far(SG_OFF, 0.0)
for _ in range(4):
    _drg = ((rg_heading(*_e.end) - bb + 180) % 360) - 180     # the main's heading change from the switch to the far end
    _off = SG_OFF
    for _ in range(20):                                    # size the straight for SG_OFF of clearance at the far end
        _e = _far(_off, _drg); _off += SG_OFF - clearance(*_e.end)
# The middle, inside the main's curve: a straight s0, a curve, a straight s2 onto the far turnout. For each s0 the radius
# and s2 are solved from the two coordinates (connect() loops in this little room); s0 is picked for the most clearance.
def _middle(s0):
    g = Path(*G.end, G.b); g.straight(s0) if s0 > 0 else None
    qx, qz = _e.end; qb = (_e.b + 180) % 360; d_ = ((qb - g.b + 180) % 360) - 180
    t_ = Path(0.0, 0.0, g.b); t_.curve(1.0, d_); u1 = np.array([math.sin(math.radians(qb)), math.cos(math.radians(qb))])
    Rm, s2 = np.linalg.solve(np.c_[np.array(t_.end), u1], np.array([qx, qz]) - np.array(g.end))
    if s2 < 0 or Rm < 200: return None
    g.curve(Rm, d_); g.straight(s2) if s2 > 1e-3 else None
    return min(clearance(*p) for p in g.array()), s0, Rm, s2
_best = max(filter(None, (_middle(s) for s in np.arange(0.0, 120.0, 1.0))))
SG_CLEAR, _s0, _Rm, _s2 = _best
G.straight(_s0) if _s0 > 0 else None
_d = (((_e.b + 180) % 360 - G.b + 180) % 360) - 180
G.curve(_Rm, _d); G.straight(_s2) if _s2 > 1e-3 else None
G.pts.extend(_e.pts[::-1][1:])                             # and the far turnout, as built back from its switch
G.verts.extend((x_, z_, (b_ + 180) % 360) for x_, z_, b_ in _e.verts[::-1][1:]); G.b = (_e.verts[0][2] + 180) % 360
# Heights: the Rio Grande's own node heights, each taken across to the siding (level across, so the frogs match)
_GA = G.array(); _Gd = np.r_[0, np.cumsum(np.hypot(*np.diff(_GA, axis=0).T))]
_rg_ids = [f'N-yd-we-{h}' for h in ('0131-0040', '4ab0-0041', '0d5f-0042', '8da7-0043', '8a79-0044', 'c578-0045', 'd225-0046',
                                    'ab79-0047', '17ee-0048', 'e869-0049', 'e6d9-0050', '5575-0051')]
G.profile = sorted([float(_Gd[np.argmin(np.hypot(_GA[:, 0] - NN[i]['position'][0], _GA[:, 1] - NN[i]['position'][2]))]), NN[i]['position'][1]]
                   for i in _rg_ids)
G.profile[0][0], G.profile[-1][0] = 0.0, float(_Gd[-1])

# ---- the plant track (author, 2026-12-13: "an additional D&RG siding; this one is pretty wimpy") ---------------------------
# Standard gauge, a stub off the siding's south-east end running back north-west along the plant, PT_OFF m further
# toward it: coke, flux and supplies in, copper pigs out at the copper house and dock (scenery: lore/wellington/smelter/
# scenery.py). Its switch faces trains coming off the siding's far end; the bumper is short of the siding's first turnout.
PT_S0, PT_OFF, PT_END, PT_TO = 195.0, 5.0, 22.0, 90.0     # switch and end (metres along the siding), offset (m, plant side), turnout run
def _g_off(s_):                                            # the siding's line PT_OFF m to its left (the plant side), heading back up it
    x_, z_, b_ = point_on(G, s_); r_ = math.radians(b_); return x_ - PT_OFF * math.cos(r_), z_ + PT_OFF * math.sin(r_), (b_ + 180) % 360
_sx, _sz, _sb = point_on(G, PT_S0)
PT = T(Path(_sx, _sz, (_sb + 180) % 360, 'Smelter plant track', 'sg'))
connect(PT, *_g_off(PT_S0 - PT_TO), 150.0)                 # the turnout: an S-curve onto the offset line
if len(PT.verts) > 2 and math.dist(PT.verts[-2][:2], PT.verts[-1][:2]) < 5.0: PT.verts.pop(-2)   # no sliver segment
_n = max(1, int(round((PT_S0 - PT_TO - PT_END) / 20.0)))   # then along the offset line, nodes ~20 m apart
for s_ in np.linspace(PT_S0 - PT_TO, PT_END, _n + 1)[1:]:
    x_, z_, b_ = _g_off(s_); PT.pts.append((x_, z_)); PT.verts.append((x_, z_, b_)); PT.b = b_
_GA2 = G.array(); _Gd2 = np.r_[0, np.cumsum(np.hypot(*np.diff(_GA2, axis=0).T))]
_PA = PT.array(); _Pd = np.r_[0, np.cumsum(np.hypot(*np.diff(_PA, axis=0).T))]
def _s_on_G(x, z): return float(_Gd2[np.argmin(np.hypot(_GA2[:, 0] - x, _GA2[:, 1] - z))])
_gp = np.array(G.profile, dtype=float)
PT.profile = [[float(d_), float(np.interp(_s_on_G(*_PA[i]), _gp[:, 0], _gp[:, 1]))] for i, d_ in enumerate(_Pd) if i % 4 == 0 or i == len(_Pd) - 1]
PT_GAP = [float(np.min(np.hypot(_GA2[:, 0] - x_, _GA2[:, 1] - z_))) for x_, z_ in _PA[int(len(_PA) * 0.25):]]

# ---- the slag line (author, 2026-12-13: "a little 2ft line to the slag pits"; then "use real 2ft track") ---------------
# Real 2 ft game track, standing alone (no switch to anything; the smelter's own dinky works it). Second layout (author,
# 2026-12-13: the dump was too small, too close to the Rio Grande, "extend the 2ft the other way instead, into the empty
# desert"; with an engine house "the slag end of the line should probably have a couple little spurs"): from a bumper at
# the south-east end of the furnace building's tapping shed, along the shed and out of its north-west end screen; a spur
# to the dinky's one-stall shed on the bluff side; then up an incline onto the slag bank in the empty strip between the
# bluff toe and the Rio Grande, north-west of the plant. The bank is old slag: the incline runs on it, as on a real dump,
# which grew outward from the plant. On top the line fans into three tipping tracks, each ending at the bank's edge.
# The bank itself is ground (tools/pit_dig.py "heap" part, from plan.json "pit"), with a slag skin over it (WS model).
# Frame of smelter/scenery.py: u along the ore trestle, v square to it toward the Rio Grande.
_A0, _B0 = np.array([-57985.1, -72026.7]), np.array([-57900.0, -72170.0])
_U = (_B0 - _A0) / np.linalg.norm(_B0 - _A0); _V = np.array([math.sin(math.radians(239.3)), math.cos(math.radians(239.3))])
def W_(u_, v_): return tuple(_A0 + u_ * _U + v_ * _V)
B_U = brg(_A0, _B0)
SL_V, SL_UB = 105.5, 86.0                                  # along the tapping shed (furnace u 17-93); the bumper near its SE end
SL_Y0 = 1658.3                                             # rail in the shed (its floor 1658.0) and on the level
SL_SW, SL_CLIMB, SL_TOP = 80.0, 92.0, 7.0                  # engine-shed switch, the incline's foot (m along), its rise (m)
SL_GRADE = 0.035                                           # the incline (author: drama over realism; a dinky and two pots)
SL_TURN, SL_R, SL_MID, SL_BACK = -28.0, 70.0, 70.0, 16.0   # onto the middle of the strip (left, away from the bluff), then along it (the Rio Grande's line)
SLG = T(Path(*W_(SL_UB, SL_V), (B_U + 180) % 360, 'Smelter slag line, 2 ft', '2ft'))
SLG.straight(SL_CLIMB + 10 - 0.0); SLG.curve(SL_R, SL_TURN); SLG.straight(SL_MID); SLG.curve(SL_R, SL_BACK)
_s_top = SL_CLIMB + SL_TOP / SL_GRADE
SLG.straight(_s_top + 70.0 - SLG.length())
SL_YT = SL_Y0 + SL_TOP
SLG.profile = [[0.0, SL_Y0], [SL_CLIMB, SL_Y0], [_s_top, SL_YT], [SLG.length(), SL_YT]]
# the dinky's shed: a spur to the bluff side (right of the line, outbound; the line curves left beyond), cut into the toe, level
SLE = T(turnout_to_offset(SLG, SL_SW, 7.0, 18.0, R=40.0, frog=14.0, name='Smelter slag line, engine shed spur', kind='2ft'))
SLE.profile = [[0.0, SL_Y0], [SLE.length(), SL_Y0]]
# tipping tracks on the bank's top: one each side of the line, all level
# tipping tracks on the bank's top, fanning to the bluff side (the Rio Grande is on the other): 1 off the line, 2 off 1
SLT1 = T(turnout_to_offset(SLG, _s_top + 10.0, 10.0, 40.0, R=40.0, frog=14.0, name='Smelter slag line, tipping track 1', kind='2ft'))
SLT2 = T(turnout_to_offset(SLT1, SLT1.length() - 41.0, 10.0, 18.0, R=40.0, frog=14.0, name='Smelter slag line, tipping track 2', kind='2ft'))
for _t in (SLT1, SLT2): _t.profile = [[0.0, SL_YT], [_t.length(), SL_YT]]
SL_TRACKS = [SLG, SLE, SLT1, SLT2]
for _t in SL_TRACKS: _t.ballast = 'none'                   # ties in the slag and cinders (author: no ballast up on the dump)
# the bank (tools/pit_dig.py "heap"): level between the top tracks (hull) and SL_HALF m beyond them and the incline, slag faces at the angle of
# repose (~35 deg, 0.7 rise per m); its surface 0.5 m under the rail, where roadbed.py puts the formation
SL_HALF, SL_FACE = 3.0, 0.7
def _heap_line(p_, prof):
    A_ = p_.array(); d_ = np.r_[0, np.cumsum(np.hypot(*np.diff(A_, axis=0).T))]; pr = np.array(prof)
    return [[round(float(x_), 2), round(float(z_), 2), round(float(np.interp(s_, pr[:, 0], pr[:, 1])) - 0.5, 3)] for (x_, z_), s_ in zip(A_, d_) if s_ >= SL_CLIMB - 20 or p_ is not SLG]
HEAP = {'kind': 'heap', 'name': 'Slag bank', 'half': SL_HALF, 'hull': True, 'face': SL_FACE, 'noise': 0.6, 'seed': 7,
        'lines': [_heap_line(SLG, SLG.profile)] + [_heap_line(t_, t_.profile) for t_ in (SLT1, SLT2)]}

# ---- features ------------------------------------------------------------------------------------------------------------
x, z, b = point_on(L, (s_tr - 60 + s_end) / 2)
u = np.array([math.sin(math.radians(b)), math.cos(math.radians(b))]); n = np.array([u[1], -u[0]])     # n: right of travel (SW, toward the Rio Grande)
features.append(('Ore bins (on the bluff face, under the trestle)', *(np.array([x, z]) + 8 * n), b, 12, s_end - s_tr + 60))
features.append(('Mount Royal smelter: roasters, furnaces, converters (on the flat below the bluff)', *(np.array([x, z]) + 55 * n), b, 70, 230))
features.append(('Stacks', *(np.array([x, z]) + 60 * n - 90 * u), b, 0, 0))
features.append(('Slag dump (downstream, by the river)', *(np.array(TS) + 120 * n + 80 * u), b, 0, 0))
features.append(('Smelter Jct', *JCT, B_SOUTH, 0, 0))
features.append(('Trestle end (bumper)', *TS, B_TR, 0, 0))

# ---- report ---------------------------------------------------------------------------------------------------------------
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools')); import terrain_paths as _tp
PRE = _tp.PRECARVE
import rrterrain as rt
TER = rt.Terrain(PRE if os.path.isdir(PRE) else os.path.join(ROOT, 'Terrain'))
ps, py = np.array(profile).T
for p_ in tracks:
    A = p_.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    q = np.arange(0, d[-1] + 1e-6, 25.0)
    if p_ is L: y = np.interp(q, ps, py)
    elif getattr(p_, 'profile', None): y = np.interp(q, *np.array(p_.profile).T)
    else:                                                  # the run-around takes the lead's height across
        y = np.array([np.interp(RA0 + s, ps, py) for s in q])
    g = [TER.height(float(np.interp(s, d, A[:, 0])), float(np.interp(s, d, A[:, 1]))) + 0.6 - yy for s, yy in zip(q, y)]
    print(f'{p_.name:32s} {d[-1]:6.0f} m  ground-node (+ cut, - fill): ' + ' '.join(f'{h:5.1f}' for h in g))
print(f'slag line {SLG.length():.0f} m (incline {SL_CLIMB:.0f}-{_s_top:.0f} m at {SL_GRADE*100:.1f}%, top {SL_YT:.1f}); ' + ', '.join(f'{t_.name.split(", ")[-1]} {t_.length():.0f} m' for t_ in SL_TRACKS[1:]))
print(f'plant track {PT.length():.0f} m off the siding at {PT_S0:.0f} m; centres to the siding {min(PT_GAP):.2f}-{max(PT_GAP):.2f} m')
print(f'siding {G.length():.0f} m, middle: straight {_s0:.0f} m, R {_Rm:.0f}, straight {_s2:.0f} m; least centre distance to the main (beyond the turnouts) {SG_CLEAR:.1f} m')
print(f'lead {s_end:.0f} m: bench straight {S0:.0f}-{S1:.0f} ({S1 - S0:.0f} m), trestle {s_tr:.0f}-{s_end:.0f} '
      f'({s_end - s_tr:.0f} m straight; bins from {s_tr - 60:.0f}); run-around switches at {RA0:.0f} / {RA1:.0f}; fall {(y40 - Y_TOP) / (s_top - S_MAIN) * 100:.2f}%; main grade {G_MAIN*100:.2f}%')

json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(a, 2), round(c, 2)] for a, c in p.pts],
                'verts': [[round(a, 3), round(c, 3), round(b % 360, 4)] for a, c, b in p.verts] if len(p.verts) > 1 else None,
                **({'ballast': p.ballast} if getattr(p, 'ballast', None) else {}),
                **({'profile': [[round(s, 2), round(y, 3)] for s, y in (profile if p is L else getattr(p, 'profile', []))]} if p is L or getattr(p, 'profile', None) else {})} for p in tracks],
           'turntables': [],
           'spans': {'trestle': [round(s_tr - 60, 1), round(s_end, 1)], 'runaround': [round(RA0, 1), round(RA1, 1)], 'siding': [0.0, round(G.length(), 1)], 'planttrack': [0.0, round(PT.length(), 1)], 'slagline': [0.0, round(SLG.length(), 1)]},
           'pit': {'face': SL_FACE, 'top': 20, 'parts': [HEAP]},
           'features': [{'name': f[0], 'x': round(float(f[1]), 1), 'z': round(float(f[2]), 1), 'bearing': round(f[3], 1), 'w': f[4], 'l': round(f[5], 1)} for f in features]},
          open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print(f'{len(tracks)} tracks, {sum(p.length() for p in tracks):.0f} m of track')
