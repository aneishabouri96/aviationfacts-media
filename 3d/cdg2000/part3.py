"""AF4590 long video part 3 ground scenes (CDG 2000), test stills / animation.
usage: blender -b -P part3.py -- <runway.blend> <concorde_af.blend|none> <outdir> <shot> [frame ...]
Shots: stand (3.3 engine start, heat shimmer), taxi_top (3.4 Romeo, from above), runway_empty (3.5 end),
       lineup (3.6). Env: SPP, CYCLES_GPU=METAL, HAZE_STAGE, GRASS (shot list), NOSAVE.
Taxi route (runway-local coords, x along 26R take-off direction, y south): stand at T2 apron -> outer parallel
taxiway (y=-312) east -> link at x=45 -> line-up, brake release 75 m from the runway end (BEA: 65-85 m).
Stand position is NOT documented (BEA) -> plausible T2 stand, labelled reconstruction."""
import bpy, sys, math, os, importlib.util
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
RWY, CONC, OUT, SHOT = a[0], a[1], a[2], a[3]; FRAMES = [int(f) for f in a[4:]] or [1]
HERE = os.path.dirname(os.path.abspath(__file__))
def mod(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(HERE, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
bpy.ops.wm.open_mainfile(filepath=RWY, load_ui=False)
sc = bpy.context.scene; root = bpy.data.objects["RWY26R"]
if os.environ.get("CYCLES_GPU"):
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = os.environ["CYCLES_GPU"]; pr.get_devices()
    for dv in pr.devices: dv.use = dv.type != "CPU"
    sc.cycles.device = "GPU"
if CONC == "none":
    cr = bpy.data.objects.new("CONCORDE_ROOT", None); sc.collection.objects.link(cr)
else:
    with bpy.data.libraries.load(CONC, link=False) as (src, dst): dst.objects = list(src.objects)
    coll = bpy.data.collections.new("Concorde"); sc.collection.children.link(coll)
    for o in dst.objects:
        if o is not None: coll.objects.link(o)
    cr = bpy.data.objects["CONCORDE_ROOT"]
cr_base = cr.matrix_basis.copy()
holder = bpy.data.objects.new("CONCORDE_POS", None); sc.collection.objects.link(holder); holder.parent = root
cr.parent = holder; cr.matrix_parent_inverse.identity(); cr.matrix_basis = cr_base
# ground stance (frame 250 of the model = gear down, nose up position)
TH = math.atan2(1.47 - 0.41, 12.46 + 5.72)
pm = Vector((-5.72, 0, 0.41)); Rm = Matrix.Rotation(TH, 3, "Y"); off = pm - Rm @ pm
STANCE = Vector((off.x, 0, off.z - 0.41))

# ---------------- taxi path (runway-local) ----------------
CTRL = [(2700, -470), (2700, -380), (2690, -330), (2640, -312), (1500, -312), (300, -312), (110, -310), (60, -285),
        (45, -240), (45, -90), (48, -35), (58, -10), (75, 0), (90, 0)]
def catmull(pts, n=40):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = [Vector((*P[j], 0)) for j in (i-1, i, i+1, i+2)]
        for k in range(n):
            t = k/n
            out.append(0.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (-p0 + 3*p1 - 3*p2 + p3)*t**3))
    out.append(Vector((*pts[-1], 0))); return out
PATH = catmull(CTRL)
CUM = [0.0]
for i in range(1, len(PATH)): CUM.append(CUM[-1] + (PATH[i] - PATH[i-1]).length)
TOTAL = CUM[-2]
def at(s):
    s = max(0.0, min(TOTAL, s))
    lo, hi = 0, len(CUM) - 1
    while hi - lo > 1:
        m = (lo + hi)//2
        if CUM[m] <= s: lo = m
        else: hi = m
    t = (s - CUM[lo])/max(1e-6, CUM[lo+1] - CUM[lo]); p = PATH[lo].lerp(PATH[lo+1], t)
    d = PATH[min(lo+2, len(PATH)-1)] - PATH[max(lo-1, 0)]
    return p, math.atan2(d.y, d.x)
S_LINEUP = TOTAL - 15.0     # brake release point (x=75)
S_START_TAXI = 0.0
print("taxi path length", round(TOTAL), "m")
# terrain height under a runway-local point
dg_terrain = None
def ground_z(xr, yr):
    from mathutils.bvhtree import BVHTree
    global dg_terrain
    if dg_terrain is None:
        dg = bpy.context.evaluated_depsgraph_get()
        dg_terrain = [BVHTree.FromObject(o, dg) for o in bpy.data.objects if o.name.startswith("Terrain_cdg2000_z17")]
    w = root.matrix_world @ Vector((xr, yr, 0))
    best = 0.0
    for t in dg_terrain:
        h = t.ray_cast(Vector((w.x, w.y, 2000)), Vector((0, 0, -1)))
        if h[0] is not None: best = h[0].z
    return best - root.matrix_world.translation.z

def place(s):
    p, hd = at(s)
    z = ground_z(p.x, p.y)
    holder.location = Vector((p.x, p.y, z)) + Matrix.Rotation(hd, 3, "Z") @ STANCE
    holder.rotation_euler = (0, TH, hd)   # Euler XYZ: pitch about local Y then heading
    holder.rotation_mode = "ZYX"; holder.rotation_euler = (0, TH, hd)
    return p, hd, z

def cam(name, loc, tgt, lens, parent=root):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 60000; cd.clip_start = 0.2
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c); c.parent = parent; c.location = loc
    t = bpy.data.objects.new(name + "_t", None); sc.collection.objects.link(t); t.parent = parent; t.location = tgt
    k = c.constraints.new("TRACK_TO"); k.target = t; k.track_axis = "TRACK_NEGATIVE_Z"; k.up_axis = "UP_Y"
    return c, t

def heat_shimmer(strength=0.25):
    """Refracting sheets behind the four nozzles: IOR ~1, animated noise bump = heat haze. Parented to the aircraft."""
    m = bpy.data.materials.new("HeatShimmer"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); rf = nt.nodes.new("ShaderNodeBsdfRefraction"); rf.inputs["IOR"].default_value = 1.0
    rf.inputs["Roughness"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    vt = nt.nodes.new("ShaderNodeValue"); vt.name = "TIME"
    drv = vt.outputs[0].driver_add("default_value"); drv.driver.expression = "frame/30.0"
    cxyz = nt.nodes.new("ShaderNodeCombineXYZ"); mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = -6.0
    L.new(vt.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], cxyz.inputs[0]); L.new(cxyz.outputs[0], mp.inputs["Location"])
    no = nt.nodes.new("ShaderNodeTexNoise"); no.noise_dimensions = "4D"; no.inputs["Scale"].default_value = 1.6; no.inputs["Detail"].default_value = 3
    L.new(mp.outputs[0], no.inputs["Vector"]); L.new(vt.outputs[0], no.inputs["W"])
    # fade out with distance behind the nozzle and at the sheet edges
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0])
    fx = nt.nodes.new("ShaderNodeMath"); fx.operation = "SUBTRACT"; fx.inputs[0].default_value = 1.0; L.new(sp.outputs[0], fx.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = strength
    sfac = nt.nodes.new("ShaderNodeMath"); sfac.operation = "MULTIPLY"; L.new(fx.outputs[0], sfac.inputs[0]); sfac.inputs[1].default_value = 1.0
    L.new(sfac.outputs[0], bump.inputs["Strength"]); L.new(no.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], rf.inputs["Normal"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    L.new(sfac.outputs[0], mix.inputs[0]); L.new(tr.outputs[0], mix.inputs[1]); L.new(rf.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
    obs = []
    for y in (-5.6, -2.9, 2.9, 5.6):
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        o = bpy.context.object; o.name = f"Shimmer_{y}"
        o.scale = (14.0, 1.0, 2.6); o.rotation_euler = (math.radians(90), 0, 0)
        o.parent = cr; o.matrix_parent_inverse.identity()
        o.location = (-22.0 - 7.0, y, 2.4)          # nozzle exit approx. x=-22 (model space), sheet extends 14 m aft
        o.data.materials.append(m); o.visible_shadow = False; o.visible_diffuse = False; obs.append(o)
        for c in list(o.users_collection): c.objects.unlink(o)
        sc.collection.objects.link(o)
    return obs


# ---------------- clean taxiway geometry (replaces the photo classifier in the filmed area) ----------------
MASK_P3 = os.environ.get("MASK_P3", os.path.join(HERE, "ortho", "cdg2000_z17_mask_p3.png"))
if os.path.exists(MASK_P3):
    for im_ in bpy.data.images:
        if im_.name.startswith("cdg2000_z17_mask"): im_.filepath = MASK_P3; im_.reload()
def taxi_material():
    m = bpy.data.materials.new("Taxiway2000"); nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], sp.inputs[0]); U, V = sp.outputs[0], sp.outputs[1]
    def mth(op, x, y=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def noise(sc_, det=4, vec=None):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc_; n.inputs["Detail"].default_value = det
        if vec is not None: L.new(vec, n.inputs["Vector"])
        return n.outputs["Fac"]
    def mixc(f, a_, c_):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; L.new(f, n.inputs["Factor"])
        if isinstance(a_, tuple): n.inputs[6].default_value = a_
        else: L.new(a_, n.inputs[6])
        if isinstance(c_, tuple): n.inputs[7].default_value = c_
        else: L.new(c_, n.inputs[7])
        return n.outputs[2]
    av = mth("ABSOLUTE", V)
    conc = mth("LESS_THAN", av, 11.5)
    # 5 m concrete slabs with seams + per-slab tone
    su, sv = mth("DIVIDE", U, 5.0), mth("DIVIDE", mth("ADD", V, 11.5), 5.75)
    fu = mth("ABSOLUTE", mth("SUBTRACT", mth("FRACT", su), 0.5)); fv = mth("ABSOLUTE", mth("SUBTRACT", mth("FRACT", sv), 0.5))
    seam = mth("MAXIMUM", mth("GREATER_THAN", fu, 0.494), mth("GREATER_THAN", fv, 0.495))
    cell = N.new("ShaderNodeCombineXYZ"); L.new(mth("FLOOR", su), cell.inputs[0]); L.new(mth("FLOOR", sv), cell.inputs[1])
    wn = N.new("ShaderNodeTexWhiteNoise"); L.new(cell.outputs[0], wn.inputs["Vector"])
    tone = mth("ADD", 0.93, mth("MULTIPLY", wn.outputs["Value"], 0.12))
    st = mth("ADD", 0.9, mth("MULTIPLY", noise(0.35, 6), 0.2))
    cv = mth("MULTIPLY", mth("MULTIPLY", tone, st), mth("SUBTRACT", 1.0, mth("MULTIPLY", seam, 0.35)))
    cv = mth("MULTIPLY", cv, 0.46)
    # rubber / oil along the nose-wheel and main-gear tracks
    rub = mth("MULTIPLY", mth("ADD", mth("MULTIPLY", mth("EXPONENT", mth("MULTIPLY", mth("MULTIPLY", V, V), -0.35)), 0.8),
                                    mth("MULTIPLY", mth("EXPONENT", mth("MULTIPLY", mth("MULTIPLY", mth("SUBTRACT", av, 4.5), mth("SUBTRACT", av, 4.5)), -0.25)), 0.45)),
              mth("MULTIPLY", noise(0.8, 5), 1.1))
    cv = mth("MULTIPLY", cv, mth("SUBTRACT", 1.0, mth("MINIMUM", mth("MULTIPLY", rub, 0.45), 0.6)))
    cc = N.new("ShaderNodeCombineColor")
    for i, f in enumerate((1.0, 0.99, 0.955)): L.new(mth("MULTIPLY", cv, f), cc.inputs[i])
    # asphalt shoulders, weathered
    asv = mth("MULTIPLY", mth("ADD", 0.75, mth("MULTIPLY", noise(1.5, 5), 0.5)), 0.17)
    ac = N.new("ShaderNodeCombineColor")
    for i in range(3): L.new(asv, ac.inputs[i])
    col = mixc(conc, ac.outputs[0], cc.outputs[0])
    # yellow centreline 15 cm + yellow edge lines on the concrete/shoulder joint
    yl = mth("MAXIMUM", mth("LESS_THAN", av, 0.075), mth("LESS_THAN", mth("ABSOLUTE", mth("SUBTRACT", av, 11.35)), 0.075))
    yl = mth("MULTIPLY", yl, mth("ADD", 0.75, mth("MULTIPLY", noise(3.0, 3), 0.4)))
    col = mixc(yl, col, (0.62, 0.42, 0.03, 1))
    L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.02; L.new(mth("SUBTRACT", 1.0, seam), bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    return m
def ribbon(name, pts, widths=(-19.0, -11.5, -6.0, 0.0, 6.0, 11.5, 19.0), step=4.0, lift=0.06, mat=None):
    """pts: runway-local polyline (Vector). Builds a draped strip with UV = (along metres, lateral metres)."""
    dense = [pts[0]]
    for p in pts[1:]:
        d = (p - dense[-1]).length
        if d < 1e-3: continue
        k = max(1, int(d/step))
        a0 = dense[-1]
        for i in range(1, k + 1): dense.append(a0.lerp(p, i/k))
    verts, faces, uvs = [], [], []; s_ = 0.0
    for i, p in enumerate(dense):
        t = dense[min(i+1, len(dense)-1)] - dense[max(i-1, 0)]; t.z = 0; t.normalize(); n = Vector((-t.y, t.x, 0))
        if i: s_ += (p - dense[i-1]).length
        for w in widths:
            q = p + n*w; verts.append((q.x, q.y, ground_z(q.x, q.y) + lift)); uvs.append((s_, w))
    nw = len(widths)
    for i in range(len(dense) - 1):
        for j in range(nw - 1):
            a_ = i*nw + j; faces.append((a_, a_ + 1, a_ + nw + 1, a_ + nw))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ul = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.parent = root
    me.materials.append(mat); return ob
def holding_bar(name, x, y, hd, mat):
    """ICAO holding position marking across a taxiway: 2 solid + 2 dashed yellow lines (runway side = dashed)."""
    verts, faces = [], []
    t = Vector((math.cos(hd), math.sin(hd), 0)); n = Vector((-t.y, t.x, 0))
    def quad(c, along, across):
        k = len(verts)
        for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            q = c + t*along*sa + n*across*sb; verts.append((q.x, q.y, ground_z(q.x, q.y) + 0.09))
        faces.append((k, k+1, k+2, k+3))
    base = Vector((x, y, 0))
    for off in (-0.9, -0.45): quad(base + t*off, 0.075, 11.4)
    for off in (0.45, 0.9):
        for dk in range(-6, 6):
            quad(base + t*off + n*(dk*1.9 + 0.95), 0.075, 0.45)
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.parent = root; me.materials.append(mat); return ob
TAXI_MAT = taxi_material()
YEL = bpy.data.materials.new("TaxiYellow"); YEL.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.42, 0.03, 1)
YEL.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
if not os.environ.get("NO_TAXI"):
    # Concorde's route (stops where the link meets the runway shoulder) + the link the 747 holds on
    route = [p for p in PATH if p.y < -24.0]
    ribbon("Taxi_Romeo", route, mat=TAXI_MAT)
    ribbon("Taxi_link747", [Vector((190, -312, 0)), Vector((190, -200, 0)), Vector((190, -60, 0)), Vector((185, -30, 0)), Vector((170, -24, 0))], mat=TAXI_MAT)
    holding_bar("Hold_R_45", 45.0, -90.0, math.pi/2, YEL)
    holding_bar("Hold_747", 190.0, -90.0, math.pi/2, YEL)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = int(os.environ.get("RESPCT", 100))
sc.cycles.samples = int(os.environ.get("SPP", 64))
sc.render.fps = 30
sc.frame_set(250)   # model anim frame: gear down
hp = mod("haze_post"); clouds = mod("clouds")

OTHERS = os.environ.get("OTHERS", os.path.join(os.path.dirname(CONC) if CONC != "none" else HERE, "others_af4590.blend"))
def other(name):
    """append DC10_CO / B747_AF collection from the CC BY library; returns its *_ROOT parented to the runway frame"""
    with bpy.data.libraries.load(OTHERS, link=False) as (src, dst): dst.collections = [name]
    col = dst.collections[0]; sc.collection.children.link(col)
    r = bpy.data.objects[name + "_ROOT"]; r["norm"] = [v for row in r.matrix_basis for v in row]
    r.parent = root; r.matrix_parent_inverse.identity(); return r
def put(r, xr, yr, hd, pitch=0.0, pivot=0.0, lift=0.0):
    """nose +X root on the ground at runway-local (xr, yr), heading hd (rad, local), nose-up pitch about main gear x=pivot"""
    z = ground_z(xr, yr) + lift
    R = Matrix.Rotation(hd, 4, "Z") @ Matrix.Translation((pivot, 0, 0)) @ Matrix.Rotation(-pitch, 4, "Y") @ Matrix.Translation((-pivot, 0, 0))
    nm_ = Matrix([r["norm"][i*4:(i+1)*4] for i in range(4)])     # model-space normalisation from the library
    r.matrix_basis = Matrix.Translation((xr, yr, z)) @ R @ nm_
    return z

shots = {}
if SHOT in ("dc10_roll", "b747_roll"):
    # 3.5: Continental DC-10 (then AF 747) on its take-off run on 26R, roaring past a low camera beside the runway
    holder.location = (5000, 3000, -500)
    nm = "DC10_CO" if SHOT == "dc10_roll" else "B747_AF"
    r = other(nm); xa = float(os.environ.get("AC_X", 1560.0)); pt = math.radians(float(os.environ.get("AC_PITCH", 0.0)))
    z = put(r, xa, 0.0, 0.0, pitch=pt, pivot=-3.0 if nm == "DC10_CO" else -4.0)
    c, t = cam("CAM_roll", (xa + 150.0, 62.0, z + 1.6), (xa - 5.0, 0.0, z + 5.0), float(os.environ.get("LENS", 85)))
elif SHOT == "stand":
    # 3.3: at the stand, engines spooling up (heat shimmer), camera low behind the left wing
    p, hd, z = place(0.0)
    heat_shimmer()
    c, t = cam("CAM_stand", (0, 0, 0), (0, 0, 0), 55, parent=holder)
    c.location = (-62.0, 30.0, 2.2); t.location = (-12.0, 2.0, 3.0)
elif SHOT == "taxi_top":
    # 3.4: from above, aircraft on the outer parallel taxiway heading for 26R
    s = float(os.environ.get("TAXI_S", 1700.0)); p, hd, z = place(s)
    c, t = cam("CAM_top", (p.x + 40, p.y - 25, z + 230), (p.x - 25, p.y, z), 50)
elif SHOT == "runway_empty":
    holder.location = (5000, 3000, -500)   # aircraft out of view
    c, t = cam("CAM_rwy", (1650, 60, 2.0), (2400, 0, 3.0), 85)
elif SHOT == "lineup":
    s = float(os.environ.get("LINEUP_S", TOTAL - 8.0)); p, hd, z = place(s)
    # Chirac's Air France 747 holding short on a taxiway beside the line-up (position = reconstruction)
    r = other("B747_AF"); put(r, float(os.environ.get("B747_X", 190.0)), float(os.environ.get("B747_Y", -137.0)), math.radians(float(os.environ.get("B747_HD", 90.0))))
    bx, by = float(os.environ.get("B747_X", 190.0)), float(os.environ.get("B747_Y", -137.0))
    c, t = cam("CAM_lineup", (p.x - 112.0, p.y + 40.0, z + 4.0), (p.x + 80.0, p.y - 48.0, z + 6.0), float(os.environ.get("LENS", 35)))
else:
    raise SystemExit("unknown shot " + SHOT)
sc.camera = c
GRASS = set(os.environ.get("GRASS", "").split(","))
if SHOT in GRASS:
    bpy.context.view_layer.update(); mod("grass").add_grass(sc, c)
if not os.environ.get("NO_VIEW_CLOUDS"): clouds.add_view_clouds(sc, c, seed=sum(map(ord, SHOT)))
for f in FRAMES:
    sc.frame_set(250)          # keep model pose; shimmer time via driver uses scene frame -> offset below
    out = os.path.join(OUT, f"p3_{SHOT}_{f:04d}.png")
    if f != 1:
        for o in bpy.data.objects:
            if o.name.startswith("Shimmer_"): pass
    if os.environ.get("DBG"): exec(open(os.environ["DBG"]).read()); continue
    hp.render_hazed(sc, out)
if not os.environ.get("NOSAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"p3_{SHOT}.blend"))
