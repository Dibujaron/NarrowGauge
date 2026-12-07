"""Straight-line diagrams: the U&W system, and the Corona terminal.
usage (from the mod folder): python lore/corona/linediagram.py"""
import os, math
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- the system ------------------------------------------------------------------------------
# (km, elev, name, kind) from nine-mile-route.md; kind: T terminal, S station, P passing siding,
# s spur/short siding, X summit
MAIN = [(0, 1650, "Ewing's Forge", 'T'), (4, 1680, 'Coal Creek flats', 'P'), (8, 1710, 'Foot of Soldier Cr.', 'S'),
        (10, 1730, 'Fish Creek', 'P'), (18, 1930, 'Bitter Creek bench', 'P'), (20.5, 1980, 'Pine Canyon', 's'),
        (24.5, 2145, 'upper Soldier Cr.', 'P'), (29.4, 2210, 'Soldier Cr. bench', 'P'), (32, 2275, 'Soldier Cr. summit', 'X'),
        (38, 2105, 'Minnie Maud', 'S'), (40, 2080, 'Big Sulphur Cyn', 'P'), (43.5, 2020, 'Cow Canyon', 's'),
        (48, 1940, 'Sheep Canyon', 'P'), (54, 1860, 'Argyle Creek', 'S'), (55.3, 1850, 'Harmon Canyon', 's'),
        (57.5, 1825, 'Trail Canyon', 's'), (60, 1805, 'Currant Canyon', 'P'), (64.3, 1765, 'Gate Canyon Jct', 'S'),
        (71.5, 2005, 'The hairpin', 'P'), (77, 2177, 'Gate Canyon summit', 'X'), (84, 2110, 'Fivemile Canyon', 'P'),
        (88.5, 2030, 'Horner Knoll', 's'), (101, 1740, 'Gilsonite Draw', 'S'), (103, 1715, '', 'P'),
        (109, 1610, 'South Myton Bench', 's'), (113, 1615, '', 'P'), (117, 1550, "Corona", 'T')]
NOTES = {"Ewing's Forge": 'D&RGW interchange, smelter,\nEwing Loco Works', 'Foot of Soldier Cr.': 'helpers on, wye, water',
         'Soldier Cr. summit': 'helpers off, wye', 'Gate Canyon Jct': 'helper base,\nengine house, wye',
         'Gate Canyon summit': 'helpers off, wye', "Corona": 'yard, shops,\nengine terminal'}
NOTE_DX = {"Corona": -3, 'Foot of Soldier Cr.': 4, "Ewing's Forge": -1}
BRANCHES = [  # (name, length km, [(km, name, kind)], row y, style)
    ('Vernal line', 58, [(21, 'Fort Duchesne', 'S'), (58, 'Vernal', 'T')], 1.0, 'main'),
    ('Copper branch (from Vernal)', 65, [(21, 'foot of the Uinta front', 'P'), (37, 'top of the front', 'P'),
                                         (60, 'Bullionville', 's'), (65, 'Dyer', 'T')], 2.2, 'branch'),
    ('Roosevelt - Whiterocks branch', 37, [(15, 'Roosevelt', 'S'), (37, 'Whiterocks', 'T')], -1.0, 'branch'),
    ('Theodore branch', 31, [(10, 'Bridgeland', 'S'), (31, 'Theodore', 'T')], -2.0, 'branch'),
    ('Timber branch (option)', 62, [(15, 'Upalco', 's'), (28, 'Altamont', 'S'), (45, 'Mountain Home', 's'), (62, 'Moon Lake', 'T')], -3.0, 'option')]

def stn(ax, x, y, name, kind, color, above=True, note=None, fs=7.5, dx=0):
    if kind in ('T', 'S'):
        ax.add_patch(FancyBboxPatch((x - 0.9, y - 0.09), 1.8, 0.18, boxstyle='round,pad=0.02', fc='white', ec=color, lw=1.4, zorder=4))
    elif kind == 'P':
        ax.plot([x - 1.6, x - 1.0, x + 1.0, x + 1.6], [y, y + 0.11, y + 0.11, y], color=color, lw=1.0, zorder=3)
    elif kind == 's':
        ax.plot([x - 0.8, x + 0.4], [y, y + 0.09], color=color, lw=1.0, zorder=3)
    elif kind == 'X':
        ax.plot(x, y + 0.16, marker='^', color='k', ms=6, zorder=4)
    if name:
        w = 'bold' if kind in ('T', 'S', 'X') else 'normal'
        ax.text(x, y + (0.2 if above else -0.2), name, rotation=55 if above else -55, fontsize=fs, fontweight=w,
                ha='left' if above else 'left', va='bottom' if above else 'top', rotation_mode='anchor')
    if note:
        ax.text(x + dx, y - 0.25, note, fontsize=6.5, ha='center', va='top', style='italic', color='0.25')

fig = plt.figure(figsize=(22, 13), dpi=100)
ax = fig.add_axes([0.02, 0.36, 0.96, 0.6]); pr = fig.add_axes([0.045, 0.05, 0.505, 0.24])
RED, BLUE = '#b00000', '#0055aa'
# main line: km 0..117 on x 0..117, y = 0
ax.plot([0, 117], [0, 0], color=RED, lw=3, solid_capstyle='butt')
for km, el, name, kind in MAIN:
    stn(ax, km, 0, name, kind, RED, True, NOTES.get(name), dx=NOTE_DX.get(name, 0))
ax.text(58, -0.85, 'MAIN LINE  Ewing\'s Forge - Corona, 117 km (73 mi), 3 ft gauge, ruling grade 4% (3% relocation optional)',
        ha='center', fontsize=10, color=RED, fontweight='bold')
# hub and branches: start at x = 117, fan to the right on separate rows
X0 = 117; scale = 0.62
for name, L, stops, y, style in BRANCHES:
    col = RED if style == 'main' else BLUE
    ls = '--' if style == 'option' else '-'
    if name.startswith('Copper'):
        xs = X0 + 3 + 58 * scale                   # from Vernal
        ax.plot([xs, xs], [1.0, y], color=col, lw=2, ls=ls)
    else:
        xs = X0
        ax.plot([X0, X0 + 3], [0, y], color=col, lw=2.6 if style == 'main' else 2, ls=ls)
        xs = X0 + 3
    ax.plot([xs, xs + L * scale], [y, y], color=col, lw=2.6 if style == 'main' else 2, ls=ls)
    ax.text(xs + L * scale + 1.2, y, f'{name}, {L} km', fontsize=9, color=col, va='center', fontweight='bold')
    for km, sn, kind in stops:
        stn(ax, xs + km * scale, y, sn, kind, col, above=(y >= 0), fs=7.5)
ax.text(X0 + 3, 0.55, 'ore trains: Dyer - Vernal - Corona - Ewing\'s Forge (smelter)', fontsize=8, style='italic', color=RED)
ax.set_xlim(-4, X0 + 3 + 123 * scale + 30); ax.set_ylim(-4.2, 3.6); ax.axis('off')
ax.set_title("Uintah & Western Railway: straight-line diagram (not to scale across lines; main line to scale by km)", fontsize=14, loc='left')
leg = [('station', 'T'), ('passing siding', 'P'), ('spur / short siding', 's'), ('summit', 'X')]
for i, (lbl, kind) in enumerate(leg):
    stn(ax, 2 + i * 14, -3.6, '', kind, '0.2'); ax.text(4 + i * 14, -3.6, lbl, fontsize=8, va='center')
# profile
kms = [m[0] for m in MAIN]; els = [m[1] for m in MAIN]
pr.fill_between(kms, 1500, els, color='#e8d9b5'); pr.plot(kms, els, color=RED, lw=2)
for km, el, name, kind in MAIN:
    if kind in ('T', 'X') or name in ('Gate Canyon Jct', 'Minnie Maud', 'Gilsonite Draw'):
        pr.annotate(f'{name}\n{el} m', (km, el), xytext=(0, 8), textcoords='offset points', fontsize=7, ha='center')
pr.set_xlim(-4, 121); pr.set_ylim(1500, 2420); pr.set_xlabel("km from Ewing's Forge"); pr.set_ylabel('m'); pr.grid(alpha=.3)
pr.set_title('Main line profile (station elevations)', fontsize=9, loc='left')
fig.text(0.6, 0.25, "Grades: 4% up Soldier Creek and the Gate Canyon wall, with helpers from the foot of\n"
         "Soldier Creek and from Gate Canyon Jct. The copper branch climbs ~1,370 m to Dyer (~2,990 m);\n"
         "ore runs downhill loaded, under retainers. Branches from Corona are farm lines,\n"
         "easy grades except Roosevelt - Whiterocks (3.5%). Timber branch is an option.", fontsize=9, va='top')
fig.savefig(os.path.join(HERE, 'line-diagram-system.png'))

# ---- Corona terminal, schematic ----------------------------------------------------------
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
# main line: south (Ewing's Forge) at left, north (the Bridge) at right
L([(0, 0), (100, 0)], RED, 3.5); lab(0, 0.3, "< Main line to Ewing's Forge (MP 0)", color=RED, fontweight='bold')
# Theodore branch: leaves the south throat on the west side and runs off the bottom of the sheet
L([(14, 0), (17, -1.0), (17, -4.5)], BLUE, 2.5)
lab(17.4, -4.3, 'Theodore branch v\nto Bridgeland, Theodore', color=BLUE, fontweight='bold', va='bottom')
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
lab(79, -2.6, 'town of Corona', fs=10, style='italic', color='0.3', ha='center', va='center')
# the Bridge and North Junction
ax.add_patch(plt.Rectangle((89, -0.45), 4, 0.9, fc='#9cc3ff', ec='none')); L([(89, 0), (93, 0)], RED, 6)
lab(91, -0.6, 'THE BRIDGE\nDuchesne River', ha='center', va='top', fs=8, fontweight='bold', color='#2a6fdb')
L([(100, 0), (106, 1.6)], RED, 3.5); L([(100, 0), (106, -1.6)], BLUE, 2.5)
lab(100, -0.45, 'North Jct', fs=9, fontweight='bold', ha='center', va='top')
lab(106.3, 1.6, 'Vernal line >\nFort Duchesne, Vernal\n(copper branch to Dyer)', color=RED, fontweight='bold', va='center')
lab(106.3, -1.6, 'Roosevelt - Whiterocks\nbranch >', color=BLUE, fontweight='bold', va='center')
lab(1, 4.3, "CORONA (Myton), MP 117: terminal schematic", fs=15, fontweight='bold')
lab(1, 3.75, 'South (Ewing\'s Forge) at left, north (the Bridge) at right. East side above the main line, west side below.\n'
             'Not to scale: see plan-yard.jpg for the surveyed layout. House track double-ended; the industry spur (flour mill, stockyard) is worked off the yard lead.', fs=9, color='0.3', va='top')
ax.set_xlim(*XL); ax.set_ylim(*YL); ax.axis('off')
fig.savefig(os.path.join(HERE, 'line-diagram-corona.png'))
