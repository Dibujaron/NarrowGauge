"""Terrain survey for E&N candidate locations.

For each candidate: mosaic Copernicus GLO-90 DEM, find a grade-penalised least-cost
route from interchange to hub, render hillshade + route + profile, print stats.
Usage: python survey.py <outdir> [candidate ...]
"""
import os, sys, math, json, urllib.request
import numpy as np
import rasterio
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import uniform_filter1d
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "dem")
os.makedirs(CACHE, exist_ok=True)
URL = "https://copernicus-dem-90m.s3.amazonaws.com/{n}/{n}.tif"

# lat, lon. bbox = (lat0, lat1, lon0, lon1). marks are extra labelled points.
CANDIDATES = {
    "bear-lake": dict(title="Bear Lake via Logan Canyon (UP Cache Valley)",
        bbox=(41.55, 42.25, -112.0, -111.15), I=("Logan", 41.737, -111.834),
        H=("Garden City", 41.946, -111.395), marks=[]),
    "mono": dict(title="Mono Basin from Hawthorne (SP, ex-Carson & Colorado)",
        bbox=(37.80, 38.70, -119.35, -118.40), I=("Hawthorne", 38.525, -118.625),
        H=("Lee Vining", 37.957, -119.120), marks=[("Bodie", 38.212, -119.012)]),
    "fish-lake": dict(title="Rabbit Valley / Fish Lake from Sigurd (D&RGW Marysvale branch)",
        bbox=(38.25, 39.00, -112.15, -111.35), I=("Sigurd", 38.840, -111.970),
        H=("Loa", 38.402, -111.643), marks=[("Fish Lake", 38.55, -111.70)]),
    "ruby": dict(title="Ruby Valley from Elko (SP / WP Humboldt line)",
        bbox=(40.10, 40.95, -115.95, -115.15), I=("Elko", 40.832, -115.763),
        H=("Ruby Lake", 40.25, -115.47), marks=[]),
    "panguitch": dict(title="Panguitch from Cedar City (UP / LA&SL Cedar City branch)",
        bbox=(37.50, 38.00, -113.20, -112.30), I=("Cedar City", 37.677, -113.062),
        H=("Panguitch", 37.823, -112.435), marks=[("Panguitch Lake", 37.71, -112.64)]),
    "strawberry": dict(title="Strawberry Valley to the Uinta Basin from Heber (D&RGW)",
        bbox=(39.95, 40.65, -111.55, -110.30), I=("Heber", 40.507, -111.413),
        H=("Duchesne", 40.163, -110.403), marks=[("Strawberry", 40.17, -111.13)]),
    "book-cliffs": dict(title="Uinta Basin from Mack over the Book Cliffs (D&RGW; real Uintah Ry)",
        bbox=(39.10, 40.55, -109.75, -108.65), I=("Mack", 39.224, -108.865),
        H=("Vernal", 40.456, -109.528), marks=[("Baxter Pass", 39.575, -108.955), ("Watson", 39.80, -109.12)]),
    "nine-mile": dict(title="Uinta Basin from Price via Nine Mile Canyon (D&RGW)",
        bbox=(39.45, 40.30, -110.95, -109.90), I=("Wellington", 39.543, -110.735),
        H=("Myton", 40.195, -110.063), marks=[]),
    "uinta-mtns": dict(title="Over the Uinta Mountains from Green River WY (UP Overland)",
        bbox=(40.35, 41.62, -110.05, -108.90), I=("Green River", 41.528, -109.466),
        H=("Vernal", 40.456, -109.528), marks=[("Manila", 40.988, -109.722)]),
}

def tile_name(lat, lon):
    ns = "N" if lat >= 0 else "S"; ew = "W" if lon < 0 else "E"
    return f"Copernicus_DSM_COG_30_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"

def get_tile(lat, lon):
    n = tile_name(lat, lon)
    p = os.path.join(CACHE, n + ".tif")
    if not os.path.exists(p):
        print("  downloading", n, flush=True)
        urllib.request.urlretrieve(URL.format(n=n), p)
    return p

def mosaic(bbox):
    lat0, lat1, lon0, lon1 = bbox
    rows = []
    for lat in range(math.floor(lat1 - 1e-9), math.floor(lat0) - 1, -1):  # north to south
        row = []
        for lon in range(math.floor(lon0), math.floor(lon1 - 1e-9) + 1):
            with rasterio.open(get_tile(lat, lon)) as ds:
                a = ds.read(1).astype(np.float32)
                if a.shape != (1200, 1200):
                    raise RuntimeError(f"unexpected tile shape {a.shape}")
            row.append(a)
        rows.append(np.hstack(row))
    big = np.vstack(rows)
    north = math.floor(lat1 - 1e-9) + 1; west = math.floor(lon0)
    px = 1 / 1200
    r0 = int(round((north - lat1) / px)); r1 = int(round((north - lat0) / px))
    c0 = int(round((lon0 - west) / px)); c1 = int(round((lon1 - west) / px))
    return big[r0:r1, c0:c1], (lat1, lon0, px)

def to_rc(lat, lon, geo):
    top, left, px = geo
    return int(round((top - lat) / px)), int(round((lon - left) / px))

def route(z, geo, a, b, ds=2):
    """Least-cost path on a ds-downsampled grid. Edge cost = dist * (1 + (g/0.04)^8)."""
    zs = z[::ds, ::ds]
    H, W = zs.shape
    top, left, px = geo
    lat_mid = top - px * z.shape[0] / 2
    dy = px * ds * 111_320.0
    dx = px * ds * 111_320.0 * math.cos(math.radians(lat_mid))
    idx = np.arange(H * W).reshape(H, W)
    src, dst, cost = [], [], []
    for dr, dc in [(0, 1), (1, 0), (1, 1), (1, -1)]:
        r0, r1 = 0, H - dr
        c0, c1 = max(0, -dc), W - max(0, dc)
        A = idx[r0:r1, c0:c1]; B = idx[r0 + dr:r1 + dr, c0 + dc:c1 + dc]
        d = math.hypot(dr * dy, dc * dx)
        g = np.abs(zs[r0 + dr:r1 + dr, c0 + dc:c1 + dc] - zs[r0:r1, c0:c1]) / d
        w = d * (1 + (g / 0.04) ** 8) + 25 * g * d  # rise costs 25 m of distance per m
        src += [A.ravel(), B.ravel()]; dst += [B.ravel(), A.ravel()]; cost += [w.ravel(), w.ravel()]
    G = coo_matrix((np.concatenate(cost), (np.concatenate(src), np.concatenate(dst))), shape=(H * W, H * W)).tocsr()
    sa = idx[a[0] // ds, a[1] // ds]; sb = idx[b[0] // ds, b[1] // ds]
    _, pred = dijkstra(G, indices=sa, return_predecessors=True)
    path = [sb]
    while path[-1] != sa:
        p = pred[path[-1]]
        if p < 0: raise RuntimeError("no path")
        path.append(p)
    path = path[::-1]
    rr = np.array([p // W for p in path]) * ds; cc = np.array([p % W for p in path]) * ds
    seg = np.hypot(np.diff(rr) * dy / ds, np.diff(cc) * dx / ds)
    dist = np.concatenate([[0], np.cumsum(seg)])
    return rr, cc, dist

def saddle(z, a, b, ds=2):
    """Lowest possible summit on any path a->b (minimax / bottleneck path)."""
    import heapq
    zs = z[::ds, ::ds]; H, W = zs.shape
    sa = (a[0] // ds, a[1] // ds); sb = (b[0] // ds, b[1] // ds)
    best = np.full(zs.shape, np.inf); best[sa] = zs[sa]; pq = [(zs[sa], sa)]
    while pq:
        h, (r, c) = heapq.heappop(pq)
        if (r, c) == sb: break
        if h > best[r, c]: continue
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = r + dr, c + dc
                if 0 <= rr < H and 0 <= cc < W:
                    nh = max(h, zs[rr, cc])
                    if nh < best[rr, cc]:
                        best[rr, cc] = nh; heapq.heappush(pq, (nh, (rr, cc)))
    return float(best[sb])

def analyse(name, c, outdir):
    print(f"== {name}: {c['title']}", flush=True)
    z, geo = mosaic(c["bbox"])
    z = np.where(z < -100, np.nan, z)
    z = np.where(np.isnan(z), np.nanmin(z), z)
    a = to_rc(c["I"][1], c["I"][2], geo); b = to_rc(c["H"][1], c["H"][2], geo)
    rr, cc, dist = route(z, geo, a, b)
    elev = uniform_filter1d(z[rr, cc], 9)
    km = dist / 1000
    # grade over ~1 km windows
    step = max(1, int(round(1000 / max(1, np.median(np.diff(dist))))))
    g = np.zeros_like(elev)
    g[step:] = (elev[step:] - elev[:-step]) / np.maximum(dist[step:] - dist[:-step], 1)
    isum = int(np.argmax(elev))
    climb = elev[isum] - elev[0]; desc = elev[isum] - elev[-1]
    over4 = float(np.sum(np.diff(dist)[np.abs(g[1:]) > 0.04]) / 1000)
    sad = saddle(z, a, b)
    zi, zh = float(z[a]), float(z[b])
    stats = dict(name=name, lowest_pass_m=int(sad), min_climb_m=int(sad - zi), min_descent_m=int(sad - zh),
                 min_grade_km_at_4pct=round((2 * sad - zi - zh) / 40, 1), route_km=round(float(km[-1]), 1), interchange_m=int(elev[0]),
                 summit_m=int(elev[isum]), summit_km=round(float(km[isum]), 1), hub_m=int(elev[-1]),
                 climb_m=int(climb), descent_m=int(desc),
                 min_km_at_4pct=round(float(climb + desc) / 40, 1),
                 km_over_4pct=round(over4, 1), max_1km_grade_pct=round(float(np.max(np.abs(g)) * 100), 1),
                 summit_latlon=(round(float(geo[0] - rr[isum] * geo[2]), 3), round(float(geo[1] + cc[isum] * geo[2]), 3)))
    print(json.dumps(stats), flush=True)

    fig = plt.figure(figsize=(11, 12))
    ax = fig.add_axes([0.05, 0.30, 0.9, 0.65]); ax2 = fig.add_axes([0.08, 0.05, 0.86, 0.18])
    ls = LightSource(azdeg=315, altdeg=40)
    top, left, px = geo
    extent = [left, left + z.shape[1] * px, top - z.shape[0] * px, top]
    vx = (px * 111320 * math.cos(math.radians(top)))
    rgb = ls.shade(z, cmap=plt.cm.gist_earth, blend_mode="soft", vert_exag=1.5, dx=vx, dy=px * 111320)
    ax.imshow(rgb, extent=extent, aspect=1 / math.cos(math.radians(top - z.shape[0] * px / 2)))
    lons = left + cc * px; lats = top - rr * px
    sc = ax.scatter(lons, lats, c=np.clip(np.abs(g) * 100, 0, 6), cmap="plasma", s=4, vmin=0, vmax=6)
    fig.colorbar(sc, ax=ax, fraction=0.03, label="route grade % (1 km avg)")
    for lab, la, lo in [c["I"], c["H"]] + c["marks"]:
        ax.plot(lo, la, "o", color="white", mec="black", ms=7)
        ax.annotate(lab, (lo, la), xytext=(5, 5), textcoords="offset points", color="white",
                    fontsize=10, weight="bold", path_effects=[])
    sl = stats["summit_latlon"]; ax.plot(sl[1], sl[0], "^", color="red", mec="black", ms=10)
    ax.set_title(c["title"] + "\n(sketch route: grade-penalised least-cost path on 90 m DEM, not an alignment)")
    ax2.plot(km, elev, color="saddlebrown"); ax2.fill_between(km, elev, elev.min() - 50, color="tan", alpha=.5)
    ax2.set_xlabel("km from interchange"); ax2.set_ylabel("elevation m"); ax2.grid(alpha=.3)
    ax2.set_title(f"{stats['route_km']} km, climb {stats['climb_m']} m, descent {stats['descent_m']} m, "
                  f"summit {stats['summit_m']} m, km over 4%: {stats['km_over_4pct']}\n"
                  f"lowest possible pass {stats['lowest_pass_m']} m: min climb {stats['min_climb_m']} m, min descent {stats['min_descent_m']} m")
    fig.savefig(os.path.join(outdir, f"terrain-{name}.jpg"), dpi=80)
    plt.close(fig)
    return stats

if __name__ == "__main__":
    outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
    names = sys.argv[2:] or list(CANDIDATES)
    res = [analyse(n, CANDIDATES[n], outdir) for n in names]
    with open(os.path.join(outdir, "stats.json"), "w") as f: json.dump(res, f, indent=1)
