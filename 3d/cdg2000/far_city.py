"""Far ring of the CDG 2000 scene: all BD TOPO buildings and woods outside the detailed zone, out to ~20 km
(IGN BD TOPO, Licence Ouverte 2.0). Not filtered to year 2000 (too far away to matter)."""
import bpy, json, math, os, random
import numpy as np

USE = {"Rési": "Résidentiel", "Comm": "Commercial et services", "Indu": "Industriel", "Anne": "Annexe", "Agri": "Agricole",
       "Spor": "Sportif", "Reli": "Religieux", "Indi": "Indifférencié"}
NAT = {"Indu": "Industriel, agricole ou commercial", "Serr": "Serre", "Tour": "Tour, donjon", "Egli": "Eglise"}

def make_far_buildings(S, coll, dem, world_to_lonlat, b2, maxdist=18000.0):
    d = json.load(open(os.path.join(S["dd"], "ext_city.json")))["buildings"]
    bl = []
    for b in d:
        x, y = b["p"][0]
        d2 = x*x + y*y
        if d2 > maxdist*maxdist: continue
        if d2 > 7000.0**2 and b["a"] < 70: continue
        bl.append(dict(pts=b["p"], h=b["h"], usage=USE.get(b["u"], ""), nature=NAT.get(b["n"], "Indifférenciée"), area=b["a"], keep=True))
    print("far buildings", len(bl))
    return b2.make_buildings(S, coll, dem, world_to_lonlat, blist=bl, photo="cdg2000_z14", name="BuildingsFar", details=False)

def _pip_many(xs, ys, ring):
    r = np.asarray(ring, float); x0, y0 = r[:, 0], r[:, 1]; x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    ins = np.zeros(len(xs), bool)
    for a, b, c, d in zip(x0, y0, x1, y1):
        m = (b > ys) != (d > ys)
        xi = (c - a)*(ys - b)/(d - b + 1e-12) + a
        ins ^= m & (xs < xi)
    return ins

def make_far_trees(S, coll, dem, world_to_lonlat, density=1/45.0, max_trees=600000, maxdist=20000.0):
    v = json.load(open(os.path.join(S["dd"], "ext_veg.json")))["veg"]
    rng = np.random.default_rng(5); X, Y, SC = [], [], []
    for f in v:
        ring = f["p"]; nat = f["n"] or ""
        r = np.asarray(ring, float)
        if (r[:, 0]**2 + r[:, 1]**2).min() > maxdist**2: continue
        if nat == "Haie":
            seg = np.diff(np.vstack([r, r[:1]]), axis=0); L = np.hypot(seg[:, 0], seg[:, 1])
            for (ax, ay), (sx, sy), l in zip(r, seg, L):
                n = int(l/6.0)
                if n <= 0: continue
                t = (np.arange(n) + rng.random(n)*0.5)/n
                X += list(ax + sx*t); Y += list(ay + sy*t); SC += [0.75]*n
            continue
        if not (nat.startswith("Bois") or nat.startswith("For") or nat.startswith("Peupl") or nat.startswith("Lande") or nat.startswith("Zone arbor") or nat.startswith("Verger")):
            continue
        area = 0.5*abs(np.dot(r[:, 0], np.roll(r[:, 1], -1)) - np.dot(r[:, 1], np.roll(r[:, 0], -1)))
        dens = density*(0.5 if nat.startswith("Lande") else 0.6 if nat.startswith("Verger") else 1.0)
        n = int(area*dens*1.6) + 1
        if n > 200000: n = 200000
        xs = rng.uniform(r[:, 0].min(), r[:, 0].max(), n); ys = rng.uniform(r[:, 1].min(), r[:, 1].max(), n)
        k = _pip_many(xs, ys, ring)
        X += list(xs[k]); Y += list(ys[k]); SC += [1.0]*int(k.sum())
    X, Y, SC = np.array(X), np.array(Y), np.array(SC)
    if len(X) > max_trees:
        sel = rng.choice(len(X), max_trees, replace=False); X, Y, SC = X[sel], Y[sel], SC[sel]
    Z = np.array([dem.at(*world_to_lonlat(S, x, y)) for x, y in zip(X, Y)]) - 1.0
    me = bpy.data.meshes.new("TreePointsFar"); me.vertices.add(len(X))
    me.vertices.foreach_set("co", np.c_[X, Y, Z].astype(np.float32).ravel())
    a = me.attributes.new("tscale", "FLOAT", "POINT"); a.data.foreach_set("value", (SC*rng.uniform(0.7, 1.35, len(X))).astype(np.float32))
    r_ = me.attributes.new("trot", "FLOAT", "POINT"); r_.data.foreach_set("value", rng.uniform(0, 6.283, len(X)).astype(np.float32))
    me.update()
    ob = bpy.data.objects.new("TreesFar", me); coll.objects.link(ob)
    md = ob.modifiers.new("Trees", "NODES"); md.node_group = bpy.data.node_groups["GN_Trees"]
    print("far trees", len(X)); return ob
