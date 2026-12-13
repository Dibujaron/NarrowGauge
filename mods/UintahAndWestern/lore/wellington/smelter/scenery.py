"""Mount Royal smelter, the buildings: our own works (Western Structures) on the terraces between the ore track and the
Rio Grande, with the 80 m stack on the bench above.
usage (from the mod folder): python lore/wellington/smelter/scenery.py [--write]
Checks against the track, draws scenery.jpg, and with --write puts the objects into Data/Map.json as 'we-smelter-*'
(editor folder Mount Royal smelter). A rerun replaces only those.

The ground between the tracks steps down (measured square to the ore track, 2026-12-13): a bench at 1667-1668 for
~45 m from the ore track, an ~8 m step over 25-30 m, a terrace at ~1658 for ~40 m, then down to the Rio Grande siding
at ~1654.5. The works use the step as terraced smelters did (author, 2026-12-13: "between the tracks"):
- track-hopper house over the end of the ore track; hoppers dump into its pits;
- a covered conveyor gallery from it down the bench and up to the conveyor house on top of the ore bins;
- the ore bins at the top of the step, their gates and charge-car deck at the feed-floor level (1666);
- three charge-car bridges across the step to the blast-furnace building's feed floor, 8 m above its floor on the
  lower terrace; the tapping shed faces the Rio Grande;
- the converter shed beside it on the terrace, the roaster house on the bench;
- the flue climbs from the furnace building's north end up the step to the stack.
(The RTM copper concentrate mill that stood here first went to Dyer as the concentrator.)
Everything is laid out in a frame along the ore track: u metres from its curve's end toward the bumper, v metres
square to it toward the Rio Grande.
"""
import sys, os, json, math, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Scene, unit, rot, brg

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true')
ap.add_argument('--dump', help='write the props (id, position, yaw, pitch) as JSON here, for previews'); a = ap.parse_args()
S = Scene('we-smelter', box=(-58250, -72350, -57800, -71900))
WS = 'dibujaron/ws-smelter-'
F_ = 'Mount Royal smelter'

# ---- the frame ------------------------------------------------------------------------------------------------------
A0 = np.array([-57985.1, -72026.7]); B0 = np.array([-57900.0, -72170.0])     # ore track: straight to the bumper
U = (B0 - A0) / np.linalg.norm(B0 - A0); V = np.array([-U[1], U[0]])
if V[0] > 0: V = -V                                                         # toward the Rio Grande (south-west)
BU, BV = brg(*U), brg(*V)                                                    # 149.3, 239.3
def W(u, v): return A0 + U * u + V * v
FEED = 1666.0                                                               # bins' deck = furnace feed floor
groups = {}

def put(model, u, v, yaw, label, y, clear=4.0, group='works', **kw):
    p = W(u, v)
    q = S.prop(WS + model, float(p[0]), float(p[1]), yaw % 360, label=label, folder=F_, clear=clear, y=y, pad=False, **kw)
    q['group'] = group
    return q

# Long buildings: the FBX export mirrors X, so their downhill side (Blender +X: tapping shed, bin gates) is local -X,
# which points to yaw + 270: yaw = BV + 90 = BU + 180. Their Blender +Y end (local -Z) then points down the ore track
# (+u, toward the bumper); Blender y = d sits at u = centre + d.
FU, FV = 55.0, 92.0
put('furnace', FU, FV, BU + 180, 'Blast-furnace building', 1658.0)
put('converter', 120.0, 91.0, BU + 180, 'Converter shed', 1657.8)
put('roaster', 72.0, 28.0, BU + 180, 'Roaster house', None)
BIU, BIV = 55.0, 50.0
put('bins', BIU, BIV, BU + 180, 'Ore bins', FEED)
# feed-floor bridges: from the bins' deck edge (Blender x 10.3) to the furnace's landing (Blender x -11.2), level
v0, v1 = BIV + 10.3, FV - 10.0 - 1.2
BR_L = round(v1 - v0, 2)
for i, d in enumerate((-22.0, 0.0, 22.0)):                                 # the furnace's feed doors (Blender y)
    put('bridge-20', FU + d, v0, BV + 180.0, f'Feed-floor bridge {i + 1}', FEED)
# track hopper: over the end of the ore track, its closed end 2.5 m past the bumper and the open end (Blender +Y =
# local -Z, bearing yaw + 180) facing the incoming track. Hoppers are shoved in, dumped and pulled back out.
TP = S.track.P[:, [0, 2]] - A0
near = (np.abs(TP @ V - 5.0) < 4.0) & (TP @ U > 100.0) & (TP @ U < 220.0) & np.array(['-sm-' in k for k in S.track.sid])
U_BUMP = float((TP @ U)[near].max())
HU, HV = U_BUMP + 2.5 - 10.0, 4.45                                          # the track sits ~4.5 m off the frame line here
hp = W(HU, HV)
rail = float(S.track.dist(hp)[1][0][1])                                    # the rail's height there
put('hopper', HU, HV, BV - 90.0, 'Track-hopper house', rail, clear=-1.0)
# conveyor gallery: the belt leaves the pits underground and the gallery rises out of the ground 5 m off the house's
# downhill wall, up to the bins' conveyor-house door at their Blender +Y end (u = BIU + 35), floor 9.2 above the deck.
# Its top end is cut on a slant to lie flat on that wall (which runs along V).
g0 = W(HU - 2.0, HV + 4.5 + 5.0); g1 = W(BIU + 35.0, BIV)
gy0 = S.ground.h(*g0) - 0.8; gy1 = FEED + 9.2
GL = float(np.hypot(*(g1 - g0))); GR = gy1 - gy0
GH = brg(*(g1 - g0))
G_SHEAR = 1.0 / math.tan(math.radians(BV - GH))                            # dy = shear * x (Blender frame) at the top end
gp = S.prop(WS + 'gallery', float(g0[0]), float(g0[1]), (GH + 180.0) % 360, label='Conveyor gallery', folder=F_,
            clear=2.5, y=gy0, pad=False)
gp['group'] = 'works'

# ---- the slag line, the slag dump and the copper house (author, 2026-12-13) ---------------------------------------------
# Slag is the plant's waste: tapped into pots under the furnace building's shed, it goes out on a little 2 ft line (scenery
# models, not game track) past the converter shed and up onto the dump on the open terrace south-east of it, where a pot
# is tipped over the edge. The copper (blister copper pigs from the converters) goes out by rail: the copper house stands
# on a dock at car-floor height on the Rio Grande plant track (plan.py, 'Smelter plant track').
def frame_uv(p): q = np.array(p) - A0; return float(q @ U), float(q @ V)
SL_Y0, SL_Y1, SL_U0, SL_U1 = 1658.0, 1660.0, 100.0, 158.0                 # level in the shed; climb onto the dump
DUMP_U, DUMP_V = 170.0, 78.0
ctrl = [(20.0, 105.5), (100.0, 105.5), (138.0, 105.5), (150.0, 98.0), (157.0, 86.0), (165.0, 83.0), (183.0, 83.0)]
def _chaikin(P, k=4):
    P = np.array(P, float)
    for _ in range(k):
        Q = [P[0]]
        for a_, b_ in zip(P[:-1], P[1:]): Q += [0.75 * a_ + 0.25 * b_, 0.25 * a_ + 0.75 * b_]
        Q.append(P[-1]); P = np.array(Q)
    return P
_P = _chaikin(ctrl); _d = np.r_[0, np.cumsum(np.hypot(*np.diff(_P, axis=0).T))]
_q = np.arange(0.0, _d[-1] - 6.0 + 1e-6, 6.0)
SLU = np.interp(_q, _d, _P[:, 0]); SLV = np.interp(_q, _d, _P[:, 1])
def sl_y(u_): return float(np.interp(u_, [SL_U0, SL_U1], [SL_Y0, SL_Y1]))
for i in range(len(_q)):
    a_ = W(SLU[i], SLV[i]); u1 = np.interp(_q[i] + 6.0, _d, _P[:, 0]); v1 = np.interp(_q[i] + 6.0, _d, _P[:, 1]); b_ = W(u1, v1)
    y0, y1 = sl_y(SLU[i]), sl_y(u1)
    q = S.prop(WS + 'yard-track', float(a_[0]), float(a_[1]), (brg(*(b_ - a_)) + 180.0) % 360, label=f'Slag line {i + 1}',
               folder=F_, clear=1.0, y=y0, pad=False, pitch=math.degrees(math.atan2(y1 - y0, 6.0)))
    q['group'] = 'works'
SL_N = len(_q)
def on_line(s_):
    u_, v_ = np.interp(s_, _d, _P[:, 0]), np.interp(s_, _d, _P[:, 1]); u2, v2 = np.interp(s_ + 1, _d, _P[:, 0]), np.interp(s_ + 1, _d, _P[:, 1])
    return W(u_, v_), brg(*(W(u2, v2) - W(u_, v_))), sl_y(u_)
for k_, s_ in enumerate((12.0, 28.0, 44.0, 60.0)):                        # pots at the tapping spots in the shed
    p_, b_, y_ = on_line(s_)
    put('yard-potcar', 0, 0, 0, f'Slag pot {k_ + 1}', y_); S.props[-1].update(x=float(p_[0]), z=float(p_[1]), yaw=b_ % 360)
p_, b_, y_ = on_line(_q[-1] - 3.0)                                         # out on the dump: one waiting, one tipped
put('yard-potcar', 0, 0, 0, 'Slag pot on the dump', y_); S.props[-1].update(x=float(p_[0]), z=float(p_[1]), yaw=b_ % 360)
p_, b_, y_ = on_line(_q[-1] + 3.0)
put('yard-pottipped', 0, 0, 0, 'Slag pot tipping', y_); S.props[-1].update(x=float(p_[0]), z=float(p_[1]), yaw=(BV + 90.0) % 360)
put('yard-dump', DUMP_U, DUMP_V, BU + 180.0, 'Slag dump', SL_Y1 - 0.02)
for q in S.props[-SL_N - 7:]:                                              # the moved props' footprints
    if q['id'].endswith(('potcar', 'pottipped')):
        c_ = q['id']; lo_, hi_ = q['lo'], q['hi']
        q['poly'] = np.array([rot(a_, b2, q['yaw']) for a_, b2 in ((lo_[0], lo_[1]), (hi_[0], lo_[1]), (hi_[0], hi_[1]), (lo_[0], hi_[1]))]) + [q['x'], q['z']]
# copper house: on the plant track, between the furnace building's south-east end and the converter shed
_pl = json.load(open(os.path.join(HERE, 'plan.json')))
_pt = np.array([t for t in _pl['tracks'] if t['name'] == 'Smelter plant track'][0]['points'])
_ptuv = np.array([frame_uv(p) for p in _pt]); _o = np.argsort(_ptuv[:, 0])
CH_U = 108.0
def pt_v(u_): return float(np.interp(u_, _ptuv[_o, 0], _ptuv[_o, 1]))
tc = W(CH_U, pt_v(CH_U)); tdir = W(CH_U + 5, pt_v(CH_U + 5)) - W(CH_U - 5, pt_v(CH_U - 5)); tdir = tdir / np.linalg.norm(tdir)
perp = np.array([-tdir[1], tdir[0]])
if (perp @ V) < 0: perp = -perp                                            # from the house toward the track
hc = tc - perp * 7.9
rail_ch = float(S.track.dist(tc)[1][0][1])
ch = S.prop(WS + 'yard-copperhouse', float(hc[0]), float(hc[1]), (brg(*perp) + 90.0) % 360, label='Copper house', folder=F_,
            clear=1.2, y=rail_ch + 1.15, pad=False)
ch['group'] = 'works'

# ---- flue and stack -------------------------------------------------------------------------------------------------
SC = np.array([-58019.2, -71991.9])                                          # the stack stays where it was
FL0 = W(FU - 37.5 - 0.5, FV - 6.0)                                          # at the furnace's north (-u) end wall
d = SC - FL0; Ld = float(np.hypot(*d)); u = d / Ld
PED = 4.5 + 0.2
N_SEG = int(round((Ld - PED) / 12.0)); SEG = (Ld - PED) / N_SEG             # stretch to fit (segments butt, ~12 m)
B_FLUE = brg(*u)
ends = [FL0 + u * SEG * i for i in range(N_SEG + 1)]
gy = [S.ground.h(*p) for p in ends]
yy = [1658.0 + 0.4] + [float(np.mean(gy[max(0, i - 1):i + 2])) - 0.3 for i in range(1, N_SEG)] + [gy[-1] - 0.3]
yy = [max(v, 1658.4) for v in yy]
for i in range(N_SEG):
    p = ends[i]
    pitch = math.degrees(math.atan2(yy[i + 1] - yy[i], SEG))
    put('flue-12', 0, 0, 0, f'Dust flue {i + 1}', yy[i], group='works')
    q = S.props[-1]; q.update(x=float(p[0]), z=float(p[1]), yaw=(B_FLUE + 180.0) % 360, pitch=pitch)
    q['poly'] = np.array([rot(a_, b_, q['yaw']) for a_, b_ in ((-2.55, -SEG), (2.55, -SEG), (2.55, 0), (-2.55, 0))]) + p
ys = S.ground.h(*SC)
st = S.prop(WS + 'stack-80', float(SC[0]), float(SC[1]), B_FLUE % 360, label='Smelter stack', folder=F_, clear=6.0, y=ys - 0.2)
st['group'] = 'works'

# ---- check, draw, write ---------------------------------------------------------------------------------------------
probs = S.check()
print(f'frame: ore track bearing {BU:.1f}, down the step {BV:.1f}')
print(f'bumper at u {U_BUMP:.1f}; bridges {BR_L:.2f} m; gallery {GL:.2f} m rising {GR:.2f} m from {gy0:.2f}, end shear {G_SHEAR:.3f}; flue {N_SEG} x {SEG:.2f} m, '
      f'floor {yy[0]:.2f} -> {yy[-1]:.2f}; stack on {ys:.2f}')
for p in S.props:
    if p['id'].endswith(('flue-12', 'bridge-20', 'yard-track', 'potcar', 'pottipped')): continue
    print(f"  {p['label']:24s} ({p['x']:.1f}, {p['z']:.1f}) yaw {p['yaw']:.1f} y {p['y']:.2f}  ground {S.ground.hs(p['poly']).round(1)}")
for n in S.notes: print('  note:', n)
print(f'{len(probs)} problems' + ''.join('\n  ' + p for p in probs))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(11, 10))
for k, s in S.M['graph']['segments'].items():
    p0, p1 = S.M['graph']['nodes'][s['a']]['position'], S.M['graph']['nodes'][s['b']]['position']
    if S.box[0] < p0[0] < S.box[2] and S.box[1] < p0[2] < S.box[3]:
        ax.plot([p0[0], p1[0]], [p0[2], p1[2]], color='firebrick' if '-sm-' in k else 'k', lw=1.4)
for p in S.props:
    P = np.vstack([p['poly'], p['poly'][:1]]); ax.fill(P[:, 0], P[:, 1], alpha=0.45, color='tab:red')
    if not p['id'].endswith(('flue-12', 'yard-track')): ax.text(p['x'], p['z'], p['label'], fontsize=7)
xs = np.arange(S.box[0], S.box[2], 4.0); zs = np.arange(S.box[1], S.box[3], 4.0)
Hh = np.array([[S.ground.h(x, z) for x in xs] for z in zs])
c = ax.contour(xs, zs, Hh, levels=np.arange(1640, 1690, 1), colors='grey', linewidths=0.4); ax.clabel(c, c.levels[::2], fontsize=6, fmt='%d')
ax.set_aspect('equal'); ax.set_xlim(S.box[0], S.box[2]); ax.set_ylim(S.box[1], S.box[3]); ax.grid(alpha=0.3)
ax.set_title('Mount Royal smelter works (red, bounding boxes) between the ore track and the Rio Grande;\n'
             'firebrick: smelter spur and Rio Grande siding, black: other track; 1 m contours')
plt.savefig(os.path.join(HERE, 'scenery.jpg'), dpi=90, bbox_inches='tight')

if a.dump:
    json.dump([dict(id=p['id'], x=p['x'], y=p['y'], z=p['z'], yaw=p['yaw'], pitch=p.get('pitch', 0.0)) for p in S.props], open(a.dump, 'w'), indent=1)

if a.write:
    if probs: sys.exit('not written: fix the problems first')
    mp, n = S.write(F_)
    print(f'wrote {n} objects to {mp}')
