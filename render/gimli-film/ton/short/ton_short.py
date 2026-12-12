# Gimli Short: own music + wind bed + warning chimes + voice, -14 LUFS
import json,numpy as np,soundfile as sf,scipy.signal as ss,pyloudnorm as pyln
sr=24000;DUR=47.0;N=int(DUR*sr);T={x['id']:x['start'] for x in json.load(open('timing.json'))}
rng=np.random.default_rng(3)
def f(n):return 440*2**((n-69)/12)
def lpf(x,fc,o=2):b,a=ss.butter(o,min(fc,sr/2*.95)/(sr/2));return ss.lfilter(b,a,x)
def hpf(x,fc,o=2):b,a=ss.butter(o,fc/(sr/2),'high');return ss.lfilter(b,a,x)
def env(L,a,r):e=np.ones(L);A=min(int(a*sr),L//2);R=min(int(r*sr),L//2);e[:A]=np.linspace(0,1,A)**1.5;e[L-R:]=np.linspace(1,0,R)**1.5;return e
CH={'Dm':[50,57,62,65],'Bb':[46,58,62,65],'F':[41,57,60,65],'C':[48,55,60,64],'Gm':[43,58,62,67],'A':[45,57,61,64],'Dm/C':[48,57,62,65],'Bbmaj7':[46,57,62,65],'D':[50,57,62,66],'G':[43,59,62,67],'Asus':[45,57,62,64]}
mus=np.zeros(N)
def pad(ch,t0,t1,g=.05,fc=1000):
    s,e=int(t0*sr),min(N,int(t1*sr));L=e-s;t=np.arange(L)/sr;x=np.zeros(L)
    for n in CH[ch]:
        for d in(-.08,0,.07):x+=(2*((t*f(n+d)+rng.random())%1)-1)*(.6 if n>52 else 1)
    mus[s:e]+=g*lpf(x,fc)*env(L,1.2,1.5)/12
def prog(chs,t0,t1,**k):
    d=(t1-t0)/len(chs)
    for i,c in enumerate(chs):pad(c,t0+i*d-(.6 if i else 0),t0+(i+1)*d+.9,**k)
def pulse(t0,t1,bpm=96,g=.06,note=38,grow=0):
    beat=60/bpm/2;t=t0;i=0
    while t<t1:
        L=int(.22*sr);s=int(t*sr);tt=np.arange(L)/sr;k=(t-t0)/(t1-t0)
        x=(np.sin(2*np.pi*f(note)*tt)+.4*np.sign(np.sin(2*np.pi*f(note)*tt)))*np.exp(-tt*14)
        mus[s:s+L]+=g*(1+grow*k)*(1 if i%2==0 else .6)*lpf(x,600);t+=beat;i+=1
def pluck(n,t0,g=.03,dec=2.0):
    L=int(dec*1.6*sr);s=int(t0*sr);tt=np.arange(L)/sr
    x=sum(np.sin(2*np.pi*f(n)*h*tt)*np.exp(-tt*(1.2+h*.9)/dec*2)/h**1.3 for h in range(1,7))*np.minimum(1,tt/.004);e=min(N,s+L);mus[s:e]+=g*x[:e-s]
def arp(chs,t0,t1,step=.62,g=.022,up=12):
    d=(t1-t0)/len(chs);t=t0;i=0
    while t<t1-.4:c=CH[chs[min(len(chs)-1,int((t-t0)//d))]];pluck(c[1:][i%3]+up,t,g);t+=step;i+=1
def hit(t0,g=.3):
    L=int(3.5*sr);s=int(t0*sr);tt=np.arange(L)/sr;x=np.sin(2*np.pi*(40+30*np.exp(-tt*8))*tt)*np.exp(-tt*1.4)+lpf(rng.standard_normal(L),900)*np.exp(-tt*3)*.5
    e=min(N,s+L);mus[s:e]+=g*x[:e-s]
def riser(t0,t1,g=.07):
    s,e=int(t0*sr),int(t1*sr);L=e-s;k=np.linspace(0,1,L);x=rng.standard_normal(L);y=np.zeros(L);seg=sr//10
    for i in range(0,L,seg):y[i:i+seg]=lpf(x[i:i+seg],300+5000*k[i]**2,1)
    mus[s:e]+=g*y*k**2
# score
hit(0.05,.35);prog(['Dm','Dm/C','Bbmaj7','A'],0,T['K3'],g=.05,fc=900);pulse(0.4,T['K3'],g=.05,grow=.5)
prog(['Dm','F','C','Bb'],T['K3'],T['K5']+3.6,g=.045,fc=1100);arp(['Dm','F','C','Bb'],T['K3']+.4,T['K5']+3.6)
prog(['Dm','Bb','Gm','A'],T['K5']+3.6,T['K7'],g=.05,fc=1000)
prog(['Dm','Dm/C','Bbmaj7','A'],T['K7'],T['K8']+3.4,g=.055,fc=1000);pulse(T['K7'],T['K8']+3.3,bpm=100,g=.05,grow=1.0);riser(T['K8'],T['K8']+3.3,.08);hit(T['K8']+3.3,.32)
prog(['F','C','Bb','F'],T['K8']+3.3,T['K9']+1.6,g=.045,fc=1400);arp(['F','C','Bb','F'],T['K8']+3.5,T['K9']+1.6,up=24)
prog(['Dm','A'],T['K9']+2.3,DUR,g=.05,fc=900);hit(T['K9']+2.3,.22)
mus*=env(N,.02,1.2);rv=np.zeros(N)
for d,gg in[(.071,.35),(.113,.3),(.173,.25),(.29,.18),(.41,.12)]:k=int(d*sr);rv[k:]+=gg*mus[:-k]
mus=mus+lpf(rv,3500);mus/=np.abs(mus).max()
# wind + engines (engines fade 0.6-2.4 s as in 3D shot)
t=np.arange(N)/sr;wind=lpf(rng.standard_normal(N),500)*(0.7+0.3*np.sin(2*np.pi*.13*t))
eng=lpf(rng.standard_normal(N),1800)*0+np.sin(2*np.pi*(95-20*np.clip((t-.6)/2,0,1))*t)*.3+lpf(rng.standard_normal(N),2500)*.6
eng*=np.clip(1-(t-.6)/1.8,0,1);bed=wind/np.abs(wind).max()*.18+eng/np.abs(eng).max()*.22
# warning chimes during cockpit shot 3.75-6.3
ch=np.zeros(N)
for t0 in(3.8,4.95):
    L=int(.5*sr);s=int(t0*sr);tt=np.arange(L)/sr;ch[s:s+L]+=(np.sin(2*np.pi*880*tt)+.5*np.sin(2*np.pi*1320*tt))*np.exp(-tt*6)
v,_=sf.read('stimme.wav');voice=np.zeros(N);voice[:min(N,len(v))]=v[:N]
# duck
vd=np.convolve(np.abs(voice),np.ones(sr//10)/(sr//10),'same');duck=1-.45*np.clip(vd/ (vd.max()*.15),0,1)
mix=voice*1.0+mus*.13*duck+bed*.6*duck+ch*.08
m=pyln.Meter(sr);l=m.integrated_loudness(mix);mix=pyln.normalize.loudness(mix,l,-14)

def lim(x,th=.8):
    a=np.abs(x);o=x.copy();m=a>th;o[m]=np.sign(x[m])*(th+(1-th)*np.tanh((a[m]-th)/(1-th)));return o*.97
for _ in range(3):
    mix=lim(mix);l=m.integrated_loudness(mix);mix=pyln.normalize.loudness(mix,l,-14)
mix=lim(mix)
print('LUFS',m.integrated_loudness(mix),'peak',np.abs(mix).max())
sf.write('gimli-short-ton.wav',mix,sr)
