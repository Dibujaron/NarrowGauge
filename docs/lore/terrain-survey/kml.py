"""Combine route JSON files into one KML. Usage: python kml.py out.kml name file.json[:key,key] ..."""
import json, sys
def col(h): h = h.lstrip('#'); return 'ff' + h[4:6] + h[2:4] + h[0:2]
out = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>', f'<name>{sys.argv[2]}</name>',
       '<description>Grade- and curvature-limited least-cost paths on a 60 m Copernicus DEM. Sketches, not surveys.</description>']
for arg in sys.argv[3:]:
    path, _, keys = arg.partition(':'); R = json.load(open(path))
    for key in (keys.split(',') if keys else R):
        r = R[key]; st = r['stats']; sid = key.replace(' ', '_')
        out.append(f'<Style id="{sid}"><LineStyle><color>{col(r["color"])}</color><width>3</width></LineStyle></Style>')
        out.append(f'<Folder><name>{st["title"]} ({st["km"]} km)</name>')
        n = max(1, len(r['lat']) // 1500)
        coords = ' '.join(f'{lo},{la}' for la, lo in zip(r['lat'][::n] + [r['lat'][-1]], r['lon'][::n] + [r['lon'][-1]]))
        out.append(f'<Placemark><name>{st["title"]}</name><styleUrl>#{sid}</styleUrl><LineString><tessellate>1</tessellate><coordinates>{coords}</coordinates></LineString></Placemark>')
        for s in st.get('summits', []):
            out.append(f'<Placemark><name>Summit {s[1]} m (km {s[0]})</name><Point><coordinates>{s[3]},{s[2]}</coordinates></Point></Placemark>')
        for s in st.get('heavy_spots', []):
            out.append(f'<Placemark><name>Heavy work km {s[0]} ({s[1]} m over limit)</name><Point><coordinates>{s[3]},{s[2]}</coordinates></Point></Placemark>')
        out.append('</Folder>')
out.append('</Document></kml>')
open(sys.argv[1], 'w').write('\n'.join(out))
