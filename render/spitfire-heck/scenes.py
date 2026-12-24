# usage: python3 scenes.py <scene> <still|eevee|preview> [u] [scale%]   or   blender -b -P scenes.py -- <scene> eevee
#     world: runway along +Y, aircraft origin = main wheels
import bpy,sys,math,random,os
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);os.makedirs('p',exist_ok=True)
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
from mathutils import Vector
S=int(sys.argv[1]);MODE=sys.argv[2] if len(sys.argv)>2 else 'still';U=float(sys.argv[3]) if len(sys.argv)>3 else .5;PC=int(sys.argv[4]) if len(sys.argv)>4 else 40
FPS=30
DUR={1:3.25,2:2.0,3:2.15,14:2.9,4:2.2,15:1.6,5:2.3,6:2.4,7:2.05,8:3.0,16:2.05,9:2.6,10:2.25,17:2.35,11:1.9,12:1.3,18:1.75,13:3.1}   # cut length; every clip gets 6 spare frames
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,'lib.blend'));s=bpy.context.scene;D=bpy.data
AC=D.objects['AC'];PROP=D.objects['PROP'];random.seed(4)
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
# --- airfield
def noisy(n,c0,c1,sc,rough=.95,bump=.3,c2=None):
    m,N,L,b=mat(n);g=N.new('ShaderNodeNewGeometry');a=N.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=sc;a.inputs['Detail'].default_value=9;k=N.new('ShaderNodeTexNoise');k.inputs['Scale'].default_value=sc*.018;k.inputs['Detail'].default_value=5
    r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.32;r.color_ramp.elements[1].position=.7;r.color_ramp.elements[0].color=(*c0,1);r.color_ramp.elements[1].color=(*c1,1)
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=.75
    r2=N.new('ShaderNodeValToRGB');r2.color_ramp.elements[0].position=.35;r2.color_ramp.elements[1].position=.65;r2.color_ramp.elements[0].color=(.42,.42,.38,1);r2.color_ramp.elements[1].color=(1.15,1.1,1,1)
    B=N.new('ShaderNodeBump');B.inputs['Strength'].default_value=bump;B.inputs['Distance'].default_value=.05
    for q in(a,k): L.new(g.outputs['Position'],q.inputs['Vector'])
    L.new(a.outputs[0],r.inputs[0]);L.new(k.outputs[0],r2.inputs[0]);L.new(r.outputs[0],x.inputs[6]);L.new(r2.outputs[0],x.inputs[7]);L.new(x.outputs[2],b.inputs['Base Color']);L.new(a.outputs[0],B.inputs['Height']);L.new(B.outputs[0],b.inputs['Normal']);b.inputs['Roughness'].default_value=rough;haze(m);return m
grass=noisy('grass',(.022,.040,.009),(.095,.110,.035),5,1,.8);conc=noisy('conc',(.11,.11,.105),(.24,.235,.22),7,.7,.15);tar=noisy('tar',(.030,.031,.032),(.105,.104,.098),9,.55,.25)
pts=[(620*math.cos(a)*(1+.10*math.sin(3*a+1)),900*math.sin(a)*(1+.06*math.cos(4*a))) for a in [i*math.tau/96 for i in range(96)]]
add('FIELD',[(x,y,-.12) for x,y in pts],[tuple(range(96))],grass)
def strip(n,P,w,z,m):
    v=[];f=[]
    for i,p in enumerate(P):
        a,b=Vector(P[max(i-1,0)]),Vector(P[min(i+1,len(P)-1)]);d=(b-a).normalized();q=Vector((-d.y,d.x))*w/2;p=Vector(p);v+=[(*(p+q),z),(*(p-q),z)]
    f=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(P)-1)];return add(n,v,f,m)
strip('RWY1',[(0,-650),(0,650)],46,.0,tar);strip('RWY2',[(-480,-420),(480,300)],46,-.05,conc);strip('RWY3',[(-470,330),(470,-330)],46,-.07,conc)
strip('PERI',[(x*.80,y*.78) for x,y in pts]+[(pts[0][0]*.80,pts[0][1]*.78)],15,-.03,conc)
strip('TAXI',[(-150,-715),(-60,-640),(-40,-625),(-20,-610),(0,-590)],15,-.02,conc)
jo=flat('joint',(.05,.05,.05))
for k in range(-650,651,25): quad('J',-23,k,23,k+.10,.004,jo)
# trees, hangars, tower
tree=flat('tree',(.030,.028,.020));bush=flat('bush',(.035,.042,.022));hang=flat('hangar',(.055,.062,.042));brick=flat('brick',(.20,.17,.14));white=flat('white',(.6,.6,.57));glass=flat('glass',(.03,.04,.05),.15)
def blob():
    P=[];F=[]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);o=bpy.context.object;V=[v.co.copy() for v in o.data.vertices];Q=[tuple(f.vertices) for f in o.data.polygons];D.objects.remove(o)
    for i in range(38):
        a=random.uniform(0,6.28);z=random.uniform(-.45,1);R0=(1-abs(z-.15)*.75)*random.uniform(.2,.95);c=Vector((R0*math.cos(a),R0*math.sin(a),z));q=random.uniform(.16,.34);k=len(P)
        P+=[c+Vector(v)*q*random.uniform(.6,1.35) for v in V];F+=[tuple(j+k for j in f) for f in Q]
    k=len(P);P+=[Vector((x*.07,y*.07,z)) for z in(-1.1,.2) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))];F+=[(k+i,k+(i+1)%4,k+4+(i+1)%4,k+4+i) for i in range(4)]
    me=D.meshes.new('tree');me.from_pydata(P,[],F);me.materials.append(tree);return me
B=[blob() for _ in range(5)]
for i in range(1500):
    a=random.uniform(0,math.tau);r=random.choice([1.02,1.03,1.04,1.05])*random.uniform(.995,1.01)
    if math.sin(a*7)+math.sin(a*3+1)<-.5: continue
    h=random.uniform(3.2,6.5);o=D.objects.new('T',random.choice(B));o.location=(620*math.cos(a)*r*1.05,900*math.sin(a)*r*1.05,h*1.0);o.scale=(h*.9,h*.9,h);o.rotation_euler[2]=random.uniform(0,6);s.collection.objects.link(o)
def box(x,y,w,d,h,m,z=0,rot=0):
    o=add('box',[(-w/2,-d/2,0),(w/2,-d/2,0),(w/2,d/2,0),(-w/2,d/2,0),(-w/2,-d/2,h),(w/2,-d/2,h),(w/2,d/2,h),(-w/2,d/2,h)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],m);o.location=(x,y,z);o.rotation_euler[2]=rot;return o
def hangar(x,y,rot):
    box(x,y,36,70,8.8,hang,0,rot);o=add('roof',[(-18.3,-35.3,8.8),(18.3,-35.3,8.8),(18.3,35.3,8.8),(-18.3,35.3,8.8),(0,-35.3,12),(0,35.3,12)],[(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5)],hang);o.location=(x,y,0);o.rotation_euler[2]=rot
    c,sn=math.cos(rot),math.sin(rot);d=box(x+c*0+sn*35.2,y-c*35.2,30,.3,7.6,flat('door',(.035,.04,.03)),0,rot)
hangar(-330,120,.5);hangar(-370,30,.5);hangar(390,-180,-1.0)
box(-170,60,11,10,7,white);box(-170,60,7,5,2.4,glass,7);box(-215,95,8,22,3.2,brick,0,.2);box(-150,100,8,18,3,brick,0,-.1);box(-240,50,7,26,3,brick,0,.4)
# windsock
wx,wy=(13,-52) if S==3 else (60,-150)
bpy.ops.mesh.primitive_cylinder_add(radius=.06,depth=7,location=(wx,wy,3.5));bpy.context.object.data.materials.append(white)
bpy.ops.mesh.primitive_cone_add(radius1=.45,radius2=.2,depth=3.4,location=(wx-1.7,wy,6.7),rotation=(0,-math.radians(84),0),vertices=24,end_fill_type='NOTHING');sock=bpy.context.object;sock.data.materials.append(flat('sock',(.75,.25,.04)))
if S==5:
    for n_,c_,e_ in(('yel',(1,.62,0),3),('whi',(1,1,1),2)):
        m_=D.materials.new(n_);m_.use_nodes=True;b_=m_.node_tree.nodes['Principled BSDF'];b_.inputs['Base Color'].default_value=(0,0,0,1);b_.inputs['Emission Color'].default_value=(*c_,1);b_.inputs['Emission Strength'].default_value=e_*.45
    def dash(P):
        for a,b in zip(P,P[1:]):
            a,b=Vector(a),Vector(b);L_=(b-a).length;k=0
            while k<L_-1: strip('dash',[tuple(a+(b-a)*(k/L_)),tuple(a+(b-a)*(min(k+4,L_)/L_))],1.5,.06,D.materials['yel']);k+=6.5
    dash([(-60,-640),(-31,-616)]);dash([(-14,-602),(0,-589),(3,-560),(3,-500)])
    c0=(-23,-609);ring=[(c0[0]+7*math.cos(i*math.tau/64),c0[1]+7*math.sin(i*math.tau/64)) for i in range(65)];strip('ring',ring,1.3,.07,D.materials['whi'])
# near grass tufts (only for ground cameras)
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
# --- sky: broken grey February overcast on a virtual cloud plane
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
# --- choreography
R=math.radians;TAXI=12.7
lerp=lambda a,b,u:a+(b-a)*u
def ease(u): return u*u*(3-2*u)
def state(u):
    """aircraft (x,y,z,pitch,roll,yaw deg), figure, camera pos, target, lens"""
    t=u*DUR[S]
    if S==1:   # oblique from behind, lifts off
        z=.0+4.2*ease(min(1,max(0,(u-.12)/.88)));y=-40+t*36;p=lerp(5,9.5,ease(u));return (0,y,z,p,1.5*math.sin(t*2),0),'HOLD',(lerp(-6.6,-5.4,u),y-15.0,lerp(4.4,5.4,u)),(-.1,y-1.6,z+1.5),36
    if S==2:   # over her shoulder to the cockpit
        y=-600+t*9;return (0,y,0,TAXI,.4*math.sin(t*5),0),'SIT',(lerp(-1.6,-1.2,u),y-8.2,lerp(3.0,3.2,u)),(-.05,y-2.5,1.9),30
    if S==3:   # taxi in strong wind, wing rocks
        y=-20+t*4;r=2.6*math.sin(t*3.1)+1.1*math.sin(t*7);return (0,y,0,TAXI,r,0),None,(lerp(-9.0,-8.0,u),y+14.5,1.25),(.6,y+1.0,2.7),32
    if S==4:   # she sits on the tail, half profile
        y=-300+t*4;return (0,y,0,TAXI,.7*math.sin(t*4),0),'SIT',(lerp(-4.7,-4.2,u),y-lerp(2.8,3.3,u),1.9),(-.2,y-5.25,1.45),34
    if S==6:   # low at the wheels, they leave the ground
        y=-60+t*34;z=2.6*ease(max(0,(u-.25)/.75));return (0,y,z,lerp(4,8,u),0,0),'HOLD',(-9.0,y-10.5,.75),(-.2,y-3.9,z*.75+1.75),31
    if S==7:   # close on the hands
        y=100+t*40;z=60+t*6;return (0,y,z,7,2*math.sin(t*1.7),0),'HOLD',(lerp(-2.7,-2.3,u),y-8.3,z+lerp(3.2,3.4,u)),(.15,y-5.2,z+2.1),42
    if S==8:   # side view, height
        y=300+t*45;z=244;return (0,y,z,4,1.5*math.sin(t*1.5),0),'HOLD',(-19,y-6,z+lerp(4,6,u)),(0,y-1.6,z-1.6),32
    if S==9:   # tail hangs low
        y=700+t*45;z=244;return (0,y,z,lerp(8,12.5,ease(u)),1.2*math.sin(t*2),0),'HOLD',(-14.5,y-11.5,z+.1),(0,y-2.4,z+.7),33
    if S==10:  # from the ground, banking towards the camera: whole aircraft, she is visible
        y=lerp(-23,-7,u);z=13;return (14,y,z,6,-25,0),'HOLD',(-18,-22,1.7),(14,y-1.4,z+.6),lerp(48,50,u)
    if S==11:  # approach from the front
        y=lerp(-690,-600,u);z=lerp(13,6.5,u);return (0,y,z,6,2.2*math.sin(t*2.2),0),'HOLD',(-5.2,y+17,z+lerp(1.6,2.2,u)),(-.3,y-1,z+1.6),38
    if S==12:  # circuit from above, steep bank
        a=R(lerp(35,60,u));x=-1000+330*math.cos(a);y=330*math.sin(a);z=244;return (x,y,z,5,-24,math.degrees(a)),'HOLD',(x+6,y-20,z+17),(x-1,y-1,z-1),30
    if S==13:  # stopped, she still sits there
        return (0,-250,0,TAXI,0,0),'SITN',(lerp(-7.4,-6.4,u),-250-lerp(10.4,9.6,u),1.7),(-.1,-254.4,1.5),35
def _x(): pass
_s=state
def state(u):
    t=u*DUR[S]
    if S==5:   # map-like view of the taxi route
        q=Vector((-70,-648)).lerp(Vector((-30,-615)),u*.75);return (q.x,q.y,0,TAXI,0,-50.5),'SIT',(-26,-606,118),(-26,-600,0),lerp(27,29,u)
    if S==14:  # a gust lifts the tail
        y=-20+t*2;p=lerp(TAXI,2.5,ease(min(1,max(0,(u-.15)/.7))));return (0,y,0,p,1.6*math.sin(t*3.3),0),None,(-15,y-7.5,lerp(1.1,1.3,u)),(0,y-2.2,2.0),32
    if S==15:  # her face from the front
        y=-300+t*4;return (0,y,0,TAXI,.7*math.sin(t*4),0),'SIT',(lerp(-3.0,-2.7,u),y-2.7,2.55),(-.25,y-5.35,1.72),44
    if S==16:  # nose high, close from the front quarter
        y=700+t*45;z=244;return (0,y,z,lerp(11,13,u),1.5*math.sin(t*2.6),0),'HOLD',(lerp(-6.2,-5.8,u),y+6.5,z+2.6),(-.1,y-1.6,z+1.6),40
    if S==17:  # from the ground, long lens on the tail
        y=lerp(-16,-6,u);z=11;return (14,y,z,6,-24,0),'HOLD',(-18,-22,1.7),(14.4,y-4.6,z+1.7),lerp(108,116,u)
    if S==18:  # touch down
        y=-560+t*38;z=1.5*(1-ease(min(1,u/.7)));return (0,y,z,lerp(7,9.5,u),0,0),'HOLD',(-10.5,y-9.5,1.2),(-.2,y-3.4,z*.8+1.5),32
    return _s(u)
cam=D.objects.new('cam',D.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_end=60000;cam.data.clip_start=1.5 if S in(5,7,8,9,10,12,16,17) else .5;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36   # large near clip: no z-fighting on the ground
F0=state(.5)[1];D.objects['FIG_SIT'].hide_render=F0 not in('SIT','SITN');D.objects['FIG_HOLD'].hide_render=F0!='HOLD'
if S==13: D.objects['DISC'].hide_render=True
else:      # running engine: blurred disc only, solid blades would look nearly frozen at 30 fps
    for k in('Cylinder77','Cylinder78','Cylinder79'): D.objects[k].hide_render=True
    for n_ in D.materials['disc'].node_tree.nodes:
        if n_.type=='MATH' and n_.operation=='MULTIPLY_ADD': n_.inputs[1].default_value=.09;n_.inputs[2].default_value=.21
for k in('battledress','beret'):
    m=D.materials[k];n,l=m.node_tree.nodes,m.node_tree.links;b=n['Principled BSDF'].inputs['Base Color'];f=b.links[0].from_socket;h=n.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.62;h.inputs['Value'].default_value=.62;l.new(f,h.inputs['Color']);l.new(h.outputs[0],b)
def apply(u,f=None):
    a,_,c,t,lens=state(u);AC.rotation_mode='ZXY' if False else 'YXZ';AC.location=a[:3];AC.rotation_euler=(R(a[3]),R(a[4]),R(a[5]));cam.location=c;cam.rotation_euler=(Vector(t)-Vector(c)).to_track_quat('-Z','Y').to_euler('XYZ',cam.rotation_euler);cam.data.lens=lens
    if f is not None:
        for o in(AC,cam): o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        PROP.rotation_euler[1]=0 if S==13 else f*1.70;PROP.keyframe_insert('rotation_euler',frame=f)
if S in(3,): tufts(0,state(.5)[0][1],26 if S==3 else 30,9000,7.6 if S!=3 else 24) if S==3 else None
if S==10: tufts(-9,-38,9,5000,1)
n=round(DUR[S]*FPS)+6;[apply(i/(n-1),i+1) for i in range(-1,n+1)]   # one spare key on both sides, so the first frame has motion blur too
s.frame_start=1;s.frame_end=n;s.render.fps=FPS;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=PC;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.32
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.4
if MODE=='still':
    s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.frame_set(1+round(U*(n-1)));s.render.filepath=os.path.join(HERE,'p',f'S{S:02d}.png');bpy.ops.render.render(write_still=True)
elif MODE in('eevee','preview'):
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=48;s.eevee.use_raytracing=True
    s.render.image_settings.file_format='PNG';s.render.image_settings.compression=15;s.render.resolution_percentage=100
    if MODE=='preview': s.frame_set(1+round(U*(n-1)));s.render.filepath=os.path.join(HERE,'p',f'E{S:02d}.png');bpy.ops.render.render(write_still=True)
    else: s.render.use_overwrite=False;s.render.filepath=os.path.join(HERE,'frames',f'{S:02d}','f_####');bpy.ops.render.render(animation=True)
