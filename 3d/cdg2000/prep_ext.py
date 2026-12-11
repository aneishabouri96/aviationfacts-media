"""Compact far-ring buildings/vegetation/roads from the tiled IGN downloads into world-frame JSON (CDG 2000 scene)."""
import json, glob, math, sys, os
R = 6378137.0; K = math.cos(math.radians(48.996))
J = json.load(open(sys.argv[1])); P = J["pixel_size_m_3857"]; B = J["bbox_3857"]
ox, oy = B["minx"] + 16032.0*P, B["maxy"] - 2485.0*P
src, out = sys.argv[2], sys.argv[3]
def w(lon, lat):
    return ((math.radians(lon)*R - ox)*K, (R*math.log(math.tan(math.pi/4 + math.radians(lat)/2)) - oy)*K)
def inner(lon, lat): return 2.44 <= lon <= 2.62 and 48.975 <= lat <= 49.017
def dp(pts, tol):
    if len(pts) < 4: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; dx, dy = x1-x0, y1-y0; L = math.hypot(dx, dy) or 1e-9
    i, dm = 0, -1
    for k in range(1, len(pts)-1):
        d = abs(dy*(pts[k][0]-x0) - dx*(pts[k][1]-y0))/L
        if d > dm: i, dm = k, d
    if dm < tol: return [pts[0], pts[-1]]
    return dp(pts[:i+1], tol)[:-1] + dp(pts[i:], tol)
def simp(pts, tol):
    """closed ring: drop vertices closer than tol to the line through their neighbours"""
    pts = list(pts); ch = True
    while ch and len(pts) > 3:
        ch = False
        for k in range(len(pts)):
            a, b, c = pts[k-1], pts[k], pts[(k+1) % len(pts)]
            dx, dy = c[0]-a[0], c[1]-a[1]; L = math.hypot(dx, dy) or 1e-9
            if abs(dy*(b[0]-a[0]) - dx*(b[1]-a[1]))/L < tol:
                pts.pop(k); ch = True; break
    return pts
def area(p): return 0.5*abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))))
bl = []
for f in glob.glob(os.path.join(src, "bat", "*.json")):
    for ft in json.load(open(f))["features"]:
        g = ft["geometry"]; c = g["coordinates"]
        ring = c[0][0] if g["type"] == "MultiPolygon" else c[0]
        if inner(ring[0][0], ring[0][1]): continue
        pts = [w(p[0], p[1]) for p in ring]
        if pts[0] == pts[-1]: pts = pts[:-1]
        if len(pts) < 3: continue
        a = area(pts)
        if a < 30: continue
        pts = simp(pts, 0.7)
        if len(pts) < 3: continue
        pr = ft["properties"]; h = pr.get("hauteur") or (3.0 if a < 60 else 6.0)
        zg = sum(p[2] for p in ring if len(p) > 2)/max(1, len(ring)) if len(ring[0]) > 2 else None
        bl.append(dict(p=[[round(x, 1), round(y, 1)] for x, y in pts], h=round(h, 1), u=(pr.get("usage_1") or "")[:4], n=(pr.get("nature") or "")[:4], a=round(a)))
print("buildings", len(bl))
json.dump({"buildings": bl}, open(os.path.join(out, "ext_city.json"), "w"), separators=(",", ":"))
vg = []
for f in glob.glob(os.path.join(src, "veg", "*.json")):
    for ft in json.load(open(f))["features"]:
        g = ft["geometry"]; c = g["coordinates"]
        polys = c if g["type"] == "MultiPolygon" else [c]
        for poly in polys:
            ring = poly[0]
            if inner(ring[0][0], ring[0][1]): continue
            pts = [w(p[0], p[1]) for p in ring][:-1]; pts = simp(pts, 2.0) if len(pts) < 400 else pts[::max(1, len(pts)//300)]
            if len(pts) >= 3: vg.append(dict(p=[[round(x), round(y)] for x, y in pts], n=ft["properties"].get("nature", "")))
print("veg", len(vg))
json.dump({"veg": vg}, open(os.path.join(out, "ext_veg.json"), "w"), separators=(",", ":"))
rd = []
for f in glob.glob(os.path.join(src, "road", "*.json")):
    for ft in json.load(open(f))["features"]:
        g = ft["geometry"]; c = g["coordinates"]
        lines = c if g["type"].startswith("Multi") else [c]
        pr = ft["properties"]
        for ln in lines:
            rd.append(dict(p=[[round(a, 1), round(b, 1)] for a, b in (w(p[0], p[1]) for p in ln)], n=pr.get("nature"), i=pr.get("importance"),
                           w=pr.get("largeur_de_chaussee"), v=pr.get("nombre_de_voies")))
print("roads", len(rd))
json.dump({"roads": rd}, open(os.path.join(out, "roads.json"), "w"), separators=(",", ":"))
