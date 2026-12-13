"""Country flour mill and elevator beside a spur: elevator, four-storey roller mill, warehouse with a car dock.

Run: blender -b --factory-startup --python flourmill.py -- [--render out.png] [--fbx out.fbx]
         [--cam=tx,ty,tz,dist,azimuth,elevation]

A frame roller mill of the 1890s-1910s as the irrigated valleys of Utah built them: a tall
clapboard mill with rows of small windows and a roof monitor, a board-and-batten warehouse along
the track with a car-floor dock, a wooden country elevator with its spout over the track and a
driveway shed on the wagon side, and a brick boiler house and stack behind.

Origin: the spur's centreline at rail head, at the middle of the complex. The track runs along Y;
the buildings stand on -X (the wagon side), +X is across the track. Walls begin 4.5 m off the
track centre; the dock edge is 1.65 m off it, 0.9 m above the rail. --mirror swaps the ends
(elevator toward -Y), for a site where the grain is loaded past the warehouse. Foundations reach 1.6 m below
the rail, for a roadbed lifted above the ground.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import enginehouse as eh  # noqa: E402
from depot import wall as vwall, gable_roof, frustum  # noqa: E402

BASE = -1.6     # foundation bottom, m below the rail


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mirror", action="store_true", help="elevator at the other end (mirror along the track)")
    p.add_argument("--render")
    p.add_argument("--cam", help="custom view: tx,ty,tz,dist,azimuth,elevation")
    p.add_argument("--fbx")
    return p.parse_args(argv)


def gable_end_plain(b, mat, y, outward, x0, x1, eave, ridge, t=0.15):
    xm = (x0 + x1) / 2
    ya, yb = sorted((y, y - outward * t))
    b.prism(mat, [(x0 - xm, eave), (x1 - xm, eave), (0, ridge)], (xm, ya, 0), (xm, yb, 0))


def roof_y(b, x0, x1, y0, y1, eave, pitch, oh=0.45, go=0.35, mat="roof", tk=0.08):
    """Gable roof with its ridge along Y over x in [x0, x1]; fascia and barge boards. Returns the ridge height."""
    xm, hw = (x0 + x1) / 2, (x1 - x0) / 2
    ridge = eave + hw * pitch
    for side in (-1, 1):
        xe = xm + side * (hw + oh)
        ze = ridge - (hw + oh) * pitch
        prof = [(xm, ridge), (xe, ze), (xe, ze + tk), (xm, ridge + tk)]
        b.prism(mat, [(u, v) for u, v in prof], (0, y0 - go, 0), (0, y1 + go, 0))
        xf = xe + side * 0.045
        b.box("trim", min(xe + side * 0.005, xf), max(xe + side * 0.005, xf), y0 - go - 0.07, y1 + go + 0.07,
              ze - 0.22, ze + tk + 0.02)
    b.prism(mat, [(xm - 0.18, ridge + tk - 0.09), (xm + 0.18, ridge + tk - 0.09), (xm, ridge + tk + 0.06)],
            (0, y0 - go - 0.02, 0), (0, y1 + go + 0.02, 0))
    for y in (y0 - go - 0.036, y1 + go + 0.036):
        for side in (-1, 1):
            a = (xm, y, ridge + tk)
            e = (xm + side * (hw + oh), y, ridge + tk - (hw + oh) * pitch)
            b.prism("trim", [(-0.03, -0.28), (0.03, -0.28), (0.03, 0.025), (-0.03, 0.025)], a, e)
    return ridge


def roof_x(b, y0, y1, x0, x1, eave, pitch, oh=0.45, go=0.35, mat="roof", tk=0.08):
    """Gable roof with its ridge along X over y in [y0, y1]."""
    ym, hw = (y0 + y1) / 2, (y1 - y0) / 2
    ridge = eave + hw * pitch
    for side in (-1, 1):
        ye = ym + side * (hw + oh)
        ze = ridge - (hw + oh) * pitch
        # prism profile for an X axis: u = -y (side = d x up = (1,0,0)x(0,0,1) = (0,-1,0)), v = z
        prof = [(-ym, ridge), (-ye, ze), (-ye, ze + tk), (-ym, ridge + tk)]
        b.prism(mat, prof, (x0 - go, 0, 0), (x1 + go, 0, 0))
        yf = ye + side * 0.045
        b.box("trim", x0 - go - 0.07, x1 + go + 0.07, min(ye + side * 0.005, yf), max(ye + side * 0.005, yf),
              ze - 0.22, ze + tk + 0.02)
    b.prism(mat, [(-ym - 0.18, ridge + tk - 0.09), (-ym + 0.18, ridge + tk - 0.09), (-ym, ridge + tk + 0.06)],
            (x0 - go - 0.02, 0, 0), (x1 + go + 0.02, 0, 0))
    return ridge


def build(o):
    b = kit.Builder()
    XW = -4.5                         # track-side wall line

    # ---------------- the roller mill: 12 x 16 m, four storeys, clapboard, roof monitor
    mx0, mx1, my0, my1 = XW - 12.0, XW, -9.0, 7.0
    F = 0.9
    storey = 3.6
    E = F + 4 * storey               # eave
    bands = [("stone", BASE, F + 0.4), ("clapboard", F + 0.4, E)]
    def rows(a0, a1, every=2.6, skip=()):
        out = []
        k = int((a1 - a0 - 1.2) / every)
        for lvl in range(4):
            zl = F + lvl * storey + 1.0
            for i in range(k + 1):
                a = a0 + 0.6 + (a1 - a0 - 1.2) * (i + 0.5) / (k + 1)
                if any(lo < a < hi and lv == lvl for lo, hi, lv in skip):
                    continue
                out.append((a - 0.42, a + 0.42, zl, zl + 1.75, "win"))
        return out
    vwall(b, "x", mx1, 1, my0, my1, bands, rows(my0, my1, skip=[(-1.6, 1.6, 0)]) + [(-1.4, 1.4, F, F + 2.9, "freight")])
    vwall(b, "x", mx0, -1, my0, my1, bands, rows(my0, my1, skip=[(-6.0, 4.0, 0)]))
    vwall(b, "y", my0, -1, mx0, mx1, bands, rows(mx0, mx1))
    vwall(b, "y", my1, 1, mx0, mx1, bands, rows(mx0, mx1, skip=[(mx0, mx1, 0)]))
    P = 0.55
    rm = roof_y(b, mx0, mx1, my0, my1, E, P, mat="shingle")
    for y, s in ((my0, -1), (my1, 1)):
        gable_end_plain(b, "clapboard", y, s, mx0, mx1, E, rm)
        # attic window in the gable
        yy0, yy1 = sorted((y, y + s * 0.06))
        xm = (mx0 + mx1) / 2
        b.box("trim", xm - 0.6, xm + 0.6, yy0, yy1, E + 0.8, E + 2.4)
        b.box("glass", xm - 0.45, xm + 0.45, *sorted((y + s * 0.07, y + s * 0.08)), E + 0.95, E + 2.25)
    # roof monitor (ventilator) along the ridge
    xm = (mx0 + mx1) / 2
    b.box("clapboard", xm - 1.2, xm + 1.2, my0 + 3.0, my1 - 3.0, rm - 0.8, rm + 1.3)
    for s in (-1, 1):
        n = 6
        for i in range(n):
            y = my0 + 3.6 + i * (my1 - my0 - 7.2) / (n - 1)
            b.box("wainscot", xm + s * 1.2 - 0.05, xm + s * 1.2 + 0.05, y - 0.35, y + 0.35, rm + 0.2, rm + 1.0)
    roof_y(b, xm - 1.2, xm + 1.2, my0 + 3.0, my1 - 3.0, rm + 1.3, 0.5, oh=0.3, go=0.25, mat="shingle")
    # belt courses between storeys
    for lvl in range(1, 4):
        z = F + lvl * storey + 0.1
        b.box("trim", mx0 - 0.05, mx1 + 0.05, my0 - 0.05, my1 + 0.05, z - 0.07, z + 0.07)

    # ---------------- warehouse: board-and-batten, along the track, doors to the dock
    wy0, wy1 = my1, my1 + 15.0
    wx0 = XW - 11.0
    WE = F + 5.0
    doors = [(wy0 + 3.0, wy0 + 5.6, F, F + 3.0), (wy1 - 5.6, wy1 - 3.0, F, F + 3.0)]
    eh.wall(b, "x", XW, 1, wy0, wy1, F, WE, doors, glazed=False)
    eh.wall(b, "x", wx0, -1, wy0, wy1, F, WE, [(wy0 + 6.0, wy0 + 9.0, F, F + 3.2)], glazed=False)
    b.box("door", wx0 - 0.09, wx0 - 0.02, wy0 + 5.95, wy0 + 9.05, F + 0.02, F + 3.2)
    eh.wall(b, "y", wy1, 1, wx0, XW, F, WE, [(wx0 + 4.2, wx0 + 5.4, F + 2.0, F + 3.4)])
    b.box("stone", wx0 - 0.1, XW + 0.1, wy0, wy1 + 0.1, BASE, F)
    rw = roof_y(b, wx0, XW, wy0 + 0.2, wy1, WE, 0.5)
    gable_end_plain(b, "siding", wy1, 1, wx0, XW, WE, rw)
    b.box("window_dark", wx0 + 0.6, XW - 0.6, wy0 + 0.3, wy1 - 0.3, F, F + 0.02)   # dark floor inside
    for (lo, hi, zl, zh) in doors:        # sliding doors, open: hung beside the opening
        b.box("door", XW + 0.02, XW + 0.09, hi + 0.05, hi + (hi - lo) + 0.05, zl + 0.02, zh)
        b.box("iron", XW + 0.02, XW + 0.12, lo - 0.3, hi + (hi - lo) + 0.4, zh + 0.02, zh + 0.1)

    # ---------------- the dock, along the mill and the warehouse, at car-floor height
    dy0, dy1 = my0 + 2.0, wy1
    b.box("deck", -4.38, -1.83, dy0, dy1, 0.75, 0.9)     # clear of the walls' stone foundations; under the nosing at the edge
    for y in [dy0 + 0.2 + i * 2.0 for i in range(int((dy1 - dy0) / 2.0) + 1)]:
        b.box("timber", -1.84, -1.66, y - 0.12, y + 0.12, BASE, 0.55)
        b.box("timber", -4.36, -4.18, y - 0.12, y + 0.12, BASE, 0.745)
    b.box("timber", -1.86, -1.6, dy0 - 0.02, dy1 + 0.02, 0.55, 0.93)   # nosing, proud of the deck (no coplanar tops)
    # steps down at the far end
    for i in range(4):
        b.box("deck", -4.5, -2.6, dy1 + 0.3 * i, dy1 + 0.3 * (i + 1), BASE, 0.9 - 0.25 * (i + 1))
    # dock roof: a shed on brackets from the warehouse wall
    A = 3.0
    b.prism("roof", [(XW, WE - 0.2), (XW + A, WE - 0.95), (XW + A, WE - 0.87), (XW, WE - 0.12)], (0, wy0 + 0.3, 0), (0, wy1 + 0.3, 0))
    for y in [wy0 + 0.6 + i * 2.8 for i in range(6)]:
        b.prism("trim", [(-0.06, -0.06), (0.06, -0.06), (0.06, 0.06), (-0.06, 0.06)], (XW + 0.05, y, WE - 1.7), (XW + A * 0.8, y, WE - 0.85))

    # ---------------- the elevator: 10 x 11 m crib house to 19 m, cupola to 26, spout over the track
    ex0, ex1, ey0, ey1 = XW - 10.0, XW, -22.5, -11.5
    EE = F + 18.0
    eh.wall(b, "x", XW, 1, ey0, ey1, F, EE, [(-17.4, -16.6, F + 12.0, F + 13.2), (-17.4, -16.6, F + 6.0, F + 7.2)])
    eh.wall(b, "x", ex0, -1, ey0, ey1, F, EE, [(-17.4, -16.6, F + 12.0, F + 13.2)])
    eh.wall(b, "y", ey0, -1, ex0, ex1, F, EE, [(ex0 + 4.6, ex0 + 5.4, F + 9.0, F + 10.2)])
    eh.wall(b, "y", ey1, 1, ex0, ex1, F, EE, [])
    b.box("stone", ex0 - 0.1, ex1 + 0.1, ey0 - 0.1, ey1 + 0.1, BASE, F)
    re = roof_x(b, ey0, ey1, ex0, ex1, EE, 0.6, mat="roof")
    for x, s in ((ex0, -1), (ex1, 1)):
        xa, xb = sorted((x, x - s * 0.15))
        ym = (ey0 + ey1) / 2
        hw = (ey1 - ey0) / 2
        b.prism("siding", [(-ym + hw, EE), (-ym - hw, EE), (-ym, re)], (xa, 0, 0), (xb, 0, 0))
    # cupola (the head house over the legs)
    cx0, cx1, cy0, cy1 = XW - 7.0, XW - 2.5, -19.5, -14.5
    ch = re + 4.2
    eh.wall(b, "x", cx1, 1, cy0, cy1, re - 1.5, ch, [(-17.6, -16.4, ch - 2.6, ch - 1.2)])
    eh.wall(b, "x", cx0, -1, cy0, cy1, re - 1.5, ch, [])
    eh.wall(b, "y", cy0, -1, cx0, cx1, re - 1.5, ch, [])
    eh.wall(b, "y", cy1, 1, cx0, cx1, re - 1.5, ch, [(cx0 + 1.7, cx0 + 2.8, ch - 2.6, ch - 1.2)])
    rc = roof_x(b, cy0, cy1, cx0, cx1, ch, 0.6, oh=0.35, go=0.3, mat="roof")
    for x, s in ((cx0, -1), (cx1, 1)):
        xa, xb = sorted((x, x - s * 0.15))
        ym, hw = (cy0 + cy1) / 2, (cy1 - cy0) / 2
        b.prism("siding", [(-ym + hw, ch), (-ym - hw, ch), (-ym, rc)], (xa, 0, 0), (xb, 0, 0))
    # loading spout: from high on the track wall down to over the car's hatch
    b.prism("iron", [(0.18 * math.cos(t), 0.18 * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]],
            (XW + 0.1, -17.0, F + 11.0), (-0.3, -17.0, 4.6))
    b.cylinder("iron", -0.3, -17.0, 3.9, 4.7, 0.22, seg=8)
    b.box("iron", XW + 0.02, XW + 0.3, -17.4, -16.6, F + 10.6, F + 11.6)
    # driveway shed on the wagon side: farmers' wagons drive through and dump into the pit
    dx0, dx1 = ex0 - 7.0, ex0
    DE = F + 4.6
    for y in (ey0 + 1.5, ey1 - 1.5):
        eh.wall(b, "y", y, -1 if y < -17 else 1, dx0, dx1, F - 0.4, DE, [])
    # (open ends: the shed's walls are its two long sides; wagons pass along X through it)
    b.box("stone", dx0, dx1, ey0 + 1.5, ey1 - 1.5, BASE, F - 0.4)
    roof_x(b, ey0 + 1.5, ey1 - 1.5, dx0 - 0.2, dx1, DE, 0.45)
    # ramp up to the driveway floor from the wagon side
    rp = [(dx0, BASE + 0.0), (dx0, F - 0.4), (dx0 - 6.0, BASE + 0.4)]
    ym, hw = (ey0 + ey1) / 2, (ey1 - ey0) / 2 - 2.5
    bmr = b.bm("deck")
    vs = []
    for x, z in rp:
        for y in (ym - hw, ym + hw):
            vs.append(bmr.verts.new((x, y, z)))
    # faces: two triangles' sides and the sloped top / back
    bmr.faces.new([vs[1], vs[3], vs[5]][::-1])
    bmr.faces.new([vs[0], vs[2], vs[4]])
    bmr.faces.new([vs[2], vs[3], vs[5], vs[4]])
    bmr.faces.new([vs[0], vs[1], vs[3], vs[2]][::-1])
    bmr.faces.new([vs[0], vs[4], vs[5], vs[1]])

    # ---------------- boiler house and stack behind the mill
    bx0, bx1, by0, by1 = mx0 - 8.0, mx0, -6.0, 3.0
    BE = F + 5.0
    b.box("brick", bx0, bx1, by0, by1, BASE, BE)
    for y in (by0 + 2.0, by1 - 2.0):
        b.box("window_dark", bx0 - 0.02, bx0, y - 0.5, y + 0.5, F + 1.6, F + 3.6)
        b.box("stone", bx0 - 0.08, bx0, y - 0.6, y + 0.6, F + 1.5, F + 1.62)
    b.box("door", bx0 + 2.5, bx0 + 4.5, by0 - 0.02, by0, F, F + 3.2)
    roof_y(b, bx0, bx1, by0, by1, BE, 0.35, oh=0.3, go=0.25)
    sx, sy = bx0 + 1.6, by1 + 1.6
    b.box("brick", sx - 1.0, sx + 1.0, sy - 1.0, sy + 1.0, BASE, F + 2.5)
    frustum(b, "brick", sx, sy, 0.85, 0.85, F + 2.5, 0.6, 0.6, F + 22.0)
    b.box("brick", sx - 0.75, sx + 0.75, sy - 0.75, sy + 0.75, F + 21.6, F + 22.4)
    b.box("iron", sx - 0.5, sx + 0.5, sy - 0.5, sy + 0.5, F + 22.4, F + 22.45)
    # breeching from the boiler house to the stack
    b.box("iron", sx - 0.35, sx + 0.35, by1 - 0.1, sy - 0.9, BE - 1.6, BE - 0.9)

    if o.mirror:
        import bmesh
        for bm in b.parts.values():
            bmesh.ops.scale(bm, vec=(1.0, -1.0, 1.0), verts=bm.verts)
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    objs = b.finish("flourmill")
    return objs, dict(x_min=dx0 - 6.0, y_min=ey0 - 0.5, y_max=wy1 + 1.5, mill_top=rm + 2.0, elevator_top=rc,
                      stack_top=F + 22.45, spout_y=-17.0)


def main():
    o = args()
    kit.reset_scene()
    objs, d = build(o)
    print("FLOURMILL " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        if o.cam:
            v = [float(c) for c in o.cam.split(",")]
            view = dict(target=tuple(v[:3]), dist=v[3], azimuth=v[4], elevation=v[5])
        else:
            view = dict(target=(-8, 0, 8), dist=62, azimuth=60, elevation=16)
        kit.preview(o.render, **view)


if __name__ == "__main__":
    main()
