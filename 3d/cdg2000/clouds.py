"""Fair-weather cumulus for 25 July 2000 ~14:42 UTC: BEA METAR 2/8 Cu, base 1,800 ft (~540 m).
Procedural volumes (cube domains, noise-shaped density, flat base). Objects are named Cloud_* so the
haze depth pass can hide them."""
import bpy, math, random

def cloud_material():
    m = bpy.data.materials.get("Cumulus_volume")
    if m: return m
    m = bpy.data.materials.new("Cumulus_volume"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (1, 1, 1, 1)
    pv.inputs["Anisotropy"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")          # Generated: 0..1 inside the domain box
    obj = nt.nodes.new("ShaderNodeObjectInfo")
    def mth(op, a, b=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    # centred coords: x,y in [-1,1], z in [0,1]
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"
    L.new(tc.outputs["Generated"], vm.inputs[0]); vm.inputs[1].default_value = (2, 2, 1); vm.inputs[2].default_value = (-1, -1, 0)
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(vm.outputs[0], sp.inputs[0])
    X, Y, Z = sp.outputs
    # dome profile: radius shrinks with height (cauliflower top), flat base
    rxy = mth("SQRT", mth("ADD", mth("MULTIPLY", X, X), mth("MULTIPLY", Y, Y)))
    prof = mth("SUBTRACT", mth("SUBTRACT", 1.0, rxy), mth("MULTIPLY", mth("POWER", Z, 1.6), 0.85))
    # noise displacement (billows), seeded per object
    no = nt.nodes.new("ShaderNodeTexNoise"); no.noise_dimensions = "4D"
    no.inputs["Scale"].default_value = 2.2; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = 0.55
    L.new(vm.outputs[0], no.inputs["Vector"]); L.new(mth("MULTIPLY", obj.outputs["Random"], 100.0), no.inputs["W"])
    d = mth("ADD", prof, mth("MULTIPLY", mth("SUBTRACT", no.outputs["Fac"], 0.5), 1.1))
    base = mth("MINIMUM", mth("MULTIPLY", Z, 12.0), 1.0)                 # crisp flat base
    dens = mth("MULTIPLY", mth("MULTIPLY", mth("SMOOTH_MIN", d, 0.25, 0.1) if False else mth("MAXIMUM", d, 0.0), base), 0.9)
    dens = mth("MULTIPLY", mth("MINIMUM", mth("MULTIPLY", dens, 6.0), 1.0), 0.045)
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
