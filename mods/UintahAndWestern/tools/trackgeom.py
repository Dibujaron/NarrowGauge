"""Turtle track geometry in map metres (x east, z north). Bearings in degrees clockwise
from north. A Path is built from straights and circular curves; turnouts and ladders are
built from Paths. Everything samples to polylines for drawing or for Map.json."""
import math
import numpy as np

class Path:
    def __init__(self, x, z, bearing, name='', kind='main'):
        self.pts = [(x, z)]; self.b = bearing; self.name = name; self.kind = kind; self.marks = []
    @property
    def end(self): return self.pts[-1]
    def straight(self, L, step=5.0):
        x, z = self.end; n = max(1, int(abs(L) / step)); r = math.radians(self.b)
        for i in range(1, n + 1):
            self.pts.append((x + math.sin(r) * L * i / n, z + math.cos(r) * L * i / n))
        return self
    def curve(self, R, angle, step=5.0):
        """angle > 0 turns right (bearing increases), < 0 turns left."""
        x, z = self.end; s = 1 if angle > 0 else -1; b0 = math.radians(self.b)
        cx, cz = x + s * R * math.cos(b0), z - s * R * math.sin(b0)   # centre to the turn side
        n = max(2, int(abs(math.radians(angle)) * R / step))
        for i in range(1, n + 1):
            b = b0 + math.radians(angle) * i / n
            self.pts.append((cx - s * R * math.cos(b), cz + s * R * math.sin(b)))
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
    p = Path(*A[0], 0, name, kind); p.pts = [tuple(q) for q in A] + [tuple(q) for q in B]
    return p
