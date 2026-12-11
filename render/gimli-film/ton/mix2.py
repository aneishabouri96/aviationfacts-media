import json,soundfile as sf,numpy as np
L=list(json.load(open('lines-v2.json')).keys());sr=24000
grp=lambda k:{'F1':'S4','A1':'S7'}.get(k,'B' if k[0]=='B' else 'I' if k[0]=='I' else k[:2])
extra={'S1g':1.0,'S6k':.6,'B2':1.6,'I09':.8,'I14':1.2,'A1':.8,'S1c':1.3,'S1d':.8,'S1f':1.0,'S3d':.8,'S4f':1.2,'S5d':1.0,'S6c':.8,'S6i':1.0,'S6j':1.6,'S6m':1.2,'S7b':1.2,'S7f':.8,'S7g':1.4}
t=1.6;out=[];tl=[]
for i,k in enumerate(L):
    a,_=sf.read(f'{k}.wav');tl.append({'id':k,'start':round(t,2),'end':round(t+len(a)/sr,2)});out.append((t,a));t+=len(a)/sr
    nxt=L[i+1] if i+1<len(L) else None
    g=.5 if nxt and grp(nxt)==grp(k) else 1.6
    t+=g+extra.get(k,0)
T=t+3.5;buf=np.zeros(int(T*sr))
for s,a in out: buf[int(s*sr):int(s*sr)+len(a)]+=a
sf.write('gimli-stimme-v2.wav',buf,sr);json.dump(tl,open('timing-v2.json','w'),indent=0)
print('total',round(T,1),'s =',int(T//60),':',round(T%60,1))
sc={};[sc.setdefault(grp(x['id']),[x['start'],x['end']]) or sc[grp(x['id'])].__setitem__(1,x['end']) for x in tl];print(sc)
