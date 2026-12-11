import bpy, os

def render_hazed(sc, out_png, haze=(0.66, 0.71, 0.80), dist=26000.0, maxf=0.9):
    import numpy as np
    sc.render.use_compositing = False
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    stage = os.environ.get("HAZE_STAGE", "both")   # beauty | depth | both (separate processes save RAM)
    if stage in ("beauty", "both"):
        sc.render.filepath = out_png; bpy.ops.render.render(write_still=True)
    if stage == "beauty": print("beauty only", out_png); return
    # depth pass via material override (emission = view distance / 50 km)
    dm = bpy.data.materials.new("DEPTH"); dm.use_nodes = True; nt = dm.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    cam = nt.nodes.new("ShaderNodeCameraData"); dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 50000
    em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(cam.outputs["View Distance"], dv.inputs[0]); nt.links.new(dv.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    vl = sc.view_layers[0]; vl.material_override = dm
    hid = [o for o in sc.objects if o.name.startswith("Cloud_") and not o.hide_render]
    for o in hid: o.hide_render = True
    old = (sc.cycles.samples, sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, sc.cycles.use_denoising)
    wst = sc.world.node_tree.nodes["Background"].inputs[1].default_value
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.view_settings.view_transform = "Raw"; sc.view_settings.exposure = 0
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"
    dp = out_png + ".depth.exr"; sc.render.filepath = dp; bpy.ops.render.render(write_still=True)
    vl.material_override = None
    for o in hid: o.hide_render = False
    sc.cycles.samples, sc.view_settings.view_transform, _, sc.view_settings.exposure, sc.cycles.use_denoising = old
    try: sc.view_settings.look = old[2]
    except Exception: pass
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = wst
    a = bpy.data.images.load(out_png); a.colorspace_settings.name = "Non-Color"; d = bpy.data.images.load(dp)
    w, h = a.size
    A = np.empty(w*h*4, np.float32); a.pixels.foreach_get(A); A = A.reshape(h, w, 4)
    d.colorspace_settings.name = "Non-Color"
    D = np.empty(w*h*4, np.float32); d.pixels.foreach_get(D); D = D.reshape(h, w, 4)[..., 0] * 50000.0
    D[D <= 0] = 1e6   # sky
    f = (1 - np.exp(-D / dist)) * maxf
    f[D >= 1e6] = 0.0
    A[..., :3] = A[..., :3] * (1 - f[..., None]) + np.array(haze, np.float32) * f[..., None]
    o = bpy.data.images.new("hazed", w, h, alpha=True, float_buffer=True); o.colorspace_settings.name = "Non-Color"
    o.pixels.foreach_set(A.ravel()); o.filepath_raw = out_png; o.file_format = "PNG"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    o.save()
    os.remove(dp); print("rendered", out_png)

