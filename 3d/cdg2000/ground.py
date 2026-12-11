"""Close-range ground for the CDG 2000 scene. The 2000 orthophoto only decides WHERE each surface is
(sharp thresholds on its colour); the surfaces themselves are procedural: grass, concrete slabs, asphalt, bare soil.
This removes the blurry 'photo mush' next to runways and taxiways."""
import bpy, math

def airfield_material(name, img_path, rwy_angle=3.0613, image=None, mask_path=None, zones=None, asphalt_v2=False):
    """image: reuse a loaded photo datablock; mask_path: other class mask; zones: [(wx, wy, r_in, r_out)] world circles
    where the photo classes are ignored (grass only, clean procedural taxiways are drawn on top); asphalt_v2: neutral grey."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes["Principled BSDF"]
    img = nt.nodes.new("ShaderNodeTexImage"); img.image = image or bpy.data.images.load(img_path, check_existing=True)
    img.interpolation = "Cubic"; img.extension = "EXTEND"
    def mth(op, a, bb=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def step(v, lo, hi):   # smooth but narrow threshold -> crisp curved edges
        r = nt.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi; L.new(v, r.inputs["Value"]); return r.outputs[0]
    def mix(fac, a, bb, blend="MIX"):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
        for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], bb)):
            if isinstance(v, (int, float, tuple)): sock.default_value = v
            else: L.new(v, sock)
        return n.outputs[2]
    def fmix(fac, a, bb):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "FLOAT"
        for sock, v in ((n.inputs[0], fac), (n.inputs[2], a), (n.inputs[3], bb)):
            if isinstance(v, (int, float)): sock.default_value = v
            else: L.new(v, sock)
        return n.outputs[0]
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    def noise(scale, detail=6, rough=0.5, vec=None, dim="3D"):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough; L.new(vec or co, n.inputs["Vector"]); return n.outputs["Fac"], n.outputs["Color"]
    def rng(v, lo, hi):
        r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = lo; r.inputs["To Max"].default_value = hi
        L.new(v, r.inputs["Value"]); return r.outputs[0]
    hsv = nt.nodes.new("ShaderNodeSeparateColor"); hsv.mode = "HSV"; L.new(img.outputs["Color"], hsv.inputs[0])
    H, Sat, Val = hsv.outputs
    import os
    mp = mask_path or img_path.replace(".jpg", "_mask.png")
    mk = nt.nodes.new("ShaderNodeTexImage"); mk.image = bpy.data.images.load(mp, check_existing=True)
    mk.image.colorspace_settings.name = "Non-Color"; mk.image.alpha_mode = "CHANNEL_PACKED"; mk.interpolation = "Cubic"; mk.extension = "EXTEND"
    L.new(img.inputs[0].links[0].from_socket if img.inputs[0].is_linked else nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], mk.inputs[0])
    ms = nt.nodes.new("ShaderNodeSeparateColor"); L.new(mk.outputs["Color"], ms.inputs[0])
    paved = step(ms.outputs[0], 0.42, 0.58)
    zf = 1.0     # 0 inside the clean zones, 1 outside
    for (zx, zy, r0, r1) in (zones or []):
        cxy = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(co, cxy.inputs[0])
        dd = mth("SQRT", mth("ADD", mth("POWER", mth("SUBTRACT", cxy.outputs[0], zx), 2.0), mth("POWER", mth("SUBTRACT", cxy.outputs[1], zy), 2.0)))
        zf = step(dd, r0, r1) if zf == 1.0 else mth("MULTIPLY", zf, step(dd, r0, r1))
    if zf != 1.0: paved = mth("MULTIPLY", paved, zf)
    concrete = mth("MULTIPLY", paved, step(ms.outputs[1], 0.42, 0.58))
    asphalt = mth("MULTIPLY", paved, mth("SUBTRACT", 1.0, step(ms.outputs[1], 0.42, 0.58)))
    soil = mth("MULTIPLY", mth("SUBTRACT", 1.0, paved), step(ms.outputs[2], 0.42, 0.58))
    if zf != 1.0: soil = mth("MULTIPLY", soil, zf)
    grass = mth("MAXIMUM", mth("SUBTRACT", mth("SUBTRACT", 1.0, paved), soil), 0.0)
    # rotated coords along the runway system for slabs
    rot = nt.nodes.new("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"; rot.inputs["Angle"].default_value = rwy_angle
    L.new(co, rot.inputs["Vector"]); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(rot.outputs[0], sp.inputs[0])
    seam = mth("MAXIMUM", step(mth("ABSOLUTE", mth("SUBTRACT", mth("FRACT", mth("DIVIDE", sp.outputs[0], 7.5)), 0.5)), 0.493, 0.497),
                          step(mth("ABSOLUTE", mth("SUBTRACT", mth("FRACT", mth("DIVIDE", sp.outputs[1], 7.5)), 0.5)), 0.493, 0.497))
    # per-slab tint
    cell = nt.nodes.new("ShaderNodeCombineXYZ")
    L.new(mth("FLOOR", mth("DIVIDE", sp.outputs[0], 7.5)), cell.inputs[0]); L.new(mth("FLOOR", mth("DIVIDE", sp.outputs[1], 7.5)), cell.inputs[1])
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; L.new(cell.outputs[0], wn.inputs["Vector"])
    slab = rng(wn.outputs["Value"], 0.92, 1.06)
    g1, _ = noise(6.0, 3); g2, _ = noise(0.08, 5); g3, _ = noise(0.9, 6)
    conc_v = mth("MULTIPLY", mth("MULTIPLY", slab, rng(g1, 0.94, 1.05)), mth("MULTIPLY", rng(g2, 0.85, 1.08), rng(g3, 0.93, 1.04)))
    conc_v = mth("MULTIPLY", conc_v, mth("SUBTRACT", 1.0, mth("MULTIPLY", seam, 0.45)))
    # take the photo's local brightness so rubber/stains/markings survive, but de-blurred by the slab texture
    pv = mth("ADD", 0.6, mth("MULTIPLY", Val, 0.7))
    conc = nt.nodes.new("ShaderNodeCombineColor")
    cv = mth("MULTIPLY", mth("MULTIPLY", conc_v, pv), 0.40)
    L.new(mth("MULTIPLY", cv, 1.0), conc.inputs[0]); L.new(mth("MULTIPLY", cv, 0.985), conc.inputs[1]); L.new(mth("MULTIPLY", cv, 0.95), conc.inputs[2])
    a1, _ = noise(14.0, 2); a2, _ = noise(0.15, 5)
    if asphalt_v2:   # weathered airfield asphalt: light neutral grey, fine aggregate, little photo influence
        a3, _ = noise(60.0, 2)
        asph_v = mth("MULTIPLY", mth("MULTIPLY", rng(a1, 0.92, 1.06), rng(a2, 0.88, 1.08)), mth("MULTIPLY", rng(a3, 0.9, 1.08), mth("ADD", 0.16, mth("MULTIPLY", Val, 0.06))))
    else:
        asph_v = mth("MULTIPLY", mth("MULTIPLY", rng(a1, 0.85, 1.12), rng(a2, 0.8, 1.15)), mth("ADD", 0.15, mth("MULTIPLY", Val, 0.30)))
    asph = nt.nodes.new("ShaderNodeCombineColor")
    for i, f in enumerate((1.0, 1.0, 1.02)): L.new(mth("MULTIPLY", asph_v, f), asph.inputs[i])
    # grass: palette from fine noise (fresh green, dry straw, dark clumps) tinted by the photo's colour
    n1, _ = noise(0.35, 8, 0.6); n2, _ = noise(3.0, 4); n3, _ = noise(18.0, 2)
    pal = nt.nodes.new("ShaderNodeValToRGB"); e = pal.color_ramp.elements
    e[0].position = 0.25; e[0].color = (0.055, 0.075, 0.020, 1); e[1].position = 0.75; e[1].color = (0.20, 0.17, 0.075, 1)
    el = pal.color_ramp.elements.new(0.5); el.color = (0.095, 0.115, 0.035, 1)
    L.new(mth("ADD", mth("MULTIPLY", n1, 0.7), mth("MULTIPLY", n2, 0.3)), pal.inputs[0])
    photo_tint = mix(1.0, img.outputs["Color"], (0.9, 0.9, 0.9, 1), "MULTIPLY")
    grassc = mix(0.35 if zf == 1.0 else mth("MULTIPLY", zf, 0.35), pal.outputs[0], photo_tint, "MIX")
    grassc = mix(1.0, grassc, rng(n3, 0.75, 1.15), "MULTIPLY") if False else grassc
    gv = nt.nodes.new("ShaderNodeCombineColor"); gr = rng(n3, 0.78, 1.12)
    for i in range(3): L.new(gr, gv.inputs[i])
    grassc = mix(1.0, grassc, gv.outputs[0], "MULTIPLY")
    s1, _ = noise(1.2, 6)
    soilc = mix(s1, (0.20, 0.15, 0.09, 1), (0.30, 0.24, 0.16, 1))
    soilc = mix(0.4, soilc, img.outputs["Color"])
    col = mix(soil, grassc, soilc)
    col = mix(asphalt, col, asph.outputs[0])
    col = mix(concrete, col, conc.outputs[0])
    # outside the airfield: graded photo with mottling (fields, towns)
    pw = mix(1.0, img.outputs["Color"], (1.02, 0.97, 0.86, 1), "MULTIPLY")
    phs = nt.nodes.new("ShaderNodeHueSaturation"); phs.inputs["Saturation"].default_value = 1.15; phs.inputs["Value"].default_value = 0.82
    L.new(pw, phs.inputs["Color"])
    mo = nt.nodes.new("ShaderNodeCombineColor"); mr_ = rng(n1, 0.85, 1.12)
    for i in range(3): L.new(mr_, mo.inputs[i])
    photo_c = mix(1.0, phs.outputs[0], mo.outputs[0], "MULTIPLY")
    # field structure: per-field (Voronoi cell ~350 m) direction, tramlines every 24 m, faint drill rows
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 1/350.0; L.new(co, vor.inputs["Vector"])
    vr = nt.nodes.new("ShaderNodeSeparateColor"); L.new(vor.outputs["Color"], vr.inputs[0])
    frot = nt.nodes.new("ShaderNodeVectorRotate"); frot.rotation_type = "Z_AXIS"; L.new(co, frot.inputs["Vector"])
    L.new(mth("MULTIPLY", vr.outputs[0], 3.1416), frot.inputs["Angle"])
    fs = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(frot.outputs[0], fs.inputs[0])
    tl = mth("FRACT", mth("DIVIDE", fs.outputs[0], 24.0))
    tram = mth("MAXIMUM", step(mth("SUBTRACT", 0.035, mth("ABSOLUTE", mth("SUBTRACT", tl, 0.46))), 0.0, 0.012),
                          step(mth("SUBTRACT", 0.035, mth("ABSOLUTE", mth("SUBTRACT", tl, 0.54))), 0.0, 0.012))
    rows = mth("MULTIPLY", mth("ADD", mth("SINE", mth("MULTIPLY", fs.outputs[0], 8.38)), 1.0), 0.5)
    fieldf = mth("MULTIPLY", mth("SUBTRACT", 1.0, paved), mth("GREATER_THAN", vr.outputs[1], 0.18))
    shade = mth("SUBTRACT", 1.0, mth("MULTIPLY", fieldf, mth("ADD", mth("MULTIPLY", tram, 0.22), mth("MULTIPLY", rows, 0.07))))
    fsc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3): L.new(shade, fsc.inputs[i])
    photo_c = mix(1.0, photo_c, fsc.outputs[0], "MULTIPLY")
    col = mix(mk.outputs["Alpha"], photo_c, col)
    L.new(col, b.inputs["Base Color"])
    rough = fmix(paved, 0.95, fmix(concrete, 0.72, 0.6)); L.new(rough, b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.04; bump.inputs["Strength"].default_value = 0.6
    hgt = fmix(paved, mth("ADD", n3, mth("MULTIPLY", n2, 0.5)), mth("MULTIPLY", mth("SUBTRACT", 1.0, seam), 0.3))
    L.new(hgt, bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.2
    return m
