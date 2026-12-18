"""Headquarters depot: station below, the railroad's general offices upstairs, the dispatcher's bay facing the main.

Run: blender -b --factory-startup --python depot_hq.py -- [--render out.png] [--fbx out.fbx]
         [--view track|street|air] [--cam=tx,ty,tz,dist,azimuth,elevation]

The same Victorian frame kit as the union depot (depot.py), arranged for a one-sided station at a
division headquarters: a baggage and express wing, a two-storey office block, a waiting-room wing.
The office block carries a cross gable on each side: over a two-storey bay on the track side (the
agent-operator below, the train dispatcher above, looking up and down the main) and over the
entrance porch on the street side. A louvred cupola on the ridge marks it as the company's building.

Origin: ground level on the long axis, at the middle of the body. +X is the track side, +Y toward
the waiting-room end, Z up. Floor --floor above the origin. The track-side awning reaches
x = W/2 + --awning; the street porch reaches x = -(W/2 + 2.4).
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from depot import wall, obox, frustum, gable_roof, gable_end, bargeboards  # noqa: E402


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--width", type=float, default=9.0)
    p.add_argument("--baggage", type=float, default=7.0)    # baggage and express wing length
    p.add_argument("--centre", type=float, default=18.0)    # two-storey office block length
    p.add_argument("--waiting", type=float, default=7.0)    # waiting-room wing length
    p.add_argument("--floor", type=float, default=0.3)
    p.add_argument("--awning", type=float, default=2.6)
    p.add_argument("--pitch", type=float, default=0.75)
    p.add_argument("--render")
    p.add_argument("--view", default="track")
    p.add_argument("--cam", help="custom view: tx,ty,tz,dist,azimuth,elevation")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def cross_gable(b, x, s, yc, Ec, P, cw=2.8, oh=0.4):
    """A cross gable on the long wall at x (s = side), centred at yc, eave at Ec. Returns its ridge."""
    rc = Ec + cw * P
    xa, xb = sorted((x, x - s * 0.15))
    b.prism("shingle", [(-cw, Ec), (cw, Ec), (0, rc)], (xa, yc, 0), (xb, yc, 0))
    xo0, xo1 = sorted((x, x + s * 0.05))
    zc = Ec + (rc - Ec) * 0.4
    yk = cw * (rc - zc) / (rc - Ec)
    b.box("trim", xo0, xo1, yc - yk, yc + yk, zc - 0.07, zc + 0.07)
    b.box("trim", xo0, xo1, yc - 0.07, yc + 0.07, Ec + 0.02, rc - 0.15)
    xt0, xt1 = sorted((x, x + s * 0.09))
    b.box("trim", xt0, xt1, yc - cw + 0.05, yc + cw - 0.05, Ec - 0.26, Ec + 0.02)
    x_in, x_out = 0.0, x + s * oh
    for sy in (-1, 1):
        ye = yc + sy * (cw + oh)
        ze = rc - (cw + oh) * P
        prof = [(0, rc), (-sy * (cw + oh), ze), (-sy * (cw + oh), ze + 0.1), (0, rc + 0.1)]
        b.prism("shingle", prof, (x_in, yc, 0), (x_out, yc, 0))
        yf = ye + sy * 0.04
        b.box("trim", min(x_in, x_out), max(x_in, x_out), min(ye + sy * 0.005, yf), max(ye + sy * 0.005, yf),
              ze - 0.2, ze + 0.12)
    b.prism("trim", [(-0.14, rc + 0.02), (0.14, rc + 0.02), (0, rc + 0.17)], (x_in, yc, 0), (x_out, yc, 0))
    for sy in (-1, 1):
        h = 0.03 if sy < 0 else 0.037
        a = (x_out + s * 0.037, yc, rc + 0.1)
        e = (x_out + s * 0.037, yc + sy * (cw + oh), rc + 0.1 - (cw + oh) * P)
        b.prism("trim", [(-h, -0.3), (h, -0.3), (h, 0.02 + (h - 0.03)), (-h, 0.02 + (h - 0.03))], a, e)
    b.cylinder("iron", x_out + s * 0.03, yc, rc + 0.1, rc + 1.0, 0.035, seg=6)
    return rc


def bay(b, x, s, yc, F, WAIN, levels, cap, bw=1.4, bd=1.1):
    """Three-sided bay on the wall at x, glazed on each level in `levels` [(zl, zh)], capped at `cap`."""
    pts = [(x, yc - bw - bd), (x + s * bd, yc - bw), (x + s * bd, yc + bw), (x, yc + bw + bd)]
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        L = math.hypot(x1 - x0, y1 - y0)
        dz = 0.006 * i   # the faces' sills and base boards overlap at the corners: stagger their tops
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        if (-uy) * s > 0:
            x0, y0, x1, y1 = x1, y1, x0, y0
            ux, uy = -ux, -uy
        nx, ny = uy, -ux
        obox(b, "wainscot", x0, y0, ux, uy, L, 0.15, F, WAIN)
        z = WAIN
        for zl, zh in levels:
            obox(b, "clapboard", x0, y0, ux, uy, L, 0.15, z, zl - 0.12)   # up to the sill, not flush with its top
            obox(b, "glass", x0 - nx * 0.08, y0 - ny * 0.08, ux, uy, L, 0.03, zl, zh)
            k = 3 if L > 2 else 1
            for f0, f1 in [(0, 0.12), (L - 0.12, L)] + [(L * i / k - 0.05, L * i / k + 0.05) for i in range(1, k)]:
                obox(b, "sash", x0 + ux * f0 + nx * 0.02, y0 + uy * f0 + ny * 0.02, ux, uy, f1 - f0, 0.2, zl, zh)
            mz = (zl + zh) / 2
            obox(b, "sash", x0, y0, ux, uy, L, 0.12, mz - 0.03, mz + 0.03)
            obox(b, "trim", x0 + nx * 0.05, y0 + ny * 0.05, ux, uy, L, 0.2, zl - 0.12, zl + dz)
            z = zh
        obox(b, "clapboard", x0, y0, ux, uy, L, 0.15, z, cap)
        obox(b, "trim", x0 + nx * 0.04, y0 + ny * 0.04, ux, uy, L, 0.2, F, F + 0.2 + dz)
        # belt course between the storeys
        if len(levels) > 1:
            zb = levels[0][1] + 0.55
            obox(b, "trim", x0 + nx * 0.05, y0 + ny * 0.05, ux, uy, L, 0.2, zb - 0.08 - dz, zb + 0.08 + dz)
    b.prism("stone", [(px, -py) for px, py in pts], (0, 0, -1.2), (0, 0, F))
    capp = [(x - s * 0.05, yc - bw - bd - 0.25), (x + s * (bd + 0.25), yc - bw - 0.1),
            (x + s * (bd + 0.25), yc + bw + 0.1), (x - s * 0.05, yc + bw + bd + 0.25)]
    prof = [(px, -py) for px, py in capp]
    b.prism("trim", prof, (0, 0, cap), (0, 0, cap + 0.2))
    b.prism("shingle", [(px * 0.985 + x * 0.015, py) for px, py in prof], (0, 0, cap + 0.2), (0, 0, cap + 0.36))
    return bw + bd


def awning(b, x, s, A, Ew, y0, y1, posts_skip=()):
    """Kicked shingle awning on brackets along the wall at x, from y0 to y1."""
    za, ze = Ew, Ew - A * 0.21
    b.prism("shingle", [(x, za + 0.02), (x + s * A, ze), (x + s * A, ze + 0.07), (x, za + 0.12)], (0, y0, 0), (0, y1, 0))
    b.prism("clapboard", [(x, za - 0.05), (x + s * A, ze - 0.07), (x + s * A, ze - 0.02), (x, za)], (0, y0, 0), (0, y1, 0))
    for ye, sy in ((y0, -1), (y1, 1)):
        yb = ye + sy * 0.035
        b.prism("trim", [(-0.035, -0.24), (0.035, -0.24), (0.035, 0.16), (-0.035, 0.16)],
                (x + s * 0.05, yb, za + 0.03), (x + s * (A + 0.05), yb, ze - 0.02))
    xf0, xf1 = sorted((x + s * A, x + s * (A + 0.05)))
    b.box("trim", xf0, xf1, y0 - 0.07, y1 + 0.07, ze - 0.22, ze + 0.1)
    n = max(1, int((y1 - y0) / 3.2))
    for i in range(n + 1):
        y = y0 + 0.15 + i * (y1 - y0 - 0.3) / n
        if any(lo < y < hi for lo, hi in posts_skip):
            continue
        xw0, xw1 = sorted((x, x + s * 0.12))
        b.box("trim", xw0, xw1, y - 0.07, y + 0.07, Ew - 1.3, Ew)
        a = (x + s * 0.06, y, Ew - 1.25)
        e = (x + s * A * 0.72, y, Ew - A * 0.72 * 0.21 - 0.05)
        b.prism("trim", [(-0.06, -0.06), (0.06, -0.06), (0.06, 0.06), (-0.06, 0.06)], a, e)


def build(o):
    b = kit.Builder()
    F, P, W = o.floor, o.pitch, o.width
    hw = W / 2
    Lb = o.baggage + o.centre + o.waiting
    yW, yE = -Lb / 2, Lb / 2
    yC0, yC1 = yW + o.baggage, yW + o.baggage + o.centre
    yc = (yC0 + yC1) / 2
    Ew, Ec = F + 4.2, F + 7.7
    WAIN = F + 1.1
    U0, U1 = F + 5.0, F + 6.9            # upstairs window heads and sills

    def bands(top):
        return [("wainscot", F, WAIN), ("clapboard", WAIN, top)]

    b.box("stone", -hw - 0.08, hw + 0.08, yW - 0.08, yE + 0.08, -1.2, F)

    # upstairs office windows, in pairs, clear of the cross gables and the chimney breasts
    ups = []
    for y in (yC0 + 1.6, yC0 + 4.3, yc - 5.6, yc + 5.6, yC1 - 4.3, yC1 - 1.6):
        ups.append((y - 0.45, y + 0.45, U0, U1, "win"))

    # -- track side (+X): baggage door, the bay, doors, the waiting wing
    x = hw
    bm = yW + o.baggage / 2
    wall(b, "x", x, 1, yW, yC0, bands(Ew), [(bm - 1.4, bm + 1.4, F, F + 2.9, "freight")])
    wall(b, "x", x, 1, yC0, yC1, bands(Ew) + [("clapboard", Ew, Ec)], [
        (yC0 + 1.2, yC0 + 2.1, F + 0.95, F + 3.15, "win"),
        (yc - 4.2, yc - 3.1, F, F + 2.75, "door"),
        (yc + 3.1, yc + 4.2, F, F + 2.75, "door"),
        (yC1 - 2.1, yC1 - 1.2, F + 0.95, F + 3.15, "win")] + ups)
    wt = yC1 + o.waiting / 2
    wall(b, "x", x, 1, yC1, yE, bands(Ew), [
        (wt - 2.3, wt - 1.4, F + 0.95, F + 3.15, "win"),
        (wt - 0.55, wt + 0.55, F, F + 2.75, "door"),
        (wt + 1.4, wt + 2.3, F + 0.95, F + 3.15, "win")])
    reach = bay(b, x, 1, yc, F, WAIN, [(F + 1.25, F + 3.35), (U0 - 0.1, U1)], Ec - 0.15)
    cross_gable(b, x, 1, yc, Ec, P)
    # awning either side of the bay
    A = o.awning
    awning(b, x, 1, A, Ew, yW - 0.4, yc - reach - 0.35,
           posts_skip=[(bm - 1.7, bm + 1.7), (yc - 4.5, yc - 2.8)])
    awning(b, x, 1, A, Ew, yc + reach + 0.35, yE + 0.4,
           posts_skip=[(yc + 2.8, yc + 4.5), (wt - 0.8, wt + 0.8)])

    # -- street side (-X): the entrance under the porch, windows, the waiting room's door
    x = -hw
    wall(b, "x", x, -1, yW, yC0, bands(Ew), [(bm - 1.4, bm + 1.4, F, F + 2.9, "freight")])
    wall(b, "x", x, -1, yC0, yC1, bands(Ew) + [("clapboard", Ew, Ec)], [
        (yC0 + 1.3, yC0 + 2.2, F + 0.95, F + 3.15, "win"),
        (yc - 5.0, yc - 4.1, F + 0.95, F + 3.15, "win"),
        (yc - 1.3, yc - 0.05, F, F + 2.9, "door"),
        (yc + 0.05, yc + 1.3, F, F + 2.9, "door"),
        (yc + 4.1, yc + 5.0, F + 0.95, F + 3.15, "win"),
        (yC1 - 2.2, yC1 - 1.3, F + 0.95, F + 3.15, "win"),
        (yc - 2.45, yc - 1.75, U0, U1, "win"), (yc - 0.35, yc + 0.35, U0, U1, "win"),
        (yc + 1.75, yc + 2.45, U0, U1, "win")] + ups)
    wall(b, "x", x, -1, yC1, yE, bands(Ew), [
        (wt - 1.8, wt - 0.9, F + 0.95, F + 3.15, "win"),
        (wt + 0.9, wt + 1.8, F + 0.95, F + 3.15, "win")])
    cross_gable(b, x, -1, yc, Ec, P)
    # porch: shed roof on turned posts across the entrance, steps down to the street
    pd, py0, py1 = 2.4, yc - 3.2, yc + 3.2
    pe = F + 3.4
    b.prism("shingle", [(x, pe + 0.55), (x - pd - 0.3, pe - 0.05), (x - pd - 0.3, pe + 0.03), (x, pe + 0.65)],
            (0, py0 - 0.3, 0), (0, py1 + 0.3, 0))
    b.box("trim", x - pd - 0.08, x - pd + 0.08, py0 - 0.1, py1 + 0.1, pe - 0.35, pe)
    for y in (py0, py1):
        b.box("trim", x - pd - 0.08, x, y - 0.08, y + 0.08, pe - 0.35, pe)
    for y in (py0 + 0.1, yc - 1.6, yc + 1.6, py1 - 0.1):
        b.box("trim", x - pd + 0.02, x - pd + 0.22, y - 0.1, y + 0.1, F, pe - 0.35)
        b.box("trim", x - pd - 0.03, x - pd + 0.27, y - 0.15, y + 0.15, F, F + 0.25)
        for d in (-1, 1):
            if (y < yc - 2 and d < 0) or (y > yc + 2 and d > 0):
                continue
            b.prism("trim", [(-0.04, -0.04), (0.04, -0.04), (0.04, 0.04), (-0.04, 0.04)],
                    (x - pd + 0.12, y, pe - 1.0), (x - pd + 0.12, y + d * 0.6, pe - 0.36))
    b.box("wainscot", x - pd - 0.1, x, py0 - 0.1, py1 + 0.1, F - 0.12, F)
    b.box("stone", x - pd - 0.15, x, py0 - 0.15, py1 + 0.15, -1.2, F - 0.12)
    b.box("stone", x - pd - 0.75, x - pd - 0.15, yc - 1.5, yc + 1.5, -1.2, F * 0.45)

    # -- end walls
    wall(b, "y", yW, -1, -hw, hw, bands(Ew), [(-1.3, 1.3, F, F + 2.9, "freight")])
    wall(b, "y", yE, 1, -hw, hw, bands(Ew), [(-2.3, -1.4, F + 0.95, F + 3.15, "win"), (1.4, 2.3, F + 0.95, F + 3.15, "win")])
    for y, s in ((yC0, -1), (yC1, 1)):
        wall(b, "y", y, s, -hw, hw, [("clapboard", Ew - 0.5, Ec)], [(-0.45, 0.45, U0, U1, "win")], sill=False)

    # -- roofs
    rw = gable_roof(b, hw, Ew, P, yW - 0.4, yC0 + 0.1, oh_side=0.0, fascia=False)
    gable_end(b, yW, -1, hw, Ew, rw)
    bargeboards(b, yW - 0.42, hw, Ew, rw, oh=0.0)
    gable_roof(b, hw, Ew, P, yC1 - 0.1, yE + 0.4, oh_side=0.0, fascia=False)
    gable_end(b, yE, 1, hw, Ew, rw)
    bargeboards(b, yE + 0.42, hw, Ew, rw, oh=0.0)
    cw = 2.8
    yx0, yx1 = yc - cw + 0.15, yc + cw - 0.15
    rc = gable_roof(b, hw, Ec, P, yC0 - 0.4, yx0, oh_side=0.4)
    gable_roof(b, hw, Ec, P, yx0, yx1, oh_side=-0.17, fascia=False)
    gable_roof(b, hw, Ec, P, yx1, yC1 + 0.4, oh_side=0.4)
    for y, s in ((yC0, -1), (yC1, 1)):
        gable_end(b, y, s, hw, Ec, rc)
        bargeboards(b, y + s * 0.42, hw, Ec, rc)
    # ridge cresting
    n = int((o.centre + 0.4) / 0.35)
    for i in range(n + 1):
        y = yC0 - 0.2 + i * (o.centre + 0.4) / n
        if abs(y - yc) < 1.5:
            continue
        b.box("iron", -0.015, 0.015, y - 0.015, y + 0.015, rc + 0.15, rc + 0.5)
    b.box("iron", -0.02, 0.02, yC0 - 0.2, yC1 + 0.2, rc + 0.46, rc + 0.52)

    # -- cupola on the ridge: louvred, pyramid roof, finial
    ch = 1.15
    zb = rc - 0.9
    zt = rc + 1.9
    b.box("clapboard", -ch, ch, yc - ch, yc + ch, zb, rc + 0.4)
    b.box("trim", -ch - 0.08, ch + 0.08, yc - ch - 0.08, yc + ch + 0.08, rc + 0.35, rc + 0.5)
    for s in (-1, 1):
        wall(b, "x", s * ch, s, yc - ch, yc + ch, [("clapboard", rc + 0.5, zt)], [(yc - 0.6, yc + 0.6, rc + 0.75, zt - 0.3, "louver")], t=0.1, sill=False)
        wall(b, "y", yc + s * ch, s, -ch, ch, [("clapboard", rc + 0.5, zt)], [(-0.6, 0.6, rc + 0.75, zt - 0.3, "louver")], t=0.1, sill=False)
    b.box("trim", -ch - 0.25, ch + 0.25, yc - ch - 0.25, yc + ch + 0.25, zt, zt + 0.22)
    frustum(b, "shingle", 0, yc, ch + 0.4, ch + 0.4, zt + 0.2, ch + 0.05, ch + 0.05, zt + 0.5)
    apex = zt + 0.5 + 2.2
    frustum(b, "shingle", 0, yc, ch + 0.05, ch + 0.05, zt + 0.45, 0, 0, apex)
    b.cylinder("iron", 0, yc, apex - 0.2, apex + 1.3, 0.045, seg=8)
    b.cylinder("iron", 0, yc, apex + 0.4, apex + 0.58, 0.12, seg=10)

    # -- chimneys
    for cx, cy, z_top in ((1.4, yc - 6.5, rc + 0.9), (-1.4, yc + 6.5, rc + 0.9), (1.0, yW + 3.0, rw + 0.9), (-1.0, yE - 3.0, rw + 0.9)):
        b.box("brick", cx - 0.35, cx + 0.35, cy - 0.45, cy + 0.45, F + 3.0, z_top)
        b.box("brick", cx - 0.45, cx + 0.45, cy - 0.55, cy + 0.55, z_top - 0.12, z_top + 0.08)
        b.box("iron", cx - 0.2, cx + 0.2, cy - 0.3, cy + 0.3, z_top + 0.08, z_top + 0.1)

    objs = b.finish("depot_hq")
    dims = dict(width=W, length=Lb, awning=hw + A, porch=hw + pd + 0.75, ridge=rc, top=apex + 1.3, yW=yW, yE=yE)
    return objs, dims


def main():
    o = args()
    kit.reset_scene()
    objs, d = build(o)
    print("DEPOT_HQ " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        views = {
            "track": dict(target=(0, 0, 5), dist=44, azimuth=62, elevation=10),
            "street": dict(target=(0, 0, 5), dist=44, azimuth=-118, elevation=10),
            "air": dict(target=(0, 0, 4), dist=60, azimuth=50, elevation=34),
        }
        if o.cam:
            v = [float(c) for c in o.cam.split(",")]
            view = dict(target=tuple(v[:3]), dist=v[3], azimuth=v[4], elevation=v[5])
        else:
            view = views[o.view]
        kit.preview(o.render, **view)


if __name__ == "__main__":
    main()
