"""Apron life for the CDG 2000 scene: parked airliners at the terminal piers (A320 model, CC BY 4.0, see CREDITS),
jet-bridge stubs, ground vehicles, apron floodlight masts. Stands are found automatically: along terminal walls,
wherever the 2000 orthophoto shows pavement in front of the wall."""
import bpy, bmesh, json, math, os, random
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
K = math.cos(math.radians(48.996))
A320 = os.environ.get("A320_GLB", "/mnt/project-files/3d/modelle/airbus_a320-200_v2.glb")

def a320_asset():
    if "A320_asset" in bpy.data.collections: return bpy.data.collections["A320_asset"]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=A320)
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new("A320_asset")
    root = bpy.data.objects.new("A320_root", None); col.objects.link(root)
    from mathutils import Matrix
    S = 37.57/149.34
    root.matrix_world = Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Diagonal((S, S, S, 1)) @ Matrix.Translation((0.7, 119.4, 4.6))
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        if o.name == "Object_112": bpy.data.objects.remove(o); continue
        col.objects.link(o)
        if o.parent is None and o is not root:
            mw = o.matrix_world.copy(); o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted() @ Matrix.Identity(4)
            o.matrix_world = root.matrix_world @ mw
    # neutral white livery with grey belly is what the model ships with; make paint less glossy-plastic
    for o in col.objects:
        for s in getattr(o, "material_slots", []):
            m = s.material
            if m and m.use_nodes:
                b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b: b.inputs["Roughness"].default_value = max(0.3, b.inputs["Roughness"].default_value)
    return col

def _pip(x, y, poly):
    ins = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi)*(y - yi)/(yj - yi + 1e-12) + xi: ins = not ins
        j = i
    return ins

def mat(name, col, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = 3.0
    return m

def make_apron(S, coll, dem, world_to_lonlat, runway_flatten, max_ac=70, seed=4):
    rnd = random.Random(seed)
    img = np.asarray(Image.open(os.path.join(S["od"], "cdg2000_z17.jpg")).convert("RGB")).astype(np.float32)/255.0
    H, W, _ = img.shape; P = S["P"]
    mx = img.max(2); mn = img.min(2); sat = (mx - mn)/(mx + 1e-3)
    def paved(x, y):
        px = int(x/(P*K) + 16032.0); py = int(-y/(P*K) + 2485.0)
        if not (0 <= px < W and 0 <= py < H): return False
        return sat[py, px] < 0.16 and mx[py, px] > 0.40
    def zat(x, y): return dem.at(*world_to_lonlat(S, x, y))*(1 - runway_flatten(x, y))
    d = json.load(open(os.path.join(S["dd"], "city.json")))["buildings"]
    blds = []
    for b in d:
        if not b["keep"]: continue
        pts = [tuple(p) for p in b["pts"]]
        if pts[0] == pts[-1]: pts = pts[:-1]
        cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
        if not (-6500 < cx < 1500 and -3200 < cy < 4200): continue
        blds.append((pts, b))
    # spatial hash for "is inside a building"
    grid = {}
    for i, (pts, b) in enumerate(blds):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for gx in range(int(min(xs)//100), int(max(xs)//100) + 1):
            for gy in range(int(min(ys)//100), int(max(ys)//100) + 1): grid.setdefault((gx, gy), []).append(i)
    def in_bld(x, y):
        return any(_pip(x, y, blds[i][0]) for i in grid.get((int(x//100), int(y//100)), []))
    asset = a320_asset()
    m_bridge = mat("JetBridge", (0.55, 0.56, 0.57), 0.5, 0.3)
    m_glass = mat("JetBridge_glass", (0.05, 0.06, 0.07), 0.1)
    vcols = [mat("Veh_white", (0.75, 0.75, 0.73), 0.4), mat("Veh_yellow", (0.75, 0.55, 0.05), 0.45),
             mat("Veh_blue", (0.05, 0.12, 0.35), 0.45), mat("Veh_dark", (0.08, 0.08, 0.08), 0.5)]
    m_pole = mat("Mast_grey", (0.45, 0.46, 0.46), 0.4, 0.6); m_lamp = mat("Mast_lamp", (0.6, 0.6, 0.55), 0.3)
    bm = bmesh.new()
    def box(c, ux, sx, sy, z0, z1, mi):
        """oriented box: centre c (x,y), unit axis ux, half sizes sx (along ux) / sy, z range"""
        vx, vy = -ux[1], ux[0]
        cs = [(-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)]
        vb = [bm.verts.new((c[0] + a*ux[0] + b_*vx, c[1] + a*ux[1] + b_*vy, z0)) for a, b_ in cs]
        vt = [bm.verts.new((c[0] + a*ux[0] + b_*vx, c[1] + a*ux[1] + b_*vy, z1)) for a, b_ in cs]
        fs = [bm.faces.new(vb[::-1]), bm.faces.new(vt)] + [bm.faces.new((vb[i], vb[(i+1) % 4], vt[(i+1) % 4], vt[i])) for i in range(4)]
        for f in fs: f.material_index = mi
    stands = []; masts = []
    for pts, b in blds:
        area = abs(b["area"])
        if area < 1200 or b["h"] < 6: continue
        n = len(pts)
        ar = 0.5*sum(pts[i][0]*pts[(i+1) % n][1] - pts[(i+1) % n][0]*pts[i][1] for i in range(n))
        sgn = 1 if ar > 0 else -1
        # walk the whole perimeter in 46 m steps (curved / finely segmented walls included)
        segs = []
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i+1) % n]; L = math.hypot(x1 - x0, y1 - y0)
            if L > 0.5: segs.append((x0, y0, x1, y1, L))
        per = sum(sg[4] for sg in segs); k = int(per//46)
        acc = 0.0; si = 0; targets = [(j + 0.5)*per/max(1, k) for j in range(k)]
        mast_t = [(j + 0.5)*per/max(1, int(per//110)) for j in range(int(per//110))]
        def at(t):
            a_ = 0.0
            for (x0, y0, x1, y1, L) in segs:
                if a_ + L >= t:
                    f = (t - a_)/L; ux = ((x1 - x0)/L, (y1 - y0)/L)
                    return x0 + (x1 - x0)*f, y0 + (y1 - y0)*f, ux
                a_ += L
            x0, y0, x1, y1, L = segs[-1]; return x1, y1, ((x1 - x0)/L, (y1 - y0)/L)
        for t in targets:
            ex, ey, ux = at(t); nx, ny = ux[1]*sgn, -ux[0]*sgn
            cx, cy = ex + nx*(4 + 19), ey + ny*(4 + 19)
            chk = [(cx, cy), (cx + nx*18, cy + ny*18), (cx + ux[0]*16, cy + ux[1]*16), (cx - ux[0]*16, cy - ux[1]*16)]
            if not all(paved(*p) and not in_bld(*p) for p in chk): continue
            stands.append((cx, cy, math.atan2(-ny, -nx), ex, ey, nx, ny, ux))
        for t in mast_t:
            ex, ey, ux = at(t); nx, ny = ux[1]*sgn, -ux[0]*sgn
            mxp, myp = ex + nx*75, ey + ny*75
            if paved(mxp, myp) and not in_bld(mxp, myp): masts.append((mxp, myp))
    rnd.shuffle(stands)
    placed = []
    for st in stands:
        cx, cy, hd, ex, ey, nx, ny, ux = st
        if any((cx - p[0])**2 + (cy - p[1])**2 < 40**2 for p in placed): continue
        if len(placed) >= max_ac: break
        if rnd.random() < 0.18: continue                                 # some stands empty
        placed.append((cx, cy))
        z = zat(cx, cy)
        e = bpy.data.objects.new(f"AC_A320_{len(placed):02d}", None); e.instance_type = "COLLECTION"; e.instance_collection = asset
        e.location = (cx, cy, z); e.rotation_euler = (0, 0, hd); coll.objects.link(e)
        # jet bridge stub from the wall toward the forward left door
        if rnd.random() < 0.75:
            bx, by = ex + nx*7 - ux[0]*3, ey + ny*7 - ux[1]*3
            box((bx, by), (nx, ny), 6.5, 1.6, z + 3.4, z + 6.2, 0)
            box((ex + nx*13 - ux[0]*3, ey + ny*13 - ux[1]*3), (nx, ny), 0.5, 0.5, z, z + 3.4, 0)   # support leg
        # vehicles: tug at the nose, belt loader + baggage carts at the belly, fuel truck at the wing
        fx, fy = -nx, -ny        # aircraft forward
        def veh(off_f, off_s, sx, sy, h, mi):
            px = cx + fx*off_f + ux[0]*off_s; py = cy + fy*off_f + ux[1]*off_s
            box((px, py), (fx, fy), sx, sy, z, z + h, mi)
        if rnd.random() < 0.6: veh(-0.5 + 18, 0, 2.2, 1.2, 1.6, 2 + rnd.randint(0, 3))
        if rnd.random() < 0.7: veh(5, -4.5, 3.5, 1.1, 2.4, 2 + 1)
        if rnd.random() < 0.6:
            for c_ in range(rnd.randint(1, 3)): veh(2 - c_*3.6, -8.5, 1.5, 0.9, 1.5, 2 + 3)
        if rnd.random() < 0.4: veh(-4, 12, 4.5, 1.3, 2.9, 2 + 0)
    for (mxp, myp) in masts[:160]:
        z = zat(mxp, myp)
        box((mxp, myp), (1, 0), 0.35, 0.35, z, z + 24, 6)
        box((mxp, myp), (1, 0), 1.8, 0.6, z + 24, z + 25.6, 7)
    me = bpy.data.meshes.new("ApronProps"); bm.to_mesh(me); bm.free()
    for m_ in [m_bridge, m_glass] + vcols + [m_pole, m_lamp]: me.materials.append(m_)
    ob = bpy.data.objects.new("ApronProps", me); coll.objects.link(ob)
    print("apron: stands", len(stands), "aircraft", len(placed), "masts", min(160, len(masts)))
    return ob
