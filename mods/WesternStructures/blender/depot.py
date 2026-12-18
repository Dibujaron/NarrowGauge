"""Parametric Victorian union depot: an island between two tracks, a tower at the street end.

Run: blender -b --factory-startup --python depot.py -- [--render out.png] [--fbx out.fbx]
         [--view platform|street|air]

A frame depot in the 1890s Queen Anne / Stick manner: buff lap siding over a
brown board wainscot, oxide-red trim, shingle roofs with a kicked platform
awning down both long sides, an operator's bay on each platform (one per
railroad), and a clock tower with the entrance porch on the street end.

Plan, west to east (+Y): freight and express wing (1 storey), centre block
(2 storeys, agent's rooms upstairs, cross gables over the bays), waiting-room
wing (1 storey), tower and porch.

Origin: ground (platform) level, on the building's long axis, at the middle of
the body (wings and centre block, not the tower). X across the tracks, +Y
toward the tower, Z up. Floor at --floor above the origin. The awnings reach
x = +-(W/2 + --awning); track centrelines must be at least ~1.9 m beyond that.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--width", type=float, default=8.0)
    p.add_argument("--freight", type=float, default=11.0)   # freight wing length
    p.add_argument("--centre", type=float, default=11.0)    # two-storey block length
    p.add_argument("--waiting", type=float, default=9.0)    # waiting-room wing length
    p.add_argument("--tower", type=float, default=4.6)      # tower side
    p.add_argument("--floor", type=float, default=0.3)
    p.add_argument("--awning", type=float, default=2.6)     # awning reach past the wall
    p.add_argument("--pitch", type=float, default=0.75)     # 9:12
    p.add_argument("--render")
    p.add_argument("--view", default="platform")
    p.add_argument("--cam", help="custom view: tx,ty,tz,dist,azimuth,elevation")
    p.add_argument("--fbx")
    return p.parse_args(argv)


# ---------------------------------------------------------------- helpers

def solid_intervals(lo, hi, holes):
    out, z = [], lo
    for a, b in sorted(holes):
        if a > z:
            out.append((z, min(a, hi)))
        z = max(z, b)
    if z < hi:
        out.append((z, hi))
    return out


def slab(b, plane, coord, outward, mat, a_lo, a_hi, n_lo, n_hi, zl, zh):
    """Box on a wall: a along the wall, n outward from the face, z up."""
    c0, c1 = sorted((coord + outward * n_lo, coord + outward * n_hi))
    if plane == "x":
        b.box(mat, c0, c1, a_lo, a_hi, zl, zh)
    else:
        b.box(mat, a_lo, a_hi, c0, c1, zl, zh)


def wall(b, plane, coord, outward, a0, a1, bands, openings=(), t=0.15, corners=True, sill=True):
    """A Victorian frame wall in plane 'x' (runs along Y at x=coord) or 'y'
    (runs along X at y=coord). bands: [(mat, zl, zh)] bottom to top, with a
    belt course at each join. openings: (lo, hi, zl, zh, kind), kind in
    win | door | freight | louver."""
    z0, z1 = bands[0][1], bands[-1][2]
    cuts = sorted({a0, a1} | {o[0] for o in openings} | {o[1] for o in openings})
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        holes = [(o[2], o[3]) for o in openings if o[0] < mid < o[1]]
        for mat, bl, bh in bands:
            for zl, zh in solid_intervals(bl, bh, holes):
                if zh > zl + 1e-4:
                    slab(b, plane, coord, outward, mat, s0, s1, -t, 0, zl, zh)

    def broken(z_lo, z_hi, pad=0.0):
        """Wall-length intervals not crossed by an opening in [z_lo, z_hi]."""
        holes = [(o[0] - pad, o[1] + pad) for o in openings if o[2] < z_hi and o[3] > z_lo]
        return solid_intervals(a0, a1, holes)

    # belt courses between bands, water table at the foot
    for _, bl, _ in bands[1:]:
        for s0, s1 in broken(bl - 0.08, bl + 0.08, 0.14):
            slab(b, plane, coord, outward, "trim", s0, s1, 0, 0.05, bl - 0.08, bl + 0.08)
    if sill:
        for s0, s1 in broken(z0, z0 + 0.22, 0.14):
            slab(b, plane, coord, outward, "trim", s0, s1, 0, 0.04, z0, z0 + 0.22)
    if corners:
        for a in (a0, a1 - 0.18):
            slab(b, plane, coord, outward, "trim", a, a + 0.18, 0, 0.055, z0, z1)
    for lo, hi, zl, zh, kind in openings:
        opening(b, plane, coord, outward, lo, hi, zl, zh, kind, t)


def opening(b, plane, coord, outward, lo, hi, zl, zh, kind, t):
    S = lambda *a: slab(b, plane, coord, outward, *a)  # noqa: E731
    w = 0.13
    S("trim", lo - w, lo, 0, 0.05, zl, zh + w)
    S("trim", hi, hi + w, 0, 0.05, zl, zh + w)
    # head: a projecting hood with a cap, the Stick-style touch
    S("trim", lo - w, hi + w, 0, 0.06, zh, zh + w)
    S("trim", lo - w - 0.1, hi + w + 0.1, 0, 0.13, zh + w, zh + w + 0.07)
    if kind == "win":
        S("sash", lo - w * 1.3, hi + w * 1.3, 0, 0.1, zl - 0.07, zl)
        S("glass", lo, hi, -t * 0.55, -t * 0.5, zl, zh)
        mz = (zl + zh) / 2
        for z_a, z_b in ((zl, zl + 0.06), (zh - 0.06, zh), (mz - 0.03, mz + 0.03)):
            S("sash", lo, hi, -t * 0.5, -t * 0.38, z_a, z_b)
        for a_a, a_b in ((lo, lo + 0.05), (hi - 0.05, hi), ((lo + hi) / 2 - 0.02, (lo + hi) / 2 + 0.02)):
            S("sash", a_a, a_b, -t * 0.5, -t * 0.38, zl, zh)
    elif kind == "door":
        tr = zh - 0.45  # transom
        S("door", lo, hi, -t * 0.6, -t * 0.45, zl, tr)
        S("trim", lo, hi, -t * 0.45, -t * 0.3, tr - 0.06, tr + 0.04)
        S("glass", lo, hi, -t * 0.55, -t * 0.5, tr, zh)
        # glazed upper panel, panelled lower
        m = (lo + hi) / 2
        S("glass", lo + 0.15, hi - 0.15, -t * 0.45, -t * 0.42, zl + 1.25, tr - 0.2)
        S("door", m - 0.03, m + 0.03, -t * 0.45, -t * 0.38, zl, tr)
    elif kind == "freight":
        # sliding door, shut, hung proud of the wall on a track
        S("door", lo - 0.05, hi + 0.05, 0.02, 0.08, zl + 0.02, zh)
        for z in (zl + 0.3, (zl + zh) / 2, zh - 0.3):
            S("trim", lo - 0.05, hi + 0.05, 0.08, 0.11, z - 0.06, z + 0.06)
        S("iron", lo - 0.4, hi + 0.4, 0.0, 0.12, zh + 0.02, zh + 0.1)
    elif kind == "louver":
        S("wainscot", lo, hi, -t * 0.6, -t * 0.5, zl, zh)
        n = max(2, int((zh - zl) / 0.12))
        for i in range(n):
            z = zl + (i + 0.5) * (zh - zl) / n
            S("trim", lo, hi, -t * 0.5, -t * 0.3, z - 0.025, z + 0.025)


def obox(b, mat, ox, oy, ux, uy, length, thick, z0, z1):
    """Vertical slab in plan from (ox, oy) along unit (ux, uy), thick to its left."""
    nx, ny = -uy, ux
    p = [(ox, oy), (ox + ux * length, oy + uy * length),
         (ox + ux * length + nx * thick, oy + uy * length + ny * thick),
         (ox + nx * thick, oy + ny * thick)]
    bm = b.bm(mat)
    lo = [bm.verts.new((x, y, z0)) for x, y in p]
    hi = [bm.verts.new((x, y, z1)) for x, y in p]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])


def frustum(b, mat, cx, cy, hx0, hy0, z0, hx1, hy1, z1):
    """Closed square frustum (or pyramid when hx1 = hy1 = 0)."""
    bm = b.bm(mat)
    bot = [bm.verts.new((cx + sx * hx0, cy + sy * hy0, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(list(reversed(bot)))
    if hx1 < 1e-3:
        ap = bm.verts.new((cx, cy, z1))
        for i in range(4):
            bm.faces.new([bot[i], bot[(i + 1) % 4], ap])
        return
    top = [bm.verts.new((cx + sx * hx1, cy + sy * hy1, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([bot[i], bot[j], top[j], top[i]])


def gable_roof(b, x_half, eave, pitch, y0, y1, oh_side=0.4, mat="shingle", tk=0.1, fascia=True):
    """Gable roof, ridge along Y over x in [-x_half, x_half], eave at `eave`."""
    ridge = eave + x_half * pitch
    for side in (-1, 1):
        xe = side * (x_half + oh_side)
        ze = ridge - (x_half + oh_side) * pitch
        b.prism(mat, [(0, ridge), (xe, ze), (xe, ze + tk), (0, ridge + tk)], (0, y0, 0), (0, y1, 0))
        if fascia and oh_side > 0.05:
            xf = xe + side * 0.04
            b.box("trim", min(xe + side * 0.005, xf), max(xe + side * 0.005, xf), y0 - 0.05, y1 + 0.05,
                  ze - 0.2, ze + tk + 0.02)
    b.prism("trim", [(-0.14, ridge + tk - 0.08), (0.14, ridge + tk - 0.08), (0, ridge + tk + 0.07)],
            (0, y0 - 0.02, 0), (0, y1 + 0.02, 0))
    return ridge


def gable_end(b, y, outward, x_half, eave, ridge, mat="shingle", t=0.15, king=True, window=None):
    """Triangle wall at y with a collar and king post (stick work)."""
    ya, yb = sorted((y, y - outward * t))
    b.prism(mat, [(-x_half, eave), (x_half, eave), (0, ridge)], (0, ya, 0), (0, yb, 0))
    yo0, yo1 = sorted((y, y + outward * 0.05))
    if king:
        # tie beam across the foot of the gable: what the stick work stands on
        yt0, yt1 = sorted((y, y + outward * 0.09))
        b.box("trim", -x_half - 0.05, x_half + 0.05, yt0, yt1, eave - 0.26, eave + 0.02)
        zc = eave + (ridge - eave) * 0.38
        xc = x_half * (ridge - zc) / (ridge - eave)
        b.box("trim", -xc, xc, yo0, yo1, zc - 0.07, zc + 0.07)
        b.box("trim", -0.07, 0.07, yo0, yo1, eave + 0.02, ridge - 0.15)
        for s in (-1, 1):  # struts from the king post's foot up to the rafters
            a = (s * 0.07, (yo0 + yo1) / 2, zc + 0.05)
            e = (s * xc * 0.55, (yo0 + yo1) / 2, zc + (ridge - zc) * 0.42)
            b.prism("trim", [(-0.05, -0.025), (0.05, -0.025), (0.05, 0.025), (-0.05, 0.025)], a, e)
    if window:
        lo, hi, zl, zh = window
        opening(b, "y", y, outward, lo, hi, zl, zh, "louver", t)


def bargeboards(b, y, x_half, eave, ridge, oh=0.4, tk=0.1):
    pitch = (ridge - eave) / x_half
    run = x_half + oh
    for side in (-1, 1):
        a = (0, y, ridge + tk)
        e = (side * run, y, ridge + tk - run * pitch)
        h = 0.03 if side < 0 else 0.037   # unequal, so the two boards' faces don't z-fight where they cross
        b.prism("trim", [(-h, -0.3), (h, -0.3), (h, 0.02 + (h - 0.03)), (-h, 0.02 + (h - 0.03))], a, e)
    b.cylinder("iron", 0, y, ridge + tk, ridge + tk + 0.9, 0.035, seg=6)
    b.cylinder("iron", 0, y, ridge + tk + 0.55, ridge + tk + 0.65, 0.09, seg=8)


def disc(b, mat, centre, normal_axis, r, thick, seg=20):
    """Disc facing +-X or +-Y (for clock faces). normal_axis: 'x' or 'y'."""
    cx, cy, cz = centre
    prof = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    if normal_axis == "x":
        b.prism(mat, prof, (cx - thick / 2, cy, cz), (cx + thick / 2, cy, cz))
    else:
        b.prism(mat, prof, (cx, cy - thick / 2, cz), (cx, cy + thick / 2, cz))


# ---------------------------------------------------------------- the depot

def build(o):
    b = kit.Builder()
    F, P = o.floor, o.pitch
    W = o.width
    hw = W / 2
    Lb = o.freight + o.centre + o.waiting
    yW = -Lb / 2
    yC0, yC1 = yW + o.freight, yW + o.freight + o.centre
    yE = Lb / 2
    yc = (yC0 + yC1) / 2
    Ew = F + 4.2      # one-storey eave
    Ec = F + 7.4      # two-storey eave
    WAIN = F + 1.1    # top of the wainscot
    T = o.tower
    th = T / 2

    def bands(top, wain=True):
        return [("wainscot", F, WAIN), ("clapboard", WAIN, top)]

    # -- foundation: stone plinth under body and tower
    b.box("stone", -hw - 0.08, hw + 0.08, yW - 0.08, yE + 0.08, -1.2, F)
    b.box("stone", -th - 0.08, th + 0.08, yE, yE + T + 0.08, -1.2, F)

    # -- long walls, both platforms
    fr_mid = yW + o.freight * 0.5
    wt = yC1 + o.waiting * 0.5
    for s in (-1, 1):
        x = s * hw
        # freight wing: sliding door, high windows either side
        wall(b, "x", x, s, yW, yC0, bands(Ew), [
            (fr_mid - 1.4, fr_mid + 1.4, F, F + 2.9, "freight"),
            (yW + 1.5, yW + 2.5, F + 1.9, F + 3.1, "win"),
            (yC0 - 2.5, yC0 - 1.5, F + 1.9, F + 3.1, "win")])
        # centre block, ground floor: doors either side of the bay; upper storey windows
        wall(b, "x", x, s, yC0, yC1, bands(Ew) + [("clapboard", Ew, Ec)], [
            (yc - 3.95, yc - 2.85, F, F + 2.75, "door"),
            (yc + 2.85, yc + 3.95, F, F + 2.75, "door"),
            (yc - 4.7, yc - 3.8, F + 4.9, F + 6.6, "win"),
            (yc + 3.8, yc + 4.7, F + 4.9, F + 6.6, "win"),
            (yc - 1.2, yc - 0.2, F + 4.9, F + 6.7, "win"),
            (yc + 0.2, yc + 1.2, F + 4.9, F + 6.7, "win")])
        # waiting wing: window, door, window
        wall(b, "x", x, s, yC1, yE, bands(Ew), [
            (yC1 + 1.2, yC1 + 2.2, F + 0.95, F + 3.15, "win"),
            (wt - 0.55, wt + 0.55, F, F + 2.75, "door"),
            (yE - 2.2, yE - 1.2, F + 0.95, F + 3.15, "win")])
        # cross gable over the bay
        cw = 2.6
        rc = Ec + cw * P
        xa, xb = sorted((x, x - s * 0.15))
        b.prism("shingle", [(-cw, Ec), (cw, Ec), (0, rc)], (xa, yc, 0), (xb, yc, 0))
        xo0, xo1 = sorted((x, x + s * 0.05))
        zc = Ec + (rc - Ec) * 0.4
        yk = cw * (rc - zc) / (rc - Ec)
        b.box("trim", xo0, xo1, yc - yk, yc + yk, zc - 0.07, zc + 0.07)
        b.box("trim", xo0, xo1, yc - 0.07, yc + 0.07, Ec + 0.02, rc - 0.15)
        xt0, xt1 = sorted((x, x + s * 0.09))   # tie beam
        b.box("trim", xt0, xt1, yc - cw + 0.05, yc + cw - 0.05, Ec - 0.26, Ec + 0.02)
        # cross-gable roof: two slopes in Y, from inside the main roof out past the wall
        oh = 0.4
        x_in, x_out = 0.0, x + s * oh
        for sy in (-1, 1):
            ye = yc + sy * (cw + oh)
            ze = rc - (cw + oh) * P
            prof = [(0, rc), (-sy * (cw + oh), ze), (-sy * (cw + oh), ze + 0.1), (0, rc + 0.1)]
            b.prism("shingle", prof, (x_in, yc, 0), (x_out, yc, 0))
            yf = ye + sy * 0.04
            b.box("trim", min(x_in, x_out), max(x_in, x_out) + 0.0, min(ye + sy * 0.005, yf), max(ye + sy * 0.005, yf),
                  ze - 0.2, ze + 0.12)
        b.prism("trim", [(-0.14, rc + 0.02), (0.14, rc + 0.02), (0, rc + 0.17)], (x_in, yc, 0), (x_out, yc, 0))
        for sy in (-1, 1):  # bargeboards (unequal, as in bargeboards())
            h = 0.03 if sy < 0 else 0.037
            a = (x_out + s * 0.037, yc, rc + 0.1)
            e = (x_out + s * 0.037, yc + sy * (cw + oh), rc + 0.1 - (cw + oh) * P)
            b.prism("trim", [(-h, -0.3), (h, -0.3), (h, 0.02 + (h - 0.03)), (-h, 0.02 + (h - 0.03))], a, e)
        b.cylinder("iron", x_out + s * 0.03, yc, rc + 0.1, rc + 1.0, 0.035, seg=6)

        # operator's bay: three-sided, one per railroad
        bw, bd = 1.3, 1.0   # half front width, projection
        bh = Ew - 0.8     # cap clears the awning above
        pts = [(x, yc - bw - bd), (x + s * bd, yc - bw), (x + s * bd, yc + bw), (x, yc + bw + bd)]
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            L = math.hypot(x1 - x0, y1 - y0)
            dz = 0.006 * i   # the faces' sills and base boards overlap at the corners: stagger their tops
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            # obox puts thickness to the left of travel; flip so it goes inward
            if (-uy) * s > 0:
                x0, y0, x1, y1 = x1, y1, x0, y0
                ux, uy = -ux, -uy
            nx, ny = uy, -ux   # outward normal (right of travel)
            obox(b, "wainscot", x0, y0, ux, uy, L, 0.15, F, WAIN)
            obox(b, "clapboard", x0, y0, ux, uy, L, 0.15, WAIN + 0.0, F + 1.13)   # up to the sill, not flush with its top
            obox(b, "clapboard", x0, y0, ux, uy, L, 0.15, F + 3.35, bh)
            # window: glass, mullions at the ends, meeting rail
            obox(b, "glass", x0 - nx * 0.08, y0 - ny * 0.08, ux, uy, L, 0.03, F + 1.25, F + 3.35)
            k = 3 if L > 2 else 1   # lights across the face
            for f0, f1 in [(0, 0.12), (L - 0.12, L)] + [(L * i / k - 0.05, L * i / k + 0.05) for i in range(1, k)]:
                obox(b, "sash", x0 + ux * f0 + nx * 0.02, y0 + uy * f0 + ny * 0.02, ux, uy, f1 - f0, 0.2, F + 1.25, F + 3.35)
            obox(b, "sash", x0 + nx * 0.0, y0 + ny * 0.0, ux, uy, L, 0.12, F + 2.47, F + 2.53)
            obox(b, "trim", x0 + nx * 0.05, y0 + ny * 0.05, ux, uy, L, 0.2, F + 1.13, F + 1.25 + dz)
            obox(b, "trim", x0 + nx * 0.04, y0 + ny * 0.04, ux, uy, L, 0.2, F, F + 0.2 + dz)
        # stone under the bay
        b.prism("stone", [(px, -py) for px, py in pts], (0, 0, -1.2), (0, 0, F))
        # bay cap
        cap = [(x - s * 0.05, yc - bw - bd - 0.25), (x + s * (bd + 0.2), yc - bw - 0.1),
               (x + s * (bd + 0.2), yc + bw + 0.1), (x - s * 0.05, yc + bw + bd + 0.25)]
        prof = [(px, -py) for px, py in cap]  # prism profile: u = x, v = -y for a vertical axis
        b.prism("trim", prof, (0, 0, bh), (0, 0, bh + 0.18))
        b.prism("shingle", [(px * 0.985 + (x * 0.015), py) for px, py in prof], (0, 0, bh + 0.18), (0, 0, bh + 0.32))

        # platform awning: kicked eave below the wing roofs, full length of the body
        A = o.awning
        za, ze = Ew, Ew - A * 0.21
        prof = [(x, za + 0.02), (x + s * A, ze), (x + s * A, ze + 0.07), (x, za + 0.12)]
        b.prism("shingle", prof, (0, yW - 0.4, 0), (0, yE + 0.4, 0))
        prof = [(x, za - 0.05), (x + s * A, ze - 0.07), (x + s * A, ze - 0.02), (x, za)]
        b.prism("clapboard", prof, (0, yW - 0.4, 0), (0, yE + 0.4, 0))   # beadboard soffit
        # end boards, like the bargeboards on the gables
        for ye, sy in ((yW - 0.4, -1), (yE + 0.4, 1)):
            yb = ye + sy * 0.035
            b.prism("trim", [(-0.035, -0.24), (0.035, -0.24), (0.035, 0.16), (-0.035, 0.16)],
                    (x + s * 0.05, yb, za + 0.03), (x + s * (A + 0.05), yb, ze - 0.02))
        xf0, xf1 = sorted((x + s * A, x + s * (A + 0.05)))
        b.box("trim", xf0, xf1, yW - 0.47, yE + 0.47, ze - 0.22, ze + 0.1)
        # brackets: post on the wall, diagonal brace to the awning
        n = int((Lb + 0.4) / 3.2)
        for i in range(n + 1):
            y = yW + 0.15 + i * (Lb - 0.3) / n
            if abs(y - yc) < 2.6 or abs(y - fr_mid) < 1.7 or abs(y - (yc - 3.4)) < 0.7 or abs(y - (yc + 3.4)) < 0.7 \
                    or abs(y - wt) < 0.8:
                continue
            xw0, xw1 = sorted((x, x + s * 0.12))
            b.box("trim", xw0, xw1, y - 0.07, y + 0.07, Ew - 1.3, Ew)
            a = (x + s * 0.06, y, Ew - 1.25)
            e = (x + s * A * 0.72, y, Ew - A * 0.72 * 0.21 - 0.05)
            b.prism("trim", [(-0.06, -0.06), (0.06, -0.06), (0.06, 0.06), (-0.06, 0.06)], a, e)
            xs0, xs1 = sorted((x, x + s * A * 0.75))
            b.box("trim", xs0, xs1, y - 0.05, y + 0.05, Ew - 0.42 - A * 0.1, Ew - 0.3 - A * 0.1)

    # -- end walls
    # west: freight door and gable
    wall(b, "y", yW, -1, -hw, hw, bands(Ew), [(-1.3, 1.3, F, F + 2.9, "freight")])
    # centre block ends (rise above the wing roofs)
    for y, s in ((yC0, -1), (yC1, 1)):
        wall(b, "y", y, s, -hw, hw, [("clapboard", Ew - 0.5, Ec)], [], corners=True, sill=False)
    # east end, behind the tower
    wall(b, "y", yE, 1, -hw, hw, bands(Ew), [])

    # -- roofs
    rw = gable_roof(b, hw, Ew, P, yW - 0.4, yC0 + 0.1, oh_side=0.0, fascia=False)
    gable_end(b, yW, -1, hw, Ew, rw)
    bargeboards(b, yW - 0.42, hw, Ew, rw, oh=0.0)
    gable_roof(b, hw, Ew, P, yC1 - 0.1, yE + 0.4, oh_side=0.0, fascia=False)
    gable_end(b, yE, 1, hw, Ew, rw)
    bargeboards(b, yE + 0.42, hw, Ew, rw, oh=0.0)
    # the side eaves stop where the cross gables come down to the wall (cross gable half-width 2.6 + 0.4 overhang)
    # (the outer eaves run a little under the cross roofs; the middle stops behind the gable walls)
    yx0, yx1 = yc - 2.45, yc + 2.45   # where the cut ends sit under the cross roof (valley: x = 1.4 + |dy|)
    rc = gable_roof(b, hw, Ec, P, yC0 - 0.4, yx0, oh_side=0.4)
    gable_roof(b, hw, Ec, P, yx0, yx1, oh_side=-0.17, fascia=False)
    gable_roof(b, hw, Ec, P, yx1, yC1 + 0.4, oh_side=0.4)
    for y, s in ((yC0, -1), (yC1, 1)):
        gable_end(b, y, s, hw, Ec, rc)
        bargeboards(b, y + s * 0.42, hw, Ec, rc)
    # ridge cresting on the centre block
    n = int((o.centre + 0.4) / 0.35)
    for i in range(n + 1):
        y = yC0 - 0.2 + i * (o.centre + 0.4) / n
        b.box("iron", -0.015, 0.015, y - 0.015, y + 0.015, rc + 0.15, rc + 0.5)
    b.box("iron", -0.02, 0.02, yC0 - 0.2, yC1 + 0.2, rc + 0.46, rc + 0.52)
    # chimneys: brick, corbelled caps
    for cx, cy, z_top in ((1.2, yc - 3.2, rc + 1.0), (-1.2, yc + 3.2, rc + 1.0), (0.9, yW + 3.0, rw + 0.9)):
        b.box("brick", cx - 0.35, cx + 0.35, cy - 0.45, cy + 0.45, F + 3.0, z_top)
        b.box("brick", cx - 0.45, cx + 0.45, cy - 0.55, cy + 0.55, z_top - 0.12, z_top + 0.08)
        b.box("iron", cx - 0.2, cx + 0.2, cy - 0.3, cy + 0.3, z_top + 0.08, z_top + 0.1)

    # -- the tower, on the street end
    ty0, ty1 = yE, yE + T
    tyc = (ty0 + ty1) / 2
    Ts = F + 10.2                   # top of the shaft
    tb = [("wainscot", F, WAIN), ("clapboard", WAIN, F + 8.2), ("shingle", F + 8.2, Ts)]
    door = (-0.8, 0.8, F, F + 3.0, "door")
    wall(b, "y", ty1, 1, -th, th, tb, [door, (-0.5, 0.5, F + 5.3, F + 7.2, "win")])
    for s in (-1, 1):
        wall(b, "x", s * th, s, ty0, ty1, tb, [(tyc - 0.45, tyc + 0.45, F + 1.0, F + 3.1, "win"),
                                               (tyc - 0.45, tyc + 0.45, F + 5.3, F + 7.2, "win")])
    wall(b, "y", ty0, -1, -th, th, [("clapboard", Ew - 1.0, Ts)], [], sill=False)
    # clock faces, all four sides
    zk = F + 9.2
    for axis, cx, cy, sgn in (("y", 0, ty1, 1), ("y", 0, ty0, -1), ("x", th, tyc, 1), ("x", -th, tyc, -1)):
        off = (sgn * 0.05, 0) if axis == "x" else (0, sgn * 0.05)
        disc(b, "trim", (cx + off[0], cy + off[1], zk), axis, 0.78, 0.1)
        off2 = (sgn * 0.11, 0) if axis == "x" else (0, sgn * 0.11)
        disc(b, "sash", (cx + off2[0], cy + off2[1], zk), axis, 0.66, 0.04)
        hx, hy = (cx + sgn * 0.14, cy) if axis == "x" else (cx, cy + sgn * 0.14)
        # hands at ten past ten
        for ang, ln in ((math.radians(60), 0.55), (math.radians(-60), 0.38)):
            ca, sa = math.cos(ang), math.sin(ang)
            a = (hx, hy, zk)
            e = (hx + (sa * ln if axis == "y" else 0), hy + (sa * ln if axis == "x" else 0), zk + ca * ln)
            b.prism("iron", [(-0.02, -0.015), (0.02, -0.015), (0.02, 0.015), (-0.02, 0.015)], a, e)
    # cornice
    b.box("trim", -th - 0.25, th + 0.25, ty0 - 0.25, ty1 + 0.25, Ts, Ts + 0.3)
    b.box("trim", -th - 0.12, th + 0.12, ty0 - 0.12, ty1 + 0.12, Ts - 0.25, Ts)
    # belfry: corner posts, balustrade, dark core
    Tb = Ts + 2.6
    z0 = Ts + 0.3
    b.box("wainscot", -th + 0.9, th - 0.9, ty0 + 0.9, ty1 - 0.9, z0, Tb)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * (th - 0.2), tyc + sy * (th - 0.2)
            b.box("trim", px - 0.2, px + 0.2, py - 0.2, py + 0.2, z0, Tb)
    for s in (-1, 1):
        for zl, zh in ((z0, z0 + 0.12), (z0 + 0.85, z0 + 0.97)):
            b.box("trim", -th + 0.4, th - 0.4, tyc + s * (th - 0.25) - 0.06, tyc + s * (th - 0.25) + 0.06, zl, zh)
            b.box("trim", s * (th - 0.25) - 0.06, s * (th - 0.25) + 0.06, ty0 + 0.4, ty1 - 0.4, zl, zh)
        m = 10
        for i in range(m):
            a = -th + 0.55 + i * (T - 1.1) / (m - 1)
            b.box("trim", a - 0.03, a + 0.03, tyc + s * (th - 0.25) - 0.03, tyc + s * (th - 0.25) + 0.03, z0 + 0.12, z0 + 0.85)
            b.box("trim", s * (th - 0.25) - 0.03, s * (th - 0.25) + 0.03, ty0 + 0.55 + i * (T - 1.1) / (m - 1) - 0.03,
                  ty0 + 0.55 + i * (T - 1.1) / (m - 1) + 0.03, z0 + 0.12, z0 + 0.85)
        # arched heads: a deep header with a shallow curve suggested by a second board
        for zl, zh in ((Tb - 0.45, Tb), ):
            b.box("trim", -th + 0.4, th - 0.4, tyc + s * (th - 0.2) - 0.15, tyc + s * (th - 0.2) + 0.15, zl, zh)
            b.box("trim", s * (th - 0.2) - 0.15, s * (th - 0.2) + 0.15, ty0 + 0.4, ty1 - 0.4, zl, zh)
    b.box("trim", -th - 0.3, th + 0.3, ty0 - 0.3, ty1 + 0.3, Tb, Tb + 0.3)
    # roof: flared skirt, then a steep pyramid, finial
    z1 = Tb + 0.3
    frustum(b, "shingle", 0, tyc, th + 0.7, th + 0.7, z1 - 0.05, th + 0.05, th + 0.05, z1 + 0.75)
    apex = z1 + 0.75 + 5.0
    frustum(b, "shingle", 0, tyc, th + 0.05, th + 0.05, z1 + 0.7, 0, 0, apex)
    b.cylinder("iron", 0, tyc, apex - 0.3, apex + 1.8, 0.05, seg=8)
    b.cylinder("iron", 0, tyc, apex + 0.55, apex + 0.75, 0.14, seg=10)
    b.cylinder("iron", 0, tyc, apex + 1.1, apex + 1.18, 0.1, seg=10)

    # -- entrance porch on the street face
    py0, py1 = ty1, ty1 + 2.3
    ph = 1.7
    pe = F + 3.3
    rp = gable_roof(b, ph, pe, P, py0, py1 + 0.3, oh_side=0.25)
    gable_end(b, py1 + 0.15, 1, ph, pe, rp, mat="shingle", t=0.08)
    bargeboards(b, py1 + 0.32, ph, pe, rp, oh=0.25)
    b.box("trim", -ph - 0.05, ph + 0.05, py1 + 0.07, py1 + 0.17, pe - 0.35, pe)   # beam
    b.box("trim", -ph - 0.05, -ph + 0.05, py0, py1 + 0.17, pe - 0.35, pe)
    b.box("trim", ph - 0.05, ph + 0.05, py0, py1 + 0.17, pe - 0.35, pe)
    for sx in (-1, 1):
        px = sx * (ph - 0.12)
        b.box("trim", px - 0.1, px + 0.1, py1 - 0.1, py1 + 0.1, F, pe - 0.35)       # turned post, squared
        b.box("trim", px - 0.15, px + 0.15, py1 - 0.15, py1 + 0.15, F, F + 0.25)
        # spandrel brackets
        for d in (-1, 1):
            a = (px, py1, pe - 1.0)
            e = (px + (d * 0.6 if d * sx < 0 else 0), py1 - (0.6 if d * sx > 0 else 0), pe - 0.36)
            if e[0] == px and e[1] == py1:
                continue
            b.prism("trim", [(-0.04, -0.04), (0.04, -0.04), (0.04, 0.04), (-0.04, 0.04)], a, e)
    b.box("wainscot", -ph - 0.1, ph + 0.1, py0, py1 + 0.2, F - 0.12, F)          # porch deck
    b.box("stone", -ph - 0.15, ph + 0.15, py0, py1 + 0.25, -1.2, F - 0.12)
    for i, (zt, d) in enumerate(((F - 0.12 - (F - 0.12) / 2, 0.35), (0.0, 0.7))):
        b.box("stone", -1.2, 1.2, py1 + 0.25, py1 + 0.25 + d, -1.2, zt)

    objs = b.finish("depot")
    dims = dict(width=W, body=Lb, length=Lb + T + 2.55, awning=hw + o.awning, ridge=rc,
                tower_top=apex + 1.8, yW=yW, yE=yE, tower=(ty0, ty1), porch=py1 + 0.95)
    return objs, dims


def main():
    o = args()
    kit.reset_scene()
    objs, d = build(o)
    print("DEPOT " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        views = {
            "platform": dict(target=(0, 2, 5), dist=46, azimuth=-58, elevation=12),
            "street": dict(target=(0, d["yE"], 7), dist=40, azimuth=-160, elevation=9),
            "air": dict(target=(0, 0, 4), dist=60, azimuth=-35, elevation=34),
        }
        if o.cam:
            v = [float(c) for c in o.cam.split(",")]
            view = dict(target=tuple(v[:3]), dist=v[3], azimuth=v[4], elevation=v[5])
        else:
            view = views[o.view]
        kit.preview(o.render, **view)


if __name__ == "__main__":
    main()
