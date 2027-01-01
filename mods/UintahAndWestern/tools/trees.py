"""The map's own trees: Utah juniper, two-needle pinyon, Fremont cottonwood, quaking aspen and a dead juniper.

All of it is made here, branches, leaves and bark, from numbers; nothing is taken from a model or photo library. Writes trees.bin
(read by src/OwnTrees.cs, which puts the meshes on the game's own tree material so they sway and light like its trees).

    python tools/trees.py [--preview DIR] [--only juniper]

File: gzip of 'UWTR', i32 version 1, i32 species count; per species: str name, 3 PNGs (albedo+cutout, normal, mask) as i32 length + bytes,
i32 variants; per variant: str name, 4 meshes (near, middle, far, and crossed pictures with PNG albedo first), each i32 verts, i32 indices,
then f32 pos[3n], nrm[3n], tan[4n], u8 col[4n], f32 uv[2n], i32 idx. Metres, Unity axes (y up, left-handed). str = i32 length + utf8.
Vertex colour as the game's trees have it: r a number per leaf cluster, g open to the sky (and branch sway), b leaf flutter, a height.
"""
import argparse, gzip, io, math, os, struct
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 1024                      # atlas: bark in the left quarter (tiles up), four leaf sprays right of it
CELLS = [(0.25, 0.0, 0.625, 0.5), (0.625, 0.0, 1.0, 0.5), (0.25, 0.5, 0.625, 1.0), (0.625, 0.5, 1.0, 1.0)]

# height, crown, trunks etc. of each kind; colours are sRGB 0-255
KINDS = {
    "juniper": dict(h=4.6, crown=(2.1, 2.1), low=.10, trunks=(2, 4), r=.15, twist=.55, clusters=230, card=.85, leaf="scale", variants=3,
                    green=((92, 104, 58), (128, 134, 80)), bark=((112, 98, 86), (156, 142, 128)), shred=1.0),
    "pinyon": dict(h=6.0, crown=(2.2, 2.6), low=.16, trunks=(1, 1), r=.17, twist=.30, clusters=250, card=.85, leaf="needle", variants=3,
                   green=((60, 78, 48), (98, 114, 72)), bark=((88, 72, 62), (132, 110, 94)), shred=.35),
    "cottonwood": dict(h=17., crown=(6.8, 6.2), low=.27, trunks=(1, 2), r=.52, twist=.26, clusters=420, card=2.3, leaf="delta", variants=2,
                       green=((88, 102, 56), (132, 144, 84)), bark=((116, 106, 92), (164, 154, 138)), shred=.6),
    "aspen": dict(h=13., crown=(2.1, 4.4), low=.40, trunks=(1, 1), r=.13, twist=.07, clusters=230, card=1.35, leaf="round", variants=3,
                  green=((98, 116, 64), (146, 160, 100)), bark=((196, 196, 176), (226, 224, 206)), shred=0.),
    "snag": dict(h=4.2, crown=(1.7, 2.0), low=.12, trunks=(2, 3), r=.16, twist=.65, clusters=0, card=0, leaf=None, variants=2,
                 green=((120, 116, 108), (120, 116, 108)), bark=((136, 128, 118), (184, 176, 164)), shred=.9),
}

unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


# ---------- pictures ----------

def noise(rng, w, h, fx, fy):
    """Smooth noise, tiling both ways, 0-1."""
    g = rng.random((fy, fx)); g = np.pad(g, ((0, 1), (0, 1)), mode="wrap")
    y, x = np.linspace(0, fy, h, endpoint=False), np.linspace(0, fx, w, endpoint=False)
    yi, xi = y.astype(int), x.astype(int); s = lambda t: t * t * (3 - 2 * t); a, b = s(y - yi)[:, None], s(x - xi)[None]
    return (g[yi][:, xi] * (1 - b) + g[yi][:, xi + 1] * b) * (1 - a) + (g[yi + 1][:, xi] * (1 - b) + g[yi + 1][:, xi + 1] * b) * a


def bark(k, rng):
    w, h = N // 4, N
    lines = .6 * noise(rng, w, h, 22, 7) + .4 * noise(rng, w, h, 48, 12); big = noise(rng, w, h, 4, 5)
    height = lines * (.5 + .5 * k["shred"]) + .3 * big
    lo, hi = np.array(k["bark"][0]), np.array(k["bark"][1])
    if k["leaf"] == "round":                                    # aspen: smooth and pale, black eyes and thin cross scars
        im = Image.new("L", (w, h), 255); d = ImageDraw.Draw(im)
        for _ in range(26):
            x, y, s = rng.integers(0, w), rng.integers(20, h - 20), rng.uniform(5, 15); d.ellipse((x - s, y - s * .55, x + s, y + s * .55), fill=40)
            d.arc((x - 1.9 * s, y - 1.5 * s, x + 1.9 * s, y + s), 200, 340, fill=70, width=3)
        for _ in range(70):
            x, y, s = rng.integers(0, w), rng.integers(4, h - 4), rng.uniform(4, 34); d.line((x - s, y, x + s, y + rng.uniform(-2, 2)), fill=150, width=int(rng.integers(1, 3)))
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), float)[..., None] / 255
        c = (lo + (hi - lo) * (.6 * big + .4 * lines)[..., None]) * (.18 + .82 * m); return c, .3 * big + .5 * m[..., 0]
    t = np.clip((height - height.min()) / np.ptp(height), 0, 1)
    c = lo * .62 + (hi - lo * .62) * (t ** 1.2)[..., None]
    return c, t


def spray(k, rng):
    """One leaf spray, stem at the bottom middle, drawn at twice the size."""
    W, H = int(.375 * N) * 2, N; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lo, hi = np.array(k["green"][0], float), np.array(k["green"][1], float); twig = tuple(int(v * .7) for v in k["bark"][0])
    shade = lambda t, j=9: tuple(int(v) for v in np.clip(lo + (hi - lo) * t + rng.normal(0, j, 1), 0, 255)) + (255,)
    tips = []

    def twigs(x, y, a, L, lev, wid):
        n = 7
        for i in range(n):
            x2, y2 = x + math.sin(a) * L / n, y - math.cos(a) * L / n; d.line((x, y, x2, y2), fill=twig + (255,), width=max(2, int(wid)))
            x, y = x2, y2; a += rng.normal(0, .10)
            if lev > 0 and i > 0:
                for s in (-1, 1):
                    if rng.random() < .8: twigs(x, y, a + s * rng.uniform(.5, .95), L * rng.uniform(.34, .5) * (1 - .45 * i / n), lev - 1, wid * .6)
            if lev == 0 or i > n - 3: tips.append((x, y, a))
    twigs(W / 2, H - 4, rng.normal(0, .08), H * .74, 2, 9)
    rng.shuffle(tips); kind = k["leaf"]
    for j, (x, y, a) in enumerate(tips):
        t = (j / len(tips)) * .75 + rng.random() * .25             # later ones lie on top and are lighter
        if kind == "scale":                                        # juniper: short blunt cords of scale leaves
            for _ in range(4):
                b, L = a + rng.normal(0, .65), rng.uniform(16, 34); d.line((x, y, x + math.sin(b) * L, y - math.cos(b) * L), fill=shade(t), width=int(rng.integers(7, 11)))
        elif kind == "needle":                                     # pinyon: stiff short needles all round the tip
            for _ in range(15):
                b, L = a + rng.uniform(-1.5, 1.5), rng.uniform(24, 44); d.line((x, y, x + math.sin(b) * L, y - math.cos(b) * L), fill=shade(t * .6 + rng.random() * .4), width=3)
        elif j % 2 == 0:
            s = rng.uniform(17, 27) if kind == "delta" else rng.uniform(13, 20); b = a + rng.normal(0, .9)
            x += rng.normal(0, 10); y += rng.normal(0, 10)
            if kind == "delta": p = [(0, -1.25), (.35, -.55), (.95, .25), (.75, .62), (0, .68), (-.75, .62), (-.95, .25), (-.35, -.55)]
            else: p = [(math.sin(q), -math.cos(q) * (1.12 if abs(q) < .3 else .95)) for q in np.linspace(-math.pi, math.pi, 13)[:-1]]
            f = rng.uniform(.55, 1); ca, sa = math.cos(b), math.sin(b)
            d.polygon([(x + s * (px * f * ca - py * sa), y + s * (px * f * sa + py * ca)) for px, py in p], fill=shade(t, 11))
            d.line((x - s * .6 * -sa, y - s * .6 * -ca * -1, x + s * sa, y - s * ca), fill=shade(min(1, t + .35), 4), width=2)
    return im.resize((W // 2, H // 2), Image.LANCZOS)


def atlas(k, rng):
    rgb = np.zeros((N, N, 3)); a = np.zeros((N, N)); relief = np.zeros((N, N)); mask = np.zeros((N, N, 4)); q = N // 4
    rgb[:, :q], relief[:, :q] = bark(k, rng); a[:, :q] = 1
    mask[:, :q] = (0, .9, 0, .12)
    rgb[:, q:] = (np.array(k["green"][0]) + np.array(k["green"][1])) / 2; mask[:, q:] = (0, 1, 1, .16)
    if k["leaf"]:
        for u0, v0, u1, v1 in CELLS:                               # v counts from the bottom, rows from the top
            s = np.asarray(spray(k, rng), float); y0, x0 = int(round((1 - v1) * N)), int(u0 * N); al = s[..., 3] / 255
            sl = (slice(y0, y0 + s.shape[0]), slice(x0, x0 + s.shape[1]))
            rgb[sl] = np.where(al[..., None] > .02, s[..., :3], rgb[sl]); a[sl] = al; relief[sl] = s[..., :3].mean(-1) / 255 * 1.4
    gy, gx = np.gradient(relief); s = 3.0; n = unit(np.dstack([-gx * s, gy * s, np.ones_like(gx)]))
    nm = np.dstack([np.ones((N, N)), n[..., 1] * .5 + .5, n[..., 1] * .5 + .5, n[..., 0] * .5 + .5])   # the game's packing: x in alpha, y in green
    u8 = lambda v: np.clip(v * 255 + .5, 0, 255).astype("u1")
    return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype("u1"), u8(nm), u8(mask)


# ---------- shape ----------

def skeleton(k, rng):
    """Limbs as (points, radii, level) and leaf spots as (place, direction, size)."""
    H = k["h"]; cw, ch = k["crown"]; cy = H - ch * .95; limbs, spots = [], []; centre = np.array([0, max(cy, H * k["low"] + ch * .5), 0])
    inside = lambda p, s=1.: (((p - centre) / (np.array([cw, ch, cw]) * s)) ** 2).sum() < 1

    def limb(p, d, L, r, lev, up):
        n = max(3, int(5 - lev)); pts, rs = [p], [r]; kids = []
        for i in range(n):
            d = unit(d + rng.normal(0, k["twist"] * (.5 if lev == 0 else .8), 3) + np.array([0, up, 0])); p = p + d * L / n
            if p[1] < .15: p[1] = .15
            pts.append(p); rs.append(r * (1 - .72 * (i + 1) / n)); kids.append((p, d, i / (n - 1)))
        limbs.append((np.array(pts), np.array(rs), lev)); return kids
    nt = int(rng.integers(k["trunks"][0], k["trunks"][1] + 1))
    for t in range(nt):
        az = rng.uniform(0, 2 * math.pi) if nt == 1 else 2 * math.pi * (t + rng.random() * .5) / nt; lean = 0.03 if nt == 1 else rng.uniform(.25, .6)
        d = unit(np.array([math.cos(az) * lean, 1, math.sin(az) * lean])); L = H * (.9 if nt == 1 else .78)
        n = 9; p = np.zeros(3); p[1] = -.25; pts = [p]; r0 = k["r"] * (1 if nt == 1 else .72)
        for i in range(n):
            d = unit(d + rng.normal(0, k["twist"] * .5, 3) * np.array([1, .2, 1]) + np.array([0, .12, 0])); p = p + d * (L + .25) / n; pts.append(p)
        pts = np.array(pts); f = np.linspace(0, 1, n + 1); rs = r0 * (1 - .86 * f) * (1 + .6 * np.exp(-f * 14)); limbs.append((pts, rs, 0))
        m = int({"cottonwood": 13, "aspen": 17}.get(k["name"], 15) / (1 if nt == 1 else nt * .62))
        for j in range(m):
            u = k["low"] + (1 - k["low"]) * (j + rng.random()) / m; q = np.array([np.interp(u, f, pts[:, c]) for c in range(3)])
            az2 = j * 2.4 + rng.normal(0, .5); rise = {"cottonwood": .75, "aspen": .45, "pinyon": .25}.get(k["name"], .45)
            reach = cw * math.sqrt(max(.1, 1 - min(1, abs(q[1] - centre[1]) / (ch * 1.08)) ** 2)) * rng.uniform(.75, 1.1)
            kids = limb(q, unit(np.array([math.cos(az2), rise, math.sin(az2)])), reach, max(.012, np.interp(u, f, rs) * .55), 1, .10)
            for (kp, kd, kf) in kids:
                for _ in range(2):
                    side = unit(np.cross(kd, rng.normal(0, 1, 3))); sub = limb(kp, unit(kd * .6 + side * .8 + np.array([0, .15, 0])), reach * rng.uniform(.28, .5), max(.008, r0 * .1), 2, .08)
                    spots += [(a, b) for a, b, c in sub[1:]]
                if kf > .4: spots.append((kp, kd))
    spots = [s for s in spots if inside(s[0], 1.12)]; rng.shuffle(spots)
    return limbs, spots[:k["clusters"]], centre


def mesh(k, limbs, spots, centre, lod, seed):
    """LOD 0 near, 1 middle, 2 far: thinner limbs go, sprays get fewer and larger."""
    rng = np.random.default_rng(seed); P, Nn, C, UV, I = [], [], [], [], []; base = 0; H = k["h"]; cw, ch = k["crown"]; ext = np.array([cw, ch, cw])
    sides, keep, share = ((8, 2, 1.), (5, 1, .5), (3, 1, .2))[lod]
    if not k["leaf"]: keep = (2, 2, 1)[lod]
    for pts, rs, lev in limbs:
        if lev > keep or (lod == 2 and lev == 1 and rs[0] < .02): continue
        s = max(3, sides - 2 * lev)
        if lod and len(pts) > 4: sel = np.r_[0:len(pts) - 1:lod + 1, len(pts) - 1]; pts, rs = pts[sel], rs[sel]
        T = unit(np.gradient(pts, axis=0)); ref = np.array([0, 0, 1.]) if abs(T[0][1]) > .5 else np.array([0, 1., 0]); u = unit(np.cross(T, ref)); v = np.cross(T, u)
        a = np.linspace(0, 2 * math.pi, s + 1); ring = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]
        P.append((pts[:, None] + ring * rs[:, None, None]).reshape(-1, 3)); Nn.append(ring.reshape(-1, 3)); m = len(pts)
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; rep = max(1, round(rs[0] * 2 * math.pi / .5))
        UV.append(np.dstack(np.broadcast_arrays(.01 + .23 * np.abs(((a / (2 * math.pi) * rep)[None] % 2) - 1) if rep > 1 else .01 + .23 * (a / (2 * math.pi))[None], (along / 2.0)[:, None])).reshape(-1, 2))
        hh = np.clip(P[-1][:, 1] / H, 0, 1); C.append(np.c_[np.full(len(hh), .5), .45 + .4 * hh * (lev > 0), 0 * hh, hh])
        q = (np.arange(m - 1)[:, None] * (s + 1) + np.arange(s)[None]).ravel(); I.append(np.c_[q, q + s + 1, q + 1, q + 1, q + s + 1, q + s + 2].ravel() + base); base += len(P[-1])
    n = int(len(spots) * share); grow = (1., 1.28, 1.85)[lod]
    for i, (p, d) in enumerate(spots[:n]):
        c0 = rng.random(); size = k["card"] * rng.uniform(.8, 1.2) * grow; out = unit((p - centre) / ext)
        for c in range(3 if lod == 0 else 2):
            up = unit(.55 * d + .6 * out + rng.normal(0, .45, 3) + np.array([0, .25, 0])); side = unit(np.cross(up, rng.normal(0, 1, 3))); o = p - up * size * .42
            quad = np.array([o - side * size * .375, o + side * size * .375, o + side * size * .375 + up * size, o - side * size * .375 + up * size])
            u0, v0, u1, v1 = CELLS[int(rng.integers(4))]; e = .004
            nn = unit(1.0 * unit((quad - centre) / ext) + np.array([0, .45, 0]) + .15 * rng.normal(0, 1, 3)); hh = np.clip(quad[:, 1] / H, 0, 1)
            deep = np.clip(np.linalg.norm((quad - centre) / ext, axis=1), 0, 1) ** 1.6; ao = np.clip(.12 + .55 * deep + .33 * hh, 0, 1)
            P.append(quad); Nn.append(nn); C.append(np.c_[np.full(4, c0), ao, np.array([0, 0, .35, .35]), hh]); UV.append(np.array([[u0 + e, v0 + e], [u1 - e, v0 + e], [u1 - e, v1 - e], [u0 + e, v1 - e]]))
            I.append(np.array([0, 2, 1, 0, 3, 2]) + base); base += 4
    return finish(*map(np.concatenate, (P, Nn, C, UV, I)))


def finish(P, Nn, C, UV, I):
    a, b, c = (P[I.reshape(-1, 3)[:, i]] for i in range(3)); ua, ub, uc = (UV[I.reshape(-1, 3)[:, i]] for i in range(3))
    d1, d2 = ub - ua, uc - ua; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-9, 1e-9, det)
    t = ((b - a) * d2[:, 1:2] - (c - a) * d1[:, 1:2]) / det[:, None]; T = np.zeros_like(P)
    for i in range(3): np.add.at(T, I.reshape(-1, 3)[:, i], t)
    T = unit(T - Nn * (T * Nn).sum(1, keepdims=True))
    return dict(p=P.astype("f4"), n=Nn.astype("f4"), t=np.c_[T, -np.ones(len(T))].astype("f4"), c=np.clip(C * 255 + .5, 0, 255).astype("u1"), uv=UV.astype("f4"), i=I.astype("i4"))


# ---------- drawing a mesh, for the far pictures and the previews ----------

def draw(m, tex, W, Hh, box, az, light=None, step=1.):
    """Orthographic, from azimuth az. box = (x0, y0, x1, y1) m. Returns rgba 0-1."""
    ca, sa = math.cos(az), math.sin(az); X = m["p"][:, 0] * ca + m["p"][:, 2] * sa; D = -m["p"][:, 0] * sa + m["p"][:, 2] * ca; Y = m["p"][:, 1]
    sx, sy = (X - box[0]) / (box[2] - box[0]) * W, (box[3] - Y) / (box[3] - box[1]) * Hh; tri = m["i"].reshape(-1, 3); S = np.dstack([sx[tri], sy[tri]])
    area = np.maximum(np.linalg.norm(S[:, 1] - S[:, 0], axis=1), np.linalg.norm(S[:, 2] - S[:, 0], axis=1)); n = np.clip(np.ceil(area / step), 2, 260).astype(int)
    out = np.zeros((Hh, W, 4)); zb = np.full(W * Hh, np.inf); buf = np.zeros((W * Hh, 4)); th = tex.shape[0]
    for nn in np.unique((n + 7) // 8 * 8):
        sel = np.where((n + 7) // 8 * 8 == nn)[0]; g = (np.arange(nn) + .5) / nn; u, v = np.meshgrid(g, g); f = u + v < 1 + .5 / nn; u, v = u[f], v[f]; w = 1 - u - v
        for part in np.array_split(sel, max(1, len(sel) * len(u) // 3_000_000 + 1)):
            t = tri[part]; mix = lambda A: A[t[:, 0]][:, None] * w[None, :, None] + A[t[:, 1]][:, None] * u[None, :, None] + A[t[:, 2]][:, None] * v[None, :, None]
            q = mix(np.c_[sx, sy, D, m["uv"]]).reshape(-1, 5); px, py = q[:, 0].astype(int), q[:, 1].astype(int); ok = (px >= 0) & (px < W) & (py >= 0) & (py < Hh)
            tx = tex[((1 - q[:, 4]) % 1 * th).astype(int) % th, (np.clip(q[:, 3], 0, .9999) * th).astype(int)]; ok &= tx[:, 3] > 120; idx = np.where(ok)[0]
            if not len(idx): continue
            cell = py[idx] * W + px[idx]; o = np.lexsort((q[idx, 2], cell)); cell, idx = cell[o], idx[o]; first = np.r_[True, cell[1:] != cell[:-1]]; cell, idx = cell[first], idx[first]
            near = q[idx, 2] < zb[cell]; cell, idx = cell[near], idx[near]; zb[cell] = q[idx, 2]; nrm = mix(np.c_[m["n"], m["c"][:, 1:2] / 255.]).reshape(-1, 4)[idx]
            col = (tx[idx, :3] / 255.) ** 2.2 * (.3 + .7 * nrm[:, 3:4])
            if light is not None: col = col * (.45 + 1.15 * np.clip((unit(nrm[:, :3]) * light).sum(1, keepdims=True) * .7 + .3, 0, 1))
            buf[cell] = np.c_[np.clip(col, 0, 1) ** (1 / 2.2), np.ones(len(cell))]
    return buf.reshape(Hh, W, 4)


def far(k, m, tex):
    """Two crossed pictures of the tree, seen from two sides, and the far mesh that carries them."""
    r = float(np.abs(m["p"][:, [0, 2]]).max()) * 1.02; h = float(m["p"][:, 1].max()) * 1.01; S = 2; pic = np.zeros((512, 1024, 4))
    for j, az in enumerate((0, math.pi / 2)):
        q = draw(m, tex, 512 * S, 512 * S, (-r, 0, r, h), az, step=1.4).reshape(512, S, 512, S, 4); al = q[..., 3:].sum((1, 3)); c = (q[..., :3] * q[..., 3:]).sum((1, 3)) / np.maximum(al, 1)
        pic[:, j * 512:(j + 1) * 512] = np.dstack([c, al / S / S])
    op = pic[..., 3] > .1; mean = pic[op][:, :3].mean(0); pic[~op, :3] = mean
    pic[..., 3] = np.clip(pic[..., 3] * 1.7, 0, 1)                 # mips thin a cutout; start it a little full
    P, Nn, C, UV, I = [], [], [], [], []; base = 0
    for j, az in enumerate((0, math.pi / 2)):
        side = np.array([math.cos(az), 0, math.sin(az)]); ys = np.linspace(0, 1, 5)
        for s in ((-1, 1)):
            face = np.cross(side, [0, 1, 0]) * s
            pts = np.array([side * x * r + np.array([0, y * h, 0]) for y in ys for x in (-1, 0, 1)]); uv = np.array([[(j + .5 + .498 * x) / 2, .002 + .996 * y] for y in ys for x in (-1, 0, 1)])
            hh = pts[:, 1] / h; P.append(pts); Nn.append(unit(pts / r * .6 * np.array([1, 0, 1]) + .5 * face + np.array([0, .55, 0]))); C.append(np.c_[np.full(15, .5), np.ones(15), 0 * hh, hh]); UV.append(uv)
            q = np.array([[a * 3 + b, a * 3 + b + 3, a * 3 + b + 1, a * 3 + b + 1, a * 3 + b + 3, a * 3 + b + 4] for a in range(4) for b in range(2)]); q = q if s > 0 else q[:, ::-1]; I.append(q.ravel() + base); base += 15
    return (pic * 255 + .5).astype("u1"), finish(*map(np.concatenate, (P, Nn, C, UV, I)))


def species(name):
    k = dict(KINDS[name], name=name); rng = np.random.default_rng(sum(map(ord, name)) * 7 + 3); tex = atlas(k, rng); out = []
    for v in range(k["variants"]):
        vk = dict(k, h=k["h"] * (1, .86, 1.1)[v]); sk = skeleton(vk, rng); ms = [mesh(vk, *sk, lod, 11 * v + 5) for lod in range(3)]; out.append((f"uw_{name}_{v + 1}", ms, far(vk, ms[0], tex[0])))
    return name, tex, out


def png(a):
    b = io.BytesIO(); Image.fromarray(a).save(b, "PNG"); return b.getvalue()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview"); ap.add_argument("--only"); ap.add_argument("--out", default=os.path.join(HERE, "trees.bin")); a = ap.parse_args()
    names = [n for n in KINDS if not a.only or n == a.only]
    with ProcessPoolExecutor(min(5, len(names))) as ex: res = list(ex.map(species, names))
    o = io.BytesIO(); i4 = lambda v: o.write(struct.pack("<i", v)); blob = lambda b: (i4(len(b)), o.write(b))
    o.write(b"UWTR"); i4(1); i4(len(res))
    for name, tex, vs in res:
        blob(name.encode()); [blob(png(t)) for t in tex]; i4(len(vs))
        for vn, ms, (pic, fm) in vs:
            blob(vn.encode()); blob(png(pic))
            for m in ms + [fm]: i4(len(m["p"])); i4(len(m["i"])); [o.write(m[c].tobytes()) for c in ("p", "n", "t", "c", "uv", "i")]
        print(name, [[len(m["i"]) // 3 for m in ms] + [len(f[1]["i"]) // 3] for _, ms, f in vs])
    if not a.only: open(a.out, "wb").write(gzip.compress(o.getvalue(), 6)); print(a.out, os.path.getsize(a.out) // 1024, "KB")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True); L = unit(np.array([.5, .75, -.45])); cols = []
        for name, tex, vs in res:
            H = KINDS[name]["h"] * 1.15
            for vn, ms, (pic, fm) in vs:
                W2 = H * .62; c = np.zeros((1160, 720, 3)); c[:] = (.66, .70, .74)
                r = draw(ms[0], tex[0], 720, 1160, (-W2 / 2 * 1.0, -.02 * H, W2 / 2, H * .98), .6, L); al = r[..., 3:]; c = c * (1 - al) + r[..., :3] * al
                small = [draw(m, t, 180, 290, (-W2 / 2, -.02 * H, W2 / 2, H * .98), .6, L) for m, t in ((ms[1], tex[0]), (ms[2], tex[0]), (fm, np.asarray(Image.fromarray(pic).resize((1024, 1024)))))]
                row = np.zeros((290, 720, 3)) + .7
                for j, s in enumerate(small): row[:, j * 240 + 30:j * 240 + 210] = row[:, j * 240 + 30:j * 240 + 210] * (1 - s[..., 3:]) + s[..., :3] * s[..., 3:]
                cols.append(np.vstack([c, row]))
        im = Image.fromarray((np.clip(np.hstack(cols[:13]), 0, 1) * 255).astype("u1")); im.resize((im.width // 3, im.height // 3), Image.LANCZOS).save(os.path.join(a.preview, "trees.png"))
        Image.fromarray(np.hstack([t[0][::2, ::2] for _, t, _ in res])).save(os.path.join(a.preview, "atlas.png"))


if __name__ == "__main__":
    main()
