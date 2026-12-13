"""Dig a quarry or gravel pit into the pre-carve terrain, from a site plan's "pit" (lore/<site>/plan.json).

"pit": {"face": 1.5, "top": 20, "parts": [...]}, each part one of
  {"kind": "floor", "name": ..., "h": 1913.5, "radius": 12, "lines": [[[x, z], ...], ...], "depth": 12}
      a level floor at h out to `radius` m from its lines (polylines, e.g. the loading tracks), but only where the
      natural ground stands at most `depth` m over it (leave depth out: no limit). Ground within 3 m of a line is always
      floor. A bench for the tracks, or the pit's own bottom.
  {"kind": "ramp", "name": ..., "width": 8, "line": [[x, z, h], ...]}
      a road whose surface follows the heights along its centre line (linear between points), `width` m wide.
  {"kind": "heap", "name": ..., "half": 3, "face": 0.7, "noise": 0.6, "seed": 7, "lines": [[[x, z, h], ...], ...]}
      a dump built up (2026-12-13, the smelter's slag bank): its surface follows the heights along its lines (e.g. the
      tracks on it, 0.5 m under the rail) out to `half` m from them, then falls `face` m per m (the angle of repose)
      until it meets the ground, its faces lumpy by up to `noise` m. "hull": true also fills, level, the outline (convex
      hull) round the points at the heap's top height: a dump's flat top between the tipping tracks along its edges. It only fills: new ground = max(ground, heap).
      Land cover on it: Dirt (no plants). --out saves the mosaic, from which a slag skin model is made.
Every cutting part gets faces rising `face` m per m from its edge, dug no higher than `top` m over it (fading out over the
next 5 m, so the hill above is left alone). A part (or the whole pit) may give "steps": {"h": 5, "w": 4}: its face then rises
in lifts of h m at the face slope with a w m ledge between them, as a pit worked in benches, and from `top` m up as a
3:1 highwall until it meets the hill (no fade there: the benches would never reach a hill steeper than they are). The new ground is min(ground, every cutting part's surface), then max(that, every heap).
Floors are decided on the pristine (as fetched) tiles, which never change. Each tile is dug from a snapshot of
itself as it was before any dig (<tiles>/_pit-base/, made on the first write), so a second run, or a changed pit, starts
from the undug ground. After tools/build_terrain.py makes a fresh pre-carve set (no _pit-base in it), run this again.
Land cover: Dirt on floors and ramps, Bare on the faces (Water never changes).

Writes the pre-carve tiles (heights, land cover, headers, the pre-carve Terrain.json min/max). Then run
tools/yard_to_map.py for the site (heights follow the pre-carve ground, so tracks on a bench sit on it) and
tools/roadbed.py --only 'rail-yd-<site>-*', which carves the live tiles from the pre-carve ones. The pit's tiles must be
among those it carves (both print theirs); else copy them to Terrain/ by hand.

usage: python tools/pit_dig.py --plan lore/ninemile/plan.json [--write] [--tiles C:/Users/dibuj/dev/uw-terrain-precarve]
"""
import argparse, json, math, os, shutil, struct, sys
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from smooth import read_heights, write_heights, chunks, name

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--plan', required=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain_paths as tp   # tile set paths, one place
ap.add_argument('--tiles', default=tp.PRECARVE)
ap.add_argument('--pristine', default=tp.PRISTINE)
ap.add_argument('--out', default='', help='also save the new heights mosaic (npz: H, gx, gz) for a look')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
P = json.load(open(os.path.join(ROOT, a.plan) if not os.path.isabs(a.plan) else a.plan))
pit = P.get('pit') or sys.exit(f'{a.plan}: no "pit"')
S, TOP = float(pit.get('face', 1.5)), float(pit.get('top', 20.0))

def dense(L):
    """Polyline -> points every ~1 m (extra columns, e.g. heights, interpolated too)."""
    A = np.array(L, float); out = []
    for p0, p1 in zip(A[:-1], A[1:]):
        k = max(1, int(np.hypot(*(p1[:2] - p0[:2]))))
        out += [p0 + (p1 - p0) * t for t in np.arange(k) / k]
    return np.array(out + [A[-1]])
parts = []
for q in pit['parts']:
    if q['kind'] == 'floor': pts = np.vstack([dense(L) for L in q['lines']])
    elif q['kind'] == 'ramp': pts = dense(q['line'])
    elif q['kind'] == 'heap': pts = np.vstack([dense(L) for L in q['lines']])
    else: sys.exit(f'unknown part kind {q["kind"]}')
    parts.append((q, pts))
allp = np.vstack([p[:, :2] for _, p in parts])
meta_p = os.path.join(a.tiles, 'Terrain.json'); meta = json.load(open(meta_p))
size, res = meta['tileDimension'], meta['heightmapResolution']; n = res - 1; c = size / n
reach = max(q.get('radius', q.get('width', 0) / 2) for q, _ in parts if q['kind'] != 'heap') if any(q['kind'] != 'heap' for q, _ in parts) else 0.0
reach = reach + 2 * (max([TOP] + [q.get('top', 0) for q, _ in parts]) + 5) / S + 5
for q, pts in parts:
    if q['kind'] == 'heap': reach = max(reach, q['half'] + 30.0 / q['face'] + 5)   # faces up to 30 m high
x0, z0 = allp.min(0) - reach; x1, z1 = allp.max(0) + reach
entry = {(t['x'], t['y']): t for t in meta['tiles']}
keys = [(tx, ty) for tx in range(int(math.floor(x0 / size)), int(math.floor(x1 / size)) + 1)
        for ty in range(int(math.floor(z0 / size)), int(math.floor(z1 / size)) + 1) if (tx, ty) in entry]
txs = sorted({k[0] for k in keys}); tys = sorted({k[1] for k in keys})
BASE = os.path.join(a.tiles, '_pit-base')
def src(tx, ty):                                             # the undug tile: its snapshot if it has one
    b_ = os.path.join(BASE, name(tx, ty)); return b_ if os.path.exists(b_) else os.path.join(a.tiles, name(tx, ty))
MH = np.full((len(tys) * n + 1, len(txs) * n + 1), np.nan); MP = MH.copy()
for tx, ty in keys:
    r_, c_ = (ty - tys[0]) * n, (tx - txs[0]) * n
    MH[r_:r_ + res, c_:c_ + res] = read_heights(src(tx, ty))
    pp = os.path.join(a.pristine, name(tx, ty))
    MP[r_:r_ + res, c_:c_ + res] = read_heights(pp) if os.path.exists(pp) else MH[r_:r_ + res, c_:c_ + res]
gx = txs[0] * size + np.arange(MH.shape[1]) * c; gz = tys[0] * size + np.arange(MH.shape[0]) * c
X, Z = np.meshgrid(gx, gz); XZ = np.c_[X.ravel(), Z.ravel()]

cut = np.zeros_like(MH); base = np.zeros(MH.shape, bool)      # base: on a floor or ramp surface
heap = np.full(MH.shape, -np.inf)                              # the highest heap surface
for q, pts in parts:
    if q['kind'] == 'heap':
        tree = cKDTree(pts[:, :2]); d, j = tree.query(XZ, distance_upper_bound=reach); d = d.reshape(MH.shape); j = j.reshape(MH.shape)
        ok = np.isfinite(d); h = np.full(MH.shape, -np.inf); h[ok] = pts[j[ok], 2]
        out_ = np.where(ok, np.maximum(0.0, d - float(q['half'])), 0.0)
        rng = np.random.default_rng(int(q.get('seed', 0)))   # lumps: smoothed noise, a few metres across, on the faces only
        nz = ndimage.gaussian_filter(rng.standard_normal(MH.shape), 2.5 / c); nz /= max(nz.std(), 1e-9)
        nz2 = ndimage.gaussian_filter(rng.standard_normal(MH.shape), 8.0 / c); nz2 /= max(nz2.std(), 1e-9)
        lump = float(q.get('noise', 0.0)) * (0.6 * nz + 0.8 * nz2) * np.clip(out_ / 3.0, 0.0, 1.0)
        surf = np.where(ok, h - float(q['face']) * out_ + lump, -np.inf)
        if q.get('hull'):                                       # the flat top between the top-level tracks
            from scipy.spatial import ConvexHull
            from matplotlib.path import Path as MPath
            htop = pts[:, 2].max(); tp_ = pts[pts[:, 2] >= htop - 0.01, :2]; hv = tp_[ConvexHull(tp_).vertices]
            inside = MPath(hv).contains_points(XZ).reshape(MH.shape)
            dh = ndimage.distance_transform_edt(~inside) * c; oh = np.maximum(0.0, dh - float(q['half']))
            lump_h = float(q.get('noise', 0.0)) * (0.6 * nz + 0.8 * nz2) * np.clip(oh / 3.0, 0.0, 1.0)
            surf = np.maximum(surf, np.where(dh < reach, htop - float(q['face']) * oh + lump_h, -np.inf))
        hp = surf > MH + 0.05
        print(f'  heap {q.get("name", "")}: top {np.nanmax(np.where(ok, h, np.nan)):.1f} m, up to {np.max(np.where(hp, surf - MH, 0)):.1f} m over the ground, '
              f'{hp.sum() * c * c / 1e4:.2f} ha, {np.sum(np.where(hp, surf - MH, 0)) * c * c / 1000:.0f}k m3')
        heap = np.maximum(heap, surf); continue
    tree = cKDTree(pts[:, :2])
    if q['kind'] == 'floor':
        R = float(q['radius'])
        d, _ = tree.query(XZ, distance_upper_bound=R + 1); d = d.reshape(MH.shape)
        fl = d <= R
        if q.get('depth') is not None: fl &= (d <= 3.0) | (MP <= q['h'] + q['depth'])
        lab, _ = ndimage.label(fl); keep = np.unique(lab[d <= 3.0]); fl = np.isin(lab, keep[keep > 0])   # no islands
        h = np.full(MH.shape, float(q['h'])); dist = ndimage.distance_transform_edt(~fl) * c
    else:
        d, j = tree.query(XZ, distance_upper_bound=reach); d = d.reshape(MH.shape); j = j.reshape(MH.shape)
        ok = np.isfinite(d); h = np.full(MH.shape, np.inf); h[ok] = pts[j[ok], 2]
        dist = np.where(ok, np.maximum(0.0, d - float(q['width']) / 2), np.inf); fl = ok & (dist == 0)
    st = q.get('steps', pit.get('steps'))
    if st:                                                     # benched face: lifts of h m, ledges w m wide
        per = st['h'] / S + st['w']; k_ = np.floor(dist / per)
        up = k_ * st['h'] + np.minimum(st['h'], S * (dist - k_ * per))
    else: up = S * dist
    top_ = float(q.get('top', TOP))
    if st:                                                     # above `top`: a steep highwall (3:1) up to the hill, no cliff
        d_top = np.interp(top_, up.ravel()[np.argsort(up.ravel())], np.sort(dist.ravel())) if np.isfinite(up).any() else 0
        up = np.where(up > top_, top_ + 3.0 * np.maximum(0.0, dist - d_top), up); w = np.ones_like(up)
    else: w = np.clip((top_ + 5.0 - up) / 5.0, 0.0, 1.0)
    surf = h + up
    cq = np.where(np.isfinite(surf), w * np.maximum(0.0, MH - surf), 0.0)
    fl &= MH >= h - 0.5                                           # a ramp or floor over lower ground is not dug, so not on it
    print(f'  {q["kind"]} {q.get("name", "")}: surface {np.nanmin(np.where(fl, h, np.nan)):.1f}-{np.nanmax(np.where(fl, h, np.nan)):.1f} m, '
          f'{fl.sum() * c * c / 1e4:.2f} ha, cut up to {cq.max():.1f} m')
    cut = np.maximum(cut, cq); base |= fl
M2 = MH - cut
raised = heap > M2 + 0.05
M2 = np.where(raised, heap, M2)
dug = cut > 0.3
for tx, ty in keys:
    r_, c_ = (ty - tys[0]) * n, (tx - txs[0]) * n; sl = np.s_[r_:r_ + res, c_:c_ + res]
    if not dug[sl].any() and not base[sl].any() and not raised[sl].any(): continue
    path = os.path.join(a.tiles, name(tx, ty))
    b = bytearray(open(src(tx, ty), 'rb').read()); i, _ = chunks(b)[b'RBIO']; bw, bh = struct.unpack('<II', b[i+12:i+20])
    bio = np.frombuffer(b[i+20:i+20+bw*bh], 'u1').reshape(bh, bw).copy()
    rows = np.minimum(((np.arange(bh) + .5) * n / bh).round().astype(int), n); cols = np.minimum(((np.arange(bw) + .5) * n / bw).round().astype(int), n)
    f_ = base[sl][np.ix_(rows, cols)]; face = dug[sl][np.ix_(rows, cols)] & ~f_
    bio[face & (bio != 10)] = 20; bio[f_ & (bio != 10)] = 22
    hb = ndimage.binary_dilation(raised[sl], iterations=2)[np.ix_(rows, cols)]   # the heap and a 2-cell apron: Dirt
    bio[hb & (bio != 10)] = 22
    print(f'  {name(tx, ty)}: raised {raised[sl].sum()} cells; cut up to {cut[sl].max():.1f} m, {cut[sl].sum() * c * c / 1000:.1f}k m3; Dirt {f_.sum()}, Bare {face.sum()} cells')
    if a.write:
        os.makedirs(BASE, exist_ok=True)
        if not os.path.exists(os.path.join(BASE, name(tx, ty))): shutil.copy2(path, os.path.join(BASE, name(tx, ty)))
        lo, hi = write_heights(path, M2[sl])
        b = bytearray(open(path, 'rb').read()); i, _ = chunks(b)[b'RBIO']
        b[i+20:i+20+bw*bh] = bio.tobytes(); open(path + '.tmp', 'wb').write(b); os.replace(path + '.tmp', path)
        entry[(tx, ty)]['min'], entry[(tx, ty)]['max'] = lo, hi
lowest = min([q['h'] for q, _ in parts if q['kind'] == 'floor'] or [np.nan])
if np.isfinite(lowest): print(f'cut {cut.sum() * c * c / 1000:.0f}k m3, deepest {cut.max():.1f} m; '
      f'dug faces up to {np.nanmax(np.where(dug & ~base, M2, np.nan)) - lowest:.1f} m over the lowest floor')
if a.out: np.savez_compressed(a.out, H=M2, H0=MH, gx=gx, gz=gz, base=base, dug=dug, raised=raised)
if a.write:
    tmp = meta_p + '.tmp'; json.dump(meta, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, meta_p)
    print('wrote', a.tiles)
