"""Signs: boards, and the lettering on them. No two of these should look like one shop made them (author, 2026-12-30).

Two ways to letter:
- face="alfa" and the others in FACES: a professional sign painter's or maker's lettering, from open-licensed fonts
  (fonts/, SIL OFL) meshed. For the stores, the hotels, the Ewing works.
- hand=N: whoever had a brush. Single-stroke capitals drawn here, N picking the hand (its weight, width, slant and
  care); every letter is drawn afresh, so no two Es match. For the railroad's own signs and the small trades.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
FACES = {"alfa": "AlfaSlabOne-Regular.ttf", "bevan": "Bevan-Regular.ttf", "holtwood": "HoltwoodOneSC-Regular.ttf",
         "gothic": "LeagueGothic-wdth.ttf", "rye": "Rye-Regular.ttf", "stencil": "StardosStencil-Bold.ttf"}
PAINT = 0.012                                                   # how far lettering stands off its board (m)

# Single-stroke capitals on a cap height of 1: width, then strokes. "c" strokes are smoothed through their points.
O = ("c", [(.34, 1), (.1, .87), (0, .5), (.1, .13), (.34, 0), (.58, .13), (.68, .5), (.58, .87), (.34, 1)])
GLYPHS = {
    "A": (.66, [("l", [(0, 0), (.33, 1), (.66, 0)]), ("l", [(.12, .33), (.54, .33)])]),
    "B": (.56, [("l", [(0, 0), (0, 1)]), ("c", [(0, 1), (.32, 1), (.48, .89), (.48, .65), (.32, .53), (0, .53)]),
                ("c", [(0, .53), (.36, .53), (.56, .4), (.56, .13), (.36, 0), (0, 0)])]),
    "C": (.6, [("c", [(.6, .8), (.48, .96), (.32, 1), (.1, .87), (0, .5), (.1, .13), (.32, 0), (.48, .04), (.6, .2)])]),
    "D": (.6, [("l", [(0, 0), (0, 1)]), ("c", [(0, 1), (.28, 1), (.5, .86), (.6, .5), (.5, .14), (.28, 0), (0, 0)])]),
    "E": (.5, [("l", [(.5, 1), (0, 1), (0, 0), (.5, 0)]), ("l", [(0, .53), (.4, .53)])]),
    "F": (.48, [("l", [(.48, 1), (0, 1), (0, 0)]), ("l", [(0, .52), (.38, .52)])]),
    "G": (.64, [("c", [(.6, .82), (.48, .96), (.32, 1), (.1, .87), (0, .5), (.1, .13), (.32, 0), (.5, .04), (.62, .16)]),
                ("l", [(.36, .44), (.63, .44), (.63, .06)])]),
    "H": (.58, [("l", [(0, 0), (0, 1)]), ("l", [(.58, 0), (.58, 1)]), ("l", [(0, .52), (.58, .52)])]),
    "I": (.0, [("l", [(0, 0), (0, 1)])]),
    "J": (.44, [("c", [(.44, 1), (.44, .55), (.43, .18), (.24, 0), (.06, .08), (0, .26)])]),
    "K": (.58, [("l", [(0, 0), (0, 1)]), ("l", [(.55, 1), (0, .42)]), ("l", [(.18, .6), (.58, 0)])]),
    "L": (.48, [("l", [(0, 1), (0, 0), (.48, 0)])]),
    "M": (.76, [("l", [(0, 0), (.04, 1), (.38, .22), (.72, 1), (.76, 0)])]),
    "N": (.6, [("l", [(0, 0), (0, 1), (.6, 0), (.6, 1)])]),
    "O": (.68, [O]),
    "P": (.54, [("l", [(0, 0), (0, 1)]), ("c", [(0, 1), (.34, 1), (.54, .87), (.54, .59), (.34, .46), (0, .46)])]),
    "Q": (.68, [O, ("l", [(.42, .26), (.7, -.06)])]),
    "R": (.58, [("l", [(0, 0), (0, 1)]), ("c", [(0, 1), (.34, 1), (.54, .88), (.54, .62), (.34, .49), (0, .49)]),
                ("l", [(.28, .49), (.58, 0)])]),
    "S": (.54, [("c", [(.52, .83), (.4, .97), (.26, 1), (.07, .91), (.02, .74), (.12, .59), (.4, .45), (.53, .28), (.47, .08), (.27, 0),
                       (.1, .04), (0, .19)])]),
    "T": (.6, [("l", [(0, 1), (.6, 1)]), ("l", [(.3, 1), (.3, 0)])]),
    "U": (.58, [("c", [(0, 1), (0, .6), (.02, .24), (.14, .04), (.29, 0), (.44, .04), (.56, .24), (.58, .6), (.58, 1)])]),
    "V": (.62, [("l", [(0, 1), (.31, 0), (.62, 1)])]),
    "W": (.86, [("l", [(0, 1), (.2, 0), (.43, .8), (.66, 0), (.86, 1)])]),
    "X": (.6, [("l", [(0, 0), (.6, 1)]), ("l", [(0, 1), (.6, 0)])]),
    "Y": (.6, [("l", [(0, 1), (.3, .48), (.6, 1)]), ("l", [(.3, .48), (.3, 0)])]),
    "Z": (.56, [("l", [(0, 1), (.56, 1), (0, 0), (.56, 0)])]),
    "-": (.3, [("l", [(0, .5), (.3, .5)])]),
    "&": (.66, [("c", [(.64, 0), (.4, .3), (.16, .68), (.18, .92), (.32, 1)]),
                ("c", [(.32, 1), (.45, .9), (.42, .7), (.1, .42), (.02, .2), (.14, .02), (.34, 0)]), ("c", [(.34, 0), (.52, .14), (.62, .4)])]),
}
# the hands: brush width, letter width, slant, gap between letters (all on cap height 1), and how unsteady (0..1)
HANDS = {1: dict(brush=.15, wide=1.0, slant=0.0, gap=.26, loose=.35),       # took some care, ruled a line first
         2: dict(brush=.19, wide=.86, slant=.0, gap=.28, loose=1.0),        # a fat brush and no line
         3: dict(brush=.12, wide=1.12, slant=.16, gap=.24, loose=.6),       # quick and leaning
         4: dict(brush=.17, wide=.74, slant=-.03, gap=.25, loose=.7)}       # tall and narrow


def _curve(pts, step=4):
    p = [pts[-2], *pts, pts[1]] if pts[0] == pts[-1] else [pts[0], *pts, pts[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(step):
            u = i / step
            out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u
                                   + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u ** 3) for k in (0, 1)))
    return out + [pts[-1]]


def _stroke(bm, place, pts, w, taper):
    """One pull of the brush: a ribbon along pts, mitred, w wide, thinning by `taper` at its end. Pts that end where they
    began make a ring (an O), an even w all round."""
    ring = pts[0] == pts[-1]
    P2 = [Vector(p) for p in pts]
    dirs = [(q - p).normalized() for p, q in zip(P2, P2[1:])]
    if ring:
        P2, taper = P2[:-1], 0.0
    else:
        P2[0] = P2[0] - dirs[0] * w * .35
        P2[-1] = P2[-1] + dirs[-1] * w * .35
    rings = []
    for i, p in enumerate(P2):
        d0, d1 = dirs[i - 1 if i or ring else 0], dirs[min(i, len(dirs) - 1)]
        n0, n1 = Vector((-d0.y, d0.x)), Vector((-d1.y, d1.x))
        m = n0 + n1
        m = m.normalized() if m.length > .2 else n1
        h = w / 2 * (1 - taper * i / (len(P2) - 1)) / max(m.dot(n1), .45)
        rings.append([bm.verts.new(place(q, z)) for q, z in ((p + m * h, 0), (p - m * h, 0), (p - m * h, 1), (p + m * h, 1))])
    for a, c in zip(rings, rings[1:] + rings[:1] if ring else rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([a[i], a[j], c[j], c[i]])
    if ring:
        return
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))


def hand_text(b, mat, text, origin, along, up, size, width, hand=1, seed=0, crowd=0.0):
    """Brush lettering centred on origin (the baseline's middle), `size` its cap height, at most `width` long. crowd
    0..1: the letters narrow toward the end, as when the painter runs out of board."""
    h, rng = HANDS[hand], random.Random(f"{text}{hand}{seed}")
    k = h["loose"]
    A, U, N = Vector(origin), Vector(along).normalized(), Vector(up).normalized()
    F = U.cross(N)
    out, x = [], 0.0
    n = len(text)
    for i, ch in enumerate(text):
        t = max(0.0, (i / max(n - 1, 1) - .5) * 2)                       # only the second half gets crowded
        sq = h["wide"] * (1 - crowd * .5 * t)
        if ch == " ":
            x += .36 * sq
            continue
        w, strokes = GLYPHS[ch]
        sx = sq * rng.uniform(1 - .1 * k, 1 + .1 * k)
        sy, dy = rng.uniform(1 - .07 * k, 1 + .07 * k), rng.uniform(-.045, .045) * k
        rot, brush = rng.gauss(0, .035) * k, h["brush"] * rng.uniform(1 - .12 * k, 1 + .12 * k)
        for kind, pts in strokes:
            jit = [(px * sx + rng.gauss(0, .018) * k, py * sy + rng.gauss(0, .018) * k) for px, py in pts]
            if pts[0] == pts[-1]:
                jit[-1] = jit[0]
            q = _curve(jit) if kind == "c" else jit
            q = [(x + px * math.cos(rot) - py * math.sin(rot) + py * h["slant"], dy + px * math.sin(rot) + py * math.cos(rot)) for px, py in q]
            out.append((q, brush))
        x += w * sx + (h["gap"] + brush * .5) * (1 - crowd * .35 * t)
    x0, x1 = min(p[0] for q, _ in out for p in q), max(p[0] for q, _ in out for p in q)
    s = min(1.0, width / ((x1 - x0 + .2) * size))                        # narrow the lettering to fit, not its height
    mid = (x0 + x1) / 2
    bm = b.bm(mat)
    for j, (q, brush) in enumerate(out):
        z = PAINT + .0006 * (j % 5)                                      # crossing strokes don't share a plane
        _stroke(bm, lambda p, t, z=z: A + U * p[0] * size + N * p[1] * size + F * (z if t else 0.0),
                [((px - mid) * s, py) for px, py in q], brush * (0.5 + 0.5 * s), rng.uniform(0, .25) * k)
    return s


def face_text(b, mat, text, origin, along, up, size, width, face, spacing=1.0):
    """Font lettering centred on origin (the baseline's middle), `size` its cap height, narrowed to `width` if longer."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.font = bpy.data.fonts.load(os.path.join(FONTS, FACES[face]), check_existing=True)
    cu.body, cu.align_x, cu.fill_mode, cu.space_character, cu.resolution_u = text, "CENTER", "BOTH", spacing, 2
    cu.extrude = PAINT / 2
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
    k = size / max(ys)                                                   # every sign here is in capitals
    s = min(1.0, width / ((max(xs) - min(xs)) * k))
    mid = (min(xs) + max(xs)) / 2
    A, U, N = Vector(origin), Vector(along).normalized(), Vector(up).normalized()
    F = U.cross(N)
    bm = b.bm(mat)
    vs = [bm.verts.new(A + U * (v.co.x - mid) * k * s + N * v.co.y * k + F * (v.co.z + PAINT / 2)) for v in me.vertices]
    for p in me.polygons:
        try:
            bm.faces.new([vs[i] for i in p.vertices])
        except ValueError:
            pass
    # A font's faces, backs and edges come as separate sheets. Weld them into solids, or kit's recalc can't tell which way is
    # out and may turn a whole sign's letters to face the wall, which the game doesn't draw (ASHLEY CO-OP, 2026-12-31).
    bmesh.ops.remove_doubles(bm, verts=vs, dist=1e-5)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return s


def _slab(b, mat, A, U, N, pts, n0, n1):
    """A flat piece with the outline pts [(along, up)], counter-clockwise, from n0 to n1 off the wall."""
    F, bm = U.cross(N), b.bm(mat)
    lo, hi = ([bm.verts.new(A + U * u + N * v + F * n) for u, v in pts] for n in (n0, n1))
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])


def _rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def sign(b, text, origin, along, up, length, height, size, board="trim", ink="sash", face=None, hand=None, shape="plain",
         border=None, tilt=0.0, depth=0.05, seed=0, crowd=0.0, spacing=1.0):
    """A sign centred at origin (its back on the wall), read along `along`, facing along x up. size: the letters' height.

    board   a material, or None to paint straight on the wall
    shape   plain | planks (rough boards, their ends uneven, nailed to two battens) | arched | clipped (corners cut)
    border  None | box (a painted line all round) | rules (top and bottom) | frame (a moulding round the edge)
    tilt    degrees it hangs out of level
    """
    A, U, N = Vector(origin), Vector(along).normalized(), Vector(up).normalized()
    F = U.cross(N)
    if tilt:
        R = Matrix.Rotation(math.radians(tilt), 3, F)
        U, N = R @ U, R @ N
    rng = random.Random(f"{text}{seed}board")
    L, H, face_n = length / 2, height / 2, 0.0
    if board:
        face_n = depth
        if shape == "planks":
            n = max(2, round(height / 0.28))
            for u in (-L * .72, L * .72):
                _slab(b, board, A, U, N, _rect(u - .06, u + .06, -H + .02, H - .02), 0.0, depth - .025)
            for i in range(n):
                v0, v1 = -H + 2 * H * i / n, -H + 2 * H * (i + 1) / n
                _slab(b, board, A, U, N, _rect(-L + rng.uniform(0, .1), L - rng.uniform(0, .1), v0 + .006, v1 - .006),
                      depth - .025, depth + rng.uniform(-.003, .003))
        elif shape == "arched":
            top = [(L * math.cos(t), H * .55 + H * .75 * math.sin(t)) for t in (math.pi * i / 16 for i in range(17))]
            _slab(b, board, A, U, N, [(-L, -H), (L, -H), *top], 0.0, depth)
        elif shape == "clipped":
            c = height * .22
            _slab(b, board, A, U, N, [(-L + c, -H), (L - c, -H), (L, -H + c), (L, H - c), (L - c, H), (-L + c, H), (-L, H - c), (-L, -H + c)], 0.0, depth)
        else:
            _slab(b, board, A, U, N, _rect(-L, L, -H, H), 0.0, depth)
    if border == "frame":
        for r in (_rect(-L - .04, L + .04, H - .05, H + .04), _rect(-L - .04, L + .04, -H - .04, -H + .05),
                  _rect(-L - .04, -L + .05, -H + .05, H - .05), _rect(L - .05, L + .04, -H + .05, H - .05)):
            _slab(b, ink, A, U, N, r, 0.0, face_n + .04)
    elif border in ("box", "rules"):
        g, w = .07, .03
        rs = [_rect(-L + g, L - g, v, v + w) for v in (-H + g, H - g - w)]
        if border == "box":
            rs += [_rect(u, u + w, -H + g + w, H - g - w) for u in (-L + g, L - g - w)]
        for r in rs:
            _slab(b, ink, A, U, N, r, face_n - .005, face_n + PAINT)
    at = A + F * face_n - N * (size / 2)
    room = length - (.4 if border else .24)
    if hand:
        s = hand_text(b, ink, text, at, U, N, size, room, hand, seed, crowd)
    else:
        s = face_text(b, ink, text, at, U, N, size, room, face, spacing)
    print(f"SIGN {text}: {'hand %d' % hand if hand else face}, letters {size:.2f} m" + (f", narrowed to {s:.2f}" if s < 1 else ""))
