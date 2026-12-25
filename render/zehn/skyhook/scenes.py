# Skyhook 3D.  Mac: blender -b -P scenes.py -- <nr> eevee|frames12|preview [u]     Container: python3 scenes.py <nr> still [u] [prozent]
#   eevee = Endlauf 1080x1920; frames12 = 12-Bilder-Bewegungsprobe in halber Groesse mit Kontaktbogen; preview = ein Einzelbild
#   nr = Szenennummer im Short: 10,11,12,13,19 (Abheben, 5 Kameras)  15 (Einziehen hinter der P2V)
import bpy,sys,math,random,os,json
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__))
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
S=int(sys.argv[1]);MODE=sys.argv[2] if len(sys.argv)>2 else 'still';UL=[float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else [.5];U=UL[0];PC=int(sys.argv[4]) if len(sys.argv)>4 else 33
FPS=30;FRAMES={10:59,11:60,12:93,13:53,15:95,19:53}[S]+6;T=lambda u:u*(FRAMES-1)/FPS     # Schnittlaenge + 6 Bilder Reserve
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,'lib_man.blend'));s=bpy.context.scene;D=bpy.data;R=math.radians;random.seed(7)
POSE=json.loads(s['poses']);MAN=D.objects['MAN'];ARM=[o for o in MAN.children_recursive if o.type=='ARMATURE'][0]
lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1,max(0,u));return u*u*(3-2*u)
def load(f):
    with D.libraries.load(os.path.join(HERE,f)) as (a,b): b.objects=a.objects
    for o in b.objects:
        if o and o.name not in s.collection.objects: s.collection.objects.link(o)
    return b.objects
HAZE=(.58,.68,.80,1)
def mat(n): m=D.materials.new(n);m.use_nodes=True;return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def haze(m,near=150,far=9000,mx=.88):
    n,l=m.node_tree.nodes,m.node_tree.links;out=n['Material Output'];src=out.inputs[0].links[0].from_socket
    c=n.new('ShaderNodeCameraData');r=n.new('ShaderNodeMapRange');r.inputs[1].default_value=near;r.inputs[2].default_value=far;r.inputs[4].default_value=1
    p=n.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=.65;q=n.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=mx
    e=n.new('ShaderNodeEmission');e.inputs[0].default_value=HAZE;x=n.new('ShaderNodeMixShader')
    l.new(c.outputs['View Distance'],r.inputs[0]);l.new(r.outputs[0],p.inputs[0]);l.new(p.outputs[0],q.inputs[0]);l.new(q.outputs[0],x.inputs[0]);l.new(src,x.inputs[1]);l.new(e.outputs[0],x.inputs[2]);l.new(x.outputs[0],out.inputs[0])
def flat(n,c,r=.9): m,_,_,b=mat(n);b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;haze(m);return m
def add(n,v,f,m):
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.materials.append(m);o=D.objects.new(n,me);s.collection.objects.link(o);return o
def quad(n,x0,y0,x1,y1,z,m): return add(n,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],m)
# --- Landschaft: Luftbild IGN (Licence Ouverte), sommerlich getoent
def ortho(n,f,size,ext):
    m,N,L,b=mat(n);g=N.new('ShaderNodeNewGeometry');mp=N.new('ShaderNodeMapping');mp.vector_type='POINT';mp.inputs[3].default_value=(1/size,1/size,1);mp.inputs[1].default_value=(.5,.5,0)
    t=N.new('ShaderNodeTexImage');t.image=D.images.load(os.path.join(HERE,'ortho',f));t.extension=ext;h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.9;h.inputs['Value'].default_value=.72
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=.8;x.inputs[7].default_value=(.62,.88,.42,1)
    L.new(g.outputs['Position'],mp.inputs[0]);L.new(mp.outputs[0],t.inputs[0]);L.new(t.outputs[0],h.inputs['Color']);L.new(h.outputs[0],x.inputs[6]);L.new(x.outputs[2],b.inputs['Base Color']);b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=.1
    if S==15:   # aus der Hoehe selbstleuchtend: EEVEE-Schatten lassen die grosse Flaeche sonst flackern
        L.remove(b.inputs['Base Color'].links[0]);b.inputs['Base Color'].default_value=(0,0,0,1);b.inputs['Specular IOR Level'].default_value=0;L.new(x.outputs[2],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=1.7
    haze(m);return m
quad('OUT',-30000,-30000,30000,30000,-2.5,ortho('OUT','out.jpg',8000,'MIRROR')).visible_shadow=False     # ebene Flaechen werfen keinen Schatten auf sich selbst (sonst EEVEE-Streifen und Helligkeitsspruenge)
if S==15: quad('IN',-1250,-1250,1250,1250,-1,ortho('IN','in.jpg',2500,'EXTEND'))
# --- Himmel: Sommerblau mit Quellwolken
w=D.worlds.new('w');s.world=w;w.use_nodes=True;N,L=w.node_tree.nodes,w.node_tree.links;bg=N['Background']
def nm_(op,a,b=None):
    q=N.new('ShaderNodeMath');q.operation=op
    for k,v in enumerate((a,b)):
        if v is None: continue
        if isinstance(v,(int,float)): q.inputs[k].default_value=v
        else: L.new(v,q.inputs[k])
    return q.outputs[0]
tc=N.new('ShaderNodeTexCoord');sep=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sep.inputs[0]);zz=nm_('ADD',nm_('MAXIMUM',sep.outputs[2],0),.16)
cb=N.new('ShaderNodeCombineXYZ');L.new(nm_('DIVIDE',sep.outputs[0],zz),cb.inputs[0]);L.new(nm_('DIVIDE',sep.outputs[1],zz),cb.inputs[1]);cb.inputs[2].default_value={10:.4,19:.4,11:2.2,12:1.1,15:3.0}.get(S,0)
n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=1.15;n1.inputs['Detail'].default_value=10;n1.inputs['Roughness'].default_value=.55;n1.inputs['Distortion'].default_value=.25;L.new(cb.outputs[0],n1.inputs['Vector'])
rp=N.new('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].position=.50;e[0].color=(0,0,0,1);e[1].position=.66;e[1].color=(1,1,1,1);L.new(n1.outputs[0],rp.inputs[0])
gr=N.new('ShaderNodeValToRGB');e=gr.color_ramp.elements;e[0].position=0;e[0].color=(.55,.68,.84,1);e[1].position=.75;e[1].color=(.075,.19,.50,1);q=e.new(.22);q.color=(.24,.42,.74,1);L.new(sep.outputs[2],gr.inputs[0])
cl=N.new('ShaderNodeValToRGB');e=cl.color_ramp.elements;e[0].position=.55;e[0].color=(.93,.95,.98,1);e[1].position=.85;e[1].color=(.55,.60,.68,1);L.new(n1.outputs[0],cl.inputs[0])
mx=N.new('ShaderNodeMix');mx.data_type='RGBA';L.new(nm_('MULTIPLY',rp.outputs[0],.92),mx.inputs[0]);L.new(gr.outputs[0],mx.inputs[6]);L.new(cl.outputs[0],mx.inputs[7]);L.new(mx.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=.95
su=D.objects.new('sun',D.lights.new('sun','SUN'));su.data.energy=4.2;su.data.angle=.02;su.data.color=(1,.95,.86);su.rotation_euler=(R(44),0,R(38) if S!=15 else R(75));s.collection.objects.link(su)
# --- Wiese, Baumreihe, Bodenmannschaft (nur Szenen am Boden)
if S!=15:
    m,N,L,b=mat('grass');g=N.new('ShaderNodeNewGeometry');cols=[]
    for sc,c0,c1,p0,p1 in((3.2,(.052,.085,.018),(.16,.19,.055),.33,.68),(.10,(.55,.62,.5),(1.15,1.08,.92),.38,.62)):
        a=N.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=sc;a.inputs['Detail'].default_value=9;L.new(g.outputs['Position'],a.inputs['Vector']);r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=p0;r.color_ramp.elements[1].position=p1;r.color_ramp.elements[0].color=(*c0,1);r.color_ramp.elements[1].color=(*c1,1);L.new(a.outputs[0],r.inputs[0]);cols.append(r.outputs[0])
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(cols[0],x.inputs[6]);L.new(cols[1],x.inputs[7]);L.new(x.outputs[2],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.95;b.inputs['Specular IOR Level'].default_value=.1;haze(m,60)
    quad('FIELD',-260,-260,260,320,0,m).visible_shadow=False
    dirt=flat('dirt',(.27,.215,.14));dirt2=flat('dirt2',(.20,.165,.105))
    def strip(P,wd,z,mm):
        V=[];F=[]
        for i,p in enumerate(P):
            a,b_=Vector(P[max(i-1,0)]),Vector(P[min(i+1,len(P)-1)]);d=(b_-a).normalized();q=Vector((-d.y,d.x))*wd/2*random.uniform(.8,1.15);V+=[(*(Vector(p)+q),z),(*(Vector(p)-q),z)]
        add('strip',V,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(P)-1)],mm)
    for off in(-.95,.95): strip([(8.5+off+2.2*math.sin(y/17.),y) for y in range(-120,200,2)],.75,.01,dirt if off>0 else dirt2)
    tree=flat('tree',(.028,.048,.016))
    def blob():
        P=[];F=[];bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);o=bpy.context.object;V=[v.co.copy() for v in o.data.vertices];Q=[tuple(f.vertices) for f in o.data.polygons];D.objects.remove(o)
        for i in range(40):
            a=random.uniform(0,6.28);z=random.uniform(-.6,1);R0=(1-abs(z-.1)*.7)*random.uniform(.2,.95);c=Vector((R0*math.cos(a),R0*math.sin(a),z));q=random.uniform(.16,.34);k=len(P);P+=[c+Vector(v)*q*random.uniform(.6,1.35) for v in V];F+=[tuple(j+k for j in f) for f in Q]
        me=D.meshes.new('tree');me.from_pydata(P,[],F);me.materials.append(tree);return me
    B=[blob() for _ in range(5)]
    for i in range(620):
        a=random.uniform(0,math.tau);r=random.uniform(150,215);h=random.uniform(4.5,8.5);o=D.objects.new('T',random.choice(B));o.location=(r*math.cos(a),r*math.sin(a)+25,h*.85);o.scale=(h*.85,h*.85,h);o.rotation_euler[2]=random.uniform(0,6);s.collection.objects.link(o)
    def tufts(cx,cy,rad,n,free):
        ms=[]
        for col0,col1 in(((.05,.10,.018),(.19,.21,.07)),):
            m,N,L,b=mat('blade');oi=N.new('ShaderNodeObjectInfo');r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(*col0,1);r.color_ramp.elements[1].color=(*col1,1);L.new(oi.outputs['Random'],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.8
            for _ in range(3):
                P=[];F=[]
                for i in range(34):
                    a=random.uniform(0,6.28);q=random.uniform(0,.17);x,y=q*math.cos(a),q*math.sin(a);h=random.uniform(.05,.15);t=random.uniform(0,6.28);wd=.0045;lx,ly=random.uniform(-.06,.05),random.uniform(-.06,.05);k=len(P)
                    P+=[(x-wd*math.cos(t),y-wd*math.sin(t),0),(x+wd*math.cos(t),y+wd*math.sin(t),0),(x+lx,y+ly,h)];F.append((k,k+1,k+2))
                me=D.meshes.new('tuft');me.from_pydata(P,[],F);me.materials.append(m);ms.append(me)
        for _ in range(n):
            q=rad*math.sqrt(random.random());a=random.uniform(0,6.28);x,y=cx+q*math.cos(a),cy+q*math.sin(a)
            if math.hypot(x,(y+.25)*.8)<free: continue
            o=D.objects.new('g',random.choice(ms));o.location=(x,y,0);o.scale=[random.uniform(.6,1.4)]*3;o.rotation_euler[2]=random.uniform(0,6.28);s.collection.objects.link(o)
    if S in(10,19): tufts(0,0,7,7000,.33)
    if S==12: tufts(1.5,-6,9,7500,.33)
    if S==11: tufts(1,-6,8,6500,.33)
    if S==13:      # Lastwagen und Mannschaft als Groessenvergleich von oben
        ol=flat('olive',(.060,.072,.034));cv=flat('canvas',(.16,.165,.095));dk=flat('tyre',(.012,.012,.012));gl=flat('glass',(.02,.03,.04),.15)
        def box(x,y,z,a,b_,h,mm,rot,o0):
            o=add('box',[(-a/2,-b_/2,0),(a/2,-b_/2,0),(a/2,b_/2,0),(-a/2,b_/2,0),(-a/2,-b_/2,h),(a/2,-b_/2,h),(a/2,b_/2,h),(-a/2,b_/2,h)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],mm);c,q=math.cos(rot),math.sin(rot);o.location=(o0[0]+c*x-q*y,o0[1]+q*x+c*y,z);o.rotation_euler[2]=rot
        for o0,rot in(((10.4,19.5),-.05),):
            box(0,-1.2,.95,2.2,3.9,1.75,cv,rot,o0);box(0,-1.2,.75,2.3,4.0,.22,ol,rot,o0);box(0,1.75,.75,2.1,1.5,1.25,ol,rot,o0);box(0,2.35,1.45,1.8,.35,.5,gl,rot,o0);box(0,3.3,.75,1.6,1.7,.75,ol,rot,o0)
            for x in(-1,1):
                for y in(-2.4,-1.2,3.2): box(x,y,0,.3,1.0,1.0,dk,rot,o0)
def setpose(q,ar=ARM):
    for n,v in q.items(): ar.pose.bones[n].rotation_quaternion=v
def mix(a,b,u): u=min(1,max(0,u)); return {n:Quaternion(POSE[a]['q'][n]).slerp(Quaternion(POSE[b]['q'][n]),u) for n in POSE[a]['q']}
def crew(x,y,rot):      # stehende Helfer als unbewegte Kopien
    setpose(mix('STAND','STAND',0));bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for o in [c for c in MAN.children_recursive if c.type=='MESH' and c.name not in('GOGGLES',)]:
        me=D.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg);me.transform(o.matrix_world);c=D.objects.new('CREW',me);c.location=(x,y,0);c.rotation_euler[2]=rot;s.collection.objects.link(c)
        for i,mm in enumerate(me.materials):
            if mm and mm.name=='suit': me.materials[i]=D.materials.get('fatigue') or flat('fatigue',(.085,.095,.045))
            if mm and mm.name=='helm': me.materials[i]=D.materials.get('cap') or flat('cap',(.075,.08,.04))
if S==13:
    for x,y,r in((5.2,2.2,1.9),(6.3,1.0,1.7),(4.6,-3.6,2.4)): crew(x,y,r)
if S==12:
    for x,y,r in((-9.2,9,-.7),(-8.0,10,-.6)): crew(x,y,r)
AC=None
if S in(11,15): load('lib_p2v.blend');AC=D.objects['AC'];AC.rotation_mode='XYZ';HL=Vector(AC['hatch'])
# --- Seil: Segmente, jede Bildnummer neu gesetzt
rm,_,_,rb=mat('rope');rb.inputs['Base Color'].default_value=(.86,.80,.62,1);rb.inputs['Roughness'].default_value=.6;rb.inputs['Emission Color'].default_value=(.86,.80,.62,1);rb.inputs['Emission Strength'].default_value=.18
sm=flat('strap2',(.045,.042,.030),.8)
SEG=[]
def seg(i,a,b,r,f):
    while len(SEG)<=i:
        bpy.ops.mesh.primitive_cylinder_add(radius=1,depth=1,vertices=12);o=bpy.context.object;o.data.materials.append(rm if len(SEG)>=2 else sm);o.rotation_mode='QUATERNION';[setattr(p,'use_smooth',True) for p in o.data.polygons];SEG.append(o)
    a,b=Vector(a),Vector(b);o=SEG[i];o.location=(a+b)/2;o.scale=(r,r,(b-a).length);o.rotation_quaternion=(b-a).to_track_quat('Z','Y')
    for k in('location','scale','rotation_quaternion'): o.keyframe_insert(k,frame=f)
bpy.ops.mesh.primitive_torus_add(major_radius=.045,minor_radius=.009);RING=bpy.context.object;mr,_,_,b=mat('ring');b.inputs['Base Color'].default_value=(.6,.6,.6,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.3;RING.data.materials.append(mr)
MAN.rotation_mode='XYZ'
def man(q,loc,rot,f):
    """Pose, Ort des Bezugspunkts (Fuesse auf z=0 in Ruhelage), Drehung"""
    setpose(q);MAN.location=loc;MAN.rotation_euler=rot;MAN.keyframe_insert('location',frame=f);MAN.keyframe_insert('rotation_euler',frame=f)
    for n in q: ARM.pose.bones[n].keyframe_insert('rotation_quaternion',frame=f)
    bpy.context.view_layer.update()
    P={b.name.replace('mixamorig:','').rsplit('_',1)[0]:ARM.matrix_world@b.head for b in ARM.pose.bones};return P
def bridle(P,up,f,far,r,ln=.86):
    n=(P['Neck']+P['Spine2'])/2;L_,R_=P['LeftArm'],P['RightArm'];up=Vector(up).normalized();mid=(L_+R_)/2;fw=(P['Spine2']-P['Neck']).cross(L_-R_).normalized();fw=fw if fw.dot(P['LeftFoot']*0+Vector((0,0,0)))>=0 else fw
    k=P['Neck']+up*ln;side=(L_-R_).normalized()
    for i,sg in((0,1),(1,-1)): seg(i,mid+side*.165*sg+up*.045,k,.0125,f)
    RING.location=k;RING.rotation_euler=(R(90),0,R(20));RING.keyframe_insert('location',frame=f)
    seg(2,k,far,r,f);return k
cam=D.objects.new('cam',D.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_end=60000;cam.data.clip_start={11:1,12:1,15:1}.get(S,.5)      # nicht kleiner: sonst flackern Bodenflaechen in EEVEE
cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
def camera(c,t,lens,f,roll=0):
    cam.location=c;qt=(Vector(t)-Vector(c)).to_track_quat('-Z','Y')@Quaternion((0,0,1),roll);cam.rotation_mode='QUATERNION';cam.rotation_quaternion=qt;cam.data.lens=lens
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
def ac(loc,rot,f):
    AC.location=loc;AC.rotation_euler=rot;AC.keyframe_insert('location',frame=f);AC.keyframe_insert('rotation_euler',frame=f);bpy.context.view_layer.update()
SITZ=-.915
def step(u,f):
    t=T(u)
    if S in(10,11,19):
        q=mix('SIT','HANG',.02+.015*math.sin(t*2.2));P=man(q,(0,0,SITZ),(0,0,.012*math.sin(t*1.7)),f);sw=.35*math.sin(t*1.1+.5)
        bridle(P,(0,.02,1),f,(1.5+sw,3,150),{10:.0065,11:.017,19:.0062}[S])
    if S==10: camera((lerp(1.75,1.35,u),lerp(-2.95,-2.65,u),lerp(.95,.88,u)),(.02,-.22,lerp(.47,.43,u)),41,f)
    if S==11:
        y=lerp(330,205,u);ac((6,y,137),(R(1.2*math.sin(t*2)),R(-2),R(90)),f)
        camera((lerp(2.6,2.1,u),lerp(-9.6,-9.0,u),1.35),(lerp(1.4,1.5,u),20,lerp(6.6,8.0,u)),27,f)
    if S==12:
        k=max(0,t-.62);z=1.15*min(k,.9)**2*2.1+(max(0,k-.9)*4.5) if k else 0;a=ease(k/.55);sw=.10*math.sin(k*3.2)*min(1,k)
        q=mix('SIT','HANG',a);P=man(q,(.0,.25*z*.12,lerp(SITZ,.12,a)+z),(sw-.42*a,0,.75*ease(k/2.2)-.15*a),f);tq=ease(t/.55)
        bridle(P,(0,lerp(.10,.05,tq),1),f,(lerp(3.5,.4,tq),lerp(9,2.5,tq),150),.012)
        cz=lerp(1.0,1.0+z*.42,1);zz_=lerp(1.0,z+1.0,ease(k/.9));camera((lerp(3.6,4.4,ease(u)),lerp(-6.6,-8.6,ease(u)),cz),(.1,.1,zz_+.35),34,f)
    if S==13:
        z=lerp(20,31,u);sw=.07*math.sin(t*3);q=mix('HANG','FLY',.72+.10*math.sin(t*2.4));P=man(q,(0,lerp(0,.8,u),z),(R(-34)+sw,.05*math.sin(t*2),lerp(.25,.05,u)),f)
        bridle(P,(.05,-.30,1),f,(P['Neck'].x+2.2,P['Neck'].y-6.0,P['Neck'].z+34),.008);c=P['Spine2'];camera((c.x-1.05,c.y-1.35,c.z+3.0),(c.x+.12,c.y+.12,c.z-.65),30,f)
    if S==19:
        k=ease((u-.12)/.88);camera((lerp(.75,.95,u),lerp(-1.75,-1.95,u),lerp(.92,1.02,u)),(lerp(.0,.05,k),lerp(-.05,.05,k),lerp(.52,.86,k)),lerp(58,35,k),f)
    if S==15:
        base=Vector((lerp(6,-4,u),0,140));ro=(R(1.0*math.sin(t*1.3)),R(-2.5),0);ac(base,ro,f);M_=AC.matrix_world;h=M_@HL
        L_=lerp(19.5,2.35,ease(u*.97)**.92);an=R(lerp(21,33,u));d=Vector((math.cos(an),.02*math.sin(t*2),-math.sin(an)));ne=h+d*L_
        up=-d;tilt=lerp(R(48),R(30),u)          # Koerper haengt schraeg am Seil, Kopf zum Flugzeug
        q=mix('FLY','HANG',.10+.12*math.sin(t*3.1)+.45*ease((u-.75)/.25));ex=(-tilt,0,R(-90)+.10*math.sin(t*2.3));Rm=Matrix.Rotation(ex[2],4,'Z')@Matrix.Rotation(ex[0],4,'X')
        nk=Vector(POSE['FLY']['pts']['Neck']);loc=ne-(Rm@nk);P=man(q,loc,ex,f);bridle(P,(h-P['Neck']).normalized(),f,h,.022)
        c0=M_@Vector((30.5,-7.6,-13.6));c1=M_@Vector((10.4,-5.2,-8.6));e_=ease(u);c=c0.lerp(c1,e_);t0=M_@Vector((6.3,.6,-4.4));t1=M_@Vector((2.2,.1,-3.3));camera(c,t0.lerp(t1,e_),lerp(21,25,e_),f)
for i in range(-1,FRAMES+1): step(i/(FRAMES-1),i+1)
try:
    for a in D.actions:
        for fc in getattr(a,'fcurves',[]):
            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
except Exception: pass
s.frame_start=1;s.frame_end=FRAMES;s.render.fps=FPS;s.render.resolution_x=1080;s.render.resolution_y=1920;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.5 if S==15 else .25;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.4
def shot(f,p): s.frame_set(f);s.render.filepath=p;bpy.ops.render.render(write_still=True)
if MODE=='still':
    s.render.resolution_percentage=PC;s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.render.threads_mode='FIXED';s.render.threads=2;os.makedirs(HERE+'/p',exist_ok=True);[shot(1+round(q*(FRAMES-1)),f'{HERE}/p/S{S}_u{round(q*100):03d}.png') for q in UL]
else:
    s.render.engine=os.environ.get('SKY_ENGINE','BLENDER_EEVEE');s.eevee.taa_render_samples=48;s.eevee.use_raytracing=True;s.render.image_settings.file_format='PNG';s.render.image_settings.compression=15;s.render.resolution_percentage=100
    if MODE=='preview': shot(1+round(U*(FRAMES-1)),f'{HERE}/render/preview{S}_u{int(U*100):03d}.png')
    elif MODE=='frames12':
        s.render.resolution_percentage=50;f0=1+round(U*(FRAMES-12));od=f'{HERE}/render/probe{S}'      # 12 Bilder am Stueck, dazu Kontaktbogen 4x3
        s.render.use_overwrite=True;s.frame_start=f0;s.frame_end=f0+11;s.render.filepath=od+'/m_####';bpy.ops.render.render(animation=True)
        import numpy as np
        ims=[D.images.load(f'{od}/m_{f:04d}.png') for f in range(f0,f0+12)];w_,h_=ims[0].size;g=8;sh=np.ones(((h_+g)*3+g,(w_+g)*4+g,4),np.float32)*np.array([.1,.1,.1,1],np.float32)
        for i,im in enumerate(ims):
            a=np.empty(w_*h_*4,np.float32);im.pixels.foreach_get(a);r_,c_=2-i//4,i%4;sh[g+r_*(h_+g):g+r_*(h_+g)+h_,g+c_*(w_+g):g+c_*(w_+g)+w_]=a.reshape(h_,w_,4)
        o=D.images.new('kontakt',sh.shape[1],sh.shape[0]);o.pixels.foreach_set(sh.ravel());o.filepath_raw=f'{HERE}/render/probe{S}_kontakt.png';o.file_format='PNG';o.save();print('Bewegungsprobe:',o.filepath_raw)
    elif MODE=='eevee': s.render.use_overwrite=False;s.render.filepath=f'{HERE}/render/s{S}/f_####';bpy.ops.render.render(animation=True);print(f'fertig: {FRAMES} Bilder in {HERE}/render/s{S}/')
