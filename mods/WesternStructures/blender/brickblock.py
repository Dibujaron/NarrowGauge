"""Brick commercial blocks for the U&W's main streets, and the ward tabernacle (2026-12-28; same footprints as the
Terrah city structures they replaced, but every block is centred on its origin).

Run: blender -b --factory-startup --python brickblock.py -- --storeys 2 --brick red --door corner [--render out.png] [--fbx out.fbx]

A 1900s-1910s party-wall block, 6.8 m of frontage and 13.6 m deep: iron and glass storefront with a transom, segmental
arched windows upstairs, a corbelled cornice and a parapet, a flat tarred roof falling to the back.
--brick red|buff|brown|white (painted), --door centre|side|corner|cornerleft (the corner toward -Z). A corner block has a cut-off corner entrance under an
iron column and windows along its +Z side.
--tabernacle: the red-brick meetinghouse, a buttressed nave with arched windows and a square tower, front toward +X.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F  # noqa: E402
import kit  # noqa: E402
import parts as P  # noqa: E402

BRICK = {"red": ("brick", "ff_green", "stone"), "buff": ("brick_buff", "trim", "stone"), "brown": ("stack_brick", "sash", "stone"),
         "white": ("brick_white", "ff_green", "sash")}
X0, X1, W, T, Z0 = -6.65, 6.65, 3.38, 0.3, 0.2


def arched(b, plane, c, out, a, zl, zh, w, brick, sill, t=T):
    """A sash window under a segmental arch, in an opening the wall already has."""
    P.sash_window(b, plane, c, out, a - w / 2, a + w / 2, zl, zh, t=t, cols=2, rows=2, sill=sill)
    P.arch_ring(b, brick, plane, c, out, a, zh - 0.02, w, 0.16, band=0.22, n1=0.05, seg=5)
    P.segment_quad(b, brick, plane, c, out, [(a - w / 2, zh), (a + w / 2, zh), (a + w * 0.28, zh + 0.12), (a - w * 0.28, zh + 0.12)], 0.0, 0.02)


def block(b, storeys, colour, door):
    brick, trim, stone = BRICK[colour]
    sf = 3.45                                             # storefront head
    roof = 3.85 if storeys == 1 else 6.95
    top = roof + 0.75
    corner = door == "corner"
    up = [(-2.1, 1.0), (0.0, 1.0), (2.1, 1.0)] if storeys == 2 else []
    uz = (4.45, 6.0)
    # front wall over the storefront
    ops = [(-W + 0.35, W - 0.35 if not corner else W, F.SB, sf)] + [(a - w / 2, a + w / 2, *uz) for a, w in up]
    P.wall(b, brick, "x", X1, 1, -W, W, F.SB, top, ops, t=T)
    for a, w in up:
        arched(b, "x", X1, 1, a, *uz, w, brick, stone)
    # storefront: bulkhead, plate glass, transom; the doorway where it was asked for
    y0, y1 = -W + 0.35, W - 0.35
    if corner:
        y1 = W - 1.45
    d = {"centre": (-0.6, 0.6), "side": (y1 - 1.35, y1 - 0.15), "corner": None}[door]
    g = X1 - 0.16
    b.box("window_dark", g - 0.02, g, y0, y1, Z0 + 0.6, sf - 0.1)
    for a, c in ([(y0, d[0]), (d[1], y1)] if d else [(y0, y1)]):
        if c - a < 0.2:
            continue
        b.box(trim, g - 0.05, X1 - 0.04, a, c, F.SB, Z0 + 0.6)
        n = max(1, round((c - a) / 1.5))
        for i in range(n + 1):
            y = min(max(a + (c - a) * i / n, a + 0.04), c - 0.04)
            b.box(trim, g, X1 - 0.05, y - 0.04, y + 0.04, Z0 + 0.6, sf - 0.1)
    if d:
        b.box(trim, g - 0.05, X1 - 0.05, d[0], d[0] + 0.1, Z0, 2.65)
        b.box(trim, g - 0.05, X1 - 0.05, d[1] - 0.1, d[1], Z0, 2.65)
        b.box("door", g, g + 0.05, d[0] + 0.1, d[1] - 0.1, Z0, Z0 + 0.95)
        b.box("door", g, g + 0.05, d[0] + 0.1, d[1] - 0.1, 2.3, 2.6)
        for y in (d[0] + 0.16, d[1] - 0.16):
            b.box("door", g, g + 0.05, y - 0.06, y + 0.06, Z0 + 0.95, 2.3)
        b.box("stone", X1 - 0.2, X1 + 0.3, d[0], d[1], F.SB, Z0)
    b.box(trim, g, X1 - 0.03, y0, y1, 2.65, 2.77)                          # transom bar
    b.box(trim, g - 0.05, X1 + 0.12, -W + 0.05, W - 0.05, sf - 0.12, sf + 0.16)   # the storefront's cornice
    b.box(trim, X1, X1 + 0.05, -W + 0.05, W - 0.05, sf + 0.16, sf + 0.3)
    # side walls (blind: party walls) or, on a corner, windows and the cut-off corner
    P.wall(b, brick, "y", -W, -1, X0 + T, X1 - T, F.SB, top - 0.35, (), t=T)
    side = []
    if corner:
        side = [(X1 - 1.45, X1 - T, F.SB, sf), (0.6, 3.6, 0.8, sf - 0.3)]
        sw = [(-4.9, 1.05), (-2.5, 1.05)]
        lows = [(a - w / 2, a + w / 2, 1.2, 2.9) for a, w in sw]
        ups = [(a, 1.0) for a in (-5.0, -2.6, -0.2, 2.2, 4.6)] if storeys == 2 else []
        P.wall(b, brick, "y", W, 1, X0 + T, X1 - T, F.SB, top, side + lows + [(a - w / 2, a + w / 2, *uz) for a, w in ups], t=T)
        for a, w in sw:
            arched(b, "y", W, 1, a, 1.2, 2.9, w, brick, stone)
        for a, w in ups:
            arched(b, "y", W, 1, a, *uz, w, brick, stone)
        P.put(b, "window_dark", "y", W, 1, 0.6, 3.6, -0.16, -0.14, 0.8, sf - 0.3)          # the side display window
        for a in (0.64, 2.1, 3.56):
            P.put(b, trim, "y", W, 1, a - 0.04, a + 0.04, -0.14, -0.04, 0.8, sf - 0.3)
        P.put(b, stone, "y", W, 1, 0.45, 3.75, -0.1, 0.08, 0.7, 0.812)
        # the entrance across the corner: door, transom, the iron column at the point, a step
        ax, ay, bx, by = X1 - 0.12, W - 1.45, X1 - 1.45, W - 0.12
        for u0, u1, mat, z0, z1 in ((0.0, 1.0, "window_dark", Z0, sf - 0.1), (0.16, 0.84, "door", Z0, Z0 + 0.95), (0.16, 0.26, "door", Z0, 2.55),
                                    (0.74, 0.84, "door", Z0, 2.55), (0.16, 0.84, "door", 2.4, 2.65), (0.0, 0.08, trim, F.SB, sf), (0.92, 1.0, trim, F.SB, sf)):
            k = 0.02 if mat == "window_dark" else 0.05
            p, q = [(ax + (bx - ax) * u, ay + (by - ay) * u) for u in (u0, u1)]
            bm = b.bm(mat)
            ring = [(p[0] - k, p[1] - k), (q[0] - k, q[1] - k), (q[0] + k, q[1] + k), (p[0] + k, p[1] + k)]
            lo, hi = [bm.verts.new((*r, z0)) for r in ring], [bm.verts.new((*r, z1)) for r in ring]
            bm.faces.new(list(reversed(lo)))
            bm.faces.new(hi)
            for i in range(4):
                bm.faces.new([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]])
        b.box("stone", X1 - 1.5, X1 + 0.05, W - 1.5, W + 0.05, F.SB, Z0 - 0.02)
        b.cylinder("iron", X1 - 0.16, W - 0.16, Z0 - 0.02, sf, 0.09, seg=10)
        b.box("iron", X1 - 0.32, X1 - 0.02, W - 0.32, W - 0.02, sf - 0.16, sf - 0.121)
        b.box("siding", X1 - 1.5, X1 - T, W - 1.5, W - T, sf - 0.05, sf)                       # its soffit
        P.put(b, trim, "y", W, 1, X1 - 1.55, X1, 0.0, 0.12, sf - 0.12, sf + 0.16)
    else:
        P.wall(b, brick, "y", W, 1, X0 + T, X1 - T, F.SB, top - 0.35, (), t=T)
    # back wall
    back = [(-2.6, -1.5, Z0, 2.4), (0.6, 1.7, 1.2, 2.6)] + ([(-2.1, -1.1, 4.5, 5.9), (1.1, 2.1, 4.5, 5.9)] if storeys == 2 else [])
    P.wall(b, brick, "x", X0, -1, -W, W, F.SB, roof + 0.2, back, t=T)
    P.board_door(b, "x", X0, -1, *back[0], trim=trim, t=T)
    for lo, hi, zl, zh in back[1:]:
        P.sash_window(b, "x", X0, -1, lo, hi, zl, zh, t=T, cols=2, rows=2, sill=stone)
    b.box("soot", X0 + 0.02, X1 - T, -W + T, W - T, roof - 0.1, roof)                          # the tarred roof
    # copings, cornice, piers
    for s in (-1, 1):
        zc = top if corner and s > 0 else top - 0.35
        y = s * W
        b.box(stone, X0, X1 - T, min(y - s * T, y + s * 0.03), max(y - s * T, y + s * 0.03), zc, zc + 0.08)
        P.put(b, brick, "x", X1, 1, s * W - s * 0.4, s * W, 0.0, 0.08, sf + 0.3 if corner and s > 0 else F.SB, top - 0.5)
    P.corbel(b, brick, "x", X1, 1, -W + 0.2, W - 0.2, top - 0.5, courses=3, step=0.06, h=0.1)
    b.box(stone, X1 - T, X1 + 0.24, -W, W + (0.24 if corner else 0.0), top - 0.02, top + 0.1)
    if corner:
        P.corbel(b, brick, "y", W, 1, X0 + 0.2, X1 - 0.2, top - 0.5, courses=3, step=0.06, h=0.1)
        b.box(stone, X0, X1 - T, W + 0.03, W + 0.24, top - 0.02, top + 0.079)
    if storeys == 2:
        P.put(b, stone, "x", X1, 1, -W + 0.4, W - 0.4, 0.0, 0.06, 4.1, 4.25)                    # belt course
    else:
        P.put(b, stone, "x", X1, 1, -W + 0.6, W - 0.6, 0.0, 0.03, top - 0.72, top - 0.56)
    F.chimney(b, X0 + 1.4, -W + 0.6, roof - 0.05, top + 0.5, w=0.55, mat=brick)


def tabernacle(b):
    """The stake's red-brick meetinghouse: nave x -13.4..4.6, tower at the front corner of the street end."""
    br, st, t = "brick", "stone", 0.35
    x0, x1, y, e, rise = -13.3, 4.6, 4.6, 5.6, 4.3
    bays = [x0 + 1.9 + i * 3.52 for i in range(5)]
    wz = (1.6, 4.3)
    for s in (-1, 1):
        P.wall(b, br, "y", s * y, s, x0 + t, x1 - t, F.SB, e, [(a - 0.65, a + 0.65, *wz) for a in bays], t=t)
        for a in bays:
            P.sash_window(b, "y", s * y, s, a - 0.65, a + 0.65, *wz, t=t, cols=2, rows=5, sill=st)
            P.arch_ring(b, br, "y", s * y, s, a, wz[1] - 0.02, 1.3, 0.35, band=0.3, n1=0.06, seg=7)
            P.segment_quad(b, "window_dark", "y", s * y, s, [(a - 0.64, wz[1]), (a + 0.64, wz[1]), (a + 0.32, wz[1] + 0.27), (a - 0.32, wz[1] + 0.27)], 0.0, 0.015)
        P.piers(b, br, "y", s * y, s, [x0 + 0.3] + [(p + q) / 2 for p, q in zip(bays, bays[1:])] + [x1 - 0.3], F.SB, e - 0.5, w=0.55, n1=0.3)
        P.put(b, st, "y", s * y, s, x0, x1, 0.0, 0.07, 0.85, 1.0)
    for c, out in ((x0, -1), (x1, 1)):
        front = [(-0.9 + 1.0, 1.9, 0.6, 3.2)] if out > 0 else [(-0.5, 0.5, 0.6, 2.8)]
        big = [(-3.4, -1.0, 1.6, 4.4)] if out > 0 else [(-3.0, -1.8, *wz), (1.8, 3.0, *wz)]
        P.wall(b, br, "x", c, out, -y, y, F.SB, e, front + big, t=t)
        P.gable_wall(b, br, "x", c, out, -y, y, e, rise, t=t)
        for lo, hi, zl, zh in front:
            P.board_door(b, "x", c, out, lo, hi, zl, zh, t=t, trim="sash")
        for lo, hi, zl, zh in big:
            P.sash_window(b, "x", c, out, lo, hi, zl, zh, t=t, cols=4 if hi - lo > 2 else 2, rows=5, sill=st)
            P.arch_ring(b, br, "x", c, out, (lo + hi) / 2, zh - 0.02, hi - lo, 0.45 if hi - lo > 2 else 0.3, band=0.3, n1=0.06, seg=7)
        P.put(b, "window_dark", "x", c, out, -0.55, 0.55, 0.0, 0.02, e + 1.2, e + 2.3)                # an attic light
        for a in (-0.65, 0.55):
            P.put(b, st, "x", c, out, a, a + 0.1, 0.0, 0.06, e + 1.1, e + 2.4)
        for z in (e + 1.1, e + 2.3):
            P.put(b, st, "x", c, out, -0.65, 0.65, 0.0, 0.07, z, z + 0.1)
    F.gable(b, x0 + 0.05, x1 - 0.05, -y, y, e, rise, "x", "shingle", "sash", None, oh=0.35)
    # the tower, on the +Z half of the front
    tx, ty, r = 5.0, 2.9, 1.95
    zt = 11.2
    F.shell(b, tx - r, tx + r, ty - r, ty + r, zt, br, st, {"x+": [("p", ty - 0.95, ty + 0.95, 0.6, 3.4), ("w", ty - 0.55, ty + 0.55, 5.0, 7.4, 2, 4)],
                                                            "y+": [("w", tx - 0.55, tx + 0.55, 5.0, 7.4, 2, 4)]}, t=t, corners=False)
    P.arch_ring(b, br, "x", tx + r, 1, ty, 3.44, 1.9, 0.5, band=0.34, n1=0.08, seg=9)
    for side in ("x+", "y+", "y-", "x-"):
        plane, out = F.SIDES[side]
        c, m = {"x+": (tx + r, ty), "x-": (tx - r, ty), "y+": (ty + r, tx), "y-": (ty - r, tx)}[side]
        zf = F.SB if side in ("x+", "y+") else 8.0
        P.piers(b, br, plane, c, out, [m - r + 0.25, m + r - 0.25], zf, zt - 0.4, w=0.5, n1=0.12, cap=None)
        P.corbel(b, br, plane, c, out, m - r + 0.1, m + r - 0.1, zt - 0.4, courses=3, step=0.08, h=0.12)
        for a in (m - 0.6, m + 0.6):                                                              # belfry louvres
            P.put(b, "wainscot", plane, c, out, a - 0.4, a + 0.4, 0.0, 0.03, 8.5, 10.2)
            for i in range(7):
                P.put(b, "sash", plane, c, out, a - 0.4, a + 0.4, 0.03, 0.08, 8.55 + i * 0.24, 8.65 + i * 0.24)
            P.put(b, st, plane, c, out, a - 0.5, a + 0.5, 0.0, 0.12, 8.36, 8.5)
            P.arch_ring(b, br, plane, c, out, a, 10.18, 0.8, 0.2, band=0.2, n1=0.05, seg=5)
    b.box(st, tx - r - 0.3, tx + r + 0.3, ty - r - 0.3, ty + r + 0.3, zt, zt + 0.22)
    F.pyramid(b, "shingle", tx, ty, zt + 0.22, 17.4, r + 0.2)
    b.cylinder("iron", tx, ty, 17.2, 18.2, 0.04, seg=6)
    for i in range(4):
        b.box(st, tx + r, 8.25 - i * 0.3, ty - 1.4 - i * 0.012, ty + 1.4 + i * 0.012, F.SB, 0.15 + i * 0.15)
        b.box(st, x1, x1 + 1.3 - i * 0.3, -0.1 - i * 0.012, ty - r - 0.13, F.SB, 0.15 + i * 0.15)
    F.chimney(b, x0 + 1.2, 1.8, e + 2.0, e + rise + 1.0, w=0.7)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--storeys", type=int, default=1, choices=[1, 2])
    p.add_argument("--brick", default="red", choices=list(BRICK))
    p.add_argument("--door", default="centre", choices=["centre", "side", "corner", "cornerleft"])
    p.add_argument("--tabernacle", action="store_true")
    o = F.arguments(p)
    kit.reset_scene()
    b = kit.Builder()
    if o.tabernacle:
        tabernacle(b)
        F.run("tabernacle", b, o, target=(-2, 0, 6), dist=42)
    else:
        block(b, o.storeys, o.brick, "corner" if o.door == "cornerleft" else o.door)
        if o.door == "cornerleft":                                   # the same block, its corner toward -Z
            q, b = b, kit.Builder()
            F.merge(b, q, lambda x, y, z: (x, -y, z))
        F.run(f"block-{o.storeys}-{o.brick}-{o.door}", b, o, target=(0, 0, 3.4), dist=27)


if __name__ == "__main__":
    main()
