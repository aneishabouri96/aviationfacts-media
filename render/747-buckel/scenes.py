# 747-Buckel, 3D-Szenen (Reconstruction). Szenentabelle skript-v2.md: 10 = 3D-1 Querschnitt Vorderrumpf, 17 = 3D-2 Frachter-Nase klappt auf
# usage: blender -b -P scenes.py -- <10|17> <eevee|frames12|preview> [u 0..1]   (Mac, Ausgabe nach ./render/, siehe render-anleitung.md)
#        python3 scenes.py <10|17> still [u] [scale%]   Testbild im Container (Cycles, wenige Samples) nach ./p/
# Modell: "Boeing747" von manilov.ap, CC BY 4.0, https://sketchfab.com/3d-models/1a75633f5737462ebc1c7879869f6229
#   (747-100/200 mit kurzem Buckel; Datei aus Objaverse/HF, wird beim ersten Lauf nach model/ geladen). Lackierung hier komplett ersetzt (weiss, keine Airline).
#   Nachweis im Video/Beschreibung: "747 model: manilov.ap (Sketchfab), CC BY 4.0, modified"
# Welt: Nase zeigt nach -X, Rumpfmitte y=0, Boden z=0 (Hauptraeder)
import bpy,bmesh,sys,math,os,urllib.request
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));os.makedirs(os.path.join(HERE,'p'),exist_ok=True)
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
S=int(sys.argv[1]);MODE=sys.argv[2] if len(sys.argv)>2 else 'still';U=float(sys.argv[3]) if len(sys.argv)>3 else 1.0;PC=int(sys.argv[4]) if len(sys.argv)>4 else 50
FPS=30;DUR={10:3.6,17:3.5};PAD=0.5   # Schnittlaenge laut Szenentabelle + 0,5 s Puffer
GLB=os.path.join(HERE,'model','1a75633f5737462ebc1c7879869f6229.glb')
if not os.path.exists(GLB):
    os.makedirs(os.path.dirname(GLB),exist_ok=True)
    urllib.request.urlretrieve('https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-081/1a75633f5737462ebc1c7879869f6229.glb',GLB)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;D=bpy.data
bpy.ops.import_scene.gltf(filepath=GLB)
YC=-28.20                                   # Rumpfmitte im Original
for o in [o for o in s.objects if o.type=='MESH']:
    w=o.matrix_world.copy();o.parent=None;o.data=o.data.copy();o.data.transform(Matrix.Translation((0,-YC,0))@w);o.matrix_world=Matrix()
for o in [o for o in s.objects if o.type!='MESH']: D.objects.remove(o)
FUS=D.objects['Object03-FACES.005']
lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1,max(0,u));return u*u*(3-2*u)
def srgb(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)/255>.04045 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4))
def mat(n,c,r=.5,emit=0):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r
    if emit: b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
    return m
def winmix(N,L,g,out,b,r):
    """Cockpitfenster als Maske in Rumpfkoordinaten (x,z), dunkel und glatt"""
    sp=N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sp.inputs[0]);acc=None
    for x0,x1,z0,z1 in WIN:
        t=[]
        for sock,lo,hi in ((0,x0,x1),(2,z0,z1)):
            a=N.new('ShaderNodeMath');a.operation='GREATER_THAN';a.inputs[1].default_value=lo;L.new(sp.outputs[sock],a.inputs[0])
            bb=N.new('ShaderNodeMath');bb.operation='LESS_THAN';bb.inputs[1].default_value=hi;L.new(sp.outputs[sock],bb.inputs[0]);t+=[a,bb]
        p=t[0]
        for q in t[1:]: mm=N.new('ShaderNodeMath');mm.operation='MULTIPLY';L.new(p.outputs[0],mm.inputs[0]);L.new(q.outputs[0],mm.inputs[1]);p=mm
        if acc: mm=N.new('ShaderNodeMath');mm.operation='MAXIMUM';L.new(acc.outputs[0],mm.inputs[0]);L.new(p.outputs[0],mm.inputs[1]);p=mm
        acc=p
    m2=N.new('ShaderNodeMix');m2.data_type='RGBA';m2.inputs[7].default_value=(.025,.03,.035,1);L.new(acc.outputs[0],m2.inputs[0]);L.new(out,m2.inputs[6])
    r2=N.new('ShaderNodeMapRange');r2.inputs[3].default_value=r;r2.inputs[4].default_value=.12;L.new(acc.outputs[0],r2.inputs[0]);L.new(r2.outputs[0],b.inputs['Roughness'])
    return m2.outputs[2]
def paint(n,c,c_in,r,win=True):
    """Rumpffarbe; innen (Rueckseite) dunkler; Cockpitfenster als Maske in Rumpfkoordinaten"""
    m=mat(n,c,r);N,L=m.node_tree.nodes,m.node_tree.links;b=N['Principled BSDF'];g=N.new('ShaderNodeNewGeometry')
    mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*c,1);mx.inputs[7].default_value=(*c_in,1);L.new(g.outputs['Backfacing'],mx.inputs[0]);out=mx.outputs[2]
    if win:   # Fensterband: Windschutzscheibe + 3 Seitenfenster, liegt ueber dem Scharnier
        out=winmix(N,L,g,out,b,r)
    L.new(out,b.inputs['Base Color']);return m
# Cockpitfenster (x von, x bis, z von, z bis): Profil des Modells, Nase bei x=-35,9, Rumpfboden 2,7, Buckeloberkante 10,8
WIN=[(-32.6,-32.05,8.66,9.14),(-31.95,-31.4,8.96,9.44),(-31.3,-30.8,9.14,9.58),(-30.7,-30.25,9.24,9.64)]
def sub(o,lv=2):
    o.modifiers.new('sub','SUBSURF').levels=lv;o.modifiers['sub'].render_levels=lv
    for p in o.data.polygons: p.use_smooth=True
# ---------------------------------------------------------------- Szene 10: Querschnitt
if S==10:
    GREY=srgb('C3C8CE');YEL=srgb('FFCC00');CUT=srgb('2E333A');DECK=srgb('8A929B');SLAB=srgb('4A5058');HOLD=srgb('3A4048')
    for o in [o for o in s.objects if o.type=='MESH' and o!=FUS]: D.objects.remove(o)
    XB=-29.4                   # Trennwand Cockpit / Raum dahinter = Vorderkante des Ausschnitts
    ZM,ZU=5.05,8.35            # Hauptdeckboden, Oberdeckboden (= Cockpitboden)
    ZLO=3.55                   # Unterkante des Ausschnitts
    # Rumpf glaetten (Subsurf anwenden). Der Ausschnitt ist KEIN Netzschnitt, sondern im Material: Fenster in der Aussenhaut auf der Kameraseite,
    # Oberkante folgt dem Dach 0,55 m tiefer -> die Aussenhaut des Buckels bleibt oben stehen (Silhouette), Kanten sind glatt (keine Zacken).
    sub(FUS);dg=bpy.context.evaluated_depsgraph_get();sm=bpy.data.meshes.new_from_object(FUS.evaluated_get(dg));FUS.modifiers.clear();FUS.data=sm
    for p in FUS.data.polygons: p.use_smooth=True
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromPolygons([v.co.copy() for v in FUS.data.vertices],[tuple(p.vertices) for p in FUS.data.polygons])
    top={}
    for v in FUS.data.vertices:
        if abs(v.co.y)<.25 and v.co.z>6.5: k=round(v.co.x,1);top[k]=max(top.get(k,0),v.co.z)
    TX=sorted(top);roof=lambda x:next((top[a]+(top[b]-top[a])*(x-a)/(b-a) for a,b in zip(TX,TX[1:]) if a<=x<=b),top[TX[0]] if x<TX[0] else top[TX[-1]])
    def skin(x,z):   # y der Aussenhaut (Kameraseite) bei x,z
        h=bvh.ray_cast(Vector((x,0,z)),Vector((0,-1,0)),20);return h[0].y if h[0] else -3.0
    XA,XZ=XB-1,14.0;CT=lambda x:roof(x)-.55   # Oberkante des Fensters
    m=D.materials.new('hull');m.use_nodes=True;N,L=m.node_tree.nodes,m.node_tree.links;b_=N['Principled BSDF'];b_.inputs['Roughness'].default_value=.85;b_.inputs['Specular IOR Level'].default_value=0.0
    g=N.new('ShaderNodeNewGeometry');sp=N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sp.inputs[0])
    col=N.new('ShaderNodeMix');col.data_type='RGBA';col.inputs[6].default_value=(*GREY,1);col.inputs[7].default_value=(*srgb('9AA1A9'),1);L.new(g.outputs['Backfacing'],col.inputs[0])
    def op(o_,a_,b2=None,v=None):
        n_=N.new('ShaderNodeMath');n_.operation=o_
        for i,x in enumerate((a_,b2)):
            if x is None: continue
            if isinstance(x,(int,float)): n_.inputs[i].default_value=x
            else: L.new(x,n_.inputs[i])
        return n_.outputs[0]
    X,Y,Z=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    mr=N.new('ShaderNodeMapRange');mr.inputs[1].default_value=XA;mr.inputs[2].default_value=XZ;L.new(X,mr.inputs[0])
    fc=N.new('ShaderNodeFloatCurve');L.new(mr.outputs[0],fc.inputs['Value']);cv=fc.mapping.curves[0];Z0,Z1=7.0,11.0
    xs=[XA+(XZ-XA)*i/48 for i in range(49)]
    while len(cv.points)<len(xs): cv.points.new(0.5,0.5)
    for pt,x in zip(cv.points,xs): pt.location=((x-XA)/(XZ-XA),(CT(x)-Z0)/(Z1-Z0));pt.handle_type='VECTOR'
    fc.mapping.clip_min_y=0;fc.mapping.clip_max_y=1;fc.mapping.update()
    tz=op('MULTIPLY_ADD',fc.outputs[0],Z1-Z0);N[tz.node.name].inputs[2].default_value=Z0
    dx=op('SUBTRACT',X,XB);dlo=op('SUBTRACT',Z,ZLO);dtop=op('SUBTRACT',tz,Z)
    d=op('MINIMUM',op('MINIMUM',dx,dlo),dtop)            # >0: im Fenster; Abstand zur naechsten Kante
    side=op('LESS_THAN',Y,-0.02)
    inside=op('MULTIPLY',op('GREATER_THAN',d,0.0),side);rim=op('MULTIPLY',inside,op('LESS_THAN',d,0.13));hole=op('SUBTRACT',inside,rim)
    rc=N.new('ShaderNodeMix');rc.data_type='RGBA';L.new(rim,rc.inputs[0]);L.new(winmix(N,L,g,col.outputs[2],b_,.85),rc.inputs[6]);rc.inputs[7].default_value=(*CUT,1);L.new(rc.outputs[2],b_.inputs['Base Color'])
    tr=N.new('ShaderNodeBsdfTransparent');ms=N.new('ShaderNodeMixShader');L.new(hole,ms.inputs[0]);L.new(b_.outputs[0],ms.inputs[1]);L.new(tr.outputs[0],ms.inputs[2]);L.new(ms.outputs[0],N['Material Output'].inputs[0])
    if hasattr(m,'surface_render_method'): m.surface_render_method='DITHERED'
    if hasattr(m,'use_transparent_shadow'): m.use_transparent_shadow=True
    FUS.data.materials.clear();FUS.data.materials.append(m)
    def flatm(n,c,e=.35):   # fast flache Farbe (schematisch): Diffus + etwas Eigenleuchten
        m=D.materials.new(n);m.use_nodes=True;N_,L_=m.node_tree.nodes,m.node_tree.links;N_.remove(N_['Principled BSDF'])
        di=N_.new('ShaderNodeBsdfDiffuse');di.inputs[0].default_value=(*c,1);em=N_.new('ShaderNodeEmission');em.inputs[0].default_value=(*c,1);em.inputs[1].default_value=1
        mx=N_.new('ShaderNodeMixShader');mx.inputs[0].default_value=e;L_.new(di.outputs[0],mx.inputs[1]);L_.new(em.outputs[0],mx.inputs[2]);L_.new(mx.outputs[0],N_['Material Output'].inputs[0]);return m,mx.inputs[0]
    def prism(n,x0,x1,zlo,zhi,y1,m,inset=.22):   # Raum/Platte im Rumpf: Boden zlo(x), Decke zhi(x); Vorderseite folgt der Aussenhaut (innen), Rueckseite y1
        P=[x0+(x1-x0)*i/max(1,round((x1-x0)*4)) for i in range(max(1,round((x1-x0)*4))+1)];v=[];f=[];k=len(P)
        v+=[(x,skin(x,zlo(x))+inset,zlo(x)) for x in P]+[(x,skin(x,zhi(x))+inset,zhi(x)) for x in P]
        v+=[(x,y1,zlo(x)) for x in P]+[(x,y1,zhi(x)) for x in P]
        for i in range(k-1):
            for a,b in ((0,k),(2*k,3*k)): f.append((a+i,a+i+1,b+i+1,b+i))
            f.append((i,i+1,2*k+i+1,2*k+i));f.append((k+i,3*k+i,3*k+i+1,k+i+1))
        f+=[(0,2*k,3*k,k),(k-1,2*k-1,4*k-1,3*k-1)]
        me=D.meshes.new(n);me.from_pydata(v,[],f);me.validate();me.update();o=D.objects.new(n,me);s.collection.objects.link(o);o.data.materials.append(m);return o
    # Innenausbau schematisch: nur Boeden und Trennwaende, keine Sitze, keine Bar, keine Treppe
    XE=next(x for x in [i/10 for i in range(-280,-50)] if roof(x)<10.55)   # Ende des Oberdecks: Raumhoehe unter ~2 m
    sl,_=flatm('slab',SLAB,.2);dm,_=flatm('deck',DECK,.30);cm,_=flatm('crown',HOLD,.15);hm,_=flatm('hold',HOLD,.10)
    K=lambda c:(lambda x:c)
    prism('hold',XB,XZ,K(ZLO-.3),K(ZM-.3),2.8,hm)                       # Unterdeck (Fracht), dunkel
    prism('mainfloor',XB,XZ,K(ZM-.3),K(ZM),2.8,sl)
    prism('maindeck',XB,XZ,K(ZM),K(ZU-.26),2.8,dm)                      # Hauptdeck grau
    prism('upfloor',XB,XE,K(ZU-.26),K(ZU),2.0,sl)
    prism('crown',XE,XZ,K(ZU-.26),lambda x:roof(x)-.25,2.0,cm,.12)      # hinter dem Buckel: kein Raum
    prism('aftwall',XE-.12,XE+.12,K(ZU),lambda x:roof(x)-.25,2.0,sl,.12)
    prism('bulkhead',XB,XB+.24,K(ZU),lambda x:roof(x)-.25,2.0,sl,.12)
    ym,yb=flatm('yellow',YEL,0.0);ym.node_tree.nodes['Diffuse BSDF'].inputs[0].default_value=(*DECK,1)
    prism('lounge',XB+.24,XE-.12,K(ZU),lambda x:roof(x)-.25,2.0,ym,.12)  # Oberdeck gelb
    w=D.worlds.new('w');s.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(*srgb('1E2229'),1);bg.inputs[1].default_value=1
    for n_,e,rot,size in (('key',3.0,(55,0,-35),30),('fill',1.0,(70,0,160),10)):
        L_=D.objects.new(n_,D.lights.new(n_,'SUN'));L_.data.energy=e;L_.data.angle=math.radians(size);L_.rotation_euler=[math.radians(a) for a in rot];s.collection.objects.link(L_)
    def state(u):   # CAMTEST erlaubt schnelles Probieren
        if os.environ.get('CAMTEST'): a=[float(x) for x in os.environ['CAMTEST'].split(',')];return tuple(a[0:3]),tuple(a[3:6]),a[6],ease((u-.06)/.20),a[7]
        e=ease(u);return (lerp(-62,-61.5,e),lerp(-44,-43.5,e),lerp(9.5,9.6,e)),(lerp(-24,-25,e),0,7.0),lerp(50,55,e),ease((u-.06)/.20),15   # schraeg von vorn, Kamera um 15 Grad gekippt (Nase hoch): Buckel steigt an und laeuft hinten aus
# ---------------------------------------------------------------- Szene 17: Frachter, Nase klappt hoch
if S==17:
    WHITE=srgb('EDEFF1');DARK=(.03,.03,.035);MET=srgb('9AA0A6');INNER=srgb('8E959D')
    wm=mat('white',WHITE,.42);tire=mat('tire',DARK,.8);metal=mat('metal',MET,.35);inl=mat('inlet',srgb('2A2D31'),.5)
    for o in [o for o in s.objects if o.type=='MESH' and o!=FUS]:
        nm=[m.name for m in o.data.materials];o.data.materials.clear()
        o.data.materials.append(tire if 'Torus08-FACES' in nm else metal if any(k in nm for k in ('Object05-FACES','Cylinder28-FACES','Cylinder24-FACES')) else wm)
    # Bugtuer: Teil der Nase vor der schraegen Schnittebene und zwischen Hauptdeckboden ZF und Scharnierhoehe HZ (wie 747-200F: Unterteil mit Bugfahrwerk bleibt stehen)
    HX,HZ=-31.25,8.95;BX=-32.35;ZF=5.05   # Scharnier, Unterkante der Ebene (z=2,7), Hauptdeckboden
    sub(FUS);dg=bpy.context.evaluated_depsgraph_get();sm=bpy.data.meshes.new_from_object(FUS.evaluated_get(dg));FUS.modifiers.clear();FUS.data=sm   # erst glaetten, dann schneiden: glatte Kanten
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromPolygons([v.co.copy() for v in FUS.data.vertices],[tuple(p.vertices) for p in FUS.data.polygons])
    def hw(x,z):   # halbe Rumpfbreite bei x,z
        h=bvh.ray_cast(Vector((x,0,z)),Vector((0,-1,0)),20);return -h[0].y if h[0] else 0
    bm=bmesh.new();bm.from_mesh(FUS.data)
    nrm=Vector((1,0,(HX-BX)/(HZ-2.7))).normalized()
    cen=lambda e:e.co if hasattr(e,'co') else e.calc_center_median() if hasattr(e,'calc_center_median') else (e.verts[0].co+e.verts[1].co)/2
    for co,no in (((HX,0,HZ),nrm),((HX,0,HZ),(0,0,1)),((HX,0,ZF),(0,0,1))):
        near=[e for e in bm.verts[:]+bm.edges[:]+bm.faces[:] if cen(e).x<-28.5];bmesh.ops.bisect_plane(bm,geom=near,plane_co=co,plane_no=no)
    door=[f for f in bm.faces if (f.calc_center_median()-Vector((HX,0,HZ))).dot(nrm)<0 and ZF<f.calc_center_median().z<HZ]
    dset={tuple(round(c,4) for c in f.calc_center_median()) for f in door};bm2=bm.copy()
    bmesh.ops.delete(bm,geom=door,context='FACES')
    bmesh.ops.delete(bm2,geom=[f for f in bm2.faces if tuple(round(c,4) for c in f.calc_center_median()) not in dset],context='FACES')
    bm.to_mesh(FUS.data);dm=D.meshes.new('door');bm2.to_mesh(dm);bm.free();bm2.free()
    for me_ in (FUS.data,dm):
        for p in me_.polygons: p.use_smooth=True
    DOOR=D.objects.new('DOOR',dm);s.collection.objects.link(DOOR)
    hull=paint('hull',WHITE,INNER,.42);FUS.data.materials.clear();FUS.data.materials.append(hull);dm.materials.clear();dm.materials.append(paint('doorp',WHITE,INNER,.42,False))
    inm=mat('inner',INNER,.7)
    for o in (FUS,DOOR):   # Innenschale (Solidify) bekommt eigenes Material, sonst wirkt der Laderaum weiss wie aussen
        o.data.materials.append(inm);so=o.modifiers.new('sol','SOLIDIFY');so.thickness=.10;so.offset=-1;so.use_rim=True;so.material_offset=1;so.material_offset_rim=0
    piv=D.objects.new('HINGE',None);s.collection.objects.link(piv);piv.location=(HX,0,HZ);DOOR.parent=piv;DOOR.matrix_parent_inverse=Matrix.Translation((-HX,0,-HZ))
    # Laderaum: heller Boden mit Rollenbahnen, helle Waende (Innenseite der Haut), Rueckwand, Licht innen
    def poly(n,pts_top,z0,z1,m):   # Platte aus Umriss (x,y) zwischen z0 und z1
        k=len(pts_top);v=[(x,y,z0) for x,y in pts_top]+[(x,y,z1) for x,y in pts_top];f=[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]
        me=D.meshes.new(n);me.from_pydata(v,[],f);me.validate();o=D.objects.new(n,me);s.collection.objects.link(o);o.data.materials.append(m);return o
    fl=mat('floor',srgb('E2E4E6'),.7);N_,L_=fl.node_tree.nodes,fl.node_tree.links
    tc=N_.new('ShaderNodeTexCoord');sp=N_.new('ShaderNodeSeparateXYZ');L_.new(tc.outputs['Object'],sp.inputs[0]);wv=N_.new('ShaderNodeMath');wv.operation='PINGPONG';wv.inputs[1].default_value=.6;L_.new(sp.outputs[1],wv.inputs[0])
    st=N_.new('ShaderNodeMath');st.operation='LESS_THAN';st.inputs[1].default_value=.05;L_.new(wv.outputs[0],st.inputs[0])
    cm=N_.new('ShaderNodeMix');cm.data_type='RGBA';cm.inputs[6].default_value=(*srgb('E2E4E6'),1);cm.inputs[7].default_value=(*srgb('8E949A'),1);L_.new(st.outputs[0],cm.inputs[0]);L_.new(cm.outputs[2],N_['Principled BSDF'].inputs['Base Color'])
    xs=[-34.4+i*.25 for i in range(int((-12+34.4)/.25)+1)];side=[(x,max(0.05,hw(x,ZF+.02)-.06)) for x in xs]
    side=[(x,w_) for x,w_ in side if w_>.1]
    poly('floor',[(x,-w_) for x,w_ in side]+[(x,w_) for x,w_ in side[::-1]],ZF-.18,ZF,fl)
    back=mat('back',srgb('9EA4AB'),.8)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(-12.5,0,7.4),rotation=(0,math.radians(90),0));o=bpy.context.object;o.scale=(4.8,6.4,1);o.data.materials.append(back)
    # zwei Frachtpaletten (generisch, folienverpackt) tief im Raum: zeigt, dass es ein Laderaum ist
    pal=mat('pallet',srgb('C9CED4'),.55);base=mat('palbase',srgb('7B8188'),.5)
    for x0 in (-22.5,-17.5):
        bpy.ops.mesh.primitive_cube_add(location=(x0,0,ZF+.05));o=bpy.context.object;o.scale=(1.55,2.2,.05);o.data.materials.append(base)
        bpy.ops.mesh.primitive_cube_add(location=(x0,0,ZF+1.15));o=bpy.context.object;o.scale=(1.45,2.1,1.05);o.data.materials.append(pal)
        bv=o.modifiers.new('bv','BEVEL');bv.width=.25;bv.segments=3
    for x_,e_ in ((-28,160),(-22,140),(-16,120)):
        lt=D.objects.new('in',D.lights.new('in','AREA'));lt.data.energy=e_;lt.data.size=2.5;lt.data.color=(1,.97,.92);lt.location=(x_,0,9.4);s.collection.objects.link(lt)
    # Boden, Himmel, Sonne
    gm=mat('apron',srgb('8F918E'),.85);N_,L_=gm.node_tree.nodes,gm.node_tree.links;nz=N_.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=.08;nz.inputs['Detail'].default_value=8
    rp=N_.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].color=(*srgb('7E807D'),1);rp.color_ramp.elements[1].color=(*srgb('A3A5A1'),1);L_.new(nz.outputs[0],rp.inputs[0]);L_.new(rp.outputs[0],N_['Principled BSDF'].inputs['Base Color'])
    bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,0));bpy.context.object.data.materials.append(gm)
    w=D.worlds.new('w');s.world=w;w.use_nodes=True;N_,L_=w.node_tree.nodes,w.node_tree.links;bg=N_['Background']
    tc=N_.new('ShaderNodeTexCoord');sp=N_.new('ShaderNodeSeparateXYZ');L_.new(tc.outputs['Generated'],sp.inputs[0]);rp=N_.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position=.0;rp.color_ramp.elements[0].color=(*srgb('B4C6D8'),1);rp.color_ramp.elements[1].position=.45;rp.color_ramp.elements[1].color=(*srgb('3F74B4'),1)
    L_.new(sp.outputs[2],rp.inputs[0]);L_.new(rp.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.0
    su=D.objects.new('sun',D.lights.new('sun','SUN'));su.data.energy=3.2;su.data.angle=math.radians(2);su.data.color=(1,.96,.9);su.rotation_euler=(math.radians(55),0,math.radians(-40));s.collection.objects.link(su)
    def state(u):
        if os.environ.get('CAMTEST'):
            a=[float(x) for x in os.environ['CAMTEST'].split(',')];return tuple(a[0:3]),tuple(a[3:6]),a[6],ease((u-.15)/.70),a[7] if len(a)>7 else 0
        # Anfang: tief schraeg von vorn links, ganze 747 erkennbar (Buckel, Fluegel, Leitwerk). Ende: naeher und frontaler, Blick in den Laderaum
        e=ease(u);return (lerp(-51,-49,e),lerp(-21,-9,e),lerp(4.6,6.0,e)),(lerp(-24,-29,e),lerp(-1,0,e),lerp(7.4,7.8,e)),24,ease((u-.15)/.70),0
# ---------------------------------------------------------------- Kamera, Animation, Rendern
cam=D.objects.new('cam',D.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_start=1.0;cam.data.clip_end=5000;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
def apply(u,f=None):
    c,t,lens,k,roll=state(u);cam.location=c
    q=(Vector(t)-Vector(c)).to_track_quat('-Z','Y');cam.rotation_euler=(q@Quaternion((0,0,1),math.radians(roll))).to_euler();cam.data.lens=lens
    if S==10: yb.default_value=k
    if S==17: piv.rotation_euler=(0,math.radians(84)*k,0)
    if f is not None:
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f);cam.data.keyframe_insert('lens',frame=f)
        if S==10: yb.keyframe_insert('default_value',frame=f)
        if S==17: piv.keyframe_insert('rotation_euler',frame=f)
n=round((DUR[S]+PAD)*FPS);[apply(i/(n-1),i+1) for i in range(n)]
s.frame_start=1;s.frame_end=n;s.render.fps=FPS;s.render.fps_base=1;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=PC
s.view_settings.view_transform='Standard' if S==10 else 'AgX';s.view_settings.look='None' if S==10 else 'AgX - Medium High Contrast'
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
RD=os.path.join(HERE,'render')
def engine():   # Endlauf und Bewegungsprobe: EEVEE auf dem Mac. W747_ENGINE=CYCLES nur fuer Pruefung der Ablaeufe im Container
    if os.environ.get('W747_ENGINE')=='CYCLES': s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=4;s.cycles.use_denoising=False;return
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=64
    if hasattr(s.eevee,'use_raytracing'): s.eevee.use_raytracing=(S==17)
    if hasattr(s.eevee,'use_shadows'): s.eevee.use_shadows=True
if MODE=='still':      # Testbild im Container: Cycles CPU, wenige Samples
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=True;s.cycles.max_bounces=4
    s.frame_set(1+round(U*(n-1)));s.render.filepath=os.path.join(HERE,'p',f'S{S:02d}_u{int(U*100):03d}.png');bpy.ops.render.render(write_still=True)
elif MODE=='frames12':  # Bewegungsprobe: 12 aufeinanderfolgende Bilder ab u, gleicher Renderer wie im Endlauf, dazu Kontaktbogen 4x3
    engine();s.render.resolution_percentage=int(os.environ.get('W747_PC',50));f0=1+round(U*(n-12));s.frame_start=f0;s.frame_end=f0+11
    od=os.path.join(RD,f'probe{S}');s.render.filepath=os.path.join(od,'m_####');s.render.use_overwrite=True;bpy.ops.render.render(animation=True)
    import numpy as np
    ims=[bpy.data.images.load(os.path.join(od,f'm_{f:04d}.png')) for f in range(f0,f0+12)];w_,h_=ims[0].size;g=8
    sheet=np.ones(((h_+g)*3+g,(w_+g)*4+g,4),np.float32)*np.array([.1,.1,.1,1],np.float32)
    for i,im in enumerate(ims):
        a=np.empty(w_*h_*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(h_,w_,4);r,c=2-i//4,i%4   # Blender-Bilder beginnen unten links
        sheet[g+r*(h_+g):g+r*(h_+g)+h_,g+c*(w_+g):g+c*(w_+g)+w_]=a
    out=bpy.data.images.new('kontakt',sheet.shape[1],sheet.shape[0]);out.pixels.foreach_set(sheet.ravel());out.filepath_raw=os.path.join(RD,f'probe{S}_kontakt.png');out.file_format='PNG';out.save()
    print(f'Bewegungsprobe: {od}/m_{f0:04d}..{f0+11:04d}.png + {out.filepath_raw}')
elif MODE in('eevee','preview'):   # Endlauf nur auf dem MacBook Pro
    engine();s.render.resolution_percentage=int(os.environ.get('W747_PC',100))
    if MODE=='preview': s.frame_set(1+round(U*(n-1)));s.render.filepath=os.path.join(RD,f'preview{S}.png');bpy.ops.render.render(write_still=True)
    else: s.render.use_overwrite=False;s.render.filepath=os.path.join(RD,f's{S}','f_####');bpy.ops.render.render(animation=True);print(f'fertig: {n} Bilder in {RD}/s{S}/')
