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
- the flue climbs from the furnace building's north end up the step to the stack;
- the 2 ft slag line out of the tapping shed to the slag bank north-west of the works, its dinky's shed on a spur;
- the blower and power house on the flat north-west of the furnace building, the office at the end of the street.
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
put('furnace', FU, FV, BU + 180, 'Blast-furnace building', 1658.0, clear=-1.0)            # the 2 ft slag line runs through its tapping shed
put('converter', 120.0, 91.0, BU + 180, 'Converter shed', 1657.8)
put('roaster', 72.0, 28.0, BU + 180, 'Roaster house', None)
BIU, BIV = 55.0, 50.0
put('bins', BIU, BIV, BU + 180, 'Ore bins', FEED)
# feed-floor bridges: from the bins' deck edge (Blender x 10.3) to the furnace's landing (Blender x -11.2), level
v0, v1 = BIV + 10.3, FV - 10.0 - 1.2
BR_L = round(v1 - v0, 2)
for i, d in enumerate((-22.0, 0.0, 22.0)):                                 # the furnace's feed doors (Blender y)
    put('bridge-20', FU + d, v0, BV + 180.0, f'Feed-floor bridge {i + 1}', FEED)
# track hopper (author, 2026-12-13: "once you shove one car in there, you can't really get it out past the other
# loads"): a drive-through house at the start of the ore track's straight, open at both ends, the rest of the straight
# (~100 m to the bumper) its tail. Hoppers are shoved through one at a time over the pits, the empties going on out of the
# far end; then the string of empties is pulled back out. (The game unloads every car on the span at once; this is so the
# scene reads right.)
TP = S.track.P[:, [0, 2]] - A0
near = (np.abs(TP @ V - 5.0) < 4.0) & (TP @ U > 100.0) & (TP @ U < 220.0) & np.array(['-sm-' in k for k in S.track.sid])
U_BUMP = float((TP @ U)[near].max())
_pl0 = json.load(open(os.path.join(HERE, 'plan.json')))
_ore = [t for t in _pl0['tracks'] if t['name'] == 'Smelter lead and ore trestle'][0]
_ov = np.array(_ore['verts']); TB = float(_ov[-1][2])                     # the straight's bearing (148.5; the frame's 149.3)
_s0 = _ov[-2][:2]; _su = float((_s0 - A0) @ U)                            # where the straight starts (u 39.6)
HU = _su + 2.0 + 10.0                                                      # the house 2 m into the straight
_tb = np.array([math.sin(math.radians(TB)), math.cos(math.radians(TB))])
hp = _s0 + _tb * ((HU - _su) / float(_tb @ U))                             # on the track's centreline at u = HU
HV = float((hp - A0) @ V)
rail = float(S.track.dist(hp)[1][0][1])                                    # the rail's height there
put('hopper', 0, 0, 0, 'Track-hopper house', rail, clear=-1.0)
S.props[-1].update(x=float(hp[0]), z=float(hp[1]), yaw=TB % 360)
_q = S.props[-1]; _lo, _hi = _q['lo'], _q['hi']
_q['poly'] = np.array([rot(a_, b2, _q['yaw']) for a_, b2 in ((_lo[0], _lo[1]), (_hi[0], _lo[1]), (_hi[0], _hi[1]), (_lo[0], _hi[1]))]) + [_q['x'], _q['z']]
# conveyor gallery: square off the house's downhill wall (4.5 m off the track) at floor (rail) level, straight across to
# the uphill wall of the conveyor house on top of the bins (2 m off their centreline), floor 9.2 above the bins' deck.
_tn = np.array([_tb[1], -_tb[0]])
if _tn @ V < 0: _tn = -_tn
g0 = hp + _tn * 4.5
g1 = g0 + V * ((BIV - 2.0) - float((g0 - A0) @ V))
gy0 = rail; gy1 = FEED + 9.2
GL = float(np.hypot(*(g1 - g0))); GR = gy1 - gy0
GH = brg(*(g1 - g0))
G_SHEAR = 1.0 / math.tan(math.radians(BU - GH))                            # top end on the conveyor house wall (along U): ~0
G_SHEAR0 = 1.0 / math.tan(math.radians(TB - GH))                           # low end on the hopper house wall (along the track)
G_AT = float((g1 - A0) @ U) - BIU                                         # the bins' --gallery-at (Blender y = u - centre)
gp = S.prop(WS + 'gallery', float(g0[0]), float(g0[1]), (GH + 180.0) % 360, label='Conveyor gallery', folder=F_,
            clear=1.0, y=gy0, pad=False)
gp['group'] = 'works'

# ---- the slag bank, the dinky's shed and the copper house (author, 2026-12-13) ------------------------------------------
# Slag is the plant's waste: tapped into pots under the furnace building's shed, it goes out on the smelter's own 2 ft
# line, real game track (plan.py, 'Smelter slag line, 2 ft'; no cars on it until there is 2 ft equipment), out of the
# shed's north-west end and up an incline onto the slag bank in the strip between the bluff and the Rio Grande, where
# it fans into tipping tracks. The bank is ground (tools/pit_dig.py, plan.json "pit"); its slag skin is one model made
# for this site, in world metres about BANK_O (Western Structures smelter_yard.py --kind bank), at yaw 180.
# The copper (blister copper pigs from the converters) goes out by rail: the copper house stands on a dock at car-floor
# height on the Rio Grande plant track (plan.py, 'Smelter plant track').
def frame_uv(p): q = np.array(p) - A0; return float(q @ U), float(q @ V)
_pl = json.load(open(os.path.join(HERE, 'plan.json')))
def _box(q):                                                                 # a prop's footprint after moving it by hand
    lo_, hi_ = q['lo'], q['hi']
    q['poly'] = np.array([rot(a_, b2, q['yaw']) for a_, b2 in ((lo_[0], lo_[1]), (hi_[0], lo_[1]), (hi_[0], hi_[1]), (lo_[0], hi_[1]))]) + [q['x'], q['z']]
BANK_O = (-58200.0, -71960.0, 1658.0)
put('bank', 0, 0, 0, 'Slag bank', BANK_O[2], clear=-1.0)
S.props[-1].update(x=BANK_O[0], z=BANK_O[1], yaw=180.0); _box(S.props[-1])
# the dinky's shed at the end of its spur: door face 12.6 m short of the spur's end (bumper inside), track in along -Z
_se = [t for t in _pl['tracks'] if t['name'] == 'Smelter slag line, engine shed spur'][0]
_sep = np.array(_se['points']); _seb = _se['verts'][-1][2]; _sed = np.array([math.sin(math.radians(_seb)), math.cos(math.radians(_seb))])
_door = _sep[-1] - 12.6 * _sed
put('dinkyshed', 0, 0, 0, 'Slag line engine shed (2 ft)', _se['profile'][-1][1], clear=-1.0)
S.props[-1].update(x=float(_door[0]), z=float(_door[1]), yaw=(_seb + 180.0) % 360); _box(S.props[-1])
# the blower and power house: on the flat north-west of the furnace building, beyond the slag line (its blast main runs
# to the furnaces' tuyeres); long side along the works, windows (-X) toward the slag line, boilers toward the Rio Grande
put('blower', 2.0, 128.0, BU, 'Blower and power house', 1658.3, clear=2.0)   # yaw BU: windows (-X) uphill
# the office: where the smelter street from the town ends, its porch (-X) facing down the street
OF = np.array([-57952.0, -72214.0])
of = S.prop(WS + 'office', float(OF[0]), float(OF[1]), 210.0, label='Smelter office', folder=F_, clear=2.0, pad=False)
of['group'] = 'works'

# copper house: on the plant track, between the furnace building's south-east end and the converter shed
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
print(f'bumper at u {U_BUMP:.1f}; bridges {BR_L:.2f} m; hopper house at u {HU:.1f} (tail to the bumper {U_BUMP - HU - 10:.0f} m); gallery {GL:.2f} m rising {GR:.2f} m from {gy0:.2f}, end shear {G_SHEAR:.3f}, start shear {G_SHEAR0:.3f}, bins --gallery-at {G_AT:.2f}; flue {N_SEG} x {SEG:.2f} m, '
      f'floor {yy[0]:.2f} -> {yy[-1]:.2f}; stack on {ys:.2f}')
for p in S.props:
    if p['id'].endswith(('flue-12', 'bridge-20')): continue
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
