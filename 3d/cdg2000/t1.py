"""CDG Terminal 1 (Paul Andreu, 1974) as a dedicated model: raw-concrete drum with horizontal floor bands and
vertical fins, rooftop car park with lamp posts, open central courtyard crossed by inclined glass tubes
(escalator tubes), white pyramid roof lights on the satellites. Dimensions from IGN BD TOPO footprint
(diameter ~200 m, h 36.9 m); details approximate (labelled reconstruction)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

CX, CY, R_OUT, R_IN, H = -5050.0, 1746.0, 99.0, 28.0, 36.9
SATS = [(-5214, 1904), (-4917, 1934), (-5238, 1609), (-5284, 1761), (-4838, 1639)]

def _m(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]

def concrete_drum_material():
    m = bpy.data.materials.new("T1_concrete"); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    X, Y, Z = sp.outputs
    ang = _m(nt, "ARCTAN2", Y, X)
    arc = _m(nt, "MULTIPLY", ang, R_OUT)                 # metres around the drum
    fz = _m(nt, "FRACT", _m(nt, "DIVIDE", Z, 3.55))     # floor phase
    slot = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", fz, 0.56), _m(nt, "LESS_THAN", fz, 0.86))
    fin = _m(nt, "LESS_THAN", _m(nt, "FRACT", _m(nt, "DIVIDE", arc, 4.1)), 0.16)
    upper = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", Z, 7.5), _m(nt, "LESS_THAN", Z, H - 4.5))
    win = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", slot, _m(nt, "SUBTRACT", 1.0, fin)), upper)
    ground = _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", Z, 6.5), _m(nt, "GREATER_THAN", Z, 0.6))
    glaze = _m(nt, "MAXIMUM", win, _m(nt, "MULTIPLY", ground, _m(nt, "SUBTRACT", 1.0, fin)))
    # concrete: board-marked, weathered streaks below each slab
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 0.35; no.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], no.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeTexNoise"); st.inputs["Scale"].default_value = 1.5; st.inputs["Detail"].default_value = 3
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.08); L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs[0], st.inputs["Vector"])
    v = _m(nt, "ADD", _m(nt, "MULTIPLY", no.outputs["Fac"], 0.10), _m(nt, "MULTIPLY", st.outputs["Fac"], 0.08))
    v = _m(nt, "SUBTRACT", _m(nt, "ADD", v, 0.36), _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", fz, 0.18), 0.05))
    cc = nt.nodes.new("ShaderNodeCombineColor")
    L.new(_m(nt, "MULTIPLY", v, 1.02), cc.inputs[0]); L.new(_m(nt, "MULTIPLY", v, 1.0), cc.inputs[1]); L.new(_m(nt, "MULTIPLY", v, 0.95), cc.inputs[2])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(glaze, mx.inputs[0]); L.new(cc.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.03, 0.04, 0.05, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    rg = _m(nt, "ADD", 0.88, _m(nt, "MULTIPLY", glaze, -0.8)); L.new(rg, b.inputs["Roughness"])
    # depth: slots recessed via bump
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.3
    L.new(_m(nt, "SUBTRACT", 1.0, glaze), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    return m

def roof_material():
    m = bpy.data.materials.new("T1_roofpark"); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    X, Y, _ = sp.outputs
    r = _m(nt, "SQRT", _m(nt, "ADD", _m(nt, "MULTIPLY", X, X), _m(nt, "MULTIPLY", Y, Y)))
    arc = _m(nt, "MULTIPLY", _m(nt, "ARCTAN2", Y, X), r)
    # parking bays: radial lines every 2.5 m within two rings, lane between
    ring = _m(nt, "FRACT", _m(nt, "DIVIDE", _m(nt, "SUBTRACT", r, R_IN), 17.5))
    bay = _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", ring, 0.5)), 0.28), _m(nt, "LESS_THAN", _m(nt, "FRACT", _m(nt, "DIVIDE", arc, 2.5)), 0.05))
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 0.2; L.new(tc.outputs["Object"], no.inputs["Vector"])
    g = _m(nt, "ADD", 0.16, _m(nt, "MULTIPLY", no.outputs["Fac"], 0.08))
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3): L.new(g, cc.inputs[i])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(bay, mx.inputs[0]); L.new(cc.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.7, 0.7, 0.68, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    return m

def glass_material():
    m = bpy.data.materials.new("T1_tubes"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.55, 0.62, 0.66, 1); b.inputs["Roughness"].default_value = 0.08
    b.inputs["Metallic"].default_value = 0.6
    return m

def plain(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m

def ring_mesh(bm, r0, r1, z0, z1, n, mi_side_out, mi_top, mi_side_in=None):
    ob_, ot_, ib_, it_ = [], [], [], []
    for i in range(n):
        a = 2*math.pi*i/n; c, s = math.cos(a), math.sin(a)
        ob_.append(bm.verts.new((r1*c, r1*s, z0))); ot_.append(bm.verts.new((r1*c, r1*s, z1)))
        ib_.append(bm.verts.new((r0*c, r0*s, z0))); it_.append(bm.verts.new((r0*c, r0*s, z1)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob_[i], ob_[j], ot_[j], ot_[i])).material_index = mi_side_out
        bm.faces.new((it_[i], it_[j], ib_[j], ib_[i])).material_index = mi_side_in if mi_side_in is not None else mi_side_out
        bm.faces.new((ot_[i], ot_[j], it_[j], it_[i])).material_index = mi_top
        bm.faces.new((ib_[i], ib_[j], ob_[j], ob_[i])).material_index = mi_top

def make_t1(S, coll, dem, world_to_lonlat, seed=74):
    rnd = random.Random(seed)
    z0 = dem.at(*world_to_lonlat(S, CX, CY)) - 3.0       # sits slightly into the terrain (lower apron level)
    bm = bmesh.new()
    # main drum (slightly set-back top storey + ground storey)
    ring_mesh(bm, R_IN, R_OUT, 0.0, H - 3.2, 192, 0, 1)
    ring_mesh(bm, R_IN + 1.5, R_OUT - 1.5, H - 3.2, H, 192, 0, 1)
    ring_mesh(bm, R_OUT - 1.2, R_OUT - 0.4, H, H + 1.1, 192, 2, 2)      # parapet
    ring_mesh(bm, R_IN + 0.4, R_IN + 1.2, H, H + 1.1, 96, 2, 2)
    # courtyard: inner glazed ring at the bottom + open void
    ring_mesh(bm, R_IN - 6.0, R_IN, 0.0, 9.0, 96, 3, 1)
    me = bpy.data.meshes.new("T1_drum"); bm.to_mesh(me); bm.free()
    for mm in (concrete_drum_material(), roof_material(), plain("T1_parapet", (0.42, 0.41, 0.39), 0.85), glass_material()): me.materials.append(mm)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("Terminal1", me); ob.location = (CX, CY, z0); coll.objects.link(ob)
    # inclined escalator tubes crossing the courtyard
    tg = glass_material(); tubes = bmesh.new()
    for k in range(6):
        a = math.radians(rnd.uniform(0, 180) + k*31); zA = 6 + 4.5*k; zB = zA + 6.5 + rnd.uniform(0, 3)
        p0 = Vector((math.cos(a)*(R_IN - 1), math.sin(a)*(R_IN - 1), zA)); p1 = Vector((-math.cos(a + 0.35)*(R_IN - 1), -math.sin(a + 0.35)*(R_IN - 1), zB))
        d = (p1 - p0); L = d.length; q = d.normalized().to_track_quat("Z", "Y")
        bmesh.ops.create_cone(tubes, cap_ends=True, segments=14, radius1=2.3, radius2=2.3, depth=L,
                              matrix=Matrix.Translation((p0 + p1)/2) @ q.to_matrix().to_4x4())
    tme = bpy.data.meshes.new("T1_tubes"); tubes.to_mesh(tme); tubes.free(); tme.materials.append(tg)
    for p in tme.polygons: p.use_smooth = True
    to = bpy.data.objects.new("T1_tubes", tme); to.location = ob.location; coll.objects.link(to)
    # rooftop car park lamp posts + parked cars as simple boxes
    lb = bmesh.new()
    for i in range(36):
        a = 2*math.pi*i/36; r = (R_IN + R_OUT)/2
        bmesh.ops.create_cube(lb, size=1.0, matrix=Matrix.Translation((r*math.cos(a), r*math.sin(a), H + 5)) @ Matrix.Diagonal((0.25, 0.25, 10.0, 1)))
    for i in range(420):
        a = rnd.uniform(0, 2*math.pi); r = rnd.choice((R_IN + 5.5, R_IN + 12.5, R_IN + 23.0, R_IN + 30.0, R_IN + 40.5, R_IN + 47.5, R_OUT - 7))
        if r > R_OUT - 5: continue
        m = Matrix.Translation((r*math.cos(a), r*math.sin(a), H + 0.75)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((4.3, 1.8, 1.4, 1))
        res = bmesh.ops.create_cube(lb, size=1.0, matrix=m)
    lme = bpy.data.meshes.new("T1_roofstuff"); lb.to_mesh(lme); lb.free()
    cm = bpy.data.materials.get("Car_paint") or plain("T1_cars", (0.4, 0.4, 0.42), 0.3, 0.4)
    lme.materials.append(cm)
    lo = bpy.data.objects.new("T1_roofstuff", lme); lo.location = ob.location; coll.objects.link(lo)
    # satellites: rounded-triangle two-storey concrete buildings, one corner pointing at the drum
    sb = bmesh.new()
    for sx, sy in SATS:
        zb = dem.at(*world_to_lonlat(S, sx, sy)) - 1.0; a0 = math.atan2(CY - sy, CX - sx)
        pts = []
        for k in range(3):
            ca = a0 + k*2.0944
            vx, vy = 21*math.cos(ca), 21*math.sin(ca)
            for j in range(9):
                t_ = ca - 1.0472 + j*2.0944/8
                pts.append((vx + 14*math.cos(t_), vy + 14*math.sin(t_)))
        bot = [sb.verts.new((sx + x, sy + y, zb)) for x, y in pts]; top = [sb.verts.new((sx + x, sy + y, zb + 10.2)) for x, y in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n; sb.faces.new((bot[i], bot[j], top[j], top[i])).material_index = 0
        sb.faces.new(top).material_index = 1; sb.faces.new(bot[::-1]).material_index = 1
    sme = bpy.data.meshes.new("T1_satellites"); sb.to_mesh(sme); sb.free()
    sme.materials.append(bpy.data.materials["T1_concrete"]); sme.materials.append(plain("T1_sat_roof", (0.3, 0.3, 0.29), 0.9))
    for p in sme.polygons: p.use_smooth = p.material_index == 0
    coll.objects.link(bpy.data.objects.new("T1_satellites", sme))
    # satellites: white pyramid roof lights
    pm = plain("T1_sat_pyramid", (0.82, 0.82, 0.8), 0.35); pb = bmesh.new()
    for sx, sy in SATS:
        zt = dem.at(*world_to_lonlat(S, sx, sy)) + 9.2
        base = [pb.verts.new((sx + 13*math.cos(a), sy + 13*math.sin(a), zt)) for a in (0.4, 0.4 + 2.094, 0.4 + 4.189)]
        top = pb.verts.new((sx, sy, zt + 7.0))
        for i in range(3): pb.faces.new((base[i], base[(i+1) % 3], top))
        pb.faces.new(base[::-1])
    pme = bpy.data.meshes.new("T1_sat_pyramids"); pb.to_mesh(pme); pb.free(); pme.materials.append(pm)
    coll.objects.link(bpy.data.objects.new("T1_sat_pyramids", pme))
    print("T1 built at z", round(z0, 1))
    return ob
