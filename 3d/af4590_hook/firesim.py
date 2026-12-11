"""AF4590 hook: Mantaflow fire + smoke plume for the left-wing fuel fire, baked in the aircraft frame.
The sim is static (emitter fixed, air stream along -X via emitter velocity + wind field); hook.py later
parents the baked domain to AC_ROOT so the cache flies with the Concorde.
Usage: python firesim.py out_dir RES FRAMES
Local frame = aircraft frame: +X nose, +Y left wing, +Z up, origin = FIRE_ORIGIN (leak area under left wing)."""
import bpy, sys, os, math

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.abspath(argv[0]); RES = int(argv[1]) if len(argv) > 1 else 96; FR = int(argv[2]) if len(argv) > 2 else 120
WIND = float(os.environ.get("WIND", "40")); VEL = float(os.environ.get("VEL", "45"))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, FR; sc.render.fps = 30

# domain: x from +8 to -152 (160 m), y -22..22, z -26..14  -> 160 x 44 x 40
bpy.ops.mesh.primitive_cube_add(size=1)
dom = bpy.context.active_object; dom.name = "FireDomain"
dom.scale = (160, 44, 40); dom.location = (8 - 80, 0, 14 - 20)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
md = dom.modifiers.new("Fluid", "FLUID"); md.fluid_type = "DOMAIN"
ds = md.domain_settings
ds.domain_type = "GAS"; ds.resolution_max = RES
ds.use_adaptive_timesteps = True; ds.cfl_condition = 4.0; ds.timesteps_max = 8
ds.alpha = 0.0; ds.beta = 0.4                     # little buoyancy: the air stream dominates
ds.vorticity = 0.25
ds.burning_rate = 0.55; ds.flame_smoke = 1.6; ds.flame_vorticity = 0.9
ds.flame_ignition = 1.25; ds.flame_max_temp = 3.0
ds.use_dissolve_smoke = True; ds.dissolve_speed = 70; ds.use_dissolve_smoke_log = True
ds.use_noise = os.environ.get("NOISE", "1") == "1"; ds.noise_scale = 2; ds.noise_strength = 1.2
ds.cache_directory = os.path.join(OUT, "cache"); ds.cache_type = "ALL"
ds.cache_frame_start, ds.cache_frame_end = 1, FR
ds.cache_data_format = "OPENVDB"
for side in ("use_collision_border_front", "use_collision_border_back", "use_collision_border_right",
             "use_collision_border_left", "use_collision_border_top", "use_collision_border_bottom"):
    if hasattr(ds, side): setattr(ds, side, False)

# emitter: flattened blob along the wing underside (fuel pouring out of the tank 5 breach + engine area)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1)
em = bpy.context.active_object; em.name = "FuelLeak"
em.scale = (3.5, 1.6, 0.7); em.location = (0, 0, 0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mf = em.modifiers.new("Fluid", "FLUID"); mf.fluid_type = "FLOW"
fs = mf.flow_settings
fs.flow_type = "BOTH"; fs.flow_behavior = "INFLOW"; fs.flow_source = "MESH"
fs.fuel_amount = 2.2; fs.temperature = 2.0; fs.density = 0.6
fs.surface_distance = 1.0; fs.subframes = 2
fs.use_initial_velocity = True; fs.velocity_coord = (-VEL, 0, -2.0)
fs.velocity_factor = 0.0
em.hide_render = True
# texture-like flicker: animate fuel amount slightly
for f, a in [(1, 2.0), (17, 2.6), (31, 1.8), (47, 2.5), (63, 2.1), (79, 2.7), (97, 1.9), (113, 2.4), (130, 2.2)]:
    fs.fuel_amount = a; fs.keyframe_insert("fuel_amount", frame=f)

# relative airflow: wind field blowing towards -X across the whole domain
bpy.ops.object.effector_add(type="WIND", location=(10, 0, -6))
wd = bpy.context.active_object; wd.name = "Airstream"
wd.rotation_euler = (0, -math.pi / 2, 0)      # field +Z axis -> -X
wd.field.strength = WIND; wd.field.flow = 0.0; wd.field.noise = 0.6

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "firesim.blend"))
print("baking", RES, FR)
import time; t0 = time.time()
bpy.context.view_layer.objects.active = dom
with bpy.context.temp_override(object=dom, active_object=dom, scene=sc):
    bpy.ops.fluid.bake_all()
print("baked in", round(time.time() - t0), "s")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "firesim.blend"))
