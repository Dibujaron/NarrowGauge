"""Nine Mile corridor alignment study. Usage: python ninemile.py <outdir> <gnis.json>"""
import sys, os, json, math, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align import load, route

BBOX = (39.45, 40.30, -110.90, -109.85)
P = {  # GNIS coordinates
    "Wellington": (39.54247, -110.73545), "Myton": (40.19441, -110.06183), "Duchesne": (40.1633, -110.40294),
    "Nine Mile Fill": (39.75408, -110.54238), "Gate Canyon mouth": (39.81015, -110.24856),
}
SCEN = [
    ("free-4", "Wellington to Myton, free, 4% max", "#ff3030", ["Wellington", "Myton"], 0.04),
    ("free-3", "Wellington to Myton, free, 3% max", "#30c0ff", ["Wellington", "Myton"], 0.03),
    ("road-4", "Historic road: Soldier Cr - Nine Mile - Gate Canyon - Myton, 4%", "#ffd000",
     ["Wellington", "Nine Mile Fill", "Gate Canyon mouth", "Myton"], 0.04),
    ("duch-4", "Wellington to Duchesne, free, 4% max", "#ff60ff", ["Wellington", "Duchesne"], 0.04),
]
LABEL = {"Populated Place", "Gap", "Crossing"}
LABEL_NAMES = {"Nine Mile Creek", "Minnie Maud Creek", "Soldier Creek", "Gate Canyon", "Argyle Canyon",
               "Wells Draw", "Price River", "Duchesne River", "Anthro Mountain", "Mount Bartles",
               "Argyle Ridge", "Minnie Maud Ridge", "Nine Mile Fill", "Sand Wash Ferry", "Castle Peak",
               "Pleasant Valley", "Flat Iron Mesa", "Gray Head Peak", "Steamboat Mountain"}

def to_rc(ll, geo):
    top, left, px = geo
    return int(round((top - ll[0]) / px)), int(round((ll[1] - left) / px))

def analyse(rr, cc, km, el, geo):
    top, left, px = geo
    e = uniform_filter1d(el, 5)
    # 1 km grade
    g = np.zeros_like(e)
    for i in range(len(km)):
        j = np.searchsorted(km, km[i] - 1.0)
        if km[i] - km[j] > 0.5: g[i] = (e[i] - e[j]) / ((km[i] - km[j]) * 1000)
    # summits: local maxima with >= 60 m prominence along the route
    peaks = []
    for i in range(1, len(e) - 1):
        lo, hi = max(0, i - 200), min(len(e), i + 200)
        if e[i] == e[lo:hi].max():
            if e[i] - e[:i + 1].min() > 60 and e[i] - e[i:].min() > 60:
                if not peaks or km[i] - peaks[-1][0] > 3:
                    peaks.append((round(float(km[i]), 1), int(e[i]), round(top - rr[i] * px, 3), round(left + cc[i] * px, 3)))
    rise = float(np.sum(np.clip(np.diff(e), 0, None))); fall = float(np.sum(np.clip(-np.diff(e), 0, None)))
    return g, dict(km=round(float(km[-1]), 1), rise_m=int(rise), fall_m=int(fall), start_m=int(e[0]), end_m=int(e[-1]),
                   max_1km_grade_pct=round(float(np.abs(g).max() * 100), 2),
                   km_at_or_over_3pct=round(float(np.sum(np.diff(km)[np.abs(g[1:]) >= 0.029])), 1),
                   summits=peaks)

def main(outdir, gnis_path):
    os.makedirs(outdir, exist_ok=True)
    t = time.time(); z, geo = load(BBOX, 2); print("dem", z.shape, round(time.time() - t), "s", flush=True)
    top, left, px = geo
    results = {}
    for key, title, col, pts, gmax in SCEN:
        t = time.time(); legs = []
        for a, b in zip(pts, pts[1:]):
            r = route(z, geo, to_rc(P[a], geo), to_rc(P[b], geo), gmax)
            if r is None: print(key, "no route", a, b); legs = None; break
            legs.append(r)
        if legs is None: continue
        rr = np.concatenate([l[0] for l in legs]); cc = np.concatenate([l[1] for l in legs])
        el = np.concatenate([l[3] for l in legs]); ex = np.concatenate([l[4] for l in legs]); km = [];
        off = 0
        for l in legs: km.append(l[2] + off); off = km[-1][-1]
        km = np.concatenate(km)
        g, st = analyse(rr, cc, km, el, geo)
        # heavy-work spots: >= 8 m of over-limit height within a 1 km window
        spots = []
        for i in range(len(km)):
            j = np.searchsorted(km, km[i] - 1.0)
            if ex[j:i + 1].sum() >= 8 and (not spots or km[i] - spots[-1][0] > 1.5):
                spots.append((round(float(km[i]), 1), round(float(ex[j:i + 1].sum()), 1),
                              round(top - rr[i] * px, 4), round(left + cc[i] * px, 4)))
        st.update(excess_total_m=round(float(ex.sum()), 1), heavy_spots=spots)
        st.update(title=title, gmax=gmax)
        results[key] = dict(stats=st, lat=(top - rr * px).round(5).tolist(), lon=(left + cc * px).round(5).tolist(),
                            km=km.round(3).tolist(), elev=el.round(1).tolist(), grade=g.round(4).tolist(), color=col)
        print(key, json.dumps(st), round(time.time() - t), "s", flush=True)
    json.dump(results, open(os.path.join(outdir, "routes.json"), "w"))

    gn = json.load(open(gnis_path))
    # overview map
    fig, ax = plt.subplots(figsize=(14, 12))
    ls = LightSource(azdeg=315, altdeg=40)
    dx = px * 111320 * math.cos(math.radians(top - z.shape[0] * px / 2))
    rgb = ls.shade(z, cmap=plt.cm.gist_earth, blend_mode="soft", vert_exag=2, dx=dx, dy=px * 111320)
    ext = [left, left + z.shape[1] * px, top - z.shape[0] * px, top]
    ax.imshow(rgb, extent=ext, aspect=1 / math.cos(math.radians(top - z.shape[0] * px / 2)))
    for key, R in results.items():
        ax.plot(R["lon"], R["lat"], color=R["color"], lw=2, label=R["stats"]["title"] + f" ({R['stats']['km']} km)")
        for s in R["stats"]["summits"]:
            ax.plot(s[3], s[2], "^", color=R["color"], mec="black", ms=9)
        for s in R["stats"]["heavy_spots"]:
            ax.plot(s[3], s[2], "X", color=R["color"], mec="black", ms=10)
    seen = set()
    for f in gn:
        if (f["cls"] in LABEL or f["name"] in LABEL_NAMES) and f["name"] not in seen:
            if not (ext[0] < f["lon"] < ext[1] and ext[2] < f["lat"] < ext[3]): continue
            seen.add(f["name"])
            pop = f["cls"] == "Populated Place"
            ax.plot(f["lon"], f["lat"], "o" if pop else "x", color="white", mec="black", ms=4 if pop else 5)
            ax.annotate(f["name"], (f["lon"], f["lat"]), xytext=(3, 3), textcoords="offset points",
                        fontsize=7 if pop else 7, color="white" if pop else "#ffffa0", style=None if pop else "italic",
                        path_effects=[pe.withStroke(linewidth=2, foreground="black")])
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title("Nine Mile corridor: grade- and curvature-limited alignment options (60 m DEM)\n"
                 "triangles = summits; X = heavy cut/fill, tunnel or loop needed; stream labels sit at stream mouths; sketch quality, not survey")
    fig.savefig(os.path.join(outdir, "ninemile-overview.jpg"), dpi=90, bbox_inches="tight", pil_kwargs={"quality": 85})
    plt.close(fig)
    # profiles
    fig, axs = plt.subplots(len(results), 1, figsize=(13, 3.2 * len(results)), sharex=True)
    for ax, (key, R) in zip(np.atleast_1d(axs), results.items()):
        st = R["stats"]
        ax.plot(R["km"], R["elev"], color="saddlebrown")
        ax.fill_between(R["km"], R["elev"], min(R["elev"]) - 50, color="tan", alpha=.5)
        ax2 = ax.twinx(); ax2.plot(R["km"], np.abs(R["grade"]) * 100, color=R["color"], lw=.8, alpha=.8)
        ax2.set_ylim(0, 8); ax2.set_ylabel("grade %")
        for s in st["summits"]:
            ax.annotate(f"{s[1]} m", (s[0], s[1]), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=8)
        ax.set_title(f"{st['title']}: {st['km']} km, rise {st['rise_m']} m, fall {st['fall_m']} m, "
                     f"max 1 km grade {st['max_1km_grade_pct']}%, {st['km_at_or_over_3pct']} km at 3%+", fontsize=10)
        ax.set_ylabel("m"); ax.grid(alpha=.3)
    np.atleast_1d(axs)[-1].set_xlabel("km from Wellington")
    fig.tight_layout(); fig.savefig(os.path.join(outdir, "ninemile-profiles.jpg"), dpi=80, pil_kwargs={"quality": 85})

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
