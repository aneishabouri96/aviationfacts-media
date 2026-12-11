import json, sys, urllib.request, urllib.parse, time
layer, bbox, out = sys.argv[1], sys.argv[2], sys.argv[3]
feats = []; start = 0; N = 5000
while True:
    q = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES=layer, SRSNAME="EPSG:4326",
             BBOX=bbox + ",urn:ogc:def:crs:EPSG::4326", OUTPUTFORMAT="application/json", COUNT=N, STARTINDEX=start)
    url = "https://data.geopf.fr/wfs/ows?" + urllib.parse.urlencode(q)
    for t in range(4):
        try:
            d = json.load(urllib.request.urlopen(url, timeout=120)); break
        except Exception as e:
            print("retry", e); time.sleep(5*(t+1))
    f = d.get("features", []); feats += f; print(layer, start, len(f), flush=True)
    if len(f) < N: break
    start += N
json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w"))
print("total", len(feats))
