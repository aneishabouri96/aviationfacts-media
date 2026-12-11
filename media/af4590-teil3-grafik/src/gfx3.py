# AF4590 Teil 3 motion graphics: countdown clock overlay, crew name cards, V1/VR graphic, load sheet card.
import sys, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS=1920,1080,30
FD='/mnt/project-files/posts/src/fonts/'; BF='/mnt/project-files/brand/fonts/'
F=lambda s,w=800: ImageFont.truetype(FD+f'BarlowCondensed-{w}.ttf',s)
M=lambda s,w=700: ImageFont.truetype(BF+f'JetBrainsMono-{w}.woff',s)
Y=(255,204,0); WH=(245,245,245); BG=(14,15,17); GR=(160,160,160); RED=(230,60,50)
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
ZERO=16*3600+44*60+31.6  # 16:44:31.6 local (end of CVR, BEA)
def hms(s): s=int(s); return f"{s//3600:02d}:{s%3600//60:02d}:{s%60:02d}"
def clock(im,tod,a=1.0):
    """tod = seconds since midnight (local, can be fractional). Top-right clock block."""
    if a<=0: return im
    return Image.alpha_composite(im.convert('RGBA'),clock_layer(tod,a)).convert('RGB')
def clock_layer(tod,a=1.0):
    rem=ZERO-tod
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    x1=W-70; y0=60
    big=M(66); small=F(26,700)
    t=hms(tod)
    if rem>134: r=f"T–{int(rem//60)}:{int(rem%60):02d}"
    elif rem>0: r=f"T–{math.ceil(rem)} S"
    else: r="T–0"
    tw=d.textlength(t,font=big); rw=d.textlength(r,font=M(40))
    bw=max(tw,rw)+60; x0=x1-bw
    d.rectangle([x0,y0,x1,y0+170],fill=(10,10,12,int(170*a)))
    d.rectangle([x0,y0,x0+7,y0+170],fill=Y+(int(255*a),))
    d.text((x0+30,y0+14),'25 JULY 2000 · PARIS LOCAL TIME',font=small,fill=GR+(int(255*a),))
    d.text((x0+30,y0+44),t,font=big,fill=WH+(int(255*a),))
    col=Y if rem>60 else RED
    d.text((x0+30,y0+118),r,font=M(40),fill=col+(int(255*a),))
    return ov
def namecard(im,role,name,lines,a=1.0,x=80,y=700):
    if a<=0: return im
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    dx=int(-40*(1-a))
    w=max(d.textlength(name,font=F(84)),*[d.textlength(l,font=F(40,700)) for l in lines])+80
    h=60+84+20+len(lines)*52+20
    d.rectangle([x+dx,y,x+dx+w,y+h],fill=(10,10,12,int(185*a)))
    d.rectangle([x+dx,y,x+dx+8,y+h],fill=Y+(int(255*a),))
    f=F(34); bb=d.textbbox((x+dx+40,y+26),role,font=f); d.rounded_rectangle([bb[0]-10,bb[1]-6,bb[2]+10,bb[3]+6],6,fill=Y+(int(255*a),)); d.text((x+dx+40,y+26),role,font=f,fill=BG+(int(255*a),))
    d.text((x+dx+40,y+76),name,font=F(84),fill=WH+(int(255*a),))
    yy=y+76+84+24
    for l in lines: d.text((x+dx+40,yy),l,font=F(40,700),fill=(205,205,205,int(255*a))); yy+=52
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
def seatmark(im,cx,cy,a=1.0,r=120):
    """darken everything except an ellipse around the seat"""
    if a<=0: return im
    m=Image.new('L',(W,H),int(150*a)); d=ImageDraw.Draw(m); d.ellipse([cx-r,cy-r*1.25,cx+r,cy+r*1.25],fill=0); m=m.filter(ImageFilter.GaussianBlur(40))
    return Image.composite(Image.new('RGB',(W,H),(0,0,0)),im,m)
def bgrid():
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    for gx in range(0,W,60): d.line([(gx,0),(gx,H)],fill=(21,22,25))
    for gy in range(0,H,60): d.line([(0,gy),(W,gy)],fill=(21,22,25))
    return im
def v1vr(t):
    """runway graphic; t local seconds. Runway 26R 4,215 m; marker accelerates, V1 and VR flags pop."""
    im=bgrid(); d=ImageDraw.Draw(im)
    d.text((W//2,110),'TAKE-OFF SPEEDS · F-BTSC',font=F(80),fill=WH,anchor='mt')
    x0,x1,y=160,1760,560
    d.rounded_rectangle([x0,y-46,x1,y+46],10,fill=(40,41,45))
    for k in range(x0+60,x1-60,90): d.line([(k,y),(k+45,y)],fill=(120,120,120),width=6)
    d.text((x0,y+70),'RUNWAY 26R · 4,215 M',font=F(36,700),fill=GR)
    # flags at fixed illustrative positions (not to scale)
    flags=[('V1',150,'DECISION SPEED','STOP BEFORE · MUST FLY AFTER',0.45,1.2),('VR',198,'ROTATE','NOSE UP, LIFT-OFF',0.72,3.4)]
    u=ease(t/5.0)*0.78
    px=x0+u*(x1-x0)
    for lab,kt,l1,l2,pos,ts in flags:
        fx=x0+pos*(x1-x0); a=ease((t-ts)/0.4)
        if a<=0: continue
        c=tuple(int(BG[i]*(1-a)+Y[i]*a) for i in range(3))
        d.line([(fx,y-46),(fx,y-250)],fill=c,width=6)
        d.text((fx+18,y-250),f'{lab} · {kt} KT',font=F(64),fill=c)
        d.text((fx+18,y-176),l1,font=F(38,700),fill=tuple(int(BG[i]*(1-a)+WH[i]*a) for i in range(3)))
        d.text((fx+18,y-132),l2,font=F(32,700),fill=tuple(int(BG[i]*(1-a)+GR[i]*a) for i in range(3)))
    # aircraft marker (simple arrowhead)
    d.polygon([(px+34,y),(px-24,y-22),(px-12,y),(px-24,y+22)],fill=WH)
    d.text((W-60,H-46),'ILLUSTRATION · NOT TO SCALE · SOURCE: BEA FINAL REPORT (CVR)',font=F(22,700),fill=(120,120,120),anchor='rs')
    return im
def loadsheet(t):
    im=bgrid(); d=ImageDraw.Draw(im)
    a=ease(t/0.4)
    x0,y0,x1,y1=520,150,1400,930
    d.rectangle([x0,y0,x1,y1],fill=(232,230,222)); 
    ink=(30,30,30)
    d.text((x0+50,y0+40),'LOAD SHEET',font=F(70),fill=ink)
    d.text((x0+50,y0+120),'AF 4590 · F-BTSC · PARIS CDG – NEW YORK JFK · 25 JUL 2000',font=F(34,700),fill=(90,90,90))
    d.line([(x0+50,y0+180),(x1-50,y0+180)],fill=(150,150,150),width=3)
    rows=[('PASSENGERS','100'),('CREW','9'),('FUEL ON BOARD','ABOUT 95 T')]
    yy=y0+215
    for k,v in rows:
        d.text((x0+50,yy),k,font=F(44,700),fill=(70,70,70)); d.text((x1-50,yy),v,font=M(44),fill=ink,anchor='ra'); yy+=70
    d.line([(x0+50,yy+10),(x1-50,yy+10)],fill=(150,150,150),width=3)
    hl=ease((t-1.5)/0.4)
    if hl>0: d.rectangle([x0+30,yy+40,x1-30,yy+150],fill=(255,204,0))
    d.text((x0+50,yy+62),'TAKE-OFF WEIGHT',font=F(56),fill=ink)
    d.text((x1-50,yy+52),'185.1 T',font=M(76),fill=ink,anchor='ra')
    d.text((x0+50,yy+175),'MAXIMUM ALLOWED (STRUCTURAL LIMIT): 185.07 T',font=F(38,700),fill=(60,60,60))
    d.text((W-60,H-46),'ILLUSTRATION, NOT THE ORIGINAL DOCUMENT · VALUES: BEA',font=F(22,700),fill=(120,120,120),anchor='rs')
    return im
if __name__=='__main__':
    out='/tmp/af/t3/'
    ck=Image.open('/tmp/af/img3/ck-boaa.jpg').convert('RGB').resize((W,1280)).crop((0,100,W,100+H))
    f=clock(ck.copy(),15*3600+58*60+27); f.save(out+'t_clock_1558.jpg',quality=88)
    f=clock(ck.copy(),16*3600+42*60+50); f.save(out+'t_clock_164250.jpg',quality=88)
    f=seatmark(ck.copy(),560,860,1.0,230); f=namecard(f,'CAPTAIN','CHRISTIAN MARTY',['54 · MORE THAN 13,000 FLIGHT HOURS','CONCORDE CAPTAIN FOR LESS THAN A YEAR'],x=900,y=640); f=clock(f,15*3600+58*60+27); f.save(out+'t_name_marty.jpg',quality=88)
    f=seatmark(ck.copy(),1440,860,1.0,230); f=namecard(f,'FIRST OFFICER','JEAN MARCOT',['50 · MORE THAN 10,000 FLIGHT HOURS','NEARLY 2,700 ON CONCORDE'],x=80,y=640); f=clock(f,15*3600+58*60+27); f.save(out+'t_name_marcot.jpg',quality=88)
    fe=Image.open('/tmp/af/img3/fe-bbdg.jpg').convert('RGB'); fe=fe.crop((0,500,1920,500+1080))
    f=namecard(fe,'FLIGHT ENGINEER','GILLES JARDINAUD',['58 · MORE THAN 12,000 FLIGHT HOURS'],x=80,y=720); f=clock(f,15*3600+58*60+27); f.save(out+'t_name_jardinaud.jpg',quality=88)
    v1vr(4.5).save(out+'t_v1vr.jpg',quality=88)
    loadsheet(3).save(out+'t_loadsheet.jpg',quality=88)
