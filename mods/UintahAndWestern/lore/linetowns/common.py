"""Shared helpers for the line towns, the lineside camps and the farmland (lore/linetowns/*.py), on top of tools/scenery.py.

- station(M, key): a station's centre (x, z), rail height and the line it is on, from its passenger-stop track span.
- Frame: a running frame along the main line near a point: P(s, off) is s metres along the main from the origin and
  off metres to its right (negative: left), as the curve actually runs (not a straight chord).
- spot(): the best place in a window of (s, off) for a building: level ground near a wanted height, clear of track and
  creeks.
- Village helpers: house lots with outbuildings, a ranch, the railroad's section house and tool house.
"""
import sys, os, json, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from scenery import Scene, unit, rot, brg, CATALOG, owned_elsewhere

N_ = 'rtm.mow.nick-building-pack/'; T_ = 'rtm.mow.terrahs-city-structures/'; RX = 'rtm.mow.rex-house-pack4/'

def load_map():
    return json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8'))

def station(M, key):
    """(centre xz, rail y, line prefix) of a passenger station, from its track span's segments."""
    N, S = M['graph']['nodes'], M['graph']['segments']
    sp = list(M['ops']['stations'][key]['passengerStop']['trackSpans'].values())[0]
    segs = [s.split('|')[0] for s in sp]
    P = np.array([N[S[s][e]]['position'] for s in segs for e in 'ab'])
    c = P.mean(0)
    return c[[0, 2]], float(c[1]), segs[0].split('-')[1]

def line_of(M, xz, r=300.0):
    """The prefix ('ml', 'vs') of the main-line nodes nearest a point."""
    N = M['graph']['nodes']; best = (1e18, None)
    for k, n in N.items():
        p = k.split('-')
        if len(p) < 3 or p[1] not in ('ml', 'vs', 'vu'): continue
        d = (n['position'][0] - xz[0]) ** 2 + (n['position'][2] - xz[1]) ** 2
        if d < best[0]: best = (d, p[1])
    return best[1]


class Frame:
    """The main line near origin o (x, z) as a 1 m polyline; s = 0 at the point nearest o, increasing toward
    `toward` (a bearing, roughly the line's direction there)."""
    def __init__(self, scene, o, line, toward=None, half=700.0):
        tr = scene.track
        o = np.asarray(o, float)
        d = np.hypot(tr.P[:, 0] - o[0], tr.P[:, 2] - o[1]); m = d < half
        P = tr.P[m]; main = np.array([s.startswith(f'S-{line}-') for s in tr.sid[m]])
        # Sidings split the main into their own segments (S-sd-*), so the chain runs over all track: from the main
        # sample nearest o, both ways, each step to the sample 1.5-4 m ahead that turns least, main samples preferred
        # (sound where the line doesn't double back within `half`)
        from scipy.spatial import cKDTree
        t = cKDTree(P[:, [0, 2]]); dm = np.where(main, np.hypot(P[:, 0] - o[0], P[:, 2] - o[1]), 1e18); i0 = int(np.argmin(dm))
        js = [j for j in t.query_ball_point(P[i0, [0, 2]], 6.0) if main[j] and j != i0]
        far = max(js, key=lambda j: np.hypot(*(P[j, [0, 2]] - P[i0, [0, 2]])))
        u0 = P[far, [0, 2]] - P[i0, [0, 2]]; u0 /= np.hypot(*u0)
        def walk(u):
            cur = P[i0, [0, 2]].copy(); out = []
            while True:
                js = t.query_ball_point(cur, 4.0); best = None
                for j in js:
                    v = P[j, [0, 2]] - cur; L = np.hypot(*v)
                    if L < 1.5: continue
                    ang = math.degrees(math.acos(np.clip(np.dot(v / L, u), -1, 1)))
                    if ang > 12: continue
                    sc_ = ang + (0 if main[j] else 6.0)
                    if best is None or sc_ < best[0]: best = (sc_, j)
                if best is None: break
                j = best[1]; v = P[j, [0, 2]] - cur; u = v / np.hypot(*v); cur = P[j, [0, 2]].copy(); out.append(j)
                if len(out) > 2 * half: break
            return out
        order = walk(-u0)[::-1] + [i0] + walk(u0)
        Q = P[order]
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q[:, [0, 2]], axis=0).T))]
        ss = np.arange(0, L[-1], 1.0)
        self.xz = np.c_[np.interp(ss, L, Q[:, 0]), np.interp(ss, L, Q[:, 2])]
        self.y = np.interp(ss, L, Q[:, 1])
        k = int(np.argmin(np.hypot(*(self.xz - o).T)))
        self.s0 = float(ss[k]); self.ss = ss - self.s0
        if toward is not None:
            b = brg(*(self.xz[min(k + 5, len(ss) - 1)] - self.xz[max(k - 5, 0)]))
            if abs((b - toward + 180) % 360 - 180) > 90:
                self.xz = self.xz[::-1]; self.y = self.y[::-1]; self.ss = -self.ss[::-1]
        self.scene = scene

    def _i(self, s): return int(np.clip(np.searchsorted(self.ss, s), 0, len(self.ss) - 1))
    def dir(self, s):
        i = self._i(s); a, b = self.xz[max(i - 4, 0)], self.xz[min(i + 4, len(self.xz) - 1)]
        u = b - a; return u / np.hypot(*u)
    def right(self, s): u = self.dir(s); return np.array([u[1], -u[0]])
    def P(self, s, off=0.0):
        i = self._i(s); return self.xz[i] + self.right(s) * off
    def rail(self, s): return float(self.y[self._i(s)])
    def bearing(self, s): return brg(*self.dir(s))
    def toward_track(self, off, s):
        """Unit vector from a point off the line back toward it (for buildings that face the track)."""
        return -self.right(s) * np.sign(off)
    def s_range(self): return float(self.ss[0]), float(self.ss[-1])


def spot(S, F, s_rng, off_rng, want=None, clear=6.0, creek=4.0, size=10.0, step=4.0):
    """Best (s, off) in the window for a building about `size` m across: least relief under it, near the height `want`
    (default: the ground's own), at least `clear` m from any track and `creek` m from a creek's bed. None if nothing fits."""
    best = None
    for s in np.arange(s_rng[0], s_rng[1] + 0.01, step):
        for off in np.arange(off_rng[0], off_rng[1] + 0.01, step if off_rng[1] > off_rng[0] else 1):
            c = F.P(s, off); u = F.dir(s); r = F.right(s)
            q = [c + u * a + r * b for a in (-size / 2, 0, size / 2) for b in (-size / 2, 0, size / 2)]
            if S.track.dist(q)[0].min() < clear or S.creek_gap(q).min() < creek: continue
            try: h = np.array([S.ground.h(*p) for p in q])
            except FileNotFoundError: continue
            cost = np.ptp(h) + (0.3 * abs(np.median(h) - want) if want is not None else 0)
            if best is None or cost < best[0]: best = (cost, float(s), float(off))
    return None if best is None else best[1:]


# ---- village helpers ------------------------------------------------------------------------------------------------
HOUSES = ['rr/1860s-farm-house', 'rr/farm-house-02', 'rr/rural-house-01', 'rr/1860s-farm-house', N_ + 'cass-company-house',
          'rr/suburban-cottage-01', 'rr/farm-house-02']
SHEDS = [('rr/barn', 0.12), (RX + 'rex-am-barn', 0.25), (N_ + 'wp-y-carcross-maintenance-shed', 0.12), ('rr/utility-shed', 0.2),
         (N_ + 'wp-y-carcross-shed', 0.2)]

def outbuilding(rng):
    r = rng.random(); acc = 0.0
    for ident, p in SHEDS:
        acc += p
        if r < acc:
            d = Scene.depth(ident)
            return [(ident, rng.uniform(-6, 6), rng.uniform(4, 10) if d < 8 else rng.uniform(7, 13), rng.uniform(-14, 14))]
    return []

def house_lot(rng, lot, houses=HOUSES, label='', back=True, setback=(11.0, 15.0)):
    """Row items for one house lot `lot` m wide: padding, the house (off square a little, set back), padding."""
    h = rng.choice(houses); w = Scene.frontage(h)
    pad = max((lot - w) / 2, 0.5)
    return [pad, {'id': h, 'label': label, 'setback': rng.uniform(*setback), 'back': outbuilding(rng) if back else [],
                  'turn': rng.uniform(-5, 5)}, pad]

def _sat(p1, p2, tol=0.3):
    for poly in (p1, p2):
        for i in range(2):
            e = poly[(i + 1) % 4] - poly[i]; ax = np.array([-e[1], e[0]]) / np.hypot(*e)
            a = p1 @ ax; b = p2 @ ax
            if a.max() - tol <= b.min() or b.max() - tol <= a.min(): return False
    return True

def prop_ok(S, p, others, max_relief=2.5, why=None, gap=0.5):
    """Whether a placed prop keeps its clearance to track, creeks, streets and the props in `others`, on ground that
    varies at most max_relief under it."""
    E = p['poly']; c = E.mean(0); q = np.vstack([E, c, (E + c) / 2])
    def no(msg):
        if why is not None: why.append(f"{p['label'] or p['id'].split('/')[-1]}: {msg}")
        return False
    if S.track.dist(q)[0].min() < p['clear']: return no('track')
    if S.creek_gap(q).min() < 2.0: return no('creek')
    try: h = np.array([S.ground.h(*v) for v in q])
    except (FileNotFoundError, ValueError): return no('off the tiles')
    if np.ptp(h) > max_relief: return no(f'ground varies {np.ptp(h):.1f} m')
    if not p.get('street_ok'):
        for st in S.streets.values():
            Q = np.array([S.at(st['key'], v)[0] for v in np.arange(0, st['s'][-1], 2.0)])
            if len(Q) and np.hypot(*(Q[:, None, :] - q[None, :, :]).transpose(2, 0, 1)).min() < st['width'] / 2 + 1.0: return no('in a street')
    for o in others:
        if o is not p and np.hypot(o['x'] - p['x'], o['z'] - p['z']) < 80 and _sat(E, o['poly'], tol=-gap): return no('overlap')
    return True

def guarded(S, fn, max_relief=2.5, why=None, gap=0.5):
    """Run fn(), which places props; keep them only if every one passes prop_ok. Returns whether they were kept."""
    n0 = len(S.props); fn(); new = S.props[n0:]
    if all(prop_ok(S, p, S.props[:n0] + new, max_relief, why, gap) for p in new): return True
    del S.props[n0:]; return False

def s_near(S, key, xz):
    """Distance along a street to its point nearest xz."""
    st = S.streets[key]; ss = np.arange(0, st['s'][-1], 0.5)
    Q = np.array([S.at(key, v)[0] for v in ss]); return float(ss[np.argmin(np.hypot(*(Q - np.asarray(xz)).T))])

def place_free(S, ident, C, n, label='', folder='Town', clear=5.0, tries=12, rng=None, max_relief=3.0, **kw):
    """S.facing at C toward n, nudged around until it overlaps nothing already placed and keeps `clear` from track.
    Returns the prop or None."""
    rng = rng or random.Random(7)
    for k in range(tries):
        dc = np.zeros(2) if k == 0 else np.array([rng.uniform(-1, 1), rng.uniform(-1, 1)]) * (3 + 2 * k)
        p = S.facing(ident, np.asarray(C) + dc, n, label=label, folder=folder, clear=clear, **kw)
        if prop_ok(S, p, S.props[:-1], max_relief): return p
        S.props.pop()
    if label: print(f'   (no room for {label} near ({C[0]:.0f}, {C[1]:.0f}))')
    return None

def ranch(S, C, n, rng, label='Ranch', folder='Ranches', barns=2):
    """A ranch headquarters at C facing n: the house, a big barn and sheds behind, loosely arranged."""
    out = [place_free(S, rng.choice(['rr/farm-house-02', 'rr/1860s-farm-house', 'rr/rural-house-01']), C, n, label=f'{label} house',
                      folder=folder, rng=rng, turn=rng.uniform(-6, 6))]
    left = np.array([-n[1], n[0]])
    for j in range(barns):
        ident = 'rr/barn' if j == 0 else rng.choice([RX + 'rex-am-barn', N_ + 'wp-y-carcross-maintenance-shed'])
        Cb = np.asarray(C) - n * rng.uniform(22, 34) + left * (j - 0.5) * rng.uniform(16, 24)
        out.append(place_free(S, ident, Cb, n if rng.random() < 0.5 else left, label=f'{label} barn' if j == 0 else '', folder=folder,
                              rng=rng, turn=rng.uniform(-10, 10)))
    for _ in range(rng.randint(1, 2)):
        Cs = np.asarray(C) - n * rng.uniform(8, 16) + left * rng.choice([-1, 1]) * rng.uniform(12, 20)
        ident = rng.choice(['rr/utility-shed', N_ + 'wp-y-carcross-shed', 'rr/coal-dealer-shed'])
        if ident == 'rr/coal-dealer-shed':
            # the coal dealer's bunker shed was a third of all ranch outbuildings, 276 on the farmland (author, 2026-12-20,
            # playthrough 1: "we overuse the coal-bunker prop"): one in five keeps it, the rest are another shed or a
            # wagon parked in the yard. A separate generator, so the ranch's other draws (and the farm layout) stay put.
            alt = random.Random(int(abs(Cs[0]) * 10 + abs(Cs[1]) * 7))
            ident = alt.choices(['rr/coal-dealer-shed', 'rr/utility-shed', N_ + 'wp-y-carcross-shed', 'dibujaron/ws-vehicle-farmwagon',
                                 'dibujaron/ws-vehicle-haywagon'], weights=[2, 2, 2, 2, 2])[0]
        out.append(place_free(S, ident, Cs, n, folder=folder, rng=rng, turn=rng.uniform(-15, 15)))
    return out


def store_ff(label, v=1, floor='mow21-terrah-first-floor'):
    """A frame false-front store: Western Structures' falsefront.py, front v (1-3), the door in the middle or, for
    the Terrah offset-door floor names the towns were written with, at one side. Replaced the stores stacked from
    Terrah's parts (floor, slope roof, false front, cap), whose roof showed a diagonal stripe through the false
    front (author, 2026-12-21)."""
    return {'id': 'dibujaron/ws-falsefront-%d%s' % (v, '-offset' if 'offset' in floor else ''), 'label': label}

def lots(S, rng, key, side, s0, n, lot=30.0, direction=1, back=True, setback=(11.0, 15.0), max_relief=2.5):
    """n house lots along a street from street distance s0; a lot whose house or outbuildings don't fit is left empty."""
    for i in range(n):
        si = s0 + direction * i * lot
        if si < 0 or si > S.streets[key]['s'][-1]: continue
        items = house_lot(rng, lot, back=back, setback=setback)
        guarded(S, lambda: S.row(key, side, si, items, 0.0, folder='Houses', direction=direction), max_relief)
    return s0 + direction * n * lot

def row_g(S, key, side, s0, items, setback, direction=1, folder='Town', max_relief=3.5):
    """S.row, one item at a time, each kept only if it fits (prop_ok); the ones that don't are reported."""
    s = s0
    for it in items:
        if isinstance(it, (int, float)): s += direction * it; continue
        it_ = {'id': it} if isinstance(it, str) else it
        why = []
        if not guarded(S, lambda: S.row(key, side, s, [it_], setback, folder=folder, direction=direction), max_relief, why, gap=-0.05):
            print(f'   (left out: {"; ".join(why)})')
        s += direction * Scene.frontage(it_['id'])
    return s


def draw(S, fn, title, box=None, F=None):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    x0, z0, x1, z1 = box or S.box
    fig, ax = plt.subplots(figsize=(12, 12 * (z1 - z0) / (x1 - x0) + 0.6))
    xs = np.arange(x0, x1, 5.0); zs = np.arange(z0, z1, 5.0)
    try:
        G = np.array([[S.ground.h(x, z) for x in xs] for z in zs])
        ax.contour(xs, zs, G, levels=np.arange(np.floor(G.min()), G.max() + 1, 1.0), colors='#c9b99a', linewidths=0.4)
    except FileNotFoundError: pass
    for t in S.trees_:
        fc = {50: '#3a7d2c', 30: '#b5d99c', 70: '#e3c46a', 22: '#c9a878', 40: '#8fa37a'}.get(t['biome'], '#cccccc')
        ax.add_patch(Polygon(t['poly'], closed=True, fc=fc, ec='none', alpha=0.85 if t['biome'] == 50 else 0.6, zorder=0.5 if t.get('fill') else 1.5))
    for k, st in S.streets.items():
        for v in np.arange(0, st['s'][-1], 1.0):
            q, d = S.at(k, v); l = np.array([-d[1], d[0]]) * st['width'] / 2
            ax.plot(*np.array([q - l, q + l]).T, '-', color='#d8c39a', lw=1.2, zorder=1)
        m = st['P'][len(st['P']) // 2]
        ax.text(*m, st['name'], fontsize=6, color='#6b5530', ha='center', zorder=5, clip_on=True)
    if len(S.creek): ax.scatter(S.creek[:, 0], S.creek[:, 1], s=1, c='#4a90c2', zorder=1.2)
    for sid in np.unique(S.track.sid):
        q = S.track.P[S.track.sid == sid]; ax.plot(q[:, 0], q[:, 2], '-', color='#333', lw=0.8, zorder=2)
    for p in S.props:
        col = '#c0392b' if p['id'].startswith('dibujaron') else '#2e86c1' if p['id'].startswith('rtm') else '#27ae60'
        ax.add_patch(Polygon(p['poly'], closed=True, fc=col, ec='k', lw=0.3, alpha=0.85, zorder=3))
        if p['label']: ax.text(p['x'], p['z'], p['label'], fontsize=5, zorder=6, clip_on=True)
    ax.set_xlim(x0, x1); ax.set_ylim(z0, z1); ax.set_aspect('equal'); ax.set_title(title, fontsize=9)
    fig.savefig(fn, dpi=100, bbox_inches='tight'); plt.close(fig)
