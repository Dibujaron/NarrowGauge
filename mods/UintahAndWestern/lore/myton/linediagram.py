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
# River Branch: leaves the south throat on the west side at River Jct, with a wye, and runs off the bottom of the sheet
L([(14, 0), (17, -1.0), (17, -4.5)], BLUE, 2.5); L([(20, 0), (17, -1.0)], BLUE, 2.5)
lab(17, 0.3, 'River Jct (wye)', fs=9, fontweight='bold', ha='center', va='bottom', color=BLUE)
lab(17.4, -4.3, 'River Branch v\nto Theodore, Tabiona, Hanna', color=BLUE, fontweight='bold', va='bottom')
# passing / arrival-departure track
L([(21, 0), (24, -0.5), (64, -0.5), (67, 0)], RED, 2)
lab(44, -0.45, 'Passing track / arrival-departure', fs=8, color=RED, ha='center', va='bottom')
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
# engine terminal: west of the yard (below), off the outside yard track
L([(54, ys[-1]), (51, -4.8), (44.2, -4.8)], ORG, 2); lab(48.5, -4.7, 'coal, water, sand', fs=7.5, ha='center', va='bottom')
tx, ty, tr = 42.6, -4.8, 1.6
ax.add_patch(Ellipse((tx, ty), tr, tr / K, fc=ORG, ec='k', lw=0.8)); lab(tx, ty, 'TT', ha='center', va='center', fs=7.5, color='white', fontweight='bold')
for a in range(-30, 31, 15):
    r = math.radians(-90 - a); dx, dy = math.cos(r), math.sin(r) / K
    L([(tx + 0.5 * tr * dx, ty + 0.5 * tr * dy), (tx + 3.2 * dx, ty + 3.2 * dy)], ORG, 1.3)
lab(tx + 1.2, ty - 3.4 / K - 0.1, 'Roundhouse, 5 stalls', ha='left', va='top', fontweight='bold')
# shop track from the turntable, out to a shop lead from the yard's south end (the shops don't depend on the turntable)
L([(tx - tr / 2, ty), (31.5, ty), (34.5, ys[-1])], ORG, 2); lab(31.3, -4.1, 'shop lead', fs=7.5, color=ORG, ha='right')
L([(40.8, ty), (39.8, -5.45), (34.2, -5.45)], ORG, 1.6)      # back shop track 2
SHOPC = (0.95, 0.89, 0.69, 0.8)
bldg(34.4, -5.75, 5.6, 1.25, 'BACK SHOPS\nheavy\nrepairs', fc=SHOPC, fs=7.5, fontweight='bold')
L([(31.5, ty), (24.5, ty)], ORG, 1.6); L([(30.5, ty), (29.5, -5.4), (24.5, -5.4)], ORG, 1.6)   # car shop tracks
bldg(24.3, -5.65, 5, 1.1, 'Car shop\ncar repairs', fc=SHOPC, fs=7.5)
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
