"""Roads for the CDG 2000 scene from IGN BD TOPO troncon_de_route (Licence Ouverte 2.0): asphalt ribbons with
markings draped on the terrain (ray cast), traffic (simple procedural cars), street lamps, motorway guard rails."""
import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WIDTH = {"Type autoroutier": 11.0, "Route à 2 chaussées": 7.5, "Bretelle": 6.5, "Rond-point": 8.0,
         "Route à 1 chaussée": 6.0, "Route empierrée": 3.5}

class Drape:
    def __init__(self, names):
        dg = bpy.context.evaluated_depsgraph_get()
        self.trees = []
        for n in names:
            ob = bpy.data.objects.get(n)
            if ob: self.trees.append(BVHTree.FromObject(ob, dg))
    def z(self, x, y, default=0.0):
        best = None
        for t in self.trees:
            hit = t.ray_cast(Vector((x, y, 3000.0)), Vector((0, 0, -1)))
            if hit[0] is not None and (best is None or hit[0].z > best): best = hit[0].z
        return default if best is None else best

def road_material():
    m = bpy.data.materials.new("Road_asphalt"); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    def mth(op, a, bb=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "road"; sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], sp.inputs[0])
    U, V = sp.outputs[0], sp.outputs[1]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "rinfo"; at.attribute_type = "GEOMETRY"
    ri = nt.nodes.new("ShaderNodeSeparateColor"); L.new(at.outputs["Color"], ri.inputs[0])
    major, centre = ri.outputs[0], ri.outputs[1]
    av = mth("ABSOLUTE", V)
    edge = mth("MULTIPLY", major, mth("MULTIPLY", mth("GREATER_THAN", av, 0.86), mth("LESS_THAN", av, 0.93)))
    dash = mth("MULTIPLY", centre, mth("MULTIPLY", mth("LESS_THAN", av, 0.035), mth("LESS_THAN", mth("FRACT", mth("DIVIDE", U, 13.0)), 0.35)))
    paint = mth("MAXIMUM", edge, dash)
    tc = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 0.4; no.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], no.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.075; mr.inputs["To Max"].default_value = 0.13; L.new(no.outputs["Fac"], mr.inputs["Value"])
    # wheel tracks slightly darker
    trk = mth("SUBTRACT", 1.0, mth("MULTIPLY", mth("LESS_THAN", mth("ABSOLUTE", mth("SUBTRACT", av, 0.45)), 0.12), 0.18))
    g = mth("MULTIPLY", mr.outputs[0], trk)
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3): L.new(g, cc.inputs[i])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(paint, mx.inputs[0]); L.new(cc.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.75, 0.75, 0.72, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    return m

def car_assets():
    col = bpy.data.collections.new("CarAssets")
    bodym = bpy.data.materials.new("Car_paint"); bodym.use_nodes = True; nt = bodym.node_tree; b = nt.nodes["Principled BSDF"]
    oi = nt.nodes.new("ShaderNodeObjectInfo"); cr = nt.nodes.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    cr.color_ramp.interpolation = "CONSTANT"
    pal = [(0.75, 0.75, 0.74), (0.02, 0.02, 0.02), (0.35, 0.36, 0.37), (0.45, 0.03, 0.03), (0.03, 0.08, 0.25), (0.55, 0.55, 0.56), (0.12, 0.2, 0.12), (0.6, 0.6, 0.6)]
    e[0].position = 0.0; e[0].color = (*pal[0], 1); e[1].position = 1/len(pal); e[1].color = (*pal[1], 1)
    for i, c in enumerate(pal[2:], 2):
        el = cr.color_ramp.elements.new(i/len(pal)); el.color = (*c, 1)
    nt.links.new(oi.outputs["Random"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.25; b.inputs["Metallic"].default_value = 0.5
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = 0.6
    glass = bpy.data.materials.new("Car_glass"); glass.use_nodes = True; gb = glass.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1); gb.inputs["Roughness"].default_value = 0.05
    tyre = bpy.data.materials.new("Car_tyre"); tyre.use_nodes = True; tyre.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.015, 0.015, 0.015, 1)
    specs = [("Car_hatch", 4.0, 1.75, 1.45, 0.62), ("Car_sedan", 4.6, 1.8, 1.42, 0.5), ("Car_van", 5.0, 2.0, 2.2, 0.85), ("Car_estate", 4.7, 1.8, 1.5, 0.7)]
    for name, Lc, Wc, Hc, cab in specs:
        bm = bmesh.new()
        def bx(x0, x1, y0, y1, z0, z1, mi, taper=0.0):
            vs = [bm.verts.new(v) for v in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                            (x0 + taper, y0 + taper*0.4, z1), (x1 - taper*0.6, y0 + taper*0.4, z1), (x1 - taper*0.6, y1 - taper*0.4, z1), (x0 + taper, y1 - taper*0.4, z1))]
            for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm.faces.new([vs[i] for i in f]).material_index = mi
        hb = 0.32 + (Hc - 0.32)*0.48
        bx(-Lc/2, Lc/2, -Wc/2, Wc/2, 0.3, hb, 0)                                  # lower body
        cl = Lc*cab; cx0 = -Lc/2 + Lc*0.12 if name != "Car_van" else -Lc/2 + 0.2
        bx(cx0, cx0 + cl, -Wc/2 + 0.08, Wc/2 - 0.08, hb, Hc, 1, taper=0.25)          # glass cabin
        for sx in (-Lc/2 + 0.75, Lc/2 - 0.8):
            for sy in (-Wc/2 + 0.1, Wc/2 - 0.1):
                bx(sx - 0.32, sx + 0.32, sy - 0.11, sy + 0.11, 0.0, 0.64, 2)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for mm in (bodym, glass, tyre): me.materials.append(mm)
        ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    return col

def instancer(name, coll, pts, rots, scales, asset_col, pick_max):
    me = bpy.data.meshes.new(name + "_pts"); me.vertices.add(len(pts))
    if len(pts): me.vertices.foreach_set("co", np.asarray(pts, np.float32).ravel())
    a = me.attributes.new("rz", "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(rots, np.float32))
    s = me.attributes.new("sc", "FLOAT", "POINT"); s.data.foreach_set("value", np.asarray(scales, np.float32))
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    ng = bpy.data.node_groups.new("GN_" + name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; Lk = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = asset_col
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    rz = N.new("GeometryNodeInputNamedAttribute"); rz.data_type = "FLOAT"; rz.inputs["Name"].default_value = "rz"
    sc = N.new("GeometryNodeInputNamedAttribute"); sc.data_type = "FLOAT"; sc.inputs["Name"].default_value = "sc"
    cb = N.new("ShaderNodeCombineXYZ"); Lk.new(rz.outputs["Attribute"], cb.inputs["Z"])
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "INT"; rv.inputs["Min"].default_value = 0; rv.inputs["Max"].default_value = pick_max
    Lk.new(gi.outputs[0], iop.inputs["Points"]); Lk.new(ci.outputs[0], iop.inputs["Instance"])
    Lk.new(rv.outputs[0], iop.inputs["Instance Index"]); Lk.new(cb.outputs[0], iop.inputs["Rotation"]); Lk.new(sc.outputs["Attribute"], iop.inputs["Scale"])
    Lk.new(iop.outputs[0], go.inputs[0])
    md = ob.modifiers.new(name, "NODES"); md.node_group = ng
    return ob

def make_roads(S, coll, terrain_names=("Terrain_gonesse2000_z18", "Terrain_cdg2000_z17", "Terrain_cdg2000_z14"), seed=9):
    rnd = random.Random(seed)
    d = json.load(open(os.path.join(S["dd"], "roads.json")))["roads"]
    dr = Drape(terrain_names)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("road"); ril = bm.loops.layers.float_color.new("rinfo")
    cars, crot, lamps, lrot = [], [], [], []
    rails = bmesh.new()
    nseg = 0
    for r in d:
        nat = r["n"] or ""
        if nat not in WIDTH: continue
        pts = r["p"]
        if len(pts) < 2: continue
        if any(abs(0.0802*x - 0.9968*y) < 260 and -400 < -0.9968*x - 0.0802*y < 4600 for x, y in pts): continue
        mx_, my_ = pts[len(pts)//2]
        if r.get("i") in ("5", "6") and -6500 < mx_ < 1500 and -3200 < my_ < 4200: continue   # airside service roads: leave to the photo
        w = WIDTH[nat]
        if r.get("w") and 3 <= r["w"] <= 30 and nat != "Type autoroutier": w = float(r["w"])
        if nat == "Route à 1 chaussée" and r.get("i") in ("5", "6"): w = min(w, 5.0)
        major = 1.0 if nat in ("Type autoroutier", "Route à 2 chaussées", "Bretelle") or r.get("i") in ("1", "2") else 0.0
        centre = 1.0 if (nat == "Route à 1 chaussée" and r.get("i") in ("1", "2", "3", "4")) else 0.0
        # resample every 8 m
        rs = [tuple(pts[0])]
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0); k = max(1, int(L/8))
            for j in range(1, k + 1): rs.append((x0 + (x1 - x0)*j/k, y0 + (y1 - y0)*j/k))
        if len(rs) < 2: continue
        zs = [dr.z(x, y) + 0.12 for x, y in rs]
        left, right = [], []; acc = [0.0]
        for i, (x, y) in enumerate(rs):
            a = rs[max(0, i - 1)]; b = rs[min(len(rs) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]; Ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy/Ln, dx/Ln
            left.append(bm.verts.new((x + nx*w/2, y + ny*w/2, zs[i]))); right.append(bm.verts.new((x - nx*w/2, y - ny*w/2, zs[i])))
            if i: acc.append(acc[-1] + math.hypot(x - rs[i-1][0], y - rs[i-1][1]))
            # traffic
            dens = 1/38.0 if nat == "Type autoroutier" else 1/55.0 if major else 1/120.0 if r.get("i") in ("3", "4") else 1/260.0
            if i and rnd.random() < 8.0*dens:
                side = rnd.choice((-1, 1)); off = side*(w/4 if nat != "Type autoroutier" else rnd.choice((w*0.17, w*0.38)))
                cars.append((x + nx*off, y + ny*off, zs[i] - 0.1)); crot.append(math.atan2(dy, dx) + (0 if side < 0 else math.pi))
            # street lamps on bigger roads, every ~32 m
            if (major or r.get("i") in ("3", "4")) and i % 4 == 0 and nat != "Type autoroutier":
                side = 1 if (i//4) % 2 == 0 else -1
                lamps.append((x + nx*side*(w/2 + 1.2), y + ny*side*(w/2 + 1.2), zs[i] - 0.12)); lrot.append(math.atan2(-ny*side, -nx*side))
        for i in range(len(rs) - 1):
            f = bm.faces.new((left[i], right[i], right[i+1], left[i+1]))
            for l, (u, v) in zip(f.loops, ((acc[i], 1), (acc[i], -1), (acc[i+1], -1), (acc[i+1], 1))):
                l[uvl].uv = (u, v); l[ril] = (major, centre, 0, 1)
        if nat == "Type autoroutier":   # guard rails along both edges
            for side in (left, right):
                for i in range(len(side) - 1):
                    p0, p1 = side[i].co, side[i+1].co
                    vs = [rails.verts.new((p0.x, p0.y, p0.z + 0.45)), rails.verts.new((p1.x, p1.y, p1.z + 0.45)),
                          rails.verts.new((p1.x, p1.y, p1.z + 0.80)), rails.verts.new((p0.x, p0.y, p0.z + 0.80))]
                    rails.faces.new(vs)
        nseg += 1
    me = bpy.data.meshes.new("Roads2000"); bm.to_mesh(me); bm.free(); me.materials.append(road_material())
    ob = bpy.data.objects.new("Roads2000", me); coll.objects.link(ob)
    rm = bpy.data.meshes.new("GuardRails"); rails.to_mesh(rm); rails.free()
    gm = bpy.data.materials.new("GuardRail"); gm.use_nodes = True; gb = gm.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.6, 0.62, 0.63, 1); gb.inputs["Metallic"].default_value = 0.9; gb.inputs["Roughness"].default_value = 0.35
    rm.materials.append(gm); ro = bpy.data.objects.new("GuardRails", rm); coll.objects.link(ro)
    cc = car_assets(); cc_hide = bpy.data.collections.new("RoadAssets_hidden")
    instancer("Traffic", coll, cars, crot, [1.0]*len(cars), cc, 3)
    # lamp asset: pole + arm + head
    la = bpy.data.collections.new("LampAssets"); lbm = bmesh.new()
    def lb(x0, x1, y0, y1, z0, z1):
        vs = [lbm.verts.new(v) for v in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): lbm.faces.new([vs[i] for i in f])
    lb(-0.09, 0.09, -0.09, 0.09, 0, 9.0); lb(0, 1.6, -0.05, 0.05, 8.85, 9.0); lb(1.3, 2.1, -0.18, 0.18, 8.7, 8.95)
    lme = bpy.data.meshes.new("StreetLamp"); lbm.to_mesh(lme); lbm.free()
    lm = bpy.data.materials.new("Lamp_grey"); lm.use_nodes = True; lp = lm.node_tree.nodes["Principled BSDF"]
    lp.inputs["Base Color"].default_value = (0.35, 0.37, 0.38, 1); lp.inputs["Metallic"].default_value = 0.7; lp.inputs["Roughness"].default_value = 0.4
    lme.materials.append(lm); la.objects.link(bpy.data.objects.new("StreetLamp", lme))
    instancer("StreetLamps", coll, lamps, lrot, [1.0]*len(lamps), la, 0)
    print("roads", nseg, "cars", len(cars), "lamps", len(lamps))
    return ob
