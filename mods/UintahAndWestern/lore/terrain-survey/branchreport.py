"""Stations, stats, KML and maps for the located basin lines (branchline.py output).
usage: python branchreport.py   -> branches/branches.kml, branches/<key>.jpg, table on stdout"""
import json, math, os, subprocess, sys
import numpy as np
import dem
from branchline import LINES, TOWNS
HERE = os.path.dirname(os.path.abspath(__file__))
plan = json.load(open(os.path.join(HERE, '..', 'myton', 'plan.json')))
pl = lambda P: float(np.sum(np.linalg.norm(np.diff(np.asarray(P), axis=0), axis=1)))
kml = ['<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>U&amp;W basin lines (located 2026-12-08)</name>',
       '<Style id="l"><LineStyle><color>ff3030ff</color><width>3</width></LineStyle></Style>']
for key, (name, stops) in LINES.items():
    d = json.load(open(os.path.join(HERE, 'branches', key + '-located.json')))
    x, z, r, g = (np.array(d[k], float) for k in ('x', 'z', 'rail', 'ground')); ds = d['ds']
    tr = next(t for t in plan['tracks'] if t['name'].startswith(name)); P = np.array(tr.get('pts') or tr.get('points') or tr.get('xy'))
    off = pl(P) + float(np.hypot(*P[0])) if key != 'mtnhome' else pl(P) + 1252   # km 0 = Myton depot (plan); Mountain Home via Lake Fork Jct
    K = off / 1000 + np.arange(len(x)) * ds / 1000
    gr = np.abs(np.diff(r)) / ds; h = r - g
    print(f'\n### {name}: {K[-1]:.1f} km from Myton, {r[0]:.0f} -> {r[-1]:.0f} m, max grade {gr.max()*100:.1f}%, '
          f'over 3%: {np.sum(gr > .03) * ds / 1000:.1f} km, max cut {-h.min():.0f} m, max fill {h.max():.0f} m\n')
    print('| km | Elev | Place |\n|---|---|---|')
    print(f'| {K[0]:.1f} | {r[0]:,.0f} m | edge of the Myton test map (plan track ends) |')
    for t in stops:
        if not isinstance(t, str): continue
        tx, tz = dem.xy(*TOWNS[t]); i = int(np.argmin(np.hypot(x - tx, z - tz)))
        print(f'| {K[i]:.1f} | {r[i]:,.0f} m | {t} ({np.hypot(x[i] - tx, z[i] - tz):.0f} m from the GNIS point) |')
    # summits / grade breaks every 10 km
    la, lo = dem.latlon(x, z)
    kml.append(f'<Placemark><name>{name} (located)</name><styleUrl>#l</styleUrl><LineString><tessellate>1</tessellate><coordinates>'
               + ' '.join(f'{b:.6f},{a:.6f}' for a, b in zip(la[::2], lo[::2])) + '</coordinates></LineString></Placemark>')
    subprocess.run([sys.executable, 'branchplot.py', os.path.join('branches', key + '-located.json'), os.path.join('branches', key + '.jpg')],
                   cwd=HERE, check=True, capture_output=True)
kml.append('</Document></kml>'); open(os.path.join(HERE, 'branches', 'branches.kml'), 'w', encoding='utf-8').write('\n'.join(kml))
