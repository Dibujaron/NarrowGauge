"""Locate the logging lines (lore/logging/lines.json) on game ground: hand-laid PIs (true circular
arcs, hand.py) -> grade line fitted by locate.py --fixed on the pristine game tiles, at the line's
ruling grade, from a pinned start height (the junction node's rail) -> a line JSON that
tools/mainline_to_map.py --line takes (x, z, rail, ground, km, pi).

usage: python lore/logging/locate_lines.py [NAME ...]     (default: every line)
Writes lore/logging/lines/NAME.json and prints cut/fill and grade.
"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '..', 'terrain-survey')
OUT = os.path.join(HERE, 'lines'); os.makedirs(OUT, exist_ok=True)
spec = json.load(open(os.path.join(HERE, 'lines.json')))
names = sys.argv[1:] or list(spec['lines'])
for n in names:
    L = spec['lines'][n]
    P = L['pis']; R = L.get('radius', 80)
    txt = os.path.join(OUT, n + '.txt')
    with open(txt, 'w') as f:
        for p in P: f.write(f'{p[0]} {p[1]} {p[2] if len(p) > 2 else R}\n')
    hand = os.path.join(OUT, n + '-hand')
    subprocess.run([sys.executable, os.path.join(TS, 'hand.py'), txt, '--out', hand + '.json', '--radius', str(R)], check=True, cwd=TS)
    if L.get('level'):                    # a short level track (a switchback tail): no grade fit
        h = json.load(open(hand + '.json')); x, z = np.array(h['x']), np.array(h['z'])
        s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
        sys.path.insert(0, TS); from gameground import Ground
        G = Ground(x.min() - 50, z.min() - 50, x.max() + 50, z.max() + 50, res=5); g = G(x, z)
        rail = (L['start_z'] + L.get('grade', 0.0) * s).round(2)
        json.dump({'x': h['x'], 'z': h['z'], 'rail': rail.tolist(), 'ground': np.round(g, 2).tolist(), 'km': (s / 1000).round(4).tolist(),
                   'pi': [[p[0], p[1], 0.0] for p in P], 'name': L.get('name', n)}, open(os.path.join(OUT, n + '.json'), 'w'))
        print(f'{n}: {s[-1]:.0f} m level-ish, rail - ground {(rail - g).min():+.1f}..{(rail - g).max():+.1f} m'); continue
    if 'end_grade' in L:
        h = json.load(open(hand + '.json')); Lh = float(np.sum(np.hypot(np.diff(h['x']), np.diff(h['z']))))
        L['end_z'] = round(L['start_z'] + L['end_grade'] * Lh, 2)
    loc = os.path.join(OUT, n + '-loc')
    args = [sys.executable, os.path.join(TS, 'locate.py'), 'x', '--init', hand + '.json', '--ground', 'game',
            '--gmax', str(L.get('ruling', 0.04)), '--rmin', str(min(R, 60)), '--out', loc, '--comp', '0.0']
    args += (['--pis', '--steps', L['steps'], '--clear', '20'] if L.get('steps') else ['--fixed', '--steps', ''])
    if 'start_z' in L: args += ['--start-z', str(L['start_z'])]
    if 'end_z' in L: args += ['--end-z', str(L['end_z'])]
    r = subprocess.run(args, cwd=TS, capture_output=True, text=True); print(r.stdout[-900:], r.stderr[-1500:])
    d = json.load(open(loc + '.json')); h = json.load(open(hand + '.json'))
    x, z = np.array(d['x']), np.array(d['z']); s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
    P2 = d.get('pi') or [list(p) + [R] for p in P]
    pis = [[p[0], p[1], 0.0 if i in (0, len(P2) - 1) else float(p[2] if len(p) > 2 else R)] for i, p in enumerate(P2)]
    out = {'x': d['x'], 'z': d['z'], 'rail': d['rail'], 'ground': d['ground'], 'km': (s / 1000).round(4).tolist(), 'pi': pis,
           'name': L.get('name', n)}
    json.dump(out, open(os.path.join(OUT, n + '.json'), 'w'))
    hh = np.array(d['rail']) - np.array(d['ground']); gr = np.diff(d['rail']) / np.maximum(np.diff(s), 1e-6)
    print(f'{n}: {s[-1]:.0f} m, rail {d["rail"][0]:.1f} -> {d["rail"][-1]:.1f}, max grade {100*np.abs(gr).max():.2f}%, '
          f'max fill {hh.max():.1f} m, max cut {-hh.min():.1f} m')
