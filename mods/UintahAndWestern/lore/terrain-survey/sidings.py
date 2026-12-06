"""Find level stretches (siding candidates) along a route. Usage: python sidings.py routes.json key gnis.json [gnis2.json]"""
import json, sys, math
import numpy as np
from scipy.ndimage import uniform_filter1d
R = json.load(open(sys.argv[1]))[sys.argv[2]]
G = []
for p in sys.argv[3:]: G += json.load(open(p))
km = np.array(R["km"]); e = np.array(R["elev"]); la = np.array(R["lat"]); lo = np.array(R["lon"])
# resample to 50 m
k = np.arange(0, km[-1], 0.05); E = np.interp(k, km, e); LA = np.interp(k, km, la); LO = np.interp(k, km, lo)
E = uniform_filter1d(E, 9)   # ~450 m smoothing
g = np.gradient(E, 50.0)
# curvature: heading change per 50 m
x = LO * 111.32 * math.cos(math.radians(40)); y = LA * 111.32
h = np.unwrap(np.arctan2(np.gradient(y), np.gradient(x)))
curv = np.abs(np.gradient(uniform_filter1d(h, 5))) * 180 / math.pi  # deg per 50 m
ok = (np.abs(g) <= 0.012)
runs, i = [], 0
while i < len(k):
    if ok[i]:
        j = i
        while j < len(k) and ok[j]: j += 1
        L = (j - i) * 0.05
        if L >= 0.5: runs.append((i, j, L))
        i = j
    else: i += 1
def near(lat, lon):
    best = None
    for f in G:
        if f["cls"] in ("Populated Place", "Stream", "Valley", "Gap", "Summit", "Spring", "Flat", "Bench", "Crossing"):
            d = math.hypot((f["lat"] - lat) * 111.3, (f["lon"] - lon) * 85.3)
            if best is None or d < best[0]: best = (d, f["name"], f["cls"])
    return best
for i, j, L in runs:
    m = (i + j) // 2
    d, n, c = near(LA[m], LO[m])
    print(f"km {k[i]:6.1f}-{k[j-1]:6.1f}  len {L:4.1f} km  elev {E[m]:5.0f}  avg grade {abs(E[j-1]-E[i])/max(1,(j-i)*50)*100:4.2f}%  maxcurve {curv[i:j].max():4.1f} deg/50m  at {LA[m]:.4f},{LO[m]:.4f}  near {n} ({c}, {d:.1f} km)")
