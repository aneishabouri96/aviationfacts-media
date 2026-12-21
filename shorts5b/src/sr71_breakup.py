# Blender 5.x script: SR-71 inlet unstart + breakup reconstruction (vertical 1080x1920).
# v3: noise-displaced irregular fracture (no planar cuts), staggered cascade, panels/flakes/sparks,
#     volumetric fireballs + fuel vapour, camera follows the crew section.
# Usage: blender -b -P sr71_breakup.py -- GLB OUTDIR [preview]
#   preview -> renders only PREVIEW_FRAMES (default 90,120,128,140,170,240) as PNG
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
sc.render.motion_blur_shutter = 1.0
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
        for nm_, val in (('Roughness', 0.55), ('Specular IOR Level', 0.3)):
            try:
                if not b.inputs[nm_].is_linked: b.inputs[nm_].default_value = val
            except Exception: pass
        try:
            if not b.inputs['Metallic'].is_linked: b.inputs['Metallic'].default_value = min(b.inputs['Metallic'].default_value, 0.4)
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

# ---------- v3 fracture: irregular noise-displaced cells (no planar cuts, no caps) ----------
import bmesh
from mathutils import noise, kdtree
CHAR = bpy.data.materials.new('charred'); CHAR.use_nodes = True
_cb = CHAR.node_tree.nodes['Principled BSDF']
_cb.inputs['Base Color'].default_value = (0.02, 0.017, 0.014, 1); _cb.inputs['Roughness'].default_value = 0.9
_cb.inputs['Metallic'].default_value = 0.35
# inside of the skin (backfaces) reads as dark, burnt metal
for m in (jet.data.materials if os.environ.get('NOBACK') != '1' else []):
    if not m or not m.node_tree: continue
    nt_ = m.node_tree
    outs = [n for n in nt_.nodes if n.type == 'OUTPUT_MATERIAL']
    if not outs or not outs[0].inputs['Surface'].is_linked: continue
    outn = outs[0]; src = outn.inputs['Surface'].links[0].from_socket
    geo = nt_.nodes.new('ShaderNodeNewGeometry'); chb = nt_.nodes.new('ShaderNodeBsdfPrincipled')
    chb.inputs['Base Color'].default_value = (0.015, 0.013, 0.011, 1); chb.inputs['Roughness'].default_value = 0.9
    ms_ = nt_.nodes.new('ShaderNodeMixShader')
    nt_.links.new(geo.outputs['Backfacing'], ms_.inputs[0]); nt_.links.new(src, ms_.inputs[1])
    nt_.links.new(chb.outputs[0], ms_.inputs[2]); nt_.links.new(ms_.outputs[0], outn.inputs['Surface'])

def dn(c):
    return noise.noise(c * 0.33) * 1.6 + noise.noise(c * 1.4 + Vector((7.1, 3.3, 1.9))) * 0.45
REAR_SEEDS = [Vector((random.uniform(-2.0, 2.0), y, random.uniform(-1.2, 0.4))) for y in (1.5, -2.5, -6.0, -9.5, -13.0, -16.5)]
def major(c):
    d = dn(c)
    if c.z > 1.4 + 0.25 * d and c.y < -8.5:
        return 'tailR' if c.x > 0 else 'tailL'
    if c.y + d > 3.2:
        return 'crew'
    side = 'R' if c.x > 0 else 'L'
    a = abs(c.x) + 0.7 * d
    if a > 6.4:
        return 'wing' + side
    if a > 3.0:
        return ('nacF' if c.y + d > -7.0 else 'nacA') + side
    q = c + Vector((d, d * 0.8, 0)) * 0.9
    return 'rear%d' % min(range(len(REAR_SEEDS)), key=lambda i: (REAR_SEEDS[i] - q).length)
OFFS = [Vector(v) * 0.45 for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
cents = [p.center.copy() for p in jet.data.polygons]
labs, band = [], []
for i, c in enumerate(cents):
    mj = major(c); labs.append(mj)
    if any(major(c + o) != mj for o in OFFS):
        band.append(i)
final = list(labs); fine_major = {}
NFINE = int(os.environ.get('NFINE', '170'))
if band:
    seeds = random.sample(band, min(NFINE, len(band)))
    kd = kdtree.KDTree(len(seeds))
    for j, i in enumerate(seeds): kd.insert(cents[i], j)
    kd.balance()
    for i in band:
        _, j, dist = kd.find(cents[i])
        if dist < 1.5:
            final[i] = 'f%d' % j; fine_major['f%d' % j] = labs[seeds[j]]
groups = {}
for i, k in enumerate(final): groups.setdefault(k, []).append(i)
for k in list(groups):          # tiny slivers go back to their big piece
    if k.startswith('f') and len(groups[k]) < 4:
        for i in groups.pop(k): groups.setdefault(labs[i], []).append(i)

rig = bpy.data.objects.new('JET', None); sc.collection.objects.link(rig)
pieces = {}
for k, idx in groups.items():
    keep = set(idx)
    me = jet.data.copy(); me.name = 'm_' + k
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
    if not bm.verts:
        bm.free(); continue
    xs_ = [v.co for v in bm.verts]
    lo = Vector((min(v.x for v in xs_), min(v.y for v in xs_), min(v.z for v in xs_)))
    hi = Vector((max(v.x for v in xs_), max(v.y for v in xs_), max(v.z for v in xs_)))
    ctr = (lo + hi) / 2
    bmesh.ops.translate(bm, vec=-ctr, verts=bm.verts)
    bm.to_mesh(me); bm.free()
    me.materials.append(CHAR)
    ob = bpy.data.objects.new('p_' + k, me); sc.collection.objects.link(ob)
    ob.parent = rig; ob.location = ctr
    # (no Solidify: its extra shell z-fights at this clip range; torn openings show the dark backfaces instead)
    kind = 'crew' if k == 'crew' else 'fine' if k.startswith('f') else 'big'
    pieces[k] = dict(ob=ob, ctr=ctr.copy(), kind=kind, size=(hi - lo).length,
                     major=fine_major.get(k, k), n=len(idx))
bpy.data.objects.remove(jet)
print('PIECES', len(pieces), sorted((k, p['n']) for k, p in pieces.items() if p['kind'] != 'fine'))

# ---------- jet motion before the break: violent yaw right + pitch up, growing shudder ----------
V = 940.0  # m/s ~ Mach 3.18 (ground scroll)
F_BREAK = 116
PITCH_UP = float(os.environ.get('PITCH_UP', '30'))   # extra nose-up angle in the world, clearly visible before the break
_prev = None
def key_rig(f, rot_deg):
    global _prev
    from mathutils import Euler
    M = Euler([math.radians(a) for a in rot_deg]).to_matrix()
    nose = M @ Vector((0, 1, 0)); t = min(1.0, max(0.0, (f - F_UNSTART - 6) / 34)); t = t * t * (3 - 2 * t)
    M = Matrix.Rotation(math.radians(PITCH_UP) * t, 3, nose.cross(Vector((0, 0, 1))).normalized()) @ M
    e = M.to_euler('XYZ', _prev) if _prev else M.to_euler('XYZ')
    _prev = e.copy(); rig.rotation_euler = e
    rig.keyframe_insert('rotation_euler', frame=f)
key_rig(1, (0, 35, 0)); key_rig(F_UNSTART, (0, 36, 0))
for f in range(F_UNSTART + 2, F_BREAK, 2):
    t = min(1.0, (f - F_UNSTART) / 30); e = 1 - (1 - t) ** 2
    late = max(0, f - F_UNSTART - 30) * 0.45
    amp = 0.3 + 2.4 * min(1.0, (f - F_UNSTART) / 40)
    key_rig(f, (22 * e + late + random.uniform(-amp, amp), 36 + 17 * e + random.uniform(-amp, amp),
                -38 * e - late + random.uniform(-amp, amp)))
sc.frame_set(F_BREAK)
R = rig.matrix_world.copy(); R3 = R.to_3x3(); Ri = R3.inverted()

# ---------- cascade: who lets go when (frames) ----------
REL = {'wingR': 116, 'nacAR': 117, 'tailR': 118, 'nacFR': 119, 'rear2': 120, 'rear1': 121, 'crew': 122,
       'rear0': 122, 'tailL': 123, 'rear3': 124, 'nacFL': 124, 'nacAL': 125, 'wingL': 126, 'rear4': 127, 'rear5': 129}
AIR = float(os.environ.get('AIR', '55'))
air_l = Ri @ Vector((0, -AIR, 0)); up_l = Ri @ Vector((0, 0, 1)); right_l = Ri @ Vector((1, 0, 0))
DT = 1.0 / FPS
def sim(p0, v0, c, f0, f1, air):
    p, v, P, Vv = p0.copy(), v0.copy(), {}, {}
    k = 1 - math.exp(-c * DT)
    for f in range(f0, f1 + 1):
        P[f] = p.copy(); Vv[f] = v.copy()
        v += (air - v) * k; p += v * DT
    return P, Vv
def rv(a, b):
    return Vector([random.uniform(-1, 1) for _ in range(3)]).normalized() * random.uniform(a, b)
traj = {}
for k, pc in pieces.items():
    ob, ctr = pc['ob'], pc['ctr']
    fr = REL.get(pc['major'], 124)
    if pc['kind'] == 'crew':
        c = 0.11; v0 = up_l * 1.6 + right_l * 0.8; w = Vector((2.3, 0.35, 0.9))
    elif pc['kind'] == 'big':
        out = Vector((ctr.x, ctr.y + 3, ctr.z * 0.3));  out = out.normalized() if out.length > 0.1 else rv(1, 1)
        c = random.uniform(0.13, 0.30) * (1.4 if k.startswith(('tail', 'wing')) else 1)
        v0 = out * random.uniform(1.5, 3.8) + up_l * random.uniform(-0.8, 1.6)
        if k.startswith('tail'): v0 += up_l * 3.5
        w = Vector([random.choice((-1, 1)) * random.uniform(0.5, 2.4) for _ in range(3)])
    else:
        fr = fr + random.randint(-3, 1)
        out = Vector((ctr.x, ctr.y + 3, ctr.z)); out = out.normalized() if out.length > 0.1 else rv(1, 1)
        c = random.uniform(0.9, 2.2); v0 = out * random.uniform(3, 8) + rv(0, 3)
        w = Vector([random.choice((-1, 1)) * random.uniform(5, 14) for _ in range(3)])
    end = F_END if pc['kind'] != 'fine' else min(F_END, fr + 70)
    P, Vv = sim(ctr, v0, c, fr, end, air_l)
    traj[k] = (P, Vv, fr, end)
    # shudder / flex while still attached
    if pc['kind'] == 'big':
        for f in range(98, fr, 2):
            a = math.radians(1.4) * (f - 98) / max(1, fr - 98)
            ob.rotation_euler = (random.uniform(-a, a), random.uniform(-a, a) * 1.6, random.uniform(-a, a) * 0.5)
            ob.keyframe_insert('rotation_euler', frame=f)
    ob.location = ctr; ob.keyframe_insert('location', frame=fr)
    rot0 = Vector(ob.rotation_euler)
    for f in list(range(fr + 2, end + 1, 2)) + ([end] if (end - fr) % 2 else []):
        ob.location = P[f]; ob.keyframe_insert('location', frame=f)
        ob.rotation_euler = rot0 + w * ((f - fr) * DT); ob.keyframe_insert('rotation_euler', frame=f)
    ob.rotation_euler = rot0; ob.keyframe_insert('rotation_euler', frame=fr)
    if end < F_END:
        ob.scale = (1, 1, 1); ob.keyframe_insert('scale', frame=end)
        ob.scale = (0, 0, 0); ob.keyframe_insert('scale', frame=end + 1)
def wpos(k, f):
    P, Vv, fr, end = traj[k]
    f = min(max(f, fr), end)
    return R @ P[f], R3 @ Vv[f]

# ---------- shared meshes / materials for debris and effects ----------
def flat_mat(name, col, metal=0.6, rough=0.45, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m
FLAKE = flat_mat('flake', (0.03, 0.03, 0.035))
SPARK = flat_mat('spark', (1, .6, .25), 0, 0.5, ((1, .55, .2), 60))
flake_meshes = []
for j in range(5):
    n = random.randint(4, 7)
    vs = [(math.cos(a) * random.uniform(.5, 1), math.sin(a) * random.uniform(.5, 1), random.uniform(-.12, .12))
          for a in sorted(random.uniform(0, 2 * math.pi) for _ in range(n))]
    me = bpy.data.meshes.new('flake%d' % j); me.from_pydata(vs, [], [list(range(n))]); me.materials.append(FLAKE)
    flake_meshes.append(me)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); _s = bpy.context.object
spark_mesh = _s.data; spark_mesh.materials.append(SPARK); bpy.data.objects.remove(_s)
cube = bpy.data.meshes.new('volcube')
cube.from_pydata([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [],
                 [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
def vol_mat(name, col, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes; L = nt.links.new
    tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    sep = N.new('ShaderNodeSeparateColor'); L(oi.outputs['Color'], sep.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 1.7; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.62
    L(tc.outputs['Object'], nz.inputs['Vector']); L(sep.outputs['Blue'], nz.inputs['W'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(tc.outputs['Object'], ln.inputs[0])
    fo = N.new('ShaderNodeMapRange'); fo.interpolation_type = 'SMOOTHSTEP'
    fo.inputs['From Min'].default_value = 0.2; fo.inputs['From Max'].default_value = 1.0
    fo.inputs['To Min'].default_value = 1.0; fo.inputs['To Max'].default_value = 0.0
    L(ln.outputs['Value'], fo.inputs['Value'])
    nm = N.new('ShaderNodeMapRange'); nm.interpolation_type = 'SMOOTHSTEP'
    nm.inputs['From Min'].default_value = 0.46; nm.inputs['From Max'].default_value = 0.72
    L(nz.outputs['Fac'], nm.inputs['Value'])
    d = N.new('ShaderNodeMath'); d.operation = 'MULTIPLY'; L(nm.outputs['Result'], d.inputs[0]); L(fo.outputs['Result'], d.inputs[1])
    dr = N.new('ShaderNodeMath'); dr.operation = 'MULTIPLY'; L(d.outputs[0], dr.inputs[0]); L(sep.outputs['Red'], dr.inputs[1])
    pv = N.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (*col, 1)
    L(dr.outputs[0], pv.inputs['Density'])
    if emit:
        f2 = N.new('ShaderNodeMath'); f2.operation = 'POWER'; f2.inputs[1].default_value = 3.0; L(fo.outputs['Result'], f2.inputs[0])
        e2 = N.new('ShaderNodeMath'); e2.operation = 'MULTIPLY'; L(f2.outputs[0], e2.inputs[0]); L(sep.outputs['Green'], e2.inputs[1])
        e3 = N.new('ShaderNodeMath'); e3.operation = 'MULTIPLY'; L(e2.outputs[0], e3.inputs[0]); L(d.outputs[0], e3.inputs[1])
        e4 = N.new('ShaderNodeMath'); e4.operation = 'MULTIPLY'; e4.inputs[1].default_value = emit; L(e3.outputs[0], e4.inputs[0])
        pv.inputs['Emission Color'].default_value = (1, .28, .03, 1); L(e4.outputs[0], pv.inputs['Emission Strength'])
    o = N.new('ShaderNodeOutputMaterial'); L(pv.outputs[0], o.inputs['Volume'])
    return m
FIRE = vol_mat('fire', (0.10, 0.095, 0.09), emit=float(os.environ.get('FIRE', '40')))
VAPOUR = vol_mat('vapour', (0.93, 0.94, 0.97))
try:
    sc.eevee.volumetric_start = 0.5; sc.eevee.volumetric_end = 500; sc.eevee.volumetric_tile_size = '4'
    sc.eevee.volumetric_samples = 64
except Exception:
    pass
def vol_obj(name, mat):
    me = cube.copy(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
def key_color(ob, f, r, g, b):
    ob.color = (r, g, b, 1); ob.keyframe_insert('color', frame=f)
def key_world_path(ob, P, f0, f1, w=None, step=2):
    for f in list(range(f0, f1 + 1, step)) + [f1]:
        ob.location = P[f]; ob.keyframe_insert('location', frame=f)
        if w is not None:
            ob.rotation_euler = w * ((f - f0) * DT); ob.keyframe_insert('rotation_euler', frame=f)
def appear(ob, f0, f1, s):
    ob.scale = (0, 0, 0); ob.keyframe_insert('scale', frame=f0 - 1); ob.keyframe_insert('scale', frame=f1 + 1)
    ob.scale = s; ob.keyframe_insert('scale', frame=f0); ob.keyframe_insert('scale', frame=f1)
AIR_W = Vector((0, -AIR, 0))
big_keys = [k for k, p in pieces.items() if p['kind'] != 'fine']

# ---------- unstart: small, short flash + thin vapour from the right nacelle ----------
NAC = Vector((5.0, -13.0, 0.3))
flash = vol_obj('flash', FIRE); flash.parent = rig; flash.location = NAC
for f, sx, g in ((1, 0.0, 0), (F_UNSTART - 1, 0.0, 0), (F_UNSTART + 1, 1.3, 1.5), (F_UNSTART + 3, 1.7, 1.2), (F_UNSTART + 6, 1.4, 0.4), (F_UNSTART + 9, 0.0, 0)):
    flash.scale = (sx, sx * 2.2, sx); flash.keyframe_insert('scale', frame=f); key_color(flash, f, 2.0, g, f * 0.05)
for i, f0 in enumerate(range(F_UNSTART + 2, REL['nacAR'], 3)):
    sc.frame_set(f0); p0 = rig.matrix_world @ (NAC + Vector((0, -1.5, 0)))
    P, _ = sim(p0, Vector((0, -10, 0)), 2.5, f0, f0 + 30, AIR_W)
    pf = vol_obj('trail%d' % i, VAPOUR); key_world_path(pf, P, f0, f0 + 30, step=3)
    for f, s in ((f0, 0.7), (f0 + 30, 3.0)):
        pf.scale = (s, s * 1.6, s); pf.keyframe_insert('scale', frame=f)
    key_color(pf, f0 - 1, 0, 0, i); key_color(pf, f0 + 1, 0.55, 0, i + 0.1); key_color(pf, f0 + 30, 0, 0, i + 1.2)

# ---------- break: volumetric fireballs + glow lights ----------
for i, (pl, f0) in enumerate(((Vector((4.5, -5, 0)), 117), (Vector((0, -4, 0)), 120), (Vector((0, 2.5, 0)), 122), (Vector((-4.5, -5, 0)), 125))):
    p0 = R @ pl
    P, _ = sim(p0, rv(1, 4), 1.1, f0, F_END, AIR_W)
    fb = vol_obj('fire%d' % i, FIRE); key_world_path(fb, P, f0, F_END, step=3)
    fb.rotation_euler = [random.uniform(0, 6) for _ in range(3)]
    for f, s in ((f0 - 1, 0.0), (f0, 1.5), (f0 + 4, 4.5), (f0 + 12, 7.0), (f0 + 40, 10.0), (F_END, 13.0)):
        fb.scale = (s, s * 1.25, s * 0.9); fb.keyframe_insert('scale', frame=f)
    for f, r, g in ((f0, 0.0, 0.0), (f0 + 2, 1.6, 1.0), (f0 + 6, 2.0, 0.6), (f0 + 12, 2.2, 0.15), (f0 + 18, 2.0, 0.0), (f0 + 70, 0.8, 0.0), (min(F_END, f0 + 110), 0.0, 0.0)):
        key_color(fb, f, r, g, i * 3 + (f - f0) * 0.03)
    lt = bpy.data.lights.new('glow%d' % i, 'POINT'); lt.color = (1, .5, .2); lt.shadow_soft_size = 2
    lo_ = bpy.data.objects.new('glow%d' % i, lt); sc.collection.objects.link(lo_); key_world_path(lo_, P, f0, min(F_END, f0 + 30), step=3)
    for f, e in ((f0 - 1, 0), (f0 + 2, 25000), (f0 + 10, 9000), (f0 + 24, 0)):
        lt.energy = e; lt.keyframe_insert('energy', frame=f)

# sparks from the tear lines
for i in range(int(os.environ.get('SPARKS', '110'))):
    f0 = random.randint(F_BREAK, F_BREAK + 26); life = random.randint(8, 18)
    src = random.choice(big_keys); p0, v = wpos(src, f0)
    P, _ = sim(p0 + rv(0, 1.5), v + rv(8, 30), 3.0, f0, min(F_END, f0 + life), AIR_W)
    sp = bpy.data.objects.new('spark%d' % i, spark_mesh); sc.collection.objects.link(sp)
    key_world_path(sp, P, f0, min(F_END, f0 + life), step=1)
    appear(sp, f0, min(F_END, f0 + life), (0.05,) * 3)

# flakes / skin panels streaming back from all pieces until the end
nfl = 0
for f0 in range(F_BREAK + 1, F_END - 4):
    for _ in range(4 if f0 < F_BREAK + 40 else 3):
        src = random.choice(big_keys + ['crew'] * 2)
        if src not in traj: continue
        p0, v = wpos(src, f0)
        life = min(F_END, f0 + 60)
        P, _ = sim(p0 + rv(0.5, 2.5), v + rv(2, 8), random.uniform(1.6, 3.4), f0, life, AIR_W)
        fl = bpy.data.objects.new('flake%d' % nfl, random.choice(flake_meshes)); sc.collection.objects.link(fl)
        key_world_path(fl, P, f0, life, Vector([random.uniform(-15, 15) for _ in range(3)]))
        s = random.uniform(0.15, 0.9); appear(fl, f0, life, (s, s * random.uniform(.5, 1), s))
        nfl += 1

# white fuel vapour streaming from the torn wing tanks
nv = 0
for src in ('nacFR', 'rear1', 'nacFL'):
    if src not in traj: continue
    fr = traj[src][2]
    for f0 in range(fr + 1, F_END - 3, 4):
        p0, v = wpos(src, f0); life = min(F_END, f0 + 40)
        P, _ = sim(p0 + rv(0, 1), v * 0.6, 2.6, f0, life, AIR_W)
        pf = vol_obj('vap%d' % nv, VAPOUR); key_world_path(pf, P, f0, life, step=4)
        for f, s in ((f0, 1.0), (life, 4.5)):
            pf.scale = (s, s * 1.8, s); pf.keyframe_insert('scale', frame=f)
        key_color(pf, f0 - 1, 0, 0, nv); key_color(pf, f0 + 1, 0.5, 0, nv + 0.1); key_color(pf, life, 0, 0, nv + 1.5)
        nv += 1
print('FX flakes', nfl, 'vapour', nv)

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

# ---------- camera: wide chase shot with the COMPLETE jet until ~0.7 s into the cascade, then follow the crew section ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 38
cam.data.clip_start = 0.5; cam.data.clip_end = 600000  # ground plane sits 24 km below
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tcn = cam.constraints.new('TRACK_TO'); tcn.target = tgt; tcn.track_axis = 'TRACK_NEGATIVE_Z'; tcn.up_axis = 'UP_Y'
F_HOLD = F_BREAK + 21                                    # wide shot ends here
FILL = float(os.environ.get('FILL', '0.70'))             # jet width / frame width
VIEW = Vector((26, -46, 11)).normalized()                # target -> camera
_f = -VIEW; _r = _f.cross(Vector((0, 0, 1))).normalized(); _u = _r.cross(_f)
_tx = 18 * 1080 / 1920 / cam.data.lens; _ty = 18 / cam.data.lens
pts = {k: [v.co.copy() for v in p['ob'].data.vertices][::40] for k, p in pieces.items() if p['kind'] != 'fine'}
def jet_points(f):
    sc.frame_set(f)
    return [pieces[k]['ob'].matrix_world @ c for k, cs in pts.items() for c in cs]
def fit(P):
    """target + distance so that the points are centred and fill FILL of the width"""
    T = sum(P, Vector()) / len(P); D = 80.0
    for _ in range(12):
        q = [((p - T).dot(_r), (p - T).dot(_u), D + (p - T).dot(_f)) for p in P]
        xs_ = [a / d / _tx for a, b, d in q]; ys_ = [b / d / _ty for a, b, d in q]
        T = T + _r * ((max(xs_) + min(xs_)) / 2 * _tx * D) + _u * ((max(ys_) + min(ys_)) / 2 * _ty * D)
        D *= (max(xs_) - min(xs_)) / 2 / FILL
    return T, D
WK = [1, F_UNSTART, F_UNSTART + 15, F_UNSTART + 30, F_BREAK]
fits = {f: fit(jet_points(f)) for f in WK}
DW = max(d for _, d in fits.values())                    # one constant distance: the jet moves, not the zoom
TW = {f: t for f, (t, _) in fits.items()}
UPSHIFT = Vector((0, 0, 3.0))                            # jet slightly below centre, room for titles
def wide(f):
    a = max([k for k in WK if k <= f]); b = min([k for k in WK if k >= f] or [WK[-1]])
    t = 0 if a == b else (f - a) / (b - a); t = t * t * (3 - 2 * t)
    T = TW[a].lerp(TW[b], t) + UPSHIFT
    return T + VIEW * DW, T
for f in range(1, F_END + 1):
    if f > 3 and f < F_UNSTART and f % 6: continue
    C, T = wide(f)
    amp = 0.0
    if f >= F_UNSTART: amp = 0.05
    if f >= F_BREAK: amp = 0.35 * max(0.0, 1 - (f - F_BREAK) / 24) + 0.05
    if f > F_HOLD:
        cp, _ = wpos('crew', f)
        t = min(1.0, (f - F_HOLD) / 48); k = t * t * (3 - 2 * t)
        C = C.lerp(cp + Vector((19, -45, 13)), k); T = T.lerp(cp + Vector((-1, -2, 5)), k)
    if f % 2 and f > F_UNSTART and f != F_END: continue
    cam.location = C + Vector([random.uniform(-amp, amp) for _ in range(3)]); cam.keyframe_insert('location', frame=f)
    tgt.location = T; tgt.keyframe_insert('location', frame=f)
# containment check over the whole wide shot
from bpy_extras.object_utils import world_to_camera_view
for f in list(range(1, F_HOLD + 1, 8)) + [F_BREAK, F_HOLD]:
    v = [world_to_camera_view(sc, cam, p) for p in jet_points(f)]
    print('FRAME', f, 'x %.2f-%.2f y %.2f-%.2f' % (min(a.x for a in v), max(a.x for a in v), min(a.y for a in v), max(a.y for a in v)))
print('CAMDIST', round(DW, 1))

# ---------- render ----------
sc.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sr71_breakup.blend'))
if PREVIEW:
    for f in [int(x) for x in os.environ.get('PREVIEW_FRAMES', '90,120,128,140,170,240').split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'prev_{f:03d}.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'frames', 'f_')
    if os.environ.get('FRAME_RANGE'):   # e.g. 1-150: lets several Blender processes share the job
        sc.frame_start, sc.frame_end = (int(x) for x in os.environ['FRAME_RANGE'].split('-'))
    bpy.ops.render.render(animation=True)
print('DONE', len(pieces), 'pieces')
