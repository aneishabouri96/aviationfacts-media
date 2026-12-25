# B-17 "All American III", 3D-Szenen (Reconstruction, simplified)
#   Szene 1 = Einstellungen A (Satz 4: Bf 109 kommt von vorn rechts) und B (Satz 5: Fluegel schneidet in den hinteren Rumpf)
#   Szene 2 = Einstellung C (Saetze 14a, 14b, 15a: links offen, um das Heck nach rechts, haltende Traeger und Haut gelb)
# Mac:       blender -b -P scenes.py -- <A|B|C> <eevee|frames12|preview> [u 0..1]     Ausgabe ./render/
# Container: python3 scenes.py <A|B|C> still [u] [scale%]                              Ausgabe ./p/ (Cycles, wenige Samples)
# Modelle (Objaverse/Sketchfab, CC BY 4.0, veraendert):
#   "B17" von manilov.ap   https://sketchfab.com/3d-models/15d99f2396f7464cb2fb4098f2c234af
#   "Bf109" von manilov.ap https://sketchfab.com/3d-models/109ef10964dc404089507fc33aad2982
#   Texturen in tex/ (tex.py): ohne Hakenkreuz, Stern ohne Balken, Nummer 124406. Kinnturm der G-Version entfernt.
# Welt: Bug +X, links +Y, oben +Z (Meter)
import bpy,sys,math,os,random,urllib.request
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__));os.makedirs(os.path.join(HERE,'p'),exist_ok=True)
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
S=sys.argv[1];MODE=sys.argv[2] if len(sys.argv)>2 else 'still';U=float(sys.argv[3].split(",")[0]) if len(sys.argv)>3 else 1.0;PC=int(sys.argv[4]) if len(sys.argv)>4 else 34
FPS=30;N={'A':83,'B':84,'C':191}[S];PAD=15;NT=N+PAD       # Schnittlaenge laut timeline.py + 0,5 s Puffer
B17,BF=[os.path.join(HERE,'model',u+'.glb') for u in ('15d99f2396f7464cb2fb4098f2c234af','109ef10964dc404089507fc33aad2982')]
for p,q in ((B17,'000-083'),(BF,'000-052')):
    if not os.path.exists(p): os.makedirs(os.path.dirname(p),exist_ok=True);urllib.request.urlretrieve(f'https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/{q}/{os.path.basename(p)}',p)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;D=bpy.data;R=random.Random(7)
lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1,max(0,u));return u*u*(3-2*u)
def srgb(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)/255>.04045 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4))
def mat(n,c,r=.5,metal=0):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal;return m
def load(f,tex,drop,off,name):   # Modell laden, Netze ins Weltkoordinatensystem, Texturen tauschen, alles an ein Leerobjekt
    old=set(D.objects);bpy.ops.import_scene.gltf(filepath=f);new=[o for o in D.objects if o not in old];E=D.objects.new(name,None);s.collection.objects.link(E);P={}
    ms=[o for o in new if o.type=='MESH']
    for o in ms:
        w=o.matrix_world.copy();o.parent=None;o.data=o.data.copy();o.data.transform(Matrix.Translation(-Vector(off))@w);o.matrix_world=Matrix()
    for o in [o for o in new if o.type!='MESH']: D.objects.remove(o)
    for o in ms:
        n=o.name.replace('-FACES','').split('.')[0]
        if n in drop: D.objects.remove(o);continue
        for m in o.data.materials:
            if not m: continue
            for nd in m.node_tree.nodes:
                if nd.type=='TEX_IMAGE' and nd.image:
                    k=nd.image.name.split('.')[0]
                    if k in tex: nd.image=D.images.load(os.path.join(HERE,'tex',tex[k]),check_existing=True)
            b=m.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Metallic'].default_value=0;b.inputs['Roughness'].default_value=.55
        o.parent=E;P[n]=o
    return E,P
AC,P=load(B17,{'Image_13':'b_body.png','Image_15':'b_wingR.png','Image_18':'b_wingL.png','Image_17':'b_fin.png','Image_16':'b_stab.png'},
 # Propellerblaetter (als Scheibe ersetzt), Raeder, Fahrwerksbeine, Spornrad, Kinnturm
 {f'Cylinder{i}' for i in range(15,23)}|{'Object35','Object03','rueda01_FACES02','rueda01_FACES01','Object19','Object13','Object02','Object27','ruedaatras_FACES01','cupulitaab_FACES01','metralleta_FACES01'},(0,0,0),'AC')
def disc(par,c,r,tip=None):   # drehender Propeller: unscharfe Scheibe
    k=48;v=[(0,0,0)]+[(0,r*math.cos(i*math.tau/k),r*math.sin(i*math.tau/k)) for i in range(k)];me=D.meshes.new('disc');me.from_pydata(v,[],[(0,i+1,(i+1)%k+1) for i in range(k)])
    o=D.objects.new('disc',me);s.collection.objects.link(o);o.parent=par;o.location=c;m=D.materials.new('disc');m.use_nodes=True;NN,L=m.node_tree.nodes,m.node_tree.links
    d=NN['Principled BSDF'];d.inputs['Base Color'].default_value=(.02,.02,.022,1);d.inputs['Roughness'].default_value=.6
    tc=NN.new('ShaderNodeTexCoord');vl=NN.new('ShaderNodeVectorMath');vl.operation='LENGTH';L.new(tc.outputs['Object'],vl.inputs[0]);rp=NN.new('ShaderNodeMapRange');rp.inputs[1].default_value=0;rp.inputs[2].default_value=r;rp.inputs[3].default_value=.36;rp.inputs[4].default_value=.12;L.new(vl.outputs['Value'],rp.inputs[0]);L.new(rp.outputs[0],d.inputs['Alpha'])
    if hasattr(m,'surface_render_method'): m.surface_render_method='BLENDED'
    me.materials.append(m);o.visible_shadow=False;return o
for c in ((6.92,-6.45,2.72),(7.49,-2.96,2.56),(6.92,6.43,2.72),(7.49,2.94,2.54)): disc(AC,c,1.75)
# ------------------------------------------------ Schaden: Loch als Maske im Material (Objektkoordinaten), Kanten zackig durch Rauschen
ZC=1.62                                   # Rumpfachse hinten
TR,TL=-1.45,2.75                          # Winkel um die Achse: 0 oben, + links, - rechts. Loch von TR bis TL, darunter/rechts haelt es
xc=lambda t:-5.05-1.42*t if t>0 else -5.05+.45*t      # Mitte des Risses laengs
hwid=lambda t:.42+.24*max(t,0) if t>0 else .42-.10*t  # halbe Breite
hits=[]                                   # Regler: Fortschritt des Schnitts, Leuchten
def damage(m,skin=True):
    NN,L=m.node_tree.nodes,m.node_tree.links;b=NN['Principled BSDF'];out=NN['Material Output']
    def op(o,a,c=None,d=None):
        n=NN.new('ShaderNodeMath');n.operation=o
        for i,x in enumerate((a,c,d)):
            if x is None: continue
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L.new(x,n.inputs[i])
        return n.outputs[0]
    tc=NN.new('ShaderNodeTexCoord');sp=NN.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);X,Y,Z=sp.outputs
    nz=NN.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.6;nz.inputs['Detail'].default_value=3;nz.inputs['Roughness'].default_value=.75;L.new(tc.outputs['Object'],nz.inputs['Vector']);j=op('MULTIPLY',op('SUBTRACT',nz.outputs[0],.5),1.5)
    th=op('ARCTAN2',Y,op('SUBTRACT',Z,ZC));tp=op('MAXIMUM',th,0.0);tn=op('MINIMUM',th,0.0)
    c=op('ADD',-5.05,op('ADD',op('MULTIPLY',tp,-1.42),op('MULTIPLY',tn,.45)));w=op('ADD',.42,op('ADD',op('MULTIPLY',tp,.24),op('MULTIPLY',tn,-.10)))
    band=op('LESS_THAN',op('ADD',op('ABSOLUTE',op('SUBTRACT',X,c)),j),w)
    sweep=NN.new('ShaderNodeValue');sweep.outputs[0].default_value=1
    lim=op('ADD',TR-.25,op('MULTIPLY',sweep.outputs[0],TL-TR+.4))
    tj=op('ADD',th,op('MULTIPLY',j,.35))
    inside=op('MULTIPLY',op('MULTIPLY',band,op('GREATER_THAN',tj,TR)),op('MULTIPLY',op('LESS_THAN',tj,TL),op('LESS_THAN',th,lim)))
    ex,ez=op('DIVIDE',op('ADD',X,8.25),1.15),op('DIVIDE',op('SUBTRACT',Z,1.72),.42)      # Loch am Ansatz des linken Leitwerks
    el=op('LESS_THAN',op('ADD',op('ADD',op('MULTIPLY',ex,ex),op('MULTIPLY',ez,ez)),j),1.0)
    root=op('MULTIPLY',op('MULTIPLY',el,op('GREATER_THAN',Y,.25)),op('GREATER_THAN',sweep.outputs[0],.7))
    hole=op('MAXIMUM',inside,root)
    # blanke Kante rund um das Loch
    band2=op('LESS_THAN',op('ADD',op('ABSOLUTE',op('SUBTRACT',X,c)),j),op('ADD',w,.09));rim=op('MULTIPLY',op('MULTIPLY',band2,op('LESS_THAN',th,lim)),op('MULTIPLY',op('GREATER_THAN',tj,TR-.05),op('LESS_THAN',tj,TL+.05)))
    src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    def mix(f,a,col):
        n=NN.new('ShaderNodeMix');n.data_type='RGBA';L.new(f,n.inputs[0])
        if hasattr(a,'links'): L.new(a,n.inputs[6])
        else: n.inputs[6].default_value=a
        n.inputs[7].default_value=(*col,1);return n.outputs[2]
    g=NN.new('ShaderNodeNewGeometry');cur=src if src else (.08,.1,.06,1)
    cur=mix(rim,cur,srgb('B9BDBC'))
    glow=NN.new('ShaderNodeValue');glow.outputs[0].default_value=0
    if skin:   # haltende Haut rechts unten: gelb
        soft=lambda a:op('MINIMUM',1.0,op('MAXIMUM',0.0,a));gb=soft(op('MULTIPLY',op('SUBTRACT',op('ADD',w,.50),op('ABSOLUTE',op('SUBTRACT',X,c))),2.6));ga=op('MULTIPLY',op('MULTIPLY',op('LESS_THAN',tj,TR+.02),soft(op('MULTIPLY',op('ADD',th,2.85),2.0))),.80)
        cur=mix(op('MULTIPLY',op('MULTIPLY',gb,ga),glow.outputs[0]),cur,srgb('FFCC00'))
        L.new(op('MULTIPLY',op('MULTIPLY',op('MULTIPLY',gb,ga),glow.outputs[0]),.16),b.inputs['Emission Strength']);b.inputs['Emission Color'].default_value=(*srgb('FFC400'),1)
    cur=mix(g.outputs['Backfacing'],cur,srgb('4C5344'));L.new(cur,b.inputs['Base Color'])
    tr=NN.new('ShaderNodeBsdfTransparent');ms=NN.new('ShaderNodeMixShader');L.new(hole,ms.inputs[0]);L.new(b.outputs[0],ms.inputs[1]);L.new(tr.outputs[0],ms.inputs[2]);L.new(ms.outputs[0],out.inputs[0])
    if hasattr(m,'surface_render_method'): m.surface_render_method='DITHERED'
    if hasattr(m,'use_transparent_shadow'): m.use_transparent_shadow=True
    m.use_backface_culling=False;hits.append((sweep.outputs[0],glow.outputs[0]))
BODY=P['Object24'];damage(BODY.data.materials[0]);damage(P['Object23'].data.materials[0],False)
bvh=BVHTree.FromPolygons([v.co.copy() for v in BODY.data.vertices],[tuple(p.vertices) for p in BODY.data.polygons])
def skinp(x,t,inset=0):   # Punkt der Aussenhaut bei x und Winkel t
    d=Vector((0,math.sin(t),math.cos(t)));o=Vector((x,0,ZC));best=None
    for dx in (0,.06,-.06,.13,-.13):
        h=bvh.ray_cast(o+Vector((dx,0,0)),d,3)
        if h[0] and h[3]>.45: best=h[3];break
    return o+d*((best or .85)-inset)
ribm=mat('rib',srgb('8E9484'),.5,.3);brk=mat('torn',srgb('C4C7C6'),.35,.6);beam=mat('beam',srgb('A9AFA2'),.45,.2);bb=beam.node_tree.nodes['Principled BSDF'];bb.inputs['Emission Color'].default_value=(*srgb('FFC400'),1);bb.inputs['Emission Strength'].default_value=0
def tube(n,pts,m,w=.035,h=.07,closed=False):   # Profilstab entlang pts, zur Achse ausgerichtet
    v=[];f=[];k=len(pts)
    for i,p in enumerate(pts):
        a=pts[(i+1)%k] if closed or i<k-1 else p;b=pts[i-1] if closed or i>0 else p;t=(a-b).normalized();r=Vector((0,p.y,p.z-ZC)).normalized();q=t.cross(r).normalized()
        v+=[p+q*w,p-q*w,p-q*w-r*h,p+q*w-r*h]
    for i in range(k if closed else k-1):
        j=(i+1)%k
        for a in range(4): f.append((4*i+a,4*i+(a+1)%4,4*j+(a+1)%4,4*j+a))
    if not closed: f+=[(0,1,2,3),(4*k-4,4*k-3,4*k-2,4*k-1)]
    me=D.meshes.new(n);me.from_pydata([tuple(x) for x in v],[],f);me.update();o=D.objects.new(n,me);s.collection.objects.link(o);o.parent=AC;me.materials.append(m);return o
def gap(x,t): return TR-.1<t<TL and abs(x-xc(t))<hwid(t)+.05
for i in range(9):   # Spanten: Ring, im Riss unterbrochen
    x=-3.5-.78*i;run=[]
    for q in range(65):
        t=-math.pi+q*math.tau/64
        if gap(x,t) and R.random()<.93:
            if len(run)>2: tube('frame',run,ribm)
            run=[]
        else: run.append(skinp(x,t,.05))
    if len(run)>2: tube('frame',run,ribm)
HOLD=(-.62,-.98,-1.32)   # Laengstraeger, die rechts ueber den Riss hinweg halten
for i in range(18):      # uebrige Laengstraeger: am Riss abgerissen
    t=-math.pi+(i+.5)*math.tau/18
    if any(abs(t-h)<.15 for h in HOLD): continue
    a,b=xc(t)+hwid(t),xc(t)-hwid(t);X=[-3.2-.25*q for q in range(27)]
    if not TR-.05<t<TL: tube('str',[skinp(x,t,.04) for x in X],ribm,.02,.05);continue
    for seg,e in (([x for x in X if x>a],a),([x for x in X if x<b][::-1],b)):
        if len(seg)<2: continue
        pts=[skinp(x,t,.04) for x in seg];l=R.uniform(.05,.35)*(1 if e==b else -1);p=pts[-1];pts.append(p+Vector((l,R.uniform(-.05,.10)*math.sin(t),R.uniform(-.12,.05))));tube('str',pts,ribm,.02,.05)
for t in HOLD:           # haltende Traeger, leicht verbogen
    pts=[]
    for q in range(15):
        x=-4.75-.115*q;p=skinp(x,t,.03);k=math.exp(-((x-xc(t))/.35)**2);pts.append(p+Vector((0,math.sin(t),math.cos(t)))*(-.05*k*(1+R.random()*.5)))
    tube('beam',pts,beam,.045,.075)
shards=D.objects.new('SHARDS',None);s.collection.objects.link(shards);shards.parent=AC
for i in range(46):      # aufgebogene Blechfetzen an den Kanten
    t=R.uniform(TR+.05,TL-.1);sd=R.choice((-1,1));x=xc(t)+sd*(hwid(t)+R.uniform(-.05,.12));p=skinp(x,t,0);n=Vector((0,math.sin(t),math.cos(t)));u=Vector((0,math.cos(t),-math.sin(t)))
    a=R.uniform(.05,.14);l=R.uniform(.12,.42);c=R.uniform(-.25,.9);dr=Vector((-sd,0,0));v=[p-u*a,p+u*a,p+u*a*.7+dr*l*.55+n*l*.25*c,p-u*a*.6+dr*l*.5+n*l*.3*c,p+u*R.uniform(-a,a)+dr*l*.8+n*l*c]
    me=D.meshes.new('shard');me.from_pydata([tuple(x) for x in v],[],[(0,1,2,3),(3,2,4)]);o=D.objects.new('shard',me);s.collection.objects.link(o);o.parent=shards;me.materials.append(brk if R.random()<.6 else ribm)
# linkes Hoehenleitwerk als eigene Gruppe (Drehpunkt in der Flaeche)
STAB=D.objects.new('STAB',None);s.collection.objects.link(STAB);STAB.parent=AC;sc_=Vector((-8.4,3.2,1.85));STAB.location=sc_
for n in ('Object28','profundida_FACES02'): o=P[n];o.data.transform(Matrix.Translation(-sc_));o.parent=STAB
# ------------------------------------------------ Welt: Himmel, Dunst, trockenes Land weit unten
w=D.worlds.new('w');s.world=w;w.use_nodes=True;NN,L=w.node_tree.nodes,w.node_tree.links;bg=NN['Background'];tc=NN.new('ShaderNodeTexCoord');sp=NN.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sp.inputs[0])
rp=NN.new('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].position=.0;e[0].color=(*srgb('C9CFCF'),1);e[1].position=.62;e[1].color=(*srgb('4F7BA8'),1);x=e.new(.16);x.color=(*srgb('9FB6C8'),1);L.new(sp.outputs[2],rp.inputs[0]);L.new(rp.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.85
gm=D.materials.new('land');gm.use_nodes=True;NN,L=gm.node_tree.nodes,gm.node_tree.links;b=NN['Principled BSDF'];b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=0
tc=NN.new('ShaderNodeTexCoord');nz=NN.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=.0011;nz.inputs['Detail'].default_value=14;nz.inputs['Roughness'].default_value=.68;nz.inputs['Distortion'].default_value=.6;L.new(tc.outputs['Object'],nz.inputs['Vector']);rp=NN.new('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].position=.40;e[0].color=(*srgb('4F4A38'),1);e[1].position=.62;e[1].color=(*srgb('AE9A74'),1);x=e.new(.5);x.color=(*srgb('86795A'),1);L.new(nz.outputs[0],rp.inputs[0]);L.new(rp.outputs[0],b.inputs['Base Color'])
cd=NN.new('ShaderNodeCameraData');mr=NN.new('ShaderNodeMapRange');mr.inputs[1].default_value=2000;mr.inputs[2].default_value=24000;mr.inputs[3].default_value=.12;L.new(cd.outputs['View Distance'],mr.inputs[0]);em=NN.new('ShaderNodeEmission');em.inputs[0].default_value=(*srgb('C9CFCF'),1);em.inputs[1].default_value=.85;ms=NN.new('ShaderNodeMixShader');L.new(mr.outputs[0],ms.inputs[0]);L.new(b.outputs[0],ms.inputs[1]);L.new(em.outputs[0],ms.inputs[2]);L.new(ms.outputs[0],NN['Material Output'].inputs[0])
bpy.ops.mesh.primitive_plane_add(size=60000,location=(0,0,-1800));LAND=bpy.context.object;LAND.data.materials.append(gm)
def sun(e,rot,size,col=(1,.96,.9)):
    o=D.objects.new('sun',D.lights.new('sun','SUN'));o.data.energy=e;o.data.angle=math.radians(size);o.data.color=col;o.rotation_euler=[math.radians(a) for a in rot];s.collection.objects.link(o)
if S=='C': sun(3.0,(38,0,-160),2);sun(1.3,(60,0,20),25,(.85,.92,1))   # links hell, rechts mit Aufhellung
else: sun(3.4,(42,0,-150),1.5)
# ------------------------------------------------ Jaeger (nur A, B)
if S!='C':
    drop={'Torus01','Torus04','Object01','Object03','Cylinder75','Cylinder76','Cylinder77','Cylinder05','Cylinder06','Cylinder07','Cylinder09','Cylinder01_0','Cylinder86','Cylinder87','Cylinder88','Cylinder89','Cylinder90','Line05','Line01','Line02','Line03'}
    BFE,Q=load(BF,{'Image_4':'f_fin.png'},drop,(0,-.99,1.85),'BF');BFE.rotation_mode='XYZ';disc(BFE,(-3.45,0,0),1.5)
def flight(d):   # Lage des Jaegers, d = Laengsposition x. Von vorn rechts, knapp ueber den Rumpf, linker Fluegel nach unten in den hinteren Rumpf
    if d>-1: y=1.35-.30*(d+1)-.004*(d+1)**2;z=5.0+.075*max(0,d+1);roll=lerp(20,8,ease((d+1)/30))
    else: k=min(1,(-1-d)/9);y=1.35+.30*(-1-d);z=5.0-1.75*ease(k)-.0*(d);roll=lerp(20,46,ease(k))
    if d<-10: z=3.25-.10*(-10-d);roll=46+2.2*(-10-d)
    return (d,y,z),roll,math.atan(.30)
# ------------------------------------------------ Ablauf
cam=D.objects.new('cam',D.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_start=.6;cam.data.clip_end=60000;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
def key(o,f,**k):
    for a,v in k.items(): setattr(o,a,v);o.keyframe_insert(a,frame=f)
def look(c,t,lens,f,roll=0):
    q=(Vector(t)-Vector(c)).to_track_quat('-Z','Y').to_euler();cam.rotation_mode='QUATERNION';qq=q.to_quaternion()@Euler((0,0,math.radians(roll))).to_quaternion()
    if f>1 and cam.rotation_quaternion.dot(qq)<0: qq.negate()
    cam.location=c;cam.rotation_quaternion=qq;cam.data.lens=lens
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
def spline(K,u):   # weiche Fahrt durch Stuetzpunkte (u, werte...)
    i=max(0,min(len(K)-2,next((j for j in range(len(K)-1) if u<=K[j+1][0]),len(K)-2)));p0,p1,p2,p3=K[max(0,i-1)],K[i],K[i+1],K[min(len(K)-1,i+2)];h=p2[0]-p1[0];t=(u-p1[0])/h;o=[]
    for a in range(1,len(p1)):
        m1=(p2[a]-p0[a])/max(1e-6,p2[0]-p0[0])*h;m2=(p3[a]-p1[a])/max(1e-6,p3[0]-p1[0])*h
        if i==0: m1=0
        if i==len(K)-2: m2=0
        o.append((2*t**3-3*t*t+1)*p1[a]+(t**3-2*t*t+t)*m1+(-2*t**3+3*t*t)*p2[a]+(t**3-t*t)*m2)
    return o
HIT=18                                     # Bild in B, an dem der Fluegel den Rumpf erreicht ("sliced")
deb=[]
if S=='B':
    for i in range(90):
        a=R.uniform(.04,.20);me=D.meshes.new('deb');me.from_pydata([(-a,-a*.6,0),(a,-a*.4,.02),(a*.7,a*.8,0),(-a*.8,a*.5,.05)],[],[(0,1,2,3)]);o=D.objects.new('deb',me);s.collection.objects.link(o);me.materials.append(R.choice([brk,ribm,P['Object28'].data.materials[0]]))
        t0=HIT+R.uniform(0,11);x=-4.6-(t0-HIT)*.38;t=R.uniform(-.6,2.0);deb.append((o,t0,skinp(x,t),Vector((-R.uniform(.05,.42),math.sin(t)*R.uniform(.01,.10)+R.uniform(-.02,.05),math.cos(t)*R.uniform(.02,.11))),[R.uniform(-.5,.5) for _ in range(3)]))
BK=[(0,-17.5,-3.0,10.5,-4.5,.3,2.4,32),(.33,-17.5,0,10.2,-5.6,.6,2.3,33),(.62,-17.5,9.5,8.0,-6.6,.3,2.1,34),(1,-16.8,13.5,6.0,-6.9,0,2.1,34)]
CK=[ # u, Kamera xyz, Ziel xyz, Brennweite
 (0,-19,25,7.5, -2.2,0,1.9,27),(.12,-17.5,19,6.2,-4.6,0,1.9,30),(.21,-16.5,12.0,4.6,-7.0,.2,1.8,34),(.32,-18.5,2.5,6.2,-6.4,0,1.9,33),(.44,-12.5,-8.6,6.4,-6.0,0,1.8,33),(.58,-6.4,-9.2,4.4,-5.4,-.2,1.9,35),(1,-4.4,-6.0,3.1,-5.2,-.4,1.85,36)]
for f in range(1,NT+1):
    u=(f-1)/(N-1);tt=(f-1)/FPS
    key(AC,f,location=(0,.10*math.sin(tt*1.1),.12*math.sin(tt*1.7)),rotation_euler=(math.radians(.7*math.sin(tt*1.3)),math.radians(.4*math.sin(tt*.9+1)),0))
    key(LAND,f,location=(-tt*60,0,-1800))
    c=0;g=0
    if S=='A':
        d=lerp(49,9.3,u);pos,ro,ya=flight(d);key(BFE,f,location=pos,rotation_euler=(math.radians(ro),0,-ya))
        look((lerp(-33,-28,u),lerp(6.5,5,u),lerp(15,14,u)),(lerp(6,2,u),lerp(-2.6,-1.2,u),lerp(3.5,2.8,u)),lerp(28,27,u),f)
    if S=='B':
        d=-3.6-(f-HIT)*.62 if f>=HIT else -3.6+(HIT-f)*.72;pos,ro,ya=flight(d);key(BFE,f,location=pos,rotation_euler=(math.radians(ro),0,-ya))
        c=min(1,max(0,(f-HIT)/11));e=ease(u)
        q=max(0,f-HIT-7);key(STAB,f,location=sc_+Vector((-.16*q-.004*q*q,.045*q,.05*q-.0016*q*q)),rotation_euler=(math.radians(3.2*q),math.radians(-4.4*q),math.radians(2.0*q)))
        for o,t0,p,v,r in deb: k=max(0,f-t0);key(o,f,location=p+v*k+Vector((0,0,-.0009*k*k)),rotation_euler=[a*k for a in r],hide_render=f<t0)
        v=spline(BK,min(1,u));look(v[:3],v[3:6],v[6],f)
        k=1 if f>=HIT+4 else 0;shards.scale=(1,1,1)
        for o in shards.children: o.hide_render=o.location.x is None or f<HIT+R.uniform(1,10) and False or f<HIT+6;o.keyframe_insert('hide_render',frame=f)
    if S=='C':
        c=1;g=ease((u-.40)/.14);v=spline(CK,min(1,u));look(v[:3],v[3:6],v[6],f)
        if f==1:
            for o in STAB.children: o.hide_render=True
    for sw,gl in hits:
        sw.default_value=c;gl.default_value=g
        if S!='A': sw.keyframe_insert('default_value',frame=f)
        if S=='C': gl.keyframe_insert('default_value',frame=f)
    if S=='C':
        bb.inputs['Emission Strength'].default_value=.30*g;bb.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
        y=srgb('FFCC00');a=srgb('A9AFA2');bb.inputs['Base Color'].default_value=(*[lerp(a[i],y[i],g) for i in range(3)],1);bb.inputs['Base Color'].keyframe_insert('default_value',frame=f)
if S=='A':
    for o in shards.children: o.hide_render=True
# ------------------------------------------------ Rendern
s.frame_start=1;s.frame_end=NT;s.render.fps=FPS;s.render.fps_base=1;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=PC
s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
RD=os.path.join(HERE,'render')
def engine():
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=64
    if hasattr(s.eevee,'use_raytracing'): s.eevee.use_raytracing=True
    if hasattr(s.eevee,'use_shadows'): s.eevee.use_shadows=True
    s.render.use_motion_blur=(S!='C');s.render.motion_blur_shutter=.35
if MODE=='still':
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=16;s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.cycles.transparent_max_bounces=16;s.render.threads_mode='FIXED';s.render.threads=3
    for u in [float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 and ',' in sys.argv[3] else [U]:
        s.frame_set(1+round(u*(N-1)));s.render.filepath=os.path.join(HERE,'p',f'{S}_u{round(u*100):03d}.png');bpy.ops.render.render(write_still=True)
elif MODE=='frames12':
    engine();s.render.resolution_percentage=50;f0=1+round(U*(N-12));s.frame_start=f0;s.frame_end=f0+11;od=os.path.join(RD,f'probe{S}');s.render.filepath=os.path.join(od,'m_####');bpy.ops.render.render(animation=True)
    import numpy as np
    ims=[D.images.load(os.path.join(od,f'm_{f:04d}.png')) for f in range(f0,f0+12)];w_,h_=ims[0].size;g=8;sheet=np.ones(((h_+g)*3+g,(w_+g)*4+g,4),np.float32)*np.array([.1,.1,.1,1],np.float32)
    for i,im in enumerate(ims):
        a=np.empty(w_*h_*4,np.float32);im.pixels.foreach_get(a);r,c=2-i//4,i%4;sheet[g+r*(h_+g):g+r*(h_+g)+h_,g+c*(w_+g):g+c*(w_+g)+w_]=a.reshape(h_,w_,4)
    out=D.images.new('kontakt',sheet.shape[1],sheet.shape[0]);out.pixels.foreach_set(sheet.ravel());out.filepath_raw=os.path.join(RD,f'probe{S}_kontakt.png');out.file_format='PNG';out.save()
else:
    engine();s.render.resolution_percentage=100
    if MODE=='preview': s.frame_set(1+round(U*(N-1)));s.render.filepath=os.path.join(RD,f'preview{S}.png');bpy.ops.render.render(write_still=True)
    else: s.render.use_overwrite=False;s.render.filepath=os.path.join(RD,f's{S}','f_####');bpy.ops.render.render(animation=True);print(f'fertig: {NT} Bilder in {RD}/s{S}/')
