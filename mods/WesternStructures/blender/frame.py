"""Plain frame buildings from a few numbers: walls with openings and corner boards, gable roofs either way, porches,
bay windows, chimneys. Shared by the scripts that replaced the RTM Asset Pack's props (outbuildings, houses, linedepot,
townbuildings, brickblock, pens; U&W lore/buildings.md, "Drop the RTM dependency").

These scripts are written in the prop's own Unity frame seen from above: x is Unity local X, y is Unity local Z, z up,
the origin where the game puts the prop. `run` turns the model half round before the export (the FBX turns Blender
(x, y) into Unity (-x, -y)), so what is written here is what `tools/props.json` in U&W says.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import parts as P  # noqa: E402

SB = -0.5        # walls' foot, buried


def merge(b, tmp, fn):
    """Add everything in builder tmp to b, each vertex moved by fn(x, y, z)."""
    for mat, bm in tmp.parts.items():
        out = b.bm(mat)
        vs = {v: out.verts.new(fn(*v.co)) for v in bm.verts}
        for f in bm.faces:
            out.faces.new([vs[v] for v in f.verts])
        bm.free()
    tmp.parts = {}


def swapped(b, draw):
    """Run draw(builder) with x and y exchanged: for parts that only come the one way round."""
    tmp = kit.Builder()
    draw(tmp)
    merge(b, tmp, lambda x, y, z: (y, x, z))


SIDES = {"x+": ("x", 1), "x-": ("x", -1), "y+": ("y", 1), "y-": ("y", -1)}


def shell(b, x0, x1, y0, y1, eave, body, trim, op=None, t=0.15, sb=SB, corners=True, base=None, sill=None):
    """Four walls up to the eave. op: side -> openings (kind, lo, hi, z_lo, z_hi[, cols, rows]); kinds: w sash window,
    d plank door, D pair of braced barn doors, p pair of panelled doors, o open. base: a foundation strip's material."""
    op = op or {}
    at = {"x+": x1, "x-": x0, "y+": y1, "y-": y0}
    for side, (plane, out) in SIDES.items():
        c = at[side]
        a0, a1 = (y0, y1) if plane == "x" else (x0 + t, x1 - t)
        ops = op.get(side, [])
        P.wall(b, body, plane, c, out, a0, a1, sb, eave, [o[1:5] for o in ops], t=t)
        for o in ops:
            kind, lo, hi, zl, zh = o[:5]
            cols, rows = o[5:7] if len(o) > 6 else (2, 2)
            if kind == "w":
                P.sash_window(b, plane, c, out, lo, hi, zl, zh, t=t, cols=cols, rows=rows, sill=sill or trim, sill_out=0.07)
                casing(b, trim, plane, c, out, lo, hi, zl, zh)
            elif kind == "d":
                P.board_door(b, plane, c, out, lo, hi, zl, zh, trim=trim, t=t, recess=0.06)
            elif kind == "p":
                panel_doors(b, plane, c, out, lo, hi, zl, zh, trim)
            elif kind == "D":
                barn_doors(b, plane, c, out, lo, hi, zl, zh, trim)
        if corners:
            e0, e1 = (y0 - 0.03, y1 + 0.03) if plane == "x" else (x0, x1)
            for p, q in ((e0, e0 + 0.15), (e1 - 0.15, e1)):
                P.put(b, trim, plane, c, out, p, q, 0.0, 0.03, 0.0, eave)
        if base:
            e0, e1 = (y0 - 0.05, y1 + 0.05) if plane == "x" else (x0, x1)
            holes = [(o[1] - 0.12, o[2] + 0.12) for o in ops if o[3] < 0.3]
            for p, q in P.solid_intervals(e0, e1, holes):
                P.put(b, base, plane, c, out, p, q, 0.0, 0.05, sb, 0.28)


def casing(b, trim, plane, c, out, lo, hi, zl, zh):
    for p, q in ((lo - 0.1, lo), (hi, hi + 0.1)):
        P.put(b, trim, plane, c, out, p, q, 0.0, 0.03, zl, zh)
    P.put(b, trim, plane, c, out, lo - 0.13, hi + 0.13, 0.0, 0.045, zh, zh + 0.12)


def barn_doors(b, plane, c, out, lo, hi, zl, zh, trim, mat="door", rail=False):
    """A pair of plank doors on the wall's face, framed and X-braced, with a sliding rail over them if asked."""
    mid = (lo + hi) / 2
    for p, q in ((lo, mid - 0.02), (mid + 0.02, hi)):
        P.put(b, mat, plane, c, out, p, q, -0.08, 0.0, zl, zh)
        for z0, z1 in ((zl, zl + 0.14), (zh - 0.14, zh)):
            P.put(b, trim, plane, c, out, p, q, 0.0, 0.035, z0, z1)
        for a0, a1 in ((p, p + 0.12), (q - 0.12, q)):
            P.put(b, trim, plane, c, out, a0, a1, 0.0, 0.03, zl + 0.14, zh - 0.14)
        for za, zb in ((zl + 0.14, zh - 0.14), (zh - 0.14, zl + 0.14)):
            P.strut(b, trim, P.wpt(plane, c, out, p + 0.12, 0.012, za), P.wpt(plane, c, out, q - 0.12, 0.012, zb), 0.012 if za > zb else 0.02)
    if rail:
        P.put(b, "iron", plane, c, out, lo - (hi - lo) * 0.4, hi + (hi - lo) * 0.4, 0.02, 0.07, zh + 0.05, zh + 0.12)
    else:
        P.put(b, trim, plane, c, out, lo - 0.12, hi + 0.12, 0.0, 0.05, zh, zh + 0.14)


def panel_doors(b, plane, c, out, lo, hi, zl, zh, trim, mat="door"):
    """A pair of panelled doors under a transom light, for a church or a public building."""
    mid, zt = (lo + hi) / 2, zh - 0.5
    P.put(b, "window_dark", plane, c, out, lo, hi, -0.1, -0.08, zt, zh)
    P.put(b, trim, plane, c, out, lo, hi, -0.1, -0.01, zt - 0.05, zt + 0.05)
    for p, q in ((lo, mid - 0.012), (mid + 0.012, hi)):
        P.put(b, mat, plane, c, out, p, q, -0.1, -0.06, zl, zt - 0.05)
        for z0, z1 in ((zl + 0.15, zl + 0.75), (zl + 0.95, zt - 0.2)):
            P.put(b, mat, plane, c, out, p + 0.12, q - 0.12, -0.06, -0.035, z0, z1)
    casing(b, trim, plane, c, out, lo, hi, zl, zh)


def gable(b, x0, x1, y0, y1, eave, rise, ridge="y", mat="roof", fascia="trim", body=None, oh=0.35, t=0.07):
    """A gable roof over a rectangle, ridge along x or y, its gable ends boarded with `body`."""
    if ridge == "y":
        P.roof_gable(b, x0, x1, y0, y1, eave, rise, oh=oh, mat=mat, fascia=fascia, t=t, gable=body)
    else:
        swapped(b, lambda q: P.roof_gable(q, y0, y1, x0, x1, eave, rise, oh=oh, mat=mat, fascia=fascia, t=t, gable=body))


def gable_window(b, side, c, a, z, w, h, trim, cols=2, rows=2):
    """A window laid on a gable end (no hole: the gable is one solid piece)."""
    plane, out = SIDES[side]
    P.put(b, "window_dark", plane, c, out, a - w / 2, a + w / 2, 0.0, 0.02, z, z + h)
    for i in range(1, cols):
        q = a - w / 2 + w * i / cols
        P.put(b, "sash", plane, c, out, q - 0.02, q + 0.02, 0.02, 0.035, z, z + h)
    for j in range(1, rows):
        q = z + h * j / rows
        P.put(b, "sash", plane, c, out, a - w / 2, a + w / 2, 0.02, 0.03, q - 0.02, q + 0.02)
    for p, q in ((a - w / 2 - 0.1, a - w / 2), (a + w / 2, a + w / 2 + 0.1)):
        P.put(b, trim, plane, c, out, p, q, 0.0, 0.05, z, z + h)
    P.put(b, trim, plane, c, out, a - w / 2 - 0.12, a + w / 2 + 0.12, 0.0, 0.06, z + h, z + h + 0.12)
    P.put(b, trim, plane, c, out, a - w / 2 - 0.12, a + w / 2 + 0.12, 0.0, 0.08, z - 0.08, z)


def porch(b, xw, xo, y0, y1, zf, z_hi, z_lo, trim, n, roof="shingle", rail=True, gap=None, posts="sash", oh=0.15, skirt=True):
    """A porch on a wall facing +x: deck from the wall xw out to xo, n posts, a shed roof, a railing (gap: its opening
    for the steps, (y_lo, y_hi)), and two steps down where the gap is."""
    s = 1 if xo > xw else -1
    lo, hi = min(xw, xo), max(xw, xo)
    b.box("deck", lo, hi, y0, y1, zf - 0.12, zf)
    if skirt:                                               # not under an upper veranda
        b.box("timber", lo + 0.05, hi - 0.05, y0 + 0.05, y1 - 0.05, SB, zf - 0.12)
    xp = xo - s * 0.12
    ys = [y0 + 0.12 + (y1 - y0 - 0.24) * i / (n - 1) for i in range(n)]
    zt = z_hi + (z_lo - z_hi) * abs(xp - xw) / abs(xo - xw) - 0.02
    for y in ys:
        b.box(posts, xp - 0.07, xp + 0.07, y - 0.07, y + 0.07, zf, zt - 0.16)
        for sg in (-1, 1):
            if y0 < y + sg * 0.5 < y1:
                P.strut(b, posts, (xp, y, zt - 0.62), (xp, y + sg * 0.42, zt - 0.2), 0.03)
    b.box(trim, xp - 0.08, xp + 0.08, y0, y1, zt - 0.18, zt)
    P.roof_shed(b, xw, xo, y0, y1, z_hi, z_lo, oh=oh, mat=roof)
    if rail:
        for ya, yb in zip(ys, ys[1:]):
            if gap and ya < (gap[0] + gap[1]) / 2 < yb:
                continue
            for z in (zf + 0.15, zf + 0.85):
                b.box(posts, xp - 0.03, xp + 0.03, ya + 0.07, yb - 0.07, z, z + 0.07)
            k = max(2, int((yb - ya) / 0.4))
            for i in range(1, k):
                y = ya + (yb - ya) * i / k
                b.box(posts, xp - 0.02, xp + 0.02, y - 0.02, y + 0.02, zf + 0.22, zf + 0.85)
    if gap:
        for i in range(max(1, int(round(zf / 0.2)) - 1)):
            a, c = xo + s * 0.28 * i, xo + s * 0.28 * (i + 1)
            b.box("deck", min(a, c), max(a, c), gap[0], gap[1], SB, zf - 0.18 * (i + 1))


def bay(b, xw, xb, y0, y1, sill, head, top, body, trim):
    """An operator's bay on a wall facing +x: walls out to xb with glass on its three sides."""
    b.box(body, xw - 0.02, xb, y0, y1, SB, sill)
    b.box(body, xw - 0.02, xb, y0, y1, head, top)
    b.box("window_dark", xw, xb - 0.08, y0 + 0.08, y1 - 0.08, sill, head)
    for y in (y0, y1):
        a, c = (y, y + 0.12) if y == y0 else (y - 0.12, y)
        b.box(trim, xb - 0.12, xb + 0.012, a - (0.012 if y == y0 else 0), c + (0.012 if y == y1 else 0), 0.1, top)
    n = max(2, round((y1 - y0) / 0.8))
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n
        b.box("sash", xb - 0.1, xb - 0.03, y - 0.04, y + 0.04, sill, head)
    zm = (sill + head) / 2
    b.box("sash", xb - 0.09, xb - 0.04, y0 + 0.12, y1 - 0.12, zm - 0.03, zm + 0.03)
    for y, s in ((y0, -1), (y1, 1)):
        a, c = sorted((y + s * -0.09, y + s * -0.04))
        b.box("sash", xw, xb - 0.12, a, c, zm - 0.03, zm + 0.03)
    b.box(trim, xw, xb + 0.05, y0 - 0.05, y1 + 0.05, sill - 0.08, sill + 0.012)


def chimney(b, x, y, z0, z1, w=0.5, mat="brick"):
    b.box(mat, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1)
    b.box(mat, x - w / 2 - 0.06, x + w / 2 + 0.06, y - w / 2 - 0.06, y + w / 2 + 0.06, z1 - 0.3, z1 - 0.12)
    b.box("soot", x - w / 2 + 0.08, x + w / 2 - 0.08, y - w / 2 + 0.08, y + w / 2 - 0.08, z1, z1 + 0.06)


def pyramid(b, mat, x, y, z0, z1, r):
    """A square spire or cap."""
    bm = b.bm(mat)
    q = [bm.verts.new((x + sx * r, y + sy * r, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tip = bm.verts.new((x, y, z1))
    bm.faces.new(list(reversed(q)))
    for i in range(4):
        bm.faces.new([q[i], q[(i + 1) % 4], tip])


def run(name, b, o, target=(0, 0, 2.5), dist=22, front="x+"):
    """Print the bounds in the prop's frame, then preview and export. --view front|back|side."""
    vs = [v.co for bm in b.parts.values() for v in bm.verts]
    lo = [round(min(v[i] for v in vs), 2) for i in range(3)]
    hi = [round(max(v[i] for v in vs), 2) for i in range(3)]
    tris = sum(len(f.verts) - 2 for bm in b.parts.values() for f in bm.faces)
    print(f"BOUNDS {name} x {lo[0]} {hi[0]} z {lo[1]} {hi[1]} height {hi[2]} tris {tris} materials {len(b.parts)}")
    out = kit.Builder()
    merge(out, b, lambda x, y, z: (-x, -y, z))
    objs = out.finish(name.replace("-", "_"))
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        # the camera's azimuth for looking at each face: the model stands half turned in Blender
        az = {"x+": -90, "x-": 90, "y+": 0, "y-": 180}[front]
        az += {"front": 32, "back": 212, "side": -50}[o.view]
        kit.preview(o.render, target=(-target[0], -target[1], target[2]), dist=dist, azimuth=az, elevation=16, size=(900, 620))


def arguments(p):
    p.add_argument("--render")
    p.add_argument("--view", default="front", choices=["front", "back", "side"])
    p.add_argument("--fbx")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
