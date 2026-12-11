# AF4590 Teil 2: route map Germany -> Paris -> New York -> (ship) -> Panama -> Ecuador. Own illustration, Natural Earth (public domain).
import math, subprocess, sys, shapefile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS,SS=1920,1080,30,2
OUT=sys.argv[1]; MODE=sys.argv[2]  # 'A' (Germany only) or 'B' (full route)
ONLY=[float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
FD='/mnt/project-files/posts/src/fonts/'
F=lambda s,w=800: ImageFont.truetype(FD+f'BarlowCondensed-{w}.ttf',s*SS)
Y=(255,204,0); WH=(240,240,240); BG=(14,15,17); GR=(150,150,150); LAND=(40,41,45); BORDER=(62,63,68); COAST=(78,80,86); DE=(58,56,44)
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def mx(lon): return lon
def my(lat): return math.degrees(math.log(math.tan(math.pi/4+math.radians(lat)/2)))
sf=shapefile.Reader('/tmp/af/ne/ne_50m_admin_0_countries')
idx=[f[0] for f in sf.fields[1:]].index('ADM0_A3')
polys=[]
for sr in sf.iterShapeRecords():
    s=sr.shape; a3=sr.record[idx]
    if a3=='ATA': continue
    pts=s.points; parts=list(s.parts)+[len(pts)]
    for i in range(len(parts)-1):
        ring=[(mx(lo),my(la)) for lo,la in pts[parts[i]:parts[i+1]]]
        polys.append((a3,ring))
# camera keyframes: t, lon, lat, width(deg)
if MODE=='A':
    DUR=3.0; KF=[(0,10.4,51.2,22),(3,10.0,51.0,17)]
else:
    DUR=15.0; KF=[(0,10.0,51.0,18),(0.8,6,50,20),(1.6,3.5,49.5,24),(4.2,-36,45,95),(5.2,-50,40,80),(8.0,-76,24,48),(11.0,-79,6,40),(15.0,-79.6,3.6,35)]
def cam(t):
    for i in range(len(KF)-1):
        a,b=KF[i],KF[i+1]
        if t<=b[0]:
            u=ease((t-a[0])/(b[0]-a[0]))
            lw=math.log(a[3])+(math.log(b[3])-math.log(a[3]))*u
            return a[1]+(b[1]-a[1])*u, my(a[2])+(my(b[2])-my(a[2]))*u, math.exp(lw)
    b=KF[-1]; return b[1],my(b[2]),b[3]
def gc(p,q,n=80):
    (lo1,la1),(lo2,la2)=[(math.radians(x),math.radians(y)) for x,y in (p,q)]
    A=[math.cos(la1)*math.cos(lo1),math.cos(la1)*math.sin(lo1),math.sin(la1)]
    B=[math.cos(la2)*math.cos(lo2),math.cos(la2)*math.sin(lo2),math.sin(la2)]
    om=math.acos(sum(a*b for a,b in zip(A,B))); out=[]
    for i in range(n+1):
        f=i/n; s1=math.sin((1-f)*om)/math.sin(om); s2=math.sin(f*om)/math.sin(om)
        v=[s1*a+s2*b for a,b in zip(A,B)]
        out.append((math.degrees(math.atan2(v[1],v[0])),math.degrees(math.asin(v[2]))))
    return out
MG=(6.44,51.19); CDG=(2.55,49.01); NY=(-74.0,40.70); PAN=(-79.75,9.1); MANTA=(-80.73,-0.95)
fl1=gc(MG,CDG,20); fl2=gc(CDG,NY,120)
ship=[NY,(-73.0,38.5),(-75.2,35.0),(-79.6,30),(-79.8,26.5),(-77.6,25.3),(-75.6,23.4),(-74.2,20.1),(-76.5,15.5),(-79.0,11.0),(-79.92,9.38),PAN,(-79.5,8.3),(-79.6,6.5),(-80.4,3),(-80.9,0.6),(-81.1,-0.4),MANTA]
def resample(path,n):
    seg=[math.dist(path[i],path[i+1]) for i in range(len(path)-1)]; L=sum(seg); out=[]
    for k in range(n+1):
        d=L*k/n; i=0
        while i<len(seg)-1 and d>seg[i]: d-=seg[i]; i+=1
        u=d/seg[i] if seg[i] else 0; out.append((path[i][0]+(path[i+1][0]-path[i][0])*u,path[i][1]+(path[i+1][1]-path[i][1])*u))
    return out
ship=resample(ship,300)
def part(path,u):
    if u<=0: return []
    n=len(path)-1; k=u*n; i=int(k); out=path[:i+1]
    if i<n: f=k-i; out=out+[(path[i][0]+(path[i+1][0]-path[i][0])*f,path[i][1]+(path[i+1][1]-path[i][1])*f)]
    return out
TL={'fl1':(0.2,1.2),'fl2':(1.2,4.0),'ship':(7.0,12.6)}
shipimg=Image.open('/tmp/af/img/ship-crop.jpg').convert('RGB') if MODE=='B' else None
def render(t):
    cx,cy,w=cam(t); s=W*SS/w
    P=lambda lon,lat: ((lon-cx)*s+W*SS/2, -(my(lat)-cy)*s+H*SS/2)
    PM=lambda x,y: ((x-cx)*s+W*SS/2, -(y-cy)*s+H*SS/2)
    im=Image.new('RGB',(W*SS,H*SS),BG); d=ImageDraw.Draw(im)
    # graticule
    for lo in range(-180,181,10):
        x=(lo-cx)*s+W*SS/2
        if 0<=x<=W*SS: d.line([(x,0),(x,H*SS)],fill=(22,23,26),width=SS)
    for la in range(-80,81,10):
        y=-(my(la)-cy)*s+H*SS/2
        if 0<=y<=H*SS: d.line([(0,y),(W*SS,y)],fill=(22,23,26),width=SS)
    lon0,lon1=cx-w*0.7,cx+w*0.7
    hl=ease(t/0.6) if MODE=='A' else 1.0
    for a3,r in polys:
        if max(p[0] for p in r)<lon0 or min(p[0] for p in r)>lon1: continue
        pts=[PM(*p) for p in r]
        col=LAND
        if a3=='DEU': col=tuple(int(LAND[i]+(DE[i]-LAND[i])*hl) for i in range(3))
        d.polygon(pts,fill=col,outline=BORDER,width=max(1,SS))
    for a3,r in polys:
        if a3=='DEU' and hl>0: d.line([PM(*p) for p in r]+[PM(*r[0])],fill=tuple(int(BORDER[i]+(Y[i]-BORDER[i])*hl*0.8) for i in range(3)),width=3*SS)
    # Germany outline glow in A
    def line(path,u,col,wd,dash=False):
        pp=[P(*p) for p in part(path,u)]
        if len(pp)<2: return None
        if dash:
            for i in range(0,len(pp)-1,2): d.line(pp[i:i+2],fill=col,width=wd*SS)
        else: d.line(pp,fill=col,width=wd*SS,joint='curve')
        return pp[-1]
    def dot(lon,lat,col,r=9,ring=True):
        x,y=P(lon,lat); r*=SS
        d.ellipse([x-r-4*SS,y-r-4*SS,x+r+4*SS,y+r+4*SS],fill=BG); d.ellipse([x-r,y-r,x+r,y+r],fill=col)
    def label(lon,lat,txt,a,dx=18,dy=-18,anchor='ld',size=44,col=WH):
        if a<=0: return
        x,y=P(lon,lat); c=tuple(int(BG[i]*(1-a)+col[i]*a) for i in range(3))
        d.text((x+dx*SS,y+dy*SS),txt,font=F(size),fill=c,anchor=anchor,stroke_width=5*SS,stroke_fill=BG)
    def chip(xy,txt,a,size=46):
        if a<=0: return
        f=F(size); b=d.textbbox((xy[0]*SS,xy[1]*SS),txt,font=f,anchor='lt'); pad=14*SS
        c=tuple(int(BG[i]*(1-a)+Y[i]*a) for i in range(3))
        d.rounded_rectangle([b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad],8*SS,fill=c); d.text((xy[0]*SS,xy[1]*SS),txt,font=f,fill=BG,anchor='lt')
    if MODE=='A':
        a=ease((t-0.6)/0.3); dot(*MG,Y,10); label(*MG,'MÖNCHENGLADBACH',a,dx=-18,dy=-16,anchor='rd')
        label(10.4,51.6,'GERMANY',ease((t-0.2)/0.4)*0.85,dx=0,dy=0,anchor='mm',size=80,col=(190,180,120))
    else:
        u1=ease((t-TL['fl1'][0])/(TL['fl1'][1]-TL['fl1'][0])); u2=ease((t-TL['fl2'][0])/(TL['fl2'][1]-TL['fl2'][0])); u3=(t-TL['ship'][0])/(TL['ship'][1]-TL['ship'][0]); u3=max(0,min(1,u3))
        line(fl1,u1,WH,4)
        h2=line(fl2,u2,Y,6)
        h3=line(ship,u3,WH,4,dash=True)
        dot(*MG,GR,7); label(*MG,'MÖNCHENGLADBACH',1-ease((t-0.6)/0.4),dx=-18,dy=-16,anchor='rd',size=40)
        if t>TL['fl1'][1]-0.1: dot(*CDG,WH,10); label(*CDG,'PARIS',ease((t-1.1)/0.3),dx=16,dy=20,anchor='la',size=46)
        if h2 and u2<1:
            x,y=h2; d.ellipse([x-12*SS,y-12*SS,x+12*SS,y+12*SS],fill=Y)
        chip((80,80),'CONCORDE · TWICE THE SPEED OF SOUND',ease((t-1.4)/0.4)*(1-ease((t-6.0)/0.4)))
        if t>TL['fl2'][1]-0.1: dot(*NY,WH,10); label(*NY,'NEW YORK',ease((t-3.9)/0.3),dx=16,dy=-14,anchor='ld',size=48)
        if h3 and u3<1:
            x,y=h3; d.ellipse([x-10*SS,y-10*SS,x+10*SS,y+10*SS],fill=WH)
        label(-71,15,'CARIBBEAN SEA',ease((t-9.0)/0.6)*0.6,dx=0,dy=0,anchor='mm',size=40,col=(170,170,170))
        if u3>0.62: dot(*PAN,WH,8); label(*PAN,'PANAMA CANAL',ease((t-10.4)/0.3),dx=18,dy=-6,anchor='ld',size=44)
        if u3>=1: dot(*MANTA,Y,10)
        label(-78.5,-1.6,'ECUADOR',ease((t-12.3)/0.4),dx=0,dy=0,anchor='lm',size=54,col=Y)
        chip((80,80),'MS DEUTSCHLAND · MORE THAN TWO WEEKS AT SEA',ease((t-7.2)/0.4))
    im=im.resize((W,H),Image.LANCZOS)
    if MODE=='B' and shipimg is not None:
        a=ease((t-4.3)/0.4)*(1-ease((t-7.6)/0.4))
        if a>0:
            sw=680; sh=int(sw*shipimg.height/shipimg.width)
            si=shipimg.resize((sw,sh),Image.LANCZOS)
            x0=W-sw-90; y0=int(H-sh-140+30*(1-a))
            fr=Image.new('RGB',(sw+12,sh+12),(240,240,240)); fr.paste(si,(6,6))
            mask=Image.new('L',fr.size,int(255*a)); im.paste(fr,(x0,y0),mask)
            dd=ImageDraw.Draw(im); f=ImageFont.truetype(FD+'BarlowCondensed-700.ttf',22)
            dd.text((x0+6,y0+sh+22),'MS Deutschland (2010) · Photo: Boatbuilder / Wikimedia Commons · CC BY-SA 3.0',font=f,fill=tuple(int(BG[i]*(1-a)+GR[i]*a) for i in range(3)))
    dd=ImageDraw.Draw(im); dd.text((W-60,H-50),'MAP: NATURAL EARTH · ROUTES SIMPLIFIED',font=ImageFont.truetype(FD+'BarlowCondensed-700.ttf',22),fill=(150,150,150),anchor='rd')
    return im
nfr=int(DUR*FPS); frames=range(nfr) if not ONLY else [int(o*FPS) for o in ONLY]
ff=None if ONLY else subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',OUT],stdin=subprocess.PIPE)
for fi in frames:
    im=render(fi/FPS)
    if ONLY: im.save(OUT.replace('.mp4',f'_{fi/FPS:05.2f}.jpg'),quality=85)
    else: ff.stdin.write(im.tobytes())
if ff: ff.stdin.close(); ff.wait()
