# AF4590 3.9 map: IGN 2000 orthophoto (Licence Ouverte 2.0, "Source: IGN"), growing flight track CDG 26R -> Gonesse, heading for Le Bourget.
# Track = same geometry as the hook 3D flight path (hook.py): lift-off 3,000 m from 26R east end at 16:43:22 (BEA interim: main gear leaves ground 14:43:22 UTC), quadratic curve to the crash site, ~96 m/s.
import sys, math, json, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
sys.path.insert(0,'/tmp/af/src'); import gfx3
W,H,FPS=1920,1080,30
F=gfx3.F; Y=gfx3.Y; WH=gfx3.WH; RED=(235,60,45)
J=json.load(open('/tmp/af/ortho/cdg2000_z14.json')); P14=J['pixel_size_m_3857']; BB=J['bbox_3857']
ORTHO=Image.open('/tmp/af/ortho/cdg2000_z14.jpg').convert('RGB')
P17=1.194328566955879; ORG=(271504.3244689442+16032.0*P17, 6277620.259004956-2485.0*P17)
K=math.cos(math.radians(48.996))
R=6378137.0
def ll2m(lon,lat): return (math.radians(lon)*R, math.log(math.tan(math.pi/4+math.radians(lat)/2))*R)
def m2px(x,y): return ((x-BB['minx'])/P14, (BB['maxy']-y)/P14)
def w2px(wx,wy): return m2px(ORG[0]+wx/K, ORG[1]+wy/K)   # world ground metres rel. 26R east end
def ll2px(lon,lat): return m2px(*ll2m(lon,lat))
HDG=math.radians(265.4); U=(math.sin(HDG),math.cos(HDG))
LIFT=(U[0]*3000,U[1]*3000); P1=(U[0]*5600,U[1]*5600); CRASH=(-10134.0,-1470.0)
def bez(s): return tuple((1-s)**2*LIFT[i]+2*(1-s)*s*P1[i]+s**2*CRASH[i] for i in range(2))
N=2000; pts=[bez(i/N) for i in range(N+1)]; cum=[0.0]
for i in range(N): cum.append(cum[-1]+math.dist(pts[i],pts[i+1]))
T_LIFT=16*3600+43*60+22; T_END=gfx3.ZERO; T_ROLL=16*3600+42*60+31
SPD=cum[-1]/(T_END-T_LIFT)
def track(tod):
    """list of world points flown up to time tod (ground roll + air)"""
    out=[]
    if tod<=T_ROLL: return out
    # ground roll: constant acceleration from 75 m to 3000 m in 42 s
    tr=min(tod,T_LIFT)-T_ROLL; d=75+(3000-75)*(tr/(T_LIFT-T_ROLL))**2
    out=[(U[0]*75,U[1]*75),(U[0]*d,U[1]*d)]
    if tod>T_LIFT:
        s=min(cum[-1],(tod-T_LIFT)*SPD); i=next(k for k in range(len(cum)) if cum[k]>=s)
        out+=pts[:i+1:10]+[pts[i]]
    return out
LB=(2.4414,48.9694); GON=(2.4489,48.9869)
# view: centre between runway and Le Bourget
c0=ll2px(2.515,48.992); c1=ll2px(2.500,48.988)
def view(u):  # u 0..1 slow push
    cx=c0[0]+(c1[0]-c0[0])*u; cy=c0[1]+(c1[1]-c0[1])*u; vw=2700-250*u; return cx,cy,vw
def frame(tod,u,clock=True):
    cx,cy,vw=view(u); vh=vw*9/16
    box=(cx-vw/2,cy-vh/2,cx+vw/2,cy+vh/2)
    im=ORTHO.transform((W,H),Image.EXTENT,box,Image.BICUBIC)
    im=ImageEnhance.Color(im).enhance(0.55); im=ImageEnhance.Brightness(im).enhance(0.62)
    s=W/vw; S=lambda p:((p[0]-box[0])*s,(p[1]-box[1])*s)
    d=ImageDraw.Draw(im)
    # runway 26R highlight
    a=S(w2px(0,0)); b=S(w2px(U[0]*4215,U[1]*4215)); d.line([a,b],fill=(255,255,255),width=5)
    def lab(p,txt,size=40,col=WH,anchor='la',dx=16,dy=-50):
        d.text((p[0]+dx,p[1]+dy),txt,font=F(size),fill=col,anchor=anchor,stroke_width=5,stroke_fill=(0,0,0))
    lab(b,'RUNWAY 26R',36,dx=-10,dy=26,anchor='ra')
    lab(S(ll2px(2.585,48.986)),'PARIS-CHARLES DE GAULLE',46,dx=0,dy=20,anchor='ma')
    lb=S(ll2px(*LB)); d.ellipse([lb[0]-12,lb[1]-12,lb[0]+12,lb[1]+12],outline=Y,width=5); lab(lb,'LE BOURGET AIRPORT',44,Y,anchor='ra',dx=-22,dy=10)
    gp=S(ll2px(*GON)); lab(gp,'GONESSE',38,(220,220,220),anchor='ma',dx=0,dy=-90)
    tr=[S(w2px(*p)) for p in track(tod)]
    if len(tr)>1:
        d.line(tr,fill=(0,0,0),width=13,joint='curve'); d.line(tr,fill=RED,width=7,joint='curve')
        hx,hy=tr[-1]
        if tod<T_END:
            # intended path to Le Bourget (dashed, thin)
            n=14
            for k in range(0,n,2):
                p=(hx+(lb[0]-hx)*k/n, hy+(lb[1]-hy)*k/n); q=(hx+(lb[0]-hx)*(k+1)/n, hy+(lb[1]-hy)*(k+1)/n)
                d.line([p,q],fill=(255,220,120),width=3)
            d.ellipse([hx-11,hy-11,hx+11,hy+11],fill=(255,255,255),outline=(0,0,0),width=3)
    d.text((W-60,H-46),'RECONSTRUCTION · TRACK SIMPLIFIED (BEA) · AERIAL IMAGE 2000: SOURCE IGN',font=F(22,700),fill=(190,190,190),anchor='rs',stroke_width=2,stroke_fill=(0,0,0))
    if clock: im=gfx3.clock(im,tod)
    return im
if __name__=='__main__':
    if sys.argv[1]=='frames':
        for t in sys.argv[2].split(','):
            hh,mm,ss=t.split(':'); tod=int(hh)*3600+int(mm)*60+float(ss)
            frame(tod,max(0,min(1,(tod-T_LIFT+10)/90))).save(f'/tmp/af/t3/t_map_{t.replace(":","")}.jpg',quality=88)
    else:  # render tod_start dur out
        hh,mm,ss=sys.argv[2].split(':'); t0=int(hh)*3600+int(mm)*60+float(ss); dur=float(sys.argv[3]); out=sys.argv[4]
        ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for k in range(int(dur*FPS)):
            tod=t0+k/FPS; ff.stdin.write(frame(tod,min(1,k/(dur*FPS))).tobytes())
        ff.stdin.close(); ff.wait()
