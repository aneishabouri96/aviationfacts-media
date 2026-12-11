# Air France Concorde livery (ca. 2000), procedural: white body, blue "AIR FRANCE" titles,
# swept blue/red tail stripes, registration F-BTSC. No copied logo artwork; generic font (Liberation Sans Bold, OFL).
# Run: python3 -I livery_af.py <concorde_clean.blend> <out.blend>
import bpy, sys, os, math, tempfile
from mathutils import Matrix
from PIL import Image, ImageDraw, ImageFont

src, dst = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
sc = bpy.context.scene

AF_BLUE = (0.005, 0.016, 0.085, 1)      # linear, ~ #1a2f66 navy
AF_RED = (0.60, 0.025, 0.035, 1)        # linear, ~ #c8202a
WHITE = (0.80, 0.80, 0.79, 1)
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# fuselage axis in the CONCORDE_ROOT frame (metres, nose +X) is pitched ~4.87 deg nose-up
TH = math.atan(0.085)

def text_png(txt, path, spacing=0.18, H=256):
    f = ImageFont.truetype(FONT, H)
    widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else int(H * 0.35) for ch in txt]
    W = int(sum(widths) + spacing * H * (len(txt) - 1)) + 40
    asc = f.getbbox("H")
    im = Image.new("RGBA", (W, asc[3] - asc[1] + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 20
    for ch, w in zip(txt, widths):
        if ch != " ":
            bb = f.getbbox(ch); d.text((x - bb[0], 20 - asc[1]), ch, font=f, fill=(255, 255, 255, 255))
        x += w + spacing * H
    im.save(path); return im.size[0] / im.size[1]

tmp = tempfile.mkdtemp()
asp_t = text_png("AIR FRANCE", os.path.join(tmp, "af_title.png"))
asp_r = text_png("F-BTSC", os.path.join(tmp, "af_reg.png"), spacing=0.08)

root = bpy.data.objects["CONCORDE_ROOT"]
ref = bpy.data.objects.new("LIVERY_REF", None); sc.collection.objects.link(ref)
ref.empty_display_size = 2
ref.parent = root
ref.matrix_parent_inverse = root.matrix_world.inverted()
ref.matrix_basis = Matrix.Rotation(-TH, 4, "Y")      # +X along fuselage axis, +Z up

# decal placements in LIVERY_REF space (metres): (x0, x1, z0, z1)
TITLE_H = 0.72; TITLE_Z0 = 6.38; TITLE_X1 = 16.2; TITLE_X0 = TITLE_X1 - TITLE_H * asp_t
REG_H = 0.42; REG_Z0 = 5.55; REG_X1 = -17.0; REG_X0 = REG_X1 - REG_H * asp_r

def build_group():
    g = bpy.data.node_groups.new("AF_Livery", "ShaderNodeTree")
    g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    N = g.nodes; L = g.links
    out = N.new("NodeGroupOutput")
    tc = N.new("ShaderNodeTexCoord"); tc.object = ref
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    X, Y, Z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    port = m("GREATER_THAN", Y, 0.0)            # +Y = left (port) side
    absy = m("ABSOLUTE", Y)
    side = m("GREATER_THAN", absy, 0.55)         # body sides only (not the fin)
    def decal(img_name, path, x0, x1, z0, z1):
        W = x1 - x0
        u_port = m("DIVIDE", m("SUBTRACT", x1, X), W)     # port side: nose on viewer's left
        u_stbd = m("DIVIDE", m("SUBTRACT", X, x0), W)
        u = N.new("ShaderNodeMix"); u.data_type = "FLOAT"
        L.new(port, u.inputs["Factor"]); L.new(u_stbd, u.inputs["A"]); L.new(u_port, u.inputs["B"])
        v = m("DIVIDE", m("SUBTRACT", Z, z0), z1 - z0)
        cmb = N.new("ShaderNodeCombineXYZ"); L.new(u.outputs["Result"], cmb.inputs[0]); L.new(v, cmb.inputs[1])
        im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(path); im.image.name = img_name
        im.image.pack(); im.extension = "CLIP"; im.interpolation = "Cubic"
        L.new(cmb.outputs[0], im.inputs[0])
        return m("MULTIPLY", im.outputs["Alpha"], side)
    a_title = decal("AF_title", os.path.join(tmp, "af_title.png"), TITLE_X0, TITLE_X1, TITLE_Z0, TITLE_Z0 + TITLE_H)
    a_reg = decal("AF_reg", os.path.join(tmp, "af_reg.png"), REG_X0, REG_X1, REG_Z0, REG_Z0 + REG_H)
    # tail stripes: parallel bands swept back, rising toward the trailing edge
    a = math.radians(38)
    s = m("ADD", m("MULTIPLY", X, math.sin(a)), m("MULTIPLY", Z, math.cos(a)))
    s0 = -19.6 * math.sin(a) + 8.3 * math.cos(a)
    sr = m("SUBTRACT", s, s0)
    ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    cr = ramp.color_ramp; e = cr.elements
    e[0].position = 0.0; e[0].color = (0, 0, 0, 0)
    stops = [(0.30, (0, 0, 1, 1)), (0.30 + 0.07, (0, 0, 0, 0)), (0.30 + 0.12, (0, 0, 1, 1)),
             (0.30 + 0.34, (0, 0, 0, 0)), (0.30 + 0.42, (1, 0, 0, 1)), (0.30 + 0.56, (0, 0, 0, 0))]
    e[1].position = 0.999; e[1].color = (0, 0, 0, 0)
    for p, c in stops:
        el = cr.elements.new(p); el.color = c
    # map sr in [-1.2, 1.2] m -> [0, 1]... use 4 m window
    srn = m("ADD", m("DIVIDE", sr, 4.0), 0.3)
    L.new(srn, ramp.inputs[0])
    sepc = N.new("ShaderNodeSeparateColor"); L.new(ramp.outputs[0], sepc.inputs[0])
    fin = m("MULTIPLY", m("LESS_THAN", absy, 0.42), m("MULTIPLY", m("LESS_THAN", X, -12.0), m("GREATER_THAN", Z, 6.75)))
    a_blue = m("MULTIPLY", sepc.outputs[2], fin)
    a_red = m("MULTIPLY", sepc.outputs[0], fin)
    def mix(fac, a_col, b_col):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"
        L.new(fac, n.inputs["Factor"])
        if isinstance(a_col, tuple): n.inputs[6].default_value = a_col
        else: L.new(a_col, n.inputs[6])
        n.inputs[7].default_value = b_col
        return n.outputs[2]
    c = mix(m("MAXIMUM", a_title, a_reg), WHITE, AF_BLUE)
    c = mix(a_blue, c, AF_BLUE)
    c = mix(a_red, c, AF_RED)
    L.new(c, out.inputs[0])
    return g

grp = build_group()
SKIN = {"CeramicPlainWhite001_2K", "CeramicPlainWhite001_2K.001", "tail blue", "tail red"}
done = []
for mname in SKIN:
    mt = bpy.data.materials.get(mname)
    if not mt or not mt.use_nodes: continue
    b = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b: continue
    gn = mt.node_tree.nodes.new("ShaderNodeGroup"); gn.node_tree = grp
    for l in list(b.inputs["Base Color"].links): mt.node_tree.links.remove(l)
    mt.node_tree.links.new(gn.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    done.append(mname)
print("livery on", done)
# stray visor/glass parts floating ahead of the nose at frame 250
for n in ("windshield", "Circle.016"):
    o = bpy.data.objects.get(n)
    if o: o.hide_render = True; o.hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print("saved", dst)
