"""Prepare the other aircraft for part 3 (CDG, 25 July 2000) as a library .blend:
 - Continental Airlines DC-10-30 (N13067, the aircraft that lost the strip) from "DC-10-30 FedEx" by mudkipz321
   (Sketchfab b71df28e, CC BY 4.0), repainted procedurally in the 1991-2010 Continental scheme (white, grey belly,
   blue/gold pinstripe, dark blue tail with gold globe, blue titles). No copied logo artwork.
 - Air France Boeing 747 from "Boeing 747" by amanda_98 (Sketchfab d234e311, CC BY 4.0), repainted in the
   ca. 2000 Air France scheme (white, blue titles, blue/red tail stripes).
Each aircraft gets an empty <NAME>_ROOT: nose +X, wheels on z=0, metres.
usage: python3 prep_others.py <dc10.glb> <b747.glb> <out.blend>"""
import bpy, sys, os, math, tempfile
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

DC10, B747, OUT = sys.argv[-3], sys.argv[-2], sys.argv[-1]
FONT = next((f for f in ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                         "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if os.path.exists(f)), None)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
tmp = tempfile.mkdtemp()

def text_png(txt, path, spacing=0.12, H=256, italic=0.0):
    f = ImageFont.truetype(FONT, H)
    widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else int(H*0.35) for ch in txt]
    W = int(sum(widths) + spacing*H*(len(txt) - 1)) + 40; asc = f.getbbox("H")
    im = Image.new("RGBA", (W, asc[3] - asc[1] + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 20
    for ch, w in zip(txt, widths):
        if ch != " ":
            bb = f.getbbox(ch); d.text((x - bb[0], 20 - asc[1]), ch, font=f, fill=(255, 255, 255, 255))
        x += w + spacing*H
    im.save(path); return im.size[0]/im.size[1]

def import_normalized(path, name, xform, frame=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new(name); sc.collection.children.link(col)
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    root = bpy.data.objects.new(name + "_ROOT", None); col.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    # the importer's top node(s) carry the glTF transform; xform maps model space -> nose +X, z=0 ground
    root.matrix_world = xform
    if frame is not None: sc.frame_set(frame)
    return root, col, new

def livery_group(name, ref, P):
    """P: dict with colours and placements in ROOT space (nose +X, z up, metres)."""
    g = bpy.data.node_groups.new(name, "ShaderNodeTree")
    g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    N = g.nodes; L = g.links; out = N.new("NodeGroupOutput")
    tc = N.new("ShaderNodeTexCoord"); tc.object = ref
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0]); X, Y, Z = sp.outputs
    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def mix(fac, a, col):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; L.new(fac, n.inputs["Factor"])
        if isinstance(a, tuple): n.inputs[6].default_value = a
        else: L.new(a, n.inputs[6])
        n.inputs[7].default_value = col; return n.outputs[2]
    absy = m("ABSOLUTE", Y); port = m("GREATER_THAN", Y, 0.0)
    fus = m("LESS_THAN", absy, P["fus_r"] + 0.4)                     # on the fuselage (not wings/stabilisers far out)
    fin = m("MULTIPLY", m("LESS_THAN", absy, P["fin_halfw"]), m("MULTIPLY", m("LESS_THAN", X, P["fin_x"]), m("GREATER_THAN", Z, P["fin_z"])))
    c = P["white"]
    belly = m("MULTIPLY", fus, m("LESS_THAN", Z, P["belly_z"]))
    col = mix(belly, c, P["belly"])
    for z0, z1, cc in P.get("stripes", []):
        s = m("MULTIPLY", fus, m("MULTIPLY", m("GREATER_THAN", Z, z0), m("LESS_THAN", Z, z1)))
        s = m("MULTIPLY", s, m("SUBTRACT", 1.0, fin))
        col = mix(s, col, cc)
    if P.get("fin_col"):
        col = mix(fin, col, P["fin_col"])
    if P.get("globe"):     # gold globe on the fin: circle outline + meridians + parallels
        gx, gz, gr = P["globe"]
        dx = m("SUBTRACT", X, gx); dz = m("SUBTRACT", Z, gz)
        r = m("SQRT", m("ADD", m("MULTIPLY", dx, dx), m("MULTIPLY", dz, dz)))
        inside = m("LESS_THAN", r, gr)
        ring = m("MULTIPLY", inside, m("GREATER_THAN", r, gr*0.90))
        nx = m("DIVIDE", dx, gr); nz = m("DIVIDE", dz, gr)
        lat = m("LESS_THAN", m("ABSOLUTE", m("SUBTRACT", m("FRACT", m("MULTIPLY", m("ADD", nz, 1.0), 2.5)), 0.5)), 0.06)
        cosl = m("SQRT", m("MAXIMUM", m("SUBTRACT", 1.0, m("MULTIPLY", nz, nz)), 0.02))
        lon = m("LESS_THAN", m("ABSOLUTE", m("SUBTRACT", m("FRACT", m("MULTIPLY", m("ADD", m("DIVIDE", nx, cosl), 1.0), 1.5)), 0.5)), 0.07)
        gl = m("MULTIPLY", m("MULTIPLY", inside, fin), m("MAXIMUM", ring, m("MAXIMUM", lat, lon)))
        col = mix(gl, col, P["gold"])
    if P.get("tail_stripes"):   # AF swept stripes
        a = math.radians(38); s = m("ADD", m("MULTIPLY", X, math.sin(a)), m("MULTIPLY", Z, math.cos(a)))
        s0 = P["tail_stripes"]; srn = m("ADD", m("DIVIDE", m("SUBTRACT", s, s0), P.get("tail_scale", 6.0)), 0.3)
        ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"; e = ramp.color_ramp.elements
        e[0].position = 0.0; e[0].color = (0, 0, 0, 0); e[1].position = 0.999; e[1].color = (0, 0, 0, 0)
        for p_, cc in [(0.30, (0, 0, 1, 1)), (0.37, (0, 0, 0, 0)), (0.42, (0, 0, 1, 1)), (0.64, (0, 0, 0, 0)), (0.72, (1, 0, 0, 1)), (0.86, (0, 0, 0, 0))]:
            el = e.new(p_); el.color = cc
        L.new(srn, ramp.inputs[0]); sepc = N.new("ShaderNodeSeparateColor"); L.new(ramp.outputs[0], sepc.inputs[0])
        col = mix(m("MULTIPLY", sepc.outputs[2], fin), col, P["blue"]); col = mix(m("MULTIPLY", sepc.outputs[0], fin), col, P["red"])
    if P.get("windows"):     # cabin window row: dark rounded-ish squares at a fixed pitch (both sides)
        x0, x1, z0, z1, pitch, ww = P["windows"]
        f_ = m("FRACT", m("DIVIDE", m("SUBTRACT", X, x0), pitch))
        cx = m("ABSOLUTE", m("SUBTRACT", f_, 0.5)); cz = m("ABSOLUTE", m("SUBTRACT", m("DIVIDE", m("SUBTRACT", Z, z0), z1 - z0), 0.5))
        rr_ = m("ADD", m("MULTIPLY", m("DIVIDE", cx, 0.5*ww/pitch), m("DIVIDE", cx, 0.5*ww/pitch)), m("MULTIPLY", m("DIVIDE", cz, 0.5), m("DIVIDE", cz, 0.5)))
        win = m("MULTIPLY", m("LESS_THAN", rr_, 1.0), m("MULTIPLY", fus, m("MULTIPLY", m("GREATER_THAN", X, x0), m("LESS_THAN", X, x1))))
        col = mix(win, col, (0.03, 0.035, 0.045, 1))
    for txt, (x0, x1, z0, z1), cc in P.get("decals", []):
        W = x1 - x0
        u = N.new("ShaderNodeMix"); u.data_type = "FLOAT"; L.new(port, u.inputs["Factor"])
        L.new(m("DIVIDE", m("SUBTRACT", X, x0), W), u.inputs["A"]); L.new(m("DIVIDE", m("SUBTRACT", x1, X), W), u.inputs["B"])
        v = m("DIVIDE", m("SUBTRACT", Z, z0), z1 - z0)
        cmb = N.new("ShaderNodeCombineXYZ"); L.new(u.outputs["Result"], cmb.inputs[0]); L.new(v, cmb.inputs[1])
        im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(txt); im.image.pack(); im.extension = "CLIP"; im.interpolation = "Cubic"
        L.new(cmb.outputs[0], im.inputs[0])
        col = mix(m("MULTIPLY", im.outputs["Alpha"], fus), col, cc)
    L.new(col, out.inputs[0]); return g

def apply_group(mats, grp, rough=0.35):
    for mt in mats:
        if not mt or not mt.use_nodes: continue
        b = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        gn = mt.node_tree.nodes.new("ShaderNodeGroup"); gn.node_tree = grp
        for l in list(b.inputs["Base Color"].links): mt.node_tree.links.remove(l)
        mt.node_tree.links.new(gn.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = 0.0

def flat(mats, rgb, rough=0.4, metal=0.0):
    for mt in mats:
        if not mt or not mt.use_nodes: continue
        b = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        for l in list(b.inputs["Base Color"].links): mt.node_tree.links.remove(l)
        b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal

def mats_of(objs):
    return {m for o in objs if o.type == "MESH" for m in o.data.materials if m}

# ---------------- DC-10-30 Continental ----------------
# model: nose -X, wheels at z=3.376 (gear-down frame 130), metres
r10, c10, o10 = import_normalized(DC10, "DC10_CO", Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0, 0, -3.376)))
ref10 = bpy.data.objects.new("DC10_LIVREF", None); c10.objects.link(ref10); ref10.parent = r10; ref10.matrix_parent_inverse = r10.matrix_world.inverted()
asp = text_png("CONTINENTAL", os.path.join(tmp, "co_title.png"), spacing=0.10)
H = 1.25; x1 = 17.5
CO_BLUE = (0.006, 0.018, 0.07, 1); GOLD = (0.55, 0.36, 0.08, 1)
P10 = dict(fus_r=3.1, fin_halfw=1.0, fin_x=-14.0, fin_z=9.6, white=(0.80, 0.80, 0.79, 1), belly=(0.42, 0.43, 0.45, 1), belly_z=3.9,
           stripes=[(3.9, 4.05, GOLD), (4.05, 4.25, CO_BLUE)], fin_col=CO_BLUE, globe=(-21.5, 13.6, 2.6), gold=GOLD,
           windows=(-21.0, 23.0, 5.08, 5.46, 0.51, 0.27),
           decals=[(os.path.join(tmp, "co_title.png"), (x1 - H*asp, x1, 5.8, 5.8 + H), CO_BLUE)])
g10 = livery_group("CO_Livery", ref10, P10)
M = mats_of(o10)
body = [m for m in M if m.name.startswith("Body_White") or m.name in ("Body_Purple", "Body_Gray")]
apply_group(body, g10)
flat([m for m in M if m.name == "Body_Nacelle"], (0.72, 0.72, 0.72), 0.35, 0.3)
print("DC-10 livery on", sorted(m.name for m in body))

# ---------------- Boeing 747 Air France ----------------
S = 35.33   # model length 2.0 -> 70.66 m (747-400)
# The Sketchfab model is posed banked and yawed (flight attitude). Find its body frame from the
# wingtips (lateral axis), the fuselage principal axis and the nose/fin-top plane, then level it.
r47, c47, o47 = import_normalized(B747, "B747_AF", Matrix.Identity(4))
import numpy as np
dg = bpy.context.evaluated_depsgraph_get(); PP = []
for o in o47:
    if o.type != "MESH": continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); a = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", a)
    Mw = np.array(oe.matrix_world); PP.append(a.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]); oe.to_mesh_clear()
PP = np.vstack(PP)
tr_, tl_ = PP[PP[:, 0].argmax()], PP[PP[:, 0].argmin()]
Lx = (tr_ - tl_); Lx /= np.linalg.norm(Lx); c0 = (tr_ + tl_)/2; Q = PP - c0
fusp = Q[np.abs(Q @ Lx) < 0.05]; fusp = fusp - np.outer(fusp @ Lx, Lx)
F = np.linalg.svd(fusp - fusp.mean(0), full_matrices=False)[2][0]; F -= (F @ Lx)*Lx; F /= np.linalg.norm(F)
nose_ = PP[PP[:, 1].argmin()] - c0; fin_ = PP[PP[:, 1].argmax()] - c0
if nose_ @ F < 0: F = -F
U = np.cross(F, Lx)
if fin_ @ U < 0: U = -U
R = np.array([F, np.cross(U, F), U])
n_, f_ = R @ nose_, R @ fin_; ya = math.atan2(n_[1] - f_[1], n_[0] - f_[0])
Rz = np.array([[math.cos(-ya), -math.sin(-ya), 0], [math.sin(-ya), math.cos(-ya), 0], [0, 0, 1]]); R = Rz @ R
Pn = (PP - c0) @ R.T * S
sl = Pn[(np.abs(Pn[:, 0] - (Pn[:, 0].max() + Pn[:, 0].min())/2) < 1.0) & (np.abs(Pn[:, 1]) < 1.0)]
off = np.array([-(Pn[:, 0].max() + Pn[:, 0].min())/2, 0.0, 2.4 - sl[:, 2].min()])     # centre length, belly 2.4 m above ground
B747_BELLY, B747_TOP = 2.4, 2.4 + sl[:, 2].max() - sl[:, 2].min()
M4 = np.eye(4); M4[:3, :3] = S*R; M4[:3, 3] = off - S*(R @ c0)
xf747 = Matrix(M4.tolist()); r47.matrix_world = xf747
print("747 frame: yaw/bank fixed, fuselage z %.2f..%.2f, len %.1f" % (B747_BELLY, B747_TOP, Pn[:, 0].max() - Pn[:, 0].min()))
ref47 = bpy.data.objects.new("B747_LIVREF", None); c47.objects.link(ref47); ref47.parent = r47
ref47.matrix_parent_inverse = r47.matrix_world.inverted()
asp = text_png("AIR FRANCE", os.path.join(tmp, "af_title.png"), spacing=0.18)
H = 1.25; x1 = 22.0
AF_BLUE = (0.005, 0.016, 0.085, 1); AF_RED = (0.60, 0.025, 0.035, 1)
P47 = dict(fus_r=3.6, fin_halfw=1.2, fin_x=-24.0, fin_z=B747_TOP + 0.6, white=(0.80, 0.80, 0.79, 1), belly=(0.62, 0.63, 0.65, 1), belly_z=B747_BELLY + 2.0,
           tail_stripes=(-29.0*math.sin(math.radians(38)) + (B747_TOP + 0.5)*math.cos(math.radians(38))), tail_scale=7.0, blue=AF_BLUE, red=AF_RED,
           decals=[(os.path.join(tmp, "af_title.png"), (x1 - H*asp, x1, B747_TOP - 1.75, B747_TOP - 1.75 + H), AF_BLUE)])
g47 = livery_group("AF747_Livery", ref47, P47)
M = mats_of(o47)
body47 = [m for m in M if m.name in ("Wings_Main_Body", "Underneath", "Wing_Flaps")]
for m_ in body47:   # keep only the dark cabin windows of the original texture (drops WeFly titles/logo)
    nt = m_.node_tree; b_ = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    texs = [l.from_node for l in nt.links if l.to_node == b_ and l.to_socket.name == "Base Color" and l.from_node.type == "TEX_IMAGE"]
    texs = texs or [n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("Image_0")]
    for sock in ("Metallic", "Roughness"):
        for l in list(b_.inputs[sock].links): nt.links.remove(l)
    m_["win_tex"] = texs[0].image.name if texs else ""
apply_group(body47, g47)
for m_ in body47:
    if not m_["win_tex"]: continue
    nt = m_.node_tree; b_ = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    gl = b_.inputs["Base Color"].links[0].from_socket
    t_ = nt.nodes.new("ShaderNodeTexImage"); t_.image = bpy.data.images[m_["win_tex"]]
    uv = nt.nodes.new("ShaderNodeUVMap"); nt.links.new(uv.outputs[0], t_.inputs[0])
    sp_ = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t_.outputs[0], sp_.inputs[0])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; nt.links.new(sp_.outputs[0], mx.inputs[0]); nt.links.new(sp_.outputs[1], mx.inputs[1])
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; nt.links.new(mx.outputs[0], lt.inputs[0]); lt.inputs[1].default_value = 0.10
    mi = nt.nodes.new("ShaderNodeMix"); mi.data_type = "RGBA"; nt.links.new(lt.outputs[0], mi.inputs["Factor"]); nt.links.new(gl, mi.inputs[6])
    mi.inputs[7].default_value = (0.025, 0.028, 0.032, 1); nt.links.new(mi.outputs[2], b_.inputs["Base Color"])
flat([m for m in M if m.name in ("Engine", "Engine_Connector", "Front_of_Engine", "Middle_of_Engine")], (0.70, 0.70, 0.70), 0.35, 0.3)
for m_ in M:     # drop the original "WeFly" relief normal maps
    if m_.use_nodes:
        for n_ in list(m_.node_tree.nodes):
            if n_.type in ("NORMAL_MAP", "BUMP"): m_.node_tree.nodes.remove(n_)
# the model has no landing gear: simple 747 gear (nose + 4 main bogies), wheels on z=0
gm = bpy.data.materials.new("Gear747"); gm.use_nodes = True; gb = gm.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.35, 0.35, 0.36, 1); gb.inputs["Metallic"].default_value = 0.6; gb.inputs["Roughness"].default_value = 0.4
tm = bpy.data.materials.new("Tyre747"); tm.use_nodes = True; tb = tm.node_tree.nodes["Principled BSDF"]
tb.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1); tb.inputs["Roughness"].default_value = 0.8
HUB = bpy.data.materials.new("Hub747"); hb = HUB.node_tree.nodes["Principled BSDF"]
hb.inputs["Base Color"].default_value = (0.55, 0.55, 0.56, 1); hb.inputs["Metallic"].default_value = 0.9; hb.inputs["Roughness"].default_value = 0.35
def _keep(o, mat):
    o.data.materials.append(mat)
    for c in list(o.users_collection): c.objects.unlink(o)
    c47.objects.link(o); o.parent = r47; o.matrix_parent_inverse = r47.matrix_world.inverted(); return o
def _cyl(r, d, loc, rot=(0, 0, 0), mat=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.object
    return _keep(o, mat)
def _box(sz, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = sz; return _keep(o, mat)
def wheel(x, y, rr=0.62, w=0.46):
    t = _cyl(rr, w, (x, y, rr), (math.pi/2, 0, 0), tm, 48)
    bv = t.modifiers.new("bv", "BEVEL"); bv.width = 0.16; bv.segments = 5; bv.limit_method = "ANGLE"
    t.data.polygons.foreach_set("use_smooth", [True]*len(t.data.polygons))
    for sgn in (-1, 1):   # hub discs on both faces
        _cyl(rr*0.55, 0.02, (x, y + sgn*(w/2 + 0.005), rr), (math.pi/2, 0, 0), HUB, 32)
def main_gear(x, y, top):
    rr = 0.62; ax = 1.47; tr = 1.12
    _cyl(0.24, top - (rr + 0.35), (x, y, rr + 0.35 + (top - rr - 0.35)/2), mat=gm)            # oleo strut
    _cyl(0.15, top - rr - 0.6, (x, y, rr + 0.5 + (top - rr - 0.6)/2), mat=HUB)                 # chromed piston look (inner)
    _box((ax + 0.5, 0.22, 0.22), (x, y, rr + 0.18), gm)                                         # bogie beam
    for dx in (-ax/2, ax/2):
        _cyl(0.09, tr + 0.5, (x + dx, y, rr), (math.pi/2, 0, 0), gm, 16)                       # axle
        for dy in (-tr/2, tr/2): wheel(x + dx, y + dy, rr)
    _box((0.12, 0.12, (top - rr)*0.75), (x - 0.55, y, rr + (top - rr)*0.45), gm)                # drag brace
def nose_gear(x, top):
    rr = 0.62
    _cyl(0.17, top - rr, (x, 0, rr + (top - rr)/2), mat=gm)
    _cyl(0.08, 1.2, (x, 0, rr), (math.pi/2, 0, 0), gm, 16)
    for dy in (-0.5, 0.5): wheel(x, dy, rr, 0.42)
nose_gear(25.5, B747_BELLY + 0.6)
for gx, gy, top in [(-6.2, 1.9, B747_BELLY + 0.6), (-6.2, -1.9, B747_BELLY + 0.6), (-3.6, 5.8, B747_BELLY + 1.6), (-3.6, -5.8, B747_BELLY + 1.6)]:
    main_gear(gx, gy, top)
print("747 mats", sorted(m.name for m in M))
for img in bpy.data.images:
    if img.source == "FILE" and not img.packed_file:
        try: img.pack()
        except Exception: pass
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("saved", OUT)
