"""AFD Short builder v2 (20.12.2026). Usage: python3 build.py config.json
Config: lines[], hook{l1,l2,end}, chips[[t0,t1,text]], end{l1,l2}, shots[[t,file,offset,{x0,x1,y,z0,z1}]], yellow[], map{}, out, speed
Rules: 9:16 cover-crop only (NO letterbox), smooth linear pans/zooms, Kokoro bm_george, word-chunk subs Barlow 700, yellow keywords."""
import json,sys,os,subprocess,re,numpy as np,soundfile as sf
FONTS='/mnt/project-files/posts/src/fonts'
KDIR=os.environ.get('KOKORO_DIR','/tmp/kok')
cfg=json.load(open(sys.argv[1])); W=os.path.dirname(os.path.abspath(sys.argv[1])); work=cfg.get('work','/tmp/s5w/'+cfg['name']); os.makedirs(work,exist_ok=True)
SR=24000
def run(a): subprocess.run(a,check=True)
# ---- voice
from kokoro_onnx import Kokoro
k=Kokoro(f'{KDIR}/kokoro-v1.0.onnx',f'{KDIR}/voices-v1.0.bin')
lead=cfg.get('lead',0.15); gap=cfg.get('gap',0.18); spd=cfg.get('speed',1.08)
audio=[np.zeros(int(lead*SR))]; t=lead; spans=[]
for i,line in enumerate(cfg['lines']):
    say=line
    for a,b in cfg.get('map',{}).items(): say=say.replace(a,b)
    s,sr=k.create(say,voice='bm_george',speed=spd,lang='en-gb')
    s=np.asarray(s,dtype=np.float32)
    # trim silence
    nz=np.where(np.abs(s)>0.01)[0]; s=s[max(0,nz[0]-240):nz[-1]+240] if len(nz) else s
    d=len(s)/SR; spans.append((t,t+d,line)); audio+= [s,np.zeros(int(gap*SR))]; t+=d+gap
total=t+cfg.get('tail',1.2)
voice=np.concatenate(audio); voice=np.pad(voice,(0,int(total*SR)-len(voice))) if len(voice)<int(total*SR) else voice[:int(total*SR)]
voice=voice/ max(1e-6,np.abs(voice).max())*0.9
# ---- music bed (soft drone + slow pulse)
rng=np.random.default_rng(cfg.get('music_seed',7)); n=len(voice); tt=np.arange(n)/SR
root=rng.choice([55.0,58.27,61.74,49.0]); mus=np.zeros(n)
for mult,amp in [(1,0.5),(1.5,0.25),(2,0.2),(3,0.08)]:
    mus+=amp*np.sin(2*np.pi*root*mult*tt+rng.random()*6)*(0.6+0.4*np.sin(2*np.pi*0.07*tt*mult))
pulse=(np.sin(2*np.pi*(cfg.get('bpm',84)/60)*tt)>0.97).astype(float); env=np.convolve(pulse,np.exp(-np.arange(int(0.25*SR))/ (0.05*SR)))[:n]
mus+=0.35*env*np.sin(2*np.pi*root*0.5*tt); mus=mus/np.abs(mus).max()
fade=np.minimum(1,np.minimum(tt/1.0,(tt[-1]-tt)/1.2)); mix=voice+0.11*mus*fade
mix=mix/np.abs(mix).max()*0.95; sf.write(f'{work}/audio.wav',mix,SR)
# ---- subtitles ASS
def ts(x): h=int(x//3600); m=int(x%3600//60); s=x%60; return f"{h}:{m:02d}:{s:05.2f}"
Y=set(w.lower() for w in cfg.get('yellow',[]))
def colw(w):
    core=re.sub(r'[^\w°\-\.,]','',w).strip('.,').lower()
    return (r'{\c&H0000CCFF&}'+w+r'{\c&H00FFFFFF&}') if (core in Y or re.search(r'\d',w)) else w
ass=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 0","","[V4+ Styles]",
"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
"Style: Sub,Barlow Condensed,92,&H00FFFFFF,&H00FFFFFF,&H64000000,&H96000000,-1,0,0,0,100,100,1,0,1,3,6,2,80,80,560,1",
"Style: Hook1,Barlow Condensed,150,&H00FFFFFF,&H00FFFFFF,&H64000000,&HA0000000,-1,0,0,0,100,100,2,0,1,4,8,8,60,60,330,1",
"Style: Hook2,Barlow Condensed,170,&H0000CCFF,&H00FFFFFF,&H64000000,&HA0000000,-1,0,0,0,100,100,2,0,1,4,8,8,60,60,500,1",
"Style: Chip,Barlow Condensed,78,&H00111111,&H00FFFFFF,&H0000CCFF,&H0000CCFF,-1,0,0,0,100,100,2,0,3,18,0,8,80,80,300,1",
"Style: Big,Barlow Condensed,190,&H0000CCFF,&H00FFFFFF,&H64000000,&HA0000000,-1,0,0,0,100,100,2,0,1,4,10,5,60,60,0,1",
"","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
srt=[]; ci=1
for (a,b,line) in spans:
    words=line.split(); chunks=[]; cur=[]
    for w in words:
        cur.append(w)
        if len(cur)>=3 or re.search(r'[\.,\?!:]$',w): chunks.append(cur); cur=[]
    if cur: chunks.append(cur)
    L=sum(len(' '.join(c)) for c in chunks); x=a
    for c in chunks:
        d=(b-a)*len(' '.join(c))/L; txt=' '.join(colw(w) for w in c).upper()
        txt=txt.replace(r'{\C&H0000CCFF&}',r'{\c&H0000CCFF&}').replace(r'{\C&H00FFFFFF&}',r'{\c&H00FFFFFF&}')
        ass.append(f"Dialogue: 0,{ts(x)},{ts(x+d)},Sub,,0,0,0,,{{\\fad(40,0)}}{txt}"); x+=d
    srt.append(f"{ci}\n{ts(a).replace('.',',')}0 --> {ts(b).replace('.',',')}0\n{line}\n"); ci+=1
h=cfg['hook']; he=h.get('end',2.6)
ass.append(f"Dialogue: 1,{ts(0)},{ts(he)},Hook1,,0,0,0,,{{\\fad(0,200)}}{h['l1']}")
ass.append(f"Dialogue: 1,{ts(0)},{ts(he)},Hook2,,0,0,0,,{{\\fad(0,200)}}{h['l2']}")
for t0,t1,txt in cfg.get('chips',[]): ass.append(f"Dialogue: 1,{ts(t0)},{ts(t1)},Chip,,0,0,0,,{{\\fad(80,120)}}{txt}")
for t0,t1,txt in cfg.get('big',[]): ass.append(f"Dialogue: 1,{ts(t0)},{ts(t1)},Big,,0,0,0,,{{\\fad(80,120)}}{txt}")
for t0,t1,txt in cfg.get('credits',[]): ass.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},Sub,,0,0,0,,{{\\an9\\fs30\\bord1\\shad2\\c&HDDDDDD&\\pos(1040,60)}}{txt}")
open(f'{work}/subs.ass','w').write('\n'.join(ass)+'\n'); open(f'{work}/subs.srt','w').write('\n'.join(srt))
json.dump({'spans':spans,'total':total},open(f'{work}/timing.json','w'),indent=1)
if cfg.get('timing_only'): print(json.dumps(spans,indent=0)); print('total',total); sys.exit()
# ---- shots
shots=cfg['shots']; segs=[]
for i,(st,f,off,p) in enumerate(shots):
    en=shots[i+1][0] if i+1<len(shots) else total
    D=en-st; o=f'{work}/seg{i:02d}.mp4'; segs.append(o)
    src=f if f.startswith('/') else os.path.join(cfg.get('media',''),f)
    x0=p.get('x0',p.get('x',0.5)); x1=p.get('x1',x0); y=p.get('y',0.5); y1=p.get('y1',y); z0=p.get('z0',1.06); z1=p.get('z1',z0+0.06)
    isimg=src.lower().endswith(('.jpg','.jpeg','.png','.webp'))
    if isimg:
        from PIL import Image; iw,ih=Image.open(src).size
    else:
        iw,ih=map(int,subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',src]).decode().split(',')[:2])
    sc=max(1080/iw,1920/ih)
    Z=f"({z0}+({z1}-{z0})*t/{D:.3f})"
    vf=((p['pre']+',') if p.get('pre') else '')+(f"fps=30,scale=w='trunc({iw*sc:.2f}*{Z}/2)*2+2':h='trunc({ih*sc:.2f}*{Z}/2)*2+2':eval=frame:flags=bicubic,"
        f"crop=1080:1920:x='(iw-1080)*({x0}+({x1}-{x0})*t/{D:.3f})':y='(ih-1920)*({y}+({y1}-{y})*t/{D:.3f})',setsar=1,format=yuv420p")
    if p.get('eq'): vf+=','+p['eq']
    inp=(['-loop','1','-framerate','30','-t',f'{D:.3f}','-i',src] if isimg else ['-ss',str(off),'-t',f'{D:.3f}','-i',src])
    run(['ffmpeg','-y','-loglevel','error',*inp,'-vf',vf,'-t',f'{D:.3f}','-an','-c:v','libx264','-preset','veryfast','-crf','18',o])
open(f'{work}/list.txt','w').write(''.join(f"file '{s}'\n" for s in segs))
run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',f'{work}/list.txt','-c','copy',f'{work}/video.mp4'])
out=cfg['out']; os.makedirs(os.path.dirname(out),exist_ok=True)
run(['ffmpeg','-y','-loglevel','error','-i',f'{work}/video.mp4','-i',f'{work}/audio.wav','-vf',f"ass={work}/subs.ass:fontsdir={FONTS},colorspace=all=bt709:iall=bt709",
     '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
     '-af',cfg.get('af','loudnorm=I=-14:TP=-1.5:LRA=11'),'-c:a','aac','-b:a','192k','-ar','48000','-shortest','-movflags','+faststart',out])
print('OK',out,round(total,2))
