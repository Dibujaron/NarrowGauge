"""Locate the basin lines (River Branch, Vernal Subdivision, Mountain Home Branch) with the main
line's tools: trace.py (follow legs town to town) -> fit.py (tangents and curves) ->
locate.py --fixed (grade line). Off the game tiles, so on the 30 m Copernicus DEM (gameground
falls back to it); the drainage box covers the basin.

Each line starts where the Myton track plan (lore/myton/plan.json) leaves it at the edge of
the test map, on that track's heading.

usage: python branchline.py river|vernal|mtnhome [--only-trace] [extra trace.py args]
Writes branches/<key>-trace.json, -fit.json, -located.json.
"""
import json, math, os, subprocess, sys
import numpy as np
import dem
HERE = os.path.dirname(os.path.abspath(__file__))
TOWNS = {  # GNIS populated places
    "Duchesne": (40.1633, -110.40294), "Roosevelt": (40.29941, -109.98877), "Fort Duchesne": (40.28802, -109.8546),
    "Vernal": (40.45552, -109.52876), "Dyer": (40.73556, -109.56750), "Altamont": (40.3594, -110.28628),
    "Mountain Home": (40.39912, -110.3885), "Moon Lake": (40.56134, -110.49239), "Upalco": (40.27802, -110.21822),
    "Tabiona": (40.35444, -110.71009), "Hanna": (40.40412, -110.76517),
}
LINES = {  # plan track it continues, then towns
    "river": ("River Branch", ["Duchesne", "Tabiona", "Hanna"]),
    # Above Vernal: up Ashley Valley to the foot of the Uinta front (Brush Creek), then the front
    # at a fixed 3.5% (contouring round the side canyons, as the Gate Canyon climb; no
    # switchbacks), then across the plateau. Foot and top from the old sketch route (system.kml).
    "vernal": ("Vernal Subdivision", ["Roosevelt", "Fort Duchesne", "Vernal", (49191, 44141, None, 'f'),
                                      (40326, 50376, None, '0.035'), "Dyer"]),
    # Variant for comparison: to Vernal over Asphalt Ridge (summit 1,748 m on the old sketch,
    # 40.416 N 109.584 W), the way the lore draws it; the free trace goes round the ridge's east end.
    "vernal-ridge": ("Vernal Subdivision", ["Roosevelt", "Fort Duchesne", (40.416, -109.584, 'll', 'f'), "Vernal"]),
    "mtnhome": ("Mountain Home Branch", ["Upalco", "Altamont", "Mountain Home", "Moon Lake"]),
}
DRAIN_BOX = "-70000,-15000,55000,70000"

def ground(x, z):
    from gameground import Ground
    G = Ground(x - 300, z - 300, x + 300, z + 300, res=10, smooth=40)
    return float(G(np.array([x]), np.array([z]))[0])

def main():
    key = sys.argv[1]; extra = [v for v in sys.argv[2:] if v != '--only-trace']
    name, towns = LINES[key]
    plan = json.load(open(os.path.join(HERE, '..', 'myton', 'plan.json')))
    tr = next(t for t in plan['tracks'] if t['name'].startswith(name))
    pts = np.array(tr.get('pts') or tr.get('points') or tr.get('xy'))
    x0, z0 = pts[-1]; d = pts[-1] - pts[-6]; h0 = math.degrees(math.atan2(d[1], d[0]))
    os.makedirs(os.path.join(HERE, 'branches'), exist_ok=True)
    out = os.path.join('branches', key)
    args = [sys.executable, 'trace.py', '--gmax', '0.04', '--gres', '10', '--off-cost', '0', '--chan-area', '10',
            '--drain-box', DRAIN_BOX, '--drain-fill', f'--start={x0:.1f},{z0:.1f},{ground(x0, z0):.1f},{h0:.1f}']
    for t in towns:
        if isinstance(t, str): x, z = dem.xy(*TOWNS[t]); e, mode = None, 'f'
        elif t[2] == 'll': (x, z), e, mode = dem.xy(t[0], t[1]), None, t[3]
        else: x, z, e, mode = t
        args.append(f'--leg={x:.0f},{z:.0f},{ground(x, z) if e is None else e:.1f}@{mode}')
    args += extra + ['--out', out + '-trace']
    print(' '.join(args[1:]), flush=True)
    subprocess.run(args, cwd=HERE, check=True)
    if '--only-trace' in sys.argv: return
    subprocess.run([sys.executable, 'fit.py', out + '-trace.json', '--tol', '12', '--splice-trace', '25', '--out', out + '-fit'], cwd=HERE, check=True)
    t = json.load(open(os.path.join(HERE, out + '-trace.json')))
    subprocess.run([sys.executable, 'locate.py', 'x', '--ground', 'game', '--init', out + '-fit.json', '--fixed', '--gmax', '0.04', '--ds', '25',
                    '--cap', '15', '--cut-cap', '1e9', '--cut-deep', '10', '--cut-k', '10', '--fill-max', '42', '--gpen', '0.02:60,0.03:150',
                    '--curv', '0', '--rmin', '55', '--rpen', '0', '--start-z', str(t['rail'][0]), '--end-z', str(t['rail'][-1]),
                    '--out', out + '-located'], cwd=HERE, check=True)

if __name__ == '__main__': main()
