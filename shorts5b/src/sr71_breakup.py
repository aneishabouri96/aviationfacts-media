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
        ch.location = base + out * t * 3 + Vector((0, -drag * t * t * 2.2, -t * t * 6))
        ch.rotation_euler = [random.uniform(-1, 1) * t * 3.5 for _ in range(3)]
        ch.keyframe_insert('location', frame=f)
        ch.keyframe_insert('rotation_euler', frame=f)
    if ch.animation_data and ch.animation_data.action:
        try:
            for fc in ch.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
        except Exception:
            pass

# ---------- effects: unstart flash on right nacelle + vapour ----------
def emit_mat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.2, location=(5.5, -12, 0))
flash = bpy.context.object; flash.parent = rig; flash.data.materials.append(emit_mat('flash', (1, .45, .12), 60))
for f, sx in ((1, 0.01), (F_UNSTART - 1, 0.01), (F_UNSTART + 2, 2.6), (F_UNSTART + 6, 1.2), (F_UNSTART + 12, 2.0), (F_BREAK + 4, 3.5), (F_BREAK + 20, 0.01)):
    flash.scale = (sx, sx * 2.2, sx); flash.keyframe_insert('scale', frame=f)
# vapour/debris puffs: small white spheres spawned behind the jet after break
smoke = bpy.data.materials.new('vapour'); smoke.use_nodes = True
bs = smoke.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (.92, .92, .95, 1)
bs.inputs['Alpha'].default_value = 0.35; bs.inputs['Roughness'].default_value = 1
try:
    smoke.surface_render_method = 'BLENDED'
except Exception:
    pass
for i in range(90):
    f0 = F_UNSTART + 4 + i * 2
    p = Vector((5.5 if i < 22 else random.uniform(-6, 6), -12 + random.uniform(-3, 3), random.uniform(-2, 2)))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=p)
    puff = bpy.context.object; puff.data.materials.append(smoke)
    puff.scale = (0.01,) * 3; puff.keyframe_insert('scale', frame=f0 - 1)
    puff.scale = (1.2,) * 3; puff.keyframe_insert('scale', frame=f0)
    puff.location = p + Vector((random.uniform(-2, 2), -60, random.uniform(-1, 3))); puff.scale = (4,) * 3
    puff.keyframe_insert('location', frame=f0 + 25); puff.keyframe_insert('scale', frame=f0 + 25)
    puff.scale = (0.01,) * 3; puff.keyframe_insert('scale', frame=f0 + 26)
    puff.keyframe_insert('location', frame=f0)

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
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 5; sun.angle = math.radians(1)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(55), 0, math.radians(140))
# ground photo far below, scrolling backwards to show Mach 3
if GROUND_TEX and os.path.exists(GROUND_TEX):
    bpy.ops.mesh.primitive_plane_add(size=120000, location=(0, 0, -24000))
    gp = bpy.context.object
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    n = gm.node_tree.nodes; img = n.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(GROUND_TEX)
    mp = n.new('ShaderNodeMapping'); tc = n.new('ShaderNodeTexCoord')
    mp.inputs['Scale'].default_value = (6, 6, 1)
    gm.node_tree.links.new(tc.outputs['UV'], mp.inputs[0]); gm.node_tree.links.new(mp.outputs[0], img.inputs[0])
    gm.node_tree.links.new(img.outputs[0], n['Principled BSDF'].inputs['Base Color'])
    gp.data.materials.append(gm)
    gp.location.y = 0; gp.keyframe_insert('location', frame=1)
    gp.location.y = -V * F_END / FPS; gp.keyframe_insert('location', frame=F_END)

# ---------- camera: chase from rear-right-above, slight shake after break ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 38
cam.data.clip_start = 0.5; cam.data.clip_end = 200000  # ground plane sits 24 km below
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f, cl, tl in ((1, (26, -46, 9), (0, 2, 0)), (F_BREAK, (22, -40, 8), (0, 0, 1)), (F_END, (30, -62, 14), (0, -14, -6))):
    cam.location = cl; cam.keyframe_insert('location', frame=f)
    tgt.location = tl; tgt.keyframe_insert('location', frame=f)
nz = cam.data
for f in range(F_BREAK, F_BREAK + 40, 2):
    cam.location = Vector((22, -40, 8)) + Vector((random.uniform(-.5, .5), 0, random.uniform(-.5, .5))) * (1 - (f - F_BREAK) / 40)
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
