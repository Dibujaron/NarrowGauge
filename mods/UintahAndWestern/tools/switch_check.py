"""Find switches the game can't lay out ("Switch tracks do not intersect", SwitchGeometry.LayOutLegs): at a switch the
two legs leaving the same side of the node are offset to standard-gauge rail lines (Gauge.Standard, whatever the
track's gauge), and the a-leg's left rail must cross the b-leg's right rail, or the reverse, within the legs (that
point is the frog). When the legs barely diverge over their length (a shallow diverging route, or a leg that curves
back toward the other: a switch on or next to a tight curve), the rails never cross and the game falls back.
The test is in 3D with a 2 cm tolerance (Core.LineSegment.Intersects(a, b, out p, 0.02f)): rails that cross in plan
but differ in height there don't count. So two legs leaving the switch at different grades (a branch climbing off a
main that falls) fail, though they cross in plan (U&W Moraine Spur, 2026-12-15: 0.48 m down on the main leg, 0.84 m
up on the branch's, over ~50 m, put the frog's rails ~0.2 m apart in height).

Fix (--fix NODE LEG [--at 24]): split LEG, the branch's first segment off switch NODE, at --at metres (past the
frog) with a new node at the other leg's height and pitch there, so both legs share one profile through the frog
and the branch takes up its grade beyond. Keeps the segment id prefix (track groups and milestones key on it), and
rewrites the branch's lore/terrain-survey/rail-TAG.npy over that stretch for roadbed.py. Writes Data/Map.json.
mainline_to_map.py --join-start lines can need this: the branch's grade is its own from the first node.

Usage: python tools/switch_check.py [--only prefix,...] [--node N-...] [--fix NODE LEG [--at 24]]
"""
import argparse, json, math, sys
import numpy as np
sys.path.insert(0, 'tools')
ap = argparse.ArgumentParser(); ap.add_argument('--only'); ap.add_argument('--node'); ap.add_argument('--fix', nargs=2)
ap.add_argument('--at', type=float, default=24.0); a = ap.parse_args()
m = json.load(open('Data/Map.json')); g = m.get('graph', m); NODES, SEGS = g['nodes'], g['segments']

def fwd(rot):
    p, y = math.radians(rot[0]), math.radians(rot[1])
    return np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
def ang(u, v): return math.degrees(math.acos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def bezier(A, B, fa, fb, n=200):                          # Track.TrackSegment.ComputeBezierHandles, as siding_to_map
    v = B - A; mm = np.linalg.norm(v); u = v / mm
    ta = fa if np.dot(fa, v) >= 0 else -fa; tb = fb if np.dot(fb, -v) >= 0 else -fb
    n1, n2 = ang(ta, u), ang(tb, -u); n3 = n1 + n2
    lo = 0.35 + (0.41 - 0.35) * np.clip((n3 - 45) / 45, 0, 1)
    c = math.cos(math.radians(n3 * 0.25)); f = max(lo, 1 / (3 * c * c))
    skew = 0.1 * (n1 - n2) / n3 if n3 > 3 else 0
    p1 = A + ta * mm * (f + skew); p2 = B + tb * mm * (f - skew)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * A + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * B

def curve_from(sid, nid):
    s = SEGS[sid]; A, B = (s['a'], s['b']) if s['a'] == nid else (s['b'], s['a'])
    pa, pb = np.array(NODES[A]['position']), np.array(NODES[B]['position'])
    return bezier(pa, pb, fwd(NODES[A]['rotation']), fwd(NODES[B]['rotation']))
def chain_from(sid, nid, L=40.0):
    """The leg's curve on past its first segment through plain (two-segment) nodes, to L m: a yard turnout's first
    segment is 5-7 m, short of its frog (~14 m out), and the game lays the switch's legs out along the track."""
    c = curve_from(sid, nid); prev, cur = nid, (SEGS[sid]['b'] if SEGS[sid]['a'] == nid else SEGS[sid]['a'])
    while arclen(c)[-1] < L:
        nxt = [k for k in segs_at.get(cur, []) if k != sid]
        if len(segs_at.get(cur, [])) != 2 or not nxt: break
        sid = nxt[0]; c = np.vstack([c, curve_from(sid, cur)[1:]]); prev, cur = cur, (SEGS[sid]['b'] if SEGS[sid]['a'] == cur else SEGS[sid]['a'])
    return c
def rails(c3, h=1.435 / 2):
    """Rail lines of the 3D centre curve: (left, right), each (x, z, y)."""
    c = c3[:, [0, 2]]; d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; left = np.c_[-d[:, 1], d[:, 0]]
    y = c3[:, 1:2]
    return np.c_[c + left * h, y], np.c_[c - left * h, y]
def cross(P, Q):
    """First plan crossing of rail lines P and Q (beyond the shared start): (distance from the node along P, height
    gap there) or None."""
    for i in range(3, len(P) - 1):
        p0, p1 = P[i], P[i + 1]
        for j in range(3, len(Q) - 1):
            q0, q1 = Q[j], Q[j + 1]; r, s_ = p1[:2] - p0[:2], q1[:2] - q0[:2]; den = r[0] * s_[1] - r[1] * s_[0]
            if abs(den) < 1e-12: continue
            w = q0[:2] - p0[:2]; t = (w[0] * s_[1] - w[1] * s_[0]) / den; u = (w[0] * r[1] - w[1] * r[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                gap = abs((p0[2] + t * (p1[2] - p0[2])) - (q0[2] + u * (q1[2] - q0[2])))
                return float(np.linalg.norm(p0[:2] - P[0][:2])), gap
    return None

def arclen(c): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(c[:, [0, 2]], axis=0), axis=1))]
def pitch_of(d):                                          # rotation[0] for a 3D direction (fwd's inverse)
    return math.degrees(math.asin(-d[1] / np.linalg.norm(d)))
def yaw_of(d): return math.degrees(math.atan2(d[0], d[2])) % 360

if a.fix:
    import hashlib, os, re
    nid, leg = a.fix
    others = [k for k in SEGS if k != leg and nid in (SEGS[k]['a'], SEGS[k]['b'])]
    f = fwd(NODES[nid]['rotation']); P = np.array(NODES[nid]['position'])
    lside = np.dot((curve_from(leg, nid)[5] - P)[[0, 2]], f[[0, 2]]) > 0
    mate = [k for k in others if (np.dot((curve_from(k, nid)[5] - P)[[0, 2]], f[[0, 2]]) > 0) == lside]
    assert len(mate) == 1, f'no other leg on the same side as {leg}: {others}'
    cm, cl = curve_from(mate[0], nid), curve_from(leg, nid)
    sm, sl = arclen(cm), arclen(cl)
    i = int(np.searchsorted(sl, a.at)); x, z = cl[i, 0], cl[i, 2]
    j = int(np.searchsorted(sm, a.at)); y = float(cm[j, 1])        # the other leg's height at the same distance
    dm = cm[min(j + 1, len(cm) - 1)] - cm[max(j - 1, 0)]; dl = cl[min(i + 1, len(cl) - 1)] - cl[max(i - 1, 0)]
    far = SEGS[leg]['b'] if SEGS[leg]['a'] == nid else SEGS[leg]['a']
    # direction convention: keep the leg's own heading; pitch along the leg going away from the switch, as the mate's
    pa = pitch_of(dm); dl_ = dl.copy(); dl_[1] = -math.sin(math.radians(pa)) * np.linalg.norm(dl[[0, 2]]) / max(math.cos(math.radians(pa)), 1e-6)
    rot_far = NODES[far]['rotation']; same = np.dot(fwd(rot_far)[[0, 2]], dl[[0, 2]]) > 0
    yaw = yaw_of(dl) if same else (yaw_of(dl) + 180) % 360; pit = pa if same else -pa
    m_ = re.match(r'S-(.+)-([0-9a-f]{4})-(\d{6})$', leg); tag, q0 = m_.group(1), int(m_.group(3))
    qn = q0 + int(round(a.at)); new_n = f'N-{tag}-{hashlib.md5(("split" + str(qn)).encode()).hexdigest()[:4]}-{qn:06d}'
    new_s = f'S-{tag}-{hashlib.md5(str(qn).encode()).hexdigest()[:4]}-{qn:06d}'
    assert new_n not in NODES and new_s not in SEGS, (new_n, new_s)
    NODES[new_n] = {'position': [round(float(x), 3), round(y, 3), round(float(z), 3)], 'rotation': [round(pit, 3), round(yaw, 3), 0.0]}
    s = SEGS[leg]; flags = s.get('flags')
    if s['a'] == nid: s['b'] = new_n; SEGS[new_s] = {'a': new_n, 'b': far}
    else: s['a'] = new_n; SEGS[new_s] = {'a': far, 'b': new_n}
    if flags: SEGS[new_s]['flags'] = flags
    print(f'{leg} split at {a.at:.0f} m: node {new_n} at y {y:.2f} (the leg had {cl[i, 1]:.2f}), pitch {pa:+.2f} deg; new segment {new_s}')
    # the branch's rail profile for roadbed.py (x, z, rail height, flag; rail height = node height + a constant)
    rp = f'lore/terrain-survey/rail-{tag}.npy'
    if os.path.exists(rp):
        r = np.load(rp); off = float(np.array(NODES[nid]['position'])[1] - r[0, 2]) if np.hypot(*(r[0, :2] - P[[0, 2]])) < 1 else None
        if off is None: print(f'  {rp} does not start at {nid}: not rewritten, rerun roadbed by hand')
        else:
            new = np.vstack([curve_from(leg, nid), curve_from(new_s, new_n)])
            dfar = np.hypot(*(r[:, :2] - np.array(NODES[far]['position'])[[0, 2]]).T); k = int(np.argmin(dfar))
            seg_pts = new[np.r_[0, np.flatnonzero(np.diff(arclen(new)) > 0) + 1]]
            L = arclen(seg_pts); q = np.arange(0, L[-1], 1.0)
            ins = np.c_[np.interp(q, L, seg_pts[:, 0]), np.interp(q, L, seg_pts[:, 2]), np.interp(q, L, seg_pts[:, 1]) - off, np.full(len(q), r[0, 3])]
            np.save(rp, np.vstack([ins, r[k:]]).astype(np.float32)); print(f'  {rp}: first {k} samples replaced by {len(ins)}')
    json.dump(m, open('Data/Map.json', 'w', encoding='utf-8'), indent=2)
    NODES, SEGS = g['nodes'], g['segments']
    a.node = nid

segs_at = {}
for k, s in SEGS.items():
    for e in ('a', 'b'): segs_at.setdefault(s[e], []).append(k)
only = a.only.split(',') if a.only else None
bad = 0
for nid, ss in segs_at.items():
    if len(ss) != 3 or (a.node and nid != a.node) or (only and not any(nid.startswith(p) or any(x.startswith(p) for x in ss) for p in only)): continue
    f = fwd(NODES[nid]['rotation']); P = np.array(NODES[nid]['position'])
    side = {k: np.dot((curve_from(k, nid)[5] - P)[[0, 2]], f[[0, 2]]) > 0 for k in ss}
    legs = [k for k in ss if list(side.values()).count(side[k]) == 2]
    if len(legs) != 2: print(f'{nid}: odd switch, sides {side}'); continue
    ca, cb = chain_from(legs[0], nid), chain_from(legs[1], nid)
    al, ar = rails(ca); bl, br = rails(cb)
    hit = cross(al, br) or cross(ar, bl)
    ok = bool(hit) and hit[1] <= 0.02
    # divergence of the leg centre lines along the way, and the frog angle at the node
    d0 = (ca[1] - ca[0])[[0, 2]]; e0 = (cb[1] - cb[0])[[0, 2]]
    frog = math.degrees(math.acos(np.clip(np.dot(d0, e0) / np.linalg.norm(d0) / np.linalg.norm(e0), -1, 1)))
    dya, dyb = ca[-1, 1] - ca[0, 1], cb[-1, 1] - cb[0, 1]
    if not ok or a.node:
        bad += not ok
        why = 'no plan crossing' if not hit else f'frog {hit[0]:.1f} m out, rails {hit[1] * 100:.0f} cm apart in height'
        print(f'{nid}: {"ok" if ok else "FAILS"} ({why})  legs {legs[0]} {dya:+.2f} m / {legs[1]} {dyb:+.2f} m, angle at node {frog:.1f} deg')
print(f'{bad} switch(es) the game would not lay out')
