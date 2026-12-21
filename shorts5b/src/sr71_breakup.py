# Blender 5.x script: SR-71 inlet unstart + breakup reconstruction (vertical 1080x1920).
# Usage: blender -b -P sr71_breakup.py -- GLB OUTDIR [preview]
#   preview -> renders only frames 1, 60, 100, 130, 170 as PNG (quick check)
#   otherwise renders all frames as PNG sequence into OUTDIR/frames/
import bpy, sys, math, random, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT = argv[0], argv[1]
PREVIEW = len(argv) > 2 and argv[2] == 'preview'
GROUND_TEX = os.environ.get('GROUND_TEX', '')  # optional ground photo (p12 Llano Estacado)
os.makedirs(OUT, exist_ok=True)
random.seed(7)

FPS = 30
F_END = 270          # 9 s
F_UNSTART = 75       # 2.5 s: right inlet unstart
F_BREAK = 120        # 4.0 s: structure fails (2-3 s after unstart per Weaver incl. yaw/pitch)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, F_END
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
try:
    sc.eevee.taa_render_samples = 64
except Exception:
    pass
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get('EXPOSURE', '-1.0'))

# ---------- import + normalise model ----------
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in sc.objects if o.type == 'MESH']
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
# apply all parent transforms
for o in meshes:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(sc.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o)
bpy.ops.object.join()
jet = bpy.context.view_layer.objects.active
# darken base colour so the jet reads black (keeps texture detail)
DARK = float(os.environ.get('DARKEN', '0.45'))
for m in jet.data.materials:
    if not m or not m.node_tree: continue
    nt_ = m.node_tree
    for b in [n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED']:
        inp = b.inputs['Base Color']
        mix = nt_.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        mix.inputs['B'].default_value = (DARK, DARK, DARK, 1)
        if inp.is_linked:
            src = inp.links[0].from_socket; nt_.links.new(src, mix.inputs['A'])
        else:
            mix.inputs['A'].default_value = inp.default_value
        nt_.links.new(mix.outputs['Result'], inp)
        try: b.inputs['Roughness'].default_value = 0.45
        except Exception: pass
# longest axis = fuselage
xs = [v.co for v in jet.data.vertices]
mn = Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs)))
mx = Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
size = mx - mn
ax = max(range(3), key=lambda i: size[i])
centre = (mn + mx) / 2
for v in jet.data.vertices:
    v.co -= centre
# rotate so fuselage lies along +Y (nose direction decided by env NOSE=+/-)
if ax == 0:
    jet.data.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))
elif ax == 2:
    jet.data.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
if os.environ.get('NOSE', '+') == '-':
    jet.data.transform(Matrix.Rotation(math.radians(180), 4, 'Z'))
L = size[ax]
s = 32.7 / L
jet.data.transform(Matrix.Scale(s, 4))
# up axis: thinnest remaining axis should be Z
xs = [v.co for v in jet.data.vertices]
w = max(c.x for c in xs) - min(c.x for c in xs)
h = max(c.z for c in xs) - min(c.z for c in xs)
if h > w:  # wings vertical -> roll 90
    jet.data.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
if os.environ.get('FLIP', '') == '1':
    jet.data.transform(Matrix.Rotation(math.radians(180), 4, 'Y'))

# ---------- split into chunks (by face centroid cell) ----------
import bmesh
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
for y in (9.0, 2.0, -7.0):
    bpy.ops.mesh.bisect(plane_co=(0, y, 0), plane_no=(0, 1, 0), use_fill=False)
    bpy.ops.mesh.select_all(action='SELECT')
for x in (-3.2, 3.2):
    bpy.ops.mesh.bisect(plane_co=(x, 0, 0), plane_no=(1, 0, 0), use_fill=False)
    bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='OBJECT')
def cellof(c):
    yi = 0 if c.y > 9 else 1 if c.y > 2 else 2 if c.y > -7 else 3
    xi = 0 if c.x < -3.2 else 1 if c.x <= 3.2 else 2
    return (yi, xi)
keys = sorted({cellof(p.center) for p in jet.data.polygons})
rig = bpy.data.objects.new('JET', None); sc.collection.objects.link(rig)
chunks = []
for k in keys:
    ch = jet.copy(); ch.data = jet.data.copy(); sc.collection.objects.link(ch)
    bm = bmesh.new(); bm.from_mesh(ch.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if cellof(f.calc_center_median()) != k], context='FACES')
    bm.to_mesh(ch.data); bm.free()
    n = len(ch.data.polygons)
    if n < 30:
        bpy.data.objects.remove(ch); continue
    bpy.ops.object.select_all(action='DESELECT'); ch.select_set(True); bpy.context.view_layer.objects.active = ch
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    ch.name = f'chunk_{k[0]}_{k[1]}'; ch.parent = rig
    chunks.append((k, ch, n))
bpy.data.objects.remove(jet)

# ---------- jet motion (in rig) ----------
# rig flies along +Y; camera parented to a follower so the jet stays framed.
V = 940.0  # m/s ~ Mach 3.18 at altitude
def key_rig(f, rot_deg, loc):
    rig.rotation_euler = [math.radians(a) for a in rot_deg]
    rig.location = loc
    rig.keyframe_insert('rotation_euler', frame=f)
    rig.keyframe_insert('location', frame=f)
key_rig(1, (0, 35, 0), (0, 0, 0))          # 35 deg right bank (roll about Y)
key_rig(F_UNSTART, (0, 36, 0), (0, 0, 0))
key_rig(F_UNSTART + 18, (6, 40, -14), (0, 0, 0))   # yaw right + pitch up
key_rig(F_BREAK, (16, 48, -30), (0, 0, 2))
# jet itself stays in camera space; background scroll gives speed

# chunk separation after F_BREAK
for k, ch, n in chunks:
    base = ch.location.copy()
    ch.keyframe_insert('location', frame=F_BREAK)
    ch.keyframe_insert('rotation_euler', frame=F_BREAK)
    out = Vector((base.x * 0.6 + random.uniform(-3, 3), random.uniform(-2, 2) - (3 - k[0]) * 1.5, random.uniform(-4, 6)))
    drag = (3 - k[0]) * 9 + random.uniform(0, 8)  # rear pieces fall back faster
    for f, t in ((F_BREAK + 20, 0.25), (F_BREAK + 60, 1.0), (F_END, 2.6)):
        ch.location = base + out * t * 1.6 + Vector((0, -drag * t * t * 1.0, -t * t * 3.5))
        ch.rotation_euler = [random.uniform(-1, 1) * t * 2.2 for _ in range(3)]
        ch.keyframe_insert('location', frame=f)
        ch.keyframe_insert('rotation_euler', frame=f)
    if ch.animation_data and ch.animation_data.action:
        try:
            for fc in ch.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
        except Exception:
            pass

# ---------- effects: small unstart flash + vapour, brief fireball at break ----------
def glow_mat(name, col, strength, transp):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    t = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = transp
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(e.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m
NAC = Vector((5.5, -13.0, 0.3))   # right nacelle exhaust (rig space)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=NAC)
flash = bpy.context.object; flash.parent = rig; flash.data.materials.append(glow_mat('flash', (1, .55, .2), 12, 0.7))
for f, sx in ((1, 0.01), (F_UNSTART - 1, 0.01), (F_UNSTART + 1, 1.0), (F_UNSTART + 3, 1.3), (F_UNSTART + 5, 0.6), (F_UNSTART + 8, 0.01)):
    flash.scale = (sx, sx * 1.8, sx); flash.keyframe_insert('scale', frame=f)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, -1, 0))
fire = bpy.context.object; fire.parent = rig; fire.data.materials.append(glow_mat('fireball', (1, .45, .12), 25, 0.5))
for f, sx in ((1, 0.01), (F_BREAK - 1, 0.01), (F_BREAK + 2, 2.2), (F_BREAK + 6, 3.6), (F_BREAK + 12, 2.0), (F_BREAK + 16, 0.01)):
    fire.scale = (sx, sx * 1.3, sx * 0.8); fire.keyframe_insert('scale', frame=f)
smoke = bpy.data.materials.new('vapour'); smoke.use_nodes = True
snt = smoke.node_tree; snt.nodes.clear()
pv = snt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (.92, .92, .95, 1)
pv.inputs['Density'].default_value = float(os.environ.get('VAPOUR', '0.07'))
so_ = snt.nodes.new('ShaderNodeOutputMaterial'); snt.links.new(pv.outputs[0], so_.inputs['Volume'])
try:
    sc.eevee.volumetric_end = 400; sc.eevee.volumetric_tile_size = '4'
except Exception:
    pass
def puff_at(p, f0, s0, s1, drift, life):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=p)
    puff = bpy.context.object; puff.data.materials.append(smoke); puff.parent = rig
    puff.scale = (0.01,) * 3; puff.keyframe_insert('scale', frame=f0 - 1)
    puff.scale = (s0,) * 3; puff.keyframe_insert('scale', frame=f0); puff.keyframe_insert('location', frame=f0)
    puff.location = p + drift; puff.scale = (s1,) * 3
    puff.keyframe_insert('location', frame=f0 + life); puff.keyframe_insert('scale', frame=f0 + life)
    puff.scale = (0.01,) * 3; puff.keyframe_insert('scale', frame=f0 + life + 1)
# thin vapour trail from the right nacelle after unstart
for i in range(22):
    f0 = F_UNSTART + 2 + i * 2
    puff_at(NAC + Vector((random.uniform(-.3, .3), random.uniform(-1, 1), random.uniform(-.3, .3))), f0, 0.35, 1.4,
            Vector((random.uniform(-.5, .5), -18, random.uniform(-.2, .6))), 18)
# fuel vapour cloud at breakup
for i in range(30):
    f0 = F_BREAK + 1 + int(i * 0.8)
    puff_at(Vector((random.uniform(-4, 4), random.uniform(-10, 6), random.uniform(-1.5, 1.5))), f0, 0.7, 2.0,
            Vector((random.uniform(-3, 3), random.uniform(-22, -8), random.uniform(-1, 2))), 40)

# ---------- world: high-altitude sky + far ground ----------
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
sky = nt.nodes.new('ShaderNodeTexSky')
for attr, val in (('sky_type', 'NISHITA'), ('altitude', 24000), ('sun_elevation', math.radians(28)), ('sun_rotation', math.radians(140)), ('air_density', 1.0), ('dust_density', 0.6)):
    try:
        setattr(sky, attr, val)
    except Exception:
        pass
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.35
out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = float(os.environ.get('SUN', '3.5')); sun.angle = math.radians(1)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(55), 0, math.radians(140))
# ground photo far below: used once (no tiling), fading into haze towards the horizon
HAZE = (0.80, 0.86, 0.95)
if GROUND_TEX and os.path.exists(GROUND_TEX):
    bpy.ops.mesh.primitive_plane_add(size=900000, location=(0, 0, -24000))
    gp = bpy.context.object
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    nt2 = gm.node_tree; n = nt2.nodes; nt2.nodes.clear()
    img = n.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(GROUND_TEX); img.extension = 'MIRROR'
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (4, 4, 1); mp.inputs['Location'].default_value = (-1.5, -1.5, 0)  # photo covers ~100 km once around the crash area
    nt2.links.new(tc.outputs['UV'], mp.inputs[0]); nt2.links.new(mp.outputs[0], img.inputs[0])
    cd = n.new('ShaderNodeCameraData')
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 30000; mr.inputs['From Max'].default_value = 260000
    nt2.links.new(cd.outputs['View Distance'], mr.inputs['Value'])
    dark = n.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'; dark.inputs['Factor'].default_value = 1
    dark.inputs['B'].default_value = (0.75, 0.75, 0.75, 1); nt2.links.new(img.outputs[0], dark.inputs['A'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt2.links.new(mr.outputs[0], mix.inputs['Factor']); nt2.links.new(dark.outputs['Result'], mix.inputs['A'])
    mix.inputs['B'].default_value = (*HAZE, 1)
    em = n.new('ShaderNodeEmission')
    ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = 1.3; ms.inputs[2].default_value = 1.0
    nt2.links.new(mr.outputs[0], ms.inputs[0]); nt2.links.new(ms.outputs[0], em.inputs[1])  # haze brighter towards horizon
    nt2.links.new(mix.outputs['Result'], em.inputs[0])
    o = n.new('ShaderNodeOutputMaterial'); nt2.links.new(em.outputs[0], o.inputs[0])
    gp.data.materials.append(gm)
    gp.location.y = 0; gp.keyframe_insert('location', frame=1)
    gp.location.y = -V * F_END / FPS; gp.keyframe_insert('location', frame=F_END)
    for fc_owner in (gp,):
        pass

# ---------- camera: chase from rear-right-above; after the break follow the cockpit chunk ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 38
cam.data.clip_start = 0.5; cam.data.clip_end = 600000  # ground plane sits 24 km below
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
CAM_OFF = Vector((26, -46, 9))
for f, cl, tl in ((1, CAM_OFF, (0, 2, 0)), (F_BREAK, Vector((22, -40, 8)), (0, 0, 1))):
    cam.location = cl; cam.keyframe_insert('location', frame=f)
    tgt.location = tl; tgt.keyframe_insert('location', frame=f)
cockpit = None
fronts = [c for c in chunks if c[0][0] == 0]
if fronts:
    cockpit = min(fronts, key=lambda c: abs(c[0][1] - 1))[1]   # front, centre cell = crew compartment
if cockpit:
    p0 = None
    for f in range(F_BREAK, F_END + 1, 6):
        sc.frame_set(f)
        p = cockpit.matrix_world.translation.copy()
        if p0 is None: p0 = p.copy()
        k = min(1.0, (f - F_BREAK) / 30)
        # target sits a bit above the chunk -> chunk lands in the lower-middle third
        tgt.location = Vector((0, 0, 1)).lerp(p + Vector((0, -3, 8.5)), k); tgt.keyframe_insert('location', frame=f)
        shake = Vector((random.uniform(-.35, .35), 0, random.uniform(-.35, .35))) * max(0.15, 1 - (f - F_BREAK) / 60)
        dist = 1.0
        cam.location = Vector((22, -40, 8)).lerp(p + Vector((15, -28, 9)) * dist, k) + shake
        cam.keyframe_insert('location', frame=f)

# ---------- render ----------
sc.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sr71_breakup.blend'))
if PREVIEW:
    for f in (1, 60, F_UNSTART + 4, F_BREAK - 5, F_BREAK + 12, F_BREAK + 50, F_END - 10):
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'prev_{f:03d}.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'frames', 'f_')
    bpy.ops.render.render(animation=True)
print('DONE', len(chunks), 'chunks', [c[2] for c in chunks])
