# Glider Snatch, 3D-Szene "Winde" (3D illustration), vier Einstellungen: 11 = Fahrt vom Flugzeug durch die Rumpfwand zur Trommel, 12a = Haken fasst die Seilschlaufe,
#   12b = Trommel im Schnitt, Scheibenbremse IN der Trommel, 12c = Nylonseil dehnt sich zwischen C-47 und Segler
# usage: blender -b -P scenes.py -- <11|12a|12b|12c> <eevee|frames12|preview> [u 0..1]     (Mac, Ausgabe nach ./render/)
#        python3 scenes.py <id> still [u] [scale%]     Testbild im Container (Cycles, wenige Samples) nach ./p/
# C-47: "C47" von manilov.ap, CC BY 4.0, https://sketchfab.com/3d-models/c4fb0f24d55f4866a9669aa952dceaf3 (Objaverse/HF). Lackierung neutral ersetzt, Kennungen entfernt.
#   Nachweis: "C-47 model: manilov.ap (Sketchfab), CC BY 4.0, modified".  Winde, Hakenarm, Seil und CG-4A: selbst gebaut.
# Welt: Nase +X, links +Y, oben +Z, Meter
import bpy,bmesh,sys,math,os,urllib.request,random
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));os.makedirs(os.path.join(HERE,'p'),exist_ok=True)
if '--' in sys.argv: sys.argv=['scenes.py']+sys.argv[sys.argv.index('--')+1:]
S=sys.argv[1];MODE=sys.argv[2] if len(sys.argv)>2 else 'still';U=float(sys.argv[3]) if len(sys.argv)>3 else 1.0;PC=int(sys.argv[4]) if len(sys.argv)>4 else 33
FPS=30;CUT_N={'11':110,'12a':34,'12b':75,'12c':54}[S];N=CUT_N+15      # Schnittlaenge (timeline.py) + 0,5 s Puffer
UID='c4fb0f24d55f4866a9669aa952dceaf3';GLB=os.path.join(HERE,'model',UID+'.glb')
if not os.path.exists(GLB):
    os.makedirs(os.path.dirname(GLB),exist_ok=True)
    urllib.request.urlretrieve(f'https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-156/{UID}.glb',GLB)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;D=bpy.data;V=Vector
lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1,max(0,u));return u*u*(3-2*u)
def srgb(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)/255>.04045 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4))
def mat(n,c,r=.5,metal=0,emit=0):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
    return m
def M_(N_,L_,op,a,b=None):
    n=N_.new('ShaderNodeMath');n.operation=op
    for i,x in enumerate((a,b)):
        if x is None: continue
        if isinstance(x,(int,float)): n.inputs[i].default_value=x
        else: L_.new(x,n.inputs[i])
    return n.outputs[0]
def cutmask(m,build,cap=None):
    """Schnittfenster im Material: build(N,L,x,y,z)->Maske 0/1, cap = Farbe der Schnittflaechen (Rueckseiten einfarbig)"""
    N_,L_=m.node_tree.nodes,m.node_tree.links;b=N_['Principled BSDF'];o=[n for n in N_ if n.type=='OUTPUT_MATERIAL'][0]
    g=N_.new('ShaderNodeNewGeometry');sp=N_.new('ShaderNodeSeparateXYZ');L_.new(g.outputs['Position'],sp.inputs[0])
    k=build(N_,L_,sp.outputs[0],sp.outputs[1],sp.outputs[2])
    v=N_.new('ShaderNodeValue');v.outputs[0].default_value=1;k=M_(N_,L_,'MULTIPLY',k,v.outputs[0])
    t=N_.new('ShaderNodeBsdfTransparent');mx=N_.new('ShaderNodeMixShader');sh=b.outputs[0]
    if cap: em=N_.new('ShaderNodeEmission');em.inputs[0].default_value=(*cap,1);m2=N_.new('ShaderNodeMixShader');L_.new(g.outputs['Backfacing'],m2.inputs[0]);L_.new(sh,m2.inputs[1]);L_.new(em.outputs[0],m2.inputs[2]);sh=m2.outputs[0]
    L_.new(k,mx.inputs[0]);L_.new(sh,mx.inputs[1]);L_.new(t.outputs[0],mx.inputs[2]);L_.new(mx.outputs[0],o.inputs[0]);return v.outputs[0]
def link(n,me,m=None,smooth=True):
    o=D.objects.new(n,me);s.collection.objects.link(o)
    if m: me.materials.append(m)
    if smooth and hasattr(me,'polygons'):
        for p in me.polygons: p.use_smooth=True
    return o
def tube(n,pts,r,m,caps=True,taper=False):
    cu=D.curves.new(n,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4;cu.use_fill_caps=caps;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,q in zip(sp.points,pts): p.co=(*q,1)
    if taper: sp.points[-1].radius=0
    cu.materials.append(m);o=D.objects.new(n,cu);s.collection.objects.link(o);return o
def setpts(o,pts):
    for p,q in zip(o.data.splines[0].points,pts): p.co=(*q,1)
def box(n,c,d,m,bev=.01):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=D.meshes.new(n);bm.to_mesh(me);me.transform(Matrix.Diagonal((*d,1)));o=link(n,me,m,False);o.location=c
    if bev: q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=2
    return o
def lathe(n,prof,m,seg=96,holes=None):
    """Rotationskoerper um die Y-Achse, prof=[(r,y)...]"""
    vs=[];fs=[];K=len(prof)
    for i in range(seg):
        a=2*math.pi*i/seg
        for r,y in prof: vs.append((r*math.cos(a),y,r*math.sin(a)))
    for i in range(seg):
        for j in range(K-1): a=i*K+j;b=((i+1)%seg)*K+j;fs.append((a,a+1,b+1,b))
    me=D.meshes.new(n);me.from_pydata(vs,[],fs)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()     # Normalen nach aussen, sonst stimmen die Schnittflaechen nicht
    o=link(n,me,m);q=o.modifiers.new('e','EDGE_SPLIT');q.split_angle=math.radians(35);return o
YEL=srgb('FFCC00');OLIVE=srgb('575A38');GREY=srgb('8F979C')
steel=mat('steel',srgb('A9B0B6'),.32,.85);dark=mat('dark',srgb('2B2F33'),.55,.3);nylon=mat('nylon',srgb('F1EDE0'),.75);black=mat('black',(.02,.02,.022),.6)
# ---------------------------------------------------------------- C-47
AC=D.objects.new('AC',None);s.collection.objects.link(AC)
XD,ZD=-5.0,3.95                    # Trommelachse (laengs, Hoehe); Achse zeigt quer (Y)
CX0,CX1,CZ0=-7.3,-2.7,3.0          # Ausschnitt in der linken Rumpfwand
fade=None
def c47(cut=False):
    global fade
    before=set(s.objects);bpy.ops.import_scene.gltf(filepath=GLB);new=[o for o in s.objects if o not in before]
    a=V((-5158,267,0));b=V((-1638,-4024,0));lat=(b-a).normalized();fwd=V((-lat.y,lat.x,0));mid=(a+b)/2
    if (V((5450,5550,0))-mid).dot(fwd)>0: fwd=-fwd
    left=V((0,0,1)).cross(fwd);R=Matrix((fwd,left,V((0,0,1)))).to_4x4();k=5.64/(a-b).length
    T=Matrix.Rotation(-math.radians(5.62),4,'X')@Matrix.Scale(k,4)@R@Matrix.Translation(-mid)
    drop=('Line17','Line27','Line29','Cylinder40','Cylinder39','Cylinder38','Cylinder41','Cylinder42','Cylinder43','Cylinder50','Cylinder51','Cylinder52','Torus13','Line23','Line2','Line0','Line25','Line24')
    blades=('Cylinder46','Cylinder47','Cylinder48','Cylinder04','Cylinder05','Cylinder06');hub={}
    tex=None;body=[]
    for o in new:
        if o.type!='MESH': continue
        w=o.matrix_world.copy();o.parent=None;o.data=o.data.copy();o.data.transform(T@w);o.matrix_world=Matrix();n=o.name.split('-')[0]
        if n in blades: hub.setdefault(n in blades[:3],[]).extend([v.co.copy() for v in o.data.vertices]);D.objects.remove(o);continue
        if n in ('Line28','Line14','Line_28') or n.startswith('Object') or n in('Cylinder01',): body.append(o)
        elif any(n==d or (d in('Line2','Line0') and n.startswith(d)) for d in drop): D.objects.remove(o);continue
        if n in('Torus11','Torus12'): o.data.transform(Matrix.Translation((.55,0,1.30)))
        o.parent=AC
        for p in o.data.polygons: p.use_smooth=True
        if n not in ('Torus11','Torus12') and o not in body: o.data.materials.clear();o.data.materials.append(PLN)
    for o in new:
        try:
            if o.type!='MESH': D.objects.remove(o)
        except ReferenceError: pass
    for o in body:
        m=o.data.materials[0].copy();o.data.materials[0]=m;N_,L_=m.node_tree.nodes,m.node_tree.links;b=N_['Principled BSDF'];b.inputs['Metallic'].default_value=0
        for l in list(b.inputs['Metallic'].links)+list(b.inputs['Roughness'].links): L_.remove(l)
        b.inputs['Roughness'].default_value=.55
        src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
        tc=N_.new('ShaderNodeNewGeometry');sn=N_.new('ShaderNodeSeparateXYZ');L_.new(tc.outputs['Normal'],sn.inputs[0]);sp=N_.new('ShaderNodeSeparateXYZ')
        oc=N_.new('ShaderNodeTexCoord');L_.new(oc.outputs['Object'],sp.inputs[0])
        under=M_(N_,L_,'LESS_THAN',sn.outputs[2],-.25);mx=N_.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*OLIVE,1);mx.inputs[7].default_value=(*GREY,1);L_.new(under,mx.inputs[0]);out=mx.outputs[2]
        if o.name.startswith('Line_28') and src:      # Cockpitfenster aus der Originaltextur
            q=N_.new('ShaderNodeMix');q.data_type='RGBA';L_.new(M_(N_,L_,'GREATER_THAN',sp.outputs[0],3.12),q.inputs[0]);L_.new(out,q.inputs[6]);L_.new(src,q.inputs[7]);out=q.outputs[2]
            fx=M_(N_,L_,'ABSOLUTE',M_(N_,L_,'SUBTRACT',M_(N_,L_,'FRACT',M_(N_,L_,'DIVIDE',M_(N_,L_,'ADD',sp.outputs[0],20.),1.05)),.5))
            wi=M_(N_,L_,'MULTIPLY',M_(N_,L_,'LESS_THAN',fx,.17),M_(N_,L_,'LESS_THAN',M_(N_,L_,'ABSOLUTE',M_(N_,L_,'SUBTRACT',sp.outputs[2],4.25)),.17))
            wi=M_(N_,L_,'MULTIPLY',wi,M_(N_,L_,'MULTIPLY',M_(N_,L_,'LESS_THAN',sp.outputs[0],2.2),M_(N_,L_,'GREATER_THAN',sp.outputs[0],-7.2)))
            q=N_.new('ShaderNodeMix');q.data_type='RGBA';L_.new(wi,q.inputs[0]);L_.new(out,q.inputs[6]);q.inputs[7].default_value=(.02,.025,.03,1);out=q.outputs[2]
            bk=N_.new('ShaderNodeMix');bk.data_type='RGBA';L_.new(tc.outputs['Backfacing'],bk.inputs[0]);L_.new(out,bk.inputs[6]);bk.inputs[7].default_value=(*srgb('8C9A84'),1);out=bk.outputs[2]
        L_.new(out,b.inputs['Base Color'])
        if cut and o.name.startswith('Line_28'):
            def reg(N,L,x,y,z):
                t=[M_(N,L,'GREATER_THAN',x,CX0),M_(N,L,'LESS_THAN',x,CX1),M_(N,L,'GREATER_THAN',z,CZ0),M_(N,L,'LESS_THAN',z,4.95),M_(N,L,'GREATER_THAN',y,.05)];k=t[0]
                for q in t[1:]: k=M_(N,L,'MULTIPLY',k,q)
                return k
            fade=cutmask(m,reg)
    pd=D.materials.new('prop');pd.use_nodes=True;pd.surface_render_method='BLENDED';N_,L_=pd.node_tree.nodes,pd.node_tree.links;o_=[n for n in N_ if n.type=='OUTPUT_MATERIAL'][0];t=N_.new('ShaderNodeBsdfTransparent');mx=N_.new('ShaderNodeMixShader');mx.inputs[0].default_value=.22
    N_['Principled BSDF'].inputs['Base Color'].default_value=(.03,.03,.035,1);L_.new(t.outputs[0],mx.inputs[1]);L_.new(N_['Principled BSDF'].outputs[0],mx.inputs[2]);L_.new(mx.outputs[0],o_.inputs[0])
    for P in hub.values():
        c=[(min(p[i] for p in P)+max(p[i] for p in P))/2 for i in range(3)];o=lathe('prop',[(.12,0),(1.72,0)],pd,64);o.rotation_euler=(0,0,math.pi/2);o.location=c;o.parent=AC
PLN=mat('plain',OLIVE,.55)
# ---------------------------------------------------------------- Winde: Trommel mit Kabel, Bremsscheiben im Inneren
ZB=2.42                             # Rumpfboden am Hakenarm
ARM0=V((-6.05,0,ZB+.1));ARM1=V((-8.35,0,-.95))
spin=None;glow=[];secs=[]
W2=.42                              # halbe Trommelbreite
def winch(section=False,parent=AC):
    global spin
    piv=D.objects.new('winde',None);s.collection.objects.link(piv);piv.location=(XD,0,ZD);piv.parent=parent
    spin=D.objects.new('spin',None);s.collection.objects.link(spin);spin.parent=piv
    drum=mat('drum',srgb('7D868C'),.38,.7);fl=mat('flansch',srgb('5F7480'),.42,.5);cab=mat('kabel',srgb('C9CED2'),.30,.9)
    hol=[]
    shell=lathe('trommel',[(.36,-W2),(.40,-W2),(.40,W2),(.36,W2),(.36,-W2)],drum);shell.parent=spin
    def flange(y,sg):
        # Flansch mit 8 Loechern, damit man die Drehung sieht
        bm=bmesh.new();seg=96;ring=lambda r,yy:[bm.verts.new((r*math.cos(2*math.pi*i/seg),yy,r*math.sin(2*math.pi*i/seg))) for i in range(seg)]
        me=D.meshes.new('fl');bm.to_mesh(me);bm.free()
        o=lathe('flansch',[(.10,y),(.60,y),(.60,y+sg*.03),(.10,y+sg*.03),(.10,y)],fl);o.parent=spin
        for i in range(8):
            a=2*math.pi*i/8;h=lathe('loch',[(0,0),(.045,0),(.045,.008),(0,.008)],YM if i==0 else lo_,24);h.location=(.51*math.cos(a),y+sg*.03 if sg>0 else y-.038,.51*math.sin(a));h.parent=spin
        return o
    YM=mat('marke',YEL,.5);lo_=mat('lochfarbe',srgb('23282C'),.6);flange(W2,1);flange(-W2,-1)
    # Kabel: zwei Lagen, je eine Helix
    for lay,(r,n0) in enumerate(((.420,19),) if section else ((.418,19),(.455,19))):
        pts=[];turns=n0
        for i in range(turns*40+1):
            a=2*math.pi*i/40;y=-W2+.022+(2*W2-.044)*i/(turns*40);y=y if lay==0 else -y;pts.append((r*math.cos(a),y,r*math.sin(a)))
        t=tube('helix',pts,.0205,cab);t.parent=spin
    # Bremse: Scheibenpaket auf der Welle IN der Trommel, abwechselnd Stahl (fest) und Belag (dreht mit)
    ax=lathe('welle',[(0,-W2-.32),(.07,-W2-.32),(.07,W2+.32),(0,W2+.32)],steel);ax.parent=piv
    if section:
        lin=mat('belag',srgb('C9651C'),.7);b=lin.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(*srgb('FF8A1E'),1);b.inputs['Emission Strength'].default_value=0;glow.append(b.inputs['Emission Strength'])
        k=8
        for i in range(k):
            y=-.32+.64*i/(k-1);R=.335 if i%2 else .350
            o=lathe('scheibe',[(.09,y-.020),(R-.008,y-.020),(R,y-.012),(R,y+.012),(R-.008,y+.020),(.09,y+.020),(.09,y-.020)],lin if i%2 else steel);o.parent=spin if i%2 else piv;secs.append((o,y))
        # Schnitt: Viertel der Trommel (oben, Kameraseite) offen; steht im Raum fest, die Trommel dreht darunter durch
        def reg(N,L,x,y,z):
            a=M_(N,L,'GREATER_THAN',M_(N,L,'ADD',M_(N,L,'MULTIPLY',M_(N,L,'SUBTRACT',x,XD),-.60),M_(N,L,'SUBTRACT',z,ZD)),.055)
            b=M_(N,L,'GREATER_THAN',M_(N,L,'ADD',M_(N,L,'MULTIPLY',M_(N,L,'SUBTRACT',x,XD),-1.),M_(N,L,'MULTIPLY',M_(N,L,'SUBTRACT',z,ZD),.18)),-.25)
            return M_(N,L,'MULTIPLY',M_(N,L,'MULTIPLY',a,b),M_(N,L,'GREATER_THAN',y,-.36))
        CUTC=[drum,fl,cab,YM,lo_]
        for m,c in zip(CUTC,('9AA5AB','8296A1','E3E7E9','FFCC00','23282C')): cutmask(m,reg,tuple(q*.8 for q in srgb(c)))
    # Gestell
    fr=mat('gestell',srgb('46525A'),.5,.3);zf=3.02-ZD
    for y in (W2+.17,-W2-.17):
        for dx in (-.42,.42): t=tube('bein',[(dx,y,zf),(0,y,0)],.035,fr);t.parent=piv
        o=box('fuss',(0,y,zf+.02),(1.1,.10,.05),fr);o.parent=piv
        o=lathe('lager',[(0,y-.05),(.13,y-.05),(.13,y+.05),(0,y+.05)],fr);o.parent=piv
    o=box('motor',(0,-W2-.50,-.05),(.42,.38,.42),fr,.03);o.parent=piv
    # Kabel zur Umlenkrolle, durch den Boden, im Hakenarm entlang
    a=math.radians(200);p0=V((XD+.455*math.cos(a),.0,ZD+.455*math.sin(a)));rol=V((-5.82,0,3.02))
    pts=[p0,V((rol.x+.10,0,rol.z+.12)),V((rol.x-.02,0,rol.z+.02)),ARM0,ARM1]
    RUN[:]=pts;t=tube('kabel_lauf',pts,.0205,cab2);t.parent=parent
    o=lathe('rolle',[(0,-.07),(.10,-.07),(.10,-.05),(.07,-.03),(.07,.03),(.10,.05),(.10,.07),(0,.07)],steel,40);o.location=(rol.x-.075,0,rol.z+.085);o.parent=parent
    o=box('schlitz',(rol.x-.02,0,3.007),(.34,.20,.004),black,0);o.parent=parent
    for q in (-.10,.10): o=box('bock',(rol.x-.075,q,3.03),(.12,.025,.13),fr,.005);o.parent=parent
def beads(n=5,gap=.42):       # gelbe Wickel auf dem Kabel, machen den Ablauf sichtbar
    L=[(RUN[i+1]-RUN[i]).length for i in range(len(RUN)-1)];tot=L[0]+L[1]+L[2]*.35;os_=[lathe('wickel',[(.018,-.03),(.030,-.03),(.030,.03),(.018,.03),(.018,-.03)],mat('w%d'%i,YEL,.5),20) for i in range(n)]
    for o in os_: o.parent=AC;o.rotation_mode='QUATERNION'
    def put(s_):
        for i,o in enumerate(os_):
            x=(s_+i*gap)%(n*gap);j=0
            while j<2 and x>L[j]: x-=L[j];j+=1
            d=(RUN[j+1]-RUN[j]).normalized();o.location=RUN[j]+d*x;o.rotation_quaternion=d.to_track_quat('Y','Z');o.hide_render=j==2 and x>L[2]*.3
    return put
RUN=[]
cab2=mat('kabel2',srgb('D5DADE'),.30,.8)
def arm(parent=AC):
    a=mat('arm',srgb('3A3F42'),.5,.5);d=(ARM1-ARM0).normalized();o=tube('arm',[ARM0,ARM1-d*.1],.055,a);o.parent=parent
    o=box('kasten',(ARM0.x+.05,0,ZB+.06),(.5,.36,.18),a);o.parent=parent
def hook(parent=AC,c=None,sc=1.0):
    c=c or ARM1;pts=[]
    pts=[V((.30,0,.40)),V((.05,0,.05))]
    for i in range(15): q=math.radians(150+i*15);pts.append(V((.17+.17*math.cos(q),0,-.12+.17*math.sin(q))))
    pts.append(V((.33,0,.06)))
    o=tube('haken',[p*sc for p in pts],.032*sc,mat('hk',YEL,.4,.2));o.location=c;o.parent=parent;return o
def cabin():
    f=mat('boden',srgb('6B7266'),.7);o=box('boden',(-4.4,0,2.98),(8.5,1.62,.05),f,0);o.parent=AC
    rib=mat('spant',srgb('77836F'),.6)
    for i in range(9):
        x=-8.0+i*.92;pts=[(x,-.93*math.cos(q),3.95+1.0*math.sin(q)) for q in [math.radians(-55+j*145/18) for j in range(19)]];t=tube('sp',pts,.022,rib,taper=True);t.parent=AC
    for z in (3.6,4.3): t=tube('st',[(-8,-.93,z),(-.6,-.93,z)],.014,rib);t.parent=AC
# ---------------------------------------------------------------- CG-4A (vereinfacht)
def cg4a():
    G=D.objects.new('G',None);s.collection.objects.link(G);ol=mat('g_oliv',srgb('4E5232'),.7);gl=mat('g_glas',srgb('9FB4BE'),.12,.0);wh=mat('g_weiss',srgb('E8E6DC'),.6)
    sec=[(0,.18,1.05,1.45),(-.18,.52,.80,1.95),(-.55,.86,.58,2.42),(-1.1,1.04,.46,2.78),(-1.9,1.1,.42,2.96),(-4.2,1.1,.42,2.98),(-6.6,1.08,.46,2.96),(-8.6,.72,.85,2.78),(-11.2,.36,1.3,2.55),(-14.2,.10,1.72,2.35)]
    K=40;vs=[];fs=[]
    for x,hw,z0,z1 in sec:
        for i in range(K):
            a=2*math.pi*i/K;c,q=math.cos(a),math.sin(a);e=2/3.6;vs.append((x,hw*math.copysign(abs(c)**e,c),(z0+z1)/2+(z1-z0)/2*math.copysign(abs(q)**e,q)))
    for j in range(len(sec)-1):
        for i in range(K): a=j*K+i;b=j*K+(i+1)%K;fs.append((a,b,b+K,a+K))
    fs.append(tuple(range(K))[::-1]);me=D.meshes.new('rumpf');me.from_pydata(vs,[],fs);o=link('g_rumpf',me,ol);me.materials.append(gl);o.parent=G
    for p in me.polygons:
        if p.center.x>-1.5 and p.center.z>1.55: p.material_index=1
    for i in range(0,K,4):       # Rahmen der Verglasung
        P=[V(vs[j*K+i]) for j in range(5)]
        if P[2].z>1.4: t=tube('rahmen',[p*1.0+V((.0,0,.01)) for p in P],.022,ol);t.parent=G
    for j in (1,2,3): P=[V(vs[j*K+i]) for i in range(K) if vs[j*K+i][2]>1.4];P.sort(key=lambda p:math.atan2(p.z-1.6,p.y));t=tube('ring',P,.022,ol);t.parent=G
    def slab(n,pts,z,th,m):
        v=[(x,y,z+th/2) for x,y in pts]+[(x,y,z-th/2) for x,y in pts];k=len(pts);f=[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)];me=D.meshes.new(n);me.from_pydata(v,[],f);o=link(n,me,m,False);q=o.modifiers.new('b','BEVEL');q.width=th*.42;q.segments=3;o.parent=G;return o
    slab('fluegel',[(-2.5,-12),(-2.35,0),(-2.5,12),(-3.2,12.75),(-4.3,12.7),(-5.5,8),(-5.6,0),(-5.5,-8),(-4.3,-12.7),(-3.2,-12.75)],3.08,.32,ol)
    slab('hoehe',[(-12.6,-2.6),(-12.4,0),(-12.6,2.6),(-14.0,2.7),(-14.2,0),(-14.0,-2.7)],2.35,.12,ol)
    o=slab('seite',[(-11.6,0),(-13.0,1.9),(-14.0,2.25),(-14.7,1.8),(-14.7,-.3),(-14.2,-.5)],0,.12,ol);o.rotation_euler=(math.pi/2,0,0);o.location=(0,0,2.3)
    for q in (-1,1):
        for x in (-3.0,-4.9): t=tube('strebe',[(x,q*1.05,.75),(x-.05,q*5.6,2.95)],.05,ol);t.parent=G
        w=lathe('rad',[(0,-.12),(.36,-.12),(.42,-.05),(.42,.05),(.36,.12),(0,.12)],black,40);w.location=(-4.2,q*1.35,.42);w.parent=G
    me=[box('band',(-7.0,0,1.68),(.55,2.10,2.52),wh,.0)][0];D.objects.remove(me)
    return G
NOSE=V((-1.05,0,2.86))
# ---------------------------------------------------------------- Himmel, Sonne, Boden
def world(ground=False,hz='C9D2D6',up='6F93B8'):
    w=D.worlds.new('w');s.world=w;w.use_nodes=True;N_,L_=w.node_tree.nodes,w.node_tree.links;bg=N_['Background'];tc=N_.new('ShaderNodeTexCoord');sp=N_.new('ShaderNodeSeparateXYZ');L_.new(tc.outputs['Generated'],sp.inputs[0]);rp=N_.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position=.0;rp.color_ramp.elements[0].color=(*srgb(hz),1);rp.color_ramp.elements[1].position=.55;rp.color_ramp.elements[1].color=(*srgb(up),1);L_.new(sp.outputs[2],rp.inputs[0]);L_.new(rp.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.95
def sun(e,rot,ang=3):
    o=D.objects.new('sun',D.lights.new('sun','SUN'));o.data.energy=e;o.data.angle=math.radians(ang);o.data.color=(1,.95,.88);o.rotation_euler=[math.radians(a) for a in rot];s.collection.objects.link(o)
def area(loc,tgt,e,size,col=(1,1,1)):
    o=D.objects.new('a',D.lights.new('a','AREA'));o.data.energy=e;o.data.size=size;o.data.color=col;o.location=loc;o.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o);o.parent=AC
def field(z=0):
    bm=bmesh.new();bmesh.ops.create_grid(bm,x_segments=2,y_segments=2,size=900);me=D.meshes.new('feld');bm.to_mesh(me);m=mat('feld',srgb('7C7A55'),.95);o=link('feld',me,m);o.location=(300,0,z);global FELD;FELD=o
    N_,L_=m.node_tree.nodes,m.node_tree.links;tc=N_.new('ShaderNodeTexCoord');acc=None;b=N_['Principled BSDF']
    rp=N_.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].position=.36;rp.color_ramp.elements[0].color=(*srgb('5F6440'),1);rp.color_ramp.elements[1].position=.66;rp.color_ramp.elements[1].color=(*srgb('948B66'),1)
    n1=N_.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=.22;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.72;L_.new(tc.outputs['Object'],n1.inputs['Vector']);L_.new(n1.outputs[0],rp.inputs[0])
    cd=N_.new('ShaderNodeCameraData');mr=N_.new('ShaderNodeMapRange');mr.inputs[1].default_value=60;mr.inputs[2].default_value=800;L_.new(cd.outputs['View Distance'],mr.inputs[0]);mx=N_.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[7].default_value=(*srgb('B5BDBB'),1);L_.new(mr.outputs[0],mx.inputs[0]);L_.new(rp.outputs[0],mx.inputs[6]);L_.new(mx.outputs[2],b.inputs['Base Color'])
    h=mat('huegel',srgb('9DAAAF'),1);random.seed(4)       # ferne Huegelkette im Dunst
    pts=[(760*math.cos(q),760*math.sin(q),z+30+20*math.sin(q*5+1)+9*math.sin(q*13)) for q in [math.radians(-150+j*3) for j in range(101)]];v=[(x,y,z-5) for x,y,_ in pts]+pts;k=len(pts);me=D.meshes.new('h');me.from_pydata(v,[],[(i,i+1,i+1+k,i+k) for i in range(k-1)]);link('h',me,h)
def rope(n,pts,r,m=None): return tube(n,pts,r,m or nylon)
cam=D.objects.new('cam',D.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_start=.5;cam.data.clip_end=3000;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
def look(c,t,lens):
    cam.location=c;cam.rotation_euler=(V(t)-V(c)).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
SPIN=lambda deg:setattr(spin,'rotation_euler',(0,-math.radians(deg),0))
if S=='11':
    c47(True);cabin();winch();arm();hook();world();field(-75);sun(3.4,(48,0,150));area((-5.2,2.6,5.6),(XD,0,ZD),75,1.6)
    def state(k):
        t=k/FPS;u=min(1,t/2.05);e=ease(u)**.9;d=46*(3.05/46)**e;tg=V((-3.2,-.6,2.6)).lerp(V((XD-.15,0,ZD-.12)),ease(min(1,u*1.25)))
        dr=V((-.80,.60,-.12)).normalized().lerp(V((-.60,.80,.27)).normalized(),e).normalized();d*=1-.07*ease((t-2.05)/1.7)
        look(tg+dr*d,tg,lerp(37,40,e));fade.default_value=ease((t-.45)/.55);AC.location.z=.10*math.sin(t*1.1);FELD.location.x=300-45*t;SPIN(3*t)
if S=='12a':
    c47();arm();hk=hook(sc=1.5);world();field(-3.6);sun(3.4,(48,0,150));kab=tube('kab',[ARM0+V((.05,0,.02)),ARM1,ARM1],.022,cab2)
    lo=[rope('schlaufe%d'%q,[(0,0,0)]*61,.042) for q in (0,1)];pm=mat('stange',srgb('A08A5C'),.8)
    pol=[tube('stange',[(0,q*3.2,-3.7),(0,q*3.2,0)],.045,pm) for q in (-1,1)]
    def state(k):
        t=k/FPS;tc=.42;v=16;f=max(0,t-tc);pay=1.45*ease((f-.08)/.62);H0=ARM1+V((.18,0,-.05));H=H0+V((-.98,0,-.13))*pay;gx=H0.x+(tc-t)*v     # gx = Stangen (Boden zieht nach hinten)
        hk.location=ARM1+V((-.98,0,-.13))*pay;setpts(kab,[ARM0+V((.05,0,.02)),ARM1+V((.02,0,.06)),hk.location+V((.45,0,.60))*(1-min(1,pay/.5))*.0+V((.05*1.5,0,.05*1.5))])
        G_=V((gx-45,0,-3.55));e=ease(f/.34);FELD.location.x=300-v*t
        for q,o in zip((-1,1),lo):        # Schlaufe: Mitte -> Stangenspitze -> am Boden zurueck zum Segler; nach dem Fassen zieht sie sich gerade
            top=V((gx,q*3.2,H0.z+.75));bot=V((gx-.4,q*2.9,-3.55));P=[]
            for i in range(61):
                if i<=24: w=i/24;a_=V((gx if f==0 else lerp(H.x,gx,w),q*3.2*w,H0.z+.0+.75*w**2))
                elif i<=40: a_=top.lerp(bot,(i-24)/16)
                else: a_=bot.lerp(G_,(i-40)/20)
                P.append(a_.lerp(H.lerp(G_,(i/60)**1.6)+V((0,q*.05,0)),e))
            setpts(o,P)
        for o in pol: o.location=(gx,0,H0.z+.80)
        for o in pol: o.data.splines[0].points[0].co.z=-3.6-(H0.z+.80)
        look((-13.6+.5*t,6.2,-1.9),(-7.2-.7*ease(f/.7),0,-.35),30)
if S=='12b':
    c47(True);cabin();winch(True);run=beads();world();sun(3.2,(48,0,150));area((-6.6,2.2,5.9),(XD,0,ZD),95,1.2);area((-3.6,2.4,4.4),(XD,0,ZD),35,1.0,(1,.93,.85))
    def state(k):
        t=k/FPS;g=ease((t-.85)/.55)           # "against a brake" ab 1,3 s
        w=lambda x:360*x if x<.9 else 360*.9+(360*(x-.9)-85*(x-.9)**2)       # Grad; Bremse nimmt Tempo heraus (10 Grad je Bild, kein Rueckwaerts-Effekt bei 45 Grad Lochteilung)
        SPIN(w(t));run(math.radians(w(t))*.42);glow[0].default_value=.38*g
        for o,y in secs: o.location.y=-y*.36*g      # Scheiben werden zusammengepresst
        a=math.radians(128-7*t/2.5);d=2.55-.25*ease(t/2.5);look((XD-.05+d*math.cos(a)*.95,d*math.sin(a)*.86,ZD+.95),(XD-.06,0,ZD-.10),38)
if S=='12c':
    c47();arm();HK=ARM1+V((-3.0,0,-.7));hook(c=HK);tube('kab',[ARM0+V((.05,0,.02)),ARM1,HK],.03,cab2).parent=AC;G=cg4a();world();field();sun(3.6,(52,0,150))
    R0=14;tw=mat('nylon_streif',srgb('F4F0E4'),.7);bandm=mat('band',YEL,.55)
    rp=rope('seil',[(0,0,0)]*81,1.0,tw);rp.data.bevel_depth=.075;bands=[lathe('ring',[(1.0,-.5),(1.14,-.5),(1.14,.5),(1.0,.5)],bandm,32) for _ in range(9)]
    def state(k):
        t=k/FPS;e=ease(t/1.75);L=lerp(25,41,e**.9);G.location.x=1.6*ease((t-.95)/1.4)       # Segler ruckt weich an
        AC.location=(L+8.35,-1.2,lerp(12.2,14.6,e));a=NOSE+G.location;b=AC.location+HK+V((.15,0,-.1));sg=lerp(1.3,.0,ease(t/.55));P=[]
        for i in range(81): q=i/80;P.append(a.lerp(b,q)-V((0,0,sg*math.sin(math.pi*q))))
        setpts(rp,P);r=lerp(.17,.070,e);rp.data.bevel_depth=r
        for j,o in enumerate(bands):       # gelbe Marken wandern auseinander: das Seil wird laenger und duenner
            q=(j+.6)*.045;p=a.lerp(b,q)-V((0,0,sg*math.sin(math.pi*q)));dv=(b-a).normalized();o.location=p;o.rotation_mode='QUATERNION';o.rotation_quaternion=dv.to_track_quat('Y','Z');o.scale=(r*1.12,.34,r*1.12)
        look((-13.4+.5*t,3.0,9.4),(9,-.4,5.7),24)
s.render.fps=FPS;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=PC;s.frame_start=1;s.frame_end=N
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';RD=os.path.join(HERE,'render')
def engine():
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=64
    if hasattr(s.eevee,'use_raytracing'): s.eevee.use_raytracing=True
    if hasattr(s.eevee,'use_shadows'): s.eevee.use_shadows=True
def shot(k,path): state(k);bpy.context.view_layer.update();s.render.filepath=path;bpy.ops.render.render(write_still=True)
if MODE=='still':
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(os.environ.get('SPP',20));s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.cycles.transparent_max_bounces=64;s.render.threads_mode='FIXED';s.render.threads=3
    shot(round(U*(CUT_N-1)),os.path.join(HERE,'p',f's{S}_u{int(U*100):03d}.png'))
elif MODE=='frames12':
    engine();s.render.resolution_percentage=50;k0=round(U*(CUT_N-12));od=os.path.join(RD,f'probe{S}');fs=[os.path.join(od,f'm_{k0+i:04d}.png') for i in range(12)]
    for i,f in enumerate(fs): shot(k0+i,f)
    import numpy as np
    w_,h_=540,960;g=8;sheet=np.ones(((h_+g)*3+g,(w_+g)*4+g,4),np.float32)*np.array([.1,.1,.1,1],np.float32)
    for i,f in enumerate(fs):
        im=D.images.load(f);a=np.empty(w_*h_*4,np.float32);im.pixels.foreach_get(a);r,c=2-i//4,i%4;sheet[g+r*(h_+g):g+r*(h_+g)+h_,g+c*(w_+g):g+c*(w_+g)+w_]=a.reshape(h_,w_,4)
    out=D.images.new('k',sheet.shape[1],sheet.shape[0]);out.pixels.foreach_set(sheet.ravel());out.filepath_raw=os.path.join(RD,f'probe{S}_kontakt.png');out.file_format='PNG';out.save()
elif MODE in('eevee','preview'):
    engine();s.render.resolution_percentage=100
    if MODE=='preview': shot(round(U*(CUT_N-1)),os.path.join(RD,f'preview{S}.png'))
    else:
        for k in range(N):       # Einzelbilder; vorhandene werden uebersprungen (fortsetzbar)
            f=os.path.join(RD,f's{S}',f'f_{k+1:04d}.png')
            if not os.path.exists(f): shot(k,f)
        print(f'fertig: {N} Bilder in {RD}/s{S}/')
