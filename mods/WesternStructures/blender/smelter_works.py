"""Mount Royal smelter works buildings: the blast-furnace building, the roaster house and the converter shed.

Run: blender -b --factory-startup --python smelter_works.py -- --kind furnace|roaster|converter [--render out.png] [--fbx out.fbx]

All three are long gabled sheds with a louvred monitor (or stacks) on the ridge, laid out alike:
origin at floor level at the centre of the footprint; the long axis runs along Y (Unity -Z), the width along X.
-X is the uphill side: on the furnace building, the feed floor's doors open there at --feed height, where the
charge-car bridges from the ore bins come in. +X is the downhill side: the furnace building has an open tapping
shed (lean-to) along it. Walls run --sink below the floor for sloping ground.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

KINDS = {
    #            length width eave pitch bay  wall material  monitor  window rows (z0, z1)
    "furnace":   dict(L=75.0, W=20.0, E=12.0, pitch=24, bay=5.0, wall="stack_brick", mon=5.0,
                      rows=[(1.6, 5.6), (8.6, 10.8)], lean=7.0, feed=8.0, stubs=5),
    "roaster":   dict(L=28.0, W=22.0, E=13.0, pitch=26, bay=4.0, wall="stack_brick", mon=0.0,
                      rows=[(1.6, 4.8), (7.4, 10.6)], lean=0.0, feed=0.0, stubs=0, stacks=2),
    "converter": dict(L=40.0, W=18.0, E=16.0, pitch=22, bay=5.0, wall="rust_iron", mon=4.0,
                      rows=[(11.0, 14.2)], lean=0.0, feed=0.0, stubs=0),
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--kind", default="furnace", choices=sorted(KINDS))
    p.add_argument("--sink", type=float, default=6.0)
    p.add_argument("--feed-doors", default="-22,0,22", help="Y of the feed-floor doors on the -X wall (furnace)")
    p.add_argument("--render")
    p.add_argument("--view", default="downhill", choices=["downhill", "uphill", "end"])
    p.add_argument("--fbx")
    return p.parse_args(argv)


def slab(b, mat, x0, z0, x1, z1, y0, y1, tk=0.12):
    """A sloped roof sheet from (x0, z0) to (x1, z1) across, y0..y1 along, tk thick (upward)."""
    prof = [(x0, z0), (x1, z1), (x1, z1 + tk), (x0, z0 + tk)]
    if (x1 - x0) < 0:
        prof = prof[::-1]
    b.prism(mat, prof, (0, y0, 0), (0, y1, 0))


def gable(b, mat, y0, y1, hx, eave, ridge):
    """Triangular gable infill between y0 and y1 (thickness), base hx each side at the eave."""
    b.prism(mat, [(-hx, eave), (hx, eave), (0, ridge)], (0, y0, 0), (0, y1, 0))


def window(b, side_x, out, y, w, z0, z1, frame="timber"):
    """A window on a wall whose face is at x = side_x, facing out (+1/-1): dark sash panel, stone sill and lintel,
    and a cross of mullions."""
    f = side_x + out * 0.03
    x0, x1 = sorted((side_x - out * 0.05, f))
    b.box("window_dark", x0, x1, y - w / 2, y + w / 2, z0, z1)
    x0, x1 = sorted((side_x - out * 0.05, side_x + out * 0.12))
    b.box("flue_stone", x0, x1, y - w / 2 - 0.15, y + w / 2 + 0.15, z0 - 0.22, z0)          # sill
    b.box("flue_stone", x0, x1, y - w / 2 - 0.2, y + w / 2 + 0.2, z1, z1 + 0.35)            # lintel
    x0, x1 = sorted((f - out * 0.01, f + out * 0.05))
    b.box(frame, x0, x1, y - 0.05, y + 0.05, z0, z1)
    for zz in (z0 + (z1 - z0) / 3, z0 + 2 * (z1 - z0) / 3):
        b.box(frame, x0, x1, y - w / 2, y + w / 2, zz - 0.04, zz + 0.04)


def end_window(b, end_y, out, x, w, z0, z1, frame="timber"):
    """Same as window() on an end wall (face at y = end_y)."""
    f = end_y + out * 0.03
    y0, y1 = sorted((end_y - out * 0.05, f))
    b.box("window_dark", x - w / 2, x + w / 2, y0, y1, z0, z1)
    y0, y1 = sorted((end_y - out * 0.05, end_y + out * 0.12))
    b.box("flue_stone", x - w / 2 - 0.15, x + w / 2 + 0.15, y0, y1, z0 - 0.22, z0)
    b.box("flue_stone", x - w / 2 - 0.2, x + w / 2 + 0.2, y0, y1, z1, z1 + 0.35)
    y0, y1 = sorted((f - out * 0.01, f + out * 0.05))
    b.box(frame, x - 0.05, x + 0.05, y0, y1, z0, z1)
    for zz in (z0 + (z1 - z0) / 3, z0 + 2 * (z1 - z0) / 3):
        b.box(frame, x - w / 2, x + w / 2, y0, y1, zz - 0.04, zz + 0.04)


def build(o):
    k = KINDS[o.kind]
    b = kit.Builder()
    L, W, E, bay = k["L"], k["W"], k["E"], k["bay"]
    hx, hy, t, sink = W / 2, L / 2, 0.6, o.sink
    wall = k["wall"]
    brick = wall != "rust_iron"
    tan = math.tan(math.radians(k["pitch"]))
    ridge = E + hx * tan
    oh = 0.5
    ro = oh - 0.02                          # the roof slabs end inside the fascia, not in its face

    # --- walls ---
    b.box(wall, -hx, -hx + t, -hy, hy, -sink, E)
    b.box(wall, hx - t, hx, -hy, hy, -sink, E)
    b.box(wall, -hx + t, hx - t, -hy, -hy + t, -sink, E)
    b.box(wall, -hx + t, hx - t, hy - t, hy, -sink, E)
    gable(b, wall, -hy, -hy + t, hx, E, ridge - 0.05)
    gable(b, wall, hy - t, hy, hx, E, ridge - 0.05)
    nb = max(1, int(round(L / bay)))
    bay = L / nb
    pil = "stack_brick" if brick else "iron"
    pw, pp = (0.55, 0.22) if brick else (0.25, 0.12)
    # pilasters at every bay line on the long walls, and at the corners of the ends
    for i in range(nb + 1):
        y = -hy + i * bay
        y0, y1 = max(-hy - pp, y - pw / 2), min(hy + pp, y + pw / 2)
        b.box(pil, -hx - pp, -hx, y0, y1, -sink, E - 0.3)
        b.box(pil, hx, hx + pp, y0, y1, -sink, E - 0.3)
    nend = max(2, int(round(W / bay)))
    dw, dh = (5.0, 6.0) if o.kind != "converter" else (7.0, 9.5)                    # the end walls' doors
    for j in range(nend + 1):
        x = -hx + j * W / nend
        x0, x1 = max(-hx - pp, x - pw / 2), min(hx + pp, x + pw / 2)
        z0 = dh + 0.45 if abs(x) < dw / 2 + 0.3 + pw / 2 else -sink                   # over a door: from its lintel up
        b.box(pil, x0, x1, -hy - pp, -hy, z0, E - 0.3)
        b.box(pil, x0, x1, hy, hy + pp, z0, E - 0.3)
    if brick:
        # stone water table, corbelled brick cornice
        b.box("flue_stone", -hx - 0.3, hx + 0.3, -hy - 0.3, hy + 0.3, -sink, 0.7)
        b.box(wall, -hx - 0.3, -hx, -hy - 0.3, hy + 0.3, E - 0.55, E)
        b.box(wall, hx, hx + 0.3, -hy - 0.3, hy + 0.3, E - 0.55, E)
        b.box(wall, -hx, hx, -hy - 0.3, -hy, E - 0.55, E)
        b.box(wall, -hx, hx, hy, hy + 0.3, E - 0.55, E)
    else:
        b.box("flue_stone", -hx - 0.1, hx + 0.1, -hy - 0.1, hy + 0.1, -sink, 0.5)    # concrete footing

    # --- windows in every bay on both long walls (the furnace's +X wall is behind the tapping shed: top row only) ---
    feed_doors = [float(v) for v in o.feed_doors.split(",")] if k["feed"] else []
    for i in range(nb):
        y = -hy + (i + 0.5) * bay
        for side, out in ((-hx, -1), (hx, 1)):
            for zi, (z0, z1) in enumerate(k["rows"]):
                if k["lean"] and out > 0 and zi == 0:
                    continue
                if out < 0 and k["feed"] and any(abs(y - d) < bay * 0.6 for d in feed_doors) and z0 > k["feed"] - 1:
                    continue
                window(b, side + out * 0.0, out, y, min(2.4, bay * 0.5), z0, z1)
    # end walls: tall windows either side of the doors, a round vent in the gable
    # the windows stand in the middle of the bay nearest 0.62 of the way out, not across a pilaster
    wx = min((abs((j + 0.5) * W / nend - hx) for j in range(nend)), key=lambda v: abs(v - hx * 0.62))
    for ey, out in ((-hy, -1), (hy, 1)):
        for x in (-wx, wx):
            for (z0, z1) in k["rows"]:
                end_window(b, ey, out, x, 2.0, z0, z1)
        y0, y1 = sorted((ey, ey + out * 0.08))
        b.box("rust_iron" if brick else "door", -dw / 2, dw / 2, y0, y1, 0.0, dh)
        y0, y1 = sorted((ey - out * 0.02, ey + out * 0.25))
        b.box("flue_stone" if brick else "iron", -dw / 2 - 0.3, dw / 2 + 0.3, y0, y1, dh, dh + 0.45)
        vz = E + (ridge - E) * 0.42
        kit_disc(b, "timber", (0, ey + out * 0.04, vz), 1.1 if W > 19 else 0.9)

    # --- feed-floor doors on the uphill wall (furnace) ---
    for d in feed_doors:
        z0 = k["feed"]
        b.box("window_dark", -hx - 0.04, -hx + 0.1, d - 1.6, d + 1.6, z0, z0 + 3.2)
        b.box("flue_stone", -hx - 0.25, -hx + 0.1, d - 1.9, d + 1.9, z0 + 3.2, z0 + 3.6)
        b.box("timber", -hx - 1.2, -hx, d - 1.9, d + 1.9, z0 - 0.35, z0)      # landing the bridge meets

    # --- roof ---
    mon = k["mon"]
    if mon:
        mx = mon / 2
        mz = E + (hx - mx) * tan          # where the main roof meets the monitor wall
        my0, my1 = -hy + bay * 0.5, hy - bay * 0.5
        slab(b, "roof", -hx - ro, E - ro * tan, -mx, mz, my0, my1)
        slab(b, "roof", hx + ro, E - ro * tan, mx, mz, my0, my1)
        for ya, yb in ((-hy - oh, my0), (my1, hy + oh)):      # full roof past the monitor's ends
            slab(b, "roof", -hx - ro, E - ro * tan, 0, ridge + 0.02, ya, yb)
            slab(b, "roof", hx + ro, E - ro * tan, 0, ridge + 0.02, ya, yb)
        mh = 2.0 if o.kind == "furnace" else 2.4
        for s in (-1, 1):                 # louvred monitor sides: dark slot behind sloped boards
            x0, x1 = sorted((s * (mx - 0.02), s * (mx - 0.15)))
            b.box("window_dark", x0, x1, my0 + 0.02, my1 - 0.02, mz - 0.4, mz + mh)
            n = int((my1 - my0) / 0.6)
            for j in range(4):
                zz = mz + 0.25 + j * (mh - 0.3) / 4
                x0, x1 = sorted((s * (mx - 0.03), s * (mx + 0.12)))
                b.box("timber", x0, x1, my0, my1, zz, zz + 0.12)
            for j in range(int((my1 - my0) / bay) + 1):
                yy = my0 + j * (my1 - my0) / int((my1 - my0) / bay)
                x0, x1 = sorted((s * (mx - 0.05), s * (mx + 0.16)))
                b.box("timber", x0, x1, yy - 0.12, yy + 0.12, mz - 0.4, mz + mh)
        mtop = mz + mh
        mr = mtop + (mx + 0.4) * tan
        slab(b, "roof", -mx - 0.45, mtop - 0.05 * tan, 0, mr, my0 - 0.4, my1 + 0.4)
        slab(b, "roof", mx + 0.45, mtop - 0.05 * tan, 0, mr, my0 - 0.4, my1 + 0.4)
        for ey, out in ((my0, -1), (my1, 1)):
            y0, y1 = sorted((ey, ey - out * 0.15))
            b.box("timber", -mx, mx, y0, y1, mz - 0.4, mtop)
            gable(b, "timber", y0, y1, mx, mtop, mr - 0.03)
    else:
        slab(b, "roof", -hx - ro, E - ro * tan, 0, ridge + 0.02, -hy - oh, hy + oh)
        slab(b, "roof", hx + ro, E - ro * tan, 0, ridge + 0.02, -hy - oh, hy + oh)
        b.box("iron", -0.25, 0.25, -hy - oh, hy + oh, ridge, ridge + 0.32)        # ridge cap
    # fascia boards along the eaves
    for s in (-1, 1):
        x0, x1 = sorted((s * (hx + oh), s * (hx + oh - 0.06)))
        b.box("timber", x0, x1, -hy - oh, hy + oh, E - oh * tan - 0.25, E - oh * tan + 0.1)

    # --- furnace extras: tapping shed on +X, the furnace downtakes through the roof ---
    if k["lean"]:
        lw, lo, lh = k["lean"], 5.0, 7.4
        slab(b, "rust_iron", hx + lw + 0.4, lo - 0.4 * (lh - lo) / lw, hx, lh, -hy, hy)
        b.box("timber", hx + lw + 0.3, hx + lw + 0.38, -hy, hy, lo - 0.4 * (lh - lo) / lw - 0.25, lo - 0.4 * (lh - lo) / lw + 0.1)
        for i in range(nb + 1):
            y = -hy + i * bay
            y0, y1 = max(-hy + 0.06, y - 0.18), min(hy - 0.06, y + 0.18)       # behind the end screens
            b.box("timber", hx + lw - 0.35, hx + lw, y0, y1, -sink, lo)
            b.box("timber", hx, hx + lw, y0, y1, lo - 0.45, lo - 0.1)                      # tie beam
        def zr(x_): return lh - (lh - lo) * (x_ - hx) / lw                                 # the shed roof's underside
        # the slag line's doorway (2 ft track 3.5 m out from the wall), in the -Y end screen (north-west on the map: the
        # line runs out to the slag bank that way; its bumper is inside the +Y end, author 2026-12-13)
        dx_a, dx_b, dh = hx + 2.2, hx + 4.8, 3.6
        for ey in (-hy, hy):                                                               # iron end screens
            y0, y1 = sorted((ey, ey + (0.05 if ey < 0 else -0.05)))
            if ey > 0:
                b.prism("rust_iron", [(hx, -sink), (hx + lw, -sink), (hx + lw, lo), (hx, lh)], (0, y0, 0), (0, y1, 0))
                continue
            for poly in ([(hx, -sink), (dx_a, -sink), (dx_a, zr(dx_a)), (hx, lh)],
                         [(dx_b, -sink), (hx + lw, -sink), (hx + lw, lo), (dx_b, zr(dx_b))],
                         [(dx_a, dh), (dx_b, dh), (dx_b, zr(dx_b)), (dx_a, zr(dx_a))]):
                b.prism("rust_iron", poly, (0, y0, 0), (0, y1, 0))
            b.box("timber", dx_a - 0.15, dx_a, y0 - 0.05, y1 + 0.05, -0.3, dh)          # door frame
            b.box("timber", dx_b, dx_b + 0.15, y0 - 0.05, y1 + 0.05, -0.3, dh)
            b.box("timber", dx_a - 0.15, dx_b + 0.15, y0 - 0.05, y1 + 0.05, dh, dh + 0.15)
        # dark interior of the shed's back: the furnaces' tapping floor
        b.box("window_dark", hx + 0.01, hx + 0.05, -hy + 0.5, hy - 0.5, 0.0, 3.4)
        b.box("soot", hx - 0.02, hx + 0.02, -hy + 0.3, hy - 0.3, 3.4, lh - 0.2)
    if k["stubs"]:
        n = k["stubs"]
        x = -hx * 0.45
        z0 = E + (hx - abs(x)) * tan - 0.5
        for i in range(n):
            y = -hy + (i + 0.5) * L / n
            b.cylinder("iron", x, y, z0, ridge + 3.5, 0.75, seg=14)
            b.cylinder("iron", x, y, ridge + 3.5, ridge + 3.8, 0.95, seg=14)
            b.cylinder("soot", x, y, ridge + 3.79, ridge + 3.81, 0.7, seg=14)
    if k.get("stacks"):
        for y in (-hy * 0.5, hy * 0.5):
            b.cylinder("iron", 0, y, ridge - 1.0, 28.0, 0.8, seg=16)
            b.cylinder("iron", 0, y, 27.4, 28.0, 0.95, seg=16)
            b.cylinder("soot", 0, y, 27.99, 28.01, 0.75, seg=16)
            b.cylinder("iron", 0, y, ridge - 0.3, ridge + 0.4, 1.3, seg=16)     # roof flashing collar
    return b.finish(f"smelter_{o.kind}")


def kit_disc(b, mat, c, r, seg=16, th=0.08):
    """A louvred round gable vent: a thin disc facing Y."""
    bm = b.bm(mat)
    from mathutils import Vector
    f = [bm.verts.new(Vector((c[0] + r * math.cos(a), c[1] - th / 2, c[2] + r * math.sin(a))))
         for a in (2 * math.pi * i / seg for i in range(seg))]
    k = [bm.verts.new(Vector((v.co.x, c[1] + th / 2, v.co.z))) for v in f]
    bm.faces.new(f)
    bm.faces.new(list(reversed(k)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new([f[i], k[i], k[j], f[j]])


def main():
    o = args()
    kit.reset_scene()
    objs = build(o)
    k = KINDS[o.kind]
    print(f"WORKS kind={o.kind} L={k['L']} W={k['W']} eave={k['E']}")
    if o.fbx:
        os.makedirs(os.path.dirname(os.path.abspath(o.fbx)), exist_ok=True)
        kit.export_fbx(o.fbx, objs)
    if o.render:
        d = max(k["L"], k["W"]) * 1.25
        az = {"downhill": 55, "uphill": -125, "end": 160}[o.view]
        kit.preview(o.render, target=(0, 0, k["E"] * 0.5), dist=d, azimuth=az, elevation=20)


main()
