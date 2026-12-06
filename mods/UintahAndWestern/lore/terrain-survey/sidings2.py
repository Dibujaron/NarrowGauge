"""Passing-siding candidates ON GRADE. A siding needs (a) a stretch no steeper than gmax_siding so trains can stop and start,
(b) gentle curvature, (c) sidehill not so steep that a second track means a huge cut. Usage: python sidings2.py routes.json key gmax [lo_km hi_km]"""
import json, sys, math
import numpy as np
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, '.')
from align import load
R = json.load(open(sys.argv[1]))[sys.argv[2]]; GS = float(sys.argv[3])
lo_k, hi_k = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (0, 1e9)
BBOX = (39.45, 40.30, -110.90, -109.85)
z, (top, left, px) = load(BBOX, 1)  # 30 m
gy, gx = np.gradient(z, 30.0, 30.0 * math.cos(math.radians(40)) )
terr = np.degrees(np.arctan(np.hypot(gx, gy)))
km = np.array(R["km"]); e = np.array(R["elev"]); la = np.array(R["lat"]); lo = np.array(R["lon"])
k = np.arange(0, km[-1], 0.05); E = uniform_filter1d(np.interp(k, km, e), 9); LA = np.interp(k, km, la); LO = np.interp(k, km, lo)
g = np.abs(np.gradient(E, 50.0))
x = LO * 111.32 * math.cos(math.radians(40)); y = LA * 111.32
h = np.unwrap(np.arctan2(np.gradient(y), np.gradient(x)))
curv = np.abs(np.gradient(uniform_filter1d(h, 5))) * 180 / math.pi
ri = np.clip(((top - LA) / px).astype(int), 0, z.shape[0]-1); ci = np.clip(((LO - left) / px).astype(int), 0, z.shape[1]-1)
side = uniform_filter1d(terr[ri, ci], 5)
ok = (g <= GS) & (curv <= 6) & (side <= 28) & (k >= lo_k) & (k <= hi_k)
i = 0
while i < len(k):
    if ok[i]:
        j = i
        while j < len(k) and ok[j]: j += 1
        L = (j - i) * 0.05
        if L >= 0.4:
            print(f"km {k[i]:6.1f}-{k[j-1]:6.1f} len {L:4.2f} elev {E[(i+j)//2]:5.0f} grade {abs(E[j-1]-E[i])/((j-i)*50)*100:4.2f}% sidehill {side[i:j].mean():4.1f}deg  {LA[(i+j)//2]:.4f},{LO[(i+j)//2]:.4f}")
        i = j
    else: i += 1
