import sys,json,soundfile as sf,numpy as np
from kokoro_onnx import Kokoro
k=Kokoro('/tmp/kok/kokoro-v1.0.onnx','/tmp/kok/voices-v1.0.bin')
L=json.load(open(sys.argv[1]));tot=0
for i,t in L.items():
    t=t.replace('C-GAUN','C, G, A, U, N')
    a,sr=k.create(t,voice='bm_george',speed=1.0,lang='en-gb');idx=np.where(np.abs(a)>0.01)[0];a=a[max(0,idx[0]-600):idx[-1]+1800]
    sf.write(f"{i}.wav",a,sr);tot+=len(a)/sr;print(i,round(len(a)/sr,2),flush=True)
print('TOTAL',round(tot,1))
