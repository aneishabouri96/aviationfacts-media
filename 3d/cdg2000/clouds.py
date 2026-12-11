"""Fair-weather cumulus for 25 July 2000 ~14:42 UTC: BEA METAR 2/8 Cu, base 1,800 ft (~540 m).
Procedural volumes (cube domains, noise-shaped density, flat base). Objects are named Cloud_* so the
haze depth pass can hide them."""
import bpy, math, random, os

def cloud_material():
    """Scattering cumulus volume: dome profile + billow noise, flat base, dense core (optical depth >> 1)."""
    m = bpy.data.materials.get("Cumulus_volume2")
    if m: return m
    m = bpy.data.materials.new("Cumulus_volume2"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    def mth(op, a, b=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = nt.nodes.new("ShaderNodeTexCoord"); obj = nt.nodes.new("ShaderNodeObjectInfo")
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"
    L.new(tc.outputs["Generated"], vm.inputs[0]); vm.inputs[1].default_value = (2, 2, 1); vm.inputs[2].default_value = (-1, -1, 0)
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(vm.outputs[0], sp.inputs[0]); X, Y, Z = sp.outputs
    rxy = mth("SQRT", mth("ADD", mth("MULTIPLY", X, X), mth("MULTIPLY", Y, Y)))
    prof = mth("SUBTRACT", mth("SUBTRACT", 0.95, mth("MULTIPLY", rxy, 0.85)), mth("MULTIPLY", mth("POWER", mth("MAXIMUM", Z, 0.0), 1.4), 0.75))
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 2.6; no.inputs["Detail"].default_value = 5; no.inputs["Roughness"].default_value = 0.6
    vo = nt.nodes.new("ShaderNodeVectorMath"); vo.operation = "ADD"; L.new(vm.outputs[0], vo.inputs[0]); L.new(mth("MULTIPLY", obj.outputs["Random"], 100.0), vo.inputs[1])
    L.new(vo.outputs[0], no.inputs["Vector"])
    d = mth("ADD", prof, mth("MULTIPLY", mth("SUBTRACT", no.outputs["Fac"], 0.5), 1.3))
    base = mth("MULTIPLY", mth("SUBTRACT", Z, 0.02), 25.0, clamp=True)
    edge = mth("MULTIPLY", mth("MULTIPLY", mth("SUBTRACT", 1.0, rxy), 5.0, clamp=True), mth("MULTIPLY", mth("SUBTRACT", 1.0, Z), 5.0, clamp=True))
    base = mth("MULTIPLY", base, edge)
    dens = mth("MULTIPLY", mth("MULTIPLY", mth("MULTIPLY", d, 5.0, clamp=True), base), float(os.environ.get("CL_DENS", "0.04")))
    pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (1, 1, 1, 1); pv.inputs["Anisotropy"].default_value = 0.3
    L.new(dens, pv.inputs["Density"]); L.new(pv.outputs[0], out.inputs["Volume"])
    return m

def add_clouds(coll, n=70, seed=2000, rmin=1500, rmax=22000, base=540.0):
    rnd = random.Random(seed); m = cloud_material()
    me = bpy.data.meshes.new("CloudBox")
    me.from_pydata([(x, y, z) for z in (0, 1) for y in (-1, 1) for x in (-1, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(m)
    obs = []
    for i in range(n):
        r = math.sqrt(rnd.uniform(rmin**2, rmax**2)); a = rnd.uniform(0, 2*math.pi)
        w = rnd.uniform(350, 900); h = w*rnd.uniform(0.55, 0.9)
        o = bpy.data.objects.new(f"Cloud_{i:03d}", me); coll.objects.link(o)
        o.location = (r*math.cos(a), r*math.sin(a), base + rnd.uniform(-25, 40))
        o.scale = (w, w*rnd.uniform(0.7, 1.0), h); o.rotation_euler = (0, 0, rnd.uniform(0, math.pi))
        obs.append(o)
    return obs

CLOUD_GAIN = 1.9

def add_sky_clouds(world, sky, bg, H=540.0, cover=0.25, sun_dir=(0.0, 0.0, 1.0)):
    """Cheap cumulus layer in the world shader (camera rays only): direction projected onto a plane at H metres,
    noise thresholded to ~2/8 coverage, grey bases and sunlit tops, fading into haze toward the horizon."""
    nt = world.node_tree; L = nt.links
    def mth(op, a, b=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0])
    dz = mth("MAXIMUM", sp.outputs[2], 0.012)
    k = mth("DIVIDE", H, dz)
    cx = mth("MULTIPLY", sp.outputs[0], k); cy = mth("MULTIPLY", sp.outputs[1], k)
    def cloudfield(ox, oy):
        v = nt.nodes.new("ShaderNodeCombineXYZ"); L.new(mth("ADD", cx, ox), v.inputs[0]); L.new(mth("ADD", cy, oy), v.inputs[1])
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1/1100.0; n.inputs["Detail"].default_value = 9
        n.inputs["Roughness"].default_value = 0.58; n.inputs["Distortion"].default_value = 0.25
        L.new(v.outputs[0], n.inputs["Vector"]); return n.outputs["Fac"]
    f = cloudfield(0.0, 0.0)
    th = 0.5 + (0.25 - cover)*0.4 + 0.08
    dens = mth("MULTIPLY", mth("SUBTRACT", f, th), 14.0, clamp=True)
    # lighting: sample toward the sun; denser there -> this pixel is in the cloud's shadowed side
    fs = cloudfield(sun_dir[0]*260.0, sun_dir[1]*260.0)
    lit = mth("SUBTRACT", 1.0, mth("MULTIPLY", mth("SUBTRACT", fs, f), 7.0, clamp=True))
    lit = mth("ADD", 0.25, mth("MULTIPLY", lit, 0.75))
    shade_c = nt.nodes.new("ShaderNodeMix"); shade_c.data_type = "RGBA"
    L.new(lit, shade_c.inputs[0]); shade_c.inputs[6].default_value = (0.42, 0.45, 0.52, 1); shade_c.inputs[7].default_value = (1.35, 1.30, 1.22, 1)
    # fade near horizon (distance haze)
    fade = mth("MULTIPLY", mth("SUBTRACT", dz, 0.02), 9.0, clamp=True)
    alpha = mth("MULTIPLY", dens, fade)
    sky_out = sky.outputs[0]
    mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"; L.new(alpha, mixc.inputs[0])
    L.new(sky_out, mixc.inputs[6])
    # cloud brightness scaled to sky radiance level (sky node output ~ physical units)
    sc_mul = nt.nodes.new("ShaderNodeMix"); sc_mul.data_type = "RGBA"; sc_mul.blend_type = "MULTIPLY"; sc_mul.inputs[0].default_value = 1.0
    L.new(shade_c.outputs[2], sc_mul.inputs[6])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); L.new(sky_out, bw.inputs[0])
    g = mth("MULTIPLY", bw.outputs[0], CLOUD_GAIN)
    gc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3): L.new(g, gc.inputs[i])
    L.new(gc.outputs[0], sc_mul.inputs[7])
    L.new(sc_mul.outputs[2], mixc.inputs[7])
    lp = nt.nodes.new("ShaderNodeLightPath")
    sel = nt.nodes.new("ShaderNodeMix"); sel.data_type = "RGBA"; L.new(lp.outputs["Is Camera Ray"], sel.inputs[0])
    L.new(sky_out, sel.inputs[6]); L.new(mixc.outputs[2], sel.inputs[7])
    for l in list(bg.inputs[0].links): L.remove(l)
    L.new(sel.outputs[2], bg.inputs[0])

CLOUD_GAIN = 1.9

def add_view_clouds(sc, cam_ob, n=7, seed=725, base=540.0, dmin=2200.0, dmax=11000.0, sun_dir=None, sky_src=None):
    """Volumetric cumulus only where this camera looks: n domains inside the horizontal field of view.
    Removes view clouds from an earlier shot first. No diffuse/glossy ray visibility (speed)."""
    for o in [o for o in bpy.data.objects if o.name.startswith("Cloud_view_")]: bpy.data.objects.remove(o)
    rnd = random.Random(seed)
    if sun_dir is None:
        sl = next((o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
        sun_dir = tuple(sl.matrix_world.to_3x3().col[2]) if sl else (0, 0, 1)
    if sky_src is None and sc.world and sc.world.node_tree:
        sky_src = next((n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY"), None)
    real = os.environ.get("CL_FAKE") != "1"
    m = cloud_material() if real else fake_cloud_material(sun_dir, sky_src)
    me = bpy.data.meshes.get("CloudBoxReal" if real else "CloudBoxFake")
    if me is None:
        me = bpy.data.meshes.new("CloudBoxReal" if real else "CloudBoxFake")
        me.from_pydata([(x, y, z) for z in (0, 1) for y in (-1, 1) for x in (-1, 1)], [],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        me.materials.append(m)
    bpy.context.view_layer.update()
    mw = cam_ob.matrix_world; p = mw.translation; fwd = -(mw.to_3x3().col[2]); yaw = math.atan2(fwd.y, fwd.x)
    hfov = cam_ob.data.angle_x if hasattr(cam_ob.data, "angle_x") else 1.0
    obs = []
    for i in range(n):
        a = yaw + rnd.uniform(-0.62, 0.62)*hfov
        # pick an elevation that lands inside the frame (cloud base between horizon and frame top)
        pitch = math.asin(max(-1.0, min(1.0, fwd.z))); vhalf = math.atan(math.tan(hfov/2)*sc.render.resolution_y/sc.render.resolution_x)
        top = pitch + vhalf
        if p.z < base:
            e_hi = min(top - 0.45*vhalf, math.radians(25)); e_lo = max(math.radians(0.9), pitch - vhalf)
            if e_hi <= e_lo: e_hi = e_lo + math.radians(1.0)
            e = rnd.uniform(e_lo, e_hi); r = min(32000.0, (base - p.z)/math.tan(e))
        else:
            r = rnd.uniform(dmin, dmax)
        w = rnd.uniform(420, 950)*max(1.0, r/9000.0)**0.5; h = w*rnd.uniform(0.6, 0.95)
        o = bpy.data.objects.new(f"Cloud_view_{i:02d}", me); sc.collection.objects.link(o)
        o.location = (p.x + r*math.cos(a), p.y + r*math.sin(a), base + rnd.uniform(-20, 40))
        o.scale = (w, w*rnd.uniform(0.7, 1.0), h); o.rotation_euler = (0, 0, rnd.uniform(0, math.pi))
        o.visible_diffuse = False; o.visible_glossy = False; o.visible_transmission = False; o.visible_shadow = real
        obs.append(o)
    sc.cycles.volume_max_steps = 64; sc.cycles.volume_step_rate = 1.0
    if hasattr(sc.cycles, "volume_biased"): sc.cycles.volume_biased = True   # ray marching: ~30x faster than null scattering here
    return obs

def fake_cloud_material(sun_dir=(0.0, 0.0, 1.0), sky_src=None, gain=2.4):
    """Emission + absorption cumulus (no light sampling, no shadow rays): fast in CPU Cycles.
    Lighting faked: density sampled toward the sun -> shaded side; brightness tied to a sky texture copy."""
    m = bpy.data.materials.get("Cumulus_fake")
    if m: return m
    m = bpy.data.materials.new("Cumulus_fake"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    def mth(op, a, b=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = nt.nodes.new("ShaderNodeTexCoord"); obj = nt.nodes.new("ShaderNodeObjectInfo")
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"
    L.new(tc.outputs["Generated"], vm.inputs[0]); vm.inputs[1].default_value = (2, 2, 1); vm.inputs[2].default_value = (-1, -1, 0)
    def density(offset):
        if offset is None: v = vm.outputs[0]
        else:
            va = nt.nodes.new("ShaderNodeVectorMath"); va.operation = "ADD"; L.new(vm.outputs[0], va.inputs[0]); va.inputs[1].default_value = offset; v = va.outputs[0]
        sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(v, sp.inputs[0]); X, Y, Z = sp.outputs
        rxy = mth("SQRT", mth("ADD", mth("MULTIPLY", X, X), mth("MULTIPLY", Y, Y)))
        prof = mth("SUBTRACT", mth("SUBTRACT", 0.95, mth("MULTIPLY", rxy, 0.85)), mth("MULTIPLY", mth("POWER", mth("MAXIMUM", Z, 0.0), 1.4), 0.75))
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 2.6; no.inputs["Detail"].default_value = 4 if offset is None else 1.5; no.inputs["Roughness"].default_value = 0.6
        vo = nt.nodes.new("ShaderNodeVectorMath"); vo.operation = "ADD"; L.new(v, vo.inputs[0]); L.new(mth("MULTIPLY", obj.outputs["Random"], 100.0), vo.inputs[1])
        L.new(vo.outputs[0], no.inputs["Vector"])
        d = mth("ADD", prof, mth("MULTIPLY", mth("SUBTRACT", no.outputs["Fac"], 0.5), 1.3))
        base = mth("MULTIPLY", mth("SUBTRACT", Z, 0.02), 25.0, clamp=True)
        return mth("MULTIPLY", mth("MULTIPLY", d, 5.0, clamp=True), base)
    d0 = density(None)
    s = 0.22; d1 = density((sun_dir[0]*s, sun_dir[1]*s, sun_dir[2]*s*1.6))
    lit = mth("SUBTRACT", 1.0, mth("MULTIPLY", d1, 1.15, clamp=True))
    sp2 = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(vm.outputs[0], sp2.inputs[0])
    lit = mth("MINIMUM", mth("ADD", lit, mth("MULTIPLY", sp2.outputs[2], 0.35)), 1.0)       # tops brighter
    col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"; L.new(lit, col.inputs[0])
    col.inputs[6].default_value = (0.36, 0.40, 0.48, 1); col.inputs[7].default_value = (1.30, 1.26, 1.18, 1)
    if os.environ.get("CL_SKYNODE") != "1":
        em = float(os.environ.get("CL_EM", "0.9"))*gain/2.4
    else:
      sky = nt.nodes.new("ShaderNodeTexSky")
      if sky_src is not None:
        for a in ("sky_type", "sun_elevation", "sun_rotation", "altitude", "air_density", "aerosol_density"):
            try: setattr(sky, a, getattr(sky_src, a))
            except Exception: pass
      sky.sun_disc = False
      dirv = nt.nodes.new("ShaderNodeCombineXYZ"); dirv.inputs[0].default_value = 0.0; dirv.inputs[1].default_value = 0.6; dirv.inputs[2].default_value = 0.8
      L.new(dirv.outputs[0], sky.inputs["Vector"])
      bw = nt.nodes.new("ShaderNodeRGBToBW"); L.new(sky.outputs[0], bw.inputs[0])
      em = mth("MULTIPLY", bw.outputs[0], gain)
    vol_e = nt.nodes.new("ShaderNodeEmission"); L.new(col.outputs[2], vol_e.inputs[0])
    # Volume: Principled Volume with emission only (density -> absorption)
    pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0, 0, 0, 1)
    pv.inputs["Absorption Color"].default_value = (0, 0, 0, 1)
    dn = mth("MULTIPLY", d0, 0.03)
    L.new(dn, pv.inputs["Density"])
    # emission strength per metre must scale with density so the cloud core converges to the target colour
    L.new(col.outputs[2], pv.inputs["Emission Color"]); L.new(mth("MULTIPLY", em, dn), pv.inputs["Emission Strength"])
    L.new(pv.outputs[0], out.inputs["Volume"])
    return m
