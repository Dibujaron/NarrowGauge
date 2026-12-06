"""Copper branch study: Fort Duchesne - Vernal - Dyer mine. Usage: python copper.py outdir"""
import sys, os, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align import load, route
from ninemile import analyse
BBOX = (40.05, 40.85, -110.15, -109.35)
P = {"Myton": (40.19441, -110.06183), "Fort Duchesne": (40.28802, -109.8546), "Vernal": (40.45552, -109.52876),
     "Dyer": (40.73556, -109.56750)}
LEGS = {"ftd-vernal": ["Fort Duchesne", "Vernal"], "vernal-dyer": ["Vernal", "Dyer"]}
def rc(ll, geo):
    t, l, px = geo; return int(round((t - ll[0]) / px)), int(round((ll[1] - l) / px))
z, geo = load(BBOX, 2); t, l, px = geo
out = {}
for g in (0.04, 0.03):
    for k, (a, b) in LEGS.items():
        t0 = time.time()
        r = route(z, geo, rc(P[a], geo), rc(P[b], geo), g)
        if r is None: print(k, g, "none"); continue
        rr, cc, km, el, ex = r
        _, st = analyse(rr, cc, km, el, geo)
        print(k, g, json.dumps({x: st[x] for x in ("km", "rise_m", "fall_m", "start_m", "end_m", "max_1km_grade_pct")}),
              "excess", round(float(ex.sum())), "heavy>", int((ex > 0).sum()), round(time.time() - t0), "s", flush=True)
        out[f"{k}-{int(g*100)}"] = dict(stats=st, lat=(t - rr * px).round(5).tolist(), lon=(l + cc * px).round(5).tolist(),
                                       km=km.round(3).tolist(), elev=el.round(1).tolist(), excess=ex.round(1).tolist())
os.makedirs(sys.argv[1], exist_ok=True)
json.dump(out, open(os.path.join(sys.argv[1], "copper.json"), "w"))
