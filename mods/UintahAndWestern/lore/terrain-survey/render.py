"""Re-render Nine Mile overview (overlap-safe) and 30 m close-ups comparing 3% vs 4%.
Usage: python render.py <routes.json> <gnis.json> <outdir>"""
import sys, os, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align import load

R = json.load(open(sys.argv[1])); GN = json.load(open(sys.argv[2])); OUT = sys.argv[3]
ORDER = ["duch-4", "road-4", "free-3", "free-4"]          # bottom to top
WIDTH = {"duch-4": 7, "road-4": 5, "free-3": 3, "free-4": 1.6}
POP = {"Populated Place", "Gap", "Crossing"}
NAMED = {"Nine Mile Creek", "Minnie Maud Creek", "Soldier Creek", "Gate Canyon", "Argyle Canyon", "Argyle Creek",
         "Wells Draw", "Price River", "Duchesne River", "Anthro Mountain", "Mount Bartles", "Argyle Ridge",
         "Minnie Maud Ridge", "Nine Mile Fill", "Sand Wash Ferry", "Castle Peak", "Pleasant Valley", "Flat Iron Mesa",
         "Gray Head Peak", "Steamboat Mountain", "Sheep Canyon"}

def basemap(ax, bbox, block, vex, contours=None):
    z, geo = load(bbox, block)
    top, left, px = geo
    asp = 1 / math.cos(math.radians((bbox[0] + bbox[1]) / 2))
    dx = px * 111320 / asp
    rgb = LightSource(315, 40).shade(z, cmap=plt.cm.gist_earth, blend_mode="soft", vert_exag=vex, dx=dx, dy=px * 111320)
    ext = [left, left + z.shape[1] * px, top - z.shape[0] * px, top]
    ax.imshow(rgb, extent=ext, aspect=asp)
    if contours:
        ys = np.linspace(top, ext[2], z.shape[0]); xs = np.linspace(left, ext[1], z.shape[1])
        cs = ax.contour(xs, ys, z, levels=np.arange(1500, 2600, contours), colors="k", linewidths=.3, alpha=.5)
        ax.clabel(cs, cs.levels[::2], fontsize=6, fmt="%d m")
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    return ext

def labels(ax, ext, fs=7):
    seen = set()
    for f in GN:
        if (f["cls"] in POP or f["name"] in NAMED) and f["name"] not in seen and ext[0] < f["lon"] < ext[1] and ext[2] < f["lat"] < ext[3]:
            seen.add(f["name"]); pop = f["cls"] == "Populated Place"
            ax.plot(f["lon"], f["lat"], "o" if pop else "x", color="white", mec="black", ms=4)
            ax.annotate(f["name"], (f["lon"], f["lat"]), xytext=(3, 3), textcoords="offset points", fontsize=fs,
                        color="white" if pop else "#ffffa0", style="normal" if pop else "italic",
                        path_effects=[pe.withStroke(linewidth=2, foreground="black")])

def routes(ax, keys, kmlabels=False, ext=None):
    for k in [k for k in ORDER if k in keys]:
        r = R[k]; st = r["stats"]
        ax.plot(r["lon"], r["lat"], color=r["color"], lw=WIDTH[k], solid_capstyle="round",
                label=f"{st['title']} ({st['km']} km)", path_effects=[pe.Stroke(linewidth=WIDTH[k] + 1.2, foreground="black"), pe.Normal()])
        for s in st["heavy_spots"]:
            ax.plot(s[3], s[2], "X", color=r["color"], mec="black", ms=11)
        for s in st["summits"]:
            ax.plot(s[3], s[2], "^", color=r["color"], mec="black", ms=10)
        if kmlabels:
            km = np.array(r["km"]); la = np.array(r["lat"]); lo = np.array(r["lon"])
            for m in range(0, int(km[-1]) + 1):
                i = np.searchsorted(km, m)
                if i < len(km) and ext[0] < lo[i] < ext[1] and ext[2] < la[i] < ext[3]:
                    ax.plot(lo[i], la[i], ".", color="black", ms=3)
                    if m % 2 == 0:
                        ax.annotate(f"{m}", (lo[i], la[i]), xytext=(4, -4), textcoords="offset points", fontsize=6,
                                    color=r["color"], path_effects=[pe.withStroke(linewidth=2, foreground="black")])

# overview
fig, ax = plt.subplots(figsize=(14, 12))
ext = basemap(ax, (39.45, 40.30, -110.90, -109.85), 2, 2)
routes(ax, R.keys()); labels(ax, ext)
ax.legend(loc="lower right", fontsize=9)
ax.set_title("Nine Mile corridor: alignment options (60 m DEM). Overlapping routes are drawn thinner on top.\n"
             "triangles = summits; X = heavy cut/fill, tunnel or loop needed; stream labels sit at stream mouths")
fig.savefig(os.path.join(OUT, "ninemile-overview.jpg"), dpi=90, bbox_inches="tight", pil_kwargs={"quality": 85})
plt.close(fig)

# close-ups at 30 m: 3% vs 4%
ZOOMS = [("soldier", "Upper Soldier Creek and the summit", (39.655, 39.775, -110.675, -110.50)),
         ("ninemile", "Head of Nine Mile Canyon (3% only spots)", (39.735, 39.805, -110.56, -110.43)),
         ("gate", "Gate Canyon mouth and climb", (39.785, 39.895, -110.30, -110.15))]
for key, title, bb in ZOOMS:
    fig, ax = plt.subplots(figsize=(12, 10))
    ext = basemap(ax, bb, 1, 3, contours=20)
    routes(ax, ["free-3", "free-4"], kmlabels=True, ext=ext); labels(ax, ext, fs=8)
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title(f"{title}: 3% (cyan, wide) vs 4% (red, thin), 30 m DEM, 20 m contours\n"
                 "small numbers = km from Wellington; X = heavy-work spot")
    fig.savefig(os.path.join(OUT, f"ninemile-zoom-{key}.jpg"), dpi=90, bbox_inches="tight", pil_kwargs={"quality": 85})
    plt.close(fig)
print("done")
