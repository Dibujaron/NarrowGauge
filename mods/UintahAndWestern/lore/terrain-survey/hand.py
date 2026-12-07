"""Hand-laid alignment: tangents between points of intersection (PIs), joined by circular curves.

A spec file lists one PI per line: "x z [radius]" in map metres (the radius is ignored on the
first and last line; default --radius). Lines starting with # are comments. Writes NAME.json
with x, z sampled every 5 m and the PIs, for `locate.py --init NAME.json --fixed` (grade line
only) or `locate.py --init NAME.json --pis` (also slides the PIs to cut cost; curves stay true
circular arcs, so the line can't tie itself in knots).

usage: python hand.py SPEC.txt --out NAME.json [--radius 100]
"""
import argparse, json, math
import numpy as np

def build(P, R, step=5.0):
    """P: (n, 2) PIs, R: (n,) radii. Returns sampled (m, 2) line and the total overlap (m) of
    curves that don't fit between their PIs (0 for a buildable alignment)."""
    pts = [P[0]]; overlap = 0.0; prevT = 0.0; n = len(P)
    for i in range(1, n - 1):
        A, B, C = P[i - 1], P[i], P[i + 1]
        lu, lv = np.linalg.norm(B - A), np.linalg.norm(C - B)
        if lu < 1e-6 or lv < 1e-6: overlap += 1e3; continue
        u, v = (B - A) / lu, (C - B) / lv
        D = math.atan2(u[0] * v[1] - u[1] * v[0], float(u @ v))
        T = R[i] * math.tan(abs(D) / 2)
        overlap += max(0.0, prevT + T - lu) + (max(0.0, T - lv) if i == n - 2 else 0.0)
        prevT = T
        if abs(D) < 1e-6: pts.append(B); continue
        pc = B - u * T; O = pc + np.array([-u[1], u[0]]) * np.sign(D) * R[i]
        a0 = math.atan2(pc[1] - O[1], pc[0] - O[0]); arc = abs(D) * R[i]
        t = np.linspace(0, 1, max(2, int(arc / step) + 1))
        ang = a0 + D * t
        pts.extend(np.c_[O[0] + R[i] * np.cos(ang), O[1] + R[i] * np.sin(ang)])
    pts.append(P[-1]); pts = np.array(pts)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    keep = np.r_[True, np.diff(L) > 1e-6]; pts, L = pts[keep], L[keep]
    q = np.r_[np.arange(0, L[-1], step), L[-1]]
    return np.c_[np.interp(q, L, pts[:, 0]), np.interp(q, L, pts[:, 1])], overlap

def read_spec(path, radius):
    P = []
    for ln in open(path):
        ln = ln.split('#')[0].split()
        if ln: P.append([float(ln[0]), float(ln[1]), float(ln[2]) if len(ln) > 2 else radius])
    return np.array(P)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('--out', required=True)
    ap.add_argument('--radius', type=float, default=100); a = ap.parse_args()
    S = read_spec(a.spec, a.radius); line, ov = build(S[:, :2], S[:, 2])
    L = np.sum(np.hypot(*np.diff(line, axis=0).T))
    print(f'{a.out}: {L/1000:.2f} km, {len(S)} PIs' + (f'  WARNING: curves overlap by {ov:.0f} m' if ov else ''))
    json.dump({'x': line[:, 0].round(2).tolist(), 'z': line[:, 1].round(2).tolist(), 'pi': S.tolist()}, open(a.out, 'w'))
