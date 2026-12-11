import json, math, numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS=None
O="/home/user/aviationfacts-media/3d/cdg2000/ortho/"; D="/home/user/cdg/data/"
J=json.load(open(O+"cdg2000_z17.json")); P=J["pixel_size_m_3857"]; K=math.cos(math.radians(48.996))
Jt=json.load(open(O+"cdg_today_z16.json")) if __import__("os").path.exists(O+"cdg_today_z16.json") else None
a=Image.open(O+"cdg2000_z17.jpg").convert("L"); W,H=a.size
t=Image.open(O+"cdg_today_z16.jpg").convert("L")
print("today size", t.size, "2000 size", a.size)
a16=np.asarray(a.resize((W//2,H//2), Image.BILINEAR),np.float32)
T=np.asarray(t,np.float32)[:H//2,:W//2]
sx=sy=0.5   # z16 tiles share the z17 origin (one extra z17 row at the bottom)
d=json.load(open(D+"city_raw.json"))
def topx(x,y): return (x/(P*K)+16032, -y/(P*K)+2485)
nn=0
for b in d["buildings"]:
    pp=[topx(*p) for p in b["pts"]]
    q=[(x*sx,y*sy) for x,y in pp]
    xs=[v[0] for v in q]; ys=[v[1] for v in q]
    x0,x1,y0,y1=int(min(xs))-2,int(max(xs))+3,int(min(ys))-2,int(max(ys))+3
    x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,T.shape[1]),min(y1,T.shape[0])
    corr=None
    if b["area"]>=250 and x1-x0>3 and y1-y0>3:
        A=a16[y0:y1,x0:x1]; Bt=T[y0:y1,x0:x1]
        m=Image.new("L",(x1-x0,y1-y0),0); ImageDraw.Draw(m).polygon([(u-x0,v-y0) for u,v in q],fill=1)
        mk=np.asarray(m,bool)
        # dilate mask by 2px so building edges count
        from PIL import ImageFilter
        mk=np.asarray(m.filter(ImageFilter.MaxFilter(5)),bool)
        if mk.sum()>8:
            u=A[mk]-A[mk].mean(); v=Bt[mk]-Bt[mk].mean()
            corr=float((u*v).sum()/(np.sqrt((u*u).sum()*(v*v).sum())+1e-6))
    b["corr"]=None if corr is None else round(corr,3)
    if corr is not None: keep = corr>0.35 or (corr>0.2 and b["veg"]<0.0)
    else: keep = b["veg"]<0.09 and b["sat"]<0.33
    # underground / huge flat structures: footprint > 40,000 m2 and low height -> skip
    if b["area"]>40000 and b["h"]<12: keep=False; b["why"]="huge-low"
    b["keep"]=bool(keep); nn+=keep
json.dump(d,open(D+"city.json","w")); print("kept",nn,"of",len(d["buildings"]))
