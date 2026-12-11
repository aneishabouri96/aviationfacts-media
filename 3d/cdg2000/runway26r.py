"""CDG 2000 reconstruction - runway 26R (BEA: 4215 x 45 m, first 600 m tarmac, then 7.5 m slabs).
Local frame of the 'RWY26R' empty: +X = take-off direction 26R (true ~266 deg), origin = threshold 26R,
+Y = left of the aircraft. Run: python runway26r.py [out.blend] [render.png]"""
import bpy, math, sys, os
from mathutils import Vector

L, W, SH = 4215.0, 45.0, 7.5        # runway length/width, shoulder width
TARMAC = 600.0
HDG_TRUE = 265.4   # measured on IGN 2000 orthophoto (east end -> west end)
SUN_AZ, SUN_EL = 243.3, 45.8        # 25.7.2000 14:42 UTC, 49.0N 2.52E

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
OUT_BLEND = argv[0] if len(argv) > 0 else "/home/user/cdg/out/cdg2000_runway.blend"
OUT_PNG = argv[1] if len(argv) > 1 else ""

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c

C_RWY, C_MARK, C_LIGHT, C_ENV = coll("Runway26R"), coll("Markings"), coll("Lights"), coll("Environment")

root = bpy.data.objects.new("RWY26R", None)
sc.collection.objects.link(root)
root.rotation_euler = (0, 0, math.radians(90 - HDG_TRUE))   # local +X -> true heading 266

# ---------- materials ----------
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.25
    return m, nt, bsdf

def tex_coord_obj(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord"); return tc.outputs["Object"]

def mat_concrete():
    m, nt, b = node_mat("Concrete_slabs")
    co = tex_coord_obj(nt)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0; brick.squash = 1.0
    brick.inputs["Scale"].default_value = 1/7.5
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.40, 0.395, 0.37, 1)
    brick.inputs["Color2"].default_value = (0.43, 0.42, 0.395, 1)
    brick.inputs["Mortar"].default_value = (0.22, 0.215, 0.20, 1)
    brick.inputs["Bias"].default_value = 0.0
    nt.links.new(co, brick.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.08
    noise.inputs["Detail"].default_value = 8
    nt.links.new(co, noise.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.55
    nt.links.new(brick.outputs["Color"], mix.inputs["A"]); nt.links.new(noise.outputs["Fac"], mix.inputs["B"])
    # rubber deposits along the centreline near both touchdown zones (gradient along X)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(co, sep.inputs[0])
    absy = nt.nodes.new("ShaderNodeMath"); absy.operation = "ABSOLUTE"; nt.links.new(sep.outputs["Y"], absy.inputs[0])
    band = nt.nodes.new("ShaderNodeMapRange"); band.inputs["From Min"].default_value = 3.0; band.inputs["From Max"].default_value = 9.0
    band.inputs["To Min"].default_value = 1.0; band.inputs["To Max"].default_value = 0.0
    nt.links.new(absy.outputs[0], band.inputs["Value"])
    # zones: x in [150,1000] and [L-1000, L-150]
    def zone(a, bb):
        r = nt.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        r.inputs["From Min"].default_value = a; r.inputs["From Max"].default_value = bb
        nt.links.new(sep.outputs["X"], r.inputs["Value"]); return r.outputs[0]
    z1a = zone(150, 400); z1b = zone(1000, 700)
    z2a = zone(L-1000, L-700); z2b = zone(L-150, L-400)
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; nt.links.new(z1a, m1.inputs[0]); nt.links.new(z1b, m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; nt.links.new(z2a, m2.inputs[0]); nt.links.new(z2b, m2.inputs[1])
    zs = nt.nodes.new("ShaderNodeMath"); zs.operation = "ADD"; nt.links.new(m1.outputs[0], zs.inputs[0]); nt.links.new(m2.outputs[0], zs.inputs[1])
    streak = nt.nodes.new("ShaderNodeTexNoise"); streak.inputs["Scale"].default_value = 2.0
    mapst = nt.nodes.new("ShaderNodeMapping"); mapst.inputs["Scale"].default_value = (0.02, 1.0, 1.0)
    nt.links.new(co, mapst.inputs["Vector"]); nt.links.new(mapst.outputs[0], streak.inputs["Vector"])
    f1 = nt.nodes.new("ShaderNodeMath"); f1.operation = "MULTIPLY"; nt.links.new(zs.outputs[0], f1.inputs[0]); nt.links.new(band.outputs[0], f1.inputs[1])
    f2 = nt.nodes.new("ShaderNodeMath"); f2.operation = "MULTIPLY"; nt.links.new(f1.outputs[0], f2.inputs[0]); nt.links.new(streak.outputs["Fac"], f2.inputs[1])
    f3 = nt.nodes.new("ShaderNodeMath"); f3.operation = "MULTIPLY"; f3.inputs[1].default_value = 1.4; f3.use_clamp = True
    nt.links.new(f2.outputs[0], f3.inputs[0])
    rub = nt.nodes.new("ShaderNodeMix"); rub.data_type = "RGBA"
    rub.inputs["B"].default_value = (0.05, 0.05, 0.05, 1)
    nt.links.new(f3.outputs[0], rub.inputs["Factor"]); nt.links.new(mix.outputs["Result"], rub.inputs["A"])
    nt.links.new(rub.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m

def mat_asphalt(name, base=0.075):
    m, nt, b = node_mat(name)
    co = tex_coord_obj(nt)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.6; n.inputs["Detail"].default_value = 10
    nt.links.new(co, n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base*0.7, base*0.7, base*0.7, 1)
    ramp.color_ramp.elements[1].color = (base*1.6, base*1.55, base*1.5, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 40
    nt.links.new(co, fine.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m

def mat_paint():
    m, nt, b = node_mat("Paint_white")
    co = tex_coord_obj(nt)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3; n.inputs["Detail"].default_value = 6
    nt.links.new(co, n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (0.45, 0.45, 0.44, 1)
    ramp.color_ramp.elements[1].position = 0.6; ramp.color_ramp.elements[1].color = (0.80, 0.80, 0.78, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    return m

def mat_far():
    m, nt, b = node_mat("Far_ground")
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    n = nt.nodes.new("ShaderNodeTexVoronoi"); n.inputs["Scale"].default_value = 0.0025
    nt.links.new(co, n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.16, 0.15, 0.08, 1); r.color_ramp.elements[1].color = (0.36, 0.30, 0.17, 1)
    nt.links.new(n.outputs["Distance"] if "Distance" in n.outputs else n.outputs[0], r.inputs[0])
    nt.links.new(n.outputs["Color"], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 1.0
    return m

def mat_grass():
    m, nt, b = node_mat("Grass_July")
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    def noise(scale, detail=6):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail; nt.links.new(co, n.inputs["Vector"]); return n.outputs["Fac"]
    big = nt.nodes.new("ShaderNodeValToRGB")
    big.color_ramp.elements[0].position = 0.35; big.color_ramp.elements[0].color = (0.075, 0.10, 0.03, 1)
    big.color_ramp.elements[1].position = 0.70; big.color_ramp.elements[1].color = (0.26, 0.23, 0.09, 1)
    nt.links.new(noise(0.004, 10), big.inputs[0])
    mid = nt.nodes.new("ShaderNodeMix"); mid.data_type = "RGBA"; mid.blend_type = "OVERLAY"
    mid.inputs["Factor"].default_value = 0.6
    midr = nt.nodes.new("ShaderNodeValToRGB")
    midr.color_ramp.elements[0].color = (0.25, 0.25, 0.22, 1); midr.color_ramp.elements[1].color = (0.75, 0.72, 0.6, 1)
    nt.links.new(noise(0.25, 8), midr.inputs[0])
    nt.links.new(big.outputs[0], mid.inputs["A"]); nt.links.new(midr.outputs[0], mid.inputs["B"])
    # mowing stripes parallel to runway (12 m wide)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(co, sep.inputs[0])
    wav = nt.nodes.new("ShaderNodeMath"); wav.operation = "PINGPONG"; wav.inputs[1].default_value = 12
    nt.links.new(sep.outputs["Y"], wav.inputs[0])
    wr = nt.nodes.new("ShaderNodeMapRange"); wr.inputs["From Max"].default_value = 12
    wr.inputs["To Min"].default_value = 0.85; wr.inputs["To Max"].default_value = 1.1
    nt.links.new(wav.outputs[0], wr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    nt.links.new(mid.outputs["Result"], mul.inputs["A"])
    cr = nt.nodes.new("ShaderNodeCombineColor"); 
    for i in range(3): nt.links.new(wr.outputs[0], cr.inputs[i])
    nt.links.new(cr.outputs[0], mul.inputs["B"])
    nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1.0
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = 0.4
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8; bump.inputs["Distance"].default_value = 0.05
    nt.links.new(noise(18, 4), bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m

def mat_light(name, col, strength):
    m, nt, b = node_mat(name)
    b.inputs["Base Color"].default_value = (0.2, 0.2, 0.2, 1)
    b.inputs["Emission Color"].default_value = col
    b.inputs["Emission Strength"].default_value = strength
    return m

M_CON, M_ASP, M_SHO, M_PAINT, M_GRASS = mat_concrete(), mat_asphalt("Asphalt_tarmac"), mat_asphalt("Asphalt_shoulder", 0.17), mat_paint(), mat_grass()
M_LW, M_LMETAL = mat_light("Light_white", (1, 0.95, 0.85, 1), 3.0), mat_asphalt("Light_metal", 0.3)

# ---------- geometry helpers ----------
def rect(name, x0, x1, y0, y1, z, mat, col, sub=(1, 1)):
    me = bpy.data.meshes.new(name)
    verts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); ob.parent = root
    return ob

def multi_rect(name, rects, z, mat, col):
    """many rectangles in one mesh: rects = [(x0,x1,y0,y1), ...]"""
    me = bpy.data.meshes.new(name); verts, faces = [], []
    for (x0, x1, y0, y1) in rects:
        i = len(verts); verts += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; faces.append((i, i+1, i+2, i+3))
    me.from_pydata(verts, [], faces); me.update(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); ob.parent = root
    return ob

# ---------- surfaces ----------
rect("Tarmac_first600m", 0, TARMAC, -W/2, W/2, 0.0, M_ASP, C_RWY)
rect("Concrete_slabs", TARMAC, L, -W/2, W/2, 0.0, M_CON, C_RWY)
rect("Shoulder_L", -60, L+60, W/2, W/2+SH, -0.01, M_SHO, C_RWY)
rect("Shoulder_R", -60, L+60, -W/2-SH, -W/2, -0.01, M_SHO, C_RWY)
rect("Blastpad_E", -60, 0, -W/2, W/2, -0.005, M_SHO, C_RWY)
rect("Blastpad_W", L, L+60, -W/2, W/2, -0.005, M_SHO, C_RWY)
g = rect("FarGround", -2000000, L+2000000, -2000000, 2000000, -150.0, mat_far(), C_ENV)

# ---------- IGN 2000 orthophotos (Licence Ouverte 2.0, credit "Source: IGN") ----------
import json
ORTHO = os.environ.get("ORTHO_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ortho"))
K = math.cos(math.radians(48.996))           # web-mercator metres -> ground metres at CDG
ORIGIN_3857 = None                            # mercator position of the physical east end of runway 26R
def ortho_material(name, img_path):
    """2000 orthophoto with colour grade (warmer, highlights compressed) + close-range detail:
    concrete slab seams and grain on pavement, mottling and bump on grass."""
    m, nt, b = node_mat(name); L = nt.links
    img = nt.nodes.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(img_path, check_existing=True); img.interpolation = "Cubic"
    img.extension = "EXTEND"
    def mx(fac, a, bb, blend="MIX"):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
        for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], bb)):
            if isinstance(v, (int, float, tuple)): sock.default_value = v
            else: L.new(v, sock)
        return n.outputs[2]
    def mth(op, a, bb=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    warm = mx(1.0, img.outputs["Color"], (1.05, 0.99, 0.88, 1), "MULTIPLY")
    cur = nt.nodes.new("ShaderNodeRGBCurve"); c = cur.mapping.curves[3]
    c.points[0].location = (0, 0); c.points[1].location = (1, 0.80); c.points.new(0.25, 0.22); c.points.new(0.6, 0.56)
    cur.mapping.update(); L.new(warm, cur.inputs["Color"])
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 1.12; hsv.inputs["Value"].default_value = 0.9
    L.new(cur.outputs[0], hsv.inputs["Color"])
    # pavement mask from the photo: low saturation and not dark-green
    sh = nt.nodes.new("ShaderNodeSeparateColor"); sh.mode = "HSV"; L.new(img.outputs["Color"], sh.inputs[0])
    pav = mth("MULTIPLY", mth("LESS_THAN", sh.outputs[1], 0.13), mth("GREATER_THAN", sh.outputs[2], 0.30))
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    rot = nt.nodes.new("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"; rot.inputs["Angle"].default_value = 3.0613
    L.new(co, rot.inputs["Vector"])
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(rot.outputs[0], sp.inputs[0])
    seam = mth("MAXIMUM", mth("LESS_THAN", mth("FRACT", mth("DIVIDE", sp.outputs[0], 7.5)), 0.012),
                          mth("LESS_THAN", mth("FRACT", mth("DIVIDE", sp.outputs[1], 7.5)), 0.012))
    def noise(scale, lo, hi, detail=6):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        L.new(co, n.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = lo; r.inputs["To Max"].default_value = hi
        L.new(n.outputs["Fac"], r.inputs["Value"]); return r.outputs[0], n.outputs["Fac"]
    grain, _ = noise(5.0, 0.93, 1.06, 3)
    stain, _ = noise(0.06, 0.88, 1.08, 4)
    mott, _ = noise(0.6, 0.82, 1.16, 8)
    mott2, gh = noise(2.5, 0.9, 1.08, 4)
    pav_sh = mth("MULTIPLY", mth("MULTIPLY", grain, stain), mth("SUBTRACT", 1.0, mth("MULTIPLY", seam, 0.28)))
    grs_sh = mth("MULTIPLY", mott, mott2)
    shade = nt.nodes.new("ShaderNodeMix"); shade.data_type = "FLOAT"; L.new(pav, shade.inputs[0])
    L.new(grs_sh, shade.inputs[2]); L.new(pav_sh, shade.inputs[3])
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3): L.new(shade.outputs[0], cc.inputs[i])
    L.new(mx(1.0, hsv.outputs[0], cc.outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.05
    L.new(mth("MULTIPLY", gh, mth("SUBTRACT", 1.0, pav)), bump.inputs["Height"])
    bump.inputs["Strength"].default_value = 0.35; L.new(bump.outputs[0], b.inputs["Normal"])
    rough = nt.nodes.new("ShaderNodeMix"); rough.data_type = "FLOAT"; L.new(pav, rough.inputs[0])
    rough.inputs[2].default_value = 0.97; rough.inputs[3].default_value = 0.82; L.new(rough.outputs[0], b.inputs["Roughness"])
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.15
    return m

def add_ortho(stem, z):
    global ORIGIN_3857
    jp, ip = os.path.join(ORTHO, stem + ".json"), os.path.join(ORTHO, stem + ".jpg")
    if not os.path.exists(jp): print("missing ortho", stem); return None
    J = json.load(open(jp)); bb = J["bbox_3857"]
    if ORIGIN_3857 is None: raise RuntimeError("origin not set")
    ox, oy = ORIGIN_3857
    x0, x1 = (bb["minx"]-ox)*K, (bb["maxx"]-ox)*K
    y0, y1 = (bb["miny"]-oy)*K, (bb["maxy"]-oy)*K
    me = bpy.data.meshes.new(stem)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = (u, v)
    if stem in ("cdg2000_z17", "gonesse2000_z18") and not os.environ.get("PHOTO_GROUND"):
        import importlib.util as _iu
        _sp = _iu.spec_from_file_location("ground", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ground.py"))
        _gr = _iu.module_from_spec(_sp); _sp.loader.exec_module(_gr)
        me.update(); me.materials.append(_gr.airfield_material("Ground_" + stem, ip))
    else:
        me.update(); me.materials.append(ortho_material("Ortho_" + stem, ip))
    ob = bpy.data.objects.new("Ortho_" + stem, me); C_ENV.objects.link(ob)   # world frame: +X east, +Y north
    print("ortho", stem, round(x0), round(x1), round(y0), round(y1)); return ob

j17 = os.path.join(ORTHO, "cdg2000_z17.json")
if os.path.exists(j17):
    J = json.load(open(j17)); P = J["pixel_size_m_3857"]
    ORG_PX = (16032.0, 2485.0)   # physical east end of 26R measured on the z17 photo
    ORIGIN_3857 = (J["bbox_3857"]["minx"] + ORG_PX[0]*P, J["bbox_3857"]["maxy"] - ORG_PX[1]*P)
    ORTHO_OBS = {st: add_ortho(st, zz) for st, zz in (("cdg2000_z14", -0.30), ("cdg2000_z17", -0.05), ("gonesse2000_z18", -0.03))}
    DATA = os.environ.get("CITY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    if os.path.exists(os.path.join(DATA, "dem17.bil")):
        import importlib.util
        spec = importlib.util.spec_from_file_location("city3d", os.path.join(os.path.dirname(os.path.abspath(__file__)), "city3d.py"))
        city3d = importlib.util.module_from_spec(spec); spec.loader.exec_module(city3d)
        S = city3d.setup(ORTHO, DATA)
        mats = {st: ob.data.materials[0] for st, ob in ORTHO_OBS.items() if ob}
        TERR, DEM17, Z0 = city3d.make_terrain(S, C_ENV, mats)
        for st, ob in ORTHO_OBS.items():
            if ob and st in TERR: bpy.data.objects.remove(ob)
        if os.path.exists(os.path.join(DATA, "city.json")): city3d.make_buildings(S, C_ENV, DEM17)
        if not os.environ.get("T1_V1"):
            _st = importlib.util.spec_from_file_location("t1", os.path.join(os.path.dirname(os.path.abspath(__file__)), "t1.py")); _t1 = importlib.util.module_from_spec(_st); _st.loader.exec_module(_t1)
            _t1.make_t1(S, C_ENV, DEM17, city3d.world_to_lonlat)
        if os.path.exists(os.path.join(DATA, "veg.json")) and not os.environ.get("NO_TREES"): city3d.make_trees(S, C_ENV, DEM17)
        if os.path.exists(os.path.join(DATA, "roads.json")) and not os.environ.get("NO_ROADS"):
            _sr = importlib.util.spec_from_file_location("roads", os.path.join(os.path.dirname(os.path.abspath(__file__)), "roads.py")); _rd = importlib.util.module_from_spec(_sr); _sr.loader.exec_module(_rd)
            _rd.make_roads(S, C_ENV)
        _a320 = os.environ.get("A320_GLB", "/mnt/project-files/3d/modelle/airbus_a320-200_v2.glb")
        if os.path.exists(_a320) and not os.environ.get("NO_APRON"):
            _sa = importlib.util.spec_from_file_location("apron", os.path.join(os.path.dirname(os.path.abspath(__file__)), "apron.py")); _ap = importlib.util.module_from_spec(_sa); _sa.loader.exec_module(_ap)
            _ap.make_apron(S, C_ENV, DEM17, city3d.world_to_lonlat, city3d.runway_flatten)
        if os.path.exists(os.path.join(DATA, "ext_city.json")) and not os.environ.get("NO_FAR"):
            _here = os.path.dirname(os.path.abspath(__file__))
            _s2 = importlib.util.spec_from_file_location("buildings2", os.path.join(_here, "buildings2.py")); _b2 = importlib.util.module_from_spec(_s2); _s2.loader.exec_module(_b2)
            _s3 = importlib.util.spec_from_file_location("far_city", os.path.join(_here, "far_city.py")); _fc = importlib.util.module_from_spec(_s3); _s3.loader.exec_module(_fc)
            DEM14 = city3d.DEM(os.path.join(DATA, "dem14.bil"), 1400, 1000, 2.24, 48.835, 2.86, 49.14, Z0)
            _fc.make_far_buildings(S, C_ENV, DEM14, city3d.world_to_lonlat, _b2)
            if "GN_Trees" in bpy.data.node_groups: _fc.make_far_trees(S, C_ENV, DEM14, city3d.world_to_lonlat)
else:
    print("no ortho found in", ORTHO)

def world_from_lonlat(lon, lat):
    R = 6378137.0
    x = math.radians(lon)*R; y = R*math.log(math.tan(math.pi/4 + math.radians(lat)/2))
    return ((x-ORIGIN_3857[0])*K, (y-ORIGIN_3857[1])*K)

# ---------- markings (ICAO Annex 14, 45 m runway) ----------
Z = 0.012
def end_marks(sign, x_thr, digits, letter):
    """sign=+1 for 26R end (runway extends to +X), -1 for 08L end."""
    rs = []
    # threshold piano keys: 12 stripes 30 m x 1.8 m, starting 6 m from threshold
    ys = []
    for k in range(6):
        y = 1.8 + k*3.6           # central gap 3.6 m
        ys += [y, -y-1.8]
    for y in ys:
        a, b = x_thr + sign*6, x_thr + sign*36
        rs.append((min(a, b), max(a, b), y, y+1.8))
    # aiming point at 400 m: 60 x 10 m, inner edges 9 m from CL
    for y in (9.0, -19.0):
        a, b = x_thr + sign*400, x_thr + sign*460
        rs.append((min(a, b), max(a, b), y, y+10))
    # touchdown zone pairs
    tdz = [(150, 3), (300, 3), (550, 2), (700, 2), (850, 1), (1000, 1)]
    for d, n in tdz:
        for side in (1, -1):
            for j in range(n):
                y0 = 9.0 + j*3.3
                y = y0 if side > 0 else -y0-1.8
                a, b = x_thr + sign*d, x_thr + sign*(d+22.5)
                rs.append((min(a, b), max(a, b), y, y+1.8))
    multi_rect(f"Marks_end_{digits}{letter}", rs, Z, M_PAINT, C_MARK)
    # designation: letter closest to threshold, number beyond (seen from approach)
    for txt, dist in ((letter, 48), (digits, 63)):
        cu = bpy.data.curves.new(f"txt_{txt}", "FONT"); cu.body = txt
        cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = 13.0
        ob = bpy.data.objects.new(f"Desig_{digits}{letter}_{txt}", cu); C_MARK.objects.link(ob); ob.parent = root
        ob.location = (x_thr + sign*dist, 0, Z)
        # text reads upright for approaching pilot: its 'up' points along travel direction
        ob.rotation_euler = (0, 0, math.radians(-90 if sign > 0 else 90))
        ob.scale = (1.0, 1.0, 1.0)
        ob.data.materials.append(M_PAINT)

THR26R = 655.0   # displaced threshold 26R measured on the IGN 2000 photo (arrows in front of it)
end_marks(+1, THR26R, "26", "R")
# displaced-threshold arrows (pointing in take-off direction) + transverse threshold bar
arr_rects, arr_tris = [], []
x = 40.0
while x + 20 < THR26R - 20:
    arr_rects.append((x, x+14, -0.45, 0.45)); arr_tris.append(((x+14, -1.6), (x+20, 0.0), (x+14, 1.6))); x += 66
multi_rect("Displaced_arrows", arr_rects, Z, M_PAINT, C_MARK)
me = bpy.data.meshes.new("Displaced_arrowheads"); vv, ff = [], []
for t in arr_tris:
    i = len(vv); vv += [(t[0][0], t[0][1], Z), (t[1][0], t[1][1], Z), (t[2][0], t[2][1], Z)]; ff.append((i, i+1, i+2))
me.from_pydata(vv, [], ff); me.update(); me.materials.append(M_PAINT)
oh = bpy.data.objects.new("Displaced_arrowheads", me); C_MARK.objects.link(oh); oh.parent = root
multi_rect("Threshold_bar_26R", [(THR26R-1.8, THR26R, -W/2+1.4, W/2-1.4)], Z, M_PAINT, C_MARK)
end_marks(-1, L, "08", "L")
# centreline: 30 m stripe / 20 m gap, 0.9 m wide, between the designations
cl = []
x = THR26R + 90.0
while x + 30 < L - 90:
    cl.append((x, x+30, -0.45, 0.45)); x += 50
multi_rect("Centreline", cl, Z, M_PAINT, C_MARK)
multi_rect("Edge_stripes", [(0, L, W/2-1.4, W/2-0.5), (0, L, -W/2+0.5, -W/2+1.4)], Z, M_PAINT, C_MARK)

# ---------- lights: edge every 60 m (raised), centreline every 15 m (inset) ----------
def instanced(name, mesh, positions, col):
    for i, p in enumerate(positions):
        ob = bpy.data.objects.new(f"{name}_{i:04d}", mesh); col.objects.link(ob); ob.parent = root; ob.location = p

bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=0.35)
edge = bpy.context.active_object; edge.data.name = "EdgeLight"; edge.data.materials.append(M_LMETAL)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.08, location=(0, 0, 0.2))
dome = bpy.context.active_object; dome.data.materials.append(M_LW)
bpy.ops.object.select_all(action="DESELECT"); edge.select_set(True); dome.select_set(True)
bpy.context.view_layer.objects.active = edge; bpy.ops.object.join()
edge_mesh = edge.data
for v in edge_mesh.vertices: v.co.z += 0.175
bpy.data.objects.remove(edge)
pos = []
x = 0.0
while x <= L:
    pos += [(x, W/2+1.5, 0), (x, -W/2-1.5, 0)]; x += 60
instanced("EdgeL", edge_mesh, pos, C_LIGHT)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.15, depth=0.02)
cl_ob = bpy.context.active_object; cl_mesh = cl_ob.data; cl_mesh.name = "CLLight"; cl_mesh.materials.append(M_LW)
bpy.data.objects.remove(cl_ob)
instanced("CLL", cl_mesh, [(x, 0.0, 0.01) for x in [i*15.0 for i in range(1, int(L/15))]], C_LIGHT)

# ---------- strip marker (BEA: shoulder, slab 152 = ~1,740 m) -> placeholder empty for later ----------
strip = bpy.data.objects.new("MARK_strip_slab152", None); sc.collection.objects.link(strip)
strip.parent = root; strip.location = (TARMAC + 152*7.5, 3.9, 0.02)   # under left main gear (track ~7.7 m)
strip.empty_display_size = 2

# ---------- sun + sky ----------
sun_vec = Vector((math.sin(math.radians(SUN_AZ))*math.cos(math.radians(SUN_EL)),
                  math.cos(math.radians(SUN_AZ))*math.cos(math.radians(SUN_EL)),
                  math.sin(math.radians(SUN_EL))))
if not os.environ.get("NO_CLOUDS"):
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("clouds", os.path.join(os.path.dirname(os.path.abspath(__file__)), "clouds.py"))
    _cl = _iu.module_from_spec(_sp); _sp.loader.exec_module(_cl)
    if os.environ.get("VOLUME_CLOUDS"):
        _cc = coll("Clouds_2-8Cu_540m"); _cl.add_clouds(_cc)
        bpy.context.scene.cycles.volume_max_steps = 96; bpy.context.scene.cycles.volume_step_rate = 2.0
ld = bpy.data.lights.new("Sun_1442UTC", "SUN"); ld.energy = 8.0; ld.angle = math.radians(0.55)
ls = bpy.data.objects.new("Sun_1442UTC", ld); C_ENV.objects.link(ls)
ls.rotation_euler = (-sun_vec).to_track_quat("-Z", "Y").to_euler()
world = bpy.data.worlds.new("Sky_2000-07-25"); sc.world = world; world.use_nodes = True
wnt = world.node_tree; bg = wnt.nodes["Background"]
sky = wnt.nodes.new("ShaderNodeTexSky")
try:
    for t in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA"):
        try: sky.sky_type = t; break
        except Exception: pass
    sky.sun_disc = False
    sky.sun_elevation = math.radians(SUN_EL)
    sky.sun_rotation = math.radians(90 - SUN_AZ)   # blender: from +X ccw
    sky.altitude = 100
    if hasattr(sky, "air_density"): sky.air_density = 1.0
    if hasattr(sky, "aerosol_density"): sky.aerosol_density = 0.8
except Exception as e:
    print("sky warn", e)
wnt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.05
print("sky type", sky.sky_type)
if not os.environ.get("NO_CLOUDS"):
    _az = math.radians(90 - SUN_AZ); _cl.add_sky_clouds(world, sky, bg, sun_dir=(math.cos(_az), math.sin(_az), 0))

# ---------- test camera: 1.7 m above shoulder at 1,800 m, looking back down the runway (towards threshold) ----------
cd = bpy.data.cameras.new("CAM_test"); cd.lens = 35; cd.clip_end = 20000
cam = bpy.data.objects.new("CAM_test", cd); sc.collection.objects.link(cam); cam.parent = root
cam.location = (1790.0, -34.0, 1.3)
tgt = bpy.data.objects.new("CAM_test_target", None); sc.collection.objects.link(tgt); tgt.parent = root
tgt.location = (1000.0, 4.0, 4.0)
tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
sc.camera = cam
# aerial overview camera: 600 m up south-east of the threshold, looking WSW along the take-off path to Gonesse
ca = bpy.data.cameras.new("CAM_aerial"); ca.lens = 30; ca.clip_end = 40000
cama = bpy.data.objects.new("CAM_aerial", ca); sc.collection.objects.link(cama); cama.parent = root
cama.location = (-900.0, -1300.0, 650.0)
tga = bpy.data.objects.new("CAM_aerial_target", None); sc.collection.objects.link(tga); tga.parent = root
tga.location = (2600.0, 300.0, 0.0)
t2 = cama.constraints.new("TRACK_TO"); t2.target = tga; t2.track_axis = "TRACK_NEGATIVE_Z"; t2.up_axis = "UP_Y"
if os.environ.get("CAM") == "aerial": sc.camera = cama

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.exposure = -1.0
try: sc.view_settings.look = "None"
except Exception: pass
# haze: simple mist via volume is slow -> rely on sky; distance fog added in compositing later
vl = sc.view_layers[0]; vl.use_pass_mist = True
world.mist_settings.start = 80; world.mist_settings.depth = 9000; world.mist_settings.falloff = "QUADRATIC"
def build_comp():
    haze = (0.72, 0.78, 0.86, 1)
    if hasattr(sc, "compositing_node_group"):
        ng = bpy.data.node_groups.new("Comp_haze", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); out = ng.nodes.new("NodeGroupOutput")
        mix = ng.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[7].default_value = haze
        pw = ng.nodes.new("ShaderNodeMath"); pw.operation = "MULTIPLY"; pw.inputs[1].default_value = 0.85
        ng.links.new(rl.outputs["Mist"], pw.inputs[0]); ng.links.new(pw.outputs[0], mix.inputs[0])
        ng.links.new(rl.outputs["Image"], mix.inputs[6])
        ng.links.new(mix.outputs[2], out.inputs[0]); sc.compositing_node_group = ng
    else:
        sc.use_nodes = True; nt = sc.node_tree
        rl = nt.nodes["Render Layers"]; comp = nt.nodes["Composite"]
        mix = nt.nodes.new("CompositorNodeMixRGB"); mix.inputs[2].default_value = haze
        nt.links.new(rl.outputs["Mist"], mix.inputs[0]); nt.links.new(rl.outputs["Image"], mix.inputs[1]); nt.links.new(mix.outputs[0], comp.inputs[0])
try: build_comp()
except Exception as e: print("COMP FAIL", e)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("saved", OUT_BLEND)
def render_hazed(out_png, haze=(0.66, 0.71, 0.80), dist=26000.0, maxf=0.9):
    import numpy as np
    sc.render.use_compositing = False
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    sc.render.filepath = out_png; bpy.ops.render.render(write_still=True)
    # depth pass via material override (emission = view distance / 50 km)
    dm = bpy.data.materials.new("DEPTH"); dm.use_nodes = True; nt = dm.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    cam = nt.nodes.new("ShaderNodeCameraData"); dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 50000
    em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(cam.outputs["View Distance"], dv.inputs[0]); nt.links.new(dv.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    vl = sc.view_layers[0]; vl.material_override = dm
    old = (sc.cycles.samples, sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, sc.cycles.use_denoising)
    wst = sc.world.node_tree.nodes["Background"].inputs[1].default_value
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.view_settings.view_transform = "Raw"; sc.view_settings.exposure = 0
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"
    dp = out_png + ".depth.exr"; sc.render.filepath = dp; bpy.ops.render.render(write_still=True)
    vl.material_override = None
    sc.cycles.samples, sc.view_settings.view_transform, _, sc.view_settings.exposure, sc.cycles.use_denoising = old
    try: sc.view_settings.look = old[2]
    except Exception: pass
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = wst
    a = bpy.data.images.load(out_png); a.colorspace_settings.name = "Non-Color"; d = bpy.data.images.load(dp)
    w, h = a.size
    A = np.empty(w*h*4, np.float32); a.pixels.foreach_get(A); A = A.reshape(h, w, 4)
    d.colorspace_settings.name = "Non-Color"
    D = np.empty(w*h*4, np.float32); d.pixels.foreach_get(D); D = D.reshape(h, w, 4)[..., 0] * 50000.0
    D[D <= 0] = 1e6   # sky
    f = (1 - np.exp(-D / dist)) * maxf
    f[D >= 1e6] = 0.0
    A[..., :3] = A[..., :3] * (1 - f[..., None]) + np.array(haze, np.float32) * f[..., None]
    o = bpy.data.images.new("hazed", w, h, alpha=True, float_buffer=True); o.colorspace_settings.name = "Non-Color"
    o.pixels.foreach_set(A.ravel()); o.filepath_raw = out_png; o.file_format = "PNG"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    o.save()
    os.remove(dp); print("rendered", out_png)

if OUT_PNG:
    render_hazed(OUT_PNG)
