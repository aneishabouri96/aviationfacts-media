"""Preview + export of the baked fire sim. Usage: blender -b out_dir/firesim.blend -P firesim_preview.py -- out_dir F1 F2 ...
Renders side views of the plume (Cycles) and copies the matching cache VDBs to out_dir/export/."""
import bpy, sys, os, math, glob, shutil
from mathutils import Vector
argv = sys.argv[sys.argv.index("--")+1:]
OUT = os.path.abspath(argv[0]); FRAMES = [int(a) for a in argv[1:]] or [60, 120, 180]
sc = bpy.context.scene; dom = bpy.data.objects["FireDomain"]
m = bpy.data.materials.new("FirePreview"); m.use_nodes = True; nt = m.node_tree
nt.nodes.remove(nt.nodes["Principled BSDF"])
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (0.03, 0.028, 0.026, 1)
vol.inputs["Density"].default_value = 4.0
vol.inputs["Blackbody Intensity"].default_value = 1.0
vol.inputs["Temperature"].default_value = 1500
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "flame"
ramp = nt.nodes.new("ShaderNodeMath"); ramp.operation = "MULTIPLY"; ramp.inputs[1].default_value = 25.0
nt.links.new(at.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], vol.inputs["Emission Strength"])
col = nt.nodes.new("ShaderNodeBlackbody"); tmap = nt.nodes.new("ShaderNodeMapRange")
tmap.inputs["To Min"].default_value = 900; tmap.inputs["To Max"].default_value = 2400
nt.links.new(at.outputs["Fac"], tmap.inputs["Value"]); nt.links.new(tmap.outputs[0], col.inputs[0])
nt.links.new(col.outputs[0], vol.inputs["Emission Color"])
nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
dom.data.materials.clear(); dom.data.materials.append(m)
# sky + sun like 25.7.2000 14:42 UTC
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.45, 0.62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sd = bpy.data.lights.new("Sun", "SUN"); sd.energy = 5; so = bpy.data.objects.new("Sun", sd); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(44), 0, math.radians(30))
cd = bpy.data.cameras.new("C"); cd.lens = 24; c = bpy.data.objects.new("C", cd); sc.collection.objects.link(c)
c.location = (-55, 95, -8); c.rotation_euler = (Vector((-60, 0, -4)) - c.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = c
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("METAL", "OPTIX", "CUDA"):
        try: prefs.compute_device_type = t; prefs.get_devices(); break
        except Exception: pass
    for d in prefs.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("gpu", e)
sc.render.resolution_x, sc.render.resolution_y = 1280, 540
sc.view_settings.view_transform = "AgX"
os.makedirs(os.path.join(OUT, "export"), exist_ok=True)
for f in FRAMES:
    sc.frame_set(f); sc.render.filepath = os.path.join(OUT, "export", f"preview_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    for p in glob.glob(os.path.join(OUT, "cache", "*", f"*_{f:04d}.vdb")):
        shutil.copy(p, os.path.join(OUT, "export", os.path.basename(os.path.dirname(p)) + "_" + os.path.basename(p)))
print("done", os.listdir(os.path.join(OUT, "export")))
