# Bausteine fuer die 2D-Tafeln: freigestellte Ansichten von P2V, Mann, Schwein (Piglet, sgrosjean, CC BY 4.0)
import bpy,math,json,os,sys
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__));os.makedirs(H+'/sp',exist_ok=True);W=sys.argv[1]
def setup(rx,ry,sun=(R:=math.radians)(50),az=0,amb=.8):
    s=bpy.context.scene;w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.75,.85,1,1);b.inputs[1].default_value=amb
    l=bpy.data.objects.new('l',bpy.data.lights.new('l','SUN'));l.data.energy=3.2;l.rotation_euler=(sun,0,az);s.collection.objects.link(l)
    c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));s.collection.objects.link(c);s.camera=c;c.data.type='ORTHO';c.data.clip_end=1e5
    s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2;s.render.film_transparent=True;s.render.resolution_x=rx;s.render.resolution_y=ry;s.view_settings.view_transform='Standard';return s,c
def shoot(s,c,ctr,d,scale,fn):
    d=Vector(d).normalized();c.location=Vector(ctr)+d*200*(scale if scale>5 else 1);c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=scale;s.render.filepath=f'{H}/sp/{fn}.png';bpy.ops.render.render(write_still=True)
if W=='ac':
    bpy.ops.wm.open_mainfile(filepath=H+'/lib_p2v.blend');s,c=setup(1500,560,R(40),R(200))
    shoot(s,c,(-1.2,0,-.2),(0,1,.06),33,'p2v_side')
if W=='man':
    bpy.ops.wm.open_mainfile(filepath=H+'/lib_man.blend');s,c=setup(700,900,R(48),R(30));P=json.loads(s['poses']);A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    for k,d,ct in(('SIT',(1,-.55,.12),(0,-.25,1.25)),('HANG',(.5,-1,.0),(0,0,.95)),('STAND',(.8,-1,0),(0,0,.95))):
        for n,q in P[k]['q'].items(): A.pose.bones[n].rotation_quaternion=q
        bpy.context.view_layer.update();shoot(s,c,ct,d,2.2 if k!='SIT' else 1.6,'man_'+k)
if W=='pig':
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=H+'/dl/pig4.glb');s,c=setup(900,700,R(45),R(150))
    for o in list(bpy.data.objects):
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    A=[(a.name,a.frame_range[:]) for a in bpy.data.actions];print('ACT',A);f0,f1=A[0][1]
    s.frame_set(int(f0));dg=bpy.context.evaluated_depsgraph_get();Q=[]
    for o in bpy.data.objects:
        if o.type=='MESH': e=o.evaluated_get(dg);m=e.to_mesh();Q+=[e.matrix_world@v.co for v in m.vertices]
    lo=[min(q[i] for q in Q) for i in range(3)];hi=[max(q[i] for q in Q) for i in range(3)];print('BB',lo,hi);ct=[(a+b)/2 for a,b in zip(lo,hi)];L=max(hi[i]-lo[i] for i in range(3))*1.25
    n=14
    for i in range(n): s.frame_set(int(round(f0+(f1-f0)*i/n)));shoot(s,c,ct,(1,.25,.12),L,f'pig_{i:02d}')
    s.frame_set(int(f0));shoot(s,c,ct,(.55,1,.15),L,'pig_front');shoot(s,c,ct,(-.6,1,.15),L,'pig_front2')
