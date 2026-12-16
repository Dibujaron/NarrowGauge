"""What each material's surface looks like: rules on the 3D position of every texel.

Pure numpy (no bpy). texbake.py rasterizes each material's UV atlas into per-texel fields and
calls the material's rule here; the rule returns

  albedo  (n, 3) linear multiplier under the paint colour (the game's _BaseColor, which the
          Customize > Paint colours set). It cannot go above 1, so painted surfaces sit at about
          0.88 clean, leaving headroom for dust to lighten them a little.
  metal   (n,)   metallic (mask R)
  smooth  (n,)   smoothness (mask A; the material's _Smoothness is 1)
  height  (n,)   metres, + out of the surface: fine relief for the normal map (grain, dents,
                 pitting, orange peel). Rounded edges come from the bevel bake, not from here.

Fields (all 1D over the atlas's covered texels; see texbake.Fields):
  P position (m, Blender axes: x right, y forward, z up, rail head at z 0), N normal,
  ao baked ambient occlusion (1 open), edge (0..1, how much the bevel bake bent the normal: an
  edge or a corner), cav (0..1 crevice: edge and dark), seed (0..1 per connected piece),
  axis (unit long axis of the piece: grain and brushing run along it), part (piece's object
  name, e.g. "wheels_f"), ctr (piece's centre), ext (piece's size).
Shapes the rules use (stack, axles) come in g, the geometry dict from texbake.
"""
import numpy as np

# --------------------------------------------------------------------------
# noise

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def noise3(x, y, z, scale, seed=0):
    """Value noise in 0..1, smooth, period about 1/scale metres."""
    x, y, z = x * scale, y * scale, z * scale
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = (x - ix).astype(np.float32), (y - iy).astype(np.float32), (z - iz).astype(np.float32)
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    out = np.zeros(x.shape, np.float32)
    for dx in (0, 1):
        wx = fx if dx else 1 - fx
        for dy in (0, 1):
            wy = wx * (fy if dy else 1 - fy)
            for dz in (0, 1):
                out += wy * (fz if dz else 1 - fz) * _hash(ix + dx, iy + dy, iz + dz, seed)
    return out


def fbm(P, scale, octaves=4, seed=0, gain=0.5):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    out, amp, tot = np.zeros(len(x), np.float32), 1.0, 0.0
    for k in range(octaves):
        out += amp * noise3(x, y, z, scale * 2 ** k, seed + 17 * k)
        tot += amp
        amp *= gain
    return out / tot


def ridged(P, scale, octaves=3, seed=0):
    """Sharp-crested noise (cracks, pitting edges), 0..1, 1 on the crest."""
    return 1 - np.abs(2 * fbm(P, scale, octaves, seed) - 1)


def frame(axis):
    """Two unit vectors square to each row of axis (n, 3)."""
    ref = np.where(np.abs(axis[:, 2:3]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    a = np.cross(axis, ref)
    a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
    b = np.cross(axis, a)
    return a, b


def grain_axis(F):
    """The grain direction on each texel's face: of the two piece axes lying in the face, the one
    the piece is longer along (a side board's grain runs along it, a rail's along the rail)."""
    N, ext = F["N"], F["ext"]
    k = np.abs(N).argmax(1)
    e = ext.copy()
    e[np.arange(len(k)), k] = -1.0
    ax = np.zeros_like(ext)
    ax[np.arange(len(k)), e.argmax(1)] = 1.0
    return ax


def along(F, P=None, axis=None, face=False):
    """Coordinates of P in each piece's own frame: (s along the long axis, a, b across), measured
    from the piece's centre, so every board or bar has its own pattern. face: a lies across the
    texel's face and b along its normal (depth into the board)."""
    P = F["P"] if P is None else P
    d = P - F["ctr"]
    ax = F["axis"] if axis is None else axis
    if face:
        a = np.cross(ax, F["N"])
        a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
        b = np.cross(a, ax)
    else:
        a, b = frame(ax)
    return (d * ax).sum(1), (d * a).sum(1), (d * b).sum(1)


def tint(rgb, w):
    """Blend toward rgb (3,) by weight w (n,), as a multiplier."""
    return (1 - w)[:, None] + w[:, None] * np.asarray(rgb, np.float32)[None, :]


# --------------------------------------------------------------------------
# shared weathering

def dust(F, g, amount=1.0):
    """Dust and ash settled on surfaces that face up, patchy, heaviest in sheltered corners."""
    nz = F["N"][:, 2]
    up = smoothstep(0.25, 0.85, nz)
    patch = smoothstep(0.35, 0.75, fbm(F["P"], 3.0, 4, seed=21))
    shelter = 0.5 + 0.5 * (1 - F["ao"])
    return np.clip(amount * up * (0.35 + 0.65 * patch) * shelter, 0, 1)


def low_grime(F, g, top=1.2, amount=1.0):
    """Road dirt, ash and oil mist: heaviest near the rail, fading by `top` metres."""
    z = F["P"][:, 2]
    streak = fbm(F["P"] * np.array([1, 1, 0.15], np.float32), 6.0, 3, seed=33)
    return np.clip(amount * (1 - smoothstep(0.15, top, z)) * (0.55 + 0.6 * streak), 0, 1)


def soot(F, g):
    """Cinders and smoke from the stack: on top surfaces round and behind it, and the stack itself."""
    P = F["P"]
    sy, sz = g["stack_y"], g["stack_top"]
    d = np.sqrt((P[:, 0] / 0.9) ** 2 + ((P[:, 1] - sy) / 1.7) ** 2)
    near = np.exp(-d ** 2) * smoothstep(1.4, 2.3, P[:, 2])
    lip = np.exp(-((P[:, 2] - sz) / 0.25) ** 2) * np.exp(-((P[:, 0] ** 2 + (P[:, 1] - sy) ** 2) / 0.09))
    return np.clip(near * (0.3 + 0.7 * np.clip(F["N"][:, 2], 0, 1)) + lip, 0, 1)


def rain_streaks(F, amount=1.0):
    """Vertical runs down the sides (water, ash slurry): long in z, thin across."""
    P, N = F["P"], F["N"]
    side = smoothstep(0.5, 0.9, 1 - np.abs(N[:, 2]))
    k = fbm(P * np.array([1, 1, 0.08], np.float32), 14.0, 3, seed=41)
    return np.clip(amount * side * smoothstep(0.55, 0.85, k), 0, 1)


def edge_wear(F, amount=1.0):
    """Paint worn off proud edges and corners (not crevices), broken up by noise."""
    n = fbm(F["P"], 40.0, 3, seed=51)
    convex = F["edge"] * smoothstep(0.55, 0.85, F["ao"])
    return np.clip(amount * smoothstep(0.25, 0.75, convex * (0.6 + 0.9 * n)), 0, 1)


def orange_peel(F, amp=0.00004):
    return amp * (fbm(F["P"], 300.0, 2, seed=61) - 0.5)


# --------------------------------------------------------------------------
# materials

def paint(F, g, gloss=0.55, dirt=1.0, low_top=1.2, sheet=True):
    """Black-painted iron and steel (boiler, tank, frames, steel cab)."""
    P = F["P"]
    du = dust(F, g, 1.25 * dirt)
    lo = low_grime(F, g, low_top, dirt)
    so = soot(F, g)
    st = rain_streaks(F, 0.6 * dirt)
    wear = edge_wear(F, 0.8 * dirt)
    cav = F["cav"]
    mottle = fbm(P, 2.2, 4, seed=7) - 0.5
    shade = 0.88 + 0.06 * mottle - 0.20 * lo - 0.25 * cav - 0.10 * st
    alb = np.clip(shade, 0.35, 1.0)[:, None] * np.ones((1, 3), np.float32)
    # dust is pale and warm: on black it can only lighten up to the 1.0 ceiling
    alb = alb * (1 - du[:, None]) + du[:, None] * np.array([[1.0, 0.95, 0.86]], np.float32)
    alb = alb * tint([0.82, 0.84, 0.86], so * 0.6)
    alb = alb * tint([0.92, 0.80, 0.68], wear * 0.6)                 # worn edges: browned iron
    sm = gloss * (1 - 0.75 * du) * (1 - 0.45 * lo) * (1 - 0.55 * so) * (1 - 0.3 * st)
    sm = sm + 0.15 * wear * (1 - du)                                 # hands polish the edges
    sm = sm * (0.9 + 0.2 * fbm(P, 9.0, 2, seed=8))
    h = orange_peel(F)
    if sheet:
        # sheet iron is never quite flat: soft dents between the rivet lines
        h += 0.00022 * (fbm(P, 2.5, 3, seed=9) - 0.5)
    h -= 0.00015 * wear
    return alb, np.zeros(len(P), np.float32), np.clip(sm, 0.05, 0.95), h


def body(F, g):
    """Boiler, saddle tank, frames, cab floor, bunker: one paint, dirtier the lower it is."""
    alb, met, sm, h = paint(F, g, gloss=0.48, dirt=1.15)
    # limescale runs from the tank filler down the tank sides
    P = F["P"]
    near = np.exp(-((P[:, 1] - g["filler_y"]) / 0.18) ** 2) * (P[:, 2] > g["tank_bot"]) * (P[:, 2] < g["tank_top"])
    runs = smoothstep(0.6, 0.9, fbm(P * np.array([1, 1, 0.05], np.float32), 25.0, 2, seed=71))
    lime = np.clip(near * runs * (1 - np.abs(F["N"][:, 2])), 0, 1)
    alb = alb * (1 - lime[:, None]) + lime[:, None] * np.array([[0.98, 0.96, 0.92]], np.float32)
    sm = sm * (1 - 0.5 * lime)
    # frames and running boards below the footplate: oil and grime
    oil = smoothstep(0.55, 0.8, fbm(P, 7.0, 3, seed=73)) * (1 - smoothstep(0.5, 1.0, P[:, 2]))
    alb *= (1 - 0.35 * oil)[:, None]
    sm = np.maximum(sm, 0.75 * oil)
    return alb, met, sm, h


def cabsteel(F, g):
    return paint(F, g, gloss=0.55, dirt=0.8)


def smokebox(F, g):
    """Graphite-and-oil smokebox black: dead matte, heat-blotched, ash caked low on the door."""
    P = F["P"]
    so = soot(F, g)
    blot = fbm(P, 4.0, 4, seed=81)
    lo = low_grime(F, g, 1.3, 1.0)
    burn = smoothstep(0.45, 0.8, fbm(P, 2.0, 3, seed=82))
    alb = np.clip(0.80 + 0.18 * (blot - 0.5) - 0.12 * burn - 0.2 * F["cav"], 0.4, 1)[:, None] * \
        np.array([[1.0, 0.98, 0.95]], np.float32)
    ash = dust(F, g, 1.2) * (1 - smoothstep(1.0, 1.6, P[:, 2]))
    alb = alb * (1 - ash[:, None]) + ash[:, None] * np.array([[0.95, 0.93, 0.9]], np.float32)
    alb *= tint([0.8, 0.8, 0.8], so * 0.4)
    sm = np.clip(0.16 + 0.12 * blot - 0.08 * ash + 0.12 * lo, 0.05, 0.5)
    h = 0.00025 * (fbm(P, 60.0, 3, seed=83) - 0.5) + 0.0005 * (burn - 0.5)
    return alb, np.zeros(len(P), np.float32), sm, h


def wood_grain(F, g, contrast=1.0, ring_freq=95.0, seed=0):
    """Grain along each board: growth rings cut by the board's face (flat-sawn cathedrals where the
    face passes near the pith line, straight lines elsewhere), wavering along the board, plus
    fine pores. Returns (tone, 0..1 darkness, and ridge height)."""
    s, a, b = along(F, axis=grain_axis(F), face=True)
    sd = F["seed"]
    sd2 = np.modf(sd * 13.7)[0]
    # each board is cut from its own log: a pith line roughly along the board, a little behind
    # its face and off to one side, and not quite parallel (where the face cuts the rings at a
    # slant the lines draw out into the cathedral arches of flat-sawn boards)
    off_a = (sd - 0.5) * 0.25 + (sd2 - 0.5) * 0.5 * s + 0.03 * (noise3(s, sd, sd2, 1.2, seed + 9) - 0.5)
    off_b = 0.03 + 0.10 * np.modf(sd * 7.31)[0] + (np.modf(sd * 5.3)[0] - 0.5) * 0.05 * s
    warp = 0.010 * (noise3(s, a, b, 1.8, seed + 3) - 0.5) + 0.002 * (noise3(s, a, b, 12.0, seed + 4) - 0.5)
    r = np.sqrt((a - off_a) ** 2 + (b + off_b) ** 2) + warp
    # rings are not evenly spaced: wet and dry years
    rf = r * ring_freq * (0.8 + 0.4 * np.modf(sd * 3.7)[0])
    rf = rf + 0.8 * (noise3(rf * 0.35, sd * 50.0, sd2 * 50.0, 1.0, seed + 7) - 0.5)
    ring = np.modf(rf)[0]
    late = smoothstep(0.5, 0.85, ring) * (1 - smoothstep(0.9, 1.0, ring))      # latewood band
    pores = smoothstep(0.6, 0.9, noise3(s * 0.05, a, b, 700.0, seed + 5))
    figure = noise3(s, a, b, 1.5, seed + 6)
    tone = contrast * (0.55 * late + 0.15 * pores + 0.15 * (figure - 0.5)) + 0.12 * (sd - 0.5)
    ridge = 0.00012 * late - 0.00008 * pores
    return tone, ridge


def wood(F, g):
    """The varnished wooden cab: each board its own shade, grain, darker in the joints, weathered
    and greyed toward the bottom, worn pale where hands and feet go."""
    P = F["P"]
    tone, ridge = wood_grain(F, g, contrast=0.6)
    lo = low_grime(F, g, 1.6, 0.8)
    st = rain_streaks(F, 0.7)
    shade = np.clip(0.86 - 0.32 * tone - 0.3 * F["cav"] - 0.10 * st, 0.3, 1.0)
    alb = shade[:, None] * tint([0.82, 0.88, 1.0], 0.5 * lo)       # greying: blues up, reds down
    wear = edge_wear(F, 1.0)
    alb = alb * tint([1.12, 1.08, 1.0], wear * 0.5)
    alb = np.clip(alb, 0, 1)
    varnish = 0.62 - 0.35 * lo - 0.25 * st - 0.2 * wear
    sm = np.clip(varnish * (0.9 + 0.2 * fbm(P, 6.0, 2, seed=91)) - 0.12 * tone, 0.08, 0.85)
    h = ridge + 0.00005 * (fbm(P, 200.0, 2, seed=92) - 0.5)
    return alb, np.zeros(len(P), np.float32), sm, h


def trim(F, g):
    alb, met, sm, h = wood(F, g)
    return alb, met, sm, h


def rough_timber(F, g, wet=0.0):
    """Unvarnished, oil-soaked timber (bumper beams, pilots, the mine car): open grain, checks
    (splits) along it, dark grime, splintered worn edges."""
    P = F["P"]
    tone, ridge = wood_grain(F, g, contrast=1.3, ring_freq=22.0, seed=10)
    s, a, b = along(F)
    # checks: thin dark splits along the grain, some long, most short
    chk = noise3(s * 0.08, a, b, 140.0, 101)
    chk = smoothstep(0.86, 0.95, chk) * smoothstep(0.3, 0.6, noise3(s, a, b, 3.0, 102))
    lo = low_grime(F, g, 1.0, 1.0)
    shade = np.clip(0.85 - 0.35 * tone - 0.45 * chk - 0.35 * F["cav"] - 0.22 * lo, 0.2, 1.0)
    grey = smoothstep(0.4, 0.8, fbm(P, 3.0, 3, seed=103)) * 0.5
    alb = shade[:, None] * tint([0.86, 0.9, 1.0], grey)
    wear = edge_wear(F, 1.0)
    alb = np.clip(alb * tint([1.15, 1.1, 1.02], wear * 0.6), 0, 1)
    sm = np.clip(0.18 + 0.4 * lo * smoothstep(0.5, 0.8, fbm(P, 5.0, 2, seed=104)) + wet - 0.1 * chk, 0.05, 0.7)
    h = 2.5 * ridge - 0.0008 * chk + 0.00015 * (fbm(P, 120.0, 2, seed=105) - 0.5) - 0.0003 * wear
    return alb, np.zeros(len(P), np.float32), sm, h


def beam(F, g):
    return rough_timber(F, g)


def pilot(F, g):
    """Pilot: a wood pilot's slats are timber; the iron pilot's bars share the material, painted."""
    iron = F["model_is"]("end-ironpilot").astype(np.float32)
    out_w = rough_timber(F, g)
    out_i = paint(F, g, gloss=0.4, dirt=1.3, low_top=0.8, sheet=False)
    return tuple(w * (1 - iron[:, None] if w.ndim == 2 else 1 - iron) +
                 i * (iron[:, None] if i.ndim == 2 else iron) for w, i in zip(out_w, out_i))


def roof(F, g):
    """Canvas roof, tarred and painted: weave, sags between the carlines, soot from the stack."""
    P = F["P"]
    s, a, b = along(F)
    weave = 0.5 + 0.25 * (np.sin(P[:, 0] * 2 * np.pi / 0.004) + np.sin(P[:, 1] * 2 * np.pi / 0.004))
    blot = fbm(P, 3.0, 4, seed=111)
    so = soot(F, g)
    du = dust(F, g, 0.8)
    alb = np.clip(0.85 + 0.15 * (blot - 0.5) - 0.25 * F["cav"], 0.4, 1)[:, None] * np.ones((1, 3), np.float32)
    alb = alb * (1 - du[:, None]) + du[:, None] * np.array([[1.0, 0.96, 0.9]], np.float32)
    alb *= tint([0.75, 0.75, 0.76], 0.5 * so)
    st = rain_streaks(F, 0.8)
    alb *= (1 - 0.15 * st)[:, None]
    sm = np.clip(0.3 + 0.15 * (blot - 0.5) - 0.2 * du, 0.05, 0.6)
    h = 0.00004 * weave + 0.0008 * (fbm(P, 5.0, 2, seed=112) - 0.5)
    return alb, np.zeros(len(P), np.float32), sm, h


def bright_steel(F, g, base=0.95, rough=0.0):
    """Machined and filed steel (rods, crossheads, motion, pins): brushed along each part, oil
    film shining in streaks, grime in the corners, a bloom of rust low down where it is not rubbed."""
    P = F["P"]
    s, a, b = along(F)
    brush = noise3(s * 0.02, a, b, 1500.0, 121) - 0.5
    oil = smoothstep(0.45, 0.75, fbm(P, 9.0, 3, seed=122))
    rust = smoothstep(0.6, 0.85, fbm(P, 12.0, 3, seed=123)) * (1 - smoothstep(0.3, 1.0, P[:, 2])) * (1 - F["edge"])
    grime = np.clip(F["cav"] + 0.6 * (1 - F["ao"]), 0, 1)
    alb = np.clip(base - 0.06 * brush - 0.45 * grime - 0.12 * oil, 0.25, 1)[:, None] * np.ones((1, 3), np.float32)
    alb = alb * tint([0.55, 0.36, 0.22], 0.7 * rust)
    met = np.clip(1.0 - 0.8 * rust - 0.5 * grime, 0, 1)
    sm = np.clip(0.55 - rough + 0.25 * oil + 0.15 * F["edge"] - 0.4 * rust - 0.35 * grime + 0.05 * brush, 0.1, 0.95)
    h = 0.00002 * brush - 0.0002 * rust * fbm(P, 200.0, 2, seed=124)
    return alb, met, sm, h


def steel(F, g):
    return bright_steel(F, g)


def chrome(F, g):
    """Nickel-plated and polished bits: bright, a few smudges."""
    P = F["P"]
    sm = np.clip(0.92 - 0.25 * smoothstep(0.6, 0.85, fbm(P, 20.0, 3, seed=131)) - 0.3 * F["cav"], 0.4, 0.98)
    alb = np.clip(1.0 - 0.3 * F["cav"], 0.5, 1)[:, None] * np.ones((1, 3), np.float32)
    return alb, np.ones(len(P), np.float32), sm, np.zeros(len(P), np.float32)


def brass(F, g):
    """Brass and bronze fittings: rubbed bright on the high spots, tarnished brown-green in the
    hollows and on what nobody touches."""
    P = F["P"]
    tarn = np.clip(0.35 + 0.6 * (fbm(P, 10.0, 4, seed=141) - 0.5) + 0.8 * F["cav"] + 0.5 * (1 - F["ao"])
                   - 0.6 * F["edge"], 0, 1)
    alb = tint([0.62, 0.58, 0.45], tarn)
    verd = smoothstep(0.75, 0.95, tarn) * smoothstep(0.5, 0.8, fbm(P, 30.0, 2, seed=142))
    alb = alb * tint([0.75, 1.05, 0.95], verd * 0.6)
    alb = np.clip(alb, 0, 1)
    met = np.clip(1 - 0.6 * verd - 0.3 * tarn, 0, 1)
    sm = np.clip(0.75 - 0.45 * tarn + 0.1 * (fbm(P, 80.0, 2, seed=143) - 0.5), 0.15, 0.95)
    h = 0.00003 * (fbm(P, 150.0, 2, seed=144) - 0.5)
    return alb, met, sm, h


def lampcase(F, g):
    """Russia iron: the planished blue-grey sheet with its oily mottle, a cloud of lighter and
    darker patches a few cm across; lamp black near the chimney."""
    P = F["P"]
    m1 = fbm(P, 25.0, 4, seed=151)
    m2 = fbm(P, 70.0, 2, seed=152)
    mott = 0.6 * m1 + 0.4 * m2
    alb = np.stack([0.80 + 0.3 * (mott - 0.5), 0.82 + 0.3 * (mott - 0.5), 0.88 + 0.28 * (mott - 0.5)], 1)
    alb = np.clip(alb - 0.3 * F["cav"][:, None], 0, 1)
    sm = np.clip(0.55 + 0.3 * (m1 - 0.5) - 0.3 * F["cav"], 0.1, 0.9)
    met = np.full(len(P), 0.75, np.float32)
    h = 0.00008 * (m2 - 0.5)
    return alb, met, sm, h


def wheel(F, g):
    """Driving wheel centres: black paint under brake dust and oil flung off the cranks."""
    alb, met, sm, h = paint(F, g, gloss=0.45, dirt=1.6, low_top=0.8, sheet=False)
    P = F["P"]
    oil = smoothstep(0.5, 0.75, fbm(P, 12.0, 3, seed=161))
    alb = alb * tint([0.55, 0.45, 0.38], 0.5 * (1 - F["ao"]) + 0.25)    # brake dust: rusty brown-black
    sm = np.maximum(sm, 0.7 * oil)
    return alb, met, sm, h


def tyre(F, g):
    """Steel tyres: the tread and flange throat rubbed bright by the rail, the rest of the tyre
    rust-brown and dull."""
    P, N = F["P"], F["N"]
    bright = np.zeros(len(P), np.float32)
    for y0, z0, r in g["axles"]:
        dy, dz = P[:, 1] - y0, P[:, 2] - z0
        rad = np.sqrt(dy * dy + dz * dz) + 1e-6
        radial = (N[:, 1] * dy + N[:, 2] * dz) / rad
        on = (np.abs(rad - r) < 0.03) & (np.abs(P[:, 1] - y0) < r + 0.05)
        bright = np.maximum(bright, on * smoothstep(0.6, 0.9, radial) * (rad > r - 0.012))
    # flange throat and flange tip: rubbed but not polished
    rust = smoothstep(0.35, 0.7, fbm(P, 15.0, 4, seed=171))
    alb_r = tint([0.52, 0.36, 0.25], 0.55 + 0.35 * rust)
    alb = alb_r * (1 - bright[:, None]) + bright[:, None] * np.array([[1.0, 0.99, 0.97]], np.float32)
    alb = np.clip(alb - 0.25 * F["cav"][:, None], 0, 1)
    met = np.clip(0.35 + 0.65 * bright - 0.2 * rust, 0, 1)
    sm = np.clip(0.18 + 0.62 * bright + 0.05 * (rust - 0.5), 0.05, 0.9)
    s, a, b = along(F)
    h = 0.00015 * (fbm(P, 120.0, 3, seed=172) - 0.5) * (1 - bright)
    return alb, met, sm, h


RULES = {
    "body": body, "cabsteel": cabsteel, "smokebox": smokebox, "wood": wood, "trim": trim,
    "beam": beam, "pilot": pilot, "roof": roof, "steel": steel, "chrome": chrome, "brass": brass,
    "lampcase": lampcase, "wheel": wheel, "tyre": tyre,
}
