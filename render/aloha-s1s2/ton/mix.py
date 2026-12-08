import soundfile as sf,numpy as np,json,scipy.signal as ss
sr=24000;N=int(76.0*sr);vo=np.zeros(N)
ON=[0.3,4.6]+[x+3.5 for x in [11.2,21.5,29.4,38.6,45.5,51.7,58.1,63.0]]
for i,o in enumerate(ON):
  x,_=sf.read(f'L{i+1:02d}.wav');s0=int(o*sr);vo[s0:s0+len(x)]+=x
TR=4.0;TE=14.5;TOT=76.0;t=np.arange(N)/sr;rng=np.random.default_rng(3)
b,a=ss.butter(2,300/(sr/2));hum=ss.lfilter(b,a,rng.standard_normal(N))*0.5
b2,a2=ss.butter(2,[200/(sr/2),2500/(sr/2)],'band');wind=ss.lfilter(b2,a2,rng.standard_normal(N))
env_h=np.where(t<TR,1,np.exp(-(t-TR)*3))*(t<TE)
gust=1+.35*np.sin(t*2.1)+.2*np.sin(t*5.3)
env_w=np.clip((t-TR)/0.08,0,1)*np.clip((TE+.3-t)/0.6,0,1)*gust
bang=np.zeros(N);i0=int(TR*sr);L=int(1.2*sr);bang[i0:i0+L]=rng.standard_normal(L)*np.exp(-np.arange(L)/sr*5)
b3,a3=ss.butter(2,900/(sr/2));bang=ss.lfilter(b3,a3,bang)
dr=sum(np.sin(2*np.pi*f*t)*w for f,w in [(73.4,.5),(110,.3),(146.8,.2),(174.6,.12)])
dr*=np.clip((t-TE)/2,0,1)*np.clip((TOT-t)/1.5,0,1)*(1+.1*np.sin(t*.5))
vo_env=ss.lfilter([1],[1,-.9995],np.abs(vo));vo_env/=vo_env.max()+1e-9;duck=1-.72*np.clip(vo_env*4,0,1)
mix=vo+(hum*env_h*0.06+wind*env_w*0.075*np.where(t<TR+3.5,1,.55)+bang*.9)*duck+dr*0.025*duck
mix/=max(1,np.abs(mix).max()/0.95);sf.write('mix.wav',mix.astype(np.float32),sr);print('mix',len(mix)/sr)
ON=[0.3,4.6]+[x+3.5 for x in [11.2,21.5,29.4,38.6,45.5,51.7,58.1,63.0]]
DISP=["Can an airplane still fly with half its roof torn off?","24,000 feet above Hawaii, the pilots of a Boeing 737 had to find out.",
"April 28, 1988. Aloha Airlines Flight 243 leaves Hilo for Honolulu. A short island hop, about 40 minutes.",
"Aloha's jets spend their lives on hops like this. Up, across, down. Again and again, many times a day.",
"On board, 90 passengers and 5 crew. First Officer Mimi Tompkins is flying. Captain Robert Schornstheimer sits to her left.",
"The jet is 19 years old. Its name: Queen Liliʻuokalani, after Hawaii's last queen.",
"For this crew, it is a routine day. They have already flown three round trips between the islands.",
"In the jumpseat behind the pilots sits an air traffic controller, just riding along.","In the back row, an astronomer named Eric Becklin is heading home.",
"At 1:46 in the afternoon, about 20 minutes after takeoff, the 737 levels off at 24,000 feet."]
def ts(x):h=int(x//3600);m=int(x%3600//60);s=x%60;return f"{h}:{m:02d}:{s:05.2f}"
ev=[]
for i,(o,txt) in enumerate(zip(ON,DISP)):
  d,_=sf.read(f'L{i+1:02d}.wav');D=len(d)/sr*0.97
  w=txt.split();ch=[w[k:k+4] for k in range(0,len(w),4)];tot=sum(len(' '.join(c)) for c in ch);c0=o
  for c in ch:
    s=' '.join(c);dd=D*len(s)/tot;ev.append(f"Dialogue: 0,{ts(c0)},{ts(c0+dd)},S,,0,0,0,,{s.upper()}");c0+=dd
hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,Barlow Condensed ExtraBold,78,&H0000CCFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,1,0,1,5,2,2,80,80,110,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open('subs.ass','w').write(hdr+"\n".join(ev)+"\n");print(len(ev),'subs')
