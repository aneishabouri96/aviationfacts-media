// Renders clean 1920x1080 stills (no HUD/text) from our bundles for thumbnails.
const {chromium}=require('playwright');const fs=require('fs'),path=require('path'),http=require('http');
const P='../'; // working copies live next to this folder in Projekte/
const ONLY=process.argv[2]?process.argv[2].split(','):null;
const JOBS=[['ground2','vulovic-s2','s2','ground',2.0,4.5],['ground1','vulovic-s2','s2','ground',1.0,4.5],['how4','vulovic-s2','s2','how',4.0,9.3],['how7','vulovic-s2','s2','how',7.0,9.3],['blast','vulovic-s1','s1',null,9.15,0],['blast2','vulovic-s1','s1',null,8.95,0],
 ['find12','vulovic-s2','s2','find',12,21],['find17','vulovic-s2','s2','find',17,21],['pieces1','vulovic-s2','s2','pieces_fall',1.2,4],['name1','vulovic-s2','s2','name',1.5,7.2],['cabin3','vulovic-s1','s1',null,3.0,0]];
const MT={'.html':'text/html','.js':'text/javascript','.woff':'font/woff','.json':'application/json','.jpg':'image/jpeg','.png':'image/png'};
(async()=>{const b=await chromium.launch({args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});
 for(const [name,dir,kind,shot,t,dur] of JOBS){if(ONLY&&!ONLY.includes(name))continue;const root=path.resolve(__dirname,P,dir);const port=8950+Math.floor(Math.random()*40);
  const srv=http.createServer((q,r)=>{let f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(port);
  const p=await b.newPage({viewport:{width:1920,height:1080}});await p.goto(`http://localhost:${port}/index.html`);await p.waitForFunction('window.ready===true',null,{timeout:120000});
  if(kind=='s1')await p.evaluate(t=>window.renderAt(t),t);else await p.evaluate(([s,t,d])=>window.renderShot(s,t,d),[shot,t,dur]);
  await p.evaluate(()=>{for(const id of['hud','note','cred','card','fogov','flash']){const e=document.getElementById(id);if(e)e.style.visibility='hidden';}});
  await p.screenshot({path:path.join(__dirname,'src',name+'.png')});await p.close();srv.close();console.log(name);}
 await b.close();})();
