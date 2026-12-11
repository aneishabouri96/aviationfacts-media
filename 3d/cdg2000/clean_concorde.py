import bpy, sys, math
from mathutils import Vector, Matrix
src, dst = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
sc = bpy.context.scene
REMOVE = {"Plane", "Plane.001", "Cloud GN.001", "Volume", "pngwing.com", "pngwing.com.001", "pngwing.com.002"}
for o in list(sc.objects):
    if o.name in REMOVE or o.type in ("CAMERA", "LIGHT") or (o.type == "EMPTY" and o.empty_display_type == "IMAGE"):
        bpy.data.objects.remove(o, do_unlink=True)
# objects outside the active view layer (excluded collections, e.g. duplicate skin Circle.001 + "window baults")
# stay in the file as parents/drivers but must never render when appended elsewhere
bpy.context.view_layer.update(); vis = set(o.name for o in bpy.context.view_layer.objects if o is not None)
hid = [o.name for o in bpy.data.objects if o.name not in vis]
for n in hid: bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True
print("hidden (not in view layer)", len(hid))
# materials: drop missing images -> neutral white; tail livery colours -> white
fixed = []
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "TEX_IMAGE" and (n.image is None or not n.image.has_data):
            nt.nodes.remove(n); fixed.append(m.name)
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            bc = n.inputs["Base Color"]
            if not bc.is_linked:
                c = bc.default_value
                sat = max(c[:3]) - min(c[:3])
                if sat > 0.15 and max(c[:3]) > 0.05:     # coloured livery paint -> white
                    bc.default_value = (0.8, 0.8, 0.8, 1); fixed.append(m.name + "(col)")
            elif any(l.from_node.type == "TEX_IMAGE" for l in bc.links) is False and m.name in fixed:
                pass
PRESET = {"CeramicPlainWhite001_2K": ((0.80, 0.80, 0.79, 1), 0.0, 0.5),
          "MetalZincGalvanized001_PREVIEW": ((0.78, 0.78, 0.77, 1), 0.0, 0.5),
          "PlasticMoldDryBlast002_2K": ((0.04, 0.04, 0.04, 1), 0.0, 0.65)}
for m in bpy.data.materials:
    if not m.use_nodes: continue
    grp = [n for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name in PRESET]
    if not grp: continue
    col, met, rough = PRESET[grp[0].node_tree.name]
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    b.inputs["Base Color"].default_value = col; b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rough
    nt.links.new(b.outputs[0], o.inputs[0]); fixed.append(m.name + "(preset)")
for ng in list(bpy.data.node_groups):
    if ng.name in PRESET and ng.users == 0: bpy.data.node_groups.remove(ng)
for img in list(bpy.data.images):
    if not img.has_data and img.users == 0: bpy.data.images.remove(img)
print("fixed", sorted(set(fixed)))
# measure at frame 250 (gear down)
sc.frame_set(250)
dg = bpy.context.evaluated_depsgraph_get()
mn = Vector((1e9,)*3); mx = -mn
for o in sc.objects:
    if o.type != "MESH" or o.hide_render: continue
    oe = o.evaluated_get(dg)
    for c in oe.bound_box:
        w = oe.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
print("f250 bbox", mn, mx)
S = 61.66 / (mx.y - mn.y)
root = bpy.data.objects.new("CONCORDE_ROOT", None); sc.collection.objects.link(root)
root.empty_display_size = 5
tops = [o for o in sc.objects if o.parent is None and o is not root]
cx, cy = (mn.x + mx.x)/2, (mn.y + mx.y)/2
# root transform: scale S, rotate so model nose (-Y) points +X, wheels (mn.z) on z=0, origin at mid-length
R = Matrix.Rotation(math.radians(90), 4, "Z")   # -Y -> +X ? check below
M = R @ Matrix.Diagonal((S, S, S, 1)) @ Matrix.Translation((-cx, -cy, -mn.z))
v = R @ Vector((0, -1, 0)); print("nose dir after R", v)
root.matrix_world = M
for o in tops:
    o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)   # animated local values stay valid
print("scale", S, "tops", len(tops))
sc.frame_set(250)
bpy.ops.file.pack_all() if False else None
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print("saved", dst)
