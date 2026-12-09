# Run on a Mac with normal internet: python3 fetch.py   (needs ffmpeg for the 3 videos)
import csv,json,os,re,subprocess,time,urllib.parse,urllib.request
D=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(D,'media'); os.makedirs(OUT,exist_ok=True)
UA={'User-Agent':'AFD-media-fetch/1.0 (personal educational project)'}
def get(url,binary=False):
    for k in range(8):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=120); b=r.read(); return b if binary else b.decode()
        except Exception as e:
            print('retry',k,e,flush=True); time.sleep(5+10*k)
    raise SystemExit('failed '+url)
rows=[l.rstrip('\n').split('\t') for l in open(os.path.join(D,'wanted.tsv'),encoding='utf8') if l.strip()]
cred=[]; n={}
for g,t in rows:
    n[g]=n.get(g,0)+1; base=f"{g}{n[g]:02d}"
    api='https://commons.wikimedia.org/w/api.php?format=json&action=query&titles='+urllib.parse.quote('File:'+t)
    if g=='V': api+='&prop=videoinfo&viprop=url|derivatives|extmetadata'
    else: api+='&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1920'
    p=list(json.loads(get(api))['query']['pages'].values())[0]
    ii=(p.get('videoinfo') or p.get('imageinfo'))[0]; m=ii.get('extmetadata',{})
    art=re.sub(r'<[^>]+>','',m.get('Artist',{}).get('value','')).strip(); lic=m.get('LicenseShortName',{}).get('value','')
    if g=='V':
        der=[x['src'] for x in ii.get('derivatives',[]) if '1080p' in x.get('transcodekey','')] or [ii['url']]
        url=der[0]; fn=os.path.join(OUT,base+'.webm')
    else:
        url=ii.get('thumburl') or ii['url']; fn=os.path.join(OUT,base+'.jpg')
    if not os.path.exists(fn) or os.path.getsize(fn)<5000:
        open(fn,'wb').write(get(url,True)); time.sleep(1.5)
    if g=='V':
        mp4=fn[:-5]+'.mp4'
        subprocess.run(['ffmpeg','-y','-v','error','-i',fn,'-t','90','-vf','scale=-2:1080','-c:v','libx264','-crf','20','-preset','fast','-an',mp4],check=True); os.remove(fn)
    cred.append([os.path.basename(fn if g!='V' else fn[:-5]+'.mp4'),t,art,lic,'https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(t.replace(' ','_'))])
    print(base,t[:50],lic,flush=True)
with open(os.path.join(D,'credits.tsv'),'w',encoding='utf8') as f:
    for c in cred: f.write('\t'.join(c)+'\n')
print('DONE',len(cred))
