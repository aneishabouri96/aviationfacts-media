"""Prepare buildings/vegetation/terrain for CDG 2000 scene (world frame = runway26r.py)."""
import json, math, numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
D = "/home/user/cdg/data/"; O = "/home/user/aviationfacts-media/3d/cdg2000/ortho/"
R = 6378137.0; K = math.cos(math.radians(48.996))
J17 = json.load(open(O + "cdg2000_z17.json")); P = J17["pixel_size_m_3857"]; B = J17["bbox_3857"]
ORG = (B["minx"] + 16032.0*P, B["maxy"] - 2485.0*P)
def merc(lon, lat): return (math.radians(lon)*R, R*math.log(math.tan(math.pi/4 + math.radians(lat)/2)))
def world(lon, lat): x, y = merc(lon, lat); return ((x-ORG[0])*K, (y-ORG[1])*K)
def px17(lon, lat): x, y = merc(lon, lat); return ((x-B["minx"])/P, (B["maxy"]-y)/P)
dem = np.fromfile(D + "dem17.bil", "<f4").reshape(840, 2400)
def dem_at(lon, lat):
    c = (lon-2.44)/(0.18)*2399; r = (49.017-lat)/(0.042)*839
    c = min(max(c, 0), 2399); r = min(max(r, 0), 839); return float(dem[int(r), int(c)])
lon0, lat0 = None, None
# elevation of origin
def lonlat_of_world(x, y):
    mx = x/K + ORG[0]; my = y/K + ORG[1]
    return math.degrees(mx/R), math.degrees(2*math.atan(math.exp(my/R)) - math.pi/2)
olon, olat = lonlat_of_world(0, 0); Z0 = dem_at(olon, olat); print("origin", olon, olat, "elev", Z0)
im = np.asarray(Image.open(O + "cdg2000_z17.jpg").convert("RGB")).astype(np.float32)/255.0
H, W, _ = im.shape
bat = json.load(open(D + "bat.json"))["features"]
out = []
for f in bat:
    g = f["geometry"]; p = f["properties"]
    if g is None: continue
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        ring = poly[0]
        if len(ring) < 4: continue
        pts = [(c[0], c[1]) for c in ring]
        pp = [px17(*q) for q in pts]
        xs = [a for a, b in pp]; ys = [b for a, b in pp]
        x0, x1, y0, y1 = int(min(xs)), int(max(xs))+1, int(min(ys)), int(max(ys))+1
        if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H: continue
        x0c, y0c, x1c, y1c = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1c-x0c < 1 or y1c-y0c < 1: continue
        mask = Image.new("L", (x1c-x0c, y1c-y0c), 0)
        ImageDraw.Draw(mask).polygon([(a-x0c, b-y0c) for a, b in pp], fill=1)
        m = np.asarray(mask, bool)
        if m.sum() < 2: continue
        pix = im[y0c:y1c, x0c:x1c][m]
        mean = pix.mean(0); mx = pix.max(1); mn = pix.min(1)
        sat = float(((mx-mn)/(mx+1e-4)).mean()); veg = float(((pix[:, 1]-pix[:, 0])/(pix[:, 1]+pix[:, 0]+1e-4)).mean())
        std = float(pix.std())
        clon = sum(a for a, b in pts)/len(pts); clat = sum(b for a, b in pts)/len(pts)
        base = (p.get("altitude_minimale_sol") or dem_at(clon, clat)) - Z0
        h = p.get("hauteur") or (4.0 if p.get("construction_legere") else 7.0)
        wpts = [world(*q) for q in pts]
        area = abs(sum(wpts[i][0]*wpts[i+1][1]-wpts[i+1][0]*wpts[i][1] for i in range(len(wpts)-1)))/2
        out.append(dict(id=f["id"], nature=p["nature"], usage=p.get("usage_1"), h=round(h, 1), base=round(base, 2),
                        pts=[(round(a, 2), round(b, 2)) for a, b in wpts], area=round(area, 1),
                        col=[round(float(c), 3) for c in mean], sat=round(sat, 3), veg=round(veg, 3), std=round(std, 3)))
json.dump(dict(Z0=Z0, buildings=out), open(D + "city_raw.json", "w"))
print("buildings", len(out))
