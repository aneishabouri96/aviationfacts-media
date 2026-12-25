# baut lib_man.blend: gerigter Mann im Overall (Soldier, AnnonymousCreator, CC BY 4.0, veraendert), Posen als Datenblock
import bpy,math,json,bmesh,os
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data
bpy.ops.import_scene.gltf(filepath=H+'/dl/soldier.glb'); s=bpy.context.scene
arm=D.objects['Object_4']; arm.animation_data_clear()
for n in ('Icosphere','Object_10','Object_16','Object_17','Object_20'): D.objects.remove(D.objects[n])
PB=arm.pose.bones; nm={b.name.replace('mixamorig:','').rsplit('_',1)[0]:b for b in PB}
for b in PB: b.matrix_basis=Matrix(); b.rotation_mode='QUATERNION'
bpy.context.view_layer.update()
hd=lambda b: arm.matrix_world@nm[b].head
print('rest',{k:[round(x,2) for x in hd(k)] for k in ('Hips','Head','HeadTop_End','LeftArm','LeftForeArm','LeftHand','RightHand','LeftUpLeg','LeftLeg','LeftFoot','LeftToeBase','Spine2')})

SC=1.80/3.30
body=D.objects['Object_7'];MW=body.matrix_world.copy();IW=MW.inverted()
def cloth(name,tint,harness=False,rough=.88):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;p=N['Principled BSDF'];p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=.25
    at=N.new('ShaderNodeAttribute');at.attribute_name='rest'
    n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=9;n1.inputs['Detail'].default_value=6
    c=N.new('ShaderNodeMix');c.data_type='RGBA';c.inputs[6].default_value=(*[x*.72 for x in tint],1);c.inputs[7].default_value=(*[x*1.25 for x in tint],1);L.new(at.outputs['Vector'],n1.inputs['Vector']);L.new(n1.outputs[0],c.inputs[0]);col=c.outputs[2]
    if harness:   # Gurtzeug als scharfe Streifen in Ruhelage-Koordinaten (Einheit: Modell, 3,3 hoch)
        se=N.new('ShaderNodeSeparateXYZ');L.new(at.outputs['Vector'],se.inputs[0])
        def M(op,a,b=None):
            q=N.new('ShaderNodeMath');q.operation=op
            for k,v in enumerate((a,b)):
                if v is None: continue
                if isinstance(v,(int,float)): q.inputs[k].default_value=v
                else: L.new(v,q.inputs[k])
            return q.outputs[0]
        X=M('ADD',se.outputs[0],.03);Z=se.outputs[2];AX=M('ABSOLUTE',X)
        band=lambda v,c0,w: M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',v,c0)),w)
        sh=M('MULTIPLY',band(AX,.155,.036),M('MULTIPLY',M('GREATER_THAN',Z,1.95),M('LESS_THAN',AX,.3)))
        belt=M('MULTIPLY',band(Z,1.98,.045),M('LESS_THAN',AX,.45));chest=M('MULTIPLY',band(Z,2.44,.032),M('LESS_THAN',AX,.30))
        leg=band(M('SUBTRACT',Z,M('MULTIPLY',AX,.75)),1.50,.040);leg=M('MULTIPLY',leg,M('LESS_THAN',Z,1.9))
        st=M('MAXIMUM',M('MAXIMUM',sh,belt),M('MAXIMUM',chest,leg))
        x=N.new('ShaderNodeMix');x.data_type='RGBA';L.new(st,x.inputs[0]);L.new(col,x.inputs[6]);x.inputs[7].default_value=(.045,.042,.030,1);col=x.outputs[2]
    L.new(col,p.inputs[0])
    bu=N.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.45;bu.inputs['Distance'].default_value=.02;n2=N.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=3.2;n2.inputs['Detail'].default_value=3;n2.inputs['Distortion'].default_value=1.6;L.new(at.outputs['Vector'],n2.inputs['Vector']);L.new(n2.outputs[0],bu.inputs['Height']);L.new(bu.outputs[0],p.inputs['Normal'])
    return m
suit=cloth('suit',(.36,.255,.125),True);boot=cloth('boot',(.022,.017,.012),rough=.5);glove=cloth('glove',(.075,.05,.028))
helm=D.materials.new('helm');helm.use_nodes=True;b=helm.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.62,.62,.58,1);b.inputs['Roughness'].default_value=.38
strap=D.materials.new('strap');strap.use_nodes=True;b=strap.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.045,.042,.030,1)
bk=D.materials.new('lens');bk.use_nodes=True;b=bk.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.012,.013,.015,1);b.inputs['Roughness'].default_value=.12
for n_ in ('Object_14','Object_15','Object_7'):     # Naehte verschweissen, sonst reissen die Aermel beim Aufblasen
    o_=D.objects[n_];bm=bmesh.new();bm.from_mesh(o_.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.004/o_.matrix_world.to_scale().x);bm.to_mesh(o_.data);bm.free()
arms=('ForeArm','LeftArm','RightArm','Shoulder')
OB=[o for o in D.objects if o.type=='MESH']
for o in OB:
    me=o.data;gn={g.index:g.name for g in o.vertex_groups};mw=o.matrix_world
    wt=lambda v,ks: sum(g.weight for g in v.groups if any(k in gn[g.group] for k in ks))
    if o.name in('Object_14','Object_15'): me.materials.clear();me.materials.append(suit)
    elif o.name=='Object_19': me.materials.clear();me.materials.append(boot)
    elif o.name=='Object_12': me.materials.clear();me.materials.append(glove)
    elif o.name=='Object_7':
        me.materials.append(suit);me.materials.append(glove);w={v.index:wt(v,arms) for v in me.vertices}
        ns=[(v.index,v.normal.copy()) for v in me.vertices]
        for f in me.polygons:
            z=sum((mw@me.vertices[i].co).z for i in f.vertices)/len(f.vertices)
            f.material_index=(2 if min(abs((mw@me.vertices[i].co).x) for i in f.vertices)>1.20 else 1) if all(w[i]>.5 or abs((mw@me.vertices[i].co).x)>.9 for i in f.vertices) else 0
        for i,nn in ns:
            v=me.vertices[i];x=abs((mw@v.co).x)
            if w[i]>.5 and .55<x<1.20: v.co+=nn*.035/mw.to_scale().x*min(1,(x-.55)/.1)
    if o.name in('Object_14','Object_15'):
        for v in me.vertices: v.co+=v.normal*(.018+.050*math.exp(-(((mw@v.co).z-2.10)/.20)**2))/mw.to_scale().x
    if o.name in('Object_7','Object_8','Object_9'):      # Stirn unter den Helm druecken
        HC=Vector((-.02,.0,3.02));IM=mw.inverted()
        for v in me.vertices:
            q=mw@v.co
            if q.z>3.06: v.co=IM@(HC+(q-HC)*(1-.16*min(1,(q.z-3.06)/.06)))
    a=me.attributes.new('rest','FLOAT_VECTOR','POINT')
    for v in me.vertices: a.data[v.index].vector=mw@v.co
    for f in me.polygons: f.use_smooth=True
def skinned(name,me_world,bone,mat):
    me_world.transform(IW);o=D.objects.new(name,me_world);s.collection.objects.link(o);o.parent=body.parent;o.matrix_world=MW
    g=o.vertex_groups.new(name=nm[bone].name);g.add(range(len(me_world.vertices)),1,'REPLACE');m=o.modifiers.new('a','ARMATURE');m.object=arm
    me_world.materials.append(mat)
    for f in me_world.polygons: f.use_smooth=True
    OB.append(o);return o
# Schutzhelm: Halbschale, Gesicht frei
bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=28,radius=1);C=Vector((-.02,.0,3.05))
for co,no in(((0,0,.06),(0,0,1)),((0,-.10,0),(0,1,0)),((0,0,-.80),(0,0,1)),((0,0,-.40),(0,0,1)),((0,.28,0),(0,1,0))): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if (lambda c:c.z<-.80 or (c.y<-.10 and c.z<.06) or (c.y<.28 and c.z<-.40))(f.calc_center_median())],context='FACES')
for v in bm.verts: v.co=Vector((v.co.x*.208,v.co.y*.284,v.co.z*.262))+C
me=D.meshes.new('helmet');bm.to_mesh(me);bm.free();h=skinned('HELMET',me,'Head',helm)
so=h.modifiers.new('s','SOLIDIFY');so.thickness=.018/MW.to_scale().x;so.offset=1
V=[];F=[];nb=72      # Schutzbrille: Band um den Kopf, vorn dunkles Glas
for i in range(nb):
    a_=math.tau*i/nb;fr=max(0,-math.sin(a_));hh=.022+.040*min(1,max(0,(fr-.45)/.2));r_=1.0+.10*min(1,max(0,(fr-.45)/.2))
    for z_ in(-hh,hh): V.append((-.015+.178*r_*math.cos(a_),-.012+.262*r_*math.sin(a_),3.105+z_))
F=[(2*i,2*((i+1)%nb),2*((i+1)%nb)+1,2*i+1) for i in range(nb)]
me=D.meshes.new('goggles');me.from_pydata(V,[],F);g_=skinned('GOGGLES',me,'Head',bk);so=g_.modifiers.new('s','SOLIDIFY');so.thickness=.012/MW.to_scale().x;so.offset=1
dg=bpy.context.evaluated_depsgraph_get()
def aim(b,c,d):
    bpy.context.view_layer.update();pb=nm[b];q=(hd(c)-hd(b)).rotation_difference(Vector(d));R3=arm.matrix_world.to_3x3().normalized()
    R=(R3.inverted()@q.to_matrix()@R3).to_4x4();h=pb.head.copy();pb.matrix=Matrix.Translation(h)@R@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
def turn(b,ax,deg):
    bpy.context.view_layer.update();pb=nm[b];R3=arm.matrix_world.to_3x3().normalized();a=(R3.inverted()@Vector(ax)).normalized();h=pb.head.copy()
    pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,a)@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
POSE={}
def pose(k,spine,head,arm_,fore,ul,ll,ft,asym=0,curl=35):
    for b in PB: b.matrix_basis=Matrix()
    for i,b in enumerate(('Spine','Spine1','Spine2')): turn(b,(1,0,0),spine/3)
    turn('Neck',(1,0,0),head*.4);turn('Head',(1,0,0),head*.6)
    for S,x in(('Left',1),('Right',-1)):
        j=asym*x;v=lambda a,d=0: Vector((x*a[0],a[1]+d,a[2]))
        aim(S+'Arm',S+'ForeArm',v(arm_));aim(S+'ForeArm',S+'Hand',v(fore));aim(S+'UpLeg',S+'Leg',v(ul,j));aim(S+'Leg',S+'Foot',v(ll,-j*.6));aim(S+'Foot',S+'ToeBase',v(ft))
        aim(S+'Hand',S+'HandMiddle1',v(fore))
        d=(hd(S+'HandMiddle1')-hd(S+'HandIndex1')).normalized()
        for f in('Index','Middle','Ring','Pinky'):
            for q in'123':
                if f'{S}Hand{f}{q}' in nm: turn(f'{S}Hand{f}{q}',(hd(S+'HandPinky1')-hd(S+'HandIndex1')).normalized()*(-1 if S=='Left' else 1),curl)
    POSE[k]=dict(q={b.name:list(b.matrix_basis.to_quaternion()) for b in PB},pts={n:list(hd(n)*SC) for n in('Hips','Head','LeftArm','RightArm','Spine2','Neck','LeftFoot','RightFoot','LeftToeBase')})
pose('SIT',20,-30,(.40,-.42,-.80),(-.30,-.88,.05),(.16,-.76,.65),(.02,-.69,-.72),(.05,-.85,-.50),curl=48)
pose('HANG',4,-14,(.72,-.25,-.62),(.42,-.62,-.25),(.17,-.42,-1),(.05,.30,-1),(.05,-.6,-.75),asym=.16)
pose('FLY',-10,-22,(.95,-.05,.12),(.80,-.25,.45),(.42,.02,-1),(.34,.22,-1),(.15,-.2,-1),asym=.05,curl=15)
pose('STAND',0,-32,(.22,.02,-1),(.10,-.25,-1),(.12,-.02,-1),(.03,.04,-1),(.15,-.8,-.58),curl=30)
for k,v in POSE.items(): print(k,{a:[round(c,2) for c in b] for a,b in v['pts'].items()})
root=D.objects['Sketchfab_model'];e=D.objects.new('MAN',None);s.collection.objects.link(e);root.parent=e;root.matrix_world=Matrix.Scale(SC,4)@root.matrix_world
for o in OB:
    m=o.modifiers.new('sub','SUBSURF');m.levels=1;m.render_levels=1 if o.name!='Object_7' else 0
s['poses']=json.dumps(POSE);bpy.ops.file.pack_all();bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=H+'/lib_man.blend',compress=True)
# Vorschau
import sys
w=D.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.65,.8,1)
l=D.objects.new('l',D.lights.new('l','SUN'));l.data.energy=3.5;l.rotation_euler=(.8,.2,.6);s.collection.objects.link(l)
cam=D.objects.new('c',D.cameras.new('c'));s.collection.objects.link(cam);s.camera=cam;cam.data.lens=50
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2;s.render.resolution_x=420;s.render.resolution_y=560
for k,az in(('SIT',50),('HANG',30),('FLY',20),('STAND',-30)):
    for n,q in POSE[k]['q'].items(): PB[n].rotation_quaternion=q
    bpy.context.view_layer.update();c=Vector(POSE[k]['pts']['Spine2'])-Vector((0,0,.25));a=math.radians(az);cam.location=c+Vector((math.sin(a)*3.3,-math.cos(a)*3.3,.4));cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=f'{H}/th/pose_{k}.png';bpy.ops.render.render(write_still=True)
