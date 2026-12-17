"""Sawmill terminals for the logging districts (punchlist 61, 62, 49; author 2026-12-16: "a significant operation ...
a small yard there as the line terminus ... Look at East Whittier").

usage (from the mod folder): python lore/sawmills/plan.py SITE
Writes lore/sawmills/<dir>/plan.json (the mill's tracks, for tools/yard_to_map.py --site <site>) and
lore/sawmills/<dir>/engine.json (the engine track, its own site --site <site>e, so the engine-service milestone builds
it on its own), and prints the layout.

The layout, as East Whittier's mill (its Map.json: logs in on R1, lumber out on SO1/SO2), on a straight stretch of the
branch, all on one side of it (`side`, +1 right looking up the line), between two switches on the line's own nodes:
- a ladder at node k_a (down the line) and one at node k_b (up the line), the two yard tracks double-ended between them
  at 4.5 and 9 m: the logging trains' terminal and run-around;
- off the down ladder, two lumber tracks (SO1 at 13.5 m, SO2 at 18 m), single-ended, toward the mill, with the lumber
  sheds beyond SO2 (their platforms on its side);
- off the up ladder, the log track R1 at 13.5 m, single-ended, back toward the mill, along the log pond;
- the mill between the sheds and the pond, across the strip, its jack ladder running up-line out of it into the pond;
  the burner beyond it;
- on the other side of the line, the engine track: one switch on node k_e, running down the line, a stub with the coal conveyor and the
  one-stall enginehouse over its end. Water is a tower beside the line (lore/engine-service.json), for through trains too.
No place-specific rules: a site is its line, its nodes and its side; the ground decides nothing here, the yard tool
grades the tracks on it and roadbed.py carves them.
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from trackgeom import Path, point_on, ladder, join, turnout_to_offset

SITES = {
    # Hanna, near the end of the Tabiona Branch (rv, straight at 315 deg from km 73.9 to 75.1). Since 2026-12-17
    # (punchlist 71b, author: "It may need to relocate to be closer to the creek, for the log pond") on the south-west
    # side, toward the creek (180-240 m off, 5-6 m down; the old site was on the bench north-east): the frame runs down
    # the line (k_a at 74.75, k_b at 74.30), so side +1 is south-west. A small creekside mill (71c): one yard track, the
    # chip and lumber tracks, one shed, the small mill, its pond fed by a millrace from the creek (scenery.py). The engine
    # track across the line on the old mill ground, down the line from 74.25.
    'ha': dict(dir='hanna', name='Hanna', company='Hanna Lumber Co.', line='rv', k_a=74750, k_b=74300, side=1, k_e=74250,
               e_dir=1, yard=[4.5], sheds=1, hl=13.0, logs='pond'),
    # Mountain Home's mill up the Moon Lake line where the timber is (punchlist 62: mu km 14.7-19 has 12-62% trees, 0-7%
    # from Mountain Home to km 13): the straight at 318.7 deg from km 15.36 to 16.96, past the Moraine Spur junction
    # (15.24); the mill on the broad flat north-east of the line, the engine track off the up end (e_dir 1), south-west.
    # The big dry-deck mill (71c, 70: the nearest creek is 1 km off and 40 m down): two yard tracks, three sheds, the
    # large mill, logs decked along R1.
    'mt': dict(dir='mountainhome', name='Mountain Home', company='Rhoades Lumber Co.', line='mu', k_a=15500, k_b=16050,
               side=1, k_e=16100, e_dir=1, yard=[4.5, 9.0], sheds=3, shed_gap=30.0, hl=24.0, logs='deck'),
}

a = sys.argv[1]; C = SITES[a]
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); N = M['graph']['nodes']
def node(k):
    ks = [n for n in N if n.startswith(f"N-{C['line']}-") and n.endswith(f'-{k:06d}')]
    assert len(ks) == 1, (k, ks); return ks[0]
ka, kb, ke = node(C['k_a']), node(C['k_b']), node(C['k_e'])
pa, pb, pe = (np.array([N[k]['position'][0], N[k]['position'][2]]) for k in (ka, kb, ke))
B = math.degrees(math.atan2(*(pb - pa))) % 360
for k in (ka, kb, ke):                                     # the line must be straight here, on this bearing
    y = N[k]['rotation'][1]; assert min(abs((y - B + 180) % 360 - 180), abs((y - B) % 360 - 180)) < 0.2, (k, y, B)
U = np.array([math.sin(math.radians(B)), math.cos(math.radians(B))]); RT = np.array([U[1], -U[0]])
sd = C['side']
L_ab = float(np.hypot(*(pb - pa)))
LINE = Path(*pa, B, '', 'main').straight(L_ab + 50)
def P(s, off): return tuple(pa + U * s + RT * off * sd)
tracks, features = [], []
def T(p): tracks.append(p); return p
def F(name, x, z, b=0.0, w=0, l=0): features.append((name, x, z, b, w, l))
nm = C['name']

# ---- the mill's tracks ----
# offsets out from the line: the yard tracks, then the chip track C1 and the lumber track SO1 off the down ladder, the
# log track R1 off the up ladder at the chip track's offset (the two stubs end 8 m apart)
R, FROG = 80.0, 9.5
YD = C['yard']; ny = len(YD); OC = YD[-1] + 4.5; OL = OC + 4.5; OR = OC
lead_a, sa = ladder(LINE, 0.0, [sd * o for o in YD + [OC, OL]], R, FROG)
lead_b, sb = ladder(LINE, L_ab, [sd * o for o in YD + [OR]], R, FROG, reverse=True)
for k_ in range(ny):
    T(join(sa[k_], sb[k_], f'{nm} mill: yard {k_ + 1}', 'yard'))
def s_of(p): return float((np.array(p) - pa) @ U)
def stub(start, name, s_end):
    p = T(Path(*start.pts[0], start.verts[0][2], name, 'spur'))
    p.pts = list(start.pts); p.verts = list(start.verts); p.b = start.b
    return p.straight(abs(s_end - s_of(start.end)))
# the strip, up from the down ladder: the sheds along SO1, the mill across the strip, then the pond (or log deck)
s_par_l = s_of(sa[ny + 1].end)                              # where SO1 runs parallel
NS, HL, SG = C['sheds'], C['hl'], C.get('shed_gap', 0.0)
# the sheds from just past SO1's turnout, SG apart (Mountain Home: author 2026-12-17, "about half as dense on the same
# length of track ... and then have more lumber track"), then the mill
s_mill = s_par_l + 6 + 30 * NS + SG * (NS - 1) + 22
s_r1 = s_of(sb[ny].end)
s_pond0, s_pond1 = s_mill + 18.0, min(s_r1 - 4.0, s_mill + 18.0 + 130.0)
assert s_mill + 12 < s_r1, 'no room for R1 between the mill and the up ladder'
# the chip track and the log track are one track through between the ladders (punchlist 72a, author 2026-12-17: "the one
# under the loader doesn't have anywhere to push its cars when they're full"): gondolas load under the chip bin at the
# mill's end wall, log cars unload along the pond or deck past it
cr = T(join(sa[ny], sb[ny], f'{nm} mill: chip and log track R1', 'yard'))
so1 = stub(sa[ny + 1], f'{nm} mill: lumber track SO1', s_mill - 12)
lead_a.name, lead_b.name = f'{nm} mill: ladder (down)', f'{nm} mill: ladder (up)'
lead_a.kind = lead_b.kind = 'yard'
T(lead_a); T(lead_b)
# features (bearing: the strip's, B; the props are turned by lore/sawmills/scenery.py)
m_off = OL + 5 + HL                                         # the mill's track-side end wall 5 m past SO1
for i in range(NS):
    F(f'{nm} mill: lumber shed {i + 1}', *P(s_par_l + 6 + 15 + i * (30 + SG), OL + 7.9), B, 30, 10)
F(f'{nm} mill: mill', *P(s_mill, m_off), B, 14, 2 * HL)
F(f'{nm} mill: chip bin', *P(s_mill, OC), B, 5, 5)
if C['logs'] == 'pond':
    F(f'{nm} mill: log pond', *P((s_pond0 + s_pond1) / 2, OR + 5 + 15), B, s_pond1 - s_pond0, 30)   # water's edge 5 m from R1, for the log dump
else:
    F(f'{nm} mill: log deck', *P((s_mill + 14 + s_r1 - 8) / 2, OR + 2.6), B, s_r1 - 8 - (s_mill + 14), 7)   # the decks' track-side foot 2.6 m from R1
F(f'{nm} mill: burner', *P(s_mill - 10, m_off + HL + 13), B)

# ---- the engine tracks, their own site ----
# as East Whittier's coal conveyor (base map: its origin over the engine track, the hopper track 17 m out on its +Z
# side; punchlist 70, author 2026-12-17: "The coalveyor blocks the mainline. Also nowhere to put coal hoppers to load
# it ... those need a spur"): a ladder off the line, the engine track 8 m out and the coal track (the lead curving back)
# 25 m out, both single-ended, running away from the mill's throat; the conveyor on the engine track 10 m into the coal
# track's straight, the one-stall house over the engine track's end beyond it.
s_e = float((pe - pa) @ U)
ER, EF, OE, OK = 55.0, 20.0, 8.0, 25.0
EB = Path(*pe, B, '', 'main').straight(10)
rev = C.get('e_dir', -1) < 0
lead_e, se = ladder(EB, 0.0, [-sd * OE, -sd * OK], ER, EF, reverse=rev)
ue = -U if rev else U
def a_of(p): return float((np.array(p) - pe) @ ue)           # along the engine tracks from their switch
a_conv = a_of(se[1].end) + 10.0
def estub(start, name, a_end):
    p = Path(*start.pts[0], start.verts[0][2], name, 'engine')
    p.pts = list(start.pts); p.verts = list(start.verts); p.b = start.b
    return p.straight(a_end - a_of(start.end))
eng = estub(se[0], f'{nm} engine track (coal conveyor, enginehouse)', a_conv + 8.0 + 26.0)
coal = estub(se[1], f'{nm} engine track: coal spur', a_conv + 14.0)
lead_e.name, lead_e.kind = f'{nm} engine track: ladder', 'engine'
L_eng = eng.length()
def m_on(p, a_):                                            # metres along a track to the point at a_ along
    q = np.array(p.pts); m = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    return float(np.interp(a_, [a_of(x) for x in q], m))
CONV_M = m_on(eng, a_conv)

# heights: every track level across with the line, at the line's own height at the same distance along it (node y,
# the frame the yard tool and the line share), so the yard is one bench on the line's grade
_ln = [(float((np.array([n['position'][0], n['position'][2]]) - pa) @ U), n['position'][1]) for k_, n in N.items()
       if k_.startswith(f"N-{C['line']}-") and abs(float((np.array([n['position'][0], n['position'][2]]) - pa) @ RT)) < 0.5]
_ln.sort(); _ls, _lh = np.array(_ln).T
def h_at(s_): return float(np.interp(s_, _ls, _lh))
# (not one even grade between the ladders: at Hanna the line is on a vertical curve, 1.7% then 0.5%, and an even yard
# sat 1.4 m under the main 4.5 m away. On the line's own profile there is no step; its 2-2.4% at most is within the
# terminals' tolerance.)
def profile(p):
    q = np.array(p.pts); m = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    return [[round(float(mm), 2), round(h_at(s_of(pt)), 3)] for mm, pt in zip(m, q)]

def dump(path, trks, feats, switches):
    json.dump({'tracks': [{'name': p.name, 'kind': p.kind, 'points': [[round(x, 2), round(z, 2)] for x, z in p.pts],
                           'verts': [[round(x, 3), round(z, 3), round(b % 360, 4)] for x, z, b in p.verts],
                           'profile': profile(p)} for p in trks],
               'features': [{'name': f[0], 'x': round(float(f[1]), 1), 'z': round(float(f[2]), 1), 'bearing': round(float(f[3]), 1), 'w': f[4], 'l': f[5]} for f in feats],
               'switches': switches}, open(path, 'w'), indent=1)
d = os.path.join(HERE, C['dir'])
dump(os.path.join(d, 'plan.json'), tracks, features, [ka, kb])
dump(os.path.join(d, 'engine.json'), [lead_e, eng, coal], [(f'{nm} engine track: enginehouse', *eng.end, B, 7, 24),
     (f'{nm} engine track: coal conveyor', *point_on(eng, CONV_M)[:2], B, CONV_M, 17)], [ke])
for p in tracks + [lead_e, eng, coal]:
    print(f'{p.name:50s} {p.length():6.1f} m  s {s_of(p.pts[0]):6.1f} -> {s_of(p.end):6.1f}  off {((np.array(p.end) - pa) @ RT) * sd:5.1f}')
print(f'mill at s {s_mill:.0f}; pond s {s_pond0:.0f}-{s_pond1:.0f}; ladders at {ka} (s 0) and {kb} (s {L_ab:.0f}); engine switch {ke} (s {s_e:.0f}), engine track {L_eng:.0f} m, conveyor at {CONV_M:.1f} m on it, coal spur {coal.length():.0f} m')
