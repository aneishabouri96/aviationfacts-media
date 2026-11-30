# Aviation Facts Daily - Blender style test (stylised matte 3D, 9:16)
# Usage: blender -b --python scene.py -- [out_prefix] [res_pct] [frame_start] [frame_end] [engine] [samples]
#   engine: EEVEE (default) or CYCLES
import bpy, bmesh, math, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if len(argv) > 0 else "//render/f_"
RES = int(argv[1]) if len(argv) > 1 else 100
FS = int(argv[2]) if len(argv) > 2 else 1
FE = int(argv[3]) if len(argv) > 3 else 120
ENGINE = argv[4] if len(argv) > 4 else "EEVEE"
SAMPLES = int(argv[5]) if len(argv) > 5 else 64

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.55, emit=None, emit_str=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    for k in ("Specular IOR Level", "Specular"):
        if k in b.inputs:
            b.inputs[k].default_value = 0.35
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.15
    if emit is not None:
        key = "Emission Color" if "Emission Color" in b.inputs else "Emission"
        b.inputs[key].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    if sheen and "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Tint"].default_value = (0.75, 0.9, 1.0, 1)
    return m

M_BODY = mat("body", (0.80, 0.85, 0.89), 0.45, sheen=0.4)
M_ICE = mat("ice", (0.62, 0.80, 0.90), 0.35, sheen=0.3)
M_DARK = mat("fan", (0.22, 0.30, 0.38), 0.4)
M_WIN = mat("win", (0.5, 0.75, 0.9), 0.2, emit=(0.70, 0.88, 1.0), emit_str=2.5)
M_YEL = mat("yellow", (1.0, 0.8, 0.0), 0.4, emit=(1.0, 0.8, 0.0), emit_str=1.2)
M_RED = mat("navred", (1, 0.1, 0.1), 0.4, emit=(1, 0.15, 0.1), emit_str=20)
M_GRN = mat("navgrn", (0.1, 1, 0.3), 0.4, emit=(0.1, 1, 0.35), emit_str=20)

def new_obj(name, bm, material, smooth=True, subsurf=0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    me.materials.append(material)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if subsurf:
        m = ob.modifiers.new("ss", "SUBSURF"); m.levels = subsurf; m.render_levels = subsurf
    return ob

# ---------------------------------------------------------------- fuselage (nose +X)
L, R, N = 62.0, 2.9, 40
def fus_profile(t):  # t 0 = nose tip, 1 = tail end -> (radius, z-offset)
    if t < 0.13:
        u = t / 0.13
        r = R * math.sqrt(max(0.0, 1 - (1 - u) ** 2)) ** 0.9
        z = -0.55 * (1 - u) ** 2
    elif t < 0.72:
        r, z = R, 0.0
    else:
        u = (t - 0.72) / 0.28
        r = R * (1 - 0.86 * u ** 1.4)
        z = 1.9 * u ** 1.3
    return max(r, 0.05), z

bm = bmesh.new()
rings = []
ST = 70
for i in range(ST + 1):
    t = i / ST
    r, z = fus_profile(t)
    x = L / 2 - t * L
    ring = []
    for j in range(N):
        a = 2 * math.pi * j / N
        ring.append(bm.verts.new((x, r * math.cos(a), z + r * 1.04 * math.sin(a))))
    rings.append(ring)
for i in range(ST):
    for j in range(N):
        bm.faces.new((rings[i][j], rings[i][(j + 1) % N], rings[i + 1][(j + 1) % N], rings[i + 1][j]))
bm.faces.new(list(reversed(rings[-1])))
fus = new_obj("fuselage", bm, M_BODY, subsurf=1)

# ---------------------------------------------------------------- lifting surfaces
def naca(n=24, th=0.12):
    pts = []
    for i in range(n + 1):
        b = math.pi * i / n
        x = (1 - math.cos(b)) / 2
        yt = 5 * th * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4)
        pts.append((x, yt))
    up = pts
    lo = [(x, -y) for x, y in reversed(pts[1:-1])]
    return up + lo

def surface(name, root_le, root_c, tip_c, span, sweep_deg, dihedral_deg, th=0.12, vertical=False, mirror=True, material=M_BODY, steps=12):
    prof = naca(th=th)
    bm = bmesh.new()
    sides = [1, -1] if mirror else [1]
    for s in sides:
        secs = []
        for k in range(steps + 1):
            f = k / steps
            c = root_c + (tip_c - root_c) * f
            sp = span * f
            dx = -math.tan(math.radians(sweep_deg)) * sp
            if vertical:
                off = Vector((root_le[0] + dx, root_le[1], root_le[2] + sp))
            else:
                off = Vector((root_le[0] + dx, root_le[1] + s * sp, root_le[2] + math.tan(math.radians(dihedral_deg)) * sp))
            sec = []
            for (px, py) in prof:
                if vertical:
                    sec.append(bm.verts.new(off + Vector((-px * c, py * c, 0))))
                else:
                    sec.append(bm.verts.new(off + Vector((-px * c, 0, py * c))))
            secs.append(sec)
        n = len(prof)
        for k in range(steps):
            for j in range(n):
                q = (secs[k][j], secs[k][(j + 1) % n], secs[k + 1][(j + 1) % n], secs[k + 1][j])
                bm.faces.new(q if s == 1 else tuple(reversed(q)))
        bm.faces.new(secs[-1] if s == -1 else list(reversed(secs[-1])))
    return new_obj(name, bm, material)

wing = surface("wing", (6.0, 0, -1.6), 11.5, 2.6, 29.0, 31, 6, th=0.13)
hstab = surface("hstab", (-21.5, 0, 0.9), 5.5, 1.8, 10.0, 34, 7, th=0.10)
vfin = surface("vfin", (-19.5, 0, 1.8), 8.0, 2.4, 11.0, 38, 0, th=0.10, vertical=True, mirror=False)

# winglets (small, ice-blue)
def winglet(s):
    tipx = 6.0 - math.tan(math.radians(31)) * 29.0
    tipz = -1.6 + math.tan(math.radians(6)) * 29.0
    prof = naca(th=0.10)
    bm = bmesh.new(); secs = []
    for k in range(5):
        f = k / 4
        c = 2.6 - 1.5 * f
        off = Vector((tipx - 1.4 * f, s * (29.0 + 0.4 * f), tipz + 3.0 * f))
        secs.append([bm.verts.new(off + Vector((-px * c, py * c * s, 0))) for px, py in prof])
    n = len(prof)
    for k in range(4):
        for j in range(n):
            q = (secs[k][j], secs[k][(j + 1) % n], secs[k + 1][(j + 1) % n], secs[k + 1][j])
            bm.faces.new(q if s == 1 else tuple(reversed(q)))
    return new_obj("winglet", bm, M_ICE)
winglet(1); winglet(-1)

# ---------------------------------------------------------------- engines
def lathe(name, profile, center, material, n=48, cap=False):
    bm = bmesh.new(); rings = []
    for (x, r) in profile:
        rings.append([bm.verts.new((center[0] + x, center[1] + r * math.cos(2 * math.pi * j / n), center[2] + r * math.sin(2 * math.pi * j / n))) for j in range(n)])
    for i in range(len(rings) - 1):
        for j in range(n):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j]))
    if cap:
        bm.faces.new(rings[-1])
    return new_obj(name, bm, material)

for s in (1, -1):
    y = s * 10.5
    ex = 6.0 - math.tan(math.radians(31)) * 10.5 + 4.5
    ez = -1.6 + math.tan(math.radians(6)) * 10.5 - 2.6
    c = (ex, y, ez)
    # outer nacelle: lip -> body -> nozzle
    lathe("nacelle", [(0.2, 1.55), (0.0, 1.72), (-0.6, 1.9), (-3.0, 1.85), (-5.2, 1.45), (-6.0, 1.2)], c, M_BODY)
    lathe("lip", [(0.25, 1.50), (0.18, 1.62), (0.0, 1.73), (-0.15, 1.78)], c, M_ICE)
    # inner wall + fan face
    lathe("inner", [(0.2, 1.55), (-0.9, 1.5)], c, M_DARK)
    lathe("fan", [(-0.9, 1.5), (-0.9, 0.0)], c, M_DARK, cap=False)
    lathe("spinner", [(-0.1, 0.0), (-0.3, 0.32), (-0.9, 0.55)], c, M_ICE)
    lathe("core", [(-6.0, 0.95), (-7.2, 0.6), (-7.6, 0.0)], c, M_ICE)
    # fan blades (thin boxes)
    for b in range(18):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(ex - 0.85, y, ez))
        bl = bpy.context.object
        bl.scale = (0.04, 0.12, 1.45 / 1.0 * 0.5 * 2)
        bl.location = (ex - 0.85, y + 0.75 * math.cos(2 * math.pi * b / 18), ez + 0.75 * math.sin(2 * math.pi * b / 18))
        bl.rotation_euler = (2 * math.pi * b / 18 - math.pi / 2, 0, 0)
        bl.rotation_euler[0] += 0.0
        bl.data.materials.append(M_ICE)
    # pylon
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ex - 3.4, y, ez + 1.9))
    py = bpy.context.object
    py.scale = (4.2, 0.35, 1.2); py.data.materials.append(M_BODY)
    bv = py.modifiers.new("bv", "BEVEL"); bv.width = 0.15; bv.segments = 3

# ---------------------------------------------------------------- windows, cockpit, nav lights
for i in range(46):
    x = L / 2 - 11.5 - i * 0.92
    if x < -14:
        break
    for s in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, segments=12, ring_count=8, location=(x, s * (R * 0.985), 0.85))
        w = bpy.context.object
        w.scale = (0.75, 0.25, 1.0); w.data.materials.append(M_WIN)
for s in (1, -1):
    for k in range(3):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(L / 2 - 4.6 + k * -0.55, s * (1.55 + k * 0.35), 1.15 - k * 0.02))
        cw = bpy.context.object
        cw.scale = (0.5, 0.06, 0.32)
        cw.rotation_euler = (0, -0.35, s * (0.75 - k * 0.22))
        cw.data.materials.append(M_DARK)
tipx = 6.0 - math.tan(math.radians(31)) * 29.0
tipz = -1.6 + math.tan(math.radians(6)) * 29.0
for s, m in ((1, M_GRN), (-1, M_RED)):  # +Y = right wing (nose +X, up +Z) -> green on right
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(tipx - 0.2, s * 28.9, tipz + 0.1))
    bpy.context.object.data.materials.append(m)
# thin yellow accent stripe on the tail fin (brand accent)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-25.2, 0, 8.0))
st = bpy.context.object
st.scale = (3.2, 0.62, 0.22); st.rotation_euler = (0, math.radians(-38), 0); st.data.materials.append(M_YEL)

# parent everything to an empty "plane"
plane = bpy.data.objects.new("PLANE", None); sc.collection.objects.link(plane)
for ob in list(sc.objects):
    if ob is not plane and ob.type == "MESH":
        ob.parent = plane

# gentle bob/bank
plane.rotation_euler = (math.radians(-2), math.radians(1.5), 0)
plane.keyframe_insert("rotation_euler", frame=1)
plane.rotation_euler = (math.radians(1.5), math.radians(-0.5), 0)
plane.keyframe_insert("rotation_euler", frame=120)
plane.location = (0, 0, 0); plane.keyframe_insert("location", frame=1)
plane.location = (0, 0, 0.8); plane.keyframe_insert("location", frame=120)

# ---------------------------------------------------------------- clouds (volume layer + solid puffs)
def cloud_volume(name, z, h, size, scale, density, offset_speed, seed):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z))
    cv = bpy.context.object; cv.name = name
    cv.scale = (size, size, h)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.93, 0.96, 1.0, 1)
    if "Anisotropy" in vol.inputs:
        vol.inputs["Anisotropy"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0, 0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (offset_speed, 0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=120)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 8
    nz.inputs["Roughness"].default_value = 0.6
    if "W" in nz.inputs:
        nz.noise_dimensions = "4D"; nz.inputs["W"].default_value = seed
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.48; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
    cr.color_ramp.elements[1].position = 0.62; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
    # height falloff: object-space z in [-1,1] -> dense at bottom, fades to top
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    hf = nt.nodes.new("ShaderNodeMapRange")
    hf.inputs["From Min"].default_value = 0.55; hf.inputs["From Max"].default_value = -0.2
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = density
    L_ = nt.links.new
    L_(tc.outputs["Object"], mp.inputs["Vector"])
    L_(mp.outputs["Vector"], nz.inputs["Vector"])
    L_(nz.outputs["Fac"], cr.inputs["Fac"])
    L_(tc.outputs["Object"], sep.inputs["Vector"])
    L_(sep.outputs["Z"], hf.inputs["Value"])
    L_(cr.outputs["Color"], mul.inputs[0])
    L_(hf.outputs["Result"], mul.inputs[1])
    L_(mul.outputs["Value"], mul2.inputs[0])
    L_(mul2.outputs["Value"], vol.inputs["Density"])
    L_(vol.outputs["Volume"], out.inputs["Volume"])
    cv.data.materials.append(m)
    return cv

# solid stylised puffs: displaced icospheres, matte white, scrolled backwards
import random
random.seed(7)
M_CLOUD = mat("cloud", (0.95, 0.97, 1.0), 0.85, sheen=0.6)
if "Subsurface Weight" in M_CLOUD.node_tree.nodes["Principled BSDF"].inputs:
    bsdf = M_CLOUD.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 1.2, 1.6)
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 2.0
ctex = bpy.data.textures.new("cl", "CLOUDS"); ctex.noise_scale = 0.55; ctex.noise_depth = 4
clouds = bpy.data.objects.new("CLOUDS", None); sc.collection.objects.link(clouds)
proto_me = None
def puff(x, y, z, s):
    global proto_me
    if proto_me is None:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
        p = bpy.context.object
        d = p.modifiers.new("d", "DISPLACE"); d.texture = ctex; d.strength = 0.7; d.texture_coords = "LOCAL"
        bpy.ops.object.modifier_apply(modifier="d")
        for f in p.data.polygons: f.use_smooth = True
        p.data.materials.append(M_CLOUD)
        proto_me = p.data
        bpy.data.objects.remove(p)
    ob = bpy.data.objects.new("puff", proto_me); sc.collection.objects.link(ob)
    ob.location = (x, y, z); ob.scale = (s * random.uniform(1.0, 1.8), s * random.uniform(0.9, 1.4), s * random.uniform(0.35, 0.55))
    ob.rotation_euler = (0, 0, random.uniform(0, 6.28)); ob.parent = clouds
for i in range(1500):
    x = random.uniform(-260, 420); y = random.uniform(-380, 300)
    s = random.uniform(5, 13)
    z = -48 + random.uniform(-5, 4)
    if x > -20 and y < -10 and math.hypot(x - 75, y + 30) < 45:
        continue
    puff(x, y, z, s)
# a few towering clusters for depth
for i in range(14):
    x = random.uniform(-150, 380); y = random.uniform(60, 320)
    for k in range(5):
        puff(x + random.uniform(-15, 15), y + random.uniform(-15, 15), -42 + k * 7, random.uniform(10, 16) * (1 - k * 0.12))
clouds.location = (0, 0, 0); clouds.keyframe_insert("location", frame=1)
clouds.location = (-55, 0, 0); clouds.keyframe_insert("location", frame=120)
for fc in (clouds.animation_data.action.fcurves if hasattr(clouds.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
cloud_volume("cloudhaze", -40, 22, 900, 1.6, 0.06 if ENGINE == "CYCLES" else 0.012, 0.25, 4.2)

# solid cloud floor far below (fills the gaps, catches light)
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -56))
fl = bpy.context.object
fl.data.materials.append(mat("floor", (0.80, 0.88, 0.95), 0.9))

# ---------------------------------------------------------------- world + light
w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
wo = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground")
tc = nt.nodes.new("ShaderNodeTexCoord")
sx = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.86, 0.92, 0.97, 1)
ramp.color_ramp.elements[1].position = 0.32; ramp.color_ramp.elements[1].color = (0.16, 0.36, 0.62, 1)
e = ramp.color_ramp.elements.new(0.04); e.color = (0.98, 0.93, 0.80, 1)   # warm horizon band
nt.links.new(tc.outputs["Generated"], sx.inputs["Vector"])
nt.links.new(sx.outputs["Z"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])
# Generated Z of world is direction z remapped? use a map range for safety
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 1.0
nt.links.new(sx.outputs["Z"], mr.inputs["Value"])
nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
# light atmospheric fog
wv = nt.nodes.new("ShaderNodeVolumeScatter")
wv.inputs["Density"].default_value = 0.0018
wv.inputs["Color"].default_value = (0.85, 0.92, 1.0, 1)
# world volume disabled (blacks out sky in Cycles)

sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 5.5; sun.color = (1.0, 0.90, 0.70); sun.angle = math.radians(8)
so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(74), 0, math.radians(125))  # low, from behind-left -> warm rim
fill = bpy.data.lights.new("fill", "SUN")
fill.energy = 1.2; fill.color = (0.70, 0.85, 1.0); fill.angle = math.radians(40)
fo = bpy.data.objects.new("fill", fill); sc.collection.objects.link(fo)
fo.rotation_euler = (math.radians(40), 0, math.radians(-40))

# ---------------------------------------------------------------- camera: slow push + drift, 3/4 front-low
cam = bpy.data.cameras.new("cam"); cam.lens = 35; cam.sensor_width = 36; cam.clip_end = 3000
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt)
tgt.location = (11, 0, 3.0)
tc_ = co.constraints.new("TRACK_TO"); tc_.target = tgt; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
co.location = (82, -34, 11); co.keyframe_insert("location", frame=1)
co.location = (70, -29, 6); co.keyframe_insert("location", frame=120)
tgt.keyframe_insert("location", frame=1)
tgt.location = (9, 0, 2.0); tgt.keyframe_insert("location", frame=120)
for ob in (co, tgt, plane):
    if ob.animation_data and ob.animation_data.action:
        try:
            for fc in ob.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
        except Exception:
            pass
cam.dof.use_dof = True; cam.dof.focus_object = tgt; cam.dof.aperture_fstop = 5.6

# ---------------------------------------------------------------- render settings
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, RES
r.fps = 30
sc.frame_start, sc.frame_end = FS, FE
r.image_settings.file_format = "PNG"
r.filepath = OUT
r.film_transparent = False
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Base Contrast"
except Exception:
    try:
        sc.view_settings.view_transform = "Filmic"
    except Exception:
        pass
sc.view_settings.exposure = 0.3

if ENGINE == "CYCLES":
    r.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for t in ("METAL", "OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = t
                prefs.get_devices()
                if any(d.type == t for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    print("GPU:", t)
                    break
            except Exception:
                pass
    except Exception:
        pass
    sc.cycles.volume_step_rate = 4
    sc.cycles.max_bounces = 6
else:
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            r.engine = eng; break
        except Exception:
            pass
    ee = sc.eevee
    for k, v in (("taa_render_samples", SAMPLES), ("volumetric_tile_size", "4"), ("volumetric_samples", 96),
                 ("volumetric_end", 700.0), ("volumetric_start", 1.0), ("use_volumetric_shadows", True),
                 ("volumetric_shadow_samples", 32), ("use_shadows", True), ("use_raytracing", True),
                 ("use_gtao", True), ("use_bloom", True), ("bloom_intensity", 0.04), ("volumetric_ray_depth", 8)):
        if hasattr(ee, k):
            try:
                setattr(ee, k, v)
            except Exception:
                pass

# soft glow in the compositor (Blender 4.x node_tree / 5.x compositing_node_group)
def build_comp():
    if hasattr(sc, "compositing_node_group"):
        ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
        sc.compositing_node_group = ng
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        out = ng.nodes.new("NodeGroupOutput"); out_in = out.inputs[0]
    else:
        sc.use_nodes = True
        ng = sc.node_tree
        for n in list(ng.nodes):
            ng.nodes.remove(n)
        out = ng.nodes.new("CompositorNodeComposite"); out_in = out.inputs["Image"]
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    for attr, val in (("glare_type", "FOG_GLOW"), ("quality", "HIGH"), ("threshold", 0.8), ("size", 8), ("mix", -0.55)):
        try: setattr(gl, attr, val)
        except Exception: pass
    for key, val in (("Type", "Fog Glow"), ("Threshold", 0.8), ("Strength", 0.45), ("Size", 0.6), ("Quality", "High")):
        if key in gl.inputs:
            try: gl.inputs[key].default_value = val
            except Exception as ex: print("glare input", key, ex)
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"] if "Image" in gl.inputs else gl.inputs[0])
    gout = gl.outputs["Image"] if "Image" in gl.outputs else gl.outputs[0]
    ng.links.new(gout, out_in)
    print("compositor ok")
try:
    build_comp()
except Exception as ex:
    print("compositor skipped:", ex)

print("SCENE READY", bpy.app.version_string, r.engine)
bpy.ops.render.render(animation=True)
