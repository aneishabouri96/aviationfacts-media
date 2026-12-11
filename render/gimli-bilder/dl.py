import json,urllib.request,urllib.parse,time,sys,re
UA={'User-Agent':'AviationResearchBot/1.0 (generic)'}
F=[l.split('|') for l in open(sys.argv[1]).read().strip().split('\n')]
cred=[]
for name,title in F:
    for i in range(6):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','titles':'File:'+title,'prop':'imageinfo','iiprop':'url|extmetadata','format':'json'}),headers=UA),timeout=30))
            ii=list(d['query']['pages'].values())[0]['imageinfo'][0];m=ii['extmetadata'];g=lambda k:re.sub('<[^>]+>','',m.get(k,{}).get('value','')).strip()
            data=urllib.request.urlopen(urllib.request.Request(ii['url'],headers=UA),timeout=60).read();open(name,'wb').write(data)
            cred.append(f"{name}: \"{title}\" – {g('Artist')} – {g('LicenseShortName')} – {ii['descriptionurl']}");print('ok',name,len(data));break
        except Exception as e: print('retry',name,e);time.sleep(20)
    time.sleep(20)
open('CREDITS.txt','a').write('\n'.join(cred)+'\n')
