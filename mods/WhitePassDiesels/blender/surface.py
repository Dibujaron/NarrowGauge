"""Surface detail for the shovelnose body, as textures in its paint-map UVs.

Like paintmap.py, everything is a rule on the 3D position (metres, Blender
axes: X right, Y forward, Z up) of each texel, so it follows the geometry:

- a height field (panel seams, rivets, access-door outlines, roof seams),
  turned into a tangent-space normal map;
- grime (darker low down and round the trucks, streaks under the louvres
  and the roof edge, soot round the stack, faint blotches), a multiplier in
  the albedo under the paint colours (photo of 93, 2020s, for the look);
- wear: grimy paint is duller, which goes into the mask's smoothness.

Pure numpy, no bpy: shovelnose.py rasterizes the fields and saves images.
"""
import numpy as np


# --------------------------------------------------------------------------
# rasterize position and normal into UV space

def fields(tris_uv, tris_co, tris_no, size, pad=8):
    """Per-texel 3D position P (size, size, 3), normal N and a coverage mask.
    Islands are padded outward so filtering and finite differences near
    their edges read sensible values. Row 0 is v = 0."""
    P = np.zeros((size, size, 3), np.float32)
    N = np.zeros((size, size, 3), np.float32)
    have = np.zeros((size, size), bool)
    for uv, co, no in zip(tris_uv, tris_co, tris_no):
        p = uv * size
        x0, y0 = np.floor(p.min(0)).astype(int)
        x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        r = (ys[inside] - 0.5).astype(int)
        c = (xs[inside] - 0.5).astype(int)
        W = np.stack([w0[inside], w1[inside], w2[inside]], -1)
        P[r, c] = W @ co
        N[r, c] = no
        have[r, c] = True
    covered = have.copy()
    for _ in range(pad):
        empty = ~have
        if not empty.any():
            break
        P0, N0, h0 = P.copy(), N.copy(), have.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(h0, (dy, dx), (0, 1))
            fill = empty & sh & ~have
            if fill.any():
                P[fill] = np.roll(P0, (dy, dx), (0, 1))[fill]
                N[fill] = np.roll(N0, (dy, dx), (0, 1))[fill]
                have[fill] = True
    return P, N, covered


# --------------------------------------------------------------------------
# small helpers

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def noise3(x, y, z, scale, seed=0):
    """Value noise in 0..1, smooth, period ~1/scale metres."""
    x, y, z = x * scale, y * scale, z * scale
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                out = out + w * _hash(ix + dx, iy + dy, iz + dz, seed)
    return out


def fbm(x, y, z, scale, octaves=4, seed=0):
    out, amp, tot = 0.0, 1.0, 0.0
    for k in range(octaves):
        out = out + amp * noise3(x, y, z, scale * 2 ** k, seed + k)
        tot += amp
        amp *= 0.5
    return out / tot


def groove(d, width):
    """Profile of a seam: 1 on the line, falling off over `width` (metres)."""
    return np.exp(-(d / width) ** 2)


# --------------------------------------------------------------------------
# the rules

def height(P, N, g):
    """Height in metres (negative = into the sheet), and a 0..1 map of the seam
    and outline lines (dirt collects in them: grime() darkens them). Features
    are at least two texels wide at 4096 (~6 mm a texel), or they vanish."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax = np.abs(x)
    h = np.zeros(x.shape, np.float32)
    lines = np.zeros(x.shape, np.float32)
    side = (np.abs(N[..., 0]) > 0.85) & (ax > g["hw"] - 0.03)
    body_side = side & (z > g["sill_top"] + 0.01) & (z < g["roof"] - 0.40)

    # vertical panel seams on the straight sides (photos of 93, 99)
    seam = np.zeros_like(h)
    for ys in g["seams_y"]:
        seam = np.maximum(seam, groove(y - ys, 0.007))
    h -= 0.0025 * seam * body_side
    lines = np.maximum(lines, seam * body_side)

    # lap seam where the side sheet meets the roof roll-over
    lap = groove(z - g["roof_seam_z"], 0.007) * side
    h -= 0.002 * lap
    lines = np.maximum(lines, 0.7 * lap)

    # access doors and hatches: outlined panels (y0, y1, z0, z1)
    for y0, y1, z0, z1 in g["panels"]:
        inside_y, inside_z = (y > y0) & (y < y1), (z > z0) & (z < z1)
        edge = np.minimum(np.minimum(np.abs(y - y0), np.abs(y - y1)) + (~inside_z) * 9,
                          np.minimum(np.abs(z - z0), np.abs(z - z1)) + (~inside_y) * 9)
        outline = groove(edge, 0.007) * body_side
        h -= 0.0025 * outline
        lines = np.maximum(lines, outline)
        # a latch at the panel's front edge
        h += 0.004 * np.sqrt(np.clip(1 - (np.hypot(y - (y1 - 0.06), z - (z0 + z1) / 2) / 0.022) ** 2, 0, 1)) * body_side

    # rivet rows: along the face of the sill ledge, and up the vertical seams
    def rivets(s, t, pitch, r, mask):
        d = np.hypot((s + pitch / 2) % pitch - pitch / 2, t)
        return 0.0065 * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * mask

    ledge = side & (ax > g["hw"] + 0.02) & (z > g["sill_top"] - 0.05) & (z < g["sill_top"])
    h += rivets(y, z - (g["sill_top"] - 0.028), 0.10, 0.016, ledge)
    for ys in g["seams_y"]:
        h += rivets(z, y - ys - 0.028, 0.15, 0.015, body_side)

    # roof: transverse seams with rivets every 1.6 m between the cab and the radiators
    roof = (N[..., 2] > 0.6) & (z > g["roof"] - 0.25)
    for yr in g["roof_seams_y"]:
        rs = groove(y - yr, 0.008) * roof
        h -= 0.0025 * rs
        lines = np.maximum(lines, rs)
        h += rivets(x, y - yr - 0.035, 0.12, 0.015, roof)
    return h, lines


def grime(P, N, g, lines, weathered=True):
    """Albedo multiplier (RGB, ~0.5..1.02) and cleanliness 0..1 (for gloss).
    weathered=False is a fresh paint job: only a hint in the seams and the
    faintest unevenness, so the seams and rivets read but nothing is dirty."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    nz = N[..., 2]
    if not weathered:
        dirt = 0.10 * lines + 0.04 * (fbm(x, y, z, 1.3, 3, seed=3) - 0.5)
        dirt = np.clip(dirt, 0.0, 0.3).astype(np.float32)
        rgb = np.stack([1 - 0.55 * dirt, 1 - 0.6 * dirt, 1 - 0.68 * dirt], -1)
        return np.clip(rgb, 0, 1.02), np.ones_like(dirt)
    dirt = np.full(x.shape, 0.06, np.float32)       # nothing in service is clean
    dirt += 0.35 * lines

    # road dirt thrown up from the trucks, heaviest at the sill
    dirt += 0.42 * (1 - smoothstep(g["sill_top"] - 0.1, 2.0, z))
    for ty in g["trucks_y"]:
        dirt += 0.12 * np.exp(-((y - ty) / 1.8) ** 2) * (1 - smoothstep(1.0, 2.2, z))

    # rain streaks running down the sides from the roof edge and under each louvre
    side = np.abs(N[..., 0]) > 0.6
    streak_cols = fbm(np.zeros_like(x), y * 1.0, np.abs(x) * 0 + 0.0, 9.0, 3, seed=11)
    streak = smoothstep(0.55, 0.85, streak_cols)
    fall = smoothstep(g["sill_top"], g["roof"] - 0.4, z)
    dirt += 0.18 * streak * fall * side
    for y0, y1, ztop in g["louvres"]:
        under = (y > y0 - 0.02) & (y < y1 + 0.02) & (z < ztop) & (z > ztop - 1.1)
        rust = smoothstep(0.35, 0.8, fbm(np.zeros_like(x), y, z * 0.15, 14.0, 3, seed=5))
        dirt += 0.32 * rust * under * side * (1 - (ztop - z) / 1.1)

    # soot from the stack on the roof behind it
    sy, sz = g["stack"]
    soot = np.exp(-(((y - sy) / 1.6) ** 2) - (x / 0.9) ** 2) * (z > g["roof"] - 0.35)
    dirt += 0.45 * soot * np.clip(nz, 0, 1)

    # faint blotchy unevenness everywhere
    dirt += 0.18 * (fbm(x, y, z, 1.3, 4, seed=3) - 0.5)
    dirt = np.clip(dirt * g.get("dirt", 1.0), 0.0, 0.8)     # per-loco strength (geom "dirt")

    # dirt is a warm grey-brown: darkens, and pulls toward rust
    rgb = np.stack([1 - 0.55 * dirt, 1 - 0.62 * dirt, 1 - 0.72 * dirt], -1)
    clean = 1 - np.clip(dirt / 0.5, 0, 1)
    return np.clip(rgb, 0, 1.02), clean


# --------------------------------------------------------------------------
# height to tangent-space normal

def normal_map(h, P, covered, strength=1.0):
    """Tangent-space normals (u = texture x, v = texture y, as MikkTSpace
    lines its tangents up with the UVs). Slopes are height per metre, using
    each texel's real size from P; differences across island edges are dropped."""
    def slope(axis):
        hp, hm = np.roll(h, -1, axis), np.roll(h, 1, axis)
        dp = np.linalg.norm(np.roll(P, -1, axis) - np.roll(P, 1, axis), axis=-1)
        ok = (dp > 1e-6) & (dp < 0.08)
        s = np.where(ok, (hp - hm) / np.maximum(dp, 1e-6), 0.0)
        return s * strength
    su, sv = slope(1), slope(0)
    n = np.stack([-su, -sv, np.ones_like(su)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    out = n * 0.5 + 0.5
    out[~covered & (np.abs(su) + np.abs(sv) == 0)] = (0.5, 0.5, 1.0)
    return out
