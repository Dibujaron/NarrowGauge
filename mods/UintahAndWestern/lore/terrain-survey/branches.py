"""Uinta Basin branch study. Usage: python branches.py <outdir> <gnis-basin.json> [mainline routes.json]"""
import sys, os, json, math, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align import load, route
from ninemile import analyse

BBOX = (39.95, 40.85, -110.60, -109.30)
P = {  # GNIS
    "Myton": (40.19441, -110.06183), "Duchesne": (40.1633, -110.40294), "Roosevelt": (40.29941, -109.98877),
    "Whiterocks": (40.46802, -109.93072), "Fort Duchesne": (40.28802, -109.8546), "Randlett": (40.23275, -109.80766),
    "Ouray": (40.08914, -109.67737), "Bonanza": (40.02108, -109.17735), "Watson": (39.88192, -109.15846),
    "Vernal": (40.45552, -109.52876), "Dyer": (40.73556, -109.56750), "Altamont": (40.3594, -110.28628), "Mountain Home": (40.39912, -110.3885),
    "Moon Lake": (40.56134, -110.49239), "Upalco": (40.27802, -110.21822),
    "Tabiona": (40.35444, -110.71009), "Hanna": (40.40412, -110.76517),   # GNIS populated places
}
# key, title, colour, waypoints (main line junction first)
BR = [   # network as renamed 2026-12-07 (lore session); outputs (system.kml, basin-branches.jpg) not yet regenerated
    ("river", "River Branch: Myton - Duchesne (Theodore) - Tabiona - Hanna", "#ff60ff", ["Myton", "Duchesne", "Tabiona", "Hanna"]),
    ("vernal", "Main line, Vernal Subdivision: Myton - Roosevelt - Fort Duchesne - Vernal - Dyer", "#ff3030", ["Myton", "Roosevelt", "Fort Duchesne", "Vernal", "Dyer"]),
    ("mtnhome", "Mountain Home Branch: Lake Fork Jct - Upalco - Altamont - Mountain Home - Moon Lake", "#60ff60", ["Myton", "Upalco", "Altamont", "Mountain Home", "Moon Lake"]),
]

def to_rc(ll, geo):
    top, left, px = geo
    return int(round((top - ll[0]) / px)), int(round((ll[1] - left) / px))

def main(outdir, gnis, mainline=None):
    os.makedirs(outdir, exist_ok=True)
    z, geo = load(BBOX, 2); top, left, px = geo
    print("dem", z.shape, flush=True)
    res = {}
    for key, title, col, pts in BR:
        t = time.time(); legs = []
        for a, b in zip(pts, pts[1:]):
            r = route(z, geo, to_rc(P[a], geo), to_rc(P[b], geo), 0.04)
            if r is None: print(key, "no route", a, b); legs = None; break
            legs.append(r)
        if legs is None: continue
        rr = np.concatenate([l[0] for l in legs]); cc = np.concatenate([l[1] for l in legs])
        el = np.concatenate([l[3] for l in legs]); ex = np.concatenate([l[4] for l in legs])
        km, off = [], 0
        for l in legs: km.append(l[2] + off); off = km[-1][-1]
        km = np.concatenate(km)
        g, st = analyse(rr, cc, km, el, geo)
        st.update(title=title, excess_total_m=round(float(ex.sum()), 1), via=pts)
        # stops: km of each waypoint
        stops, acc = [(pts[0], 0.0)], 0.0
        for p, l in zip(pts[1:], legs): acc += float(l[2][-1]); stops.append((p, round(acc, 1)))
        st["stops"] = stops
        res[key] = dict(stats=st, color=col, lat=(top - rr * px).round(5).tolist(), lon=(left + cc * px).round(5).tolist(),
                        km=km.round(3).tolist(), elev=el.round(1).tolist())
        print(key, json.dumps({k: st[k] for k in ("km", "rise_m", "fall_m", "start_m", "end_m", "max_1km_grade_pct", "excess_total_m", "stops")}),
              round(time.time() - t), "s", flush=True)
    json.dump(res, open(os.path.join(outdir, "branches.json"), "w"))

    gn = json.load(open(gnis))
    fig, ax = plt.subplots(figsize=(16, 10))
    asp = 1 / math.cos(math.radians((BBOX[0] + BBOX[1]) / 2))
    rgb = LightSource(315, 40).shade(z, cmap=plt.cm.gist_earth, blend_mode="soft", vert_exag=2, dx=px * 111320 / asp, dy=px * 111320)
    ext = [left, left + z.shape[1] * px, top - z.shape[0] * px, top]
    ax.imshow(rgb, extent=ext, aspect=asp)
    if mainline:
        m = json.load(open(mainline))["free-4"]
        ax.plot(m["lon"], m["lat"], color="white", lw=3.5, path_effects=[pe.Stroke(linewidth=5, foreground="black"), pe.Normal()],
                label="Main line from Wellington (Nine Mile route)")
    for key, r in res.items():
        st = r["stats"]
        ax.plot(r["lon"], r["lat"], color=r["color"], lw=2.5, path_effects=[pe.Stroke(linewidth=3.7, foreground="black"), pe.Normal()],
                label=f"{st['title']} ({st['km']} km)")
    seen = set()
    for f in gn:
        if f["cls"] == "Populated Place" and f["name"] not in seen and ext[0] < f["lon"] < ext[1] and ext[2] < f["lat"] < ext[3]:
            seen.add(f["name"])
            ax.plot(f["lon"], f["lat"], "o", color="white", mec="black", ms=4)
            ax.annotate(f["name"], (f["lon"], f["lat"]), xytext=(3, 3), textcoords="offset points", fontsize=7, color="white",
                        path_effects=[pe.withStroke(linewidth=2, foreground="black")])
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("Uinta Basin lines (copper premise) (60 m DEM, 4% / curvature-limited least-cost paths). The Uinta Mountains rise along the top edge.")
    fig.savefig(os.path.join(outdir, "basin-branches.jpg"), dpi=85, bbox_inches="tight", pil_kwargs={"quality": 85})

if __name__ == "__main__":
    main(*sys.argv[1:])
