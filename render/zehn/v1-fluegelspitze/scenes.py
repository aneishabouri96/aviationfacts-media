# V-1 mit der Fluegelspitze, 3D-Szenen (Reconstruction). 11 Einstellungen: 1a 1b 4a 8b 9b 10 (Szene 1) und 11 12 13a 13b 14 (Szene 2)
# usage: blender -b -P scenes.py -- <id> <eevee|frames12|preview> [u 0..1]    (Mac, Ausgabe nach ./render/, siehe render-anleitung.md)
#        python3 scenes.py <id> still [u] [scale%]     Testbild im Container (Cycles, wenige Samples) nach ./p/
#        python3 scenes.py side <v1|tempest>           freigestellte Seitenansicht fuer die 2D-Illustrationen nach ./p/
# Modelle: "Tempest" von manilov.ap, CC BY 4.0, https://sketchfab.com/3d-models/tempest-534490e7624d41f791cad16fd6a1a7b8
#          "V1 Fieseler Fi 103" von Timothy Maes (Kawaii.panzer), CC BY 4.0, https://sketchfab.com/3d-models/v1-fieseler-fi-103-4db3ef636bae45aea89a9ebbdac0dfeb
#          (Kennungen, Wappen, Balkenkreuze entfernt, Farben angepasst; Texturen, Wolken und Felder aus prep.py, selbst erzeugt)
# Welt: V-1 bei (0,0,0) fliegt nach +Y, rechts = +X, Tempest links (-X). Boden und Wolken ziehen nach -Y.
import bpy,bmesh,sys,math,os,random
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));M_=os.path.join(HERE,'model')
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
S=sys.argv[1];MODE=sys.argv[2] if len(sys.argv)>2 else 'still';U=float(sys.argv[3]) if len(sys.argv)>3 else .5;PC=int(sys.argv[4]) if len(sys.argv)>4 else 34
FPS=30;VEL=165.   # m/s Vorbeizug
DUR={'1a':2.30,'1b':2.10,'4a':2.15,'8b':1.45,'9b':2.40,'10':2.50,'11':2.75,'12':2.20,'13a':2.10,'13b':2.25,'14':1.45};PAD=10   # Schnittlaenge + 10 Reservebilder
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;D=bpy.data;R=math.radians;random.seed(3)
IDS=list(DUR)
def srgb(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)/255>.04045 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4))
def link(o): s.collection.objects.link(o);return o
def img(f,alpha=False):
    i=D.images.load(os.path.join(M_,f),check_existing=True)
    return i
def newmat(n):
    m=D.materials.new(n);m.use_nodes=True;return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def dirt(m,sat,val,rough,scale=1.2,amt=.35,tint=(1,1,1)):
    """Farbe daempfen, Schmutz und Verwitterung als weiches Rauschen"""
    N,L=m.node_tree.nodes,m.node_tree.links;b=N['Principled BSDF'];inp=b.inputs['Base Color'];h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val
    if inp.links: L.new(inp.links[0].from_socket,h.inputs['Color'])
    else: h.inputs['Color'].default_value=inp.default_value
    tc=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.6,.45,1.6);n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=7;n.inputs['Roughness'].default_value=.62
    L.new(tc.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],n.inputs['Vector']);r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.35;r.inputs[2].default_value=.68;r.inputs[3].default_value=1-amt;r.inputs[4].default_value=1.06;L.new(n.outputs[0],r.inputs[0])
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(h.outputs[0],x.inputs[6]);c=N.new('ShaderNodeCombineColor')
    for i in range(3):
        k=N.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=tint[i];L.new(r.outputs[0],k.inputs[0]);L.new(k.outputs[0],c.inputs[i])
    L.new(c.outputs[0],x.inputs[7]);L.new(x.outputs[2],inp);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=0;b.inputs['Specular IOR Level'].default_value=.35
def bake(objs,Mx):
    for o in objs: o.data=o.data.copy();w=o.matrix_world.copy();o.parent=None;o.data.transform(Mx@w);o.matrix_world=Matrix();o.data.update()
def empty(n): e=D.objects.new(n,None);return link(e)
def bb(objs): P=[v.co for o in objs for v in o.data.vertices];return Vector([min(p[i] for p in P) for i in range(3)]),Vector([max(p[i] for p in P) for i in range(3)])
def par(objs,e):
    for o in objs: o.parent=e
# ------------------------------------------------------------ Tempest
def tempest():
    bpy.ops.import_scene.gltf(filepath=os.path.join(M_,'534490e7624d41f791cad16fd6a1a7b8.glb'));new=list(s.objects);ms=[o for o in new if o.type=='MESH'];bpy.context.view_layer.update()
    f=[o for o in ms if o.name.startswith('fuz_L')][0];rot=f.matrix_world.to_3x3().normalized().to_4x4();bake(ms,rot.inverted())
    for o in new:
        if o.type!='MESH': D.objects.remove(o)
    GEAR=('Object11','Object10','Cylinder150','Cylinder149','Cylinder148','Cylinder147','Torus07','Cylinder146','Cylinder145','Cylinder144','Line35','Object09','Object03','Object02','Object01','Cylinder133','Cylinder129','Cylinder128','Torus06','Cylinder126','Cylinder125','Cylinder123','Line15','Object12','Object07','Cylinder127','Cylinder84','Cylinder16','Torus03','Cylinder02','Cylinder20','Cylinder21','Cylinder77','Cylinder94','Cylinder93','Cylinder131')
    keep=[]
    for o in ms:
        if o.name.split('-')[0] in GEAR: D.objects.remove(o)
        else: keep.append(o)
    lo,hi=bb(keep);W=[o for o in keep if o.name.startswith('Line_TT')];wl,wh=bb(W);sp=[o for o in keep if o.name.startswith('Sphere01')];sl,sh=bb(sp)
    k=12.5/(wh.x-wl.x);sgn=1 if (sl.y+sh.y)/2>(wl.y+wh.y)/2 else -1;c=Vector(((wl.x+wh.x)/2,(wl.y+wh.y)/2,(sl.z+sh.z)/2))
    X=Matrix.Rotation(0 if sgn>0 else math.pi,4,'Z')@Matrix.Scale(k,4)@Matrix.Translation(-c)
    for o in keep: o.data.transform(X)
    e=empty('T');par(keep,e)
    for i,t in (('Image_7','t_wl.png'),('Image_16','t_wr.png'),('Image_11','t_fus.png'),('Image_13','t_rad.png'),('Image_5','t_fin.png')):
        for m in D.materials:
            for n in m.node_tree.nodes if m.use_nodes else []:
                if n.type=='TEX_IMAGE' and n.image and n.image.name.split('.')[0]==i: n.image=img(t)
    PAINT=('fuz','Line_TT','rad_','Cylinder151','Cylinder132','Cylinder111','Sphere09','Sphere08','kab_G_G09','Cylinder152','Cylinder142')
    done=set()
    for o in keep:
        for p in o.data.polygons: p.use_smooth=True
        md=o.modifiers.new('es','EDGE_SPLIT');md.split_angle=R(38)
        for m in o.data.materials:
            if m.name in done: continue
            done.add(m.name);n=o.name
            if n.startswith('Sphere01'):   # Spinner: Farbton Sky wie 1944 (Vorlage ist rot, Nachkriegsanstrich)
                b=m.node_tree.nodes['Principled BSDF']
                for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
                b.inputs['Base Color'].default_value=(*srgb('B4C0A8'),1);dirt(m,1,1,.4)
            elif n.startswith(PAINT): dirt(m,.72,.78,.46,amt=.28)
            elif n.startswith('kab_G_G01'):
                b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.75,.86,.9,1);b.inputs['Roughness'].default_value=.04;b.inputs['Alpha'].default_value=.22
                for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
                if hasattr(m,'surface_render_method'): m.surface_render_method='BLENDED'
            elif n.startswith(('head','neck','rHand','lHand')): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.55,.33,.24,1)
            elif any(k in n for k in ('PILOT','Shldr','Fore','chest','Collar','abdomen','figureHair')): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.045,.05,.06,1) if 'Hair' not in n else (.05,.03,.02,1)
    for o in keep:   # gruessender Arm der Vorlage
        if o.name.startswith(('rHand','rForeArm')): o.hide_render=True
    for o in keep:   # Haube: innere Scheibe reicht
        if o.name.startswith('kab_G_G01-FACES.003'): o.hide_render=True
    # Propeller: nur unscharfe Scheibe
    sl,sh=bb(sp);py=(sl.y+sh.y)/2+.05;pz=(sl.z+sh.z)/2;bm=bmesh.new();bmesh.ops.create_circle(bm,cap_ends=True,radius=2.13,segments=96);me=D.meshes.new('disc');bm.to_mesh(me);d=link(D.objects.new('DISC',me));me.transform(Matrix.Translation((0,py,pz))@Matrix.Rotation(R(90),4,'X'));d.parent=e
    m,N,L,b=newmat('disc');g=N.new('ShaderNodeTexCoord');se=N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Object'],se.inputs[0]);cz=N.new('ShaderNodeMath');cz.operation='SUBTRACT';cz.inputs[1].default_value=pz;L.new(se.outputs[2],cz.inputs[0])
    cb=N.new('ShaderNodeCombineXYZ');L.new(se.outputs[0],cb.inputs[0]);L.new(cz.outputs[0],cb.inputs[1]);ln=N.new('ShaderNodeVectorMath');ln.operation='LENGTH';L.new(cb.outputs[0],ln.inputs[0])
    dv=N.new('ShaderNodeMath');dv.operation='DIVIDE';dv.inputs[1].default_value=2.13;L.new(ln.outputs['Value'],dv.inputs[0]);rc=N.new('ShaderNodeValToRGB');ra=N.new('ShaderNodeValToRGB')
    rc.color_ramp.interpolation='CONSTANT';rc.color_ramp.elements[0].color=(.02,.02,.022,1);rc.color_ramp.elements[1].position=.93;rc.color_ramp.elements[1].color=(.75,.55,.03,1)
    er=ra.color_ramp.elements;er[0].position=.15;er[0].color=(.42,)*3+(1,);er[1].position=1;er[1].color=(0,0,0,1);q=er.new(.55);q.color=(.20,)*3+(1,);q=er.new(.95);q.color=(.09,)*3+(1,)
    L.new(dv.outputs[0],rc.inputs[0]);L.new(dv.outputs[0],ra.inputs[0]);L.new(rc.outputs[0],b.inputs['Base Color']);L.new(ra.outputs[0],b.inputs['Alpha']);b.inputs['Roughness'].default_value=.6
    if hasattr(m,'surface_render_method'): m.surface_render_method='BLENDED'
    if hasattr(m,'use_transparent_shadow'): m.use_transparent_shadow=True
    me.materials.append(m);d.visible_shadow=False
    print('TEMPEST',[tuple(round(x,2) for x in v) for v in bb(keep)]);return e
# ------------------------------------------------------------ V-1
def v1():
    old=set(s.objects);bpy.ops.import_scene.gltf(filepath=os.path.join(M_,'4db3ef636bae45aea89a9ebbdac0dfeb.glb'));bpy.context.view_layer.update();new=[o for o in s.objects if o not in old];o=[o for o in new if o.type=='MESH' and len(o.data.vertices)>100][0];bake([o],Matrix())
    for x in new:
        if x!=o: D.objects.remove(x)
    # Achsen: groesster zusammenhaengender Teil = Rumpf (Laengsachse), Fluegel = Querachse
    import numpy as np
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.02);bm.verts.ensure_lookup_table();seen=set();parts=[]
    for v in bm.verts:
        if v.index in seen: continue
        st=[v];seen.add(v.index);c=[]
        while st:
            a=st.pop();c.append(a.co[:])
            for e in a.link_edges:
                w=e.other_vert(a)
                if w.index not in seen: seen.add(w.index);st.append(w)
        parts.append(np.array(c))
    ax=lambda P:np.linalg.svd(P-P.mean(0),full_matrices=False)
    info=[]
    for P in parts: u,sv,vt=ax(P);e_=(P-P.mean(0))@vt.T;info.append((np.ptp(e_,0),vt,P.mean(0),len(P)))
    if os.environ.get('V1INFO'):
        for x in info: print([round(float(a),1) for a in x[0]],x[3],[round(float(a),1) for a in x[2]],[round(float(a),2) for a in x[1][0]])
    bm.free();fus=max(info,key=lambda x:x[0][0]);y=Vector(fus[1][0]);al=np.vstack(parts);
    # Triebwerk liegt hinten oben: Richtung Rumpfmitte -> restliche laengliche Teile
    eng=max([x for x in info if x is not fus and abs(float(np.dot(x[1][0],fus[1][0])))>.97],key=lambda x:x[0][0]);dv=Vector(eng[2]-fus[2])
    if dv.dot(y)>0: y=-y
    z=(dv-y*dv.dot(y)).normalized();x=y.cross(z).normalized();Rm=Matrix((x,y,z)).to_4x4()
    o.data.transform(Rm);lo,hi=bb([o]);k=5.37/(hi.x-lo.x);cen=Rm@Vector(fus[2]);o.data.transform(Matrix.Scale(k,4)@Matrix.Translation(-cen));lo,hi=bb([o]);print('V1',[round(a,2) for a in lo],[round(a,2) for a in hi])
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.004);cr=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')   # Rundungen glaetten, harte Kanten halten
    for e in bm.edges:
        if len(e.link_faces)!=2 or e.calc_face_angle(0)>R(48): e[cr]=1
    bm.to_mesh(o.data);bm.free()
    for p in o.data.polygons: p.use_smooth=True
    sb=o.modifiers.new('sub','SUBSURF');sb.levels=sb.render_levels=2
    es=o.modifiers.new('es','EDGE_SPLIT');es.split_angle=R(50)
    m=o.data.materials[0];N,L=m.node_tree.nodes,m.node_tree.links;b=N['Principled BSDF']
    for n in N:
        if n.type=='TEX_IMAGE' and n.image and 'Image_1' in n.image.name: n.image=img('t_v1.png')
    dirt(m,.85,.95,.55,scale=1.0,amt=.28)
    e=empty('V');o.parent=e;return e,o
def flame(e,y0,z0,r0):
    """Abgasflamme des Pulsrohrs: innen hell, aussen durchsichtig orange"""
    out=[]
    for nm,l,r,col,st,al in (('f1',1.35,r0*.95,(1,.30,.045),6,.55),('f2',.75,r0*.72,(1,.72,.32),14,.95)):
        V=[];F=[];n=20;K=14
        for i in range(K+1):
            t=i/K;rr=r*(1-.12*t)*math.sqrt(max(0,1-t**2.2))+.002
            V+=[(rr*math.cos(a*math.tau/n),-t*l,rr*math.sin(a*math.tau/n)) for a in range(n)]
        F=[(i*n+a,i*n+(a+1)%n,(i+1)*n+(a+1)%n,(i+1)*n+a) for i in range(K) for a in range(n)]
        me=D.meshes.new(nm);me.from_pydata(V,[],F);o=link(D.objects.new(nm,me));o.location=(0,y0,z0);o.parent=e
        for p in me.polygons: p.use_smooth=True
        m=D.materials.new(nm);m.use_nodes=True;N,L=m.node_tree.nodes,m.node_tree.links;N.remove(N['Principled BSDF']);em=N.new('ShaderNodeEmission');em.inputs[0].default_value=(*col,1);em.inputs[1].default_value=st;tr=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader')
        lw=N.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35;iv=N.new('ShaderNodeMath');iv.operation='SUBTRACT';iv.inputs[0].default_value=1;L.new(lw.outputs['Facing'],iv.inputs[1])
        tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);mr=N.new('ShaderNodeMapRange');mr.inputs[1].default_value=-l;mr.inputs[2].default_value=0;mr.inputs[3].default_value=0;mr.inputs[4].default_value=al;L.new(sp.outputs[1],mr.inputs[0])
        k=N.new('ShaderNodeMath');k.operation='MULTIPLY';L.new(iv.outputs[0],k.inputs[0]);L.new(mr.outputs[0],k.inputs[1]);L.new(k.outputs[0],mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],N['Material Output'].inputs[0])
        if hasattr(m,'surface_render_method'): m.surface_render_method='BLENDED'
        me.materials.append(m);o.visible_shadow=False;out.append(o)
    return out
# ------------------------------------------------------------ Seitenansichten fuer die Illustrationen
if S=='side':
    if MODE=='v1': e,_=v1();W=8.8
    else: e=tempest();W=11.2
    s.render.film_transparent=True;w=D.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.82,.9,1);w.node_tree.nodes['Background'].inputs[1].default_value=.9
    su=link(D.objects.new('su',D.lights.new('su','SUN')));su.data.energy=3;su.rotation_euler=(R(25),R(35),0)
    c=link(D.objects.new('c',D.cameras.new('c')));s.camera=c;c.data.type='ORTHO';c.data.ortho_scale=W;L_=[o for o in s.objects if o.type=='MESH'];lo,hi=bb(L_);cy=(lo.y+hi.y)/2;c.location=(60,cy,0);c.rotation_euler=(R(90),0,R(90));c.data.clip_end=200
    s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=1;s.render.resolution_x=1200;s.render.resolution_y=560;s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Standard'
    s.render.filepath=os.path.join(HERE,'p',f'side_{MODE}.png');bpy.ops.render.render(write_still=True);sys.exit()
T=tempest();V,VO=v1();lo,hi=bb([VO])
# Triebwerk: hinteres Rohrende suchen (hinterste Punkte)
tail=[v.co for v in VO.data.vertices if v.co.y<lo.y+.12];tz=sum(p.z for p in tail)/len(tail);tr=max(p.z for p in tail)-tz;print('ROHR',round(lo.y,2),round(tz,2),round(tr,2))
FL=flame(V,lo.y+.10,tz,max(.12,min(.25,tr*.92)))
# ------------------------------------------------------------ Boden, Wolken, Himmel
HAZ=srgb('B9CBDC');GZ=-1050.
W=empty('WELT')
def emit_haze(m,src,near,far,mx,p_=.8):
    N,L=m.node_tree.nodes,m.node_tree.links;c=N.new('ShaderNodeCameraData');r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=near;r.inputs[2].default_value=far;p=N.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=p_;q=N.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=mx
    L.new(c.outputs['View Distance'],r.inputs[0]);L.new(r.outputs[0],p.inputs[0]);L.new(p.outputs[0],q.inputs[0]);e=N.new('ShaderNodeEmission');e.inputs[0].default_value=(*HAZ,1);x=N.new('ShaderNodeMixShader');L.new(q.outputs[0],x.inputs[0]);L.new(src,x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);return x.outputs[0]
m,N,L,b=newmat('feld');tc=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/3600,)*3;mp.inputs['Rotation'].default_value=(0,0,.5);t=N.new('ShaderNodeTexImage');t.image=img('england.jpg');h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=1.0;h.inputs['Value'].default_value=1.1
L.new(tc.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],t.inputs[0]);L.new(t.outputs[0],h.inputs['Color'])
n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1/900;n.inputs['Detail'].default_value=3;L.new(tc.outputs['Object'],n.inputs['Vector']);r_=N.new('ShaderNodeMapRange');r_.inputs[1].default_value=.44;r_.inputs[2].default_value=.56;r_.inputs[3].default_value=.50;r_.inputs[4].default_value=1.05;L.new(n.outputs[0],r_.inputs[0])   # Wolkenschatten
x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(h.outputs[0],x.inputs[6]);L.new(r_.outputs[0],x.inputs[7]);L.new(x.outputs[2],b.inputs['Base Color']);b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=0
# Boden selbstleuchtend statt beleuchtet: EEVEE-Schatten springen sonst auf der grossen Flaeche von Bild zu Bild
ge=N.new('ShaderNodeEmission');L.new(x.outputs[2],ge.inputs[0]);ge.inputs[1].default_value=5.6*math.cos(R({'1a':38,'4a':38,'1b':42,'8b':45,'9b':38,'10':35,'11':48,'12':48,'13a':42,'13b':35,'14':42}[S]))/math.pi+.70
L.new(emit_haze(m,ge.outputs[0],500,13000,.97,.62),N['Material Output'].inputs[0])
me=D.meshes.new('boden');q=60000;me.from_pydata([(-q,-q,0),(q,-q,0),(q,q,0),(-q,q,0)],[],[(0,1,2,3)]);me.materials.append(m);g=link(D.objects.new('boden',me));g.location=(0,0,GZ);g.parent=W
cam=link(D.objects.new('cam',D.cameras.new('cam')));s.camera=cam;cam.data.clip_start=.5;cam.data.clip_end=90000;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
CM=[]
for i in range(5):
    m=D.materials.new(f'wolke{i}');m.use_nodes=True;N,L=m.node_tree.nodes,m.node_tree.links;N.remove(N['Principled BSDF']);t=N.new('ShaderNodeTexImage');t.image=img(f'cloud{i}.png');t.extension='CLIP';e=N.new('ShaderNodeEmission');e.inputs[1].default_value=1.12;L.new(t.outputs[0],e.inputs[0]);src=emit_haze(m,e.outputs[0],600,16000,.80,.8);tr_=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader');L.new(t.outputs[1],mx.inputs[0]);L.new(tr_.outputs[0],mx.inputs[1]);L.new(src,mx.inputs[2]);L.new(mx.outputs[0],N['Material Output'].inputs[0])
    if hasattr(m,'surface_render_method'): m.surface_render_method='BLENDED'
    me=D.meshes.new(f'wolke{i}');me.from_pydata([(-.5,-.29,0),(.5,-.29,0),(.5,.29,0),(-.5,.29,0)],[],[(0,1,2,3)]);uv=me.uv_layers.new();[setattr(uv.data[j],'uv',c) for j,c in enumerate(((0,0),(1,0),(1,1),(0,1)))];me.materials.append(m);CM.append(me)
def cloud(x,y,z,w,fl=1):
    o=link(D.objects.new('wolke',random.choice(CM)));o.location=(x,y,z);o.scale=(w*fl,w,w);o.parent=W;o.visible_shadow=False
    c=o.constraints.new('COPY_ROTATION');c.target=cam
LOOK={'1a':-1,'4a':-1,'1b':1,'8b':1,'9b':-1,'10':1,'11':-1,'12':-1,'13a':1,'13b':1,'14':1}[S]   # Blick ueberwiegend nach -Y oder +Y
k=0
while k<150:
    d=random.uniform(420,1)**1 if False else 380+9500*random.random()**1.7;a=random.uniform(-75,75);x,y=d*math.sin(R(a)),LOOK*d*math.cos(R(a))
    w_=random.uniform(170,420)*(1+d/5000);z_=random.uniform(-430,-300)+w_*.18
    if S=='13a' and d<1500: k+=.5;continue   # keine grossen Wolken direkt vor der Kamera
    if S in('10','13b'): x,y=random.uniform(-700,700),random.uniform(-500,1100);z_=-560;w_=random.uniform(150,300);k+=7
    if S in('10','13b') and abs(x)<70: continue
    cloud(x,y,z_,w_,random.choice((-1,1)));k+=1
w=D.worlds.new('w');s.world=w;w.use_nodes=True;N,L=w.node_tree.nodes,w.node_tree.links;bg=N['Background'];tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sp.inputs[0]);rp=N.new('ShaderNodeValToRGB');e=rp.color_ramp.elements
e[0].position=0;e[0].color=(*HAZ,1);e[1].position=.75;e[1].color=(*srgb('2E62A6'),1);q=e.new(.10);q.color=(*srgb('9FBCD8'),1);q=e.new(.32);q.color=(*srgb('5F90C6'),1);L.new(sp.outputs[2],rp.inputs[0])
n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2.2;n.inputs['Detail'].default_value=8;n.inputs['Distortion'].default_value=.6;mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,.35,3.2);L.new(tc.outputs['Generated'],mp.inputs[0]);L.new(mp.outputs[0],n.inputs['Vector']);r_=N.new('ShaderNodeMapRange');r_.inputs[1].default_value=.52;r_.inputs[2].default_value=.80;r_.inputs[4].default_value=.55;L.new(n.outputs[0],r_.inputs[0])
x=N.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[7].default_value=(.86,.90,.95,1);L.new(r_.outputs[0],x.inputs[0]);L.new(rp.outputs[0],x.inputs[6]);L.new(x.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=.95
su=link(D.objects.new('sun',D.lights.new('sun','SUN')));su.data.energy=5.6;su.data.angle=R(1.2);su.data.color=(1,.95,.86)
SUN={'1a':(38,-34),'4a':(38,30),'1b':(42,28),'8b':(45,25),'9b':(38,-34),'10':(35,40),'11':(48,-20),'12':(48,-20),'13a':(42,28),'13b':(35,40),'14':(42,28)}[S]   # (Winkel vom Zenit, Seite), Sonne steht auf der Kameraseite
su.rotation_euler=(R(SUN[0])*(-1 if LOOK<0 else 1),0,R(SUN[1]))
# ------------------------------------------------------------ Luftstrom (nur 12, dezent in 11)
TIPX=-2.25;AIR=[]
if S=='12':
    m=D.materials.new('luft');m.use_nodes=True;N,L=m.node_tree.nodes,m.node_tree.links;N.remove(N['Principled BSDF']);em=N.new('ShaderNodeEmission');em.inputs[0].default_value=(.95,.98,1,1);em.inputs[1].default_value=3.0;tr_=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader')
    tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['UV'],sp.inputs[0]);ph=N.new('ShaderNodeValue');ph.name='PH';ad=N.new('ShaderNodeMath');ad.operation='SUBTRACT';L.new(sp.outputs[0],ad.inputs[0]);L.new(ph.outputs[0],ad.inputs[1]);mu=N.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=2.0;L.new(ad.outputs[0],mu.inputs[0]);fr=N.new('ShaderNodeMath');fr.operation='FRACT';L.new(mu.outputs[0],fr.inputs[0])
    rr=N.new('ShaderNodeValToRGB');q=rr.color_ramp.elements;q[0].position=0;q[0].color=(.16,)*3+(1,);q[1].position=1;q[1].color=(.16,)*3+(1,);z_=q.new(.72);z_.color=(.85,)*3+(1,);L.new(fr.outputs[0],rr.inputs[0])
    en=N.new('ShaderNodeMath');en.operation='PINGPONG';en.inputs[1].default_value=.5;L.new(sp.outputs[0],en.inputs[0]);e2=N.new('ShaderNodeMath');e2.operation='MULTIPLY';e2.inputs[1].default_value=5;e2.use_clamp=True;L.new(en.outputs[0],e2.inputs[0]);k=N.new('ShaderNodeMath');k.operation='MULTIPLY';L.new(e2.outputs[0],k.inputs[0]);L.new(rr.outputs[0],k.inputs[1])
    L.new(k.outputs[0],mx.inputs[0]);L.new(tr_.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],N['Material Output'].inputs[0])
    if hasattr(m,'surface_render_method'): m.surface_render_method='BLENDED'
    ss=lambda t:min(1,max(0,t))**2*(3-2*min(1,max(0,t)))
    lerp_=lambda p,q,w:p+(q-p)*w
    for i in range(9):
        cu=D.curves.new('luft','CURVE');cu.dimensions='3D';cu.bevel_depth=.0075;cu.bevel_resolution=1;sl=cu.splines.new('POLY');n_=70;sl.points.add(n_-1);x0=-2.32+i*.14
        for j in range(n_):   # Aufwind aussen an der Fluegelspitze: unter der Tempest-Spitze hervor, hoch gegen die Unterseite der V-1-Flaeche
            y=2.4-j/(n_-1)*5.0;up=ss((1.25-.05*i-y)/1.7)
            sl.points[j].co=(lerp_(-2.50+.045*i,-2.36+.135*i,up),y,-.95+.02*i+(.83-.02*i)*up-.05*ss((-.9-y)/1.6),1)
        o=link(D.objects.new('luft',cu));cu.materials.append(m);o.visible_shadow=False;AIR.append(o)
# ------------------------------------------------------------ Choreografie
TZ=-.22   # Hoehe der Tempest beim Unterschieben: Luecke Spitze zu V-1-Fluegel rund 0,6 m
lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1,max(0,u));return u*u*(3-2*u)
def l3(a,b,u): return tuple(lerp(p,q,u) for p,q in zip(a,b))
lerp3=lambda a,b,u:l3(a,b,u)
def state(u):
    """V-1 (x,y,z,nick,roll,gier), Tempest (ebenso), Kamera, Ziel, Brennweite, Kamerarollen. Roll + = rechte Flaeche runter"""
    t=u*DUR[S];wv=.7*math.sin(t*2.1);wt=1.3*math.sin(t*1.7+1);v0=(0,0,.05*math.sin(t*2),0,wv,0)
    if S=='1a':  return v0,(-9,lerp(-34,-29,u),5.0+.2*math.sin(t*2),-1,wt,0),l3((6.3,9.4,3.6),(7.2,8.2,3.3),u),(-.55,-1.6,-.45),lerp(31,29,u),lerp(16,14,u)
    if S=='1b':  return v0,(-9.0,lerp(-35,-31,u),16.5+.2*math.sin(t*2),-2,wt+3,0),l3((4.6,10.8,-3.0),(3.8,11.4,-3.4),u),(-.9,-1.6,-.35),31,lerp(-10,-8,u)   # von unten gegen den Himmel
    if S=='4a':  return v0,(0,-30,-900,0,0,0),l3((-9.4,9.2,5.8),(-10.6,7.4,5.2),u),(-.1,-.35,-.55),30,lerp(-9,-6,u)   # V-1 allein, Fluegel und Rumpf ganz
    if S=='8b':  return v0,(-1.7,-17,-2.9+.1*math.sin(t*2),0,wt,0),l3((-1.1,-25.0,.75),(-.95,-24.0,.65),u),(-.5,0,-.75),46,0
    if S=='9b':  return v0,(-9.5,lerp(-27,-15,ease(u)),1.6,-1,wt,0),l3((13,24,8.5),(12,23,7.5),u),(-3.6,lerp(-8.5,-5.5,u),.5),46,lerp(9,7,u)
    if S=='10':  return v0,(lerp(-15.5,-11.2,ease(u)),lerp(-9,-.6,ease(u)),-.9,0,wt+4*math.sin(math.pi*u),0),l3((-3.7,-3.8,31),(-3.7,-2.7,29.5),u),(-3.7,-2.2,0),30,lerp(47,51,u)
    if S=='11':  return v0,(lerp(-10.6,-8.35,ease(u*1.15)),-.6,lerp(-.75,TZ,ease(u*1.15))+.02*math.sin(t*2),0,.4*math.sin(t*2),0),l3((-1.8,15.6,.9),(-1.9,14.0,.3),u),lerp3((-1.9,0,-.1),(-2.1,0,-.15),u),28,0
    if S=='12':  return (0,0,.03*math.sin(t*2),0,lerp(0,3.5,ease((u-.45)/.55)),0),(-8.35,-.6,TZ,0,0,0),l3((-1.3,9.6,-.05),(-1.1,8.4,-.12),u),(-2.25,0,-.42),31,0
    if S=='13a': e=max(0,ease((u-.02)/.98))**1.25;return (2.9*e*e,0,-1.8*e*e,-10*e,4+66*e,-8*e),(-8.35-.4*e,-.6,TZ+.3*e,0,-7*e,0),l3((-2.6,-25,5.4),(-1.2,-25.5,6.0),u),(-1.5+2.1*e,0,-.75-.8*e),47,0
    if S=='13b': # Trudeln: Nase tief, konstante Schraeglage, Kurs dreht (nie Rueckenlage)
        e=max(0,u);a=R(-20-250*e);return (6+3.2*math.sin(-a),6+3.2*math.cos(a),lerp(-9,-37,e**1.15),lerp(-38,-62,e),lerp(58,46,e),math.degrees(a)),(-14,3,2,0,-12,0),l3((2.0,-9,5.5),(2.4,-7,4.5),u),(6,4.0,lerp(-10.5,-35.5,e**1.1)),40,lerp(4,-4,u)
    if S=='14':  e=ease(u);return (0,0,-900,0,0,0),(-4*e*e,3*e,.8*e,3,lerp(-16,-44,e),10*e),l3((7.0,-15.5,4.4),(6.6,-16.5,4.0),u),(.3-3.2*e*e,1.0,.25+.4*e),28,-6
# ------------------------------------------------------------ Animation, Rendern
for o in (T,V): o.rotation_mode='YXZ'
n=round(DUR[S]*FPS)+PAD
def put(o,p,f): o.location=p[:3];o.rotation_euler=(R(p[3]),R(p[4]),R(p[5]));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
def apply(i):
    u=i/(n-1-PAD);f=i+1;v,te,c,t,lens,roll=state(u);put(V,v,f);put(T,te,f);tt=i/FPS
    c=(Vector(c)+Vector((.035*math.sin(tt*5.1),.03*math.sin(tt*4.3+1),.035*math.sin(tt*6.2+2)))*(.4 if S=='12' else 1));cam.location=c;q=(Vector(t)-c).to_track_quat('-Z','Y')@Quaternion((0,0,1),R(roll));cam.rotation_mode='QUATERNION'
    if apply.q and apply.q.dot(q)<0: q=-q
    apply.q=q;cam.rotation_quaternion=q;cam.data.lens=lens;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
    W.location=(0,-VEL*tt,0);W.keyframe_insert('location',frame=f)
    rr=random.Random(i);k=(1.0,.72,1.12,.86)[i%4]*rr.uniform(.92,1.08)   # Pulsrohr flackert
    for j,o in enumerate(FL): o.scale=(1+.08*(k-1),k,1+.08*(k-1));o.keyframe_insert('scale',frame=f)
    if AIR: p=D.materials['luft'].node_tree.nodes['PH'].outputs[0];p.default_value=tt*.55;p.keyframe_insert('default_value',frame=f)
apply.q=None
for i in range(-1,n+1): apply(i)
if S=='14': V.hide_render=True;VO.hide_render=True;[setattr(o,'hide_render',True) for o in FL]
s.frame_start=1;s.frame_end=n;s.render.fps=FPS;s.render.fps_base=1;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=PC
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.35
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.4
RD=os.path.join(HERE,'render')
def engine():
    if os.environ.get('CPUTEST'): s.render.engine='CYCLES';s.cycles.samples=2;s.render.threads_mode='FIXED';s.render.threads=1;return
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=48
    if hasattr(s.eevee,'use_raytracing'): s.eevee.use_raytracing=False
    if hasattr(s.eevee,'use_shadows'): s.eevee.use_shadows=True
if MODE=='still':
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(os.environ.get('SPP',12));s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.cycles.transparent_max_bounces=40;s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('THR',2))
    s.frame_set(1+round(U*(n-1-PAD)));s.render.filepath=os.path.join(HERE,'p',f'S{S}_u{int(U*100):03d}.png');bpy.ops.render.render(write_still=True)
elif MODE=='frames12':
    engine();s.render.resolution_percentage=12 if os.environ.get('CPUTEST') else 50;f0=1+round(U*(n-12));s.frame_start=f0;s.frame_end=f0+11;od=os.path.join(RD,f'probe{S}');s.render.filepath=os.path.join(od,'m_####');s.render.use_overwrite=True;bpy.ops.render.render(animation=True)
    import numpy as np
    ims=[D.images.load(os.path.join(od,f'm_{f:04d}.png')) for f in range(f0,f0+12)];w_,h_=ims[0].size;g_=8;sheet=np.ones(((h_+g_)*3+g_,(w_+g_)*4+g_,4),np.float32)*np.array([.1,.1,.1,1],np.float32)
    for i,im in enumerate(ims):
        a=np.empty(w_*h_*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(h_,w_,4);r,c=2-i//4,i%4;sheet[g_+r*(h_+g_):g_+r*(h_+g_)+h_,g_+c*(w_+g_):g_+c*(w_+g_)+w_]=a
    o=D.images.new('kontakt',sheet.shape[1],sheet.shape[0]);o.pixels.foreach_set(sheet.ravel());o.filepath_raw=os.path.join(RD,f'probe{S}_kontakt.png');o.file_format='PNG';o.save();print('Bewegungsprobe:',o.filepath_raw)
else:
    engine();s.render.resolution_percentage=100
    if MODE=='preview': s.frame_set(1+round(U*(n-1)));s.render.filepath=os.path.join(RD,f'preview{S}.png');bpy.ops.render.render(write_still=True)
    else: s.render.use_overwrite=False;s.render.filepath=os.path.join(RD,f's{S}','f_####');bpy.ops.render.render(animation=True);print(f'fertig: {n} Bilder in {RD}/s{S}/')
