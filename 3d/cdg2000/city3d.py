"""3D city for the CDG 2000 scene: terrain (IGN RGE ALTI), buildings (IGN BD TOPO, filtered to what existed in 2000),
trees (BD TOPO vegetation). World frame identical to runway26r.py (origin = physical east end of 26R, +X east, +Y north).
Credit: "Source: IGN - BD TOPO, RGE ALTI, BD ORTHO historique (Licence Ouverte 2.0)"."""
import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector

R = 6378137.0; K = math.cos(math.radians(48.996))

def setup(ortho_dir, data_dir):
    J = json.load(open(os.path.join(ortho_dir, "cdg2000_z17.json"))); P = J["pixel_size_m_3857"]; B = J["bbox_3857"]
    org = (B["minx"] + 16032.0*P, B["maxy"] - 2485.0*P)
    return dict(J=J, P=P, B=B, org=org, od=ortho_dir, dd=data_dir)

def merc(lon, lat): return (math.radians(lon)*R, R*math.log(math.tan(math.pi/4 + math.radians(lat)/2)))

class DEM:
    def __init__(self, path, w, h, lon0, lat0, lon1, lat1, z0):
        self.a = np.fromfile(path, "<f4").reshape(h, w); self.w, self.h = w, h
        self.b = (lon0, lat0, lon1, lat1); self.z0 = z0
    def at(self, lon, lat):
        lon0, lat0, lon1, lat1 = self.b
        c = (lon-lon0)/(lon1-lon0)*(self.w-1); r = (lat1-lat)/(lat1-lat0)*(self.h-1)
        c = min(max(c, 0), self.w-1.001); r = min(max(r, 0), self.h-1.001)
        c0, r0 = int(c), int(r); fc, fr = c-c0, r-r0; a = self.a
        v = a[r0, c0]*(1-fc)*(1-fr) + a[r0, c0+1]*fc*(1-fr) + a[r0+1, c0]*(1-fc)*fr + a[r0+1, c0+1]*fc*fr
        return float(v) - self.z0

def world_to_lonlat(S, x, y):
    mx = x/K + S["org"][0]; my = y/K + S["org"][1]
    return math.degrees(mx/R), math.degrees(2*math.atan(math.exp(my/R)) - math.pi/2)

def runway_flatten(x, y, hdg=265.4, L=4215.0):
    """weight 1 on/near runway 26R (flatten to z=0), smooth falloff to 0 at 450 m from the centreline."""
    a = math.radians(90 - hdg); lx = x*math.cos(a) + y*math.sin(a); ly = -x*math.sin(a) + y*math.cos(a)
    dx = max(0.0, -150 - lx, lx - (L + 150)); d = math.hypot(dx, max(0.0, abs(ly) - 120))
    t = min(1.0, d/330.0); return 1 - (3*t*t - 2*t*t*t)

def terrain_grid(name, S, dem, x0, x1, y0, y1, step, zoff, mat, coll, flatten=True):
    nx, ny = int((x1-x0)/step)+1, int((y1-y0)/step)+1
    verts, uvs = [], []
    for j in range(ny):
        y = y0 + (y1-y0)*j/(ny-1)
        for i in range(nx):
            x = x0 + (x1-x0)*i/(nx-1)
            lon, lat = world_to_lonlat(S, x, y); z = dem.at(lon, lat)
            if flatten: w = runway_flatten(x, y); z = z*(1-w)
            verts.append((x, y, z + zoff)); uvs.append(((x-x0)/(x1-x0), (y-y0)/(y1-y0)))
    faces = [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(); lu = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get("vertex_index", lu)
    uvarr = np.array(uvs, np.float32)[lu]; uv.data.foreach_set("uv", uvarr.ravel())
    for p in me.polygons: p.use_smooth = True
    me.update(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); return ob

def make_terrain(S, coll, mats):
    """mats: dict stem -> ortho material. Replaces the flat ortho planes."""
    dd = S["dd"]
    Z0 = DEM(os.path.join(dd, "dem17.bil"), 2400, 840, 2.44, 48.975, 2.62, 49.017, 0).at(*world_to_lonlat(S, 0, 0))
    d17 = DEM(os.path.join(dd, "dem17.bil"), 2400, 840, 2.44, 48.975, 2.62, 49.017, Z0)
    d14 = DEM(os.path.join(dd, "dem14.bil"), 1400, 1000, 2.24, 48.835, 2.86, 49.14, Z0)
    out = {}
    for stem, dem, step, zoff in (("cdg2000_z14", d14, 120.0, -1.5), ("cdg2000_z17", d17, 12.0, -0.05), ("gonesse2000_z18", d17, 6.0, 0.15)):
        jp = os.path.join(S["od"], stem + ".json")
        if not os.path.exists(jp) or stem not in mats: continue
        bb = json.load(open(jp))["bbox_3857"]; ox, oy = S["org"]
        x0, x1 = (bb["minx"]-ox)*K, (bb["maxx"]-ox)*K; y0, y1 = (bb["miny"]-oy)*K, (bb["maxy"]-oy)*K
        out[stem] = terrain_grid("Terrain_" + stem, S, dem, x0, x1, y0, y1, step, zoff, mats[stem], coll)
        print("terrain", stem, len(out[stem].data.vertices))
    return out, d17, Z0

def wall_material():
    m = bpy.data.materials.new("Building_walls"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "wallcol"; at.attribute_type = "GEOMETRY"
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # horizontal window bands every 3.4 m (only visible on walls)
    wav = nt.nodes.new("ShaderNodeTexWave"); wav.wave_type = "BANDS"; wav.bands_direction = "Z"
    wav.inputs["Scale"].default_value = 1/3.4/1.0; wav.inputs["Distortion"].default_value = 0
    nt.links.new(tc.outputs["Object"], wav.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1); ramp.color_ramp.elements[1].color = (0.22, 0.25, 0.30, 1)
    nt.links.new(wav.outputs["Fac"], ramp.inputs[0])
    win = nt.nodes.new("ShaderNodeAttribute"); win.attribute_name = "win"; win.attribute_type = "GEOMETRY"
    mixw = nt.nodes.new("ShaderNodeMix"); mixw.data_type = "RGBA"; mixw.blend_type = "MULTIPLY"
    nt.links.new(win.outputs["Fac"], mixw.inputs["Factor"]); nt.links.new(at.outputs["Color"], mixw.inputs["A"]); nt.links.new(ramp.outputs[0], mixw.inputs["B"])
    nt.links.new(mixw.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.2
    return m

def roof_material(S):
    m = bpy.data.materials.new("Building_roofs_ortho2000"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    img = nt.nodes.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(os.path.join(S["od"], "cdg2000_z17.jpg"), check_existing=True)
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "ortho"; nt.links.new(uvn.outputs[0], img.inputs[0])
    gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"; gm.inputs["Factor"].default_value = 1
    gm.inputs["B"].default_value = (0.86, 0.80, 0.77, 1); nt.links.new(img.outputs["Color"], gm.inputs["A"])
    nt.links.new(gm.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.75
    return m

def make_buildings(S, coll, dem):
    if not os.environ.get("BUILDINGS_V1"):
        import importlib.util
        sp = importlib.util.spec_from_file_location("buildings2", os.path.join(os.path.dirname(os.path.abspath(__file__)), "buildings2.py"))
        b2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(b2)
        return b2.make_buildings(S, coll, dem, world_to_lonlat)
    d = json.load(open(os.path.join(S["dd"], "city.json")))
    W, H = S["J"]["width_px"], S["J"]["height_px"]; P = S["P"]
    def uv_of(x, y):
        px = x/(P*K) + 16032.0; py = -y/(P*K) + 2485.0; return (px/W, 1 - py/H)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("ortho")
    colw = bm.loops.layers.float_color.new("wallcol") if hasattr(bm.loops.layers, "float_color") else None
    win = bm.loops.layers.float_color.new("win")
    random.seed(7); n = 0
    for b in d["buildings"]:
        if not b["keep"]: continue
        pts = b["pts"]
        if pts[0] == pts[-1]: pts = pts[:-1]
        if len(pts) < 3: continue
        lon, lat = world_to_lonlat(S, *pts[0])
        zs = [dem.at(*world_to_lonlat(S, x, y)) for x, y in pts[::max(1, len(pts)//6)]]
        zb = min(zs) - 0.8; zt = max(zs) + max(2.5, b["h"])
        # walls colour: lighter version of roof photo colour, slight variation
        c = b["col"]; import random as _r; _r.seed(len(pts)*7+int(b["h"]*10)); g = (0.36 + 0.30*sum(c)/3)*_r.uniform(0.85, 1.12)
        if b["nature"].startswith("Industriel"): wc = (0.80*g, 0.80*g, 0.78*g, 1)
        else: wc = (min(1, 0.92*g + 0.05), min(1, 0.86*g + 0.04), min(1, 0.76*g + 0.03), 1)
        wv = 1.0 if (b["h"] >= 8 and not b["nature"].startswith("Industriel")) else 0.0
        try:
            bot = [bm.verts.new((x, y, zb)) for x, y in pts]; top = [bm.verts.new((x, y, zt)) for x, y in pts]
            ft = bm.faces.new(top)
        except ValueError:
            continue
        for l in ft.loops:
            l[uvl].uv = uv_of(l.vert.co.x, l.vert.co.y); l[win] = (0, 0, 0, 1)
            if colw: l[colw] = wc
        ft.material_index = 1
        k = len(pts)
        for i in range(k):
            f = bm.faces.new((bot[i], bot[(i+1) % k], top[(i+1) % k], top[i]))
            f.material_index = 0
            for l in f.loops:
                l[uvl].uv = uv_of(l.vert.co.x, l.vert.co.y); l[win] = (wv, wv, wv, 1)
                if colw: l[colw] = wc
        n += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Buildings2000"); bm.to_mesh(me); bm.free()
    me.materials.append(wall_material()); me.materials.append(roof_material(S))
    ob = bpy.data.objects.new("Buildings2000", me); coll.objects.link(ob)
    print("buildings", n, "faces", len(me.polygons)); return ob

def tree_assets():
    """3 simple broadleaf trees (trunk + lumpy crown), joined, used as instances."""
    mats = {}
    for nm, col in (("Tree_leaf_a", (0.05, 0.09, 0.025)), ("Tree_leaf_b", (0.07, 0.10, 0.03)), ("Tree_bark", (0.07, 0.05, 0.035))):
        m = bpy.data.materials.new(nm); m.use_nodes = True; bb = m.node_tree.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (*col, 1); bb.inputs["Roughness"].default_value = 0.9
        if nm.startswith("Tree_leaf") and "Subsurface Weight" in bb.inputs: pass
        mats[nm] = m
    coll = bpy.data.collections.new("TreeAssets")
    bpy.context.scene.collection.children.link(coll); coll.hide_render = True; coll.hide_viewport = True
    trees = []
    rnd = random.Random(3)
    for t in range(3):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.25, radius2=0.18, depth=3.0, matrix=__import__("mathutils").Matrix.Translation((0, 0, 1.5)))
        for f in bm.faces: f.material_index = 2
        for k in range(4 + t):
            r = rnd.uniform(1.8, 2.8); c = (rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2), rnd.uniform(4.0, 6.5))
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=__import__("mathutils").Matrix.Translation(c))
            for v in res["verts"]:
                v.co += Vector((rnd.uniform(-.35, .35), rnd.uniform(-.35, .35), rnd.uniform(-.35, .35)))
            for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = t % 2
        me = bpy.data.meshes.new(f"Tree{t}"); bm.to_mesh(me); bm.free()
        for m in ("Tree_leaf_a", "Tree_leaf_b", "Tree_bark"): me.materials.append(mats[m])
        ob = bpy.data.objects.new(f"Tree{t}", me); coll.objects.link(ob); trees.append(ob)
    return coll

def point_in_poly(x, y, poly):
    ins = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1+1e-12) + x1: ins = not ins
    return ins

def make_trees(S, coll, dem, density_wood=1/55.0, hedge_step=5.0, max_trees=120000):
    v = json.load(open(os.path.join(S["dd"], "veg.json")))["features"]
    rnd = random.Random(11); pts = []
    ox, oy = S["org"]
    def w(lon, lat): x, y = merc(lon, lat); return ((x-ox)*K, (y-oy)*K)
    for f in v:
        g = f["geometry"]; nat = f["properties"].get("nature") or ""
        if g is None: continue
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            ring = [w(c[0], c[1]) for c in poly[0]]
            if nat == "Haie":
                # hedge polygons are thin: walk the outline
                for i in range(len(ring)-1):
                    (x1, y1), (x2, y2) = ring[i], ring[i+1]; L = math.hypot(x2-x1, y2-y1)
                    for k in range(int(L/hedge_step)):
                        t = (k + rnd.random()*0.5)/max(1, L/hedge_step); pts.append((x1+(x2-x1)*t, y1+(y2-y1)*t, 0.75))
            elif nat.startswith("Bois") or nat.startswith("For") or nat.startswith("Peupl") or nat.startswith("Lande"):
                xs = [a for a, b in ring]; ys = [b for a, b in ring]
                area = abs(sum(ring[i][0]*ring[i+1][1]-ring[i+1][0]*ring[i][1] for i in range(len(ring)-1)))/2
                n = int(area*density_wood*(0.5 if nat.startswith("Lande") else 1.0))
                tries = 0
                while n > 0 and tries < n*4:
                    tries += 1; x = rnd.uniform(min(xs), max(xs)); y = rnd.uniform(min(ys), max(ys))
                    if point_in_poly(x, y, ring): pts.append((x, y, 1.0)); n -= 1
    if len(pts) > max_trees: rnd.shuffle(pts); pts = pts[:max_trees]
    verts = []; scl = []; rot = []
    for x, y, s in pts:
        z = dem.at(*world_to_lonlat(S, x, y)) * (1 - runway_flatten(x, y))
        verts.append((x, y, z)); scl.append(s*rnd.uniform(0.7, 1.35)); rot.append(rnd.uniform(0, 6.283))
    me = bpy.data.meshes.new("TreePoints"); me.from_pydata(verts, [], [])
    a = me.attributes.new("tscale", "FLOAT", "POINT"); a.data.foreach_set("value", scl)
    r = me.attributes.new("trot", "FLOAT", "POINT"); r.data.foreach_set("value", rot)
    ob = bpy.data.objects.new("Trees2000", me); coll.objects.link(ob)
    tc = tree_assets()
    # geometry nodes: instance random tree on points
    ng = bpy.data.node_groups.new("GN_Trees", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    ci = ng.nodes.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = tc
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    sa = ng.nodes.new("GeometryNodeInputNamedAttribute"); sa.data_type = "FLOAT"; sa.inputs["Name"].default_value = "tscale"
    ra = ng.nodes.new("GeometryNodeInputNamedAttribute"); ra.data_type = "FLOAT"; ra.inputs["Name"].default_value = "trot"
    comb = ng.nodes.new("ShaderNodeCombineXYZ"); ng.links.new(ra.outputs["Attribute"], comb.inputs["Z"])
    rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = "INT"; rv.inputs["Min"].default_value = 0; rv.inputs["Max"].default_value = 2
    ng.links.new(gi.outputs[0], iop.inputs["Points"]); ng.links.new(ci.outputs[0], iop.inputs["Instance"])
    ng.links.new(rv.outputs[2] if len(rv.outputs) > 2 else rv.outputs[0], iop.inputs["Instance Index"])
    ng.links.new(sa.outputs["Attribute"], iop.inputs["Scale"]); ng.links.new(comb.outputs[0], iop.inputs["Rotation"])
    ng.links.new(iop.outputs[0], go.inputs[0])
    md = ob.modifiers.new("Trees", "NODES"); md.node_group = ng
    print("trees", len(verts)); return ob
