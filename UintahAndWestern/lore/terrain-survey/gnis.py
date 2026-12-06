"""Fetch USGS GNIS (National Map gazetteer) features in a bbox -> JSON list.
Usage: python gnis.py lon0 lat0 lon1 lat1 out.json"""
import json, sys, urllib.request, urllib.parse

BASE = "https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer/{}/query"
LAYERS = {3: "populated", 5: "landform", 6: "stream", 7: "hydro", 10: "crossing",
          12: "hist-cultural", 13: "hist-hydro", 14: "hist-physical"}

def fetch(layer, bbox):
    out, offset = [], 0
    while True:
        q = dict(where="1=1", geometry=",".join(map(str, bbox)), geometryType="esriGeometryEnvelope",
                 inSR=4326, outSR=4326, outFields="gaz_name,gaz_featureclass,county_name",
                 resultOffset=offset, resultRecordCount=1000, f="json")
        d = json.load(urllib.request.urlopen(BASE.format(layer) + "?" + urllib.parse.urlencode(q), timeout=60))
        feats = d.get("features", [])
        for f in feats:
            g = f["geometry"]
            pts = g.get("points") or [[g.get("x"), g.get("y")]]
            a = f["attributes"]
            out.append(dict(name=a["gaz_name"], cls=a["gaz_featureclass"], county=a.get("county_name"),
                            layer=LAYERS[layer], lon=round(pts[0][0], 5), lat=round(pts[0][1], 5)))
        if not d.get("exceededTransferLimit") or not feats:
            return out
        offset += len(feats)

if __name__ == "__main__":
    bbox = [float(x) for x in sys.argv[1:5]]
    allf = []
    for L in LAYERS:
        fs = fetch(L, bbox); print(LAYERS[L], len(fs)); allf += fs
    json.dump(allf, open(sys.argv[5], "w"), indent=0)
