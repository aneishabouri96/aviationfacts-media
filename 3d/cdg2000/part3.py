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
# centre lines measured on the IGN 2000 photo: outer parallel y=-312, link taxiway x=57 (was 45 = on its edge)
CTRL = [(2700, -470), (2700, -380), (2690, -330), (2640, -312), (1500, -312), (300, -312), (110, -311), (72, -298),
        (59, -262), (57, -210), (57, -90), (58, -42), (62, -16), (75, 0), (90, 0)]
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

import bmesh

def _mat(name, col, rough, metal=0.0, emit=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1); b.inputs["Emission Strength"].default_value = emit[1]
    return m

def _cyl(bm, p0, p1, r, seg=20, mi=0):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    q = d.to_track_quat("Z", "Y"); M = Matrix.Translation((p0 + p1)/2) @ q.to_matrix().to_4x4()
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length, matrix=M)
    for f in {f for v in g["verts"] for f in v.link_faces}: f.material_index = mi; f.smooth = True

def _box(bm, c, size, mi=0):
    M = Matrix.Translation(c) @ Matrix.Diagonal((*size, 1))
    g = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for f in {f for v in g["verts"] for f in v.link_faces}: f.material_index = mi

def _tyre(bm, c, R, w, mi=0, nu=28, nv=12):
    """rounded tyre: torus around the y axis, tube squashed to width w"""
    rt = w/2; Rm = R - rt; vs = []
    for i in range(nu):
        a = 2*math.pi*i/nu; row = []
        for j in range(nv):
            b = 2*math.pi*j/nv; rr = Rm + rt*math.cos(b)
            row.append(bm.verts.new((c[0] + rr*math.cos(a), c[1] + rt*math.sin(b), c[2] + rr*math.sin(a))))
        vs.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((vs[i][j], vs[(i+1) % nu][j], vs[(i+1) % nu][(j+1) % nv], vs[i][(j+1) % nv])); f.material_index = mi; f.smooth = True

def gear747():
    """replace the placeholder sticks/discs of the CC BY 747 with a proper gear: rounded tyres with hubs, 4-wheel bogies
    (axles 1.47 m, wheels 1.12 m apart), oleo struts with chrome pistons, side and drag braces"""
    col = bpy.data.collections["B747_AF"]
    old = [o for o in col.all_objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith(("Gear747", "Tyre747", "Hub747"))]
    if not old: return
    par, pinv = old[0].parent, old[0].matrix_parent_inverse.copy()
    for o in old: bpy.data.objects.remove(o)
    mats = [_mat("G747_tyre", (0.028, 0.028, 0.030), 0.72), _mat("G747_hub", (0.55, 0.55, 0.56), 0.35, 0.8),
            _mat("G747_strut", (0.42, 0.43, 0.44), 0.45, 0.5), _mat("G747_chrome", (0.85, 0.86, 0.88), 0.12, 1.0),
            _mat("G747_beam", (0.30, 0.30, 0.31), 0.5, 0.4)]
    bm = bmesh.new()
    BELLY = 2.4
    def wheel(x, y, R, w):
        _tyre(bm, (x, y, R), R, w, 0)
        side = 1 if y > 0 else -1
        _cyl(bm, (x, y - 0.24*side, R), (x, y + 0.20*side, R), R*0.55, 24, 1)     # hub/rim, visible outboard
    # nose gear: 2 wheels 46x16 in (1.17 m), short axle, strut with drag brace forward
    nx = 25.5; Rn = 0.585
    for yy in (-0.45, 0.45): wheel(nx, yy, Rn, 0.40)
    _cyl(bm, (nx, -0.45, Rn), (nx, 0.45, Rn), 0.07, 12, 4)
    _cyl(bm, (nx, 0, Rn), (nx, 0, 1.55), 0.10, 16, 3)
    _cyl(bm, (nx, 0, 1.45), (nx, 0, BELLY + 0.5), 0.16, 16, 2)
    _cyl(bm, (nx, 0, 1.7), (nx + 1.1, 0, BELLY + 0.4), 0.06, 10, 2)
    # main gear: wing gear forward (x=-2.2, y=+-5.6), body gear aft (x=-4.5, y=+-1.9); 49x17 in tyres (1.245 m)
    R = 0.6225
    for gx, gy in [(-4.5, 1.9), (-4.5, -1.9), (-2.2, 5.6), (-2.2, -5.6)]:
        top = BELLY + 0.8; side = 1 if gy > 0 else -1
        for dx in (-0.735, 0.735):
            for dy in (-0.56, 0.56): wheel(gx + dx, gy + dy, R, 0.44)
            _cyl(bm, (gx + dx, gy - 0.56, R), (gx + dx, gy + 0.56, R), 0.075, 12, 4)
        _box(bm, (gx, gy, R + 0.05), (1.9, 0.24, 0.26), 4)                                   # bogie beam
        _cyl(bm, (gx, gy, R + 0.15), (gx, gy, 1.75), 0.12, 16, 3)                            # chrome piston
        _cyl(bm, (gx, gy, 1.6), (gx, gy, top), 0.20, 18, 2)                                  # oleo cylinder
        _cyl(bm, (gx, gy, 1.95), (gx, gy - side*1.0, top), 0.07, 10, 2)                      # side brace
        _cyl(bm, (gx, gy, 2.05), (gx + 1.3, gy, top), 0.08, 10, 2)                           # drag brace
        _cyl(bm, (gx - 0.25, gy, 0.95), (gx - 0.25, gy, 1.5), 0.05, 8, 4)                    # torque link
    me = bpy.data.meshes.new("Gear747_v2"); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new("Gear747_v2", me); col.objects.link(ob); ob.parent = par; ob.matrix_parent_inverse = pinv
    print("gear747 v2 built", len(me.vertices), "verts")

def _taxi_material():
    m = bpy.data.materials.get("TaxiwayAsphalt")
    if m: return m
    m = bpy.data.materials.new("TaxiwayAsphalt"); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    def mth(op, a, bb=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def band(v, lo, hi, soft=0.01):       # 1 where lo < v < hi
        a = nt.nodes.new("ShaderNodeMapRange"); a.interpolation_type = "SMOOTHSTEP"; a.inputs[1].default_value = lo - soft; a.inputs[2].default_value = lo + soft; L.new(v, a.inputs[0])
        c = nt.nodes.new("ShaderNodeMapRange"); c.interpolation_type = "SMOOTHSTEP"; c.inputs[1].default_value = hi + soft; c.inputs[2].default_value = hi - soft; L.new(v, c.inputs[0])
        return mth("MULTIPLY", a.outputs[0], c.outputs[0])
    def rng(v, lo, hi):
        r = nt.nodes.new("ShaderNodeMapRange"); r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; L.new(v, r.inputs[0]); return r.outputs[0]
    def mix(fac, a, bb):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], bb)):
            if isinstance(v, (int, float, tuple)): sock.default_value = v
            else: L.new(v, sock)
        return n.outputs[2]
    uv = nt.nodes.new("ShaderNodeUVMap"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], sp.inputs[0])
    U, V = sp.outputs[0], sp.outputs[1]; aV = mth("ABSOLUTE", V)
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    def noise(scale, det=4, vec=None):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = det; L.new(vec or co, n.inputs["Vector"]); return n.outputs["Fac"]
    n_big, n_mid, n_fine = noise(0.02, 5), noise(0.4, 4), noise(25.0, 2)
    v = mth("MULTIPLY", mth("MULTIPLY", rng(n_big, 0.85, 1.12), rng(n_mid, 0.9, 1.08)), rng(n_fine, 0.88, 1.1))
    base = mth("MULTIPLY", v, 0.165)
    # shoulders (|v|>11.5): older, lighter, more patchy; centre band: rubber/oil, darker
    sh = band(aV, 11.6, 30.0, 0.05)
    base = mth("ADD", base, mth("MULTIPLY", sh, mth("MULTIPLY", rng(n_mid, 0.0, 0.05), 1.0)))
    cen = band(aV, -1.0, 3.2, 1.2)
    base = mth("MULTIPLY", base, mth("SUBTRACT", 1.0, mth("MULTIPLY", cen, rng(noise(0.8, 3), 0.05, 0.22))))
    gc = nt.nodes.new("ShaderNodeCombineColor")
    L.new(base, gc.inputs[0]); L.new(base, gc.inputs[1]); L.new(mth("MULTIPLY", base, 1.03), gc.inputs[2])
    # paint: yellow centre line 0.30 m, taxiway side stripes (2 x 0.15 m, 0.15 m gap) at the edge of the load-bearing part
    wear = rng(noise(3.0, 3), 0.55, 1.0)
    paint = mth("MAXIMUM", band(V, -0.15, 0.15, 0.015), mth("MAXIMUM", band(aV, 11.20, 11.35, 0.012), band(aV, 11.50, 11.65, 0.012)))
    paint = mth("MULTIPLY", paint, wear)
    col = mix(paint, gc.outputs[0], (0.62, 0.40, 0.025, 1))
    # feather the outer edge into the grass slightly (grass lip)
    L.new(col, b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMix"); rr.data_type = "FLOAT"; L.new(paint, rr.inputs[0]); rr.inputs[2].default_value = 0.88; rr.inputs[3].default_value = 0.55
    L.new(rr.outputs[0], b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.01; bump.inputs["Strength"].default_value = 0.4
    L.new(n_fine, bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.3
    return m

def taxiway_ribbon(s0=0.0, s1=None, half=19.0, step=3.0, stop_y=-31.0, lights=True):
    """clean taxiway along the taxi route: 23 m asphalt + 7.5 m shoulders, yellow centre line and side stripes,
    blue edge lights every 30 m; follows the terrain, ends at the runway shoulder"""
    s1 = TOTAL if s1 is None else s1
    LAT = [-half, -15.0, -11.8, -11.0, -6.0, -2.0, 0.0, 2.0, 6.0, 11.0, 11.8, 15.0, half]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); rows = []; s = s0; lt = []
    while s <= s1:
        p, hd = at(s)
        if p.y > stop_y: break
        n = Vector((-math.sin(hd), math.cos(hd), 0)); row = []
        for l in LAT:
            q = p + n*l; row.append((bm.verts.new((q.x, q.y, ground_z(q.x, q.y) + 0.05)), (s, l)))
        rows.append(row)
        if lights and int(s/30.0) != int((s - step)/30.0):
            for sd in (-12.6, 12.6): q = p + n*sd; lt.append((q.x, q.y, ground_z(q.x, q.y)))
        s += step
    for a, bb in zip(rows[:-1], rows[1:]):
        for j in range(len(LAT) - 1):
            f = bm.faces.new((a[j][0], bb[j][0], bb[j+1][0], a[j+1][0]))
            for lp, uvv in zip(f.loops, (a[j][1], bb[j][1], bb[j+1][1], a[j+1][1])): lp[uvl].uv = uvv
    me = bpy.data.meshes.new("Taxiway_route"); bm.to_mesh(me); bm.free(); me.materials.append(_taxi_material())
    ob = bpy.data.objects.new("Taxiway_route", me); sc.collection.objects.link(ob); ob.parent = root
    if lt:
        bm = bmesh.new()
        for (x, y, z) in lt:
            _cyl(bm, (x, y, z), (x, y, z + 0.30), 0.05, 8, 0)
            g = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.075, matrix=Matrix.Translation((x, y, z + 0.36)))
            for f in {f for v in g["verts"] for f in v.link_faces}: f.material_index = 1
        me2 = bpy.data.meshes.new("TaxiLights"); bm.to_mesh(me2); bm.free()
        me2.materials.append(_mat("TaxiLight_post", (0.75, 0.62, 0.05), 0.5))
        me2.materials.append(_mat("TaxiLight_blue", (0.05, 0.12, 0.8), 0.2, emit=((0.1, 0.25, 1.0), 6.0)))
        o2 = bpy.data.objects.new("TaxiLights", me2); sc.collection.objects.link(o2); o2.parent = root
    print("taxiway ribbon", len(rows), "rows,", len(lt), "lights")
    return ob

def clean_ground(shot):
    """near the camera, ignore the noisy photo classes (the 2000 photo cannot tell faded asphalt from dark grass) ->
    grass, and draw the taxi route as clean geometry instead; the rest of the airfield uses the smoothed mask"""
    ter = bpy.data.objects.get("Terrain_cdg2000_z17")
    if ter is None: return
    oldm = next((m for m in ter.data.materials if m and m.name.startswith("Ground_cdg2000_z17")), None)
    if oldm is None: return
    photo = next((n.image for n in oldm.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.size[0] > 10000), None)
    zl = {"taxi_anim": [(float(os.environ.get("TAXI_S", 1600.0)) + 60.0, 220.0, 360.0)], "lineup_anim": [(TOTAL - 60.0, 200.0, 320.0), (TOTAL - 330.0, 150.0, 260.0)],
          "taxi_top": [(float(os.environ.get("TAXI_S", 1700.0)), 180.0, 300.0)],
          "lineup": [(TOTAL - 60.0, 200.0, 320.0), (TOTAL - 330.0, 150.0, 260.0)]}.get(shot, [])
    zones = []
    for (s_, r0, r1) in zl:
        p_, _ = at(s_); w = root.matrix_world @ Vector((p_.x, p_.y, 0)); zones.append((w.x, w.y, r0, r1))
    if shot.endswith("_takeoff") or shot.endswith("_roll"):     # grass around the low camera beside 26R
        cl = root.matrix_world @ sc.camera.location; zones.append((cl.x, cl.y, 220.0, 360.0))
    mp = os.path.join(HERE, "ortho", "cdg2000_z17_mask_clean.png")
    gmod = mod("ground")
    nm = gmod.airfield_material("Ground_cdg2000_z17_v2", os.path.join(HERE, "ortho", "cdg2000_z17.jpg"), image=photo,
                                mask_path=mp if os.path.exists(mp) else None, zones=zones, asphalt_v2=True)
    for i, m in enumerate(ter.data.materials):
        if m is oldm: ter.data.materials[i] = nm
    if shot in ("taxi_top", "lineup", "taxi_anim", "lineup_anim"): taxiway_ribbon(s0=float(os.environ.get("RIBBON_S0", 200.0)))
    print("clean ground", shot, "zones", len(zones))

def holding_bar(name, x, y, hd):
    """ICAO runway-holding position marking across a 23 m taxiway: 2 solid + 2 dashed yellow lines (dashed = runway side)"""
    mt = bpy.data.materials.get("HoldYellow") or bpy.data.materials.new("HoldYellow")
    mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.40, 0.025, 1)
    mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    verts, faces = [], []
    t = Vector((math.cos(hd), math.sin(hd), 0)); n = Vector((-t.y, t.x, 0)); base = Vector((x, y, 0))
    def quad(c, along, across):
        k = len(verts)
        for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            q = c + t*along*sa + n*across*sb; verts.append((q.x, q.y, ground_z(q.x, q.y) + 0.10))
        faces.append((k, k+1, k+2, k+3))
    for off in (-0.9, -0.45): quad(base + t*off, 0.075, 11.4)
    for off in (0.45, 0.9):
        for dk in range(-6, 6): quad(base + t*off + n*(dk*1.9 + 0.95), 0.075, 0.45)
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(mt)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.parent = root; return ob

POSE = None       # per-frame pose function for animated shots (frame -> None)
def takeoff_kin(t, a=1.9, s_vr=1900.0, pitch_rate=3.0, pitch_max=10.0, liftoff_pitch=8.0, climb_grad=0.08):
    """take-off roll from brake release (s=0, t=0): constant acceleration, rotation at s_vr, lift-off at liftoff_pitch,
    then climb at climb_grad. Returns (s along runway, height of main gear, pitch deg)."""
    sv = 0.5*a*t*t
    t_vr = math.sqrt(2*s_vr/a)
    if t <= t_vr: return sv, 0.0, 0.0
    pitch = min(pitch_max, (t - t_vr)*pitch_rate)
    t_lo = t_vr + liftoff_pitch/pitch_rate
    if t <= t_lo: return sv, 0.0, pitch
    v_lo = a*t_lo; s_lo = 0.5*a*t_lo*t_lo
    v = v_lo + 0.6*(t - t_lo)                        # still accelerating slowly after lift-off
    s_ = s_lo + v_lo*(t - t_lo) + 0.3*(t - t_lo)**2
    h = climb_grad*(s_ - s_lo)*min(1.0, (t - t_lo)/3.0)
    return s_, h, pitch

shots = {}
if SHOT in ("dc10_takeoff", "b747_takeoff"):
    # 3.5 as motion: the Continental DC-10 (then the AF 747) accelerates down 26R, rotates and lifts off past a
    # low camera beside the runway; the camera pans with it. Frame f -> t = T0 + f/30 s after brake release.
    holder.location = (5000, 3000, -500)
    nm = "DC10_CO" if SHOT == "dc10_takeoff" else "B747_AF"
    r = other(nm); pv = -3.0 if nm == "DC10_CO" else -4.5
    X0 = 70.0      # brake release ~70 m from the runway end
    T0 = float(os.environ.get("T0", 40.0))
    CX = float(os.environ.get("CAM_X", 2050.0))
    gz = ground_z(CX, 0.0)
    c, t = cam("CAM_takeoff", (CX, float(os.environ.get("CAM_Y", 75.0)), gz + 1.7), (CX - 400.0, 0.0, gz + 5.0), float(os.environ.get("LENS", 70)))
    def POSE(f):
        tt = T0 + (f - 1)/30.0
        s_, h, pdeg = takeoff_kin(tt, a=1.9 if nm == "DC10_CO" else 1.7, s_vr=1900.0 if nm == "DC10_CO" else 2150.0)
        put(r, X0 + s_, 0.0, 0.0, pitch=math.radians(pdeg), pivot=pv, lift=h)
        t.location = (X0 + s_, 0.0, ground_z(X0 + s_, 0.0) + h + 5.0)
        print(f"frame {f}: t={tt:.1f}s s={s_:.0f} m h={h:.1f} m pitch={pdeg:.1f}")
elif SHOT == "taxi_anim":
    # 3.4 as motion: Concorde taxiing along the outer parallel toward 26R at ~9 m/s (~18 kt), camera high above,
    # drifting with the aircraft (slightly slower, so the aircraft slowly crosses the frame)
    S0 = float(os.environ.get("TAXI_S", 1600.0)); V = float(os.environ.get("TAXI_V", 9.0))
    p, hd, z = place(S0)
    c, t = cam("CAM_taxi", (p.x + 40, p.y - 25, z + 230), (p.x - 25, p.y, z), 50)
    def POSE(f):
        tt = (f - 1)/30.0; p_, hd_, z_ = place(S0 + V*tt)
        pc, _ = at(S0 + 0.85*V*tt)
        c.location = (pc.x + 40, pc.y - 25, z + 230); t.location = (pc.x - 25, pc.y, z)
elif SHOT == "lineup_anim":
    # 3.6 as motion: Concorde comes off the link, turns onto 26R and stops at the brake-release point; the AF 747
    # holds short behind it. Deceleration to a stop over the last 120 m (~25 s).
    bx, by = float(os.environ.get("B747_X", 57.0)), float(os.environ.get("B747_Y", -128.0))
    r = other("B747_AF"); put(r, bx, by, math.radians(float(os.environ.get("B747_HD", 90.0))))
    D = float(os.environ.get("LINEUP_D", 120.0)); TT = float(os.environ.get("LINEUP_T", 25.0))
    p, hd, z = place(S_LINEUP - D)
    c, t = cam("CAM_lineup", (float(os.environ.get("CAM_X", 262.0)), float(os.environ.get("CAM_Y", 78.0)), z + float(os.environ.get("CAM_Z", 5.0))),
               (68.0, -50.0, z + 5.0), float(os.environ.get("LENS", 60)))
    def POSE(f):
        tt = min(TT, (f - 1)/30.0); u = tt/TT
        place(S_LINEUP - D*(1 - u)**2)       # constant deceleration to rest
elif SHOT in ("dc10_roll", "b747_roll"):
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
    # Concorde lined up on the 26R centreline at the brake release point (x=75)
    s = float(os.environ.get("LINEUP_S", S_LINEUP)); p, hd, z = place(s)
    # Air France 747 holding short on the link taxiway behind it, nose ~90 m from the centreline (reconstruction)
    bx, by = float(os.environ.get("B747_X", 57.0)), float(os.environ.get("B747_Y", -128.0))
    r = other("B747_AF"); put(r, bx, by, math.radians(float(os.environ.get("B747_HD", 90.0))))
    c, t = cam("CAM_lineup", (float(os.environ.get("CAM_X", 262.0)), float(os.environ.get("CAM_Y", 78.0)), z + float(os.environ.get("CAM_Z", 5.0))),
               (68.0, -50.0, z + 5.0), float(os.environ.get("LENS", 60)))
else:
    raise SystemExit("unknown shot " + SHOT)
sc.camera = c
if "B747_AF" in bpy.data.collections and not os.environ.get("OLD_GEAR"): gear747()
if not os.environ.get("OLD_GROUND"): clean_ground(SHOT)
if SHOT in ("lineup", "taxi_top", "lineup_anim") and not os.environ.get("NO_HOLD"): holding_bar("Hold_26R_link", 57.0, -90.0, math.pi/2)
GRASS = set(os.environ.get("GRASS", "").split(","))
if SHOT in GRASS:
    bpy.context.view_layer.update(); mod("grass").add_grass(sc, c)
if not os.environ.get("NO_VIEW_CLOUDS"): clouds.add_view_clouds(sc, c, seed=sum(map(ord, SHOT)))
for f in FRAMES:
    sc.frame_set(250)          # keep model pose; shimmer time via driver uses scene frame -> offset below
    if POSE: POSE(f); bpy.context.view_layer.update()
    out = os.path.join(OUT, f"p3_{SHOT}_{f:04d}.png")
    if f != 1:
        for o in bpy.data.objects:
            if o.name.startswith("Shimmer_"): pass
    if os.environ.get("DBG"): exec(open(os.environ["DBG"]).read()); continue
    hp.render_hazed(sc, out)
if not os.environ.get("NOSAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"p3_{SHOT}.blend"))
