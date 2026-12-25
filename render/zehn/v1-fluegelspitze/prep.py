# Vorbereitung: Texturen saeubern (Kennungen, Lothringerkreuz, Wappen, Balkenkreuze raus) und Wolkenbilder rechnen
import cv2,numpy as np,os
from scipy.ndimage import map_coordinates,zoom,gaussian_filter
cv2.setNumThreads(1);H=os.path.dirname(os.path.abspath(__file__));T=H+'/tex/';O=H+'/model/';R=lambda n:cv2.imread(T+n+'.png')
def inp(a,m,g=3): return cv2.inpaint(a,cv2.dilate(m.astype(np.uint8)*255,np.ones((g,g))),5,cv2.INPAINT_TELEA)
def box(a,*bs):
    m=np.zeros(a.shape[:2],bool)
    for x0,y0,x1,y1 in bs: m[y0:y1,x0:x1]=1
    return m
light=lambda a:(a.min(2)>75)&(a[...,1]>150)
# Rumpf: helle Zeichen in den Seitenbereichen; Seriennummer dunkel
a=R('534490_Image_11');S=a.shape[0]/333.
q=lambda *b:tuple(int(v*S) for v in b)
m=box(a,q(143,8,177,46),q(214,8,248,46),q(143,125,177,160),q(213,125,235,160))&(a[...,1]>120)&(a[...,0]>95)
m|=box(a,q(14,28,36,52),q(14,115,36,140))&(a.min(2)>120)
m|=box(a,q(236,10,292,40),q(236,128,292,158))&(a.max(2)<70)
m|=box(a,q(80,8,140,30))&(a.min(2)>120)
a=inp(a,m,7)
for b in (q(84,10,142,30),): pass
cv2.imwrite(O+'t_fus.png',a)
a=R('534490_Image_13');s=a.shape[0]/333.
m=box(a,*[tuple(int(v*s) for v in b) for b in ((195,0,235,40),(195,243,235,292))])&(a.min(2)>150);cv2.imwrite(O+'t_rad.png',inp(a,m,5))
a=R('534490_Image_5');s=a.shape[0]/333.;m=np.zeros(a.shape[:2],np.uint8)
for x,y in ((130,164),(208,297)): cv2.circle(m,(int(x*s),int(y*s)),int(25*s),255,-1)
g=np.array(a[int(100*s),int(160*s)]) ;a[m>0]=a[int(110*s),int(180*s)];cv2.imwrite(O+'t_fin.png',a)
a=R('4db3ef_Image_1.001');s=a.shape[0]/333.;m=np.zeros(a.shape[:2],bool)
for x,y,r in ((161,72,11),(229,72,11),(296,72,11),(299,168,11),(233,249,7),(233,264,7)): m|=box(a,tuple(int(v*s) for v in (x-r,y-r,x+r,y+r)))
for x,y,r in ((161,72,11),(229,72,11),(296,72,11),(299,168,11),(233,249,7),(233,264,7)):   # Flicken aus der Nachbarschaft statt Weichzeichner
    r=int(r*s);x=int(x*s);y=int(y*s);d=int(-27*s) if r>25 else 0;e=0 if r>25 else int(-22*s) if y<257*s else int(22*s)
    p=a[y-r+(d or e):y+r+(d or e),x-r:x+r].copy();k=np.zeros((2*r,2*r),np.float32);k[4:-4,4:-4]=1;k=cv2.GaussianBlur(k,(0,0),2)[...,None];a[y-r:y+r,x-r:x+r]=p*k+a[y-r:y+r,x-r:x+r]*(1-k)
cv2.imwrite(O+'t_v1.png',a)
# Kumuluswolken: Dichtegitter, Licht von oben rechts, Blick entlang z
def fbm(sh,seed,octv=5,base=3):
    r=np.random.default_rng(seed);o=np.zeros(sh,np.float32);A=1
    for i in range(octv):
        n=base*2**i;g=r.random((n+1,n+1,n+1)).astype(np.float32)
        idx=np.meshgrid(*[np.linspace(0,n*k/max(sh),k) for k in sh],indexing='ij');o+=A*map_coordinates(g,idx,order=1,mode='wrap');A*=.52
    return (o-o.mean())/o.std()
sh=(150,260,150)   # y(hoch), x, z(Tiefe)
for i in range(5):
    r=np.random.default_rng(50+i);y,x,z=np.meshgrid(*[np.arange(k,dtype=np.float32) for k in sh],indexing='ij');d=np.full(sh,-9.,np.float32)
    for k in range(26):
        cx=130+r.normal(0,42);top=1-abs(cx-130)/125;rad=r.uniform(18,38)*(.45+.6*max(top,.1));cy=34+r.random()**1.1*68*max(top,0);cz=75+r.normal(0,16)
        d=np.logaddexp(d*7,7*(1-np.sqrt((x-cx)**2+((y-cy)*1.12)**2+(z-cz)**2)/rad))/7
    n=fbm(sh,i,6,4);den=np.clip((d+.34*n-.10*np.abs(n)-.18)*3.2,0,1)*np.clip((y-26-5*n)/16,0,1)
    e=np.minimum.reduce([x,sh[1]-1-x,y+6,sh[0]-1-y,z,sh[2]-1-z]);den*=np.clip(e/14,0,1)
    # Licht: Scherung, dann von oben aufsummieren
    sx=.55;sz=-.45;Y=np.arange(sh[0]);lit=np.zeros(sh,np.float32);acc=np.zeros(sh[1:],np.float32);M=lambda a,dx,dz:np.roll(np.roll(a,dx,0),dz,1)
    px=pz=0
    for yy in range(sh[0]-1,-1,-1):
        nx=int(round((sh[0]-1-yy)*-sx));nz=int(round((sh[0]-1-yy)*-sz));acc=M(acc,nx-px,nz-pz);px,pz=nx,nz;lit[yy]=acc;acc=acc+den[yy]
    lit=gaussian_filter(lit,1.6);L=.55*np.exp(-.10*lit)+.45*np.exp(-.018*lit);hgt=np.clip((y-20)/110,0,1)
    T_=np.ones(sh[:2],np.float32);C=np.zeros(sh[:2]+(3,),np.float32);sun=np.float32([.93,.98,1.0]);amb=np.float32([.66,.55,.46])  # BGR
    for zz in range(sh[2]):
        a_=1-np.exp(-.11*den[:,:,zz]);c=L[:,:,zz][...,None]*sun*.95+amb*(.32+.42*hgt[:,:,zz][...,None]);C+=(T_*a_)[...,None]*c;T_*=1-a_
    A_=1-T_;rgb=C/np.maximum(A_,1e-3)[...,None];im=np.dstack([np.clip(rgb,0,1.0),A_])[::-1];im=cv2.resize(im,(1040,600),interpolation=cv2.INTER_CUBIC)
    nn=cv2.GaussianBlur(np.random.default_rng(i).normal(0,1,(600,1040)).astype(np.float32),(0,0),2.2)*4;im[...,3]=np.clip(im[...,3]+np.clip(im[...,3]*(1-im[...,3])*4,0,1)*nn*.10,0,1)
    im[...,:3]=np.clip(im[...,:3],0,1)**(1/1.0);cv2.imwrite(O+f'cloud{i}.png',(np.clip(im,0,1)*255).astype(np.uint8))

# Suedengland: Feldermuster mit Hecken, Baeumen, Waeldchen, Weg (4096 px = 5 km), nahtlos
from scipy.spatial import cKDTree
N=4096;r=np.random.default_rng(7);P=r.random((520,2));PP=np.vstack([P+[i,j] for i in(-1,0,1) for j in(-1,0,1)]);ID=np.tile(np.arange(len(P)),9)
def tile(n,seed,sig):   # nahtloses Rauschen
    a=np.random.default_rng(seed).normal(0,1,(n,n)).astype(np.float32);f=np.fft.rfft2(a);ky=np.fft.fftfreq(n)[:,None];kx=np.fft.rfftfreq(n)[None];a=np.fft.irfft2(f*np.exp(-2*(np.pi*sig)**2*(kx**2+ky**2)),s=(n,n)).astype(np.float32);return a/a.std()
up=lambda a:cv2.resize(a,(N,N),interpolation=cv2.INTER_CUBIC)
yy,xx=np.mgrid[0:2048,0:2048].astype(np.float32)/2048;wx=tile(2048,1,60)*.006;wy=tile(2048,2,60)*.006
A=np.stack([xx+wx,yy+wy],-1).reshape(-1,2);dd,ii=cKDTree(PP).query(A,k=2);edge=((dd[:,1]-dd[:,0])).reshape(2048,2048).astype(np.float32);cid=ID[ii[:,0]].reshape(2048,2048)
pal=np.float32([[70,104,58],[84,118,62],[96,126,70],[60,92,54],[110,132,78],[142,146,92],[164,158,106],[120,112,82],[78,110,66],[88,120,72]])[r.choice(10,len(P),p=[.17,.15,.13,.12,.11,.09,.07,.03,.07,.06])]*r.uniform(.88,1.08,(len(P),1))
an=r.random(len(P))*np.pi;col=pal[cid];st=np.sin((xx*np.cos(an[cid])+yy*np.sin(an[cid]))*2048*.55);col=col*(1+.05*st*(r.random(len(P))>.5)[cid]+.05*tile(2048,3,3)+.06*tile(2048,4,25))[...,None]
g=up(col.astype(np.float32));e=up(edge);n1=tile(N,5,2.2);n2=tile(N,6,5);h=np.clip((.0021+.0011*n2-e)/.0009,0,1);wood=np.clip((up(tile(2048,8,42))-1.75)*8,0,1)*np.clip(1.2+n1*.6,0,1);h=np.maximum(h,wood)
sh_=np.roll(h,(-7,7),(0,1));g=g*(1-.42*np.clip(sh_-h,0,1))[...,None];tr=np.float32([44,64,36])*(1+.28*n1)[...,None];g=g*(1-h[...,None])+tr*h[...,None]
cv2.imwrite(O+'england.jpg',np.clip(g[...,::-1],0,255).astype(np.uint8),[1,90])
