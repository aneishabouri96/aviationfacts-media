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
    s = float(os.environ.get("LINEUP_S", TOTAL - 40.0)); p, hd, z = place(s)
    # Chirac's Air France 747 holding short on a taxiway beside the line-up (position = reconstruction)
    r = other("B747_AF"); put(r, float(os.environ.get("B747_X", 190.0)), float(os.environ.get("B747_Y", -125.0)), math.radians(float(os.environ.get("B747_HD", 90.0))))
    bx, by = float(os.environ.get("B747_X", 190.0)), float(os.environ.get("B747_Y", -125.0))
    mx, my = (p.x + bx)/2, (p.y + by)/2
    c, t = cam("CAM_lineup", (mx + 380, my - 330, z + 12.0), (mx, my, z + 5.0), float(os.environ.get("LENS", 70)))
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
