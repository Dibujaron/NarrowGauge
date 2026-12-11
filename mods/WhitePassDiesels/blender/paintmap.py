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


def scheme_twotone(x, y, z, g):
    """Light upper body, dark lower body, a thin pinstripe between, dark roof
    (the White Pass arrangement: Primary upper, Secondary lower, Tertiary
    pinstripe, Extra roof and radiator housing)."""
    zone = np.where(z > g["band"], 1, 2)
    zone = np.where(np.abs(z - g["band"]) < 0.035, 3, zone)
    zone = np.where(z > g["roof"] - 0.28, 0, zone)
    return zone


def scheme_stripe(x, y, z, g):
    """One body colour with a broad stripe at the belt line; roof in Extra."""
    zone = np.full(x.shape, 1)
    zone = np.where(np.abs(z - g["band"]) < 0.16, 3, zone)
    zone = np.where(z > g["roof"] - 0.28, 0, zone)
    return zone


def scheme_solid(x, y, z, g):
    """Everything Primary."""
    return np.full(x.shape, 1)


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


SCHEMES = {
    "twotone": scheme_twotone,
    "stripe": scheme_stripe,
    "solid": scheme_solid,
    "wings": scheme_wings,
    "stripewings": scheme_stripe_wings,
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
