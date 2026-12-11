"""Test frames: Concorde on runway 26R (CDG 2000). usage: python shots_test.py <runway.blend> <concorde_clean.blend> <outdir> [shot...]"""
import bpy, sys, math, os, importlib.util
from mathutils import Vector
a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
RWY, CONC, OUT = a[0], a[1], a[2]; SHOTS = a[3:] or ["chase", "aerial", "low"]
bpy.ops.wm.open_mainfile(filepath=RWY, load_ui=False)
sc = bpy.context.scene; root = bpy.data.objects["RWY26R"]
if os.environ.get("CYCLES_GPU"):   # e.g. CYCLES_GPU=METAL on the MacBook Pro
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = os.environ["CYCLES_GPU"]; pr.get_devices()
    for dv in pr.devices: dv.use = dv.type != "CPU"
    sc.cycles.device = "GPU"
if CONC == "none":   # scene-only test frames without the (licensed, not in repo) Concorde
    cr = bpy.data.objects.new("CONCORDE_ROOT", None); sc.collection.objects.link(cr)
else:
    with bpy.data.libraries.load(CONC, link=False) as (src, dst):
        dst.objects = list(src.objects)
    coll = bpy.data.collections.new("Concorde"); sc.collection.children.link(coll)
    for o in dst.objects:
        if o is not None: coll.objects.link(o)
    cr = bpy.data.objects["CONCORDE_ROOT"]
cr_base = cr.matrix_basis.copy()          # scale/rotation of the model fix
holder = bpy.data.objects.new("CONCORDE_POS", None); sc.collection.objects.link(holder); holder.parent = root
cr.parent = holder; cr.matrix_parent_inverse.identity(); cr.matrix_basis = cr_base
sc.frame_set(250)
# engine nozzles: warm afterburner glow placeholder (reheat on during take-off)
def cam(name, loc, tgt, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 60000
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c); c.parent = root; c.location = loc
    t = bpy.data.objects.new(name + "_t", None); sc.collection.objects.link(t); t.parent = root; t.location = tgt
    k = c.constraints.new("TRACK_TO"); k.target = t; k.track_axis = "TRACK_NEGATIVE_Z"; k.up_axis = "UP_Y"
    return c
spec = importlib.util.spec_from_file_location("rw", os.path.join(os.path.dirname(os.path.abspath(__file__)), "haze_post.py"))
hp = importlib.util.module_from_spec(spec); spec.loader.exec_module(hp)
spec2 = importlib.util.spec_from_file_location("grass", os.path.join(os.path.dirname(os.path.abspath(__file__)), "grass.py"))
grass = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(grass)
spec3 = importlib.util.spec_from_file_location("clouds", os.path.join(os.path.dirname(os.path.abspath(__file__)), "clouds.py"))
clouds = importlib.util.module_from_spec(spec3); spec3.loader.exec_module(clouds)
GRASS_SHOTS = set(os.environ.get("GRASS", "chase,side,sidenorth,low").split(","))
SH = {
  # Concorde rolling at ~1,500 m, just before the strip (slab 152 = 1,740 m)
  "chase":  dict(pos=(1500, 0, 0), cam=((1300, 34, 11), (1506, 0, 4.5), 120)),
  "side":   dict(pos=(1500, 0, 0), cam=((1540, -150, 4.5), (1502, 0, 5), 75)),
  "sidenorth": dict(pos=(1500, 0, 0), cam=((1480, 90, 3.5), (1502, 0, 4.5), 50)),
  "aerial": dict(pos=(1500, 0, 0), cam=((1250, -330, 190), (1503, 0, 2), 135)),
  "terminal": dict(pos=(1500, 0, 0), cam=((1150, -700, 120), (2400, -1500, 10), 40)),
  "gonesse":  dict(pos=(1500, 0, 0), cam=((9200, -600, 260), (11500, 1500, 0), 32)),
  "t1":     dict(pos=(1500, 0, 0), cam=((4560, -1790, 55), (4894, -2145, 12), 35)),
  "village": dict(pos=(1500, 0, 0), cam=((10950, 1150, 30), (11450, 1500, 2), 35)),
  "low":    dict(pos=(1500, 0, 0), cam=((1760, -30, 0.6), (1505, 2, 4), 135)),
}
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.cycles.samples = int(os.environ.get("SPP", 64))
if os.environ.get("EXPO"): sc.view_settings.exposure = float(os.environ["EXPO"])
if os.environ.get("LOOK"):
    try: sc.view_settings.look = os.environ["LOOK"]
    except Exception as e: print("look", e)
# ground stance at frame 250: mains 0.41 m up at x=-5.72, nose wheel 1.47 m up at x=12.46 -> pitch nose down
from mathutils import Matrix
TH = math.atan2(1.47-0.41, 12.46+5.72)
pm = Vector((-5.72, 0, 0.41)); Rm = Matrix.Rotation(TH, 3, "Y"); off = pm - Rm @ pm
STANCE = Vector((off.x, 0, off.z - 0.41))
for s in SHOTS:
    d = SH[s]; holder.location = Vector(d["pos"]) + STANCE; holder.rotation_euler = (0, TH, 0)
    c = cam("CAM_" + s, *d["cam"]); sc.camera = c
    for g in [o for o in sc.objects if o.name.startswith("Grass_near_")]: g.hide_render = True
    if s in GRASS_SHOTS:
        bpy.context.view_layer.update(); gr = grass.add_grass(sc, c)
    if not os.environ.get("NO_VIEW_CLOUDS"): clouds.add_view_clouds(sc, c, seed=sum(map(ord, s)))
    hp.render_hazed(sc, os.path.join(OUT, f"shot_{s}.png"))
if not os.environ.get("NOSAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "cdg2000_concorde_test.blend"))
