"""Turtle track geometry in map metres (x east, z north). Bearings in degrees clockwise
from north. A Path is built from straights and circular curves; turnouts and ladders are
built from Paths. Everything samples to polylines for drawing or for Map.json."""
import math
import numpy as np

MAX_ARC = 20.0

class Path:
    def __init__(self, x, z, bearing, name='', kind='main'):
        self.pts = [(x, z)]; self.b = bearing; self.name = name; self.kind = kind; self.marks = []
        # verts: (x, z, bearing) at every straight/curve end (curves split every MAX_ARC deg): where map nodes go, so each
        # game segment (a cubic Bezier between two nodes' positions and headings) is one straight or one short arc
        self.verts = [(x, z, bearing)]
    @property
    def end(self): return self.pts[-1]
    def straight(self, L, step=5.0):
        x, z = self.end; n = max(1, int(abs(L) / step)); r = math.radians(self.b)
        for i in range(1, n + 1):
            self.pts.append((x + math.sin(r) * L * i / n, z + math.cos(r) * L * i / n))
        if abs(L) > 1e-6: self.verts.append((*self.pts[-1], self.b))
        return self
    def curve(self, R, angle, step=5.0):
        """angle > 0 turns right (bearing increases), < 0 turns left."""
        x, z = self.end; s = 1 if angle > 0 else -1; b0 = math.radians(self.b)
        cx, cz = x + s * R * math.cos(b0), z - s * R * math.sin(b0)   # centre to the turn side
        n = max(2, int(abs(math.radians(angle)) * R / step))
        for i in range(1, n + 1):
            b = b0 + math.radians(angle) * i / n
            self.pts.append((cx - s * R * math.cos(b), cz + s * R * math.sin(b)))
        k = max(1, math.ceil(abs(angle) / MAX_ARC - 1e-9))
        for j in range(1, k + 1):
            b = b0 + math.radians(angle) * j / k
            self.verts.append((cx - s * R * math.cos(b), cz + s * R * math.sin(b), self.b + angle * j / k))
        self.b += angle
        return self
    def to_bearing(self, target, R):
        d = (target - self.b + 540) % 360 - 180
        return self.curve(R, d) if abs(d) > 1e-6 else self
    def mark(self, label):
        self.marks.append((label, self.end, self.b)); return self
    def length(self):
        p = np.array(self.pts); return float(np.hypot(*np.diff(p, axis=0).T).sum())
    def array(self): return np.array(self.pts)

def point_on(path, s):
    """Point and bearing at distance s along a path."""
    p = path.array(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    i = int(np.clip(np.searchsorted(d, s) - 1, 0, len(p) - 2)); t = (s - d[i]) / max(d[i+1] - d[i], 1e-9)
    x, z = p[i] + t * (p[i+1] - p[i]); b = math.degrees(math.atan2(*(p[i+1] - p[i])))
    return float(x), float(z), b

def turnout_to_offset(main, s, offset, length, R=90.0, frog=9.5, name='', kind='yard', reverse=False):
    """Track leaving `main` at distance s, reverse-curving onto a parallel at `offset` m
    (positive = right of main's direction) and running `length` m. reverse=True leaves
    backwards (for the far ladder)."""
    x, z, b = point_on(main, s)
    if reverse: b = (b + 180) % 360; offset = -offset
    side = 1 if offset > 0 else -1; d = abs(offset); th = math.radians(frog)
    L = max(0.0, (d - 2 * R * (1 - math.cos(th))) / math.sin(th))
    if L == 0.0:  # small offset: shallower angle
        th = math.acos(1 - d / (2 * R)); frog = math.degrees(th)
    p = Path(x, z, b, name, kind).curve(R, side * frog).straight(L).curve(R, -side * frog)
    if length > 0: p.straight(length)
    return p

def ladder_track(main, s0, s1, offset, R=90.0, frog=9.5, name='', kind='yard'):
    """Yard track: leaves main at s0 (forward), runs parallel at offset, rejoins main at s1."""
    a = turnout_to_offset(main, s0, offset, 0, R, frog)
    b_ = turnout_to_offset(main, s1, offset, 0, R, frog, reverse=True)
    A = a.array(); B = b_.array()[::-1]
    gap = float(np.hypot(*(B[0] - A[-1]))); n = max(1, int(gap / 5.0))
    mid = [tuple(A[-1] + (B[0] - A[-1]) * i / n) for i in range(1, n)]          # the straight between, every ~5 m
    p = Path(*A[0], 0, name, kind); p.pts = [tuple(q) for q in A] + mid + [tuple(q) for q in B]
    p.verts = list(a.verts) + [(vx, vz, (vb + 180) % 360) for vx, vz, vb in b_.verts[::-1]]
    return p

def _arc(R, b, a):
    """Displacement (dx, dz) of a curve of radius R turning a degrees (signed) from bearing b."""
    s = 1 if a > 0 else -1; b0 = math.radians(b); b1 = math.radians(b + a)
    return s * R * (math.cos(b0) - math.cos(b1)), s * R * (math.sin(b1) - math.sin(b0))

def connect(path, x, z, bearing, R, step=5.0):
    """Extend `path` with curve-straight-curve (radius R) to end exactly at (x, z) on `bearing`:
    pins a track end that something else starts from. Picks the shortest of the four turn-side
    combinations. Returns (bearing of the straight, distance along path where the straight starts)."""
    x0, z0 = path.end; b0 = path.b; best = None
    def resid(beta, s1, s2):
        a1 = s1 * ((s1 * (beta - b0)) % 360); a2 = s2 * ((s2 * (bearing - beta)) % 360)
        d1 = _arc(R, b0, a1) if abs(a1) > 1e-9 else (0.0, 0.0); d2 = _arc(R, beta, a2) if abs(a2) > 1e-9 else (0.0, 0.0)
        rx, rz = x - x0 - d1[0] - d2[0], z - z0 - d1[1] - d2[1]; u = math.radians(beta)
        return rx * math.cos(u) - rz * math.sin(u), rx * math.sin(u) + rz * math.cos(u), a1, a2
    for s1 in (1, -1):
        for s2 in (1, -1):
            betas = np.arange(0, 360.0001, 0.05); cs = [resid(b_, s1, s2)[0] for b_ in betas]
            for k in range(1, len(betas)):
                if cs[k - 1] * cs[k] > 0 or abs(cs[k] - cs[k - 1]) > R: continue
                lo, hi, clo = betas[k - 1], betas[k], cs[k - 1]
                for _ in range(60):
                    mid = (lo + hi) / 2; cm = resid(mid, s1, s2)[0]
                    if cm * clo > 0: lo, clo = mid, cm
                    else: hi = mid
                c, L, a1, a2 = resid(lo, s1, s2)
                if L >= 0 and abs(c) < 1e-3:
                    tot = L + R * (abs(math.radians(a1)) + abs(math.radians(a2)))
                    if best is None or tot < best[0]: best = (tot, lo, L, a1, a2)
    if best is None: raise ValueError(f'connect: no curve-straight-curve at R {R} to ({x}, {z})')
    _, beta, L, a1, a2 = best
    if abs(a1) > 1e-6: path.curve(R, a1, step)
    s_straight = path.length()
    path.straight(L, step)
    if abs(a2) > 1e-6: path.curve(R, a2, step)
    while len(path.pts) > 2 and math.dist(path.pts[-2], (x, z)) < 1.0: path.pts.pop()   # no sliver segment at the pin
    path.pts[-1] = (x, z); path.b = bearing
    while len(path.verts) > 2 and math.dist(path.verts[-2][:2], (x, z)) < 1.0: path.verts.pop()
    path.verts[-1] = (x, z, bearing)
    return beta % 360, s_straight

def ladder(main, s0, offsets, R=120.0, frog=9.5, reverse=False):
    """A yard ladder off `main` at s0: one lead leaving at the frog angle, each yard track leaving the lead on its own
    switch and curving back parallel to the main at its offset (signed as in turnout_to_offset; all one side). The
    farthest track is the lead itself curving back, so it has no switch. reverse=True builds it backwards from s0
    (the far end of a yard). Returns (lead, starts): the lead Path, and for each offset a Path from its switch on the
    lead (or the lead's end) to where it runs parallel, in the main's direction of travel order of the input."""
    x, z, b = point_on(main, s0)
    side = 1 if offsets[0] > 0 else -1
    if reverse: b = (b + 180) % 360; side = -side
    th = math.radians(frog); order = sorted(range(len(offsets)), key=lambda k: abs(offsets[k]))
    u = {k: (abs(offsets[k]) - 2 * R * (1 - math.cos(th))) / math.sin(th) for k in order}
    if u[order[0]] < 0: raise ValueError(f'ladder: offset {offsets[order[0]]} too small for R {R}, frog {frog}')
    lead = Path(x, z, b, '', 'yard').curve(R, side * frog)
    starts, done = {}, 0.0
    for k in order:
        lead.straight(u[k] - done); done = u[k]
        starts[k] = Path(*lead.end, lead.b, '', 'yard').curve(R, -side * frog)
    return lead, [starts[k] for k in range(len(offsets))]

def yard_tracks(main, s0, s1, offsets, R=120.0, frog=9.5, names=(), kind='yard'):
    """Double-ended yard tracks between a ladder at s0 and a mirrored one at s1. Returns (west lead, east lead, tracks);
    each track runs from its switch on the west lead to its switch on the east lead."""
    lw, sw = ladder(main, s0, offsets, R, frog)
    le, se = ladder(main, s1, offsets, R, frog, reverse=True)
    return lw, le, [join(a, e, names[k] if k < len(names) else '', kind) for k, (a, e) in enumerate(zip(sw, se))]

def join(a, e, name='', kind='yard'):
    """One track from path a (run forwards) to path e (built backwards from its far end): a, the straight between, e
    reversed. a and e must end on one line, facing each other (two ladders' or turnouts' parallel ends)."""
    p = Path(*a.pts[0], a.verts[0][2], name, kind)
    p.pts = list(a.pts); p.verts = list(a.verts); p.b = a.b
    p.straight(math.dist(p.end, e.verts[-1][:2]))
    p.pts += [tuple(q) for q in e.array()[::-1][1:]]
    p.verts = p.verts[:-1] + [(vx, vz, (vb + 180) % 360) for vx, vz, vb in e.verts[::-1]]
    p.b = (e.verts[0][2] + 180) % 360
    return p
