"""Join the located main-line sections (mainline/A.json ... H.json, from locate.py) into one line,
summarise it, and draw it: whole line, the two climbs, and the profile, coloured by grade.
usage: python mainline.py   (from lore/terrain-survey). Writes mainline.json, mainline.kml,
mainline-located.jpg, mainline-soldier.jpg, mainline-gate.jpg and prints a section table."""
import json, math, os, re, string
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.collections import LineCollection
import dem

NAMES = {'A': 'Wellington - foot of Soldier Creek', 'B': 'Lower Soldier Creek', 'C': 'Upper Soldier Creek to the summit',
         'D': 'Upper Nine Mile Canyon', 'E': 'Nine Mile Canyon to Dutch', 'F': 'Gate Canyon climb',
         'G': 'Over the summit to the basin', 'H': 'Approach to Myton'}
secs = [(k, json.load(open(f'mainline/{k}.json'))) for k in string.ascii_uppercase if os.path.exists(f'mainline/{k}.json')]

def earth(h, cap=15):
    ah = np.abs(h); c = np.minimum(ah, cap)
    return 5 * c + 1.5 * c * c + (5 + 3 * cap) * 3 * np.maximum(ah - cap, 0)

X, Z, G, E, S, K, ST = [], [], [], [], [], [], []; km0 = 0.0; rows = []
for k, r in secs:
    x, z, g, e = (np.array(r[q]) for q in ('x', 'z', 'ground', 'rail')); ds = r['ds']
    first = 0 if not X else 1
    X += list(x[first:]); Z += list(z[first:]); G += list(g[first:]); E += list(e[first:]); S += [k] * (len(x) - first)
    ST += list(r.get('state', [0] * len(x))[first:])     # optimize.py: 0 ground, 1 trestle, 2 tunnel
    # the optimizer's own km where the section has it: its stations are not all ds apart (station joins,
    # 2026-12-10), and counting ds per station made a 2.94% pitch over 34 m read 4% over "25 m"
    kk = np.array(r['km']) if 'km' in r else km0 + np.arange(len(x)) * ds / 1000
    K += list(kk[first:]); dd = np.diff(kk) * 1000
    gr = np.abs(np.diff(e)) / np.maximum(dd, 1e-6) * 100; h = e - g
    th = np.unwrap(np.arctan2(np.diff(z), np.diff(x))); R = np.array(r['radius'])
    rows.append((k, NAMES.get(k, k), kk[0], kk[-1] - kk[0], g[0], g[-1], gr.max(),
                 *(np.sum(dd * ((gr > lo) & (gr <= hi + 1e-6))) / 1000 for lo, hi in ((-1, 2), (2, 3), (3, 5))),
                 R.min(), np.degrees(np.abs(np.diff(th))).sum(), -h.min(), h.max(), np.sum(earth(h)) * ds / 1000))
    km0 = kk[-1]
X, Z, G, E, K = map(np.array, (X, Z, G, E, K))
grade = np.r_[np.abs(np.diff(E)) / np.maximum(np.hypot(np.diff(X), np.diff(Z)), 1e-6) * 100, 0]

hdr = '| Sec | Section | km | Length | Elev | Max grade | km at ≤2% / 2–3% / 3–4% | Min radius | Curvature | Max cut / fill | Earthwork |'
print(hdr); print('|' + '---|' * 11)
for (k, n, k0, L, g0, g1, gm, b1, b2, b3, rmin, curv, cut, fill, ew) in rows:
    print(f'| {k} | {n} | {k0:.1f} | {L:.1f} km | {g0:.0f} → {g1:.0f} m | {gm:.2f}% | {b1:.1f} / {b2:.1f} / {b3:.1f} | {rmin:.0f} m | {curv:.0f}° | {cut:.0f} / {fill:.0f} m | {ew:,.0f}k m³ |')
tot = lambda i: sum(r[i] for r in rows)
print(f'| | **Whole line** | | **{K[-1]:.1f} km** | {G[0]:.0f} → {G[-1]:.0f} m | {max(r[6] for r in rows):.2f}% | {tot(7):.1f} / {tot(8):.1f} / {tot(9):.1f} | {min(r[10] for r in rows):.0f} m | {tot(11):.0f}° | | {tot(14):,.0f}k m³ |')

la, lo = dem.latlon(X, Z)
json.dump({'x': X.round(1).tolist(), 'z': Z.round(1).tolist(), 'ground': G.round(2).tolist(), 'rail': E.round(2).tolist(),
           'km': K.round(3).tolist(), 'section': S, **({'state': ST} if any(ST) else {}), 'lat': la.tolist(), 'lon': lo.tolist()}, open('mainline.json', 'w'))
with open('mainline.kml', 'w', encoding='utf-8') as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>U&amp;W main line, located</name>\n')
    for col, lo_, hi_, nm in (('ff00b000', -1, 2, 'up to 2%'), ('ff0090ff', 2, 3, '2-3%'), ('ff0000e0', 3, 9, '3-4%')):
        f.write(f'<Style id="g{lo_}"><LineStyle><color>{col}</color><width>4</width></LineStyle></Style>\n')
    i = 0
    while i < len(K) - 1:
        band = 0 if grade[i] <= 2 else 1 if grade[i] <= 3 else 2; j = i
        while j < len(K) - 1 and (0 if grade[j] <= 2 else 1 if grade[j] <= 3 else 2) == band: j += 1
        st = ('g-1', 'g2', 'g3')[band]
        f.write(f'<Placemark><name>km {K[i]:.1f}-{K[j]:.1f}</name><styleUrl>#{st}</styleUrl><LineString><coordinates>'
                + ' '.join(f'{lo[q]:.6f},{la[q]:.6f}' for q in range(i, j + 1)) + '</coordinates></LineString></Placemark>\n')
        i = j
    f.write('</Document></kml>\n')

GC = np.array(['#00a000', '#ff9000', '#e00000'])
def band(gr): return np.where(gr <= 2, 0, np.where(gr <= 3, 1, 2))
old = None
s_ = open('system.kml', encoding='utf-8').read()
for m in re.finditer(r'<Placemark>(.*?)</Placemark>', s_, re.S):
    b = m.group(1); name = re.search(r'<name>(.*?)</name>', b, re.S).group(1).strip(); cc = re.search(r'<coordinates>(.*?)</coordinates>', b, re.S)
    if cc and name == 'Wellington to Myton, free, 4% max':
        p = np.array([list(map(float, t.split(',')[:2])) for t in cc.group(1).split()]); old = dem.xy(p[:, 1], p[:, 0])

def mapplot(out, k0, k1, pad, size, title, vx=4, step=10):
    sel = (K >= k0) & (K <= k1)
    x0, x1, z0, z1 = X[sel].min() - pad, X[sel].max() + pad, Z[sel].min() - pad, Z[sel].max() + pad
    la0, lo0 = dem.latlon(x0, z0); la1, lo1 = dem.latlon(x1, z1)
    z, (top, left, px) = dem.load((float(la0), float(la1), float(lo0), float(lo1)))
    xL, zT = dem.xy(top, left); xR, zB = dem.xy(top - z.shape[0] * px, left + z.shape[1] * px); ext = [float(xL), float(xR), float(zB), float(zT)]
    rgb = LightSource(315, 35).shade(z, cmap=plt.cm.terrain, vert_exag=vx, blend_mode='soft', dx=px * dem.M * math.cos(math.radians(40)), dy=px * dem.M, vmin=1450, vmax=2400)
    fig, ax = plt.subplots(figsize=size, dpi=100); ax.imshow(rgb, extent=ext)
    Xg = np.linspace(ext[0], ext[1], z.shape[1]); Zg = np.linspace(ext[3], ext[2], z.shape[0])
    ax.contour(Xg, Zg, z, levels=np.arange(1400, 2500, step), colors='k', linewidths=0.2, alpha=0.4)
    c2 = ax.contour(Xg, Zg, z, levels=np.arange(1400, 2500, step * 5), colors='k', linewidths=0.6, alpha=0.8); ax.clabel(c2, fmt='%d', fontsize=7)
    if old is not None: ax.plot(*old, ':', color='0.25', lw=1.2, label='old sketch (4%, grid router)')
    pts = np.c_[X, Z]; segs = np.stack([pts[:-1], pts[1:]], 1)
    ax.add_collection(LineCollection(segs, colors=GC[band(grade[:-1])], linewidths=3 if k1 - k0 < 40 else 2.2, zorder=3))
    for kk in np.arange(np.ceil(k0), k1, 1 if k1 - k0 < 40 else 10):
        i = int(np.argmin(np.abs(K - kk))); ax.plot(X[i], Z[i], 'k.', ms=3, zorder=4)
        ax.annotate(f'{kk:.0f}', (X[i], Z[i]), xytext=(4, 4), textcoords='offset points', fontsize=7, zorder=5)
    h = E - G
    for sign, mk, lab in ((1, '^', 'fill > 8 m'), (-1, 'v', 'cut > 8 m')):
        q = sel & (sign * h > 8); ax.plot(X[q], Z[q], mk, color='k', ms=3.5, alpha=.6, label=lab, zorder=4)
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], color=c, lw=3, label=l) for c, l in zip(GC, ('up to 2%', '2-3%', '3-4%'))]
    ax.legend(handles=hs + ax.get_legend_handles_labels()[0], fontsize=8, loc='upper left')
    ax.set_xlim(x0, x1); ax.set_ylim(z0, z1); ax.set_aspect('equal'); ax.set_title(title); ax.grid(alpha=.25)
    ax.set_xlabel('x, m east of Myton'); ax.set_ylabel('z, m north of Myton')
    fig.tight_layout(); fig.savefig(out, pil_kwargs={'quality': 88}); plt.close(fig)

def profile(ax, k0=None, k1=None):
    ax.fill_between(K, 1400, G, color='#e6d8b0', lw=0); ax.plot(K, G, color='0.4', lw=0.6, label='ground')
    pts = np.c_[K, E]; segs = np.stack([pts[:-1], pts[1:]], 1)
    ax.add_collection(LineCollection(segs, colors=GC[band(grade[:-1])], linewidths=2.2))
    sel = slice(None) if k0 is None else (K >= k0) & (K <= k1)
    ax.set_xlim(K[sel].min(), K[sel].max()); ax.set_ylim(G[sel].min() - 30, max(G[sel].max(), E[sel].max()) + 30)
    ax.set_xlabel('km from Wellington'); ax.set_ylabel('m'); ax.grid(alpha=.3)
    for k, n, kk, *_ in rows:
        ax.axvline(kk, color='0.6', lw=0.5, ls='--'); ax.text(kk + 0.2, ax.get_ylim()[1] - 15, k, fontsize=8, va='top')

fig = plt.figure(figsize=(18, 6), dpi=100); ax = fig.add_subplot(111); profile(ax)
ax.set_title('U&W main line, located: grade line coloured by grade (green up to 2%, orange 2-3%, red 3-4%)')
fig.tight_layout(); fig.savefig('mainline-profile.png'); plt.close(fig)
mapplot('mainline-located.jpg', 0, K[-1], 3000, (16, 16), 'U&W main line, located (locate.py, grade-priced): Wellington (bottom left) to Myton (top right)')
cut = lambda a, b: [r for r in rows if a <= r[0] <= b]
kB = [r[2] for r in rows if r[0] == 'B'][0]; kD = [r[2] for r in rows if r[0] == 'D'][0]
kF = [r[2] for r in rows if r[0] == 'F'][0]; kG = [r[2] for r in rows if r[0] == 'G'][0]
mapplot('mainline-soldier.jpg', kB, kD, 1200, (14, 14), 'Soldier Creek climb (sections B, C)')
mapplot('mainline-gate.jpg', kF - 1, kG + 3, 1200, (14, 14), 'Gate Canyon climb (section F): side-canyon horseshoe, then up the bench west of Gate Canyon')
print('wrote mainline.json, mainline.kml, mainline-located.jpg, mainline-soldier.jpg, mainline-gate.jpg, mainline-profile.png')
