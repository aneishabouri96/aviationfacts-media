# P-51, zwei Piloten: 3D-Szenen.   blender -b -P scenes.py -- <szene> <still|preview|frames12|eevee> [u] [prozent]     (szene: 5b, 11, 12b)
# 5b  = P-51 setzt auf dem Feld auf und rollt auf McKennon zu     11 = McKennon allein auf dem Sitz (Boden)     12b = Green auf seinem Schoss (Flug)
import bpy,sys,math,random,os,json
from mathutils import Vector,Matrix
KOEPFE='--koepfe' in sys.argv
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);os.makedirs('p',exist_ok=True)
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
sys.argv=[a for a in sys.argv if a!='--koepfe'];S=sys.argv[1];MODE=sys.argv[2] if len(sys.argv)>2 else 'still';U=float(sys.argv[3]) if len(sys.argv)>3 else .5;PC=int(sys.argv[4]) if len(sys.argv)>4 else 34
FPS=30;FR={'5b':61,'11':67,'12b':57}[S];n=FR+15          # Schnittlaenge + 15 Bilder Reserve
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,'p51.blend'));s=bpy.context.scene;D=bpy.data
AC=D.objects['AC'];random.seed(4);R=math.radians;lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1,max(0,u));return u*u*(3-2*u)
HAZE=(.50,.55,.60,1)
def mat(n): m=D.materials.new(n);m.use_nodes=True;return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def haze(m,near=300,far=16000,mx=.90):
    n,l=m.node_tree.nodes,m.node_tree.links;out=n['Material Output'];src=out.inputs[0].links[0].from_socket
    c=n.new('ShaderNodeCameraData');r=n.new('ShaderNodeMapRange');r.inputs[1].default_value=near;r.inputs[2].default_value=far;r.inputs[4].default_value=1
    p=n.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=.72;q=n.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=mx
    e=n.new('ShaderNodeEmission');e.inputs[0].default_value=HAZE;x=n.new('ShaderNodeMixShader')
    l.new(c.outputs['View Distance'],r.inputs[0]);l.new(r.outputs[0],p.inputs[0]);l.new(p.outputs[0],q.inputs[0]);l.new(q.outputs[0],x.inputs[0]);l.new(src,x.inputs[1]);l.new(e.outputs[0],x.inputs[2]);l.new(x.outputs[0],out.inputs[0])
def flat(n,c,r=.9,near=250): m,_,_,b=mat(n);b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;haze(m,near);return m
def add(n,v,f,m,uv=None):
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.materials.append(m);o=D.objects.new(n,me);s.collection.objects.link(o);return o
def quad(n,x0,y0,x1,y1,z,m): return add(n,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],m)
# --- country side: ortho photo, tinted to a wet February green/brown
def ortho(n,f,size,ext):
    m,N,L,b=mat(n);g=N.new('ShaderNodeNewGeometry');mp=N.new('ShaderNodeMapping');mp.vector_type='POINT';mp.inputs[3].default_value=(1/size,1/size,1);mp.inputs[1].default_value=(.5,.5,0)
    t=N.new('ShaderNodeTexImage');t.image=D.images.load(os.path.join(HERE,'ortho',f));t.extension=ext;h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.62;h.inputs['Value'].default_value=.62
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=.95;x.inputs[7].default_value=(.56,.80,.40,1)
    L.new(g.outputs['Position'],mp.inputs[0]);L.new(mp.outputs[0],t.inputs[0]);L.new(t.outputs[0],h.inputs['Color']);L.new(h.outputs[0],x.inputs[6]);L.new(x.outputs[2],b.inputs['Base Color']);b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=.1;haze(m);return m
quad('OUT',-30000,-30000,30000,30000,-2,ortho('OUT','out.jpg',8000,'MIRROR'));quad('IN',-1250,-1250,1250,1250,-1,ortho('IN','in.jpg',2500,'EXTEND'))
def noisy(n,c0,c1,sc,rough=.95,bump=.3,c2=None):
    m,N,L,b=mat(n);g=N.new('ShaderNodeNewGeometry');a=N.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=sc;a.inputs['Detail'].default_value=9;k=N.new('ShaderNodeTexNoise');k.inputs['Scale'].default_value=sc*.018;k.inputs['Detail'].default_value=5
    r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.32;r.color_ramp.elements[1].position=.7;r.color_ramp.elements[0].color=(*c0,1);r.color_ramp.elements[1].color=(*c1,1)
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=.75
    r2=N.new('ShaderNodeValToRGB');r2.color_ramp.elements[0].position=.35;r2.color_ramp.elements[1].position=.65;r2.color_ramp.elements[0].color=(.42,.42,.38,1);r2.color_ramp.elements[1].color=(1.15,1.1,1,1)
    B=N.new('ShaderNodeBump');B.inputs['Strength'].default_value=bump;B.inputs['Distance'].default_value=.05
    for q in(a,k): L.new(g.outputs['Position'],q.inputs['Vector'])
    L.new(a.outputs[0],r.inputs[0]);L.new(k.outputs[0],r2.inputs[0]);L.new(r.outputs[0],x.inputs[6]);L.new(r2.outputs[0],x.inputs[7]);L.new(x.outputs[2],b.inputs['Base Color']);L.new(a.outputs[0],B.inputs['Height']);L.new(B.outputs[0],b.inputs['Normal']);b.inputs['Roughness'].default_value=rough;haze(m);return m
grass=noisy('grass',(.030,.050,.010),(.120,.130,.040),5,1,.8)
tree=flat('tree',(.030,.028,.020));bush=flat('bush',(.035,.042,.022))
def baum(k):        # zwei gekreuzte Bildflaechen, Wurzel bei z=0, Hoehe 1
    m,N,L,b=mat(f'baum{k}');t=N.new('ShaderNodeTexImage');t.image=D.images.load(os.path.join(HERE,'tex',f'baum{k}.png'));L.new(t.outputs[0],b.inputs['Base Color']);L.new(t.outputs[1],b.inputs['Alpha']);b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=0;haze(m,60,2200,.75)
    me=D.meshes.new('baum');me.from_pydata([(-.5,0,0),(.5,0,0),(.5,0,1),(-.5,0,1),(0,-.5,0),(0,.5,0),(0,.5,1),(0,-.5,1)],[],[(0,1,2,3),(4,5,6,7)]);uv=me.uv_layers.new();
    for i,c in enumerate([(0,0),(1,0),(1,1),(0,1)]*2): uv.data[i].uv=c
    me.materials.append(m);return me
B=[baum(k) for k in range(4)]
def tufts(cx,cy,R,n,x0):
    P=[];F=[]
    for i in range(26):
        a=random.uniform(0,6.28);r=random.uniform(0,.16);x,y=r*math.cos(a),r*math.sin(a);h=random.uniform(.07,.19);b=random.uniform(0,6.28);w=.006;lx,ly=random.uniform(-.07,-.01),random.uniform(-.03,.03);k=len(P)
        P+=[(x-w*math.cos(b),y-w*math.sin(b),0),(x+w*math.cos(b),y+w*math.sin(b),0),(x+lx,y+ly,h)];F.append((k,k+1,k+2))
    me=D.meshes.new('tuft');me.from_pydata(P,[],F);m,N,L,b=mat('blade');oi=N.new('ShaderNodeObjectInfo');r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.055,.09,.02,1);r.color_ramp.elements[1].color=(.20,.19,.07,1);L.new(oi.outputs['Random'],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.8;me.materials.append(m)
    k=0
    while k<n:
        x,y=cx+random.uniform(-R,R),cy+random.uniform(-R,R)
        if abs(x)<x0: continue
        o=D.objects.new('g',me);o.location=(x,y,-.12);o.scale=[random.uniform(.7,1.5)]*3;o.rotation_euler[2]=random.uniform(0,.8);s.collection.objects.link(o);k+=1
# --- Himmel, Sonne
w=D.worlds.new('w');s.world=w;w.use_nodes=True;N,L=w.node_tree.nodes,w.node_tree.links;bg=N['Background']
tc=N.new('ShaderNodeTexCoord');sep=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sep.inputs[0])
mz=N.new('ShaderNodeMath');mz.operation='MAXIMUM';mz.inputs[1].default_value=0;ad=N.new('ShaderNodeMath');ad.operation='ADD';ad.inputs[1].default_value=.10;L.new(sep.outputs[2],mz.inputs[0]);L.new(mz.outputs[0],ad.inputs[0])
dx=N.new('ShaderNodeMath');dx.operation='DIVIDE';dy=N.new('ShaderNodeMath');dy.operation='DIVIDE';L.new(sep.outputs[0],dx.inputs[0]);L.new(sep.outputs[1],dy.inputs[0]);L.new(ad.outputs[0],dx.inputs[1]);L.new(ad.outputs[0],dy.inputs[1])
cb=N.new('ShaderNodeCombineXYZ');L.new(dx.outputs[0],cb.inputs[0]);L.new(dy.outputs[0],cb.inputs[1])
n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=.85;n1.inputs['Detail'].default_value=10;n1.inputs['Roughness'].default_value=.56;n1.inputs['Distortion'].default_value=.35;L.new(cb.outputs[0],n1.inputs['Vector'])
rp=N.new('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].position=.30;e[0].color=(.20,.36,.60,1);e[1].position=.80;e[1].color=(.27,.30,.34,1);q=e.new(.44);q.color=(.80,.83,.86,1);q=e.new(.60);q.color=(.50,.53,.57,1);L.new(n1.outputs[0],rp.inputs[0])
hz=N.new('ShaderNodeMapRange');hz.inputs[1].default_value=0;hz.inputs[2].default_value=.20;hz.inputs[3].default_value=1;hz.inputs[4].default_value=0;L.new(sep.outputs[2],hz.inputs[0])
mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[7].default_value=(.60,.64,.68,1);L.new(hz.outputs[0],mx.inputs[0]);L.new(rp.outputs[0],mx.inputs[6]);L.new(mx.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=1.0
su=D.objects.new('sun',D.lights.new('sun','SUN'));su.data.energy=3.6;su.data.angle=.06;su.data.color=(1,.90,.76);su.rotation_euler=(math.radians(58),0,math.radians(-52));s.collection.objects.link(su)

# --- Figuren
class Man:
    def __init__(M_,who):
        with D.libraries.load(os.path.join(HERE,f'lib_{who}.blend')) as (a,b): b.objects=list(a.objects)
        for o in b.objects: s.collection.objects.link(o)
        M_.o=b.objects;M_.root=[o for o in b.objects if o.name.startswith('MAN')][0];M_.arm=[o for o in b.objects if o.type=='ARMATURE'][0];M_.P=json.load(open(f'poses_{who}.json'))
        M_.nm={x.name.replace('mixamorig:','').rsplit('_',1)[0]:x for x in M_.arm.pose.bones}
        for x in M_.arm.pose.bones: x.rotation_mode='QUATERNION'
    def pose(M_,k,loc,yaw,anchor='Hips'):      # anchor-Gelenk landet bei loc (Koordinaten des Elternobjekts)
        for q,v in M_.P[k]['q'].items(): M_.arm.pose.bones[q].rotation_quaternion=v
        a=Vector(M_.P[k]['pts'][anchor]) if anchor else Vector();M_.root.rotation_euler=(0,0,yaw);M_.root.location=Vector(loc)-Matrix.Rotation(yaw,3,'Z')@a;bpy.context.view_layer.update()
    def hd(M_,b): return M_.arm.matrix_world@M_.nm[b].head
    def aim(M_,b,c,d):
        bpy.context.view_layer.update();pb=M_.nm[b];q=(M_.hd(c)-M_.hd(b)).rotation_difference(Vector(d));R3=M_.arm.matrix_world.to_3x3().normalized()
        T=(R3.inverted()@q.to_matrix()@R3).to_4x4();h=pb.head.copy();pb.matrix=Matrix.Translation(h)@T@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
    def turn(M_,b,ax,deg):
        bpy.context.view_layer.update();pb=M_.nm[b];R3=M_.arm.matrix_world.to_3x3().normalized();a=(R3.inverted()@Vector(ax)).normalized();h=pb.head.copy()
        pb.matrix=Matrix.Translation(h)@Matrix.Rotation(R(deg),4,a)@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
    def reach(M_,S_,t,pole,hand):
        bpy.context.view_layer.update();A=M_.hd(S_+'Arm');E=M_.hd(S_+'ForeArm');H=M_.hd(S_+'Hand');t=Vector(t);l1=(E-A).length;l2=(H-E).length;d=t-A;q=min(d.length,(l1+l2)*.985);u=d.normalized()
        c=max(-1,min(1,(l1*l1+q*q-l2*l2)/(2*l1*q)));p=Vector(pole);p=(p-u*p.dot(u)).normalized();M_.aim(S_+'Arm',S_+'ForeArm',u*l1*c+p*l1*math.sqrt(1-c*c));M_.aim(S_+'ForeArm',S_+'Hand',A+u*q-M_.hd(S_+'ForeArm'));M_.aim(S_+'Hand',S_+'HandMiddle1',hand);print('Arm',S_,'Abstand',round(d.length,2),'Reichweite',round(l1+l2,2))
    def key(M_,b,f): M_.nm[b].keyframe_insert('rotation_quaternion',frame=f)
T0=Vector((0,-1.4,1.86))      # Rumpf- -> Flugzeugkoordinaten
cam=D.objects.new('cam',D.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_end=60000;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
def look(c,t,lens,f):
    cam.location=c;cam.rotation_euler=(Vector(t)-Vector(c)).to_track_quat('-Z','Y').to_euler('XYZ',cam.rotation_euler);cam.data.lens=lens
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f);cam.data.keyframe_insert('lens',frame=f)
def put(o,l,r,f):
    o.location=l;o.rotation_euler=r;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
def AC_P(p): return AC.matrix_world@(Vector(p)+T0)
AC.rotation_mode='YXZ';cutv=D.materials['hull'].node_tree.nodes['CUT'].outputs[0];KEY=[(i/(FR-1),i+1) for i in range(-1,n+1)]
def grassfield():
    quad('FIELD',-420,-300,420,520,-.03,grass)
    for i in range(760):      # kahle Baumreihen am Feldrand
        x=random.uniform(-420,420);y=random.choice([235,240,247,256])+.10*x+random.uniform(-4,4);h=random.uniform(9,17);o=D.objects.new('T',random.choice(B));o.location=(x,y,-.3);o.scale=(h,h,h);o.rotation_euler[2]=random.uniform(-.5,.5);s.collection.objects.link(o)
    P=[];F=[]                  # Unterholz: dunkler Streifen mit unruhiger Oberkante
    for i in range(1700): x=-425+i*.5;P+=[(x,250+.10*x,-1),(x,250+.10*x,2.2+1.1*math.sin(i*.21)*math.sin(i*.053)+random.uniform(-.5,.5))]
    F=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(1699)];add('HECKE',P,F,flat('hecke',(.050,.047,.034),1,60))
if S=='5b':
    grassfield();cam.data.clip_start=.8;cutv.default_value=0
    m=Man('mck');m.pose('STAND',(0,0,0),math.pi+R(-8),None)      # steht mit dem Ruecken zur Kamera und winkt
    a0,a1=Vector((4.6,56,0)),Vector((.75,25,0));yaw=math.atan2(-(a1-a0).x,(a1-a0).y)
    g=Man('green');g.root.parent=AC;g.pose('SIT',Vector((0,.22,.22))+T0,math.pi)
    q0={b:m.nm[b].rotation_quaternion.copy() for b in('LeftForeArm','RightForeArm')}
    for u,f in KEY:
        p=a0.lerp(a1,u*(1.12-.12*u));z=1.15*(1-ease(u/.42));k=ease((u-.40)/.5);bump=.03*math.sin(u*31)*(1 if u>.42 else 0)*(1-.5*k)
        put(AC,(p.x,p.y,z+bump*.4),(R(lerp(7.5,5.0,ease(u/.45))+bump*8),R(1.6*math.sin(u*5.5)*(1-ease(u/.5))),yaw),f)
        look((lerp(1.55,1.30,u),lerp(-6.6,-6.2,u),lerp(1.75,1.70,u)),(lerp(-1.15,-1.2,u),30,lerp(1.15,.75,u)),lerp(44,45,u),f)
        for b,sg in(('LeftForeArm',1),('RightForeArm',-1)):
            m.nm[b].rotation_quaternion=q0[b];m.turn(b,(0,1,0),sg*24*math.sin(u*9.5+.6));m.key(b,f)
    tufts(1,-1,13,7000,0)
else:
    AC.location=(0,0,0);cutv.default_value=1
    m=Man('mck');m.root.parent=AC;m.pose('SIT',Vector((0,.10,.165))+T0,math.pi)
    # Haende neben den Oberschenkeln
    if S=='11':
        grassfield();cam.data.clip_start=.7;AC.rotation_euler=(R(11),0,0);bpy.context.view_layer.update()
        gl=D.objects['GLASS'];gl.location=T0+Vector((0,-1.02,.075))      # Haube zurueckgeschoben
        q0=m.nm['Head'].rotation_quaternion.copy()
        for u,f in KEY:
            e=ease(u);put(AC,(0,0,.004*math.sin(f*1.9)),(R(11),R(.12*math.sin(f*1.3)),0),f)
            look(AC_P((lerp(-2.85,-2.60,e),lerp(1.75,1.45,e),lerp(2.35,2.15,e))),AC_P((-.02,.34,.42)),lerp(42,45,e),f)
            m.nm['Head'].rotation_quaternion=q0;m.turn('Head',(0,0,1),lerp(-6,-30,ease(u*1.3-.1)));m.turn('Head',(1,0,0),6);m.key('Head',f)
    else:
        cam.data.clip_start=.7
        for o in D.objects:
            if o.name in('IN','OUT'): o.hide_render=True
        c,N,L,b=mat('wolken');g_=N.new('ShaderNodeNewGeometry');a=N.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=.0015;a.inputs['Detail'].default_value=4;a.inputs['Roughness'].default_value=.46;a.inputs['Distortion'].default_value=.0;L.new(g_.outputs['Position'],a.inputs['Vector']);r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.30;r.color_ramp.elements[0].color=(.14,.23,.36,1);r.color_ramp.elements[1].position=.66;r.color_ramp.elements[1].color=(.93,.94,.95,1);q=r.color_ramp.elements.new(.46);q.color=(.62,.68,.75,1);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=45;L.new(a.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);L.new(a.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=1;haze(c,1500,20000);quad('DECK',-30000,-30000,30000,30000,-950,c)
        g=Man('green');g.root.parent=AC;g.pose('SIT',Vector((0,.40,.315))+T0,math.pi)
        # Bone 'Left' liegt nach der Drehung bei +X?  Seite nach Weltposition bestimmen
        L_,R_=('Left','Right') if g.hd('LeftArm').x<g.hd('RightArm').x else ('Right','Left')
        g.reach(R_,Vector((.055,.665,.50))+T0,(.8,-.1,-.6),(-.30,.75,.10));g.reach(L_,Vector((-.055,.655,.455))+T0,(-.75,-.2,-.6),(.35,.75,.05))      # beide Haende am Knueppel
        gh=g.nm['Head'].rotation_quaternion.copy();mh=m.nm['Head'].rotation_quaternion.copy()
        for u,f in KEY:
            e=ease(u);put(AC,(0,u*FR/FPS*95,.06*math.sin(u*4)),(R(1.5),R(2.2*math.sin(u*2.6+.4)),0),f);bpy.context.view_layer.update()
            look(AC_P((lerp(-2.85,-2.62,e),lerp(1.70,1.35,e),lerp(2.05,1.85,e))),AC_P((-.02,.38,.46)),lerp(42,45,e),f)
            g.nm['Head'].rotation_quaternion=gh;g.turn('Head',(0,0,1),lerp(10,-10,ease(u)));g.key('Head',f);m.nm['Head'].rotation_quaternion=mh;m.turn('Head',(0,0,1),lerp(-16,-24,e));m.key('Head',f)
s.frame_start=1;s.frame_end=n;s.render.fps=FPS;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=PC;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.32 if S!='12b' else .1
if KOEPFE:      # Bildlage der Koepfe fuer die Namensschilder
    from bpy_extras.object_utils import world_to_camera_view as W2
    J={}
    for u,f in((0,1),(.5,1+round(.5*(FR-1))),(1,FR)):
        s.frame_set(f);bpy.context.view_layer.update()
        for w_,o in(('mck',m),('green',g if S=='12b' else m)): p=W2(s,cam,o.hd('Head')+Vector((0,0,.12)));J.setdefault(w_,[]).append((u,round(p.x*1080),round((1-p.y)*1920)))
    json.dump(J,open(f'koepfe_{S}.json','w'));print(J)
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.35
def eevee():
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=48;s.eevee.use_raytracing=True;s.render.image_settings.file_format='PNG';s.render.image_settings.compression=15;s.render.resolution_percentage=100
if MODE=='still':
    s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=True;s.cycles.max_bounces=5;s.cycles.transparent_max_bounces=12;s.render.threads_mode='FIXED';s.render.threads=3
    s.frame_set(1+round(U*(FR-1)));s.render.filepath=os.path.join(HERE,'p',f'S{S}_u{round(U*100):03d}.png');bpy.ops.render.render(write_still=True)
elif MODE=='preview': eevee();s.frame_set(1+round(U*(FR-1)));s.render.filepath=os.path.join(HERE,'p',f'E{S}_u{round(U*100):03d}.png');bpy.ops.render.render(write_still=True)
elif MODE=='frames12': eevee();s.render.resolution_percentage=50;s.frame_start=1+round(U*(FR-1));s.frame_end=s.frame_start+11;s.render.filepath=os.path.join(HERE,'render','probe'+S,'m_####');bpy.ops.render.render(animation=True)
elif MODE=='eevee': eevee();s.render.use_overwrite=False;s.render.filepath=os.path.join(HERE,'render','s'+S,'f_####');bpy.ops.render.render(animation=True)
if MODE=='frames12':      # Kontaktbogen 4x3
    import numpy as np
    W_,H_=540,960;K=np.zeros((3*H_,4*W_,4),np.float32);d=os.path.join(HERE,'render','probe'+S)
    for i in range(12):
        im=D.images.load(os.path.join(d,f'm_{s.frame_start+i:04d}.png'));a=np.array(im.pixels[:],np.float32).reshape(im.size[1],im.size[0],4);r,c=divmod(i,4);K[(2-r)*H_:(3-r)*H_,c*W_:(c+1)*W_]=a[:H_,:W_]
    K=K[::2,::2];o=D.images.new('kontakt',K.shape[1],K.shape[0]);o.pixels[:]=K.ravel().tolist();o.filepath_raw=os.path.join(HERE,'render',f'probe{S}_kontakt.png');o.file_format='PNG';o.save();print('Kontaktbogen',o.filepath_raw)
