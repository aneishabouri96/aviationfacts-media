import json,numpy as np,soundfile as sf
sr=24000;v,_=sf.read('gimli-stimme-v3.wav');N=len(v);T={x['id']:x['start'] for x in json.load(open('timing-v3.json'))}
t=np.arange(N)/sr;rng=np.random.default_rng(3)
def lp(x,a):  # one-pole lowpass
    y=np.empty_like(x);acc=0.
    for i in range(0,len(x),4096):
        seg=x[i:i+4096];out=np.empty_like(seg)
        for j,s in enumerate(seg): acc+=a*(s-acc);out[j]=acc
        y[i:i+4096]=out
    return y
import scipy.signal as ss
def lpf(x,fc):b,a=ss.butter(2,fc/(sr/2));return ss.lfilter(b,a,x)
def bpf(x,f1,f2):b,a=ss.butter(2,[f1/(sr/2),f2/(sr/2)],'band');return ss.lfilter(b,a,x)
noise=rng.standard_normal(N)
wind=bpf(noise,120,900)*(0.6+0.4*np.sin(2*np.pi*t/7.3)**2)   # airflow bed, always there
wind/=np.abs(wind).max()
eng_end=T['S1c']+1.0;engine=lpf(rng.standard_normal(N),180)+0.5*np.sin(2*np.pi*62*t)*0.3
engine/=np.abs(engine).max();eg=np.clip((eng_end+2.5-t)/2.5,0,1)*(t<eng_end+2.5)
# second engine run-down reprise around S4e..S4f (right engine quits)
e2=np.clip(1-(t-T['S4f'])/3,0,1)*((t>T['S4e'])&(t<T['S4f']+3))
drone=0.5*np.sin(2*np.pi*55*t)+0.3*np.sin(2*np.pi*82.4*t)+0.2*np.sin(2*np.pi*110*t+np.sin(2*np.pi*.1*t))
dg=np.ones(N);dg[t>T['B1']]=0.6
bed=0.07*wind+0.06*engine*eg+0.05*engine*e2+0.025*drone*dg
def beep(at,n=3):
    out=np.zeros(N)
    for k in range(n):
        s=int((at+k*0.55)*sr);L=int(.32*sr);tt=np.arange(L)/sr
        if s+L<N: out[s:s+L]+=np.sign(np.sin(2*np.pi*660*tt))*np.minimum(1,np.minimum(tt,.32-tt)/.01)*0.5
    return lpf(out,3000)
bp=beep(T['S1b']+3.2)+beep(T['S1c'])+beep(T['S4b'])+beep(T['S4c']+2.2)
# duck bed under voice
vs=np.convolve(np.abs(v),np.ones(int(.25*sr))/int(.25*sr),'same');duck=1-0.45*np.clip(vs/0.03,0,1)
mus,_=sf.read('musik-v3.wav');mus=np.pad(mus,(0,max(0,N-len(mus))))[:N]
mduck=1-0.6*np.clip(vs/0.03,0,1)
mix=v+bed*duck*0.8+0.06*bp+1.2*mus*mduck
import pyloudnorm as pyln
m=pyln.Meter(sr);L=m.integrated_loudness(mix);mix=pyln.normalize.loudness(mix,L,-14.0)
mix=np.tanh(mix*1.1)/np.tanh(1.1)*0.95 if False else np.where(np.abs(mix)>.7,np.sign(mix)*(.7+.29*np.tanh((np.abs(mix)-.7)/.29)),mix);sf.write('gimli-ton-v3.wav',mix,sr);print('LUFS was',L,'len',N/sr)
