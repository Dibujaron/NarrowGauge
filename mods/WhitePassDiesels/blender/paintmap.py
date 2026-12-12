"""Paint-map control images for the game's car paint system.

The game's paint-map shader reads a control image in the body's UV space:
red = zone 1 (Primary), green = zone 2 (Secondary), blue = zone 3 (Tertiary),
black = base (Extra). Each CarStyle names one image plus the four colours.

Schemes are rules on the model's 3D position (metres, Blender axes: X right,
Y forward, Z up), so they follow the geometry exactly and new ones are cheap.
Each rule returns a zone 0..3 per point.
"""
import numpy as np

# zone -> RGBA
ZONE_RGBA = np.array([[0, 0, 0, 255], [255, 0, 0, 255], [0, 255, 0, 255], [0, 0, 255, 255]], np.uint8)


def wing_band(x, y, g):
    """Belt height with the nose chevron: the line drops toward the front and
    meets in a point under the headlight."""
    d = np.clip((y - (g["front"] - 1.6)) / 1.6, 0, 1)     # 0 behind the cab, 1 at the nose
    drop = 0.55 * d * d * (1.0 - 0.5 * np.clip(np.abs(x) / 1.2, 0, 1))
    return g["band"] - drop


def scheme_stripe_wings(x, y, z, g):
    """Belt stripe that sweeps down the nose in the same chevron as the wings
    scheme (Uintah & Western)."""
    zone = np.full(x.shape, 1)
    zone = np.where(np.abs(z - wing_band(x, y, g)) < 0.16, 3, zone)
    zone = np.where(z > g["roof"] - 0.28, 0, zone)
    return zone


def scheme_wings(x, y, z, g):
    """Two-tone, with the upper colour sweeping down the nose in a chevron."""
    band = wing_band(x, y, g)
    zone = np.where(z > band, 1, 2)
    zone = np.where(np.abs(z - band) < 0.035, 3, zone)
    zone = np.where(z > g["roof"] - 0.28, 0, zone)
    return zone


def scheme_builder(x, y, z, g):
    """Builder's Black: one body colour with a thin stripe along the belt that
    follows the nose chevron; roof in Extra."""
    zone = np.full(x.shape, 1)
    zone = np.where(np.abs(z - wing_band(x, y, g)) < 0.04, 3, zone)
    zone = np.where(z > g["roof"] - 0.28, 0, zone)
    return zone


def scheme_solid(x, y, z, g):
    """Everything Primary."""
    return np.full(x.shape, 1)


# The same scheme names on both locos (tools/definitions.py): wp, ds, uw, builder, solid.
# The shovelnose's D&S uses the wp map in its own colours.
SCHEMES = {
    "wp": scheme_wings,
    "uw": scheme_stripe_wings,
    "builder": scheme_builder,
    "solid": scheme_solid,
}



# --- DL-535E (dl535e.py) ----------------------------------------------------
#
# The hood unit's schemes, from photos of WP 106, 108, 110 and D&S 103, 107:
# light upper body over a dark lower body at a belt line about halfway up the
# hood; the short hood dark, with the light colour over its top and coming
# down its front in a "V" to a point on the centre line (outlined in black on
# the White Pass units). Photos of 101, 104.
# g: belt, hood (hood top), deck, cab_front, cab_point, cab_hw, short_front,
# short_top, short_crown, short_r, short_hw

def dl_cab_face(x, g):
    """y of the cab's pointed front wall at x."""
    return g["cab_front"] + g["cab_point"] * (1.0 - np.clip(np.abs(x) / g["cab_hw"], 0, 1))


def dl_arch(x, y, z, g):
    """Height of the V line on the short hood at (x, y), and a mask of where it
    applies. Straight from the top of the side at the front corners down to its
    point at about 40% of the height on the centre line; along the sides it runs
    where the top's rounding starts, so the sides are the lower colour right up
    to it (104, 110, model photo of 106)."""
    hw, top, deck = g["short_hw"], g["short_top"], g["deck"]
    yf = g["short_front"]
    on_short = (y > dl_cab_face(x, g) + 0.02) & (z < top + g["short_crown"] + 0.05)
    side_run = np.clip((yf - 0.10) - y, 0.0, None)          # distance back along the side
    p = np.where(np.abs(x) > hw - 0.10, np.abs(x) + side_run, np.abs(x))
    lo_c = deck + 0.38 * (top - deck)          # the point
    lo_e = top - g["short_r"]                  # at the corners and along the sides: the top's rounding
    arch = lo_c + (lo_e - lo_c) * np.clip(p / hw, 0, 1)
    return arch, on_short


def _dl_body(x, y, z, g, stripe):
    """Upper (1) / lower (2) split with a belt stripe (3) of half-width `stripe`,
    the short hood's V, and the frame in the lower colour."""
    zone = np.where(z > g["belt"], 1, 2)
    zone = np.where(np.abs(z - g["belt"]) < stripe, 3, zone)
    arch, on_short = dl_arch(x, y, z, g)
    sh = np.where(z > arch, 1, 2)
    sh = np.where(np.abs(z - arch) < stripe, 3, sh)
    zone = np.where(on_short, sh, zone)
    zone = np.where(z < g["deck"] + 0.01, 2, zone)
    return zone


def _dl_roofs(zone, x, y, z, g, cab_roof=True):
    """Extra (0) on the roof of the hood and cab and on the radiator housing;
    the cab front's rounded top edge stays the body colour."""
    # the hood and cab roofs are arches: the roof colour comes down them to
    # about where they turn steep (the cab's sides are straight to 0.22 below the hood top)
    roof = (z > g["hood"] - 0.22) & (y < dl_cab_face(x, g) - 0.12)
    return np.where(roof, 0, zone)


def scheme_dl_wp(x, y, z, g):
    """White Pass: yellow over green, black pinstripe and V outline, green roofs."""
    return _dl_roofs(_dl_body(x, y, z, g, 0.03), x, y, z, g, cab_roof=False)


def scheme_dl_ds(x, y, z, g):
    """Durango & Silverton: orange over maroon, no pinstripe, maroon roofs."""
    return _dl_roofs(_dl_body(x, y, z, g, 0.0), x, y, z, g, cab_roof=True)


def scheme_dl_stripe(x, y, z, g):
    """One body colour with a broad belt stripe that follows the short hood's
    V (Uintah & Western, like the shovelnose's nose chevron)."""
    zone = np.full(x.shape, 1)
    zone = np.where(np.abs(z - g["belt"]) < 0.13, 3, zone)
    arch, on_short = dl_arch(x, y, z, g)
    zone = np.where(on_short, np.where(np.abs(z - arch) < 0.13, 3, 1), zone)
    zone = np.where(z < g["deck"] + 0.01, 0, zone)
    return _dl_roofs(zone, x, y, z, g, cab_roof=True)


def scheme_dl_builder(x, y, z, g):
    """Builder's Black: one body colour, a thin stripe along the belt and down
    the short hood's V, roofs in Extra."""
    zone = np.full(x.shape, 1)
    zone = np.where(np.abs(z - g["belt"]) < 0.04, 3, zone)
    arch, on_short = dl_arch(x, y, z, g)
    zone = np.where(on_short, np.where(np.abs(z - arch) < 0.04, 3, 1), zone)
    return _dl_roofs(zone, x, y, z, g)


DL535E_SCHEMES = {
    "wp": scheme_dl_wp,
    "ds": scheme_dl_ds,
    "uw": scheme_dl_stripe,
    "builder": scheme_dl_builder,
    "solid": scheme_solid,
}

def rasterize(tris_uv, tris_co, size, rule, geom, pad=6, ss=4):
    """Render a control image. tris_uv: (n, 3, 2) in 0..1; tris_co: (n, 3, 3).

    Zones are evaluated on an ss x ss grid inside each texel and stored as
    coverage (R/G/B = fraction of zone 1/2/3, the rest Extra), so bilinear
    filtering puts a zone edge at its true sub-texel position instead of
    stepping texel by texel (the shader thresholds with _PaintEdgeSoftness)."""
    hi = size * ss
    img = np.zeros((hi, hi), np.int8) - 1
    for uv, co in zip(tris_uv, tris_co):
        p = uv * hi
        x0, y0 = np.floor(p.min(0)).astype(int)
        x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, hi - 1), min(y1, hi - 1)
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
        P = w0[..., None] * co[0] + w1[..., None] * co[1] + w2[..., None] * co[2]
        zone = rule(P[..., 0], P[..., 1], P[..., 2], geom)
        rows = (ys[inside] - 0.5).astype(int)
        cols = (xs[inside] - 0.5).astype(int)
        img[rows, cols] = zone[inside]
    # pad islands outward so mip-mapping and bilinear lookups don't bleed black
    for _ in range(pad * ss):
        empty = img < 0
        if not empty.any():
            break
        src = img.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(src, (dy, dx), (0, 1))
            fill = empty & (sh >= 0) & (img < 0)
            img[fill] = sh[fill]
    img[img < 0] = 0
    out = np.zeros((size, size, 4), np.uint8)
    out[..., 3] = 255
    for k in (1, 2, 3):
        cov = (img == k).reshape(size, ss, size, ss).mean(axis=(1, 3))
        out[..., k - 1] = np.round(cov * 255).astype(np.uint8)
    return out      # row 0 is v = 0 (Blender image pixel order)
