# AF4590 Teil 2 v2: fast real-photo shots (constant-scale pans, no zoom) + passenger graphic, timed to George VO (part-relative).
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS=1920,1080,30
FD='/mnt/project-files/posts/src/fonts/'
F=lambda s,w=800: ImageFont.truetype(FD+f'BarlowCondensed-{w}.ttf',s)
Y=(255,204,0); WH=(245,245,245); BG=(14,15,17); GR=(160,160,160)
IMG='/tmp/af/img/'
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
_c={}
def img(n):
    if n not in _c: _c[n]=Image.open(IMG+n).convert('RGB')
    return _c[n]
_v=None
def vign(im):
    global _v
    if _v is None:
        v=Image.new('L',(W,H),0); d=ImageDraw.Draw(v); d.ellipse([-300,-250,W+300,H+250],fill=255); _v=v.filter(ImageFilter.GaussianBlur(220)).point(lambda p: 110+p*145//255)
    return Image.composite(im,Image.new('RGB',(W,H),(0,0,0)),_v)
def pan(name,x0,y0,x1,y1,cw,t,dur):
    # constant-scale pan; crop width cw (16:9), top-left moves (x0,y0)->(x1,y1); near-linear motion
    u=t/dur; u=0.5*ease(u)+0.5*u
    x=x0+(x1-x0)*u; y=y0+(y1-y0)*u; ch=cw*9/16
    return vign(img(name).transform((W,H),Image.EXTENT,(x,y,x+cw,y+ch),Image.BICUBIC))
def credit(d,txt): d.text((60,H-46),txt,font=F(24,700),fill=(190,190,190),stroke_width=2,stroke_fill=(0,0,0),anchor='ls')
def chip(d,xy,txt,a,size=52,fill=Y,fg=BG):
    if a<=0: return
    f=F(size); b=d.textbbox(xy,txt,font=f,anchor='lt'); pad=16
    bgc=tuple(int(fill[i]*a) for i in range(3)); d.rounded_rectangle([b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad],8,fill=bgc)
    d.text(xy,txt,font=f,fill=tuple(int(fg[i]*a+bgc[i]*(1-a)) for i in range(3)),anchor='lt')
def panel(im,lines,a,y=150):
    if a<=0: return im
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    hgt=40+sum(l[1]+18 for l in lines)
    d.rectangle([0,y-20,W,y+hgt],fill=(0,0,0,int(150*a))); d.rectangle([80,y+6,88,y+hgt-34],fill=(255,204,0,int(255*a)))
    yy=y+6
    for txt,size,col in lines: d.text((112,yy),txt,font=F(size),fill=col+(int(255*a),)); yy+=size+18
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
CR={'cabin-seattle.jpg':'Concorde cabin (G-BOAG, Museum of Flight) · Photo: dschwen / Wikimedia Commons · CC BY-SA 3.0',
 'cabin-machmeter.jpg':'Concorde cabin display (G-BBDG, Brooklands Museum) · Photo: Jules Verne Times Two / Wikimedia Commons · CC BY-SA 4.0',
 'fbtsc-2000.jpg':'F-BTSC at Paris-CDG, June 2000 · Photo: Passet Laurent / Wikimedia Commons · CC BY-SA 4.0',
 'fbtsc-1990.jpg':'F-BTSC at Paris-CDG, 1990 · Photo: Frank Jäger / Wikimedia Commons · CC BY-SA 4.0',
 'ship-2010.jpg':'MS Deutschland, 2010 · Photo: Boatbuilder / Wikimedia Commons · CC BY-SA 3.0',
 'mg-muenster.jpg':'Mönchengladbach Minster · Photo: CaS2000 / Wikimedia Commons · CC BY-SA 3.0',
 'mg-sued.jpg':'Mönchengladbach Minster · Photo: CaS2000 / Wikimedia Commons · CC BY-SA 4.0',
 'cabin-bbdg.jpg':'Concorde cabin (G-BBDG, Brooklands Museum) · Photo: Kurkoe / Wikimedia Commons · CC BY-SA 3.0',
 'cabin-fbtsd.jpg':'Air France Concorde cabin (F-BTSD, Le Bourget) · Photo: Alan Wilson / Wikimedia Commons · CC BY-SA 2.0'}
def photo(name,x0,y0,x1,y1,cw):
    def f(t,dur,T): 
        im=pan(name,x0,y0,x1,y1,cw,t,dur); return im
    f.name=name; return f
def pax(t,dur,T):
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    for gx in range(0,W,60): d.line([(gx,0),(gx,H)],fill=(21,22,25))
    for gy in range(0,H,60): d.line([(0,gy),(W,gy)],fill=(21,22,25))
    a0=ease(t/0.4); d.text((W//2,120),'100 PASSENGERS',font=F(110),fill=tuple(int(WH[i]*a0+BG[i]*(1-a0)) for i in range(3)),anchor='mt')
    groups=[('GERMANY',96,WH,1.6),('DENMARK',2,(150,190,230),4.1),('AUSTRIA',1,(230,150,150),5.1),('USA',1,(170,220,170),5.9)]
    cols=20; sz=46; gap=14; gw=cols*(sz+gap)-gap; x0=(W-gw)//2; y0=330; k=0
    for name,n,col,ts in groups:
        for j in range(n):
            tt=ts+(j/n)*1.2 if n>5 else ts; a=ease((t-tt)/0.2)
            r,c=divmod(k,cols); x=x0+c*(sz+gap); y=y0+r*(sz+gap); base=(34,35,39)
            d.rounded_rectangle([x,y,x+sz,y+sz],9,fill=tuple(int(base[i]*(1-a)+col[i]*a) for i in range(3))); k+=1
    lx=x0; ly=y0+5*(sz+gap)+50
    for name,n,col,ts in groups:
        a=ease((t-ts)/0.3)
        if a<=0: continue
        fc=tuple(int(col[i]*a+BG[i]*(1-a)) for i in range(3)); d.rounded_rectangle([lx,ly+8,lx+30,ly+38],6,fill=fc)
        s=f'{n} {name}'; d.text((lx+44,ly),s,font=F(48,700),fill=fc); lx+=44+d.textlength(s,font=F(48,700))+70
    a=ease((t-7.8)/0.3)
    if a>0: d.text((W//2,ly+110),'INCLUDING THREE CHILDREN',font=F(52,700),fill=tuple(int(GR[i]*a+BG[i]*(1-a)) for i in range(3)),anchor='mt')
    d.text((W-60,H-46),'SOURCES: BEA FINAL REPORT · THE IRISH TIMES, 26 JULY 2000',font=F(22,700),fill=(120,120,120),anchor='rs')
    return im
pax.name=None
# (start,end, renderer, overlay-fn(d/im,T))  T = part time
SH=[(0.0,5.9,photo('cabin-seattle.jpg',0,120,200,120,1600)),
    (5.9,11.3,photo('fbtsc-2000.jpg',30,80,110,80,800)),
    (11.3,16.9,photo('ship-2010.jpg',80,420,280,420,1550)),
    (16.9,26.0,pax),
    (26.0,29.0,'mapA'),
    (29.0,33.4,photo('mg-muenster.jpg',80,90,260,90,1590)),
    (33.4,38.4,photo('mg-sued.jpg',260,60,80,60,1560)),
    (38.4,53.4,'mapB'),
    (53.4,61.4,photo('cabin-bbdg.jpg',40,100,240,100,1560))]
def overlays(im,T,name):
    d=ImageDraw.Draw(im)
    if 5.9<=T<11.3: chip(d,(80,80),'FLIGHT 4590 · CHARTER',ease((T-6.3)/0.3))
    if 11.3<=T<16.9: chip(d,(80,80),'BOOKED BY PETER DEILMANN CRUISES',ease((T-11.6)/0.3))
    if 29.0<=T<33.4:
        chip(d,(80,80),'MÖNCHENGLADBACH',ease((T-29.2)/0.3))
        im=panel(im,[('13 WON THEIR SEATS IN A DRAW',64,WH)],ease((T-30.6)/0.3),y=190)
    if 33.4<=T<38.4:
        im=panel(im,[('THE 20 WHO LOST FLEW TO NEW YORK',64,WH),('ON ORDINARY AIRLINERS',46,(200,200,200))],ease((T-33.7)/0.3),y=150)
    if 53.4<=T<61.4:
        im=panel(im,[('SIX FLIGHT ATTENDANTS',64,WH),('CABIN CHIEF: VIRGINIE LE GOUADEC',46,(200,200,200))],ease((T-54.3)/0.3),y=150)
    d=ImageDraw.Draw(im)
    if name: credit(d,CR[name])
    return im
mode=sys.argv[1]
if mode=='frames':
    for T in [float(x) for x in sys.argv[2].split(',')]:
        for s,e,r in SH:
            if s<=T<e and not isinstance(r,str):
                overlays(r(T-s,e-s,T),T,r.name).save(f'/tmp/af/prev/v2_{T:05.2f}.jpg',quality=85)
    sys.exit()
# render each non-map shot to its own file
for i,(s,e,r) in enumerate(SH):
    if isinstance(r,str): continue
    n=round((e-s)*FPS)
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',f'/tmp/af/out/v2_{i:02d}.mp4'],stdin=subprocess.PIPE)
    for k in range(n):
        T=s+k/FPS; ff.stdin.write(overlays(r(k/FPS,e-s,T),T,r.name).tobytes())
    ff.stdin.close(); ff.wait()
