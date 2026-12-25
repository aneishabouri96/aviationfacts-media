# Texturen anpassen: Bf 109 ohne Hakenkreuz; B-17 ohne spaetere Balken am Stern, ohne LG/A/V und Nasenbild, Nummer 124406, Unterseite grau
# python3 tex.py <Ordner Originaltexturen B-17> <Ordner Originaltexturen Bf 109> <Ausgabe>   (Originale: dump.py)
import cv2,sys,numpy as np
from PIL import Image,ImageDraw,ImageFont
B,F,O=sys.argv[1:4];FONT='/mnt/project-files/posts/src/fonts/BarlowCondensed-700.ttf'
OL=np.uint8([64,92,80])   # wird unten gemessen
def fill(a,box):
    x0,y0,x1,y1=box; m=np.zeros(a.shape[:2],np.uint8); m[y0:y1,x0:x1]=1; return m
# --- Jaeger: Leitwerk
a=cv2.imread(F+'/Image_4.png');k=a.shape[0]/512
for x,y in ((142,78),(134,437)):
    x,y=int(x*k),int(y*k);r=int(50*k);M=np.zeros(a.shape[:2],np.uint8);cv2.circle(M,(x,y),r,1,-1)
    sub=a[y-r:y+r,x-r:x+r].reshape(-1,3).astype(int);ol=np.median([p for p in sub if p[1]>p[0]+30 and p[1]>p[2]],0)
    w=cv2.GaussianBlur(M.astype(np.float32),(0,0),2*k)[...,None];a=(a*(1-w)+ol*w).astype(np.uint8)
cv2.imwrite(O+'/f_fin.png',a)
# --- B-17 Rumpf
def under(a):   # blau -> neutral grau
    f=a.astype(np.float32);m=np.clip((f[...,0]-f[...,2]-8)/25,0,1)*(f.max(2)>90)*(f.min(2)<200);g=f.mean(2,keepdims=True)*np.float32([1.03,1,.97]);m=m[...,None];return (f*(1-m)+g*m).astype(np.uint8)
def nobars(a,c,r):   # Balken links/rechts vom Stern mit Umgebung fuellen
    x,y=c
    for s in (-1,1):
        x0,x1=sorted((x+int(s*r*.93),x+int(s*r*2.35)));y0,y1=y-int(r*.62),y+int(r*.62)
        for j in range(y0,y1):   # senkrecht zwischen oberer und unterer Nachbarzeile
            t=(j-y0)/(y1-y0);a[j,x0:x1]=(a[y0-3,x0:x1]*(1-t)+a[y1+3,x0:x1]*t).astype(np.uint8)
    q=a[y-int(r*1.3):y+int(r*1.3),x-int(r*1.3):x+int(r*1.3)]
    return a
b=under(cv2.imread(B+'/Image_13.png'));s=b.shape[1]/1024*1.21*1024/1024   # Kachel im Bogen war 1024 breit, um 1/1.21 verkleinert
def P(x,y): return int((x-1155)*1.212*b.shape[1]/1024),int(y*1.212*b.shape[1]/1024)
for c in ((1574,57),(1584,296)): b=nobars(b,P(*c),int(23*1.212))
ol=np.median(b[int(b.shape[0]*.45):int(b.shape[0]*.55),:200].reshape(-1,3),0)
def wipe(x0,y0,x1,y1):
    p,q=P(x0,y0),P(x1,y1);w=b[q[1]+2:q[1]+4,p[0]:q[0]].mean(0);v=b[p[1]-4:p[1]-2,p[0]:q[0]].mean(0)
    for j in range(p[1],q[1]):
        t=(j-p[1])/(q[1]-p[1]);b[j,p[0]:q[0]]=v*(1-t)+w*t
wipe(1662,44,1724,82);wipe(1666,266,1728,306);wipe(1212,27,1262,54)
cv2.imwrite(O+'/b_body.png',b)
# --- B-17 Fluegel
for i,n in ((15,'b_wingR'),(18,'b_wingL')):
    w=cv2.imread(f'{B}/Image_{i}.png');k=w.shape[0]/512
    for (x0,y0,x1,y1),star in ({15:[((34,44,124,74),(80,58)),((60,318,110,374),None)],18:[((44,334,134,364),(88,349))]}[i]):
        x0,y0,x1,y1=[int(q*k) for q in (x0,y0,x1,y1)];keep=w.copy();M=np.zeros(w.shape[:2],np.uint8)
        w[y0:y1,x0:x1]=np.median(w[y0-int(8*k):y0-int(4*k),x0:x1].reshape(-1,3),0)
        if star: cv2.circle(M,(int(star[0]*k),int(star[1]*k)),int(20.5*k),1,-1);w[M>0]=keep[M>0]
    cv2.imwrite(f'{O}/{n}.png',under(w))
# --- B-17 Seitenflosse mit Nummer
v=cv2.resize(cv2.imread(B+'/Image_17.png'),(1024,1024),interpolation=cv2.INTER_CUBIC);v=v[::-1].copy();ol=np.median(v[60:200,400:900].reshape(-1,3),0)
f=v.astype(int);m=((np.abs(f-ol).max(2)>26)).astype(np.uint8)
box=np.zeros_like(m);box[640:960,700:950]=1;box[270:560,90:320]=1
m=cv2.dilate(m*box,np.ones((9,9)));v[m>0]=ol
im=Image.fromarray(v[...,::-1])
for (x,y),ang in (((822,834),-23),((202,444),22)):
    t=Image.new('RGBA',(400,120),(0,0,0,0));ImageDraw.Draw(t).text((200,60),'124406',font=ImageFont.truetype(FONT,66),fill=(214,190,70,255),anchor='mm');t=t.rotate(ang,expand=True,resample=Image.BICUBIC)
    im.paste(t,(x-t.width//2,y-t.height//2),t)
cv2.imwrite(O+'/b_fin.png',np.array(im)[::-1,:,::-1])
cv2.imwrite(O+'/b_stab.png',under(cv2.imread(B+'/Image_16.png')))
