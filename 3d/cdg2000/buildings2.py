import os
"""Detailed buildings for the CDG 2000 scene (v2): building types, window-grid facades, pitched roofs on houses,
parapets and rooftop plant on flat roofs. Data: IGN BD TOPO (Licence Ouverte 2.0)."""
import bpy, bmesh, json, math, os, random
from mathutils import Vector

K = math.cos(math.radians(48.996))
HOUSE, BLOCK, SHED, GLASS, PLAIN = 0, 1, 2, 3, 4

# ---------------------------------------------------------------- helpers
def poly_area(p):
    return 0.5*sum(p[i][0]*p[(i+1) % len(p)][1] - p[(i+1) % len(p)][0]*p[i][1] for i in range(len(p)))

def hull(pts):
    pts = sorted(set(map(tuple, pts)))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def obb(pts):
    """minimum-area oriented box: centre, axis angle, half-lengths (long, short)"""
    h = hull(pts); best = None
    for i in range(len(h)):
        a = math.atan2(h[(i+1) % len(h)][1]-h[i][1], h[(i+1) % len(h)][0]-h[i][0])
        c, s = math.cos(a), math.sin(a)
        us = [x*c + y*s for x, y in h]; vs = [-x*s + y*c for x, y in h]
        ar = (max(us)-min(us))*(max(vs)-min(vs))
        if best is None or ar < best[0]:
            best = (ar, a, (min(us)+max(us))/2, (min(vs)+max(vs))/2, (max(us)-min(us))/2, (max(vs)-min(vs))/2)
    ar, a, uc, vc, hu, hv = best
    c, s = math.cos(a), math.sin(a); cx, cy = uc*c - vc*s, uc*s + vc*c
    if hv > hu: a += math.pi/2; hu, hv = hv, hu
    return (cx, cy), a, hu, hv, ar

def pip(x, y, poly):
    ins = False; j = len(poly)-1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj-xi)*(y-yi)/(yj-yi+1e-12) + xi: ins = not ins
        j = i
    return ins

def classify(b, airport):
    nat, use, h, area = b["nature"], b.get("usage", ""), b["h"], abs(b["area"])
    if area < 25: return PLAIN
    if nat.startswith("Serre"): return PLAIN
    if airport and use.startswith("Commercial") and area > 3000 and h >= 9: return GLASS
    if nat.startswith("Industriel") or use in ("Industriel", "Agricole") or (area > 2500 and h < 14):
        return SHED
    if use == "Annexe" and h < 6: return PLAIN if area < 60 else SHED
    if use.startswith("R") and h <= 9.5 and area < 320: return HOUSE
    if h <= 7 and area < 200: return HOUSE
    return BLOCK

# ---------------------------------------------------------------- materials
def _n(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n

def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]

def _mix(nt, fac, a, b, blend="MIX"):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, tuple): sock.default_value = v
        else: nt.links.new(v, sock)
    return n.outputs[2]

def _fmix(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "FLOAT"
    for sock, v in ((n.inputs[0], fac), (n.inputs[2], a), (n.inputs[3], b)):
        if isinstance(v, (int, float)): sock.default_value = v
        else: nt.links.new(v, sock)
    return n.outputs[0]

def facade_material():
    """UV 'fac' = (metres along perimeter, metres above ground). Attribute 'binfo' r = type/4, g = random.
    Attribute 'wallcol' = wall paint colour."""
    m = bpy.data.materials.new("Building_facades"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes["Principled BSDF"]
    uvn = _n(nt, "ShaderNodeUVMap", uv_map="fac"); sep = _n(nt, "ShaderNodeSeparateXYZ"); L.new(uvn.outputs[0], sep.inputs[0])
    U, V = sep.outputs[0], sep.outputs[1]
    bi = _n(nt, "ShaderNodeAttribute", attribute_name="binfo", attribute_type="GEOMETRY")
    bs = _n(nt, "ShaderNodeSeparateColor"); L.new(bi.outputs["Color"], bs.inputs[0])
    T = _math(nt, "ROUND", _math(nt, "MULTIPLY", bs.outputs[0], 4.0)); RND = bs.outputs[1]
    def is_t(k): return _math(nt, "COMPARE", T, float(k)) if False else _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", T, float(k))), 0.5)
    tH, tB, tS, tG = is_t(HOUSE), is_t(BLOCK), is_t(SHED), is_t(GLASS)
    # per type grid: spacing x, floor height, window width frac, window height frac, sill frac
    def per(vals):
        o = vals[PLAIN]
        o = _fmix(nt, tH, o, vals[HOUSE]); o = _fmix(nt, tB, o, vals[BLOCK]); o = _fmix(nt, tS, o, vals[SHED]); o = _fmix(nt, tG, o, vals[GLASS])
        return o
    SX = per({HOUSE: 3.6, BLOCK: 3.0, SHED: 6.0, GLASS: 1.6, PLAIN: 100.0})
    SY = per({HOUSE: 2.8, BLOCK: 2.95, SHED: 100.0, GLASS: 4.2, PLAIN: 100.0})
    WX = per({HOUSE: 0.36, BLOCK: 0.55, SHED: 0.75, GLASS: 0.93, PLAIN: 0.0})
    WY = per({HOUSE: 0.47, BLOCK: 0.50, SHED: 0.0, GLASS: 0.68, PLAIN: 0.0})
    SL = per({HOUSE: 0.30, BLOCK: 0.30, SHED: 0.0, GLASS: 0.22, PLAIN: 0.0})
    # random per building: slightly different spacing
    SX = _math(nt, "MULTIPLY", SX, _math(nt, "ADD", 0.9, _math(nt, "MULTIPLY", RND, 0.2)))
    fu = _math(nt, "FRACT", _math(nt, "DIVIDE", U, SX)); fv = _math(nt, "FRACT", _math(nt, "DIVIDE", V, SY))
    half = _math(nt, "MULTIPLY", WX, 0.5)
    inx = _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", fu, 0.5)), half)
    iny = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", fv, SL), _math(nt, "LESS_THAN", fv, _math(nt, "ADD", SL, WY)))
    win = _math(nt, "MULTIPLY", inx, iny)
    # sheds: ribbon window band 4.6-5.6 m, plus a roller door every ~40 m at the bottom
    rib = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", V, 4.6), _math(nt, "LESS_THAN", V, 5.5)), inx)
    win = _math(nt, "MAXIMUM", win, _math(nt, "MULTIPLY", rib, tS))
    door = _math(nt, "MULTIPLY", tS, _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", V, 4.2),
                 _math(nt, "LESS_THAN", _math(nt, "FRACT", _math(nt, "DIVIDE", _math(nt, "ADD", U, _math(nt, "MULTIPLY", RND, 40.0)), 42.0)), 0.11)))
    # ground floor shopfronts / entrance glazing for blocks: taller windows below 3 m
    gf = _math(nt, "MULTIPLY", tB, _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", V, 2.6), _math(nt, "GREATER_THAN", V, 0.4)))
    win = _math(nt, "MAXIMUM", win, _math(nt, "MULTIPLY", gf, _math(nt, "MULTIPLY", inx, _math(nt, "GREATER_THAN", RND, 0.5))))
    # walls: paint colour with grime streaks + fine noise; sheds: vertical corrugation shading
    wc = _n(nt, "ShaderNodeAttribute", attribute_name="wallcol", attribute_type="GEOMETRY")
    tc = _n(nt, "ShaderNodeTexCoord")
    ns = _n(nt, "ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.35; ns.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], ns.inputs["Vector"])
    grime_v = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _math(nt, "MINIMUM", _math(nt, "DIVIDE", V, 6.0), 1.0)), 0.12)
    nv = _n(nt, "ShaderNodeMapRange"); nv.inputs["To Min"].default_value = 0.82; nv.inputs["To Max"].default_value = 1.1
    L.new(ns.outputs["Fac"], nv.inputs["Value"])
    shade = _math(nt, "SUBTRACT", nv.outputs[0], grime_v)
    corr = _math(nt, "ADD", 0.9, _math(nt, "MULTIPLY", _math(nt, "SINE", _math(nt, "MULTIPLY", U, 2*math.pi/0.32)), 0.08))
    shade = _math(nt, "MULTIPLY", shade, _fmix(nt, tS, 1.0, corr))
    # floor slab lines on blocks / spandrels on glass
    slab = _math(nt, "LESS_THAN", fv, 0.06)
    shade = _math(nt, "MULTIPLY", shade, _fmix(nt, _math(nt, "MULTIPLY", slab, _math(nt, "MAXIMUM", tB, tG)), 1.0, 0.82))
    wallc = _mix(nt, 1.0, wc.outputs["Color"], (1, 1, 1, 1), "MULTIPLY")
    cc = _n(nt, "ShaderNodeCombineColor")
    for i in range(3): L.new(shade, cc.inputs[i])
    wallc = _mix(nt, 1.0, wallc, cc.outputs[0], "MULTIPLY")
    # glass: per-window random tint (curtains, reflections), dark blue-grey
    cellx = _math(nt, "FLOOR", _math(nt, "DIVIDE", U, SX)); celly = _math(nt, "FLOOR", _math(nt, "DIVIDE", V, SY))
    cv = _n(nt, "ShaderNodeCombineXYZ"); L.new(cellx, cv.inputs[0]); L.new(celly, cv.inputs[1]); L.new(RND, cv.inputs[2])
    wn = _n(nt, "ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; L.new(cv.outputs[0], wn.inputs["Vector"])
    gl = _n(nt, "ShaderNodeValToRGB"); e = gl.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.010, 0.013, 0.018, 1); e[1].position = 1.0; e[1].color = (0.11, 0.10, 0.085, 1)
    el = gl.color_ramp.elements.new(0.7); el.color = (0.03, 0.04, 0.05, 1)
    L.new(wn.outputs["Value"], gl.inputs[0])
    glassc = _mix(nt, tG, gl.outputs[0], (0.025, 0.045, 0.06, 1))
    doorc = (0.30, 0.31, 0.31, 1)
    col = _mix(nt, win, wallc, glassc)
    col = _mix(nt, door, col, doorc)
    L.new(col, b.inputs["Base Color"])
    rough = _fmix(nt, win, _fmix(nt, tS, 0.85, 0.45), 0.06)
    L.new(rough, b.inputs["Roughness"])
    met = _fmix(nt, win, _fmix(nt, tS, 0.0, 0.35), 0.0); L.new(met, b.inputs["Metallic"])
    # recess the windows a bit (bump)
    bump = _n(nt, "ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.5; bump.inputs["Distance"].default_value = 0.08
    L.new(_math(nt, "SUBTRACT", 1.0, win), bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.4
    return m

def roof_flat_material(S, photo="cdg2000_z17"):
    m = bpy.data.materials.new("Building_roofs_flat_" + photo); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    img = _n(nt, "ShaderNodeTexImage"); img.image = bpy.data.images.load(os.path.join(S["od"], photo + ".jpg"), check_existing=True)
    img.interpolation = "Cubic"
    uvn = _n(nt, "ShaderNodeUVMap", uv_map="ortho"); L.new(uvn.outputs[0], img.inputs[0])
    hs = _n(nt, "ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.1; hs.inputs["Value"].default_value = 0.78
    L.new(img.outputs["Color"], hs.inputs["Color"])
    tc = _n(nt, "ShaderNodeTexCoord"); ns = _n(nt, "ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.8; ns.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], ns.inputs["Vector"])
    mr = _n(nt, "ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.8; mr.inputs["To Max"].default_value = 1.15; L.new(ns.outputs["Fac"], mr.inputs["Value"])
    cc = _n(nt, "ShaderNodeCombineColor")
    for i in range(3): L.new(mr.outputs[0], cc.inputs[i])
    L.new(_mix(nt, 1.0, hs.outputs[0], cc.outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m

def roof_tile_material(S, photo="cdg2000_z17"):
    """pitched roofs: photo colour pushed toward tile/slate, with tile rows (UV 'fac': u along ridge, v up the slope)"""
    m = bpy.data.materials.new("Building_roofs_tiles_" + photo); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    img = _n(nt, "ShaderNodeTexImage"); img.image = bpy.data.images.load(os.path.join(S["od"], photo + ".jpg"), check_existing=True)
    uvn = _n(nt, "ShaderNodeUVMap", uv_map="ortho"); L.new(uvn.outputs[0], img.inputs[0])
    bi = _n(nt, "ShaderNodeAttribute", attribute_name="binfo", attribute_type="GEOMETRY")
    bs = _n(nt, "ShaderNodeSeparateColor"); L.new(bi.outputs["Color"], bs.inputs[0])
    tile = _mix(nt, _math(nt, "GREATER_THAN", bs.outputs[1], 0.62), (0.30, 0.11, 0.06, 1), (0.08, 0.085, 0.095, 1))
    base = _mix(nt, 0.55, img.outputs["Color"], tile)
    uvf = _n(nt, "ShaderNodeUVMap", uv_map="fac"); sp = _n(nt, "ShaderNodeSeparateXYZ"); L.new(uvf.outputs[0], sp.inputs[0])
    rows = _math(nt, "FRACT", _math(nt, "DIVIDE", sp.outputs[1], 0.33))
    rowsh = _math(nt, "ADD", 0.78, _math(nt, "MULTIPLY", rows, 0.3))
    tc = _n(nt, "ShaderNodeTexCoord"); ns = _n(nt, "ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.5; ns.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], ns.inputs["Vector"])
    mr = _n(nt, "ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.8; mr.inputs["To Max"].default_value = 1.15; L.new(ns.outputs["Fac"], mr.inputs["Value"])
    sh = _math(nt, "MULTIPLY", rowsh, mr.outputs[0])
    cc = _n(nt, "ShaderNodeCombineColor")
    for i in range(3): L.new(sh, cc.inputs[i])
    L.new(_mix(nt, 1.0, base, cc.outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    bump = _n(nt, "ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.03
    L.new(rows, bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.7
    return m

# ---------------------------------------------------------------- geometry
WALLS = {HOUSE: [(0.78, 0.72, 0.60), (0.80, 0.77, 0.70), (0.72, 0.64, 0.52), (0.84, 0.82, 0.78), (0.66, 0.58, 0.48)],
         BLOCK: [(0.62, 0.60, 0.56), (0.72, 0.70, 0.66), (0.55, 0.53, 0.50), (0.70, 0.64, 0.55), (0.80, 0.79, 0.76)],
         SHED:  [(0.62, 0.64, 0.66), (0.70, 0.71, 0.70), (0.45, 0.50, 0.56), (0.70, 0.66, 0.58), (0.52, 0.55, 0.52), (0.30, 0.38, 0.45)],
         GLASS: [(0.66, 0.66, 0.64), (0.58, 0.59, 0.60)],
         PLAIN: [(0.60, 0.58, 0.54), (0.50, 0.50, 0.48)]}

def make_buildings(S, coll, dem, world_to_lonlat, blist=None, photo="cdg2000_z17", name="Buildings2000", details=True):
    d = {"buildings": blist} if blist is not None else json.load(open(os.path.join(S["dd"], "city.json")))
    bb = json.load(open(os.path.join(S["od"], photo + ".json")))["bbox_3857"]; ox, oy = S["org"]
    ux0, ux1, uy0, uy1 = bb["minx"], bb["maxx"], bb["miny"], bb["maxy"]
    def uv_of(x, y):
        return ((x/K + ox - ux0)/(ux1 - ux0), (y/K + oy - uy0)/(uy1 - uy0))
    bm = bmesh.new()
    uvo = bm.loops.layers.uv.new("ortho"); uvf = bm.loops.layers.uv.new("fac")
    wcl = bm.loops.layers.float_color.new("wallcol"); bil = bm.loops.layers.float_color.new("binfo")
    rnd = random.Random(11); stats = {k: 0 for k in range(5)}; nboxes = 0
    def setl(f, wc, bi, facfn=None):
        for l in f.loops:
            x, y, z = l.vert.co
            l[uvo].uv = uv_of(x, y); l[wcl] = wc; l[bil] = bi
            if facfn: l[uvf].uv = facfn(l.vert)
    def walls(bot, top, wc, bi, zb):
        k = len(bot); acc = 0.0
        for i in range(k):
            a, bb = bot[i], bot[(i+1) % k]; ln = (bb.co - a.co).length
            f = bm.faces.new((a, bb, top[(i+1) % k], top[i])); f.material_index = 0
            u0 = acc
            for l in f.loops:
                v = l.vert; along = u0 if v in (a, top[i]) else u0 + ln
                l[uvo].uv = uv_of(v.co.x, v.co.y); l[wcl] = wc; l[bil] = bi; l[uvf].uv = (along, v.co.z - zb)
            acc += ln
    def box(cx, cy, z0, sx, sy, hz, ang, wc, bi):
        c, s = math.cos(ang), math.sin(ang)
        cs = [(-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)]
        bot = [bm.verts.new((cx + u*c - v*s, cy + u*s + v*c, z0)) for u, v in cs]
        top = [bm.verts.new((cx + u*c - v*s, cy + u*s + v*c, z0 + hz)) for u, v in cs]
        walls(bot, top, wc, bi, z0)
        f = bm.faces.new(top); f.material_index = 1; setl(f, wc, bi, lambda v: (0, 0))
    for b in d["buildings"]:
        if not b["keep"]: continue
        pts = [tuple(p) for p in b["pts"]]
        if pts[0] == pts[-1]: pts = pts[:-1]
        if len(pts) < 3: continue
        if poly_area(pts) < 0: pts = pts[::-1]
        cx0 = sum(p[0] for p in pts)/len(pts); cy0 = sum(p[1] for p in pts)/len(pts)
        airport = (-6500 < cx0 < 1500 and -3200 < cy0 < 4200)
        t = classify(b, airport)
        if airport and 26000 < abs(b["area"]) < 34000 and abs(cx0 + 5050) < 150 and abs(cy0 - 1746) < 150:   # Terminal 1: dedicated model in t1.py
            if not os.environ.get("T1_V1"): continue
            t = BLOCK
        if airport and not os.environ.get("T1_V1") and 2300 < abs(b["area"]) < 2800 and any(math.hypot(cx0 - sx, cy0 - sy) < 30 for sx, sy in ((-5214, 1904), (-4917, 1934), (-5238, 1609), (-5284, 1761), (-4838, 1639))):
            continue   # T1 satellites: dedicated model in t1.py
        if airport and not os.environ.get("T1_V1") and 1300 < abs(b["area"]) < 1700 and math.hypot(cx0 + 4825, cy0 - 1626) < 25:
            continue   # post-2000 block on satellite 7 site
        stats[t] += 1
        zs = [dem.at(*world_to_lonlat(S, x, y)) for x, y in pts[::max(1, len(pts)//(6 if details else 3))]]
        zb = min(zs) - 0.8; h = max(2.5, b["h"]); zg = max(zs); zt = zg + h
        r = rnd.random(); pal = WALLS[t]; wc = (*pal[int(r*len(pal)) % len(pal)], 1)
        j = rnd.uniform(0.92, 1.06); wc = (wc[0]*j, wc[1]*j, wc[2]*j, 1)
        bi = (t/4.0, rnd.random(), 0, 1)
        (ocx, ocy), ang, hu, hv, oar = obb(pts)
        if oar < 1.0: continue
        pitched = (t == HOUSE and hv < 9.0 and abs(poly_area(pts))/oar > 0.72)
        try:
            bot = [bm.verts.new((x, y, zb)) for x, y in pts]
            if pitched:
                ze = zt - 0.0
                top = [bm.verts.new((x, y, ze)) for x, y in pts]
                walls(bot, top, wc, bi, zg)
                f = bm.faces.new(top); f.material_index = 1; setl(f, wc, bi, lambda v: (0, 0))
                # gable or hip roof over the oriented box (+0.35 m overhang)
                o = 0.35; c, s = math.cos(ang), math.sin(ang)
                pitch = math.radians(rnd.uniform(30, 42)); hr = (hv + o)*math.tan(pitch)
                hip = rnd.random() < 0.55
                def RV(u, v, z): return bm.verts.new((ocx + u*c - v*s, ocy + u*s + v*c, z))
                eu, ev = hu + o, hv + o; rz = ze + hr - 0.1; ru = max(0.0, eu - (ev if hip else 0.0))
                e0, e1, e2, e3 = RV(-eu, -ev, ze - 0.1), RV(eu, -ev, ze - 0.1), RV(eu, ev, ze - 0.1), RV(-eu, ev, ze - 0.1)
                r0, r1 = RV(-ru, 0, rz), RV(ru, 0, rz)
                slope_len = math.hypot(ev, hr)
                def fac_roof(v):
                    lu = (v.co.x-ocx)*c + (v.co.y-ocy)*s; lv = -(v.co.x-ocx)*s + (v.co.y-ocy)*c
                    return (lu, (1 - abs(lv)/ev)*slope_len if ev > 0 else 0)
                for quad in ((e0, e1, r1, r0), (e2, e3, r0, r1)):
                    f = bm.faces.new(quad); f.material_index = 2; setl(f, wc, bi, fac_roof)
                for tri in ((e1, e2, r1), (e3, e0, r0)):
                    f = bm.faces.new(tri); f.material_index = 2 if hip else 0
                    setl(f, wc, bi, (fac_roof if hip else (lambda v: ((v.co - e0.co).length, v.co.z - zg))))
                stats.setdefault("pitched", 0); stats["pitched"] += 1
            else:
                top = [bm.verts.new((x, y, zt)) for x, y in pts]
                walls(bot, top, wc, bi, zg)
                f = bm.faces.new(top); f.material_index = 1; setl(f, wc, bi, lambda v: (0, 0))
                area = abs(poly_area(pts))
                if details and t in (BLOCK, GLASS, SHED) and area > 60 and hv > 3.0:
                    # parapet: inset ring, inner roof dropped by 0.6 m
                    res = bmesh.ops.inset_region(bm, faces=[f], thickness=min(0.45, hv*0.15), depth=0.0, use_even_offset=True)
                    for v in f.verts: v.co.z -= 0.6
                    for nf in res["faces"]:
                        nf.material_index = 0
                        for l in nf.loops: l[uvf].uv = (0, 0)
                    # rooftop plant boxes
                    nb = 0 if area < 250 else min(14, int(area/350) + rnd.randint(0, 2))
                    tries = 0
                    while nb > 0 and tries < nb*6:
                        tries += 1
                        u = rnd.uniform(-hu*0.8, hu*0.8); v = rnd.uniform(-hv*0.8, hv*0.8)
                        c, s = math.cos(ang), math.sin(ang); px, py = ocx + u*c - v*s, ocy + u*s + v*c
                        if not pip(px, py, pts): continue
                        sx, sy = rnd.uniform(0.8, 2.8), rnd.uniform(0.8, 2.0)
                        box(px, py, zt - 0.6, sx, sy, rnd.uniform(0.9, 2.4), ang, (0.62, 0.63, 0.62, 1), (SHED/4.0, rnd.random(), 0, 1))
                        nb -= 1; nboxes += 1
            if airport and b["nature"].startswith("Tour") and b["h"] > 55:
                rr = max(4.0, math.sqrt(abs(poly_area(pts))/math.pi)*1.9)
                box(cx0, cy0, zt - 6.5, rr, rr, 6.5, ang, (0.7, 0.7, 0.7, 1), (GLASS/4.0, 0.5, 0, 1))
                box(cx0, cy0, zt, rr*1.08, rr*1.08, 0.8, ang, (0.75, 0.75, 0.74, 1), (PLAIN/4.0, 0.5, 0, 1))
        except ValueError:
            continue
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    fm = bpy.data.materials.get("Building_facades") or facade_material()
    me.materials.append(fm); me.materials.append(roof_flat_material(S, photo)); me.materials.append(roof_tile_material(S, photo))
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    print("buildings v2", stats, "roof boxes", nboxes, "faces", len(me.polygons)); return ob
