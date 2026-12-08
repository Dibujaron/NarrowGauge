"""Straight-line diagram of the whole U&W system, with the main-line profile.
usage (from the mod folder): python lore/linediagram_system.py"""
import os
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
HERE = os.path.dirname(os.path.abspath(__file__))
# ---- the system ------------------------------------------------------------------------------
# (km, elev, name, kind) from nine-mile-route.md; kind: T terminal, S station, P passing siding,
# s spur/short siding, X summit
MAIN = [(0, 1650, "Wellington", 'T'), (4, 1680, 'Coal Creek flats', 'P'), (8, 1710, 'Foot of Soldier Cr.', 'S'),
        (10, 1730, 'Fish Creek', 'P'), (18, 1930, 'Bitter Creek bench', 'P'), (20.5, 1980, 'Pine Canyon', 's'),
        (24.5, 2145, 'upper Soldier Cr.', 'P'), (29.4, 2210, 'Soldier Cr. bench', 'P'), (32, 2275, 'Soldier Cr. summit', 'X'),
        (38, 2105, 'Minnie Maud', 'S'), (40, 2080, 'Big Sulphur Cyn', 'P'), (43.5, 2020, 'Cow Canyon', 's'),
        (48, 1940, 'Sheep Canyon', 'P'), (54, 1860, 'Harper', 'S'), (55.3, 1850, 'Harmon Canyon', 's'),
        (57.5, 1825, 'Trail Canyon', 's'), (60, 1805, 'Currant Canyon', 'P'), (64.3, 1765, 'Dutch', 'S'),
        (71.5, 2005, 'The hairpin', 'P'), (77, 2177, 'Gate Canyon summit', 'X'), (84, 2110, 'Fivemile Canyon', 'P'),
        (88.5, 2030, 'Horner Knoll', 's'), (101, 1740, 'Gilsonite', 'S'), (103, 1715, '', 'P'),
        (109, 1610, 'South Myton Bench', 's'), (113, 1615, '', 'P'), (117, 1550, "Myton", 'T')]
NOTES = {"Wellington": 'D&RGW interchange, smelter,\nEwing Loco Works', 'Foot of Soldier Cr.': 'helpers on, wye, water',
         'Soldier Cr. summit': 'helpers off, wye', 'Dutch': 'helper base,\nengine house, wye',
         'Gate Canyon summit': 'helpers off, wye', "Myton": 'yard, shops,\nengine terminal'}
NOTE_DX = {"Myton": -3, 'Foot of Soldier Cr.': 4, "Wellington": -1}
BRANCH_NOTES = {'Vernal': 'second hub: ore yard,\nengine terminal, helpers\nfor the Uinta front'}
BRANCHES = [  # (name, length km, [(km, name, kind)], row y, style)
    ('Main line, Vernal Subdivision', 130, [(8, '', 'P'), (15, 'Roosevelt', 'S'), (19, 'Ballard', 's'),
                                                (29, 'Fort Duchesne', 'S'), (32.5, 'Gusher', 's'), (46, 'Halfway Hollow', 'P'),
                                                (54, 'foot of Asphalt Ridge', 's'), (59, 'Asphalt Ridge', 'P'), (66, 'Vernal', 'T'),
                                                (69, 'Maeser', 's'), (75, '', 'P'), (83, 'Brush Creek', 'P'), (92, 'Gompers Canyon', 'P'),
                                                (106, 'Taylor Mtn plateau', 'P'), (113, 'Grasshopper Flat (tie camp)', 's'),
                                                (118, 'Twin Parks', 'P'), (124, 'Mill Park', 's'), (130, 'Dyer', 'T')], 1.0, 'main'),
    ('Mountain Home Branch (from Lake Fork Jct)', 62, [(4, 'Flattop Butte', 's'), (9, 'Ioka', 'P'), (17.6, 'Upalco', 'S'),
                                                    (22, 'Pigeon Water', 'P'), (28.4, 'Altamont', 'S'), (33, 'Altonah', 'P'),
                                                    (39.6, 'Mountain Home', 'S'), (45, 'Towanta Flat', 'P'), (52, 'Lake Fork flats', 'P'),
                                                    (57, 'Raspberry Draw', 's'), (62, 'Moon Lake', 'T')], -1.0, 'branch'),
    ('River Branch', 76, [(8, '', 'P'), (15.7, 'Bridgeland', 'S'), (23, '', 'P'), (31, 'Theodore', 'S'), (43, 'Utahn', 'S'),
                          (49, 'Rock Creek', 'P'), (61, 'Wagstaff Hollow', 'P'), (69, 'Tabiona', 'S'), (76, 'Hanna (sawmill)', 'T')], -2.4, 'branch'),
]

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
ax.text(58, -0.85, 'MAIN LINE, Nine Mile Subdivision: Wellington - Myton, 117 km, 3 ft gauge, ruling grade 4%',
        ha='center', fontsize=10, color=RED, fontweight='bold')
# lines beyond the main line. Topology (author, 2026-12-07): the Vernal Subdivision carries straight on from Myton; the
# Mountain Home Branch leaves it at Lake Fork Jct (just past the bridge, drawn stretched); the River Branch leaves the
# main line at the south end of Myton yard. Each entry: (start x, start y) of the junction, row y, row start x.
X0 = 117; scale = 0.62
GEOM = {'Main line': ((X0, 0), 0.0, X0),
        'Mountain Home': ((X0 + 2.5, 0), -1.5, X0 + 5),
        'River': ((115.3, 0), -2.9, X0 + 1)}
for name, L, stops, y, style in BRANCHES:
    col = RED if style == 'main' else BLUE
    lw = 2.6 if style == 'main' else 2
    (jx, jy), y, xs = next(v for k, v in GEOM.items() if name.startswith(k))
    if (jx, jy) != (xs, y):
        ax.plot([jx, xs, xs + 0.01], [jy, y, y], color=col, lw=lw)
    ax.plot([xs, xs + L * scale], [y, y], color=col, lw=lw)
    ax.text(xs + L * scale + 1.2, y, f'{name}, {L} km', fontsize=9, color=col, va='center', fontweight='bold')
    for km, sn, kind in stops:
        stn(ax, xs + km * scale, y, sn, kind, col, above=(y >= 0), fs=7.5, note=BRANCH_NOTES.get(sn))
# Lake Fork Jct (plain); River Jct with its wye leg back toward Wellington
ax.plot([113.6, 115.6], [0, -0.75], color=BLUE, lw=1.6)
ax.text(X0 + 4.4, -0.45, 'Lake Fork Jct', fontsize=7.5, color=BLUE, fontweight='bold', va='center')
ax.text(113.8, -1.9, 'River Jct (wye),\nsouth end of yard', fontsize=6.5, color=BLUE, style='italic', ha='right')
ax.text(X0 + 14, -0.95, 'ore trains: Dyer - Vernal - Myton - Wellington (smelter)', fontsize=8, style='italic', color=RED, va='top')
ax.set_xlim(-4, X0 + 3 + 130 * scale + 44); ax.set_ylim(-4.6, 3.6); ax.axis('off')
ax.set_title("Uintah & Western Railway: straight-line diagram (not to scale across lines; main line to scale by km)", fontsize=14, loc='left')
leg = [('station', 'T'), ('passing siding', 'P'), ('spur / short siding', 's'), ('summit', 'X')]
for i, (lbl, kind) in enumerate(leg):
    stn(ax, 2 + i * 14, -3.6, '', kind, '0.2'); ax.text(4 + i * 14, -3.6, lbl, fontsize=8, va='center')
# profile
kms = [m[0] for m in MAIN]; els = [m[1] for m in MAIN]
pr.fill_between(kms, 1500, els, color='#e8d9b5'); pr.plot(kms, els, color=RED, lw=2)
for km, el, name, kind in MAIN:
    if kind in ('T', 'X') or name in ('Dutch', 'Minnie Maud', 'Harper', 'Gilsonite'):
        pr.annotate(f'{name}\n{el} m', (km, el), xytext=(0, 8), textcoords='offset points', fontsize=7, ha='center')
pr.set_xlim(-4, 121); pr.set_ylim(1500, 2420); pr.set_xlabel("km from Wellington"); pr.set_ylabel('m'); pr.grid(alpha=.3)
pr.set_title('Main line profile (station elevations)', fontsize=9, loc='left')
fig.text(0.6, 0.25, "Grades: 4% up Soldier Creek and the Gate Canyon wall, with helpers from the foot of\n"
         "Soldier Creek and from Dutch. Above Vernal the line climbs ~1,370 m to Dyer (~2,990 m);\n"
         "ore runs downhill loaded, under retainers. The River Branch and Mountain Home Branch are farm and timber lines;\n"
         "sawmills at Mountain Home and Hanna. The River Branch joins at River Jct (wye), the Mountain Home Branch at Lake Fork Jct.", fontsize=9, va='top')
fig.savefig(os.path.join(HERE, 'line-diagram-system.png'))
