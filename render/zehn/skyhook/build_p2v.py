# baut lib_p2v.blend: Lockheed P2V Neptune (helijah, Sketchfab, CC BY 4.0, veraendert): Fahrwerk weg, Propellerscheiben, Gabel, Luke
import bpy,math,bmesh,os
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__));bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data
bpy.ops.import_scene.gltf(filepath=H+'/dl/p2v.glb');s=bpy.context.scene
K=[o for o in D.objects if o.type=='MESH' and o.name in('Object_40','Object_41','Object_42','Object_51','Object_32')]
for o in [o for o in D.objects if o.type=='MESH' and o not in K]: D.objects.remove(o)
new=[]
for o in K:
    me=o.data.copy();me.transform(o.matrix_world);n=len(me.vertices);p=list(range(n));key={}
    def f(a):
        while p[a]!=a: p[a]=p[p[a]];a=p[a]
        return a
    for v in me.vertices:
        k=tuple(round(c,3) for c in v.co)
        if k in key: p[f(v.index)]=f(key[k])
        else: key[k]=v.index
    for q in me.polygons:
        a=f(q.vertices[0])
        for b in q.vertices[1:]: p[f(b)]=a
    G={}
    for v in me.vertices: G.setdefault(f(v.index),[]).append(v)
    kill=set();nk=0
    for r,V in G.items():
        lo=[min(v.co[i] for v in V) for i in range(3)];hi=[max(v.co[i] for v in V) for i in range(3)]
        if len(V)>400 and not(lo[2]<-4.4): continue
        gear=(lo[0]>-6.3 and hi[0]<-2.6 and 2.8<abs((lo[1]+hi[1])/2)<4.6 and lo[2]<-2.55) or (hi[0]<-8.6 and lo[0]>-11.5 and hi[2]<-2.4 and lo[2]<-3.1 or hi[0]<-8.7 and lo[0]>-11.3 and hi[2]<-2.75) or lo[2]<-3.7
        prop=lo[0]<-8.4 and hi[0]<-8.3 and lo[0]>-8.6 and len(V)<60
        if gear or prop: kill|={v.index for v in V};nk+=1
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.verts[i] for i in kill],context='VERTS');bm.to_mesh(me);bm.free();print(o.name,'weg',nk)
    q=D.objects.new('P2V_'+o.name,me);s.collection.objects.link(q);new.append(q)
for o in list(D.objects):
    if o not in new: D.objects.remove(o)
AC=D.objects.new('AC',None);s.collection.objects.link(AC)
def flat(n,c,r=.6,al=1):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Alpha'].default_value=al
    if al<1: m.surface_render_method='BLENDED'
    return m
def tube(a,b,r,m,n):
    a,b=Vector(a),Vector(b);bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=(b-a).length,location=(a+b)/2,rotation=(b-a).to_track_quat('Z','Y').to_euler(),vertices=16);o=bpy.context.object;o.name=n;o.data.materials.append(m);new.append(o)
steel=flat('fork',(.60,.62,.62),.35);dark=flat('dark',(.006,.006,.007),.9);disc=flat('disc',(.05,.05,.05),.5,.16);tip=flat('tip',(.8,.6,.05),.5,.20)
for sy in(1,-1):
    y=3.685*sy;bpy.ops.mesh.primitive_circle_add(radius=2.25,vertices=64,fill_type='NGON',location=(-8.47,y,-1.72),rotation=(0,math.pi/2,0));o=bpy.context.object;o.name='DISC';o.data.materials.append(disc);o.visible_shadow=False;new.append(o)
    tube((-13.75,0,-2.35),(-17.6,4.6*sy,-2.0),.055,steel,'FORK')
grey=flat('door',(.42,.44,.45),.5)
for sy in(1,-1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(-4.75,3.685*sy,-1.86));o=bpy.context.object;o.scale=(1.95,.63,.86);o.data.materials.append(grey);[setattr(f,'use_smooth',True) for f in o.data.polygons];new.append(o)
bpy.ops.mesh.primitive_cube_add(size=1,location=(-9.95,0,-2.70));o=bpy.context.object;o.scale=(2.6,.78,.10);o.data.materials.append(grey);new.append(o)
# Luke im Rumpfboden hinten: Unterseite per Strahl suchen
body=D.objects['P2V_Object_41'];bpy.context.view_layer.update()
for x in(-2,-1,0,1,2,2.5,3,4,5): h=body.ray_cast(Vector((x,.02,-9)),Vector((0,0,1)));print('unten',x,[round(c,2) for c in h[1]],round(h[2].z,2))
def low(x,y): h=body.ray_cast(Vector((x,y,-9)),Vector((0,0,1)));return h[1].z if h[0] else -2
x0,x1,w=2.05,3.15,.42;n=8;V=[];F=[]
for i in range(n+1):
    for j in range(n+1): x=x0+(x1-x0)*i/n;y=-w+2*w*j/n;V.append((x,y,low(x,y)-.012))
F=[(i*(n+1)+j,i*(n+1)+j+1,(i+1)*(n+1)+j+1,(i+1)*(n+1)+j) for i in range(n) for j in range(n)]
me=D.meshes.new('hatch');me.from_pydata(V,[],F);me.materials.append(dark);o=D.objects.new('HATCH',me);s.collection.objects.link(o);new.append(o)
rim=flat('rim',(.35,.36,.36),.5);C=[(x0,-w),(x1,-w),(x1,w),(x0,w)]
for a,b in zip(C,C[1:]+C[:1]): tube((*a,low(*a)-.02),(*b,low(*b)-.02),.035,rim,'RIM')
AC['hatch']=[(x0+x1)/2,0,low((x0+x1)/2,0)]
for o in new: o.parent=AC
for m in D.materials:
    if m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type=='BSDF_PRINCIPLED' and m.name.startswith('DefaultWhite'): nd.inputs['Metallic'].default_value=0;nd.inputs['Roughness'].default_value=.5
            if nd.type=='TEX_IMAGE' and nd.image: print(m.name,nd.image.size[:])
import numpy as np
for im in D.images:      # fremde Staffelzeichen (VP-1, Wappen, Leitwerksspitze) entfernen
    if im.size[0]==1024 and any(n.image==im and m.name=='DefaultWhite_texture.png' for m in D.materials if m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_IMAGE'):
        a=np.empty(1024*1024*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(1024,1024,4)[::-1].copy()
        for x0,y0,x1,y1 in((476,818,510,833),(608,931,642,946),(836,816,862,842),(160,927,187,953),(168,134,242,164),(290,134,364,164)):
            c=np.linspace(0,1,x1-x0)[None,:,None];a[y0:y1,x0:x1]=a[y0:y1,x0-4:x0-3]*(1-c)+a[y0:y1,x1+3:x1+4]*c
        im.pixels.foreach_set(a[::-1].ravel());im.update();im.pack();print('Zeichen entfernt',im.name)
bpy.ops.file.pack_all();bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=H+'/lib_p2v.blend',compress=True)
w=D.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.65,.8,1)
l=D.objects.new('l',D.lights.new('l','SUN'));l.data.energy=3.5;l.rotation_euler=(.8,.2,-.9);s.collection.objects.link(l)
cam=D.objects.new('c',D.cameras.new('c'));s.collection.objects.link(cam);s.camera=cam;cam.data.lens=50
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2;s.render.resolution_x=700;s.render.resolution_y=560
for i,(c,t) in enumerate((((26,-12,-14),(0,0,-1.5)),((-34,-16,-10),(-2,0,-1.5)))):
    cam.location=c;cam.rotation_euler=(Vector(t)-Vector(c)).to_track_quat('-Z','Y').to_euler();s.render.filepath=f'{H}/th/ac{i}.png';bpy.ops.render.render(write_still=True)
