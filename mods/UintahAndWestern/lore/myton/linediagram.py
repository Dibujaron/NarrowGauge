"""Straight-line diagram of the Myton terminal. The system diagram is ../linediagram_system.py.
usage (from the mod folder): python lore/myton/linediagram.py"""
import os, math
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
RED, BLUE = '#b00000', '#0055aa'
# ---- Myton terminal, schematic ----------------------------------------------------------
from matplotlib.patches import Ellipse
W, Hh, XL, YL = 22, 12, (-1, 122), (-7.3, 4.8)
fig, ax = plt.subplots(figsize=(W, Hh), dpi=100); fig.subplots_adjust(0.01, 0.01, 0.99, 0.99)
K = (Hh / (YL[1] - YL[0])) / (W / (XL[1] - XL[0]))      # inches per y unit / inches per x unit
def L(pts, c='k', w=1.6, ls='-'):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=w, ls=ls, solid_capstyle='round', solid_joinstyle='round')
def lab(x, y, t, **k): ax.text(x, y, t, fontsize=k.pop('fs', 9), **k)
def bldg(x, y, w, h, t, fc='#f2e2b0', ec='k', **k):
    ax.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec=ec, lw=k.pop('lw', 1))); lab(x + w / 2, y + h / 2, t, ha='center', va='center', **k)
PUR, ORG = '#7a3db8', '#d07000'
# main line: south (Wellington) at left, north (the Bridge) at right
L([(0, 0), (100, 0)], RED, 3.5); lab(0, 0.3, "< Main line to Wellington (MP 0)", color=RED, fontweight='bold')
# River Branch and the River Jct wye. The branch leg leaves the A-D track, so trains between the wye and the yard stay
# off the main; the Wellington leg joins the main (author, 2026-12-09). Tail beside the branch.
L([(5, 0), (11, -1.8), (11, -4.5)], BLUE, 2.5); L([(16, -0.5), (11, -1.8)], BLUE, 2.5)
L([(11, -2.2), (10.3, -2.6), (10.3, -3.6)], BLUE, 1.6)                        # wye tail beside the branch
lab(10.1, -3.6, 'wye tail, 320 m:\nturns a whole train', fs=7.5, color=BLUE, ha='right', va='bottom')
lab(7.6, -1.3, 'River Jct\n(wye)', fs=9, fontweight='bold', ha='right', va='center', color=BLUE)
lab(11.6, -2.3, "Myton's turning\nfacility: engines\nand whole trains", fs=7.5, color=BLUE, va='top')
lab(11.4, -4.3, 'River Branch v\nto Theodore, Tabiona, Hanna', color=BLUE, fontweight='bold', va='bottom')
# passing / arrival-departure track: double-ended, from just south of River Jct, with crossovers to the main mid-way
L([(12, 0), (14, -0.5), (64, -0.5), (67, 0)], RED, 2)
L([(41, 0), (42.5, -0.5)], RED, 1.6); L([(45.5, -0.5), (47, 0)], RED, 1.6)
lab(44, 0.25, 'crossovers', fs=7.5, color=RED, ha='center', va='bottom')
lab(32, -0.45, 'Passing track / arrival-departure', fs=8, color=RED, ha='center', va='bottom')
# yard: ladders off the passing track
NT = 6; ys = [-1.0 - 0.45 * k for k in range(NT)]
Ls, Le = (26, -0.5), (26 + 1.2 * NT, ys[-1]); Ns, Ne = (62, -0.5), (62 - 1.2 * NT, ys[-1])
L([Ls, Le]); L([Ns, Ne])
for k, y in enumerate(ys):
    t = (y + 0.5) / (ys[-1] + 0.5)
    xa = Ls[0] + t * (Le[0] - Ls[0]); xb = Ns[0] + t * (Ne[0] - Ns[0])
    L([(xa, y), (xb, y)]); lab((xa + xb) / 2, y + 0.03, f'Yard {k+1}', fs=7.5, ha='center', va='bottom', color='0.35')
lab(44, ys[-1] - 0.55, 'CLASSIFICATION YARD: 6 tracks, about 600 m clear', ha='center', fontweight='bold')
# yard lead (switching from the town end)
L([(Ns[0], -0.5), (Ns[0] + 2, -1.0)]); L([(Ns[0] + 2, -1.0), (70, -1.0)])
lab(62.5, -1.35, 'Yard lead', fs=8)
# industry spur off the yard lead, along the south (left) edge of town
L([(66, -1.0), (68.3, -1.9), (68.3, -3.6)], PUR); lab(68.6, -3.55, 'industry spur', fs=7.5, color=PUR, rotation=90, va='bottom')
bldg(64.5, -2.6, 3.4, 0.6, 'Flour mill', fs=7.5); bldg(64.5, -3.5, 3.4, 0.6, 'Stockyard', fs=7.5)
# engine terminal and shops: one compact group (EBT Rockhill Furnace, Chama), west of the yard's south ladder, off one
# engine lead from the A-D track at River Jct. Service track and ready track into the turntable; shop ladder beside.
SHOPC = (0.95, 0.89, 0.69, 0.8)
L([(17.5, -0.5), (19, -4.6), (26, -4.6)], ORG, 2); lab(18.6, -3.2, 'engine lead', fs=7.5, color=ORG, ha='left')
lab(22.5, -4.55, 'ash pit, coal, water, sand', fs=7, ha='center', va='bottom')
L([(19.6, -4.6), (20.4, -4.85), (26, -4.85)], ORG, 1.4); lab(23, -4.9, 'ready track', fs=7, color=ORG, va='top')
tx, ty, tr = 27.0, -4.72, 1.4
ax.add_patch(Ellipse((tx, ty), tr, tr / K, fc=ORG, ec='k', lw=0.8)); lab(tx, ty, 'TT', ha='center', va='center', fs=7, color='white', fontweight='bold')
for a in (-25, 0, 25):
    r = math.radians(a); dx, dy = math.cos(r), math.sin(r) / K
    L([(tx + 0.5 * tr * dx, ty + 0.5 * tr * dy), (tx + 2.6 * dx, ty + 2.6 * dy)], ORG, 1.3)
lab(tx + 2.8, ty, 'Roundhouse,\n3 stalls', ha='left', va='center', fontweight='bold', fs=8)
L([(20.6, -4.85), (21.4, -5.4), (27.5, -5.4)], ORG, 1.4)                      # shop ladder: back shop
bldg(23, -5.5, 3.6, 0.22, 'Back shop', fc=SHOPC, fs=7.5)
for k in range(2):                                                            # car shop
    L([(21.4 + 0.4 * k, -5.4), (22 + 0.4 * k, -5.65 - 0.2 * k), (27.5, -5.65 - 0.2 * k)], ORG, 1.4)
bldg(23.4, -5.95, 3.6, 0.4, 'Car shop', fc=SHOPC, fs=7.5)
for k in range(2):                                                            # MoW tracks, about 5 cars each
    L([(21.4 + 0.4 * (k + 2), -5.4), (22 + 0.4 * (k + 2), -6.25 - 0.2 * k), (27, -6.25 - 0.2 * k)], PUR, 1.4)
lab(27.2, -6.35, 'MoW tracks (2 x 5 cars)', fs=7.5, color=PUR, va='center')
# town end: house track (east), freight house, team track; depot (west)
# east side, facing the town across the tracks: house track with freight house, team track, lumber & coal
L([(70.5, 0), (72, 0.7), (86, 0.7), (87.5, 0)], PUR); bldg(72.2, 0.9, 4.5, 0.6, 'Freight house', fs=7.5); lab(77.3, 0.85, 'Team track', fs=7.5)
bldg(81.5, 0.9, 4.5, 0.6, 'Lumber & coal', fs=7.5)   # house track is double-ended
# west side: station track and depot, with the town behind them
L([(71, 0), (72.5, -0.5), (80.5, -0.5), (82, 0)], RED, 2); lab(76.5, -0.45, 'Station track', fs=7.5, color=RED, ha='center', va='bottom')
bldg(74, -1.3, 5, 0.5, 'DEPOT', fc='#f6f0dc', ec=RED, lw=1.5, fs=8, fontweight='bold', color=RED)
ax.add_patch(plt.Rectangle((70, -3.6), 18, 2.0, fc='none', ec='0.4', ls='--', hatch='..', lw=0.8))
lab(79, -2.6, 'town of Myton', fs=10, style='italic', color='0.3', ha='center', va='center')
# the Bridge, then one line north; Lake Fork Jct
ax.add_patch(plt.Rectangle((89, -0.45), 4, 0.9, fc='#9cc3ff', ec='none')); L([(89, 0), (93, 0)], RED, 6)
lab(91, -0.6, 'THE BRIDGE\nDuchesne River', ha='center', va='top', fs=8, fontweight='bold', color='#2a6fdb')
L([(93, 0), (112, 0)], RED, 3.5)
L([(100, 0), (104, -1.6), (110, -1.6)], BLUE, 2.5)
lab(100, -0.35, 'Lake Fork Jct', fs=9, fontweight='bold', ha='right', va='top')
lab(108, 0.35, 'Vernal Subdivision >  Roosevelt, Fort Duchesne, Vernal, Dyer', color=RED, fontweight='bold', va='bottom', ha='center', fs=8.5)
lab(110.3, -1.6, 'Mountain Home\nBranch >', color=BLUE, fontweight='bold', va='center')
lab(1, 4.3, "MYTON, MP 117: terminal schematic", fs=15, fontweight='bold')
lab(1, 3.75, 'South (Wellington) at left, north (the Bridge) at right. East side above the main line, west side below.\n'
             'Not to scale: see plan-yard.jpg for the surveyed layout. House track double-ended; the industry spur (flour mill, stockyard) is worked off the yard lead.', fs=9, color='0.3', va='top')
ax.set_xlim(*XL); ax.set_ylim(*YL); ax.axis('off')
fig.savefig(os.path.join(HERE, 'line-diagram-myton.png'))
