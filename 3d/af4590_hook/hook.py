"""AF4590 long video - part 1 hook (0:00-1:00). Builds on 3d/cdg2000/runway26r.py base scene.
Usage: python hook.py base.blend out.blend [SHOT FRAME out.png ...]
Env: CONCORDE_BLEND = path to CGTrader concorde .blend (else a grey proxy is used).
World frame (from runway26r.py): origin = physical east end of 26R, +X east, +Y north, metres.
Time: frame 0 = 16:43:13 local (lift-off, BEA 14:43:13 UTC), FPS 30. Label all shots "Reconstruction".
"""
import bpy, math, sys, os
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
BASE, OUT = argv[0], argv[1]
JOBS = argv[2:]
FPS = 30
bpy.ops.wm.open_mainfile(filepath=BASE)
sc = bpy.context.scene
sc.render.fps = FPS
F_MIN, F_MAX = -360, 80 * FPS          # Blender scene frames cannot be negative; keys/renders use these directly
sc.frame_start, sc.frame_end = 0, F_MAX

def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C_AC, C_FX, C_CAM = coll("Concorde"), coll("FX"), coll("Cameras")

# ---------------- flight path ----------------
HDG = math.radians(265.4)
U = Vector((math.sin(HDG), math.cos(HDG)))
LIFTOFF = U * 3000.0                       # ~3,000 m from the east end of 26R
CRASH = Vector((-10134.0, -1470.0))        # Hotelissimo, La Patte d'Oie, Gonesse (48.9856N 2.4722E)
P1 = LIFTOFF + U * 2600.0
def bez(s):
    return (1-s)**2*LIFTOFF + 2*(1-s)*s*P1 + s**2*CRASH
# arc-length table
N = 2000; pts = [bez(i/N) for i in range(N+1)]
cum = [0.0]
for i in range(N): cum.append(cum[-1] + (pts[i+1]-pts[i]).length)
TOTAL = cum[-1]
def at_dist(d):
    d = max(0.0, min(TOTAL, d)); lo, hi = 0, N
    while hi - lo > 1:
        m = (lo+hi)//2
        if cum[m] < d: lo = m
        else: hi = m
    f = (d-cum[lo])/max(1e-6, cum[hi]-cum[lo])
    return pts[lo].lerp(pts[hi], f), (pts[hi]-pts[lo]).normalized()
# terrain (IGN RGE ALTI via city3d.py), relative to the east end of 26R; flight height is kept above smoothed terrain
TERR = None
TERR0 = None
CDG = os.environ.get("CDG_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cdg2000"))
try:
    sys.path.insert(0, CDG); import city3d
    S_ = city3d.setup(os.path.join(CDG, "ortho"), os.path.join(CDG, "data"))
    Z0 = city3d.DEM(os.path.join(CDG, "data", "dem17.bil"), 2400, 840, 2.44, 48.975, 2.62, 49.017, 0).at(*city3d.world_to_lonlat(S_, 0, 0))
    _d14 = city3d.DEM(os.path.join(CDG, "data", "dem14.bil"), 1400, 1000, 2.24, 48.835, 2.86, 49.14, Z0)
    def TERR(x, y):
        return (sum(_d14.at(*city3d.world_to_lonlat(S_, x+dx, y+dy)) for dx, dy in ((0, 0), (300, 0), (-300, 0), (0, 300), (0, -300))) / 5.0) * (1 - city3d.runway_flatten(x, y))
    def TERR0(x, y):
        return _d14.at(*city3d.world_to_lonlat(S_, x, y)) * (1 - city3d.runway_flatten(x, y))
    print("terrain on, crash site rel. height", round(TERR(-10134, -1470), 1))
except Exception as e:
    print("no terrain", e)
V = 96.0      # m/s (~187 kt), BEA: ~200 kt max, could not accelerate
def state(t):
    """position (Vector3), heading vector 2D, pitch, roll for time t (s after lift-off)"""
    if t < 0:   # still on the runway
        p2 = LIFTOFF + U * (V * t); fwd = U; h = 0.0
    else:
        p2, fwd = at_dist(V * t)
        h = 62.0 * (1 - math.exp(-t / 10.0))       # levels off around 200 ft (BEA max ~200 ft)
    pitch = math.radians(9.7 if t >= 0 else 9.7 * max(0, 1 + t / 1.5))   # model rests 3.3 deg nose-up -> body ~13 deg
    roll = math.radians(-3.0 - 1.5 * math.sin(t * 0.7)) if t > 0 else 0.0   # slight left bank
    if TERR and t > 0: h += TERR(p2.x, p2.y)
    return Vector((p2.x, p2.y, h + 0.0)), fwd, pitch, roll

ac = bpy.data.objects.new("AC_ROOT", None); C_AC.objects.link(ac)
ac.rotation_mode = "XYZ"
for f in range(F_MIN, F_MAX + 1, 2):
    t = f / FPS
    p, fwd, pitch, roll = state(t)
    yaw = math.atan2(fwd.y, fwd.x)
    ac.location = p
    ac.rotation_euler = Euler((roll, -pitch, yaw), "XYZ")   # local +X = nose
    ac.keyframe_insert("location", frame=f); ac.keyframe_insert("rotation_euler", frame=f)

# ---------------- aircraft ----------------
LEN = 61.66   # Concorde length
def proxy():
    me = bpy.data.meshes.new("ConcordeProxy")
    verts, faces = [], []
    # fuselage as 16-gon tube, nose at +X
    R = 1.45; seg = 16; xs = [LEN/2, LEN/2-4, LEN/2-12, -LEN/2+6, -LEN/2]
    rs = [0.05, 0.9, R, R, 0.6]
    for xi, ri in zip(xs, rs):
        for k in range(seg):
            a = 2*math.pi*k/seg; verts.append((xi, ri*math.cos(a), ri*math.sin(a)+1.2))
    for j in range(len(xs)-1):
        for k in range(seg):
            a, b = j*seg+k, j*seg+(k+1) % seg
            faces.append((a, b, b+seg, a+seg))
    o = len(verts)
    verts += [(12, 0, 0.6), (-LEN/2+3, 12.8, 0.4), (-LEN/2+3, -12.8, 0.4)]
    faces.append((o, o+1, o+2))
    me.from_pydata(verts, [], faces); me.update()
    m = bpy.data.materials.new("Proxy_white"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
    me.materials.append(m)
    ob = bpy.data.objects.new("ConcordeProxy", me); C_AC.objects.link(ob); ob.parent = ac
    return [ob]

POSE_FRAME = int(os.environ.get("POSE_FRAME", "250"))   # model anim: 0 = gear up/nose up, 250 = gear down/nose lowered
def import_concorde(path):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    objs = [o for o in dst.objects if o is not None]
    for o in objs: C_AC.objects.link(o)
    # freeze the model's own animation at POSE_FRAME so our timeline does not drive gear/nose
    keep_f = sc.frame_current; sc.frame_set(POSE_FRAME)
    frozen = {o: o.matrix_basis.copy() for o in objs}
    curves = {c: c.eval_time for c in bpy.data.curves if c.animation_data}
    for o in objs:
        if o.animation_data: o.animation_data_clear()
    for c, et in curves.items(): c.animation_data_clear(); c.eval_time = et
    for o, mb in frozen.items(): o.matrix_basis = mb
    sc.frame_set(keep_f)
    root = bpy.data.objects["CONCORDE_ROOT"]
    M = root.matrix_basis.copy(); root.parent = ac; root.matrix_parent_inverse.identity(); root.matrix_basis = M
    return objs

cb = os.environ.get("CONCORDE_BLEND")
ac_objs = import_concorde(cb) if cb and os.path.exists(cb) else proxy()
print("AC OBJS", len(ac_objs))

# ---------------- fire + smoke (shader volumes, stream backwards in aircraft frame) ----------------
# BEA: fuel leak from tank 5 (left wing, inboard of engines 1/2), flame behind the left main gear / engines 1-2.
FIRE_ORIGIN = Vector(tuple(float(v) for v in os.environ.get("FIRE_ORIGIN", "-6,4.4,3.6").split(",")))     # aircraft local, under the left wing (proxy coords; adjusted for real model)

def cone(name, length, r0, r1, seg=32, rings=24):
    me = bpy.data.meshes.new(name); verts, faces = [], []
    for j in range(rings+1):
        s = j/rings; x = -length*s; r = r0 + (r1-r0)*(s**0.8)
        for k in range(seg):
            a = 2*math.pi*k/seg; verts.append((x, r*math.cos(a), r*math.sin(a)))
    for j in range(rings):
        for k in range(seg):
            a, b = j*seg+k, j*seg+(k+1) % seg; faces.append((a, b, b+seg, a+seg))
    verts += [(0, 0, 0), (-length, 0, 0)]; c0, c1 = len(verts)-2, len(verts)-1
    for k in range(seg):
        faces.append((c0, (k+1) % seg, k)); faces.append((c1, rings*seg+k, rings*seg+(k+1) % seg))
    me.from_pydata(verts, [], faces)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.update(); return me

def stream_coords(nt, speed, length, rmax):
    """returns (normalised along s 0..1, radial 0..1, streaming noise vector)"""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    s = nt.nodes.new("ShaderNodeMath"); s.operation = "DIVIDE"; s.inputs[1].default_value = -length
    nt.links.new(sep.outputs["X"], s.inputs[0])
    # radial distance
    yy = nt.nodes.new("ShaderNodeMath"); yy.operation = "MULTIPLY"; nt.links.new(sep.outputs["Y"], yy.inputs[0]); nt.links.new(sep.outputs["Y"], yy.inputs[1])
    zz = nt.nodes.new("ShaderNodeMath"); zz.operation = "MULTIPLY"; nt.links.new(sep.outputs["Z"], zz.inputs[0]); nt.links.new(sep.outputs["Z"], zz.inputs[1])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(yy.outputs[0], ad.inputs[0]); nt.links.new(zz.outputs[0], ad.inputs[1])
    rt = nt.nodes.new("ShaderNodeMath"); rt.operation = "SQRT"; nt.links.new(ad.outputs[0], rt.inputs[0])
    # stream: add time*speed to X so the pattern flows backwards (-X)
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Location"].default_value = (0, 0, 0)
    fc = mp.inputs["Location"]
    fc.default_value = (0, 0, 0)
    d = fc.driver_add("default_value", 0) if False else None
    return s.outputs[0], rt.outputs[0], mp

def add_time_driver(mapping_node, speed, mat):
    fc = mat.node_tree.driver_add(f'nodes["{mapping_node.name}"].inputs[1].default_value', 0)
    fc.driver.expression = f"frame/{FPS}*{speed}"

def mat_fire(length, rmax):
    m = bpy.data.materials.new("Fire_volume"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"]); out = nt.nodes["Material Output"]
    s, r, mp = stream_coords(nt, 0, length, rmax)
    sc_ = nt.nodes.new("ShaderNodeMapping"); sc_.inputs["Scale"].default_value = (0.09, 0.35, 0.35)
    nt.links.new(mp.outputs[0], sc_.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.noise_dimensions = "3D"; n1.inputs["Scale"].default_value = 1.0
    n1.inputs["Detail"].default_value = 10; n1.inputs["Roughness"].default_value = 0.62
    if "Distortion" in n1.inputs: n1.inputs["Distortion"].default_value = 0.6
    nt.links.new(sc_.outputs[0], n1.inputs["Vector"])
    # radius envelope: allowed radius grows with s
    env_r = nt.nodes.new("ShaderNodeMapRange"); env_r.inputs["From Min"].default_value = 0; env_r.inputs["From Max"].default_value = 1
    env_r.inputs["To Min"].default_value = 3.0; env_r.inputs["To Max"].default_value = rmax
    nt.links.new(s, env_r.inputs["Value"])
    rn = nt.nodes.new("ShaderNodeMath"); rn.operation = "DIVIDE"; nt.links.new(r, rn.inputs[0]); nt.links.new(env_r.outputs[0], rn.inputs[1])
    # noise-perturbed radial falloff
    pert = nt.nodes.new("ShaderNodeMath"); pert.operation = "MULTIPLY_ADD"
    nt.links.new(n1.outputs["Fac"], pert.inputs[0]); pert.inputs[1].default_value = 1.6; pert.inputs[2].default_value = -0.35
    fall = nt.nodes.new("ShaderNodeMath"); fall.operation = "SUBTRACT"; nt.links.new(pert.outputs[0], fall.inputs[0]); nt.links.new(rn.outputs[0], fall.inputs[1])
    dens = nt.nodes.new("ShaderNodeMapRange"); dens.inputs["From Min"].default_value = 0.0; dens.inputs["From Max"].default_value = 0.18
    nt.links.new(fall.outputs[0], dens.inputs["Value"])
    # along-length: hottest near origin, burns out towards the end
    hot = nt.nodes.new("ShaderNodeMapRange"); hot.interpolation_type = "SMOOTHSTEP"
    hot.inputs["From Min"].default_value = 0.0; hot.inputs["From Max"].default_value = 1.0
    hot.inputs["To Min"].default_value = 1.0; hot.inputs["To Max"].default_value = 0.0
    nt.links.new(s, hot.inputs["Value"])
    start = nt.nodes.new("ShaderNodeMapRange"); start.inputs["From Min"].default_value = 0.0; start.inputs["From Max"].default_value = 0.015
    nt.links.new(s, start.inputs["Value"])
    e1 = nt.nodes.new("ShaderNodeMath"); e1.operation = "MULTIPLY"; nt.links.new(dens.outputs[0], e1.inputs[0]); nt.links.new(hot.outputs[0], e1.inputs[1])
    e2 = nt.nodes.new("ShaderNodeMath"); e2.operation = "MULTIPLY"; nt.links.new(e1.outputs[0], e2.inputs[0]); nt.links.new(start.outputs[0], e2.inputs[1])
    # temperature: blackbody 900..1900 K from noise*hot
    bb = nt.nodes.new("ShaderNodeValToRGB"); cr = bb.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.35, 0.03, 0.0, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (1.0, 0.55, 0.12, 1)
    e_mid = cr.elements.new(0.45); e_mid.color = (0.9, 0.2, 0.01, 1)
    sq = nt.nodes.new("ShaderNodeMath"); sq.operation = "POWER"; sq.inputs[1].default_value = 2.2
    nt.links.new(e2.outputs[0], sq.inputs[0]); nt.links.new(sq.outputs[0], bb.inputs[0])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.05, 0.04, 0.035, 1)
    dm = nt.nodes.new("ShaderNodeMath"); dm.operation = "MULTIPLY"; dm.inputs[1].default_value = 0.15
    nt.links.new(e2.outputs[0], dm.inputs[0]); nt.links.new(dm.outputs[0], vol.inputs["Density"])
    es = nt.nodes.new("ShaderNodeMath"); es.operation = "POWER"; es.inputs[1].default_value = 1.6
    nt.links.new(e2.outputs[0], es.inputs[0])
    es2 = nt.nodes.new("ShaderNodeMath"); es2.operation = "MULTIPLY"; es2.inputs[1].default_value = float(os.environ.get("FIRE_GAIN", "7"))
    nt.links.new(es.outputs[0], es2.inputs[0])
    nt.links.new(es2.outputs[0], vol.inputs["Emission Strength"]); nt.links.new(bb.outputs["Color"], vol.inputs["Emission Color"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    add_time_driver(mp, 85.0, m)
    return m

def mat_smoke(length, rmax, r0):
    m = bpy.data.materials.new("Smoke_volume"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"]); out = nt.nodes["Material Output"]
    s, r, mp = stream_coords(nt, 0, length, rmax)
    sc_ = nt.nodes.new("ShaderNodeMapping"); sc_.inputs["Scale"].default_value = (0.035, 0.09, 0.09)
    nt.links.new(mp.outputs[0], sc_.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1.0
    n1.inputs["Detail"].default_value = 8; n1.inputs["Roughness"].default_value = 0.6
    nt.links.new(sc_.outputs[0], n1.inputs["Vector"])
    env_r = nt.nodes.new("ShaderNodeMapRange"); env_r.inputs["To Min"].default_value = r0; env_r.inputs["To Max"].default_value = rmax
    nt.links.new(s, env_r.inputs["Value"])
    rn = nt.nodes.new("ShaderNodeMath"); rn.operation = "DIVIDE"; nt.links.new(r, rn.inputs[0]); nt.links.new(env_r.outputs[0], rn.inputs[1])
    pert = nt.nodes.new("ShaderNodeMath"); pert.operation = "MULTIPLY_ADD"
    nt.links.new(n1.outputs["Fac"], pert.inputs[0]); pert.inputs[1].default_value = 1.8; pert.inputs[2].default_value = -0.55
    fall = nt.nodes.new("ShaderNodeMath"); fall.operation = "SUBTRACT"; nt.links.new(pert.outputs[0], fall.inputs[0]); nt.links.new(rn.outputs[0], fall.inputs[1])
    dens = nt.nodes.new("ShaderNodeMapRange"); dens.inputs["From Min"].default_value = 0.0; dens.inputs["From Max"].default_value = 0.25
    nt.links.new(fall.outputs[0], dens.inputs["Value"])
    fade = nt.nodes.new("ShaderNodeMapRange"); fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Min"].default_value = 0.0; fade.inputs["From Max"].default_value = 1.0
    fade.inputs["To Min"].default_value = 1.0; fade.inputs["To Max"].default_value = 0.15
    nt.links.new(s, fade.inputs["Value"])
    d1 = nt.nodes.new("ShaderNodeMath"); d1.operation = "MULTIPLY"; nt.links.new(dens.outputs[0], d1.inputs[0]); nt.links.new(fade.outputs[0], d1.inputs[1])
    d2 = nt.nodes.new("ShaderNodeMath"); d2.operation = "MULTIPLY"; d2.inputs[1].default_value = float(os.environ.get("SMOKE_DENS", "0.6"))
    nt.links.new(d1.outputs[0], d2.inputs[0])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.025, 0.024, 0.023, 1)
    vol.inputs["Anisotropy"].default_value = 0.3
    nt.links.new(d2.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    add_time_driver(mp, 60.0, m)
    return m

FIRE_LEN, FIRE_R = 95.0, 10.0
SMOKE_LEN, SMOKE_R = 260.0, 30.0
fire = bpy.data.objects.new("Fire", cone("FireCone", FIRE_LEN, 3.0, FIRE_R + 3)); C_FX.objects.link(fire)
fire.parent = ac; fire.location = FIRE_ORIGIN
fire.data.materials.append(mat_fire(FIRE_LEN, FIRE_R))
smoke = bpy.data.objects.new("Smoke", cone("SmokeCone", SMOKE_LEN, 3.0, SMOKE_R + 8)); C_FX.objects.link(smoke)
smoke.parent = ac; smoke.location = FIRE_ORIGIN + Vector((-14.0, 0, 0))
smoke.data.materials.append(mat_smoke(SMOKE_LEN, SMOKE_R, 4.0))
# smoke trail should stay roughly level, not pitch with the aircraft (it lags behind): counter the pitch a bit
fire.rotation_euler = (0, math.radians(4.0), 0); smoke.rotation_euler = (0, math.radians(10.0), 0)
# optional: baked Mantaflow sim (VDB from firesim.py) replaces the shader cones
FIRE_VDB = os.environ.get("FIRE_VDB")      # path to one noise_XXXX.vdb, or with FIRE_SEQ=1 the first file of a sequence
if FIRE_VDB and os.path.exists(FIRE_VDB):
    vd = bpy.data.volumes.new("FireSim"); vd.filepath = FIRE_VDB
    if os.environ.get("FIRE_SEQ") == "1":
        import re, glob as _g
        files = sorted(_g.glob(os.path.join(os.path.dirname(FIRE_VDB), "*.vdb")))
        first = int(re.findall(r"(\d+)\.vdb$", files[0])[0])
        vd.is_sequence = True; vd.frame_duration = len(files)
        vd.frame_start = int(os.environ.get("SEQ_START", "0"))     # scene frame showing the first file
        vd.frame_offset = first - 1; vd.sequence_mode = os.environ.get("SEQ_MODE", "REPEAT")
        print("VDB sequence", len(files), "files from", first, "at scene frame", vd.frame_start)
    vd.grids.load(); names = [g.name for g in vd.grids]; print("VDB grids", names)
    def pick(*cands):
        for c in cands:
            if c in names: return c
        return names[0] if names else cands[0]
    g_den = pick("density_noise", "density"); g_fl = pick("flame_noise", "flame")
    piv = bpy.data.objects.new("FireSimPivot", None); C_FX.objects.link(piv); piv.parent = ac
    sx, syz = (float(v) for v in os.environ.get("SIM_SCALE", "0.75,0.5").split(","))
    piv.scale = (sx, syz, syz)
    piv.location = FIRE_ORIGIN; piv.rotation_euler = (0, math.radians(float(os.environ.get("SIM_TILT", "4"))), 0)
    vo = bpy.data.objects.new("FireSim", vd); C_FX.objects.link(vo); vo.parent = piv
    vo.location = (-152.0, -22.0, -26.0)      # VDB origin = sim domain min corner; emitter sits at sim (0,0,0)
    vm = bpy.data.materials.new("FireSim_mat"); vm.use_nodes = True; vt = vm.node_tree
    for n in list(vt.nodes):
        if n.type != "OUTPUT_MATERIAL": vt.nodes.remove(n)
    pv = vt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.025, 0.023, 0.021, 1)
    ad = vt.nodes.new("ShaderNodeAttribute"); ad.attribute_name = g_den
    af = vt.nodes.new("ShaderNodeAttribute"); af.attribute_name = g_fl
    dmul = vt.nodes.new("ShaderNodeMath"); dmul.operation = "MULTIPLY"; dmul.inputs[1].default_value = float(os.environ.get("SIM_DENS", "3.0"))
    vt.links.new(ad.outputs["Fac"], dmul.inputs[0]); vt.links.new(dmul.outputs[0], pv.inputs["Density"])
    emul = vt.nodes.new("ShaderNodeMath"); emul.operation = "MULTIPLY"; emul.inputs[1].default_value = float(os.environ.get("SIM_FLAME", "20"))
    fpow = vt.nodes.new("ShaderNodeMath"); fpow.operation = "POWER"; fpow.inputs[1].default_value = float(os.environ.get("SIM_FPOW", "3.0"))
    vt.links.new(af.outputs["Fac"], fpow.inputs[0])
    vt.links.new(fpow.outputs[0], emul.inputs[0]); vt.links.new(emul.outputs[0], pv.inputs["Emission Strength"])
    # hot flame colour from the flame grid: dark red edge -> red -> orange -> yellow -> white-yellow core
    fr = vt.nodes.new("ShaderNodeMapRange"); fr.inputs["From Min"].default_value = float(os.environ.get("SIM_FMIN", "0.05"))
    fr.inputs["From Max"].default_value = float(os.environ.get("SIM_FMAX", "0.8"))
    vt.links.new(af.outputs["Fac"], fr.inputs["Value"])
    cr_ = vt.nodes.new("ShaderNodeValToRGB"); el = cr_.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.35, 0.012, 0.0, 1); el[1].position = 1.0; el[1].color = (1.0, 0.93, 0.72, 1)
    for pos, c in ((0.22, (1.0, 0.06, 0.0, 1)), (0.45, (1.0, 0.25, 0.01, 1)), (0.7, (1.0, 0.6, 0.08, 1)), (0.88, (1.0, 0.82, 0.35, 1))):
        e = el.new(pos); e.color = c
    vt.links.new(fr.outputs[0], cr_.inputs[0]); vt.links.new(cr_.outputs["Color"], pv.inputs["Emission Color"])
    # emission rises steeply towards the core so the centre "glows"
    vt.links.remove(emul.inputs[0].links[0]) if emul.inputs[0].links else None
    ep = vt.nodes.new("ShaderNodeMath"); ep.operation = "POWER"; ep.inputs[1].default_value = float(os.environ.get("SIM_FPOW", "2.0"))
    vt.links.new(fr.outputs[0], ep.inputs[0]); vt.links.new(ep.outputs[0], emul.inputs[0])
    # less smoke where it burns hottest (flame zone is mostly glowing gas, smoke grows behind)
    inv = vt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    vt.links.new(fr.outputs[0], inv.inputs[1])
    dk = vt.nodes.new("ShaderNodeMath"); dk.operation = "MULTIPLY"
    vt.links.new(dmul.outputs[0], dk.inputs[0]); vt.links.new(inv.outputs[0], dk.inputs[1])
    # fade everything out towards the sim domain walls (otherwise the smoke shows a hard box at the domain end)
    tco = vt.nodes.new("ShaderNodeTexCoord"); sp = vt.nodes.new("ShaderNodeSeparateXYZ"); vt.links.new(tco.outputs["Object"], sp.inputs[0])
    fade = None
    for axis, lo_, hi_, m_lo, m_hi in (("X", 0.0, 160.0, 45.0, 4.0), ("Y", 0.0, 44.0, 8.0, 8.0), ("Z", 0.0, 40.0, 8.0, 8.0)):
        a1 = vt.nodes.new("ShaderNodeMapRange"); a1.interpolation_type = "SMOOTHSTEP"
        a1.inputs["From Min"].default_value = lo_; a1.inputs["From Max"].default_value = lo_ + m_lo; vt.links.new(sp.outputs[axis], a1.inputs["Value"])
        a2 = vt.nodes.new("ShaderNodeMapRange"); a2.interpolation_type = "SMOOTHSTEP"
        a2.inputs["From Min"].default_value = hi_; a2.inputs["From Max"].default_value = hi_ - m_hi; vt.links.new(sp.outputs[axis], a2.inputs["Value"])
        mm = vt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; vt.links.new(a1.outputs[0], mm.inputs[0]); vt.links.new(a2.outputs[0], mm.inputs[1])
        if fade is None: fade = mm
        else:
            m2 = vt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; vt.links.new(fade.outputs[0], m2.inputs[0]); vt.links.new(mm.outputs[0], m2.inputs[1]); fade = m2
    dk2 = vt.nodes.new("ShaderNodeMath"); dk2.operation = "MULTIPLY"; vt.links.new(dk.outputs[0], dk2.inputs[0]); vt.links.new(fade.outputs[0], dk2.inputs[1])
    vt.links.new(dk2.outputs[0], pv.inputs["Density"])
    vt.links.new(pv.outputs[0], vt.nodes["Material Output"].inputs["Volume"])
    vm.cycles.volume_interpolation = "CUBIC"; vd.materials.append(vm)
    fire.hide_render = True; smoke.hide_render = os.environ.get("KEEP_SMOKE") != "1"
# flame light so the wing underside and gear glow
fl = bpy.data.lights.new("FireGlow", "POINT"); fl.energy = 3.0e5; fl.color = (1.0, 0.45, 0.12); fl.shadow_soft_size = 4
flo = bpy.data.objects.new("FireGlow", fl); C_FX.objects.link(flo); flo.parent = ac; flo.location = FIRE_ORIGIN + Vector((-10, 0, -1.0))

# ---------------- cameras ----------------
def cam(name, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.5; cd.clip_end = 60000
    o = bpy.data.objects.new(name, cd); C_CAM.objects.link(o); return o
def look(o, target):
    d = (target - o.location); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

# A) chase: port side, slightly behind/above, handheld feel (helicopter-ish)
chase = cam("CAM_chase", 60)
for f in range(0, 30 * FPS + 1, 2):
    t = f / FPS; p, fwd, pitch, roll = state(t)
    left = Vector((-fwd.y, fwd.x, 0))
    sh = Vector((math.sin(t*1.3)*0.6 + math.sin(t*3.1)*0.25, math.sin(t*1.7)*0.5, math.sin(t*2.3)*0.4))
    chase.location = p + Vector((fwd.x, fwd.y, 0)) * (-20.0) + left * 150.0 + Vector((0, 0, -12.0)) + sh
    look(chase, p + Vector((fwd.x, fwd.y, 0)) * (-18.0) + Vector((0, 0, 0.5)))
    chase.keyframe_insert("location", frame=f); chase.keyframe_insert("rotation_euler", frame=f)

# B) from below: on the ground under the path, ~18 m to the side, aircraft passes overhead
T_BELOW = float(os.environ.get("T_BELOW", "23.0"))
pb, fb, _, _ = state(T_BELOW)
below = cam("CAM_below", 24)
below.location = pb + Vector((-fb.y, fb.x, 0)) * 55.0 + Vector((0, 0, 1.6)) - pb.z * Vector((0, 0, 1)) + Vector((0, 0, 0))
below.location.z = 2.5 + (max(TERR0(below.location.x, below.location.y), TERR(below.location.x, below.location.y)) if TERR else 0)
for f in range(int((T_BELOW-4)*FPS), int((T_BELOW+4)*FPS) + 1):
    p, _, _, _ = state(f / FPS); look(below, p + Vector((0, 0, 2.0))); below.keyframe_insert("rotation_euler", frame=f)

# C) tower: 78 m tower 860 m north of 26R (IGN BD TOPO "Tour", standing in 2000); cab eye ~72 m
TWR = Vector((-2730.3, 520.7, 72.0))
if TERR: TWR.z += TERR0(TWR.x, TWR.y)
_tw = (Vector((-2700.0, -220.0, TWR.z)) - TWR); _tw.z = 0; TWR = TWR + _tw.normalized() * 30.0 + Vector((0, 0, 3.0))   # just outside the cab, facing 26R
def window_frame(camobj, dist=1.6):
    """dark cab window mullions in front of the tower cameras (foreground, out of focus feel)"""
    m = bpy.data.materials.new("Mullion"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.022, 1)
    for i, (x, y, sx, sy) in enumerate(((-0.62, 0, 0.035, 1.2), (0.55, 0, 0.035, 1.2), (0, -0.36, 1.6, 0.05), (0, 0.42, 1.6, 0.03))):
        me = bpy.data.meshes.new(f"Mull{i}")
        me.from_pydata([(x-sx, y-sy, -dist), (x+sx, y-sy, -dist), (x+sx, y+sy, -dist), (x-sx, y+sy, -dist)], [], [(0, 1, 2, 3)])
        me.materials.append(m); o = bpy.data.objects.new(f"Mull_{camobj.name}_{i}", me); C_CAM.objects.link(o); o.parent = camobj
def show_mullions():
    for o in bpy.data.objects:
        if o.name.startswith("Mull_"): o.hide_render = (o.parent != bpy.context.scene.camera)
tower = cam("CAM_tower", 200); tower.location = TWR
for f in range(-90, 24 * FPS + 1, 2):
    p, _, _, _ = state(f / FPS); look(tower, p + Vector((0, 0, 5.0))); tower.keyframe_insert("rotation_euler", frame=f)
# C2) calm tower view: wide lens over the apron, slow pan towards the runway threshold where Concorde rolls
twc = cam("CAM_towercalm", 32); twc.location = TWR + Vector((0, 0, 0.5)); window_frame(twc)
APRON = Vector((-1500.0, 1100.0, 0.0)); RWY_MID = Vector((-1500.0, -120.0, 0.0))
for f in range(-340, 1, 2):
    k = min(1.0, max(0.0, (f + 330) / 320.0)); k = k * k * (3 - 2 * k)
    p, _, _, _ = state(f / FPS)
    tgt = APRON.lerp(p, k ** 1.5)
    look(twc, tgt); twc.keyframe_insert("rotation_euler", frame=f)
    twc.data.lens = 32 + 90 * k ** 2; twc.data.keyframe_insert("lens", frame=f)
# F) lift-off: low on the grass 140 m south of the runway near the lift-off point, slow pan
lo = cam("CAM_liftoff", 35)
lo.location = Vector((LIFTOFF.x + U.y * 140.0 - U.x * 120.0, LIFTOFF.y - U.x * 140.0 - U.y * 120.0, 1.7))   # 140 m left(south) of centreline, 120 m before lift-off point
for f in range(-90, 6 * FPS + 1):
    p, _, _, _ = state(f / FPS); look(lo, p + Vector((0, 0, 4.0))); lo.keyframe_insert("rotation_euler", frame=f)
# G) front three-quarter: ahead-left and slightly below, aircraft flies towards/past camera rig moving with it
front = cam("CAM_front", 45)
for f in range(0, 50 * FPS + 1, 2):
    t = f / FPS; p, fwd, _, _ = state(t); left = Vector((-fwd.y, fwd.x, 0)); fw = Vector((fwd.x, fwd.y, 0))
    drift = 40.0 - (t - 27.0) * 3.0          # slowly falls behind: aircraft overtakes
    front.location = p + fw * drift + left * 85.0 + Vector((0, 0, -10.0 + math.sin(t * 0.9) * 1.5))
    look(front, p + fw * (-10.0)); front.keyframe_insert("location", frame=f); front.keyframe_insert("rotation_euler", frame=f)
# H) rear: behind and above, looking along the trail towards Le Bourget / Gonesse
rear = cam("CAM_rear", 40)
for f in range(0, 55 * FPS + 1, 2):
    t = f / FPS; p, fwd, _, _ = state(t); fw = Vector((fwd.x, fwd.y, 0)); left = Vector((-fwd.y, fwd.x, 0))
    rear.location = p - fw * 260.0 + left * 40.0 + Vector((0, 0, 55.0))
    look(rear, p + fw * 300.0); rear.keyframe_insert("location", frame=f); rear.keyframe_insert("rotation_euler", frame=f)
# I) aerial wide: high and far south, slow drift, whole scene with smoke trail
aer = cam("CAM_aerialwide", 40)
for f in range(30 * FPS, 60 * FPS + 1, 2):
    t = f / FPS; p, fwd, _, _ = state(t)
    aer.location = Vector((p.x + 350.0 - (t - 42) * 12.0, p.y - 800.0, p.z + 260.0))
    look(aer, p); aer.keyframe_insert("location", frame=f); aer.keyframe_insert("rotation_euler", frame=f)

# D) detail check camera (static relative to aircraft, port side rear quarter, below)
det = cam("CAM_detail", 35); det.parent = ac; det.location = (-45.0, 38.0, -4.0)
det.rotation_euler = (Vector((-6.0, 3.0, 2.0)) - Vector(det.location)).to_track_quat("-Z", "Y").to_euler()

# E) fire look-dev camera (aircraft-relative, port side, level with the plume)
fx = cam("CAM_fxdev", 28); fx.parent = ac; fx.location = (-30.0, 70.0, 6.0)
fx.rotation_euler = (Vector((-55.0, 4.0, 10.0)) - Vector(fx.location)).to_track_quat("-Z", "Y").to_euler()
# ---------------- render settings ----------------
def add_glare():
    ng = getattr(sc, "compositing_node_group", None)
    if not ng: return
    out = [n for n in ng.nodes if n.bl_idname == "NodeGroupOutput"][0]
    src = out.inputs[0].links[0].from_socket
    gl = ng.nodes.new("CompositorNodeGlare")
    for k, v in (("Type", os.environ.get("GLOW_TYPE", "Bloom")), ("Quality", "High")):
        try: gl.inputs[k].default_value = v
        except Exception as e: print("glare", k, e)
    for name, val in (("Threshold", float(os.environ.get("GLOW_THR", "1.0"))), ("Strength", float(os.environ.get("GLOW_STR", "0.6"))), ("Size", 0.7)):
        if name in gl.inputs:
            try: gl.inputs[name].default_value = val
            except Exception: pass
    ng.links.new(src, gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], out.inputs[0])
    print("glare inputs", [i.name for i in gl.inputs])
if os.environ.get("GLOW", "1") == "1":
    try: add_glare()
    except Exception as e: print("GLARE FAIL", e)
HAZE = float(os.environ.get("HAZE", "0.3"))
ng = getattr(sc, "compositing_node_group", None)
if ng:
    for n in ng.nodes:
        if n.bl_idname == "ShaderNodeMath" and n.operation == "MULTIPLY": n.inputs[1].default_value = HAZE
sc.view_settings.exposure = float(os.environ.get("EXPOSURE", "-1.0"))
if os.environ.get("VIEW", "Khronos PBR Neutral"):
    sc.view_settings.view_transform = os.environ.get("VIEW", "Khronos PBR Neutral")
    try: sc.view_settings.look = os.environ.get("LOOK", "None")
    except Exception as e: print("look", e)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
Q = os.environ.get("QUALITY", "test")
sc.cycles.use_denoising = True
sc.render.motion_blur_shutter = 0.5
if Q == "animatic":
    sc.cycles.samples = 8; sc.cycles.volume_step_rate = 6.0; sc.cycles.volume_max_steps = 96
    sc.render.use_motion_blur = False; sc.render.resolution_x, sc.render.resolution_y = 640, 360
    sc.cycles.max_bounces = 3; sc.cycles.volume_bounces = 0
elif Q == "test":
    sc.cycles.samples = 24; sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "3.0")); sc.cycles.volume_max_steps = 192
    sc.render.use_motion_blur = False; sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.cycles.max_bounces = 4; sc.cycles.volume_bounces = 0
else:
    sc.cycles.samples = 64; sc.cycles.volume_step_rate = 2.0; sc.cycles.volume_max_steps = 256
    sc.render.use_motion_blur = True; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("saved", OUT, "path length", round(TOTAL), "m, flight time", round(TOTAL / V, 1), "s")

for i in range(0, len(JOBS), 3):
    shot, frame, png = JOBS[i], int(JOBS[i+1]), JOBS[i+2]
    sc.camera = bpy.data.objects[shot]; show_mullions(); sc.frame_set(frame)
    sc.render.filepath = png; sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True); print("rendered", png)
if os.environ.get("DEBUG_BBOX"):
    sc.frame_set(240); dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9,)*3); mx = -mn
    for o in C_AC.all_objects:
        if o.type != "MESH": continue
        oe = o.evaluated_get(dg)
        for c in oe.bound_box:
            w = oe.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    print("AC bbox f240", mn, mx, "ac at", ac.matrix_world.translation)
if os.environ.get("ANIM"):   # ANIM="CAM_chase 690 779 /path/frames/f_" ; several separated by ';'
    for job in os.environ["ANIM"].split(";"):
        cam_, a_, b_, out_ = job.split()
        sc.camera = bpy.data.objects[cam_]; show_mullions()
        sc.render.use_motion_blur = os.environ.get("MBLUR", "1") == "1"; sc.render.image_settings.file_format = "PNG"
        for i, fr_ in enumerate(range(int(a_), int(b_) + 1, int(os.environ.get("STEP", "1")))):
            sc.frame_set(fr_); sc.render.filepath = f"{out_}{i:04d}.png"
            if not os.path.exists(sc.render.filepath): bpy.ops.render.render(write_still=True)
        print("anim done", cam_)
