# AF4590 Part 3: photo/graphic clips timed to the placeholder VO (stimme-teil3-george-platzhalter-v1.mp3).
# Each clip = [vo_start, vo_end]; clock overlay is burnt in only in the preview (clean clips stay without clock).
import sys, math, subprocess, json
sys.path.insert(0,'/tmp/af/src')
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import gfx3, clock3
W,H,FPS=1920,1080,30
F=gfx3.F; M=gfx3.M; Y=gfx3.Y; WH=gfx3.WH; BG=gfx3.BG; GR=gfx3.GR; ease=gfx3.ease
I3='/tmp/af/img3/'; I2='/tmp/af/img/'
_c={}
def img(p):
    if p not in _c: _c[p]=Image.open(p).convert('RGB')
    return _c[p]
_v=None
def vign(im):
    global _v
    if _v is None:
        v=Image.new('L',(W,H),0); d=ImageDraw.Draw(v); d.ellipse([-300,-250,W+300,H+250],fill=255); _v=v.filter(ImageFilter.GaussianBlur(220)).point(lambda p:110+p*145//255)
    return Image.composite(im,Image.new('RGB',(W,H),(0,0,0)),_v)
def pan(p,x0,y0,x1,y1,cw,u):
    u=0.5*ease(u)+0.5*u; x=x0+(x1-x0)*u; y=y0+(y1-y0)*u
    return vign(img(p).transform((W,H),Image.EXTENT,(x,y,x+cw,y+cw*9/16),Image.BICUBIC))
def credit(im,txt):
    d=ImageDraw.Draw(im); d.text((60,H-46),txt,font=F(24,700),fill=(190,190,190),stroke_width=2,stroke_fill=(0,0,0),anchor='ls'); return im
def chip(im,txt,a,xy=(80,80),size=48):
    if a<=0: return im
    d=ImageDraw.Draw(im); f=F(size); b=d.textbbox(xy,txt,font=f,anchor='lt'); pad=14
    bg=tuple(int(Y[i]*a) for i in range(3)); d.rounded_rectangle([b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad],8,fill=bg)
    d.text(xy,txt,font=f,fill=tuple(int(BG[i]*a+bg[i]*(1-a)) for i in range(3)),anchor='lt'); return im
def radio(im,who,txt,a):
    if a<=0: return im
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    x0,y0=80,300; tw=max(d.textlength(txt,font=F(60)),d.textlength(who,font=F(30,700)))+80
    d.rectangle([x0,y0,x0+tw,y0+150],fill=(10,10,12,int(185*a))); d.rectangle([x0,y0,x0+8,y0+150],fill=Y+(int(255*a),))
    d.text((x0+36,y0+20),who,font=F(30,700),fill=GR+(int(255*a),)); d.text((x0+36,y0+60),txt,font=F(60),fill=WH+(int(255*a),))
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
CR={'ck-mae2':'Concorde F-BTSD, Musée de l\'Air et de l\'Espace · Photo: DiscoA340 / Wikimedia Commons · CC BY-SA 4.0',
    'ck-boaa':'Concorde G-BOAA flight deck (museum) · Photo: Alan Wilson / Wikimedia Commons · CC BY-SA 2.0',
    'ck-102':'Concorde flight deck (museum) · Photo: SailEOuiAla / Wikimedia Commons · CC BY-SA 4.0',
    'ck-fbtsd':'Air France Concorde F-BTSD flight deck (museum) · Photo: Alan Wilson / Wikimedia Commons · CC BY-SA 2.0',
    'fe-bbdg':'Concorde G-BBDG flight engineer panel · Photo: William M / Wikimedia Commons · CC BY-SA 3.0',
    'fe-1984':'File photo: Concorde flight deck in service, 1984 · Photo: Mike McBey / Wikimedia Commons · CC BY 2.0',
    'fbtsc-1990':'F-BTSC at Paris-CDG, 1990 · Photo: Frank Jäger / Wikimedia Commons · CC BY-SA 4.0',
    'fbtsc-2000':'F-BTSC at Paris-CDG, June 2000 · Photo: Passet Laurent / Wikimedia Commons · CC BY-SA 4.0'}
# ---- clip renderers: f(v, u) with v = VO time, u = 0..1 within clip ----
def c_enter(v,u):  # corridor view into the cockpit
    return credit(pan(I3+'ck-mae2.jpg',260,300,420,260,1400,u),CR['ck-mae2'])
def c_marty(v,u):
    im=pan(I3+'ck-boaa.jpg',0,180,200,180,1600,u); im=gfx3.seatmark(im,520+0*u,820,ease((v-6.6)/0.5)*0.9,260)
    im=gfx3.namecard(im,'CAPTAIN','CHRISTIAN MARTY',['54 · MORE THAN 13,000 FLIGHT HOURS'],ease((v-6.8)/0.4),x=980,y=660)
    return credit(im,CR['ck-boaa'])
def c_marty2(v,u):
    im=pan(I3+'ck-102.jpg',0,150,200,150,1700,u)
    im=gfx3.namecard(im,'CAPTAIN','CHRISTIAN MARTY',['54 · MORE THAN 13,000 FLIGHT HOURS','CONCORDE CAPTAIN FOR LESS THAN A YEAR'],1.0,x=980,y=660)
    return credit(im,CR['ck-102'])
# windsurf map (Natural Earth)
import shapefile
_land=None
def land():
    global _land
    if _land is None:
        sf=shapefile.Reader('/tmp/af/ne/ne_50m_land'); _land=[]
        for s in sf.shapes():
            pts=s.points; parts=list(s.parts)+[len(pts)]
            for i in range(len(parts)-1): _land.append(pts[parts[i]:parts[i+1]])
    return _land
def my(lat): return math.degrees(math.log(math.tan(math.pi/4+math.radians(lat)/2)))
def c_windsurf(v,u):
    SS=2; im=Image.new('RGB',(W*SS,H*SS),BG); d=ImageDraw.Draw(im)
    cx,cy,w=-35.0,my(9.0),72-5*u; s=W*SS/w
    P=lambda lo,la:((lo-cx)*s+W*SS/2,-(my(la)-cy)*s+H*SS/2)
    for r in land():
        if max(p[0] for p in r)<cx-60 or min(p[0] for p in r)>cx+60: continue
        d.polygon([P(*p) for p in r],fill=(40,41,45),outline=(78,80,86))
    A=(-17.45,14.69); B=(-52.33,4.94)   # Dakar -> Cayenne region
    t=ease((v-17.5)/7.0); n=60
    pts=[P(A[0]+(B[0]-A[0])*k/n*t, A[1]+(B[1]-A[1])*k/n*t + 2.5*math.sin(math.pi*k/n*t)) for k in range(n+1)]
    if t>0: d.line(pts,fill=Y,width=7*SS,joint='curve')
    for (lo,la),name in ((A,'SENEGAL'),(B,'FRENCH GUIANA')):
        x,y=P(lo,la); d.ellipse([x-12*SS,y-12*SS,x+12*SS,y+12*SS],fill=WH)
        d.text((x,y+30*SS),name,font=F(50*SS),fill=WH,anchor='ma')
    im=im.resize((W,H),Image.LANCZOS)
    im=chip(im,'1982 · ACROSS THE ATLANTIC ON A WINDSURFER',ease((v-17.0)/0.4))
    im=chip(im,'MORE THAN 4,000 KM · OVER FIVE WEEKS',ease((v-25.2)/0.4),xy=(80,170),size=42)
    ImageDraw.Draw(im).text((W-60,H-46),'MAP: NATURAL EARTH · ROUTE SIMPLIFIED',font=F(22,700),fill=(150,150,150),anchor='rs')
    return im
def c_marcot(v,u):
    im=pan(I3+'ck-boaa.jpg',200,180,0,180,1600,u); im=gfx3.seatmark(im,1420,820,ease((v-28.6)/0.5)*0.9,260)
    im=gfx3.namecard(im,'FIRST OFFICER','JEAN MARCOT',['50 · MORE THAN 10,000 FLIGHT HOURS','NEARLY 2,700 ON CONCORDE'],ease((v-28.9)/0.4),x=80,y=640)
    return credit(im,CR['ck-boaa'])
def c_jard(v,u):
    im=pan(I3+'fe-bbdg.jpg',0,300,0,700,1920,u)
    im=gfx3.namecard(im,'FLIGHT ENGINEER','GILLES JARDINAUD',['58 · MORE THAN 12,000 FLIGHT HOURS'],ease((v-37.3)/0.4),x=80,y=720)
    return credit(im,CR['fe-bbdg'])
def c_radio(v,u):
    im=pan(I3+'ck-fbtsd.jpg',0,120,0,560,1280,u)
    im=radio(im,'CREW TO GROUND CONTROL · 15:58','"…WE NEED THE WHOLE LENGTH OF 26 RIGHT."',ease((v-43.8)/0.3))
    return credit(im,CR['ck-fbtsd'])
import map3
def c_runway(v,u):
    # IGN 2000 photo, runway 26R highlighted with length
    c=map3.ll2px(2.57,49.0); vw=1500-150*u; vh=vw*9/16; box=(c[0]-vw/2,c[1]-vh/2,c[0]+vw/2,c[1]+vh/2)
    im=map3.ORTHO.transform((W,H),Image.EXTENT,box,Image.BICUBIC); im=ImageEnhance.Color(im).enhance(0.6); im=ImageEnhance.Brightness(im).enhance(0.7)
    s=W/vw; S=lambda p:((p[0]-box[0])*s,(p[1]-box[1])*s); d=ImageDraw.Draw(im)
    a=S(map3.w2px(0,0)); b=S(map3.w2px(map3.U[0]*4215,map3.U[1]*4215)); t=ease((v-49.6)/1.2)
    if t>0: d.line([a,(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)],fill=Y,width=9)
    if t>=1:
        mx,my_=(a[0]+b[0])/2,(a[1]+b[1])/2
        d.text((mx,my_+40),'RUNWAY 26R · 4,215 M',font=F(58),fill=Y,anchor='mt',stroke_width=6,stroke_fill=(0,0,0))
    d.text((W-60,H-46),'AERIAL IMAGE 2000: SOURCE IGN',font=F(22,700),fill=(190,190,190),anchor='rs',stroke_width=2,stroke_fill=(0,0,0))
    return im
def c_fbtsc90(v,u):
    im=pan(I2+'fbtsc-1990.jpg',0,80,140,70,1800,u); im=chip(im,'F-BTSC',ease((v-55.8)/0.3)); return credit(im,CR['fbtsc-1990'])
def c_cvr(v,u):
    im=pan(I3+'ck-102.jpg',200,150,0,150,1700,u); im=chip(im,'16:12 · COCKPIT VOICE RECORDER STARTS',ease((v-62.6)/0.3)); return credit(im,CR['ck-102'])
def c_cvr2(v,u):
    im=pan(I3+'ck-fbtsd.jpg',0,560,0,300,1280,u); return credit(im,CR['ck-fbtsd'])
def c_fuel(v,u):
    im=pan(I3+'fe-1984.jpg',0,80,220,80,1700,u); im=chip(im,'FUEL ON BOARD: ABOUT 95 TONNES',ease((v-72.8)/0.3))
    im=chip(im,'MORE THAN HALF OF THE AIRCRAFT\'S WEIGHT',ease((v-74.8)/0.3),xy=(80,170),size=42); return credit(im,CR['fe-1984'])
def c_reg1(v,u):
    im=pan(I2+'fbtsc-1990.jpg',140,70,0,80,1800,u); im=chip(im,'F-BTSC · FIRST FLIGHT 31 JANUARY 1975',ease((v-81.4)/0.3)); return credit(im,CR['fbtsc-1990'])
def c_reg2(v,u):
    im=pan(I2+'fbtsc-2000.jpg',30,80,110,80,800,u); im=chip(im,'ALMOST 12,000 FLIGHT HOURS',ease((v-85.0)/0.3))
    im=chip(im,'MAINTENANCE CHECK: 4 DAYS EARLIER',ease((v-88.4)/0.3),xy=(80,170),size=42); return credit(im,CR['fbtsc-2000'])
def c_v1vr(v,u):
    t=v-93.0; im=gfx3.v1vr(t)
    d=ImageDraw.Draw(im)
    # explanation phase: stop zone / go zone
    a=ease((v-100.5)/0.4); b=ease((v-104.7)/0.4)
    x0,x1,y=160,1760,560; fx=x0+0.45*(x1-x0)
    if a>0: d.text(((x0+fx)/2,y+130),'CAN STILL STOP',font=F(56),fill=tuple(int(BG[i]*(1-a)+(120,220,140)[i]*a) for i in range(3)),anchor='mt')
    if b>0: d.text(((fx+x1)/2,y+130),'MUST TAKE OFF',font=F(56),fill=tuple(int(BG[i]*(1-b)+(240,90,70)[i]*b) for i in range(3)),anchor='mt')
    return im
def c_load(v,u): return gfx3.loadsheet(v-126.5+0.0) if v<139.3 else loadsheet_heavy(v)
def loadsheet_heavy(v):
    im=gfx3.loadsheet(20); d=ImageDraw.Draw(im); a=ease((v-139.4)/0.4)
    if a>0:
        d.text((960,990),'REAL WEIGHT: HIGHER THAN ON PAPER',font=F(54),fill=tuple(int(BG[i]*(1-a)+(240,90,70)[i]*a) for i in range(3)),anchor='mt')
    return im
def c_map(v,u):
    return map3.frame(clock3.tod(v),u,clock=False)
CLIPS=[('3.1a-cockpit-tuer',0.0,6.0,c_enter),('3.1b-marty',6.0,11.6,c_marty),('3.1c-marty2',11.6,16.6,c_marty2),
 ('3.1d-windsurf',16.6,28.6,c_windsurf),('3.1e-marcot',28.6,37.0,c_marcot),('3.1f-jardinaud',37.0,43.5,c_jard),
 ('3.1g-funk',43.5,49.2,c_radio),('3.1h-bahn26r',49.2,55.4,c_runway),('3.1i-fbtsc',55.4,61.2,c_fbtsc90),
 ('3.2a-cvr',61.2,66.0,c_cvr),('3.2b-cockpit',66.0,69.8,c_cvr2),('3.2c-kraftstoff',69.8,77.6,c_fuel),
 ('3.2d-fbtsc-1975',77.6,84.4,c_reg1),('3.2e-fbtsc-2000',84.4,92.8,c_reg2),('3.2f-v1vr',92.8,109.0,c_v1vr),
 ('3.3a-ladeblatt',126.3,143.0,c_load),('3.9-karte',283.0,383.0,c_map)]
if __name__=='__main__':
    mode=sys.argv[1]
    sel=sys.argv[2].split(',') if len(sys.argv)>2 else None
    for name,a,b,fn in CLIPS:
        if sel and not any(name.startswith(s) for s in sel): continue
        if mode=='frames':
            for v in (a+0.2,(a+b)/2,b-0.2):
                im=fn(v,(v-a)/(b-a)); im=gfx3.clock(im,clock3.tod(v)); im.save(f'/tmp/af/t3/f_{name}_{v:06.1f}.jpg',quality=85)
        else:
            out=f'/tmp/af/out3/{name}.mp4'
            ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out],stdin=subprocess.PIPE)
            n=round((b-a)*FPS)
            for k in range(n):
                v=a+k/FPS; ff.stdin.write(fn(v,k/n).tobytes())
            ff.stdin.close(); ff.wait(); print('done',name,flush=True)
