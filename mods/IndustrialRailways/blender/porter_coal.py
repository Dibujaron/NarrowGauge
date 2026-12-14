"""Coal loads for both engines: the 0-4-2's bunker and the 0-4-0's bin in the cab.

A load is a thin, lumpy surface (a heightfield heaped in the middle, with a short skirt at its
edges) and loose lumps scattered over it (jittered octahedra). It is the moving part "coalload":
the game's LoadAnimation sets the "Coal" clip to the fill fraction (0 empty, 1 full), and the
clip lowers the whole surface by up to COAL_DROP of its space. The walls of the bunker or bin
hide its sides, so only the top shows; empty, a thin layer is left on the floor. Coal is
flat-shaded (geom.smooth), so every facet catches the light.

Built in body coordinates (as porter.py: X across, Y forward, Z up; drawn high by DROP), about
the body origin, so the part's pivot is the body origin lowered by DROP.
"""
import math
import random

LUMP_STEP = 0.045                 # one loose lump per this-sized cell
JITTER = 0.01
SKIRT = 0.04


def _heap(u, v):
    """0 at the edges, 1 in the middle; flat-topped like coal against walls."""
    return (math.sin(math.pi * u) ** 0.6) * (math.sin(math.pi * v) ** 0.6)


def coal_load(m, x0, x1, y0, y1, z_edge, z_peak, seed=1, res=0.045, mat="coal"):
    """A heaped coal surface over x0..x1, y0..y1, z_edge at the walls rising to about z_peak."""
    rnd = random.Random(seed)
    nx = max(4, round((x1 - x0) / res))
    ny = max(4, round((y1 - y0) / res))
    # random bumps: a lump field at two sizes
    bumps = []
    area = (x1 - x0) * (y1 - y0)
    for size, amp, per_m2 in ((0.09, 0.03, 40), (0.04, 0.016, 220), (0.022, 0.008, 500)):
        for _ in range(max(3, int(area * per_m2))):
            bumps.append((rnd.uniform(x0, x1), rnd.uniform(y0, y1), size * rnd.uniform(0.7, 1.3),
                          amp * rnd.uniform(-0.6, 1.0)))

    def height(x, y):
        u, v = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        h = z_edge + (z_peak - z_edge) * _heap(u, v)
        edge = min(u, 1 - u, v, 1 - v) * 4
        k = min(1.0, edge + 0.3)                    # lumps flatten a little against the walls
        for bx, by, s, a in bumps:
            d2 = ((x - bx) ** 2 + (y - by) ** 2) / (s * s)
            if d2 < 6:
                h += k * a * math.exp(-d2)
        return h

    grid = [[(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    # each vertex jittered a little up or down, so the surface breaks into facets
    pts = [[(x, y, height(x, y) + rnd.uniform(-1, 1) * JITTER) for x, y in row] for row in grid]
    polys = []
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]
            # split each quad on alternating diagonals so the facets don't line up
            if (i + j) % 2:
                polys += [(a, b, c), (a, c, d)]
            else:
                polys += [(a, b, d), (b, c, d)]
    # skirt: down from the edge all round, facing out
    ring = ([pts[0][i] for i in range(nx + 1)] + [pts[j][nx] for j in range(1, ny + 1)]
            + [pts[ny][i] for i in range(nx - 1, -1, -1)] + [pts[j][0] for j in range(ny - 1, 0, -1)])
    for p, q in zip(ring, ring[1:] + ring[:1]):
        polys.append((q, p, (p[0], p[1], p[2] - SKIRT), (q[0], q[1], q[2] - SKIRT)))
    m.faces(mat, polys)
    # loose lumps lying on the surface
    # loose lumps carpeting the whole surface: one per cell of a jittered grid, a few big ones
    for j in range(round((y1 - y0) / LUMP_STEP)):
        for i in range(round((x1 - x0) / LUMP_STEP)):
            x = min(max(x0 + (i + rnd.uniform(0.1, 0.9)) * LUMP_STEP, x0 + 0.025), x1 - 0.025)
            y = min(max(y0 + (j + rnd.uniform(0.1, 0.9)) * LUMP_STEP, y0 + 0.025), y1 - 0.025)
            size = rnd.uniform(0.022, 0.04) * (1.7 if rnd.random() < 0.08 else 1.0)
            lump(m, mat, (x, y, height(x, y)), size, rnd)


def lump(m, mat, base, size, rnd):
    """A jittered octahedron, its lower part sunk into the heap."""
    sx, sy, sz = (size * rnd.uniform(0.7, 1.3) for _ in range(3))
    sz *= 0.65
    yaw, tilt = rnd.uniform(0, 2 * math.pi), rnd.uniform(-0.5, 0.5)
    cy, syw, ct, st = math.cos(yaw), math.sin(yaw), math.cos(tilt), math.sin(tilt)

    def p(dx, dy, dz):
        dx, dy, dz = (dx * rnd.uniform(0.75, 1.2), dy * rnd.uniform(0.75, 1.2), dz * rnd.uniform(0.75, 1.2))
        dy, dz = dy * ct - dz * st, dy * st + dz * ct
        dx, dy = dx * cy - dy * syw, dx * syw + dy * cy
        return (base[0] + dx, base[1] + dy, base[2] + dz + sz * 0.15)

    v = [p(sx, 0, 0), p(0, sy, 0), p(-sx, 0, 0), p(0, -sy, 0), p(0, 0, sz), p(0, 0, -sz)]
    top, bot = v[4], v[5]
    polys = []
    for k in range(4):
        a, b = v[k], v[(k + 1) % 4]
        polys += [(a, b, top), (b, a, bot)]
    m.faces(mat, polys)
