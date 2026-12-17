"""Flowing curves for the logging lines (punchlist 78a; author, 2026-12-17, Lake Fork: "the track is oddly jagged; the
turns are sharp between straights").

The traced lines had R 80 at every PI, so each bend was a short sharp curve between long straights. This gives every
interior PI the largest radius its neighbours leave room for: a straight between two PIs is shared by the two curves'
tangents in proportion to their tan(deflection / 2), so both get the same radius, the straight between them shrinks
to `gap`, and a run of small bends becomes one long sweeping curve. Capped at `rmax`; never under `rmin` (a sharp
bend keeps R rmin and its neighbours get what is left). The first straight keeps `lead` m for the junction's
turnout, the last `tail` m straight for the landing stub at the line's end.

usage (from the mod folder): python lore/logging/smooth.py NAME [NAME ...] [--from-located] [--write]
  --from-located  start from the PIs locate.py settled on (lore/logging/lines/NAME.json 'pi'), not lines.json's
  --write         put the PIs, with their radii, into lines.json and drop the line's 'steps' (the PI optimiser
                  would move them again); locate_lines.py then only fits the grade.
"""
import argparse, json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def fit_radii(P, rmin=80.0, rmax=400.0, lead=30.0, tail=0.0, gap=8.0):
    """P: [[x, z, ...], ...]. Returns [[x, z, R], ...] (R 0 at the ends); PIs bending under 0.5 deg are dropped."""
    P = [list(map(float, p[:2])) for p in P]
    while True:                                           # drop near-straight PIs
        Q = np.array(P); drop = None
        for i in range(1, len(P) - 1):
            a, b = Q[i] - Q[i - 1], Q[i + 1] - Q[i]
            d = abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)))
            if d < 0.5: drop = i; break
        if drop is None: break
        del P[drop]
    Q = np.array(P); n = len(Q)
    L = np.hypot(*np.diff(Q, axis=0).T)                    # straight j runs from PI j to j + 1
    t = np.zeros(n)
    for i in range(1, n - 1):
        a, b = Q[i] - Q[i - 1], Q[i + 1] - Q[i]
        t[i] = math.tan(abs(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)) / 2)
    avail = L - gap
    avail[0] = L[0] - lead
    avail[-1] = L[-1] - max(tail, gap)
    if n == 2: return [P[0] + [0.0], P[1] + [0.0]]
    R = np.full(n, rmax); R[0] = R[-1] = 0.0
    fixed = np.zeros(n, bool); fixed[0] = fixed[-1] = True
    for _ in range(n):                                    # settle the tightest bend first, then share what is left
        cand = np.full(n, np.inf)
        for i in range(1, n - 1):
            if fixed[i]: continue
            r = rmax
            for j, k in ((i - 1, i - 1), (i, i + 1)):     # straight j, the PI at its other end k
                room = avail[j] - (R[k] * t[k] if fixed[k] else 0.0)
                share = t[i] + (0.0 if fixed[k] else t[k])
                if share > 0: r = min(r, room / share)
            cand[i] = r
        if not np.isfinite(cand).any(): break
        i = int(np.argmin(cand)); R[i] = max(rmin, min(rmax, cand[i])); fixed[i] = True
    return [[round(P[i][0], 1), round(P[i][1], 1), 0.0 if i in (0, n - 1) else round(float(R[i]), 1)] for i in range(n)]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('names', nargs='+'); ap.add_argument('--from-located', action='store_true')
    ap.add_argument('--rmin', type=float, default=80.0); ap.add_argument('--rmax', type=float, default=400.0)
    ap.add_argument('--tail', type=float, default=0.0, help='straight kept at the end (m), for a landing stub there')
    ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    spec = json.load(open(os.path.join(HERE, 'lines.json')))
    for nm in a.names:
        Ln = spec['lines'][nm]
        P = json.load(open(os.path.join(HERE, 'lines', nm + '.json')))['pi'] if a.from_located else Ln['pis']
        out = fit_radii(P, a.rmin, a.rmax, tail=a.tail)
        print(f'{nm}: {len(P)} -> {len(out)} PIs, radii ' + ' '.join(f'{p[2]:.0f}' for p in out[1:-1]))
        if a.write:
            Ln['pis'] = out; Ln.pop('steps', None)
    if a.write:
        json.dump(spec, open(os.path.join(HERE, 'lines.json'), 'w'), indent=1); print('lines.json: written')
