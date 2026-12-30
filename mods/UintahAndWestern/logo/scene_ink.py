"""Reduce a game screenshot to one ink for the herald's centre, the way the old heralds were cut from a photograph.

Usage: python scene_ink.py <screenshot.png>    writes scene-ink.png, scene-gold.png and scene-red.png, one per printing colour (black = print here). Needs numpy, scipy, pillow.
Framed for Screenshot 2026-12-17 210537 (creek trestle in the canyon).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

CX, CY, R, N = 664, 382, 288, 1000
TIMBER, BLACKEST, SHADE, STREAK = 1.03, 34, 1.035, 104      # thresholds for the fine pass and the half-tone


def despeck(o, n):
    lab, _ = nd.label(o)
    z = np.bincount(lab.ravel())
    z[0] = n
    return o & (z[lab] >= n)


im = Image.open(sys.argv[1]).convert("RGB").crop((CX - R, CY - R, CX + R, CY + R)).resize((N, N), Image.LANCZOS)
a = np.asarray(im).astype(float)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = a @ [.45, .45, .10]
yy, xx = np.mgrid[:N, :N]
sy, sx = CY - R + yy * 2 * R / N, CX - R + xx * 2 * R / N      # position in the screenshot
blue = nd.gaussian_filter(((b > r * 1.08) & (L > 70)).astype(float), 3) > .5
s, m = nd.gaussian_filter(L, 1.5), nd.gaussian_filter(L, 60)
ink = (s < m * .92) | (s < 60)
# steam: pale and grey, up and right of the stack
pale = (L > 122) & (abs(r - b) < 48) & (sy > 277) & (sy < 467) & (sx > 658)
steam = nd.binary_opening(nd.gaussian_filter(pale.astype(float), 7) > .5, iterations=6)
lab, n = nd.label(steam)
if n:
    steam = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
steam = nd.binary_fill_holes(nd.binary_dilation(steam, iterations=4))
behind = sy < 464.6
# the river is solid ink above the trestle, so the steam shows white against it, and open water with bank lines below
water = despeck(blue & (sy > 281), 1000)
ink |= water & behind & (s < 135)
low = water & ~behind
ink &= ~(low & (s > 60))
ink |= nd.binary_dilation(low, iterations=5) & ~low & ~behind & np.roll(low, (-6, 5), (0, 1))
# hillside shading in ruled strokes under and beyond the plume
halo = nd.binary_dilation(steam, iterations=40) & ~nd.binary_dilation(steam, iterations=3) & behind & (sy > 281)
wob = 3 * np.sin(xx / 37) + 2 * np.sin(xx / 13 + yy / 50)
ink |= halo & (((yy + .16 * xx + wob) % 13) < 4.5)
ink &= ~steam
ink = despeck(ink, 70)
ink = ~despeck(~ink, 45)

# ---- finer pass, at twice the size, for the train, the trestle and the colour separations
M = 2 * N
big = Image.open(sys.argv[1]).convert("RGB").crop((CX - R, CY - R, CX + R, CY + R)).resize((M, M), Image.LANCZOS)
A = np.asarray(big).astype(float)
G = nd.gaussian_filter(A @ [.45, .45, .10], 2.2)
up = lambda mask: nd.gaussian_filter(np.kron(mask, np.ones((2, 2))), 2) > .5
ink, steam, blue = up(ink), up(steam), up(nd.binary_opening(blue, iterations=3))

zone = Image.new("L", (M, M))
ImageDraw.Draw(zone).polygon([(2 * x, 2 * y) for x, y in [(0, 572), (100, 598), (250, 640), (400, 670), (470, 676), (478, 622), (610, 636), (700, 645),
                              (1000, 680), (1000, 765), (860, 745), (600, 712), (460, 716), (425, 770), (300, 770), (170, 735), (60, 660)]], fill=255)
zone = np.asarray(zone) > 0
# timber, ironwork and car sides: darker than their immediate surroundings, so the light between them survives
fine = (G < nd.gaussian_filter(G, 17) * TIMBER) & (G < 88) | (G < BLACKEST)
fine = ~despeck(~despeck(fine, 60), 40)
ink = np.where(zone, fine, ink)

red = zone & (A[..., 0] > 1.75 * A[..., 1]) & (A[..., 0] > 78) & (np.mgrid[:M, :M][1] > 1360)
# coaches: a slab of red with a broken dark streak for the windows, no more detail than the hills get
car = nd.binary_closing(nd.gaussian_filter(red.astype(float), 2) > .5, np.ones((25, 25)))
rag = nd.gaussian_filter(np.random.default_rng(3).normal(size=(M, M)), 6)
car = despeck(nd.gaussian_filter(car.astype(float), 4) + rag / rag.std() * .13 > .5, 2000)
noise = np.random.default_rng(7).normal(size=(M, M))
grain = nd.gaussian_filter(noise, (7, 11))
grain = grain / grain.std() * 15                             # brush-like breaks, so the windows run together unevenly
streak = nd.gaussian_filter(np.where(car, A[..., 0], 120), (2.5, 7)) + grain < STREAK
streak = despeck(nd.gaussian_filter(streak.astype(float), 2) > .5, 150)
red = car & ~streak
ink = (ink & ~car) | (car & streak)

# gold is the half-tone: slopes turned from the light, never the whole hillside
form = nd.gaussian_filter(G, 5)
shade = form < nd.gaussian_filter(G, 190) * SHADE
gold = shade & ~steam & ~blue
gold = ~despeck(~despeck(gold, 900), 700)
gold |= zone & ~blue & (nd.gaussian_filter(G, 14) < 52)

gold &= ~car
for name, m in (("ink", ink), ("gold", gold), ("red", red)):
    Image.fromarray(np.where(m, 0, 255).astype("uint8")).save(Path(__file__).parent / f"scene-{name}.png")
