"""Building parts shared by the larger structures (Ewing works, the Wellington transfer docks): walls with openings,
brick piers and arched heads, multi-pane industrial windows, doors, signs with real lettering, roofs, stacks, tanks,
bents, cranes and yard clutter. All in a kit.Builder, in Blender metres (Z up).

Walls are given in their own frame: `plane` 'x' is a wall running along Y at x = coord, 'y' one running along X at
y = coord; `outward` (+1 or -1) is the side that is outside. Positions along the wall are `a`, heights `z`, and `n`
is measured outward from the wall's outer face (the body is n -t..0).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def put(b, mat, plane, coord, outward, a0, a1, n0, n1, z0, z1):
    c0, c1 = coord + outward * n0, coord + outward * n1
    c0, c1 = min(c0, c1), max(c0, c1)
    a0, a1 = min(a0, a1), max(a0, a1)
    if plane == "x":
        b.box(mat, c0, c1, a0, a1, z0, z1)
    else:
        b.box(mat, a0, a1, c0, c1, z0, z1)


def wpt(plane, coord, outward, a, n, z):
    """A point on a wall's frame, as world (x, y, z)."""
    c = coord + outward * n
    return (c, a, z) if plane == "x" else (a, c, z)


def solid_intervals(lo, hi, holes):
    out, z = [], lo
    for a, b in sorted(holes):
        if a > z:
            out.append((z, min(a, hi)))
        z = max(z, b)
    if z < hi:
        out.append((z, hi))
    return out


def wall(b, mat, plane, coord, outward, a0, a1, z0, z1, openings=(), t=0.3):
    """The wall's body with rectangular holes: openings are (a_lo, a_hi, z_lo, z_hi)."""
    cuts = sorted({a0, a1} | {max(a0, min(a1, o[0])) for o in openings} | {max(a0, min(a1, o[1])) for o in openings})
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        holes = [(o[2], o[3]) for o in openings if o[0] < mid < o[1]]
        for zl, zh in solid_intervals(z0, z1, holes):
            put(b, mat, plane, coord, outward, s0, s1, -t, 0, zl, zh)
        # reveals: the opening's jambs are the neighbouring wall pieces' faces, already there


def gable_wall(b, mat, plane, coord, outward, a0, a1, z_eave, rise, t=0.3):
    """The triangle of a gable end above the eave line (the wall below is `wall`)."""
    ca, hw = (a0 + a1) / 2, (a1 - a0) / 2
    p0 = Vector(wpt(plane, coord, outward, ca, -t, z_eave))
    p1 = Vector(wpt(plane, coord, outward, ca, 0.0, z_eave))
    b.prism(mat, [(-hw, 0.0), (hw, 0.0), (0.0, rise)], tuple(p0), tuple(p1))


def segment_quad(b, mat, plane, coord, outward, pts, n0, n1):
    """A flat quad (four (a, z) points, convex) given thickness n0..n1 off the wall."""
    bm = b.bm(mat)
    lo = [bm.verts.new(wpt(plane, coord, outward, a, n0, z)) for a, z in pts]
    hi = [bm.verts.new(wpt(plane, coord, outward, a, n1, z)) for a, z in pts]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])


def arch_ring(b, mat, plane, coord, outward, ca, z_spring, w, rise, band=0.34, n1=0.05, seg=9):
    """A segmental brick arch over an opening of width w centred at ca, springing at z_spring: a ring of voussoirs
    standing n1 proud of the wall, with a keystone."""
    r = (w * w / 4 + rise * rise) / (2 * rise)
    zc = z_spring + rise - r
    phi = math.asin(min(1.0, (w / 2) / r))
    for i in range(seg):
        t0, t1 = -phi + 2 * phi * i / seg, -phi + 2 * phi * (i + 1) / seg
        pts = [(ca + r * math.sin(t0), zc + r * math.cos(t0)), (ca + r * math.sin(t1), zc + r * math.cos(t1)),
               (ca + (r + band) * math.sin(t1), zc + (r + band) * math.cos(t1)), (ca + (r + band) * math.sin(t0), zc + (r + band) * math.cos(t0))]
        segment_quad(b, mat, plane, coord, outward, pts, 0.0, n1 if i != seg // 2 else n1 + 0.04)


def sash_window(b, plane, coord, outward, lo, hi, zl, zh, t=0.3, cols=3, rows=4, frame="sash", glass="window_dark",
                sill="stone", sill_out=0.1, muntin=0.035):
    """Glazing set back in an opening: a dark glass panel, a frame and a muntin grid, and a sill."""
    g0, g1 = -t * 0.55, -t * 0.5
    put(b, glass, plane, coord, outward, lo, hi, g0 - 0.02, g0, zl, zh)
    fw = 0.07
    put(b, frame, plane, coord, outward, lo, lo + fw, g0, g1 + 0.03, zl, zh)
    put(b, frame, plane, coord, outward, hi - fw, hi, g0, g1 + 0.03, zl, zh)
    put(b, frame, plane, coord, outward, lo, hi, g0, g1 + 0.03, zl, zl + fw)
    put(b, frame, plane, coord, outward, lo, hi, g0, g1 + 0.03, zh - fw, zh)
    for i in range(1, cols):
        a = lo + (hi - lo) * i / cols
        put(b, frame, plane, coord, outward, a - muntin / 2, a + muntin / 2, g0, g1, zl, zh)
    for j in range(1, rows):
        z = zl + (zh - zl) * j / rows
        put(b, frame, plane, coord, outward, lo, hi, g0, g1, z - muntin / 2, z + muntin / 2)
    if sill:
        put(b, sill, plane, coord, outward, lo - 0.12, hi + 0.12, -t * 0.5, sill_out, zl - 0.09, zl + 0.012)   # proud of the opening's edge


def board_door(b, plane, coord, outward, lo, hi, zl, zh, mat="door", trim="trim", t=0.3, recess=0.12, braces=True):
    """A closed plank door (or pair) set in an opening, with a Z brace and a casing."""
    n0 = -recess
    put(b, mat, plane, coord, outward, lo, hi, n0 - 0.05, n0, zl, zh)
    if braces:
        for z in (zl + 0.3, (zl + zh) / 2, zh - 0.3):
            put(b, mat, plane, coord, outward, lo + 0.08, hi - 0.08, n0, n0 + 0.04, z - 0.08, z + 0.08)
    put(b, trim, plane, coord, outward, lo - 0.1, lo, 0, 0.04, zl, zh + 0.1)
    put(b, trim, plane, coord, outward, hi, hi + 0.1, 0, 0.04, zl, zh + 0.1)
    put(b, trim, plane, coord, outward, lo - 0.1, hi + 0.1, 0, 0.04, zh, zh + 0.12)


def open_leaf(b, plane, coord, outward, hinge_a, toward, w, zl, zh, mat="door"):
    """A hinged door leaf swung open flat against the wall's outer face, from its hinge at hinge_a, lying toward
    `toward` (+1/-1 along the wall)."""
    a0, a1 = hinge_a, hinge_a + toward * w
    put(b, mat, plane, coord, outward, a0, a1, 0.05, 0.12, zl, zh)
    for z in (zl + 0.35, (zl + zh) / 2, zh - 0.35):
        put(b, mat, plane, coord, outward, a0, a1, 0.12, 0.16, z - 0.09, z + 0.09)
    put(b, "iron", plane, coord, outward, a0 - 0.05 * toward, a0 + 0.05 * toward, 0.0, 0.14, zl + 0.4, zl + 0.6)
    put(b, "iron", plane, coord, outward, a0 - 0.05 * toward, a0 + 0.05 * toward, 0.0, 0.14, zh - 0.6, zh - 0.4)


def piers(b, mat, plane, coord, outward, positions, z0, z1, w=0.6, n1=0.14, cap="stone"):
    """Brick piers (pilasters) standing proud of the wall, with a stone cap at the top."""
    for a in positions:
        put(b, mat, plane, coord, outward, a - w / 2, a + w / 2, 0.0, n1, z0, z1)
        if cap:
            put(b, cap, plane, coord, outward, a - w / 2 - 0.05, a + w / 2 + 0.05, 0.0, n1 + 0.05, z1 - 0.18, z1)


def corbel(b, mat, plane, coord, outward, a0, a1, z, courses=3, step=0.07, h=0.09):
    """A corbelled brick cornice: courses stepping out under the eave."""
    for i in range(courses):
        put(b, mat, plane, coord, outward, a0 - i * step, a1 + i * step, 0.0, step * (i + 1), z + i * h, z + (i + 1) * h)


def roof_slabs(b, mat, hw, z_eave, z_ridge, t, p0, p1):
    """The two slopes of a gable roof as slabs, t thick (vertically), from p0 to p1 along the ridge: tops at z_eave
    (hw out from the ridge) and z_ridge over p0/p1. Not one solid wedge: its end caps hid the gable walls behind a
    triangle of roofing (2026-12-21)."""
    for s in (-1, 1):
        b.prism(mat, [(0.0, z_ridge - t), (s * hw, z_eave - t), (s * hw, z_eave), (0.0, z_ridge)][::s], p0, p1)


def gable_infill(b, mat, w, hw, z_eave, z_ridge, t, p0, p1):
    """The wall under roof_slabs (same hw, z_eave, z_ridge, t), w out from the ridge, from p0's level up to the slabs."""
    zw = z_eave - t + (z_ridge - z_eave) * (hw - w) / hw
    b.prism(mat, [(-w, min(0.0, zw)), (w, min(0.0, zw)), (w, zw + 1e-4), (0.0, z_ridge - t), (-w, zw + 1e-4)], p0, p1)


def roof_gable(b, x0, x1, y0, y1, z, rise, oh=0.5, mat="roof", fascia="trim", t=0.07, gable=None):
    """A gable roof over x0..x1 (ridge along Y) from eave height z, rising `rise`, with eave overhang oh. Fascia boards
    along the eaves and barge boards on the gables. `gable`: also board up both gable ends with this material (else the
    caller builds them).

    The fascia boards stand outside the roof slab's edge, not inside it: inside, their outer faces lay in the slab's
    edge faces and their tops a centimetre under its top, and the big Wellington transfer house's eaves flickered
    (author, 2026-12-20, playthrough 1: "z-fighting on roof of general interchange shed")."""
    cx = (x0 + x1) / 2
    hw = (x1 - x0) / 2 + oh
    drop = rise * oh / ((x1 - x0) / 2)
    roof_slabs(b, mat, hw, -drop + t, rise + t, t, (cx, y0 - oh, z), (cx, y1 + oh, z))
    if gable:
        for ya, yb in ((y0, y0 + 0.12), (y1 - 0.12, y1)):
            b.prism(gable, [(-(x1 - x0) / 2, 0.0), ((x1 - x0) / 2, 0.0), (0.0, rise)], (cx, ya, z), (cx, yb, z))
    if fascia:
        for s in (-1, 1):
            xa = cx + s * hw
            b.box(fascia, min(xa, xa + s * 0.04), max(xa, xa + s * 0.04), y0 - oh, y1 + oh, z - drop - 0.22, z - drop + t)
        for y in (y0 - oh - 0.03, y1 + oh + 0.03):          # barge boards just outside the gable ends, as the fascia
            for s in (-1, 1):
                b.prism(fascia, [(-0.03, -0.22), (0.03, -0.22), (0.03, t + 0.01), (-0.03, t + 0.01)],
                        (cx + s * hw, y, z - drop), (cx, y, z + rise + 0.02))


def roof_shed(b, x_hi, x_lo, y0, y1, z_hi, z_lo, oh=0.4, mat="roof", t=0.07):
    """A shed (lean-to) roof falling from z_hi at x_hi to z_lo at x_lo."""
    dx = x_lo - x_hi
    s = (z_lo - z_hi) / dx
    xa, xb = x_hi - 0.0 * (1 if dx > 0 else -1), x_lo + oh * (1 if dx > 0 else -1)
    za, zb = z_hi, z_hi + s * (xb - x_hi)
    bm = b.bm(mat)
    pts = []
    for y in (y0 - oh, y1 + oh):
        for (x, z) in ((xa, za), (xb, zb)):
            pts.append((x, y, z))
    lo = [bm.verts.new(p) for p in pts]
    hi = [bm.verts.new((p[0], p[1], p[2] + t)) for p in pts]
    q = [0, 1, 3, 2]
    bm.faces.new([lo[i] for i in reversed(q)])
    bm.faces.new([hi[i] for i in q])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[q[i]], lo[q[j]], hi[q[j]], hi[q[i]]])


def frustum(b, mat, x, y, z0, z1, r0, r1, seg=16, cap=True):
    bm = b.bm(mat)
    bot = [bm.verts.new((x + r0 * math.cos(2 * math.pi * i / seg), y + r0 * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
    top = [bm.verts.new((x + r1 * math.cos(2 * math.pi * i / seg), y + r1 * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
    bm.faces.new(list(reversed(bot)))
    if cap:
        bm.faces.new(top)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new([bot[i], bot[j], top[j], top[i]])


def cone(b, mat, x, y, z0, z1, r, seg=16):
    bm = b.bm(mat)
    ring = [bm.verts.new((x + r * math.cos(2 * math.pi * i / seg), y + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
    tip = bm.verts.new((x, y, z1))
    bm.faces.new(list(reversed(ring)))
    for i in range(seg):
        bm.faces.new([ring[i], ring[(i + 1) % seg], tip])


def brick_stack(b, x, y, base_z, h, r0=1.2, r1=0.8, plinth=3.2, plinth_h=4.0):
    """A round brick boiler stack on a square plinth, corbelled cap, soot at the top."""
    b.box("brick", x - plinth / 2, x + plinth / 2, y - plinth / 2, y + plinth / 2, base_z - 1.5, base_z + plinth_h)
    b.box("stone", x - plinth / 2 - 0.08, x + plinth / 2 + 0.08, y - plinth / 2 - 0.08, y + plinth / 2 + 0.08, base_z + plinth_h - 0.25, base_z + plinth_h + 0.015)
    z0 = base_z + plinth_h
    zs = base_z + h - 2.0
    frustum(b, "stack_brick", x, y, z0, zs, r0, r1 + 0.04)
    frustum(b, "soot", x, y, zs, base_z + h - 0.5, r1 + 0.04, r1)
    frustum(b, "soot", x, y, base_z + h - 0.5, base_z + h, r1 + 0.25, r1 + 0.25, cap=False)
    frustum(b, "soot", x, y, base_z + h - 0.02, base_z + h + 0.02, r1 + 0.25, r1 - 0.15)


def iron_stack(b, x, y, z0, h, r=0.3, guys=0):
    b.cylinder("iron", x, y, z0, z0 + h, r, seg=10)
    b.cylinder("iron", x, y, z0 + h - 0.1, z0 + h, r + 0.12, seg=10)
    if guys:
        for k in range(guys):
            t = 2 * math.pi * (k + 0.5) / guys
            b.prism("iron", [(-0.012, -0.012), (0.012, -0.012), (0.012, 0.012), (-0.012, 0.012)],
                    (x, y, z0 + h * 0.8), (x + math.cos(t) * h * 0.45, y + math.sin(t) * h * 0.45, z0 - 0.3))


def strut(b, mat, a, c, s=0.1):
    b.prism(mat, [(-s, -s), (s, -s), (s, s), (-s, s)], a, c)


def water_tank(b, x, y, z0, legs_h=7.0, r=3.0, h=4.2):
    """A wooden water tank on a braced timber tower, iron hoops, conical roof and a spout."""
    lx = r * 0.72
    zt = z0 + legs_h
    for sx in (-1, 1):
        for sy in (-1, 1):
            strut(b, "timber", (x + sx * lx * 1.15, y + sy * lx * 1.15, z0 - 0.8), (x + sx * lx, y + sy * lx, zt), 0.16)
    for zz in (z0 + legs_h * 0.33, z0 + legs_h * 0.7):
        for s in (-1, 1):
            b.box("timber", x - lx - 0.2, x + lx + 0.2, y + s * lx - 0.08, y + s * lx + 0.08, zz - 0.1, zz + 0.1)
            b.box("timber", x + s * lx - 0.08, x + s * lx + 0.08, y - lx - 0.2, y + lx + 0.2, zz - 0.1, zz + 0.1)
    for s in (-1, 1):
        strut(b, "timber", (x - lx, y + s * lx, z0 + 0.3), (x + lx, y + s * lx, zt - 0.3), 0.06)
        strut(b, "timber", (x + s * lx, y - lx, z0 + 0.3), (x + s * lx, y + lx, zt - 0.3), 0.06)
    b.box("timber", x - lx - 0.4, x + lx + 0.4, y - lx - 0.4, y + lx + 0.4, zt, zt + 0.35)
    frustum(b, "siding", x, y, zt + 0.35, zt + 0.35 + h, r, r * 0.97, seg=20)
    for k in range(5):
        z = zt + 0.6 + k * (h - 0.5) / 4
        frustum(b, "iron", x, y, z, z + 0.06, r * 0.985 + 0.03, r * 0.985 + 0.03, seg=20, cap=False)
    cone(b, "roof", x, y, zt + 0.35 + h, zt + 0.35 + h + 1.4, r + 0.25, seg=20)
    b.cylinder("rust_iron", x + r * 0.6, y, z0 - 0.5, zt + 0.4, 0.15, seg=8)   # the supply pipe


def wheelset(b, x, y, z_rail, gauge, r=0.75, axis="x"):
    """A pair of wheels on an axle, standing on the ground (z_rail is the bottom of the tread). gauge in metres;
    axis 'x' means the axle runs along X."""
    half = gauge / 2 + 0.07
    zc = z_rail + r
    if axis == "x":
        b.prism("iron", [(-0.08 * math.cos(t), 0.08 * math.sin(t)) for t in (2 * math.pi * i / 8 for i in range(8))],
                (x - half - 0.15, y, zc), (x + half + 0.15, y, zc))
        for s in (-1, 1):
            b.prism("iron", [(r * math.cos(t), r * math.sin(t)) for t in (2 * math.pi * i / 14 for i in range(14))],
                    (x + s * half - 0.07, y, zc), (x + s * half + 0.07, y, zc))
    else:
        b.prism("iron", [(-0.08 * math.cos(t), 0.08 * math.sin(t)) for t in (2 * math.pi * i / 8 for i in range(8))],
                (x, y - half - 0.15, zc), (x, y + half + 0.15, zc))
        for s in (-1, 1):
            b.prism("iron", [(r * math.cos(t), r * math.sin(t)) for t in (2 * math.pi * i / 14 for i in range(14))],
                    (x, y + s * half - 0.07, zc), (x, y + s * half + 0.07, zc))


def boiler(b, x, y, z0, length=6.5, r=0.75, axis="y"):
    """A locomotive boiler shell on timber cribbing: barrel, firebox, smokebox ring."""
    zc = z0 + 0.6 + r
    seg = 16
    prof = [(r * math.cos(t), r * math.sin(t)) for t in (2 * math.pi * i / seg for i in range(seg))]
    if axis == "y":
        b.prism("pot_iron", prof, (x, y - length / 2, zc), (x, y + length / 2, zc))
        b.box("pot_iron", x - r * 0.95, x + r * 0.95, y + length / 2, y + length / 2 + 1.8, zc - r * 1.6, zc + r * 1.05)
        for yy in (y - length / 3, y + length / 4):
            b.box("timber", x - 1.0, x + 1.0, yy - 0.25, yy + 0.25, z0, z0 + 0.3)
            b.box("timber", x - 0.8, x + 0.8, yy - 0.25, yy + 0.25, z0 + 0.3, zc - r * 0.6)
        b.prism("iron", [(-(r + 0.03) * math.cos(t), (r + 0.03) * math.sin(t)) for t in (2 * math.pi * i / seg for i in range(seg))],
                (x, y - length / 2 - 0.05, zc), (x, y - length / 2 + 0.15, zc))
    else:
        b.prism("pot_iron", prof, (x - length / 2, y, zc), (x + length / 2, y, zc))
        b.box("pot_iron", x + length / 2, x + length / 2 + 1.8, y - r * 0.95, y + r * 0.95, zc - r * 1.6, zc + r * 1.05)
        for xx in (x - length / 3, x + length / 4):
            b.box("timber", xx - 0.25, xx + 0.25, y - 1.0, y + 1.0, z0, z0 + 0.3)
            b.box("timber", xx - 0.25, xx + 0.25, y - 0.8, y + 0.8, z0 + 0.3, zc - r * 0.6)


def hand_truck(b, x, y, z, ang=0.0):
    c, s = math.cos(ang), math.sin(ang)
    def p(u, v, w): return (x + u * c - v * s, y + u * s + v * c, z + w)
    for side in (-0.22, 0.22):
        strut(b, "timber", p(side, 0.0, 0.25), p(side, -0.45, 1.25), 0.025)
    b.prism("iron", [(0.12 * math.cos(t), 0.12 * math.sin(t)) for t in (2 * math.pi * i / 8 for i in range(8))],
            p(-0.3, 0.05, 0.12), p(0.3, 0.05, 0.12))
    b.box("iron", x - 0.25, x + 0.25, y - 0.05, y + 0.12, z, z + 0.04)


def crate(b, rng, x, y, z, big=False):
    w = rng.uniform(0.7, 1.6) if big else rng.uniform(0.5, 1.1)
    d = rng.uniform(0.6, 1.2) if big else rng.uniform(0.5, 0.9)
    h = rng.uniform(0.6, 1.2) if big else rng.uniform(0.4, 0.8)
    b.box("crate", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h)
    for e in (-1, 1):   # battens across the ends
        xa, xb = sorted((x + e * (w / 2 + 0.012), x + e * (w / 2 - 0.05)))
        b.box("timber", xa, xb, y - d / 2 - 0.02, y + d / 2 + 0.02, z + 0.05, z + h - 0.05)
    return h


def barrels(b, x, y, z, n=3, along="x"):
    for i in range(n):
        xx, yy = (x + i * 0.64, y) if along == "x" else (x, y + i * 0.64)
        b.cylinder("barrel", xx, yy, z, z + 0.88, 0.29, seg=10)
        for zz in (z + 0.18, z + 0.66):
            b.cylinder("iron", xx, yy, zz, zz + 0.04, 0.3, seg=10)


def sacks(b, x, y, z, n=4, along="x"):
    for i in range(n):
        xx, yy = (x + i * 0.52, y) if along == "x" else (x, y + i * 0.52)
        prof = [(-0.3, 0.0), (0.3, 0.0), (0.33, 0.14), (0.27, 0.3), (-0.27, 0.3), (-0.33, 0.14)]
        if along == "x":
            b.prism("burlap", prof, (xx, yy - 0.3, z), (xx, yy + 0.3, z))
        else:
            b.prism("burlap", prof, (xx - 0.3, yy, z), (xx + 0.3, yy, z))


def lamp(b, x, y, z, h=4.5, arm=0.8, toward=(1, 0)):
    """A yard lamp: timber post, iron arm and a lantern."""
    b.box("timber", x - 0.09, x + 0.09, y - 0.09, y + 0.09, z - 0.6, z + h)
    ax, ay = x + toward[0] * arm, y + toward[1] * arm
    strut(b, "iron", (x, y, z + h - 0.2), (ax, ay, z + h - 0.2), 0.025)
    b.box("iron", ax - 0.14, ax + 0.14, ay - 0.14, ay + 0.14, z + h - 0.75, z + h - 0.3)
    b.box("glass", ax - 0.11, ax + 0.11, ay - 0.11, ay + 0.11, z + h - 0.72, z + h - 0.33)
    cone(b, "iron", ax, ay, z + h - 0.3, z + h - 0.05, 0.2, seg=8)


def ladder(b, mat, x, y, z0, z1, along="x", w=0.45, rung=0.3):
    for s in (-1, 1):
        if along == "x":
            b.box(mat, x + s * w / 2 - 0.03, x + s * w / 2 + 0.03, y - 0.03, y + 0.03, z0, z1)
        else:
            b.box(mat, x - 0.03, x + 0.03, y + s * w / 2 - 0.03, y + s * w / 2 + 0.03, z0, z1)
    z = z0 + rung
    while z < z1 - 0.1:
        if along == "x":
            b.box(mat, x - w / 2, x + w / 2, y - 0.015, y + 0.015, z - 0.015, z + 0.015)
        else:
            b.box(mat, x - 0.015, x + 0.015, y - w / 2, y + w / 2, z - 0.015, z + 0.015)
        z += rung


def text_mesh(b, mat, text, origin, along, up, size, depth=0.03, align="CENTER"):
    """Real lettering: Blender's built-in font, extruded `depth`, laid in the plane of `along` (reading direction)
    and `up`, its front facing along along x up. origin is the baseline's centre (align CENTER) or its start (LEFT)."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = text
    cu.size = size
    cu.extrude = depth / 2
    cu.align_x = align
    cu.fill_mode = "BOTH"
    cu.resolution_u = 2
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    A, U, N = Vector(origin), Vector(along).normalized(), Vector(up).normalized()
    F = U.cross(N)          # the text's local +Z (its front) goes to along x up
    M = Matrix(((U.x, N.x, F.x), (U.y, N.y, F.y), (U.z, N.z, F.z)))
    bm = b.bm(mat)
    vs = [bm.verts.new(A + M @ (v.co + Vector((0, 0, depth / 2)))) for v in me.vertices]
    for p in me.polygons:
        try:
            bm.faces.new([vs[i] for i in p.vertices])
        except ValueError:
            pass
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


def sign_board(b, text, origin, along, up, length, height, size=None, board="trim", letters="sash", depth=0.06):
    """A painted sign board centred at origin (its back face on the wall), cream letters on oxide red. along/up as
    text_mesh; the board stands out of the wall along along x up."""
    A, U, N = Vector(origin), Vector(along).normalized(), Vector(up).normalized()
    F = U.cross(N)
    c = [A + U * (su * length / 2) + N * (sv * height / 2) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm = b.bm(board)
    lo = [bm.verts.new(p) for p in c]
    hi = [bm.verts.new(p + F * depth) for p in c]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    # a moulded border
    for sv in (-1, 1):
        p0 = A + N * (sv * (height / 2 - 0.06)) + F * depth
        strut(b, letters, tuple(p0 - U * (length / 2 - 0.06)), tuple(p0 + U * (length / 2 - 0.06)), 0.025)
    size = size or height * 0.55
    text_mesh(b, letters, text, tuple(A + F * depth - N * (size * 0.36)), along, up, size, depth=0.025)


def bent(b, x0, x1, y, z0, z1, mat="timber", s=0.14, brace=True, cap=True):
    """A two-post timber bent across X at y, with a cap and sway braces."""
    for x in (x0, x1):
        b.box(mat, x - s, x + s, y - s, y + s, z0, z1)
    if cap:
        b.box(mat, x0 - 0.3, x1 + 0.3, y - s - 0.02, y + s + 0.02, z1, z1 + 0.3)
    if brace:
        strut(b, mat, (x0, y, z0 + 0.4), (x1, y, z1 - 0.3), 0.06)
        strut(b, mat, (x1, y, z0 + 0.4), (x0, y, z1 - 0.3), 0.06)


def bridge_crane(b, x0, x1, y, z_rail, span_beam=0.9, hook_z=None):
    """An overhead travelling crane: twin plate girders across X at y riding runway rails at z_rail, end trucks,
    a trolley with its hoist and a hook block."""
    for dy in (-0.9, 0.9):
        b.box("iron", x0, x1, y + dy - 0.2, y + dy + 0.2, z_rail + 0.35, z_rail + 0.35 + span_beam)
    for x in (x0, x1 - 0.6):
        b.box("iron", x, x + 0.6, y - 1.6, y + 1.6, z_rail, z_rail + 0.7)
    tx = (x0 + x1) / 2 - 2.0
    b.box("iron", tx - 1.1, tx + 1.1, y - 1.3, y + 1.3, z_rail + 0.35 + span_beam, z_rail + span_beam + 1.3)
    b.cylinder("pot_iron", tx, y, z_rail + 0.4, z_rail + span_beam + 1.25, 0.35, seg=10)
    hz = hook_z if hook_z is not None else z_rail - 3.0
    for dx in (-0.12, 0.12):
        b.box("iron", tx + dx - 0.015, tx + dx + 0.015, y - 0.015, y + 0.015, hz + 0.6, z_rail + 0.35)
    b.box("pot_iron", tx - 0.25, tx + 0.25, y - 0.12, y + 0.12, hz + 0.2, hz + 0.75)
    strut(b, "iron", (tx, y, hz + 0.2), (tx + 0.18, y, hz - 0.15), 0.04)


def runway(b, x, y0, y1, z_rail, brackets_y, side):
    """A crane runway girder along Y at x, on brackets from the wall piers (side: +1/-1, the wall's side)."""
    b.box("iron", x - 0.25, x + 0.25, y0, y1, z_rail - 0.8, z_rail)
    b.box("iron", x - 0.05, x + 0.05, y0, y1, z_rail, z_rail + 0.1)
    for y in brackets_y:
        strut(b, "iron", (x + side * 0.6, y, z_rail - 2.4), (x, y, z_rail - 0.8), 0.1)
