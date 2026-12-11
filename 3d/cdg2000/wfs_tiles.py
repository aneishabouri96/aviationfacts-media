import json, sys, urllib.request, urllib.parse, time, os, concurrent.futures as cf
layer, props, lon0, lat0, lon1, lat1, step, outdir = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:8]), sys.argv[8]
os.makedirs(outdir, exist_ok=True)
def tile(args):
    i, j = args; a, b = lon0 + i*step, lat0 + j*step
    out = os.path.join(outdir, f"{layer.split(':')[1]}_{i}_{j}.json")
    if os.path.exists(out): return out, -1
    feats = []; start = 0
    while True:
        q = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES=layer, SRSNAME="EPSG:4326",
                 BBOX=f"{b},{a},{b+step},{a+step},urn:ogc:def:crs:EPSG::4326", OUTPUTFORMAT="application/json",
                 COUNT=5000, STARTINDEX=start, PROPERTYNAME=props)
        url = "https://data.geopf.fr/wfs/ows?" + urllib.parse.urlencode(q)
        for t in range(5):
            try: d = json.load(urllib.request.urlopen(url, timeout=180)); break
            except Exception as e: time.sleep(4*(t+1)); d = {"features": []}
        f = d.get("features", []); feats += f
        if len(f) < 5000: break
        start += 5000
    # keep only features whose first vertex lies inside this tile (avoid duplicates across tiles)
    keep = []
    for ft in feats:
        g = ft["geometry"]; c = g["coordinates"]
        while isinstance(c[0], list): c = c[0]
        if a <= c[0] < a+step and b <= c[1] < b+step: keep.append(ft)
    json.dump({"features": keep}, open(out, "w")); return out, len(keep)
jobs = [(i, j) for i in range(int(round((lon1-lon0)/step))) for j in range(int(round((lat1-lat0)/step)))]
with cf.ThreadPoolExecutor(6) as ex:
    for out, n in ex.map(tile, jobs): print(out, n, flush=True)
print("done")
