"""Write labels.json (mod folder): the place names src/MapLabels.cs puts on the in-game map.

- Towns and summits: the uw-tp-* areas in Data/Map.json (tools/places_to_map.py), at their positions. Summits are
  sidings, so they get the siding style.
- Sidings: each milestone siding's track (S-sd-<name>-*, tools/siding_to_map.py) at its middle, named from
  src/Progression.cs's Sidings table without " Siding". Skipped where a town of that name is within 2 km (Harper,
  Vernal...), and extensions (-x).
- Yards out on the line (YARDS below), in the siding style, at their middle; on the map once built ("feature").
- No point-of-interest labels (canyons, ridges, rivers; author, 2026-12-13): the towns and sidings tell the story. FEATURES
  below is empty; an entry (text, line, km, off) would put a feature-style label `off` m right of the line at that km.

Styles (size in canvas units, colour) are written here too; the map scales a label by 0.8 at the closest zoom to 32 at
the widest, so a size of 14 is about 450 m tall when zoomed right out.

usage: python tools/map_labels.py
"""
import json, math, os, re
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
M = json.load(open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8')); N = M['graph']['nodes']; S = M['graph']['segments']
STYLES = {'town': {'size': 14, 'color': '#FFFFFF'}, 'feature': {'size': 12, 'color': '#E8D9B0'}, 'siding': {'size': 11, 'color': '#C8C8C8'}}
# sizes: towns 14 (author 2026-12-13: "towns are pretty good"); sidings 7 -> 11 and features 11 -> 12 ("sidings are too little")
FEATURES = []  # (text, line, km, off); was Soldier Creek, Nine Mile Canyon, Gate Canyon, Asphalt Ridge, Uinta Front,
               # Duchesne River, Lake Fork (dropped 2026-12-13: Gate Summit, a siding, read as a feature)
# milestone yards on the line (yard_to_map sites): (text, segment prefix, map feature that shows the label: src/Progression.cs
# <milestone>-works, unlocked when the yard is built; author, 2026-12-28)
YARDS = [('Nine Mile Yard', 'S-yd-ny-', 'uw-sd-ninemile-yard-works')]
SUMMIT = re.compile(r'summit', re.I)

labels = []
towns = {}
for k, a in M['ops']['areas'].items():
    if not k.startswith('uw-tp-'): continue
    x, y, z = a['position']; towns[a['name']] = (x, z)
    labels.append({'text': a['name'], 'style': 'siding' if SUMMIT.search(a['name']) else 'town', 'x': round(x, 1), 'y': round(y, 1), 'z': round(z, 1)})

src = open(os.path.join(ROOT, 'src', 'Progression.cs'), encoding='utf-8').read()
titles = dict(re.findall(r'\("([a-z0-9-]+)", "([^"]+)", "', src))
for name, title in titles.items():
    if name.endswith('-x') or not title.endswith(' Siding'): continue
    text = title[:-len(' Siding')]
    segs = [v for k, v in S.items() if k.startswith(f'S-sd-{name}-')]
    if not segs: continue
    P = np.array([N[n]['position'] for v in segs for n in (v['a'], v['b'])]); x, y, z = P.mean(axis=0)
    if any(t.split()[0] == text.split()[0] and math.dist(p, (x, z)) < 2000 for t, p in towns.items()): continue
    if text in {f[0] for f in FEATURES}: continue                # the canyon's own label says it
    labels.append({'text': text, 'style': 'siding', 'x': round(float(x), 1), 'y': round(float(y), 1), 'z': round(float(z), 1)})

for text, prefix, feature in YARDS:
    P = np.array([N[n]['position'] for k, v in S.items() if k.startswith(prefix) for n in (v['a'], v['b'])]); x, y, z = P.mean(axis=0)
    labels.append({'text': text, 'style': 'siding', 'x': round(float(x), 1), 'y': round(float(y), 1), 'z': round(float(z), 1), 'feature': feature})

for text, line, km, off in FEATURES:
    nodes = sorted(((int(n.rsplit('-', 1)[1]), n) for n in N if n.startswith(f'N-{line}-') and n.rsplit('-', 1)[1].isdigit()))   # station nodes only (split_curves.py adds '<station>x<i>' nodes between them)
    if not nodes: print(f'  {text}: no {line} line'); continue
    st = np.array([s for s, _ in nodes]); j = int(np.clip(np.searchsorted(st, km * 1000), 1, len(st) - 1))
    p0, p1 = np.array(N[nodes[j - 1][1]]['position']), np.array(N[nodes[j][1]]['position'])
    t = (p1 - p0)[[0, 2]]; t /= np.linalg.norm(t); r = np.array([t[1], -t[0]])
    x, z = p0[[0, 2]] + r * off
    labels.append({'text': text, 'style': 'feature', 'x': round(float(x), 1), 'y': round(float(p0[1]), 1), 'z': round(float(z), 1)})

out = {'_doc': 'Written by tools/map_labels.py; read by src/MapLabels.cs once per game load. Edit the styles there.',
       'lift': 30, 'styles': STYLES, 'labels': labels}
json.dump(out, open(os.path.join(ROOT, 'labels.json'), 'w', encoding='utf-8'), indent=1)
from collections import Counter
print(f"{len(labels)} labels: {dict(Counter(l['style'] for l in labels))}")
