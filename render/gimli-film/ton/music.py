# Own score for the Gimli video (procedural, D minor), keyed to timing-v3.json
import json,numpy as np,soundfile as sf,scipy.signal as ss
sr=24000;T={x['id']:x['start'] for x in json.load(open('timing-v3.json'))}
N=int(528.0*sr);out=np.zeros(N);rng=np.random.default_rng(7)
def f(n):return 440*2**((n-69)/12)
NOTES={'D':62,'E':64,'F':65,'G':67,'A':69,'Bb':70,'C':72,'B':71,'Cs':73}
CH={'Dm':[50,57,62,65],'Bb':[46,58,62,65],'F':[41,57,60,65],'C':[48,55,60,64],'Gm':[43,58,62,67],'A':[45,57,61,64],'Dm/C':[48,57,62,65],'Bbmaj7':[46,57,62,65],
    'D':[50,57,62,66],'G':[43,59,62,67],'Bm':[47,59,62,66],'Asus':[45,57,62,64],'Am':[45,57,60,64]}
def lpf(x,fc,o=2):b,a=ss.butter(o,min(fc,sr/2*.95)/(sr/2));return ss.lfilter(b,a,x)
def env(L,a,r):e=np.ones(L);A=min(int(a*sr),L//2);R=min(int(r*sr),L//2);e[:A]=np.linspace(0,1,A)**1.5;e[L-R:]=np.linspace(1,0,R)**1.5;return e
def pad(ch,t0,t1,g=.05,fc=1200,bright=0):
    s,e=int(t0*sr),min(N,int(t1*sr));L=e-s;t=np.arange(L)/sr;x=np.zeros(L)
    for n in CH[ch]:
        for d in(-.08,0,.07):
            fr=f(n+d);ph=rng.random()
            x+=(2*((t*fr+ph)%1)-1)*(.6 if n>52 else 1.0)
    x=lpf(x,fc+bright*np.mean(fc),2)*env(L,2.5,2.5)
    out[s:e]+=g*x/len(CH[ch])/3
def prog(chs,t0,t1,**k):
    d=(t1-t0)/len(chs)
    for i,c in enumerate(chs):pad(c,t0+i*d-1.0 if i else t0,t0+(i+1)*d+1.5,**k)
def pulse(t0,t1,bpm=88,g=.06,note=38,grow=0):
    beat=60/bpm/2;t=t0;i=0
    while t<t1:
        L=int(.22*sr);s=int(t*sr);tt=np.arange(L)/sr;k=(t-t0)/(t1-t0)
        x=(np.sin(2*np.pi*f(note)*tt)+.4*np.sign(np.sin(2*np.pi*f(note)*tt)))*np.exp(-tt*14)
        out[s:s+L]+=g*(1+grow*k)*(1 if i%2==0 else .6)*lpf(x,600);t+=beat;i+=1
def pluck(n,t0,g=.05,dec=2.5):
    L=int(dec*1.6*sr);s=int(t0*sr);tt=np.arange(L)/sr;fr=f(n)
    x=sum(np.sin(2*np.pi*fr*h*tt)*np.exp(-tt*(1.2+h*.9)/dec*2)/h**1.3 for h in range(1,7))
    x*=np.minimum(1,tt/.004);e=min(N,s+L);out[s:e]+=g*x[:e-s]
def arp(chs,t0,t1,step=.75,g=.035,up=12):
    d=(t1-t0)/len(chs);t=t0;i=0
    while t<t1-.5:
        c=CH[chs[min(len(chs)-1,int((t-t0)//d))]];n=c[1:][i%3]+up;pluck(n,t,g);t+=step;i+=1
def hit(t0,g=.35):
    L=int(4*sr);s=int(t0*sr);tt=np.arange(L)/sr;x=np.sin(2*np.pi*(40+30*np.exp(-tt*8))*tt)*np.exp(-tt*1.3)
    nz=lpf(rng.standard_normal(L),900)*np.exp(-tt*3)*.5;e=min(N,s+L);out[s:e]+=g*(x+nz)[:e-s]
def riser(t0,t1,g=.08):
    s,e=int(t0*sr),int(t1*sr);L=e-s;k=np.linspace(0,1,L);x=rng.standard_normal(L)
    y=np.zeros(L);seg=sr//10
    for i in range(0,L,seg):y[i:i+seg]=lpf(x[i:i+seg],300+5000*k[i]**2,1)
    out[s:e]+=g*y*k**2
# 1 cold open: tension
prog(['Dm','Dm/C','Bbmaj7','A'],0,T['S1c'],g=.05,fc=900);pulse(1.0,T['S1c'],g=.05,grow=.6);riser(T['S1c']-4,T['S1c'],.05);hit(T['S1c'])
prog(['Dm','Bb','Gm','A'],T['S1c'],T['S2a'],g=.05,fc=800)
# 2 story calm
prog(['Dm','F','C','Bb','Dm','F','C','A'],T['S2a'],T['F1'],g=.04,fc=1100);arp(['Dm','F','C','Bb','Dm','F','C','A'],T['S2a']+2,T['F1']-1,step=.68,g=.022)
# 3 emergency
prog(['Dm','Dm/C','Bbmaj7','A','Dm','Dm/C','Bbmaj7','A','Gm','A'],T['F1'],T['S5a'],g=.05,fc=900);pulse(T['S4a'],T['S5a']-2,bpm=92,g=.045,grow=.5);hit(T['S4e'],.25);hit(T['S4i'],.2)
# 4 glide: open, airy
prog(['Dm','Bb','F','C','Gm','A'],T['S5a'],T['S6a'],g=.045,fc=1400);arp(['Dm','Bb','F','C','Gm','A'],T['S5a']+3,T['S6a']-2,step=1.36,g=.02,up=24)
# 5 landing build
prog(['Dm','Dm/C','Bbmaj7','A','Dm','Dm/C','Bbmaj7','A'],T['S6a'],T['S6i'],g=.055,fc=1000);pulse(T['S6d'],T['S6i'],bpm=96,g=.05,grow=1.0);riser(T['S6h']-5,T['S6i'],.09);hit(T['S6i'],.4)
prog(['Dm','Bb','A'],T['S6i'],T['S6m'],g=.045,fc=900)
# relief
prog(['F','C','Bb','F'],T['S6m'],T['B1'],g=.045,fc=1400);arp(['F','C','Bb','F'],T['S6m']+.5,T['B1']-.5,step=.68,g=.022)
# 6 investigation: low pad + quiet tick
prog(['Dm','Bb','Gm','A']*3,T['B1'],T['A1'],g=.035,fc=700)
t=T['I01'];i=0
while t<T['A1']-1:pluck(74 if i%4==0 else 69,t,.012,dec=.8);t+=60/80;i+=1
hit(T['A1'],.22)
# 7 answer -> airmanship -> warm end
prog(['Dm','Bb','Gm','A','Dm','Bb','Gm','A'],T['A1'],T['S7j'],g=.04,fc=900)
prog(['D','G','Bm','A','D','G','Asus','D'],T['S7j'],528,g=.045,fc=1500);arp(['D','G','Bm','A','D','G','Asus','D'],T['S7j']+1,526,step=.68,g=.024)
out*=env(N,1.0,5.0)
# gentle reverb: few delayed lowpassed copies
rv=np.zeros(N)
for d,gg in[(0.071,.35),(0.113,.3),(0.173,.25),(0.29,.18),(0.41,.12)]:k=int(d*sr);rv[k:]+=gg*out[:-k]
out=out+lpf(rv,3500)
out/=np.abs(out).max();sf.write('musik-v3.wav',out*.5,sr);print('ok')
