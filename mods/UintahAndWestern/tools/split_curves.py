"""Split long curved segments of a line already in Data/Map.json into shorter arcs (punchlist 59).

The game draws each segment as a cubic Bezier between its two nodes' positions and headings. A line written with nodes
every 50 m puts up to ~35 deg of an R 80 curve into one segment, and that reads as a kink between straights (Hanna Draw,
author 2026-12-16). The yards split curves every 20 deg (trackgeom MAX_ARC). This splits, in place, every segment of the
given tags whose two node headings differ by more than --max-deg: new nodes on the circular arc through the two ends
(position, heading), height and pitch interpolated. Existing nodes keep their ids, so switches and stubs on the line
(siding_to_map --parent, spans) stay put; the first piece keeps the old segment's id.

usage: python tools/split_curves.py lgh1 lgh2 lgm1 lgm1t lgm2 [--max-deg 18] [--write]
"""
import argparse, hashlib, json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ap = argparse.ArgumentParser(); ap.add_argument('tags', nargs='+'); ap.add_argument('--max-deg', type=float, default=18.0)
ap.add_argument('--max-asym', type=float, default=2.0, help='skip a segment whose ends turn unequally from the chord by more than this (deg): not one arc (a curve meeting a straight)')
ap.add_argument('--write', action='store_true'); a = ap.parse_args()
mp = os.path.join(ROOT, 'Data', 'Map.json'); M = json.load(open(mp, encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']

def wrap(d): return (d + 180.0) % 360.0 - 180.0
def station(k, tag):
    t = k.rsplit('-', 1)[1]
    return int(t) if t.isdigit() and k.startswith(f'N-{tag}-') else None   # another line's node (a junction) has its own line's station

def arc_point(A, B, ya, yb, t):
    """Point and heading at fraction t along the circular arc from A (heading ya) to B (heading yb), headings along A->B."""
    (ax, az), (bx, bz) = A, B
    c = math.hypot(bx - ax, bz - az); d = wrap(yb - ya)
    if abs(d) < 1e-6:
        return ax + (bx - ax) * t, az + (bz - az) * t, ya
    R = c / (2 * math.sin(math.radians(abs(d)) / 2)); s = 1 if d > 0 else -1     # d > 0: bearing increases, turns right
    r0 = math.radians(ya); cx, cz = ax + s * R * math.cos(r0), az - s * R * math.sin(r0)
    b = r0 + math.radians(d) * t
    return cx - s * R * math.cos(b), cz + s * R * math.sin(b), (ya + d * t) % 360

total = 0
for tag in a.tags:
    todo = [k for k in S if k.startswith(f'S-{tag}-')]
    n_split = n_new = 0; worst = 0.0; skipped = []
    for sk in todo:
        seg = S[sk]; ka, kb = seg['a'], seg['b']; A, B = N[ka], N[kb]
        pa, pb = A['position'], B['position']
        chord = math.degrees(math.atan2(pb[0] - pa[0], pb[2] - pa[2])) % 360
        ya, yb = A['rotation'][1], B['rotation'][1]
        flip_a = abs(wrap(ya - chord)) > 90; flip_b = abs(wrap(yb - chord)) > 90
        ya_, yb_ = (ya + 180 * flip_a) % 360, (yb + 180 * flip_b) % 360
        d = abs(wrap(yb_ - ya_)); worst = max(worst, d)
        if d <= a.max_deg: continue
        asym = abs(wrap(chord - ya_) - wrap(yb_ - chord))
        if asym > a.max_asym: skipped.append((sk, round(d, 1), round(asym, 1))); continue
        n = math.ceil(d / a.max_deg)
        sa, sb = station(ka, tag), station(kb, tag)
        L_ = round(math.hypot(pb[0] - pa[0], pb[2] - pa[2]))
        if sa is None and sb is not None: sa = max(0, sb - L_)
        if sb is None and sa is not None: sb = sa + L_
        prev = ka; ids = []
        pitch_a = A['rotation'][0] * (-1 if flip_a else 1); pitch_b = B['rotation'][0] * (-1 if flip_b else 1)
        for i in range(1, n):
            t = i / n
            x, z, y = arc_point((pa[0], pa[2]), (pb[0], pb[2]), ya_, yb_, t)
            h = pa[1] + (pb[1] - pa[1]) * t; pitch = pitch_a + (pitch_b - pitch_a) * t
            st = (sa if sa is not None else sb) if (sa is None or sb is None) else round(sa + (sb - sa) * t)
            hh = hashlib.md5(f'{tag}{x:.3f}{z:.3f}'.encode()).hexdigest()[:4]
            nk = f'N-{tag}-{hh}-{st:06d}x{i}'
            N[nk] = {'position': [round(x, 3), round(h, 3), round(z, 3)], 'rotation': [round(pitch, 3), round(y, 3), 0.0]}
            ids.append(nk)
        chain = [ka] + ids + [kb]
        extra = {k: v for k, v in seg.items() if k not in ('a', 'b')}
        del S[sk]
        for j, (p, q) in enumerate(zip(chain, chain[1:])):
            key = sk if j == 0 else f'{sk}x{j}'
            S[key] = dict(a=p, b=q, **extra)
        n_split += 1; n_new += len(ids)
    print(f'{tag}: {len(todo)} segments, worst {worst:.1f} deg; split {n_split}, {n_new} new nodes' + (f'; skipped (not one arc): {skipped}' if skipped else ''))
    total += n_split
if a.write and total:
    json.dump(M, open(mp, 'w', encoding='utf-8'), indent=2); print(f'{mp}: wrote')
