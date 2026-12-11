"""Grass blades scattered on the z17 terrain near a camera, only where the 2000 orthophoto is grass.
add_grass(sc, cam, radius) -> object. Blade colour comes from the photo, so it matches the ground from afar."""
import bpy, bmesh, math, random

def blade_cluster(name, n=14, seed=1, hmin=0.18, hmax=0.45):
    rnd = random.Random(seed); bm = bmesh.new()
    for i in range(n):
        a = rnd.uniform(0, 2*math.pi); r = rnd.uniform(0, 0.12); w = rnd.uniform(0.008, 0.016)
        h = rnd.uniform(hmin, hmax); lean = rnd.uniform(0, 0.35)
        cx, cy = r*math.cos(a), r*math.sin(a); d = rnd.uniform(0, 2*math.pi)
        dx, dy = math.cos(d)*w, math.sin(d)*w
        lx, ly = math.cos(a)*lean*h, math.sin(a)*lean*h
        v = [bm.verts.new((cx-dx, cy-dy, 0)), bm.verts.new((cx+dx, cy+dy, 0)),
             bm.verts.new((cx+lx*0.5+dx*0.5, cy+ly*0.5+dy*0.5, h*0.55)), bm.verts.new((cx+lx*0.5-dx*0.5, cy+ly*0.5-dy*0.5, h*0.55)),
             bm.verts.new((cx+lx, cy+ly, h))]
        bm.faces.new(v[:4]); bm.faces.new((v[3], v[2], v[4]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def grass_material():
    m = bpy.data.materials.new("Grass_blades"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "INSTANCER"; at.attribute_name = "gcol"
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.15; hs.inputs["Value"].default_value = 0.9
    nt.links.new(at.outputs["Color"], hs.inputs["Color"])
    # darker toward blade root (self-shadowing)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Max"].default_value = 0.3; mr.inputs["To Min"].default_value = 0.45
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    nt.links.new(hs.outputs[0], mul.inputs[6]); nt.links.new(mr.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    if "Subsurface Weight" in b.inputs: pass
    if "Transmission Weight" in b.inputs: b.inputs["Transmission Weight"].default_value = 0.0
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.25
    return m

def add_grass(sc, cam, radius=260.0, density=55.0, terrain="Terrain_cdg2000_z17", image="cdg2000_z17.jpg"):
    ter = bpy.data.objects[terrain]
    img = next(i for i in bpy.data.images if i.name.startswith(image.split(".")[0]) or i.filepath.endswith(image))
    col = bpy.data.collections.get("GrassAssets") or bpy.data.collections.new("GrassAssets")
    if col.name not in sc.collection.children: sc.collection.children.link(col)
    col.hide_render = True
    mat = grass_material()
    if not col.objects:
        for k in range(4):
            me = blade_cluster(f"GrassClump{k}", seed=k+11); me.materials.append(mat)
            o = bpy.data.objects.new(f"GrassClump{k}", me); col.objects.link(o)
    cpos = cam.matrix_world.translation
    host = bpy.data.objects.new("Grass_near_" + cam.name, ter.data); sc.collection.objects.link(host)
    host.matrix_world = ter.matrix_world; host.hide_render = False
    host.data = ter.data
    ng = bpy.data.node_groups.new("GN_Grass", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    pos = N.new("GeometryNodeInputPosition")
    vd = N.new("ShaderNodeVectorMath"); vd.operation = "DISTANCE"; L.new(pos.outputs[0], vd.inputs[0]); vd.inputs[1].default_value = (cpos.x, cpos.y, 0.0)
    fall = N.new("ShaderNodeMapRange"); fall.inputs["From Min"].default_value = 0; fall.inputs["From Max"].default_value = radius
    fall.inputs["To Min"].default_value = density; fall.inputs["To Max"].default_value = 0.0
    fall.interpolation_type = "SMOOTHERSTEP"; L.new(vd.outputs["Value"], fall.inputs["Value"])
    # also thin out very close points less than 3 m (camera may be low)
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "RANDOM"
    L.new(gi.outputs[0], dist.inputs["Mesh"]); L.new(fall.outputs["Result"], dist.inputs["Density"])
    dist.inputs["Seed"].default_value = 7
    uv = N.new("GeometryNodeInputNamedAttribute"); uv.data_type = "FLOAT_VECTOR"; uv.inputs["Name"].default_value = "UVMap"
    # UVs live on face corners; sample them at the points' positions via Sample Nearest Surface
    sns = N.new("GeometryNodeSampleNearestSurface"); sns.data_type = "FLOAT_VECTOR"
    L.new(gi.outputs[0], sns.inputs["Mesh"]); L.new(uv.outputs["Attribute"], sns.inputs["Value"])
    it = N.new("GeometryNodeImageTexture"); it.inputs["Image"].default_value = img; it.interpolation = "Linear"
    L.new(sns.outputs["Value"], it.inputs["Vector"])
    sepc = N.new("FunctionNodeSeparateColor"); L.new(it.outputs["Color"], sepc.inputs[0])
    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    R, G, B = sepc.outputs[0], sepc.outputs[1], sepc.outputs[2]
    ssum = m("ADD", m("ADD", R, G), B)
    gfrac = m("DIVIDE", G, m("ADD", ssum, 0.001))
    mean = m("DIVIDE", ssum, 3.0)
    # image values are sRGB-decoded (linear) here; thresholds measured on linear data
    mx = m("MAXIMUM", m("MAXIMUM", R, G), B); mn = m("MINIMUM", m("MINIMUM", R, G), B)
    sat = m("DIVIDE", m("SUBTRACT", mx, mn), m("ADD", mx, 0.001))
    veg = m("MAXIMUM", m("GREATER_THAN", sat, 0.15), m("GREATER_THAN", gfrac, 0.372))
    keep = m("MULTIPLY", veg, m("LESS_THAN", mean, 0.72))
    # never on the runway + shoulders (procedural pavement sits above the photo)
    rw = bpy.data.objects.get("RWY26R")
    if rw:
        rot = N.new("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"; rot.invert = True
        L.new(pos.outputs[0], rot.inputs["Vector"]); rot.inputs["Angle"].default_value = rw.matrix_world.to_euler().z
        sr = N.new("ShaderNodeSeparateXYZ"); L.new(rot.outputs[0], sr.inputs[0])
        onrw = m("MULTIPLY", m("LESS_THAN", m("ABSOLUTE", sr.outputs[1]), 33.0),
                 m("MULTIPLY", m("GREATER_THAN", sr.outputs[0], -120.0), m("LESS_THAN", sr.outputs[0], 4335.0)))
        keep = m("MULTIPLY", keep, m("LESS_THAN", onrw, 0.5))
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    L.new(dist.outputs["Points"], dele.inputs["Geometry"]); L.new(m("LESS_THAN", keep, 0.5), dele.inputs["Selection"])
    st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT_COLOR"; st.domain = "POINT"; st.inputs["Name"].default_value = "gcol"
    L.new(dele.outputs[0], st.inputs["Geometry"]); L.new(it.outputs["Color"], st.inputs["Value"])
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "INT"; rv.inputs["Min"].default_value = 0; rv.inputs["Max"].default_value = 3
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"; rr.inputs["Min"].default_value = (0, 0, 0); rr.inputs["Max"].default_value = (0, 0, 6.283)
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"; rs.inputs["Min"].default_value = 0.7; rs.inputs["Max"].default_value = 1.4
    L.new(st.outputs[0], iop.inputs["Points"]); L.new(ci.outputs[0], iop.inputs["Instance"])
    L.new(rv.outputs[0], iop.inputs["Instance Index"]); L.new(rr.outputs[0], iop.inputs["Rotation"]); L.new(rs.outputs[0], iop.inputs["Scale"])
    L.new(iop.outputs[0], go.inputs[0])
    md = host.modifiers.new("Grass", "NODES"); md.node_group = ng
    return host
