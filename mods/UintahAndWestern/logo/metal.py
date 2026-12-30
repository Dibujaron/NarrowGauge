"""Renders the herald as a painted, pressed-metal sign: lettering, dots and both rims raised.

Needs scipy as well as make_logo.py's packages. Run: python metal.py flat.png out.png
flat.png is uw-herald-scenic.svg rendered square with a transparent background, at twice the size wanted.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter
import make_logo

flat = Image.open(sys.argv[1]).convert("RGBA")
n = flat.width
px = n / 1010                                   # pixels to a drawing unit; the SVG is 1010 across
blur = lambda a, units: gaussian_filter(a, units * px)


def mask(g):
    im = Image.new("L", (n, n))
    d = ImageDraw.Draw(im)
    for p in getattr(g, "geoms", [g]):
        for ring, v in ((p.exterior, 255), *((i, 0) for i in p.interiors)):
            d.polygon([((x + 505) * px, (505 - y) * px) for x, y in ring.coords], fill=v)
    return np.asarray(im) > 127


def raised(m, height, shoulder):
    """A rounded shoulder up to a flat top."""
    t = np.clip(distance_transform_edt(m) / (shoulder * px), 0, 1)
    return height * np.sqrt(1 - (1 - t) ** 2)


letters, rims = make_logo.scenic()
h = raised(mask(letters), 5, 8)
for rim, shoulder in zip(rims, (15.5, 9)):      # the rims are full round beads
    h = np.maximum(h, raised(mask(rim), 6.5, shoulder))
h = blur(h.astype(np.float32), 1.1)

gy, gx = np.gradient(h, 1 / px)
norm = np.sqrt(gx ** 2 + gy ** 2 + 1)
nx, ny, nz = -gx / norm, -gy / norm, 1 / norm
light = np.array([-.5, -.62, .6])
light /= np.linalg.norm(light)
half = light + [0, 0, 1]
half /= np.linalg.norm(half)
diffuse = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0, 1) / light[2]
gloss = np.clip(nx * half[0] + ny * half[1] + nz * half[2], 0, 1) ** 38
gloss = np.clip(gloss - half[2] ** 38, 0, 1)    # nothing on the flat

# shade cast to the lower right, and the darker line where a shape meets the plate
s = int(5 * px)
cast = np.clip(blur(np.roll(h, (s, s), (0, 1)), 2.5) - h, 0, 8) / 8
foot = np.clip(blur(h, 4) - h, 0, 8) / 8

yy, xx = np.mgrid[:n, :n] / n - .5
sheen = .07 * np.exp(-((xx + yy + .34) / .16) ** 2) + .05 * np.exp(-((xx + yy - .30) / .10) ** 2) - .07 * (xx + yy)
grain = blur(np.random.default_rng(7).standard_normal((n, n)).astype(np.float32), .8)
grain *= .010 / grain.std()

rgba = np.asarray(flat).astype(np.float32) / 255
lit = .95 * (.30 + .70 * diffuse) * (1 - .55 * cast) * (1 - .45 * foot) * (1 + sheen + grain)
c = rgba[..., :3] * lit[..., None]
c = c + (1 - np.clip(c, 0, 1)) * np.clip(.75 * gloss + .15 * np.clip(sheen, 0, 1), 0, 1)[..., None]
out = np.dstack([np.clip(c, 0, 1), rgba[..., 3]])
Image.fromarray((out * 255 + .5).astype(np.uint8)).resize((n // 2, n // 2), Image.LANCZOS).save(sys.argv[2])
