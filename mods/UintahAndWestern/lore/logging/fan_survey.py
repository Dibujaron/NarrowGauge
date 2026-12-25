"""Timber around each mill, for the logging fan (punchlist 66; author, 2026-12-17: "a fan of low-yield timber routes ...
with some forks ... up to like six stages ... wherever, in the vicinity of the sawmill").

usage (from the mod folder): python lore/logging/fan_survey.py [ha|mt ...] [--r 4000] [--out DIR]
Reads the pristine fetched tiles (C:/Users/dibuj/dev/uw-terrain-pristine: heights and ESA land cover, wider than the
trimmed live map) and Data/Map.json's track; draws, per mill, hillshade with contours every 20 m, Trees in green,
existing track in black (logging lines red), the mill a white square, and a 1 km grid labelled in km from the mill.
Also prints the tree share in each 1 km ring and 45-degree sector, and which pristine tiles the live map lacks.
"""
import argparse, glob, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rrterrain as rt
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'tools')); import terrain_paths as _tp
PRISTINE = _tp.PRISTINE
ap = argparse.ArgumentParser(); ap.add_argument('sites', nargs='*', default=['ha', 'mt'])
ap.add_argument('--r', type=float, default=4000.0); ap.add_argument('--px', type=float, default=10.0, help='metres per pixel')
ap.add_argument('--out', default=HERE)
ap.add_argument('--cand', help='JSON {site: {label: [[east_km, north_km], ...]}}: candidate spurs to draw and measure')
a = ap.parse_args()
MILLS = {'ha': ('Hanna', 'lore/sawmills/hanna/plan.json', 'Hanna mill: mill'),
         'mt': ('Mountain Home', 'lore/sawmills/mountainhome/plan.json', 'Mountain Home mill: mill')}
LIVE = rt.Terrain(os.path.join(ROOT, 'Terrain'))
TER = rt.Terrain(os.path.join(ROOT, 'Terrain')); TER.dir = PRISTINE   # the pristine copy has no Terrain.json: same grid, tiles from its file names
TER.tiles = {tuple(int(v) for v in os.path.basename(p)[5:-5].split('_')): None for p in glob.glob(os.path.join(PRISTINE, 'tile_*.riff'))}
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']

def sample(x0, z0, n, px):
    H = np.full((n, n), np.nan); B = np.zeros((n, n), np.uint8); S_ = TER.size; R_ = TER.res
    xs = x0 + np.arange(n) * px; zs = z0 + np.arange(n) * px
    for tx in range(int(np.floor(xs[0] / S_)), int(np.floor(xs[-1] / S_)) + 1):
        for ty in range(int(np.floor(zs[0] / S_)), int(np.floor(zs[-1] / S_)) + 1):
            if (tx, ty) not in TER.tiles: continue
            t = TER.tile(tx, ty); ci = np.where((xs >= tx * S_) & (xs < (tx + 1) * S_))[0]; ri = np.where((zs >= ty * S_) & (zs < (ty + 1) * S_))[0]
            c = ((xs[ci] - tx * S_) / S_ * (R_ - 1)).astype(int); r = ((zs[ri] - ty * S_) / S_ * (R_ - 1)).astype(int)
            H[np.ix_(ri, ci)] = t['height'][np.ix_(r, c)]
            bw = t['bio'].shape[0]; cb = ((xs[ci] - tx * S_) / S_ * bw).astype(int).clip(0, bw - 1); rb = ((zs[ri] - ty * S_) / S_ * bw).astype(int).clip(0, bw - 1)
            B[np.ix_(ri, ci)] = t['bio'][np.ix_(rb, cb)]
    return H, B

from PIL import Image, ImageDraw
for site in a.sites:
    name, pf, feat = MILLS[site]
    P = json.load(open(os.path.join(ROOT, pf), encoding='utf-8')); f = [q for q in P['features'] if q['name'] == feat][0]
    mx, mz = f['x'], f['z']; n = int(2 * a.r / a.px); x0, z0 = mx - a.r, mz - a.r
    H, B = sample(x0, z0, n, a.px)
    tree = (B == 50)
    gz, gx = np.gradient(np.nan_to_num(H, nan=np.nanmean(H)), a.px)
    slope = np.hypot(gx, gz)
    shade = np.clip(0.55 + 0.45 * (-gx * 0.7 - gz * 0.7) / np.sqrt(1 + gx ** 2 + gz ** 2) * 3, 0, 1)
    img = np.stack([shade * 235] * 3, -1)
    img[tree] = img[tree] * 0.45 + np.array([20, 110, 40]) * 0.55
    img[np.isnan(H)] = [255, 200, 200]
    ct = np.floor(np.nan_to_num(H) / 20); edge = (np.diff(ct, axis=0, prepend=ct[:1]) != 0) | (np.diff(ct, axis=1, prepend=ct[:, :1]) != 0)
    img[edge] = img[edge] * 0.6
    img = img[::-1].astype(np.uint8)                       # north up
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    def pix(x, z): return ((x - x0) / a.px, n - 1 - (z - z0) / a.px)
    for k, s in S.items():
        A_, B_ = N.get(s['a']), N.get(s['b'])
        if not A_ or not B_: continue
        p, q = pix(A_['position'][0], A_['position'][2]), pix(B_['position'][0], B_['position'][2])
        if not (0 <= p[0] < n and 0 <= p[1] < n): continue
        d.line([p, q], fill=(200, 0, 0) if k.startswith(('S-lg', 'S-sd-lg')) else (0, 0, 0), width=3)
    for i in range(-int(a.r // 1000), int(a.r // 1000) + 1):
        gx_ = (i * 1000 + a.r) / a.px; d.line([(gx_, 0), (gx_, n)], fill=(90, 90, 200), width=1); d.line([(0, gx_), (n, gx_)], fill=(90, 90, 200), width=1)
        d.text((gx_ + 3, 3), f'{i:+d}E', fill=(20, 20, 120)); d.text((3, n - gx_ + 3), f'{i:+d}N', fill=(20, 20, 120))
    CAND = json.load(open(a.cand)).get(site, {}) if a.cand else {}
    rows = []
    for lab, pts in CAND.items():
        P_ = np.array(pts, float) * 1000 + [mx, mz]
        d.line([pix(*p_) for p_ in P_], fill=(255, 140, 0), width=4); d.text(np.add(pix(*P_[-1]), (6, -6)).tolist(), lab, fill=(255, 255, 0))
        seg = np.hypot(*np.diff(P_, axis=0).T); L_ = seg.sum(); t_ = np.linspace(0, L_, max(2, int(L_ / 10)))
        cum = np.r_[0, np.cumsum(seg)]; xs_ = np.interp(t_, cum, P_[:, 0]); zs_ = np.interp(t_, cum, P_[:, 1])
        ok_ = np.array([(int(np.floor(x_ / 500)), int(np.floor(z_ / 500))) in TER.tiles for x_, z_ in zip(xs_, zs_)])
        if not ok_.all(): rows.append(f'  {lab:4s} runs off the fetched tiles ({100*(1-ok_.mean()):.0f}% of it)'); continue
        g_ = np.array([TER.height(x_, z_) for x_, z_ in zip(xs_, zs_)])
        bt = []
        for x_, z_ in zip(xs_, zs_):
            tx, ty = int(np.floor(x_ / 500)), int(np.floor(z_ / 500)); b_ = TER.tile(tx, ty)['bio']; w_ = b_.shape[0]
            bt.append(b_[min(w_ - 1, int((z_ - ty * 500) / 500 * w_)), min(w_ - 1, int((x_ - tx * 500) / 500 * w_))] == 50)
        rows.append(f'  {lab:4s} {L_/1000:4.1f} km  {g_[0]:5.0f} -> {g_[-1]:5.0f} m  mean {100*(g_[-1]-g_[0])/L_:+5.1f}%  steepest 200 m of ground {100*max(abs(g_[i+20]-g_[i]) for i in range(len(g_)-20))/200 if len(g_)>20 else 0:4.1f}%  trees on {100*np.mean(bt):3.0f}% (last third {100*np.mean(bt[2*len(bt)//3:]):3.0f}%)')
    c = pix(mx, mz); d.rectangle([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], outline=(255, 255, 255), width=3)
    out = os.path.join(a.out, f'fan-{site}.jpg'); im.save(out, quality=88)
    yy, xx = np.mgrid[0:n, 0:n]; dx, dz = x0 + xx * a.px - mx, z0 + yy * a.px - mz; rr = np.hypot(dx, dz); bb = (np.degrees(np.arctan2(dx, dz)) + 22.5) % 360 // 45
    print(f'{name} mill at ({mx:.0f}, {mz:.0f}), ground {TER.height(mx, mz):.0f} m -> {out}')
    print('  trees %  ' + ' '.join(f'{s_:>5s}' for s_ in ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')) + '   mean slope %')
    for r0 in range(0, int(a.r), 1000):
        ring = (rr >= r0) & (rr < r0 + 1000)
        print(f'  {r0/1000:.0f}-{r0/1000+1:.0f} km ' + ' '.join(f'{100*tree[ring & (bb == k)].mean():5.0f}' for k in range(8)) + f'   {100*np.nanmean(slope[ring]):5.1f}')
    miss = sorted({(int(np.floor((x0 + i * a.px) / 500)), int(np.floor((z0 + j * a.px) / 500))) for i in range(0, n, 50) for j in range(0, n, 50)} - set(LIVE.tiles))
    print('\n'.join(rows))
    print(f'  {len(miss)} of the area\'s tiles not in the live map (fetch_tiles.py before laying track there)')
