"""Curve radius check along routes (3-point circle over ~span m). Usage: python curves.py file.json [file2.json]"""
import json, sys, math
import numpy as np
SPAN = 120.0
def radii(r):
    km = np.array(r["km"]); la = np.array(r["lat"]); lo = np.array(r["lon"])
    k = np.arange(0, km[-1], 0.02)
    x = np.interp(k, km, lo) * 111320 * math.cos(math.radians(40)); y = np.interp(k, km, la) * 111320
    n = int(SPAN / 20)
    from scipy.ndimage import uniform_filter1d
    x = uniform_filter1d(x, 3); y = uniform_filter1d(y, 3)
    R = np.full(len(k), np.inf)
    for i in range(n, len(k) - n):
        ax, ay, bx, by, cx, cy = x[i-n], y[i-n], x[i], y[i], x[i+n], y[i+n]
        a = math.hypot(bx-cx, by-cy); b = math.hypot(ax-cx, ay-cy); c = math.hypot(ax-bx, ay-by)
        area = abs((bx-ax)*(cy-ay) - (cx-ax)*(by-ay)) / 2
        if area > 1e-6: R[i] = a*b*c / (4*area)
    return k, R
for path in sys.argv[1:]:
    for key, r in json.load(open(path)).items():
        k, R = radii(r)
        deg = lambda rad: 5729.65 / (rad / 0.3048)
        tight = R < 76; vt = R < 44
        # cluster
        spots, i = [], 0
        while i < len(k):
            if tight[i]:
                j = i
                while j < len(k) and tight[j]: j += 1
                spots.append((round(k[i], 1), int(R[i:j].min()))); i = j
            else: i += 1
        print(f"{r['stats']['title'][:55]:55s} min R {int(R.min()):4d} m ({deg(R.min()):5.1f} deg)  "
              f"km <76 m: {tight.sum()*0.02:4.1f}  km <44 m: {vt.sum()*0.02:4.1f}  spots<76m: {spots[:12]}")
