import soundfile as sf,numpy as np,json,scipy.signal as ss,re
sr=24000
M=json.load(open('/tmp/aw/ton/s3s9/master-timing.json'))
LEN={'S3':38.09,'S4':53.14,'S5':59.85,'S6':48.82,'S7':35.68,'S8':38.85,'S9':119.4+18.0}
FR={k:round(v*30)/30 for k,v in LEN.items()}   # frame-rounded actual video lengths
# S9 video is s9 (3407 fr) + s9_end (540 fr)
FR['S9']=3582/30+540/30
st={};t=0
for k in ['S3','S4','S5','S6','S7','S8','S9']: st[k]=t;t+=FR[k]
TOT=t;N=int(TOT*sr)+1;tt=np.arange(N)/sr;rng=np.random.default_rng(7)
vo=np.zeros(N);ON=[]
for l in M['lines']:
  x,_=sf.read(f"/tmp/aw/ton/s3s9/{l['id']}.wav");o=st[l['scene']]+l['local'];s0=int(o*sr);vo[s0:s0+len(x)]+=x;ON.append((o,len(x)/sr,l))
def seg(a,b,fa=.5,fb=.5): return np.clip((tt-a)/fa,0,1)*np.clip((b-tt)/fb,0,1)
b2,a2=ss.butter(2,[180/(sr/2),2200/(sr/2)],'band');wind=ss.lfilter(b2,a2,rng.standard_normal(N))
gust=1+.35*np.sin(tt*2.1)+.2*np.sin(tt*5.3)+.15*np.sin(tt*.7)
S3,S4,S5,S6,S7,S8,S9=[st[k] for k in ['S3','S4','S5','S6','S7','S8','S9']]
# wind level by section
wl=(seg(S3+8.0,S3+26.4,.08,.6)*.7 + seg(S3+26.4,S4+2,.6,1.5)*.25 + seg(S4+1,S5,1,1)*.12 + seg(S5,S6+14.6,1.5,1)*.45
    + seg(S6+14.6,S6+31.6,1,1)*.30 + seg(S6+31.6,S6+44,1,2)*.22)
# crack creak + bang
crk=np.zeros(N);i0=int((S3+1.0)*sr);L=int(6.5*sr);n=rng.standard_normal(L);bc,ac=ss.butter(2,[1500/(sr/2),5000/(sr/2)],'band')
crk[i0:i0+L]=ss.lfilter(bc,ac,n)*(rng.random(L)<.02)*np.linspace(.3,1,L)*3
bang=np.zeros(N)
def hit(at,dur,dec,lp,amp):
  i=int(at*sr);L=int(dur*sr);x=rng.standard_normal(L)*np.exp(-np.arange(L)/sr*dec);b,a=ss.butter(2,lp/(sr/2));bang[i:i+L]+=ss.lfilter(b,a,x)*amp
hit(S3+8.0,1.5,4,900,1.6);hit(S3+8.62,2.0,3,600,1.4);hit(S3+20.55,.8,7,1200,1.0)   # roof, rip, cockpit door
hit(S6+24.3,.6,9,700,.8);hit(S6+26.8,.4,10,700,.5)                                   # main wheels, nose wheel (3D shot)
# engine wind-down at S5_07 onset
e7=[o for o,d,l in ON if l['id']=='S5_07'][0];ed=np.clip((tt-e7)/3,0,1);eng=np.sin(2*np.pi*np.cumsum(220-150*ed)/sr)*(tt>e7-.2)*np.clip((e7+3.5-tt)/1,0,1)*.0
# music pad: Dm Bb F C, 8 s per chord
CH=[[73.42,146.8,174.6,220.0],[58.27,116.5,146.8,174.6],[87.31,130.8,174.6,220.0],[65.41,130.8,164.8,196.0]]
pad=np.zeros(N)
for ci in range(int(TOT/8)+2):
  a=ci*8;w=seg(a-1,a+9,1.5,1.5)
  if w.max()==0: continue
  m=(tt>a-1.5)&(tt<a+9.5)
  for j,f in enumerate(CH[ci%4]): pad[m]+=(np.sin(2*np.pi*f*tt[m])+.5*np.sin(2*np.pi*f*1.003*tt[m]))*w[m]*(.5 if j==0 else .25)
bp,ap=ss.butter(2,900/(sr/2));pad=ss.lfilter(bp,ap,pad)
pl=(seg(S3+28,S4+60,2,2)*.6+seg(S4+50,S6+31,2,2)*.8+seg(S6+31.6,S7+40,3,3)*.5+seg(S8,S9+120,2,2)*.8+seg(S9+119,TOT,1,4)*1.0)
pl=np.minimum(pl,1.0)
vo_env=ss.lfilter([1],[1,-.9995],np.abs(vo));vo_env/=vo_env.max()+1e-9;duck=1-.72*np.clip(vo_env*4,0,1)
mix=vo+(wind*wl*gust*.07+crk*.035+bang*.8)*duck+pad*pl*.035*duck
mix/=max(1,np.abs(mix).max()/0.95);sf.write('mix-s3s9.wav',mix.astype(np.float32),sr)
# combine with S1S2 mix
a,_=sf.read('/tmp/aw/ton/mix.wav');full=np.concatenate([a,mix]);sf.write('mix-full.wav',full.astype(np.float32),sr)
print('S3S9',TOT,'full',len(full)/sr)
# subtitles
R=[('Shorn-sty-mer','Schornstheimer'),('one fifty-eight','1:58'),('a hundred and seventy knots','170 knots'),('eighty-nine thousand, six hundred and eighty','89,680'),
('a hundred and fifty thousand','150,000'),('F-A-A','FAA'),('seven-three-seven','737'),('two-four-three','243'),('nineteen sixty-nine','1969'),('Liliuokalani','Liliʻuokalani'),
('Sixty-five','65'),('fifty-eight years old','58 years old'),('thirty-seven years','37 years'),('eighteen feet','18 feet'),('thirty-three thousand feet','33,000 feet')]
def ts(x):h=int(x//3600);m=int(x%3600//60);s=x%60;return f"{h}:{m:02d}:{s:05.2f}"
hdr,ev=open('/tmp/aw/ton/subs.ass').read().split('[Events]')
lines=ev.strip().split('\n');ev1=lines[2:]
out=lines[:2]+ev1
for o,D,l in ON:
  txt=l['text']
  for p,q in R: txt=txt.replace(p,q)
  o+=76.0;D*=.97;w=txt.split();ch=[w[k:k+4] for k in range(0,len(w),4)];tot=sum(len(' '.join(c)) for c in ch);c0=o
  for c in ch:
    s=' '.join(c);dd=D*len(s)/tot;out.append(f"Dialogue: 0,{ts(c0)},{ts(c0+dd)},S,,0,0,0,,{s.upper()}");c0+=dd
open('subs-full.ass','w').write(hdr+'[Events]\n'+'\n'.join(out)+'\n');print(len(out),'sub lines')
json.dump({'starts_after_s1s2':st,'frames_len':FR},open('scene-starts.json','w'))
